
# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import (
    collect_all,
    collect_submodules,
)

project_dir = SPECPATH

# --------------------------------------------------
# COLLECT CUSTOMTKINTER RESOURCES
# --------------------------------------------------

ctk_datas, ctk_binaries, ctk_hiddenimports = collect_all(
    "customtkinter"
)

# --------------------------------------------------
# APPLICATION DATA FILES
# --------------------------------------------------

datas = list(ctk_datas)

# Include Image files and subfolders.
# Patient images are deliberately excluded.
image_dir = os.path.join(project_dir, "Image")

for root, dirs, files in os.walk(image_dir):
    dirs[:] = [
        d for d in dirs
        if d.lower() != "__pycache__"
    ]

    for filename in files:
        if filename.lower().startswith("patient_"):
            continue

        source = os.path.join(root, filename)
        destination = os.path.relpath(
            root, project_dir
        )

        datas.append((source, destination))

# Include Poppins font files.
font_dir = os.path.join(project_dir, "Font")

if os.path.isdir(font_dir):
    for filename in os.listdir(font_dir):
        source = os.path.join(font_dir, filename)

        if os.path.isfile(source):
            datas.append((source, "Font"))

# Include PSGC JSON files.
psgc_dir = os.path.join(
    project_dir, "psgc", "src", "data"
)

for filename in [
    "barangays.json",
    "municipalities.json",
    "provinces.json",
    "regions.json",
]:
    source = os.path.join(psgc_dir, filename)

    if os.path.isfile(source):
        datas.append((source, "psgc_data"))

# Include root-level application resources.
for filename in [
    "camera.png",
    "pen.png",
    "my_theme.json",
]:
    source = os.path.join(project_dir, filename)

    if os.path.isfile(source):
        datas.append((source, "."))

# --------------------------------------------------
# DLL FILES FOR BARCODE SCANNER
# --------------------------------------------------

binaries = list(ctk_binaries)

for filename in [
    "libzbar-64.dll",
    "libiconv-64.dll",
]:
    source = os.path.join(project_dir, filename)

    if os.path.isfile(source):
        binaries.append((source, "."))

# --------------------------------------------------
# HIDDEN IMPORTS
# --------------------------------------------------

hiddenimports = list(ctk_hiddenimports)

hiddenimports += collect_submodules("mysql.connector")
hiddenimports += collect_submodules("pyzbar")

hiddenimports += [
    "tkcalendar",
    "babel.numbers",
    "feedparser",
    "bs4",
    "requests",
    "cv2",
    "matplotlib.backends.backend_tkagg",
    "PIL._tkinter_finder",
    "mysql.connector.plugins.mysql_native_password",
    "mysql.connector.plugins.caching_sha2_password",
]

# --------------------------------------------------
# PYINSTALLER ANALYSIS
# --------------------------------------------------

a = Analysis(
    ["first.py"],
    pathex=[project_dir],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="GTM_System",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(project_dir, "Image", "GTM_logo.ico"),
)


coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="GTM_System",
)
