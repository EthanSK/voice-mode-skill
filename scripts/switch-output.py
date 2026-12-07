#!/usr/bin/env python3
"""Compatibility entry point for installed H Chat versions using the old path.

Speaker implementation and configuration belong to the sibling Switch Audio
Output skill. Keep this forwarder until those installed callers migrate.
"""
from pathlib import Path
import json
import runpy
import sys

owner = Path(__file__).resolve().parents[2] / "switch-audio-output" / "scripts" / "switch-output.py"
if not owner.is_file():
    print(json.dumps({"status": "failed", "errors": ["Optional Switch Audio Output skill is not installed; no audio action attempted"]}))
    sys.exit(1)
runpy.run_path(str(owner), run_name="__main__")
