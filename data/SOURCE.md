# Data source

| Item | Detail |
| --- | --- |
| Dataset | Building Permits Applications |
| Publisher | City of Virginia Beach Planning Department, via the City of Virginia Beach Open Data Portal |
| Dataset page | https://data.virginiabeach.gov/maps/15292e05ab3a42d5984e6033b2f6a6d4 |
| CSV download | https://data.virginiabeach.gov/api/download/v1/items/15292e05ab3a42d5984e6033b2f6a6d4/csv?layers=0 |
| Retrieved | December 24, 2026 |
| Rows in download | 115,072 (plus header) |
| Distinct permit numbers | 112,679 |
| Application date range | 2023-01-01 to 2026-12-18 |
| Downloaded file SHA-256 | b36467d5a92807eddb588a9ece62acccedaf1b2bb9ad951f9b82936afeba57e2 |
| Extract SHA-256 | edcca2d454be619a1cba9ee374b8d475c6e10c20c088eeecb57583bcdc5963d4 |

## What the dataset contains

The portal describes it as information from the Planning Department's Permits Division, including all building permit application activity, the location and the current status of each application in the City of Virginia Beach.

## Changes made to the downloaded file

`building_permit_applications_extract.csv` keeps these columns from the download:

`OBJECTID, PermitNumber, PermitType, ConstructionType, WorkType, ApplicationDate, IssueDate, FinalDate, Status, Zip`

These columns were removed:

- `CreatedBy`: the user account that created the record (staff and public user accounts).
- `WorkDesc`: free-text description, which can include contact details.
- `StreetAddress`, `AddressUnit`, `GPIN`: street address, unit and parcel id.
- `City`, `State`: the same for nearly every row and blank otherwise.

No rows were removed or changed. `scripts/prepare_data.py` repeats this step from a fresh download.

## Terms of use

The dataset is marked public. Its license information says users agree to the conditions on the dataset and the portal's Terms of Use, and that the city gives no warranty. It also asks applications that use the data to include this disclaimer:

> The data made available here has been modified for use from its original source, which is the City of Virginia Beach. Neither the City of Virginia Beach nor the Office of the Chief Information Officer (CIO) makes any claims as to the completeness, timeliness, accuracy or content of any data contained in this application; makes any representation of any kind, including, but not limited to, warranty of the accuracy or fitness for a particular use; nor are any such warranties to be implied or inferred with respect to the information or data furnished herein. The data is subject to change as modifications and updates are complete. It is understood that the information contained in the web feed is being used at one's own risk.
