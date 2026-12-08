"""Gretl Mobile entry point with crash capture."""
import importlib
import os
import sys
import tempfile
import time
import traceback

__version__ = "0.1.0"

SCREENS = (  # (tab title, module, class)
    ("Data", "ui.screens.data_screen", "DataScreen"),
    ("Entry", "ui.screens.entry_screen", "EntryScreen"),
    ("Model", "ui.screens.model_screen", "ModelScreen"),
    ("Forecast", "ui.screens.forecast_screen", "ForecastScreen"),
    ("Script", "ui.screens.script_screen", "ScriptScreen"),
)


def log_crash(text):
    """Write a traceback to stderr and the first writable log location."""
    entry = "\n--- %s ---\n%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), text)
    print(entry, file=sys.stderr, flush=True)

    folders = []
    try:
        from kivy.app import App
        app = App.get_running_app()
        if app:
            folders.append(app.user_data_dir)
    except Exception:
        print(traceback.format_exc(), file=sys.stderr)
    folders += [os.environ.get("ANDROID_PRIVATE"), tempfile.gettempdir()]

    for folder in filter(None, folders):
        try:
            path = os.path.join(folder, "crash.log")
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(entry)
            return path
        except Exception:
            print(traceback.format_exc(), file=sys.stderr)
    return None


try:
    from kivy.app import App
    from kivy.base import ExceptionHandler, ExceptionManager
    from kivy.core.window import Window
    from kivy.metrics import dp
    from kivy.uix.popup import Popup
    from kivy.uix.screenmanager import Screen, ScreenManager
except Exception:
    # Without Kivy there is no UI to show, so log and stop.
    log_crash(traceback.format_exc())
    raise


def error_view(details, path):
    """Scrollable traceback. Uses only core Kivy so it has few failure points."""
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView

    where = "Saved to %s" % path if path else "The log file could not be saved."
    # Very long text can exceed the GPU texture limit, so keep the end.
    label = Label(
        text="Something went wrong.\n%s\n\n%s" % (where, details[-4000:]),
        font_size="12sp", size_hint_y=None, halign="left", valign="top",
        padding=(dp(16), dp(16)),
    )
    label.bind(
        width=lambda w, width: setattr(w, "text_size", (width, None)),
        texture_size=lambda w, size: setattr(w, "height", size[1]),
    )
    scroll = ScrollView(do_scroll_x=False)
    scroll.add_widget(label)
    return scroll


class PopupHandler(ExceptionHandler):
    """Catch errors raised in callbacks after the app has started."""

    popup = None

    def handle_exception(self, exception):
        try:
            details = "".join(traceback.format_exception(
                type(exception), exception, exception.__traceback__))
            path = log_crash(details)
            if self.popup is None:  # never stack popups
                self.popup = Popup(
                    title="Error (tap outside to close)",
                    content=error_view(details, path),
                    size_hint=(0.94, 0.8),
                )
                self.popup.bind(on_dismiss=lambda *_: setattr(self, "popup", None))
                self.popup.open()
            return ExceptionManager.PASS
        except Exception:
            log_crash(traceback.format_exc())
            return ExceptionManager.RAISE


try:
    from kivymd.app import MDApp as BaseApp
except Exception:
    log_crash(traceback.format_exc())
    BaseApp = App


class GretlMobileApp(BaseApp):
    title = "Gretl Mobile"

    def build(self):
        try:
            from kivy.uix.boxlayout import BoxLayout
            from ui.widgets.responsive_box import Chip, ResponsiveGrid
            from kivy.uix.screenmanager import SlideTransition
            from ui import theme

            manager = ScreenManager(transition=SlideTransition(duration=0.22))
            tabs = ResponsiveGrid(max_cols=5, min_col_width=60, padding=dp(8))
            for title, module_name, class_name in SCREENS:
                manager.add_widget(self.load_screen(title, module_name, class_name))
                button = Chip(text=title, group="nav", allow_no_selection=False,
                              size_hint_y=None, height=dp(52), font_size="12sp",
                              state="down" if title == SCREENS[0][0] else "normal")
                button.bind(on_release=lambda _, name=title: self.go(manager, name))
                tabs.add_widget(button)

            root = BoxLayout(orientation="vertical")
            root.add_widget(manager)
            root.add_widget(tabs)
            return root
        except Exception:
            details = traceback.format_exc()
            return error_view(details, log_crash(details))

    def go(self, manager, name):
        """Slide towards the chosen tab."""
        order = [title for title, _, _ in SCREENS]
        if name != manager.current:
            forward = order.index(name) > order.index(manager.current)
            manager.transition.direction = "left" if forward else "right"
            manager.current = name

    def load_screen(self, title, module_name, class_name):
        """A broken screen shows its traceback; the other tabs still work."""
        try:
            module = importlib.import_module(module_name)
            return getattr(module, class_name)(name=title)
        except Exception:
            details = traceback.format_exc()
            screen = Screen(name=title)
            screen.add_widget(error_view(details, log_crash(details)))
            return screen


def main():
    try:
        if Window is not None:
            Window.softinput_mode = "below_target"
        ExceptionManager.add_handler(PopupHandler())
        GretlMobileApp().run()
    except Exception:
        # The event loop has stopped, so no popup can be drawn here.
        log_crash(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()