import ast
from typing import Any

DANGEROUS_CALLS = {"eval", "exec", "compile", "__import__"}


def analyze_python_code(code: str) -> dict[str, Any]:
    """Perform AST-based static quality and safety analysis on Python submissions."""
    lines = [line for line in code.splitlines() if line.strip()]
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return {
            "valid_syntax": False,
            "error": f"SyntaxError at line {exc.lineno}: {exc.msg}",
            "non_blank_lines": len(lines),
            "quality_score": 0,
        }

    functions = 0
    classes = 0
    branches = 1
    docstrings = 0
    flagged_calls: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions += 1
            if ast.get_docstring(node):
                docstrings += 1
        elif isinstance(node, ast.ClassDef):
            classes += 1
            if ast.get_docstring(node):
                docstrings += 1
        elif isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.ExceptHandler)):
            branches += 1
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in DANGEROUS_CALLS:
            flagged_calls.append(node.func.id)

    score = 100
    if flagged_calls:
        score -= 35
    if branches > 12:
        score -= 15
    if functions > 0 and docstrings == 0:
        score -= 10
    if len(lines) > 120:
        score -= 10

    return {
        "valid_syntax": True,
        "non_blank_lines": len(lines),
        "functions": functions,
        "classes": classes,
        "cyclomatic_complexity_est": branches,
        "docstrings": docstrings,
        "flagged_calls": sorted(set(flagged_calls)),
        "quality_score": max(0, score),
    }
