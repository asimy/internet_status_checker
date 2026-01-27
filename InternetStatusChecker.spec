# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for Internet Status Checker."""

import sys
from pathlib import Path

block_cipher = None

# Get the project root
project_root = Path(SPECPATH)

a = Analysis(
    ["main.py"],
    pathex=[str(project_root)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "rumps",
        "requests",
        "yaml",
        "certifi",
        "checker",
        "config",
        "notifier",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Internet Status Checker",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Internet Status Checker",
)

app = BUNDLE(
    coll,
    name="Internet Status Checker.app",
    icon=None,
    bundle_identifier="net.koansolutions.internetstatuschecker",
    info_plist={
        "CFBundleName": "Internet Status Checker",
        "CFBundleDisplayName": "Internet Status Checker",
        "CFBundleIdentifier": "net.koansolutions.internetstatuschecker",
        "CFBundleVersion": "1.0.0",
        "CFBundleShortVersionString": "1.0.0",
        "LSUIElement": True,  # Hide from Dock (menu bar app)
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "10.10",
    },
)
