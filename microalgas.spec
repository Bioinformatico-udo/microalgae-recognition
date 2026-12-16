# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from pathlib import Path

# Ruta absoluta del proyecto (usando el directorio actual)
project_root = Path(os.getcwd())

a = Analysis(
    ['app/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / 'modelos' / 'configuraciones' / 'hiperparametros.yaml'), 'modelos/configuraciones'),
    ],
    hiddenimports=[
        'PyQt6', 'PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets',
        'cv2', 'numpy', 'PIL', 'PIL._tkinter_finder',
        'ultralytics', 'ultralytics.nn.tasks',
        'ultralytics.models.yolo.detect.train',
        'ultralytics.models.yolo.detect.predict',
        'ultralytics.models.yolo.detect.val',
        'ultralytics.utils', 'ultralytics.utils.torch_utils',
        'ultralytics.utils.ops', 'ultralytics.utils.loss',
        'ultralytics.utils.metrics', 'ultralytics.utils.plotting',
        'ultralytics.utils.files', 'ultralytics.utils.downloads',
        'ultralytics.utils.patcher', 'ultralytics.utils.autobatch',
        'ultralytics.utils.callbacks',
        'torch', 'torchvision', 'yaml',
        'logging', 'traceback', 'datetime', 'pathlib',
        'shutil', 'random', 'copy', 'math',
        'app', 'app.logica', 'app.logica.datos', 'app.utilidades', 'app.interfaz_grafica',
        'app.configuracion', 'app.interfaz_grafica.estilos',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MicroAlgasDetector',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

exe_console = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MicroAlgasDetector_console',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
