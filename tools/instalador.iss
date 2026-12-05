; Instalador de GRAFCET Connect (Inno Setup 6). Lo compila tools/construir_ejecutable.py con:
;   ISCC.exe /DVersion=1.0.0 /DOrigen=<dist\GRAFCET Connect> /DSalida=<dist> /DRaiz=<raíz del repositorio> instalador.iss
; Instala por defecto en Archivos de programa para todos los usuarios (pide permisos de administrador); quien no
; los tenga puede elegir instalarlo solo para su usuario. Crea el acceso en el menú Inicio, asocia los archivos
; .grafnet al programa y deja un desinstalador. La versión portable (zip) sigue siendo la misma carpeta.

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef Origen
  #error Falta /DOrigen con la carpeta del programa construida
#endif
#ifndef Salida
  #define Salida "."
#endif
#ifndef Raiz
  #define Raiz ".."
#endif

#define Nombre "GRAFCET Connect"
#define Exe "GRAFCET Connect.exe"
#define TipoArchivo "GRAFCETConnect.Proyecto"
#define TextoServidorWeb "Activar el servidor web del simulador de fábricas, si está instalado"
#define FlagsServidorWeb "runasoriginaluser runhidden waituntilterminated"

[Setup]
AppId={{6F0C2D8E-3B7A-4C55-9E1D-6A2B9C4E7F10}
AppName={#Nombre}
AppVersion={#Version}
AppVerName={#Nombre} {#Version}
AppPublisher=SrLaguarto
AppPublisherURL=https://github.com/SrLaguarto/GRAFCET-Connect
AppSupportURL=https://github.com/SrLaguarto/GRAFCET-Connect/issues
AppUpdatesURL=https://github.com/SrLaguarto/GRAFCET-Connect/releases
DefaultDirName={autopf}\{#Nombre}
DefaultGroupName={#Nombre}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousAppDir=yes
UsePreviousPrivileges=yes
UsePreviousTasks=yes
CloseApplications=no
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile={#Raiz}\LICENSE
SetupIconFile={#Raiz}\escritorio\recursos\grafcet_connect.ico
UninstallDisplayIcon={app}\{#Exe}
UninstallDisplayName={#Nombre} {#Version}
OutputDir={#Salida}
OutputBaseFilename=GRAFCET-Connect-{#Version}-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
VersionInfoVersion={#Version}.0
VersionInfoProductName={#Nombre}
VersionInfoDescription={#Nombre}: instalador

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked
Name: "asociar"; Description: "Abrir los archivos .grafnet con {#Nombre}"; GroupDescription: "Archivos:"

Name: "servidorweb"; Description: "{#TextoServidorWeb}"; GroupDescription: "Conexión directa:"

[Files]
Source: "{#Origen}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#Nombre}"; Filename: "{app}\{#Exe}"
Name: "{group}\Léame de {#Nombre}"; Filename: "{app}\LEEME.txt"
Name: "{group}\Desinstalar {#Nombre}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#Nombre}"; Filename: "{app}\{#Exe}"; Tasks: escritorio

[Registry]
Root: HKA; Subkey: "Software\Classes\.grafnet"; ValueType: string; ValueName: ""; ValueData: "{#TipoArchivo}"; Flags: uninsdeletevalue; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}"; ValueType: string; ValueName: ""; ValueData: "Proyecto de {#Nombre}"; Flags: uninsdeletekey; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#Exe},0"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#Exe}"" ""%1"""; Tasks: asociar

[Run]
Filename: "{app}\{#Exe}"; Parameters: "--activar-servidor-simulador"; Flags: {#FlagsServidorWeb}; Tasks: servidorweb
Filename: "{app}\{#Exe}"; Description: "Abrir {#Nombre}"; Flags: nowait postinstall skipifsilent

[Code]
const
  GENERIC_READ = $80000000;
  GENERIC_WRITE = $40000000;
  OPEN_EXISTING = 3;
  FILE_ATTRIBUTE_NORMAL = $00000080;
  INVALID_HANDLE_VALUE = $FFFFFFFF;
  ERROR_SHARING_VIOLATION = 32;

function CreateFileW(
  lpFileName: String;
  dwDesiredAccess, dwShareMode, lpSecurityAttributes,
  dwCreationDisposition, dwFlagsAndAttributes: DWORD;
  hTemplateFile: THandle
): THandle;
external 'CreateFileW@kernel32.dll stdcall';

function CloseHandle(hObject: THandle): BOOL;
external 'CloseHandle@kernel32.dll stdcall';

function EstaBloqueado(const Ruta: String): Boolean;
var
  Manejador: THandle;
begin
  Result := False;
  if not FileExists(Ruta) then
    Exit;
  Manejador := CreateFileW(
    Ruta,
    GENERIC_READ or GENERIC_WRITE,
    0,
    0,
    OPEN_EXISTING,
    FILE_ATTRIBUTE_NORMAL,
    0
  );
  if Manejador = INVALID_HANDLE_VALUE then
    Result := (DLLGetLastError = ERROR_SHARING_VIOLATION)
  else
    CloseHandle(Manejador);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Ejecutable: String;
  Intentos: Integer;
begin
  Result := '';
  Ejecutable := ExpandConstant('{app}\{#Exe}');
  Intentos := 0;
  while EstaBloqueado(Ejecutable) do
  begin
    if Intentos >= 150 then
    begin
      if WizardSilent then
      begin
        Result := 'GRAFCET Connect sigue abierto. Ciérralo antes de continuar la actualización.';
        Exit;
      end;
      if MsgBox(
        'GRAFCET Connect sigue abierto. Ciérralo y pulsa Reintentar para continuar, o Cancelar para salir.',
        mbError,
        MB_RETRYCANCEL
      ) = IDCANCEL then
      begin
        Result := 'Instalación cancelada porque GRAFCET Connect sigue abierto.';
        Exit;
      end;
      Intentos := 0;
    end;
    Sleep(100);
    Intentos := Intentos + 1;
  end;
  if Intentos > 0 then
    Sleep(250);
end;
