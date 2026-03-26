"""
# dataset_tools.py is a part of the HEPTAPOD package.
# Copyright (C) 2025 HEPTAPOD authors (see AUTHORS for details).
# HEPTAPOD is licensed under the GNU GPL v3 or later, see LICENSE for details.
# Please respect the MCnet Guidelines, see GUIDELINES for details.
"""

import json
import os
import re
from typing import Any, Dict, List, Optional

from orchestral.tools.base.tool import BaseTool
from orchestral.tools.base.field_utils import RuntimeField, StateField

SCHEMA_VERSION = "cms-open-data-manifest-1.0"
SUPPORTED_YEARS = {"2016", "2017", "2018"}
DEFAULT_DATA_TIER = "NANOAOD"


def _normalize_token(value: str) -> str:
    """Normalize identifiers for alias matching."""
    if value is None:
        return ""
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def _slugify(value: str) -> str:
    """Convert a string into a filesystem-friendly slug."""
    if value is None:
        return "dataset"
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", str(value).strip())
    cleaned = cleaned.strip("-").lower()
    return cleaned or "dataset"


class CMSOpenDataCatalogTool(BaseTool):
    """
    Resolve a CMS Run 2 dataset request into a local manifest JSON file.

    This tool is a lightweight first CMS integration for HEPTAPOD. It searches
    a small catalog of CMS open-data datasets, matches aliases such as
    `DoubleMuon`, `TTJets`, or an explicit dataset key, then writes a manifest
    JSON file inside the sandbox.

    The bundled catalog is intentionally small and meant as a starter reference.
    It can be replaced by providing a custom `catalog_path` state field.

    Inputs (runtime):
      - process: Dataset alias or process label, e.g. `DoubleMuon` or `TTJets`
      - year: CMS Run 2 year, one of `2016`, `2017`, or `2018`
      - data_tier: Dataset tier, default `NANOAOD`
      - max_files: Maximum number of example access URLs to include in the manifest
      - output_path: Optional relative manifest path inside the sandbox

    State:
      - base_directory: Sandbox root used for safe file writes
      - catalog_path: Optional relative or absolute path to a custom catalog JSON

    Output (JSON):
      {
        "status": "ok",
        "schema": "cms-open-data-manifest-1.0",
        "dataset": "/DoubleMuon/Run2016H-.../NANOAOD",
        "manifest_path": "cms/manifests/doublemuon_2016_nanoaod.json",
        "n_files": 1,
        "preview_files": ["root://...root"]
      }

    Errors:
      Returns self.format_error() when:
        - year is outside Run 2
        - the dataset is not present in the catalog
        - output_path escapes the sandbox
        - catalog JSON is invalid
    """

    process: str = RuntimeField(
        description="Dataset alias or process label, e.g. 'DoubleMuon', 'TTJets', or a catalog key"
    )
    year: str = RuntimeField(
        description="Run 2 year: '2016', '2017', or '2018'"
    )
    data_tier: Optional[str] = RuntimeField(
        default=DEFAULT_DATA_TIER,
        description="Dataset tier, usually 'NANOAOD' or 'NANOAODSIM'"
    )
    max_files: Optional[int] = RuntimeField(
        default=10,
        description="Maximum number of example access URLs to include in the manifest"
    )
    output_path: Optional[str] = RuntimeField(
        default=None,
        description="Optional relative path for the manifest JSON written inside base_directory"
    )

    base_directory: str = StateField(
        default=".",
        description="Base sandbox directory for safe file operations"
    )
    catalog_path: Optional[str] = StateField(
        default=None,
        description="Optional path to a catalog JSON file; defaults to the bundled starter catalog"
    )

    def _setup(self):
        """Validate the base directory."""
        self.base_directory = os.path.abspath(self.base_directory)
        if not os.path.isdir(self.base_directory):
            raise ValueError(f"Base directory does not exist or is not a directory: {self.base_directory}")

    def _safe_path(self, rel_or_abs: str) -> Optional[str]:
        """Return a path only if it stays inside the sandbox."""
        if not rel_or_abs:
            return None
        full = os.path.abspath(os.path.join(self.base_directory, rel_or_abs))
        if full == self.base_directory or full.startswith(self.base_directory + os.sep):
            return full
        return None

    def _resolve_catalog_path(self) -> str:
        """Resolve the bundled or custom catalog path."""
        if self.catalog_path:
            if os.path.isabs(self.catalog_path):
                custom_path = os.path.abspath(self.catalog_path)
                if custom_path == self.base_directory or custom_path.startswith(self.base_directory + os.sep):
                    return custom_path
                raise ValueError("catalog_path is outside allowed base_directory")

            custom_path = self._safe_path(self.catalog_path)
            if custom_path is None:
                raise ValueError("catalog_path is outside allowed base_directory")
            return custom_path

        return os.path.join(os.path.dirname(__file__), "default_catalog.json")

    def _load_catalog(self) -> List[Dict[str, Any]]:
        """Load and validate the catalog structure."""
        catalog_path = self._resolve_catalog_path()

        if not os.path.exists(catalog_path):
            raise FileNotFoundError(f"Catalog file not found: {catalog_path}")

        with open(catalog_path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)

        if isinstance(raw, dict):
            datasets = raw.get("datasets", [])
        elif isinstance(raw, list):
            datasets = raw
        else:
            raise ValueError("Catalog JSON must be a list or an object with a 'datasets' field")

        if not isinstance(datasets, list):
            raise ValueError("Catalog 'datasets' field must be a list")

        return datasets

    def _match_dataset(self, catalog: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Find the best catalog entry for the request."""
        requested_year = str(self.year).strip()
        requested_tier = _normalize_token(self.data_tier or DEFAULT_DATA_TIER)
        requested_process = _normalize_token(self.process)

        best_match = None
        best_score = -1

        for entry in catalog:
            entry_year = str(entry.get("year", "")).strip()
            entry_tier = _normalize_token(entry.get("data_tier", DEFAULT_DATA_TIER))

            if entry_year != requested_year:
                continue
            if entry_tier != requested_tier:
                continue

            candidates = [
                str(entry.get("key", "")),
                str(entry.get("primary_dataset", "")),
                str(entry.get("dataset", "")),
            ]
            candidates.extend(entry.get("aliases", []))

            score = -1
            for candidate in candidates:
                normalized = _normalize_token(candidate)
                if not normalized:
                    continue
                if normalized == requested_process:
                    score = max(score, 100)
                elif requested_process and requested_process in normalized:
                    score = max(score, 60)

            if score > best_score:
                best_match = entry
                best_score = score

        return best_match

    def _default_output_path(self, match: Dict[str, Any]) -> str:
        """Build the default manifest output location."""
        key = match.get("key") or self.process
        tier = match.get("data_tier") or self.data_tier or DEFAULT_DATA_TIER
        return os.path.join(
            "cms",
            "manifests",
            f"{_slugify(key)}_{_slugify(self.year)}_{_slugify(tier)}.json",
        )

    def _available_keys(self, catalog: List[Dict[str, Any]]) -> List[str]:
        """List available keys for the selected year and tier."""
        requested_year = str(self.year).strip()
        requested_tier = _normalize_token(self.data_tier or DEFAULT_DATA_TIER)

        keys = []
        for entry in catalog:
            if str(entry.get("year", "")).strip() != requested_year:
                continue
            if _normalize_token(entry.get("data_tier", DEFAULT_DATA_TIER)) != requested_tier:
                continue
            key = entry.get("key")
            if key:
                keys.append(str(key))
        return sorted(set(keys))

    def _run(self) -> str:
        """Generate a manifest JSON for a CMS dataset request."""
        try:
            self._setup()
        except Exception as exc:
            return self.format_error(error="Setup Error", reason=str(exc))

        requested_year = str(self.year).strip()
        if requested_year not in SUPPORTED_YEARS:
            return self.format_error(
                error="Invalid Year",
                reason=f"Unsupported CMS Run 2 year: {self.year}",
                suggestion="Use one of: 2016, 2017, 2018"
            )

        if self.max_files is not None and int(self.max_files) < 1:
            return self.format_error(
                error="Invalid Parameter",
                reason="max_files must be at least 1",
                context=f"max_files={self.max_files}",
                suggestion="Use a positive integer"
            )

        try:
            catalog = self._load_catalog()
        except Exception as exc:
            return self.format_error(
                error="Catalog Error",
                reason=str(exc),
                suggestion="Check catalog_path or the bundled catalog JSON"
            )

        match = self._match_dataset(catalog)
        if match is None:
            available = ", ".join(self._available_keys(catalog)[:8]) or "no matching entries"
            return self.format_error(
                error="Dataset Not Found",
                reason="No CMS dataset matched the requested process, year, and data tier",
                context=f"process={self.process}, year={self.year}, data_tier={self.data_tier}",
                suggestion=f"Try one of: {available}"
            )

        output_rel = self.output_path or self._default_output_path(match)
        output_abs = self._safe_path(output_rel)
        if output_abs is None:
            return self.format_error(
                error="Access Denied",
                reason="output_path escapes base_directory",
                context=str(output_rel),
                suggestion="Use a relative output path inside base_directory"
            )

        os.makedirs(os.path.dirname(output_abs), exist_ok=True)

        catalog_files = list(match.get("files", []))
        selected_files = catalog_files[: int(self.max_files or len(catalog_files))]

        manifest = {
            "status": "ok",
            "schema": SCHEMA_VERSION,
            "tool": "CMSOpenDataCatalogTool",
            "process": match.get("key", self.process),
            "primary_dataset": match.get("primary_dataset"),
            "dataset": match.get("dataset"),
            "dataset_type": match.get("dataset_type", "unknown"),
            "year": requested_year,
            "data_tier": match.get("data_tier", self.data_tier or DEFAULT_DATA_TIER),
            "record_id": match.get("record_id"),
            "source": match.get("source"),
            "collections": match.get("collections", []),
            "n_files": len(selected_files),
            "total_files_available": len(catalog_files),
            "files": selected_files,
            "notes": match.get("notes"),
        }

        try:
            with open(output_abs, "w", encoding="utf-8") as handle:
                json.dump(manifest, handle, indent=2, ensure_ascii=False)
        except Exception as exc:
            return self.format_error(
                error="Write Error",
                reason=str(exc),
                context=f"path={output_abs}",
                suggestion="Check write permissions in base_directory"
            )

        result = {
            "status": "ok",
            "schema": SCHEMA_VERSION,
            "process": manifest["process"],
            "dataset": manifest["dataset"],
            "dataset_type": manifest["dataset_type"],
            "year": manifest["year"],
            "data_tier": manifest["data_tier"],
            "record_id": manifest["record_id"],
            "manifest_path": os.path.relpath(output_abs, self.base_directory),
            "n_files": manifest["n_files"],
            "total_files_available": manifest["total_files_available"],
            "preview_files": selected_files[:3],
        }
        return json.dumps(result, separators=(",", ":"), ensure_ascii=False)
