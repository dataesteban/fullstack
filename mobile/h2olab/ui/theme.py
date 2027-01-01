"""Tokens de docs/diseno/sistema.md en claro y oscuro."""

from kivy.utils import get_color_from_hex

_LIGHT = {
    "bg": "#f3f5f8", "surface": "#ffffff", "surface2": "#eaeef4", "border": "#d3dae4",
    "field_border": "#7d8999", "text": "#111a24", "muted": "#4d5a69", "side": "#fafbfc", "selected": "#dbe9fc",
    "topbar": "#002374", "on_topbar": "#ffffff", "accent": "#0a5fd1", "accent_fill": "#0a5fd1",
    "on_accent": "#ffffff", "danger": "#b3221d",
    "none": "#0d6248", "none_bg": "#daf2e8", "low": "#575b00", "low_bg": "#eff0c4",
    "medium": "#854500", "medium_bg": "#fde8c8", "high": "#a81f1a", "high_bg": "#fde0de",
    "unviable": "#741d66", "unviable_bg": "#f4dcef", "pending": "#4d5a69", "pending_bg": "#eaeef4",
}
_DARK = {
    "bg": "#11161c", "surface": "#1a2229", "surface2": "#232d36", "border": "#2f3a45",
    "field_border": "#6c7b8a", "text": "#e6e9ec", "muted": "#9aa9b8", "side": "#0b0f13", "selected": "#132a4a",
    "topbar": "#002374", "on_topbar": "#ffffff", "accent": "#66adff", "accent_fill": "#0a66d6",
    "on_accent": "#ffffff", "danger": "#ff8a84",
    "none": "#52d8aa", "none_bg": "#10342a", "low": "#d5d862", "low_bg": "#2e3012",
    "medium": "#f7b058", "medium_bg": "#3b2811", "high": "#ff918b", "high_bg": "#401b1c",
    "unviable": "#ec93dc", "unviable_bg": "#3b1b35", "pending": "#9aa9b8", "pending_bg": "#232d36",
}
THEMES = {"light": _LIGHT, "dark": _DARK}

_current = "light"


def use(name):
    global _current
    _current = name


def get_name():
    return _current


def color(token):
    return get_color_from_hex(THEMES[_current][token])
