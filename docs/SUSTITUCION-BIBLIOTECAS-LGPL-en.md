# Replacing the Qt, PySide6 and Shiboken6 libraries in GRAFCET Connect

[Versión en español](SUSTITUCION-BIBLIOTECAS-LGPL.md)

GRAFCET Connect uses Qt 6, PySide6 and Shiboken6, © The Qt Company Ltd. and contributors, under the LGPL v3 licence. You may modify those libraries, put them in the program in place of the originals, run it and do the reverse engineering needed to debug your changes. GRAFCET Connect's own code keeps its licence.

**What this guide covers:** version 2.0.2 for 64-bit Windows. Included Qt, PySide6 and Shiboken6: 6.12.1. Python: 3.12.

Each version has its own guide: it is on its download page and, if the package already includes it, in the "licencias" folder.

## 1. Check which version you have

In the program, open **Help > About GRAFCET Connect…**. The version number is there.

Windows does not allow changes to the files of a program installed from Microsoft Store. To use other libraries, use the portable package of the same version: it has the same program files as the Store package, in an ordinary folder. It is free and needs no key or account.

## 2. Download the portable package and check it

File: <https://github.com/SrLaguarto/GRAFCET-Connect/releases/download/v2.0.2/GRAFCET-Connect-2.0.2-win64.zip>

```powershell
Get-FileHash .\GRAFCET-Connect-2.0.2-win64.zip -Algorithm SHA256
```

It must show:

```
87CDE44100230428CFF0A2918933C52BB0FD92CF022B5E0652B294E887B65CDF
```

Extract it twice: keep one folder as the original and change the other. In the examples, the second one is `C:\prueba\GRAFCET Connect`.

## 3. Get the source code

| Component | File | SHA-256 |
|---|---|---|
| Qt 6.12.1 | [qt-everywhere-src-6.12.1.tar.xz](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) | `cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f` |
| PySide6 and Shiboken6 6.12.1 | [pyside-setup-everywhere-src-6.12.1.tar.xz](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) | `0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300` |

GRAFCET Connect uses the official Qt for Python binaries, unmodified. If a link does not work, write to grafcetconnect@outlook.com.

## 4. Build or get compatible libraries

Requirements:

- 64-bit Windows (x64), Release mode, built with Microsoft Visual C++ 2022. Libraries built with MinGW will not work.
- Qt, PySide6 and Shiboken6 of the same version as each other. If you replace only Qt, use 6.12.1, the version of the included PySide6.
- PySide6 and Shiboken6 built with Python's limited API (`--limited-api=yes`). Without it, the program closes at startup: we confirmed this with the conda-forge `pyside6` packages.

**Building.** From Qt you need the `qtbase`, `qtsvg` and `qtimageformats` modules; follow [Qt's guide to building on Windows](https://doc.qt.io/qt-6/windows-building.html). Then build PySide6 and Shiboken6 with your Qt, following the [Qt for Python guide](https://doc.qt.io/qtforpython-6/building_from_source/windows.html), for example:

```powershell
python setup.py bdist_wheel --qtpaths=C:\MyQt\bin\qtpaths6.exe --limited-api=yes --ignore-git
```

The official binaries were built with MSVC 19.44, CMake 4.3.2, Ninja 1.10.2 and Python 3.14.3, according to the component list that Qt publishes inside the packages themselves.

**Using another prebuilt version.** Download from PyPI the `win_amd64` `.whl` files of [PySide6_Essentials](https://pypi.org/project/PySide6-Essentials/#history) and [shiboken6](https://pypi.org/project/shiboken6/#history), both of the same version. They are ZIP files: change their extension to `.zip` and extract both into the same folder, for example `C:\prueba\nuevas`. You will get `C:\prueba\nuevas\PySide6` and `C:\prueba\nuevas\shiboken6`.

## 5. Replace the libraries

Close GRAFCET Connect. Adjust the first two lines and run this in PowerShell:

```powershell
$programa = "C:\prueba\GRAFCET Connect"
$nuevas   = "C:\prueba\nuevas"

foreach ($m in "Core", "Gui", "Network", "PrintSupport", "Svg", "Widgets") {
    Copy-Item "$nuevas\PySide6\Qt6$m.dll" "$programa\qt6$($m.ToLower()).dll" -Force
    Copy-Item "$nuevas\PySide6\Qt$m.pyd" "$programa\PySide6\" -Force
}
Copy-Item "$nuevas\PySide6\pyside6.abi3.dll" $programa -Force
Copy-Item "$nuevas\shiboken6\shiboken6.abi3.dll" $programa -Force
Copy-Item "$nuevas\shiboken6\Shiboken.pyd" "$programa\shiboken6\" -Force

# Qt plugins: replace them all and remove those missing from the new build
$complementos = "$programa\PySide6\qt-plugins"
Get-ChildItem $complementos -Recurse -Filter *.dll | ForEach-Object {
    $nuevo = Join-Path "$nuevas\PySide6\plugins" $_.FullName.Substring($complementos.Length + 1)
    if (Test-Path $nuevo) { Copy-Item $nuevo $_.FullName -Force } else { Remove-Item $_.FullName }
}

# Visual C++ libraries that go with that build
foreach ($carpeta in $programa, "$programa\shiboken6") {
    Get-ChildItem $carpeta -Filter *140*.dll | ForEach-Object {
        $nuevo = "$nuevas\PySide6\$($_.Name)"
        if (Test-Path $nuevo) { Copy-Item $nuevo $_.FullName -Force }
    }
}
```

If your Qt build uses separate libraries (ICU, zlib, PCRE2…), copy those DLLs next to `GRAFCET Connect.exe` too. If you replace only Qt, leave out the `.pyd` files, `pyside6.abi3.dll` and `shiboken6.abi3.dll`.

## 6. Run and check

Open `GRAFCET Connect.exe` from the changed folder, with every other window of the program closed. While it is open, this shows which libraries it is really using:

```powershell
(Get-Process "GRAFCET Connect").Modules |
    Where-Object FileName -match "qt6|pyside6|shiboken6" |
    ForEach-Object { Get-FileHash $_.FileName } | Format-Table Hash, Path -AutoSize
```

The paths must be those of your folder and the hashes those of your files.

**If Windows blocks a library:** Smart App Control, when it is on, can block DLLs without a recognised signature. It is a Windows protection, separate from GRAFCET Connect, which neither checks nor blocks replaced libraries. A library signed with a trusted certificate avoids that block.

## 7. Go back to the original

Delete the changed folder and use the original copy, or extract the ZIP again. The version installed from the Store has not been touched. The portable package shares its settings and the Documents folder with it, so your projects stay where they are.

## The part of PySide6 and Shiboken6 written in Python

The program has four Python files of those libraries compiled into it. To use your own, create the ones you want to change next to `GRAFCET Connect.exe`, with these paths: `PySide6\__init__.py`, `PySide6\support\__init__.py`, `PySide6\support\deprecated.py` and `shiboken6\__init__.py`. If they exist, the program uses them; if you delete them, it goes back to its own. Start from the files in the source code of your version, or from the `.whl` packages.

## Help

For any question about this replacement: grafcetconnect@outlook.com
