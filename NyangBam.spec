# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH)
a = Analysis(
    [str(root / "main.py")],
    pathex=[str(root)],
    datas=[(str(root / "assets"), "assets"), (str(root / "data"), "data")],
    excludes=["tkinter", "numpy", "PIL", "unittest", "PySide6.QtQml", "PySide6.QtQuick"],
)

def needed_binary(entry):
    name = entry[0].replace("\\", "/").lower()
    if "/plugins/platforms/" in name:
        return name.rsplit("/", 1)[-1] in {"qwindows.dll", "qoffscreen.dll"}
    return True

bins = [entry for entry in a.binaries if needed_binary(entry)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, bins, a.datas, [],
    name="NyangBam", icon=str(root / "assets" / "ui" / "icon.ico"),
    console=False, debug=False, strip=False, upx=False,
)
