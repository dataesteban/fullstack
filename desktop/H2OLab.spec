# -*- mode: python ; coding: utf-8 -*-
"""Ejecutable de escritorio: pyinstaller --noconfirm H2OLab.spec (desde esta carpeta)."""

from PyInstaller.utils.hooks import collect_data_files

# El cliente de la API es el del móvil; no se copia, se empaqueta desde su carpeta
MOBILE = SPECPATH + "/../mobile"

analysis = Analysis(
    ["app.py"],
    pathex=[SPECPATH, MOBILE],
    datas=[("assets", "assets"), *collect_data_files("customtkinter")],
    hiddenimports=["h2olab.ui.tasks"],
    # core no usa Kivy; se excluye para que no entre por accidente
    excludes=["kivy", "kivymd", "pymysql", "bcrypt", "pywinauto", "playwright", "numpy", "matplotlib"],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz, analysis.scripts, analysis.binaries, analysis.datas,
    name="H2OLab", console=False, upx=False,
    # Sin ventana de traza: los fallos quedan en el registro de la app
    disable_windowed_traceback=True,
)
