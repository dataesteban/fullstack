[app]
title = H2O-LAB
package.name = h2olab
package.domain = org.h2olab

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0

requirements = python3,kivy==2.2.1,kivymd==1.1.1,pymysql,bcrypt,pillow

orientation = portrait
fullscreen = 0

android.permissions = INTERNET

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
