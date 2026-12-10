"""Launch the integrated API with the OCR and Voice namespace modules available."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

backend_root = Path(__file__).resolve().parent
repo_root = backend_root.parent
module_roots = [backend_root, repo_root / "OCR_Mapping", repo_root / "Voice"]

environment = os.environ.copy()
existing_pythonpath = environment.get("PYTHONPATH")
pythonpath = [str(path) for path in module_roots]
if existing_pythonpath:
    pythonpath.append(existing_pythonpath)
environment["PYTHONPATH"] = os.pathsep.join(pythonpath)

subprocess.run(
    [sys.executable, "-m", "uvicorn", "app.main:app", *sys.argv[1:]],
    cwd=backend_root,
    env=environment,
    check=True,
)
