# CMS Tools

This folder is the home for CMS-specific HEPTAPOD tools.

The first implemented tool is:

- `dataset_tools.py`: CMS open-data catalog lookup and manifest generation

Planned follow-on modules:

- `nanoaod_tools.py`: NanoAOD loading and schema-aware collection access
- `object_tools.py`: CMS object selection and working-point application
- `correction_tools.py`: correctionlib, b-tag, and JEC/JER evaluation
- `processor_tools.py`: coffea processor execution and histogram export
- `feature_tools.py`: feature construction for classical or neural models
- `model_tools.py`: training and inference backends for baseline CMS ML tasks
- `combine_tools.py`: export of analysis products for later statistical inference

The intended structure is:

- thin `BaseTool` wrappers in `tools/cms/`
- heavier reusable analysis logic in `workflows/cms/`
- era- and dataset-specific configuration in `configs/cms/`

## Verification

The current CMS implementation includes `CMSOpenDataCatalogTool` and its tests in
`tools/cms/tests/test_dataset_tools.py`.

Documented test coverage:

- manifest generation from a custom catalog fixture
- unknown dataset handling with structured error output
- smoke test of the bundled default catalog

Checks performed during development:

- syntax verification with:
  `python3.12 -m py_compile tools/cms/dataset_tools.py tools/cms/tests/test_dataset_tools.py tools/cms/__init__.py`

Environment limitations during verification:

- `python` was not available on `PATH`; `python3.12` was used instead
- `pytest` was not installed in the current environment
- `orchestral` was not installed in the current environment, so full runtime execution of the tool could not be validated here

Additional test notes are recorded in `tools/cms/tests/README.md`.
