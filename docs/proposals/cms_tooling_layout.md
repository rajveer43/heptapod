# CMS Extension Proposal

## Task

Propose an alternative folder structure and tool set for extending HEPTAPOD toward CMS detector analyses, using the repos linked from the ML4Sci CMS4 project page as design references instead of trying to mirror one external codebase directly.

## Why I would structure it this way

The current HEPTAPOD repo groups agent-facing code under `tools/`, with each domain owning a small, clear interface. That works well for the existing BSM stack, but the CMS ecosystem is heavier: NanoAOD I/O, object selections, corrections, coffea processors, ML baselines, and later statistical export all evolve at different speeds.

The linked repos also serve different purposes:

- `FNALLPC/scientific-python-hats`, `machine-learning-hats`, and `machine-learning-das` are tutorial and workflow references.
- `cms-tau-pog/TauMLTools` and `cms-tau-pog/TauFW` are pipeline-oriented and config-heavy.
- `cms-analysis/HiggsAnalysis-CombinedLimit` is a downstream stats interface.
- `cms-sw/cmssw` is too large to expose directly as an LLM tool surface.

Because of that, the cleanest fit for HEPTAPOD is:

1. Keep thin agent-facing wrappers in `tools/cms/`.
2. Put reusable physics workflow code in `workflows/cms/`.
3. Keep year-dependent and working-point-dependent settings in `configs/cms/`.
4. Treat orchestration, validation, caching, and run-card handling as a separate layer in `orchestrator/`.

## Proposed Folder Structure

```bash
heptapod/
├── tools/
│   └── cms/
│       ├── dataset_tools.py
│       ├── nanoaod_tools.py
│       ├── object_tools.py
│       ├── correction_tools.py
│       ├── processor_tools.py
│       ├── feature_tools.py
│       ├── model_tools.py
│       └── combine_tools.py
├── workflows/
│   └── cms/
│       ├── io/
│       ├── selections/
│       ├── corrections/
│       ├── processors/
│       ├── features/
│       ├── models/
│       └── stats/
├── configs/
│   └── cms/
│       ├── datasets/
│       ├── eras/
│       ├── working_points/
│       ├── processors/
│       └── models/
├── examples/
│   └── cms/
│       ├── zmumu_open_data.py
│       ├── ttbar_baseline.py
│       └── combine_export.py
├── orchestrator/
│   ├── planning/
│   ├── validation/
│   ├── retrieval/
│   ├── execution/
│   ├── memory/
│   └── run_cards/
└── docs/
    └── proposals/
        └── cms_tooling_layout.md
```

## Proposed Tool Set

This is the tool set I would expose to the agent first:

| Tool | Purpose | Main repo influence |
| --- | --- | --- |
| `CMSOpenDataCatalogTool` | Resolve dataset names into open-data file manifests and metadata. | `cms-opendata-analyses`, HEPTAPOD tool style |
| `NanoAODLoadTool` | Load NanoAOD into coffea/awkward-friendly event collections. | `scientific-python-hats` |
| `CMSObjectSelectionTool` | Apply muon, electron, jet, MET, and b-tag working points from config. | `scientific-python-hats`, `TauFW`, `BTVNanoCommissioning` |
| `CMSCorrectionTool` | Evaluate correctionlib weights and era-dependent calibration choices. | `correctionlib`, `cms-jet`, `cms-btv-pog` |
| `CoffeaProcessorTool` | Run histogramming and event-loop processors for Z→μμ and ttbar baselines. | `scientific-python-hats`, `machine-learning-das` |
| `CMSFeatureBuilderTool` | Build high-level features for classification and downstream studies. | `machine-learning-hats`, `machine-learning-das` |
| `CMSModelTool` | Train or apply baseline ML models with a configurable backend (`mlp`, later `gnn`). | `machine-learning-hats`, `TauMLTools` |
| `CombineExportTool` | Export yields, shapes, and metadata for later statistical fits. | `HiggsAnalysis-CombinedLimit` |

## Why this tool split is better than a flat CMS package

- It keeps the LLM-facing tool surface small.
- It avoids putting all coffea and ML logic into one large tool file.
- It makes year and working-point changes config-only where possible.
- It lets the ML backend evolve without changing the whole tool API.
- It keeps Combine export optional instead of forcing it into the first analysis milestone.

## My Implementation Approach

1. Add `tools/cms/` first and keep the tool contracts aligned with current HEPTAPOD `BaseTool` patterns.
2. Move non-trivial NanoAOD, coffea, and ML logic into `workflows/cms/` so the tools stay thin and testable.
3. Store dataset catalogs, era maps, correction keys, and working points in `configs/cms/` rather than hard-coding them inside tools.
4. Start with two reference workflows only: `Z→μμ` and `ttbar lepton+jets`.
5. Add orchestration features in layers: validation and run cards first, cache and session memory second, async dispatch and semantic retrieval last.

## Explicit Scope Choices

- I would not wrap `CMSSW` directly in the first phase.
- I would not start with both a separate MLP tool and a separate GNN tool.
- I would treat `GraphNN` as a backend of `CMSModelTool`, not as the first mandatory tool.
- I would keep Kafka, pgvector, and advanced orchestration behind stable core CMS tools instead of making them the entry point.

## Reference Repositories

- [ML4Sci CMS4 project page](https://ml4sci.org/gsoc/2026/proposal_CMS4.html)
- [HEPTAPOD](https://github.com/tonymenzo/heptapod)
- [FNALLPC scientific-python-hats](https://github.com/FNALLPC/scientific-python-hats)
- [FNALLPC machine-learning-hats](https://github.com/FNALLPC/machine-learning-hats)
- [FNALLPC machine-learning-das](https://github.com/FNALLPC/machine-learning-das)
- [cms-opendata-analyses](https://github.com/cms-opendata-analyses)
- [cms-tau-pog/TauMLTools](https://github.com/cms-tau-pog/TauMLTools)
- [cms-tau-pog/TauFW](https://github.com/cms-tau-pog/TauFW)
- [cms-analysis/HiggsAnalysis-CombinedLimit](https://github.com/cms-analysis/HiggsAnalysis-CombinedLimit)
- [cms-btv-pog](https://github.com/cms-btv-pog)
- [cms-jet](https://github.com/cms-jet)
- [cms-sw](https://github.com/cms-sw)
