"""Script editor and console."""
import pandas as pd
from core.script_runner import ScriptRunner
from ui import theme
from ui.screens.data_screen import Page, session
from ui.widgets.plot_canvas import PlotCanvas
from ui.widgets.responsive_box import FieldInput, WrapLabel


class ScriptScreen(Page):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.editor = self.add(FieldInput(multiline=True, font_name=theme.MONO,
                                          hint_text="summary"))
        self.editor.unbind(minimum_height=self.editor._grow)
        self.editor.height = theme.dp(200)  # fixed; text scrolls inside
        self.button("Run script", self.run)
        self.add(self.status)
        self.chart = self.add(PlotCanvas())
        self.console = self.add(WrapLabel(font_name=theme.MONO, font_size=theme.SMALL))

    def run(self):
        self.console.text = ""
        runner = ScriptRunner(self.data())
        lines = []
        for command, output in runner.run(self.editor.text):
            if isinstance(output, dict) and "plot" in output:
                frame = output["plot"]
                self.chart.plot({c: frame[c] for c in frame})
                output = "Plotted."
            elif isinstance(output, dict) and "model" in output:
                output = pd.Series(output["params"]).to_string()
            elif isinstance(output, dict):
                output = pd.DataFrame(output).T.to_string()
            lines.append(f"> {command}\n{output}")
        session["data"] = runner.data
        self.console.text = "\n\n".join(lines)[-4000:]