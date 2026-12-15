"""Where everything lives. The repo root is found from this file, so the lab works
from any working directory (mise tasks, the web server, the grader)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(os.environ.get("LAB_ROOT") or Path(__file__).resolve().parents[2])
COURSE = ROOT / "course"
DATASETS = ROOT / "datasets"
WORKSPACE = Path(os.environ.get("LAB_WORKSPACE") or ROOT / "workspace")
STATE = Path(os.environ.get("LAB_STATE") or ROOT / ".lab-state")

# The learner's evolving dbt project and the warehouse it builds into.
PROJECT_NAME = "shopflow"
PROJECT = WORKSPACE / PROJECT_NAME
WAREHOUSE = WORKSPACE / "warehouse" / "shopflow.duckdb"
EXPLORE = WORKSPACE / "explore"

# Pinned versions the course teaches (and lesson 0.3 asks the learner to pin).
DBT_CORE_VERSION = "1.12.8"
DBT_DUCKDB_VERSION = "1.12.0"
PYTHON_VERSION = "3.13"
