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
