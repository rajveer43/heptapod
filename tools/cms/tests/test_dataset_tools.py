#!/usr/bin/env python3
"""
# test_dataset_tools.py is a part of the HEPTAPOD package.
# Copyright (C) 2025 HEPTAPOD authors (see AUTHORS for details).
# HEPTAPOD is licensed under the GNU GPL v3 or later, see LICENSE for details.
# Please respect the MCnet Guidelines, see GUIDELINES for details.
"""

import json
import sys
import tempfile
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
CMS_DIR = SCRIPT_PATH.parent.parent
TOOLS_DIR = CMS_DIR.parent
REPO_ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.cms import CMSOpenDataCatalogTool


def _write_test_catalog(base_dir: Path) -> Path:
    """Create a small deterministic catalog fixture."""
    catalog = {
        "datasets": [
            {
                "key": "DoubleMuon_Run2016H",
                "primary_dataset": "DoubleMuon",
                "year": "2016",
                "data_tier": "NANOAOD",
                "dataset_type": "data",
                "dataset": "/DoubleMuon/Run2016H-UL2016_MiniAODv2_NanoAODv9-v1/NANOAOD",
                "record_id": 30555,
                "source": "https://opendata.cern.ch/record/30555",
                "aliases": ["DoubleMuon", "DoubleMuon_2016", "Zmumu"],
                "collections": ["Muon", "Jet", "MET"],
                "files": [
                    "root://eospublic.cern.ch//eos/opendata/cms/example/file_a.root",
                    "root://eospublic.cern.ch//eos/opendata/cms/example/file_b.root"
                ]
            }
        ]
    }
    catalog_path = base_dir / "catalog.json"
    catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    return catalog_path


def test_manifest_generation_with_custom_catalog():
    """The tool should write a manifest JSON inside the sandbox."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        base_dir = Path(tmp_dir)
        _write_test_catalog(base_dir)

        tool = CMSOpenDataCatalogTool(
            base_directory=str(base_dir),
            catalog_path="catalog.json",
            process="DoubleMuon",
            year="2016",
            max_files=1
        )
        result = json.loads(tool._run())

        assert result["status"] == "ok"
        assert result["n_files"] == 1
        assert result["total_files_available"] == 2
        assert result["dataset"].startswith("/DoubleMuon/")

        manifest_path = base_dir / result["manifest_path"]
        assert manifest_path.exists()

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["process"] == "DoubleMuon_Run2016H"
        assert manifest["n_files"] == 1
        assert manifest["files"] == [
            "root://eospublic.cern.ch//eos/opendata/cms/example/file_a.root"
        ]


def test_unknown_dataset_returns_error():
    """Unknown process names should fail with a structured error."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        base_dir = Path(tmp_dir)
        _write_test_catalog(base_dir)

        tool = CMSOpenDataCatalogTool(
            base_directory=str(base_dir),
            catalog_path="catalog.json",
            process="NotARealDataset",
            year="2016"
        )
        result = tool._run()

        assert "Dataset Not Found" in result or "not found" in result.lower()


def test_default_catalog_smoke():
    """The bundled starter catalog should be loadable without a custom catalog."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tool = CMSOpenDataCatalogTool(
            base_directory=tmp_dir,
            process="DoubleMuon",
            year="2016",
            max_files=1
        )
        result = json.loads(tool._run())

        assert result["status"] == "ok"
        assert result["dataset"].startswith("/DoubleMuon/")
        assert result["manifest_path"].startswith("cms/manifests/")
