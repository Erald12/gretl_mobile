"""Entry screen: type observations into the dataset one row at a time."""
from core import data_io
from ui import theme
from ui.screens.data_screen import Page, session
from ui.widgets.responsive_box import (FieldInput, ResponsiveBox, ResponsiveGrid,
                                       WrapLabel)
from ui.widgets.results_table import ResultsTable

SHOWN_ROWS = 10


class EntryScreen(Page):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.inputs = {}
        self.add(WrapLabel(text="Add a variable, then type one observation per "
                                "row. Leave a box empty for a missing value."))
        self.new_name = self.add(FieldInput(hint_text="New variable name"))
        self.button("Add variable", self.add_variable)
        self.fields = self.add(ResponsiveGrid(max_cols=2, min_col_width=150))
        self.button("Add row", self.add_row)
        self.button("Remove last row", self.remove_row)
        self.add(self.status)
        self.table = self.add(ResultsTable())

    def add_variable(self):
        session["data"] = data_io.add_column(session["data"], self.new_name.text)
        session["result"] = None
        self.new_name.text = ""
        self.rebuild()
        self.show()

    def add_row(self):
        values = {name: box.text for name, box in self.inputs.items()}
        session["data"] = data_io.append_row(self.data(), values)
        session["result"] = None
        for box in self.inputs.values():
            box.text = ""
        self.show()
        first = next(iter(self.inputs.values()), None)
        if first is not None:
            first.focus = True

    def remove_row(self):
        session["data"] = data_io.drop_last_row(self.data())
        session["result"] = None
        self.show()

    def rebuild(self):
        """One labelled box per variable; typed text survives a rebuild."""
        typed = {name: box.text for name, box in self.inputs.items()}
        self.fields.clear_widgets()
        self.inputs = {}
        for name in self.columns():
            cell = ResponsiveBox(padding=0, spacing=theme.dp(4))
            cell.add_widget(WrapLabel(text=name, font_size=theme.SMALL))
            box = FieldInput(text=typed.get(name, ""))
            cell.add_widget(box)
            self.inputs[name] = box
            self.fields.add_widget(cell)

    def show(self):
        data = session["data"]
        if data is None:
            return
        tail = data.tail(SHOWN_ROWS)
        self.table.show(["row", *data.columns],
                        [[i + 1, *row] for i, row in zip(tail.index, tail.to_numpy())])
        self.status.text = f"{len(data)} rows, {len(data.columns)} variables."

    def on_pre_enter(self, *_):
        self.guard(self.rebuild)
        if session["data"] is not None:
            self.guard(self.show)
