from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_framework_gates_pass():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate-framework.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr + result.stdout


def test_optimized_python_cannot_disable_the_documentation_gate(tmp_path):
    import shutil
    inputs = ("scripts/validate-framework.py", "docs/METRIC_CATALOG.md",
              "docs/ANALYTICS_QUALITY_FRAMEWORK.md", "src/martQueries.ts", "src/App.tsx")
    for name in inputs:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    target = tmp_path / "public/data/mart-manifest.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"marts": {}}', encoding="utf-8")
    result = subprocess.run([sys.executable, "-O", "scripts/validate-framework.py"],
                            cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode != 0
    assert "manifest" in (result.stderr + result.stdout).lower()
