"""Wrapper script to run example_usage as a module"""

import subprocess
import sys
from pathlib import Path

# Get the parent directory
parent_dir = Path(__file__).parent.parent

# Run as a module
result = subprocess.run(
    [sys.executable, "-m", "situation.example_usage"],
    cwd=parent_dir,
    capture_output=False
)

sys.exit(result.returncode)
