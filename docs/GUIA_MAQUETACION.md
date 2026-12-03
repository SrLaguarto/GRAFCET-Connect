# Guía de maquetación de la interfaz

Reglas de colocación y medida de la interfaz de escritorio (`escritorio/`). Completan los tokens de `escritorio/estilo.py`
(colores, letra, altos y espaciado E1–E6 = 4, 8, 12, 16 y 24 px) y se comprueban automáticamente en dos niveles:

- **En la suite normal (`tests/test_auditoria_maquetacion.py`):** recorre las pantallas declaradas en `tools/hoja_contactos.py` en los
  dos extremos reales (`EXTREMOS_SUITE`: `640×640` al 150 % y `1920×1032` al 100 %) mediante subprocesos paralelos (`< 95 s`).
- **Auditoría completa (`tools/auditoria_completa.py`):** recorre las mismas pantallas —incluido `escenario_carga` (60 variables,
  40 etapas, 10 hojas y nombres de 40 caracteres)— en los **12 perfiles reales** de Windows (`tools/hoja_contactos.PERFILES`) al
  cerrar cada tanda de migración y en el cierre final.

Toda excepción de diseño aprobado vive en `EXCEPCIONES` con su motivo; cada hallazgo pendiente de refactorización vive nominado
con su ID de revisión (`E..`, `H-..`, `IA2-..`, `IA4-..`, `MP-..`, `DEC-08`) y su tanda de destino en `EXCEPCIONES_N2` o en
`PENDIENTES_ARQ*` de `tests/test_reglas_interfaz.py`. No se admiten excepciones nuevas sin ID ni motivo.

| Perfil (`PERFILES`) | Escala | Pantalla completa | Media pantalla |
|---|---:|---:|---:|
| Portátil 14″ FHD | 150 % | `1280×640` | `640×640` |
| Portátil 16″ QHD+ | 150 % | `1707×1019` | `853×1019` |
| Portátil 16″ FHD / WUXGA | 125 % | `1536×826` | `768×826` |
| Monitor 17″ y 24″ FHD | 100 % | `1920×1032` | `960×1032` |
| Portátil de aula HD | 100 % | `1366×720` | `683×720` |
| Proyector de aula (2 modos) | 100 % | `1280×720` y `1024×768` | — |

Origen: decisión del responsable del 12-nov-2026 (P-IMP-137/138), ampliada el 26-nov-2026 con las reglas y perfiles N2.

## 1. Cajas y paneles

- **M1. Nada se sale de su caja.** Todo control visible queda dentro del rectángulo de su padre, salvo el contenido de un área
  de desplazamiento, una ventana emergente o un elemento flotante declarado (zoom sobre el dibujo).
- **M2. Nada pisa nada.** Dos hermanos visibles no se solapan, salvo un elemento flotante declarado.
- **M3. El borde se ve entero.** El fondo de un hijo no tapa la línea de borde ni la esquina redondeada de su caja: entre el
  borde y el contenido queda al menos 1 px.
- **M4. Margen interior común.** Dentro de una caja con borde (`Elementos`, `Variables`, `Propiedades`, `Hojas`, `Sensores`,
  `PLC`, `Actuadores`, `Configuración`), el contenido empieza a E2 (8 px) del borde izquierdo y termina a E2 del derecho. Todas
  las cajas del mismo nivel usan el mismo margen. Excepción anotada: las cajas del panel de simulación (`Entradas`,
  `Salidas y variables`, `Traza`) llevan sus tablas de borde a borde.

## 2. Títulos de sección

- **T1. Título con cuadrado.** El cuadrado y el texto del título de una sección están enteros, con la sangría de M4 y el
  cuadrado centrado en vertical con el texto. (Excluye `CajaTraza`, que reserva cabecera sin casilla de selección.)
- **T2. Título de una sección centrada.** Si el contenido principal de una sección va centrado (el marco del PLC), su título
  también va centrado sobre él.
- **T3. Hueco bajo el título.** Entre el título y lo primero de la sección quedan E2.

## 3. Controles y tipografía

La interfaz usa Fusion con paleta clara fija. Consolas se reserva al dibujo y a las cifras de los indicadores.
En «0/20 entradas asignadas», la parte en Consolas es «0/20».

- **C1. Alto del token.** Botones, campos, desplegables y spinbox sueltos miden un alto de token de su escala (±1 px), también
  con el anillo de foco. Dentro de tablas y listas miden lo que la fila.
- **C2. El texto cabe.** El texto de un botón, etiqueta, desplegable o celda se lee entero dentro de su caja; si no cabe y está
  permitido acortarlo (`EtiquetaElidida` / `EtiquetaAyuda`), se elide con «…» y ofrece ayuda emergente.
- **C3. Contenido centrado.** El icono y el texto de un botón van centrados en él (también los de ancho fijo, como Play):
  la diferencia entre el hueco izquierdo y el derecho de su contenido no pasa de 2 px (`CentradoBotones`, SAUD19) / 4 px (`regla_C3`).
- **C4. Botón ancho centrado.** Un botón que ocupa el ancho de su caja (p. ej. «+ Añadir hoja») deja el mismo margen a izquierda
  y derecha (M4), ±1 px.
- **C5. Ancho justo para cifras.** Un campo numérico mide lo que pide su mayor valor más las flechas, sin hueco sobrante.
- **C6. Indicadores completos.** El indicador de toda casilla visible (`QCheckBox`) queda íntegro dentro de su región visible.
- **R-TXT. Ajuste, corte y posición de texto sin «…».** Un `QLabel` con `wordWrap` mide al menos su `heightForWidth(width())`
  (y su alto HTML `QTextDocument` en texto enriquecido). Ningún `QLabel` (salvo `EtiquetaElidida`/`EtiquetaAyuda`), botón,
  casilla, botón de herramienta o `QComboBox` (sobre `SC_ComboBoxEditField`) rebasa el espacio visible sin «…», ni un
  `QLineEdit` con texto largo abre por el final con cursor al fondo cuando no tiene foco. Tampoco se admiten resúmenes
  (`EtiquetaResumen`) pegados a `x = 0`, duplicados del texto principal y truncados, ni guiones `—` sueltos en `TerminalDirecto`
  sin conexión activa.

## 4. Iconos, diálogos, flotantes, barras, menús y tablas (reglas N2)

- **R-ICO. Iconos legibles.** Ningún botón o menú con icono queda por debajo de 14 px lógicos; en barras principales (`QToolBar`),
  los botones con icono usan tamaño `>= 18 px`, ningún botón sustituye un icono por caracteres sueltos (`↶`/`↷`), y ningún botón
  con flecha (`▾`/`▼`) va contiguo a un `QComboBox` en la misma fila.
- **R-DLG. Diálogos acotados al área útil.** Ningún `QDialog` ni su `minimumSizeHint()` superan el área de la ventana principal
  visible en pantalla, con 16 px de margen por lado, sus botones de cierre/acción son visibles sin desplazar, no abren barra vertical en `QScrollArea` cuando
  sobra alto útil en pantalla, alinean sus columnas de valores entre `QFormLayout` verticales contiguos e indentan `ResumenEscena`
  bajo `CabeceraDialogo`.
- **R-FLO. Flotantes contenidos y sin tapar lo encuadrado.** Los flotantes del lienzo y de Planos no se salen de su vista ni
  invaden la hoja encuadrada al ajustar página; ningún desplegable (`QFrame` con vista emergente) pisa su propio borde de 1 px ni
  el borde derecho de `VentanaFlotante`; al entrar en simulación no aparecen barras de desplazamiento sobrantes ni se saca el dibujo
  del área útil cuando cabe entero.
- **R-BAR. Barras por prioridad y bandas sin solape.** Al estrechar, ninguna barra oculta un elemento de alta prioridad (p. ej. el
  porcentaje de zoom o «Exportar…») mientras deja visible uno secundario; ningún botón de una banda (`BandaBloques`) se solapa con
  otro ni la franja ámbar (`cajaAvisoFormula`) recorta su botón por debajo.
- **R-MEN. Barra de menús visible sin «»» en perfiles reales.** Ningún perfil oculta «Simulación», «Ajustes» o «Ayuda» detrás del
  botón de desborde `»`.
- **R-TAB. Cabeceras, columnas y filas enteras.** Las cabeceras y columnas de tabla no se cortan ni quedan fuera del ancho de su
  viewport; las filas visibles no se aplastan ni quedan partidas por la mitad en tablas sin scroll o compactas (`viewport < 220 px`,
  `Modbus`, `Navegación`, `Traza`), ni los catálogos `PaletaVariables`/`PaletaBloques` cortan filas al pie o mantienen listas
  desplazables habiendo alto libre en `VentanaFlotante`.
- **R-LIM. Flotantes y controles dentro de la ventana principal.** El detector comprueba la contención de los
  flotantes visibles registrados y de sus controles, además de las comprobaciones locales de M1 y R-FLO.
- **TB1–TB3 (Tablas).** Columnas sin hueco sobrante (`TB1`), casillas centradas en su columna (`TB2`) y sin barra horizontal en
  monitor ancho (`TB3`, `>= 1920 px`).
- **B1–B2 (Barras).** Separadores entre grupos de barra (`B1`) y sin cortes de botones al estrechar la ventana (`B2`).

## 5. Pruebas de arquitectura (`tests/test_reglas_interfaz.py`)

- **ARQ01:** toda subclase e instancia de `QDialog` en `escritorio/` deriva de `DialogoBase`.
- **ARQ02:** sin llamadas directas a `QInputDialog` ni `QMessageBox` fuera de `dialogo_base.py` / `estilo_dialogos.py`.
- **ARQ03:** sin `setFixedHeight`/`setFixedSize` sobre ningún `QLabel` con `setWordWrap(True)`.
- **ARQ04:** sin `.resize(...)` con medidas literales en diálogos (usar `ajustar_a_pantalla`).
- **ARQ05:** todo botón con icono pasa por `boton_icono()` o fija `setIconSize()` explícito.
- **ARQ06:** las descripciones y títulos de tipo en `Propiedades`, `Tipo de etapa` y barra de estado salen de datos por tipo (C7),
  no de cadenas fijas copiadas (barra O vs Y, expansión vs parcial, encapsulante, errores reales).
- **ARQ07:** Qt usa Fusion y una paleta clara fija.
- **ARQ08:** toda lista `PENDIENTES_*` lleva ID de revisión válido y se vuelve roja al retirar cualquiera de sus elementos.
- **ARQ09:** ningún `QComboBox` usa `AdjustToContents`; el desplegable adapta su ancho al espacio disponible.

## 6. Lista de revisión visual y manual (lo que no mide una regla geométrica)

Antes de cerrar una tanda de fase C, D o el cierre final se revisan manualmente sobre capturas o ventana real los puntos que una
regla geométrica no puede juzgar sola (§8.2 y §8.7 del plan N2):

1. **Redacción, glosario y coherencia entre pantallas:** vocabulario homogéneo (`TERMINOS` en `N2-D`: Booleana/Entera/Decimal,
   Eliminar frente a Quitar, Mayús, Intro, `…` tipográfica frente a `...`, mensajes en mayúscula sin códigos internos tipo
   `D-TIPO:`), abreviaturas unívocas (`En curso` en temporizadores frente a `cont.` en salidas), etiquetas repetidas o mensajes
   duplicados (`Traer E/S`), orden `Cancelar | Acción` y foco inicial al principio en comentarios de 1 línea (`setCursorPosition(0)`).
2. **Estilo visual en capturas:** ausencia de recuadro discontinuo negro de foco (`E22`), marcas ✓ coherentes y sin doble marca
   en `Tipo de etapa` (`H-07`), visibilidad de glifos sobre fondo blanco/petróleo (`IA4-13`), franjas sin saltos de fondo (`H-15`),
   espacios proporcionados entre secciones en inspector de Planos (`E21`/`IA2-15`), bordes limpios de desplegables sobre
   `VentanaFlotante` (`H-16`), color de enlaces igual al acento (`E18`/`H-13`), e iconos con contraste y tamaño visual uniforme.
3. **Dibujo en escena (`N2-C6` + banco de imágenes):** comentarios largos sin pisarse ni tapar condiciones (`E08`) y recuadro de
   selección sin tachar la línea base de las etiquetas (`E24`).
4. **Comprobación manual interactiva (fuera de captura estática):**
   - Estados al pasar el ratón (*hover*), pulsado, desactivado y durante arrastre de bloques, enlaces o marcos.
   - Orden del tabulador completo por teclado (`Tab` / `Shift+Tab`) sin trampas ni saltos incoherentes.
   - Mover la ventana en Windows entre monitores con escalas distintas (100 % ↔ 125 % ↔ 150 %) sin deformaciones ni fuentes rotas.
   - Diálogos nativos de abrir/guardar archivo e impresión de Planos.
