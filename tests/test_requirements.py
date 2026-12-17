"""Guard against the bug that failed CI twice: code imports a library that requirements.txt lacks.

CI and Docker install only requirements.txt, so a package that works on a developer's laptop
because it happens to be installed there breaks the build. These checks read the code and the
file, and need nothing installed.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE_DIRS = ["src", "dashboard", "api"]
LOCAL = {"src", "dashboard", "api", "tests"}

# import name -> package name, when they differ
IMPORT_TO_PACKAGE = {"sklearn": "scikit-learn"}
# imported directly, but installed together with another requirement
INSTALLED_WITH = {"pydantic": "fastapi", "starlette": "fastapi"}
# optional features: the code imports them lazily and works without them
OPTIONAL = {"anthropic"}
# a saved model only loads reliably with the library version that trained it
MUST_BE_PINNED = {"numpy", "pandas", "scipy", "scikit-learn", "xgboost", "joblib"}


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_requirements() -> dict:
    """{normalized package name: the version part of its line, for example '==1.5.0'}"""
    found = {}
    for raw in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?\s*(.*)$", line)
        if match:
            found[normalize(match.group(1))] = match.group(2).strip()
    return found


def third_party_imports() -> dict:
    """{top-level module name: [files that import it]} for libraries that are not part of Python."""
    found = {}
    for folder in CODE_DIRS:
        for path in sorted((ROOT / folder).rglob("*.py")) if (ROOT / folder).exists() else []:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module]
                else:
                    continue
                for name in names:
                    top = name.split(".")[0]
                    if top in sys.stdlib_module_names or top in LOCAL or top in OPTIONAL:
                        continue
                    found.setdefault(top, set()).add(str(path.relative_to(ROOT)))
    return {module: sorted(files) for module, files in found.items()}


def test_every_library_the_code_imports_is_in_requirements():
    required = read_requirements()
    missing = []
    for module, files in third_party_imports().items():
        package = normalize(IMPORT_TO_PACKAGE.get(module, module))
        provider = normalize(INSTALLED_WITH.get(module, package))
        if package not in required and provider not in required:
            missing.append(f"{package} (imported in {', '.join(files[:2])})")
    assert not missing, "Add to requirements.txt: " + "; ".join(missing)


def test_requirements_file_is_plain_utf8():
    data = (ROOT / "requirements.txt").read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf"), "the file starts with a BOM; save it as UTF-8 without BOM"
    assert b"\x00" not in data, "the file looks like UTF-16 (PowerShell's > operator does this); re-save as UTF-8"
    data.decode("utf-8")


def test_libraries_that_decide_whether_the_saved_model_loads_are_pinned():
    required = read_requirements()
    unpinned = [name for name in sorted(MUST_BE_PINNED)
                if name in required and not required[name].startswith("==")]
    assert not unpinned, "Pin with == (copy the versions from pip freeze): " + ", ".join(unpinned)


def test_no_package_is_listed_twice():
    seen, duplicates = set(), []
    for raw in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        match = re.match(r"^([A-Za-z0-9_.\-]+)", line) if line and not line.startswith("-") else None
        if match:
            name = normalize(match.group(1))
            if name in seen:
                duplicates.append(name)
            seen.add(name)
    assert not duplicates, "Listed twice: " + ", ".join(sorted(set(duplicates)))