"""Model specification, estimates and diagnostics."""
from core import diagnostics, estimators
from ui import theme
from ui.screens.data_screen import Page, session
from ui.widgets.responsive_box import Chip, FieldInput, ResponsiveGrid, WrapLabel
from ui.widgets.results_table import ResultsTable


class ModelScreen(Page):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.kind = self.spinner("OLS", ("OLS", "ARIMA", "Logit"))
        self.dependent = self.spinner("Dependent variable")
        self.add(WrapLabel(text="Independent variables (OLS and Logit)"))
        self.choices = self.add(ResponsiveGrid(max_cols=2, min_col_width=150))
        self.order = self.add(FieldInput(text="1,0,0", hint_text="ARIMA p,d,q"))
        self.button("Estimate model", self.estimate)
        self.add(self.status)
        self.table = self.add(ResultsTable())
        self.checks = self.add(ResultsTable())

    def on_pre_enter(self, *_):
        names = self.columns()
        selected = self.selected()
        self.dependent.values = names
        if self.dependent.text not in names:
            self.dependent.text = "Dependent variable"
        self.choices.clear_widgets()
        for name in names:
            self.choices.add_widget(Chip(
                text=name, state="down" if name in selected else "normal",
                size_hint_y=None, height=theme.dp(48), shorten=True,
                text_size=(theme.dp(140), None), halign="center"))

    def selected(self):
        return [b.text for b in reversed(self.choices.children) if b.state == "down"]

    def estimate(self):
        session["result"] = None
        self.table.clear_widgets()
        self.checks.clear_widgets()
        self.table.height = self.checks.height = 0
        data, y, kind = self.data(), self.dependent.text, self.kind.text
        x = [n for n in self.selected() if n != y]
        if y not in data:
            raise ValueError("Choose a dependent variable.")
        if kind == "ARIMA":
            order = tuple(int(v) for v in self.order.text.split(","))
            if len(order) != 3:
                raise ValueError("Enter the order as p,d,q.")
            result = estimators.arima(data, y, order)
        else:
            if not x:
                raise ValueError("Select at least one independent variable.")
            fit = estimators.ols if kind == "OLS" else estimators.binary
            result = fit(data, y, x)
        session["result"] = {**result, "_target": y}
        se, p = result.get("std_errors", {}), result.get("p_values", {})
        self.table.show(["term", "estimate", "std error", "p-value"],
                        [[n, v, se.get(n, "-"), p.get(n, "-")]
                         for n, v in result["params"].items()])
        self.status.text = f"{kind}: {result['nobs']} observations."
        if kind == "OLS":
            self.diagnose(result, data, x)

    def diagnose(self, result, data, x):
        tests = {
            "Durbin-Watson": lambda: diagnostics.durbin_watson(result["_resid"]),
            "Breusch-Pagan p": lambda: diagnostics.breusch_pagan(result)["p_value"],
            "Jarque-Bera p": lambda: diagnostics.jarque_bera(result["_resid"])["p_value"],
            "Max VIF": lambda: max(diagnostics.vif(data, x).values()),
        }
        rows = [["R-squared", result["r_squared"]]]
        for name, test in tests.items():
            try:
                rows.append([name, test()])
            except Exception as exc:
                rows.append([name, f"unavailable: {exc}"])
        self.checks.show(["check", "value"], rows)