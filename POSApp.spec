# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[('c:/Users/yassine/Desktop/python/.venv/Lib/site-packages/pyzbar/libiconv.dll', 'pyzbar'), ('c:/Users/yassine/Desktop/python/.venv/Lib/site-packages/pyzbar/libzbar-64.dll', 'pyzbar')],
    datas=[('assets/logos/15d2ddca0a8549b2aab6bf53b1b3bee0.png', 'assets/logos'), ('core/data/posapp.db', 'core/data')],
    hiddenimports=['pyzbar', 'pyzbar.pyzbar', 'cv2', 'numpy', 'winsound'],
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
    a.binaries,
    a.datas,
    [],
    name='POSApp',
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
    icon=['assets\\logos\\15d2ddca0a8549b2aab6bf53b1b3bee0.png'],
)
