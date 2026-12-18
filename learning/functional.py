import ast
import operator

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul
}


def evaluate(node, variables):
    if isinstance(node, ast.Name):
        return variables[node.id]

    if isinstance(node, ast.Constant):
        if type(node.value) in (int, float):
            return node.value

    if isinstance(node, ast.BinOp):
        operation = OPERATORS.get(type(node.op))

        if operation:
            return operation(
                evaluate(node.left, variables),
                evaluate(node.right, variables)
            )

    raise ValueError("Unsupported expression")


def verify_arithmetic(code):
    try:
        if len(code.encode()) > 4096:
            raise ValueError("Source too large")

        tree = ast.parse(code)

        if len(tree.body) != 1:
            raise ValueError("Expected exactly one function")

        function = tree.body[0]

        if not isinstance(function, ast.FunctionDef):
            raise ValueError("Expected a function")

        if function.name != "add":
            raise ValueError("Expected function named add")

        if (
            len(function.args.args) != 2
            or function.args.posonlyargs
            or function.args.kwonlyargs
            or function.args.vararg
            or function.args.kwarg
            or function.args.defaults
            or function.decorator_list
        ):
            raise ValueError("Expected two ordinary arguments")

        if len(function.body) != 1:
            raise ValueError("Expected one return statement")

        statement = function.body[0]

        if not isinstance(statement, ast.Return):
            raise ValueError("Missing return statement")

        names = [arg.arg for arg in function.args.args]

        cases = [
            (2, 3),
            (-10, 5),
            (0, 0),
            (1000, 2000),
            (-8, -12),
            (1.5, 2.5),
            (999999, 1),
            (42, -42)
        ]

        results = []

        for a, b in cases:
            actual = evaluate(
                statement.value,
                dict(zip(names, (a, b)))
            )

            expected = a + b

            results.append({
                "input": [a, b],
                "expected": expected,
                "actual": actual,
                "passed": actual == expected
            })

        return {
            "passed": all(r["passed"] for r in results),
            "tests": results,
            "verification": "restricted arithmetic evaluation"
        }

    except Exception as error:
        return {
            "passed": False,
            "diagnostics": str(error)
        }


if __name__ == "__main__":
    examples = [
        "def add(a, b):\n    return a + b",
        "def add(a, b):\n    return a - b",
        "def add(a, b):\n    return 5"
    ]

    for code in examples:
        result = verify_arithmetic(code)
        print("\n[SOURCE]", code)
        print("[PASSED]", result["passed"])

        tests = result.get("tests", [])
        passed = sum(t["passed"] for t in tests)

        print("[TESTS]", passed, "/", len(tests))
