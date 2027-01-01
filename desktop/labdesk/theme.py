"""Tokens de docs/diseno/sistema.md. Cada color es el par (claro, oscuro) que entiende customtkinter."""

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont

from .icons import ICONS
from .paths import ASSETS_DIR

COLORS = {
    "bg": ("#f3f5f8", "#11161c"), "surface": ("#ffffff", "#1a2229"), "surface2": ("#eaeef4", "#232d36"),
    "border": ("#d3dae4", "#2f3a45"), "field_border": ("#7d8999", "#6c7b8a"),
    "text": ("#111a24", "#e6e9ec"), "muted": ("#4d5a69", "#9aa9b8"),
    "side": ("#fafbfc", "#0b0f13"), "selected": ("#dbe9fc", "#132a4a"),
    "topbar": ("#002374", "#002374"), "topfield": ("#1a3c8c", "#1a3c8c"),
    "on_topbar": ("#ffffff", "#ffffff"), "on_topbar_muted": ("#b8c6e6", "#b8c6e6"),
    "accent": ("#0a5fd1", "#66adff"), "accent_fill": ("#0a5fd1", "#0a66d6"),
    "accent_hover": ("#084da9", "#0957b5"), "on_accent": ("#ffffff", "#ffffff"),
    "danger": ("#b3221d", "#ff8a84"),
    "none": ("#0d6248", "#52d8aa"), "none_bg": ("#daf2e8", "#10342a"),
    "low": ("#575b00", "#d5d862"), "low_bg": ("#eff0c4", "#2e3012"),
    "medium": ("#854500", "#f7b058"), "medium_bg": ("#fde8c8", "#3b2811"),
    "high": ("#a81f1a", "#ff918b"), "high_bg": ("#fde0de", "#401b1c"),
    "unviable": ("#741d66", "#ec93dc"), "unviable_bg": ("#f4dcef", "#3b1b35"),
    "pending": ("#4d5a69", "#9aa9b8"), "pending_bg": ("#eaeef4", "#232d36"),
}
_FONT_FILES = ("Roboto-Regular.ttf", "Roboto-Light.ttf", "Roboto-Medium.ttf", "Roboto-Bold.ttf",
               "materialdesignicons-webfont.ttf")
_FAMILIES = {"regular": ("Roboto", "normal"), "light": ("Roboto Light", "normal"),
             "medium": ("Roboto Medium", "normal"), "bold": ("Roboto", "bold")}
ICON_FAMILY = "Material Design Icons"
# Se dibujan grandes y customtkinter los reduce según la escala de la pantalla
_ICON_PIXELS = 64
_IMAGES = {}


def load_resources():
    """Se llama antes de crear cada ventana: las imágenes de tkinter pertenecen a la que las usó."""
    _IMAGES.clear()
    for name in _FONT_FILES:
        ctk.FontManager.load_font(str(ASSETS_DIR / name))


def color(token):
    return COLORS[token]


def current(token):
    """El color del tema vigente, para lo que se dibuja con tkinter puro."""
    return COLORS[token][ctk.get_appearance_mode() == "Dark"]


def font(size=14, weight="regular"):
    family, style = _FAMILIES[weight]
    return ctk.CTkFont(family=family, size=size, weight=style)


def icon_font(size=20):
    return ctk.CTkFont(family=ICON_FAMILY, size=size)


def icon_image(name, token="text", size=18):
    """Icono como imagen, para combinarlo con texto dentro de un botón."""
    key = (name, token, size)
    if key not in _IMAGES:
        light, dark = (_draw_icon(name, tone) for tone in COLORS[token])
        _IMAGES[key] = ctk.CTkImage(light_image=light, dark_image=dark, size=(size, size))
    return _IMAGES[key]


def _draw_icon(name, tone):
    image = Image.new("RGBA", (_ICON_PIXELS, _ICON_PIXELS), (0, 0, 0, 0))
    glyph_font = ImageFont.truetype(str(ASSETS_DIR / "materialdesignicons-webfont.ttf"), _ICON_PIXELS)
    ImageDraw.Draw(image).text((_ICON_PIXELS / 2, _ICON_PIXELS / 2), ICONS[name], font=glyph_font,
                               fill=tone, anchor="mm")
    return image


def get_scale(widget):
    return ctk.ScalingTracker.get_widget_scaling(widget)


def tk_font(widget, size=14, weight="regular"):
    """Fuente para widgets de tkinter, que customtkinter no escala solo."""
    family, style = _FAMILIES[weight]
    return family, -round(size * get_scale(widget)), style


def tk_icon_font(widget, size=18):
    return ICON_FAMILY, -round(size * get_scale(widget))


def glyph(name):
    return ICONS[name]


def watch_theme(widget, redraw):
    """Vuelve a pintar un widget de tkinter cuando cambia el tema, mientras exista."""
    def on_change(_mode):
        if widget.winfo_exists():
            redraw()

    ctk.AppearanceModeTracker.add(on_change, widget)
    widget.bind("<Destroy>", lambda event: event.widget is widget
                and ctk.AppearanceModeTracker.remove(on_change), add="+")
