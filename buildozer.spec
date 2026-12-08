[app]
title = Gretl Mobile
package.name = gretlmobile
package.domain = org.example
version = 0.1.0

# app/main.py is the entry point. Inside the app, import as
# "from core import ..." (not "from app.core import ...").
source.dir = app
source.include_exts = py,kv,csv,json,png,ttf
icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/presplash.png

# scipy and statsmodels are left out until the base APK builds.
# scipy needs a Fortran-capable recipe build; statsmodels has no
# recipe I could find and would need a local one.
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,numpy,pandas,matplotlib

# The layout is density-independent; no resolution is set here.
orientation = portrait
fullscreen = 0

# API 34 avoids the forced edge-to-edge layout of API 35 on Android 15+.
android.api = 34
android.minapi = 33
android.ndk_api = 33
android.ndk = 28c
android.archs = arm64-v8a
android.accept_sdk_license = True
android.debug_artifact = apk
p4a.branch = v2026.05.09

[buildozer]
log_level = 2
warn_on_root = 1
