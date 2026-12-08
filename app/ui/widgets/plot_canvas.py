"""Fixed-height Matplotlib chart; place inside a ScrollContainer."""
from io import BytesIO
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.metrics import Metrics, dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from ui import theme

try:
    from kivy_garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg
except ImportError:
    FigureCanvasKivyAgg = None


class PlotCanvas(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=dp(300), **kwargs)
        self.figure = None
        self._redraw = Clock.create_trigger(self._render, 0.1)
        self.bind(size=lambda *_: self._redraw())

    def plot(self, series: dict, bands=()):
        """series: {label: pandas Series}; bands: [(index, lower, upper)]."""
        self.figure = Figure(dpi=72 * Metrics.density)
        axes = self.figure.add_subplot()
        for index, low, high in bands:
            axes.fill_between(index, low, high, alpha=0.2, color="tab:blue", linewidth=0)
        for label, values in series.items():
            axes.plot(values.index, values.values, label=label)
        self.figure.set_facecolor(theme.BG)
        axes.set_facecolor(theme.SURFACE)
        for spine in axes.spines.values():
            spine.set_visible(False)
        axes.grid(alpha=0.15)
        axes.legend(fontsize=8, facecolor=theme.SURFACE, labelcolor=theme.TEXT,
                    frameon=False)
        axes.tick_params(labelsize=8, colors=theme.TEXT, length=0)
        self._render()
        Animation.cancel_all(self)
        self.opacity = 0
        Animation(opacity=1, duration=0.35).start(self)

    def _render(self, *_):
        if self.figure is None or self.width < dp(100):
            return
        self.clear_widgets()
        dpi = self.figure.dpi
        self.figure.set_size_inches(self.width / dpi, self.height / dpi)
        self.figure.tight_layout()
        if FigureCanvasKivyAgg:
            self.add_widget(FigureCanvasKivyAgg(self.figure))
        else:
            buffer = BytesIO()
            self.figure.savefig(buffer, format="png")
            buffer.seek(0)
            self.add_widget(Image(texture=CoreImage(buffer, ext="png").texture))