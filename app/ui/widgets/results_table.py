"""Table that scrolls both ways and sizes columns to their text."""
from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from ui import theme

MAX_ROWS = 100


def fmt(value) -> str:
    return f"{value:.5g}" if isinstance(value, float) else str(value)


class Cell(Label):
    def __init__(self, fill, **kwargs):
        super().__init__(size_hint=(None, None), font_name=theme.MONO,
                         font_size=theme.SMALL, valign="middle", **kwargs)
        with self.canvas.before:
            Color(*theme.rgb(fill))
            back = Rectangle()
        self.bind(pos=lambda _, p: setattr(back, "pos", p),
                  size=lambda _, s: (setattr(back, "size", s),
                                     setattr(self, "text_size", s)))


class ResultsTable(ScrollView):
    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=0, bar_width=dp(4),
                         scroll_type=["bars", "content"], **kwargs)

    def show(self, headers, rows):
        self.clear_widgets()
        table = [[fmt(v) for v in row] for row in [headers, *rows[:MAX_ROWS]]]
        if len(rows) > MAX_ROWS:
            table.append([f"first {MAX_ROWS}"] + [""] * (len(headers) - 1))
        widths = []
        for column in zip(*table):
            label = CoreLabel(font_name=theme.MONO, font_size=theme.SMALL)
            widths.append(max(label.get_extents(t)[0] for t in column) + dp(20))
        grid = GridLayout(cols=len(headers), size_hint=(None, None), spacing=dp(1))
        grid.bind(minimum_width=grid.setter("width"),
                  minimum_height=grid.setter("height"))
        for r, row in enumerate(table):
            for c, text in enumerate(row):
                grid.add_widget(Cell(theme.HEADER if r == 0 else theme.SURFACE,
                                     text=text, width=widths[c], height=theme.ROW,
                                     halign="left" if c == 0 else "right",
                                     padding=(dp(8), 0)))
        self.add_widget(grid)
        self.height = min(dp(300), len(table) * (theme.ROW + dp(1)))
        self.scroll_x, self.scroll_y = 0, 1