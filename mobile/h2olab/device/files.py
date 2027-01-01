"""Guarda un archivo descargado donde la persona lo encuentre y permite compartirlo."""

import os
from collections import namedtuple

from kivy.utils import platform

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
EXPORT_DIR_VARIABLE = "H2OLAB_EXPORT_DIR"
MEDIA_STORE_API = 29

SavedFile = namedtuple("SavedFile", "location uri")


def save_export(content, filename):
    """En Android queda en Descargas; en el PC, en la carpeta Descargas del usuario."""
    if platform == "android":
        return _save_on_android(content, filename)
    folder = os.environ.get(EXPORT_DIR_VARIABLE) or os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    with open(path, "wb") as handle:
        handle.write(content)
    return SavedFile(path, None)


def share(saved):
    """Abre el menú de compartir de Android."""
    from jnius import autoclass, cast
    intent_class = autoclass("android.content.Intent")
    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    intent = intent_class(intent_class.ACTION_SEND)
    intent.setType(XLSX_TYPE)
    intent.putExtra(intent_class.EXTRA_STREAM, cast("android.os.Parcelable", saved.uri))
    intent.addFlags(intent_class.FLAG_GRANT_READ_URI_PERMISSION)
    title = cast("java.lang.CharSequence", autoclass("java.lang.String")("Compartir Excel"))
    activity.startActivity(intent_class.createChooser(intent, title))


def _save_on_android(content, filename):
    from jnius import autoclass
    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    if autoclass("android.os.Build$VERSION").SDK_INT < MEDIA_STORE_API:
        # Sin MediaStore y sin pedir permiso de almacenamiento: carpeta externa propia de la app
        folder = activity.getExternalFilesDir(None).getAbsolutePath()
        path = os.path.join(folder, filename)
        with open(path, "wb") as handle:
            handle.write(content)
        return SavedFile(path, None)

    values = autoclass("android.content.ContentValues")()
    columns = autoclass("android.provider.MediaStore$MediaColumns")
    values.put(columns.DISPLAY_NAME, filename)
    values.put(columns.MIME_TYPE, XLSX_TYPE)
    resolver = activity.getContentResolver()
    downloads = autoclass("android.provider.MediaStore$Downloads")
    uri = resolver.insert(downloads.EXTERNAL_CONTENT_URI, values)
    stream = resolver.openOutputStream(uri)
    try:
        stream.write(content)
    finally:
        stream.close()
    return SavedFile(f"Descargas/{filename}", uri)
