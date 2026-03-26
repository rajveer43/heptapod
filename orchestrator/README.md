# Planned Orchestrator Layer

This folder is the proposed home for CMS-oriented orchestration features that should remain separate from the tool wrappers themselves.

Planned responsibilities:

- request validation and physics sanity checks
- session state and run-card handling
- tool routing and dependency execution
- cache and retrieval layers
- later async execution features

This separation keeps the CMS tool contracts usable even before the full production orchestrator is in place.
