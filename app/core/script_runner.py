"""Small hansl-inspired runner. Expressions are parsed, never eval'd.

    series ly = log(gdp)        summary ly cons
    ols ly const cons           arima 1 1 0 ; ly
    forecast 8                  plot ly
"""
import ast
import operator
import pandas as pd
from . import data_io, estimators, forecasting

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}
FUNCS = {"log": data_io.log, "diff": data_io.diff,
         "growth": data_io.growth, "lag": data_io.lag}


class ScriptError(Exception):
    pass


class ScriptRunner:
    def __init__(self, data: pd.DataFrame):
        self.data, self.last = data.copy(), None

    def run(self, script: str) -> list:
        """Return (command, output) pairs; stop at the first error."""
        out = []
        for number, raw in enumerate(script.splitlines(), 1):
            line = raw.split("#")[0].strip()
            if line:
                try:
                    out.append((line, self._command(line)))
                except Exception as exc:
                    raise ScriptError(f"Line {number} ({line}): {exc}") from exc
        return out

    def _command(self, line: str):
        cmd, _, rest = line.partition(" ")
        if cmd == "series" or "=" in line:
            name, sep, expr = (rest if cmd == "series" else line).partition("=")
            name = name.strip()
            if not sep or not name.isidentifier() or name == "const":
                raise ValueError("Use: series name = expression")
            self.data[name] = self._value(ast.parse(expr.strip(), mode="eval").body)
            return f"Created {name}"
        args = rest.split()
        if cmd == "summary":
            return data_io.describe(self._columns(args or list(self.data)))
        if cmd == "plot" and args:
            return {"plot": self._columns(args)}  # the UI draws this
        if cmd == "ols" and len(args) >= 2:
            x = [a for a in args[1:] if a not in ("const", "0")]
            self._columns([args[0], *x])
            self.last = estimators.ols(self.data, args[0], x,
                                       len(x) < len(args) - 1)
            return self.last
        if cmd == "arima":
            order, sep, name = rest.partition(";")
            parts = tuple(int(v) for v in order.split())
            if not sep or len(parts) != 3:
                raise ValueError("Use: arima p d q ; series")
            self._columns([name.strip()])
            self.last = estimators.arima(self.data, name.strip(), parts)
            return self.last
        if cmd == "forecast":
            if self.last is None:
                raise ValueError("Estimate a model first.")
            if self.last["model"] == "ARIMA":
                return forecasting.forecast_ts(self.last, int(args[0]) if args else 8)
            if args:
                raise ValueError("OLS forecast here is in-sample only; omit the horizon.")
            return forecasting.forecast_ols(self.last)
        raise ValueError(f"Unknown or incomplete command '{cmd}'.")

    def _columns(self, names: list[str]) -> pd.DataFrame:
        missing = [n for n in names if n not in self.data]
        if missing:
            raise ValueError(f"Unknown variable(s): {', '.join(missing)}")
        return self.data[names]

    def _value(self, node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.Name):
            return self._columns([node.id])[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](self._value(node.left), self._value(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](self._value(node.operand))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in FUNCS and node.args and not node.keywords):
            series = self._value(node.args[0])
            extra = [int(self._value(a)) for a in node.args[1:]]
            return FUNCS[node.func.id](series, *extra)
        raise ValueError("Unsupported expression.")