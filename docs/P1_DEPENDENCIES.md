# P1 dependencies — evidence report

`ml/` Python imports were inspected with an AST scan and import-line review. No tracked `requirements*.txt`, `pyproject.toml`, `setup.py`, `setup.cfg`, `environment.yml`, `poetry.lock`, or `uv.lock` file was found. No new requirements file was created.

Third-party package names observed in tracked `ml/*.py` files:

- `nibabel`
- `numpy`
- `onnxruntime`
- `pandas`
- `Pillow` (imported as `PIL`)
- `pydicom`
- `scikit-learn` (imported as `sklearn`)
- `scipy`
- `torch`
- `torchvision`

Package versions are **not reported** because they are not verified by a tracked requirements/lock file in this repository. Standard-library imports are not listed as dependencies.

Evidence commands used:

```text
python3 - <<'PY'
import ast
from pathlib import Path
# AST scan of ml/*.py for import roots
PY
git ls-files | grep -Ei '(^|/)(requirements[^/]*|pyproject\\.toml|setup\\.cfg|setup\\.py|environment\\.ya?ml|poetry\\.lock|uv\\.lock)$'
```

## Update (30 Nov 2026)

`requirements.txt` (runtime) and `ml/requirements.txt` (training, eval, export) were added in commit `4bf472f`, after the scan above. The scan result describes the repo state at that time.

Versions in both files match the dev venv. `torchvision` and `scikit-learn` are not pinned because their versions were not recorded (training and eval ran on Kaggle). `pip install -r` was NOT RUN.
