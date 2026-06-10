from __future__ import annotations

import ast
import operator
import re
from collections import Counter
from typing import Any

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return _ALLOWED_BINOPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
        return _ALLOWED_UNARY[type(node.op)](_eval(node.operand))
    raise ValueError("Unsupported calculator expression")


def calculator(arguments: dict[str, Any]) -> dict[str, Any]:
    expression = str(arguments.get("expression", "")).strip()
    if not expression or len(expression) > 150:
        raise ValueError("Provide a calculator expression with at most 150 characters")
    result = _eval(ast.parse(expression, mode="eval").body)
    return {"expression": expression, "result": int(result) if result.is_integer() else result}


def summarize_text(arguments: dict[str, Any]) -> dict[str, Any]:
    text = str(arguments.get("text", "")).strip()
    max_chars = int(arguments.get("max_chars", 180))
    if not text:
        raise ValueError("Provide text to summarize")
    max_chars = min(max(max_chars, 40), 500)
    summary = text if len(text) <= max_chars else text[: max_chars - 3].rstrip() + "..."
    return {"summary": summary, "original_characters": len(text)}


def extract_keywords(arguments: dict[str, Any]) -> dict[str, Any]:
    text = str(arguments.get("text", "")).lower()
    limit = min(max(int(arguments.get("limit", 5)), 1), 20)
    words = re.findall(r"[a-z][a-z0-9_-]{2,}", text)
    stop = {"the", "and", "for", "with", "this", "that", "from", "into", "using", "are", "was", "were", "has", "have"}
    keywords = [word for word, _ in Counter(word for word in words if word not in stop).most_common(limit)]
    return {"keywords": keywords, "count": len(keywords)}


def gateway_health(_: dict[str, Any]) -> dict[str, Any]:
    return {"status": "ok", "component": "enterprise-mcp-gateway"}


BUILTIN_HANDLERS = {
    "calculator": calculator,
    "summarize_text": summarize_text,
    "extract_keywords": extract_keywords,
    "gateway_health": gateway_health,
}

BUILTIN_TOOL_METADATA = [
    {"name": "calculator", "description": "Safely evaluate arithmetic expressions.", "allowed_roles": ["admin", "developer"], "rate_limit": 30},
    {"name": "summarize_text", "description": "Create a concise extractive summary of supplied text.", "allowed_roles": ["admin", "developer", "viewer"], "rate_limit": 60},
    {"name": "extract_keywords", "description": "Extract frequent keywords from supplied text.", "allowed_roles": ["admin", "developer", "viewer"], "rate_limit": 60},
    {"name": "gateway_health", "description": "Return health information for the MCP gateway.", "allowed_roles": ["admin", "developer", "viewer"], "rate_limit": 120},
]
