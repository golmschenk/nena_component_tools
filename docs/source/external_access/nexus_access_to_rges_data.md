# Nexus access to RGES-PIT data

Several RGES-PIT datasets are made publicly available on the Nexus. These are available through S3 access points.
You can access these via the AWS CLI or any API for accessing S3 buckets (e.g., Python's `boto3` library).

## GBTDS Commissioning Catalog

### Python interface example access

The following example shows a figure of a simple CMD from the catalog. Switch which line is commented 
at the end to save to a file (e.g., from a standard Python script) or display after the cell (e.g., in Jupyter). This 
script pulls the tile file off the S3 bucket directly into memory, not to a saved file.

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

catalog_url = 's3://arn:aws:s3:us-east-1:339954342234:accesspoint/rges-pit-gbtds-commissioning-catalog/v0.1/MATCHED_CAT.parquet'
catalog = pd.read_parquet(catalog_url, columns=['ra', 'dec', 'F087_mag', 'F158_mag'])

ra = 268.0  # degrees
dec = -29.0  # degrees
radius = 2.0  # arcmins
dx = (catalog['ra'] - ra) * np.cos(np.radians(dec))
dy = catalog['dec'] - dec
cone = catalog[np.hypot(dx, dy) < radius / 60]
color = cone['F087_mag'] - cone['F158_mag']

figure, axes = plt.subplots()
axes.scatter(color, cone['F158_mag'], alpha=0.3, s=0.1)
axes.set_xlim(color.mean() - 2, color.mean() + 2)
axes.gca().invert_yaxis()
figure.savefig('cmd.png')
```

### Command-line interface example access

We recommend direct access to the contents of the S3 file such as in the above Python script, such that not all the 
data needs to be downloaded. However, it is possible to directly download the contents of the file to the current 
Nexus directory.

```
GBTDS_COMMISSIONING_DATA_URL="s3://arn:aws:s3:us-east-1:339954342234:accesspoint/rges-pit-gbtds-commissioning-catalog"
aws s3 ls "${GBTDS_COMMISSIONING_DATA_URL}"
aws s3 cp "${GBTDS_COMMISSIONING_DATA_URL}/v0.1/MATCHED_CAT.parquet" .
```

## Variable Star Dataset

### Command-line interface example access

```sh
RGES_PIT_VARIABLE_STAR_DATASET_URL="s3://arn:aws:s3:us-east-1:339954342234:accesspoint/rges-pit-variable-star-dataset"
aws s3 ls "${RGES_PIT_VARIABLE_STAR_DATASET_URL}"  # Show the contents.
aws s3 cp "${RGES_PIT_VARIABLE_STAR_DATASET_URL}/RGES_filters_CV_lightcurves_final/RGES_filters_OGLE-BLG-DN-0001_ind0_3_lightcurves_final.fits" .  # Copy the file to the local machine.
```

### Python interface example access

```python
from io import BytesIO

import boto3
from astropy.io import fits

s3 = boto3.client('s3', region_name='us-east-1')
variable_star_dataset_url = 'arn:aws:s3:us-east-1:339954342234:accesspoint/rges-pit-variable-star-dataset'
file_key = ('RGES_filters_CV_lightcurves_final/'
            'RGES_filters_OGLE-BLG-DN-0001_ind0_3_lightcurves_final.fits')

fits_file = BytesIO()
s3.download_fileobj(variable_star_dataset_url, file_key, fits_file)
fits_file.seek(0)  # File is only in memory and file cursor was moved to the end during download. This moves it back. 
with fits.open(fits_file) as hdus:
    print(repr(hdus[0].header))
```
