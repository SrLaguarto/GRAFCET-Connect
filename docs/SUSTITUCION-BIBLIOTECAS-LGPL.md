# Cambiar las bibliotecas Qt, PySide6 y Shiboken6 de GRAFCET Connect

[English version](SUSTITUCION-BIBLIOTECAS-LGPL-en.md)

GRAFCET Connect usa Qt 6, PySide6 y Shiboken6, © The Qt Company Ltd. y colaboradores, bajo la licencia LGPL v3. Puedes modificar esas bibliotecas, ponerlas en el programa en lugar de las originales, ejecutarlo y hacer la ingeniería inversa necesaria para depurar tus cambios. El código propio de GRAFCET Connect conserva su licencia.

**Alcance de esta guía:** versión 2.0.2 para Windows de 64 bits. Qt, PySide6 y Shiboken6 incluidos: 6.12.1. Python: 3.12.

Cada versión tiene su guía: está en su página de descargas y, si el paquete ya la incluye, en la carpeta «licencias».

## 1. Mira qué versión tienes

En el programa, abre **Ayuda > Acerca de GRAFCET Connect…**. Ahí está el número de versión.

Windows no deja cambiar los archivos de un programa instalado desde Microsoft Store. Para usar otras bibliotecas se usa el paquete portable de la misma versión: contiene los mismos archivos de programa que el paquete de la Store, en una carpeta normal. Es gratuito y no necesita clave ni cuenta.

## 2. Descarga el portable y compruébalo

Archivo: <https://github.com/SrLaguarto/GRAFCET-Connect/releases/download/v2.0.2/GRAFCET-Connect-2.0.2-win64.zip>

```powershell
Get-FileHash .\GRAFCET-Connect-2.0.2-win64.zip -Algorithm SHA256
```

Debe salir:

```
87CDE44100230428CFF0A2918933C52BB0FD92CF022B5E0652B294E887B65CDF
```

Descomprímelo dos veces: una carpeta se queda como original y la otra es la que vas a cambiar. En los ejemplos, la segunda es `C:\prueba\GRAFCET Connect`.

## 3. Consigue el código fuente

| Componente | Archivo | SHA-256 |
|---|---|---|
| Qt 6.12.1 | [qt-everywhere-src-6.12.1.tar.xz](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz) | `cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f` |
| PySide6 y Shiboken6 6.12.1 | [pyside-setup-everywhere-src-6.12.1.tar.xz](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz) | `0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300` |

GRAFCET Connect usa los binarios oficiales de Qt para Python, sin modificar. Si algún enlace no funciona, escribe a grafcetconnect@outlook.com.

## 4. Compila o consigue bibliotecas compatibles

Requisitos:

- Windows de 64 bits (x64), modo Release, con Microsoft Visual C++ 2022. Las bibliotecas hechas con MinGW no sirven.
- Qt, PySide6 y Shiboken6 de la misma versión entre sí. Si solo cambias Qt, usa la 6.12.1, que es la del PySide6 incluido.
- PySide6 y Shiboken6 compilados con la API limitada de Python (`--limited-api=yes`). Sin ella, el programa se cierra al arrancar: lo hemos comprobado con los paquetes `pyside6` de conda-forge.

**Compilar.** De Qt hacen falta los módulos `qtbase`, `qtsvg` y `qtimageformats`; sigue la [guía de compilación de Qt para Windows](https://doc.qt.io/qt-6/windows-building.html). Después, con tu Qt, compila PySide6 y Shiboken6 según la [guía de Qt para Python](https://doc.qt.io/qtforpython-6/building_from_source/windows.html), por ejemplo:

```powershell
python setup.py bdist_wheel --qtpaths=C:\MiQt\bin\qtpaths6.exe --limited-api=yes --ignore-git
```

Los binarios oficiales se compilaron con MSVC 19.44, CMake 4.3.2, Ninja 1.10.2 y Python 3.14.3, según la lista de componentes que Qt publica dentro de los propios paquetes.

**Usar otra versión ya compilada.** Descarga de PyPI los archivos `.whl` para `win_amd64` de [PySide6_Essentials](https://pypi.org/project/PySide6-Essentials/#history) y [shiboken6](https://pypi.org/project/shiboken6/#history), los dos de la misma versión. Son archivos ZIP: cámbiales la extensión a `.zip` y descomprime los dos en la misma carpeta, por ejemplo `C:\prueba\nuevas`. Quedarán `C:\prueba\nuevas\PySide6` y `C:\prueba\nuevas\shiboken6`.

## 5. Cambia las bibliotecas

Cierra GRAFCET Connect. Ajusta las dos primeras líneas y ejecuta esto en PowerShell:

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

# Complementos de Qt: se cambian todos y se quitan los que no estén en la compilación nueva
$complementos = "$programa\PySide6\qt-plugins"
Get-ChildItem $complementos -Recurse -Filter *.dll | ForEach-Object {
    $nuevo = Join-Path "$nuevas\PySide6\plugins" $_.FullName.Substring($complementos.Length + 1)
    if (Test-Path $nuevo) { Copy-Item $nuevo $_.FullName -Force } else { Remove-Item $_.FullName }
}

# Bibliotecas de Visual C++ que acompañan a esa compilación
foreach ($carpeta in $programa, "$programa\shiboken6") {
    Get-ChildItem $carpeta -Filter *140*.dll | ForEach-Object {
        $nuevo = "$nuevas\PySide6\$($_.Name)"
        if (Test-Path $nuevo) { Copy-Item $nuevo $_.FullName -Force }
    }
}
```

Si tu compilación de Qt usa bibliotecas aparte (ICU, zlib, PCRE2…), copia también esas DLL junto a `GRAFCET Connect.exe`. Si solo cambias Qt, omite los archivos `.pyd`, `pyside6.abi3.dll` y `shiboken6.abi3.dll`.

## 6. Ejecuta y comprueba

Abre `GRAFCET Connect.exe` desde la carpeta cambiada, con las demás ventanas del programa cerradas. Con el programa abierto, esto enseña qué bibliotecas está usando de verdad:

```powershell
(Get-Process "GRAFCET Connect").Modules |
    Where-Object FileName -match "qt6|pyside6|shiboken6" |
    ForEach-Object { Get-FileHash $_.FileName } | Format-Table Hash, Path -AutoSize
```

Las rutas deben ser las de tu carpeta y las huellas, las de tus archivos.

**Si Windows bloquea una biblioteca:** el Control inteligente de aplicaciones, cuando está activado, puede bloquear las DLL sin una firma reconocida. Es una protección de Windows, ajena a GRAFCET Connect, que no comprueba ni bloquea las bibliotecas cambiadas. Una biblioteca firmada con un certificado de confianza evita ese bloqueo.

## 7. Vuelve al original

Borra la carpeta cambiada y usa la copia original, o descomprime otra vez el ZIP. La versión instalada desde la Store no se ha tocado. El portable comparte con ella los ajustes y la carpeta Documentos, así que tus proyectos siguen en su sitio.

## La parte de PySide6 y Shiboken6 escrita en Python

El programa lleva compilados cuatro archivos de Python de esas bibliotecas. Para usar los tuyos, crea junto a `GRAFCET Connect.exe` los que quieras cambiar, con estas rutas: `PySide6\__init__.py`, `PySide6\support\__init__.py`, `PySide6\support\deprecated.py` y `shiboken6\__init__.py`. Si existen, el programa usa esos; si los borras, vuelve a usar los suyos. Parte de los archivos del código fuente de tu misma versión, o de los paquetes `.whl`.

## Ayuda

Para cualquier duda sobre este cambio: grafcetconnect@outlook.com
