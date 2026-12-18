"""Run dbt with the settings from .env, for example: python src/run_dbt.py build"""
import subprocess
import sys
from pathlib import Path

from db import ROOT

dbt = Path(sys.executable).with_name("dbt.exe" if sys.platform == "win32" else "dbt")
project = str(ROOT / "dbt")
args = sys.argv[1:] or ["build"]
raise SystemExit(subprocess.call([str(dbt), *args, "--project-dir", project, "--profiles-dir", project]))
