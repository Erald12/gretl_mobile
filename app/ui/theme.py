"""Palette and spacing tokens."""
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex as rgb

BG, SURFACE, HEADER = "#101826", "#1B2638", "#2A3A55"
TEXT, ACCENT, ERROR = "#F2F5FA", "#7CB7FF", "#FF9C8A"
GAP, PAD, ROW = dp(8), dp(12), dp(36)
BODY, SMALL = sp(15), sp(13)
RADIUS, SPEED = dp(14), 0.16
MONO = "RobotoMono-Regular"  # ships with Kivy

if Window is not None:
    Window.clearcolor = rgb(BG)