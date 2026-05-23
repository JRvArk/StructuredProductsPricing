from __future__ import annotations

import ast
import operator as op

import numpy as np

_ALLOWED_FUNCS = {
    "np": np,
    "exp": np.exp,
    "log": np.log,
    "sqrt": np.sqrt,
    "maximum": np.maximum,
    "minimum": np.minimum,
    "where": np.where,
    "abs": np.abs,
    "clip": np.clip,
}

_ALLOWED_BINOPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.BitAnd: op.and_,  # Bitwise AND (&) for numpy boolean arrays
    ast.BitOr: op.or_,  # Bitwise OR (|) for numpy boolean arrays
}

_ALLOWED_CMPOPS = {
    ast.Gt: op.gt,
    ast.GtE: op.ge,
    ast.Lt: op.lt,
    ast.LtE: op.le,
    ast.Eq: op.eq,
    ast.NotEq: op.ne,
}

_ALLOWED_BOOL = {ast.And: np.logical_and, ast.Or: np.logical_or}


class SafeEvaluator(ast.NodeVisitor):
    """
    Safe evaluator for arithmetic / boolean numpy expressions.
    Allowed names must be passed in 'env'. No attribute access besides 'np'.
    """

    def __init__(self, expr: str, env: dict):
        self.expr = expr
        self.env = {**_ALLOWED_FUNCS, **env}

    def eval(self):
        tree = ast.parse(self.expr, mode="eval")
        return self.visit(tree.body)

    # ---- Nodes ----
    def visit_Name(self, node: ast.Name):
        if node.id not in self.env:
            raise ValueError(f"Unknown name '{node.id}' in expression: {self.expr}")
        return self.env[node.id]

    def visit_Constant(self, node: ast.Constant):
        return node.value

    def visit_BinOp(self, node: ast.BinOp):
        left = self.visit(node.left)
        right = self.visit(node.right)
        op_type = type(node.op)
        if op_type not in _ALLOWED_BINOPS:
            raise ValueError(f"Operator not allowed: {op_type}")
        return _ALLOWED_BINOPS[op_type](left, right)

    def visit_UnaryOp(self, node: ast.UnaryOp):
        operand = self.visit(node.operand)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
        if isinstance(node.op, ast.Invert):  # Bitwise NOT (~)
            return ~operand
        if isinstance(node.op, ast.Not):  # Logical NOT
            return np.logical_not(operand)
        raise ValueError("Unary operator not allowed")

    def visit_Compare(self, node: ast.Compare):
        left = self.visit(node.left)
        result = True
        for op_node, comparator in zip(node.ops, node.comparators):
            right = self.visit(comparator)
            op_type = type(op_node)
            if op_type not in _ALLOWED_CMPOPS:
                raise ValueError(f"Comparator not allowed: {op_type}")
            result = _ALLOWED_CMPOPS[op_type](left, right)
            left = right
        return result

    def visit_BoolOp(self, node: ast.BoolOp):
        vals = [self.visit(v) for v in node.values]
        op_type = type(node.op)
        if op_type not in _ALLOWED_BOOL:
            raise ValueError("Bool operator not allowed")
        res = vals[0]
        for v in vals[1:]:
            res = _ALLOWED_BOOL[op_type](res, v)
        return res

    def visit_Call(self, node: ast.Call):
        # Allow call of whitelisted functions in _ALLOWED_FUNCS (np.* or listed)
        if isinstance(node.func, ast.Attribute):
            base = self.visit(node.func.value)
            if base is not np:
                raise ValueError("Only 'np' attribute calls are allowed")
            func = getattr(base, node.func.attr, None)
            if func not in _ALLOWED_FUNCS.values():
                raise ValueError(f"np.{node.func.attr} not permitted")
        else:
            func = self.visit(node.func)
            if func not in _ALLOWED_FUNCS.values():
                raise ValueError("Function not allowed")
        args = [self.visit(a) for a in node.args]
        kwargs = {kw.arg: self.visit(kw.value) for kw in node.keywords}
        return func(*args, **kwargs)

    def visit_Attribute(self, node: ast.Attribute):
        # only allow np.<func>
        if isinstance(node.value, ast.Name) and node.value.id == "np":
            return getattr(np, node.attr)
        raise ValueError("Attribute access not allowed")

    def generic_visit(self, node):
        # Ban all other nodes
        raise ValueError(f"Unsupported expression node: {type(node).__name__}")


def safe_eval(expr: str, env: dict):
    return SafeEvaluator(expr, env).eval()
