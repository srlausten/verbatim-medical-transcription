# Verbatim Transcription Changelog

## v2.0.0
- New transcription schema to support multiple dianoses and new medications.
- ICD codes now being pulled from local csv.

## v1.3.0
- Added `gpt-4o` to transcription service.
    - Tested and more cost efffective [x]
- Added `CC_HPI` to transcription output.
- Added `utils/file_io_utils.py` for more dynamic text handling.
- Added `notebooks/test_correction` to test changes simply/locally.

## v0.3.0
- Added / Fixing Startup support using git and ssh
- Added `route of administration` to transcription

## v0.2.0
- Added UID support for main
- Fixed `lambda/run_verbatim.py` to use main logic.
- audio file path is now an env variable for cloud friendliness.
- added test data m4a's
- Base64 conversion **not added**

## v0.1.0
- Initial scaffolding.
