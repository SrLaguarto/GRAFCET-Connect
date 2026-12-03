# GRAFCET Connect — Simulador de diagramas GRAFCET Open Source

**[GRAFCET Connect](https://grafcetconnect.com)** es un editor y simulador de diagramas **GRAFCET** gratuito y de código abierto, basado en la norma **IEC 60848**, con conexión en tiempo real a simuladores de procesos mediante **Modbus TCP** y al **Web Server de Factory I/O**. Web: **[grafcetconnect.com](https://grafcetconnect.com)**.

Pensado para quien aprende, enseña o trabaja con automatización. Permite dibujar un grafcet, simularlo con entradas pulsables, documentarlo en planos con cajetín y, si hace falta, conectarlo a un simulador de fábricas por Modbus TCP o por conexión directa. Es una herramienta de aprendizaje y consulta: no es una declaración de conformidad con la norma.

**Contenido:** [Características principales](#características-principales) · [Conexión Modbus TCP y Factory I/O Web Server](#conexión-modbus-tcp-y-factory-io-web-server) · [Instalación y uso](#instalación-y-uso) · [Ejemplos](#ejemplos) · [Preguntas frecuentes](#preguntas-frecuentes) · [Comunicar un fallo](#comunicar-un-fallo) · [Licencia](#licencia) · [Para desarrolladores](#para-desarrolladores)

![«Marcha y paro» en simulación, con la etapa 1 resaltada y la salida motor a 1 en la consola](docs/imagenes/captura_aula_marcha.png)

## Características principales

### Editor de diagramas GRAFCET

- Barra de favoritos fija, encima del dibujo, con etapa, transición, simultaneidad (barra de doble trazo), acción, macroetapa, encapsulante, grafcet parcial, orden de forzado, texto e imagen. Cada elemento se arrastra al dibujo.
- Enlaces trazados con el ratón desde los puntos de unión, con selección de secuencia, salto de etapas y repetición. Los retornos llevan su flecha y se recolocan a mano.
- Receptividades, condiciones y eventos con un programador de bloques, o escritos a mano.
- Acciones continuas, condicionadas, al activar, al desactivar y por evento. Un clic selecciona una acción y el doble clic edita su valor.
- Tipo de etapa (etapa, encapsulante, macroetapa) y la marca «Inicial» por separado. Comentarios de etapa de varias líneas, siempre alineados con su etapa.
- Girar la evolución a través de una transición (en sentido horario o antihorario; menú contextual, Editar o Ctrl+Mayús+←/→), con los tramos de sus enlaces movibles.
- Tabla de variables de entrada, salida y memoria, de tipo Booleana, Entera o Decimal.
- Supr elimina la selección directamente y Ctrl+Z la recupera. Cortar, copiar y pegar (Ctrl+X, Ctrl+C, Ctrl+V), deshacer y rehacer, buscar elemento (Ctrl+F) y equidistanciar alturas.
- Tarjeta de errores abajo a la izquierda: cada fila lleva al elemento y explica cómo corregirlo.

### Simulación GRAFCET en tiempo real

- **Simular** (F5) simula en tiempo real y **Detener** vuelve a editar. Reiniciar (Ctrl+R) vuelve a la situación inicial. Cada simulación empieza desde la situación inicial.
- Las entradas son pulsadores: un clic para pulsar, Ctrl+clic para enclavar y clic derecho para interruptor. Las numéricas se escriben.
- Las etapas activas se ven en el dibujo; las salidas, las variables y las entradas, en el panel lateral; la traza, en el panel inferior.
- Los temporizadores muestran, en una cápsula, el tiempo transcurrido y una marca al vencer. Las transiciones listas para franquear muestran el valor de sus variables numéricas.
- En la consola de la derecha, los valores booleanos son pastillas 0 / 1 y la columna «Etapas» dice qué etapas activan cada salida continua. La traza usa notación GRAFCET en español.

### Documentación y planos con cajetín

- Pestaña **PLANOS**: hojas con cajetín, **Traer GRAFCET** (el diagrama entero, un parcial o una selección) y textos. Al arrastrar, unas líneas de apoyo ayudan a alinear con lo que ya hay en la hoja (Alt las desactiva).
- **Importar plantillas de lámina** desde el desplegable de plantilla del panel derecho (**Importar plantilla…**). Se admiten:
  - **DXF**: el cajetín y sus campos pasan a ser editables.
  - **PDF**: se elige la página; los textos extraíbles son editables y el resto queda como fondo.
  - **SVG**: queda como fondo, sin campos editables.
  - **JSON** de GRAFCET Connect: una plantilla guardada antes.
- Plantillas predeterminadas de A5 a A0, en vertical y horizontal. Desde el mismo desplegable se edita una plantilla, se usa la estándar o se quita.
- El cajetín (180 × 36 mm) incluye dibujado y comprobado (fecha, autor y firma), razón social, escala (por defecto «S/E»), nombre del plano, número, «sustituye a» y «sustituido por».
- **Proyecto > Exportar…** genera un PDF con todas las hojas (o solo la hoja actual) o SVG (un SVG por hoja si hay varias). **Proyecto > Imprimir…** (Ctrl+P) imprime las hojas.
- **Proyecto > Guardar el dibujo como imagen…** guarda el grafcet como PNG.

![Pestaña Planos con el diagrama de simultaneidad centrado en una hoja A4 con cajetín](docs/imagenes/captura_planos.png)

### Proyectos y archivos

- Cada proyecto es un único archivo `.grafnet`, con su dibujo, sus planos y la configuración de E/S.
- Una sola ventana del programa por usuario: abrir otro archivo (o el programa otra vez) lo lleva a la ventana que ya está abierta, preguntando antes si hay cambios sin guardar. Los planos exportados se guardan por defecto en `Documentos\GrafConnect\Planos`.
- **Proyecto > Nuevo proyecto** (Ctrl+N), **Abrir…** (Ctrl+O), **Guardar** (Ctrl+S) y **Guardar como…** (Ctrl+Mayús+S).
- La firma del archivo indica si lo guardó esta versión sin cambios. No impide abrir ni guardar archivos sin firma. Véase [Preguntas frecuentes](#preguntas-frecuentes).
- **Proyecto > Propiedades del archivo…** muestra el autor, las fechas, las versiones, la firma y el historial de autores. El programa registra quién guarda con el usuario y el nombre del equipo. Puedes copiar la ruta completa del archivo.
- Se guarda periódicamente una copia de recuperación.

## Conexión Modbus TCP y Factory I/O Web Server

GRAFCET Connect controla en tiempo real una escena de un simulador de fábricas como Factory I/O, por dos vías:

- **Modbus TCP.** Cliente Modbus TCP. **Configuración** reúne la IP, el puerto (502 por defecto), el esclavo y los canales del servidor (por defecto, 16 digitales y 4 numéricos, con offset y cantidad ajustables). Las variables nuevas se asignan solas a canales libres; también se pueden arrastrar a otro canal, y se quitan con la ×.
- **Conexión directa (Web Server de Factory I/O).** Sin PLC ni driver: se pone el servidor (por defecto `localhost:7410`, con el servidor web del simulador activado y su driver en «Ninguno»), **Traer E/S** lee las señales con sus nombres y crea las variables, y cada variable se une a su señal arrastrándola. Las señales internas del simulador no se traen (lista editable en «Opciones avanzadas»), y al cambiar de escena el grupo **De otra escena** quita de una vez las uniones viejas y las variables que ya no se usan.
- **Requisitos para la conexión por Web Server:** Factory I/O 2.5.2 o superior (Ultimate Edition) con el servidor web activado (`app.web_server = True`). Para otras versiones, ediciones o simuladores de procesos, usa la conexión Modbus TCP.
- **Una sola conexión a la vez.** Modbus y el servidor web no funcionan juntos porque sus señales se pisan. Al conectar por Modbus con el servidor web activo, el programa ofrece desactivarlo; después hay que reiniciar el simulador.
- **Robusta ante cortes.** Si la conexión se pierde un momento, el programa la recupera solo sin parar la simulación. Una lectura que no se puede usar no corta la conexión: se conserva el último valor y aparece un aviso.
- **Conectar** pone a cero las salidas asignadas antes de la primera lectura. **Desconectar** escribe el cero antes de cerrar la conexión.
- La pestaña **E/S externas** muestra la luz de conexión: verde si está conectada, gris si no lo está y rojo si hay un error. Si falla, una banda de error da el motivo: corrige la causa y pulsa **Reintentar**.
- Las señales analógicas se llevan a variables Decimal. Una variable Entera que recibe un valor con decimales se redondea al entero más cercano y lo indica con un aviso.

![Asignación Modbus TCP en E/S externas con tres entradas y dos salidas vinculadas](docs/imagenes/captura_es.png)

La guía paso a paso de Modbus está en [docs/PRIMERA_CONEXION_MODBUS.md](docs/PRIMERA_CONEXION_MODBUS.md).

## Instalación y uso

### Descargar e instalar

Descarga el instalador de la última versión: [GRAFCET-Connect-setup.exe](https://github.com/SrLaguarto/GRAFCET-Connect/releases/latest/download/GRAFCET-Connect-setup.exe). Este enlace siempre baja la versión más reciente. Las notas de cada versión están en [Releases](https://github.com/SrLaguarto/GRAFCET-Connect/releases).

- **Requisitos:** Windows 10 o Windows 11 de 64 bits. No necesita conexión a internet para funcionar.
- **Instalación:** por defecto se instala en Archivos de programa, lo que pide permisos de administrador. Si no los tienes, el instalador ofrece instalarlo solo para tu usuario. Crea el acceso en el menú Inicio, ofrece un acceso en el escritorio (desmarcado por defecto) y asocia los archivos `.grafnet` (marcado por defecto).
- **Aviso de Windows:** la primera vez puede aparecer «Windows protegió su PC», porque el programa no lleva firma digital de código. Pulsa «Más información» y después «Ejecutar de todas formas». Esto ocurre también con el instalador.
- **Actualizaciones:** al arrancar, el programa consulta en segundo plano si hay una versión nueva publicada en GitHub y lo avisa con una ventana con «Descargar» y «Ahora no»; «Ahora no» solo la cierra, y vuelve a salir en cada arranque hasta que se actualice. Se desactiva en **Ajustes > Buscar actualizaciones al arrancar**. Sin conexión no hace nada, y no descarga ni instala nada. **Ayuda > Buscar actualizaciones…** comprueba a mano.
- **Desinstalación:** desde Configuración > Aplicaciones.

### Primeros pasos

1. **Dibujar.** Abre un ejemplo desde su carpeta (véase [Ejemplos](#ejemplos)) o crea un proyecto con **Proyecto > Nuevo proyecto**. Arrastra elementos desde la barra de favoritos y únelos desde sus puntos de unión. Las variables se crean en la tabla de variables con los botones **Entrada**, **Salida** o **Memoria**. **Edición > Añadir debajo** (Ctrl+Intro) agiliza el dibujo.
2. **Simular.** Pulsa **Simular** (F5) y pulsa las entradas del panel lateral. Para volver a editar, pulsa **Detener**. Con **Reiniciar** (Ctrl+R) vuelves a la situación inicial.
3. **Documentar e importar una plantilla.** Abre la pestaña **PLANOS**, añade una hoja y elige la plantilla. Para usar una propia, abre el desplegable de plantilla (panel derecho) e **Importar plantilla…**, y elige un DXF, un PDF, un SVG o un JSON de GRAFCET Connect. Para exportar, usa **Proyecto > Exportar…**.
4. **Conectar a un simulador.** Pulsa **E/S externas**, elige Modbus TCP o conexión directa, ajusta la **Configuración** y asigna las variables. Después pulsa **Conectar** y, luego, **Simular**.
5. **Guardar y firmar.** **Guardar** (Ctrl+S) guarda el proyecto con su dibujo. **Proyecto > Propiedades del archivo…** muestra los datos y la firma.

| Acción | Atajo |
|---|---|
| Simular / Detener | F5 |
| Reiniciar | Ctrl+R |
| Deshacer / rehacer | Ctrl+Z / Ctrl+Y |
| Cortar, copiar, pegar | Ctrl+X, Ctrl+C, Ctrl+V |
| Eliminar la selección | Supr |
| Añadir debajo | Ctrl+Intro |
| Buscar elemento | Ctrl+F |
| Conectar el elemento seleccionado con otro, sin ratón | Ctrl+K |
| Centrar todo el dibujo | Ctrl+0 |
| Acercar / alejar | Rueda del ratón (con o sin Ctrl), o Ctrl+= / Ctrl+- |
| Desplazar en horizontal | Mayús+rueda |
| Panel táctil | Dos dedos desplazan; pellizco acerca y aleja |
| Girar la transición seleccionada | Ctrl+Mayús+← / → |
| Plegar o desplegar Variables (panel derecho) y la traza | Ctrl+B, Ctrl+J |
| Imprimir | Ctrl+P |

## Ejemplos

Los ejemplos son 23 archivos `.grafnet` editables, listos para simular. Se instalan al arrancar el programa en la carpeta `Documentos\GRAFCET Connect\GRAFCET\Ejemplos`. Para abrir uno, usa **Proyecto > Abrir…** y elígelo en esa carpeta. Puedes modificarlos y guardarlos. En **Propiedades del archivo…** figuran como archivos sin firma válida. Si modificas o borras un ejemplo, el programa no lo vuelve a copiar.

En «Marcha y paro» y «Encapsulación», pon `paro` a 1 antes de dar marcha. El contacto es normalmente cerrado y pulsar paro equivale a ponerlo a 0.

![Editor GRAFCET con la barra de favoritos y el diagrama completo de simultaneidad, con dos ramas en paralelo](docs/imagenes/captura_aula_simultaneidad.png)

*El ejemplo «Simultaneidad» en edición. Las ramas de Bomba1 y Bomba2 se sincronizan antes de volver a la etapa inicial.*

## Preguntas frecuentes

**¿Necesita internet?**
No. El programa funciona sin conexión. Solo usa la red si se conecta a un simulador de fábricas (por Modbus TCP o por conexión directa), en la dirección que se configure.

**¿Por qué avisa Windows?**
El programa no lleva firma digital de código. Windows lo muestra la primera vez. Véase [Descargar e instalar](#descargar-e-instalar).

**¿Qué es la firma del archivo?**
Un sello que permite comprobar si el archivo `.grafnet` conserva una firma válida para esta versión del programa. Consulta el estado en **Proyecto > Propiedades del archivo…**, en la fila **Sello**. Puedes abrir y guardar un archivo sin firma con normalidad. Al guardarlo seguirá sin firma.

**¿Por qué una variable Entera se redondea?**
Un simulador de fábricas puede enviar valores con decimales. Una variable Entera los redondea al entero más cercano y avisa. Para conservar los decimales, usa una variable Decimal.

**¿Es gratis?**
Sí. El programa se distribuye con licencia GPL-3.0, que permite usarlo, estudiarlo, modificarlo y redistribuirlo. Para usos que la GPL no permita, el autor ofrece licencias comerciales bajo petición (véase [Licencia](#licencia)).

## Comunicar un fallo

Los fallos y las sugerencias se comunican en las [Issues de GitHub](https://github.com/SrLaguarto/GRAFCET-Connect/issues). Indica la versión (**Ayuda > Acerca de GRAFCET Connect…**, que tiene el botón **Comunicar un fallo**) y los pasos para reproducirlo.

## Licencia

GRAFCET Connect se publica con la licencia **GPL-3.0**; el texto completo está en el fichero [LICENSE](LICENSE). El autor ofrece además **licencias comerciales bajo petición** para usarlo en un producto o servicio que no pueda cumplir la GPL-3.0; se piden a través de [GitHub](https://github.com/SrLaguarto).

Las contribuciones se aceptan según [CONTRIBUTING.md](CONTRIBUTING.md). Las bibliotecas de Qt (PySide6, LGPL v3) van en el programa como ficheros separados. Sus textos y los de los demás componentes de terceros están en la carpeta `licencias/` del programa. El programa se ofrece sin ninguna garantía.

## Para desarrolladores

La estructura del código, las comprobaciones, la convención de commits y la procedencia están en [docs/DESARROLLO.md](docs/DESARROLLO.md). Para contribuir, véase [CONTRIBUTING.md](CONTRIBUTING.md).

---

### Aviso legal
*Factory I/O es una marca registrada de Real Games. GRAFCET Connect es un proyecto independiente de código abierto y no está afiliado, patrocinado ni respaldado oficialmente por Real Games.*
