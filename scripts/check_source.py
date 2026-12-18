"""Validate syntax without importing Lucy or running the project."""
import ast
from pathlib import Path
import subprocess
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("core", "learning", "intelligence", "interfaces", "tests", "tools", "scripts")
files = [ROOT / name for name in ("brain.py", "lucy.py", "scheduler.py")]
for directory in SOURCE_DIRS:
    files.extend(sorted((ROOT / directory).rglob("*.py")))
failures = []
for path in files:
    try:
        compile(path.read_bytes(), str(path.relative_to(ROOT)), "exec", ast.PyCF_ONLY_AST)
    except (SyntaxError, OSError) as exc:
        failures.append(f"{path.relative_to(ROOT)}: {type(exc).__name__} {getattr(exc, 'lineno', '')}")
if shutil.which("bash"):
    result = subprocess.run(["bash", "-n", str(ROOT / "start-lucy.sh")], capture_output=True, text=True)
    if result.returncode:
        failures.append("start-lucy.sh: Bash syntax validation failed.")
else:
    print("Shell syntax: skipped (Bash unavailable).")
if failures:
    print("\n".join(failures))
    sys.exit(1)
print(f"PASS: {len(files)} Python files parsed; source modules were not executed.")
