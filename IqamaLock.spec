# Build with:  pyinstaller IqamaLock.spec
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                 StringTable, VarFileInfo, VarStruct, VSVersionInfo)
import sys

sys.path.insert(0, SPECPATH)
from iqamalock import __version__

numbers = tuple(int(n) for n in __version__.split(".")) + (0,)
version = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[StringFileInfo([StringTable("040904B0", [
              StringStruct("FileDescription", "IqamaLock"),
              StringStruct("ProductName", "IqamaLock"),
              StringStruct("FileVersion", __version__),
              StringStruct("ProductVersion", __version__),
              StringStruct("LegalCopyright", "MIT License")])]),
          VarFileInfo([VarStruct("Translation", [1033, 1200])])])

a = Analysis(["run.py"],
             datas=[("iqamalock/data", "iqamalock/data"), ("iqamalock/fonts", "iqamalock/fonts")],
             excludes=["tkinter", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick",
                       "PySide6.QtOpenGL", "PySide6.QtPdf"])
unused = ("opengl32sw", "Qt6Qml", "Qt6Quick", "Qt6Pdf", "Qt6Network", "Qt6VirtualKeyboard", "translations")
a.binaries = [b for b in a.binaries if not any(u in b[0] for u in unused)]
a.datas = [d for d in a.datas if "translations" not in d[0]]
exe = EXE(PYZ(a.pure), a.scripts, a.binaries, a.datas,
          name="IqamaLock", icon="icon.ico", version=version, console=False, upx=False)
