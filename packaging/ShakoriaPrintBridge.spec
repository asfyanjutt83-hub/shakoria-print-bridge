# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

ROOT = Path(SPECPATH).parent

gui_a = Analysis(
    [str(ROOT / "desktop" / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "config.example.json"), ".")],
    hiddenimports=["win32timezone"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

backend_a = Analysis(
    [str(ROOT / "app" / "backend_runner.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "config.example.json"), ".")],
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "win32print",
        "win32ui",
        "win32timezone",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6"],
    noarchive=False,
)

updater_a = Analysis(
    [str(ROOT / "app" / "updater" / "runner.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6"],
    noarchive=False,
)

MERGE(
    (gui_a, "ShakoriaPrintBridge", "ShakoriaPrintBridge"),
    (backend_a, "ShakoriaPrintBridgeBackend", "ShakoriaPrintBridgeBackend"),
    (updater_a, "ShakoriaUpdater", "ShakoriaUpdater"),
)

gui_pyz = PYZ(gui_a.pure)
backend_pyz = PYZ(backend_a.pure)
updater_pyz = PYZ(updater_a.pure)

gui_exe = EXE(
    gui_pyz,
    gui_a.scripts,
    [],
    exclude_binaries=True,
    name="ShakoriaPrintBridge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "packaging" / "shakoria.ico"),
)

backend_exe = EXE(
    backend_pyz,
    backend_a.scripts,
    [],
    exclude_binaries=True,
    name="ShakoriaPrintBridgeBackend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "packaging" / "shakoria.ico"),
)

updater_exe = EXE(
    updater_pyz,
    updater_a.scripts,
    [],
    exclude_binaries=True,
    name="ShakoriaUpdater",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "packaging" / "shakoria.ico"),
)

coll = COLLECT(
    gui_exe,
    gui_a.binaries,
    gui_a.datas,
    backend_exe,
    backend_a.binaries,
    backend_a.datas,
    updater_exe,
    updater_a.binaries,
    updater_a.datas,
    strip=False,
    upx=False,
    name="ShakoriaPrintBridge",
)
