"""Data screen, plus the page base class and shared session."""
from kivy.core.clipboard import Clipboard
from kivy.uix.screenmanager import Screen
from core import data_io, storage
from ui import theme
from ui.widgets.responsive_box import (FieldInput, ResponsiveButton, ResponsiveGrid,
                                       ScrollContainer, StyledSpinner, WrapLabel)
from ui.widgets.results_table import ResultsTable

session = {"data": None, "result": None}


class Page(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.page = ScrollContainer()
        self.add_widget(self.page)
        self.status = WrapLabel(color=theme.rgb(theme.ACCENT))

    def add(self, widget):
        return self.page.add_item(widget)

    def button(self, text, action):
        button = self.add(ResponsiveButton(text=text))
        button.bind(on_release=lambda *_: self.guard(action))
        return button

    def spinner(self, text, values=()):
        return self.add(StyledSpinner(text=text, values=values,
                                size_hint_y=None, height=theme.dp(48)))

    def guard(self, action):
        """Show expected errors in place instead of a crash popup."""
        try:
            self.status.color = theme.rgb(theme.ACCENT)
            self.status.text = ""
            action()
        except Exception as exc:
            self.status.color = theme.rgb(theme.ERROR)
            self.status.text = str(exc)

    def data(self):
        if session["data"] is None:
            raise ValueError("Load a dataset on the Data tab first.")
        return session["data"]

    def columns(self):
        return [] if session["data"] is None else list(session["data"])


class DataScreen(Page):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.path = self.add(FieldInput(hint_text="Path to a CSV file"))
        self.button("Load CSV", lambda: self.load(data_io.load_csv(self.path.text.strip())))
        self.button("Load sample data", lambda: self.load(data_io.load_sample()))
        self.files = self.spinner("Choose a saved file")
        self.button("Import selected file", self.import_file)
        self.button("Paste CSV from clipboard",
                    lambda: self.load(data_io.load_csv_text(Clipboard.paste())))
        self.filename = self.add(FieldInput(text="dataset.csv", hint_text="File name"))
        self.button("Export CSV file", self.export)
        self.button("Copy CSV to clipboard", self.copy)
        self.add(self.status)
        self.variable = self.spinner("Choose variable")
        self.transform = self.spinner("log", ("log", "diff", "growth", "lag"))
        self.button("Create variable", self.apply)
        self.table = self.add(ResultsTable())

    def load(self, data):
        session.update(data=data, result=None)
        self.variable.text = list(data)[0]
        self.refresh()
        self.status.text = f"Loaded {len(data)} rows."

    def apply(self):
        data, name, kind = self.data(), self.variable.text, self.transform.text
        if name not in data:
            raise ValueError("Choose a variable.")
        data[f"{kind}_{name}"] = getattr(data_io, kind)(data[name])
        self.refresh()
        self.status.text = f"Created {kind}_{name}."

    def import_file(self):
        name = self.files.text
        if name not in self.files.values:
            raise ValueError("Choose a saved file first.")
        self.load(data_io.load_csv(storage.export_dir() / name))

    def export(self):
        path = data_io.export_csv(self.data(), storage.export_dir(), self.filename.text)
        self.files.values = storage.list_exports()
        self.status.text = f"Saved {len(self.data())} rows to {path}"

    def copy(self):
        Clipboard.copy(data_io.to_csv_text(self.data()))
        self.status.text = "CSV copied to the clipboard."

    def refresh(self):
        self.variable.values = self.columns()
        stats = data_io.describe(session["data"])
        keys = ["count", "mean", "std", "min", "max", "missing"]
        self.table.show(["variable", *keys],
                        [[n, *(s[k] for k in keys)] for n, s in stats.items()])

    def on_pre_enter(self, *_):
        self.files.values = storage.list_exports()
        if session["data"] is not None:
            self.guard(self.refresh)