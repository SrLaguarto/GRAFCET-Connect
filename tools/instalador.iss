; Instalador de GRAFCET Connect (Inno Setup 6). Lo compila tools/construir_ejecutable.py con:
;   ISCC.exe /DVersion=1.0.0 /DOrigen=<dist\GRAFCET Connect> /DSalida=<dist> /DRaiz=<raíz del repositorio> instalador.iss
; Instala por defecto en Archivos de programa para todos los usuarios (pide permisos de administrador); quien no
; los tenga puede elegir instalarlo solo para su usuario. Crea el acceso en el menú Inicio, asocia los archivos
; .gcnet y .grafnet al programa y deja un desinstalador. La versión portable (zip) sigue siendo la misma carpeta.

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
Name: "asociar"; Description: "Abrir los proyectos .gcnet y .grafnet con {#Nombre}"; GroupDescription: "Archivos:"

Name: "servidorweb"; Description: "{#TextoServidorWeb}"; GroupDescription: "Conexión directa:"

[Files]
Source: "{#Origen}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Raiz}\escritorio\recursos\grafcet_connect.ico"; Flags: dontcopy noencryption

[Icons]
Name: "{group}\{#Nombre}"; Filename: "{app}\{#Exe}"
Name: "{group}\Léame de {#Nombre}"; Filename: "{app}\LEEME.txt"
Name: "{group}\Desinstalar {#Nombre}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#Nombre}"; Filename: "{app}\{#Exe}"; Tasks: escritorio

[Registry]
Root: HKA; Subkey: "Software\Classes\.gcnet"; ValueType: string; ValueName: ""; ValueData: "{#TipoArchivo}"; Flags: uninsdeletevalue; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\.grafnet"; ValueType: string; ValueName: ""; ValueData: "{#TipoArchivo}"; Flags: uninsdeletevalue; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}"; ValueType: string; ValueName: ""; ValueData: "Proyecto de {#Nombre}"; Flags: uninsdeletekey; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#Exe},0"; Tasks: asociar
Root: HKA; Subkey: "Software\Classes\{#TipoArchivo}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#Exe}"" ""%1"""; Tasks: asociar

[Run]
Filename: "{app}\{#Exe}"; Parameters: "--activar-servidor-simulador"; Flags: {#FlagsServidorWeb}; Tasks: servidorweb
Filename: "{app}\{#Exe}"; Description: "Abrir {#Nombre}"; Flags: nowait postinstall skipifsilent
; «Instalar ahora» desde el programa: actualización con /ACTUALIZACION /REABRIR, se vuelve a abrir al terminar
Filename: "{app}\{#Exe}"; Flags: nowait runasoriginaluser; Check: DebeReabrir

[Code]
const
  GC_LECTURA = $80000000;
  GC_ESCRITURA = $40000000;
  GC_ABRIR_EXISTENTE = 3;
  GC_ATRIBUTO_NORMAL = $00000080;
  GC_MANEJADOR_INVALIDO = $FFFFFFFF;
  GC_ERROR_COMPARTICION = 32;
  GC_PARAM_ACTUALIZACION = '/ACTUALIZACION';
  GC_PARAM_REABRIR = '/REABRIR';
  GC_PM_REMOVE = 1;
  GC_PBM_SETBARCOLOR = $0409;
  GC_COLOR_BARRA_AZUL = $00EB6325;
  GC_PBM_SETBKCOLOR = $2001;
  GC_SW_HIDE = 0;
  GC_COLOR_FONDO_BARRA = $00EBE7E5;
  GC_HWND_TOPMOST = -1;
  GC_SWP_NOSIZE = $0001;
  GC_SWP_NOMOVE = $0002;
  GC_SWP_NOACTIVATE = $0010;
  GC_SWP_SHOWWINDOW = $0040;

type
  TGCPunto = record
    X: Longint;
    Y: Longint;
  end;
  TGCMensaje = record
    hwnd: HWND;
    message: UINT;
    wParam: DWORD;
    lParam: Longint;
    time: DWORD;
    pt: TGCPunto;
  end;

var
  VentanaAct: TSetupForm;
  BarraProgresoAct: TNewProgressBar;
  EtiquetaEstadoAct: TNewStaticText;
  ModoActualizacion: Boolean;
  ActualizacionTerminada: Boolean;

function CreateFileW(
  lpFileName: String;
  dwDesiredAccess, dwShareMode, lpSecurityAttributes,
  dwCreationDisposition, dwFlagsAndAttributes: DWORD;
  hTemplateFile: THandle
): THandle;
external 'CreateFileW@kernel32.dll stdcall';

function CloseHandle(hObject: THandle): BOOL;
external 'CloseHandle@kernel32.dll stdcall';

function PeekMessageW(
  var lpMsg: TGCMensaje;
  hWnd: HWND;
  wMsgFilterMin, wMsgFilterMax, wRemoveMsg: UINT
): BOOL;
external 'PeekMessageW@user32.dll stdcall';

function TranslateMessage(const lpMsg: TGCMensaje): BOOL;
external 'TranslateMessage@user32.dll stdcall';

function DispatchMessageW(const lpMsg: TGCMensaje): Longint;
external 'DispatchMessageW@user32.dll stdcall';

function SendMessageW(hWnd: HWND; Msg: UINT; wParam: DWORD; lParam: Longint): Longint;
external 'SendMessageW@user32.dll stdcall';

function SetWindowPos(
  hWnd: HWND;
  hWndInsertAfter: Longint;
  X, Y, cx, cy: Integer;
  uFlags: UINT
): BOOL;
external 'SetWindowPos@user32.dll stdcall';

function IsWindowVisible(hWnd: HWND): BOOL;
external 'IsWindowVisible@user32.dll stdcall';

function ShowWindow(hWnd: HWND; nCmdShow: Integer): BOOL;
external 'ShowWindow@user32.dll stdcall';

function SetWindowTheme(hWnd: HWND; pszSubAppName, pszSubIdList: String): Longint;
external 'SetWindowTheme@uxtheme.dll stdcall';

procedure ColorearBarraAct();
begin
  { Windows 11 con tema ignora el color de la barra: se le quita el tema solo a ella. Hay que repetirlo tras
    cambiar Style, porque Inno vuelve a crear el control. }
  if BarraProgresoAct = nil then
    Exit;
  SetWindowTheme(BarraProgresoAct.Handle, ' ', ' ');
  SendMessageW(BarraProgresoAct.Handle, GC_PBM_SETBARCOLOR, 0, GC_COLOR_BARRA_AZUL);
  SendMessageW(BarraProgresoAct.Handle, GC_PBM_SETBKCOLOR, 0, GC_COLOR_FONDO_BARRA);
end;

function TieneParametro(const Nombre: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
  begin
    if CompareText(Trim(ParamStr(I)), Nombre) = 0 then
    begin
      Result := True;
      Exit;
    end;
  end;
end;

function EsParametroActualizacion(): Boolean;
begin
  Result := TieneParametro(GC_PARAM_ACTUALIZACION);
end;

{ [Run]: vuelve a abrir el programa solo si lo pidió «Instalar ahora» (actualización con /REABRIR). }
function DebeReabrir(): Boolean;
begin
  Result := WizardSilent and EsParametroActualizacion() and TieneParametro(GC_PARAM_REABRIR);
end;

procedure AlCerrarVentanaAct(Sender: TObject; var CanClose: Boolean);
begin
  CanClose := ActualizacionTerminada;
end;

procedure BombearMensajesAct();
var
  Mensaje: TGCMensaje;
begin
  while PeekMessageW(Mensaje, 0, 0, 0, GC_PM_REMOVE) do
  begin
    TranslateMessage(Mensaje);
    DispatchMessageW(Mensaje);
  end;
end;

procedure OcultarAsistenteAct();
begin
  { En modo actualización el asistente grande de Inno no debe verse nunca, ni detrás de la ventana pequeña. }
  if not ModoActualizacion then
    Exit;
  if WizardForm.Visible then
    WizardForm.Hide;
  if IsWindowVisible(WizardForm.Handle) then
    ShowWindow(WizardForm.Handle, GC_SW_HIDE);
end;

procedure RefrescarVentanaAct();
begin
  OcultarAsistenteAct();
  if VentanaAct <> nil then
    VentanaAct.Update;
  BombearMensajesAct();
  OcultarAsistenteAct();
end;

procedure CrearVentanaActualizacion();
var
  Icono: TBitmapImage;
  Titulo: TNewStaticText;
  RutaIcono: String;
  MargenX, MargenY, TextoIzq, TextoAncho, BarraAlto: Integer;
begin
  ActualizacionTerminada := False;
  Icono := nil;
  VentanaAct := CreateCustomForm(ScaleX(270), ScaleY(150), True, True);
  VentanaAct.Caption := '{#Nombre}';
  VentanaAct.BorderStyle := bsDialog;
  VentanaAct.BorderIcons := [];
  VentanaAct.FormStyle := fsStayOnTop;
  VentanaAct.Position := poScreenCenter;
  VentanaAct.CenterOnShow := True;
  VentanaAct.OnCloseQuery := @AlCerrarVentanaAct;

  MargenX := ScaleX(20);
  MargenY := ScaleY(20);
  TextoIzq := MargenX;

  ExtractTemporaryFile('grafcet_connect.ico');
  RutaIcono := ExpandConstant('{tmp}\grafcet_connect.ico');
  if FileExists(RutaIcono) then
  begin
    Icono := TBitmapImage.Create(VentanaAct);
    Icono.Parent := VentanaAct;
    Icono.Left := MargenX;
    Icono.Top := MargenY;
    Icono.Width := ScaleX(48);
    Icono.Height := ScaleY(48);
    if InitializeBitmapImageFromIcon(Icono, RutaIcono, clNone, [48, 64, 128, 256]) then
      TextoIzq := Icono.Left + Icono.Width + ScaleX(16)
    else
      Icono.Visible := False;
  end;

  TextoAncho := VentanaAct.ClientWidth - TextoIzq - MargenX;

  Titulo := TNewStaticText.Create(VentanaAct);
  Titulo.Parent := VentanaAct;
  Titulo.Left := TextoIzq;
  Titulo.Top := MargenY;
  Titulo.Width := TextoAncho;
  Titulo.AutoSize := False;
  Titulo.WordWrap := True;
  Titulo.Font.Style := [fsBold];
  Titulo.Caption := 'Actualizando {#Nombre} a la versión {#Version}…';
  Titulo.AdjustHeight;

  EtiquetaEstadoAct := TNewStaticText.Create(VentanaAct);
  EtiquetaEstadoAct.Parent := VentanaAct;
  EtiquetaEstadoAct.Left := TextoIzq;
  EtiquetaEstadoAct.Top := Titulo.Top + Titulo.Height + ScaleY(8);
  EtiquetaEstadoAct.Width := TextoAncho;
  EtiquetaEstadoAct.AutoSize := False;
  EtiquetaEstadoAct.WordWrap := True;
  EtiquetaEstadoAct.Caption := 'Instalando…';
  EtiquetaEstadoAct.AdjustHeight;

  BarraAlto := ScaleY(18);
  BarraProgresoAct := TNewProgressBar.Create(VentanaAct);
  BarraProgresoAct.Parent := VentanaAct;
  BarraProgresoAct.Left := MargenX;
  BarraProgresoAct.Width := VentanaAct.ClientWidth - 2 * MargenX;
  BarraProgresoAct.Height := BarraAlto;
  { La barra va justo debajo del texto (o del icono, si es más alto) y la ventana se ajusta a ella. }
  BarraProgresoAct.Top := EtiquetaEstadoAct.Top + EtiquetaEstadoAct.Height + ScaleY(16);
  if (Icono <> nil) and Icono.Visible and (BarraProgresoAct.Top < Icono.Top + Icono.Height + ScaleY(12)) then
    BarraProgresoAct.Top := Icono.Top + Icono.Height + ScaleY(12);
  VentanaAct.ClientHeight := BarraProgresoAct.Top + BarraAlto + MargenY;
  BarraProgresoAct.Min := 0;
  BarraProgresoAct.Max := 1000;
  BarraProgresoAct.Position := 0;
  ColorearBarraAct();

  VentanaAct.Show;
  SetWindowPos(
    VentanaAct.Handle,
    GC_HWND_TOPMOST,
    0,
    0,
    0,
    0,
    GC_SWP_NOMOVE or GC_SWP_NOSIZE or GC_SWP_NOACTIVATE or GC_SWP_SHOWWINDOW
  );
  RefrescarVentanaAct();
end;

procedure ActualizarEstadoAct(const Texto: String);
begin
  if (VentanaAct = nil) or (EtiquetaEstadoAct = nil) then
    Exit;
  if EtiquetaEstadoAct.Caption <> Texto then
  begin
    EtiquetaEstadoAct.Caption := Texto;
    EtiquetaEstadoAct.AdjustHeight;
  end;
  RefrescarVentanaAct();
end;

procedure CerrarVentanaActualizacion();
begin
  if VentanaAct = nil then
    Exit;
  ActualizacionTerminada := True;
  VentanaAct.Close;
  VentanaAct.Free;
  VentanaAct := nil;
  BarraProgresoAct := nil;
  EtiquetaEstadoAct := nil;
end;

procedure InitializeWizard();
begin
  ModoActualizacion := WizardSilent and EsParametroActualizacion();
  if ModoActualizacion then
    CrearVentanaActualizacion();
end;

function EstaBloqueado(const Ruta: String): Boolean;
var
  Manejador: THandle;
begin
  Result := False;
  if not FileExists(Ruta) then
    Exit;
  Manejador := CreateFileW(
    Ruta,
    GC_LECTURA or GC_ESCRITURA,
    0,
    0,
    GC_ABRIR_EXISTENTE,
    GC_ATRIBUTO_NORMAL,
    0
  );
  if Manejador = GC_MANEJADOR_INVALIDO then
    Result := (DLLGetLastError = GC_ERROR_COMPARTICION)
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
  if ModoActualizacion and EstaBloqueado(Ejecutable) then
  begin
    if BarraProgresoAct <> nil then
    begin
      BarraProgresoAct.Style := npbstMarquee;
      ColorearBarraAct();
    end;
    ActualizarEstadoAct('Esperando a que se cierre {#Nombre}…');
  end;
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
    if ModoActualizacion then
      RefrescarVentanaAct();
    Intentos := Intentos + 1;
  end;
  if Intentos > 0 then
    Sleep(250);
  if ModoActualizacion then
  begin
    if BarraProgresoAct <> nil then
    begin
      BarraProgresoAct.Style := npbstNormal;
      ColorearBarraAct();
    end;
    ActualizarEstadoAct('Instalando…');
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if not ModoActualizacion then
    Exit;
  if CurStep = ssInstall then
  begin
    if BarraProgresoAct <> nil then
    begin
      BarraProgresoAct.Style := npbstNormal;
      ColorearBarraAct();
    end;
    ActualizarEstadoAct('Instalando…');
  end
  else if CurStep = ssPostInstall then
  begin
    if BarraProgresoAct <> nil then
    begin
      BarraProgresoAct.Style := npbstNormal;
      ColorearBarraAct();
      BarraProgresoAct.Position := BarraProgresoAct.Max;
    end;
    ActualizarEstadoAct('Terminando…');
  end
  else if CurStep = ssDone then
    CerrarVentanaActualizacion();
end;

procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  if not ModoActualizacion or (VentanaAct = nil) or (BarraProgresoAct = nil) then
    Exit;
  if MaxProgress > 0 then
  begin
    if BarraProgresoAct.Style <> npbstNormal then
    begin
      BarraProgresoAct.Style := npbstNormal;
      ColorearBarraAct();
    end;
    if BarraProgresoAct.Max <> MaxProgress then
      BarraProgresoAct.Max := MaxProgress;
    if CurProgress < 0 then
      CurProgress := 0
    else if CurProgress > MaxProgress then
      CurProgress := MaxProgress;
    BarraProgresoAct.Position := CurProgress;
  end;
  RefrescarVentanaAct();
end;

procedure DeinitializeSetup();
begin
  if ModoActualizacion then
    CerrarVentanaActualizacion();
end;
