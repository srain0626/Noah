"""Shared schema constructors and CGSP-1.1 / CDGP-1.0 validators re-exported from cad.cadpilot.common."""

from __future__ import annotations

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from cad.cadpilot.common import (  # noqa: E402, F401
    ALLOWED_PLANE_KEYWORDS,
    ALLOWED_SPATIAL_KINDS,
    ALLOWED_TOOL_PATH_MARKERS,
    ALLOWED_VERIFY_KINDS,
    ALLOWED_ZONES,
    CANONICAL_OPERATION_MODES,
    CANONICAL_PARAM_LABELS,
    TOOL_PATHS,
    make_op,
    make_recipe,
    make_step,
    validate_recipe,
)
