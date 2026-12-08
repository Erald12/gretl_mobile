"""Responsive containers for narrow, tall phone screens.

Rule: anything placed in these containers needs size_hint_y=None and an
explicit (or bound) height. The widgets in this module already do that.
"""
from kivy.animation import Animation
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.textinput import TextInput
from ui import theme

TOUCH = 48  # minimum touch target, in dp


class ResponsiveBox(BoxLayout):
    """Vertical stack whose height follows its children."""

    def __init__(self, **kwargs):
        kwargs.setdefault("orientation", "vertical")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("padding", dp(16))
        kwargs.setdefault("spacing", dp(12))
        super().__init__(**kwargs)
        self.bind(minimum_height=self.setter("height"))


class ResponsiveGrid(GridLayout):
    """Grid that drops columns when they would be narrower than min_col_width."""

    def __init__(self, max_cols=2, min_col_width=160, **kwargs):
        self.max_cols = max_cols
        self.min_col_width = min_col_width  # dp
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("spacing", dp(8))
        super().__init__(cols=1, **kwargs)
        self.bind(minimum_height=self.setter("height"),
                  width=self._fit, padding=self._fit, spacing=self._fit)

    def _fit(self, *_):
        gap = self.spacing[0]
        usable = self.width - self.padding[0] - self.padding[2]
        fits = int((usable + gap) // (dp(self.min_col_width) + gap))
        self.cols = max(1, min(self.max_cols, fits))


class ScrollContainer(ScrollView):
    """Vertically scrolling page. Add widgets with add_item()."""

    def __init__(self, **kwargs):
        kwargs.setdefault("do_scroll_x", False)
        kwargs.setdefault("bar_width", dp(4))
        super().__init__(**kwargs)
        self.content = ResponsiveBox()
        self.add_widget(self.content)

    def add_item(self, widget):
        self.content.add_widget(widget)
        return widget


class WrapLabel(Label):
    """Label that wraps to its width and grows to fit its text."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("font_size", sp(15))
        kwargs.setdefault("halign", "left")
        super().__init__(**kwargs)
        self.bind(width=lambda w, width: setattr(w, "text_size", (width, None)),
                  texture_size=lambda w, size: setattr(w, "height", size[1]))


class Rounded:
    """Rounded fill that fades to the accent colour while pressed or selected."""

    def __init__(self, fill=theme.SURFACE, **kwargs):
        kwargs.update(background_normal="", background_down="",
                      background_color=(0, 0, 0, 0))
        super().__init__(**kwargs)
        self.fill = fill
        with self.canvas.before:
            self.tint = Color(*theme.rgb(fill))
            self.shape = RoundedRectangle(radius=[theme.RADIUS])
        self.bind(pos=self._place, size=self._place, state=self._paint)
        self._paint()

    def _place(self, *_):
        self.shape.pos, self.shape.size = self.pos, self.size

    def _paint(self, *_):
        down = self.state == "down"
        Animation.cancel_all(self.tint)
        Animation(rgba=theme.rgb(theme.ACCENT if down else self.fill),
                  duration=theme.SPEED).start(self.tint)
        self.color = theme.rgb(theme.BG if down else theme.TEXT)


class Chip(Rounded, ToggleButton):
    pass


class StyledOption(Rounded, SpinnerOption):
    pass


class StyledSpinner(Rounded, Spinner):
    def __init__(self, **kwargs):
        kwargs.setdefault("option_cls", StyledOption)
        super().__init__(**kwargs)


class ResponsiveButton(Rounded, Button):
    """Button with wrapped text and at least a 48dp touch height."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(TOUCH))
        kwargs.setdefault("font_size", sp(14))
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("fill", theme.HEADER)
        super().__init__(**kwargs)
        self.bind(width=self._wrap, texture_size=self._grow)

    def _wrap(self, *_):
        self.text_size = (max(0, self.width - dp(16)), None)

    def _grow(self, *_):
        self.height = max(dp(TOUCH), self.texture_size[1] + dp(16))


class FieldInput(TextInput):
    """Single-line input sized for touch."""

    def __init__(self, **kwargs):
        kwargs.setdefault("multiline", False)
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("font_size", sp(16))
        kwargs.setdefault("padding", (dp(12), dp(12)))
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_active", "")
        kwargs.setdefault("background_color", theme.rgb(theme.SURFACE))
        kwargs.setdefault("foreground_color", theme.rgb(theme.TEXT))
        kwargs.setdefault("cursor_color", theme.rgb(theme.ACCENT))
        super().__init__(**kwargs)
        self.bind(minimum_height=self._grow)
        self._grow()

    def _grow(self, *_):
        self.height = max(dp(TOUCH), self.minimum_height)


class ChartBox(BoxLayout):
    """Chart holder with a height derived from width, within limits."""

    def __init__(self, ratio=0.75, **kwargs):
        self.ratio = ratio
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(260))
        super().__init__(**kwargs)
        self.bind(width=self._resize)

    def _resize(self, *_):
        self.height = min(dp(360), max(dp(220), self.width * self.ratio))


class HScrollBox(ScrollView):
    """Sideways scrolling for wide tables.

    Pass a table with size_hint=(None, None) whose width and height are bound
    to its minimum size, e.g. a GridLayout with fixed-width cells.
    """

    def __init__(self, table, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("do_scroll_y", False)
        kwargs.setdefault("bar_width", dp(4))
        super().__init__(**kwargs)
        self.add_widget(table)
        table.bind(height=self.setter("height"))
        self.height = table.height