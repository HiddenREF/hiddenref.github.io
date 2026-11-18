from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

scripts = ["build_portfolios.py", "build_nto_beeswarm.py"]

for script in scripts:

    path = ROOT / "scripts" / script

    print()
    print("=" * 60)
    print(f"Running {script}")
    print("=" * 60)

    subprocess.run(
        [sys.executable, str(path)],
        check=True,
        cwd=ROOT,)


print()
print("=" * 60)
print("All website analyses built successfully.")
print("=" * 60)