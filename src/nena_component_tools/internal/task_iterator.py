import json
import logging
import math
import os
from pathlib import Path
from typing import Iterator
from urllib.request import Request, urlopen

import boto3

from nena_component_tools.internal.environment_constants import DEPLOYMENT_TYPE, DeploymentType
from nena_component_tools.internal.event_pipeline_task import EventPipelineTask
from nena_component_tools.internal.task import Task
from nena_component_tools.internal.event_pipeline_task_metadata import EventPipelineTaskMetadata
from nena_component_tools.internal.local_task import LocalTask
from nena_component_tools.internal.local_task_metadata import LocalTaskMetadata

logger = logging.getLogger()


def create_task_iterator() -> Iterator[Task]:
    """
    Creates a task iterator. When run on a local machine, the iterator iterates over tasks defined by JSON event files
    in a local directory. When run in production, the tasks are defined by polled SQS messages and loops infinitely.

    :return: The task iterator.
    """
    if DEPLOYMENT_TYPE == DeploymentType.LOCAL:
        yield from create_local_task_iterator()
    else:
        yield from create_sqs_task_iterator()


def _set_task_protection(agent_uri: str, enabled: bool, expires_in_minutes: int | None = None) -> None:
    payload: dict[str, bool | int] = {'ProtectionEnabled': enabled}
    if expires_in_minutes is not None:
        payload['ExpiresInMinutes'] = expires_in_minutes
    request = Request(
        f"{agent_uri.rstrip('/')}/task-protection/v1/state",
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='PUT',
    )
    with urlopen(request, timeout=10) as response:
        result = json.load(response)
    if result.get('protection', {}).get('ProtectionEnabled') is not enabled:
        raise RuntimeError(f'ECS agent did not confirm task protection={enabled}: {result}')


def create_sqs_task_iterator() -> Iterator[Task]:
    """
    Creates a task iterator.

    :return: An infinite iterator over the available tasks in the queue.
    """
    sqs = boto3.client('sqs')
    queue_url = os.environ['NENA_SQS_QUEUE_URL']  # TODO: This should probably be read differently.
    upper_bound_run_time__seconds = int(os.environ['NENA_UPPER_BOUND_RUN_TIME__SECONDS'])
    if not 1 <= upper_bound_run_time__seconds <= 43200:
        raise ValueError('NENA_UPPER_BOUND_RUN_TIME__SECONDS must be between 1 and 43200')
    visibility_timeout = min(43200, max(60, 2 * upper_bound_run_time__seconds))

    agent_uri = None
    if os.environ.get('NENA_ECS_TASK_PROTECTION') == 'true':
        agent_uri = os.environ.get('ECS_AGENT_URI')
        if not agent_uri:
            raise RuntimeError('ECS_AGENT_URI is required for task scale-in protection on ECS')
    # Round up and allow another minute to publish the result and acknowledge the input.
    protection_minutes = math.ceil(upper_bound_run_time__seconds / 60) + 1

    while True:
        response = sqs.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=20,
            VisibilityTimeout=visibility_timeout,
        )

        messages = response.get('Messages', [])
        for message in messages:
            input_message_receipt_handle = message['ReceiptHandle']
            input_message_id = message['MessageId']
            detail = json.loads(message['Body'])
            message_content = detail.get('content', detail)
            task = EventPipelineTask(
                message_content,
                EventPipelineTaskMetadata(
                    input_message_id=input_message_id,
                    input_message_queue_url=queue_url,
                    input_message_receipt_handle=input_message_receipt_handle,
                    output_event_correlation_id=detail.get('event_correlation_id'),
                    output_event_causation_id=detail.get('event_id'),
                ),
            )
            if agent_uri:
                _set_task_protection(agent_uri, True, protection_minutes)
            try:
                yield task
            finally:
                if agent_uri:
                    _set_task_protection(agent_uri, False)


def create_local_task_iterator() -> Iterator[Task]:
    """
    Creates a task iterator designed for local component development.

    :return: The task iterator.
    """
    for input_event_index, input_event_json_path in enumerate(Path('input_events').glob('*.json')):
        with input_event_json_path.open() as input_message_json_file_handle:
            input_dictionary = json.load(input_message_json_file_handle)
            task = LocalTask(
                input_dictionary,
                LocalTaskMetadata(
                    input_event_path=input_event_json_path
                ),
            )
            yield task
