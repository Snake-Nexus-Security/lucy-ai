import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

ALLOWED = {"core", "learning", "intelligence"}
ROOT_FILES = {"brain.py", "lucy.py", "scheduler.py"}


def inspect_source(filename):
    path = (BASE / filename).resolve()

    if not path.is_relative_to(BASE):
        raise PermissionError("Access outside project denied")

    relative = path.relative_to(BASE)

    if path.suffix != ".py":
        raise PermissionError("Only Python source is permitted")

    if (
        str(relative) not in ROOT_FILES
        and relative.parts[0] not in ALLOWED
    ):
        raise PermissionError("Source path not permitted")

    if not path.is_file():
        raise FileNotFoundError(filename)

    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    return {
        "file": str(relative),
        "lines": len(source.splitlines()),
        "functions": [
            node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef,
                                 ast.AsyncFunctionDef))
        ],
        "classes": [
            node.name for node in tree.body
            if isinstance(node, ast.ClassDef)
        ],
        "imports": [
            ast.unparse(node)
            for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
        ]
    }


def project_map():
    files = [
        BASE / name for name in sorted(ROOT_FILES)
    ]

    for directory in sorted(ALLOWED):
        files.extend(sorted(
            (BASE / directory).rglob("*.py")
        ))

    results = []

    for path in files:
        try:
            results.append(
                inspect_source(str(path.relative_to(BASE)))
            )
        except Exception as error:
            results.append({
                "file": str(path.relative_to(BASE)),
                "error": str(error)
            })

    return results


def read_function(filename, function_name):
    metadata = inspect_source(filename)

    path = BASE / metadata["file"]
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in tree.body:
        if isinstance(node, (
            ast.FunctionDef,
            ast.AsyncFunctionDef
        )) and node.name == function_name:

            return ast.get_source_segment(source, node)

    raise LookupError(
        f"Function {function_name} not found in {filename}"
    )
