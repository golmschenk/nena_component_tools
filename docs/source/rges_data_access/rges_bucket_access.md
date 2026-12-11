# External access to RGES-PIT data

## Nexus access

Several RGES-PIT datasets are made publicly available on the Nexus. These are available through S3 access points.
You can access these via the AWS CLI or any API for accessing S3 buckets (e.g., Python's `boto3` library).

### GBTDS Commissioning Catalog

#### Command-line interface example access

The following copies a mosaic tile to the current directory on the Nexus. 

```
GBTDS_COMMISSIONING_DATA_URL="s3://roman-science/rges-pit/mosaic/bulge_tiles"
aws s3 ls "${GBTDS_COMMISSIONING_DATA_URL}"
aws s3 cp "${GBTDS_COMMISSIONING_DATA_URL}/f062/hips/Norder10/Dir7380000/Npix7386180.fits" .
```

#### Python interface example access

The following example shows a figure of a specific mosaic tile. Switch which line is commented at the end to save to
a file (e.g., from a standard Python script) or display in after the cell (e.g., in Jupyter). This script pulls the 
tile file off the S3 bucket directly into memory, not to a saved file (though this can easily be switched to saving to 
a file if desired).

```python
from io import BytesIO
from pathlib import Path

import boto3
import matplotlib.pyplot as plt
from astropy.io import fits
from astropy.visualization import ZScaleInterval


s3 = boto3.client('s3', region_name='us-east-1')
roman_science_bucket = "roman-science"
gbtds_commissioning_data_path = "rges-pit/mosaic/bulge_tiles"
fits_path = f"{gbtds_commissioning_data_path}/f062/hips/Norder10/Dir7380000/Npix7386180.fits"
fits_file = BytesIO()
s3.download_fileobj(roman_science_bucket, fits_path, fits_file)
fits_file.seek(0)  # File is only in memory and file cursor was moved to the end during download. This moves it back.

with fits.open(fits_file) as hdus:
    data = hdus[0].data
    vmin, vmax = ZScaleInterval().get_limits(data)
    # From a Python script, save the output to a file.
    plt.imsave(f"{Path(fits_path).stem}.png", data, origin="lower", cmap="viridis", vmin=vmin, vmax=vmax)
    # From a Jupyter notebook, show the output in a cell output.
    # plt.imshow(data, origin="lower", cmap="viridis", vmin=vmin, vmax=vmax)
```

### Variable Star Dataset

#### Command-line interface example access

```sh
RGES_PIT_VARIABLE_STAR_DATASET_URL="s3://arn:aws:s3:us-east-1:339954342234:accesspoint/rges-pit-variable-star-dataset"
aws s3 ls "${RGES_PIT_VARIABLE_STAR_DATASET_URL}"  # Show the contents.
aws s3 cp "${RGES_PIT_VARIABLE_STAR_DATASET_URL}/RGES_filters_CV_lightcurves_final/RGES_filters_OGLE-BLG-DN-0001_ind0_3_lightcurves_final.fits" .  # Copy the file to the local machine.
```

#### Python interface example access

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
