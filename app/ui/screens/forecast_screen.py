"""Forecasts, accuracy and interval chart."""
import pandas as pd
from core import estimators, forecasting
from ui.screens.data_screen import Page, session
from ui.widgets.plot_canvas import PlotCanvas
from ui.widgets.responsive_box import FieldInput, WrapLabel
from ui.widgets.results_table import ResultsTable


class ForecastScreen(Page):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.add(WrapLabel(text="Horizon (ARIMA) and confidence level (%)"))
        self.horizon = self.add(FieldInput(text="8", input_filter="int"))
        self.level = self.add(FieldInput(text="95", input_filter="float"))
        self.button("Run forecast", self.run)
        self.add(self.status)
        self.chart = self.add(PlotCanvas())
        self.scores = self.add(ResultsTable())
        self.table = self.add(ResultsTable())

    def run(self):
        result = session["result"]
        if not result or result["model"] not in ("OLS", "ARIMA"):
            raise ValueError("Estimate an OLS or ARIMA model first.")
        level = float(self.level.text) / 100
        data, y = self.data(), result["_target"]
        if result["model"] == "OLS":
            frame = forecasting.forecast_ols(result, level=level)
            actual = data.loc[frame.index, y]
            predicted, label = frame["mean"], "In-sample fit"
        else:
            steps = int(self.horizon.text)
            series = estimators.series_block(data, [y])[y]
            frame = forecasting.forecast_ts(result, steps, level)
            frame.index = range(len(series), len(series) + steps)
            actual = series
            try:  # refit without the last observations to score the model
                train = estimators.arima(series.iloc[:-steps].to_frame(), y, result["order"])
                predicted = forecasting.forecast_ts(train, steps)["mean"]
                holdout, label = series.iloc[-steps:], "Holdout"
            except ValueError:
                predicted, label = None, "Sample too short for a holdout"
        bands = [(frame.index, frame["lower"], frame["upper"])]
        if result["model"] == "ARIMA":  # inner 50% band makes the fan
            inner = forecasting.forecast_ts(result, steps, 0.5)
            bands.append((frame.index, inner["lower"], inner["upper"]))
        self.chart.plot({"actual": actual, "forecast": frame["mean"]}, bands)
        self.table.show(["row", "mean", "lower", "upper"],
                        [list(row) for row in frame.itertuples()])
        self.scores.clear_widgets()
        self.scores.height = 0
        if predicted is not None:
            truth = actual if result["model"] == "OLS" else holdout
            scores = forecasting.metrics(truth.to_numpy(), pd.Series(predicted).to_numpy())
            self.scores.show(["metric", label], [list(i) for i in scores.items()])
        self.status.text = label