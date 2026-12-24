# src/pdf_summarizer/domain/services/calculation_checker.py

"""Recompute the equalities written in a calculation: language models can miscount."""

import ast
import math
import operator
import re
from collections.abc import Callable

_NUMERIC = re.compile(r"^([\d\s.,()+\-*/×÷·−^]*\d[\d\s.,()+\-*/×÷·−^]*?)\s*([^\d\s()=]*)$")
_AMBIGUOUS = re.compile(r"\d,\d{3}(?!\d)")  # 1,000 is a thousand in English, one in French
_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def find_wrong_equality(text: str) -> str | None:
    """Return the first equality whose two sides differ. What cannot be read is accepted."""
    parts = re.split(r"([=≈])", text)

    for index in range(0, len(parts) - 2, 2):
        left, right = _value(parts[index]), _value(parts[index + 2])

        if left is None or right is None:
            continue

        if not _agree(left, right, 0.05 if parts[index + 1] == "≈" else 0.01):
            return "".join(parts[index : index + 3]).strip()

    return None


def _agree(left: tuple[float, str], right: tuple[float, str], tolerance: float) -> bool:
    (first, first_unit), (second, second_unit) = left, right

    if math.isclose(first, second, rel_tol=tolerance, abs_tol=1e-9):
        return True

    if first_unit == second_unit:
        return False

    if first_unit and second_unit:
        return True  # A conversion between two units: not checked.

    if first == 0 or second == 0:
        return False

    # "524288 / 0.1 = 5.2 Mbit/s": the unit may hide a power of ten (or a percentage).
    exponent = math.log10(abs(first / second))
    return first * second > 0 and abs(exponent - round(exponent)) < math.log10(1 + tolerance)


def _value(text: str) -> tuple[float, str] | None:
    match = _NUMERIC.match(text.strip())

    if match is None or _AMBIGUOUS.search(match[1]):
        return None

    expression = re.sub(r"\s", "", match[1]).replace(",", ".")
    for symbol, replacement in (("×", "*"), ("·", "*"), ("÷", "/"), ("−", "-"), ("^", "**")):
        expression = expression.replace(symbol, replacement)

    try:
        return _evaluate(ast.parse(expression, mode="eval").body), match[2]
    except (SyntaxError, ValueError, ArithmeticError):
        return None


def _evaluate(node: ast.expr) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return float(node.value)

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_evaluate(node.operand)

    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        result = _OPERATORS[type(node.op)](_evaluate(node.left), _evaluate(node.right))
        if isinstance(result, float) and math.isfinite(result):
            return result

    raise ValueError("Unsupported expression.")
