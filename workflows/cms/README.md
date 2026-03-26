# Planned CMS Workflows

This folder is the proposed home for reusable CMS analysis code that should not live directly inside LLM-facing tool classes.

It is intended for:

- NanoAOD I/O helpers
- object selection kernels
- correction evaluators
- coffea processors
- feature builders
- ML training and inference code
- statistical export helpers

The goal is to let `tools/cms/` stay small and stable while the underlying workflow code evolves.
