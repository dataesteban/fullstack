[app]
title = H2O-LAB
package.name = h2olab
package.domain = org.h2olab

source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests,__pycache__

version = 2.0

requirements = python3,kivy==2.2.1,kivymd==1.1.1,plyer,pillow

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
# La copia de seguridad del sistema no se lleva el token
android.allow_backup = False

android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.build_tools_version = 34.0.0
# Fija python-for-android: la rama actual usa Python 3.14, incompatible con Kivy 2.2.1
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0
