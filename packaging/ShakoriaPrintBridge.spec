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
    excludes=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtMultimedia",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DRender",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.QtDesigner",
        "PySide6.QtHelp",
        "PySide6.QtSql",
        "PySide6.QtSvg",
        "PySide6.QtTest",
        "PySide6.QtXml",
    ],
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

# Standalone one-file updater so it can run from AppData and replace install_dir without locking files
updater_exe = EXE(
    updater_pyz,
    updater_a.scripts,
    updater_a.binaries,
    updater_a.datas,
    [],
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
    strip=False,
    upx=False,
    name="ShakoriaPrintBridge",
)
