"""Schreibt build/version_info.txt für PyInstaller (--version-file): Produktname, Version und Herausgeber
in den Dateieigenschaften der Exe. SignPath verlangt diese Angaben für signierte Dateien.

    python tools/make_version_file.py   -> build/version_info.txt
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from valoscope.version import __version__  # noqa: E402

nums = [int(x) for x in (__version__.split("+")[0].split("-")[0].split(".") + ["0", "0", "0"])[:4]]
t = tuple(nums)
text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'TeyPay-oss'),
      StringStruct('FileDescription', 'ValoScope - Valorant stats and match analysis'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('InternalName', 'ValoScope'),
      StringStruct('LegalCopyright', 'GPL-3.0 - https://github.com/TeyPay-oss/ValoScope'),
      StringStruct('OriginalFilename', 'ValoScope.exe'),
      StringStruct('ProductName', 'ValoScope'),
      StringStruct('ProductVersion', '{__version__}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
out = os.path.join(ROOT, "build", "version_info.txt")
with open(out, "w", encoding="utf8") as f:
    f.write(text)
print(out)
