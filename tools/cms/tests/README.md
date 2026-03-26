# CMS Tool Tests

This directory contains tests for the CMS tool namespace.

## Current Coverage

`test_dataset_tools.py` validates the first implemented CMS tool:

- `CMSOpenDataCatalogTool`

Covered scenarios:

- successful manifest generation from a custom catalog fixture
- rejection of unknown dataset names
- smoke test of the bundled default catalog

## Verification Performed

The following syntax check was run successfully during development:

```bash
python3.12 -m py_compile tools/cms/dataset_tools.py tools/cms/tests/test_dataset_tools.py tools/cms/__init__.py
```

## Environment Limitations

Full execution of the tests was not completed in this local environment because:

- `pytest` was not installed
- `orchestral` was not installed
- the default `python` command was not available on `PATH`

Because `CMSOpenDataCatalogTool` subclasses `BaseTool` from `orchestral`, runtime validation depends on that package being installed.

## Recommended Next Verification Step

Once the environment includes the project dependencies, run:

```bash
python3.12 -m pytest tools/cms/tests/test_dataset_tools.py
```
