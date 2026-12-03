# 05. Trazabilidad requisito ↔ implementación ↔ prueba

Documento **generado** por `tools/generar_trazabilidad.py`; no editar a mano.

Generado el 2026-11-30T11:09:46+01:00 · Python 3.12.10 · Windows-11-10.0.26200-SP0 · 2171 pruebas ejecutadas, 3 fallos, 1 errores.

Leyenda: ✔ pasa · ◆ pasa según una decisión del responsable sobre una U (no es el oráculo del documento 11, que pedía detener; contraste U-01 pendiente) · ⛔ bloqueo por U verificado (el oráculo semántico sigue abierto) · ◐ parcial · ∅ capacidad no implementada en esta iteración (se verifica que no se ejecuta) · — no ejecutado · ✘ falla. **Un ✔ con oráculo I es provisional (U-01): no prueba conformidad.**

## Resumen

| Categoría del requisito | Nº |
|---|---|
| Implementado (P), verificable ya (`IMPL-P`) | 47 |
| Implementado como provisional (I; U-01) (`IMPL-I`) | 15 |
| Parcial (`PARCIAL`) | 9 |
| Implementado según decisión del responsable (U cerrada; contraste U-01 pendiente) (`IMPL-DEC`) | 5 |
| Bloqueado por U (bloqueo implementado) (`BLOQ-U`) | 0 |
| Pendiente de iteración (estructura hecha) (`PEND-ITER`) | 0 |
| Pendiente de interfaz (`PEND-UI`) | 0 |
| Pendiente de plataforma (U-10) (`PEND-PLT`) | 1 |
| Revisión documental (`DOC`) | 5 |

| Estado de los 102 casos del documento 11 | Nº |
|---|---|
| BLOQUEO VERIFICADO | 1 |
| NO EJECUTADO | 6 |
| PARCIAL | 7 |
| PASA | 76 |
| PASA SEGÚN DECISIÓN | 12 |

Pruebas suplementarias S-xx: 1778 casos, 1850 pruebas, 1847 pasan.

## Requisitos

| Requisito | Clase/prio. | Doc. | Categoría | Implementación | Casos | Nota |
|---|---|---|---|---|---|---|
| REQ-ALC-01 | P/alta | 01 | PARCIAL | editor, persistence, engine | T-21a ◐, T-24d ◐ | Ciclo principal sin servicios de terceros verificado sin interfaz (T-24d); falta la interfaz |
| REQ-ALC-02 | P/crítica | 01 | DOC | tools/comprobar_paquete.py | R-02 (documental), S-PKG ✔ | Parte automatizable de R-02: el paquete conserva exactamente los doce Markdown con sus huellas |
| REQ-ALC-03 | P/alta | 01 | IMPL-P | profile, declaration | R-01 (documental), S-DECL ✔ | Cada capacidad marcada provisional / no soportada con su motivo |
| REQ-NOR-01 | P/crítica | 01 | IMPL-P | profile, persistence, declaration | T-22e ✔, S-DECL ✔ | Base normativa declarada en el manifiesto; ejes de versión separados; no se sustituye silenciosamente |
| REQ-NOR-02 | P/crítica | 01 | IMPL-P | declaration | R-01 (documental), S-AJU05 ✔, S-AJU10 ✔, S-AJU11 ✔, S-CMP01 ✔, S-CMP04 ✔, S-CMP05 ✔, S-PRP07 ✔, S-OPT03a ✔, S-DECL ✔ | La declaración excluye toda materia con U crítica y nunca afirma conformidad; R-01 sigue siendo documental |
| REQ-CR-01 | P/crítica | 02 | DOC | tools/paquete.py | R-01 (documental) | Las fuentes y localizadores se conservan en el paquete; la matriz enlaza cada requisito con su documento |
| REQ-CR-02 | P/crítica | 02 | DOC | — | R-02 (documental), S-PKG ✔ | Esta implementación se ha hecho solo con el paquete; ver declaración de procedencia en docs/DESARROLLO.md |
| REQ-CR-03 | P/crítica | 02 | DOC | — | R-02 (documental) | No se ha detectado contaminación; procedimiento descrito en docs/DESARROLLO.md |
| REQ-CR-04 | P/alta | 02 | DOC | tests | R-01 (documental), S-NUC01 ✔, S-NUC05 ✔, S-NUC06 ✔ | Ningún oráculo procede de otro producto; los oráculos son los del documento 11 |
| REQ-MOD-01 | P/crítica | 03 | IMPL-P | model, persistence | T-21b ✔, T-22b ✔, S-CLI03 ✔ | IDs únicos, propietario y referencias existentes; duplicados/huérfanos impiden simular |
| REQ-MOD-02 | I/crítica | 03 | IMPL-I | model, editor | T-21b ✔, S-SAL07 ✔ | D-ALTERNANCIA; enlaces etapa→etapa como borrador (P-IMP-05) |
| REQ-MOD-03 | P/crítica | 03 | IMPL-P | editor | T-21c ✔, S-AFI04 ✔, S-AUC10 ✔, S-AUC11 ✔, S-EDI258 ✔, S-EDI259 ✔, S-EDI228 ✔, S-EDI229 ✔, S-EDI230 ✔, S-EDI231 ✔, S-EDI232 ✔, S-EDI233 ✔, S-EDI225 ✔, S-EDI07 ✔, S-EDI17 ✔, S-EDI194 ✔, S-EDI19 ✔, S-EDI20 ✔, S-EDI21 ✔, S-EDI23 ✔, S-EDI24 ✔, S-EDI26 ✔, S-EDI193 ✔, S-PAL03 ✔, S-CLQ10 ✔, S-CLI02 ✔, S-CLI13 ✔, S-VIS02 ✔, S-VIS14 ✔, S-COR09 ✔, S-SAL06 ✔, S-SAL08 ✔, S-SAL01 ✔, S-SAL02 ✔, S-SAL04 ✔, S-SAL05 ✔, S-SIM06 ✔, S-SIM15 ✔, S-SIM16 ✔, S-SIM17 ✔, S-SIM01 ✔, S-SIM02 ✔, S-SIM03 ✔, S-SIM04 ✔, S-SIM05 ✔, S-SIM10 ✔, S-SIM11 ✔, S-SIM12 ✔, S-SIM13 ✔, S-SIM19 ✔, S-SIM07 ✔, S-SIM08 ✔, S-SIM09 ✔ | Solo se conecta por operación explícita; la geometría no crea relaciones |
| REQ-MOD-04 | I/alta | 03 | IMPL-DEC | model, engine | T-03c ✔, T-10e ◆, T-01d ◆, S-FA09 ✔, S-U07 ✔, S-OPT03e ✔ | Sumideros I. U-07 cerrada por el responsable (comparador, 27-10-2026, P-IMP-22): fuente por evento una vez por flanco (6.3 A); sin etapas iniciales, fuente de nivel y transición sin lados no compilan (6.1 A, 6.2 A, 6.4 A) |
| REQ-MOD-05 | P/alta | 03 | IMPL-P | model, expressions, editor | T-09c ✔ | Texto libre conservado como descriptivo; D-EXP-PENDIENTE localizado |
| REQ-MOD-06 | P/crítica | 03 | IMPL-P | model, editor, engine | T-04c ✔, T-21d ✔, S-AUL18 ✔, S-AUL11 ✔, S-AUC05 ✔, S-AUC06 ✔, S-AUC07 ✔, S-AUC23 ✔, S-AUC24 ✔, S-EDI151 ✔ | Renombrar, mover u ordenar no cambia observables ni revisión semántica (H-13) |
| REQ-MOD-07 | I/alta | 03 | IMPL-I | model, hierarchy | T-18c ✔, T-19c ✔, S-EDI229 ✔, S-EDI171 ✔, S-EDI172 ✔, S-EDI173 ✔, S-EDI174 ✔, S-EDI179 ✔, S-EDI189 ✔, S-EDI139 ✔, S-EDI144 ✔, S-EDI145 ✔, S-EDI149 ✔, S-EDI154 ✔, S-EDI155 ✔, S-EDI158 ✔, S-EDI193 ✔, S-MTP01 ✔, S-MTP02 ✔, S-MTP03 ✔, S-H08 ✔ | Propiedad única de expansiones y recintos; recursión rechazada; la estructura se ejecuta (P-IMP-23) |
| REQ-SEM-01 | I/crítica | 04 | PARCIAL | engine | T-01a ✔, T-01b ✔, T-01c ✔, T-01d ◆, S-CMP02 ✔, S-FA03 ✔, S-U09 ✔, S-H07 ✔ | Situación inicial explícita y su cierre causal en τ=0: acciones al activar las iniciales, evolución inicial y temporizadores desde τ=0 (hoja 08, 1.1–1.4, P-IMP-19). Inicio vacío: no compila (6.1 A, P-IMP-22). Abierto: iniciales dentro de jerarquías (U-08) |
| REQ-SEM-02 | I/crítica | 04 | IMPL-I | engine | T-02c ✔, T-02a ✔, T-02b ✔, T-06a ✔, T-06b ✔, S-EDI230 ✔ | Validación y receptividad; imposición jerárquica pendiente de iteración |
| REQ-SEM-03 | I/crítica | 04 | IMPL-I | engine | T-03a ✔, T-03b ✔, T-03c ✔, T-03d ✔, T-06c ✔ | Cambio conjunto de precedentes y siguientes |
| REQ-SEM-04 | I/crítica | 04 | IMPL-I | engine | T-04a ✔, T-04b ✔, T-04c ✔, T-06a ✔, T-06b ✔, T-13d ✔ | Conjunto simultáneo completo; sin prioridad por orden |
| REQ-SEM-05 | I/crítica | 04 | IMPL-DEC | engine | T-05a ✔, T-05b ◆, S-H05 ✔ | Actividad I. Efectos decididos por el responsable (comparador, 27-10-2026, P-IMP-22): en permanencia o reactivación no se ejecutan acciones al activar ni al desactivar y la duración sigue (3.1 A, 3.2 A, 3.3 A; cierra H-05) |
| REQ-SEM-06 | I/crítica | 04 | IMPL-I | engine | T-07a ✔, T-07b ✔, T-07c ✔, S-EJ01 ✔, S-H09 ✔ | Etapas inestables sin pulso continuo; memorizadas conservadas; eventos en el recorrido según la lectura 5.1 (P-IMP-22) |
| REQ-SEM-07 | P/crítica | 04 | IMPL-P | engine | T-08a ✔, T-08b ✔, S-FA05 ✔, S-FIO29 ✔, S-FIO62 ✔, S-APP19 ✔, S-08a ✔, S-H09b ✔, S-OPT03c ✔ | D-LIM-EVOL recuperable, τ sin avanzar, sin falsa estabilidad (T-08a con su oráculo original desde la respuesta 1.2 A; S-08a) |
| REQ-SEM-08 | P/crítica | 04 | IMPL-P | engine, trace | T-04c ✔, T-23b ✔, T-24a ◐, S-U06 ✔ | Mismos observables con independencia de recorrido, geometría y control; entre sistemas: U-10 |
| REQ-SEM-09 | U/crítica | 04 | IMPL-DEC | engine | T-10d ◆, T-11b ⛔, T-15c ◆, S-AJU05 ✔, S-CMP01 ✔, S-CMP02 ✔, S-CMP03 ✔, S-CMP05 ✔, S-U05 ✔, S-OPT03a ✔, S-OPT03b ✔, S-OPT03c ✔ | U-05 (P-IMP-20) y U-03, U-04, U-06, U-07 (comparador, 27-10-2026, P-IMP-22) cerradas por el responsable; cada lectura sigue siendo seleccionable, «detener» incluida en el banco (P-IMP-15, P-IMP-21; el simulador de escritorio no la ofrece, P-IMP-30). Siguen deteniéndose los eventos internos y de franqueamiento (U-03), 0s/p/d2 y los vencimientos que dependen del orden (U-06) |
| REQ-ACT-01 | I/crítica | 05 | IMPL-I | engine | T-14a ✔, T-14b ✔, T-14c ✔, T-07a ✔, T-12c ✔, S-UIV01 ✔, S-FBR03 ✔, S-EDI317 ✔, S-EDI249 ✔, S-EDI224 ✔, S-EDI256 ✔, S-EDI304 ✔, S-EDI305 ✔, S-EDI240 ✔, S-EDI100 ✔, S-EDI102 ✔, S-EDI104 ✔, S-EDI105 ✔, S-EDI106 ✔, S-EDI114 ✔, S-EDI117 ✔, S-EDI123 ✔, S-EDI124 ✔, S-EDI126 ✔, S-EDI127 ✔, S-EDI128 ✔, S-EDI129 ✔, S-EDI130 ✔, S-EDI131 ✔, S-EDI132 ✔, S-EDI133 ✔, S-EDI134 ✔, S-EDI135 ✔, S-EDI136 ✔, S-EDI137 ✔, S-EDI189 ✔, S-EDI40 ✔, S-EDI44 ✔, S-EDI48 ✔, S-EDI58 ✔, S-EDI62 ✔, S-EDI70 ✔, S-EDI71 ✔, S-EDI72 ✔, S-EDI74 ✔, S-EDI75 ✔, S-EDI82 ✔, S-EDI83 ✔, S-EDI84 ✔, S-EDI86 ✔, S-EDI88 ✔, S-EDI89 ✔, S-EDI90 ✔, S-EDI91 ✔, S-EDI92 ✔, S-EDI93 ✔, S-EDI94 ✔, S-EDI95 ✔, S-EDI39 ✔, S-EDI98 ✔, S-CLQ08 ✔, S-CLQ09 ✔, S-CLI06 ✔, S-CLI10 ✔, S-VIS03 ✔, S-COR05 ✔, S-SEL01 ✔, S-SEL01b ✔, S-SEL02 ✔, S-SEL04 ✔, S-H10 ✔ | Disyunción sobre situación efectiva; una salida continua leída en una expresión vale según la situación del momento (comparador, 8.2 C; cierra H-10) |
| REQ-ACT-02 | I/crítica | 05 | IMPL-I | engine | T-15a ✔, T-15b ✔, T-01c ✔, T-07b ✔, T-07c ✔, T-18e ◐, S-UIV03 ✔, S-CMP02 ✔, S-EJ02 ✔, S-FA08 ✔, S-SAL03 ✔, S-U03 ✔, S-U05b ✔, S-U09 ✔, S-H07 ✔, S-H08c ✔ | Memorizadas por activación, desactivación y evento, también virtuales |
| REQ-ACT-03 | P/crítica | 05 | IMPL-P | model, engine | T-16a ✔, T-16b ✔, S-ESC01 ✔, S-ESC02 ✔ | D-ESCRITURA-CONFLICTO con autores y valores, sin prioridad oculta; un conflicto seguro impide compilar (P-IMP-16) y el resto se detiene en ejecución |
| REQ-ACT-04 | I/crítica | 05 | IMPL-I | model | T-16c ✔ | D-MODO-SALIDA en validación |
| REQ-ACT-05 | U/crítica | 05 | IMPL-DEC | engine, model | T-15c ◆, T-16d ◆, S-EJ01 ✔, S-U05 ✔, S-U05b ✔, S-ESC02 ✔ | Hoja 08, 2.1 C, 2.2 B, 2.3 A, 2.4 A y 2.5 A (P-IMP-20): conflicto si dos escriben a la vez, dependencia cruzada no compila, lo asignado se ve en el mismo instante y vale la última asignación |
| REQ-EVT-01 | I/crítica | 05 | IMPL-I | engine | T-10a ✔, T-10b ✔, T-10c ✔, T-10e ◆, S-EJ02 ✔ | Flancos sobre entradas en la 1.ª evolución; sin retención ni consumo exclusivo |
| REQ-EVT-02 | P/crítica | 05 | IMPL-P | scenario | T-10b ✔, T-13a ✔ | Lotes simultáneos frente a lotes ordenados; D-LOTE |
| REQ-EVT-03 | U/crítica | 05 | PARCIAL | model, engine | T-10d ◆, T-11a ◆, T-11b ⛔, T-05b ◆, S-CMP02 ✔, S-EJ01 ✔, S-EJ02 ✔, S-FA01 ✔, S-FA02 ✔, S-FA03 ✔, S-FA04 ✔, S-FA05 ✔, S-FA06 ✔, S-FA07 ✔, S-FA08 ✔, S-FA09 ✔, S-U03 ✔, S-H05 ✔, S-OPT03a ✔, S-OPT03b ✔, S-OPT03c ✔, S-OPT03e ✔ | Evento en el recorrido: lectura «situación anterior» por defecto; acciones por evento solo si la etapa estaba activa y no sale con él (comparador, 27-10-2026, 5.1–5.3, P-IMP-22; H-23). Eventos internos y de franqueamiento: U-03, bloqueados |
| REQ-EXP-01 | P/alta | 05 | IMPL-P | expressions, values | T-09a ✔, T-09b ✔, T-09c ✔, S-PAR01 ✔, S-PAR02 ✔, S-FIO12 ✔, S-FIO13 ✔, S-FIO71 ✔, S-FIO72 ✔, S-FIO73 ✔, S-DEC ✔, S-EXP ✔ | Tipos exactos, unidades, precedencia; sintaxis de literales P-IMP-06 |
| REQ-EXP-02 | P/crítica | 05 | IMPL-P | expressions, engine | T-09d ✔ | Evaluación pura |
| REQ-TMP-01 | P/crítica | 05 | IMPL-P | timeutil, values | T-12d ✔, T-24b ✔, S-AFI03 ✔, S-VIS06 ✔, S-VIS07 ✔, S-VIS09 ✔, S-EDI207 ✔, S-EDI210 ✔, S-EDI204 ✔, S-EDI205 ✔, S-EDI206 ✔, S-EDI41 ✔, S-EDI46 ✔, S-IEJ06 ✔, S-DEC ✔, S-COL01 ✔, S-COL07 ✔ | µs exactos, rango 0..2^63-1, sin redondeo |
| REQ-TMP-02 | I/crítica | 05 | IMPL-I | engine, model | T-12a ✔, T-12b ✔, T-12c ✔, T-12e ✔, T-12f ✔, T-13d ✔, S-AVI20 ✔, S-CIC01 ✔, S-CIC02 ✔, S-EDI75 ✔, S-RED05 ✔, S-RED14 ✔, S-FIO15 ✔, S-U09 ✔, S-12a ✔, S-H09 ✔, S-H09b ✔, S-VSIM11 ✔, S-VSIM12 ✔, S-VSIM13 ✔, S-VSIM01 ✔, S-VSIM02 ✔, S-VSIM03 ✔, S-VSIM04 ✔, S-VSIM05 ✔, S-VSIM06 ✔, S-VSIM07 ✔, S-VSIM08 ✔, S-VSIM09 ✔, S-VSIM10 ✔ | delay ordinario, limitadas, retardadas; duración de etapa inicial según T-12a/T-12c (H-02); salida y reentrada en el mismo instante sin interrumpir la duración (P-IMP-18); bases compuestas no soportadas (H-09) |
| REQ-TMP-03 | U/crítica | 05 | PARCIAL | engine, model | T-13b ◆, T-13c ◆, T-20a ◆, S-CMP02 ✔, S-PAR03 ✔, S-PAR04 ✔, S-U06 ✔, S-VSIM01 ✔, S-VSIM02 ✔, S-VSIM03 ✔, S-VSIM04 ✔, S-VSIM05 ✔, S-VSIM06 ✔, S-VSIM07 ✔, S-VSIM08 ✔, S-VSIM09 ✔, S-VSIM10 ✔ | Decidido (comparador, 27-10-2026, P-IMP-22): caída en el vencimiento → primero el vencimiento (4.1 A); rebote → sigue verdadera (4.2 A); lote y vencimiento independientes → juntos (4.3 A; cierra H-17); los tiempos de 0 s se quitan: 0s/p es p y 0s/p/7s es p/7s (chat, 4.4 revisada, P-IMP-28). Sigue en U-06: vencimientos simultáneos que dependen del orden |
| REQ-JER-01 | I/crítica | 06 | IMPL-I | engine, model | T-04c ✔, T-20b ✔, S-H08 ✔, S-H08c ✔ | Partición sin orden y XG derivada de sus etapas. Un parcial dentro de otro solo como recinto o expansión; sin encapsulante no compila (chat 27-10-2026, 8.1 C; cierra H-08) |
| REQ-JER-02 | I/crítica | 06 | IMPL-I | hierarchy, engine | T-17a ✔, T-17b ◐, S-FBR02 ✔, S-EDI253 ✔, S-EDI254 ✔, S-EDI255 ✔, S-EDI280 ✔, S-EDI281 ✔, S-EDI282 ✔, S-EDI284 ✔, S-EDI285 ✔, S-EDI303 ✔, S-EDI305 ✔, S-EDI306 ✔, S-EDI307 ✔, S-EDI308 ✔, S-EDI309 ✔, S-EDI328 ✔, S-EDI242 ✔, S-EDI183 ✔, S-EDI184 ✔, S-EDI190 ✔, S-EDI191 ✔, S-EDI192 ✔, S-EDI196 ✔, S-EDI142 ✔, S-EDI143 ✔, S-EDI146 ✔, S-EDI147 ✔, S-EDI300 ✔, S-EDI301 ✔, S-EDI302 ✔, S-MTP10 ✔, S-MTP11 ✔, S-MTP12 ✔, S-MTP13 ✔, S-PAL04 ✔, S-CLI01 ✔, S-CLI06 ✔, S-VIS13 ✔ | Forzado explícito, actual (captura), vacío e inicial; el destino no evoluciona mientras está vigente; la retirada libera desde la situación resultante (documento 06, P-IMP-23). Momento, temporizadores, recintos y acciones: U-08 (7.2–7.4, 7.8) |
| REQ-JER-03 | P/crítica | 06 | IMPL-P | model, hierarchy | T-17c ✔, T-17d ✔, S-EDI254 ✔, S-EDI284 ✔, S-EDI306 ✔, S-EDI328 ✔, S-EDI183 ✔, S-EDI146 ✔, S-FA01 ✔, S-CLI11 ✔ | Ciclos D-JERARQUIA-CICLO; conflicto posible avisado al validar y detenido al ejecutar (D-FORZADO-CONFLICTO) sin prioridad por ID |
| REQ-JER-04 | I/crítica | 06 | IMPL-I | model, hierarchy, engine | T-18a ✔, T-18b ✔, T-18c ✔, T-18e ◐, S-LEY02 ✔, S-VIS08 ✔, S-EDI286 ✔, S-EDI287 ✔, S-EDI296 ✔, S-EDI320 ✔, S-EDI325 ✔, S-EDI313 ✔, S-EDI258 ✔, S-EDI229 ✔, S-EDI273 ✔, S-EDI290 ✔, S-EDI227 ✔, S-EDI170 ✔, S-EDI171 ✔, S-EDI172 ✔, S-EDI173 ✔, S-EDI178 ✔, S-EDI180 ✔, S-EDI181 ✔, S-EDI182 ✔, S-EDI187 ✔, S-EDI194 ✔, S-EDI139 ✔, S-EDI140 ✔, S-EDI145 ✔, S-EDI193 ✔, S-IEJ01 ✔, S-IEJ06 ✔, S-MTP20 ✔, S-MTP21 ✔, S-MTP22 ✔, S-MTP23 ✔, S-MTP01 ✔, S-MTP02 ✔, S-MTP03 ✔, S-MTP04 ✔, S-CLI01 ✔, S-APP20 ✔ | Relación expandida: llegar activa la entrada, salir exige la salida; XM por la expansión; reentrada sin borrar memorias (P-IMP-23). Ramas residuales: U-08 (7.5). Iniciales en la expansión: se admiten (7.7 A, P-IMP-24) |
| REQ-JER-05 | I/crítica | 06 | IMPL-I | model, hierarchy | T-19a ✔, T-19b ✔, T-19c ✔, S-AJU01 ✔, S-LEY02 ✔, S-EDI286 ✔, S-EDI287 ✔, S-EDI296 ✔, S-EDI318 ✔, S-EDI319 ✔, S-EDI320 ✔, S-EDI325 ✔, S-EDI314 ✔, S-EDI274 ✔, S-EDI275 ✔, S-EDI312 ✔, S-EDI258 ✔, S-EDI229 ✔, S-EDI273 ✔, S-EDI290 ✔, S-EDI170 ✔, S-EDI174 ✔, S-EDI175 ✔, S-EDI176 ✔, S-EDI188 ✔, S-EDI196 ✔, S-EDI141 ✔, S-EDI144 ✔, S-EDI145 ✔, S-EDI150 ✔, S-EDI155 ✔, S-OTR02 ✔, S-OTR12 ✔, S-LAZ05 ✔, S-LAZ08 ✔, S-LAZ11 ✔, S-MTP20 ✔, S-MTP21 ✔, S-MTP22 ✔, S-MTP02 ✔, S-MTP03 ✔, S-MTP04 ✔, S-PAG38 ✔, S-PAG42 ✔, S-TEC08 ✔, S-CLI01 ✔, S-CLI09 ✔, S-CLI14 ✔, S-COL04 ✔ | Al arrancar, iniciales; al reentrar, enlaces de activación; al salir, se desactivan todos los descendientes (P-IMP-23). Encapsulante en permanencia: el contenido se mantiene (comparador, 3.4 A) |
| REQ-JER-06 | U/crítica | 06 | IMPL-DEC | hierarchy | T-18d ◆, T-20a ◆, T-20c ◆, S-EDI148 ✔, S-FA07 ✔ | Cerradas por el responsable: 7.2 B, 7.3 A, 7.4 C, 7.5 A, 7.6 B, 7.7 A y 7.8 A (P-IMP-24 a P-IMP-26). Vaciar por forzado un recinto con su encapsulante activa no se preguntó y se detiene (U-08) |
| REQ-JER-07 | P/alta | 06 | IMPL-P | editor, escritorio | T-21g —, T-24a ◐, S-DBR07 ✔, S-EDI316 ✔, S-EDI289 ✔, S-EDI291 ✔, S-EDI292 ✔, S-EDI293 ✔, S-EDI294 ✔, S-EDI177 ✔, S-EDI181 ✔, S-EDI185 ✔, S-EDI186 ✔, S-EDI152 ✔, S-EDI154 ✔, S-EDI157 ✔, S-PF105 ✔, S-PF106 ✔, S-XM6 ✔, S-XM7 ✔ | Plegar, desplegar y navegar entre jerarquías solo cambian la vista; el modelo y la ejecución se conservan (P-IMP-61, P-IMP-62) |
| REQ-EDT-01 | P/alta | 07 | PARCIAL | editor, persistence | T-21a ◐, S-AA5 ✔, S-ALC07 ✔, S-DBR08 ✔, S-DBR09 ✔, S-DBR11 ✔, S-DBR12 ✔, S-FBR06 ✔, S-USO05 ✔, S-EDI283 ✔, S-EDI308 ✔, S-EDI03 ✔, S-EDI04 ✔, S-EDI05 ✔, S-EDI08 ✔, S-EDI28 ✔, S-EDI32 ✔, S-EDI300 ✔, S-ESC04b ✔, S-ESC01 ✔, S-ESC02 ✔, S-ESC03 ✔, S-ESC04 ✔, S-ESC10 ✔, S-ESC11 ✔, S-ESC12 ✔, S-ESC13 ✔, S-ESC14 ✔, S-ESC15 ✔, S-ESC16 ✔, S-ESC17 ✔, S-ESC18 ✔, S-ESC52 ✔, S-ESC53 ✔, S-ESC54 ✔, S-ESC71 ✔, S-ESC72 ✔, S-ESC73 ✔, S-ESC74 ✔, S-ESC75 ✔, S-ESC20 ✔, S-ESC21 ✔, S-ESC22 ✔, S-ESC25 ✔, S-ESC27 ✔, S-ESC28 ✔, S-ESC29 ✔, S-ESC32 ✔, S-ESC60 ✔, S-ESC61 ✔, S-ESC62 ✔, S-ESC64 ✔, S-ESC05 ✔, S-ESC07 ✔, S-ESC08 ✔, S-ESC09 ✔, S-ESC43 ✔, S-ESC44 ✔, S-ESC45 ✔, S-ESC46 ✔, S-ESC47 ✔, S-ESC49 ✔, S-ESC50 ✔, S-ESC51 ✔, S-GFN08 ✔, S-GFN24 ✔, S-GFN25 ✔, S-LAM11 ✔, S-PAG17 ✔, S-PAG25 ✔, S-PAG30 ✔, S-PAG32 ✔, S-PAG35 ✔, S-PAG41 ✔, S-TEC10 ✔, S-TEC11 ✔, S-CLQ04 ✔, S-ESP04 ✔, S-APP06 ✔, S-APP18 ✔, S-MOD12 ✔ | Crear, abrir, guardar y duplicar sin interfaz; el simulador de escritorio abre proyectos y modelos, crea un grafcet nuevo, lo guarda y lo reabre (P-IMP-29, P-IMP-32), y pregunta antes de descartar cambios; sin duplicar desde la interfaz |
| REQ-EDT-02 | P/alta | 07 | IMPL-P | editor | T-21b ✔, T-21c ✔, S-AB2d ✔, S-AB3 ✔, S-AB3b ✔, S-AB3c ✔, S-AC2 ✔, S-AC1 ✔, S-AC4 ✔, S-AC5 ✔, S-AC8 ✔, S-UIV02 ✔, S-AFI08 ✔, S-AFI01 ✔, S-AFI02 ✔, S-AFI04 ✔, S-ARM01 ✔, S-ARM02 ✔, S-ARM04 ✔, S-ARM05 ✔, S-ARM06 ✔, S-AUL08 ✔, S-AUL19 ✔, S-AUL20 ✔, S-AUL02 ✔, S-AUL03 ✔, S-AUL04 ✔, S-AUL05 ✔, S-AUL06 ✔, S-AUL07 ✔, S-AUL13 ✔, S-AUL14 ✔, S-AUL15 ✔, S-AUL16 ✔, S-AUL18 ✔, S-AUL10 ✔, S-AUL11 ✔, S-AUL30 ✔, S-AUL31 ✔, S-AUL32 ✔, S-AUL33 ✔, S-AUL34 ✔, S-AUL35 ✔, S-AUL17 ✔, S-AUL17b ✔, S-AUL21 ✔, S-AUL22 ✔, S-AUL23 ✔, S-AUL24 ✔, S-AUL25 ✔, S-AUL26 ✔, S-AUL27 ✔, S-AUL28 ✔, S-AUL29 ✔, S-AUL01 ✔, S-AUC15 ✔, S-AUC16 ✔, S-AUC21 ✔, S-AUC25 ✔, S-AUC17 ✔, S-AUC18 ✔, S-AUC10 ✔, S-AUC13 ✔, S-AUC14 ✔, S-PUL02 ✔, S-PUL03 ✔, S-PUL04 ✔, S-PUL05 ✔, S-LEY01 ✔, S-LEY02 ✔, S-P8M20 ✔, S-P8M21 ✔, S-P8M10 ✔, S-P8M11 ✔, S-P8M12 ✔, S-P8M13 ✔, S-P8M01 ✔, S-P8M02 ✔, S-P8M03 ✔, S-P8M04 ✔, S-P8M05 ✔, S-P8M06 ✔, S-P8M07 ✔, S-DBR01 ✔, S-DBR02 ✔, S-DBR03 ✔, S-DBR04 ✔, S-DBR05 ✔, S-DBR06 ✔, S-DBR09 ✔, S-DBR13 ✔, S-FBR01 ✔, S-FBR04 ✔, S-RED26 ✔, S-RED28 ✔, S-VIS08 ✔, S-VIS10 ✔, S-EDI286 ✔, S-EDI287 ✔, S-EDI288 ✔, S-EDI296 ✔, S-EDI318 ✔, S-EDI319 ✔, S-EDI325 ✔, S-EDI313 ✔, S-EDI314 ✔, S-EDI315 ✔, S-EDI316 ✔, S-EDI317 ✔, S-EDI200 ✔, S-EDI201 ✔, S-EDI202 ✔, S-EDI203 ✔, S-EDI274 ✔, S-EDI275 ✔, S-EDI276 ✔, S-EDI213 ✔, S-EDI215 ✔, S-EDI216 ✔, S-EDI271 ✔, S-EDI321 ✔, S-EDI322 ✔, S-EDI323 ✔, S-EDI324 ✔, S-E1003 ✔, S-E1004 ✔, S-E1005 ✔, S-E1006 ✔, S-E1001 ✔, S-E1002 ✔, S-P8C20 ✔, S-P8C10 ✔, S-P8C11 ✔, S-P8C12 ✔, S-P8C13 ✔, S-P8C14 ✔, S-P8C15 ✔, S-P8C16 ✔, S-P8C50 ✔, S-P8C51 ✔, S-P8C52 ✔, S-P8C53 ✔, S-P8C40 ✔, S-P8C41 ✔, S-P8C01 ✔, S-P8C02 ✔, S-P8C03 ✔, S-P8C03b ✔, S-P8C04 ✔, S-P8C05 ✔, S-P8C30 ✔, S-EDI310 ✔, S-EDI311 ✔, S-EDI312 ✔, S-EDI326 ✔, S-EDI258 ✔, S-EDI259 ✔, S-EDI273 ✔, S-EDI290 ✔, S-EDI294 ✔, S-EDI247 ✔, S-EDI248 ✔, S-EDI249 ✔, S-EDI250 ✔, S-EDI251 ✔, S-EDI253 ✔, S-EDI254 ✔, S-EDI255 ✔, S-EDI256 ✔, S-EDI267 ✔, S-EDI280 ✔, S-EDI281 ✔, S-EDI282 ✔, S-EDI283 ✔, S-EDI285 ✔, S-EDI243 ✔, S-EDI244 ✔, S-EDI245 ✔, S-EDI246 ✔, S-EDI330 ✔, S-EDI303 ✔, S-EDI304 ✔, S-EDI305 ✔, S-EDI307 ✔, S-EDI309 ✔, S-EDI42 ✔, S-EDI50 ✔, S-EDI51 ✔, S-EDI54 ✔, S-EDI56 ✔, S-EDI57 ✔, S-EDI64 ✔, S-EDI97 ✔, S-EDI03 ✔, S-EDI100 ✔, S-EDI101 ✔, S-EDI105 ✔, S-EDI106 ✔, S-EDI10 ✔, S-EDI111 ✔, S-EDI112 ✔, S-EDI115 ✔, S-EDI116 ✔, S-EDI119 ✔, S-EDI11 ✔, S-EDI120 ✔, S-EDI123 ✔, S-EDI124 ✔, S-EDI126 ✔, S-EDI127 ✔, S-EDI128 ✔, S-EDI129 ✔, S-EDI12 ✔, S-EDI130 ✔, S-EDI131 ✔, S-EDI132 ✔, S-EDI133 ✔, S-EDI134 ✔, S-EDI135 ✔, S-EDI136 ✔, S-EDI137 ✔, S-EDI138 ✔, S-EDI13 ✔, S-EDI14 ✔, S-EDI15 ✔, S-EDI170 ✔, S-EDI171 ✔, S-EDI172 ✔, S-EDI174 ✔, S-EDI17 ✔, S-EDI180 ✔, S-EDI182 ✔, S-EDI183 ✔, S-EDI187 ✔, S-EDI18 ✔, S-EDI190 ✔, S-EDI194 ✔, S-EDI195 ✔, S-EDI19 ✔, S-EDI21 ✔, S-EDI24 ✔, S-EDI25 ✔, S-EDI28 ✔, S-EDI297 ✔, S-EDI298 ✔, S-EDI299 ✔, S-EDI29 ✔, S-EDI30 ✔, S-EDI31 ✔, S-EDI33 ✔, S-EDI34 ✔, S-EDI35 ✔, S-EDI36 ✔, S-EDI38 ✔, S-EDI41 ✔, S-EDI44 ✔, S-EDI48 ✔, S-EDI52 ✔, S-EDI53 ✔, S-EDI58 ✔, S-EDI59 ✔, S-EDI60 ✔, S-EDI61 ✔, S-EDI62 ✔, S-EDI63 ✔, S-EDI65 ✔, S-EDI66 ✔, S-EDI67 ✔, S-EDI68 ✔, S-EDI69 ✔, S-EDI70 ✔, S-EDI71 ✔, S-EDI72 ✔, S-EDI74 ✔, S-EDI82 ✔, S-EDI87 ✔, S-EDI88 ✔, S-EDI89 ✔, S-EDI90 ✔, S-EDI92 ✔, S-EDI93 ✔, S-EDI94 ✔, S-EDI95 ✔, S-EDI99 ✔, S-EDI16 ✔, S-EDI45 ✔, S-EDI46 ✔, S-EDI47 ✔, S-EDI01 ✔, S-EDI140 ✔, S-EDI141 ✔, S-EDI142 ✔, S-OTR01 ✔, S-OTR05 ✔, S-OTR06 ✔, S-OTR07 ✔, S-ESC40 ✔, S-ESC41 ✔, S-ETI02 ✔, S-ETI03 ✔, S-ETI01 ✔, S-P8B01 ✔, S-P8B02 ✔, S-P8B03 ✔, S-P8B04 ✔, S-P8B05 ✔, S-P8B06 ✔, S-P8B10 ✔, S-P8B11 ✔, S-P8B12 ✔, S-P8B13 ✔, S-P8B14 ✔, S-P8B20 ✔, S-P8B21 ✔, S-P8B22 ✔, S-P8B23 ✔, S-P8B24 ✔, S-P8B30 ✔, S-P8B40 ✔, S-P8B41 ✔, S-P8B42 ✔, S-P8F01 ✔, S-P8F02 ✔, S-P8F03 ✔, S-P8F05 ✔, S-G101 ✔, S-G112 ✔, S-LAZ01 ✔, S-LAZ02 ✔, S-LAZ03 ✔, S-LAZ05 ✔, S-LAZ06 ✔, S-LAZ09 ✔, S-EDI401 ✔, S-NES03 ✔, S-NES04 ✔, S-NES08 ✔, S-NSG02 ✔, S-NSG04 ✔, S-NSG08 ✔, S-NSG09 ✔, S-PAL01 ✔, S-PAL02 ✔, S-PAL03 ✔, S-PAL04 ✔, S-PAL07 ✔, S-PVU10 ✔, S-PVU11 ✔, S-PVU12 ✔, S-POP01 ✔, S-POP02 ✔, S-POP03 ✔, S-POP04 ✔, S-P801 ✔, S-P802 ✔, S-P803 ✔, S-P804 ✔, S-P805 ✔, S-P810 ✔, S-P811 ✔, S-P812 ✔, S-P813 ✔, S-P815 ✔, S-P816 ✔, S-PF101 ✔, S-PF103 ✔, S-PF104 ✔, S-PF105 ✔, S-PF108 ✔, S-PF109 ✔, S-PFL02 ✔, S-PFL03 ✔, S-PFL04 ✔, S-PFL07 ✔, S-PFL08 ✔, S-PFL09 ✔, S-PFL14 ✔, S-PFL15 ✔, S-PFL16 ✔, S-PFL18 ✔, S-PFL19 ✔, S-PFL20 ✔, S-PFL21 ✔, S-PFL22 ✔, S-PFL23 ✔, S-PFL24 ✔, S-PFL26 ✔, S-PFL29 ✔, S-PFL30 ✔, S-PFL31 ✔, S-PFL34 ✔, S-PFL35 ✔, S-VIS01 ✔, S-VIS02 ✔, S-VIS03 ✔, S-VIS04 ✔, S-VIS05 ✔, S-VIS11 ✔, S-VIS12 ✔, S-VIS13 ✔, S-VIS14 ✔, S-VIS15 ✔, S-COR05 ✔, S-COR07 ✔, S-COR09 ✔, S-COR11 ✔, S-REM08 ✔, S-REM09 ✔, S-SAL09 ✔, S-SAL04 ✔, S-SAL05 ✔, S-SEL02 ✔, S-SIM06 ✔, S-SIM01 ✔, S-SIM11 ✔, S-SIM12 ✔, S-SIM13 ✔, S-SIM19 ✔, S-SIM20 ✔, S-SIM07 ✔, S-SIM08 ✔, S-SIM09 ✔, S-W10 ✔, S-W11 ✔, S-W12 ✔, S-W13 ✔, S-W1 ✔, S-W2 ✔, S-W3 ✔, S-W4 ✔, S-W6 ✔, S-W7 ✔, S-W8 ✔, S-W9 ✔, S-XM8 ✔, S-XM1 ✔, S-XM2 ✔, S-XM3 ✔, S-XM4 ✔, S-X10 ✔, S-X11 ✔, S-X5 ✔, S-X6 ✔, S-X7 ✔, S-X8 ✔, S-X9 ✔, S-X12 ✔, S-X1 ✔, S-X2 ✔, S-X3 ✔, S-X4 ✔, S-Z17 ✔, S-Z2 ✔, S-Z4 ✔, S-Z6 ✔, S-Z7 ✔, S-Z8 ✔, S-COL06 ✔, S-COL02 ✔, S-COL03 ✔, S-COL04 ✔, S-COL08 ✔ | Insertar, conectar, editar; borrador inválido guardable; en la interfaz de escritorio: etapas, transiciones, enlaces y receptividades de un secuencial (P-IMP-32); selección, salto y repetición con el ratón (P-IMP-33), flechas y recorridos manuales persistentes (P-IMP-35), tramos verticales mínimos y transición que se agarra sin sacar rama (P-IMP-36), una flecha por lazo, imán y arrastre desde la paleta (P-IMP-37), receptividades con un programador por bloques y acciones desde la etapa (P-IMP-38); panel de acciones y jerarquías, pendientes |
| REQ-EDT-03 | P/alta | 07 | PARCIAL | editor | T-04c ✔, T-21c ✔, S-AB3 ✔, S-AB3b ✔, S-AB5 ✔, S-AC3 ✔, S-DRF03 ✔, S-DRF02 ✔, S-EDI247 ✔, S-EDI248 ✔, S-EDI251 ✔, S-EDI222 ✔, S-EDI223 ✔, S-EDI224 ✔, S-EDI225 ✔, S-EDI226 ✔, S-EDI227 ✔, S-EDI234 ✔, S-EDI235 ✔, S-EDI220 ✔, S-EDI221 ✔, S-EDI10 ✔, S-EDI188 ✔, S-EDI195 ✔, S-EDI29 ✔, S-EDI30 ✔, S-EDI37 ✔, S-EDI01 ✔, S-EDI152 ✔, S-OTR08 ✔, S-OTR12 ✔, S-LAZ01 ✔, S-LAZ04 ✔, S-LAZ07 ✔, S-LAZ08 ✔, S-LAZ09 ✔, S-LAZ10 ✔, S-LAZ11 ✔, S-LAZ12 ✔, S-PAL07 ✔, S-CLQ02 ✔, S-CLQ05 ✔, S-CLQ11 ✔, S-CLI07 ✔ | Mover, alinear, distribuir y deshacer; zoom en la vista del simulador (P-IMP-29); en la interfaz de escritorio, mover con rejilla de 20 y deshacer o rehacer (P-IMP-32); alinear y distribuir, pendientes en la interfaz |
| REQ-EDT-04 | P/crítica | 07 | IMPL-P | editor | T-21e ✔, S-AC6 ✔, S-AC7 ✔, S-AC9 ✔, S-AUL12 ✔, S-EDI158 ✔, S-OTR02 ✔, S-OTR11 ✔, S-CLQ01 ✔, S-CLQ02 ✔, S-CLQ03 ✔, S-CLQ04 ✔, S-CLQ05 ✔, S-CLQ06 ✔, S-CLQ07 ✔, S-CLQ08 ✔, S-CLQ09 ✔, S-CLQ10 ✔, S-CLQ11 ✔, S-CLI01 ✔, S-CLI02 ✔, S-CLI03 ✔, S-CLI04 ✔, S-CLI05 ✔, S-CLI06 ✔, S-CLI07 ✔, S-CLI08 ✔, S-CLI09 ✔, S-CLI10 ✔, S-CLI11 ✔, S-CLI12 ✔, S-CLI13 ✔, S-CLI14 ✔, S-COR01 ✔, S-COR06 ✔ | Copiar/pegar con IDs nuevos y decisión explícita de referencias externas |
| REQ-EDT-05 | P/crítica | 07 | IMPL-P | editor | T-21f ✔, S-AB2a ✔, S-AB2b ✔, S-AB5 ✔, S-AC4 ✔, S-AC6 ✔, S-DBR01 ✔, S-DBR02 ✔, S-DBR03 ✔, S-DBR04 ✔, S-DBR05 ✔, S-DBR06 ✔, S-DBR07 ✔, S-DBR10 ✔, S-EDI322 ✔, S-DRF03 ✔, S-DRF04 ✔, S-DRF01 ✔, S-E1003 ✔, S-P8C50 ✔, S-EDI233 ✔, S-EDI250 ✔, S-EDI254 ✔, S-EDI281 ✔, S-EDI282 ✔, S-EDI284 ✔, S-EDI243 ✔, S-EDI245 ✔, S-EDI220 ✔, S-EDI303 ✔, S-EDI304 ✔, S-EDI306 ✔, S-EDI307 ✔, S-EDI309 ✔, S-EDI328 ✔, S-EDI240 ✔, S-EDI241 ✔, S-EDI242 ✔, S-EDI05 ✔, S-EDI102 ✔, S-EDI171 ✔, S-EDI174 ✔, S-EDI178 ✔, S-EDI179 ✔, S-EDI183 ✔, S-EDI184 ✔, S-EDI188 ✔, S-EDI191 ✔, S-EDI196 ✔, S-EDI197 ✔, S-EDI139 ✔, S-EDI145 ✔, S-EDI147 ✔, S-EDI149 ✔, S-EDI150 ✔, S-EDI153 ✔, S-EDI300 ✔, S-EDI301 ✔, S-OTR01 ✔, S-OTR05 ✔, S-OTR11 ✔, S-ETI01 ✔, S-F1 ✔, S-GFN08 ✔, S-GFN10 ✔, S-GFN14 ✔, S-GFN20 ✔, S-IEJ03 ✔, S-LAM01 ✔, S-LAZ01 ✔, S-LAZ03 ✔, S-LAZ04 ✔, S-LAZ06 ✔, S-LAZ07 ✔, S-LAZ08 ✔, S-LAZ10 ✔, S-LAZ12 ✔, S-PAG04 ✔, S-PAG20 ✔, S-PAG24 ✔, S-PAG26 ✔, S-PAG31 ✔, S-PAG34 ✔, S-PAG39 ✔, S-PAG40 ✔, S-PLT05 ✔, S-TEC10 ✔, S-TEC02 ✔, S-CLQ01 ✔, S-CLQ05 ✔, S-CLQ06 ✔, S-CLQ11 ✔, S-CLI04 ✔, S-COR05 ✔, S-SAL06 ✔, S-SAL09 ✔ | Transacciones atómicas; fallo fuera del historial; rehacer descartado |
| REQ-EDT-06 | P/crítica | 07 | IMPL-P | editor | T-21d ✔, S-EDI08 ✔, S-EDI43 ✔, S-EDI151 ✔, S-EDI156 ✔ | Renombrar sin cambiar ID, usos actualizados, colisión diagnosticada, búsqueda con ruta |
| REQ-EDT-07 | P/alta | 07 | IMPL-P | editor | T-09b ✔, T-21d ✔, S-UIV04 ✔, S-RED02 ✔, S-AUL36 ✔, S-AUL37 ✔, S-AUL38 ✔, S-PUL01 ✔, S-USO04 ✔, S-RED11 ✔, S-RED21 ✔, S-EDI54 ✔, S-EDI103 ✔, S-EDI104 ✔, S-EDI111 ✔, S-EDI114 ✔, S-EDI117 ✔, S-EDI118 ✔, S-EDI260 ✔, S-EDI261 ✔, S-EDI262 ✔, S-EDI263 ✔, S-EDI264 ✔, S-EDI268 ✔, S-EDI40 ✔, S-EDI43 ✔, S-EDI49 ✔, S-EDI66 ✔, S-EDI79 ✔, S-EDI80 ✔, S-EDI85 ✔, S-EDI94 ✔, S-EDI96 ✔, S-EDI39 ✔, S-P8B03 ✔, S-IEJ04 ✔, S-IEJ07 ✔, S-IEJ08 ✔, S-MAP02 ✔, S-FIO76 ✔, S-FIO37 ✔, S-FIO38 ✔, S-FIO42 ✔, S-FIO67 ✔, S-NES01 ✔, S-NES02 ✔, S-NES03 ✔, S-NES05 ✔, S-NES06 ✔, S-NES07 ✔, S-NES09 ✔, S-NSG01 ✔, S-NSG02 ✔, S-NSG03 ✔, S-NSG04 ✔, S-NSG05 ✔, S-NSG06 ✔, S-NSG07 ✔, S-NSG09 ✔, S-PAN03 ✔, S-CLQ03 ✔, S-VIS15 ✔, S-REM02 ✔, S-APP14 ✔, S-APP16 ✔, S-Z12 ✔, S-VAR01 ✔, S-VAR02 ✔, S-VAR03 ✔, S-VAR04 ✔, S-VAR05 ✔, S-VAR06 ✔, S-VAR07 ✔, S-VAR08 ✔, S-MOD10 ✔ | Diccionario de variables y usos afectados por un cambio; en la interfaz de escritorio, panel de variables (nombre, papel, tipo, valor inicial, unidad, usos) y acciones de etapa con su diálogo (P-IMP-38) |
| REQ-EDT-08 | P/alta | 07 | IMPL-P | editor, escritorio | T-21g —, S-EDI316 ✔, S-EDI289 ✔, S-EDI291 ✔, S-EDI292 ✔, S-EDI293 ✔, S-EDI294 ✔, S-EDI177 ✔, S-EDI185 ✔, S-EDI186 ✔, S-EDI152 ✔, S-MTP23 ✔, S-MTP01 ✔ | Navegación entre macroetapas y encapsulantes con ruta visible y vuelta al contexto (P-IMP-61, P-IMP-62) |
| REQ-EDT-09 | P/alta | 07 | IMPL-P | diagnostics | T-21b ✔, T-09c ✔, S-AA1 ✔, S-AA2 ✔, S-AB1a ✔, S-AB1b ✔, S-AB1c ✔, S-AB1d ✔, S-AB2c ✔, S-AB4 ✔, S-UIV03 ✔, S-UIV05 ✔, S-UIV06 ✔, S-AJU01 ✔, S-AJU06 ✔, S-AJU07 ✔, S-AJU09 ✔, S-RED01 ✔, S-RED02 ✔, S-RED06 ✔, S-ALC01 ✔, S-ALC05 ✔, S-ALC06 ✔, S-ALC11 ✔, S-ANC01 ✔, S-ANC03 ✔, S-ANC04 ✔, S-ARR01 ✔, S-ARR02 ✔, S-ARR03 ✔, S-ARR04 ✔, S-AUL08 ✔, S-AUL09 ✔, S-AUC05 ✔, S-AUC09 ✔, S-AUC34 ✔, S-AUC35 ✔, S-AUC36 ✔, S-AUC37 ✔, S-AUC39 ✔, S-AUC40 ✔, S-AUC41 ✔, S-AUC43 ✔, S-AUC44 ✔, S-AUC45 ✔, S-AUC01 ✔, S-AUC02 ✔, S-AUC03 ✔, S-AUC04 ✔, S-AUC20 ✔, S-AUC22 ✔, S-AUC11 ✔, S-AUC13 ✔, S-SCR01 ✔, S-GIR01 ✔, S-GIR02 ✔, S-RCT01 ✔, S-AVI01 ✔, S-AVI03 ✔, S-AVI04 ✔, S-FAV06 ✔, S-FAV07 ✔, S-FAV08 ✔, S-P8M10 ✔, S-P8M01 ✔, S-DBR10 ✔, S-DBR11 ✔, S-DBR13 ✔, S-FBR01 ✔, S-FBR02 ✔, S-FBR03 ✔, S-FBR04 ✔, S-FBR05 ✔, S-FBR06 ✔, S-RED26 ✔, S-RED29 ✔, S-RED30 ✔, S-RED31 ✔, S-RED32 ✔, S-RED33 ✔, S-RED34 ✔, S-USO02 ✔, S-USO04 ✔, S-RED07 ✔, S-RED08 ✔, S-RED09 ✔, S-RED11 ✔, S-RED12 ✔, S-RED15 ✔, S-RED16 ✔, S-RED18 ✔, S-RED19 ✔, S-RED20 ✔, S-RED21 ✔, S-RED22 ✔, S-RED25 ✔, S-DRF04 ✔, S-DRF01 ✔, S-P8C31 ✔, S-EDI310 ✔, S-EDI311 ✔, S-EDI326 ✔, S-EDI327 ✔, S-EDI232 ✔, S-EDI255 ✔, S-EDI267 ✔, S-EDI06 ✔, S-EDI103 ✔, S-EDI112 ✔, S-EDI118 ✔, S-EDI119 ✔, S-EDI122 ✔, S-EDI136 ✔, S-EDI14 ✔, S-EDI174 ✔, S-EDI175 ✔, S-EDI178 ✔, S-EDI183 ✔, S-EDI185 ✔, S-EDI192 ✔, S-EDI261 ✔, S-EDI300 ✔, S-EDI73 ✔, S-EDI76 ✔, S-EDI76b ✔, S-EDI77 ✔, S-EDI78 ✔, S-EDI80 ✔, S-EDI81 ✔, S-EDI96 ✔, S-EDI02 ✔, S-EDI157 ✔, S-OTR03 ✔, S-OTR04 ✔, S-OTR09 ✔, S-OTR10 ✔, S-ERR01 ✔, S-ERR02 ✔, S-ERR03 ✔, S-ERR04 ✔, S-ERR06 ✔, S-ERR07 ✔, S-ERR08 ✔, S-ERR09 ✔, S-ESC90 ✔, S-ESC91 ✔, S-ESC92 ✔, S-ESC93 ✔, S-ESC94 ✔, S-ESC95 ✔, S-ESC50 ✔, S-ESC51 ✔, S-ESC55 ✔, S-ESC56 ✔, S-ESC57 ✔, S-ESC23 ✔, S-ESC24 ✔, S-ESC30 ✔, S-ESC31 ✔, S-ESC65 ✔, S-ESC63 ✔, S-ETI02 ✔, S-F119 ✔, S-H103 ✔, S-H116 ✔, S-FLT04 ✔, S-P8B15 ✔, S-P8B50 ✔, S-P8F02 ✔, S-P8F04 ✔, S-P8F05 ✔, S-GFN23 ✔, S-GFN24 ✔, S-IEJ02 ✔, S-G103 ✔, S-G110 ✔, S-G111 ✔, S-J101 ✔, S-J102 ✔, S-J106 ✔, S-MAP04 ✔, S-MTP10 ✔, S-MTP11 ✔, S-MTP12 ✔, S-MTP13 ✔, S-MTP20 ✔, S-MTP21 ✔, S-MTP22 ✔, S-MTP04 ✔, S-NES01 ✔, S-NES02 ✔, S-NES04 ✔, S-NES08 ✔, S-NSG01 ✔, S-NSG02 ✔, S-NSG08 ✔, S-OA01 ✔, S-OA02 ✔, S-OA04 ✔, S-OA05 ✔, S-OA07 ✔, S-PAN01 ✔, S-PAN03 ✔, S-PAN06 ✔, S-PAN07 ✔, S-PAN08 ✔, S-PAN10 ✔, S-PAN11 ✔, S-CLI12 ✔, S-PF102 ✔, S-PF107 ✔, S-PF110 ✔, S-PFL02 ✔, S-PFL05 ✔, S-PFL06 ✔, S-PFL17 ✔, S-PFL25 ✔, S-PFL27 ✔, S-PFL28 ✔, S-PFL32 ✔, S-PFL33 ✔, S-ESP14 ✔, S-VIS05 ✔, S-REG ✔, S-COR11 ✔, S-REM02 ✔, S-REM03 ✔, S-REM07 ✔, S-SAL07 ✔, S-SAL08 ✔, S-SEL01 ✔, S-SEL03 ✔, S-SEL05 ✔, S-SEL06 ✔, S-SEL07 ✔, S-SEL02 ✔, S-SIM15 ✔, S-SIM16 ✔, S-SIM18 ✔, S-SIM02 ✔, S-SIM03 ✔, S-SIM05 ✔, S-SIM10 ✔, S-SIM14 ✔, S-ESC01 ✔, S-W5 ✔, S-Z1 ✔, S-Z3 ✔, S-MOD01 ✔, S-MOD02 ✔, S-MOD03 ✔, S-MOD04 ✔, S-MOD05 ✔, S-MOD09 ✔, S-MOD10 ✔, S-MOD12 ✔, S-MOD13 ✔ | Código, gravedad, elemento, evidencia y corrección; panel de diagnósticos del editor de escritorio con clic que selecciona y centra el elemento (P-IMP-32); foco de teclado pendiente |
| REQ-EDT-10 | P/crítica | 07 | IMPL-P | persistence | T-22d ✔, S-UIV04 ✔, S-EDI197 ✔, S-OA03 ✔, S-Z5 ✔ | Recuperación separada cada 30 s si hay cambios, sin sobrescritura; conectada al editor de escritorio, que la ofrece al arrancar (P-IMP-32) |
| REQ-EDT-11 | P/alta | 07 | IMPL-P | escritorio/laminas | T-21h —, S-AJU08 ✔, S-ALC07 ✔, S-ALC08 ✔, S-EDI265 ✔, S-ERR05 ✔, S-F1 ✔, S-FLT05 ✔, S-G106 ✔, S-G107 ✔, S-G108 ✔, S-G109 ✔, S-G113 ✔, S-G114 ✔, S-G115 ✔, S-J109 ✔, S-J110 ✔, S-J111 ✔, S-LAM01 ✔, S-LAM02 ✔, S-LAM11 ✔, S-LAM03 ✔, S-LAM04 ✔, S-LAM05 ✔, S-LAM06 ✔, S-LAM07 ✔, S-LAM08 ✔, S-LAM09 ✔, S-LAM10 ✔, S-LAM12 ✔, S-LAM13 ✔, S-LAM14 ✔, S-LAM15 ✔, S-MAP05 ✔, S-PAG01 ✔, S-PAG02 ✔, S-PAG03 ✔, S-PAG04 ✔, S-PAG05 ✔, S-PAG06 ✔, S-PAG07 ✔, S-PAG08 ✔, S-PAG09 ✔, S-PAG10 ✔, S-PAG11 ✔, S-PAG12 ✔, S-PAG13 ✔, S-PAG14 ✔, S-PAG15 ✔, S-PAG16 ✔, S-PAG17 ✔, S-PAG18 ✔, S-PAG19 ✔, S-PAG20 ✔, S-PAG21 ✔, S-PAG22 ✔, S-PAG23 ✔, S-PAG24 ✔, S-PAG25 ✔, S-PAG26 ✔, S-PAG27 ✔, S-PAG28 ✔, S-PAG29 ✔, S-PAG30 ✔, S-PAG31 ✔, S-PAG32 ✔, S-PAG33 ✔, S-PAG34 ✔, S-PAG35 ✔, S-PAG36 ✔, S-PAG37 ✔, S-PAG38 ✔, S-PAG39 ✔, S-PAG40 ✔, S-PAG41 ✔, S-PAG42 ✔, S-PLT01 ✔, S-PLT02 ✔, S-PLT03 ✔, S-PLT04 ✔, S-PLT05 ✔, S-PLT06 ✔, S-PLT07 ✔, S-PLT08 ✔, S-PLT09 ✔, S-PLT10 ✔, S-PLT11 ✔, S-PLT12 ✔, S-PLT13 ✔, S-PLT14 ✔, S-PLT15 ✔, S-PLT16 ✔, S-PLT17 ✔, S-TEC10 ✔, S-TEC01 ✔, S-TEC02 ✔, S-TEC03 ✔, S-TEC04 ✔, S-TEC05 ✔, S-TEC06 ✔, S-TEC07 ✔, S-TEC08 ✔, S-TEC09 ✔, S-TEC12 ✔ | Láminas con marco y cajetín; exportación vectorial PDF y SVG sin elementos de edición e impresión (P-IMP-81, P-IMP-82) |
| REQ-EDT-12 | P/alta | 07 | IMPL-P | escritorio/navegacion | T-21g —, T-25a ◐, S-NAV04 ✔, S-NAV01 ✔, S-NAV02 ✔, S-NAV03 ✔, S-NAV05 ✔, S-NAV06 ✔ | Zoom, búsqueda Ctrl+F y filtros por parcial; sin vista general en miniatura por decisión del responsable (P-IMP-83) |
| REQ-EDT-13 | P/alta | 07 | IMPL-P | escritorio/navegacion, diagrama | T-26a —, T-26b —, S-AC10 ✔, S-IEJ05 ✔, S-ACC01 ✔, S-ACC02 ✔, S-ACC03 ✔, S-ACC04 ✔, S-ACC05 ✔, S-ACC06 ✔, S-ACC07 ✔, S-NAV07 ✔, S-CLQ01 ✔, S-CLQ03 ✔, S-CLQ07 ✔, S-Z15 ✔ | Recorrido y edición con teclado, foco visible y nombres accesibles (P-IMP-83) |
| REQ-EDT-14 | P/crítica | 07 | IMPL-P | editor, engine | T-23d ✔, S-AFI02 ✔, S-AFI04 ✔, S-ARM02 ✔, S-ARM04 ✔, S-EDI228 ✔, S-EDI252 ✔, S-EDI222 ✔, S-EDI223 ✔, S-EDI226 ✔, S-EDI234 ✔, S-EDI235 ✔, S-EDI246 ✔, S-EDI330 ✔, S-EDI220 ✔, S-EDI221 ✔, S-EDI03 ✔, S-EDI107 ✔, S-EDI108 ✔, S-EDI109 ✔, S-EDI73 ✔, S-NES05 ✔, S-NSG05 ✔ | Edición semántica = revisión nueva; la ejecución conserva la suya |
| REQ-SIM-01 | P/crítica | 08 | IMPL-P | engine | T-23a ✔, T-23b ✔, S-AA3 ✔, S-AA4 ✔, S-ESC26 ✔, S-ESC06 ✔, S-ESC42 ✔, S-ESC48 ✔, S-ESC80 ✔, S-ESC81 ✔, S-ESC82 ✔, S-ESC83 ✔, S-ESC84 ✔, S-ESC85 ✔, S-ESC86 ✔, S-ESC87 ✔, S-IEJ01 ✔, S-IEJ06 ✔, S-IEJ03 ✔, S-N2C4D01 ✔, S-NES03 ✔, S-NSG03 ✔, S-NUC11 ✔, S-NUC12 ✔, S-NUC13 ✔, S-NUC14 ✔, S-NUC07 ✔, S-NUC08 ✔, S-NUC15 ✔, S-NUC16 ✔ | Estados de sesión, pausas en frontera completa, microavance, puntos antes/después |
| REQ-SIM-02 | P/crítica | 08 | IMPL-P | scenario, engine | T-10b ✔, T-23c ✔, S-RED03 ✔, S-RED04 ✔, S-RED09 ✔, S-MAP07 ✔, S-FIO01 ✔, S-FIO06 ✔, S-FIO11 ✔, S-FIO09 ✔, S-FIO30 ✔, S-FIO51 ✔, S-FIO52 ✔, S-FIO59 ✔, S-FIO61 ✔, S-FIO64 ✔, S-FIO69 ✔, S-FIO16 ✔, S-FIO18 ✔, S-FIO27 ✔, S-FIO29 ✔, S-FIO31 ✔, S-FIO40 ✔, S-FIO47 ✔, S-FIO49 ✔, S-FIO50 ✔, S-FIO53 ✔, S-FIO60 ✔, S-FIO63 ✔, S-PUL01 ✔, S-PUL02 ✔, S-PUL03 ✔, S-PUL04 ✔, S-PUL05 ✔, S-PUL06 ✔, S-APP04 ✔, S-MOD07 ✔ | Escenarios y entradas manuales registradas con origen y ordinal |
| REQ-SIM-03 | P/alta | 08 | IMPL-P | engine | T-02a ✔, T-02b ✔, T-02c ✔, T-23a ✔, S-UIV01 ✔, S-UIV02 ✔, S-UIV05 ✔, S-AJU02 ✔, S-AJU03 ✔, S-RED01 ✔, S-RED03 ✔, S-AFI05 ✔, S-AFI06 ✔, S-AFI07 ✔, S-AFI08 ✔, S-AFI03 ✔, S-ANC02 ✔, S-FIO80 ✔, S-FIO81 ✔, S-FIO82 ✔, S-FIO83 ✔, S-FIO84 ✔, S-AUL17 ✔, S-AUL17b ✔, S-AUL16 ✔, S-AUC30 ✔, S-ACT04 ✔, S-ACT05 ✔, S-ACT06 ✔, S-ACT07 ✔, S-ACT08 ✔, S-ACT09 ✔, S-ACT10 ✔, S-IP03 ✔, S-IP04 ✔, S-IP05 ✔, S-IP06 ✔, S-IP07 ✔, S-IP09 ✔, S-IP10 ✔, S-IP01 ✔, S-IP02 ✔, S-IP08 ✔, S-LUZ01 ✔, S-PUL01 ✔, S-PUL06 ✔, S-ACT01 ✔, S-ACT02 ✔, S-ACT03 ✔, S-AVN01 ✔, S-AVN02 ✔, S-AVN03 ✔, S-AVN04 ✔, S-AVN05 ✔, S-AVN06 ✔, S-AVN07 ✔, S-AVN08 ✔, S-BAR02 ✔, S-BAR03 ✔, S-VIS06 ✔, S-VIS07 ✔, S-VIS10 ✔, S-VIS09 ✔, S-CHC01 ✘, S-CHC02 ✔, S-CIC01 ✔, S-CIC03 ✔, S-CIC04 ✔, S-CIC05 ✔, S-CIC06 ✔, S-CIC07 ✔, S-CIC08 ✔, S-CIC09 ✔, S-CIC11 ✔, S-CIC12 ✔, S-CIC13 ✔, S-CIC14 ✔, S-CIC10 ✔, S-USO01 ✔, S-USO02 ✔, S-USO03 ✔, S-USO05 ✔, S-RED07 ✔, S-RED09 ✔, S-RED13 ✔, S-RED14 ✔, S-RED17 ✔, S-EDI288 ✔, S-EDI207 ✔, S-EDI208 ✔, S-EDI209 ✔, S-EDI210 ✔, S-EDI211 ✔, S-EDI212 ✔, S-EDI315 ✔, S-EDI204 ✔, S-EDI213 ✔, S-EDI214 ✔, S-EDI215 ✔, S-EDI217 ✔, S-EDI218 ✔, S-EDI219 ✔, S-EDI269 ✔, S-EDI271 ✔, S-EDI289 ✔, S-EDI321 ✔, S-EDI323 ✔, S-EDI324 ✔, S-EDI327 ✔, S-EDI258 ✔, S-EDI229 ✔, S-EDI290 ✔, S-EDI252 ✔, S-EDI284 ✔, S-EDI306 ✔, S-EDI109 ✔, S-EDI113 ✔, S-EDI121 ✔, S-EDI182 ✔, S-EDI190 ✔, S-EDI191 ✔, S-EDI22 ✔, S-EDI265 ✔, S-EDI266 ✔, S-EDI270 ✔, S-EDI27 ✔, S-EDI297 ✔, S-EDI298 ✔, S-EDI299 ✔, S-EDI32 ✔, S-EDI40 ✔, S-EDI78 ✔, S-ERR02 ✔, S-FLT01 ✔, S-FLT02 ✔, S-FLT03 ✔, S-HIL01 ✔, S-HIL02 ✔, S-HIL03 ✔, S-HIL04 ✔, S-HIL05 ✔, S-G102 ✔, S-G104 ✔, S-J102 ✔, S-RED02 ✔, S-RED06 ✔, S-RED16 ✔, S-RED04 ✔, S-RED08 ✔, S-RED10 ✔, S-RED11 ✔, S-RED12 ✔, S-RED15 ✔, S-RED18 ✔, S-MAP02 ✔, S-MAP03 ✔, S-MAP06 ✔, S-MAP08 ✔, S-MAP01 ✔, S-MAP11 ✔, S-FIO76 ✔, S-FIO77 ✔, S-FIO78 ✔, S-FIO78b ✔, S-FIO79 ✔, S-FIO36 ✔, S-FIO51 ✔, S-FIO64 ✔, S-FIO65 ✔, S-FIO68 ✔, S-FIO08 ✔, S-FIO16 ✔, S-FIO17 ✔, S-FIO19 ✔, S-FIO20 ✔, S-FIO22 ✔, S-FIO24 ✔, S-FIO25 ✔, S-FIO27 ✔, S-FIO28 ✔, S-FIO30 ✔, S-FIO31 ✔, S-FIO32 ✔, S-FIO33 ✔, S-FIO34 ✔, S-FIO35 ✔, S-FIO37 ✔, S-FIO38 ✔, S-FIO39 ✔, S-FIO40 ✔, S-FIO41 ✔, S-FIO42 ✔, S-FIO43 ✔, S-FIO44 ✔, S-FIO45 ✔, S-FIO46 ✔, S-FIO47 ✔, S-FIO48 ✔, S-FIO49 ✔, S-FIO53 ✔, S-FIO54 ✔, S-FIO55 ✔, S-FIO57 ✔, S-FIO60 ✔, S-FIO63 ✔, S-FIO66 ✔, S-FIO67 ✔, S-POP04 ✔, S-PAN08 ✔, S-PAG02 ✔, S-ESP01 ✔, S-ESP02 ✔, S-ESP03 ✔, S-ESP05 ✔, S-ESP06 ✔, S-ESP07 ✔, S-ESP08 ✔, S-ESP09 ✔, S-ESP10 ✔, S-ESP12 ✔, S-ESP14 ✔, S-CTL01 ✔, S-CTL02 ✔, S-PUL04 ✔, S-VIS04 ✔, S-COR02 ✔, S-COR03 ✔, S-COR04 ✔, S-COR10 ✔, S-COR08 ✔, S-REM04 ✔, S-REM05 ✔, S-REM06 ✔, S-REM08 ✔, S-REM09 ✔, S-SAL01 ✔, S-SAL02 ✔, S-SAL03 ✔, S-APP14 ✔, S-APP15 ✔, S-APP05 ✔, S-APP09 ✔, S-APP10 ✔, S-APP11 ✔, S-APP12 ✔, S-APP13 ✔, S-APP16 ✔, S-APP17 ✔, S-APP18 ✔, S-APP19 ✔, S-APP20 ✔, S-SIM12 ✔, S-SIM07 ✔, S-SIM08 ✔, S-Z10 ✔, S-COL06 ✔, S-COL01 ✔, S-COL02 ✔, S-COL03 ✔, S-COL05 ✔, S-COL07 ✔, S-COL08 ✔, S-MOD01 ✔, S-MOD02 ✔, S-MOD04 ✔, S-MOD06 ✔, S-MOD07 ✔, S-MOD08 ✔, S-MOD13 ✔ | Observación de actividad, validación, receptividad y franqueamiento |
| REQ-SIM-04 | P/crítica | 08 | IMPL-P | engine | T-23c ✔, T-22f ✔, T-23f ✔, S-AFI07 ✔, S-FIO21 ✔, S-FIO30 ✔, S-FIO58 ✔, S-FIO59 ✔, S-FIO69 ✔, S-ESP13 ✔, S-CTL01 ✔, S-CTL02 ✔, S-REM06 ✔, S-APP17 ✔, S-OPT03d ✔, S-MOD06 ✔ | Instantánea con Z completo y compatibilidad exacta; dentro de recorrido D-INSTANTANEA-FASE |
| REQ-SIM-05 | P/crítica | 08 | IMPL-P | trace | T-04a ✔, T-22g ✔, S-OPT03b ✔ | Traza con conjuntos E, causas, cierre y digest |
| REQ-SIM-06 | P/crítica | 08 | IMPL-P | engine | T-09d ✔, T-23b ✔ | Observar y pausar no modifican comportamiento |
| REQ-SIM-07 | P/crítica | 08 | IMPL-P | engine | T-23e ✔ | Intervención E en pausa estable, rama auditable |
| REQ-SIM-08 | P/alta | 08 | IMPL-P | diagnostics, engine | T-08a ✔, T-08b ✔, T-16a ✔, S-AUC12 ✔, S-AVI01 ✔, S-AVI02 ✔, S-08a ✔ | Evidencia y corrección recomendada en cada diagnóstico |
| REQ-DAT-01 | P/crítica | 09 | IMPL-P | model, persistence, ids | T-22b ✔, T-21e ✔, S-DBR08 ✔, S-FBR05 ✔, S-GFN01 ✔, S-GFN02 ✔, S-GFN03 ✔, S-EDI251 ✔, S-EDI283 ✔, S-EDI308 ✔, S-EDI107 ✔, S-EDI118 ✔, S-EDI124 ✔, S-EDI179 ✔, S-EDI73 ✔, S-EDI77 ✔, S-EDI82 ✔, S-EDI91 ✔, S-EDI98 ✔, S-EDI302 ✔, S-GFN11 ✔, S-GFN14 ✔, S-GFN20 ✔, S-G105 ✔, S-LAM09 ✔, S-MTP23 ✔, S-NES05 ✔, S-NES09 ✔, S-NSG05 ✔, S-CLI05 ✔, S-PUL03 ✔, S-H12 ✔ | Identidades, referencias y propiedad; nombres hexadecimales (H-12) |
| REQ-DAT-02 | P/crítica | 09 | IMPL-P | persistence | T-22a ✔, S-AJU02 ✔, S-AJU03 ✔, S-ALC05 ✔, S-ALC09 ✔, S-ALC10 ✔, S-AUL17 ✔, S-AUL12 ✔, S-AUC21 ✔, S-AUC08 ✔, S-AUC12 ✔, S-DBR11 ✔, S-DBR12 ✔, S-CMP04 ✔, S-GFN01 ✔, S-GFN03 ✔, S-GFN04 ✔, S-GFN07 ✔, S-GFN16 ✔, S-GFN17 ✔, S-GFN18 ✔, S-USO03 ✔, S-USO05 ✔, S-DRF04 ✔, S-EDI04 ✔, S-EDI154 ✔, S-EDI302 ✔, S-OTR06 ✔, S-OTR10 ✔, S-OTR13 ✔, S-ESC70 ✔, S-ETI03 ✔, S-GFN10 ✔, S-GFN11 ✔, S-GFN12 ✔, S-GFN19 ✔, S-GFN25 ✔, S-GFN30 ✔, S-GFN31 ✔, S-GFN32 ✔, S-GFN33 ✔, S-GFN34 ✔, S-G112 ✔, S-J109 ✔, S-LAM01 ✔, S-LAM02 ✔, S-LAM12 ✔, S-RED06 ✔, S-FIO04 ✔, S-FIO23 ✔, S-FIO26 ✔, S-FIO56 ✔, S-FIO57 ✔, S-FIO24 ✔, S-FIO41 ✔, S-FIO46 ✔, S-NUC02 ✔, S-NUC03 ✔, S-NUC04 ✔, S-NUC09 ✔, S-NUC10 ✔, S-PAG03 ✔, S-PAG08 ✔, S-PAG11 ✔, S-PAG18 ✔, S-PAG19 ✔, S-PAG23 ✔, S-PAG28 ✔, S-PAG33 ✔, S-PAG37 ✔, S-PAG39 ✔, S-PLT01 ✔, S-PLT05 ✔, S-PLT11 ✔, S-PLT12 ✔, S-TEC11 ✔, S-TEC02 ✔, S-TEC03 ✔, S-TEC07 ✔, S-PRP20 ✔, S-PRP21 ✔, S-PRP22 ✔, S-PRP23 ✔, S-PRP01 ✔, S-PRP02 ✔, S-PRP03 ✔, S-PRP04 ✔, S-PRP05 ✔, S-PRP06 ✔, S-RSL01 ✔, S-RSL02 ✔, S-RSL03 ✔, S-RSL04 ✔, S-RSL05 ✔, S-ESP02 ✔, S-ESP03 ✔, S-ESP04 ✔, S-ESP10 ✔, S-ESP11 ✔, S-ESP13 ✔, S-REM04 ✔, S-APP01 ✔, S-APP06 ✔, S-SIM04 ✔ | Ida y vuelta conserva significado, notas y vista (formato 0.1 provisional, U-11) |
| REQ-DAT-03 | P/crítica | 09 | IMPL-P | persistence | T-22c ✔, T-22e ✔, S-APP02 ✔ | Versión mayor/menor, desconocidos y migración con copia e informe |
| REQ-DAT-04 | P/crítica | 09 | IMPL-P | engine | T-22f ✔, T-23c ✔, T-23f ✔, S-OPT03d ✔ | Instantánea íntegra y compatibilidad exacta; campos U no aplicables declarados |
| REQ-DAT-05 | P/crítica | 09 | IMPL-P | canonical, timeutil | T-24a ◐, T-24b ✔, S-CAN01 ✔, S-CAN02 ✔, S-CAN ✔ | Representación canónica y SHA-256 independientes de región |
| REQ-DAT-06 | P/crítica | 09 | IMPL-P | canonical, persistence, expressions | T-25b ✔, T-25c ✔, S-RUT01 ✔, S-RUT02 ✔, S-CAN ✔ | Sin código ejecutable, sin rutas fuera de raíz, límites previos |
| REQ-DAT-07 | P/crítica | 09 | IMPL-P | persistence | T-22d ✔ | Guardado atómico con diario; recuperación del último válido |
| REQ-DAT-08 | P/crítica | 09 | IMPL-P | model, trace | T-09c ✔, T-22g ✔, S-CAN02 ✔, S-CLI08 ✔ | Divergencia texto-significado y trazas truncadas |
| REQ-ARQ-01 | P/crítica | 10 | IMPL-P | todo el núcleo | T-23b ✔, T-24a ◐, S-CAP01 ✔, S-CAP02 ✔, S-CAP03 ✔, S-CAP04 ✔ | Todo el contrato se verifica sin interfaz (esta batería) |
| REQ-PLT-01 | P/crítica | 10 | PEND-PLT | trace | T-24a ◐ | Trazas canónicas deterministas en Windows; comparación en macOS/Linux pendiente (U-10) |
| REQ-PLT-02 | P/alta | 10 | PARCIAL | timeutil, persistence | T-24b ✔, T-24c ◐, S-H12 ✔ | Región, Unicode, rutas y mayúsculas verificados en Windows; de momento solo Windows 10 y 11 (P-IMP-85); otros sistemas U-10 |
| REQ-PLT-03 | P/alta | 10 | PARCIAL | todo el núcleo | T-24d ◐, T-24e — | Sin conexión verificado; versión portable para Windows sin instalador (P-IMP-29); proyectos .grafnet versionados y misma clave de sello entre versiones (P-IMP-80); comprobación con el ejecutable de entrega pendiente |
| REQ-PLT-04 | P/alta | 10 | PARCIAL | model, persistence, tools/medir_presupuestos.py | T-25a ◐, T-25d — | Límites aplicados; medición indicativa; medición declarada en el equipo del responsable en la entrega (P-IMP-85) |
| REQ-ROB-01 | P/crítica | 10 | IMPL-P | model, engine, persistence | T-08a ✔, T-08b ✔, T-25a ◐, S-USO01 ✔, S-MAP04 ✔, S-FIO02 ✔, S-FIO03 ✔, S-FIO14 ✔, S-FIO07 ✔, S-FIO70 ✔, S-FIO71 ✔, S-FIO71b ✔, S-FIO74 ✔, S-FIO75 ✔, S-FIO77 ✔, S-FIO79 ✔, S-FIO10 ✔, S-FIO36 ✔, S-FIO52 ✔, S-FIO61 ✔, S-FIO65 ✔, S-FIO68 ✔, S-FIO69 ✔, S-FIO05 ✔, S-FIO56 ✔, S-FIO50 ✔, S-FIO53 ✔, S-FIO54 ✔, S-FIO55 ✔, S-FIO57 ✔, S-FIO62 ✔, S-ESP11 ✔, S-ESP12 ✔, S-COR03 ✔, S-08a ✔ | Límites de datos y de evolución diagnosticados sin alterar significado |
| REQ-ROB-02 | P/crítica | 10 | IMPL-P | persistence, canonical | T-22d ✔, T-25b ✔, T-25c ✔, S-APP02 ✔ | Archivos fallidos preservan la última revisión válida y no ejecutan cargas |

## Casos del documento 11

| Caso | Requisitos | Oráculo (11) | Resultado | Pruebas | Observación |
|---|---|---|---|---|---|
| T-01a | REQ-SEM-01 | I | PASA (oráculo I) | `test_T01a_situacion_inicial_explicita` |  |
| T-01b | REQ-SEM-01 | I | PASA (oráculo I) | `test_T01b_orden_de_archivo_irrelevante` |  |
| T-01c | REQ-SEM-01, REQ-ACT-02 | P/I parcial | PASA (oráculo P/I parcial) | `test_T01c_restaurar_conserva_memoria_reiniciar_la_pone_a_cero` | restaurar y reiniciar; las acciones al activar las iniciales ya se ejecutan (1.1 A) |
| T-01d | REQ-SEM-01, REQ-MOD-04 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T01d_sin_iniciales_no_compila` | comparador, 27-10-2026, 6.1 A: sin etapas iniciales no compila; no se inventa etapa inicial. Con «detener», U-07 |
| T-02a | REQ-SEM-02 | I | PASA (oráculo I) | `test_T02a_receptividad_sin_validacion` |  |
| T-02b | REQ-SEM-02 | I | PASA (oráculo I) | `test_T02b_validacion_sin_receptividad` |  |
| T-02c | REQ-SEM-02 | I | PASA (oráculo I) | `test_T02c_franqueamiento_inmediato` |  |
| T-03a | REQ-SEM-03 | I | PASA (oráculo I) | `test_T03a_divergencia_en_y_activa_el_conjunto` |  |
| T-03b | REQ-SEM-03 | I | PASA (oráculo I) | `test_T03b_sincronizacion_desactiva_conjuntamente` |  |
| T-03c | REQ-SEM-03, REQ-MOD-04 | I | PASA (oráculo I) | `test_T03c_transicion_sumidero` |  |
| T-03d | REQ-SEM-03 | I | PASA (oráculo I) | `test_T03d_rama_no_recorrida_no_contribuye` |  |
| T-04a | REQ-SEM-04 | I | PASA (oráculo I) | `test_T04a_transiciones_independientes_simultaneas` |  |
| T-04b | REQ-SEM-04 | I | PASA (oráculo I) | `test_T04b_sin_exclusion_automatica` |  |
| T-04c | REQ-SEM-08, REQ-MOD-06 | P | PASA (oráculo P) | `test_T04c_presentacion_orden_y_parciales_no_cambian_observables` |  |
| T-05a | REQ-SEM-05 | I | PASA (oráculo I) | `test_T05a_permanencia_activa` |  |
| T-05b | REQ-SEM-05, REQ-EVT-03 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T05b_efectos_de_permanencia_decididos` | comparador, 27-10-2026, 3.1 A: la permanencia no ejecuta acciones (no se asumen dos cambios de actividad); p sigue a 1 y u vuelve a franquear en la evolución siguiente. Con «detener», U-04 |
| T-06a | REQ-SEM-02, REQ-SEM-04 | I | PASA (oráculo I) | `test_T06a_sincronizacion_incompleta` |  |
| T-06b | REQ-SEM-02, REQ-SEM-04 | I | PASA (oráculo I) | `test_T06b_recorrido_hasta_sincronizar` |  |
| T-06c | REQ-SEM-03 | I | PASA (oráculo I) | `test_T06c_paralelismo_y_sincronizacion` |  |
| T-07a | REQ-SEM-06, REQ-ACT-01 | I | PASA (oráculo I) | `test_T07a_etapa_virtual_sin_pulso` |  |
| T-07b | REQ-SEM-06, REQ-ACT-02 | I | PASA (oráculo I) | `test_T07b_memorizada_al_activar_etapa_virtual` |  |
| T-07c | REQ-SEM-06, REQ-ACT-02 | I | PASA (oráculo I) | `test_T07c_memorizada_al_desactivar_etapa_virtual` |  |
| T-08a | REQ-SEM-07, REQ-ROB-01 | P | PASA (oráculo P) | `test_T08a_ciclo_instantaneo_al_arrancar` | oráculo original ejecutable desde la respuesta 1.2 A de la hoja 08 (cierra H-03) |
| T-08b | REQ-SEM-07 | P | PASA (oráculo P) | `test_T08b_espera_estable_no_es_divergencia` |  |
| T-09a | REQ-EXP-01 | P | PASA (oráculo P) | `test_T09a_precedencia` |  |
| T-09b | REQ-EXP-01, REQ-EDT-07 | P | PASA (oráculo P) | `test_T09b_unidades_y_tipos` |  |
| T-09c | REQ-MOD-05, REQ-DAT-08 | P | PASA (oráculo P) | `test_T09c_texto_pendiente_y_divergencia_se_guardan` |  |
| T-09d | REQ-EXP-02, REQ-SIM-06 | P | PASA (oráculo P) | `test_T09d_observar_no_modifica_estado` |  |
| T-10a | REQ-EVT-01 | I | PASA (oráculo I) | `test_T10a_sin_flanco_al_arrancar` |  |
| T-10b | REQ-EVT-01, REQ-EVT-02 | I/P | PASA (oráculo I/P) | `test_T10b_lote_simultaneo_frente_a_lotes_ordenados` |  |
| T-10c | REQ-EVT-01 | I | PASA (oráculo I) | `test_T10c_flanco_no_se_retiene` |  |
| T-10d | REQ-EVT-03, REQ-SEM-09 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T10d_alcance_causal_del_evento_situacion_anterior` | comparador, 27-10-2026, 5.1: lectura «situación anterior», de las alternativas del caso (B o C) queda en B. Con «detener», U-03 |
| T-10e | REQ-EVT-01, REQ-MOD-04 | I/B parcial | PASA SEGÚN DECISIÓN (en el documento 11: I/B parcial, depende de U) | `test_T10e_fuentes_por_evento_una_vez_por_flanco` | parte I: E={t,u} con el mismo evento; repetición decidida (comparador, 27-10-2026, 6.3 A): una vez por flanco. Con «detener», U-07 |
| T-11a | REQ-EVT-03 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T11a_permanencia_y_franqueamiento_separados` | E={t,u} en la primera evolución; la permanencia de B no ejecuta acciones (comparador, 27-10-2026, 3.1 A). Con «detener», U-04 |
| T-11b | REQ-EVT-03, REQ-SEM-09 | B | BLOQUEO VERIFICADO | `test_T11b_evento_de_franqueamiento_bloqueo_U03` | U-03 |
| T-12a | REQ-TMP-02 | I | PASA (oráculo I) | `test_T12a_retardo_exacto_sin_cuantizacion` | duración de etapa inicial según el oráculo (H-02); lectura de «B a 2000001» (H-11) |
| T-12b | REQ-TMP-02 | I | PASA (oráculo I) | `test_T12b_pulso_breve_no_activa` |  |
| T-12c | REQ-TMP-02, REQ-ACT-01 | I | PASA (oráculo I) | `test_T12c_accion_limitada` | duración de etapa inicial según el oráculo (H-02) |
| T-12d | REQ-TMP-01 | P | PASA (oráculo P) | `test_T12d_tiempo_exacto_rechazos` |  |
| T-12e | REQ-TMP-02 | I | PASA (oráculo I) | `test_T12e_retardo_de_conexion_y_desconexion` |  |
| T-12f | REQ-TMP-02 | I | PASA (oráculo I) | `test_T12f_reentrada_inicia_intervalo_nuevo` |  |
| T-13a | REQ-EVT-02 | P | PASA (oráculo P) | `test_T13a_lote_con_dos_escrituras` |  |
| T-13b | REQ-TMP-03 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T13b_caida_exacta_en_el_vencimiento_franquea` | comparador, 27-10-2026, 4.1 A: primero el vencimiento, franquea (también con p verdadera desde el arranque, 1.3 A). Con «detener», U-06 |
| T-13c | REQ-TMP-03 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T13c_rebote_durante_desconexion_sigue_verdadera` | comparador, 27-10-2026, 4.2 A: la nueva subida anula la desconexión; verdadera a 5 s sin nuevo plazo. Con «detener», U-06 |
| T-13d | REQ-TMP-02, REQ-SEM-04 | I | PASA (oráculo I) | `test_T13d_vencimientos_simultaneos_misma_frontera` |  |
| T-14a | REQ-ACT-01 | I | PASA (oráculo I) | `test_T14a_disyuncion_de_contribuciones` |  |
| T-14b | REQ-ACT-01 | I | PASA (oráculo I) | `test_T14b_continua_sin_memoria` |  |
| T-14c | REQ-ACT-01 | I | PASA (oráculo I) | `test_T14c_condicion_continua_con_evento` | segunda parte = T-07a |
| T-15a | REQ-ACT-02 | I | PASA (oráculo I) | `test_T15a_memorizada_conserva_valor` |  |
| T-15b | REQ-ACT-02 | I | PASA (oráculo I) | `test_T15b_accion_por_evento_cuenta_eventos_reales` |  |
| T-15c | REQ-ACT-05, REQ-SEM-09 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T15c_lecturas_cruzadas_dependencia_cruzada` | decisión 2.2 B de la hoja 08: dependencia cruzada, no compila; en ejecución se detiene. El error no está entre las lecturas (5,2), (5,5) y (2,2) que lista el caso |
| T-16a | REQ-ACT-03 | P | PASA (oráculo P) | `test_T16a_conflicto_de_escritura` |  |
| T-16b | REQ-ACT-03 | I | PASA (oráculo I) | `test_T16b_escrituras_iguales` |  |
| T-16c | REQ-ACT-04 | I | PASA (oráculo I) | `test_T16c_modos_mezclados` |  |
| T-16d | REQ-ACT-05 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T16d_dos_incrementos_conflicto` | decisión 2.1 C de la hoja 08: de las alternativas del caso (n=1, n=2 o conflicto), conflicto |
| T-17a | REQ-JER-02 | I | PASA (oráculo I) | `test_T17a_forzado_explicito_vacio_e_inicial` | forzado explícito, vacío e inicial (P-IMP-23) |
| T-17b | REQ-JER-02 | I/B parcial | PARCIAL | `test_T17b_forzado_actual_captura_y_retirada` | captura, mantenimiento y retirada verificados (I); los efectos coincidentes quedan decididos (7.2 B, 7.8 A) pero el caso no los ejercita |
| T-17c | REQ-JER-03 | P | PASA (oráculo P) | `test_T17c_conflicto_de_forzado` | conflicto avisado al validar y detenido al ejecutar, sin prioridad |
| T-17d | REQ-JER-03 | P | PASA (oráculo P) | `test_T17d_ciclo_de_forzado` |  |
| T-18a | REQ-JER-04 | I | PASA (oráculo I) | `test_T18a_macroetapa_entrada_y_salida` | entrada, salida y XM (P-IMP-23) |
| T-18b | REQ-JER-04 | I | PASA (oráculo I) | `test_T18b_recorrido_de_expansion_y_reentrada` | recorrido virtual de la expansión y reentrada (P-IMP-23) |
| T-18c | REQ-JER-04, REQ-MOD-07 | P/I | PASA (oráculo P/I) | `test_T18c_propiedad_unica_y_recursion` | estructura: propiedad, anidamiento y recursión |
| T-18d | REQ-JER-06 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T18d_rama_residual` | comparador 27-10-2026, 7.5 A: se desactivan todas las etapas de la expansión. Con «detener», U-08 |
| T-18e | REQ-JER-04, REQ-ACT-02 | I/B parcial | PARCIAL | `test_T18e_reentrada_de_macroetapa_y_memoria` | parte I verificada: E en cada llegada, n=1 y n=2 sin reinicio de memoria (P-IMP-23); el caso pide confirmar U-08 antes de cerrar |
| T-19a | REQ-JER-05 | I | PASA (oráculo I) | `test_T19a_inicio_salida_y_reentrada_por_enlace_de_activacion` | inicio por iniciales, salida y reentrada por enlace de activación (P-IMP-23) |
| T-19b | REQ-JER-05 | I | PASA (oráculo I) | `test_T19b_encapsulacion_anidada` | activación anidada y desactivación de descendientes (P-IMP-23) |
| T-19c | REQ-JER-05, REQ-MOD-07 | I/P | PASA (oráculo I/P) | `test_T19c_propietario_unico_y_coherencia_inicial` |  |
| T-20a | REQ-JER-06, REQ-TMP-03 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T20a_desactivacion_y_vencimiento_interior` | chat 27-10-2026, 7.6 B: primero actúa lo interior y después se desactiva H. Con «detener», U-08 |
| T-20b | REQ-JER-01 | I/P | PASA (oráculo I/P) | `test_T20b_particion_sin_orden_y_actividad_derivada` |  |
| T-20c | REQ-JER-06 | B | PASA SEGÚN DECISIÓN (en el documento 11: B, depende de U) | `test_T20c_forzado_contra_recinto` | comparador 27-10-2026, 7.4 C: el forzado se ignora con la encapsulante inactiva. Vaciar un recinto activo no se preguntó y sigue detenido (U-08) |
| T-21a | REQ-ALC-01, REQ-EDT-01 | P | PARCIAL | `test_T21a_crear_guardar_reabrir_duplicar` | sin interfaz: el diálogo de cierre con cambios queda pendiente |
| T-21b | REQ-MOD-01, REQ-MOD-02, REQ-EDT-02, REQ-EDT-09 | P/I | PASA (oráculo P/I) | `test_T21b_diagnosticos_separados_borrador_guardable` |  |
| T-21c | REQ-MOD-03, REQ-EDT-02, REQ-EDT-03 | P | PASA (oráculo P) | `test_T21c_cruzar_mover_alinear_no_conecta` |  |
| T-21d | REQ-MOD-06, REQ-EDT-06, REQ-EDT-07 | P | PASA (oráculo P) | `test_T21d_renombrar_conserva_ids_y_traza` |  |
| T-21e | REQ-EDT-04, REQ-DAT-01 | P | PASA (oráculo P) | `test_T21e_copiar_pegar_con_referencia_externa` |  |
| T-21f | REQ-EDT-05 | P | PASA (oráculo P) | `test_T21f_borrar_encapsulante_y_deshacer_atomico` |  |
| T-21g | REQ-EDT-08, REQ-EDT-12, REQ-JER-07 | P | NO EJECUTADO | — | requiere interfaz gráfica |
| T-21h | REQ-EDT-11 | P | NO EJECUTADO | — | exportación SVG/PDF no implementada en esta iteración |
| T-22a | REQ-DAT-02 | P | PASA (oráculo P) | `test_T22a_ida_y_vuelta_conserva_significado_notas_y_vista` |  |
| T-22b | REQ-DAT-01, REQ-MOD-01 | P | PASA (oráculo P) | `test_T22b_referencia_rota_propietario_contradictorio_clave_duplicada` |  |
| T-22c | REQ-DAT-03 | P | PASA (oráculo P) | `test_T22c_versiones_y_desconocidos` |  |
| T-22d | REQ-DAT-07, REQ-EDT-10, REQ-ROB-02 | P | PASA (oráculo P) | `test_T22d_guardado_interrumpido`, `test_T22d_recuperacion_separada` |  |
| T-22e | REQ-NOR-01, REQ-DAT-03 | P | PASA (oráculo P) | `test_T22e_migracion_y_ejes_de_version` |  |
| T-22f | REQ-DAT-04, REQ-SIM-04 | P | PASA (oráculo P) | `test_T22f_restaurar_exige_compatibilidad_exacta` |  |
| T-22g | REQ-DAT-08, REQ-SIM-05 | P | PASA (oráculo P) | `test_T22g_traza_truncada_o_alterada` |  |
| T-23a | REQ-SIM-01, REQ-SIM-03 | P | PASA (oráculo P) | `test_T23a_pausa_antes_del_conjunto` |  |
| T-23b | REQ-SIM-01, REQ-SIM-06, REQ-ARQ-01, REQ-SEM-08 | P | PASA (oráculo P) | `test_T23b_continuo_microavances_y_puntos_de_parada` |  |
| T-23c | REQ-SIM-02, REQ-SIM-04 | P | PASA (oráculo P) | `test_T23c_instantanea_continuar_y_restaurar` |  |
| T-23d | REQ-EDT-14 | P | PASA (oráculo P) | `test_T23d_edicion_durante_ejecucion_crea_revision` |  |
| T-23e | REQ-SIM-07 | P | PASA (oráculo P) | `test_T23e_intervencion_de_depuracion` |  |
| T-23f | REQ-SIM-04, REQ-DAT-04 | P | PASA (oráculo P) | `test_T23f_instantanea_dentro_de_un_recorrido` |  |
| T-24a | REQ-PLT-01, REQ-DAT-05 | P | PARCIAL | `test_T24a_trazas_canonicas_deterministas` | determinismo verificado en Windows; comparación entre sistemas pendiente de U-10 |
| T-24b | REQ-PLT-02, REQ-TMP-01 | P | PASA (oráculo P) | `test_T24b_configuracion_regional` |  |
| T-24c | REQ-PLT-02 | P | PARCIAL | `test_T24c_rutas_unicode_e_ids_que_difieren_en_mayusculas` | verificado en Windows (NTFS, insensible a mayúsculas); otros sistemas U-10 |
| T-24d | REQ-PLT-03, REQ-ALC-01 | P | PARCIAL | `test_T24d_sin_conexion` | núcleo sin acceso de red; la exportación no existe aún |
| T-24e | REQ-PLT-03 | P | NO EJECUTADO | — | instalación, actualización y reversión: empaquetado pendiente de U-10 |
| T-25a | REQ-PLT-04, REQ-ROB-01 | P | PARCIAL | `test_T25a_limites` | límites y rechazo controlado verificados; medición de tiempos pendiente de U-10 |
| T-25b | REQ-DAT-06, REQ-ROB-02 | P | PASA (oráculo P) | `test_T25b_script_operador_desconocido_y_ruta_externa` |  |
| T-25c | REQ-DAT-06, REQ-ROB-02 | P | PASA (oráculo P) | `test_T25c_profundidad_y_documento_corrupto` |  |
| T-25d | REQ-PLT-04 | P | NO EJECUTADO | — | requiere equipo de referencia (U-10); medición indicativa en tools/medir_presupuestos.py |
| T-26a | REQ-EDT-13 | P | NO EJECUTADO | — | requiere interfaz gráfica |
| T-26b | REQ-EDT-13 | P | NO EJECUTADO | — | requiere interfaz gráfica |

## Pruebas suplementarias (diseñadas por la implementación)

No sustituyen oráculos del paquete; cubren hallazgos, bloqueos U y reglas P internas.

| Caso | Requisitos | Resultado | Prueba | Descripción |
|---|---|---|---|---|
| S-08a | REQ-ROB-01, REQ-SEM-07, REQ-SIM-08 | pasa | `test_S08a_limite_de_evolucion_recuperable` | variante de T-08a disparada por un lote (H-03). |
| S-101 |  | pasa | `test_S101_valores_en_qt_y_paridad_de_escena` |  |
| S-102 |  | falla | `test_S102_ancla_en_primera_aparicion_y_comentarios` |  |
| S-103 |  | pasa | `test_S103_valores_y_cajas_en_svg` |  |
| S-12a | REQ-TMP-02 | pasa | `test_S12a_retardo_tras_activacion_no_inicial` | variante de T-12a independiente de H-02 (activación por transición a 1 s). |
| S-AA1 | REQ-EDT-09 | pasa | `test_SAA1_anadir_una_accion_no_hace_parpadear_la_etapa_de_la_banderita` | la acción condicionada con su banderita ya rozaba un texto de transición antes de la operación; añadir otra |
| S-AA2 | REQ-EDT-09 | pasa | `test_SAA2_con_errores_tras_desplazar_y_zoom_cada_accion_conserva_su_caja` | con «Mostrar errores», desplazando y acercando, cada acción mantiene su caja y su texto en la escena y en |
| S-AA3 | REQ-SIM-01 | pasa | `test_SAA3_200_pasos_de_simulacion_no_pierden_texto_ni_caja` | durante 200 cambios de entrada, ninguna acción pierde su caja ni su texto. |
| S-AA4 | REQ-SIM-01 | pasa | `test_SAA4_las_entradas_no_bailan_al_alternar_su_estado` | al pasar una entrada de 0 a 1 y de 1 a 0 no cambian ni la posición y el alto de las fichas ni el desplazamiento |
| S-AA5 | REQ-EDT-01 | pasa | `test_SAA5_carpeta_inexistente_vuelve_a_la_de_por_defecto_y_cancelar_no_cambia_nada` | una carpeta guardada que ya no existe se sustituye por la de siempre; cancelar no cambia la guardada. |
| S-AA5 | REQ-EDT-01 | pasa | `test_SAA5_se_recuerda_la_carpeta_tras_abrir_y_tras_guardar` | «Abrir» y «Guardar como» empiezan en la última carpeta con la que se abrió o guardó un .grafnet. |
| S-AB1a | REQ-EDT-09 | pasa | `test_SAB1a_el_comentario_empieza_a_la_derecha_de_la_receptividad_larga_con_etiqueta` | con la etiqueta (tN) a la izquierda y una receptividad larga con sufijo «· condición», el comentario |
| S-AB1b | REQ-EDT-09 | pasa | `test_SAB1b_en_una_divergencia_tampoco_se_monta` | dos transiciones que salen de una misma etapa (divergencia): el comentario de cada una queda a la |
| S-AB1c | REQ-EDT-09 | pasa | `test_SAB1c_en_un_retorno_o_un_salto_tampoco_se_monta` | la transición que vuelve a la etapa inicial, de evolución hacia abajo y con la evolución girada |
| S-AB1d | REQ-EDT-09 | pasa | `test_SAB1d_una_transicion_a_la_izquierda_del_origen_no_manda_su_comentario_a_x_8` | causa de AB1 y AB4: sin temporizador, `derecha` valía 0 y el comentario nunca empezaba antes de la x 8 del |
| S-AB2a | REQ-EDT-05 | pasa | `test_SAB2a_los_comentarios_de_etapas_y_transiciones_cuentan_como_obstaculos` | soltar una etapa sobre el comentario de una etapa o de una transición no la coloca y avisa. |
| S-AB2b | REQ-EDT-05 | pasa | `test_SAB2b_las_acciones_nuevas_apartan_el_comentario_de_otra_transicion_en_vez_de_taparlo` | abrir hueco a las acciones de una etapa aparta a la derecha, con su transición, un comentario que |
| S-AB2c | REQ-EDT-09 | pasa | `test_SAB2c_un_comentario_apartado_de_otra_etapa_no_hace_parpadear` | el comentario evita la etapa vecina y añadir acciones conserva esa separación. |
| S-AB2d | REQ-EDT-02 | pasa | `test_SAB2d_soltar_con_90_elementos_no_empeora` | con 90 elementos (la mitad con comentario) el coste de decidir si lo que se suelta cabe es de milisegundos |
| S-AB3 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SAB3_al_equidistanciar_la_barra_de_simultaneidad_es_un_elemento_mas_de_la_cadena` | la distancia de una transición a una barra de simultaneidad, y la de la barra a las |
| S-AB3b | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SAB3b_la_doble_linea_de_la_transicion_es_un_elemento_mas_de_la_cadena` | el hueco exterior de la doble línea se aproxima al de una etapa ordinaria. |
| S-AB3c | REQ-EDT-02 | pasa | `test_SAB3c_tools_dibujo_js_dibuja_la_doble_linea_como_qt` | el navegador y Qt dibujan el mismo doble trazo y los enlaces llegan a él. |
| S-AB4 | REQ-EDT-09 | pasa | `test_SAB4_el_comentario_de_una_transicion_de_retorno_esta_junto_a_ella_y_la_sigue` | el comentario de una transición en un tramo horizontal está junto a su receptividad (a su derecha) y |
| S-AB5 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SAB5_todas_las_cadenas_comparten_un_unico_paso_salvo_los_huecos_que_lo_piden` | tras equidistanciar, entre etapa y transición hay siempre DY, en todas las cadenas y ramas; |
| S-AC1 | REQ-EDT-02 | pasa | `test_SAC1_clic_y_ctrl_clic_seleccionan_cajas_individuales` | el contorno de selección corresponde a las cajas pulsadas. |
| S-AC10 | REQ-EDT-13 | pasa | `test_SAC10_intro_y_doble_clic_editan_la_accion_pulsada` | la ventana de Propiedades recibe la acción pulsada. |
| S-AC2 | REQ-EDT-02 | pasa | `test_SAC2_soltar_un_bloque_en_el_formulador_queda_colocado_en_milisegundos` | desde que se suelta un bloque en el formulador hasta que queda colocado y repintado pasan pocos |
| S-AC3 | REQ-EDT-03 | pasa | `test_SAC3_arrastrar_segunda_accion_mueve_el_grupo` | todas las cajas se mueven juntas aunque se agarre la segunda. |
| S-AC4 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SAC4_supr_borra_solo_la_caja_y_cierra_el_hueco` | Supr quita una y Deshacer recupera la fila original. |
| S-AC5 | REQ-EDT-02 | pasa | `test_SAC5_el_punto_izquierdo_conecta_el_grupo_entero` | el enlace del grupo conserva todas sus acciones en orden. |
| S-AC6 | REQ-EDT-04, REQ-EDT-05 | pasa | `test_SAC6_ctrl_v_usa_la_accion_seleccionada_y_aparta_el_comentario` | el destino seleccionado manda y Ctrl+Z restaura toda la operación. |
| S-AC7 | REQ-EDT-04 | pasa | `test_SAC7_pegar_en_punto_derecho_inserta_en_la_fila` | el menú ofrece Pegar en el punto de unión de una acción. |
| S-AC8 | REQ-EDT-02 | pasa | `test_SAC8_soltar_segunda_caja_del_grupo_en_punto_derecho` | cuenta el punto bajo el puntero aunque se arrastre desde la segunda caja. |
| S-AC9 | REQ-EDT-04 | pasa | `test_SAC9_pegar_en_otra_etapa_y_no_unir_fragmento_mixto` | el grupo cambia de etapa. Un fragmento con una etapa sigue siendo espacial. |
| S-ACC01 | REQ-EDT-13 | pasa | `test_SACC01_tab_inverso_esc_y_salida_sin_trampa` | Tab recorre elementos, Mayús+Tab vuelve y Ctrl+Tab sale hacia controles. |
| S-ACC02 | REQ-EDT-13 | pasa | `test_SACC02_flecha_rejilla_deshacer_e_intro` | flechas mueven un paso con deshacer; Intro permite editar la etiqueta sin ratón. |
| S-ACC03 | REQ-EDT-13 | pasa | `test_SACC03_supr_borra_y_respeta_el_campo_de_texto` | Supr en el dibujo borra; dentro de una etiqueta solo edita el texto. |
| S-ACC04 | REQ-EDT-13 | pasa | `test_SACC04_lista_textual_estados_relaciones_y_foco` | estados y relaciones se leen sin depender del color; botones y paneles tienen nombre. |
| S-ACC05 | REQ-EDT-13 | pasa | `test_SACC05_crear_editar_simular_y_guardar_sin_raton` | creación enlazada, propiedades, validación al Play, Stop y guardar mediante teclado. |
| S-ACC06 | REQ-EDT-13 | pasa | `test_SACC06_conectar_desde_menu_con_destino_por_teclado` | Ctrl+K permite enlazar elementos existentes sin gesto de ratón. |
| S-ACC07 | REQ-EDT-13 | pasa | `test_SACC07_movimiento_multiple_y_vista_vacia_sin_trampa` | las flechas desplazan toda la selección en una operación; Tab sale de un dibujo vacío. |
| S-ACT01 | REQ-SIM-03 | pasa | `test_SACT01_comparacion_numerica` | las versiones se comparan como tuplas numéricas, no como texto. |
| S-ACT02 | REQ-SIM-03 | pasa | `test_SACT02_interpreta_el_json` | la respuesta de GitHub da nueva, al día o fallo. |
| S-ACT03 | REQ-SIM-03 | pasa | `test_SACT03_los_fallos_son_silenciosos` | sin red, con límite de peticiones o con basura, la consulta no lanza: devuelve fallo. |
| S-ACT04 | REQ-SIM-03 | pasa | `test_SACT04_aviso_emergente_y_ahora_no_no_se_recuerda` | una versión nueva se avisa con un diálogo (abierto sin bloquear); «Ahora no» no guarda nada y vuelve a salir. |
| S-ACT05 | REQ-SIM-03 | pasa | `test_SACT05_fallo_en_el_arranque_no_dice_nada` | en el arranque, un fallo de red no muestra aviso ni mensaje. |
| S-ACT06 | REQ-SIM-03 | pasa | `test_SACT06_comprobacion_manual_informa_siempre` | «Buscar actualizaciones…» informa de nueva versión, última versión o imposibilidad de comprobar. |
| S-ACT07 | REQ-SIM-03 | pasa | `test_SACT07_ajuste_al_arrancar` | «Buscar actualizaciones al arrancar» está activo por defecto y se guarda. |
| S-ACT08 | REQ-SIM-03 | pasa | `test_SACT08_el_hilo_entrega_el_resultado` | sin modo síncrono, la consulta va en un hilo y el resultado llega a la interfaz. |
| S-ACT09 | REQ-SIM-03 | pasa | `test_SACT09_una_comprobacion_manual_con_otra_en_marcha_tambien_contesta` | si se pide una comprobación manual mientras corre la del arranque, su resultado se entrega como manual. |
| S-ACT10 | REQ-SIM-03 | pasa | `test_SACT10_solo_se_abren_las_urls_del_repositorio` | «Descargar» abre la URL de la publicación solo si es de github.com/SrLaguarto/GRAFCET-Connect/; si no, la última. |
| S-AD1 |  | pasa | `test_SAD1_rutas_vigentes_al_editar_y_cambiar_de_proyecto` |  |
| S-AD1 |  | pasa | `test_SAD1_saltos_retornos_orientaciones_y_ruta_manual_recalculan` |  |
| S-AD1 |  | pasa | `test_SAD1_textos_se_reusan_y_se_actualizan_al_renombrar_y_parar` |  |
| S-AD1 |  | pasa | `test_SAD1_una_escena_y_limite_holgado_al_anadir_con_100_etapas` |  |
| S-AD2 |  | pasa | `test_SAD2_el_aviso_enumera_etapas_en_orden_natural_y_sin_repetir` |  |
| S-AD3 |  | pasa | `test_SAD3_la_ventana_no_salta_al_completar_o_editar_acciones` |  |
| S-AD4 |  | pasa | `test_SAD4_dos_pasos_en_simultaneidad_con_acciones_normales` |  |
| S-AFI01 | REQ-EDT-02 | pasa | `test_SAFI01_transicion_corta_con_proporcion_igual_en_qt_y_js` | trazo de transición de 16 px frente a caja de etapa de 44 px, igual en los dos renderizadores. |
| S-AFI02 | REQ-EDT-02, REQ-EDT-14 | pasa | `test_SAFI02_doble_barra_separa_lados_y_tapa_trazos_en_su_hueco` | doble barra con 8 px de hueco y conectores detenidos arriba/abajo; nada la atraviesa visualmente. |
| S-AFI03 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SAFI03_lecturas_de_variables_y_tiempos_en_azul_sin_cambiar_verdaderos` | el valor, en #326DCB; el tiempo, en el azul de su cápsula (#1D4ED8, C1), incluso al vencer; |
| S-AFI04 | REQ-EDT-02, REQ-EDT-14, REQ-MOD-03 | pasa | `test_SAFI04_lazos_anidados_sin_cruces_y_rutas_manuales_respetadas` | un retorno exterior rodea al interior; no se altera una ruta manual ni el modelo. |
| S-AFI05 | REQ-SIM-03 | pasa | `test_SAFI05_destino_resaltado_solo_fuera_del_plc_en_ambos_lados` | arrastrar resalta solo el lateral, dentro del PLC no se acepta el drop; válida la asignación exterior. |
| S-AFI06 | REQ-SIM-03 | pasa | `test_SAFI06_fila_completa_arrastrable_y_sin_barrita_en_figura` | gesto desde ambos extremos de la fila, con nombre alineado a la izquierda y figura sin cuadrado verde. |
| S-AFI07 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SAFI07_play_stop_reiniciar_inactivos_en_es_incluidos_atajos` | E/S deshabilita los controles y sus atajos; volver al dibujo los recupera sin parar la simulación. |
| S-AFI08 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SAFI08_icono_dependencia_con_marco_y_trazos_discontinuos_conserva_control` | icono de dependencia con caja y marco lateral; el conmutador sigue dibujando las dependencias. |
| S-AJU01 | REQ-EDT-09, REQ-JER-05 | pasa | `test_SAJU01_el_panel_de_una_etapa_de_un_recinto_tiene_la_casilla_enlace_de_activacion` | el panel de opciones de una etapa de un recinto muestra la casilla «Enlace de |
| S-AJU02 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SAJU02_un_proyecto_nuevo_no_hereda_los_16_8_recordados_de_una_version_anterior` | las preferencias recordadas por una versión anterior (16 digitales y 8 numéricas) |
| S-AJU03 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SAJU03_las_cantidades_de_un_proyecto_concreto_se_respetan_y_no_se_recuerdan_globalmente` | un proyecto con su propio mapa conserva sus cantidades; lo que se recuerda para los |
| S-AJU04 |  | pasa | `test_SAJU04_no_hay_selector_de_lecturas_de_simulacion` | se retiran la entrada y el diálogo; Ajustes conserva las actualizaciones. |
| S-AJU05 | REQ-NOR-02, REQ-SEM-09 | pasa | `test_SAJU05_barra_de_estado_basado_en_iec_60848_y_aviso_de_ajuste_no_habitual` | la barra de estado muestra la pastilla de estado real |
| S-AJU06 | REQ-EDT-09 | pasa | `test_SAJU06_los_avisos_no_llevan_codigos_internos_ni_rojo_agresivo` | la lista de diagnósticos muestra «Transición t1» y «La receptividad está vacía» (sin D-…, U-… ni H-…), |
| S-AJU07 | REQ-EDT-09 | pasa | `test_SAJU07_los_rechazos_del_nucleo_se_muestran_sin_codigos` | un rechazo del núcleo (aquí, convertir en macroetapa una etapa inicial) se enseña sin código. |
| S-AJU08 | REQ-EDT-11 | pasa | `test_SAJU08_el_boton_anadir_hoja_es_principal_y_parpadea_mientras_no_hay_hojas` | con la pestaña Planos sin hojas, «+ Añadir hoja» tiene el fondo del acento y texto blanco y |
| S-AJU09 | REQ-EDT-09 | pasa | `test_SAJU09_la_opcion_marcada_del_submenu_tipo_de_etapa_se_distingue` | en «Tipo de etapa» van Etapa, Encapsulante, Macroetapa (excluyentes con ●), separador y la casilla «Inicial» (✓); |
| S-AJU10 | REQ-NOR-02 | pasa | `test_SAJU10_acerca_de_se_abre_desde_el_menu_ayuda_con_version_licencia_y_enlaces` | «Ayuda > Acerca de GRAFCET Connect…» abre un diálogo con la versión (la de escritorio.VERSION), |
| S-AJU11 | REQ-NOR-02 | pasa | `test_SAJU11_la_version_es_una_sola_constante_compartida_con_el_constructor` | tools/construir_ejecutable.py lee la versión de escritorio.VERSION, sin duplicar el número. |
| S-ALC01 | REQ-EDT-09, REQ-UX-01 | pasa | `test_SALC01_ningun_control_sobresale_de_su_contenedor_con_propiedades_y_variables` | con Propiedades de una transición, de una etapa y de una acción, y con Variables, a 1366×768 y 2000×1250, |
| S-ALC03 | REQ-UX-01 | pasa | `test_SALC03_botones_campos_y_desplegables_miden_el_alto_de_su_token` | un QPushButton, un QLineEdit, un QComboBox y un QSpinBox sueltos, con la hoja global, miden `ALTO_CONTROL` (±1) a las dos |
| S-ALC04 | REQ-UX-01 | pasa | `test_SALC04_variables_botones_y_celdas_miden_lo_que_su_fila` | los botones del pie de Variables miden `ALTO_CONTROL_COMPACTO + 2` y el editor de una celda no pasa del alto de su fila, a las dos pantallas. |
| S-ALC05 | REQ-DAT-02, REQ-EDT-09 | pasa | `test_SALC05_pagina_de_configuracion_y_tabla_avanzada_de_es` | en Configuración, la IP, el puerto, el esclavo y los canales miden el alto del token, y en la tabla avanzada las filas |
| S-ALC06 | REQ-EDT-09 | pasa | `test_SALC06_con_un_nombre_en_edicion_cada_boton_anade_una_fila_visible` | con un nombre escrito en una fila nueva y el editor abierto, pulsar «+ Salida» (clic real) confirma el nombre (se crea la |
| S-ALC07 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SALC07_barra_de_edicion_orden_ayudas_y_anchura` | Play y Reiniciar preceden a los seis botones de edición (tb_edit), con Dependencias y |
| S-ALC08 | REQ-EDT-11 | pasa | `test_SALC08_barra_de_edicion_cabe_en_pantalla_partida` | a 1000×600 y 800×600 la barra cabe: Dependencias y Errores pierden el texto |
| S-ALC09 | REQ-DAT-02, REQ-UX-01 | pasa | `test_SALC09_ip_puerto_y_esclavo_se_editan_en_el_marco_y_se_ven_en_configuracion` | desconectado, la cabecera del marco muestra la IP, el puerto y el esclavo editables; lo que se cambia ahí se |
| S-ALC10 | REQ-DAT-02, REQ-UX-01 | pasa | `test_SALC10_con_la_conexion_activa_la_cabecera_del_marco_es_solo_texto_y_no_cambia_de_ancho` | con la conexión activa vuelve el texto de solo lectura; el marco mide lo mismo con texto y con controles; los |
| S-ALC11 | REQ-EDT-09, REQ-UX-01 | pasa | `test_SALC11_ningun_hermano_visible_se_solapa_en_planos_y_en_es` | en GRAFCET, PLANOS (sin hoja y con una) y la vista de E/S (desconectada y conectada), a 1366×768 y 2000×1250, ningún |
| S-ANC01 | REQ-EDT-09 | pasa | `test_SANC01_edicion_paneles_escala_compacto_y_pintados` | cero píxeles de desplazamiento respecto a la ventana, antes de cada pintado. |
| S-ANC02 | REQ-SIM-03 | pasa | `test_SANC02_simulacion_manual_paneles_escala_compacto_y_pintados` | con zoom manual se conserva el ancla respecto a la ventana y el zoom exacto. |
| S-ANC03 | REQ-EDT-09 | pasa | `test_SANC03_mover_vista_o_ancestro_sin_redimensionar` | Move sin Resize, incluso de un ancestro, compensa el origen inmediatamente. |
| S-ANC04 | REQ-EDT-09 | pasa | `test_SANC04_desplazar_a_mano_actualiza_el_ancla` | el ancla respeta un desplazamiento deliberado por las barras. |
| S-APP01 | REQ-DAT-02 | pasa | `test_SAPP01_abrir_lo_guardado` | un ejemplo guardado como proyecto se abre igual (modelo y posiciones) y simula |
| S-APP02 | REQ-DAT-03, REQ-ROB-02 | pasa | `test_SAPP02_abrir_rechaza_lo_que_no_es_modelo` | un documento de otra familia no se abre; uno con campos semánticos desconocidos |
| S-APP03 |  | pasa | `test_SAPP03_colocacion_automatica` | cada etapa, macroetapa y transición tiene posición, dos etapas no |
| S-APP04 | REQ-SIM-02 | pasa | `test_SAPP04_entradas_numericas` | una entrada numérica escrita a mano admite coma decimal y respeta tipo, escala y rango. |
| S-APP05 | REQ-SIM-03 | pasa | `test_SAPP05_ejemplos_en_la_ventana` | cada ejemplo se carga y se dibuja; abrirlo deja Pausa sin estado y, con Play, un clic en una entrada hace |
| S-APP06 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_SAPP06_guardar_y_abrir_en_la_ventana` | «Guardar como proyecto» y «Abrir modelo» conservan el modelo y su dibujo. |
| S-APP07 |  | pasa | `test_SAPP07_lecturas_reinician` | Cambiar una lectura reinicia la simulación (queda en Pausa, sin estado, hasta Play) y se señala como distinta de la |
| S-APP08 |  | pasa | `test_SAPP08_ajustes_sin_selector_de_simulacion` | Ajustes conserva actualizaciones, sin selector ni diálogo de lecturas. |
| S-APP09 | REQ-SIM-03 | pasa | `test_SAPP09_play_pausa_y_un_solo_control` | un solo control de ejecución. Play simula en tiempo real (traza abajo, sin paleta) y Pausa detiene y |
| S-APP10 | REQ-SIM-03 | pasa | `test_SAPP10_temporizador_en_dibujo_y_tabla` | «temporizada», con E1 activa y 1 s transcurrido, muestra «1,00 s» (solo lo transcurrido) encima de la |
| S-APP11 | REQ-SIM-03 | pasa | `test_SAPP11_paneles_plegables` | el panel derecho y el inferior se pliegan del todo con su flecha y sus atajos. El estado se guarda. |
| S-APP12 | REQ-SIM-03 | pasa | `test_SAPP12_zoom_se_conserva` | «+», «−» y la rueda con Ctrl cambian el zoom; un refresco lo conserva; «Ajustar» vuelve a encajar. |
| S-APP13 | REQ-SIM-03 | pasa | `test_SAPP13_tiempos_truncados_a_dos_decimales` | lo que lleva un temporizador y τ se muestran truncados a la baja a 2 decimales; el preset, tal cual. |
| S-APP14 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SAPP14_nombres_en_vez_de_id` | un modelo hecho con el editor (ID internos) se dibuja y se traza con los nombres: |
| S-APP15 | REQ-SIM-03 | pasa | `test_SAPP15_ejemplos_no_cambian` | en los ejemplos el ID es el nombre: mostrar nombres no cambia nada del dibujo ni de la traza. |
| S-APP16 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SAPP16_ventana_con_nombres` | un modelo del editor, guardado y abierto en la ventana, muestra nombres en el dibujo, |
| S-APP17 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SAPP17_reiniciar_en_play_y_en_pausa` | Reiniciar vuelve a la situación inicial y en Play sigue en Play; en Pausa, que ya está todo |
| S-APP18 | REQ-EDT-01, REQ-SIM-03 | pasa | `test_SAPP18_abrir_ejemplo_o_modelo_deja_pausa_y_edicion` | al abrir un ejemplo o un modelo guardado, el ejemplo queda de consulta y el proyecto editable, ambos parados aunque |
| S-APP19 | REQ-SEM-07, REQ-SIM-03 | pasa | `test_SAPP19_inestable_avisa_una_vez_y_para` | si en Play el motor no alcanza una situación estable (D-LIM-EVOL), se detiene, pasa a |
| S-APP20 | REQ-JER-04, REQ-SIM-03 | pasa | `test_SAPP20_play_con_lecturas_que_no_compilan_avisa_y_queda_en_pausa` | si el modelo compila con las lecturas por defecto pero no con las activas (7.7 = B con una |
| S-ARM01 | REQ-EDT-02 | pasa | `test_SARM01_un_parcial_recien_soltado_se_ve_sin_otra_accion` | soltar la ficha «Grafcet parcial» en un dibujo sin etapas ni transiciones deja su marco en la escena |
| S-ARM02 | REQ-EDT-02, REQ-EDT-14 | pasa | `test_SARM02_arrastrar_un_grafcet_a_un_parcial_lo_mete_en_el_parcial` | un grafcet de dos etapas y una transición, arrastrado con el puntero hasta dentro de un grafcet |
| S-ARM03 | REQ-UX-01 | pasa | `test_SARM03_se_resalta_el_marco_de_destino_mientras_se_arrastra` | con el puntero sobre el marco de un grafcet parcial, ese marco se recuadra (borde de acento); fuera de él o |
| S-ARM04 | REQ-EDT-02, REQ-EDT-14 | pasa | `test_SARM04_arrastrar_al_recinto_de_una_encapsulante` | igual que con un parcial, soltar un grafcet dentro del recinto de una encapsulante lo hace del |
| S-ARM05 | REQ-EDT-02 | pasa | `test_SARM05_soltar_fuera_o_en_el_mismo_marco_solo_mueve` | soltar en un hueco, o dentro del marco en el que ya estaban, no cambia la pertenencia (solo mueve, como |
| S-ARM06 | REQ-EDT-02 | pasa | `test_SARM06_un_elemento_suelto_tambien_entra_y_sacarlo_no_cambia_su_pertenencia` | una etapa sola arrastrada a un marco pasa a ser suyo; sacarla a un hueco la mueve pero sigue siendo del |
| S-ARR01 | REQ-EDT-09 | pasa | `test_SARR01_ancla_en_da_lo_mismo_que_la_version_que_rehacia_las_posiciones_por_elemento` | `ancla_en` coincide con la versión de antes en puntos al azar y sobre los puntos de unión de cada elemento, con y sin `sin_der`. |
| S-ARR02 | REQ-EDT-09 | pasa | `test_SARR02_marco_en_con_las_cajas_ya_calculadas_da_lo_mismo_y_sin_parciales_con_marco_no_las_calcula` | `marco_en` y `elemento_en` con las cajas de los parciales traídas dan lo mismo que sin ellas; un modelo sin recintos ni parciales no las calcula. |
| S-ARR03 | REQ-EDT-09 | pasa | `test_SARR03_un_arrastre_de_enlace_calcula_las_cajas_de_los_parciales_una_vez` | en los fotogramas de un arrastre de enlace, el destino se busca sin recalcular las cajas de los parciales en cada uno. |
| S-ARR04 | REQ-EDT-09 | pasa | `test_SARR04_soltar_una_creacion_rehace_la_vista_lo_justo_y_deja_la_misma_que_rehacerla_otra_vez` | al soltar un enlace que crea una acción o una transición, la vista se rehace como mucho dos veces (antes, cuatro) y la que queda |
| S-AUC01 | REQ-EDT-09 | pasa | `test_SAUC01_seleccionar_no_abre_el_panel_plegado_ni_hace_parpadear_su_pestana` | con el panel inferior plegado, seleccionar una etapa o una transición no lo despliega y la pestaña no parpadea. |
| S-AUC02 | REQ-EDT-09 | pasa | `test_SAUC02_el_doble_clic_y_intro_abren_el_panel_plegado` | el doble clic en una etapa, una transición o una acción, y Intro con algo seleccionado, despliegan el panel. |
| S-AUC03 | REQ-EDT-09 | pasa | `test_SAUC03_una_accion_nueva_no_abre_el_panel_plegado` | añadir una acción (que pide su editor) o soltar una transición nueva no despliega un panel plegado. |
| S-AUC04 | REQ-EDT-09 | pasa | `test_SAUC04_con_el_panel_abierto_la_seleccion_lo_actualiza` | con el panel abierto, seleccionar cambia su página como siempre. |
| S-AUC05 | REQ-EDT-09, REQ-MOD-06 | pasa | `test_SAUC05_un_numero_repetido_se_admite_y_se_marca_como_error` | el número de una etapa puede coincidir con otro; se avisa en palabras y Play no arranca. |
| S-AUC06 | REQ-MOD-06 | pasa | `test_SAUC06_las_expresiones_siguen_ligadas_por_id_y_al_renombrar_de_vuelta_todo_cuadra` | mientras el número está repetido, X2 y X3 siguen ligadas a sus etapas; al corregirlo, el texto se reescribe. |
| S-AUC07 | REQ-MOD-06 | pasa | `test_SAUC07_una_referencia_nueva_a_un_numero_repetido_no_se_liga_a_ninguna_etapa` | escribir X3 con dos etapas «3» no se liga a la equivocada: queda como texto pendiente y se avisa. |
| S-AUC08 | REQ-DAT-02 | pasa | `test_SAUC08_se_guarda_y_se_abre_con_el_numero_repetido` | un proyecto con dos etapas con el mismo número se guarda, se abre igual y sigue sin poder simularse. |
| S-AUC09 | REQ-EDT-09 | pasa | `test_SAUC09_el_dibujo_marca_las_dos_etapas_y_el_resto_de_nombres_sigue_siendo_unico` | las dos etapas salen marcadas en rojo; una variable o un parcial repetidos siguen rechazándose. |
| S-AUC10 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SAUC10_salida_de_una_transicion_junto_a_otra_se_une_a_su_etapa_siguiente` | la salida de una transición soltada justo debajo de t1 (junto a su tallo, encima de su |
| S-AUC11 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SAUC11_una_etapa_a_una_transicion_con_etapa_anterior_es_un_borrador` | soltar la salida de la etapa 3 sobre el enlace de la etapa 1 a su transición (o junto a |
| S-AUC12 | REQ-DAT-02, REQ-SIM-08 | pasa | `test_SAUC12_el_borrador_de_simultaneidad_impide_play_se_guarda_y_se_abre` | Play lo rechaza con el aviso; el archivo guardado y reabierto conserva el borrador. |
| S-AUC13 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SAUC13_dos_transiciones_ya_con_etapas_se_unen_como_borrador` | unir dos transiciones existentes (con etapas) no se rechaza: queda un borrador por la |
| S-AUC14 | REQ-EDT-02 | pasa | `test_SAUC14_una_etapa_a_una_transicion_sin_etapa_anterior_se_une_de_verdad` | lo que sí es válido sigue uniéndose: una etapa a una transición sin etapa anterior. |
| S-AUC15 | REQ-EDT-02 | pasa | `test_SAUC15_un_carril_arrastrado_sobre_otro_enlace_se_queda_y_el_otro_no_huye` | el carril de un retorno llevado sobre el de otro (automático o ya colocado a mano) queda donde se suelta |
| S-AUC16 | REQ-EDT-02 | pasa | `test_SAUC16_un_tramo_horizontal_de_un_salto_sobre_otro_enlace_tampoco_mueve_a_los_demas` | igual con los tramos horizontales (salida y entrada de un retorno, tramo medio de un salto): se quedan |
| S-AUC17 | REQ-EDT-02 | pasa | `test_SAUC17_el_borde_de_una_accion_se_agarra_a_la_misma_distancia_que_un_punto_de_union` | a 50 %, 100 % y 150 %, el alcance del borde derecho de una acción (por fuera y por dentro) es el de la |
| S-AUC18 | REQ-EDT-02 | pasa | `test_SAUC18_el_cuerpo_de_la_accion_sigue_seleccionando_y_el_borde_ensanchado_no_crea_sin_arrastrar` | el centro de la acción no es un borde (selecciona), un clic en el borde ensanchado solo selecciona y |
| S-AUC20 | REQ-EDT-09 | pasa | `test_SAUC20_las_tarjetas_distinguen_accion_y_condicion` | la flotante muestra Condición y variable destino juntas en condicionada, y conmuta Evento | Acción en evento. |
| S-AUC21 | REQ-DAT-02, REQ-EDT-02 | pasa | `test_SAUC21_el_tramo_pegado_a_otro_se_guarda_se_abre_y_se_deshace_y_lejos_sigue_la_rejilla` | a menos de media rejilla de un tramo paralelo ajeno se pega exacto; más lejos, a la rejilla; |
| S-AUC22 | REQ-EDT-09 | pasa | `test_SAUC22_intro_con_el_selector_de_hojas_no_hace_nada_ni_falla` | en el modo de seleccionar para una hoja, Intro con una etapa seleccionada se queda en silencio. |
| S-AUC23 | REQ-MOD-06 | pasa | `test_SAUC23_al_resolver_el_repetido_borrando_la_otra_etapa_el_texto_se_reescribe` | etapa «3» renombrada a «4» (repetida) y la otra «4» borrada: la receptividad deja de decir X3 y dice X4. |
| S-AUC24 | REQ-MOD-06 | pasa | `test_SAUC24_intercambiar_dos_numeros_sigue_funcionando` | 3→4 (repetido) y luego 4→3 en la otra: se cruzan los números y cada texto sigue ligado a su etapa. |
| S-AUC25 | REQ-EDT-02 | pasa | `test_SAUC25_en_una_transicion_girada_se_pega_exacto_solo_si_los_tramos_se_solapan` | tramo vertical de una transición girada: con un paralelo ajeno fuera de la rejilla a menos de 10 y que |
| S-AUC30 | REQ-SIM-03 | pasa | `test_SAUC30_a_es_externas_se_entra_por_la_luz_y_no_por_una_pestana` | la pestaña E/S externas no se ve; un clic en la luz de conexión abre E/S y la deja activa; GRAFCET vuelve. |
| S-AUC34 | REQ-EDT-09 | pasa | `test_SAUC34_el_doble_clic_abre_y_el_clic_en_el_fondo_lo_esconde` | doble clic en una etapa abre el panel; un clic en el fondo lo esconde. |
| S-AUC35 | REQ-EDT-09 | pasa | `test_SAUC35_el_clic_en_el_mismo_elemento_no_lo_esconde_y_en_otro_si` | un clic en el mismo elemento (o arrastrarlo) no esconde el panel; un clic en otro elemento, sí. |
| S-AUC36 | REQ-EDT-09 | pasa | `test_SAUC36_el_lazo_que_cambia_la_seleccion_esconde_el_panel` | seleccionar con lazo otros elementos esconde el panel sin fijar. |
| S-AUC37 | REQ-EDT-09 | pasa | `test_SAUC37_el_doble_clic_en_otro_elemento_cambia_el_contenido_sin_cerrar` | con el panel abierto, un doble clic en otro elemento no lo hace parpadear: cambia de contenido y sigue abierto. |
| S-AUC39 | REQ-EDT-09 | pasa | `test_SAUC39_un_clic_dentro_del_panel_o_en_variables_no_lo_esconde` | un clic en la lista de variables, en el propio panel o en la paleta no esconde el panel sin fijar. |
| S-AUC40 | REQ-EDT-09 | pasa | `test_SAUC40_seleccionar_con_el_panel_plegado_no_lo_abre_ni_parpadea` | un clic que selecciona, con el panel plegado, no lo abre ni deja rastro de parpadeo en la pestaña. |
| S-AUC41 | REQ-EDT-09 | pasa | `test_SAUC41_al_esconderlo_el_dibujo_no_salta` | al esconderse el panel, los puntos de la escena siguen en el mismo sitio de la pantalla. |
| S-AUC43 | REQ-EDT-09 | pasa | `test_SAUC43_sin_panel_inferior_no_queda_hueco_al_arrancar` | la edición no reserva altura ni pestaña para propiedades inferiores. |
| S-AUC44 | REQ-EDT-09 | pasa | `test_SAUC44_se_esconde_al_pulsar_sin_ensenar_la_pagina_nueva` | el clic fuera lo esconde al pulsar, sin esperas: no se ve antes el panel vacío ni el del otro elemento, |
| S-AUC45 | REQ-EDT-09 | pasa | `test_SAUC45_el_aviso_de_no_poner_encima_no_se_queda_cuando_ya_no_es_cierto` | arrastrar una ficha por encima de un elemento avisa; al llegar a un hueco el aviso se va, y el de una |
| S-AUD00 | REQ-UX-01 | pasa | `test_SAUD00_se_recorren_todas_las_pantallas_en_los_extremos` | la suite recorre todas las pantallas de `hoja_contactos` en ambos extremos (640×640 @ 150 % y 1920×1032 @ 100 %). |
| S-AUD01 | REQ-UX-01 | pasa | `test_SAUD01_M1_nada_se_sale_de_su_caja` | ningún control visible se sale del rectángulo de su padre. |
| S-AUD02 | REQ-UX-01 | pasa | `test_SAUD02_M2_nada_pisa_nada` | dos hermanos visibles no se solapan. |
| S-AUD03 | REQ-UX-01 | pasa | `test_SAUD03_M3_el_borde_se_ve_entero` | ningún hijo directo de una caja con borde toca su borde. |
| S-AUD04 | REQ-UX-01 | pasa | `test_SAUD04_M4_margen_interior_comun` | el contenido de una sección empieza y acaba a E2 del borde. |
| S-AUD05 | REQ-UX-01 | pasa | `test_SAUD05_T1_titulo_con_cuadrado_entero_y_misma_sangria` | el cuadrado y el texto del título de una sección están enteros. |
| S-AUD06 | REQ-UX-01 | pasa | `test_SAUD06_T2_titulo_de_seccion_centrada` | el título del PLC va centrado sobre su marco. |
| S-AUD07 | REQ-UX-01 | pasa | `test_SAUD07_T3_hueco_bajo_el_titulo` | entre el título y lo primero de la sección quedan E2. |
| S-AUD08 | REQ-UX-01 | pasa | `test_SAUD08_C1_alto_del_token` | botones, campos, desplegables y spinbox sueltos miden un alto de token. |
| S-AUD09 | REQ-UX-01 | pasa | `test_SAUD09_C2_el_texto_cabe` | botones, etiquetas, desplegables, cabeceras y celdas se leen enteros o elididos con ayuda. |
| S-AUD10 | REQ-UX-01 | pasa | `test_SAUD10_C3_contenido_centrado_en_botones_de_ancho_fijo` | el contenido de un botón de ancho fijo va centrado. |
| S-AUD11 | REQ-UX-01 | pasa | `test_SAUD11_C4_boton_ancho_centrado` | un botón del ancho de su caja deja el mismo margen a los dos lados. |
| S-AUD12 | REQ-UX-01 | pasa | `test_SAUD12_C5_ancho_justo_para_cifras` | un campo numérico mide lo que pide su mayor valor más las flechas. |
| S-AUD13 | REQ-UX-01 | pasa | `test_SAUD13_TB1_columnas_sin_hueco` | ninguna columna con hueco; un control de celda la ocupa entera. |
| S-AUD14 | REQ-UX-01 | pasa | `test_SAUD14_TB2_casillas_centradas` | las casillas de verificación van centradas en su columna. |
| S-AUD15 | REQ-UX-01 | pasa | `test_SAUD15_TB3_sin_barra_horizontal_a_1920` | sin barra horizontal en las tablas en monitor ancho. |
| S-AUD16 | REQ-UX-01 | pasa | `test_SAUD16_B1_separadores_de_zona` | los grupos de la barra de edición van separados. |
| S-AUD17 | REQ-UX-01 | pasa | `test_SAUD17_B2_sin_cortes_al_estrechar` | las barras de herramientas caben en su fila. |
| S-AUD18 | REQ-UX-01 | pasa | `test_SAUD18_las_excepciones_llevan_motivo` | cada excepción y flotante lleva su motivo y toda `EXCEPCIONES_N2` lleva un ID válido. |
| S-AUD19 | REQ-UX-01 | pasa | `test_SAUD19_C3_contenido_de_los_botones_centrado` | contenido de botones >= 24 px centrado en Edición y Simulación. |
| S-AUD20 | REQ-UX-01 | pasa | `test_SAUD20_las_excepciones_de_centrado_llevan_motivo` | cada excepción de C3 lleva su motivo. |
| S-AUD23 | REQ-UX-01 | pasa | `test_SAUD23_C6_indicadores_contenidos` | los indicadores de las casillas se muestran completos. |
| S-AUD24 | REQ-UX-01 | pasa | `test_SAUD24_R_TXT_ajuste_de_lineas_y_textos_sin_cortar` | QLabel con wordWrap >= heightForWidth y sin texto cortado sin elipsis. |
| S-AUD25 | REQ-UX-01 | pasa | `test_SAUD25_R_ICO_iconos_legibles` | ningún botón o menú con icono por debajo de 14 px lógicos. |
| S-AUD26 | REQ-UX-01 | pasa | `test_SAUD26_R_DLG_dialogos_caben_con_cierre_visible` | ningún diálogo excede área disponible ni esconde sus botones de cierre en scroll. |
| S-AUD27 | REQ-UX-01 | pasa | `test_SAUD27_R_FLO_flotantes_dentro_y_sin_tapar_hoja` | flotantes contenidos y sin tapar la hoja ajustada en Planos. |
| S-AUD28 | REQ-UX-01 | pasa | `test_SAUD28_R_BAR_barras_sin_solapes_ni_prioridad_invertida` | sin solapes ni recortes en barras y bandas, respetando prioridades. |
| S-AUD29 | REQ-UX-01 | pasa | `test_SAUD29_R_MEN_menus_principales_visibles` | Simulación, Ajustes y Ayuda visibles sin «»». |
| S-AUD30 | REQ-UX-01 | pasa | `test_SAUD30_R_TAB_cabeceras_y_filas_visibles_enteras` | cabeceras sin cortar y filas visibles enteras. |
| S-AUD31 |  | pasa | `test_SAUD31_control_quitar_excepcion_N2_pone_en_rojo` | quitar una excepción activa de `EXCEPCIONES_N2` hace fallar la regla correspondiente. |
| S-AUD32 |  | pasa | `test_SAUD32_E01_texto_envuelto_recortado_salta_en_R_TXT` | R-TXT detecta una etiqueta de varias líneas recortada en un diálogo. |
| S-AUD33 |  | pasa | `test_SAUD33_R_LIM_detecta_flotantes_y_emergentes_fuera_de_la_ventana` |  |
| S-AUD34 |  | pasa | `test_SAUD34_boton_recortado_con_sizehint_fijo_salta_en_R_TXT` |  |
| S-AUL01 | REQ-EDT-02 | pasa | `test_SAUL01_la_variable_de_etapa_se_escribe_x3_sin_subindice` | X3 se dibuja y se previsualiza como texto plano, sin subíndice. |
| S-AUL02 | REQ-EDT-02 | pasa | `test_SAUL02_arrastrar_un_enlace_mueve_su_tramo_y_no_crea_nada` | agarrar el cuerpo de un enlace y arrastrar mueve el tramo (sin seleccionarlo antes); no abre ramas. |
| S-AUL03 | REQ-EDT-02 | pasa | `test_SAUL03_arrastrar_un_enlace_recto_solo_lo_selecciona` | un enlace sin tramos que mover (recto) se selecciona, pero arrastrarlo no crea ni mueve nada. |
| S-AUL04 | REQ-EDT-02 | pasa | `test_SAUL04_arrastrar_de_una_etapa_a_un_hueco_crea_solo_una_transicion` | de una etapa a un hueco se crea solo una transición enlazada, y una sola operación de deshacer. |
| S-AUL05 | REQ-EDT-02 | pasa | `test_SAUL05_arrastrar_de_una_etapa_a_otra_etapa_las_une_con_una_transicion` | soltar sobre otra etapa crea una transición entre las dos (nunca un enlace etapa-etapa en borrador). |
| S-AUL06 | REQ-EDT-02 | pasa | `test_SAUL06_soltar_sobre_una_etapa_anterior_es_un_retorno_con_transicion` | si la otra etapa queda encima, la transición nueva hace el retorno (salto o repetición de secuencia). |
| S-AUL07 | REQ-EDT-02 | pasa | `test_SAUL07_arrastrar_de_una_transicion_a_un_hueco_sigue_creando_una_etapa` | de una transición a un hueco se crea solo la etapa que sigue. |
| S-AUL08 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SAUL08_play_no_une_una_accion_suelta_bajo_el_extremo_de_una_transicion` | una acción suelta con su punto de unión bajo el extremo de una transición sumidero sigue |
| S-AUL09 | REQ-EDT-09 | pasa | `test_SAUL09_una_acciones_suelta_de_contador_con_variable_nueva_no_da_error` | «C := C + 1» en una acción suelta cuya variable se declara en la misma operación no da «no interpretado», |
| S-AUL10 | REQ-EDT-02 | pasa | `test_SAUL10_el_giro_de_las_acciones_ya_no_existe` | se retiró el giro del bloque de acciones de una etapa (P-IMP-107 pasa a ser el de la transición). |
| S-AUL11 | REQ-EDT-02, REQ-MOD-06 | pasa | `test_SAUL11_cada_orientacion_gira_el_trazo_y_los_enlaces_y_pone_flecha` | el enlace llega a la transición y sale de ella en el sentido de su evolución, en tramos |
| S-AUL12 | REQ-DAT-02, REQ-EDT-04 | pasa | `test_SAUL12_formato_valor_desconocido_borrar_deshacer_y_pegar` | `presentation.transitionOrientations` solo guarda lo que no es «abajo»; un valor desconocido se |
| S-AUL13 | REQ-EDT-02 | pasa | `test_SAUL13_girar_a_derechas_y_a_izquierdas_recorre_las_cuatro_orientaciones_con_deshacer` | a derechas (como las agujas del reloj en pantalla) abajo → izquierda → arriba → derecha → abajo; a |
| S-AUL14 | REQ-EDT-02 | pasa | `test_SAUL14_el_menu_del_boton_derecho_la_barra_de_menus_y_el_atajo_giran` | «Girar en sentido antihorario» y «Girar en sentido horario» en el menú de la transición, «Girar transición en |
| S-AUL15 | REQ-EDT-02 | pasa | `test_SAUL15_el_trazo_es_vertical_con_el_texto_horizontal_sin_pisar_los_enlaces` | con evolución horizontal el trazo es vertical y la receptividad (encima) y la designación (debajo) |
| S-AUL16 | REQ-EDT-02 | pasa | `test_SAUL16_anclas_caja_y_clic_siguen_a_la_orientacion` | los puntos de unión, la caja del trazo y el clic en la transición siguen su orientación. |
| S-AUL16 | REQ-SIM-03 | pasa | `test_SAUL16_al_simular_se_ve_el_valor_de_la_variable_numerica_de_la_receptividad` | la cápsula de valor va encima de «n ≥ 3» si la transición está validada. |
| S-AUL17 | REQ-DAT-02 | pasa | `test_SAUL17_la_orientacion_se_guarda_y_se_abre` | viaja en `presentation.transitionOrientations` del archivo y al reabrirlo el dibujo es el mismo. |
| S-AUL17 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SAUL17_rueda_y_ctrl_rueda_hacen_zoom_mayus_y_dos_dedos_desplazan` | solo Ctrl+rueda hace zoom anclado al puntero; la rueda sola desplaza en vertical y Mayús+rueda |
| S-AUL17b | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SAUL17b_las_tres_combinaciones_de_rueda` | rueda sola = desplaza en vertical; Ctrl+rueda = zoom; Mayús+rueda = horizontal. |
| S-AUL18 | REQ-EDT-02, REQ-MOD-06 | pasa | `test_SAUL18_el_modelo_no_cambia_con_el_giro` | el giro es solo presentación: el modelo queda igual y el grafcet sigue pudiendo simularse. |
| S-AUL19 | REQ-EDT-02 | pasa | `test_SAUL19_un_tramo_dejado_sobre_otro_enlace_se_queda_y_no_aparta_a_los_automaticos` | dos retornos; se deja el carril de uno sobre el del otro (también colocado a mano): se quedan solapados, |
| S-AUL20 | REQ-EDT-02 | pasa | `test_SAUL20_dos_tramos_horizontales_a_mano_en_la_misma_altura_se_quedan_solapados` | el tramo medio de un enlace llevado a la altura del de otro enlace se queda ahí, aunque se muevan otros |
| S-AUL21 | REQ-EDT-02 | pasa | `test_SAUL21_una_etapa_soltada_muy_cerca_de_la_salida_de_una_transicion_se_une` | la etapa que se suelta con su entrada a 8 px o menos de la salida libre de una transición se une a ella, |
| S-AUL22 | REQ-EDT-02 | pasa | `test_SAUL22_lejos_o_con_el_punto_ocupado_no_se_une_nada` | a más de 8 px, o si el punto ya tiene un enlace, no se une; tampoco etapa con etapa. |
| S-AUL23 | REQ-EDT-02 | pasa | `test_SAUL23_una_transicion_soltada_cerca_de_la_salida_de_una_etapa_se_une` | la transición que se suelta con su entrada muy cerca de la salida libre de una etapa se une a ella. |
| S-AUL24 | REQ-EDT-02 | pasa | `test_SAUL24_respeta_el_zoom` | el radio son 8 px de pantalla: con zoom 200 % son 4 unidades del dibujo; con 50 %, 16. |
| S-AUL25 | REQ-EDT-02 | pasa | `test_SAUL25_una_transicion_girada_usa_sus_puntos_girados` | con la transición girada a la derecha, su salida está a su derecha y es ahí donde une. |
| S-AUL26 | REQ-EDT-02 | pasa | `test_SAUL26_una_transicion_creada_arrastrando_une_tambien_su_otro_punto` | la transición que sale de arrastrar de una etapa a un hueco se une también a la etapa que queda debajo si su |
| S-AUL27 | REQ-EDT-02 | pasa | `test_SAUL27_la_paleta_tambien_une_en_un_solo_paso` | una transición soltada desde la paleta junto a la salida de una etapa se une; un solo paso de deshacer. |
| S-AUL28 | REQ-EDT-02 | pasa | `test_SAUL28_una_accion_suelta_se_une_al_punto_de_acciones_de_una_etapa` | el punto de una acción suelta a 8 px o menos del de las acciones de una etapa sin ellas las une; con el punto |
| S-AUL29 | REQ-EDT-02 | pasa | `test_SAUL29_con_las_flechas_no_se_une_solo` | el ajuste fino con el teclado no une nada. |
| S-AUL30 | REQ-EDT-02 | pasa | `test_SAUL30_del_borde_derecho_sale_una_accion_a_continuacion` | arrastrar del borde derecho de una acción crea otra, vacía, de la misma etapa y detrás; un paso de deshacer. |
| S-AUL31 | REQ-EDT-02 | pasa | `test_SAUL31_en_fila_el_borde_inferior_no_saca_nada_ni_cambia_la_colocacion` | en fila el borde inferior no es un punto de tirar: no crea ninguna acción ni pasa la etapa a columna. |
| S-AUL32 | REQ-EDT-02 | pasa | `test_SAUL32_un_clic_o_el_cuerpo_de_la_accion_no_crean_nada` | pulsar y soltar sin arrastrar (en el borde o en el cuerpo) solo selecciona la acción; arrastrar el cuerpo no crea. |
| S-AUL33 | REQ-EDT-02 | pasa | `test_SAUL33_en_columna_el_borde_derecho_no_saca_nada` | en columna las acciones van debajo: el borde derecho no es un punto de tirar (el inferior sí). |
| S-AUL34 | REQ-EDT-02 | pasa | `test_SAUL34_en_columna_el_borde_inferior_saca_otra_debajo_sin_cambiar_la_colocacion` | en columna el borde inferior crea otra acción de la etapa (un paso de deshacer) y la colocación sigue en |
| S-AUL35 | REQ-EDT-02 | pasa | `test_SAUL35_fila_separada_solo_borde_derecho_y_matriz_ninguno` | en fila separada vale el borde derecho y no el inferior; en matriz de 2 no vale ninguno; la colocación no cambia. |
| S-AUL36 | REQ-EDT-07 | pasa | `test_SAUL36_variable_nueva_de_cualquier_rol_empieza_en_cero` | una entrada nueva empieza en 0 (falso) y otro valor inicial se rechaza. |
| S-AUL37 | REQ-EDT-07 | pasa | `test_SAUL37_abrir_un_archivo_con_valor_inicial_lo_quita_y_avisa` | el archivo se abre, el valor inicial pasa a 0, hay un aviso y el proyecto queda modificado. |
| S-AUL38 | REQ-EDT-07 | pasa | `test_SAUL38_archivo_sin_valores_iniciales_no_avisa_ni_queda_modificado` | un archivo con todo a 0 se abre sin aviso y sin cambios pendientes. |
| S-AVI01 | REQ-EDT-09, REQ-SIM-08 | pasa | `test_SAVI01_parada_por_bucle_se_traduce_sin_jerga` | el aviso explica la falta de estabilidad y que el tiempo se mantiene. |
| S-AVI02 | REQ-SIM-08 | pasa | `test_SAVI02_bucle_nombra_las_transiciones_y_etapas_que_se_repiten` | el motivo de parada nombra con sus nombres visibles las transiciones del bucle y deja el detalle |
| S-AVI03 | REQ-EDT-09 | pasa | `test_SAVI03_motivos_frecuentes_en_lenguaje_llano` | los diagnósticos más frecuentes se muestran sin referencias internas ni jerga. |
| S-AVI04 | REQ-EDT-09 | pasa | `test_SAVI04_aviso_largo_se_parte_en_frase_corta_y_ayuda` | un aviso largo deja una frase corta en la lista y el texto completo para la ayuda emergente. |
| S-AVI20 | REQ-TMP-02, REQ-UX-01 | pasa | `test_SAVI20_la_ventana_cuenta_los_vencimientos_simultaneos_con_etiquetas` | el diagnóstico de vencimientos simultáneos llega a la pantalla nombrando las transiciones y sin proponer |
| S-AVN01 | REQ-SIM-03 | pasa | `test_SAVN01_sale_con_nueva_y_no_con_al_dia_ni_error` | el diálogo sale al arrancar con versión nueva y no con «al día» ni con error. |
| S-AVN02 | REQ-SIM-03 | pasa | `test_SAVN02_textos_y_versiones` | título, textos, versiones de la consulta real y botones del diálogo. |
| S-AVN03 | REQ-SIM-03 | pasa | `test_SAVN03_caja_ajustada_y_centrada_y_bloque_centrado` | la caja de versiones va ajustada a su contenido y centrada en el diálogo, y su contenido centrado en ella. |
| S-AVN04 | REQ-SIM-03 | pasa | `test_SAVN04_descargar_es_el_predeterminado_y_abre_la_url` | «Descargar» es el botón por defecto y abre la URL segura; Esc equivale a «Ahora no». |
| S-AVN05 | REQ-SIM-03 | pasa | `test_SAVN05_ahora_no_no_guarda_y_vuelve_a_salir` | «Ahora no» no escribe nada en los ajustes y en el siguiente arranque vuelve a salir. |
| S-AVN06 | REQ-SIM-03 | pasa | `test_SAVN06_un_ajuste_antiguo_no_impide_el_aviso` | una versión «ignorada» de un ajuste antiguo ya no cuenta. |
| S-AVN07 | REQ-SIM-03 | pasa | `test_SAVN07_la_busqueda_manual_usa_el_mismo_dialogo` | la comprobación manual con versión nueva abre el mismo diálogo; sin versión nueva informa como antes. |
| S-AVN08 | REQ-SIM-03 | pasa | `test_SAVN08_sin_textos_recortados_y_botones_centrados` | ningún texto del diálogo se corta y el contenido de sus botones va centrado. |
| S-BAR01 | REQ-UX-01 | pasa | `test_SBAR01_separador_entre_reiniciar_y_deshacer_y_play_centrado` | Reiniciar y Deshacer tienen un separador visible entre sus barras y el contenido de Play y de Stop queda centrado en su botón de ancho fijo. |
| S-BAR02 | REQ-SIM-03 | pasa | `test_SBAR02_tabla_avanzada_casilla_centrada_y_columnas_justas` | la casilla «Usar» queda centrada en su columna; «Área» y «Formato» se leen enteros; «Dirección» es estrecha (cabecera en dos |
| S-BAR03 | REQ-SIM-03 | pasa | `test_SBAR03_puerto_y_esclavo_estrechos_y_el_marco_no_cambia_de_ancho` | Puerto (5 cifras) y Esclavo ID (4 cifras visuales) estrechos en la cabecera y en Configuración. |
| S-BAR04 | REQ-UX-01 | pasa | `test_SBAR04_cabecera_de_es_sin_volver_y_uniones_punteadas_de_dependencias` | la cabecera de E/S ya no duplica botón «Volver» (C10); el icono de dependencias recupera las dos uniones diagonales finas y punteadas entre el cuadrado y el marco (J5). |
| S-C201 |  | pasa | `test_SC201_barra_con_firma_mensaje_y_contador_en_tres_zonas` |  |
| S-C202 |  | pasa | `test_SC202_media_pantalla_mantiene_los_rotulos_y_el_conteo_plegado` |  |
| S-C203 |  | pasa | `test_SC203_variables_uniformes_y_eliminar_separado` |  |
| S-C204 |  | pasa | `test_SC204_lista_acotada_y_filtro_en_el_selector_del_dibujo` |  |
| S-C205 |  | pasa | `test_SC205_fichas_de_memoria_y_recurso_del_temporizador` |  |
| S-C401 |  | pasa | `test_SC401_reintenta_tras_un_fallo_real_con_el_destino_actual` |  |
| S-C402 |  | pasa | `test_SC402_configuraciones_usan_la_cabecera_y_el_pie_comunes` |  |
| S-C403 |  | pasa | `test_SC403_la_ayuda_del_servidor_conserva_el_aviso_de_salidas` |  |
| S-C501 |  | pasa | `test_SC501_autor_nuevo_repetido_y_retomado` |  |
| S-C502 |  | pasa | `test_SC502_archivo_anterior_y_sello_del_historial` |  |
| S-C503 |  | pasa | `test_SC503_tope_y_presupuesto_utf8_compatibles_con_1x` |  |
| S-C504 |  | pasa | `test_SC504_historial_mal_formado_se_ignora_solo_el` |  |
| S-C505 |  | pasa | `test_SC505_guardar_como_y_propiedades_con_historial` |  |
| S-C506 |  | pasa | `test_SC506_renombrar_y_mensajes_conservan_los_botones_nativos` |  |
| S-C507 |  | pasa | `test_SC507_editar_texto_muestra_color_y_usa_el_pie_comun` |  |
| S-C508 |  | pasa | `test_SC508_traer_es_usa_cabecera_y_pie_comunes` |  |
| S-CAN | REQ-DAT-05, REQ-DAT-06 | pasa | `test_SCAN_formato_canonico` | reglas de representación canónica y lectura estricta (09). |
| S-CAN01 | REQ-DAT-05 | pasa | `test_SCAN01_las_cadenas_dan_lo_mismo_con_y_sin_el_atajo` | cadenas al azar con comillas, barras, controles, sustitutos aislados, acentos y emojis se escriben (o se rechazan) igual que antes. |
| S-CAN02 | REQ-DAT-05, REQ-DAT-08 | pasa | `test_SCAN02_el_texto_canonico_y_el_digest_de_un_documento_no_cambian` | el texto canónico y el digest de los documentos de GEMMA y de Linea larga coinciden con los de la versión anterior. |
| S-CAP01 | REQ-ARQ-01 | pasa | `test_SCAP01_el_nucleo_no_importa_escritorio_conexion_tools_ni_qt` | `grafcet/` solo usa la biblioteca estándar y no importa `escritorio`, `conexion`, `tools` ni Qt. |
| S-CAP02 | REQ-ARQ-01 | pasa | `test_SCAP02_conexion_no_importa_escritorio_tools_ni_qt` | `conexion/` no importa `escritorio`, `tools` ni Qt. |
| S-CAP03 | REQ-ARQ-01 | pasa | `test_SCAP03_las_piezas_sin_qt_de_escritorio_no_importan_qt` | `escritorio/geometria/` y `descriptores.py`, `diferencia.py` y `modelo_visual.py` de la escena no importan Qt. |
| S-CAP04 | REQ-ARQ-01 | pasa | `test_SCAP04_el_programa_no_importa_tools` | nada de `grafcet/`, `conexion/` ni `escritorio/` importa `tools/`. |
| S-CB1 |  | pasa | `test_SCB1_tabla_destruida_cancela_la_reconstruccion` |  |
| S-CB2 |  | pasa | `test_SCB2_panel_destruido_cancela_la_fila_rechazada` |  |
| S-CB3 |  | pasa | `test_SCB3_control_vivo_sigue_ejecutando_el_cambio` |  |
| S-CB4 |  | pasa | `test_SCB4_selector_eliminado_cancela_sus_senales_pendientes` |  |
| S-CB5 |  | pasa | `test_SCB5_selector_vivo_sigue_avisando_del_cierre` |  |
| S-CB6 |  | pasa | `test_SCB6_editor_eliminado_no_abre_lista_ni_emite_cierre_tardio` |  |
| S-CB7 |  | pasa | `test_SCB7_editor_vivo_confirma_y_cierra_como_antes` |  |
| S-CD01 |  | pasa | `test_SCD01_selector_y_vista_sin_canales` |  |
| S-CD02 |  | pasa | `test_SCD02_modo_se_guarda_y_antiguo_es_modbus` |  |
| S-CD03 |  | pasa | `test_SCD03_unir_quitar_y_rechazar_papel_incorrecto` |  |
| S-CD04 |  | pasa | `test_SCD04_union_rota_se_conserva_y_modo_bloqueado_conectado` |  |
| S-CD05 |  | pasa | `test_SCD05_modo_directo_no_hereda_altura_de_canales_modbus` |  |
| S-CD10 |  | pasa | `test_SCD10_propuestas_neutras_y_validacion_compartida` |  |
| S-CD11 |  | pasa | `test_SCD11_crear_tres_tipos_unir_y_deshacer_una_vez` |  |
| S-CD12 |  | pasa | `test_SCD12_existente_ya_traida_y_conflicto` |  |
| S-CD13 |  | pasa | `test_SCD13_repetidos_impiden_crear_dos_variables` |  |
| S-CD14 |  | pasa | `test_SCD14_http_errores_y_sin_servidor` |  |
| S-CD15 |  | pasa | `test_SCD15_dialogo_grupos_rojo_verde_y_boton` |  |
| S-CD16 |  | pasa | `test_SCD16_importacion_del_dialogo_y_deshacer_con_panel_conectado` |  |
| S-CD17 |  | pasa | `test_SCD17_dos_importaciones_deshacer_y_rehacer_seguidas` |  |
| S-CD20 |  | pasa | `test_SCD20_sin_cambios_ya_traida` |  |
| S-CD21 |  | pasa | `test_SCD21_senales_nuevas_solo_nuevas_marcadas` |  |
| S-CD22 |  | pasa | `test_SCD22_nombre_nuevo_misma_identidad` |  |
| S-CD23 |  | pasa | `test_SCD23_borrada_union_ambar` |  |
| S-CD24 |  | pasa | `test_SCD24_id_cambia_solo_coincidencia_exacta` |  |
| S-CD25 |  | pasa | `test_SCD25_tipo_cambia_variable_intacta` |  |
| S-CD26 |  | pasa | `test_SCD26_nombre_de_variable_de_otro_papel_en_rojo` |  |
| S-CD27 |  | pasa | `test_SCD27_salida_borrada_no_se_une_a_sensor` |  |
| S-CD28 |  | pasa | `test_SCD28_papel_o_tipo_de_variable_cambiado` |  |
| S-CD29 |  | pasa | `test_SCD29_varias_coincidencias_no_se_elige` |  |
| S-CD30 |  | pasa | `test_SCD30_ciclo_lotes_ceros_pausa_y_desconexion` |  |
| S-CD31 |  | pasa | `test_SCD31_tipos_reales_y_redondeo` |  |
| S-CD32 |  | pasa | `test_SCD32_406_no_desconecta_y_no_repite_union_mala` |  |
| S-CD33 |  | pasa | `test_SCD33_ambar_no_se_lee_ni_escribe` |  |
| S-CD34 |  | pasa | `test_SCD34_cambio_id_al_conectar` |  |
| S-CD35 |  | pasa | `test_SCD35_monitor_sin_motor_cero_y_valores` |  |
| S-CD36 |  | pasa | `test_SCD36_406_http_no_desconecta` |  |
| S-CD37 |  | pasa | `test_SCD37_union_nueva_con_conexion_viva_relee_catalogo` |  |
| S-CD38 |  | pasa | `test_SCD38_cambio_de_modo_exige_desconectar` |  |
| S-CD40 |  | pasa | `test_SCD40_guardar_y_abrir_identidades_sin_cambiar_modelo` |  |
| S-CD41 |  | pasa | `test_SCD41_cargador_anterior_real_abre_modo_directo` |  |
| S-CD42 |  | pasa | `test_SCD42_antigua_sin_recurso_abre_en_modbus` |  |
| S-CD43 |  | pasa | `test_SCD43_recurso_corrupto_rechazado_y_union_rota_conservada` |  |
| S-CD44 |  | pasa | `test_SCD44_archivo_grafnet_incluye_recurso_y_se_vuelve_a_abrir` |  |
| S-CD50 |  | pasa | `test_SCD50_conectar_desde_la_ventana_y_cambiar_papel` |  |
| S-CD51 |  | omitida | `test_SCD51_ficheros_del_encargo_sin_nombre_comercial` |  |
| S-CD61 |  | pasa | `test_SCD61_una_salida_puesta_a_cero_por_el_simulador_se_reenvia` | si el simulador las pone a 0 por su cuenta |
| S-CHC01 | REQ-SIM-03 | error | `test_SCHC01_una_secuencia_corta_con_conexion_no_da_fallos` | 12 operaciones al azar (conectar, Play, ediciones, mapa en vivo, red cortada...) con la guarda de hilos no dan fallos |
| S-CHC02 | REQ-SIM-03 | pasa | `test_SCHC02_un_hilo_de_control_que_no_se_para_se_detecta` | si al desconectar el hilo de control sigue vivo, la herramienta lo dice (CON-2 o CON-3). |
| S-CIC01 | REQ-SIM-03, REQ-TMP-02 | pasa | `test_SCIC01_avanza_el_reloj_antes_de_aplicar_y_solo_si_toca` | el ciclo avanza el reloj lógico antes de `tick` y solo si el motor está en marcha y estable. |
| S-CIC02 | REQ-TMP-02 | pasa | `test_SCIC02_el_reloj_conserva_las_fracciones_de_microsegundo` | muchos ciclos cortos suman el tiempo real transcurrido, sin perder el resto de cada uno. |
| S-CIC03 | REQ-SIM-03 | pasa | `test_SCIC03_despierta_en_cuanto_termina_una_peticion` | con un plazo lejano, `despertar` (lo que hace el trabajador de red al acabar) pone el ciclo en marcha enseguida. |
| S-CIC04 | REQ-SIM-03 | pasa | `test_SCIC04_planifica_con_el_periodo` | con periodo de 10 ms el ciclo se repite cada ~10 ms, no cada 15,6 ms (la resolución de un `Event.wait`). |
| S-CIC05 | REQ-SIM-03 | pasa | `test_SCIC05_para_limpio` | `parar` espera al hilo, `vivo` cambia y el candado deja de marcar hilo de control; se puede arrancar otra vez. |
| S-CIC06 | REQ-SIM-03 | pasa | `test_SCIC06_una_excepcion_llega_a_la_pantalla_y_no_mata_el_hilo` | lo que lance un ciclo se pasa a `al_error`; el hilo sigue vivo y sigue ciclando. |
| S-CIC07 | REQ-SIM-03 | pasa | `test_SCIC07_ejecutar_se_decide_en_un_solo_sitio_y_lo_fija_la_pantalla` | `pedir_ejecucion(False)` hace que el ciclo llame a `tick(False)` y no avance el reloj. |
| S-CIC08 | REQ-SIM-03 | pasa | `test_SCIC08_avisa_de_motor_parado_y_de_conexion_caida` | con Play pedido, el ciclo apunta `motor_parado` y `conexion_caida` para que la pantalla los atienda; sin Play no avisa. |
| S-CIC09 | REQ-SIM-03 | pasa | `test_SCIC09_avisa_a_la_pantalla_como_mucho_10_veces_por_segundo` | con un ciclo de 5 ms, las novedades para la pantalla no pasan de ~10 por segundo, salvo un cambio de estado. |
| S-CIC10 | REQ-SIM-03 | pasa | `test_SCIC10_espera_con_precision_y_despierta_al_momento` | `Espera.esperar(5 ms)` tarda ~5 ms (no 16) y `despertar` la corta enseguida, aunque falten segundos. |
| S-CIC11 | REQ-SIM-03 | pasa | `test_SCIC11_un_hilo_que_acaba_solo_libera_la_espera_el_gil_y_la_marca` | si el hilo acaba porque `sigue_vivo` ya no se cumple (sin pasar por `parar`), cierra su espera, quita la marca de hilo de control y |
| S-CIC12 | REQ-SIM-03 | pasa | `test_SCIC12_parar_cierra_la_espera` | `parar` deja cerrada la espera del hilo (sus manejadores del sistema) y el intervalo del GIL como estaba. |
| S-CIC13 | REQ-SIM-03 | pasa | `test_SCIC13_el_gc_se_congela_con_el_primer_hilo_y_se_descongela_con_el_ultimo` | mientras haya algún hilo de control el gc tiene congelado lo vivo (sus recolecciones completas paraban todos los hilos); |
| S-CIC14 | REQ-SIM-03 | pasa | `test_SCIC14_el_hilo_vuelve_a_congelar_el_gc_cada_REFREEZE_S_y_no_si_es_cero` | mientras haya conexión el hilo de control vuelve a congelar el gc cada `REFREEZE_S` (la traza acumulada sale de las |
| S-CLI01 | REQ-EDT-04, REQ-JER-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SCLI01_jerarquia_completa_y_forzados_remapeados` | copia contenido propio y conserva o remapea destinos. |
| S-CLI02 | REQ-EDT-04, REQ-MOD-03 | pasa | `test_SCLI02_frontera_de_enlaces_se_corta` | solo se conservan los enlaces entre elementos copiados. |
| S-CLI03 | REQ-EDT-04, REQ-MOD-01 | pasa | `test_SCLI03_nombres_unicos_sin_duplicar_variables` | 2 con 1–5 ocupados pasa a 6; G1 y t1 usan el siguiente libre. |
| S-CLI04 | REQ-EDT-04, REQ-EDT-05 | pasa | `test_SCLI04_pegar_se_deshace_y_rehace_en_una_operacion` | la copia no cambia el historial y pegar restaura ambos documentos. |
| S-CLI05 | REQ-DAT-01, REQ-EDT-04 | pasa | `test_SCLI05_otro_proyecto_enlaza_variables_por_nombre_y_rechaza_faltantes` | no usa IDs del proyecto origen ni pega parcialmente si faltan variables. |
| S-CLI06 | REQ-ACT-01, REQ-EDT-04, REQ-JER-02 | pasa | `test_SCLI06_accion_y_orden_copiadas_solas_quedan_sueltas` | copiar solo una caja conserva configuración y rompe su enlace de etapa. |
| S-CLI07 | REQ-EDT-03, REQ-EDT-04 | pasa | `test_SCLI07_barras_rutas_y_notas_conservan_geometria_relativa` | barras, notas y rutas internas viajan con sus referencias y coordenadas. |
| S-CLI08 | REQ-DAT-08, REQ-EDT-04 | pasa | `test_SCLI08_texto_y_significado_apuntan_a_la_etapa_copiada_renombrada` | renombrar la copia actualiza texto, bindings y significado de sus receptividades. |
| S-CLI09 | REQ-EDT-04, REQ-JER-05 | pasa | `test_SCLI09_marco_copiado_sin_su_dueno_es_parcial_independiente` | copiar el marco de un recinto no duplica ni referencia la encapsulante exterior. |
| S-CLI10 | REQ-ACT-01, REQ-EDT-04 | pasa | `test_SCLI10_borradores_agrupados_remapean_grupo_y_variables` | copiar un grupo suelto mantiene orden y expresión sin enlazarlo al original. |
| S-CLI11 | REQ-EDT-04, REQ-JER-03 | pasa | `test_SCLI11_pegar_forzado_no_crea_ciclo_silencioso` | un pegado que haría que una orden fuerce su propio parcial se rechaza atómicamente. |
| S-CLI12 | REQ-EDT-04, REQ-EDT-09 | pasa | `test_SCLI12_decisiones_explicitas_conservan_referencia_pendiente` | se mantiene la API de decisión externa pendiente que diagnostica D-REF. |
| S-CLI13 | REQ-EDT-04, REQ-MOD-03 | pasa | `test_SCLI13_marco_copia_barras_de_su_contenido` | copiar un parcial incluye la barra interior aunque no estuviera seleccionada aparte. |
| S-CLI14 | REQ-EDT-04, REQ-JER-05 | pasa | `test_SCLI14_encapsulante_aun_sin_recintos_conserva_su_tipo` | una encapsulante todavía sin recintos no se transforma en ordinaria al copiar. |
| S-CLQ01 | REQ-EDT-04, REQ-EDT-05, REQ-EDT-13 | pasa | `test_SCLQ01_atajos_copiar_cortar_pegar_y_deshacer` | los atajos reales copian, cortan y pegan en transacciones atómicas. |
| S-CLQ02 | REQ-EDT-03, REQ-EDT-04 | pasa | `test_SCLQ02_teclado_pega_bajo_el_raton_en_el_dibujo` | el cursor sobre el dibujo determina el punto de pegado ajustado a rejilla. |
| S-CLQ03 | REQ-EDT-04, REQ-EDT-07, REQ-EDT-13 | pasa | `test_SCLQ03_texto_y_tabla_no_disparan_el_portapapeles_del_diagrama` | Ctrl+C/X/V respeta el foco de campos y tabla de variables. |
| S-CLQ04 | REQ-EDT-01, REQ-EDT-04 | pasa | `test_SCLQ04_otro_proyecto_conserva_portapapeles_y_exige_variables` | cambiar de proyecto conserva la copia y avisa sin pegar si falta una variable. |
| S-CLQ05 | REQ-EDT-03, REQ-EDT-04, REQ-EDT-05 | pasa | `test_SCLQ05_solape_busca_hueco_mas_cercano_y_permite_arrastrar` | pegar encima busca el hueco más cercano, selecciona y se deshace junto. |
| S-CLQ06 | REQ-EDT-04, REQ-EDT-05 | pasa | `test_SCLQ06_cortar_jerarquia_sin_dialogo_y_se_deshace_junto` | cortar un marco actualiza el portapapeles y Ctrl+Z recupera su contenido. |
| S-CLQ07 | REQ-EDT-04, REQ-EDT-13 | pasa | `test_SCLQ07_menus_reales_y_pegar_desactivado_si_vacio` | menú Edición y clic derecho ofrecen las acciones con el estado del portapapeles. |
| S-CLQ08 | REQ-ACT-01, REQ-EDT-04 | pasa | `test_SCLQ08_accion_unida_copiada_sola_se_pega_suelta` | Ctrl+C sobre la caja copia solo la acción, no su etapa ni otras acciones. |
| S-CLQ09 | REQ-ACT-01, REQ-EDT-04 | pasa | `test_SCLQ09_marco_incluye_accion_suelta_y_barra_vacia_interiores` | los elementos sin propietario que están dentro del marco viajan con él. |
| S-CLQ10 | REQ-EDT-04, REQ-MOD-03 | pasa | `test_SCLQ10_clic_derecho_barra_aislada_copia_la_barra_no_otra_seleccion` | el menú de una barra aislada opera sobre ella y nunca sobre una selección anterior. |
| S-CLQ11 | REQ-EDT-03, REQ-EDT-04, REQ-EDT-05 | pasa | `test_SCLQ11_grupo_pega_cerca_con_disposicion_y_un_solo_deshacer` | la búsqueda desplaza todo el fragmento sin alterar sus posiciones relativas. |
| S-CMP01 | REQ-NOR-02, REQ-SEM-09 | pasa | `test_SCMP01_catalogo_coherente` | cada lectura del comparador existe en el perfil, tiene su texto y se comprueba. |
| S-CMP02 | REQ-ACT-02, REQ-EVT-03, REQ-SEM-01, REQ-SEM-09, REQ-TMP-03 | pasa | `test_SCMP02_cada_lectura_hace_lo_que_anuncia` | cada alternativa evoluciona como dice su panel. |
| S-CMP03 | REQ-SEM-09 | pasa | `test_SCMP03_las_lecturas_se_distinguen` | en cada ejemplo, las lecturas no acaban todas igual (si no, el ejemplo no sirve para elegir). |
| S-CMP04 | REQ-DAT-02, REQ-NOR-02 | pasa | `test_SCMP04_registro_de_decisiones` | la respuesta se guarda con su origen; los bloques 1 y 2 vienen de la hoja 08. |
| S-CMP05 | REQ-NOR-02, REQ-SEM-09 | pasa | `test_SCMP05_lecturas_por_defecto_son_las_respuestas_incorporadas` | las respuestas incorporadas (hoja 08 y comparador) son las lecturas por defecto; lo abierto se detiene. |
| S-COL01 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SCOL01_vista_valora_referencias_comparacion_temporal_y_constantes_sin_mutar` | verdad de cada nodo con el entorno del motor, sin alterar estado, tiempos ni traza. |
| S-COL02 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SCOL02_qt_colorea_toda_comparacion_temporal_y_acciones_solo_en_simulacion` | operandos, operadores y duración verdaderos en azul eléctrico; edición y falso conservan su color. |
| S-COL03 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SCOL03_activo_azul_electrico_y_seleccion_azul` | etapa y acción activas en azul eléctrico; selección independiente azul. |
| S-COL04 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SCOL04_parcial_y_recinto_rotulos_izquierdos_y_zona_de_nombre` | ambos rótulos alineados a 30 px; nombre inferior del parcial mantiene su zona de arrastre. |
| S-COL05 | REQ-SIM-03 | pasa | `test_SCOL05_norm_sin_clave_compatible_y_constante_numerica_no_booleana` | norm conserva sus segmentos históricos; el 1 numérico no recibe verdad booleana. |
| S-COL06 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SCOL06_web_y_qt_mismos_segmentos_y_azul_electrico_para_actividad_y_verdad` | JS ejecutado colorea los mismos segmentos que Qt y usa el mismo azul eléctrico para actividad y verdad. |
| S-COL07 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SCOL07_limite_temporal_de_accion_refleja_su_duracion_sin_cambiar_el_motor` | el límite dibujado como negación se resalta mientras la condición negada es verdadera. |
| S-COL08 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SCOL08_negadas_en_receptividad_condicion_y_evento_segun_valor_de_negacion` | NOT p y NOT X se resaltan cuando la negación es verdadera, tanto texto como barra. |
| S-COR01 | REQ-EDT-04 | pasa | `test_SCOR01_copiar_continua_sola_conserva_tipo` | una continua copiada sola no adquiere una condición literal. |
| S-COR02 | REQ-SIM-03 | pasa | `test_SCOR02_bloques_sin_huecos_y_limites` | bloques contiguos limitados, sin escribir canales no asignados. |
| S-COR03 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SCOR03_lectura_completa_en_bloque` | una lectura por bloque; una respuesta incompleta no se publica. |
| S-COR04 | REQ-SIM-03 | pasa | `test_SCOR04_flanco_colorea_su_operando_segun_evento` | todo el texto de un flanco usa su valor, no el nivel de la variable. |
| S-COR05 | REQ-ACT-01, REQ-EDT-02, REQ-EDT-05 | pasa | `test_SCOR05_arrastre_real_crea_continua_deshacer` | arrastre derecho crea una continua en una operación. |
| S-COR06 | REQ-EDT-04 | pasa | `test_SCOR06_accion_sola_y_etapa_con_accion` | selección de acción distinta de seleccionar la etapa con su acción. |
| S-COR07 | REQ-EDT-02 | pasa | `test_SCOR07_selector_no_se_comprime_por_el_estilo` | el estilo general no comprime el selector de variable (28 px fijos en 2.0.1). |
| S-COR08 | REQ-SIM-03 | pasa | `test_SCOR08_color_flanco_en_qt` | un nivel verdadero sin flanco conserva el color normal. |
| S-COR09 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SCOR09_retorno_no_atraviesa_acciones_y_js_usa_la_misma_ruta` | carril de retorno fuera de las cajas, compartido por Qt y JS. |
| S-COR10 | REQ-SIM-03 | pasa | `test_SCOR10_escritura_tcp_conjunta_sin_estado_intermedio` | dos actuadores activos se publican juntos, sin pulsos entre peticiones. |
| S-COR11 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SCOR11_selector_de_variable_no_se_aplasta_tras_parpadear_ni_con_el_panel_alto_o_bajo` | el desplegable «Variable» de una acción conserva su altura fija (28 px en 2.0.1) |
| S-CTL01 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SCTL01_play_stop_muestran_texto_icono_y_conservan_su_comportamiento` | Play inicia y Stop deja todo sin estado; solo cambian los rótulos e iconos. |
| S-CTL02 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SCTL02_operaciones_internas_stop_y_reiniciar_vuelven_al_grafcet` | operaciones internas de Stop/Reiniciar usan el cambio central; la interfaz E/S las deshabilita. |
| S-CTL03 |  | pasa | `test_SCTL03_reiniciar_un_proyecto_vacio_no_abre_un_aviso` |  |
| S-DBR01 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR01_borrar_las_dos_transiciones_de_la_barra_incluye_el_borrador` | plan y borrado retiran la conexión dependiente completa. |
| S-DBR02 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR02_borrar_un_extremo_preserva_borradores_ajenos` | cualquiera de los extremos arrastra solo sus enlaces. |
| S-DBR03 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR03_keep_dangling_conserva_referencias_ordinarias` | conservar referencias ordinarias no conserva conexiones fantasma. |
| S-DBR04 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR04_borrar_el_borrador_conserva_sus_extremos` | se puede borrar solo la conexión no ejecutable. |
| S-DBR05 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR05_desunir_o_borrar_barra_elimina_solo_sus_parejas` | barra y enlaces cambian juntos y el historial los recupera. |
| S-DBR06 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SDBR06_borrar_extremo_y_despues_la_barra_no_deja_huerfanos` | borrar etapas o transiciones limpia también los extremos de la barra. |
| S-DBR07 | REQ-EDT-05, REQ-JER-07 | pasa | `test_SDBR07_borrar_jerarquia_arrastra_borradores_interiores_y_exteriores` | los borradores siguen el alcance transitivo del borrado. |
| S-DBR08 | REQ-DAT-01, REQ-EDT-01 | pasa | `test_SDBR08_sanea_solo_enlaces_con_un_extremo_ausente_y_marca_dirty` | la reparación conserva entidades, vista y borradores editables. |
| S-DBR09 | REQ-EDT-01, REQ-EDT-02 | pasa | `test_SDBR09_modelo_sin_huerfanos_no_necesita_reparacion` | abrir un borrador editable no lo elimina ni pide guardarlo. |
| S-DBR10 | REQ-EDT-05, REQ-EDT-09 | pasa | `test_SDBR10_reparacion_no_se_repite_al_validar_ni_deshacer` | validar no cambia el documento ni el historial de reparación. |
| S-DBR11 | REQ-DAT-02, REQ-EDT-01, REQ-EDT-09 | pasa | `test_SDBR11_fixture_real_elimina_fantasma_sin_perder_el_modelo` | Salto-de-etapas se abre reparado desde la fixture. |
| S-DBR12 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_SDBR12_guardar_y_reabrir_conserva_reparacion_sin_nuevo_aviso` | guardar la reparación permite reabrir sin enlaces fantasma. |
| S-DBR13 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SDBR13_apertura_conserva_otras_referencias_incompletas` | la limpieza de borradores no oculta otros errores de referencia. |
| S-DEC | REQ-EXP-01, REQ-TMP-01 | pasa | `test_SDEC_decimales_y_enteros_exactos` | sin redondeo silencioso ni desbordamiento. |
| S-DECL | REQ-ALC-03, REQ-NOR-01, REQ-NOR-02 | pasa | `test_SDECL_declaracion_sin_conformidad` | la declaración excluye U críticas y no afirma conformidad. |
| S-DRF01 | REQ-EDT-05, REQ-EDT-09 | pasa | `test_SDRF01_referencia_borrada_conserva_nombre_y_bloqueo` | borrar una etapa referenciada conserva X1 en la vista, el significado inválido y deshacer. |
| S-DRF02 | REQ-EDT-03 | pasa | `test_SDRF02_disposicion_automatica_usa_60_sin_cambiar_modelo` | el dibujo automático deja 60 entre etapa y transición, 120 entre etapas; no cambia el modelo. |
| S-DRF03 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SDRF03_anadir_automatico_y_equidistanciar_comparten_60_y_deshacer` | Ctrl+Intro añade a 60 y equidistanciar usa el mismo paso en una operación reversible. |
| S-DRF04 | REQ-DAT-02, REQ-EDT-05, REQ-EDT-09 | pasa | `test_SDRF04_supr_no_expone_ids_en_qt_js_ni_tras_reabrir` | Supr conserva subíndices legibles, bloquea Play y se guarda/abre sin IDs visibles. |
| S-E1001 | REQ-EDT-02 | pasa | `test_SE1001_el_travesano_no_pasa_pegado_al_borde_de_otra_etapa` | REQ-EDT-02. Un enlace conserva su tramo y pasa separado del borde de la etapa vecina. |
| S-E1002 | REQ-EDT-02 | pasa | `test_SE1002_la_barra_junto_al_cuadrado_conserva_el_tramo` | REQ-EDT-02. Una barra a la altura del borde no provoca un giro pegado al cuadrado. |
| S-E1003 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SE1003_las_uniones_dibujadas_aparecen_y_se_quitan_con_el_editor` | REQ-EDT-02, REQ-EDT-05. Dibujar y borrar cada unión cambia solo el tramo del lado correspondiente. |
| S-E1004 | REQ-EDT-02 | pasa | `test_SE1004_el_comentario_alineado_aparta_una_transicion_en_edicion` | REQ-EDT-02. El editor dibuja y selecciona la transición desplazada con sus enlaces. |
| S-E1005 | REQ-EDT-02 | pasa | `test_SE1005_la_web_aparta_la_rama_y_conserva_el_comentario_centrado` | REQ-EDT-02. La web conserva altura y rehace la trayectoria hasta el trazo desplazado. |
| S-E1006 | REQ-EDT-02 | pasa | `test_SE1006_aparta_una_receptividad_que_llega_desde_la_izquierda` | REQ-EDT-02. La etapa conserva su posición aunque la transición estuviera a su izquierda. |
| S-EDI01 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI01_parcial_raiz_etiquetas_y_agrupar` | el grafcet nuevo tiene el parcial raíz «g»; las etiquetas nuevas son 0, 1… (solo el |
| S-EDI02 | REQ-EDT-09 | pasa | `test_SEDI02_comprobar_receptividad_sin_cambiar_el_modelo` | un texto mal escrito se diagnostica sin tocar el modelo; las variables que faltan se listan. |
| S-EDI03 | REQ-EDT-01, REQ-EDT-02, REQ-EDT-14 | pasa | `test_SEDI03_crear_enlazar_y_simular` | E0 (inicial) → t1 «marcha» → E1 → t2 «paro» → E0 se crea con el ratón, |
| S-EDI04 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_SEDI04_guardar_abrir_y_simular` | el grafcet creado se guarda como proyecto, se abre y simula igual; en Editar se |
| S-EDI05 | REQ-EDT-01, REQ-EDT-05 | pasa | `test_SEDI05_deshacer_rehacer_mover_y_borrar` | un arrastre es una sola operación de deshacer; borrar avisa de lo que arrastra y se |
| S-EDI06 | REQ-EDT-09 | pasa | `test_SEDI06_receptividad_mal_escrita_y_diagnosticos` | una receptividad que no se interpreta se conserva como texto, se diagnostica con su corrección, |
| S-EDI07 | REQ-MOD-03 | pasa | `test_SEDI07_enlaces_en_borrador_y_añadir_debajo` | dos elementos del mismo tipo quedan como borrador con su diagnóstico; «añadir debajo» crea |
| S-EDI08 | REQ-EDT-01, REQ-EDT-06 | pasa | `test_SEDI08_etiquetas_y_cambios_sin_guardar` | renombrar una etapa conserva su identidad y actualiza el dibujo; con cambios sin |
| S-EDI10 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI10_el_ratón_real_y_el_dibujo` | los clics del ratón sobre el dibujo llegan al editor; la selección y las marcas se |
| S-EDI100 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI100_limitada_con_condicion_a_medias_pasa_a_borrador` | la condición a medias (con huecos) de una limitada de un fichero antiguo la deja como |
| S-EDI101 | REQ-EDT-02 | pasa | `test_SEDI101_renombrar_con_la_seleccion_cambiada_no_hace_nada` | un editingFinished que llega tarde (la selección cambió, o el elemento ya no existe, por ejemplo tras |
| S-EDI102 | REQ-ACT-01, REQ-EDT-05 | pasa | `test_SEDI102_borrar_una_etapa_borra_sus_acciones_y_se_restaura` | borrar una etapa borra también sus acciones (del modelo y los borradores unidos); la |
| S-EDI103 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SEDI103_botones_nueva_entrada_salida_memoria` | la tabla de variables tiene «+ Entrada», «+ Salida» y «+ Memoria» (tooltips Nueva entrada, |
| S-EDI104 | REQ-ACT-01, REQ-EDT-07 | pasa | `test_SEDI104_panel_de_acciones_lista_de_variables_sin_crear_desde_aqui` | la variable se elige en una lista ordenada por papel (Salidas, Memorias) con su tipo; nunca |
| S-EDI105 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI105_programador_de_valor_de_una_accion_memorizada` | el valor de una memorizada se programa en el panel de la acción: una booleana elige entre las fichas |
| S-EDI106 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI106_frase_explicativa_y_condicion_con_bloques_al_lado` | arriba del panel de la acción, una frase la explica según su tipo; la condición (o el |
| S-EDI107 | REQ-DAT-01, REQ-EDT-14 | pasa | `test_SEDI107_comentarios_en_la_presentacion_guardar_deshacer_y_borrar` | el comentario de una etapa o transición se guarda en `presentation.notes` |
| S-EDI108 | REQ-EDT-14 | pasa | `test_SEDI108_campo_comentario_en_las_propiedades` | el panel de propiedades de la etapa y de la transición tiene el campo «Comentario»: confirmarlo es una |
| S-EDI109 | REQ-EDT-14, REQ-SIM-03 | pasa | `test_SEDI109_dibujo_de_los_comentarios_sin_solapes` | el comentario se dibuja entre comillas tipográficas, en cursiva: el de una transición a la |
| S-EDI11 | REQ-EDT-02 | pasa | `test_SEDI11_puntos_de_union` | etapas y transiciones tienen puntos de unión arriba y abajo; al acercarse se marcan y del punto |
| S-EDI111 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SEDI111_paleta_de_bloques_una_ficha_por_elemento` | en Entradas, Salidas, Etapas, Memorias (y Variables del valor) hay una ficha por cada |
| S-EDI112 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI112_panel_de_opciones_etapa_transicion_y_encaje_a_1360x860` | el panel de opciones de abajo muestra, de una etapa, etiqueta, tipo, comentario y |
| S-EDI113 | REQ-SIM-03 | pasa | `test_SEDI113_traza_en_simular_y_leyenda_en_ayuda` | al simular la traza queda oculta y puede desplegarse y plegarse con su flecha; la leyenda es |
| S-EDI114 | REQ-ACT-01, REQ-EDT-07 | pasa | `test_SEDI114_variables_nuevas_visibles_al_instante_en_la_accion` | con las opciones de la acción a la vista, una variable que se crea, renombra, quita o cambia |
| S-EDI115 | REQ-EDT-02 | pasa | `test_SEDI115_no_colocar_un_elemento_encima_de_otro` | al soltar una ficha de la paleta o al terminar de mover (un elemento o un grupo de acciones), si su caja |
| S-EDI116 | REQ-EDT-02 | pasa | `test_SEDI116_lo_escrito_sin_confirmar_no_se_aplica_a_otro_elemento` | si el elemento mostrado en el panel de opciones cambia sin clic (deshacer, rehacer o selección por |
| S-EDI117 | REQ-ACT-01, REQ-EDT-07 | pasa | `test_SEDI117_lista_de_variables_vacia_o_sin_la_variable_actual` | si no hay ninguna variable que la acción pueda escribir (o la elegida ya no existe), la |
| S-EDI118 | REQ-DAT-01, REQ-EDT-07, REQ-EDT-09 | pasa | `test_SEDI118_nombres_de_variable_con_cifra_delante` | un nombre como 1M1 o 2S3 (nomenclatura industrial) vale como variable: se |
| S-EDI119 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI119_bloque_parentesis_en_todos_los_programadores` | el bloque «( )» está en la carpeta Operadores de todos los programadores (receptividad |
| S-EDI12 | REQ-EDT-02 | pasa | `test_SEDI12_paleta_arrastrar_y_sin_pedir_receptividad` | los elementos de la paleta, a la izquierda, se arrastran al dibujo; una transicion se coloca sin |
| S-EDI120 | REQ-EDT-02 | pasa | `test_SEDI120_dibujo_del_bloque_parentesis_y_de_las_operaciones_anidadas` | el bloque «( )» se dibuja con un paréntesis a cada lado, tan altos como lo que encierra (también si |
| S-EDI121 | REQ-SIM-03 | pasa | `test_SEDI121_traza_a_todo_el_ancho_sin_propiedades_inferiores` | la traza conserva el ancho completo y su divisor al simular. |
| S-EDI122 | REQ-EDT-09 | pasa | `test_SEDI122_opciones_sin_controles_cortados_ni_solapes` | valor y evento se muestran en la flotante sin cortes ni solapes. |
| S-EDI123 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI123_las_acciones_de_una_etapa_apartan_lo_que_estorba` | al añadir acciones a una etapa (Añadir…, el panel o unir una suelta; pegar, en |
| S-EDI124 | REQ-ACT-01, REQ-DAT-01, REQ-EDT-02 | pasa | `test_SEDI124_colocacion_en_matriz_de_dos_columnas` | «En matriz de 2» (menú de la etapa y panel de opciones) coloca las acciones en |
| S-EDI126 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI126_ejemplos_paralelo_y_alternativas_con_una_accion_mas` | en el ejemplo «paralelo», una acción en la etapa B (con la C a 140 de ella) desplaza C, su |
| S-EDI127 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI127_sin_poder_apartar_la_accion_se_queda_encima_con_un_aviso` | si no se puede abrir hueco a la derecha (el obstáculo está debajo de la etapa, o pide más |
| S-EDI128 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI128_editar_una_accion_ya_colocada_aparta_lo_que_pisa` | cambiar la variable (de nombre largo), la condición o el tipo de una acción colocada, o la |
| S-EDI129 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI129_apartar_mueve_barras_acciones_sueltas_y_vias_de_enlaces` | al apartar lo que estorba, lo que queda a la derecha del primer obstáculo se mueve con sus |
| S-EDI13 | REQ-EDT-02 | pasa | `test_SEDI13_propiedades_de_la_etapa` | al abrir Propiedades de una etapa se muestran su etiqueta y su tipo, editables. |
| S-EDI130 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI130_el_corte_no_parte_una_columna` | si lo que estorba es una transición de una columna, se mueve la columna entera (etapas y |
| S-EDI131 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI131_una_barra_de_alternativa_tambien_se_aparta` | una barra «O» (se dibuja sin grosor) cuenta como obstáculo, con un alto mínimo: si las |
| S-EDI132 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI132_separar_acciones_no_mueve_nada_y_la_primera_accion_si_despeja` | «Quitar el enlace» y «Separar» dejan cada acción donde estaba y no mueven ninguna otra |
| S-EDI133 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI133_pegar_una_accion_a_una_etapa_aparta_lo_que_estorba` | pegar una acción suelta a una etapa sigue la misma política que añadirla: si cabe, no se |
| S-EDI134 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI134_cambiar_el_tipo_de_una_accion_aparta_lo_que_estorba` | cambiar el tipo de una acción colocada a otro que se dibuja más ancho («al activar», con |
| S-EDI135 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI135_mover_una_accion_de_orden_aparta_lo_que_estorba` | subir o bajar una acción en la etapa (en una matriz de 2, cuyas columnas toman el ancho de |
| S-EDI136 | REQ-ACT-01, REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI136_renombrar_una_variable_que_ensancha_una_accion_aparta_lo_que_estorba` | renombrar una variable con un nombre más largo ensancha las acciones que la |
| S-EDI137 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI137_sin_hueco_tras_desplazar_se_revierte_el_desplazamiento` | si tras desplazar sigue habiendo algo que estorba (aquí, forzado), lo desplazado se |
| S-EDI138 | REQ-EDT-02 | pasa | `test_SEDI138_la_pila_de_rehacer_queda_como_estaba_si_algo_se_deshace` | una operación atómica que falla con un rehacer pendiente (aunque haga varias operaciones antes de |
| S-EDI139 | REQ-EDT-05, REQ-JER-04, REQ-MOD-07 | pasa | `test_SEDI139_macroetapa_con_su_expansion_entrada_y_salida` | `add_macro` crea la macroetapa, su expansión (un parcial dentro del |
| S-EDI14 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI14_propiedades_de_la_transicion` | la receptividad se arma con botones, variables, comparaciones y temporizadores; lo que |
| S-EDI140 | REQ-EDT-02, REQ-JER-04 | pasa | `test_SEDI140_ejemplo_macroetapa_reconstruido_con_el_editor` | el ejemplo «macroetapa» hecho con el editor simula igual que el del constructor. |
| S-EDI141 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI141_ejemplo_encapsulacion_reconstruido_con_el_editor` | el ejemplo «encapsulacion», con un recinto nuevo o con un parcial ya creado, simula |
| S-EDI142 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SEDI142_ejemplo_forzado_reconstruido_con_el_editor` | el ejemplo «forzado» hecho con el editor simula igual que el del constructor: G no |
| S-EDI143 | REQ-JER-02 | pasa | `test_SEDI143_las_cuatro_formas_de_forzado` | explícita, actual, vacía e inicial, hechas con `add_force`, imponen lo mismo que las del |
| S-EDI144 | REQ-JER-05, REQ-MOD-07 | pasa | `test_SEDI144_recintos_varios_encapsulantes_anidadas_y_marcas` | una encapsulante con varios recintos (y una encapsulante dentro de un recinto) se |
| S-EDI145 | REQ-EDT-05, REQ-JER-04, REQ-JER-05, REQ-MOD-07 | pasa | `test_SEDI145_rechazo_de_macroetapas_y_recintos_invalidos` | lo estructuralmente inválido se rechaza con los diagnósticos |
| S-EDI146 | REQ-JER-02, REQ-JER-03 | pasa | `test_SEDI146_rechazo_de_ordenes_de_forzado_invalidas_y_conflicto_posible` | ciclos, referencias y formas inválidas se rechazan; dos órdenes con igual destino y |
| S-EDI147 | REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI147_editar_ordenes_de_forzado` | `set_force` cambia destino, forma, etapas y origen conservando el ID de la orden; |
| S-EDI148 | REQ-JER-06 | pasa | `test_SEDI148_vaciar_un_recinto_activo_sigue_deteniendose_u08` | forzar vacío un recinto con su encapsulante activa se detiene con D-SEM-PENDIENTE (U-08); con |
| S-EDI149 | REQ-EDT-05, REQ-MOD-07 | pasa | `test_SEDI149_borrar_una_macroetapa_con_todo_lo_suyo` | borrar una macroetapa se lleva su expansión, su entrada y su salida, lo de dentro (también |
| S-EDI15 | REQ-EDT-02 | pasa | `test_SEDI15_transiciones_mas_altas_de_acertar` | el area de una transicion es mas alta que su trazo: se acierta sin punteria. |
| S-EDI150 | REQ-EDT-05, REQ-JER-05 | pasa | `test_SEDI150_borrar_encapsulantes_recintos_y_etapas_con_marcas_u_ordenes` | borrar una etapa marcada o una de un conjunto explícito las quita de su recinto y de su |
| S-EDI151 | REQ-EDT-06, REQ-MOD-06 | pasa | `test_SEDI151_renombrar_parciales_y_macroetapas` | `rename` cambia la etiqueta de un parcial o de una macroetapa conservando su ID y la |
| S-EDI152 | REQ-EDT-03, REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI152_mover_la_macroetapa_y_consultar_la_jerarquia` | `move` coloca una macroetapa como a una etapa (solo presentación: la |
| S-EDI153 | REQ-EDT-05 | pasa | `test_SEDI153_deshacer_y_rehacer_cada_operacion_de_jerarquia` | cada operación de jerarquía es una transacción que se deshace y se rehace sin dejar restos, también |
| S-EDI154 | REQ-DAT-02, REQ-JER-07, REQ-MOD-07 | pasa | `test_SEDI154_ida_y_vuelta_y_vista_con_macroetapas_recintos_y_ordenes` | un modelo con macroetapa, recinto con enlace de activación y orden de forzado, |
| S-EDI155 | REQ-JER-05, REQ-MOD-07 | pasa | `test_SEDI155_el_recinto_toma_el_dueno_y_el_contenido_cuenta_en_el_dueno` | `add_enclosure` pone como dueño del parcial el de la encapsulante si no declara |
| S-EDI156 | REQ-EDT-06 | pasa | `test_SEDI156_add_partial_rechaza_un_nombre_repetido` | dos parciales no se llaman igual (D-NOMBRE-COLISION), como al renombrarlos o al crear la expansión |
| S-EDI157 | REQ-EDT-09, REQ-JER-07 | pasa | `test_SEDI157_nombres_visibles_de_ordenes_recintos_y_expansiones_tambien_en_los_diagnosticos` | `display_names` da nombre a las órdenes de forzado, a los recintos y a las expansiones sin |
| S-EDI158 | REQ-EDT-04, REQ-MOD-07 | pasa | `test_SEDI158_pegar_conserva_jerarquia_y_destino_externo` | copiar macroetapa y encapsulante incluye sus contenidos y conserva el destino externo. |
| S-EDI16 | REQ-EDT-02 | pasa | `test_SEDI16_notacion_del_usuario` | ↑a, ↓a y X1 se traducen a la sintaxis del núcleo y vuelven; los espacios se ignoran al escribir y |
| S-EDI17 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SEDI17_barra_de_simultaneidad` | la simultaneidad es una barra de doble trazo que se arrastra desde la paleta, se |
| S-EDI170 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI170_fichas_macroetapa_y_encapsulante_con_su_dibujo_y_su_ayuda` | la paleta ofrece «Macroetapa» y «Encapsulante» tras las demás fichas; su icono |
| S-EDI171 | REQ-EDT-02, REQ-EDT-05, REQ-JER-04, REQ-MOD-07 | pasa | `test_SEDI171_soltar_la_ficha_macroetapa_crea_la_macroetapa_con_su_expansion` | soltar «Macroetapa» crea la macroetapa en el punto, con su |
| S-EDI172 | REQ-EDT-02, REQ-JER-04, REQ-MOD-07 | pasa | `test_SEDI172_lo_soltado_en_el_marco_de_la_expansion_es_de_su_parcial` | lo que se suelta dentro de la zona de una expansión (etapa, encapsulante, |
| S-EDI173 | REQ-JER-04, REQ-MOD-07 | pasa | `test_SEDI173_una_macroetapa_soltada_en_una_expansion_o_un_recinto_queda_anidada` | una macroetapa soltada dentro de la zona de otra expansión, o en el marco de un recinto, es de |
| S-EDI174 | REQ-EDT-02, REQ-EDT-05, REQ-EDT-09, REQ-JER-05, REQ-MOD-07 | pasa | `test_SEDI174_recinto_vacio_se_ve_se_selecciona_y_se_rellena_arrastrando` | «Añadir recinto…» pide el nombre y crea el recinto de la |
| S-EDI175 | REQ-EDT-09, REQ-JER-05 | pasa | `test_SEDI175_convertir_en_encapsulante_y_volver_a_etapa_ordinaria` | el botón derecho en una etapa ofrece «Tipo de etapa» (Etapa, Encapsulante, |
| S-EDI176 | REQ-JER-05 | pasa | `test_SEDI176_enlace_de_activacion_como_casilla_marcada_o_desmarcada` | el botón derecho en una etapa de un recinto ofrece «Enlace de activación» como casilla (marcada si lo |
| S-EDI177 | REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI177_encuadrar_la_expansion_lleva_la_vista_y_la_resalta_sin_tocar_el_modelo` | «Encuadrar la expansión» en una macroetapa encaja en la vista la zona de su expansión y la |
| S-EDI178 | REQ-EDT-05, REQ-EDT-09, REQ-JER-04 | pasa | `test_SEDI178_borrar_solo_la_entrada_o_la_salida_avisa_y_no_cambia_nada` | borrar solo la entrada o la salida de una expansión (el núcleo lo rechaza con |
| S-EDI179 | REQ-DAT-01, REQ-EDT-05, REQ-MOD-07 | pasa | `test_SEDI179_deshacer_y_rehacer_de_toda_la_jerarquia_y_guardar_y_abrir` | macroetapa, contenido de su expansión, encapsulante, recinto, sus etapas, enlace de |
| S-EDI18 | REQ-EDT-02 | pasa | `test_SEDI18_enlaces_seleccionables_flecha_y_quitar` | un enlace se selecciona con un clic en su trazo; si va de abajo arriba se dibuja con flecha; se |
| S-EDI180 | REQ-EDT-02, REQ-JER-04 | pasa | `test_SEDI180_la_ficha_que_se_arrastra_recuadra_el_parcial_donde_caeria` | al arrastrar una etapa, una encapsulante, una macroetapa o una transición sobre el marco de |
| S-EDI181 | REQ-JER-04, REQ-JER-07 | pasa | `test_SEDI181_marcos_de_los_parciales_como_los_dibuja_el_banco` | el rectángulo de cada parcial que entrega el dibujo (y con el que el editor decide dónde cae lo |
| S-EDI182 | REQ-EDT-02, REQ-JER-04, REQ-SIM-03 | pasa | `test_SEDI182_la_macroetapa_se_enlaza_como_una_etapa_y_lo_construido_simula` | construida con los gestos del editor (ficha de macroetapa, «Añadir debajo», |
| S-EDI183 | REQ-EDT-02, REQ-EDT-05, REQ-EDT-09, REQ-JER-02, REQ-JER-03 | pasa | `test_SEDI183_forzar_un_parcial_crea_la_orden_con_nombres_y_en_una_sola_operacion` | «Forzar un parcial…» en una etapa pide (gancho |
| S-EDI184 | REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI184_la_caja_de_la_orden_se_selecciona_y_se_edita_o_se_quita_desde_su_menu` | la caja «R{…}» de una orden se selecciona con un clic (no se arrastra: no es una acción) y |
| S-EDI185 | REQ-EDT-08, REQ-EDT-09, REQ-JER-07 | pasa | `test_SEDI185_el_panel_de_opciones_muestra_la_ficha_de_jerarquia_con_los_botones_del_menu` | al seleccionar una macroetapa, una encapsulante, una etapa de un recinto, la |
| S-EDI186 | REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI186_encuadrar_la_macroetapa_o_la_encapsulante_y_doble_clic_son_solo_navegacion` | «Encuadrar la macroetapa» en la entrada y la salida de una expansión (y en su zona), |
| S-EDI187 | REQ-EDT-02, REQ-JER-04 | pasa | `test_SEDI187_la_zona_de_suelta_de_un_parcial_incluye_un_margen_a_la_derecha_y_debajo` | lo que se suelta a una etapa de ancho (a la derecha) o de alto (debajo) del marco de un |
| S-EDI188 | REQ-EDT-03, REQ-EDT-05, REQ-JER-05 | pasa | `test_SEDI188_el_marco_de_un_recinto_vacio_se_arrastra_con_una_sola_operacion_de_deshacer` | el marco de un recinto sin etapas se mueve arrastrando su borde (a la rejilla; se |
| S-EDI189 | REQ-ACT-01, REQ-MOD-07 | pasa | `test_SEDI189_las_condiciones_de_una_accion_se_leen_en_el_parcial_de_su_etapa` | la condición, el valor o el evento de una acción se comprueban con los nombres del parcial de |
| S-EDI19 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SEDI19_alternativas_con_el_raton` | la alternativa (O) no es un elemento: se construye con el raton. Una segunda transicion |
| S-EDI190 | REQ-EDT-02, REQ-JER-02, REQ-SIM-03 | pasa | `test_SEDI190_el_ejemplo_forzado_construido_solo_con_gestos_simula_como_el_del_constructor` | el ejemplo «forzado» rehecho con gestos del editor (fichas, enlaces, |
| S-EDI191 | REQ-EDT-05, REQ-JER-02, REQ-SIM-03 | pasa | `test_SEDI191_el_ejemplo_forzado_abierto_se_edita_su_orden_con_el_menu_y_simula_igual` | sobre el ejemplo «forzado» del constructor, el botón derecho en la caja «G{B}» |
| S-EDI192 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SEDI192_dialogo_de_la_orden_de_forzado_con_nombres_formas_y_etapas` | el diálogo de «Forzar un parcial…» (el de la ventana, sustituible) ofrece los parciales por su |
| S-EDI193 | REQ-JER-04, REQ-MOD-03, REQ-MOD-07 | pasa | `test_SEDI193_una_macroetapa_unida_a_una_barra_se_ve_unida_en_la_vista` | una etapa y una macroetapa por encima de una barra de simultaneidad Y y la barra |
| S-EDI194 | REQ-EDT-02, REQ-JER-04, REQ-MOD-03 | pasa | `test_SEDI194_la_macroetapa_unida_a_una_barra_se_ve_unida_a_ella_en_el_editor` | una etapa y una macroetapa unidas con el ratón por encima de una barra Y, y la |
| S-EDI195 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI195_un_enlace_soltado_en_el_borde_o_el_nombre_de_un_marco_abre_la_rama_como_en_un_hueco` | soltar el enlace que sale de un punto de unión en el borde o en el nombre del marco de un |
| S-EDI196 | REQ-EDT-05, REQ-JER-02, REQ-JER-05 | pasa | `test_SEDI196_borrar_avisa_de_las_ordenes_y_los_recintos_que_pierden_etapas` | el aviso de borrado enseña, con nombres, el recinto que pierde su enlace de |
| S-EDI197 | REQ-EDT-05, REQ-EDT-10 | pasa | `test_SEDI197_un_borrado_rechazado_deja_la_marca_de_cambios_como_estaba` | si `borrar` se rechaza (la entrada de una expansión sola, junto a una barra que ya se había |
| S-EDI20 | REQ-MOD-03 | pasa | `test_SEDI20_sentido_del_enlace_segun_el_trazo` | de arriba abajo, el enlace no lleva flecha; de abajo arriba, si (sale solo del trazo). |
| S-EDI200 | REQ-EDT-02 | pasa | `test_SEDI200_la_barra_del_negado_es_una_linea_de_1_25_px_sobre_la_palabra` | la barra de una variable negada es una línea propia de 1,25 px (el sobrerrayado del texto es de 1 px y |
| S-EDI201 | REQ-EDT-02 | pasa | `test_SEDI201_la_barra_cubre_cada_tramo_negado_en_receptividades_condiciones_y_eventos` | un tramo de segmentos negados seguidos (NOT (p AND q), NOT X(A) con su subíndice) lleva una sola |
| S-EDI202 | REQ-EDT-02 | pasa | `test_SEDI202_la_barra_no_cambia_anchos_ni_disposicion` | la barra no cambia lo que mide un texto ni dónde caen las cajas de las acciones (la disposición no |
| S-EDI203 | REQ-EDT-02 | pasa | `test_SEDI203_dibujo_js_y_css_pintan_la_misma_barra` | el banco web (tools/dibujo.js y dibujo.css) pinta la barra del negado como una línea propia de 1,25 px, |
| S-EDI204 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SEDI204_el_estado_del_temporizador_es_solo_lo_transcurrido` | antes de empezar no hay nada que mostrar; mientras cuenta, solo el tiempo transcurrido |
| S-EDI205 | REQ-TMP-01 | pasa | `test_SEDI205_dos_temporizadores_de_la_misma_duracion_se_distinguen_por_su_orden` | «3s/p OR 3s/q/2s»: cada temporizador apunta a su propia aparición de «3s» en el texto; el de |
| S-EDI206 | REQ-TMP-01 | pasa | `test_SEDI206_las_acciones_con_retardo_se_marcan_en_el_modelo_sin_depender_del_estado` | la acción con un retardo en su condición o su evento lleva `tmr` (para reservarle sitio arriba); la |
| S-EDI207 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SEDI207_el_tiempo_transcurrido_va_alineado_encima_de_la_duracion` | en la receptividad «ok · 3s/XB» el «1,00 s» se alinea con el inicio del «3s», justo |
| S-EDI208 | REQ-SIM-03 | pasa | `test_SEDI208_si_no_se_localiza_la_duracion_se_alinea_con_toda_la_receptividad` | un temporizador cuya duración no está en el texto (token desconocido) se alinea al inicio de toda la |
| S-EDI209 | REQ-SIM-03 | pasa | `test_SEDI209_el_tiempo_transcurrido_no_pisa_la_barra_de_la_transicion_ni_el_texto` | el tiempo transcurrido de una receptividad no toca el trazo de la transición, ni su designación, ni el |
| S-EDI21 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SEDI21_abrir_ramas_con_el_raton_de_verdad` | con eventos de raton reales sobre el dibujo (pulsar, mover, soltar): arrastrar de un punto |
| S-EDI210 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SEDI210_condicion_y_evento_de_una_accion_llevan_su_tiempo_encima_de_su_duracion` | en una acción con condición temporizada, y en una memorizada con un evento con retardo, |
| S-EDI211 | REQ-SIM-03 | pasa | `test_SEDI211_el_tiempo_de_una_accion_con_retardo_no_pisa_la_caja_de_arriba` | en una columna de acciones, el tiempo transcurrido de la segunda cabe en el hueco que la disposición le |
| S-EDI212 | REQ-SIM-03 | pasa | `test_SEDI212_dibujo_js_coloca_el_tiempo_encima_de_la_duracion_igual_que_qt` | el banco web escribe solo lo transcurrido encima de la duración (token y aparición, o todo el texto), con |
| S-EDI213 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI213_la_rueda_hace_zoom_anclada_al_puntero` | con Ctrl + rueda, el punto del dibujo que está bajo el cursor se queda bajo el cursor (a menos |
| S-EDI214 | REQ-SIM-03 | pasa | `test_SEDI214_la_rueda_ancla_tambien_con_mucho_zoom_y_cerca_del_borde_de_la_escena` | tras acercar al máximo y desplazarse hasta el borde, la rueda sigue anclada (la escena tiene margen |
| S-EDI215 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI215_centrar_todo_deja_todo_lo_dibujado_dentro_y_centrado` | «Centrar todo» (el botón, `ajustar` y Ctrl+0 del menú) encaja y centra todo el dibujo con |
| S-EDI216 | REQ-EDT-02 | pasa | `test_SEDI216_centrar_todo_al_editar_encaja_lo_dibujado_y_no_el_area_minima` | al editar, «Centrar todo» encaja y centra los elementos dibujados (un dibujo pequeño se amplía), no el |
| S-EDI217 | REQ-SIM-03 | pasa | `test_SEDI217_alejar_no_deja_el_dibujo_fuera_de_la_vista` | a cualquier zoom, hasta el mínimo y desplazándose hasta cualquier extremo, queda a la vista al menos |
| S-EDI218 | REQ-SIM-03 | pasa | `test_SEDI218_zoom_manual_fijo_hasta_centrar_y_doble_clic_al_simular` | tras hacer zoom con la rueda la vista no se reajusta sola (ni al refrescar ni al cambiar de tamaño) |
| S-EDI219 | REQ-SIM-03 | pasa | `test_SEDI219_arrastrar_el_dibujo_con_la_mano_deja_la_vista_manual_y_los_botones_zoomean_al_centro` | al simular, arrastrar el dibujo lo deja donde se suelta (no se reencaja con el siguiente refresco); «+» y |
| S-EDI22 | REQ-SIM-03 | pasa | `test_SEDI22_ejemplo_alternativas` | un proyecto de prueba de alternativas se simula y se edita conservando las flechas de unión. |
| S-EDI220 | REQ-EDT-03, REQ-EDT-05, REQ-EDT-14 | pasa | `test_SEDI220_mover_varios_en_una_sola_operacion_y_deshacerla_entera` | `move_many` mueve etapas, transiciones, barras y acciones sueltas a la vez, con |
| S-EDI221 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI221_mover_varios_crea_la_posicion_que_falta_y_quita_estilos` | un elemento sin posición guardada (por ejemplo un recinto vacío) la recibe al moverse; un |
| S-EDI222 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI222_cadena_lineal_con_distancias_irregulares_queda_a_la_distancia_estandar` | una cadena de etapas y transiciones con distancias irregulares queda con la misma |
| S-EDI223 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI223_la_cadena_se_alcanza_desde_cualquier_elemento_enlace_o_parcial_y_las_aisladas_no_cuentan` | la cadena de un elemento es la componente conexa de etapas, macroetapas y transiciones |
| S-EDI224 | REQ-ACT-01, REQ-EDT-03 | pasa | `test_SEDI224_una_etapa_con_muchas_acciones_aumenta_la_distancia_con_el_nivel_siguiente` | lo que sobresale por debajo de una etapa (`extent`, el alto de sus acciones en columna) pide |
| S-EDI225 | REQ-EDT-03, REQ-MOD-03 | pasa | `test_SEDI225_alternativas_y_simultaneidad_con_barras_a_mitad_de_la_distancia` | las ramas de una alternativa quedan al mismo nivel; en una simultaneidad, las etapas de una |
| S-EDI226 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI226_el_enlace_de_realimentacion_y_las_rutas_manuales` | el enlace que vuelve hacia arriba no cuenta para los niveles (una repetición de secuencia no |
| S-EDI227 | REQ-EDT-03, REQ-JER-04 | pasa | `test_SEDI227_una_cadena_sin_enlaces_con_otras_partes_y_los_parciales_no_se_mezclan` | un enlace entre elementos de parciales distintos no los une en una cadena (cada una se reparte |
| S-EDI228 | REQ-EDT-14, REQ-MOD-03 | pasa | `test_SEDI228_bar_link_enlaza_todas_las_parejas_aunque_alguna_sea_un_borrador` | unir un elemento a una barra enlaza en el modelo CADA pareja (arriba, abajo), también si |
| S-EDI229 | REQ-JER-04, REQ-JER-05, REQ-MOD-03, REQ-MOD-07, REQ-SIM-03 | pasa | `test_SEDI229_una_transicion_sobre_una_barra_activa_todo_lo_que_cuelga_de_ella` | una transición con una barra Y debajo y de ella una |
| S-EDI23 | REQ-MOD-03 | pasa | `test_SEDI23_el_punto_de_arriba_recibe_y_el_enlace_entra_por_arriba` | lo que se arrastra desde el punto de arriba de una transicion es lo que le llega (viene de la etapa |
| S-EDI230 | REQ-MOD-03, REQ-SEM-02 | pasa | `test_SEDI230_una_barra_sobre_una_transicion_exige_todas_las_etapas_de_arriba` | varias etapas por encima de una barra Y y una transición debajo: la transición solo se |
| S-EDI231 | REQ-MOD-03 | pasa | `test_SEDI231_dos_transiciones_sobre_una_barra_son_dos_enlaces_independientes` | lo que `bar_link` crea con transiciones por encima de una barra y una etapa por debajo son los enlaces |
| S-EDI232 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SEDI232_dos_etapas_a_cada_lado_de_una_barra_no_ejecutan_y_se_diagnostican` | una barra entre etapas sin transición (o entre transiciones) deja borradores no ejecutables |
| S-EDI233 | REQ-EDT-05, REQ-MOD-03 | pasa | `test_SEDI233_desunir_y_borrar_la_barra_quitan_solo_sus_enlaces` | quitar un elemento de la barra quita sus enlaces con los del otro lado (y solo esos), borrar |
| S-EDI234 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI234_un_enlace_dibujado_hacia_arriba_que_no_cierra_ningun_ciclo_cuenta_como_descendente` | solo es de realimentación el enlace que vuelve hacia arriba Y cierra un ciclo; si una transición |
| S-EDI235 | REQ-EDT-03, REQ-EDT-14 | pasa | `test_SEDI235_equidistanciar_cualquier_grafo_deja_la_x_en_la_rejilla_sin_tocar_el_modelo_y_es_idempotente` | con cientos de grafos al azar (varias etapas, transiciones con varias etapas antes y después, |
| S-EDI24 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SEDI24_entrada_de_transicion_a_enlace_de_salida` | arrastrar la entrada a un enlace de salida crea otra alternativa, no una simultaneidad. |
| S-EDI240 | REQ-ACT-01, REQ-EDT-05 | pasa | `test_SEDI240_supr_sobre_la_caja_de_una_accion_quita_solo_la_accion` | tras un clic en la caja de la acción de una etapa (la etapa queda seleccionada y la acción |
| S-EDI241 | REQ-EDT-05 | pasa | `test_SEDI241_supr_con_la_etapa_seleccionada_o_varias_cosas_borra_lo_seleccionado` | para borrar la etapa hay que seleccionarla (un clic en la etapa deja de señalar la acción; también |
| S-EDI242 | REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI242_supr_sobre_una_orden_de_forzado_quita_solo_la_orden` | un clic en la caja de una orden de forzado la selecciona (la etapa no) y Supr quita solo la |
| S-EDI243 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SEDI243_varios_seleccionados_se_mueven_juntos_desde_el_primer_clic` | tras seleccionar con el lazo varios elementos (etapas, transiciones, una barra, acciones |
| S-EDI244 | REQ-EDT-02 | pasa | `test_SEDI244_un_clic_sin_mover_deja_solo_ese_elemento_y_mayus_sigue_sumando_y_quitando` | soltar sin haberse movido (un clic simple) sobre un miembro de la selección múltiple deja seleccionado solo |
| S-EDI245 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SEDI245_si_lo_que_se_mueve_queda_encima_de_algo_que_no_se_mueve_vuelve_a_su_sitio` | el mismo aviso de solape que al mover un elemento: si el resultado de mover varios deja algo |
| S-EDI246 | REQ-EDT-02, REQ-EDT-14 | pasa | `test_SEDI246_las_rutas_de_los_enlaces_con_los_dos_extremos_movidos_se_desplazan_con_ellos` | al mover un grupo, las rutas manuales (coordenadas absolutas laneX, exitY, entryY, middleY) de |
| S-EDI247 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI247_el_menu_ofrece_equidistanciar_en_cada_elemento_de_la_cadena_y_en_el_hueco` | el botón derecho en una etapa, una transición o un enlace de una cadena ofrece «Equidistanciar |
| S-EDI248 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI248_la_seleccion_y_todo_el_lienzo_equidistancian_las_cadenas_que_tocan` | con varios elementos seleccionados, el botón derecho en un hueco o en uno de ellos ofrece |
| S-EDI249 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI249_las_acciones_de_una_etapa_piden_mas_altura_y_no_se_solapan_con_el_nivel_siguiente` | una etapa con tres acciones en columna (que llegan hasta 134 por debajo de su centro) separa |
| S-EDI25 | REQ-EDT-02 | pasa | `test_SEDI25_arrastrar_desde_linea_de_seleccion` | clic selecciona un enlace; arrastrarlo mueve su tramo (no abre ninguna rama), en una operación. |
| S-EDI250 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SEDI250_si_algo_quedaria_encima_de_otro_elemento_no_se_equidistancia_y_se_avisa` | si al equidistanciar un elemento de la cadena quedara encima de otro que no es de ella, no |
| S-EDI251 | REQ-DAT-01, REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI251_con_una_barra_de_simultaneidad_cada_barra_va_a_mitad_y_se_guarda_y_se_abre` | una barra enlazada con el ratón entre una transición y dos etapas se alcanza |
| S-EDI252 | REQ-EDT-14, REQ-SIM-03 | pasa | `test_SEDI252_lo_equidistanciado_no_cambia_lo_que_se_simula` | equidistanciar es solo presentación: el grafcet se simula igual antes y después, con los |
| S-EDI253 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SEDI253_la_orden_de_forzado_es_una_ficha_de_la_paleta_como_las_demas` | la paleta ofrece «Forzado» (la orden de forzado: rectángulo doble con «G{ }») tras las |
| S-EDI254 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02, REQ-JER-03 | pasa | `test_SEDI254_soltar_la_ficha_sobre_una_etapa_la_une_a_ella_y_el_dialogo_la_completa_y_pasa_al_modelo` | arrastrar la ficha sobre una etapa la resalta como destino; soltarla |
| S-EDI255 | REQ-EDT-02, REQ-EDT-09, REQ-JER-02 | pasa | `test_SEDI255_cancelar_el_dialogo_no_haber_otro_parcial_o_un_ciclo_no_cambian_nada_y_encima_de_otro_elemento_no_se_coloca` | soltar la ficha encima de una transición, una macroetapa, una barra o una acción |
| S-EDI256 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI256_la_accion_de_una_etapa_de_la_seleccion_mueve_el_grupo_y_un_clic_la_senala` | con la etapa y sus acciones seleccionadas (lazo), pulsar la caja de una acción no deshace la |
| S-EDI258 | REQ-EDT-02, REQ-JER-04, REQ-JER-05, REQ-MOD-03, REQ-SIM-03 | pasa | `test_SEDI258_una_transicion_unida_con_el_raton_a_una_barra_activa_todo_lo_de_debajo_en_cualquier_parcial` | con los gestos del editor (arrastrar de punto de unión a |
| S-EDI259 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SEDI259_la_barra_con_una_etapa_y_una_transicion_por_encima_no_pierde_los_enlaces_de_la_transicion` | con una etapa y una transición por encima de la misma barra (y varias etapas debajo), unidas |
| S-EDI26 | REQ-MOD-03 | pasa | `test_SEDI26_geometria_comun_retorno_y_movimiento` | uniones comunes, retorno fuera de la etapa, flecha automática y recorridos iguales en Qt/web. |
| S-EDI260 | REQ-EDT-07 | pasa | `test_SEDI260_supr_quita_la_variable_seleccionada_como_el_boton` | Supr con una fila seleccionada en la tabla de variables la quita directamente, por el mismo camino que |
| S-EDI261 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SEDI261_supr_de_una_variable_en_uso_se_rechaza_igual_que_quitar` | si el núcleo no deja quitar la variable (se usa), Supr enseña el mismo motivo que el |
| S-EDI262 | REQ-EDT-07 | pasa | `test_SEDI262_supr_con_la_celda_en_edicion_es_del_editor_y_no_borra_el_dibujo` | con el editor de una celda abierto Supr borra texto, no la fila; con la tabla enfocada Supr es de la |
| S-EDI263 | REQ-EDT-07 | pasa | `test_SEDI263_supr_con_varias_filas_y_filas_sin_nombre` | con varias filas seleccionadas Supr las quita todas (una operación de deshacer por variable); si el |
| S-EDI264 | REQ-EDT-07 | pasa | `test_SEDI264_supr_solo_actua_al_editar` | fuera del modo edición (en Play) la tabla de variables no responde a Supr; al volver a Pausa, sí. |
| S-EDI265 | REQ-EDT-11, REQ-SIM-03 | pasa | `test_SEDI265_pestanas_entre_grafcet_planos_y_es_externas` | las tres pestañas identifican la página y se sincronizan por cualquier vía. |
| S-EDI266 | REQ-SIM-03 | pasa | `test_SEDI266_estado_de_conexion_completo_en_pastilla_sin_segunda_fila` | la banda muestra el error entero a distintos anchos sin pisar el cuerpo. |
| S-EDI267 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI267_la_paleta_se_encoge_en_ventanas_bajas_sin_subir_el_minimo_de_alto_de_la_ventana` | en ambos tamaños las fichas se alcanzan con scroll, sin aumentar el mínimo de ventana. |
| S-EDI268 | REQ-EDT-07 | pasa | `test_SEDI268_supr_del_teclado_numerico_tambien_quita_la_variable` | el Supr del teclado numérico (con el modificador de teclado numérico) actúa igual que el Supr normal en la |
| S-EDI269 | REQ-SIM-03 | pasa | `test_SEDI269_un_clic_con_temblor_no_deja_la_vista_manual_y_el_arrastre_empieza_pasada_la_distancia` | al simular, un clic en el que el ratón se mueve menos que la distancia de arrastre del sistema (el temblor |
| S-EDI27 | REQ-SIM-03 | pasa | `test_SEDI27_ejemplos_seleccion_salto_repeticion` | las ramas construidas ejecutan selección, salto y repetición sin cambiar el motor. |
| S-EDI270 | REQ-SIM-03 | pasa | `test_SEDI270_las_pestanas_no_se_mueven_al_cambiar_de_vista` | las pestañas tienen textos y geometría estables al cambiar entre los tres espacios. |
| S-EDI271 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI271_centrar_todo_dice_su_atajo_y_el_doble_clic_de_la_simulacion` | la ayuda del botón «Centrar todo» cita Ctrl+0 y, al simular, el doble clic (que también |
| S-EDI273 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI273_la_leyenda_dice_que_los_trazos_de_dependencia_solo_se_ven_con_el_boton_y_no_habla_de_la_navegacion_antigua` | la leyenda de la ventana ya no dice que la macroetapa va unida a su expansión por |
| S-EDI274 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI274_el_nombre_de_la_encapsulante_va_a_caballo_del_trazo_superior_de_su_recinto_sobre_su_fondo` | el nombre de la encapsulante se escribe a la izquierda sobre el marco de su recinto, con su línea |
| S-EDI275 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI275_dibujo_js_coloca_el_nombre_de_la_encapsulante_igual_que_escritorio` | tools/dibujo.js escribe el nombre de la encapsulante a caballo del trazo de arriba (línea base 5 |
| S-EDI276 | REQ-EDT-02 | pasa | `test_SEDI276_centrar_todo_deja_a_la_vista_el_nombre_y_el_marco_no_depende_de_el` | el nombre sobresale la mitad del marco, así que la caja del dibujo lo incluye y «Centrar todo» lo deja a la |
| S-EDI28 | REQ-EDT-01, REQ-EDT-02 | pasa | `test_SEDI28_salto_inverso_guardar_y_reabrir` | arrastrar la entrada de una etapa a una salida crea el salto; persiste y se deshace entero. |
| S-EDI280 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SEDI280_la_ficha_grafcet_parcial_es_una_ficha_mas_de_la_paleta` | la paleta ofrece «Grafcet parcial» (marco redondeado con «G») antes de «Forzado», con su |
| S-EDI281 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI281_soltar_la_ficha_en_un_hueco_crea_un_parcial_vacio_con_nombre_unico_y_su_marco` | soltar «Grafcet parcial» en un hueco crea, en una sola operación de deshacer, un |
| S-EDI282 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI282_el_marco_vacio_se_selecciona_se_mueve_se_rellena_y_se_renombra` | el marco vacío de un parcial suelto se agarra por su borde (dentro no hay nada que |
| S-EDI283 | REQ-DAT-01, REQ-EDT-01, REQ-EDT-02 | pasa | `test_SEDI283_un_parcial_suelto_sin_etapas_sobrevive_a_guardar_y_abrir_con_su_marco_en_su_sitio` | dos parciales sueltos sin etapas se guardan y se abren (formato actual, sin |
| S-EDI284 | REQ-EDT-05, REQ-JER-02, REQ-JER-03, REQ-SIM-03 | pasa | `test_SEDI284_un_parcial_suelto_es_destino_de_la_ficha_forzado_y_se_borra_con_aviso_y_un_deshacer` | un parcial suelto sale en el diálogo de la ficha «Forzado» (con sus |
| S-EDI285 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SEDI285_el_menu_del_hueco_omite_creacion_redundante_con_paleta` | el botón derecho en un hueco ofrece «Nuevo grafcet parcial aquí» (lo mismo que soltar la |
| S-EDI286 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI286_por_defecto_no_hay_trazos_de_dependencia_y_con_la_opcion_aparecen_los_de_macroetapa_y_encapsulante` | sin la opción (por defecto) no se dibuja ningún trazo discontinuo de dependencia; |
| S-EDI287 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI287_mostrar_u_ocultar_las_dependencias_no_cambia_la_disposicion_los_marcos_ni_la_seleccion` | lo único que cambia al mostrar las dependencias son sus trazos: el resto de lo |
| S-EDI288 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI288_el_boton_mostrar_dependencias_de_la_vista_conmuta_repinta_y_se_recuerda` | la vista tiene el botón conmutable «Mostrar dependencias» tras los controles del zoom, apagado |
| S-EDI289 | REQ-EDT-08, REQ-JER-07, REQ-SIM-03 | pasa | `test_SEDI289_encuadrar_encaja_y_centra_un_rectangulo_con_margen_y_el_tope_de_centrar_todo` | `encuadrar(r)` encaja y centra en la vista el rectángulo de escena `r` con el mismo |
| S-EDI29 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI29_flecha_arrastrar_y_ocultar_sin_cambiar_modelo` | mover y ocultar la flecha son presentación; un arrastre, un deshacer. La flecha sigue |
| S-EDI290 | REQ-EDT-02, REQ-JER-04, REQ-JER-05, REQ-SIM-03 | pasa | `test_SEDI290_dependencias_en_barra_en_edicion_y_simulacion_y_se_recuerda` | «Mostrar dependencias» es un botón conmutable junto a los controles del |
| S-EDI291 | REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI291_encuadrar_la_expansion_encaja_su_zona_con_margen_y_la_resalta` | «Encuadrar la expansión» (botón derecho y doble clic en la macroetapa, y su botón del panel) |
| S-EDI292 | REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI292_encuadrar_la_macroetapa_desde_su_expansion_y_el_tope_de_zoom` | al revés, «Encuadrar la macroetapa» (en la zona de la expansión seleccionada y en su entrada |
| S-EDI293 | REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI293_encuadrar_el_recinto_y_la_encapsulante_en_los_dos_sentidos` | desde una encapsulante, «Encuadrar el recinto» (o «los recintos», con varios, todos juntos) |
| S-EDI294 | REQ-EDT-02, REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI294_las_ayudas_y_las_fichas_hablan_de_encuadrar_y_no_de_la_navegacion_antigua` | la ayuda de las fichas de la paleta y del panel de opciones, y los botones de la |
| S-EDI296 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI296_dibujo_js_acepta_la_misma_opcion_apagada_por_defecto_y_calcula_igual_los_trazos_del_recinto` | tools/dibujo.js y escritorio/diagrama.py tienen la misma opción, `dependencias`, |
| S-EDI297 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI297_guardar_el_dibujo_como_imagen_respeta_mostrar_dependencias` | «Guardar el dibujo como imagen» dibuja con el estado actual del botón «Mostrar |
| S-EDI298 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI298_las_fichas_1_y_0_se_arrastran_a_una_receptividad_vacia` | la carpeta «Constantes» del programador trae las fichas 1 (verdadero) y 0 (falso); soltada en |
| S-EDI299 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI299_las_fichas_1_y_0_con_operadores_se_escriben_y_franquean_como_corresponde` | «1» y «0» combinadas con «y», «o» y «no» se escriben con 1 y 0 en la notación del usuario, se |
| S-EDI30 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SEDI30_recolocar_retorno_y_mover_etapa` | tiradores para carril y alturas; extremos conectados al mover etapas. El recorrido no |
| S-EDI300 | REQ-EDT-09 | pasa | `test_SEDI300_vaciar_el_valor_con_bloques_no_deja_al_panel_con_una_accion_que_ya_no_existe` | al vaciar el valor de una acción memorizada, la acción pasa de acción del modelo a borrador y cambia de |
| S-EDI300 | REQ-EDT-01, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI300_un_borrador_de_forzado_guarda_destino_forma_y_etapas_y_se_valida` | `add_draft_action` y `update_draft_action` admiten el tipo «forzado» con su parcial |
| S-EDI301 | REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI301_borrar_el_parcial_o_las_etapas_a_las_que_apunta_una_orden_sin_completar_le_quita_el_destino_y_se_deshace` | al borrar el parcial destino la orden sin completar pierde su destino y sus etapas; al borrar una |
| S-EDI302 | REQ-DAT-01, REQ-DAT-02, REQ-JER-02 | pasa | `test_SEDI302_el_borrador_de_forzado_se_guarda_y_se_abre_sin_perder_nada_y_no_se_simula` | un proyecto con una orden de forzado suelta y otra unida a una etapa sin destino se |
| S-EDI303 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI303_soltar_la_ficha_en_un_hueco_crea_una_orden_suelta_con_su_rectangulo_doble_y_sin_efecto` | soltar la ficha «Forzado» en un hueco, como la de una acción, crea una orden suelta |
| S-EDI304 | REQ-ACT-01, REQ-EDT-02, REQ-EDT-05 | pasa | `test_SEDI304_se_mueve_como_una_accion_suelta_y_se_pega_al_lado_de_otra_en_un_grupo` | la orden suelta se agarra por su caja y se mueve a la rejilla (una sola operación de |
| S-EDI305 | REQ-ACT-01, REQ-EDT-02, REQ-JER-02 | pasa | `test_SEDI305_se_une_a_una_etapa_con_el_mismo_gesto_que_una_accion_y_sin_destino_no_tiene_efecto` | se une a una etapa arrastrando de su punto de unión izquierdo a la etapa, o del lado |
| S-EDI306 | REQ-EDT-05, REQ-JER-02, REQ-JER-03, REQ-SIM-03 | pasa | `test_SEDI306_al_configurar_el_destino_pasa_al_modelo_en_una_operacion_y_fuerza_al_simular` | con el diálogo de la orden (doble clic o «Configurar orden de forzado…») |
| S-EDI307 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI307_separarla_de_su_etapa_la_devuelve_a_borrador_suelto_con_todos_sus_datos` | quitar el enlace de la etapa con sus acciones (o «Separar de la etapa») deja la orden |
| S-EDI308 | REQ-DAT-01, REQ-EDT-01, REQ-JER-02 | pasa | `test_SEDI308_guardar_y_abrir_conserva_la_orden_suelta_y_la_unida_sin_destino` | una orden suelta (ya configurada) y otra unida a una etapa sin destino se guardan y se |
| S-EDI309 | REQ-EDT-02, REQ-EDT-05, REQ-JER-02 | pasa | `test_SEDI309_el_menu_el_doble_clic_el_panel_y_supr_de_la_orden_sin_completar` | el botón derecho en la orden sin completar ofrece configurarla y quitarla (y separarla |
| S-EDI31 | REQ-EDT-02 | pasa | `test_SEDI31_flecha_union_horizontal_independiente` | la flecha de unión no sale por defecto (el enlace baja); se muestra, se mueve y se oculta; la |
| S-EDI310 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI310_el_cuadro_de_no_compila_y_el_panel_dicen_los_nombres_aunque_los_nombres_esten_desfasados` | con la barra Y de dos etapas arriba y una debajo, el resumen de lo que impide simular, el |
| S-EDI311 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI311_los_rechazos_los_avisos_y_los_nombres_de_los_elementos_no_enseñan_ids` | ningún mensaje de la edición (`mensaje`, `informar`, `rechazar`) deja un ID interno, que se cambia |
| S-EDI312 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI312_los_recintos_nuevos_se_llaman_g1_g2_con_el_mismo_contador_que_los_parciales_sueltos_y_las_macroetapas` | «Añadir recinto…» propone G1, G2… (antes R1, R2…): el primer nombre libre entre los parciales y |
| S-EDI313 | REQ-EDT-02, REQ-JER-04 | pasa | `test_SEDI313_el_marco_del_parcial_rodea_el_retorno_los_enlaces_los_textos_y_las_acciones` | el marco del parcial G de la captura (A, B y C con el retorno de tc a A por la izquierda) rodea |
| S-EDI314 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI314_el_marco_del_recinto_rodea_el_retorno_de_su_etapa_inicial_y_sus_acciones` | el marco del recinto R de la captura (con el retorno de t1 a I por la izquierda y las acciones de J |
| S-EDI315 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI315_el_marco_no_cambia_al_simular_ni_por_el_tiempo_de_un_temporizador` | el marco solo depende de lo estructural: el tiempo transcurrido de un temporizador y el estado de |
| S-EDI316 | REQ-EDT-02, REQ-EDT-08, REQ-JER-07 | pasa | `test_SEDI316_mover_y_encuadrar_usan_el_marco_nuevo` | lo que se suelta en el carril del retorno, que ahora queda dentro del marco, es del |
| S-EDI317 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI317_un_parcial_con_acciones_en_todas_las_colocaciones_barras_y_simultaneidades_lo_lleva_dentro` | con acciones en cada colocación (matriz, columna, fila separada), una condición, un evento, una |
| S-EDI318 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI318_las_dos_esquinas_son_las_del_lado_que_mira_a_la_encapsulante_y_salen_de_las_suyas_mas_cercanas` | con el recinto debajo, a la derecha, a la izquierda o encima de la encapsulante, los dos trazos |
| S-EDI319 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SEDI319_el_dibujo_pone_los_dos_trazos_en_cada_lado_y_cambian_si_el_marco_cambia_de_lado` | dibujado, cada recinto lleva dos trazos grises discontinuos, bajo todo lo demás, a las esquinas |
| S-EDI32 | REQ-EDT-01, REQ-SIM-03 | pasa | `test_SEDI32_dibujo_manual_persistencia_y_simulacion` | los ajustes sobreviven a guardar, abrir, simular y guardar otra copia. |
| S-EDI320 | REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI320_las_dependencias_no_cambian_la_disposicion_y_el_trazo_de_la_macroetapa_sigue_igual` | mostrar las dependencias solo añade sus trazos (dos por recinto); la macroetapa sigue unida a su |
| S-EDI321 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI321_con_el_boton_central_arrastrar_desplaza_el_dibujo_agarrando_el_punto_al_simular` | al simular, con el botón central (la rueda) pulsado, arrastrar desplaza el dibujo como si se |
| S-EDI322 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SEDI322_con_el_boton_central_al_editar_no_selecciona_ni_edita_nada_y_el_izquierdo_sigue_igual` | al editar, el botón central desplaza el dibujo (zoom manual) sin que el editor se entere: no |
| S-EDI323 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI323_centrar_seleccion_encuadra_lo_seleccionado_y_sin_seleccion_no_hace_nada` | junto a «Centrar todo» hay «Centrar selección» (con su ayuda): al editar, encuadra con `encuadrar` |
| S-EDI324 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SEDI324_centrar_todo_deja_arriba_el_alto_del_recuadro_del_zoom_de_mas_y_no_lo_tapa` | «Centrar todo» deja arriba, además del margen de siempre, el alto del recuadro de los controles del |
| S-EDI325 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SEDI325_dibujo_js_dibuja_los_mismos_marcos_y_trazos_de_dependencia_que_qt` | con las mismas medidas de texto (8 px por carácter en los dos), `drawDiagram` de |
| S-EDI326 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SEDI326_el_texto_propio_de_la_aplicacion_no_se_sustituye_aunque_el_id_de_una_variable_sea_una_palabra_corriente` | con una variable de ID «a» y nombre «marcha» (los ID de un fichero externo admiten letras sueltas), |
| S-EDI327 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SEDI327_el_cuadro_de_no_compila_con_las_lecturas_activas_dice_los_nombres_y_no_enseña_ids` | el cuadro «El grafcet no compila con las lecturas de interpretación activas…» (7.7 = B con una |
| S-EDI328 | REQ-EDT-05, REQ-JER-02, REQ-JER-03 | pasa | `test_SEDI328_una_orden_suelta_no_ofrece_destinos_que_formarian_un_ciclo_con_la_etapa_de_cualquier_otro_parcial` | el diálogo de una orden suelta (aún sin etapa) no ofrece el parcial que formaría un ciclo |
| S-EDI33 | REQ-EDT-02 | pasa | `test_SEDI33_una_flecha_por_lazo_y_ninguna_al_bajar` | por defecto solo lleva flecha un enlace que sube, y una por lazo, en el enlace más largo (figura del |
| S-EDI330 | REQ-EDT-02, REQ-EDT-14 | pasa | `test_SEDI330_a_mitad_del_arrastre_los_enlaces_siguen_a_lo_que_se_mueve` | arrastrando con el ratón una selección con el enlace de retorno de ruta manual (dentro o fuera de la |
| S-EDI331 | REQ-UX-01 | pasa | `test_SEDI331_el_pellizco_del_panel_tactil_acerca_y_aleja_anclado_a_los_dedos_y_el_resto_de_eventos_del_visor_sigue_su_curso` | el gesto nativo de zoom se atiende en el visor (filtro de eventos, no una sobrecarga de `viewportEvent` |
| S-EDI34 | REQ-EDT-02 | pasa | `test_SEDI34_agarrar_una_transicion_la_mueve` | el trazo de una transición se agarra para moverla; sus puntos de unión quedan al final de su |
| S-EDI35 | REQ-EDT-02 | pasa | `test_SEDI35_tramo_vertical_minimo_en_etapas_y_transiciones` | un enlace siempre sale de la etapa y llega a la transición (y al revés) con un tramo vertical |
| S-EDI36 | REQ-EDT-02 | pasa | `test_SEDI36_sin_escalones_en_el_tramo_horizontal` | un carril guardado cuando el enlace daba un rodeo no deja un escalón cuando ya no hace falta; con |
| S-EDI37 | REQ-EDT-03 | pasa | `test_SEDI37_iman_alinea_con_el_elemento_enlazado` | al mover una etapa o una transición a dos pasos de rejilla o menos de la vertical de un elemento |
| S-EDI38 | REQ-EDT-02 | pasa | `test_SEDI38_panel_izquierdo_plegable_y_figura_de_la_paleta` | conserva el símbolo al zoom del dibujo y su punto de colocación. |
| S-EDI39 | REQ-ACT-01, REQ-EDT-07 | pasa | `test_SEDI39_acciones_y_variables_en_el_nucleo` | una acción se cambia de arriba abajo conservando su ID y su lugar, se ordena y se quita |
| S-EDI40 | REQ-ACT-01, REQ-EDT-07, REQ-SIM-03 | pasa | `test_SEDI40_contador_por_flanco_con_el_editor` | el ejemplo «contador-flanco» del responsable, hecho con el editor |
| S-EDI401 | REQ-EDT-02 | pasa | `test_SEDI401_comentarios_web_junto_a_sus_etapas_en_dos_columnas` | los comentarios de Preparación quedan a la altura exacta de su propia etapa. |
| S-EDI41 | REQ-EDT-02, REQ-TMP-01 | pasa | `test_SEDI41_retardo_3s_X1_con_el_asistente` | con la etapa X1 en bloques y el bloque «temporizar» encima, la receptividad es 3s/X1, |
| S-EDI42 | REQ-EDT-02 | pasa | `test_SEDI42_ida_y_vuelta_texto_arbol_texto` | el texto se vuelve árbol de bloques y el árbol vuelve al mismo texto, con paréntesis solo donde la |
| S-EDI43 | REQ-EDT-06, REQ-EDT-07 | pasa | `test_SEDI43_panel_de_variables` | el diccionario muestra nombre, papel y tipo (sin inicial, unidad ni usos); renombrar |
| S-EDI44 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI44_acciones_desde_el_dibujo` | botón derecho en una etapa: «Añadir acción…»; la acción se dibuja a su derecha; un |
| S-EDI45 | REQ-EDT-02 | pasa | `test_SEDI45_constantes_1_y_0` | en la notación del usuario se ve 1 y 0 y se guarda true y false, solo como operando booleano |
| S-EDI46 | REQ-EDT-02, REQ-TMP-01 | pasa | `test_SEDI46_retardo_con_parentesis_anidados` | la condición de un retardo puede llevar paréntesis anidados (3s/(a AND (b OR c)), |
| S-EDI47 | REQ-EDT-02 | pasa | `test_SEDI47_aviso_de_x1_ambiguo` | si existen la etapa E1 y la etapa 1, X1 se sigue resolviendo a E1, pero se señala que podría ser |
| S-EDI48 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI48_panel_de_acciones_vista_previa_y_avisos` | el panel de la acción no lleva programador de condición dentro (la condición y el evento se |
| S-EDI49 | REQ-EDT-07 | pasa | `test_SEDI49_memorias_en_la_interfaz` | las variables internas se llaman «memorias» en la interfaz; el papel guardado sigue siendo |
| S-EDI50 | REQ-EDT-02 | pasa | `test_SEDI50_soltar_envolver_sustituir_y_quitar` | un bloque suelto en un hueco lo encaja; uno que envuelve sobre un hueco ocupado deja el bloque que |
| S-EDI51 | REQ-EDT-02 | pasa | `test_SEDI51_desplegables_y_campos` | el desplegable de una variable ofrece las booleanas de su papel, el de una etapa todas las etapas y |
| S-EDI52 | REQ-EDT-02 | pasa | `test_SEDI52_texto_y_bloques_sincronizados` | un texto (el guardado) se pasa a bloques con `poner`; uno que no se puede analizar no cambia los |
| S-EDI53 | REQ-EDT-02 | pasa | `test_SEDI53_deshacer_cambios_de_bloques` | en el panel de la transición cada cambio de bloques es una operación del editor y se deshace con su |
| S-EDI54 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SEDI54_paleta_por_categorias` | el catálogo (una ficha por variable y etapa, con el color de su origen) y la banda de cuatro categorías |
| S-EDI56 | REQ-EDT-02 | pasa | `test_SEDI56_cabe_a_200_px_y_crece_en_alto` | el área y la paleta caben a 200 px sin barra horizontal; el área crece en alto al estrecharse y |
| S-EDI57 | REQ-EDT-02 | pasa | `test_SEDI57_raton_clic_en_piezas_y_arrastres_recibidos` | un clic en un desplegable abre su menú y en un campo, su editor (Intro aplica, Esc descarta); |
| S-EDI58 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI58_receptividad_1_y_accion_entera` | una receptividad «1» se guarda como true y se valida sin D-TIPO; el valor de una acción |
| S-EDI59 | REQ-EDT-02 | pasa | `test_SEDI59_panel_de_opciones_abajo_sin_pestanas` | el panel inferior, al editar, es un único panel «Opciones» (sin pestañas) con la receptividad de la |
| S-EDI60 | REQ-EDT-02 | pasa | `test_SEDI60_bloques_y_texto_sincronizados_en_el_panel` | un cambio de bloques escribe el texto de la fórmula del panel de opciones y es una operación del |
| S-EDI61 | REQ-EDT-02 | pasa | `test_SEDI61_panel_plegado_se_despliega_con_el_doble_clic` | con el panel inferior plegado no se despliega solo al seleccionar; el doble clic en una transición, |
| S-EDI62 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI62_ficha_accion_en_la_paleta` | la paleta ofrece la ficha «Acción» (continua) con su figura (el lado izquierdo, bajo |
| S-EDI63 | REQ-EDT-02 | pasa | `test_SEDI63_y_y_o_con_colores_distintos` | «y» y «o» siguen en Operadores pero se dibujan con colores distintos entre sí y del resto de |
| S-EDI64 | REQ-EDT-02 | pasa | `test_SEDI64_categorias_horizontales_y_bloques_en_columna` | el catálogo, una columna de fichas (una debajo de otra) a la izquierda; a su derecha, la banda de categorías (las |
| S-EDI65 | REQ-EDT-02 | pasa | `test_SEDI65_arrastre_de_las_paletas` | la paleta «Elementos» se arrastra (el arrastre se activa después de fijar el modo de iconos y el |
| S-EDI66 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SEDI66_variables_nuevas_al_dia_en_el_programador` | al crear, renombrar, quitar o cambiar de papel una variable (panel Variables, panel de |
| S-EDI67 | REQ-EDT-02 | pasa | `test_SEDI67_carpetas_en_su_orden_y_temporizadores` | la cinta 2.0.1 conserva el orden de claves (operador, tiempo, comparacion, constante) con prefijo «Insertar:» y el |
| S-EDI68 | REQ-EDT-02 | pasa | `test_SEDI68_receptividad_en_el_panel_con_texto_de_solo_lectura` | la receptividad se edita con bloques; en 2.0.1 la etiqueta va inline en la cabecera de la flotante y el comentario |
| S-EDI69 | REQ-EDT-02 | pasa | `test_SEDI69_lazo_de_seleccion` | arrastrar desde un hueco dibuja un rectángulo y selecciona lo que queda dentro (etapas, |
| S-EDI70 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI70_soltar_la_ficha_accion_crea_una_accion_suelta` | la ficha «Continua», soltada en cualquier sitio, crea una acción continua suelta sin |
| S-EDI71 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI71_enlazar_una_accion_a_una_etapa_separarla_y_deshacer` | arrastrar del punto de unión de una acción suelta a una etapa la une: con variable pasa a |
| S-EDI72 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI72_tipo_de_accion_por_el_boton_derecho` | el botón derecho en una acción (suelta o unida) ofrece un submenú «Tipo de acción» con |
| S-EDI73 | REQ-DAT-01, REQ-EDT-09, REQ-EDT-14 | pasa | `test_SEDI73_guardar_abrir_con_borradores_avisos_y_deshacer` | los borradores de acción se guardan en la presentación |
| S-EDI74 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI74_opciones_de_una_accion_suelta_o_sin_completar` | «Editar…» de una acción suelta abre sus opciones en el panel inferior (con el límite de |
| S-EDI75 | REQ-ACT-01, REQ-TMP-02 | pasa | `test_SEDI75_accion_limitada_se_dibuja_como_condicion_not_d_sobre_x` | una acción limitada en el tiempo se dibuja como en la norma, con su límite como una |
| S-EDI76 | REQ-EDT-09 | pasa | `test_SEDI76_mensajes_informativos_y_barra_de_estado` | un aviso informativo de la edición no sale en rojo (el rojo es de los errores); el mensaje temporal |
| S-EDI76b | REQ-EDT-09 | pasa | `test_SEDI76b_el_mensaje_de_seleccion_no_se_pinta_encima_de_la_firma_ni_del_detalle` | el mensaje temporal ocupa el centro y deja visibles la conformidad y la firma. |
| S-EDI77 | REQ-DAT-01, REQ-EDT-09 | pasa | `test_SEDI77_borradores_danados_al_abrir` | un `draftActions` corrupto no rompe la apertura: se descartan los dañados (no son |
| S-EDI78 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SEDI78_anchos_de_los_paneles_laterales` | al editar, los paneles laterales tienen un ancho único y fijo (el que piden las dos |
| S-EDI79 | REQ-EDT-07 | pasa | `test_SEDI79_tabla_de_variables_nombre_papel_tipo` | la tabla tiene solo Nombre, Papel y Tipo; se ofrecen Booleana, Entera y Decimal con 2 decimales; |
| S-EDI80 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SEDI80_variable_nueva_sin_nombre` | «Nueva variable» añade una fila en blanco que solo existe en la interfaz; al escribir un |
| S-EDI81 | REQ-EDT-09 | pasa | `test_SEDI81_parpadeo_naranja_en_los_errores` | un rechazo, un intento de simular con errores, un clic en Diagnósticos (también en el aviso de un |
| S-EDI82 | REQ-ACT-01, REQ-DAT-01, REQ-EDT-02 | pasa | `test_SEDI82_colocacion_de_las_acciones_de_una_etapa` | por defecto, cajas pegadas en fila; el botón derecho en la etapa ofrece |
| S-EDI83 | REQ-ACT-01 | pasa | `test_SEDI83_condicion_y_banderita_encima_sin_solaparse` | en las tres colocaciones, la condición (trazo vertical a la izquierda de la caja y su texto), la |
| S-EDI84 | REQ-ACT-01 | pasa | `test_SEDI84_banco_dibuja_las_colocaciones_como_el_editor` | tools/dibujo.js (banco y comparador) lee `actionLayout` de la vista y dibuja las cuatro colocaciones |
| S-EDI85 | REQ-EDT-07 | pasa | `test_SEDI85_papel_y_tipo_como_texto_con_desplegable_al_editar` | Papel y Tipo se ven como texto; al editar la celda aparece un desplegable con las opciones y al elegir se |
| S-EDI86 | REQ-ACT-01 | pasa | `test_SEDI86_limitada_dibuja_x_de_la_etiqueta_no_del_id` | la condición de una acción limitada (`NOT 3s/X…`) usa la etiqueta de la etapa (X0), no su ID interno, |
| S-EDI87 | REQ-EDT-02 | pasa | `test_SEDI87_los_elementos_solo_se_colocan_arrastrando` | no hay modo herramienta para colocar: un clic en una ficha solo muestra su ayuda, un clic en el |
| S-EDI88 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI88_paleta_por_secciones_y_cinco_fichas_de_accion` | la paleta es una sola lista, sin carpetas, con etapa, transición, simultaneidad, una |
| S-EDI89 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI89_punto_derecho_de_la_etapa_y_union_con_acciones_sueltas` | la etapa tiene un punto de unión en el centro de su lado derecho (visible al pasar el |
| S-EDI90 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI90_pegar_una_accion_al_lado_de_otra_con_iman` | soltar (o mover) una acción suelta de modo que toque el lado derecho de otra acción de la |
| S-EDI91 | REQ-ACT-01, REQ-DAT-01 | pasa | `test_SEDI91_grupos_sueltos_se_mueven_y_se_unen_juntos` | varias acciones sueltas pegadas forman un grupo suelto (`grupo` y `orden` en la |
| S-EDI92 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI92_el_enlace_de_las_acciones_se_selecciona_y_se_elimina` | el trazo que une la etapa con sus acciones se selecciona con un clic (se resalta); Supr |
| S-EDI93 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI93_condicion_y_evento_de_una_accion_en_el_panel_de_opciones` | al seleccionar una acción condicionada (o por evento, o una continua limitada de un |
| S-EDI94 | REQ-ACT-01, REQ-EDT-02, REQ-EDT-07 | pasa | `test_SEDI94_evento_acciones_sueltas_limitada_y_crear_las_que_faltan` | el panel de opciones programa también el evento de una acción, la condición de |
| S-EDI95 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SEDI95_el_panel_conserva_condicion_evento_y_limite` | el panel de la acción no lleva programador de condición dentro y conserva la condición y el |
| S-EDI96 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SEDI96_nombres_de_variable_reservados` | en la interfaz se rechaza, con mensaje y parpadeo, un nombre de variable que no se puede |
| S-EDI97 | REQ-EDT-02 | pasa | `test_SEDI97_y_y_o_de_varias_entradas` | los bloques «y» y «o» llevan un «+» al final que añade otro hueco (sin «×»: un hueco vacío |
| S-EDI98 | REQ-ACT-01, REQ-DAT-01 | pasa | `test_SEDI98_acciones_sueltas_en_grupo_en_el_nucleo` | el editor guarda en `presentation.draftActions` los grupos de acciones sueltas (`grupo`, |
| S-EDI99 | REQ-EDT-02 | pasa | `test_SEDI99_y_y_o_con_muchos_operandos` | un «y» o un «o» de 10, 11 o 26 operandos (las claves de los huecos no chocan con la clase del nodo): |
| S-EJ01 | REQ-ACT-05, REQ-EVT-03, REQ-SEM-06 | pasa | `test_SEJ01_contador_en_etapa_inestable` | ejemplo del responsable; la etapa inestable 2 suma en CT y vuelve a 1 mientras CT < 3. |
| S-EJ02 | REQ-ACT-02, REQ-EVT-01, REQ-EVT-03 | pasa | `test_SEJ02_contador_por_flanco_en_una_etapa` | ejemplo del responsable; una cuenta por cada subida de I02 con 1 activa, ninguna en 0. |
| S-ERR01 | REQ-EDT-09 | pasa | `test_SERR01_marcar_y_desmarcar_muestra_y_oculta_el_aviso_en_vivo` | al editar, el panel no se abre solo aunque haya errores; la pastilla refleja el estado real y |
| S-ERR02 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SERR02_play_con_errores_no_simula_marca_el_boton_y_despliega_la_lista` | Play con errores que impiden simular no simula y abre el panel de errores con la lista. |
| S-ERR03 | REQ-EDT-09 | pasa | `test_SERR03_marcado_por_un_play_fallido_se_desmarca_solo_al_corregir_y_el_del_usuario_no` | si el panel lo abrió un Play fallido y los errores desaparecen, se cierra solo; si lo abrió el |
| S-ERR04 | REQ-EDT-09 | pasa | `test_SERR04_al_simular_el_boton_esta_desactivado_y_el_aviso_se_oculta` | al simular, «Ver › Mostrar errores» queda desactivada, la pastilla no es clickable, el panel se |
| S-ERR05 | REQ-EDT-11 | pasa | `test_SERR05_el_boton_cabe_a_1366_y_oculta_el_texto_antes_que_el_boton` | la barra derecha solo lleva «Mostrar dependencias» (sin botón «Errores» arriba), cabe a 1366, |
| S-ERR06 | REQ-EDT-09 | pasa | `test_SERR06_el_zoom_y_el_aviso_no_se_solapan_a_ningun_tamaño` | con el panel abierto abajo a la izquierda, el recuadro del zoom y el panel no se pisan ni se salen |
| S-ERR07 | REQ-EDT-09 | pasa | `test_SERR07_la_ayuda_del_dibujo_es_siempre_el_boton_ayuda_salvo_un_mensaje_de_error` | a todos los tamaños la ayuda habitual se consulta desde el menú Ayuda; activarlo despliega |
| S-ERR08 | REQ-EDT-09 | pasa | `test_SERR08_el_resumen_de_incidencias_es_un_enlace_sin_recuadro_ni_fondo` | la cabecera del panel de errores distingue rojo con errores y ámbar con solo avisos, |
| S-ERR09 | REQ-EDT-09 | pasa | `test_SERR09_al_marcar_el_boton_la_lista_sale_desplegada_y_el_enlace_la_pliega` | al abrir desde la pastilla o «Ver › Mostrar errores», la lista sale visible y se cierra con la |
| S-ESC01 | REQ-EDT-01 | pasa | `test_SESC01_primitivas_con_parcial_y_elementos` | cada primitiva queda anotada como una tupla comparable, con su parcial y sus elementos. |
| S-ESC01 | REQ-ACT-03, REQ-EDT-09 | pasa | `test_SESC01_conflictos_seguros_no_compilan` | activación/activación, desactivación/desactivación, activación/desactivación y misma etapa. |
| S-ESC02 | REQ-EDT-01 | pasa | `test_SESC02_texto_devuelve_su_ancho_y_anota_negacion_y_halo` | un texto anota su sitio según el ancla, la barra de cada tramo negado y el fondo del rótulo. |
| S-ESC02 | REQ-ACT-03, REQ-ACT-05 | pasa | `test_SESC02_no_son_conflictos_seguros` | la misma constante, etapas en secuencia y eventos distintos no impiden compilar. |
| S-ESC03 | REQ-EDT-01 | pasa | `test_SESC03_grupos_en_orden_de_aparicion` | lo anotado pertenece al grupo actual y el orden de los grupos es el de su primer descriptor; volver a un |
| S-ESC04 | REQ-EDT-01 | pasa | `test_SESC04_notas_congeladas` | una nota se anota como datos inmutables con su selección. |
| S-ESC04b | REQ-EDT-01 | pasa | `test_SESC04b_cada_figura_directa_tiene_su_descriptor` | sobre la guía GEMMA, la grabadora anota tantos descriptores de cada tipo como ítems crea el dibujo directo |
| S-ESC05 | REQ-EDT-01 | pasa | `test_SESC05_realizar_el_modelo_visual_da_la_misma_escena_que_el_dibujo_directo` | en GEMMA, el proyecto generado y Linea larga, con selección, marcas, parpadeo y dependencias, la escena |
| S-ESC06 | REQ-SIM-01 | pasa | `test_SESC06_dibujar_y_el_dibujo_directo_dan_lo_mismo_en_edicion_y_en_simulacion` | `dibujar` (por descriptores) coincide con `dibujar_directo` sobre la escena del diagrama, también con el |
| S-ESC07 | REQ-EDT-01 | pasa | `test_SESC07_cada_grupo_es_contiguo_y_cada_elemento_tiene_su_objeto` | los descriptores de un objeto son contiguos en el orden de dibujo, ninguno queda sin grupo y todo |
| S-ESC08 | REQ-EDT-01 | pasa | `test_SESC08_construir_es_determinista_y_no_cambia_el_modelo` | dos construcciones seguidas son iguales y `M` no se modifica. |
| S-ESC09 | REQ-EDT-01 | pasa | `test_SESC09_el_modelo_visual_se_puede_construir_sin_figuras_en_la_escena` | construir no crea ítems en ninguna escena (solo mide textos). |
| S-ESC10 | REQ-EDT-01 | pasa | `test_SESC10_sin_anterior_todo_son_altas` | el primer modelo visual es todo altas, sin bajas ni cambios. |
| S-ESC11 | REQ-EDT-01 | pasa | `test_SESC11_altas_bajas_y_cambios_con_su_forma` | altas, bajas y cambiadas, y si lo cambiado conserva el número y el tipo de sus descriptores. |
| S-ESC12 | REQ-EDT-01 | pasa | `test_SESC12_sin_cambios_la_diferencia_esta_vacia` | dos modelos visuales iguales no dan ninguna tarea. |
| S-ESC13 | REQ-EDT-01 | pasa | `test_SESC13_orden_cambiado` | solo se reordenan los objetos que se mueven, no todos los que quedan detrás. |
| S-ESC14 | REQ-EDT-01 | pasa | `test_SESC14_mover_una_etapa_cambia_su_objeto_y_lo_que_la_rodea` | mover una etapa cambia su objeto, el de sus acciones y los enlaces que la tocan, sin altas ni bajas. |
| S-ESC15 | REQ-EDT-01 | pasa | `test_SESC15_anadir_y_borrar_una_accion` | añadir una acción da de alta su objeto (sin bajas) y borrarla lo da de baja. |
| S-ESC16 | REQ-EDT-01 | pasa | `test_SESC16_deshacer_y_rehacer_devuelven_exactamente_el_modelo_visual_anterior` | deshacer deja un modelo visual idéntico al de antes de la operación, y rehacer al de después. |
| S-ESC17 | REQ-EDT-01 | pasa | `test_SESC17_cambiar_un_texto_y_la_seleccion` | cambiar una receptividad toca su transición y poco más; seleccionar solo cambia realces y marcas. |
| S-ESC18 | REQ-EDT-01 | pasa | `test_SESC18_equidistanciar_y_una_secuencia_al_azar_cumplen_la_propiedad` | tras Equidistanciar y tras 40 operaciones al azar, `aplicar(diferencia(a, b), a)` es siempre `b`. |
| S-ESC20 | REQ-EDT-01 | pasa | `test_SESC20_una_clave_que_reaparece_pasa_a_ser_otra_y_cada_grupo_es_contiguo` | al volver a entrar en un grupo del que se salió, el grupo nuevo tiene clave propia (`#2`, `#3`…). |
| S-ESC21 | REQ-EDT-01 | pasa | `test_SESC21_un_grupo_sin_descriptores_no_cuenta_como_salida` | entrar y salir sin dibujar nada no obliga a renombrar la clave. |
| S-ESC22 | REQ-EDT-01 | pasa | `test_SESC22_mover_una_etapa_solo_crea_lo_que_cambia_y_deja_el_resto_como_estaba` | tras mover una etapa se crean muy pocos ítems, los de lo lejano conservan su identidad y la escena es la |
| S-ESC23 | REQ-EDT-09 | pasa | `test_SESC23_si_construir_falla_la_escena_queda_como_estaba` | una excepción al construir el modelo visual no deja la escena a medias (H1). |
| S-ESC24 | REQ-EDT-09 | pasa | `test_SESC24_si_aplicar_falla_se_rehace_la_escena_entera` | un fallo al aplicar la diferencia rehace la escena por completo y la deja como el dibujo directo. |
| S-ESC25 | REQ-EDT-01 | pasa | `test_SESC25_las_marcas_provisionales_se_retiran_al_redibujar` | el lazo, el imán y las anclas no sobreviven a un redibujado ni se duplican. |
| S-ESC26 | REQ-SIM-01 | pasa | `test_SESC26_play_y_stop_dejan_la_escena_como_el_dibujo_directo` | Play y Stop pasan por la escena incremental (E4: también al simular hay registro) y la dejan como el dibujo |
| S-ESC27 | REQ-EDT-01 | pasa | `test_SESC27_equidistanciar_rehace_por_lotes_y_queda_igual` | cuando cambia casi todo, se rehace la escena y el resultado coincide con el dibujo directo. |
| S-ESC28 | REQ-EDT-01 | pasa | `test_SESC28_los_proyectos_reales_no_necesitan_claves_repetidas` | en GEMMA, el proyecto generado y Linea larga ninguna clave del modelo visual lleva sufijo `#n`. |
| S-ESC29 | REQ-EDT-01 | pasa | `test_SESC29_sin_el_apilado_la_prueba_de_choque_lo_detecta` | si `_apilar` no coloca los ítems nuevos, el orden entre ítems de igual `z` difiere del dibujo directo y la |
| S-ESC30 | REQ-EDT-09 | pasa | `test_SESC30_ningun_item_de_la_escena_pasa_a_ser_propiedad_de_python` | tras mover, alternar dependencias y volver de la simulación, ningún ítem de la escena es propiedad de |
| S-ESC31 | REQ-EDT-09 | pasa | `test_SESC31_la_ayuda_emergente_no_borra_items_de_la_escena` | pasar el ratón por un ítem sin ayuda (una línea de enlace) no lo deja como propiedad de Python ni lo borra de |
| S-ESC32 | REQ-EDT-01 | pasa | `test_SESC32_el_apilado_de_igual_z_es_el_del_dibujo_completo_con_cualquier_secuencia` | con muchos objetos de igual `z`, altas, bajas, cambios y reordenamientos al azar dejan el apilado |
| S-ESC40 | REQ-EDT-02 | pasa | `test_SESC40_sin_filtro_mostrar_no_recorre_la_escena_para_filtrar` | sin filtro de parcial, redibujar no recorre todos los ítems de la escena (nada que ocultar ni atenuar). |
| S-ESC41 | REQ-EDT-02 | pasa | `test_SESC41_el_filtro_se_aplica_y_se_retira_del_todo_aunque_se_redibuje_entre_medias` | con el filtro puesto, los ítems de otros parciales se ocultan o atenúan también tras redibujar; al quitarlo |
| S-ESC42 | REQ-SIM-01 | pasa | `test_SESC42_la_escena_ya_no_guarda_textos_reservados_y_un_texto_nuevo_nace_visible_y_opaco` | sin reserva de textos (H3 retirada de raíz), cada texto es nuevo, visible y opaco, y tras un filtro de parcial |
| S-ESC43 | REQ-EDT-01 | pasa | `test_SESC43_no_queda_cache_global_de_rutas` | ya no existen `rutas_diagrama`, `geometria.rutas` ni el nombre `rutas` en la fachada de Edicion. |
| S-ESC44 | REQ-EDT-01 | pasa | `test_SESC44_enlaces_lee_el_modelo_sin_recalcular_el_recorrido` | tras reconstruir, `enlaces(M)` no vuelve a llamar a `routing.enlaces`, por muchas veces que se pida. |
| S-ESC45 | REQ-EDT-01 | pasa | `test_SESC45_reconstruir_calcula_el_recorrido_una_sola_vez` | una reconstrucción hace una sola llamada a `routing.enlaces` (la de la `Vista`) cuando no hay nombres con |
| S-ESC46 | REQ-EDT-01 | pasa | `test_SESC46_quitar_comillas_dice_si_cambio_algo` | `quitar_comillas_vista` devuelve si cambió algún texto (entonces el recorrido se recalcula). |
| S-ESC47 | REQ-EDT-01 | pasa | `test_SESC47_enlaces_coincide_con_el_calculo_en_limpio_tras_cualquier_operacion` | tras 40 operaciones al azar, `enlaces(M)` es el cálculo en limpio y `recalcular` lo rehace tras tocar `M` |
| S-ESC48 | REQ-SIM-01 | pasa | `test_SESC48_un_modelo_sin_enlaces_calculados_se_resuelve_sin_recordar` | el modelo de una vista de simulación (que trae `links` pero no `enlaces`) y uno hecho a mano se resuelven |
| S-ESC49 | REQ-EDT-01 | pasa | `test_SESC49_un_dibujo_vinculado_solo_pinta_los_enlaces_de_su_seleccion` | la copia filtrada de una selección (hojas y planos) no conserva los recorridos de toda la vista: `enlaces` da |
| S-ESC50 | REQ-EDT-09 | pasa | `test_SESC50_los_diagnosticos_no_vuelven_a_validar_el_mismo_modelo` | pedir los diagnósticos varias veces sobre los mismos documentos valida una sola vez; tras un cambio, otra. |
| S-ESC50 | REQ-EDT-01 | pasa | `test_SESC50_un_documento_de_hoja_vacio_no_dibuja_enlaces` | `DocumentoHoja` vacía las listas del modelo y no puede conservar los recorridos de la vista completa. |
| S-ESC51 | REQ-EDT-09 | pasa | `test_SESC51_deshacer_y_rehacer_usan_la_validacion_recordada_y_dan_lo_mismo` | deshacer y rehacer vuelven a documentos ya validados: no se valida otra vez y los diagnósticos son idénticos a |
| S-ESC51 | REQ-EDT-01 | pasa | `test_SESC51_los_recorridos_valen_solo_con_las_mismas_listas` | sustituir `links`, etapas, transiciones, barras o estilos invalida `M["enlaces"]`; copiar `M` lo conserva. |
| S-ESC52 | REQ-EDT-01 | pasa | `test_SESC52_un_fotograma_del_arrastre_no_rehace_la_vista_y_da_el_mismo_modelo` | pulsar y mover una etapa no construye ninguna `Vista`; soltar construye una; y el `M` de cada fotograma es el |
| S-ESC53 | REQ-EDT-01 | pasa | `test_SESC53_los_arrastres_de_otro_tipo_rehacen_la_vista` | un arrastre que no es de posiciones (aquí, el tramo de un enlace) sigue rehaciendo la `Vista` en cada fotograma |
| S-ESC54 | REQ-EDT-01 | pasa | `test_SESC54_soltar_una_etapa_reconstruye_y_refresca_una_sola_vez` | un arrastre entero hace una `Vista` y un refresco de la ventana al soltar (y uno al pulsar, por la |
| S-ESC55 | REQ-EDT-09 | pasa | `test_SESC55_un_paso_del_parpadeo_solo_cambia_realces_y_marcas` | cada paso del parpadeo aplica a la escena solo objetos de realce o marcas de una acción, nunca etapas, |
| S-ESC56 | REQ-EDT-09 | pasa | `test_SESC56_el_parpadeo_no_retira_las_marcas_provisionales_de_un_gesto` | el lazo, o las cajas rojas, siguen en la escena tras un paso del parpadeo, y un redibujado normal sí las retira. |
| S-ESC57 | REQ-EDT-09 | pasa | `test_SESC57_el_parpadeo_deja_la_escena_como_el_dibujo_directo` | tras cada paso del parpadeo (con y sin filtro de parcial) la escena coincide con el dibujo directo. |
| S-ESC60 | REQ-EDT-01 | pasa | `test_SESC60_la_lupa_usa_una_escena_incremental_y_coincide_con_el_dibujo_directo` | la lupa tiene registro de objetos y su escena es la del dibujo directo del modelo del editor. |
| S-ESC61 | REQ-EDT-01 | pasa | `test_SESC61_un_cambio_pequeno_solo_crea_lo_que_cambia_y_conserva_los_demas_items` | mover una etapa crea muy pocos ítems en la lupa, los de lo lejano conservan su identidad y no se rehace. |
| S-ESC62 | REQ-EDT-01 | pasa | `test_SESC62_un_modelo_igual_no_toca_la_escena_y_la_misma_identidad_no_redibuja` | preparar el dibujo con el mismo modelo no hace nada; con otro modelo de igual contenido, la diferencia |
| S-ESC63 | REQ-EDT-09 | pasa | `test_SESC63_si_construir_falla_la_lupa_conserva_su_escena_y_su_modelo` | una excepción al construir deja la escena de la lupa y su modelo como estaban. |
| S-ESC64 | REQ-EDT-01 | pasa | `test_SESC64_pintar_la_lupa_no_deja_items_ocultos_y_su_imagen_es_la_del_dibujo_directo` | `paintEvent` oculta los vecinos mientras pinta y los restituye; la imagen de la lupa es idéntica a la que daba |
| S-ESC65 | REQ-EDT-09 | pasa | `test_SESC65_la_prueba_de_choque_detecta_un_fallo_en_la_lupa_y_pasa_sin_el` | si la lupa pierde una figura, ESC-3 lo detecta; con 60 operaciones al azar y la lupa abierta a ratos, sin el |
| S-ESC70 | REQ-DAT-02 | pasa | `test_SESC70_tras_abrir_un_proyecto_ningun_gesto_recalcula_la_huella` | mover (que solo cambia la presentación), deshacer y rehacer, sobre un proyecto recién abierto, no calculan |
| S-ESC71 | REQ-EDT-01 | pasa | `test_SESC71_cada_evento_de_un_arrastre_construye_y_dibuja_una_vez` | pulsar, cada fotograma y soltar hacen un `mostrar` y un `construir`; soltar rehace la `Vista` una vez y |
| S-ESC72 | REQ-EDT-01 | pasa | `test_SESC72_deshacer_rehacer_receptividad_y_anadir_acciones_hacen_un_refresco_y_un_dibujo` | deshacer, rehacer, cambiar una receptividad y añadir una acción desde el borde de otra: un `mostrar`, un |
| S-ESC73 | REQ-EDT-01 | pasa | `test_SESC73_equidistanciar_hace_un_refresco_y_dos_vistas_y_deja_todo_al_dia` | Equidistanciar refresca la ventana una vez (con su mensaje) y rehace la `Vista` dos veces (antes 4), y |
| S-ESC74 | REQ-EDT-01 | pasa | `test_SESC74_con_propiedades_abiertas_la_lupa_y_los_paneles_siguen_al_cambio` | con Propiedades flotante abierta sobre una transición, cambiar su receptividad, deshacer y rehacer construyen |
| S-ESC75 | REQ-EDT-01 | pasa | `test_SESC75_varias_actualizaciones_en_la_misma_vuelta_recolocan_una_sola_vez_despues` | la recolocación diferida de Propiedades no se encadena: tres refrescos seguidos dejan una sola pendiente. |
| S-ESC80 | REQ-SIM-01 | pasa | `test_SESC80_las_operaciones_de_simulacion_existen_cambian_la_situacion_y_pasan` | `sim_fijar`, `sim_cambio`, `sim_reiniciar`, `sim_filtro` y `navegar` están en el generador; sobre GEMMA la |
| S-ESC81 | REQ-SIM-01 | pasa | `test_SESC81_el_oraculo_de_las_tablas_detecta_una_celda_con_otro_color` | ESC-6 detecta una tabla que no coincide con la de la rutina completa (aquí, una celda con otro color). |
| S-ESC82 | REQ-SIM-01 | pasa | `test_SESC82_el_oraculo_de_la_traza_detecta_una_fila_de_mas` | ESC-7 detecta una traza que no es la de construirla de cero. |
| S-ESC83 | REQ-SIM-01 | pasa | `test_SESC83_el_oraculo_de_las_entradas_detecta_un_boton_con_otro_texto` | ESC-8 detecta un botón de entrada que no refleja el estado. |
| S-ESC84 | REQ-SIM-01 | pasa | `test_SESC84_el_oraculo_del_atajo_detecta_un_dibujo_que_no_se_actualiza` | ESC-9 (H5) detecta una escena que se queda con un estado viejo porque no se dibuja. |
| S-ESC85 | REQ-SIM-01 | pasa | `test_SESC85_un_tramo_largo_de_simulacion_al_azar_pasa_todos_los_oraculos` | 120 operaciones al azar sobre GEMMA, con tramos largos en simulación, no dan ningún fallo. |
| S-ESC86 | REQ-SIM-01 | pasa | `test_SESC86_el_estado_no_cambia_despues_de_darse_ni_lo_cambia_quien_lo_recibe` | cada `Vista.state()` da objetos nuevos que nada cambia después (ni el motor al avanzar ni los paneles al leerlos): |
| S-ESC87 | REQ-SIM-01 | pasa | `test_SESC87_las_tablas_la_traza_y_la_navegacion_solo_rehacen_lo_que_cambia` | al simular, la rutina completa de las tablas, la traza hecha de cero y la parte de los registros de la navegación que solo depende del documento no se |
| S-ESC88 | REQ-DIB-01 | pasa | `test_SESC88_construir_con_memoria_es_construir_sin_ella_en_todos_los_proyectos` | `modelo_visual.construir` da el mismo modelo con la memoria de medidas (en frío y en caliente) que midiendo siempre de |
| S-ESC89 | REQ-DIB-01 | pasa | `test_SESC89_la_memoria_tiene_tope_y_su_clave_lleva_la_letra` | la memoria de medidas se vacía al llegar a su tope (sigue midiendo bien) y su clave incluye `QFont.key()`: la misma |
| S-ESC90 | REQ-EDT-09 | pasa | `test_SESC90_choque_guia_gemma` | 50 ediciones al azar sobre la guía GEMMA, con comprobación completa tras cada paso. |
| S-ESC90 | REQ-DIB-01 | pasa | `test_SESC90_un_texto_actualizado_en_el_sitio_se_ve_igual_que_creado_de_nuevo` | un texto cuyo contenido o color cambian se actualiza en el ítem que ya está en la escena y da la misma imagen, al |
| S-ESC91 | REQ-EDT-09 | pasa | `test_SESC91_choque_proyecto_generado_de_100_etapas` | 16 ediciones al azar sobre el proyecto de referencia de 100 etapas. |
| S-ESC92 | REQ-EDT-09 | pasa | `test_SESC92_choque_linea_larga` | 16 ediciones al azar sobre Linea larga (111 etapas). |
| S-ESC93 | REQ-EDT-09 | pasa | `test_SESC93_la_secuencia_es_determinista_y_serializable` | la misma semilla da la misma secuencia, hecha solo de datos. |
| S-ESC94 | REQ-EDT-09 | pasa | `test_SESC94_un_fallo_provocado_se_detecta_y_se_minimiza` | si el dibujo pierde una figura, la prueba lo detecta, deja un JSON reproducible con una secuencia mínima |
| S-ESC95 | REQ-EDT-09 | pasa | `test_SESC95_la_minimizacion_solo_acepta_lo_que_se_reproduce_desde_cero` | un fallo que depende del estado de la vista (aquí, «dependencias» apagadas) se minimiza sin perder la |
| S-ESP01 | REQ-SIM-03 | pasa | `test_SESP01_sin_proyecto_ni_preferencias_usa_el_del_simulador` | sin configuración propia ni recordada se proponen servidor y cantidades iniciales de conexión. |
| S-ESP02 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SESP02_recordado_incluye_canales_y_escalas_sin_asignaciones` | un proyecto sin mapa usa la conexión y los tiempos recordados (no las cantidades de canales, |
| S-ESP03 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SESP03_json_del_proyecto_manda_sobre_preferencias` | servidor, cantidades y escala del proyecto tienen prioridad sobre la última configuración. |
| S-ESP04 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_SESP04_primera_guarda_adjunta_mapa_y_viaja_con_el_proyecto` | la primera guarda de proyecto incluye la conexión y la copia transportada conserva sus ajustes. |
| S-ESP05 | REQ-SIM-03 | pasa | `test_SESP05_preferencias_anteriores_validas_no_se_sustituyen_silenciosamente` | una dirección previamente recordada manda sobre el valor inicial y se identifica su procedencia. |
| S-ESP06 | REQ-SIM-03 | pasa | `test_SESP06_filas_iguales_y_registros_alineados_con_cantidades_distintas` | sensores, canales y actuadores usan la misma altura; los registros comienzan en la misma horizontal. |
| S-ESP07 | REQ-SIM-03 | pasa | `test_SESP07_led_activo_saturado_e_inactivo_neutro` | el piloto activo es eléctrico y el apagado conserva su verde atenuado. |
| S-ESP08 | REQ-SIM-03 | pasa | `test_SESP08_cabecera_colorea_todos_los_estados_sin_perder_texto` | conexión en pastilla y error en su propia banda, con el mensaje completo disponible. |
| S-ESP09 | REQ-SIM-03 | pasa | `test_SESP09_no_hay_controles_del_bloque_inferior_ni_prueba_guiada` | la configuración no ofrece Aplicar, cargar/guardar archivos, probar ni guía. |
| S-ESP10 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SESP10_asignar_y_editar_configuracion_aplican_sin_boton` | arrastrar/asignar y terminar la edición de un campo aplican el mapa sin botón adicional. |
| S-ESP11 | REQ-DAT-02, REQ-ROB-01 | pasa | `test_SESP11_mapa_invalido_avisa_sin_sobrescribir_el_archivo` | una configuración guardada inválida se señala y el original no se sobrescribe al abrir. |
| S-ESP12 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SESP12_preferencias_invalidas_vuelven_a_valores_validos` | preferencias corruptas no dejan una propuesta inválida ni alteran las guardadas. |
| S-ESP13 | REQ-DAT-02, REQ-SIM-04 | pasa | `test_SESP13_guardar_no_altera_el_mapa_de_una_conexion_viva` | guardar depura una copia para el proyecto sin cambiar los controles ni el mapa en uso. |
| S-ESP14 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SESP14_capacidad_a_1366_y_panel_usable_a_1000` | los 20+10 canales por lado caben sin scroll a 1366×768 y la vista pequeña conserva acceso. |
| S-ETI01 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SETI01_transicion_nueva_oculta_en_la_misma_operacion_deshacer` | la transición colocada nace sin etiqueta visible y se deshace en una operación. |
| S-ETI02 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SETI02_opcion_desmarcada_y_etiqueta_oculta_al_colocar` | la ficha crea una transición oculta; «Ver > Etiquetas de transiciones» la muestra y se puede deshacer (E8: la casilla de |
| S-ETI03 | REQ-DAT-02, REQ-EDT-02 | pasa | `test_SETI03_guardar_y_abrir_conserva_una_visible_y_otra_oculta` | el nuevo valor inicial no cambia la elección ya guardada en un proyecto. |
| S-ETR01 |  | pasa | `test_SETR01_dos_transiciones_tras_x11_y_x34` | «Transición t25 repetida tras X11 y tras X34.» |
| S-ETR02 |  | pasa | `test_SETR02_tres_transiciones_coma_y_y` | «tras X11, tras X34 y tras X40». |
| S-ETR03 |  | pasa | `test_SETR03_convergencia_en_y` | Una transición con dos etapas anteriores va como un solo elemento y fuerza la coma antes de «y tras». |
| S-ETR04 |  | pasa | `test_SETR04_transicion_fuente` | Una transición sin etapas anteriores se nombra «en una transición fuente». |
| S-ETR05 |  | pasa | `test_SETR05_editar_sin_ruido` | Escribir una etiqueta repetida no da mensaje de error, ni parpadeo, ni marcas con «Mostrar errores» desmarcado. |
| S-ETR06 |  | pasa | `test_SETR06_play_no_arranca_y_el_aviso_trae_el_texto_nuevo` | Play con etiquetas repetidas no simula y el aviso dice «Transición t25 repetida tras X11 y tras X34.» |
| S-ETR07 |  | pasa | `test_SETR07_vaciar_la_etiqueta_quita_el_aviso` | Vaciar la etiqueta de una transición la devuelve a automática y el aviso desaparece. |
| S-EXP | REQ-EXP-01 | pasa | `test_SEXP_comparacion_encadenada_y_tipos` | comparaciones encadenadas rechazadas; sin conversión booleano↔número. |
| S-F1 | REQ-EDT-11, REQ-UX-01 | pasa | `test_SF1_01_barra_activa_y_centrar_en_media_pantalla` | a media pantalla toda la barra sigue en una fila activa y «Centrar» sin prefijo. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_02_escala_se_en_cajetin_y_personalizada_respetada` | un esquema GRAFCET muestra «S/E» por defecto, salvo texto explícito en el campo Escala. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_03_recuadro_seleccion_texto_centrado_en_tinta` | la caja de selección del texto rodea las letras centrada verticalmente sin subirse. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_04_borrar_grafcet_sin_reconstruir_editor_ni_parpadeo` | eliminar un GRAFCET con Supr mantiene editor, vista y zoom sin reconstruir la página. |
| S-F1 | REQ-EDT-11, REQ-UX-01 | pasa | `test_SF1_05_consolas_giros_cuatro_y_posicion_explicita` | texto en Consolas, giros 0/90/180/270° y origen (0, 0) visible. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_06_hoja_nueva_hereda_formato_sin_dialogo` | crear hoja no abre diálogo y hereda formato, orientación y plantilla de la activa. |
| S-F1 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SF1_07_borrar_hoja_muestra_barra_deshacer_y_recupera` | borrar una hoja muestra «Deshacer» no modal y recupera la hoja al pulsarlo. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_08_exportar_pdf_todas_hojas_hoja_suelta_y_plural` | PDF multipágina con todas las hojas (tamaños propios), hoja suelta y singular correcto. |
| S-F1 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SF1_09_portapapeles_ctrl_menu_derecho_importados_y_deshacer` | copiar, cortar, pegar y eliminar textos (también importados) y deshacer. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_10_doble_clic_enfoca_contenido_seleccionado` | doble clic sobre un texto lleva el foco a Contenido con todo su texto seleccionado. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_11_flechas_1mm_10mm_y_escape_deselecciona` | flechas mueven 1 mm (10 mm con Mayús) y Esc deselecciona textos, GRAFCET y modo texto. |
| S-F1 | REQ-EDT-11 | pasa | `test_SF1_12_enlazado_cajetin_conserva_enlace_al_mover_xy` | mover X/Y de un texto enlazado al cajetín mantiene la actualización del campo. |
| S-F119 | REQ-EDT-09 | pasa | `test_SF119_10_la_suelta_del_doble_clic_no_cierra_la_lista_y_un_clic_normal_elige` | la suelta sin pulsación previa que llega a la lista recién abierta se ignora; luego un clic normal elige y cierra. |
| S-F119 | REQ-CON-01 | pasa | `test_SF119_01_entrada_borrada_marca_la_union_y_sigue_conectado` | borrar en el simulador una entrada unida no tira la conexión: la unión queda «señal no encontrada». |
| S-F119 | REQ-CON-01 | pasa | `test_SF119_02_salida_borrada_marca_la_union_y_sigue_conectado` | lo mismo al escribir una salida cuyo id ya no existe (404). |
| S-F119 | REQ-CON-01 | pasa | `test_SF119_03_id_ausente_de_la_respuesta_de_lectura` | un id unido que falta en la respuesta (sin error) se trata igual. |
| S-F2A |  | pasa | `test_SF2A_01_barra_una_fila_sin_mas_y_botones_edicion` | La barra superior no tiene menú «Más», conserva 1 fila sin cortes en 960..1920 px y ofrece CTA + iconos. |
| S-F2A |  | pasa | `test_SF2A_02_pastilla_zoom_flotante_y_boton_cajetin` | Los controles de zoom flotan sobre el lienzo y «Cajetín» acerca la vista al cajetín. |
| S-F2A |  | pasa | `test_SF2A_03_paneles_plegables_y_autoplegado_1050` | Hojas e Inspector se pliegan manualmente en pestañas de 32 px, persisten al cambiar de hoja y < 1050 px se pliegan. |
| S-F2A |  | pasa | `test_SF2A_04_tarjetas_numero_insignia_renombrado_duplicado_y_borrado` | Las tarjetas muestran número e insignia de formato, permiten renombrar con doble clic, duplicar y eliminar. |
| S-F2B |  | pasa | `test_SF2B_01_subpestana_cajetin_enlazada_al_proyecto` | La subpestaña Cajetín enlaza sus datos al proyecto mientras escala y formato quedan por hoja. |
| S-F2B |  | pasa | `test_SF2B_02_traer_grafcet_directo_sin_salir_de_planos` | Traer GRAFCET ▾ inserta el diagrama o un parcial sin abandonar la pestaña Planos. |
| S-F2B |  | pasa | `test_SF2B_03_encaje_automatico_y_pantalla_vacia_inteligente` | La pantalla vacía propone A4 autoencajado o A3 horizontal y los preajustes de escala funcionan. |
| S-F2B |  | pasa | `test_SF2B_04_escala_normalizada_y_margen_informativo` | La escala del cajetín ofrece S/E y normalizadas ISO y el margen es una ficha informativa. |
| S-F2B |  | pasa | `test_SF2B_05_matriz_3x3_anclaje_texto` | La matriz 3×3 sustituye a los desplegables de anclaje e indica la línea base heredada. |
| S-F2B |  | pasa | `test_SF2B_06_recintos_unidad_dependencias_independientes_y_menu_contextual` | Los recintos vienen como unidad y sus dependencias en Planos son independientes de la pestaña GRAFCET. |
| S-F2B |  | pasa | `test_SF2B_07_compatibilidad_archivo_1x` | Guardar ajustes de dependencias en .grafnet conserva las claves en 2.0 y no rompe 1.x. |
| S-FA01 | REQ-EVT-03, REQ-JER-03 | pasa | `test_SFA01_recinto_activacion_encapsulada` | al activarse la encapsulante 72, su etapa de activación 60 pasa a 61 con ↑X72. |
| S-FA02 | REQ-EVT-03 | pasa | `test_SFA02_fin_de_ciclo_c_y_flanco_descendente` | con c, 101b→100 se franquea justo tras 4→0; si c llega más tarde, ya no. |
| S-FA03 | REQ-EVT-03, REQ-SEM-01 | pasa | `test_SFA03_sin_flanco_al_arrancar` | las etapas iniciales no producen ↑X al arrancar. |
| S-FA04 | REQ-EVT-03 | pasa | `test_SFA04_solo_la_evolucion_inmediata` | el flanco no vale en evoluciones posteriores ni en contextos posteriores. |
| S-FA05 | REQ-EVT-03, REQ-SEM-07 | pasa | `test_SFA05_bucle_de_flancos_llega_al_limite` | A→B con ↑XA y B→A con ↑XB acaba en D-LIM-EVOL. |
| S-FA06 | REQ-EVT-03 | pasa | `test_SFA06_validador` | se admiten ↑X, ↓X y ↑(X1·X2); siguen bloqueados internas, temporales y mezclas. |
| S-FA07 | REQ-EVT-03, REQ-JER-06 | pasa | `test_SFA07_activacion_por_forzado` | la activación que provoca un forzado produce el flanco en la evolución siguiente. |
| S-FA08 | REQ-ACT-02, REQ-EVT-03 | pasa | `test_SFA08_accion_por_evento_con_flanco_de_actividad_bloqueada` | una acción por evento con ↑X queda bloqueada (U-03), no se ignora en silencio. |
| S-FA09 | REQ-EVT-03, REQ-MOD-04 | pasa | `test_SFA09_transicion_fuente_con_flanco_de_actividad_bloqueada` | una transición fuente con ↑X queda bloqueada (U-03). |
| S-FAV01 |  | pasa | `test_SFAV01_predeterminados_iconos_y_ayuda` |  |
| S-FAV02 |  | pasa | `test_SFAV02_se_ocultan_al_simular_y_vuelven_al_editar` |  |
| S-FAV03 |  | pasa | `test_SFAV03_un_clic_no_crea_elementos` |  |
| S-FAV04 |  | pasa | `test_SFAV04_arrastre_conserva_mime_figura_y_suelta` |  |
| S-FAV05 |  | pasa | `test_SFAV05_gesto_de_arrastre_desde_boton_y_menu` |  |
| S-FAV06 | REQ-EDT-09 | pasa | `test_SFAV06_catalogo_fijo_y_arrastre_de_las_quince_fichas` | las quince fichas fijas arrastran, incluso desde el menú de desborde. |
| S-FAV07 | REQ-EDT-09 | pasa | `test_SFAV07_reordenacion_marca_insercion_y_persistencia` | J4 ignora soltar dentro de la barra; el arrastre al dibujo conserva SFAV04/05. |
| S-FAV08 | REQ-EDT-09 | pasa | `test_SFAV08_ignora_claves_desconocidas_y_nuevas_no_elegidas` | J4 borra listas antiguas, vacías o con claves desconocidas. |
| S-FAV09 |  | pasa | `test_SFAV09_desborde_y_zoom_antes_de_ocultar_favoritos` |  |
| S-FAV10 |  | pasa | `test_SFAV10_modo_centrado_en_pestanas_sin_aspecto_de_boton` |  |
| S-FAV11 |  | pasa | `test_SFAV11_nombre_solo_en_la_ventana_y_sin_etiqueta_en_cabecera` |  |
| S-FAV12 |  | pasa | `test_SFAV12_modo_va_tras_pestanas_si_el_centro_no_cabe` |  |
| S-FAV13 |  | pasa | `test_SFAV13_nuevo_orden_predeterminado_sin_sustituir_el_guardado` |  |
| S-FAV14 |  | pasa | `test_SFAV14_rectangulos_de_acciones_y_forzado_alineados` |  |
| S-FAV14 |  | pasa | `test_SFAV14_sin_logo_y_menu_sin_plegar` | sin logo junto al menú, con menús visibles sin «» desde 1024 px. |
| S-FAV15 |  | pasa | `test_SFAV15_parcial_apaisado_y_g_legible` |  |
| S-FAV16 |  | pasa | `test_SFAV16_caja_comun_y_render_nativo_a_tres_dpr` |  |
| S-FAV17 |  | pasa | `test_SFAV17_encapsulante_conserva_cuadrado_y_diagonales_interiores` |  |
| S-FAV18 |  | pasa | `test_SFAV18_ejemplos_sin_barra_y_retorno_a_proyecto_editable` |  |
| S-FBR01 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SFBR01_forzado_suelto_bloquea_play_y_parpadea_su_caja` | la orden suelta sin configurar impide Play, se nombra y parpadea. |
| S-FBR02 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SFBR02_forzado_unido_incompleto_y_completo` | faltan destino, forma o etapas; completar elimina el bloqueo y permite Play. |
| S-FBR03 | REQ-ACT-01, REQ-EDT-09 | pasa | `test_SFBR03_accion_normal_suelta_bloquea_y_al_completar_se_puede_simular` | la acción normal suelta bloquea Play; unirla y completarla retira el error. |
| S-FBR04 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SFBR04_accion_normal_unida_incompleta_bloquea_y_parpadea` | la acción normal unida sin variable también bloquea Play con nombre y parpadeo. |
| S-FBR05 | REQ-DAT-01, REQ-EDT-09 | pasa | `test_SFBR05_guardar_y_abrir_conserva_bloqueos_de_borradores` | el proyecto conserva las órdenes y acciones sueltas y sus bloqueos al abrir. |
| S-FBR06 | REQ-EDT-01, REQ-EDT-09 | pasa | `test_SFBR06_abrir_fixture_limpia_y_avisa_una_vez` | abrir el proyecto real retira el enlace huérfano y avisa una vez. |
| S-FIO01 | REQ-SIM-02 | pasa | `test_SFIO01_digitales_fragmentacion` | E/S externas por transporte separado del motor. |
| S-FIO02 | REQ-ROB-01 | pasa | `test_SFIO02_errores_y_reconexion` | rechaza respuestas defectuosas sin reutilizar el flujo. |
| S-FIO03 | REQ-ROB-01 | pasa | `test_SFIO03_limites_y_confirmacion` | direcciones, booleanos y confirmación de escritura. |
| S-FIO04 | REQ-DAT-02 | pasa | `test_SFIO04_persistencia_separada` | configuración externa no cambia el documento ni se borra al guardar. |
| S-FIO05 | REQ-ROB-01 | pasa | `test_SFIO05_mapa_invalido` | no admite asociaciones incompatibles o repetidas. |
| S-FIO06 | REQ-SIM-02 | pasa | `test_SFIO06_lote_y_salidas` | lote único y salidas efectivas continuas y memorizadas. |
| S-FIO07 | REQ-ROB-01 | pasa | `test_SFIO07_muestra_atomica` | una muestra incompleta o inválida no entra en el motor. |
| S-FIO08 | REQ-SIM-03 | pasa | `test_SFIO08_panel_y_mapa` | E/S externas configurables con tipo y valor visibles. |
| S-FIO09 | REQ-SIM-02 | pasa | `test_SFIO09_ciclo_pausa_diagnostico` | ciclo completo, pausa conserva y diagnóstico solicita cero. |
| S-FIO10 | REQ-ROB-01 | pasa | `test_SFIO10_perdida_y_reconexion_manual` | una pérdida de red que no vuelve en el plazo de reconexión detiene; reconectar no reanuda el motor. |
| S-FIO11 | REQ-SIM-02 | pasa | `test_SFIO11_registros_red` | registros Modbus big endian y escrituras confirmadas. |
| S-FIO12 | REQ-EXP-01 | pasa | `test_SFIO12_escalado_y_limites` | INT16/UINT16 y escala exacta, sin redondeos implícitos. |
| S-FIO13 | REQ-EXP-01 | pasa | `test_SFIO13_rechaza_perdida_precision` | una entrada no representable no entra en el motor. |
| S-FIO14 | REQ-ROB-01 | pasa | `test_SFIO14_mbap_y_timeout` | cabecera incoherente y servidor silencioso no bloquean el cliente. |
| S-FIO15 | REQ-TMP-02 | pasa | `test_SFIO15_temporizacion_sin_cambios_sensor` | el reloj existente dispara salidas aunque la muestra no cambie. |
| S-FIO16 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO16_ventana_ciclo_y_reinicio` | controles Qt; Pausa deja todo a 0 (sin sesión en marcha y con la salida a cero en la |
| S-FIO17 | REQ-SIM-03 | pasa | `test_SFIO17_etiquetas_y_direcciones_independientes` | etiquetas explicadas conservan claves de conexión y separan áreas. |
| S-FIO18 | REQ-SIM-02 | pasa | `test_SFIO18_proyecto_listo_y_avisos` | proyecto manual preparado y mensajes accionables sin red. |
| S-FIO19 | REQ-SIM-03 | pasa | `test_SFIO19_arrastrar_mover_y_reemplazar` | eventos de arrastre, movimiento, sustitución, tipos y bloqueo. |
| S-FIO20 | REQ-SIM-03 | pasa | `test_SFIO20_pantalla_simple_y_check_confirmado` | ajustes fuera de pantalla principal y check de conexión real. |
| S-FIO21 | REQ-SIM-04 | pasa | `test_SFIO21_reinicio_descarta_lectura_pendiente_sin_cerrar_tcp` | reinicio de ejecución independiente del transporte externo. |
| S-FIO22 | REQ-SIM-03 | pasa | `test_SFIO22_observar_solo_entradas_desde_editor` | conexión de observación sin programa compilado: las entradas solo se leen; Conectar (en Pausa) |
| S-FIO23 | REQ-DAT-02 | pasa | `test_SFIO23_limites_de_canales_configurados` | rangos explícitos, asignaciones fuera y compatibilidad sin rangos. |
| S-FIO24 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SFIO24_canales_offset_mover_desasignar_y_persistir` | canales explícitos y movimiento desde el slot. |
| S-FIO25 | REQ-SIM-03 | pasa | `test_SFIO25_arrastre_desde_tarjeta_asignada` | el gesto comienza sobre la tarjeta, no solo sobre la lista. |
| S-FIO26 | REQ-DAT-02 | pasa | `test_SFIO26_escala_simulador_100_por_defecto_y_personalizable` | entradas/salidas numéricas usan 100 por defecto y respetan las escalas guardadas. |
| S-FIO27 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO27_la_conexion_sobrevive_a_play_pausa_edicion_reinicio_y_abrir` | una vez conectado, ni Play, Pausa, editar, Reiniciar ni abrir otro ejemplo cierran |
| S-FIO28 | REQ-SIM-03 | pasa | `test_SFIO28_borrar_variable_asignada_depura_mapa_sin_impedir_play` | borrar una salida asignada solicita su cero, conserva TCP y permite Play con el mapa depurado. |
| S-FIO29 | REQ-SEM-07, REQ-SIM-02 | pasa | `test_SFIO29_inestable_con_modbus_avisa_pausa_y_pone_salidas_a_cero` | un GRAFCET inestable con la planta conectada se detiene (Pausa/edición), avisa una sola |
| S-FIO30 | REQ-SIM-02, REQ-SIM-04 | pasa | `test_SFIO30_pausar_vincular_y_observar_sin_cerrar_tcp` | Pausa conserva TCP, sigue leyendo las entradas y pone a cero todas las salidas asignadas; |
| S-FIO30 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO30_play_inmediato_tras_reiniciar_en_pausa_no_vuelve_a_pausa` | Pausa, Reiniciar en Pausa (que solo vuelve a pedir el cero) y Play inmediato, antes de que |
| S-FIO31 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO31_abrir_otro_proyecto_pone_a_cero_aunque_la_escritura_siguiera_en_vuelo` | Play y Pausa con una escritura de salidas en vuelo descartan su respuesta |
| S-FIO32 | REQ-SIM-03 | pasa | `test_SFIO32_cerrar_la_ventana_cierra_el_tcp` | cerrar la ventana con la conexión viva cierra el TCP (no queda el socket abierto contra la planta). |
| S-FIO33 | REQ-SIM-03 | pasa | `test_SFIO33_marco_con_canales_y_nombres_fuera` | la vista autómata tiene la cabecera «(IP:puerto) Esclavo ID:n», Entrada e Entrada numérica a la izquierda, |
| S-FIO34 | REQ-SIM-03 | pasa | `test_SFIO34_color_de_tipo_y_viveza_del_indicador` | la barrita de cada canal es tenue si no está asignado, del color del tipo (Bool verde, Decimal azul, |
| S-FIO35 | REQ-SIM-03 | pasa | `test_SFIO35_arrastre_resalta_solo_lateral_y_la_x_aparece_al_pasar_el_raton` | al arrastrar una variable sobre un canal se resalta el lateral exterior al PLC (nombre incluido); soltar asigna; |
| S-FIO36 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO36_errores_de_red_habituales_con_frase_legible` | los fallos de socket habituales (WinError 10053, 10054, 10061, reinicio, tubería rota, |
| S-FIO37 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SFIO37_variables_nuevas_del_editor_aparecen_en_es_y_se_pueden_asignar` | cada vez que se muestra E/S externas, sus listas y canales reflejan las variables actuales |
| S-FIO38 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SFIO38_cambiar_tipo_o_papel_de_una_asignada_la_quita_con_aviso_sin_romper_el_panel` | si una variable asignada cambia de tipo o de papel y ya no casa con su área, se quita del |
| S-FIO39 | REQ-SIM-03 | pasa | `test_SFIO39_con_el_panel_a_la_vista_las_variables_nuevas_llegan_sin_salir_y_se_conserva_lo_escrito` | con la vista de E/S abierta (la tabla de variables sigue accesible) una variable nueva aparece al |
| S-FIO40 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO40_conexion_activa_actualiza_variables_y_mapa_sin_reconectar` | altas y asignaciones se publican entre ciclos conservando TCP y canales existentes. |
| S-FIO41 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SFIO41_canales_fijados_a_mano_se_conservan_y_se_avisa_si_un_area_se_queda_sin_canales` | con las cantidades de canal escritas a mano no se inventan canales; si una variable |
| S-FIO42 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SFIO42_camino_de_simulacion_el_panel_sigue_a_las_variables_del_modelo_en_ejecucion` | en Play, E/S externas enseña las variables del modelo que se ejecuta; al volver a Pausa y |
| S-FIO43 | REQ-SIM-03 | pasa | `test_SFIO43_la_primera_vez_el_servidor_propuesto_es_el_del_simulador` | sin nada recordado ni mapa guardado, el panel propone 192.168.1.133, puerto 502 y esclavo 1; no se |
| S-FIO44 | REQ-SIM-03 | pasa | `test_SFIO44_recuerda_el_ultimo_servidor_que_conecto_y_lo_propone_en_proyectos_nuevos_y_al_reiniciar` | tras conectar con éxito, host, puerto y esclavo se recuerdan en los ajustes de la aplicación y se |
| S-FIO45 | REQ-SIM-03 | pasa | `test_SFIO45_la_prueba_de_conexion_con_exito_tambien_recuerda_y_un_fallo_no` | «Probar conexión» con éxito recuerda el servidor; una conexión que falla no lo cambia. |
| S-FIO46 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SFIO46_el_mapa_guardado_del_proyecto_manda_sobre_el_servidor_recordado` | un proyecto con su configuración Modbus guardada abre con la suya, aunque haya un servidor |
| S-FIO47 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO47_pausa_pone_a_cero_coils_y_holding_y_play_arranca_de_la_situacion_inicial` | Pausa deja todo a 0 hasta un nuevo Play: todas las coils y holding asignadas se |
| S-FIO48 | REQ-SIM-03 | pasa | `test_SFIO48_pausa_sin_conexion_deja_el_grafcet_sin_estado_y_cada_play_empieza_de_cero` | sin E/S externas, Pausa también deja el GRAFCET sin etapas activas, sin temporizadores y con |
| S-FIO49 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO49_conectar_o_probar_con_play_activo_pasa_a_pausa_y_un_diagnostico_acaba_con_todo_a_cero` | «Probar conexión» y «Conectar» con Play activo pasan a Pausa (sin etapas activas); |
| S-FIO50 | REQ-ROB-01, REQ-SIM-02 | pasa | `test_SFIO50_con_la_red_caida_en_play_acaba_en_pausa_sin_estado_y_no_se_garantiza_el_cero` | si la red cae en Play y no vuelve en el plazo de reconexión (E2), el programa acaba en Pausa |
| S-FIO51 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO51_conectar_sin_sesion_pone_a_cero_las_asignadas_una_vez_antes_de_leer_y_probar_no_escribe` | Conectar sin sesión (Pausa) escribe exactamente un cero a cada coil y holding |
| S-FIO52 | REQ-ROB-01, REQ-SIM-02 | pasa | `test_SFIO52_desconectar_escribe_el_cero_antes_de_cerrar_el_tcp_y_si_la_red_falla_cierra_igual_con_aviso` | Desconectar con la conexión establecida escribe el cero de todas las salidas asignadas (coils |
| S-FIO53 | REQ-ROB-01, REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO53_desconectar_en_play_pone_a_cero_coils_y_holding_antes_de_cerrar_el_tcp` | «Desconectar» en Play escribe el cero de todas las coils y holding asignadas ANTES |
| S-FIO54 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO54_desconectar_con_la_red_caida_cierra_igual_y_avisa_de_salidas_no_garantizadas` | si la planta ha dejado de responder, «Desconectar» no puede escribir el cero: la conexión se |
| S-FIO55 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO55_cerrar_la_ventana_con_la_conexion_viva_escribe_el_cero_antes_de_cerrar_el_tcp` | cerrar la ventana en Play escribe el cero de las coils y holding asignadas antes de cerrar el |
| S-FIO56 | REQ-DAT-02, REQ-ROB-01 | pasa | `test_SFIO56_cargar_descarta_solo_las_asignaciones_que_ya_no_casan_y_rechaza_lo_corrupto` | un mapa guardado con una variable que ya no existe (o de tipo o papel que ya no casan con el |
| S-FIO57 | REQ-DAT-02 | pasa | `test_SFIO57_cargar_ignora_modo_y_escucha_del_modo_servidor_retirado` | un mapa guardado con `modo` y `escucha` (modo servidor ya retirado) se carga como cliente. |
| S-FIO57 | REQ-DAT-02, REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO57_un_mapa_guardado_con_variables_que_ya_no_existen_se_carga_sin_ellas_y_con_aviso` | al abrir un proyecto cuyo mapa guardado tiene asignaciones de una variable |
| S-FIO58 | REQ-SIM-04 | pasa | `test_SFIO58_vincular_ya_no_tiene_el_parametro_observar_despues` | limpieza: Reiniciar en Pausa ya no tiene una variante «observar después» (Pausa = sin sesión y todo a 0 lo |
| S-FIO59 | REQ-SIM-02, REQ-SIM-04 | pasa | `test_SFIO59_vincular_no_escribe_nada_hasta_leer_y_aplicar_las_entradas` | Play (vincular) y Reiniciar en Play leen las entradas de la planta ANTES de |
| S-FIO60 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO60_play_lee_las_entradas_antes_de_escribir_y_la_primera_escritura_ya_las_lleva` | con la planta ya con el sensor a 1, Play no escribe antes de leer: la primera |
| S-FIO61 | REQ-ROB-01, REQ-SIM-02 | pasa | `test_SFIO61_pausar_tras_detenerse_el_motor_no_repite_el_cero` | cuando el motor se detiene por un diagnóstico, `tick` ya pide el cero a la planta; |
| S-FIO62 | REQ-ROB-01, REQ-SEM-07 | pasa | `test_SFIO62_un_modelo_inestable_en_play_deja_un_solo_cero_en_la_planta` | cuando el motor se detiene por inestabilidad (D-LIM-EVOL) con la planta |
| S-FIO63 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO63_abrir_otro_proyecto_con_la_conexion_viva_pone_a_cero_tambien_las_salidas_del_mapa_nuevo` | al abrir otro proyecto con la conexión viva se pone a cero lo del mapa anterior y |
| S-FIO64 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SFIO64_observar_pone_a_cero_las_salidas_del_mapa_nuevo_una_vez_por_canal` | cambiar de modelo con la conexión viva (`observar`) pide también el cero de las |
| S-FIO65 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO65_desconectar_con_la_red_caida_dice_que_se_ha_desconectado_sin_invitar_a_reconectar` | si la red falla al desconectar, el aviso dice que se ha desconectado y que las |
| S-FIO66 | REQ-SIM-03 | pasa | `test_SFIO66_abrir_un_modelo_deja_pausa_sin_estado_tambien_en_el_panel_de_es_y_play_lo_arranca` | abrir un ejemplo o un proyecto deja el programa en Pausa y sin estado, como tras |
| S-FIO67 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SFIO67_una_asignada_que_pasa_a_interna_se_quita_con_el_aviso_de_quitar_obsoletas` | si una variable asignada pasa a «interna», el panel avisa de que «ya no es de |
| S-FIO68 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO68_desconectar_mientras_se_conecta_y_la_conexion_falla_no_habla_de_poner_a_cero_la_planta` | si se pulsa Desconectar mientras se conecta (o se prueba) y la conexión se rechaza o |
| S-FIO68 | REQ-SIM-03 | pasa | `test_SFIO68_dialogo_de_configuracion_de_anchura_fija_y_que_solo_crece_hacia_abajo` | el diálogo de Configuración Modbus mide siempre lo mismo de ancho (plegado o desplegado), queda centrado y, al |
| S-FIO69 | REQ-ROB-01, REQ-SIM-02, REQ-SIM-04 | pasa | `test_SFIO69_play_con_el_cero_de_pausa_ya_enviado_no_lo_repite_y_en_el_cable_va_cero_lectura_escritura` | Pausa pide el cero; si llega Play (`vincular`) con ese cero enviado y sin |
| S-FIO70 | REQ-ROB-01 | pasa | `test_SFIO70_texto_numero_con_coma_espanola` | los números de los mensajes llevan coma decimal y sin ceros de más. |
| S-FIO71 | REQ-EXP-01, REQ-ROB-01 | pasa | `test_SFIO71_entrada_entera_con_decimales_se_redondea_y_se_anota` | una Entera que recibe 1,3 (130 con escala 100) usa 1, sin error, y el redondeo queda |
| S-FIO71b | REQ-ROB-01 | pasa | `test_SFIO71b_entera_sin_decimales_no_anota_y_la_conexion_sigue_en_estado_conectado` | una Entera con escala 1 no anota redondeos; con escala 100 y decimales no hay error. |
| S-FIO72 | REQ-EXP-01 | pasa | `test_SFIO72_entrada_decimal_con_mas_decimales_de_los_declarados` | un Decimal de 2 decimales que recibe 1,234 lo dice con el nombre de la variable. |
| S-FIO73 | REQ-EXP-01 | pasa | `test_SFIO73_salida_no_representable_nombra_la_variable` | una salida con más decimales que el registro, o fuera de su rango, lo dice con el nombre. |
| S-FIO74 | REQ-ROB-01 | pasa | `test_SFIO74_muestra_incompleta_y_mensajes_de_red_sin_codigos` | la muestra incompleta y los fallos de red se explican sin códigos ni jerga. |
| S-FIO75 | REQ-ROB-01 | pasa | `test_SFIO75_el_error_de_conversion_llega_al_estado_del_coordinador` | lo que sube hasta el estado es el texto del alumno, no uno genérico ni con «Detalle». |
| S-FIO76 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SFIO76_decimal_se_coloca_solo_igual_que_entera` | Entera y Decimal, entrada o salida, van al primer registro libre; una booleana que pasa a |
| S-FIO77 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO77_aviso_ambar_de_entera_con_escala_distinta_de_uno` | una Entera en un registro con escala 100 lleva un aviso junto a su fila y en la nota; una |
| S-FIO78 | REQ-SIM-03 | pasa | `test_SFIO78_la_linea_de_sondeo_y_ciclo_no_se_ve` | la medida de sondeo y ciclo se conserva (texto y tooltip) pero la línea queda oculta. |
| S-FIO78b | REQ-SIM-03 | pasa | `test_SFIO78b_el_aviso_de_escala_solo_es_para_lo_que_el_programa_recibe` | una Entera de salida enviada con escala 100 (5 → 500) no pierde nada y no avisa; una Entera de entrada con |
| S-FIO79 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SFIO79_el_redondeo_recibido_marca_la_variable_en_ambar_con_lo_recibido_y_lo_usado` | tras un redondeo la fila de la Entera lleva el aviso con lo recibido y lo usado; sin |
| S-FIO80 | REQ-SIM-03 | pasa | `test_SFIO80_clic_en_la_variable_y_en_el_canal_la_asigna_como_al_soltarla` | un clic en una variable la deja elegida (resaltada) y un clic en un canal compatible la asigna; en el orden |
| S-FIO81 | REQ-SIM-03 | pasa | `test_SFIO81_las_mismas_reglas_de_compatibilidad_que_el_arrastre` | una entrada no se asigna a una bobina ni una salida a un canal discreto de entrada; con un canal |
| S-FIO82 | REQ-SIM-03 | pasa | `test_SFIO82_esc_o_un_clic_en_vacio_cancelan_y_un_segundo_clic_en_el_canal_lo_suelta` | Esc o un clic fuera de las variables y los canales cancelan la elección sin asignar nada; con el |
| S-FIO83 | REQ-SIM-03 | pasa | `test_SFIO83_la_eleccion_sobrevive_a_rehacer_las_listas` | al rehacerse las listas y los canales (cargar, actualizar) la variable elegida sigue marcada, y el canal |
| S-FIO84 | REQ-SIM-03 | pasa | `test_SFIO84_esc_solo_cancela_si_la_ventana_es_la_activa_y_no_hay_menu_ni_dialogo` | con un menú o un diálogo modal encima, o con otra ventana activa, Esc no cancela la elección (es de ellos). |
| S-FIO85 |  | pasa | `test_SFIO85_subtitulos_y_anchos_ip_puerto_5_cifras` | las columnas conservan «Sensores»/«Actuadores» sin repetir un subtítulo, y el puerto admite 5 cifras. |
| S-FLT01 | REQ-SIM-03 | pasa | `test_SFLT01_un_evento_de_raton_en_un_qwindow_con_eleccion_pendiente_no_falla` | el filtro de la elección solo trata widgets; un clic recibido por un QWindow no lanza ninguna excepción. |
| S-FLT02 | REQ-SIM-03 | pasa | `test_SFLT02_arrastre_en_la_vista_con_eleccion_pendiente_no_falla` | arrastrar una variable con una elección pendiente no provoca errores en el filtro. |
| S-FLT03 | REQ-SIM-03 | pasa | `test_SFLT03_el_filtro_solo_esta_con_eleccion_pendiente_y_la_vista_visible` | el filtro de la aplicación se quita al cancelar y al ocultarse la vista, y vuelve al mostrarse con la elección. |
| S-FLT04 | REQ-EDT-09 | pasa | `test_SFLT04_el_aviso_de_error_no_reentra_y_resume_el_texto` | un error durante el aviso no abre otro diálogo; el texto es la última línea, acortada. |
| S-FLT05 | REQ-EDT-11 | pasa | `test_SFLT05_punto_hoja_sin_documento_no_falla` | la vista de la hoja sin documento (cambio de hoja, hoja no válida) responde a ratón y a punto_hoja sin error. |
| S-FOC01 |  | pasa | `test_SFOC01_foco_en_los_bloques_de_una_transicion` | Con la barra abajo y una transición elegida, poner el foco en sus bloques no lanza IndexError (la transición no tiene |
| S-G101 | REQ-EDT-02 | pasa | `test_SG101_favoritos_24_caja_comun_trazo_y_tres_dpr` | iconos propios de 24, sin subir la fila, y render nativo en las tres escalas. |
| S-G102 | REQ-SIM-03 | pasa | `test_SG102_luz_completa_en_estados_y_dpr` | círculo o rombo completo dentro de la pastilla (icono de menú), también abierta y a distintos DPR. |
| S-G103 | REQ-EDT-09 | pasa | `test_SG103_dependencias_dentro_de_caja` | el dibujo no toca los límites de su icono en reposo ni marcado. |
| S-G104 | REQ-SIM-03 | pasa | `test_SG104_cabecera_es_una_fila_y_margenes_iguales` | estado solo en la pastilla; cabecera base de una fila, fila de estado de C4 y margen M4 simétrico. |
| S-G105 | REQ-DAT-01 | pasa | `test_SG105_carpeta_planos_sin_tocar_laminas` | nueva carpeta Planos y carpeta Láminas anterior intacta. |
| S-G106 | REQ-EDT-11 | pasa | `test_SG106_traer_no_cabe_aviso_y_hoja_intacta` | aviso con instrucciones, sin reducir el dibujo ni cambiar la hoja. |
| S-G107 | REQ-EDT-11 | pasa | `test_SG107_barra_una_fila_y_navegacion_por_miniaturas` | contenido/salida/vista, sin distintivo ni navegación inferior duplicados. |
| S-G108 | REQ-EDT-11 | pasa | `test_SG108_plantillas_filtradas_y_guardada_contradictoria` | manda la plantilla guardada y los cambios de formato/orientación eligen su predeterminada. |
| S-G109 | REQ-EDT-11 | pasa | `test_SG109_menu_plantilla_cuatro_ordenes_operativas` | importar, estándar, editar y quitar desde el panel derecho. |
| S-G110 | REQ-EDT-09 | pasa | `test_SG110_cuarto_pantalla_sin_colision_ni_desborde_fuera` | sin modo solapado; el estuche (pestañas + E/S) queda separado de las herramientas y toda extensión cabe dentro de su barra. |
| S-G111 | REQ-EDT-09 | pasa | `test_SG111_leyenda_recinto_y_temporizadores_actuales` | marco entero y tiempos reales de la simulación, con espacio en torno al elemento. |
| S-G112 | REQ-DAT-02, REQ-EDT-02 | pasa | `test_SG112_macro_comentario_guardado_deshacer_y_menu_conservado` | comentario de M persistente y con deshacer, sin Renombrar en la ficha. |
| S-G113 | REQ-EDT-11 | pasa | `test_SG113_biblioteca_filtrada_y_plantilla_personalizada_conservada` | las plantillas propias se filtran sin alterar las que ya contiene el proyecto. |
| S-G114 | REQ-EDT-11 | pasa | `test_SG114_enviar_a_hoja_nueva_no_crea_hoja_si_no_cabe` | la segunda ruta de entrada también rechaza antes de crear la hoja. |
| S-G115 | REQ-EDT-11 | pasa | `test_SG115_personalizado_orientacion_fija_hasta_elegir_iso` | una plantilla no ISO conserva su orientación hasta elegir formato ISO. |
| S-GFN01 | REQ-DAT-01, REQ-DAT-02 | pasa | `test_SGFN01_ida_vuelta_preserva_json_notas_imagenes_y_es` | el contenedor conserva byte a byte todos los documentos y recursos del proyecto. |
| S-GFN02 | REQ-DAT-01 | pasa | `test_SGFN02_fallo_atomico_conserva_archivo_anterior_y_limpia_temporal` | un fallo al sustituir no modifica el archivo anterior ni deja temporales. |
| S-GFN03 | REQ-DAT-01, REQ-DAT-02 | pasa | `test_SGFN03_sello_rechaza_modificado_sin_sello_otra_clave_y_manual` | contenido alterado, sin sello, de otra edición o hecho a mano no se acepta como válido. |
| S-GFN04 | REQ-DAT-02 | pasa | `test_SGFN04_rutas_peligrosas_y_version_no_compatible_se_rechazan` | ni una importación autorizada admite rutas que escapen o una versión desconocida. |
| S-GFN07 | REQ-DAT-02 | pasa | `test_SGFN07_construccion_exige_clave_y_no_deja_modulo_en_repositorio` | sin clave se rechaza repartir; la clave se genera y elimina fuera del árbol de trabajo, incluso al fallar. |
| S-GFN08 | REQ-EDT-01, REQ-EDT-05 | pasa | `test_SGFN08_ctrl_s_guardar_como_y_nombre_con_asterisco` | Ctrl+S crea un archivo, Ctrl+Mayús+S guarda otra copia y el título sigue nombre y cambios. |
| S-GFN10 | REQ-DAT-02, REQ-EDT-05 | pasa | `test_SGFN10_archivo_manipulado_conserva_edicion_actual` | rechazar un archivo manipulado no descarta ni sustituye la edición actual. |
| S-GFN11 | REQ-DAT-01, REQ-DAT-02 | pasa | `test_SGFN11_archivo_conserva_mapa_y_recursos` | el archivo conserva E/S y recursos sin exponer carpetas como formato de proyecto. |
| S-GFN12 | REQ-DAT-02 | pasa | `test_SGFN12_rechaza_carpetas_y_json_pero_abre_con_otro_sello` | carpetas y JSON sueltos se rechazan; un .grafnet con otra clave se abre sin firma válida. |
| S-GFN14 | REQ-DAT-01, REQ-EDT-05 | pasa | `test_SGFN14_fallo_al_guardar_no_cambia_destino_ni_dirty` | fallar Guardar como conserva el archivo, el estado anteriores. |
| S-GFN16 | REQ-DAT-02 | pasa | `test_SGFN16_construccion_real_sin_clave_no_invoca_compilador` | la orden de construcción se niega sin clave antes de llamar al empaquetador. |
| S-GFN17 | REQ-DAT-02 | pasa | `test_SGFN17_conversion_conserva_modelos_y_escenarios_adicionales` | abrir y guardar un contenedor conserva todos sus documentos, no solo el modelo editable. |
| S-GFN18 | REQ-DAT-02 | pasa | `test_SGFN18_nuitka_ausente_no_instala_ni_cambia_de_via` | si no hay Nuitka se informa y no se sustituye silenciosamente la construcción elegida. |
| S-GFN19 | REQ-DAT-02 | pasa | `test_SGFN19_acerca_distingue_desarrollo_sin_mostrar_clave` | Acerca de identifica desarrollo sin revelar la clave y la marca no aparece en una versión repartible. |
| S-GFN20 | REQ-DAT-01, REQ-EDT-05 | pasa | `test_SGFN20_extension_y_cancelacion_no_sobrescriben_ni_modifican` | añadir .grafnet respeta un archivo existente y cancelar Guardar como conserva la edición. |
| S-GFN23 | REQ-EDT-09 | pasa | `test_SGFN23_aplicacion_sin_recuperacion_ni_opciones_de_password` | la aplicación no inicia autoguardado ni conserva controles o diálogos de contraseña y recuperación. |
| S-GFN24 | REQ-EDT-01, REQ-EDT-09 | pasa | `test_SGFN24_guardar_como_no_abre_dialogos_adicionales` | elegir el nombre es suficiente para guardar el proyecto, sin un diálogo de protección. |
| S-GFN25 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_SGFN25_no_se_guarda_un_proyecto_como_carpeta` | la interfaz solo escribe proyectos .grafnet y nunca crea la carpeta del formato anterior. |
| S-GFN30 | REQ-DAT-02 | pasa | `test_SGFN30_archivo_sin_sello_abre_sin_firma_con_indicacion_en_la_barra` | un archivo sin sello se abre sin cuadros modales, con estado sin_firma y «Archivo sin firma» en la barra. |
| S-GFN31 | REQ-DAT-02 | pasa | `test_SGFN31_clave_de_desarrollo_en_version_de_distribucion_es_estado_desarrollo` | con clave de distribución, un archivo firmado con la de desarrollo abre con estado «desarrollo». |
| S-GFN32 | REQ-DAT-02 | pasa | `test_SGFN32_guardar_y_guardar_como_de_archivo_sin_firma_no_firman` | un archivo abierto sin firma sigue sin firma al guardarlo, con Guardar y con Guardar como. |
| S-GFN33 | REQ-DAT-02 | pasa | `test_SGFN33_proyecto_nuevo_y_archivo_firmado_se_siguen_firmando` | un proyecto nuevo se firma al guardar y uno abierto con firma válida sigue firmado al guardarlo. |
| S-GFN34 | REQ-DAT-02 | pasa | `test_SGFN34_archivo_manipulado_abre_sin_firma` | un archivo con el contenido cambiado sin re-sellar no se rechaza: abre como sin_firma. |
| S-GIR01 | REQ-EDT-09 | pasa | `test_SGIR01_menu_girar_transicion` | el menú Editar gira la transición seleccionada; sin atajo propio (lo trata el dibujo) y desactivado fuera de edición. |
| S-GIR02 | REQ-EDT-09 | pasa | `test_SGIR02_ctrl_mayus_flechas_no_giran_en_solo_lectura_ni_al_simular` | Ctrl+Mayús+←/→ gira al editar y no hace nada con el controlador de solo selección ni al simular. |
| S-H05 | REQ-EVT-03, REQ-SEM-05 | pasa | `test_SH05_activar_etapa_ya_activa_no_ejecuta_sus_acciones` | hallazgo H-05, cerrado por el comparador (3.3 A). Con «detener», U-04. |
| S-H07 | REQ-ACT-02, REQ-SEM-01 | pasa | `test_SH07_memoria_inicial_no_nula_no_compila` | hoja 08, 1.5 A (cierra H-07); otro valor inicial se pone al activar la etapa inicial. |
| S-H08 | REQ-JER-01, REQ-MOD-07 | pasa | `test_SH08_parcial_dentro_de_otro` | hallazgo H-08, cerrado por el responsable (8.1 C): sin encapsulante no compila; como recinto, sí. |
| S-H08c | REQ-ACT-02, REQ-JER-01 | pasa | `test_SH08c_etapa_inactiva_de_otro_parcial_no_fuerza_la_salida_a_cero` | decisión del responsable (4-nov-2026), manda la etapa activa. |
| S-H09 | REQ-SEM-06, REQ-TMP-02 | pasa | `test_SH09_reentrada_en_el_mismo_instante_conserva_la_duracion` | P-IMP-18 (cierra H-09); la salida y reentrada sin tiempo no reinicia el retardo. |
| S-H09b | REQ-SEM-07, REQ-TMP-02 | pasa | `test_SH09b_etapa_que_sale_por_su_temporizador_y_reentra_no_se_estabiliza` | consecuencia de P-IMP-18; ciclo instantáneo sin fin, cortado con D-LIM-EVOL (doc. 04). |
| S-H10 | REQ-ACT-01 | pasa | `test_SH10_leer_salida_continua` | hallazgo H-10, cerrado por el comparador (8.2 C): se lee según la situación del momento, también la inestable. |
| S-H101 |  | pasa | `test_SH101_iconos_margen_mitad_y_fila_sin_crecer` |  |
| S-H102 |  | pasa | `test_SH102_todas_las_fichas_en_el_orden_solicitado` |  |
| S-H103 | REQ-EDT-09 | pasa | `test_SH103_lista_antigua_migra_una_vez_y_respeta_orden` | J4 sustituye la personalización por el inventario fijo y borra la preferencia. |
| S-H104 |  | pasa | `test_SH104_ver_sin_paneles_ni_favoritos` |  |
| S-H105 |  | pasa | `test_SH105_ignora_visibilidad_antigua_de_favoritos` |  |
| S-H106 |  | pasa | `test_SH106_elimina_el_ajuste_antiguo_sin_cambiar_favoritos` |  |
| S-H107 |  | pasa | `test_SH107_oculta_en_simulacion_y_solo_lectura` |  |
| S-H108 |  | pasa | `test_SH108_ayudas_completas_de_paleta_y_favoritos` |  |
| S-H109 |  | pasa | `test_SH109_ninguna_ayuda_supera_maximo_o_limites_de_pantalla` |  |
| S-H110 |  | pasa | `test_SH110_ayuda_por_clic_aunque_el_panel_este_oculto` |  |
| S-H112 |  | pasa | `test_SH112_tab_y_desborde_sin_panel_lateral` |  |
| S-H113 |  | pasa | `test_SH113_render_nativo_de_la_caja_nueva_en_tres_dpr` |  |
| S-H114 |  | pasa | `test_SH114_otras_ayudas_largas_se_ajustan` |  |
| S-H115 |  | pasa | `test_SH115_trazo_proporcional_y_comun_en_la_caja_ampliada` |  |
| S-H116 | REQ-EDT-09 | pasa | `test_SH116_listas_antiguas_vacias_unitarias_y_ya_completas` | todas las variantes antiguas producen la barra fija de J4. |
| S-H117 |  | pasa | `test_SH117_ayuda_de_celda_tambien_se_ajusta` |  |
| S-H118 |  | pasa | `test_SH118_identificador_largo_sin_espacios_no_desborda` |  |
| S-H119 |  | pasa | `test_SH119_ayuda_directa_de_bloque_recortado_se_ajusta` |  |
| S-H12 | REQ-DAT-01, REQ-PLT-02 | pasa | `test_SH12_id_de_documento_y_nombre_de_fichero` | hallazgo H-12. |
| S-H120 |  | pasa | `test_SH120_ayuda_directa_del_selector_recortado_se_ajusta` |  |
| S-HIL01 | REQ-SIM-03 | pasa | `test_SHIL01_sin_la_variable_no_toca_el_objeto` | sin `GRAFCONNECT_COMPROBAR_HILOS=1`, `proteger` no cambia el objeto ni cuesta nada, aunque haya hilo de control. |
| S-HIL02 | REQ-SIM-03 | pasa | `test_SHIL02_con_la_variable_pero_sin_hilo_de_control_no_se_exige_nada` | con la variable y sin hilo de control vivo (hoy, o tras pararlo) cualquier hilo puede tocar el objeto. |
| S-HIL03 | REQ-SIM-03 | pasa | `test_SHIL03_con_hilo_de_control_vivo_tocarlo_sin_el_candado_falla_con_un_error_claro` | con el hilo de control vivo, leer, escribir o llamar sin el candado lanza `AccesoSinCandado` (con el objeto, el atributo y el |
| S-HIL04 | REQ-SIM-03 | pasa | `test_SHIL04_el_candado_solo_vale_para_el_hilo_que_lo_tiene` | que un hilo tenga el candado no autoriza a otro. |
| S-HIL05 | REQ-SIM-03 | pasa | `test_SHIL05_funciona_con_un_coordinador_real_y_se_puede_quitar` | sobre un `Coordinador` real, su estado y sus medidas exigen el candado con el hilo de control vivo; `desproteger` lo deja igual. |
| S-IDI01 |  | pasa | `test_SIDI01_dialogo_de_texto_con_aceptar_y_cancelar` |  |
| S-IDI02 |  | pasa | `test_SIDI02_confirmacion_si_no_y_guardado` |  |
| S-IDI03 |  | pasa | `test_SIDI03_ningun_boton_estandar_queda_en_blanco` |  |
| S-IEJ01 | REQ-JER-04, REQ-SIM-01 | pasa | `test_SIEJ01_siete_ejemplos_compilan_con_entradas_y_salidas` | los siete ejemplos tienen entradas, salidas y posiciones, y arrancan sin diagnósticos. |
| S-IEJ02 | REQ-EDT-09 | pasa | `test_SIEJ02_inicio_vacio_paneles_y_cabecera_en_una_fila` | el inicio es un proyecto vacío con laterales abiertos y propiedades plegadas; ayuda junto al título. |
| S-IEJ03 | REQ-EDT-05, REQ-SIM-01 | pasa | `test_SIEJ03_ejemplo_solo_lectura_incluso_tras_play_stop` | los ejemplos permiten simular e imprimir, sin editar ni guardar copias editables. |
| S-IEJ04 | REQ-EDT-07 | pasa | `test_SIEJ04_autoasignar_nuevas_respetando_mapa_y_memorias` | las nuevas E/S ocupan el primer canal libre compatible; no se asignan memorias ni se pisa un canal. |
| S-IEJ05 | REQ-EDT-13 | pasa | `test_SIEJ05_supr_bloque_no_borra_la_etapa` | Supr elimina el bloque seleccionado, conservando el resto del árbol y el elemento GRAFCET. |
| S-IEJ06 | REQ-JER-04, REQ-SIM-01, REQ-TMP-01 | pasa | `test_SIEJ06_evoluciones_de_los_siete_ejemplos` | cada ejemplo responde a sus entradas y alcanza la salida descrita. |
| S-IEJ07 | REQ-EDT-07 | pasa | `test_SIEJ07_autoasignacion_no_pisa_si_no_hay_capacidad` | agotar canales deja la nueva variable sin asignar, con aviso, y conserva las existentes. |
| S-IEJ08 | REQ-EDT-07 | pasa | `test_SIEJ08_autoasignacion_inmediata_con_conexion_activa` | conectado se publica la variable y se solicita el mapa nuevo sin esperar a desconectar. |
| S-IP01 | REQ-SIM-03 | pasa | `test_SIP01_validacion_de_host` | el host de la conexión Modbus es una IPv4; lo demás se rechaza con un mensaje claro. |
| S-IP02 | REQ-SIM-03 | pasa | `test_SIP02_host_guardado_no_valido` | «localhost» se carga como 127.0.0.1; cualquier otro valor no válido, como la dirección inicial, pero con |
| S-IP03 | REQ-SIM-03 | pasa | `test_SIP03_campo_de_cuatro_cajas` | la IP son cuatro cajas con nombre accesible; text()/setText() usan «a.b.c.d». |
| S-IP04 | REQ-SIM-03 | pasa | `test_SIP04_teclado_salta_y_rechaza` | tres cifras o un punto pasan a la siguiente caja; solo cifras; no se admite más de 255. |
| S-IP05 | REQ-SIM-03 | pasa | `test_SIP05_retroceso_y_pegado` | Retroceso en una caja vacía vuelve a la anterior; pegar «a.b.c.d» en cualquier caja reparte los números. |
| S-IP06 | REQ-SIM-03 | pasa | `test_SIP06_editingfinished_al_salir` | la señal editingFinished se emite al salir de la dirección o con Intro, no al saltar entre cajas. |
| S-IP07 | REQ-SIM-03 | pasa | `test_SIP07_host_recordado_no_ipv4` | un host guardado que no es IPv4 se carga normalizado, con aviso, y sin reescribir lo guardado. |
| S-IP08 | REQ-SIM-03 | pasa | `test_SIP08_mapa_guardado_con_nombre_dns_carga_con_aviso_y_no_se_reescribe` | un mapa con un host que no es IP carga con la IP inicial en las cajas y un aviso; el fichero no cambia. |
| S-IP09 | REQ-SIM-03 | pasa | `test_SIP09_el_panel_enseña_el_aviso_hasta_que_se_aplica_una_ip` | con un host recordado que no es IP, el estado del panel de E/S lo dice y las cajas llevan la IP inicial; |
| S-IP10 | REQ-SIM-03 | pasa | `test_SIP10_ceros_a_la_izquierda_se_quitan_al_salir_de_la_caja` | «010» pasa a «10» y «000» a «0» al salir de la caja o pulsar Intro. |
| S-IU01 |  | pasa | `test_SIU01_segundo_arranque_reutiliza_la_ventana_sin_crear_otra` |  |
| S-IU02 |  | pasa | `test_SIU02_ruta_relativa_con_espacios_y_unicode_se_resuelve_en_el_cliente` |  |
| S-IU03 |  | pasa | `test_SIU03_dos_peticiones_no_entran_a_la_vez_durante_un_dialogo` |  |
| S-IU04 |  | pasa | `test_SIU04_cierre_normal_libera_la_reserva` |  |
| S-IU05 |  | pasa | `test_SIU05_reserva_abandonada_se_recupera_si_el_proceso_muere` |  |
| S-IU06 |  | pasa | `test_SIU06_mensaje_invalido_no_cambia_el_proyecto` |  |
| S-IU07 |  | pasa | `test_SIU07_modal_existente_se_resuelve_antes_de_abrir` |  |
| S-IU08 |  | pasa | `test_SIU08_cancelar_conserva_proyecto_y_cambios` |  |
| S-IU09 |  | pasa | `test_SIU09_descartar_abre_un_proyecto_nuevo_en_la_misma_ventana` |  |
| S-IU10 |  | pasa | `test_SIU10_guardar_conserva_archivo_y_abre_nuevo` |  |
| S-IU11 |  | pasa | `test_SIU11_si_guardar_falla_no_se_sustituye_el_proyecto` |  |
| S-IU12 |  | pasa | `test_SIU12_archivo_solicitado_se_abre_tras_descartar` |  |
| S-IU13 |  | pasa | `test_SIU13_propietaria_cierra_con_apertura_pendiente_y_la_siguiente_la_recupera` |  |
| S-IU14 |  | pasa | `test_SIU14_argumento_ejemplo_se_conserva_en_la_ventana_abierta` |  |
| S-IU15 |  | pasa | `test_SIU15_dos_arranques_simultaneos_eligen_una_sola_propietaria` |  |
| S-IU16 |  | pasa | `test_SIU16_dialogo_real_en_espanol_y_cancelar_conserva_el_proyecto` |  |
| S-J101 | REQ-EDT-09 | pasa | `test_SJ101_menu_primero_f1_y_escape_sin_boton` | ayuda contextual completa desde menú/F1, sin reservar cabecera. |
| S-J102 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SJ102_ayuda_por_modo_y_herramienta` | el menú conserva el texto contextual del modo actual. |
| S-J103 | REQ-UX-01 | pasa | `test_SJ103_cabecera_sin_solapes_en_cuatro_anchos` | favoritos y zoom usan el hueco liberado incluso a media pantalla. |
| S-J104 |  | pasa | `test_SJ104_plegar_conserva_pestana_y_libera_espacio` |  |
| S-J105 |  | pasa | `test_SJ105_ctrl_b_alterna_plegado_sin_ocultar_panel` |  |
| S-J106 | REQ-EDT-09 | pasa | `test_SJ106_barra_fija_borra_lista_antigua` | una lista antigua no oculta fichas ni altera su orden fijo. |
| S-J107 | REQ-UX-01 | pasa | `test_SJ107_dependencias_completo_y_uniones_en_tres_dpr` | el símbolo completo deja margen y conserva las dos uniones finas. |
| S-J108 | REQ-UX-01 | pasa | `test_SJ108_plantilla_ancho_completo_y_lista_legible` | las plantillas actuales caben y el popup reserva su nombre completo. |
| S-J109 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SJ109_guardar_plantilla_aplica_solo_al_aceptar` | Guardar conserva la edición en la hoja del proyecto. |
| S-J110 | REQ-EDT-11 | pasa | `test_SJ110_cancelar_y_escape_preguntan_si_hay_cambios` | Cancelar preserva la hoja y no descarta cambios sin confirmación. |
| S-J111 | REQ-EDT-11 | pasa | `test_SJ111_zona_unica_personalizada_y_automatica` | el rectángulo se dibuja en la hoja y Automática elimina la selección propia. |
| S-J112 | REQ-UX-01 | pasa | `test_SJ112_campos_en_fila_y_aviso_sin_seleccion` | X, Y y Altura usan la misma fila y explican por qué no son editables. |
| S-J113 | REQ-UX-01 | pasa | `test_SJ113_auditoria_del_panel_de_plantilla_sin_excepciones` | panel y barra de edición cumplen la auditoría en las dos escalas. |
| S-J114 | REQ-UX-01 | pasa | `test_SJ114_dialogos_estandar_sin_botones_vacios` | texto, confirmación, guardado, errores y selectores conservan sus botones. |
| S-J115 |  | pasa | `test_SJ115_recuerda_plegado_e_ignora_ocultacion_antigua` |  |
| S-K101 |  | pasa | `test_SK101_quince_anchos_comunes_y_margen_en_tres_dpr` |  |
| S-K102 |  | pasa | `test_SK102_seis_cuadrados_y_acciones_alineadas` |  |
| S-K103 |  | pasa | `test_SK103_controles_altura_de_token_en_ambas_escalas` |  |
| S-K104 |  | pasa | `test_SK104_titulos_reutilizados_sin_pastilla_en_ambos_estados` |  |
| S-K105 |  | pasa | `test_SK105_motivo_visible_y_ya_traida_centrada` |  |
| S-K106 |  | pasa | `test_SK106_mismo_terminal_internas_ocultas_y_valor_por_piloto` |  |
| S-K107 |  | pasa | `test_SK107_ambar_en_fila_y_estado_sin_cambiar_variables` |  |
| S-K108 |  | pasa | `test_SK108_cabeceras_y_leyenda_mismo_pie` |  |
| S-K109 |  | pasa | `test_SK109_auditoria_de_panel_y_dialogo_sin_excepciones_nuevas` |  |
| S-K110 |  | pasa | `test_SK110_dialogos_generales_usan_la_escala_actual` |  |
| S-L101 |  | pasa | `test_SL101_circulo_esquinas_transparentes_y_dentro_de_fila` |  |
| S-L102 |  | pasa | `test_SL102_colores_halo_y_contraste_del_contorno` |  |
| S-L103 |  | pasa | `test_SL103_numericas_y_doble_color_no_se_vuelven_verdes` |  |
| S-L104 |  | pasa | `test_SL104_booleanas_sin_cifras_en_ambos_modos` |  |
| S-L105 |  | pasa | `test_SL105_posicion_y_leyenda_redonda` |  |
| S-L106 |  | pasa | `test_SL106_quince_favoritos_a_960_sin_solapes` |  |
| S-L107 |  | pasa | `test_SL107_orden_de_recorte_y_retorno_del_porcentaje` |  |
| S-L108 |  | pasa | `test_SL108_ayudas_con_zoom_actual_y_restaura_las_originales` |  |
| S-L109 |  | pasa | `test_SL109_iconos_antes_de_desbordar_al_recuperar_textos` |  |
| S-LAM01 | REQ-DAT-02, REQ-EDT-05, REQ-EDT-11 | pasa | `test_SLAM01_presentacion_validada_y_deshacer_sin_cambiar_modelo` | los ajustes son presentación y una sola operación reversible. |
| S-LAM02 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SLAM02_cajetin_completo_se_conserva_en_archivo_del_proyecto` | guardar y abrir conserva todos los campos y el formato sin ampliar el modelo. |
| S-LAM03 | REQ-EDT-11 | pasa | `test_SLAM03_pdf_y_svg_vectoriales_con_tamano_iso_y_orientacion` | A4/A3 en las dos orientaciones producen vector y el tamaño físico elegido. |
| S-LAM04 | REQ-EDT-11 | pasa | `test_SLAM04_sin_seleccion_tiradores_ni_marcas_y_sin_mutacion` | la escena limpia excluye marcas de edición y exportar no altera modelo ni presentación. |
| S-LAM05 | REQ-EDT-11 | pasa | `test_SLAM05_estado_opcional_capturado_de_la_misma_revision` | solo la opción de estado incluye la actividad; la captura no sigue cambios posteriores. |
| S-LAM06 | REQ-EDT-11 | pasa | `test_SLAM06_mosaico_numerado_sin_cortar_simbolos_y_svg_recortado` | la escala fija pagina con referencias, conserva proporción y no corta símbolos o textos. |
| S-LAM07 | REQ-EDT-11 | pasa | `test_SLAM07_escala_sin_referencia_y_simbolo_mayor_se_avisan` | no se inventa una unidad física ni se parte un símbolo que no cabe. |
| S-LAM08 | REQ-EDT-11 | pasa | `test_SLAM08_impresion_comparte_paginas_pdf_y_respeta_cancelacion` | imprimir usa las mismas láminas y el diálogo del sistema; cancelar no imprime. |
| S-LAM09 | REQ-DAT-01, REQ-EDT-11 | pasa | `test_SLAM09_fallo_de_exportacion_conserva_archivo_anterior` | un fallo de exportación no destruye la salida anterior ni deja temporales. |
| S-LAM10 | REQ-EDT-11 | pasa | `test_SLAM10_vista_previa_navega_y_aplica_campos_con_eventos` | la vista previa pasa hojas y aplica el cajetín mediante sus controles reales. |
| S-LAM11 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SLAM11_menu_y_ctrl_p_abren_laminas_y_guarda_cajetin` | Proyecto y Ctrl+P abren la vista, imprimen y guardan el cajetín en .grafnet. |
| S-LAM12 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SLAM12_notas_imagenes_y_reparto_en_dos_ejes` | notas e imágenes se conservan y el mosaico numera por filas y columnas. |
| S-LAM13 | REQ-EDT-11 | pasa | `test_SLAM13_cerrar_previa_sin_cambios_no_ensucia_el_proyecto` | consultar la vista previa sin cambios no añade metadatos ni una operación de deshacer. |
| S-LAM14 | REQ-EDT-11 | pasa | `test_SLAM14_texto_largo_del_cajetin_no_invade_otras_celdas_en_svg` | el SVG emite solo las líneas que caben en cada celda del cajetín, igual que Qt/PDF. |
| S-LAM15 | REQ-EDT-11 | pasa | `test_SLAM15_paginar_conserva_cajas_y_textos_del_dibujo` | crear el mosaico no destruye los símbolos de QGraphicsScene. |
| S-LAZ01 | REQ-EDT-02, REQ-EDT-03, REQ-EDT-05 | pasa | `test_SLAZ01_parcial_vacio_se_selecciona_se_mueve_y_se_borra` | el marco vacío completo entra en el lazo, se mueve y se borra con deshacer. |
| S-LAZ02 | REQ-EDT-02 | pasa | `test_SLAZ02_lazo_parcial_no_incluye_el_marco` | tocar o contener solo parte del marco no lo selecciona. |
| S-LAZ03 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SLAZ03_recinto_con_contenido_se_borra_y_restaura` | el lazo incluye el recinto completo y deshacer lo recupera. |
| S-LAZ04 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SLAZ04_marco_con_contenido_mueve_su_seleccion_sin_duplicar` | agarrar el marco seleccionado desplaza su contenido una sola vez y se deshace junto. |
| S-LAZ05 | REQ-EDT-02, REQ-JER-05 | pasa | `test_SLAZ05_recinto_vacio_entra_en_lazo` | un recinto sin etapas también queda seleccionado por su rectángulo completo. |
| S-LAZ06 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SLAZ06_parcial_suelto_con_contenido_se_borra_y_restaura` | el parcial suelto se borra con su contenido y deshacer lo recupera. |
| S-LAZ07 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SLAZ07_dos_marcos_vacios_se_mueven_con_la_seleccion` | varios marcos vacíos seleccionados por lazo se mueven juntos y una sola vez. |
| S-LAZ08 | REQ-EDT-03, REQ-EDT-05, REQ-JER-05 | pasa | `test_SLAZ08_borde_recinto_lleno_mueve_rutas_y_deshace_junto` | borde sin selección previa mueve todo, rutas incluidas, en una operación. |
| S-LAZ09 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SLAZ09_nombre_parcial_lleno_y_clic_interior` | el nombre mueve el parcial lleno; el interior conserva la selección de elementos. |
| S-LAZ10 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SLAZ10_marco_lleno_rechaza_solape_sin_historial` | el arrastre por borde conserva el rechazo y aviso de solape del movimiento múltiple. |
| S-LAZ11 | REQ-EDT-03, REQ-JER-05 | pasa | `test_SLAZ11_marco_lleno_lleva_hijo_vacio_sin_doble_desplazamiento` | un recinto anidado vacío acompaña al contenido y se deshace con él. |
| S-LAZ12 | REQ-EDT-03, REQ-EDT-05 | pasa | `test_SLAZ12_marco_lleno_lleva_barras_y_acciones_sueltas` | todo lo contenido en el marco, incluidas barras y acciones sueltas, se mueve junto. |
| S-LEY01 | REQ-EDT-02 | pasa | `test_SLEY01_leyenda_tiene_secciones_y_miniaturas_dibujadas_con_el_diagrama` | cada entrada con imagen lleva una miniatura dibujada con diagrama.dibujar; hay seis secciones y la |
| S-LEY02 | REQ-EDT-02, REQ-JER-04, REQ-JER-05 | pasa | `test_SLEY02_la_leyenda_nombra_el_boton_de_dependencias_y_no_habla_de_la_navegacion_antigua` | explica que los trazos macroetapa-expansión y encapsulante-recinto solo se |
| S-LUZ01 | REQ-SIM-03 | pasa | `test_SLUZ01_luz_de_la_conexion_externa` | la luz de E/S externas refleja desconectada, conectada y error (texto corto + estadoLuz + tooltip completo). |
| S-LVA01 |  | pasa | `test_SLVA01_tipo_del_glosario` |  |
| S-LVA02 |  | pasa | `test_SLVA02_la_lista_crece_hasta_la_opcion_mas_larga` |  |
| S-M101 |  | pasa | `test_SM101_firma_directa_ninguna_y_varias` |  |
| S-M102 |  | pasa | `test_SM102_no_busca_firmas_anidadas` |  |
| S-M103 |  | pasa | `test_SM103_crear_crlf_y_no_reescribir_si_ya_activo` |  |
| S-M104 |  | pasa | `test_SM104_true_con_espacios_mayusculas_y_comentario_intacto` |  |
| S-M105 |  | pasa | `test_SM105_otro_valor_solo_cambia_su_valor` |  |
| S-M106 |  | pasa | `test_SM106_sin_linea_y_sin_salto_final` |  |
| S-M107 |  | pasa | `test_SM107_varias_asignaciones_todas_true_sin_borrar_lineas` |  |
| S-M108 |  | pasa | `test_SM108_codificaciones_y_finales_mixtos` |  |
| S-M109 |  | pasa | `test_SM109_permiso_y_reemplazo_fallido_no_danan_original` |  |
| S-M110 |  | pasa | `test_SM110_codificacion_desconocida_no_se_mezcla` |  |
| S-M111 |  | pasa | `test_SM111_arranque_sin_ventana_instancia_ni_actualizaciones` |  |
| S-M112 |  | pasa | `test_SM112_ruta_del_instalador_y_prueba_segura` |  |
| S-M113 |  | pasa | `test_SM113_instalador_tarea_originaluser_y_sin_desinstalacion` |  |
| S-M114 |  | pasa | `test_SM114_falta_boton_activa_y_mantiene_resultado` |  |
| S-M115 |  | pasa | `test_SM115_activo_avisa_reinicio_sin_boton` |  |
| S-M116 |  | pasa | `test_SM116_sin_carpeta_y_varias_sin_boton` |  |
| S-M117 |  | pasa | `test_SM117_modbus_y_exito_no_consultan_configuracion` |  |
| S-M118 |  | pasa | `test_SM118_error_permiso_se_muestra_sin_danar` |  |
| S-M119 |  | pasa | `test_SM119_traer_caido_ofrece_activar_y_luego_ya_activo` |  |
| S-M120 |  | pasa | `test_SM120_respuesta_http_erronea_no_es_servidor_ausente` |  |
| S-M121 |  | pasa | `test_SM121_conectar_real_propaga_la_ayuda_del_fallo` |  |
| S-M122 |  | pasa | `test_SM122_documentos_redirigidos_resueltos_por_windows` |  |
| S-M123 |  | pasa | `test_SM123_no_toca_otra_orden_en_la_misma_linea` |  |
| S-M124 |  | pasa | `test_SM124_avisos_y_boton_pasan_auditoria_en_ambas_escalas` |  |
| S-M125 |  | pasa | `test_SM125_aviso_de_traer_pasa_auditoria_en_ambas_escalas` |  |
| S-MAP01 | REQ-SIM-03 | pasa | `test_SMAP01_cero_anterior_antes_de_publicar_mapa_sin_cerrar_tcp` | las peticiones en vuelo terminan con su mapa; se confirma cero antes de sustituirlo. |
| S-MAP02 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SMAP02_altas_renombres_bajas_y_arrastre_conectado` | las variables y el mapa cambian en vivo conservando la asignación al renombrar. |
| S-MAP03 | REQ-SIM-03 | pasa | `test_SMAP03_cantidades_cero_y_restablecer_sin_pisar_asignaciones` | cero canales es válido; restablecer propone 16/4 y conserva direcciones ocupadas. |
| S-MAP04 | REQ-EDT-09, REQ-ROB-01 | pasa | `test_SMAP04_ayuda_siempre_en_pie_y_nunca_ventana` | quitar asignaciones y cambiar de vista no crea una ventana de ayuda. |
| S-MAP05 | REQ-EDT-11 | pasa | `test_SMAP05_cadena_para_plano_incluye_accion_interrogante` | traer una cadena conserva su acción pendiente y su diagnóstico sin exigir compilar. |
| S-MAP06 | REQ-SIM-03 | pasa | `test_SMAP06_conectar_correcto_error_y_desconexion_conservan_es` | iniciar desde E/S, incluso con Play previo, no cambia la pestaña ni al fallar. |
| S-MAP07 | REQ-SIM-02 | pasa | `test_SMAP07_contacto_nc_menu_presion_y_suelta` | el menú NC invierte reposo y pulsación, produciendo dos cambios reales. |
| S-MAP08 | REQ-SIM-03 | pasa | `test_SMAP08_red_correcta_rechazada_timeout_y_caida_no_cambian_pagina` | los resultados asíncronos de red conservan E/S, también con error o caída. |
| S-MAP11 | REQ-SIM-03 | pasa | `test_SMAP11_play_invalida_un_mapa_en_vuelo_sin_resucitar_monitor` | una respuesta antigua de reasignación no reemplaza la sesión nueva de Play. |
| S-MAR01 | REQ-UX-01 | pasa | `test_SMAR01_la_cabecera_y_lista_de_hojas_caben_a_dos_tamanos` | en Planos v2 la cabecera «Hojas» y su contador quedan contenidos dentro de su columna lateral y la lista no sobresale por la derecha a 1366×768 ni a 2000×1250. |
| S-MAR02 | REQ-UX-01 | pasa | `test_SMAR02_un_titulo_suelto_sin_margen_tampoco_se_recorta` | un TituloSeccion pegado al borde de su contenedor pinta el filete entero; con `con_marcador=False` queda limpio. |
| S-MOD01 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SMOD01_play_stop_ancho_fijo_y_reiniciar_no_se_desplaza` | el ancho mayor de Play/Stop evita mover los controles siguientes. |
| S-MOD02 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SMOD02_play_oculta_y_stop_restaura_tamanos_y_divisor_manual` | Play oculta paleta e inferior; Stop restaura sus tamaños y el reparto manual. |
| S-MOD03 | REQ-EDT-09 | pasa | `test_SMOD03_plegado_previo_y_ancho_derecho_manual_se_conservan` | se respetan los paneles plegados previamente y el ancho que el usuario haya dejado con el divisor. |
| S-MOD04 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SMOD04_zoom_y_puntos_en_pantalla_iguales_al_entrar_y_salir` | la geometría en pantalla se conserva aunque se amplíe el área visible al ocultar paneles. |
| S-MOD05 | REQ-EDT-09 | pasa | `test_SMOD05_encuadre_extremo_a_1000_y_centrar_sigue_disponible` | se conserva el encuadre cerca del límite de desplazamiento, y Centrar todo mantiene su función. |
| S-MOD06 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SMOD06_stop_y_reiniciar_desde_es_por_boton_y_atajo` | botones y atajos inactivos en E/S; volver a GRAFCET los recupera con el conmutador coherente. |
| S-MOD07 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SMOD07_pulsador_interruptor_y_ctrl_se_distinguen_sin_cambiar_texto` | iconos distintos distinguen tipo y enclavamiento y se actualizan al liberar Ctrl. |
| S-MOD08 | REQ-SIM-03 | pasa | `test_SMOD08_cabecera_es_solo_verde_o_color_original` | el color se limita a la pastilla de conexión y a la banda de error. |
| S-MOD09 | REQ-EDT-09 | pasa | `test_SMOD09_punta_reiniciar_en_extremo_y_simetrica_a_tangente` | la punta angular de la referencia continúa la tangente, con brazos simétricos. |
| S-MOD10 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SMOD10_variables_texto_mas_margenes_cabe_sin_ensanchar_panel` | se conserva la corrección anterior, con dos columnas y espacio para texto y relleno. |
| S-MOD12 | REQ-EDT-01, REQ-EDT-09 | pasa | `test_SMOD12_abrir_otro_ejemplo_cancela_restauraciones_pendientes` | abrir otra fuente permite el encuadre inicial, sin aplicar el del proyecto anterior. |
| S-MOD13 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SMOD13_entradas_booleanas_y_numericas_caben_en_el_ancho_conservado` | conservar el ancho derecho no recorta pulsadores, interruptores ni edición numérica. |
| S-MTP01 | REQ-EDT-08, REQ-JER-04, REQ-MOD-07 | pasa | `test_SMTP01_etapa_a_macroetapa_conserva_id_nombre_posicion_y_enlaces_y_equivale_a_add_macro` | `set_step_kind(etapa, "macro")` deja una macroetapa con el ID, el |
| S-MTP02 | REQ-JER-04, REQ-JER-05, REQ-MOD-07 | pasa | `test_SMTP02_macroetapa_a_etapa_ordinaria_o_encapsulante_solo_con_la_expansion_vacia` | una macroetapa pasa a etapa ordinaria o encapsulante con su ID y sus |
| S-MTP03 | REQ-JER-04, REQ-JER-05, REQ-MOD-07 | pasa | `test_SMTP03_rechazos_al_convertir_en_macroetapa` | una encapsulante con recintos, una etapa inicial, una con acciones |
| S-MTP04 | REQ-EDT-09, REQ-JER-04, REQ-JER-05 | pasa | `test_SMTP04_etapa_con_ordenes_o_enlace_de_activacion_no_pasa_a_macroetapa_con_texto_claro` | una etapa que es origen de una orden de forzado, la que lleva el |
| S-MTP10 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SMTP10_accion_a_orden_de_forzado_aceptar_cancelar_y_deshacer` | «Tipo de acción > Orden de forzado» en una acción de una etapa abre el diálogo de |
| S-MTP11 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SMTP11_accion_sin_completar_o_suelta_a_orden_y_rechazos` | una acción sin completar unida a una etapa pasa a orden del modelo; una suelta, a |
| S-MTP12 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SMTP12_ciclo_de_forzado_al_convertir_una_accion_no_cambia_nada` | si el núcleo rechaza la orden (ciclo, D-JERARQUIA-CICLO), la acción sigue donde |
| S-MTP13 | REQ-EDT-09, REQ-JER-02 | pasa | `test_SMTP13_orden_de_forzado_a_accion_del_modelo_sin_completar_y_suelta` | el menú de una orden de forzado (del modelo, sin completar unida o suelta) lleva |
| S-MTP20 | REQ-EDT-09, REQ-JER-04, REQ-JER-05 | pasa | `test_SMTP20_submenu_tipo_de_etapa_con_iconos_marcas_y_casilla_de_inicial` | el botón derecho en una etapa ofrece «Tipo de etapa» con icono por |
| S-MTP21 | REQ-EDT-09, REQ-JER-04, REQ-JER-05 | pasa | `test_SMTP21_los_cuatro_cambios_de_tipo_de_etapa_con_el_menu` | Etapa <-> Encapsulante y Etapa/Encapsulante <-> Macroetapa desde el |
| S-MTP22 | REQ-EDT-09, REQ-JER-04, REQ-JER-05 | pasa | `test_SMTP22_rechazos_del_tipo_de_etapa_se_muestran_en_rojo_y_no_cambian_nada` | una encapsulante con recintos no vuelve a etapa ni pasa a macroetapa; |
| S-MTP23 | REQ-DAT-01, REQ-EDT-08, REQ-JER-04 | pasa | `test_SMTP23_macroetapa_por_conversion_se_guarda_y_se_abre_y_simula_como_la_de_la_ficha` | la macroetapa que sale de convertir una etapa desde el menú tiene la |
| S-N101 |  | pasa | `test_SN101_temporizador_nace_vacio_con_o_sin_etapa_previa` |  |
| S-N102 |  | pasa | `test_SN102_intro_acepta_y_cierra_popups_y_ctrl_intro_en_multilinea` |  |
| S-N103 |  | pasa | `test_SN103_variables_a_960x1040_sin_recorte_y_margen_eliminar` |  |
| S-N104 |  | pasa | `test_SN104_popups_propiedades_sin_recorte_derecho` |  |
| S-N2C4D01 | REQ-SIM-01 | pasa | `test_SN2C4D01_play_encuadra_fuera_del_candado` | con la guarda activa se encuadra tras copiar la situación de Play. |
| S-NAV01 | REQ-EDT-12 | pasa | `test_SNAV01_buscar_revela_encuadra_y_selecciona_sin_modificar` | Ctrl+F encuentra por nombre y revela un elemento de un parcial oculto sin editarlo. |
| S-NAV02 | REQ-EDT-12 | pasa | `test_SNAV02_filtro_informa_y_solo_afecta_a_la_vista` | ocultar o atenuar no cambia el modelo ni el estado que recibe la vista. |
| S-NAV03 | REQ-EDT-12 | pasa | `test_SNAV03_busqueda_compacta_sin_minimapa` | Ctrl+F muestra la búsqueda en la cabecera, sin lista expandida ni minimapa. |
| S-NAV04 | REQ-EDT-12 | pasa | `test_SNAV04_filtro_web_como_qt` | el renderizador web etiqueta los parciales y oculta/atenúa solo el resto, con aviso. |
| S-NAV05 | REQ-EDT-12 | pasa | `test_SNAV05_filtro_y_busqueda_con_simulacion_real` | la búsqueda y el filtro conservan la situación completa de una simulación real. |
| S-NAV06 | REQ-EDT-12 | pasa | `test_SNAV06_siguiente_anterior_y_sin_resultados` | las flechas y el teclado recorren coincidencias repetidas con contador y sin cambiar el modelo. |
| S-NAV07 | REQ-EDT-13 | pasa | `test_SNAV07_textos_de_atajos_y_menu_sin_seleccionar` | el menú muestra Ctrl+Intro y Supr y omite Seleccionar, sin perder los atajos reales. |
| S-NES01 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SNES01_regla_de_nombres_con_espacios` | se admite un espacio interior entre palabras; no al principio, al final ni dos seguidos; los |
| S-NES02 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SNES02_los_espacios_de_los_extremos_se_recortan_y_los_repetidos_se_detectan` | al confirmar se recortan los espacios del principio y del final; «a b» repetido se rechaza |
| S-NES03 | REQ-EDT-02, REQ-EDT-07, REQ-SIM-01 | pasa | `test_SNES03_receptividad_y_acciones_con_bloques_se_simulan` | «Marcha motor AND NOT Fin de carrera 1» montada con bloques y acciones sobre |
| S-NES04 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SNES04_dibujo_formula_y_propiedades_sin_comillas_invertidas` | lo que se ve en el dibujo, en el campo «Fórmula» (solo lectura), en «Se dibuja», en el |
| S-NES05 | REQ-DAT-01, REQ-EDT-07, REQ-EDT-14 | pasa | `test_SNES05_guardar_abrir_renombrar_y_copiar` | el proyecto con nombres con espacios se guarda y se abre igual; renombrar una |
| S-NES06 | REQ-EDT-07 | pasa | `test_SNES06_pegar_variables_desde_una_hoja_de_calculo` | una fila pegada con un nombre con espacios se crea (con los espacios de los extremos recortados); la |
| S-NES07 | REQ-EDT-07 | pasa | `test_SNES07_la_tabla_de_variables_rechaza_dos_espacios_y_solo_espacios` | en la tabla, «  » no crea nada; «a  b» se rechaza con su motivo; «a b» se crea y se puede renombrar a |
| S-NES08 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SNES08_lista_de_acciones_buscador_y_formulas_a_medias_sin_comillas` | la lista de acciones de la etapa, el buscador, el dibujo y los diagnósticos de una fórmula |
| S-NES09 | REQ-DAT-01, REQ-EDT-07 | pasa | `test_SNES09_vista_de_es_y_modbus_usan_el_id_no_el_nombre` | la vista de E/S muestra los nombres con espacios; la configuración Modbus asigna las señales por |
| S-NSG01 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SNSG01_regla_de_nombres_con_signos` | «+» y «-» se admiten dentro de un nombre pero no como primer carácter; los demás símbolos |
| S-NSG02 | REQ-EDT-02, REQ-EDT-07, REQ-EDT-09 | pasa | `test_SNSG02_receptividad_con_bloques_se_lee_sin_comillas_y_con_el_or_espaciado` | «A+ OR B-» y «A+ AND NOT A-» con bloques; en el dibujo el OR es « + » y el AND |
| S-NSG03 | REQ-EDT-07, REQ-SIM-01 | pasa | `test_SNSG03_simular_y_evolucionar` | con «A+», «B-» y «A-» la red evoluciona (y «NOT A-» la retiene); las acciones se ejecutan y la traza y los botones |
| S-NSG04 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SNSG04_accion_con_aritmetica_sobre_una_memoria_con_guion` | «Cuenta-1 := Cuenta-1 + 1»: el guion del nombre no se lee como resta; el resumen y el dibujo |
| S-NSG05 | REQ-DAT-01, REQ-EDT-07, REQ-EDT-14 | pasa | `test_SNSG05_guardar_abrir_renombrar_y_copiar` | el proyecto con «+» y «-» se guarda y se abre igual; renombrar reescribe los usos |
| S-NSG06 | REQ-EDT-07 | pasa | `test_SNSG06_pegar_desde_una_hoja_de_calculo` | «A+» y «A-» en la celda del nombre se crean como nombres, no se toman por signos; «+A» y «A*» quedan con |
| S-NSG07 | REQ-EDT-07 | pasa | `test_SNSG07_tabla_de_variables_buscador_y_es` | la tabla de variables, el buscador y la vista de E/S admiten y muestran los nombres con signos. |
| S-NSG08 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SNSG08_formula_a_medias_y_diagnosticos_sin_comillas` | una fórmula a medias con un «?» y un nombre con signos no muestra comillas invertidas. |
| S-NSG09 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SNSG09_comparaciones_flancos_temporizaciones_y_valor_de_la_accion` | un nombre con guion en una comparación, un flanco, una temporización y como operando de la |
| S-NUC01 | REQ-CR-04 | pasa | `test_SNUC01_los_resumenes_coinciden_con_los_del_nucleo_anterior` | sobre los ejemplos de aula, los fixtures, GEMMA, el proyecto de 100 etapas y Linea larga, la revisión, los |
| S-NUC02 | REQ-DAT-02 | pasa | `test_SNUC02_un_documento_del_editor_no_recalcula_su_huella_al_validarse` | la revisión del modelo compilado es la de siempre, pero sin volver a calcular la huella de un documento que el |
| S-NUC03 | REQ-DAT-02 | pasa | `test_SNUC03_un_documento_sin_sellar_sigue_calculando_su_huella` | una copia del documento (nadie promete que no se toque) calcula su revisión como siempre. |
| S-NUC04 | REQ-DAT-02 | pasa | `test_SNUC04_la_huella_recordada_vale_tras_deshacer_y_rehacer` | tras deshacer y rehacer, la revisión validada es la del documento que toca. |
| S-NUC05 | REQ-CR-04 | pasa | `test_SNUC05_validar_dos_veces_lo_mismo_valida_una_y_da_resultados_independientes` | un documento del editor validado dos veces con las mismas lecturas se valida una vez; ambos resultados son |
| S-NUC06 | REQ-CR-04 | pasa | `test_SNUC06_lecturas_distintas_se_validan_por_separado` | la memoria distingue las lecturas con que se valida. |
| S-NUC07 | REQ-SIM-01 | pasa | `test_SNUC07_la_vista_no_arranca_la_sesion_hasta_que_se_usa` | construir una `Vista` crea la sesión pero no la arranca; pedir `s` o `start_diags` la arranca una sola vez. |
| S-NUC08 | REQ-SIM-01 | pasa | `test_SNUC08_reemplazar_la_sesion_o_los_diagnosticos_conserva_su_significado` | asignar `s` o `start_diags` (lo hace la ventana al conectar) y un modelo que no compila siguen funcionando. |
| S-NUC09 | REQ-DAT-02 | pasa | `test_SNUC09_el_documento_inicial_del_editor_tambien_esta_sellado` | un proyecto recién abierto (sin ninguna operación todavía) no recalcula la huella al validarse, y el editor sigue |
| S-NUC10 | REQ-DAT-02 | pasa | `test_SNUC10_un_borrador_reparado_al_abrir_tambien_se_sella_con_su_copia` | si el editor repara el documento al abrirlo (copia y quita un enlace huérfano), sella la copia que usa. |
| S-NUC11 | REQ-SIM-01 | pasa | `test_SNUC11_state_no_recorre_la_traza_entera_y_su_coste_no_crece_con_ella` | `Vista.state()` busca la última evolución desde el final de la traza (que llega a 10^6 registros, D-TRAZA-LIM): |
| S-NUC12 | REQ-SIM-01 | pasa | `test_SNUC12_manual_input_da_lo_mismo_que_la_version_que_recorria_todos_los_lotes` | `manual_input` (por la cola de la lista de lotes) coincide con la referencia lenta: ordinal, posición en `batches` y traza, |
| S-NUC13 | REQ-SIM-01 | pasa | `test_SNUC13_si_los_lotes_no_estan_ordenados_manual_input_busca_por_toda_la_lista` | una lista de lotes sin ordenar (una instantánea restaurada no la comprueba) no usa el atajo y da lo que daba la versión lenta. |
| S-NUC14 | REQ-SIM-01 | pasa | `test_SNUC14_el_coste_de_manual_input_no_crece_con_los_lotes_ya_procesados` | con 40.000 lotes procesados de más, una llamada a `manual_input` cuesta como con 400. |
| S-NUC15 | REQ-SIM-01 | pasa | `test_SNUC15_la_ultima_evolucion_recordada_coincide_con_la_busqueda_antigua` | `Vista.state()` da la misma última evolución que la búsqueda hacia atrás de antes, en cada paso de una secuencia |
| S-NUC16 | REQ-SIM-01 | pasa | `test_SNUC16_el_coste_de_state_no_crece_con_la_traza_si_la_situacion_no_cambia` | con miles de registros sin evolución, cada `Vista.state()` lee de la traza solo los registros nuevos (unos pocos), no |
| S-OA01 | REQ-EDT-09 | pasa | `test_SOA01_completar_derecha_no_la_adelanta` | elegir variable conserva la cuarta posición y la selección. |
| S-OA02 | REQ-EDT-09 | pasa | `test_SOA02_cambio_a_incompleta_y_vuelta_en_su_sitio` | completa, condicionada pendiente y completa conservan su ordinal. |
| S-OA03 | REQ-EDT-10 | pasa | `test_SOA03_una_operacion_deshacer_rehacer_y_persistencia` | el orden se deshace junto al valor y se conserva al reabrir. |
| S-OA04 | REQ-EDT-09 | pasa | `test_SOA04_completar_en_orden_inverso_conserva_modelo_y_dibujo` | al completar todas, actionRefs y la vista de simulación coinciden. |
| S-OA05 | REQ-EDT-09 | pasa | `test_SOA05_insercion_y_movimiento_explicitos_se_respetan` | insertar detrás y mover explícitamente siguen definiendo el orden. |
| S-OA06 | REQ-UX-01 | pasa | `test_SOA06_clic_real_en_selector_conserva_ultima_caja` | elegir con el ratón en el desplegable no cambia el ordinal dibujado. |
| S-OA07 | REQ-EDT-09 | pasa | `test_SOA07_ctrl_clic_y_enlace_de_copia_mueven_el_grupo` | Ctrl elige acciones sueltas de su etapa y su copia se une como grupo. |
| S-OPT03a | REQ-EVT-03, REQ-NOR-02, REQ-SEM-09 | pasa | `test_SOPT03a_por_defecto_situacion_anterior` | por defecto, la respuesta 5.1 («situación anterior»); «detener» sigue disponible. |
| S-OPT03b | REQ-EVT-03, REQ-SEM-09, REQ-SIM-05 | pasa | `test_SOPT03b_lectura_situacion_anterior` | el evento solo franquea lo validado antes de él → B, con hipótesis en la traza. |
| S-OPT03c | REQ-EVT-03, REQ-SEM-07, REQ-SEM-09 | pasa | `test_SOPT03c_lectura_recorrido` | el evento sigue disponible en el recorrido → C; con reinicio, ciclo sin fin. |
| S-OPT03d | REQ-DAT-04, REQ-SIM-04 | pasa | `test_SOPT03d_instantanea_exige_la_misma_lectura` | no se mezclan instantáneas de lecturas distintas. |
| S-OPT03e | REQ-EVT-03, REQ-MOD-04 | pasa | `test_SOPT03e_limites_de_la_opcion` | valores no admitidos se rechazan; la repetición de fuentes la decide 6.3, no U-03. |
| S-OTR01 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SOTR01_presentacion_y_deshacer_sin_modificar_modelo` | crear, editar, mover y borrar notas solo cambia presentación y se deshace. |
| S-OTR02 | REQ-EDT-04, REQ-JER-05 | pasa | `test_SOTR02_copiar_parcial_y_nota_suelta_con_identidades_nuevas` | las notas propias viajan con el parcial y una nota suelta se pega en el destino. |
| S-OTR03 | REQ-EDT-09 | pasa | `test_SOTR03_pestanas_abren_minimo_o_distancia` | arrastrar una pestaña cerrada hacia el centro abre al mínimo o a la distancia elegida. |
| S-OTR04 | REQ-EDT-09 | pasa | `test_SOTR04_divisores_cerrados_abren_hacia_el_centro` | el divisor de un panel cerrado admite el gesto de apertura. |
| S-OTR05 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SOTR05_texto_desde_paleta_se_mueve_redimensiona_y_deshace` | un Texto de Otros se selecciona, mueve y redimensiona mediante eventos reales. |
| S-OTR06 | REQ-DAT-02, REQ-EDT-02 | pasa | `test_SOTR06_png_y_jpg_incorporados_y_tamano_con_raton` | PNG/JPG se incorporan al proyecto, conservan proporciones y no dependen del archivo original. |
| S-OTR07 | REQ-EDT-02 | pasa | `test_SOTR07_dialogo_texto_edita_fuente_tamano_y_color` | el diálogo confirma texto, familia, tamaño y color; cancelar no modifica nada. |
| S-OTR08 | REQ-EDT-03 | pasa | `test_SOTR08_etapa_interior_arrastra_y_borde_enlaza` | el interior cerca de los conectores mueve la etapa; el borde conserva el enlace. |
| S-OTR09 | REQ-EDT-09 | pasa | `test_SOTR09_accion_por_evento_reserva_mas_espacio_al_evento` | en una acción por evento el editor del evento ocupa todo el ancho de la ventana mientras el valor vive en su pestaña. |
| S-OTR10 | REQ-DAT-02, REQ-EDT-09 | pasa | `test_SOTR10_qt_y_js_dibujan_notas_y_proyecto_se_reabre` | texto e imagen se conservan al guardar y ambos renderizadores usan la misma geometría y estilo. |
| S-OTR11 | REQ-EDT-04, REQ-EDT-05 | pasa | `test_SOTR11_atajos_copian_cortan_y_pegan_texto_entre_proyectos` | el portapapeles de texto sobrevive al proyecto y cortar/pegar se deshace de una vez. |
| S-OTR12 | REQ-EDT-03, REQ-JER-05 | pasa | `test_SOTR12_arrastrar_marco_mueve_texto_con_el_contenido_una_vez` | la anotación de un parcial se mueve con su marco en una operación. |
| S-OTR13 | REQ-DAT-02 | pasa | `test_SOTR13_cancelar_o_archivo_no_valido_no_crea_imagen` | cancelar o elegir datos que no son PNG/JPG conserva el proyecto y da un aviso breve. |
| S-P101 |  | pasa | `test_SP101_regla_doble_y_no_patron_antiguo` |  |
| S-P102 |  | pasa | `test_SP102_lista_inicial_y_excepcion_unida` |  |
| S-P103 |  | pasa | `test_SP103_sin_recordar_siguiente_lectura_restaura` |  |
| S-P104 |  | pasa | `test_SP104_recordar_desmarcada_quitada_anadida_y_otra_escena` |  |
| S-P105 |  | pasa | `test_SP105_validacion_y_duplicados` |  |
| S-P106 |  | pasa | `test_SP106_persistencia_recordada_y_proyecto_sin_lista` |  |
| S-P107 |  | pasa | `test_SP107_catalogo_http_falso_conserva_identidad_interna_neutral` |  |
| S-P108 |  | pasa | `test_SP108_auditoria_numerica_sin_excepciones` |  |
| S-P109 |  | pasa | `test_SP109_numeros_no_se_estiran_y_sufijos` |  |
| S-P110 |  | pasa | `test_SP110_selector_centrado_misma_medida_ambos_modos` |  |
| S-P111 |  | pasa | `test_SP111_restablecer_mide_su_texto` |  |
| S-P112 |  | pasa | `test_SP112_dialogo_filtro_sin_servidor_y_aceptar_cancelar` |  |
| S-P113 |  | pasa | `test_SP113_ausentes_se_conservan_grises_y_se_pueden_quitar` |  |
| S-P114 |  | pasa | `test_SP114_bloques_sin_papelera_supr_y_retroceso` |  |
| S-P115 |  | pasa | `test_SP115_arrastrar_fuera_quita_el_bloque` |  |
| S-P116 |  | pasa | `test_SP116_unida_excluida_sigue_en_modulo_y_traer` |  |
| S-P117 |  | pasa | `test_SP117_popup_estable_con_27_variables_en_ambos_paneles` |  |
| S-P118 |  | pasa | `test_SP118_transicion_a_media_pantalla_y_categorias_a_1366` |  |
| S-P120 |  | pasa | `test_SP120_medidas_y_capturas_a_1366_y_media_pantalla` |  |
| S-P121 |  | pasa | `test_SP121_puerto_largo_conserva_rango_y_crece_sin_recorte` |  |
| S-P122 |  | pasa | `test_SP122_guardado_sin_modo_sigue_en_modbus` |  |
| S-P123 |  | pasa | `test_SP123_unidas_excluidas_se_leen_y_escriben_con_http_falso` |  |
| S-P124 |  | pasa | `test_SP124_metadatos_de_filtro_incorrectos_se_rechazan` |  |
| S-P125 |  | pasa | `test_SP125_proyecto_vacio_nuevo_desde_modbus_usa_directo` |  |
| S-P126 |  | pasa | `test_SP126_nombre_invalido_naranja_y_se_limpia_al_corregir` |  |
| S-P127 |  | pasa | `test_SP127_escribir_sustituye_texto_inicial` |  |
| S-P128 |  | pasa | `test_SP128_editar_y_cancelar_conservan_contenido_existente` |  |
| S-P129 |  | pasa | `test_SP129_dialogo_filtro_cumple_medidas_en_ambas_escalas` |  |
| S-P130 |  | pasa | `test_SP130_direcciones_ocupan_su_columna_sin_hueco_ni_excepcion` |  |
| S-P131 |  | pasa | `test_SP131_numericas_alineadas_tras_booleanas_desiguales` |  |
| S-P132 |  | pasa | `test_SP132_dialogo_directa_abierto_tiempos_en_fila_y_orden_cancelar_aceptar` | `ConfiguracionDirecta` muestra directamente «Señales que no se traen», coloca Periodo y Tiempo de espera en 1 fila horizontal y ordena Cancelar | Aceptar. |
| S-P132 |  | pasa | `test_SP132_columna_sigue_al_numero_al_reducir_la_fuente` |  |
| S-P801 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP801_el_comentario_es_de_una_linea` | un salto pegado pasa a un espacio, Intro y Mayús+Intro no escriben un salto. |
| S-P802 | REQ-EDT-02 | pasa | `test_SP802_el_comentario_crece_con_el_texto_y_se_estira` | ajusta al ancho, crece hasta LINEAS_COMENTARIO, después se desplaza y se estira desde la esquina. |
| S-P803 | REQ-EDT-02 | pasa | `test_SP803_foco_fuera_confirma` | `editingFinished` sale al perder el foco, como un campo de una línea. |
| S-P804 | REQ-EDT-02 | pasa | `test_SP804_conmutador_de_partes` | el botón pulsado cambia de parte y avisa; `poner` cambia sin avisar; no hay punto de aviso. |
| S-P805 | REQ-EDT-02 | pasa | `test_SP805_pie_con_etiqueta_y_comentario` | el pie coloca etiqueta, casilla y comentario en una fila, con el comentario a la derecha. |
| S-P806 | REQ-UX-01 | pasa | `test_SP806_pie_de_la_maqueta_v3` | el pie rotula «Etiqueta» y «Comentario» junto a sus campos, la etiqueta mide 62 px y los rótulos se centran con su campo. |
| S-P807 | REQ-UX-01 | pasa | `test_SP807_conmutador_con_los_colores_de_parte` | el botón activo se rellena con el color de su parte y lleva el cuadradito blanco; el desactivado, en DESHABILITADO; ningún |
| S-P808 | REQ-UX-01 | pasa | `test_SP808_tokens_nuevos_de_estilo` | `ORIGEN_MEMORIA` coincide con el morado unificado de memoria (distinto de AVISO y de los tipos) y las señales de parte, las de siempre. |
| S-P810 | REQ-EDT-02 | pasa | `test_SP810_la_vista_previa_es_una_franja_de_ancho_completo_y_con_tope` | la lupa va arriba, ocupa el ancho de la ventana, mide su elemento (hasta el 125 %) y nunca pasa del tope de alto. |
| S-P811 | REQ-EDT-02 | pasa | `test_SP811_etapa_n_va_en_la_esquina_de_la_franja` | «Etapa N» solo informa, en la esquina inferior derecha de la vista previa, y no en el panel. |
| S-P812 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP812_la_transicion_es_una_tarjeta_receptividad_con_el_pie` | en Transición, etiqueta inline en la barra de título, formulador plano a ancho completo y comentario al pie. |
| S-P813 | REQ-EDT-02 | pasa | `test_SP813_el_comentario_largo_no_cambia_el_tamano_de_la_ventana` | al crecer el comentario la ventana conserva su tamaño y es el formulador el que cede el alto. |
| S-P814 | REQ-UX-01 | pasa | `test_SP814_intro_confirma_y_guarda_el_comentario_en_una_linea_y_esc_no` | Intro en el comentario confirma y cierra; Mayús+Intro no escribe un salto; Esc deshace la sesión. |
| S-P815 | REQ-EDT-02 | pasa | `test_SP815_el_comentario_pegado_con_saltos_se_guarda_en_una_linea` | un salto pegado pasa a un espacio y lo guardado es una sola línea. |
| S-P816 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP816_ventana_fondo_tarjeta_gris_y_franja_blanca` | en 2.0.1 la ventana, la cabecera, la lupa y el panel interior son blancos (`#ffffff`), |
| S-P817 | REQ-UX-01 | pasa | `test_SP817_botones_aceptar_y_cancelar_en_ventana_flotante` | «Aceptar» confirma y cierra la sesión; «Cancelar» deshace los cambios y cierra. |
| S-P8B01 | REQ-EDT-02 | pasa | `test_SP8B01_ficha_con_modificadores_es_una_sola_caja` | una variable con NOT, ↑ o ↓ se dibuja como una sola ficha (no cajas anidadas), con su insignia y la barra de la |
| S-P8B02 | REQ-EDT-02 | pasa | `test_SP8B02_la_insignia_alterna_el_flanco_y_la_ficha_se_arrastra_entera` | pulsar la insignia ↑ de una ficha la cambia por ↓ (y al revés); arrastrar la ficha se lleva sus modificadores. |
| S-P8B03 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SP8B03_cada_origen_con_su_color_y_barra` | el color de cada origen se ve en la barra lateral de la ficha. |
| S-P8B04 | REQ-EDT-02 | pasa | `test_SP8B04_temporizador_contenedor_y_conectores_y_o` | el temporizador lleva hueco de bloques `[t1] / [base] / [t2]` (sin desplegable enorme ni TON/TOF); |
| S-P8B05 | REQ-EDT-02 | pasa | `test_SP8B05_comparacion_en_ficha_y_constantes` | la comparación lleva corchetes `[var ▾ | op ▾ | Núm]` y marcador «Núm» si está vacía; la constante es una ficha hundida. |
| S-P8B06 | REQ-EDT-02 | pasa | `test_SP8B06_hueco_pendiente_se_pinta_y_se_rellena_al_soltar` | «NOT ?» es la ficha pendiente; una variable soltada encima la rellena y conserva el NOT; un NOT soltado sobre una |
| S-P8B10 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP8B10_banda_cada_boton_inserta_su_bloque` | cada botón de la cinta `.op-ribbon`, pulsado con la fórmula vacía, inserta su bloque. |
| S-P8B11 | REQ-EDT-02 | pasa | `test_SP8B11_banda_arrastre_de_cada_boton_a_un_hueco` | cada botón se arrastra: lleva su bloque y, soltado sobre un hueco, lo coloca. |
| S-P8B12 | REQ-EDT-02 | pasa | `test_SP8B12_boton_pulsado_y_movido_arrastra_en_vez_de_insertar` | un botón de la banda con clic inserta; con el ratón pulsado y movido, arrastra y no inserta. |
| S-P8B13 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP8B13_catalogo_siempre_visible_sin_pestanas_y_borde_arrastrable` | el catálogo de variables y etapas no es una pestaña (está siempre a la vista, 208 px al abrirse); la cinta |
| S-P8B14 | REQ-EDT-02 | pasa | `test_SP8B14_filtro_del_catalogo_con_mas_de_doce` | en 2.0.1 el buscador del catálogo está siempre visible en la cabecera fija superior. |
| S-P8B15 | REQ-EDT-09 | pasa | `test_SP8B15_banda_cabe_entera_y_pasa_de_fila` | la cinta fija `.op-ribbon` aloja el prefijo, los botones de inserción y las herramientas en una fila de 26 px de alto. |
| S-P8B20 | REQ-EDT-02 | pasa | `test_SP8B20_copiar_pegar_y_limpiar` | «Copiar fórmula» copia la entera; «Pegar» la sustituye; «Limpiar» la vacía; Ctrl+Z deshace cada cosa. |
| S-P8B21 | REQ-EDT-02 | pasa | `test_SP8B21_ctrl_c_y_ctrl_v_conservan_su_conducta` | Ctrl+C copia el bloque elegido; Ctrl+V lo pega en el hueco o el bloque elegido (el botón Pegar sustituye todo). |
| S-P8B22 | REQ-EDT-02 | pasa | `test_SP8B22_clic_en_el_catalogo_inserta` | en 2.0.1 pulsar una ficha del catálogo la pone en el área vacía, rellena huecos pendientes si existen, o la añade |
| S-P8B23 | REQ-EDT-02 | pasa | `test_SP8B23_modificadores_desde_la_banda_en_el_orden_en_que_se_pulsan` | `aplicar_modificador("no")` sin selección deja «NOT ?»; la variable pulsada después la rellena; sobre una ficha elegida, |
| S-P8B24 | REQ-EDT-02 | pasa | `test_SP8B24_constantes_1_y_0_segun_la_decision_del_responsable` | con el lienzo vacío «1» y «0» son la fórmula entera; con huecos rellenan el hueco; sin huecos se añaden |
| S-P8B30 | REQ-EDT-02 | pasa | `test_SP8B30_aviso_al_arrastrar_fuera_y_el_bloque_se_quita` | mientras se arrastra un bloque del área, el pie avisa (ERROR_FONDO) de que soltarlo fuera lo quita y el borde se pone |
| S-P8B40 | REQ-EDT-02 | pasa | `test_SP8B40_modo_valor_con_capsulas_y_banda_numerica` | en 2.0.1 el programador de un valor lleva el catálogo plano de variables numéricas (`catalogo`), una cinta con `( … )` y |
| S-P8B41 | REQ-EDT-02 | pasa | `test_SP8B41_el_texto_guardado_no_cambia` | el texto que escribe el formulador es el de siempre (el arreglo es de aspecto): una fórmula con todas las clases de |
| S-P8B42 | REQ-EDT-02 | pasa | `test_SP8B42_conectores_clicables_y_multiseleccion_ctrl_clic` | clic en «· Y» o «+ O» alterna el conector; Ctrl+clic selecciona varios bloques para aplicarles |
| S-P8B50 | REQ-EDT-09 | pasa | `test_SP8B50_ningun_boton_del_formulador_con_el_texto_recortado` | en la ventana de Propiedades a 1366×768 y a 1920×1080, todos los botones y rótulos del formulador (banda, herramientas |
| S-P8B51 |  | pasa | `test_SP8B51_flanco_en_temporizador_rechazado_sin_mutar` | soltar, insertar, envolver o aplicar un flanco en la base de un temporizador se rechaza con el aviso exacto. |
| S-P8B52 |  | pasa | `test_SP8B52_comparador_fijo_decimales_y_legado_solo_lectura` | entero/decimal validado con coma en pantalla, sin Fórmula izq., y complejos heredados en solo lectura. |
| S-P8C01 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP8C01_titulos_exactos_de_las_acciones` | el título de la ventana dice el tipo de acción: al activar, al desactivar, condicionada y por evento. |
| S-P8C02 | REQ-EDT-02 | pasa | `test_SP8C02_titulo_de_la_limitada_heredada` | una acción limitada (de ficheros antiguos) se titula «Acción limitada». |
| S-P8C03 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP8C03_la_fila_variable_asigna_valor_esta_en_una_fila_y_el_elegido_va_relleno` | en 2.0.1 la variable vive en la subcabecera y `Asignación [var] := [1 | 0]` en una fila centrada |
| S-P8C03b | REQ-EDT-02 | pasa | `test_SP8C03b_sin_valor_ninguna_ficha_marcada_y_al_pulsar_se_guarda_y_se_ve` | con variable booleana y valor sin elegir, ni el «1» ni el «0» aparecen marcados (lo que se ve es lo que hay, y la frase |
| S-P8C04 | REQ-EDT-02 | pasa | `test_SP8C04_sin_variable_1_y_0_desactivados` | sin variable, `? :=` con 1 y 0 desactivados. |
| S-P8C05 | REQ-EDT-02 | pasa | `test_SP8C05_con_variable_numerica_el_valor_se_arma_en_la_misma_tarjeta` | con una variable numérica, el valor se arma con el formulador de la misma tarjeta, bajo la fila; no hay un segundo cuadro |
| S-P8C10 | REQ-EDT-02 | pasa | `test_SP8C10_un_solo_formulador_a_la_vez_y_la_ventana_no_cambia_de_tamano` | Evento | Acción: conmutador único en la subcabecera; una vista cada vez y sin cambiar de tamaño. |
| S-P8C11 | REQ-EDT-02 | pasa | `test_SP8C11_la_condicionada_dice_condicion` | en 2.0.1 la condicionada muestra «Condición» y «Activa variable:» en la misma pantalla sin conmutador; |
| S-P8C12 | REQ-EDT-02 | pasa | `test_SP8C12_clic_en_la_marca_o_en_la_caja_de_la_franja_cambia_de_parte` | un clic en la marca de la vista previa elige la condición o el evento; en la caja, la acción. La parte que no se edita va en gris. |
| S-P8C13 | REQ-EDT-02 | pasa | `test_SP8C13_el_conmutador_no_lleva_punto_de_aviso` | el conmutador Evento/Acción no pinta punto de aviso aunque falte el evento o la variable: la vista previa ya enseña «?». |
| S-P8C14 | REQ-EDT-02 | pasa | `test_SP8C14_esc_e_intro_funcionan_en_las_dos_pestanas` | Esc cierra la ventana sin guardar y Intro la cierra guardando, tanto con la condición como con la acción a la vista. |
| S-P8C15 | REQ-EDT-02 | pasa | `test_SP8C15_el_foco_pasa_a_la_parte_elegida` | al conmutar, el foco pasa al panel de la parte elegida (`panel_booleano` en memorizada booleana o `prog.lienzo`). |
| S-P8C16 | REQ-EDT-02 | pasa | `test_SP8C16_sin_lateral` | la vista previa va siempre en franja (ya no existe el reparto lateral provisional). |
| S-P8C20 | REQ-EDT-02, REQ-UX-01 | pasa | `test_SP8C20_doble_clic_en_la_marca_abre_la_condicion_y_en_la_caja_la_accion` | en acción por evento, doble clic en la marca abre «Evento» y en la caja abre «Acción»; |
| S-P8C30 | REQ-EDT-02 | pasa | `test_SP8C30_menu_agrupado_con_tipo_corto_donde_varia` | el menú de la variable agrupa en Salidas y Memorias, con la barra de origen y el tipo solo donde varía. |
| S-P8C31 | REQ-EDT-09 | pasa | `test_SP8C31_el_lienzo_usa_el_mismo_menu_y_solo_booleanas` | el desplegable sobre la acción continua usa la misma lista (delegado y vista) y solo ofrece booleanas. |
| S-P8C32 |  | pasa | `test_SP8C32_desplegable_sin_filtro_visual` | el desplegable activa el filtro con más de 10 variables. |
| S-P8C33 |  | pasa | `test_SP8C33_rotulo_filtro_combomenu_no_se_muestra` | con más de `UMBRAL_FILTRO` variables aparece el rótulo «Filtrar…». |
| S-P8C40 | REQ-EDT-02 | pasa | `test_SP8C40_falta_un_hueco_en_gris_con_huecos_resaltados` | una fórmula con huecos dice «Falta 1 hueco» o «Faltan N huecos» en gris y remarca los huecos del área; el rojo |
| S-P8C41 | REQ-EDT-02 | pasa | `test_SP8C41_un_error_real_sigue_en_rojo` | lo que no es un hueco (una sintaxis rota) sigue en rojo. |
| S-P8C50 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SP8C50_ver_etiquetas_deriva_de_labelVisible_y_se_deshace_de_una_vez` | «Etiquetas de transiciones» (Ver) se marca si todas las transiciones dibujan su etiqueta; cambiarla es una sola |
| S-P8C51 | REQ-EDT-02 | pasa | `test_SP8C51_la_transicion_nueva_nace_como_estan_las_demas` | con las etiquetas a la vista, la transición nueva nace visible; con alguna oculta, o sin ninguna, nace oculta; todo en la misma |
| S-P8C52 | REQ-EDT-02 | pasa | `test_SP8C52_sin_transiciones_la_opcion_esta_desactivada` | sin transiciones no hay estado que marcar: la opción de Ver se desactiva y la primera transición nace oculta. |
| S-P8C53 | REQ-EDT-02 | pasa | `test_SP8C53_la_ventana_ya_no_tiene_mostrar_etiqueta` | «Mostrar etiqueta» sale de la ventana de la transición (lo reemplaza «Etiquetas de transiciones» de Ver). |
| S-P8F01 | REQ-EDT-02 | pasa | `test_SP8F01_corpus_completo` | el corpus son las 467 fórmulas de los .grafnet de pruebas y los ejemplos (si cambia, se revisa). |
| S-P8F02 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SP8F02_todo_se_analiza_y_conserva_el_significado` | texto -> bloques -> texto da el mismo significado en el núcleo, en todas. |
| S-P8F03 | REQ-EDT-02 | pasa | `test_SP8F03_idempotente_y_normalizaciones_conocidas` | escribir dos veces da lo mismo que escribir una; solo cambian las normalizaciones conocidas. |
| S-P8F04 | REQ-EDT-09 | pasa | `test_SP8F04_abrir_no_cambia_lo_guardado` | `poner` muestra el texto guardado como bloques sin emitir `cambiado` (no escribe nada al abrir). |
| S-P8F05 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SP8F05_al_azar_con_semilla_fija` | 10 000 fórmulas al azar (Y, O, NOT, flancos, grupos, retardos, comparaciones, constantes, |
| S-P8M01 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SP8M01_las_seis_combinaciones_sobre_una_variable` | NOT, ↑ y ↓ en los dos órdenes: el orden en que se pulsan es el orden en que se aplican. |
| S-P8M02 | REQ-EDT-02 | pasa | `test_SP8M02_reaplicar_quita_y_el_otro_flanco_cambia` | NOT y el flanco, pulsados otra vez, se quitan; ↑ sobre una ficha con ↓ cambia el flanco sin tocar NOT. |
| S-P8M03 | REQ-EDT-02 | pasa | `test_SP8M03_sobre_un_grupo_y_un_retardo` | sobre un «y», un grupo o un retardo se obtiene el texto de siempre (NOT (a AND b), ↑(3s/a)…). |
| S-P8M04 | REQ-EDT-02 | pasa | `test_SP8M04_dentro_de_otro_bloque_y_la_ruta_se_conserva` | el modificador se aplica a la ficha de una ruta interior; sobre la ficha o sobre cualquier eslabón de su |
| S-P8M05 | REQ-EDT-02 | pasa | `test_SP8M05_cadena_modificadores` | la cadena sube mientras el padre sea no, ↑ o ↓; devuelve la ruta del más externo y los modificadores |
| S-P8M06 | REQ-EDT-02 | pasa | `test_SP8M06_hueco_pendiente_con_modificador` | sobre un hueco, el modificador deja un bloque con su hueco («[NOT | pulsa o arrastra variable…]»); al |
| S-P8M07 | REQ-EDT-02 | pasa | `test_SP8M07_no_toca_el_original_ni_acepta_clases_ajenas` | las operaciones devuelven un árbol nuevo; una clase que no es modificador no hace nada. |
| S-P8M10 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SP8M10_envolver_en_grupo_y_en_retardo` | «Envolver ( … )» y «temporizar» sobre un bloque dan el texto de los bloques puestos a mano. |
| S-P8M11 | REQ-EDT-02 | pasa | `test_SP8M11_desenvolver_quita_parentesis_y_retardo` | «Quitar paréntesis» y «Quitar retardo» devuelven el bloque de dentro, y envolver y desenvolver se anulan. |
| S-P8M12 | REQ-EDT-02 | pasa | `test_SP8M12_lo_que_no_se_puede_no_cambia` | desenvolver una ficha o un «y» (varios huecos) y envolver con una clase sin hueco dejan el árbol igual. |
| S-P8M13 | REQ-EDT-02 | pasa | `test_SP8M13_lista_plana_conectores_y_envolver_varios` | `a_lista` y `de_lista` son inversas; `cambiar_conector` alterna Y/O respetando precedencia; |
| S-P8M20 | REQ-EDT-02 | pasa | `test_SP8M20_faltan` | cuenta los huecos que la fórmula escribe como «?»: huecos vacíos y fichas sin nombre. |
| S-P8M21 | REQ-EDT-02 | pasa | `test_SP8M21_coincide_con_los_interrogantes_del_texto` | el número de huecos es el de «?» que escribe `arbol_a_texto`. |
| S-PAG01 | REQ-EDT-11 | pasa | `test_SPAG01_planos_es_pagina_incrustada_sin_editor_modal` | el botón Planos abre una página de la ventana, con lista, lienzo y propiedades. |
| S-PAG02 | REQ-EDT-11, REQ-SIM-03 | pasa | `test_SPAG02_navegar_grafcet_planos_es_y_controles_coherentes` | GRAFCET, Planos y E/S conservan sus botones y bloquean Play/Reiniciar en Planos. |
| S-PAG03 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG03_guardar_aplica_cambios_sin_esperar_el_temporizador` | Ctrl+S incluye los campos recién editados en Planos sin necesitar Aplicar. |
| S-PAG04 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG04_cambio_vista_y_cancelacion_de_nuevo_no_pierden_campos` | salir de Planos aplica los campos y cancelar Nuevo conserva el proyecto. |
| S-PAG05 | REQ-EDT-11 | pasa | `test_SPAG05_lista_de_hojas_aplica_campos_y_refleja_el_original` | las hojas de la izquierda muestran su selección vinculada y guardan sus ajustes por separado. |
| S-PAG06 | REQ-EDT-11 | pasa | `test_SPAG06_zoom_visual_no_cambia_escala_ni_cajetin_y_exporta_limpio` | zoom y selección de colocación afectan solo a la pantalla, sin cambiar el PDF/SVG. |
| S-PAG07 | REQ-EDT-11 | pasa | `test_SPAG07_imprimir_y_exportar_desde_el_plano_actual` | Ctrl+P y la barra imprimen/exportan la hoja seleccionada, sin abrir otro editor. |
| S-PAG08 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG08_cambios_se_aplican_en_memoria_sin_autoguardado_a_archivo` | editar un campo deja el proyecto modificado, pero no guarda archivos automáticamente. |
| S-PAG09 | REQ-EDT-11 | pasa | `test_SPAG09_planos_vacio_hasta_creacion_explicita` | abrir Planos no crea hojas ni añade el dibujo completo por defecto. |
| S-PAG10 | REQ-EDT-11 | pasa | `test_SPAG10_traer_seleccion_explicita_confirmar_y_cancelar` | Traer vuelve al editor y solo incluye los elementos seleccionados al confirmar. |
| S-PAG11 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG11_varios_planos_hojas_y_dibujos_persisten` | cada plano conserva varias hojas y cada hoja varias selecciones vinculadas. |
| S-PAG12 | REQ-EDT-11 | pasa | `test_SPAG12_tamano_impreso_50_200_no_modifica_original` | cada GRAFCET se escala del 50 al 200 %, conservando los 11,64 mm de referencia al 100 %. |
| S-PAG13 | REQ-EDT-11 | pasa | `test_SPAG13_rueda_sin_ctrl_y_arrastre_central_desplazan_vista` | Ctrl + rueda (zoom) y botón central navegan como en el dibujo principal sin mover lo impreso. |
| S-PAG14 | REQ-EDT-11 | pasa | `test_SPAG14_exportacion_incluye_todas_las_colocaciones` | PDF/SVG contienen todas las selecciones de la hoja sin selección azul ni fondo sepia. |
| S-PAG15 | REQ-EDT-11 | pasa | `test_SPAG15_insertar_sin_sitio_no_cambia_hoja` | una selección que no cabe se rechaza sin insertar parcialmente ni reducirla a escondidas. |
| S-PAG16 | REQ-EDT-11 | pasa | `test_SPAG16_enviar_a_hoja_existente_y_escalas_independientes` | Enviar a plano permite elegir una hoja existente y conserva el tamaño de sus otras selecciones. |
| S-PAG17 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG17_orden_herramientas_y_tamanos` | pestañas antes de herramientas propias, sin botones generales duplicados. |
| S-PAG18 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG18_importar_real_pdf_dxf_svg_y_reabrir_sin_original` | la acción visible importa formatos externos y los incorpora al archivo. |
| S-PAG19 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG19_cancelacion_error_y_pdf_cancelado_no_cambian_hoja` | cancelar importación o fallar no modifica presentación ni historial. |
| S-PAG20 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG20_texto_en_hoja_propiedades_mover_eliminar_historial` | un clic coloca texto libre; propiedades, arrastre y borrado se deshacen. |
| S-PAG21 | REQ-EDT-11 | pasa | `test_SPAG21_edicion_interna_zona_y_textos_libres` | textos importados y zona se editan en la hoja como textos libres, sin enlaces a campos. |
| S-PAG22 | REQ-EDT-11 | pasa | `test_SPAG22_plantilla_libre_campos_contextuales_y_exportacion` | sin campos extensos; textos usan el mismo dibujo en PDF/SVG/impresión. |
| S-PAG23 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG23_migracion_nombres_repetidos_sin_perdida` | la lista única reúne hojas con nombres iguales de planes distintos sin descartarlas. |
| S-PAG24 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG24_colocacion_grafcet_deshacer_sin_reaplicar_valor_viejo` | Ctrl+Z/Y en Planos restaura tamaño y posición, sin reescribir el estado deshecho. |
| S-PAG25 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG25_propiedades_texto_sin_recortes_y_cajetin_sin_franja` | propiedades utilizables a 1000×600 y franja extra ausente solo de la plantilla propia. |
| S-PAG26 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG26_traer_solo_selecciona_y_restaura_paneles` | Traer oculta herramientas y paneles, solo selecciona y restaura al cancelar. |
| S-PAG27 | REQ-EDT-11 | pasa | `test_SPAG27_texto_heredado_libre_y_edicion_marcada` | un texto antes automático se escribe libremente, sin selector de campos ni botones de diálogo. |
| S-PAG28 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG28_rotulos_antiguos_y_margen_fijo` | elimina rótulos auxiliares propios heredados y bloquea la edición de márgenes. |
| S-PAG29 | REQ-EDT-11 | pasa | `test_SPAG29_mtext_dxf_respetan_banda_y_altura_visible` | MTEXT superior/centrado usa las letras visibles, no el interlineado de Qt; no corta el marco. |
| S-PAG30 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG30_enviar_al_final_del_menu_con_separador` | Enviar a plano es la última sección del menú contextual real. |
| S-PAG31 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG31_marco_completo_sin_invadir_cajetin_con_raton` | se puede colocar a la izquierda del cajetín, pero no encima, y deshacer el arrastre. |
| S-PAG32 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG32_miniaturas_todas_zoom_y_anadir_al_final` | todas las hojas tienen miniatura, independiente del zoom; botón y nuevas hojas al final. |
| S-PAG33 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG33_dxf_antiguo_recupera_interior_completo_sin_tocar_zona_manual` | DXF ya incorporado recupera marco/cajetín desde sus líneas; una zona manual se conserva. |
| S-PAG34 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG34_suprimir_colocacion_deshacer_y_texto_no_borran_original` | Supr elimina solo el GRAFCET seleccionado de la hoja en una transacción reversible. |
| S-PAG35 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG35_rotulos_completos_boton_separado_y_flecha_incorporada` | títulos de hojas completos, botones con contraste y flecha sin borde nativo superpuesto. |
| S-PAG36 | REQ-EDT-11 | pasa | `test_SPAG36_exportar_propone_plano_y_conserva_hoja_actual` | PDF/SVG se proponen como plano, sin cambiar formatos ni la hoja que se exporta. |
| S-PAG37 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPAG37_cambiar_ejemplos_y_reabrir_mismos_ids_no_bloquea_planos` | el editor de hojas de la fuente anterior no escribe ni dibuja sobre el nuevo proyecto. |
| S-PAG38 | REQ-EDT-11, REQ-JER-05 | pasa | `test_SPAG38_jerarquias_solo_se_llevan_si_se_seleccionan` | Planos usa la selección exacta; Copiar conserva su ampliación jerárquica habitual. |
| S-PAG39 | REQ-DAT-02, REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG39_menu_hojas_reordena_deshace_y_guarda_orden` | menú contextual real para subir/bajar hojas; orden y datos reversibles. |
| S-PAG40 | REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPAG40_suprimir_hojas_menu_teclado_y_ultima_con_deshacer` | Supr y menú eliminan la hoja completa, sin tocar el modelo, y se deshacen. |
| S-PAG41 | REQ-EDT-01, REQ-EDT-11 | pasa | `test_SPAG41_tarjetas_no_recortan_rotulos_con_varias_hojas_y_fuente_grande` | tarjeta completa a distintos tamaños/fuentes; lateral desplazable y Añadir al final. |
| S-PAG42 | REQ-EDT-11, REQ-JER-05 | pasa | `test_SPAG42_traer_cadena_ctrl_quita_y_shift_suma_sin_hijas` | clic elige cadena propia, Ctrl ajusta elementos y Mayús suma la hija solo expresamente. |
| S-PAL01 | REQ-EDT-02 | pasa | `test_SPAL01_icono_y_arrastre_comparten_dibujo_y_pixeles` | las trece fichas usan la misma función y la misma imagen en lista y arrastre, solo escalada y centrada. |
| S-PAL02 | REQ-EDT-02 | pasa | `test_SPAL02_cajas_de_acciones_y_forzado_tienen_la_altura_de_etapa` | la altura de referencia es 44 en etapas, cinco acciones y forzado, con cajas de acción idénticas. |
| S-PAL03 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SPAL03_solo_transicion_tiene_conectores_y_barra_sin_ramas` | no hay tallos en etapas ni enlaces a acciones; la simultaneidad contiene solo dos trazos. |
| S-PAL04 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SPAL04_g_sobre_el_borde_y_fuente_normal_proporcionada` | la G corta el borde inferior tanto al arrastrar como en el icono, con peso normal. |
| S-PAL07 | REQ-EDT-02, REQ-EDT-03 | pasa | `test_SPAL07_gestos_reales_arrastran_parcial_y_accion_a_su_escala` | pulsar y arrastrar conserva MIME, imagen compartida y punto de colocación con zoom y DPR. |
| S-PAN01 | REQ-EDT-09 | pasa | `test_SPAN01_cabeceras_y_pestanas_fuera_del_dibujo` | cada cabecera pliega y la pestaña nombrada recupera su panel, con menú y ajustes coherentes. |
| S-PAN03 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SPAN03_derecho_amplia_nombre_y_pliega_antes_de_comprimir_tabla` | solo Nombre absorbe el ancho extra; bajar del mínimo pliega y restaura el tamaño útil anterior. |
| S-PAN06 | REQ-EDT-09 | pasa | `test_SPAN06_editor_compacto_util_a_1000_y_categorias_accesibles` | los controles de la flotante y la banda de sus categorías caben a 1000×600 (E8: cuatro categorías, sin pestañas). |
| S-PAN07 | REQ-EDT-09 | pasa | `test_SPAN07_preferencias_de_plegado_se_recuperan_en_otra_ventana` | se recuerda el plegado de Variables. |
| S-PAN08 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SPAN08_simulacion_y_edicion_conservan_paneles_y_nombres_de_pestanas` | Play y Pausa conservan Variables, Simulación y Traza. |
| S-PAN10 | REQ-EDT-09 | pasa | `test_SPAN10_pestanas_plegadas_sin_hueco_al_volver_de_es` | cambiar de pantalla en E/S no reserva el ancho del contenido plegado. |
| S-PAN11 | REQ-EDT-09 | pasa | `test_SPAN11_ancho_elegido_se_conserva_tras_es_y_redimensionar` | el lateral abierto conserva el ancho elegido sin absorber el dibujo al volver de E/S. |
| S-PAR01 | REQ-EXP-01 | pasa | `test_SPAR01_los_hijos_derechos_no_asociativos_llevan_parentesis_y_los_demas_no` | `a − (b + c)`, `a / (b · c)` y `a · (b / c)` se dibujan con paréntesis; `a − b + c`, `(a + b) − c`, `a · (b + c)` y los asociativos, como siempre. |
| S-PAR02 | REQ-EXP-01 | pasa | `test_SPAR02_lo_dibujado_vuelve_a_dar_el_mismo_significado` | el texto dibujado de una fórmula aritmética, tecleado de nuevo, da el mismo árbol (ida y vuelta por el texto). |
| S-PAR03 | REQ-TMP-03 | pasa | `test_SPAR03_la_base_de_un_retardo_lleva_parentesis_si_no_es_un_operando_simple` | `3s/(p + q)` se dibuja con paréntesis; una variable, una etapa, un flanco o una negación de un operando simple, sin ellos. |
| S-PAR04 | REQ-TMP-03 | pasa | `test_SPAR04_un_retardo_dibujado_vuelve_a_dar_el_mismo_significado` | el texto dibujado de un retardo sobre una base compuesta, tecleado de nuevo, da el mismo árbol. |
| S-PEX01 |  | pasa | `test_SPEX01_fecha_de_instalacion_con_sys_executable_inexistente` | la fecha sale del ejecutable real (sys.argv[0]) y no falla. |
| S-PEX02 |  | pasa | `test_SPEX02_sin_ningun_ejecutable_localizable_no_falla` |  |
| S-PF101 | REQ-EDT-02 | pasa | `test_SPF101_modal_bloquea_dibujo_y_barras_y_cierra` | modal de la principal, fondo sin interacción; Esc y cruz cierran. |
| S-PF102 | REQ-EDT-09 | pasa | `test_SPF102_transicion_alto_limitado_y_lupa_igual` | el editor ajusta su alto al catálogo sin scroll sobrante (E12), centrado y con lupa de ancho completo. |
| S-PF103 | REQ-EDT-02 | pasa | `test_SPF103_sin_variable_fichas_deshabilitadas_y_numerica_solo_con_tipo` | sin variable, 1/0 inertes; numérica solo después de elegirla, abajo y flotante. |
| S-PF104 | REQ-EDT-02 | pasa | `test_SPF104_selector_mide_opciones_y_elide_con_ayuda` | caja y lista iguales si caben; tope y ayuda para nombre largo. |
| S-PF105 | REQ-EDT-02, REQ-JER-07 | pasa | `test_SPF105_macro_renombra_entrada_salida_expansion_y_deshace` | etiqueta editable, arrastre de E/S y expansión; un único deshacer. |
| S-PF106 | REQ-JER-07 | pasa | `test_SPF106_macro_choque_atomico_y_nombres_antiguos` | colisión rechazada sin cambios ni historial; nombres antiguos conservados. |
| S-PF107 | REQ-EDT-09 | pasa | `test_SPF107_senales_sin_lineas_y_colores_compartidos` | resaltado suave en la lupa solo sobre la parte activa (sin capa de líneas ni barra lateral en el panel plano 2.0.1). |
| S-PF108 | REQ-EDT-02 | pasa | `test_SPF108_ayudas_sin_descripciones_de_forma_ni_propiedades` | instrucciones directas, sin alternativas ni descripciones visuales redundantes. |
| S-PF109 | REQ-EDT-02 | pasa | `test_SPF109_ocultar_principal_cierra_modal_y_mover_la_recoloca` | la modal sigue a su propietaria y no queda huérfana al ocultarla. |
| S-PF110 | REQ-EDT-09 | pasa | `test_SPF110_auditoria_de_las_raices_modales_sin_excepciones_nuevas` | las mismas reglas de auditoría también se aplican a la raíz modal nativa. |
| S-PFL02 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SPFL02_doble_clic_en_etapa_abre_ventana_unida` | doble clic en una etapa (flotante): una ventana centrada, sin línea de puntos (un solo panel). |
| S-PFL03 | REQ-EDT-02 | pasa | `test_SPFL03_doble_clic_en_transicion_abre_ventana_unida` | doble clic en una transición (flotante): ventana con la receptividad (programador por bloques), |
| S-PFL04 | REQ-EDT-02 | pasa | `test_SPFL04_centrada_al_redimensionar_y_sin_fijar` | una ventana centrada al redimensionar, sin botones Fijar visibles. |
| S-PFL05 | REQ-EDT-09 | pasa | `test_SPFL05_lupa_real_sin_marcas_y_con_tope` | la lupa renderiza la escena real, con tope 125 %, sin modificar la selección. |
| S-PFL06 | REQ-EDT-09 | pasa | `test_SPFL06_zoom_desplazamiento_y_movimiento_no_recolocan` | zoom, desplazamiento y movimiento mantienen fija la ventana. |
| S-PFL07 | REQ-EDT-02 | pasa | `test_SPFL07_condicionada_dos_paneles` | una acción condicionada muestra «Condición» y «Activa variable» en la misma pantalla (2.0.1), |
| S-PFL08 | REQ-EDT-02 | pasa | `test_SPFL08_evento_dos_paneles` | una acción por evento abre paneles «Evento» y «Acción» (con el valor), sin solaparse. |
| S-PFL09 | REQ-EDT-02 | pasa | `test_SPFL09_fijar_y_cerrar` | un cambio programático de selección actualiza el estado fijado; «✕» cierra. |
| S-PFL10 |  | pasa | `test_SPFL10_continua_abre_ventana_propiedades` | el doble clic en una acción continua abre Propiedades · Acción continua con vista previa centrada y desplegable común. |
| S-PFL11 |  | pasa | `test_SPFL11_continua_abierta_muestra_accion_continua` | abrir Propiedades sobre una acción continua muestra «Propiedades · Acción continua». |
| S-PFL14 | REQ-EDT-02 | pasa | `test_SPFL14_ampliar_ya_no_existe` | el botón «Ampliar» y su ventana flotante han desaparecido del programador y de Propiedades. |
| S-PFL15 | REQ-EDT-02 | pasa | `test_SPFL15_volver_a_abajo_y_simular_esconden_las_ventanas` | pasar a «abajo» esconde las ventanas y abre la barra; al simular no queda ninguna ventana |
| S-PFL16 | REQ-EDT-02 | pasa | `test_SPFL16_maquetacion_tres_tamanos` | M1, M2, C1 y C2 sin excepciones nuevas en las tres resoluciones. |
| S-PFL17 | REQ-EDT-09 | pasa | `test_SPFL17_flechas_completas_al_activar_y_desactivar` | el recorte incluye la punta de ambas flechas, también en una acción suelta. |
| S-PFL18 | REQ-EDT-02 | pasa | `test_SPFL18_media_pantalla_prioriza_formulador` | a media pantalla usa el área de la aplicación y reserva el ancho al formulador. |
| S-PFL19 | REQ-EDT-02 | pasa | `test_SPFL19_cambiar_de_pagina_oculta_y_restaurar_recupera` | la ventana no invade PLANOS al dejar el dibujo, aunque sea hija de la aplicación. |
| S-PFL20 | REQ-EDT-02 | pasa | `test_SPFL20_valor_booleano_entero_sin_desplazar` | las fichas 1/0 quedan visibles, sin desplazarse bajo el selector de variable. |
| S-PFL21 | REQ-EDT-02 | pasa | `test_SPFL21_formulador_mas_bajo_y_con_dibujo_alrededor` | en 2.0.1 el editor usa altura estable (`_marco_ventana() + 332`) sin arrinconar la ventana contra los bordes. |
| S-PFL22 | REQ-EDT-02 | pasa | `test_SPFL22_panel_inferior_completo_en_acciones_sueltas` | reserva altura para campos y fórmula sin barras de desplazamiento evitables. |
| S-PFL23 | REQ-EDT-02 | pasa | `test_SPFL23_margenes_de_la_ventana_y_cabecera` | en 2.0.1 el cuerpo es edge-to-edge dentro del marco de la ventana (borde + MARCO), la cabecera blanca |
| S-PFL24 | REQ-EDT-02 | pasa | `test_SPFL24_tarjetas_iguales_con_margen_interior_y_titulo_dentro` | en 2.0.1 `PanelInterior` es un contenedor plano blanco edge-to-edge (sin tarjeta gris ni fila de título interior); |
| S-PFL25 | REQ-EDT-09 | pasa | `test_SPFL25_lupa_con_marco_hueco_y_senales_de_tarjeta` | en 2.0.1 la lupa es una franja plana blanca edge-to-edge con filete inferior `#cdd6e0`, sin tarjeta redondeada |
| S-PFL26 | REQ-EDT-02 | pasa | `test_SPFL26_ningun_texto_recortado` | el texto de cada etiqueta y botón visible cabe en su ancho, o acaba en «…» con ayuda emergente. |
| S-PFL27 | REQ-EDT-09 | pasa | `test_SPFL27_lupa_solo_dibuja_el_elemento_seleccionado` | la lupa recorta el dibujo a la caja de la acción, su marca y, si es la primera unida a la etapa, |
| S-PFL28 | REQ-EDT-09 | pasa | `test_SPFL28_senales_de_condicion_y_accion_coinciden_con_sus_partes` | cada resaltado de la lupa corresponde al rectángulo real y al color de la parte activa (sin velo gris en la inactiva). |
| S-PFL29 | REQ-EDT-02 | pasa | `test_SPFL29_flotante_sin_formula_ni_aviso_ni_frase_y_la_barra_igual` | en la ventana flotante no hay fila «Fórmula», ni aviso de «correcta», ni la frase de la acción; en la barra inferior |
| S-PFL30 | REQ-EDT-02 | pasa | `test_SPFL30_error_de_formula_una_linea_roja_y_papelera_que_borra` | con la fórmula errónea sale una línea roja de una línea bajo el área de bloques; la papelera, junto a las categorías, |
| S-PFL31 | REQ-EDT-02 | pasa | `test_SPFL31_area_de_bloques_alta_y_sin_desplazamiento_evitable` | con la altura estable de editor de 2.0.1 (`_marco_ventana() + 332`), el catálogo muestra al menos 6 fichas de |
| S-PFL32 | REQ-EDT-09 | pasa | `test_SPFL32_sin_lineas_y_senales_solo_con_dos_paneles` | no hay líneas; la señal de la parte activa solo aparece con condición o evento. |
| S-PFL33 | REQ-EDT-09 | pasa | `test_SPFL33_lupa_de_transicion_y_etapa_sin_trozos_vecinos` | la lupa de una transición dibuja su símbolo y su texto. La de una etapa conserva la caja y sus muñones. |
| S-PFL34 | REQ-EDT-02 | pasa | `test_SPFL34_esc_cierra_la_ventana` | con la ventana abierta, Esc la cierra, con el foco en ella o en el dibujo (sin deseleccionar); con un desplegable |
| S-PFL35 | REQ-EDT-02 | pasa | `test_SPFL35_grupos_plegables_en_propiedades` | clic y Espacio pliegan Variables, y el estado se recuerda al reabrir. |
| S-PKG | REQ-ALC-02, REQ-CR-02 | pasa | `test_SPKG_paquete_de_transferencia_intacto` | parte automatizable de R-02 (doce Markdown, huellas de la versión implementada). |
| S-PLT01 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPLT01_dxf_entidades_bloques_unidades_textos_y_campos` | DXF en mm/pulgadas conserva geometría, atributos, tildes, alineación y transformaciones. |
| S-PLT02 | REQ-EDT-11 | pasa | `test_SPLT02_sugerencias_no_enlazan_sin_aceptacion` | HOJA se propone y permanece fija hasta aceptar expresamente el enlace. |
| S-PLT03 | REQ-EDT-11 | pasa | `test_SPLT03_pdf_a4_a3_fondo_300ppp_sin_textos_y_giro` | PDF conserva mm, extrae textos editables y deja un fondo PNG sin duplicarlos. |
| S-PLT04 | REQ-EDT-11 | pasa | `test_SPLT04_pdf_pagina_elegida_y_textos_en_trazos_avisados` | elegir otra página respeta su contenido; los textos en trazos se conservan y se avisan. |
| S-PLT05 | REQ-DAT-02, REQ-EDT-05, REQ-EDT-11 | pasa | `test_SPLT05_guardar_abrir_sin_original_ni_importadores_y_deshacer` | plantilla autónoma en .grafnet y una operación reversible sin tocar modelo. |
| S-PLT06 | REQ-EDT-11 | pasa | `test_SPLT06_exportaciones_contienen_fondo_y_texto_editado_con_zona` | PDF/SVG y mosaico reutilizan fondo, campos editados y zona útil sin invadir el cajetín. |
| S-PLT07 | REQ-EDT-11 | pasa | `test_SPLT07_svg_autonomo_tamano_real_y_personalizado` | SVG autónomo se usa de fondo sin campos y conserva sus medidas físicas. |
| S-PLT08 | REQ-EDT-11 | pasa | `test_SPLT08_editor_textos_mover_borrar_anadir_y_marcar_zona` | edición real de contenido, posición, tamaño, giro y zona; cancelar conserva el original. |
| S-PLT09 | REQ-EDT-11 | pasa | `test_SPLT09_importar_invalido_y_cancelar_no_cambian_lamina` | errores, DWG y cancelación dejan formato, plantilla y campos intactos. |
| S-PLT10 | REQ-EDT-11 | pasa | `test_SPLT10_pdf_cifrado_invalido_y_vacio_rechazados` | cifrado, archivo no válido y página vacía dan avisos claros antes de importar. |
| S-PLT11 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPLT11_validacion_de_primitivas_y_limites_de_zona` | no se aceptan coordenadas, primitivas o zonas corruptas. |
| S-PLT12 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_SPLT12_importacion_aceptada_se_guarda_con_campos_y_mismo_modelo` | aceptar la importación permite aplicar y guardar la plantilla desde Lámina. |
| S-PLT13 | REQ-EDT-11 | pasa | `test_SPLT13_dxf_sin_unidades_y_caja_no_iso` | sin INSUNITS se usan mm y un marco no ISO conserva su caja propia. |
| S-PLT14 | REQ-EDT-11 | pasa | `test_SPLT14_pdf_texto_en_formulario_anidado_se_extrae_y_quita` | los textos dentro de Form XObjects también son editables y desaparecen del fondo. |
| S-PLT15 | REQ-EDT-11 | pasa | `test_SPLT15_zona_automatica_usa_marco_interior_y_no_cuadricula` | con doble marco, la zona útil empieza dentro del marco interior, fuera de la cuadrícula. |
| S-PLT16 | REQ-EDT-11 | pasa | `test_SPLT16_escala_fija_por_defecto_etapas_de_1164_mm` | decisión del responsable, etapa de 44 unidades a unos 11,64 mm por defecto, sin ajuste automático. |
| S-PLT17 | REQ-EDT-11 | pasa | `test_SPLT17_textos_fit_aligned_respetan_anclas_y_altura` | TEXT FIT y ALIGNED conservan el ancho entre anclas; ALIGNED escala también la altura. |
| S-POP01 | REQ-EDT-02 | pasa | `test_SPOP01_sin_ajuste_solo_propiedades_flotantes` | solo hay un panel de propiedades, alojado por el gestor flotante. |
| S-POP02 | REQ-EDT-02 | pasa | `test_SPOP02_ajuste_antiguo_no_reintroduce_abajo` | los ajustes antiguos se ignoran sin migraciones ni avisos. |
| S-POP03 | REQ-EDT-02 | pasa | `test_SPOP03_sin_submenu_de_modo_en_ver` | Ver no ofrece el selector de modos retirado. |
| S-POP04 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SPOP04_sin_fijar_y_con_traza` | se retira Fijar y se conserva el contenido de traza. |
| S-PRP01 | REQ-DAT-02 | pasa | `test_SPRP01_info_sellada_con_autor_fechas_y_versiones` | cada guardado escribe `_grafnet/info.json` sellado con los cinco campos. |
| S-PRP02 | REQ-DAT-02 | pasa | `test_SPRP02_creado_se_conserva_y_modificado_cambia` | entre guardados, creado y version_creacion se conservan; modificado y version_guardado se actualizan. |
| S-PRP03 | REQ-DAT-02 | pasa | `test_SPRP03_archivo_anterior_sin_info_abre_y_no_inventa_creacion` | un archivo sin info.json abre igual; al guardarlo no se inventan creado ni version_creacion. |
| S-PRP04 | REQ-DAT-02 | pasa | `test_SPRP04_info_manipulado_sin_resellar_abre_sin_firma` | info.json está cubierto por el sello: cambiarlo sin resellar no rechaza el archivo, que abre sin firma. |
| S-PRP05 | REQ-DAT-02 | pasa | `test_SPRP05_info_mal_formado_con_sello_valido_se_ignora` | un info.json con tipos o tamaño incorrectos no rechaza el archivo: datos desconocidos. |
| S-PRP06 | REQ-DAT-02 | pasa | `test_SPRP06_huella_cambia_con_el_contenido_y_no_con_la_clave` | la huella (sin clave) identifica el contenido sellado. |
| S-PRP07 | REQ-NOR-02 | pasa | `test_SPRP07_version_del_programa_y_manifiesto_no_divergen` | escritorio.VERSION, APP_VERSION y appVersion del manifiesto son la misma. |
| S-PRP20 | REQ-DAT-02 | pasa | `test_SPRP20_proyecto_nuevo_se_sellara_al_guardar_y_toma_el_usuario_como_autor` | sin guardar no hay sello ni fechas; el autor por defecto es el usuario del sistema. |
| S-PRP21 | REQ-DAT-02 | pasa | `test_SPRP21_cambiar_el_autor_marca_modificado_lo_guarda_y_lo_recuerda` | el autor cambia en el diálogo, marca el asterisco y viaja en info.json. |
| S-PRP22 | REQ-DAT-02 | pasa | `test_SPRP22_proyecto_guardado_muestra_sello_algoritmo_huella_y_programa` | el diálogo informa del sello vigente, la huella agrupada y el programa, sin clave. |
| S-PRP23 | REQ-DAT-02 | pasa | `test_SPRP23_archivo_anterior_muestra_desconocida` | un archivo sin info.json abre y el diálogo dice «desconocida (archivo anterior a la 1.0)». |
| S-PUL01 | REQ-EDT-07, REQ-SIM-03 | pasa | `test_SPUL01_el_nombre_entero_sale_en_la_ayuda_de_cada_lugar_donde_se_recorta` | la tabla de variables, las listas del panel de E/S, las tablas de la simulación y las fichas |
| S-PUL01 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SPUL01_presionar_y_soltar_producen_dos_cambios_y_evoluciones` | el pulsador da 1 al presionar y 0 al soltar, procesando ambas evoluciones. |
| S-PUL02 | REQ-EDT-02 | pasa | `test_SPUL02_el_boton_derecho_en_un_enlace_muestra_o_quita_la_flecha` | «Mostrar flecha» si el enlace no la lleva y «Quitar flecha» si la lleva (solo la que cambia el estado); |
| S-PUL02 | REQ-SIM-02 | pasa | `test_SPUL02_ctrl_enclava_y_otro_clic_libera_sin_perder_otras_entradas` | Ctrl+clic mantiene varias entradas y permite pulsar otras; el siguiente clic libera. |
| S-PUL03 | REQ-EDT-02 | pasa | `test_SPUL03_los_tramos_de_un_enlace_de_transicion_girada_se_mueven_y_se_deshacen` | el enlace de una transición girada tiene tiradores; arrastrar uno corre ese tramo (route.tramos, relativo |
| S-PUL03 | REQ-DAT-01, REQ-SIM-02 | pasa | `test_SPUL03_menu_cambia_tipo_y_lo_recuerda_sin_guardarlo` | el tipo de entrada se cambia en menú y dura la sesión sin entrar en los documentos. |
| S-PUL04 | REQ-EDT-02 | pasa | `test_SPUL04_una_accion_suelta_con_un_valor_valido_no_deja_el_aviso_de_antes` | armar «Q + 1» con bloques en una acción suelta pasa por textos a medias (avisa) y, al quedar válido, el aviso |
| S-PUL04 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SPUL04_conexion_externa_no_admite_cambios_manuales` | las entradas conectadas siguen perteneciendo exclusivamente a la conexión. |
| S-PUL05 | REQ-EDT-02 | pasa | `test_SPUL05_la_formula_de_la_transicion_y_el_valor_de_la_accion_se_ven_con_la_notacion_del_dibujo` | sin «Escribir a mano» en ninguna; el cuadro de la fórmula no se edita y la muestra como el dibujo (↑, ↓, |
| S-PUL05 | REQ-SIM-02 | pasa | `test_SPUL05_soltar_fuera_del_boton_no_deja_entrada_activa` | soltar el pulsador fuera de su rectángulo también devuelve la entrada a 0. |
| S-PUL06 | REQ-SIM-03 | pasa | `test_SPUL06_la_luz_de_la_conexion_va_al_final_de_la_fila_de_las_pestanas` | «E/S externas» va dentro del estuche segmentado junto a GRAFCET / PLANOS (a su derecha y antes del chip de modo), |
| S-PUL06 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SPUL06_soltar_ctrl_libera_todos_los_enclavados_y_conserva_interruptor` | teclado y ratón reales liberan al soltar Ctrl cada pulsador y procesan sus evoluciones. |
| S-PVU01 |  | pasa | `test_SPVU01_catalogo_siempre_visible_banda_y_grupos_en_orden` |  |
| S-PVU02 |  | pasa | `test_SPVU02_grupos_vacios_no_tienen_titulo_ni_ficha` |  |
| S-PVU03 |  | pasa | `test_SPVU03_mensaje_completo_a_la_anchura_minima` |  |
| S-PVU04 |  | pasa | `test_SPVU04_umbral_busqueda_acentos_y_grupos_filtrados` |  |
| S-PVU05 |  | pasa | `test_SPVU05_arrastre_preseleccionado_y_desplegables_por_papel` |  |
| S-PVU06 |  | pasa | `test_SPVU06_programador_numerico_no_cambia` |  |
| S-PVU07 |  | pasa | `test_SPVU07_subtitulos_en_columna_fluido_y_una_fila` |  |
| S-PVU08 |  | pasa | `test_SPVU08_refresco_y_busqueda_por_nombre_visible_de_etapa` |  |
| S-PVU09 |  | pasa | `test_SPVU09_aviso_completo_al_estrechar_la_paleta_horizontal` |  |
| S-PVU10 | REQ-EDT-02 | pasa | `test_SPVU10_subtitulos_con_triangulo_y_clic_que_pliega_y_recuerda` | cada subtítulo es un botón con triángulo del color del papel; un clic pliega o despliega su grupo y se recuerda. |
| S-PVU11 | REQ-EDT-02 | pasa | `test_SPVU11_subtitulos_accesibles_con_teclado` | se llega al subtítulo con Tab y Espacio o Intro lo pliega o lo despliega. |
| S-PVU12 | REQ-EDT-02 | pasa | `test_SPVU12_con_filtro_los_grupos_con_coincidencias_se_ven_y_al_borrarlo_vuelven` | con el filtro escrito, los grupos con coincidencias se muestran desplegados aunque estén plegados; al borrarlo, |
| S-R1 |  | pasa | `test_SR1_resumen_corto_y_detalle_plegado` |  |
| S-R10 |  | pasa | `test_SR10_auditoria_panel_y_ventana_pequena_a_media_pantalla` |  |
| S-R11 |  | pasa | `test_SR11_ctrl_z_en_el_grupo_recupera_las_variables` |  |
| S-R2 |  | pasa | `test_SR2_grupo_solo_ausentes_y_casillas_marcadas_por_defecto` |  |
| S-R3 |  | pasa | `test_SR3_quitar_solo_uniones_conserva_variables` |  |
| S-R4 |  | pasa | `test_SR4_defecto_borra_libres_y_conserva_usada_con_aviso_de_donde` |  |
| S-R5 |  | pasa | `test_SR5_una_operacion_deshacer_y_rehacer_devuelve_todo` |  |
| S-R6 |  | pasa | `test_SR6_boton_del_panel_solo_si_hay_ausentes_y_misma_ventana` |  |
| S-R7 |  | pasa | `test_SR7_solo_quita_las_marcadas_y_reunidas_fuera_del_grupo` |  |
| S-R8 |  | pasa | `test_SR8_auditoria_ventana_a_1366_y_media_pantalla` |  |
| S-R9 |  | pasa | `test_SR9_muchas_ausentes_no_hacen_crecer_el_resumen` |  |
| S-RCT01 | REQ-EDT-09 | pasa | `test_SRCT01_cambiar_el_tamaño_de_la_ventana_no_recentra_y_ancla_al_area_cliente` | al redimensionar conserva zoom y coordenadas respecto al área cliente de la ventana. |
| S-RED01 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SRED01_ninguna_columna_de_las_tablas_de_estado_se_esconde` | «Salidas y variables» lleva siempre sus cuatro columnas (también «Modo») y «Temporizadores» las suyas |
| S-RED01 | REQ-SIM-03 | pasa | `test_SRED01_aviso_no_ejecuta_motor_en_trabajador` | la red notifica; solo el propietario aplica la muestra. |
| S-RED02 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SRED02_panel_derecho_de_270_px_desde_1280` | el panel derecho mide 270 px desde 1280 px de ancho de ventana (Variables, y la simulación lo conserva |
| S-RED02 | REQ-SIM-03 | pasa | `test_SRED02_periodo_nuevo_y_explicito` | periodo inicial de 20 ms sin alterar valores explícitos. |
| S-RED03 | REQ-SIM-03 | pasa | `test_SRED03_cuatro_columnas_a_1366_con_el_panel_de_270` | a 1366×768 las tablas de estado de la simulación llevan sus cuatro columnas con «Modo» y «Estado» a la vista, |
| S-RED03 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SRED03_respuesta_inmediata_sin_tick_periodico` | leer, evolucionar y escribir por respuesta, sin esperar al periodo. |
| S-RED04 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SRED04_siguiente_lectura_y_stop_sin_refresco_periodico` | sondeo autónomo y Stop a cero con el reloj periódico parado. |
| S-RED05 | REQ-TMP-02 | pasa | `test_SRED05_reloj_conserva_fracciones` | callbacks frecuentes conservan el tiempo inferior al milisegundo. |
| S-RED06 | REQ-EDT-09 | pasa | `test_SRED06_pestanas_plegadas_de_32_px` | las pestañas de los paneles plegados miden 32 px (objetivo táctil). |
| S-RED06 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SRED06_periodos_cortos_guardar_y_abrir` | 5 y 10 ms se validan y guardan sin cambiar el valor inicial. |
| S-RED07 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SRED07_las_entradas_se_desplazan_por_dentro_y_dejan_ver_cuatro_filas_de_salidas` | con 6, 10, 14 y 17 entradas de nombre largo, a 1366, 1920 y 960×1040, «Salidas y variables» deja |
| S-RED07 | REQ-SIM-03 | pasa | `test_SRED07_planificacion_con_fracciones_de_milisegundo` | un sondeo de 5 ms usa plazos del reloj de alta resolución. |
| S-RED08 | REQ-EDT-09 | pasa | `test_SRED08_foco_de_teclado_en_planos` | el lienzo de la hoja lleva anillo de foco de teclado como los demás controles, y las áreas de desplazamiento de |
| S-RED08 | REQ-SIM-03 | pasa | `test_SRED08_selector_admite_5_y_10_ms` | el panel admite 5 y 10 ms y conserva esos valores al recargar. |
| S-RED09 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SRED09_el_boton_de_plegar_no_tapa_las_entradas` | el botón de plegar el panel derecho está en una fila de título propia sobre el área que se |
| S-RED09 | REQ-SIM-02, REQ-SIM-03 | pasa | `test_SRED09_intercambio_real_a_5_y_10_ms` | intercambio TCP y cero de Stop con periodos cortos, sin prometer cadencia exacta. |
| S-RED10 |  | pasa | `test_SRED10_nombre_en_titulo_nativo_y_estado_en_pestanas` | nombre en la ventana y modo visible salvo cuando se fusionan las herramientas. |
| S-RED10 | REQ-SIM-03 | pasa | `test_SRED10_desconectar_conserva_vista_es_en_play_y_stop` | desconectar por el botón detiene y pone a cero sin sacar al usuario de E/S. |
| S-RED11 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SRED11_variables_a_un_cuarto_de_pantalla_lleva_una_sola_barra_vertical` | con muchas variables en un panel bajo, se desplaza la tabla o el panel, no los dos a la vez. |
| S-RED11 | REQ-SIM-03 | pasa | `test_SRED11_tiempos_visibles_y_detalle` | se distinguen el sondeo real, el ciclo y la espera al aplicar la entrada. |
| S-RED12 | REQ-EDT-09 | pasa | `test_SRED12_histeresis_de_la_escala_en_el_umbral` | ya en la escala grande, no se vuelve a la normal hasta 40 px por debajo del umbral de 1600×900; arrastrar |
| S-RED12 | REQ-SIM-03 | pasa | `test_SRED12_es_no_reconstruye_el_dibujo_oculto` | la vista E/S actualiza valores sin reconstruir el GRAFCET oculto. |
| S-RED13 | REQ-SIM-03 | pasa | `test_SRED13_las_tablas_de_estado_a_218_px_no_se_desplazan_a_los_lados` | con el panel de 218 px (con y sin barra vertical) las columnas suman justo el visor de la |
| S-RED13 | REQ-SIM-03 | pasa | `test_SRED13_reloj_solo_no_reconstruye_pero_un_cambio_si` | el reloj avanza sin recrear el dibujo idéntico; una entrada sí lo actualiza. |
| S-RED14 | REQ-SIM-03 | pasa | `test_SRED14_los_nombres_de_salidas_y_variables_ocupan_dos_lineas_como_mucho` | a 1366 y a 1920 los nombres de «Salidas y variables» se reparten en dos líneas como máximo y «Contribuyen» no |
| S-RED14 | REQ-SIM-03, REQ-TMP-02 | pasa | `test_SRED14_temporizador_sigue_redibujando` | los cambios del tiempo mostrado invalidan la reutilización del dibujo. |
| S-RED15 | REQ-EDT-09 | pasa | `test_SRED15_bajar_de_1920_a_683_o_640_cabe_en_una_sola_peticion` | con la escala grande los paneles laterales ya no suben el mínimo de la ventana: pedir 683 o 640 px de ancho desde |
| S-RED15 | REQ-SIM-03 | pasa | `test_SRED15_tablas_reutilizan_celdas_y_actualizan_valor_y_color` | actualizar valores conserva las celdas y cambia texto y color cuando corresponde. |
| S-RED16 | REQ-EDT-09 | pasa | `test_SRED16_ningun_singleshot_de_la_ventana_sin_objeto_de_contexto` | los temporizadores de un disparo de la ventana llevan `self` como contexto (si la ventana se destruye antes de |
| S-RED16 | REQ-SIM-03 | pasa | `test_SRED16_parada_por_ambos_haces_con_marcha_por_pulso` | el ensayo de dos etapas se para al recibirse ambos haces, con Marcha ya liberada. |
| S-RED17 | REQ-SIM-03 | pasa | `test_SRED17_las_etiquetas_de_los_canales_ganan_sitio_con_poco_ancho` | con media pantalla y un cuarto, la mitad del marco que cae dentro mide lo que necesita (no 200 px) y el mapa se |
| S-RED17 | REQ-SIM-03 | pasa | `test_SRED17_ultima_parada_conserva_entradas_y_tiempos_de_ese_instante` | el diagnóstico conserva la entrada previa a la salida a cero, no una muestra posterior. |
| S-RED18 | REQ-EDT-09 | pasa | `test_SRED18_el_delegado_de_nombres_ya_no_lleva_columna_secundaria` | tras mantener todas las columnas de las tablas de estado, `DelegadoNombres` no necesita `secundaria`. |
| S-RED18 | REQ-SIM-03 | pasa | `test_SRED18_el_estado_final_de_la_conexion_siempre_se_pinta` | si el cierre de la conexión termina justo entre la lectura de `activo` y el refresco, la pantalla no para su reloj sin haber |
| S-RED19 | REQ-EDT-09 | pasa | `test_SRED19_la_zona_de_edicion_esta_fija_al_abrir_y_cerrar_propiedades` | el zoom va siempre en la cabecera y el dibujo empieza siempre a la misma altura: a 2000×1250, 1366×768 y 960×1040, |
| S-RED20 | REQ-EDT-09 | pasa | `test_SRED20_cruzar_el_umbral_de_la_escala_no_deja_vacio_ningun_panel` | cruzar 1600×900 en los dos sentidos varias veces (con resize y con showMaximized) deja la paleta de Elementos, la tabla |
| S-RED21 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SRED21_el_marco_del_editor_de_una_celda_de_variables_se_ve_entero` | con el editor abierto en la última fila (y en la primera) de la tabla de Variables, nombre, papel y tipo, el |
| S-RED22 | REQ-EDT-09 | pasa | `test_SRED22_la_aplicacion_arranca_maximizada_y_el_constructor_no` | el arranque real (`main`) muestra la ventana maximizada, salvo con `--captura`; crear una `Ventana` no la maximiza |
| S-RED25 | REQ-EDT-09 | pasa | `test_SRED25_ningun_panel_tapa_el_borde_de_otro` | los paneles planos (dibujo y Variables) no se solapan y muestran sus separadores limpios de `estilo.BORDE` |
| S-RED26 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SRED26_el_titulo_de_propiedades_dice_solo_el_tipo_y_la_etapa_admite_4_caracteres` | «Propiedades · Transición», «· Etapa»… sin el nombre del elemento (se edita en «Etiqueta»); la etiqueta de una |
| S-RED28 | REQ-EDT-02 | pasa | `test_SRED28_la_ficha_de_una_etapa_con_nombre_no_numerico_se_ve_como_en_la_formula` | una etapa llamada «0fsd» (o con espacios) se ve «X0fsd» en la paleta, en el área y en el desplegable, no «active(`0fsd`)»; |
| S-RED29 | REQ-EDT-09 | pasa | `test_SRED29_los_avisos_de_diagnostico_van_plegados_con_un_resumen` | el panel de errores abajo a la izquierda muestra el resumen («N errores») y la lista; sigue |
| S-RED30 | REQ-EDT-09 | pasa | `test_SRED30_hueco_entre_la_franja_de_modo_y_la_cabecera` | entre la franja de modo y el borde superior del recuadro del zoom (y del chip y el título) quedan al menos 4 px. |
| S-RED31 | REQ-EDT-09 | pasa | `test_SRED31_el_cambio_de_escala_no_deja_nada_pendiente_que_mueva_el_dibujo` | al pasar de 2000×1250 a 1000×1250 y vuelta (cruza el umbral de escala) el dibujo queda en su sitio final al volver |
| S-RED32 | REQ-EDT-09 | pasa | `test_SRED32_la_accion_suelta_deja_de_avisar_al_unirla_y_vuelve_al_deshacer` | el texto «Acción suelta…» de la barra de estado y de la cabecera se va al unir la acción a una etapa (sigue |
| S-RED33 | REQ-EDT-09 | pasa | `test_SRED33_una_rafaga_de_cambios_de_tamano_reaplica_la_escala_una_sola_vez` | varios `resize` seguidos que cruzan el umbral de escala (Aero Snap) cambian la escala una sola vez, al final de la |
| S-RED34 | REQ-EDT-09 | pasa | `test_SRED34_al_arrancar_la_unica_ventana_que_se_muestra_es_la_principal_maximizada` | durante el arranque (`ventana.main`) solo recibe `Show` la ventana principal, que se pide maximizada y transparente hasta |
| S-REG | REQ-UX-01 | pasa | `test_SREG_DLG01_el_dialogo_queda_dentro_de_la_ventana_principal` | un diálogo que prefiere 1200×500 en una ventana de 640×600 queda dentro de ella y centrado. |
| S-REG | REQ-UX-01 | pasa | `test_SREG_DLG02_ventana_diminuta_usa_la_pantalla` | si la ventana principal es más pequeña que la zona mínima, el diálogo puede usar la pantalla. |
| S-REG | REQ-EDT-09 | pasa | `test_SREG_TRAER01_panel_abierto_vuelve` | al terminar «Traer GRAFCET», el panel de Variables abierto vuelve a verse. |
| S-REG | REQ-EDT-09 | pasa | `test_SREG_TRAER02_panel_plegado_vuelve_su_pestana` | al terminar «Traer GRAFCET», el panel de Variables plegado vuelve a mostrar su pestaña. |
| S-REM02 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SREM02_variables_ajustan_filas_y_botones_debajo_con_limite` | contador, altas en una fila, eliminación aparte y desplazamiento interno. |
| S-REM03 | REQ-EDT-09 | pasa | `test_SREM03_diagnostico_en_lienzo_selecciona_sin_tapar_zoom` | sin abrir no hay panel; el error con nombre se pulsa sobre el panel y conserva selección y parpadeo. |
| S-REM04 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SREM04_bool_sin_escala_numerica_editable_y_configuracion_portable` | BOOL muestra guion y guarda 1; INT16/UINT16 admiten escala, dirección, formato y uso. |
| S-REM05 | REQ-SIM-03 | pasa | `test_SREM05_listas_simetria_arrastre_compacto_y_plc_sin_relleno` | nombres a la izquierda, fila arrastrable y figura compacta sin barrita; PLC sin relleno. |
| S-REM06 | REQ-SIM-03, REQ-SIM-04 | pasa | `test_SREM06_play_stop_y_reiniciar_desde_es_por_boton_y_teclado` | E/S bloquea botones y atajos; los controles vuelven a funcionar en GRAFCET. |
| S-REM07 | REQ-EDT-09 | pasa | `test_SREM07_reiniciar_sigue_referencia_angular_y_tangente` | brazos horizontal y vertical iguales y simétricos respecto a la tangente de la referencia gráfica. |
| S-REM08 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SREM08_borde_activo_por_encima_en_qt_y_svg_ambos_ordenes_y_forzado` | borde compartido activo prioritario, también con forzado, sin cambiar anchos ni posiciones. |
| S-REM09 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SREM09_lima_actividad_texto_con_contraste_y_seleccion_azul` | lima en actividad y texto verdadero; la marca histórica conserva el verde oscuro legible. |
| S-REM201 |  | pasa | `test_SREM201_quitar_boton_conserva_menu_atajo_y_separadores` |  |
| S-REM202 |  | pasa | `test_SREM202_fondo_identico_en_edicion_y_simulacion` |  |
| S-REM205 |  | pasa | `test_SREM205_fila_valor_centrada_y_salto_al_estrechar` |  |
| S-REM206 |  | pasa | `test_SREM206_relleno_interior_de_los_dos_selectores` |  |
| S-REM207 |  | pasa | `test_SREM207_filas_de_categorias_en_tamanos_y_modos` |  |
| S-RSL01 | REQ-DAT-02 | pasa | `test_SRSL01_resella_sin_cambiar_el_contenido_salvo_el_sello` | un archivo sellado con la clave de desarrollo se copia a sellados_1.0 con la clave real. |
| S-RSL02 | REQ-DAT-02 | pasa | `test_SRSL02_ya_sellado_para_la_distribucion_no_hace_nada` | con la clave real ya válida, se informa y no se escribe nada. |
| S-RSL03 | REQ-DAT-02 | pasa | `test_SRSL03_sello_no_valido_no_se_toca` | un sello válido con otra clave, o roto, no se resella ni se copia. |
| S-RSL04 | REQ-DAT-02 | pasa | `test_SRSL04_carpeta_no_recursiva_y_destino_existente_se_sustituye` | una carpeta aporta sus .grafnet directos; repetir sustituye la copia anterior. |
| S-RSL05 | REQ-DAT-02 | pasa | `test_SRSL05_clave_corta_se_rechaza_y_nunca_se_imprime` | la clave debe tener 32 bytes como mínimo y no aparece en la salida. |
| S-RUT01 | REQ-DAT-06 | pasa | `test_SRUT01_los_recorridos_coinciden_con_los_de_la_version_anterior_en_los_proyectos_de_referencia` | `routing.enlaces` da los mismos recorridos que con la versión anterior de `_separar_lazos` en GEMMA y en Linea larga tal como están. |
| S-RUT02 | REQ-DAT-06 | pasa | `test_SRUT02_los_recorridos_coinciden_con_disposiciones_al_azar` | lo mismo con disposiciones al azar de los dos proyectos (muchos retornos, cruces y carriles). |
| S-SAL01 | REQ-MOD-03, REQ-SIM-03 | pasa | `test_SSAL01_destino_activo_y_receptividad_no_colorean_retornos_no_validados` | no se propaga actividad desde la etapa destino; paridad real Qt/JS en tres ejemplos. |
| S-SAL02 | REQ-MOD-03, REQ-SIM-03 | pasa | `test_SSAL02_alternativas_no_invierten_el_sentido_de_los_enlaces` | rápida y marcha no llevan de E2 a E1; repetir sí, y E0 no salta a E3. |
| S-SAL03 | REQ-ACT-02, REQ-SIM-03 | pasa | `test_SSAL03_valor_actual_sobre_destino_asignacion_centrado_y_solo_lectura` | valor observado sobre la variable destino, centrado y tabular en Qt/JS, ausente en edición. |
| S-SAL04 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSAL04_retornos_desde_derecha_rodean_condicion_y_banderita` | el retorno pasa por encima de las marcas y conserva su unión final, también con ruta manual. |
| S-SAL05 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSAL05_convergencia_con_predecesores_debajo_sale_por_debajo_y_lleva_flecha` | los retornos hacia una sincronización no atraviesan etapas ni otras transiciones. |
| S-SAL06 | REQ-EDT-05, REQ-MOD-03 | pasa | `test_SSAL06_barra_y_no_representa_alternativas_bloqueo_y_deshacer` | Y con varias transiciones se diagnostica; Y agrupa las etapas de una sola transición, sin exigir pareja. |
| S-SAL07 | REQ-EDT-09, REQ-MOD-02 | pasa | `test_SSAL07_cadena_transiciones_bloquea_play_e_icono_alineado_al_zoom` | transiciones consecutivas bloquean Play; el panel de errores queda abajo a la izquierda dentro de la vista. |
| S-SAL08 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSAL08_y_invalida_bloquea_vista_y_play_senala_su_barra` | la barra Y inválida bloquea el simulador y Play y se puede localizar en el dibujo. |
| S-SAL09 | REQ-EDT-02, REQ-EDT-05 | pasa | `test_SSAL09_rodeo_de_marcas_conserva_arrastre_de_ruta_y_deshacer` | arrastrar los tres tiradores conserva la ruta manual y el rodeo, en una operación cada vez. |
| S-SCR01 | REQ-EDT-09 | pasa | `test_SSCR01_ventana_pequena_con_barras_a_la_vista` | con la ventana pequeña Simulación y E/S se desplazan en ambos sentidos, Variables mantiene cabecera y pie fijos y desplaza su tabla, y las barras se ven. |
| S-SEL01 | REQ-ACT-01, REQ-EDT-09 | pasa | `test_SSEL01_doble_clic_en_una_continua_abre_el_desplegable_dentro_de_la_accion` | doble clic en una acción continua abre, sin Propiedades, un desplegable dentro de su rectángulo (ancho a lo sumo |
| S-SEL01 | REQ-EDT-09 | pasa | `test_SSEL01_con_la_variable_un_documento_sellado_modificado_en_el_sitio_se_detecta` | con `GRAFCONNECT_COMPROBAR_SELLOS=1`, `validate_model` recalcula la revisión y los diagnósticos en cada acierto de su |
| S-SEL01b | REQ-ACT-01 | pasa | `test_SSEL01b_con_variable_el_cuadro_la_muestra_y_sin_ninguna_valida_hay_una_linea_desactivada` | con variable en la acción, el cuadro cerrado muestra la actual; sin salidas ni memorias booleanas, una línea desactivada. |
| S-SEL02 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SSEL02_elegir_cambia_la_variable_con_un_paso_de_deshacer_y_cierra` | elegir una variable la aplica por la vía de Propiedades (un paso de deshacer) y cierra el desplegable. |
| S-SEL02 | REQ-EDT-09 | pasa | `test_SSEL02_sin_la_variable_no_se_comprueba_nada` | sin la variable, `validate_model` no recalcula nada: devuelve lo recordado aunque el documento se hubiera tocado. |
| S-SEL03 | REQ-EDT-09 | pasa | `test_SSEL03_esc_zoom_y_desplazar_cierran_sin_cambiar_nada` | Esc, un zoom y un desplazamiento cierran el desplegable sin cambiar nada. |
| S-SEL03 | REQ-EDT-09 | pasa | `test_SSEL03_con_la_variable_las_ediciones_normales_pasan` | con la variable activa, las operaciones del editor (que crean documentos nuevos y los sellan) y deshacer y rehacer no |
| S-SEL04 | REQ-ACT-01 | pasa | `test_SSEL04_una_condicionada_sigue_abriendo_propiedades_y_la_continua_no_ofrece_mas_propiedades` | el doble clic en una acción condicionada abre Propiedades sin desplegable; en la continua solo se elige la variable (el |
| S-SEL05 | REQ-EDT-09 | pasa | `test_SSEL05_el_marcador_cabe_entero_con_el_ancho_por_defecto_de_una_accion_a_las_dos_escalas` | con el ancho por defecto de una acción (80 px a 100 %) y a las dos escalas de la interfaz (normal y grande), el marcador del |
| S-SEL06 | REQ-EDT-09 | pasa | `test_SSEL06_un_nombre_que_no_cabe_se_acorta_y_la_ayuda_emergente_lo_da_entero` | con una variable de nombre largo, el cuadro cerrado (más estrecho que la caja) lo muestra acortado con «…» sin cortarlo a |
| S-SEL07 | REQ-EDT-09 | pasa | `test_SSEL07_la_lista_mide_el_cuadro_o_lo_justo_para_el_nombre_mas_largo_y_el_marcador_se_ve` | con un nombre corto («fe») y uno largo, a zoom 50 %, 100 % y 160 %, el cuadro nunca mide más que el interior de la acción |
| S-SIM01 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM01_una_etapa_soltada_en_el_punto_de_abajo_de_la_barra_se_une_por_arriba` | una etapa dibujada encima de la barra queda unida por arriba aunque se suelte en el punto |
| S-SIM02 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM02_el_aviso_de_la_barra_nombra_lo_unido_y_no_repite_el_nombre` | una etapa y una transición por el mismo lado: el aviso las nombra (sin ID), dice qué queda |
| S-SIM03 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM03_el_borrador_entre_etapas_se_explica_una_vez` | el aviso de un enlace en borrador entre dos etapas dice qué enlaza y cómo arreglarlo, una sola |
| S-SIM04 | REQ-DAT-02, REQ-MOD-03 | pasa | `test_SSIM04_lo_que_no_existe_se_limpia_al_abrir_y_no_avisa` | una barra de un fichero con una unión a un elemento que ya no existe (o repetida) se abre sin |
| S-SIM05 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM05_una_pareja_que_la_barra_dibuja_unida_y_el_grafcet_no_se_avisa` | si el dibujo une dos elementos por la barra y el modelo no tiene ese enlace, el aviso lo dice |
| S-SIM06 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM06_la_salida_de_una_etapa_y_la_barra_inferior_se_unen_se_arrastre_de_donde_se_arrastre` | arrastrar la salida de una etapa a cualquier punto de la barra (su punto de abajo incluido, y |
| S-SIM07 | REQ-EDT-02, REQ-MOD-03, REQ-SIM-03 | pasa | `test_SSIM07_simultaneidad_anidada_en_cualquier_orden_y_con_barras_interiores_dentro_solapadas_o_mas_anchas` | divergencia y convergencia interiores dentro de una rama de otra exterior, hechas |
| S-SIM08 | REQ-EDT-02, REQ-MOD-03, REQ-SIM-03 | pasa | `test_SSIM08_simultaneidad_anidada_con_las_barras_muy_juntas_en_vertical` | lo mismo con los elementos a 60 de distancia vertical (las barras interiores quedan |
| S-SIM09 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM09_soltar_sobre_otra_barra_une_a_la_que_hay_bajo_el_puntero` | la salida de una etapa soltada sobre una barra que no es la suya la une a ESA barra (nunca a |
| S-SIM10 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM10_lo_unido_por_el_lado_contrario_se_dibuja_atravesando_la_barra_y_el_aviso_lo_dice` | un elemento unido por el lado contrario al que se ve asoma por el otro lado de la barra; los |
| S-SIM11 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM11_etapa_encima_de_su_salida_a_la_punta_inferior_y_al_reves_se_une_por_arriba` | una etapa encima de la barra, de su salida a la punta inferior de la barra o de esa punta a |
| S-SIM12 | REQ-EDT-02, REQ-MOD-03, REQ-SIM-03 | pasa | `test_SSIM12_de_la_punta_inferior_a_la_entrada_de_una_etapa_encima_es_una_divergencia_que_cruza_y_se_puede_simular` | t1 -> barra -> {1, 0} con la 0 encima: arrastrar de la punta inferior de la barra |
| S-SIM13 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM13_etapa_debajo_a_su_entrada_se_une_por_abajo_sin_cruzar` | una etapa debajo de la barra, de la punta inferior o de la superior de la barra a su entrada, |
| S-SIM14 | REQ-EDT-09 | pasa | `test_SSIM14_cuando_el_lado_no_es_el_de_la_punta_se_dice_por_cual_se_ha_unido` | soltar la salida de una etapa en la punta inferior la une por arriba y el aviso informativo lo dice, con |
| S-SIM15 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM15_una_barra_recien_puesta_avisa_de_los_dos_lados` | una barra sin nada unido se conserva, avisa «no tiene nada conectado» con su nombre (una vez), |
| S-SIM16 | REQ-EDT-09, REQ-MOD-03 | pasa | `test_SSIM16_con_un_lado_vacio_dice_cual_y_desaparece_al_conectar` | con algo solo por arriba avisa «por abajo»; con algo solo por abajo, «por arriba»; al conectar |
| S-SIM17 | REQ-MOD-03 | pasa | `test_SSIM17_la_barra_de_alternativa_tambien_avisa_y_lo_ya_borrado_no_cuenta` | la barra de alternativa sin conectar avisa igual que la Y; un elemento unido que ya no existe no cuenta |
| S-SIM18 | REQ-EDT-09 | pasa | `test_SSIM18_vista_muestra_el_nombre_de_la_barra_y_no_su_id` | el mensaje que `Vista` da (no compilable en Play, y el aviso de barra suelta) usa «Simultaneidad 1», no el |
| S-SIM19 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SSIM19_desde_la_barra_al_cuerpo_de_un_elemento_cuenta_donde_esta` | soltar en el cuerpo, sin apuntar a un punto de unión, no depende de la mitad de la etapa: la |
| S-SIM20 | REQ-EDT-02 | pasa | `test_SSIM20_lo_que_da_la_vuelta_conserva_sus_tramos_minimos_colocado_a_mano` | el tramo de entrada de un retorno desde la barra no se pega a la etapa aunque se arrastre hasta ella. |
| S-T0A01 |  | pasa | `test_ST0A01_sin_formas_usted_en_cadenas_de_interfaz` | Ninguna cadena literal de interfaz en escritorio/ conserva formas de «usted». |
| S-T0A02 |  | pasa | `test_ST0A02_ayuda_de_usuario_en_tu_y_modbus_16_4` | LEEME.txt, README.md y PRIMERA_CONEXION_MODBUS.md usan «tú» y 16 digitales / 4 numéricos. |
| S-T0A03 |  | pasa | `test_ST0A03_mensajes_del_nucleo_en_tuteo` | Los diagnósticos del núcleo llegan al escritorio redactados en «tú». |
| S-T0A04 |  | pasa | `test_ST0A04_tabla_microcopia_10` | Comprueba las frases exactas de la tabla de microcopia (#10) en acciones, macroetapa, E/S y Acerca de. |
| S-T0A05 |  | pasa | `test_ST0A05_renombres_detener_consigna_y_memorizada` | botón «Detener», cabecera «Consigna» y modo «memorizada» (abreviado «mem.» en estrecho). |
| S-TEC01 | REQ-EDT-11 | pasa | `test_STEC01_cajetin_180_por_36_y_divisiones_en_los_tres_formatos` | cajetín propio fijo de 180×36, divisiones 20/18/22/30 y bloque inferior de 60 mm. |
| S-TEC02 | REQ-DAT-02, REQ-EDT-05, REQ-EDT-11 | pasa | `test_STEC02_hoja_vinculada_es_presentacion_y_deshacer_atomico` | crear y colocar una hoja no modifica el modelo y puede deshacerse. |
| S-TEC03 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_STEC03_primera_ejecucion_recupera_faltantes_sin_sobrescribir` | QStandardPaths localiza Documentos, crea la estructura y respeta modificaciones. |
| S-TEC04 | REQ-EDT-11 | pasa | `test_STEC04_default_a4_vertical_y_sin_a4_horizontal_en_preselecciones` | la creación ofrece A4 vertical por defecto y A3 en ambas orientaciones, sin preset A4 horizontal. |
| S-TEC05 | REQ-EDT-11 | pasa | `test_STEC05_pdf_vectorial_cotas_cajetin_y_rotulos_correctos` | el PDF conserva el cajetín 180×36 mm y las referencias sin rasterizar la plantilla propia. |
| S-TEC06 | REQ-EDT-11 | pasa | `test_STEC06_arrastrar_centrar_y_escalar_no_mueven_el_cajetin` | arrastrar y centrar el GRAFCET cambia solo su colocación en la zona libre. |
| S-TEC07 | REQ-DAT-02, REQ-EDT-11 | pasa | `test_STEC07_biblioteca_no_sobrescribe_ni_restaura_sin_permiso` | guardar y restaurar piden permiso y conservan el archivo si se cancela. |
| S-TEC08 | REQ-EDT-11, REQ-JER-05 | pasa | `test_STEC08_vinculo_refleja_nombre_posicion_y_contenido_jerarquico` | la hoja conserva IDs y vuelve a resolver geometría, rótulos y contenido de la selección. |
| S-TEC09 | REQ-EDT-11 | pasa | `test_STEC09_accion_seleccionada_sola_usa_el_mismo_fragmento_que_copiar` | una acción unida enviada sola conserva su dibujo como acción suelta, sin incluir su etapa. |
| S-TEC10 | REQ-EDT-01, REQ-EDT-05, REQ-EDT-11 | pasa | `test_STEC10_enviar_seleccion_crear_guardar_abrir_y_vincular` | el menú crea la hoja vinculada y esta se conserva dentro de .grafnet. |
| S-TEC11 | REQ-DAT-02, REQ-EDT-01 | pasa | `test_STEC11_guardar_por_defecto_en_documentos_grafcet` | Guardar como propone Documentos/GRAFCET Connect/GRAFCET, fuera de la instalación. |
| S-TEC12 | REQ-EDT-11 | pasa | `test_STEC12_centrar_recupera_una_colocacion_fuera_de_zona` | si al cambiar escala la colocación deja de caber, Centrar la recupera sin alterar la plantilla. |
| S-U03 | REQ-ACT-02, REQ-EVT-03 | pasa | `test_SU03_accion_por_evento_en_etapa_que_sale` | acción por evento en una etapa que sale con ese evento: no se ejecuta (comparador, 5.2 B). |
| S-U03 | REQ-EVT-03 | pasa | `test_SU03_flanco_sobre_variable_interna` | eventos internos estáticamente bloqueados (U-03). |
| S-U05 | REQ-ACT-05, REQ-SEM-09 | pasa | `test_SU05_receptividad_lee_valor_asignado` | hoja 08, 2.3 A; la receptividad ve el valor recién asignado y sigue en el mismo instante. |
| S-U05b | REQ-ACT-02, REQ-ACT-05 | pasa | `test_SU05b_asignaciones_sucesivas_vale_la_ultima` | hoja 08, 2.4 A; dos asignaciones distintas sucesivas en un instante, vale la última. |
| S-U06 | REQ-TMP-03 | pasa | `test_SU06_delay_cero` | los tiempos de 0 s se quitan (chat, 4.4 revisada): 0s/p es p y 0s/p/2s es p/2s, retardo a la desconexión puro. |
| S-U06 | REQ-TMP-03 | pasa | `test_SU06_lote_y_vencimiento_coincidentes` | lote y vencimiento independientes en el mismo τ se procesan juntos (comparador 4.3 A; cierra H-17). |
| S-U06 | REQ-SEM-08, REQ-TMP-03 | pasa | `test_SU06_vencimientos_que_dependen_del_orden` | vencimientos simultáneos con efecto mutuo (U-06). |
| S-U07 | REQ-MOD-04 | pasa | `test_SU07_fuente_de_nivel_y_transicion_sin_lados` | fuente de nivel y transición sin lados no compilan (comparador 6.2 A y 6.4 A); con «detener», U-07. |
| S-U09 | REQ-ACT-02, REQ-SEM-01, REQ-TMP-02 | pasa | `test_SU09_inicializacion_decidida` | hoja 08, 1.1 A, 1.2 A y 1.3 A (U-09 cerrada por el responsable). |
| S-U1 |  | pasa | `test_SU1_centro_detectado_y_activado_por_arranque_del_instalador` |  |
| S-U2 |  | pasa | `test_SU2_cada_indicio_desempata_frente_a_my_scenes_solo` |  |
| S-U3 |  | pasa | `test_SU3_empates_no_escriben_ni_ponderan_numero_de_indicios` |  |
| S-U4 |  | pasa | `test_SU4_extremo_a_extremo_conectar_solo_my_scenes_y_activar` |  |
| S-U5 |  | pasa | `test_SU5_sin_carpeta_o_empate_pista_manual_sin_escritura` |  |
| S-U6 |  | pasa | `test_SU6_traer_ayuda_completa_medidas_captura_y_activacion` |  |
| S-U7 |  | pasa | `test_SU7_volver_a_leer_catalogo_http_oculta_ayuda_y_muestra_tablas` |  |
| S-UIV01 | REQ-ACT-01, REQ-SIM-03 | pasa | `test_SUIV01_acciones_reales_y_trazos_completos_con_inicial` | solo contribuciones reales; recuadros, texto, palito y banderita activos en lima. |
| S-UIV02 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SUIV02_transiciones_negras_simultaneidad_y_marca_historica_paridad` | negro inactivo, lima verdadero y verde oscuro última franqueada, también en barras Y. |
| S-UIV03 | REQ-ACT-02, REQ-EDT-09 | pasa | `test_SUIV03_banderita_identifica_accion_y_exige_evento_sin_elegir_flanco` | b no es un evento; error con variable y etapa, ayuda inmediata y modelo sin cambios implícitos. |
| S-UIV04 | REQ-EDT-07, REQ-EDT-10 | pasa | `test_SUIV04_selector_de_variable_en_caja_de_accion_con_popup_real` | selector con figura de acción conserva lista, teclado, variable elegida y deshacer. |
| S-UIV05 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SUIV05_panel_derecho_se_redimensiona_al_editar_y_simular` | divisor real habilitado en ambos modos; el panel izquierdo conserva su ancho. |
| S-UIV06 | REQ-EDT-09 | pasa | `test_SUIV06_incidencias_triangular_bajo_zoom_a_izquierda_del_texto` | el panel de errores se abre abajo a la izquierda sobre la pastilla, con cabecera y lista. |
| S-USO01 | REQ-ROB-01, REQ-SIM-03 | pasa | `test_SUSO01_tres_gestos_no_muestran_ventanas_sin_padre` | soltar variable, reducir canales y cerrar Configuración nunca muestran ventanas transitorias. |
| S-USO02 | REQ-EDT-09, REQ-SIM-03 | pasa | `test_SUSO02_rueda_no_edita_ningun_campo_de_configuracion` | la rueda ignora edición incluso con foco, sin quitar la edición por teclado. |
| S-USO03 | REQ-DAT-02, REQ-SIM-03 | pasa | `test_SUSO03_numericas_nuevas_100_y_escalas_guardadas_se_respetan` | las altas numéricas proponen 100 y guardar/abrir conserva incluso una escala explícita de 1. |
| S-USO04 | REQ-EDT-07, REQ-EDT-09 | pasa | `test_SUSO04_botones_variables_caben_con_su_texto` | las altas en fila y Eliminar selección caben en el ancho lateral habitual. |
| S-USO05 | REQ-DAT-02, REQ-EDT-01, REQ-SIM-03 | pasa | `test_SUSO05_salto_de_etapas_carga_integro_y_simula` | limpiar un huérfano no pierde entidades, G1 ni la posibilidad de simular. |
| S-V1 |  | pasa | `test_SV1_instalar_no_intercepta_eventos_de_la_aplicacion` |  |
| S-V10 |  | pasa | `test_SV10_base_qt_destruye_la_ventana_en_tear_down` |  |
| S-V11 |  | pasa | `test_SV11_salir_de_ip_no_invoca_un_campo_destruido` |  |
| S-V12 |  | pasa | `test_SV12_pruebas_de_clave_conservan_el_entorno_de_qt` |  |
| S-V13 |  | pasa | `test_SV13_aislar_python_no_cambia_el_entorno_nativo_ni_al_fallar` |  |
| S-V14 |  | pasa | `test_SV14_las_fuentes_se_leen_con_509_streams_ocupados` |  |
| S-V2 |  | pasa | `test_SV2_cambio_de_valor_mide_solo_si_cambian_las_cifras` |  |
| S-V3 |  | pasa | `test_SV3_selector_abre_elige_y_cierra_al_100` |  |
| S-V4 |  | pasa | `test_SV4_selector_abre_elige_y_cierra_al_125` |  |
| S-V5 |  | pasa | `test_SV5_selector_abre_elige_y_cierra_al_150` |  |
| S-V6 |  | pasa | `test_SV6_fuentes_se_notifican_una_vez_y_actualizan_la_medida` |  |
| S-V7 |  | pasa | `test_SV7_arrastre_y_layout_no_recalculan_campos_existentes` |  |
| S-V8 |  | pasa | `test_SV8_los_combos_heredan_el_estilo_de_la_aplicacion` |  |
| S-V9 |  | pasa | `test_SV9_cerrar_contexto_destruye_las_ventanas_qt` |  |
| S-VAR01 | REQ-EDT-07 | pasa | `test_SVAR01_la_fila_de_muestra_solo_con_la_tabla_vacia_crea_la_variable_y_no_deja_otra` | con la tabla vacía hay una fila de muestra («nueva variable…» en gris) que crea la variable al escribir un nombre; no queda otra en blanco. |
| S-VAR02 | REQ-EDT-07 | pasa | `test_SVAR02_la_muestra_no_cuenta_la_sustituyen_los_botones_y_vuelve_al_borrar_todo` | la muestra no es variable ni fila pendiente; «+ Salida» la sustituye (no queda ni encima ni debajo); vuelve al borrar todo y no sale al simular. |
| S-VAR03 | REQ-EDT-07 | pasa | `test_SVAR03_pegar_el_ejemplo_crea_dos_y_deja_la_tercera_en_rojo_con_sus_motivos` | dos filas válidas se crean; la tercera («SalIdo», «Buleano») queda pendiente con Papel y Tipo en rojo, ayuda con el motivo y resumen. |
| S-VAR04 | REQ-EDT-07 | pasa | `test_SVAR04_cabecera_saltada_punto_y_coma_y_normalizacion` | una cabecera «Nombre / Papel / Tipo» se salta; «;» también separa; papel y tipo se reconocen sin mayúsculas ni tildes y con |
| S-VAR05 | REQ-EDT-07 | pasa | `test_SVAR05_corregir_la_celda_roja_crea_la_variable` | al corregir con el desplegable las celdas erróneas, la fila se crea sola y deja de estar pendiente. |
| S-VAR06 | REQ-EDT-07 | pasa | `test_SVAR06_nombre_repetido_o_no_valido_queda_en_rojo_y_se_corrige_escribiendo` | un nombre repetido o no válido deja la celda del nombre en rojo con el motivo del núcleo; al escribir otro, se crea. |
| S-VAR07 | REQ-EDT-07 | pasa | `test_SVAR07_ctrl_v_con_la_tabla_enfocada_pega_variables_y_con_un_editor_abierto_es_un_pegado_normal` | Ctrl+V con la tabla enfocada pega las filas del portapapeles; con el editor de una celda abierto pega el texto en ella. |
| S-VAR08 | REQ-EDT-07 | pasa | `test_SVAR08_pegar_con_muestra_visible_la_sustituye_y_con_variables_sigue_funcionando` | las filas pegadas con la tabla vacía sustituyen a la muestra; con variables ya existentes también se pega, sin muestra. |
| S-VIS01 | REQ-EDT-02 | pasa | `test_SVIS01_inicial_solape_y_deshacer` | etapa inicial desde la paleta, sin permitir solapes y con deshacer. |
| S-VIS02 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SVIS02_simultaneidad_unica_crea_barras_Y` | la ficha única crea barras Y sin semántica nueva. |
| S-VIS03 | REQ-ACT-01, REQ-EDT-02 | pasa | `test_SVIS03_cinco_acciones_desde_paleta` | cada ficha crea el borrador de acción de su tipo. |
| S-VIS04 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SVIS04_encabezados_y_dependencias` | encabezados sin arrastre; dependencias accesible al editar y simular. |
| S-VIS05 | REQ-EDT-02, REQ-EDT-09 | pasa | `test_SVIS05_propiedades_flotantes_no_redimensionan_el_lienzo` | abrir y cerrar Propiedades no ocupa sitio en el divisor. |
| S-VIS06 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SVIS06_dos_decimales_sin_cambiar_lleva_ni_preset` | shown mantiene dos decimales al contar y vencer; la tabla conserva sus unidades. |
| S-VIS07 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SVIS07_digitos_tabulares_alineados_al_token_de_desconexion` | el tiempo sigue el extremo derecho del token de desconexión con dígitos tabulares. |
| S-VIS08 | REQ-EDT-02, REQ-JER-04 | pasa | `test_SVIS08_dependencias_por_esquinas_en_ocho_orientaciones_qt_y_js` | las dependencias unen las esquinas enfrentadas, superiores de E e inferiores de S; con empate horizontal conservan el trazado anterior. |
| S-VIS09 | REQ-SIM-03, REQ-TMP-01 | pasa | `test_SVIS09_js_usa_nth_y_token_sin_capsula` | JS sitúa el tiempo sobre la aparición exacta y ancla a izquierda o derecha según el retardo. |
| S-VIS10 | REQ-EDT-02, REQ-SIM-03 | pasa | `test_SVIS10_tiempo_receptividad_no_tapa_el_enlace_vertical` | el tiempo sobre el primer token deja libre el enlace vertical. |
| S-VIS11 | REQ-EDT-02 | pasa | `test_SVIS11_cajas_y_conectores_de_acciones_y_forzado_iguales` | las seis fichas comparten caja y trazo sin conector sin perder sus marcas distintivas. |
| S-VIS12 | REQ-EDT-02 | pasa | `test_SVIS12_solo_transicion_conserva_conectores_verticales` | etapas sin conectores y transición con conectores más largos y centrados. |
| S-VIS13 | REQ-EDT-02, REQ-JER-02 | pasa | `test_SVIS13_rotulo_del_parcial_corta_el_borde_inferior` | la G se monta sobre la línea inferior del marco y deja ver el fondo a sus lados. |
| S-VIS14 | REQ-EDT-02, REQ-MOD-03 | pasa | `test_SVIS14_ficha_unica_conserva_apertura_y_cierre_por_enlace` | una sola ficha con ayuda conserva los gestos de apertura y cierre de simultaneidad. |
| S-VIS15 | REQ-EDT-02, REQ-EDT-07 | pasa | `test_SVIS15_categorias_por_uso_en_panel` | el orden por uso es el de siempre; la cinta «Insertar:» (sin pestañas: el catálogo está siempre a la |
| S-VSIM01 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM01_familias_contra_el_oraculo` | el veredicto nuevo (None o bloqueo) coincide con el de todas las permutaciones. |
| S-VSIM02 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM02_modelos_aleatorios_contra_el_oraculo` | 400 modelos pequeños con semilla fija; el veredicto nuevo coincide con el antiguo. |
| S-VSIM03 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM03_ejecucion_real_nombra_el_grupo_y_bloquea` | en la sesión, la dependencia del orden detiene el avance con temporal.coincidencias. |
| S-VSIM04 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM04_aplicados_juntos_sin_estabilizar_no_opina` | si aplicarlos juntos ya falla, la comprobación no opina y la ejecución real diagnostica. |
| S-VSIM05 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM05_parciales_independientes_pasan_sin_ejecuciones` | 6 y 8 vencimientos de parciales independientes pasan sin ninguna ejecución extra. |
| S-VSIM06 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM06_ramas_paralelas_de_un_parcial_pasan_sin_tope` | 6 ramas en paralelo de un parcial con convergencia pasan; n·2^(n-1) ejecuciones y una de referencia. |
| S-VSIM07 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM07_seis_temporizadores_con_orden_que_importa_bloquean` | 6 vencimientos en un parcial, uno de ellos con salida alternativa: depende del orden. |
| S-VSIM08 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM08_el_mensaje_demasiados_no_aparece` | con 10 vencimientos simultáneos (grupo único) tampoco hay tope. |
| S-VSIM09 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM09_agrupacion_conservadora_y_cache` | claves desconocidas dejan todo en un grupo; el análisis se guarda y no altera el modelo. |
| S-VSIM10 | REQ-TMP-02, REQ-TMP-03 | pasa | `test_SVSIM10_tiempos_holgados` | 6 parciales independientes con unas 100 etapas, 6 y 8 ramas: cotas muy holgadas. |
| S-VSIM11 | REQ-TMP-02 | pasa | `test_SVSIM11_el_nucleo_da_las_claves_del_grupo_como_evidencia` | el diagnóstico de dependencia del orden lleva las claves del grupo en `evidence['claves']`; el texto no cambia. |
| S-VSIM12 | REQ-TMP-02, REQ-UX-01 | pasa | `test_SVSIM12_el_usuario_ve_las_transiciones_por_su_etiqueta_y_sin_ajustes` | dos transiciones de la misma etapa con `2s/X0`: «Las transiciones t1 y t2 (tras X0)…»; sin `e-…` ni |
| S-VSIM13 | REQ-TMP-02 | pasa | `test_SVSIM13_otros_diagnosticos_no_se_tocan` | un diagnóstico que no es de vencimientos simultáneos sigue su camino (devuelve None). |
| S-W1 | REQ-EDT-02 | pasa | `test_SW1_indicador_entero_y_alineado` | casilla y borde completos, también con foco, en los tres tamaños. |
| S-W10 | REQ-EDT-02 | pasa | `test_SW10_otras_casillas` | se revisan también etapa, acciones y las fichas de jerarquía. |
| S-W11 | REQ-EDT-02 | pasa | `test_SW11_jerarquia_y_auditoria_detecta_recortes` | macroetapa y encapsulante; la regla detecta un indicador desplazado fuera. |
| S-W12 | REQ-EDT-02 | pasa | `test_SW12_clic_por_ventana_nativa` | la modalidad no oculta el clic exterior al filtro de la aplicación. |
| S-W13 | REQ-EDT-02 | pasa | `test_SW13_popup_y_clic_por_ventana_nativa` | el clic nativo tampoco atraviesa los dos niveles de ventanas. |
| S-W2 | REQ-EDT-02 | pasa | `test_SW2_clic_fuera_se_consume` | el clic cierra sin seleccionar ni pulsar la barra de detrás. |
| S-W3 | REQ-EDT-02 | pasa | `test_SW3_popup_tiene_prioridad` | un clic exterior cierra primero el desplegable, después Propiedades. |
| S-W4 | REQ-EDT-02 | pasa | `test_SW4_clic_dentro_no_cierra` | ni la lupa ni la cabecera cierran la ventana. |
| S-W5 | REQ-EDT-09 | pasa | `test_SW5_arrastrar_mueve_y_no_recoloca_con_zoom` | mover la cabecera desplaza solo Propiedades; el zoom conserva su lugar. |
| S-W6 | REQ-EDT-02 | pasa | `test_SW6_arrastre_acotado` | X1 conserva la barra alcanzable aunque el resto salga del cliente. |
| S-W7 | REQ-EDT-02 | pasa | `test_SW7_reabrir_centra` | la posición manual no persiste al cerrar. |
| S-W8 | REQ-EDT-02 | pasa | `test_SW8_redimensionar_acota` | X1 conserva la barra alcanzable al estrechar la principal. |
| S-W9 | REQ-EDT-02 | pasa | `test_SW9_esc_y_cruz` | Esc y cruz siguen cerrando sin deseleccionar. |
| S-X1 | REQ-EDT-02 | pasa | `test_SX1_barra_dentro_y_contenido_fuera` | la barra permanece recuperable en los cuatro extremos. |
| S-X10 | REQ-EDT-02 | pasa | `test_SX10_reenvio_forzado_no_reconstruye_tablas` | REFRESCO_S reenvía las salidas, sin redibujar un estado idéntico. |
| S-X11 | REQ-EDT-02 | pasa | `test_SX11_ciclo_completo_de_interfaz_acotado` | el refresco completo de 60 señales no espera al HTTP ni rehace sus widgets. |
| S-X12 | REQ-EDT-02 | pasa | `test_SX12_clic_en_zona_oculta_es_clic_fuera` | la zona que sale del cliente no cuenta como interior visible de Propiedades. |
| S-X2 | REQ-EDT-02 | pasa | `test_SX2_un_move_sin_resize_y_agarre_sigue_cursor` | se limita el destino antes de mover, sin un segundo salto correctivo. |
| S-X3 | REQ-EDT-02 | pasa | `test_SX3_reabrir_centra_y_retira_recorte` | la posición de X no se conserva al reabrir. |
| S-X4 | REQ-EDT-02 | pasa | `test_SX4_redimensionar_conserva_barra` | el límite al cambiar el cliente es el mismo que al arrastrar. |
| S-X5 | REQ-EDT-02 | pasa | `test_SX5_red_lenta_fuera_del_hilo_interfaz` | HTTP tarda 150 ms y la interfaz sigue atendiendo sus ciclos. |
| S-X6 | REQ-EDT-02 | pasa | `test_SX6_sin_cambios_no_redibuja_ni_reconstruye` | los resultados repetidos no rehacen el GRAFCET, tablas ni módulo. |
| S-X7 | REQ-EDT-02 | pasa | `test_SX7_un_valor_solo_toca_su_piloto` | una nueva muestra actualiza solo la señal que cambió. |
| S-X8 | REQ-EDT-02 | pasa | `test_SX8_traidas_sin_conectar_no_rehace_modulo_por_seleccion` | seleccionar y abrir Propiedades no cambia el catálogo ni sus filas. |
| S-X9 | REQ-EDT-02 | pasa | `test_SX9_cero_variables_sin_refrescos_visuales` | conectar sin variables no repinta el indicador cada periodo. |
| S-XC2 |  | pasa | `test_SXC2_no_roba_la_captura_de_un_desplegable_abierto` | Un popup distinto abierto durante el arrastre conserva la prioridad del ratón. |
| S-XM1 | REQ-EDT-02 | pasa | `test_SXM1_banda_de_categorias_entera` | en las tres ventanas, la cinta de inserción (`.op-ribbon`: «Insertar:» + botones de inserción y herramientas) |
| S-XM2 | REQ-EDT-02 | pasa | `test_SXM2_campos_sin_corte_y_comentario_largo` | etiqueta inline en cabecera y comentario a todo el ancho en la franja inferior `.comment-row`. |
| S-XM3 | REQ-EDT-02 | pasa | `test_SXM3_altura_moderada_y_aire_alrededor` | el catálogo determina la altura de bloques sin consumir el margen del área disponible. |
| S-XM4 | REQ-EDT-02 | pasa | `test_SXM4_aviso_vacio_y_lupa_se_conservan` | la transición vacía sigue mostrando el aviso rojo bajo los bloques. |
| S-XM5 | REQ-UX-01 | pasa | `test_SXM5_esquinas_redondas_y_fondo_opaco` | curvas transparentes por fuera, fondo blanco `#ffffff` completamente opaco en 2.0.1. |
| S-XM6 | REQ-JER-07 | pasa | `test_SXM6_nombre_macro_renombra_expansion_y_deshace` | el texto M1 edita M33, E33 y S33 en una sola operación, conservando las referencias. |
| S-XM7 | REQ-JER-07 | pasa | `test_SXM7_cuerpo_macro_navega_y_nombre_repetido_se_rechaza` | cuerpo y nombre mantienen operaciones distintas; el rechazo no cambia el modelo. |
| S-XM8 | REQ-EDT-02 | pasa | `test_SXM8_simultaneidad_sola_visible_y_persistente` | la doble línea sola se dibuja y conserva su caja al añadir y quitar otro elemento. |
| S-Y1 |  | pasa | `test_SY1_ancho_maximo_igual_al_de_media_pantalla` | El cambio de letra normal a grande conserva el tope de 920 px lógicos en 2.0.1 (y 848 px a media pantalla 960). |
| S-Y2 |  | pasa | `test_SY2_medias_pantallas_y_altos_acotados_al_area_actual` | En media pantalla, los editores acotan su ancho y crecen lo justo para el catálogo sin salir del área (E12). |
| S-Y3 |  | pasa | `test_SY3_centrada_y_categorias_enteras_a_pantalla_completa` | la banda sustituye a las pestañas; |
| S-Y4 |  | pasa | `test_SY4_etapas_y_macroetapas_conservan_su_ancho_menor` | etapas, macroetapas y acciones comparten el mismo ancho unificado (920 px a 1920×1080). |
| S-Y5 |  | pasa | `test_SY5_cursor_de_flecha_sin_perder_el_arrastre` | La ventana, cabecera y título heredan flecha; ✕ muestra mano apuntadora, y el movimiento conserva el agarre. |
| S-Y6 |  | pasa | `test_SY6_lupa_identica_con_y_sin_vecinos` | ni un ítem vecino superpuesto puede salir en la lupa. |
| S-Y7 |  | pasa | `test_SY7_altos_a_pantalla_completa_se_ajustan_al_area_actual` | A pantalla completa, cada editor ajusta su alto al catálogo (sin scroll evitable, E12) y sin estirarse al borde. |
| S-Z |  | pasa | `test_SZ_traer_cabe_al_arrastrar_y_al_estrechar_la_ventana` |  |
| S-Z |  | pasa | `test_SZ_traer_centrada_y_acotada_en_la_ventana_principal` |  |
| S-Z1 | REQ-EDT-09 | pasa | `test_SZ1_aviso_corto_con_cuenta_y_signo` | al abrir se corrigen automáticamente; si el usuario escribe nombres con signos, un renglón lo explica. |
| S-Z10 | REQ-SIM-03, REQ-UX-01 | pasa | `test_SZ10_traza_y_flecha_dentro_de_su_cabecera` | se conserva la traza y su flecha no pisa la lista. |
| S-Z101 | REQ-UX-01 | pasa | `test_SZ101_submenu_tipo_de_accion_iconos_20_filas_32_y_marca` | el submenú «Tipo de acción» tiene iconos de 20 px, filas de 32 px y la marca ✓ estándar en el tipo activo. |
| S-Z11 | REQ-UX-01 | pasa | `test_SZ11_sin_entrada_panel_inferior_y_con_separadores` | Ver no ofrece el inferior y las cuatro separaciones se ven. |
| S-Z12 | REQ-EDT-07, REQ-UX-01 | pasa | `test_SZ12_todas_las_nuevas_marcadas_y_casillas_enteras` | nombres originales marcados y casillas dentro de cada fila. |
| S-Z13 | REQ-UX-01 | pasa | `test_SZ13_panel_cerrado_no_reconstruye_controles` | el panel oculto se prepara al consultarlo, no con cada colocación. |
| S-Z14 | REQ-UX-01 | pasa | `test_SZ14_propiedades_confirma_y_cancela_sesion` | Esc revierte dos cambios e Intro guarda el campo enfocado. |
| S-Z15 | REQ-EDT-13 | pasa | `test_SZ15_portapapeles_entre_formuladores` | Ctrl+C y Ctrl+V trasladan una fórmula entre dos editores. |
| S-Z16 | REQ-UX-01 | pasa | `test_SZ16_ver_comparte_dependencias_y_errores` | los dos controles de Ver reflejan la barra y la preferencia. |
| S-Z17 | REQ-EDT-02 | pasa | `test_SZ17_rama_a_la_misma_distancia` | alargar el gesto no cambia la distancia al crear la siguiente ficha. |
| S-Z2 | REQ-EDT-02 | pasa | `test_SZ2_correccion_valida_unica_y_verde` | corregir conserva la edición manual y resuelve duplicados. |
| S-Z3 | REQ-EDT-09 | pasa | `test_SZ3_detalle_en_ayuda_celda_naranja` | el motivo y la regla completos siguen disponibles en la celda cuando se escribe un nombre inválido. |
| S-Z4 | REQ-EDT-02 | pasa | `test_SZ4_orden_y_categoria_inicial` | ambos programadores siguen el mismo orden relativo. |
| S-Z5 | REQ-EDT-10 | pasa | `test_SZ5_ejemplos_solo_como_archivos_sin_firma` | se instalan una vez y abren como cualquier otro proyecto. |
| S-Z6 | REQ-EDT-02 | pasa | `test_SZ6_corregir_reservados_vacios_largos_y_signos` | la propuesta usa las reglas existentes también en casos límite. |
| S-Z7 | REQ-EDT-02 | pasa | `test_SZ7_edicion_manual_y_deshacer_en_celda` | la corrección no impide escribir y deshacer en el editor de celda. |
| S-Z8 | REQ-EDT-02 | pasa | `test_SZ8_categorias_en_todas_las_propiedades` | las ventanas reales utilizan el orden común sin perder sus controles. |
| S-Z9 | REQ-UX-01 | pasa | `test_SZ9_zoom_natural_con_y_sin_aviso` | el zoom conserva el ancho de la 1.1.5 y su alineación derecha. |

Pruebas sin caso asignado: setUpClass (test_clic_exterior_tras_arrastre.ClicExteriorNativo), test_banco_rendimiento.BancoRendimiento.test_edicion_se_mide_aunque_no_haya_cambios_de_situacion, test_banco_rendimiento.BancoRendimiento.test_entradas_booleanas_por_nombre, test_c1.TestC1SimulacionTrazaYAvisos.test_C101_consola_pastillas_0_1_barra_papel_etapas_y_margen_10px, test_c1.TestC1SimulacionTrazaYAvisos.test_C102_capsula_temporizador_en_qt_escena_y_dibujo_js, test_c1.TestC1SimulacionTrazaYAvisos.test_C103_leyenda_cabecera_estandar_y_capsula_temporizador, test_c1.TestC1SimulacionTrazaYAvisos.test_C104_traza_en_espanol_grafcet_y_dock_acotado_al_lienzo, test_c1.TestC1SimulacionTrazaYAvisos.test_C105_avisos_orden_natural_sin_prefijo_duplicado_tarjeta_y_coincidencias, test_c3.TestC3PropiedadesYRemates.test_C301_etapa_controles_320px_sin_scroll, test_c3.TestC3PropiedadesYRemates.test_C302_macroetapa_selector_tipo_y_tarjeta_compacta, test_c3.TestC3PropiedadesYRemates.test_C303_accion_booleana_alto_ajustado_y_sin_pastilla_duplicada, test_c3.TestC3PropiedadesYRemates.test_C304_submenu_tipo_accion_iconos_20px_y_origen_memoria_unificado, test_c3.TestC3PropiedadesYRemates.test_C305_favoritos_agrupados_con_tres_separadores, test_c3.TestC3PropiedadesYRemates.test_C306_buscador_compacto_lupa_sin_resultados_y_cabecera_navegacion, test_e11.RetoquesE11.test_auditoria_senala_en_un_dialogo_un_boton_comun_con_relleno_recortado, test_e11.RetoquesE11.test_botones_de_ambas_bandas_caben_tambien_con_salto_de_fila, test_e11.RetoquesE11.test_escribir_y_arrastrar_no_recoloca_ni_redimensiona_propiedades, test_e11.RetoquesE11.test_grafcet_ajusta_su_centro_a_una_linea_y_un_texto_a_su_borde, test_e11.RetoquesE11.test_guias_eligen_el_borde_o_centro_mas_cercano_segun_el_zoom, test_e11.RetoquesE11.test_temporizador_pendiente_se_puede_reabrir_y_completar, test_e11.RetoquesE11.test_texto_ajusta_a_otro_texto_y_al_cajetin_con_un_deshacer, test_e2.DecimalDirecto.test_decimal_con_precision_extra_redondea_sin_aviso_y_el_dominio_se_respeta, test_e2.VentanaE2.test_cambiar_de_modo_cierra_el_transporte_y_el_hilo_en_ambos_sentidos, test_e2.VentanaE2.test_corte_breve_directo_sigue_en_play_y_reanuda_el_intercambio, test_e2.VentanaE2.test_corte_breve_modbus_sigue_en_play_y_reanuda_el_intercambio, test_e2.VentanaE2.test_corte_largo_termina_en_error_con_reintentar, test_e2.VentanaE2.test_menu_de_variable_modbus_elimina_y_deshace_su_asignacion, test_e2.VentanaE2.test_supr_en_es_sin_confirmacion_respeta_usos_y_deshace_ambos_mapas, test_e2.VentanaE2.test_supr_no_elimina_si_el_foco_es_texto_o_se_simula, test_e4.EdicionAccionesE4.test_clic_en_cero_selecciona_doble_clic_edita_y_escape_cancela_el_campo, test_e4.EdicionAccionesE4.test_dibujo_selecciona_y_supr_es_un_paso_de_historial, test_e4.EdicionAccionesE4.test_el_campo_de_una_condicion_se_abre_con_doble_clic, test_e4.EdicionAccionesE4.test_el_limite_de_una_temporizada_tambien_pide_doble_clic, test_e4.EdicionAccionesE4.test_el_valor_de_evento_se_edita_sin_cambiar_su_evento, test_e4.EdicionAccionesE4.test_secuencia_repetida_con_cambios_de_accion_etapa_y_foco, test_e4.EdicionAccionesE4.test_supr_sobre_el_cero_en_propiedades_borra_la_accion_y_ctrl_z_la_recupera, test_e4.EdicionAccionesE4.test_teclado_y_menu_editan_el_campo, test_e6.EntradasE6.test_directa_satura_frente_a_un_unico_limite_y_registra_exceso_sin_limite, test_e6.EntradasE6.test_modbus_satura_despues_de_aplicar_signo_escala_y_redondeo, test_e6.VentanaE6.test_desactivar_no_sobrescribe_auto_cfg_si_cambia_durante_la_operacion, test_e6.VentanaE6.test_directa_mantiene_el_valor_en_pausa_y_play_y_registra_cada_tipo_una_vez, test_e6.VentanaE6.test_modbus_detecta_la_api_sin_auto_cfg_y_explicita_la_consola, test_e6.VentanaE6.test_modbus_no_cambia_el_selector_a_directa_y_no_conecta, test_e6.VentanaE6.test_modbus_si_desactiva_auto_cfg_y_no_conecta, test_e6.VentanaE6.test_separadores_en_el_primer_numerico_de_cada_lado_solo_con_ambos_grupos, test_e8.RetoquesE8.test_altas_con_icono_mas_del_color_de_su_papel, test_e8.RetoquesE8.test_ayuda_anchura_ajuste_y_posicion_interna, test_e8.RetoquesE8.test_cambiar_de_pestana_con_cambios_pide_confirmacion, test_e8.RetoquesE8.test_cancelar_restaura_inspector_plegado, test_e8.RetoquesE8.test_es_y_vuelta_a_planos_restaura_inspector, test_e8.RetoquesE8.test_esc_restaura_inspector_abierto, test_e8.RetoquesE8.test_grafcet_y_vuelta_a_planos_restaura_inspector, test_e8.RetoquesE8.test_guardar_restaura_inspector_abierto, test_e8.RetoquesE8.test_texto_directo_visible_y_separado_del_marco, test_geometria.Geometria.test_ajuste_de_simultaneidad_y_pegado_a_tramo_paralelo, test_geometria.Geometria.test_banderita_de_evento_no_aumenta_el_paso, test_geometria.Geometria.test_cajas_de_receptividad_y_comentario_de_transicion_girada, test_geometria.Geometria.test_choque_desplazamiento_por_rejilla_y_hueco_para_pegar, test_geometria.Geometria.test_equidistancia_reserva_la_columna_de_acciones, test_geometria.Geometria.test_gemma_posiciones_anclas_marcos_y_enlaces, test_geometria.Geometria.test_grupo_pegado_en_su_orden_y_colocacion_en_columna, test_n2_b1.TestN2B1.test_N2B1_01_iconos_medidas_y_boton_icono, test_n2_b1.TestN2B1.test_N2B1_02_hoja_global_spinbox_relleno_como_lineedit, test_n2_b1.TestN2B1.test_N2B1_03_hoja_global_foco_unificado_y_enlaces_acento, test_n2_b1.TestN2B1.test_N2B1_04_hoja_global_qmenu_indicator_uniforme, test_n2_b1.TestN2B1.test_N2B1_05_menu_grafcet_exclusivo_vs_casilla_y_sin_doble_marca, test_n2_b1.TestN2B1.test_N2B1_06_menu_grafcet_iconos_seccion_entera_o_ninguna, test_n2_b1.TestN2B1.test_N2B1_07_dialogo_base_cabecera_pie_y_modo_solo_cerrar, test_n2_b1.TestN2B1.test_N2B1_08_dialogo_base_scroll_vertical_nunca_horizontal_y_acotado, test_n2_b1.TestN2B1.test_N2B1_09_envoltorios_respetan_mocks_estaticos_qt, test_n2_b1.TestN2B1.test_N2B1_10_estilo_dialogos_viste_qinputdialog_cualquiera, test_n2_b2.TestN2B2.test_N2B2_01_barra_adaptable_ancha_y_espaciador, test_n2_b2.TestN2B2.test_N2B2_02_barra_adaptable_compacta_por_prioridad, test_n2_b2.TestN2B2.test_N2B2_03_barra_adaptable_desborde_respeta_prioridad_y_menu_mas, test_n2_b2.TestN2B2.test_N2B2_04_barra_adaptable_capsula_zoom_conserva_porcentaje, test_n2_b2.TestN2B2.test_N2B2_05_barra_adaptable_salto_fila_sin_solapes, test_n2_b2.TestN2B2.test_N2B2_06_zona_util_y_colocar_flotante, test_n2_b2.TestN2B2.test_N2B2_07_encajar_en_zona_util_no_tapa_escena, test_n2_b2.TestN2B2.test_N2B2_08_asegurar_visible_conserva_zoom_y_amplia_escena, test_n2_b2.TestN2B2.test_N2B2_09_politica_barras_identica_edicion_y_simulacion, test_n2_b2.TestN2B2.test_N2B2_10_elidir_centro_y_ayuda_emergente, test_n2_b2.TestN2B2.test_N2B2_11_numero_y_duracion_coma_decimal, test_n2_b2.TestN2B2.test_N2B2_12_describir_seleccion_y_terminos, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_01_acerca_de_dialogo_base_enlaces_petroleo_y_sin_corte, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_02_propiedades_archivo_un_formulario_sin_scroll_innecesario_y_textos, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_03_leyenda_dialogo_base_pie_margenes_y_sin_desborde, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_04_crear_hoja_dialogo_base_pie_y_combos_acotados, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_05_otra_escena_acciones_en_misma_fila_del_pie, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_06_dialogo_version_nueva_en_dialogo_base_con_botones_32px, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_07_dialogo_forzado_pie_a_sangre_y_sin_prefijo_recinto_duplicado, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_08_qinputdialog_tiene_ancho_comodo_y_combo_acotado, test_n2_c1.PruebasN2C1Dialogos.test_N2C1_09_avisar_en_errores_hojas_propiedades_e_instancia_respeta_parches, test_n2_c2.InterfazES.test_cabeceras_de_traer_senales_completas, test_n2_c2.InterfazES.test_configuracion_directa_con_catalogo_largo_y_milisegundos, test_n2_c2.InterfazES.test_contadores_y_pastilla_caben_conectados, test_n2_c2.InterfazES.test_grupos_vacios_y_limpieza_sin_uniones, test_n2_c2.InterfazES.test_lectura_directa_con_sangria_y_cifra_de_uniones, test_n2_c2.InterfazES.test_modbus_plegado_y_desplegado, test_n2_c2.InterfazES.test_pastilla_y_selector_no_se_solapan_en_ambos_modos, test_n2_c2.InterfazES.test_traer_avisa_una_vez_y_oculta_correccion_sin_datos, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_01_IM1_sin_variables_no_sobresale_en_640_y_853_al_150, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_02_decision_1_rotulo_variable_unificado_en_todas_las_acciones, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_03_banda_bloques_barra_adaptable_sin_solapes_ni_franja_blanca, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_04_rotulo_banda_elide_conservando_asignacion_e_iconos_deshacer_rehacer, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_05_ayudas_editor_numerico_booleano_y_evento, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_06_popup_variable_no_pisa_borde_ni_sale_de_ventana_flotante, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_07_catalogo_variables_sin_cortes_y_sin_scroll_sobrante, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_08_lupa_reserva_etapa_y_encuadra_enlace_sin_cortar, test_n2_c3a.PruebasN2C3aFlotantesYBloques.test_N2C3A_09_mp19_etiqueta_en_cabecera_ancho_unificado_y_limitada_con_margenes, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_01_decision_5_comentario_etapa_y_macro_en_varias_lineas, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_02_decision_7_tipo_etapa_e_inicial_y_encapsulante, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_03_barra_o_y_barra_y_desde_datos, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_04_titulo_expansion_recinto_y_parcial, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_05_h06_aviso_formula_margen_y_reserva_en_marco_ventana, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_06_h15_mp20_pc28_tarjeta_macro_sin_franjas_ni_repeticion, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_07_ia4_19_orden_forzado_sin_textos_repetidos, test_n2_c3b.PruebasN2C3bPropiedades.test_N2C3B_08_mp21_pc27_espaciado_formulario_y_limpieza_n1, test_n2_c4a.MarcoVentanaN2C4a.test_barra_menus_sin_desborde_en_perfiles_estrechos, test_n2_c4a.MarcoVentanaN2C4a.test_decision8_fusion_y_paleta_clara_fija, test_n2_c4a.MarcoVentanaN2C4a.test_envoltorios_dialogo_base_en_ventana, test_n2_c4a.MarcoVentanaN2C4a.test_menus_principales_con_menu_grafcet_y_orden, test_n2_c4a.MarcoVentanaN2C4a.test_pastilla_estado_y_boton_errores, test_n2_c4a.MarcoVentanaN2C4a.test_seleccion_barra_estado_y_alineacion_reloj, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_E04_IA2_10_barras_y_encuadre_al_simular, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_E16_H02_zoom_prioritario_y_buscador_no_solapan_barra, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_E20_DM22_DM24_DM25_MP24_DM12_PC36_H18_H24_ARQ02_simulacion, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_E25_PC10_MP06_MP08_DM55_encuadre_automatico, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_H07_DM33_IA2_19_menus_contextuales_exclusivas_y_marcas, test_n2_c4b.VistaDibujoYSimulacionN2C4b.test_H25_DM23_IA4_14_PC30_DM54_navegacion_carbon, test_n2_c5.PruebasN2C5Planos.test_01_barra_planos_decision6_prioridades_y_alturas, test_n2_c5.PruebasN2C5Planos.test_02_zoom_combo_fuente_normal_ajustar_y_consolas_porcentajes, test_n2_c5.PruebasN2C5Planos.test_03_encuadre_zona_util_caja_zoom_no_tapa_hoja, test_n2_c5.PruebasN2C5Planos.test_04_desplegable_unico_plantillas_y_formato_ordenado_sin_personalizado, test_n2_c5.PruebasN2C5Planos.test_05_dialogos_laminas_y_editor_plantilla_en_dialogo_base, test_n2_c5.PruebasN2C5Planos.test_06_propiedades_texto_sin_huecos_consolas_y_menu_hoja_dm34, test_n2_c6.GeometriaDibujoN2C6.test_E08_DM02_comentarios_largos_no_pisan_condicion_ni_entre_si, test_n2_c6.GeometriaDibujoN2C6.test_E08_choques_elementos_recibe_comentarios_sin_solapes, test_n2_c6.GeometriaDibujoN2C6.test_E08_comentario_no_pisa_caja_de_accion_ni_etapa_vecina, test_n2_c6.GeometriaDibujoN2C6.test_E08_comentario_sin_choques_mantiene_posicion_original, test_n2_c6.GeometriaDibujoN2C6.test_E08_dos_comentarios_en_la_misma_columna_conservan_su_altura, test_n2_c6.GeometriaDibujoN2C6.test_E24_MP09_PC07_seleccion_de_accion_abarca_condicion_evento_y_flechas, test_n2_c6.GeometriaDibujoN2C6.test_E24_MP10_PC34_calificadores_de_condicion_y_evento_comparten_linea_base, test_n2_c6.GeometriaDibujoN2C6.test_E24_PC07_seleccion_de_transicion_abarca_receptividad_y_designacion, test_n2_c6.GeometriaDibujoN2C6.test_E24_PC07_seleccion_de_transicion_horizontal_abarca_textos, test_n2_c6.GeometriaDibujoN2C6.test_arquitectura_sin_qt_en_geometria_ni_descriptores, test_n2_c6b.ConexionDibujoQtN2C6b.test_E08_comentario_transicion_con_temporizador_y_sin_choques, test_n2_c6b.ConexionDibujoQtN2C6b.test_E08_comentarios_en_escena_no_pisan_acciones_ni_entre_si, test_n2_c6b.ConexionDibujoQtN2C6b.test_E08_comentarios_sin_solapes_en_dibujo_js, test_n2_c6b.ConexionDibujoQtN2C6b.test_E24_linea_base_comun_y_bandera_evento_en_qt_y_js, test_n2_c6b.ConexionDibujoQtN2C6b.test_E24_marca_y_seleccion_acciones_en_escena, test_n2_c6b.ConexionDibujoQtN2C6b.test_E24_seleccion_transicion_vertical_horizontal_y_repetida_en_escena, test_n2_c6b.ConexionDibujoQtN2C6b.test_paridad_dibujar_y_dibujar_directo_con_comentarios_y_selecciones, test_n2_c7.PanelErroresBarraEstadoTests.test_clic_usa_asegurar_visible_y_hover_resalta, test_n2_c7.PanelErroresBarraEstadoTests.test_entradas_dos_lineas_franja_roja_y_ambar, test_n2_c7.PanelErroresBarraEstadoTests.test_posicion_acotada_scroll_y_cierre, test_n2_c7.PanelErroresBarraEstadoTests.test_sin_boton_errores_en_barra_y_menu_con_atajo, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_01_tarjetas_es_sin_subtitulos_repetidos, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_02_terminales_hueco_cable_y_quitar_junto_al_nombre, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_03_planos_conserva_estilo_v2_tras_cambio_escala, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_04_variables_multiseleccion_y_eliminar, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_05_tooltips_claros_y_compactos, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_06_foco_sin_doble_borde_y_teclado_vs_raton, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_07_checkboxes_visibles_y_sin_border_zero, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_08_acciones_separadas_re_unen_en_grupo, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_09_indicador_c_en_modbus_y_directa, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_10_transiciones_repetidas_naranja_y_diagnostico, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_11_lienzo_vacio_sin_barras_al_arranque, test_pulido_ciclo2.PulidoCiclo2Qt.test_PC2_13_separar_y_reunir_grupo_mixto_forzado_accion, test_pulido_ciclo2.TransicionesRepetidasNucleo.test_PC2_10_nucleo_detecta_etiqueta_transicion_repetida_y_permite_editar, test_pulido_ciclo2.TransicionesRepetidasNucleo.test_PC2_12_renombrar_transicion_con_otra_sin_etiqueta, test_pulido_ciclo3.Ciclo3Nucleo.test_PC3_08_colision_transicion_sin_label_no_interna_y_renombrado, test_pulido_ciclo3.Ciclo3Qt.test_PC3_01_menus_variables_sin_elija_ni_filtrar, test_pulido_ciclo3.Ciclo3Qt.test_PC3_02_conmutador_marca_blanca_solo_en_activo, test_pulido_ciclo3.Ciclo3Qt.test_PC3_03_duracion_asume_segundos_y_aplica_al_perder_foco, test_pulido_ciclo3.Ciclo3Qt.test_PC3_04_conexion_directa_sin_parpadeo_y_protege_pendiente, test_pulido_ciclo3.Ciclo3Qt.test_PC3_05_planos_oculta_error_vacio_y_lo_muestra_al_fallar, test_pulido_ciclo3.Ciclo3Qt.test_PC3_06_etiquetas_automaticas_transicion_y_renumerado, test_pulido_ciclo3.Ciclo3Qt.test_PC3_07_campo_etiqueta_bloqueado_doble_clic_y_esc, test_pulido_ciclo3.Ciclo3Qt.test_PC3_08b_forzados_sustituye_id_en_action_order, test_pulido_ciclo3.Ciclo3Qt.test_PC3_09_desborde_favoritos_alineado_izquierda, test_pulido_ciclo3.Ciclo3Qt.test_PC3_10_alternar_directo_modbus_directo_repuebla_terminales, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_01_c2_boton_simular_en_edicion_y_stop_al_simular, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_02_c7_consola_simulacion_estilo_tarjetas_y_cuatro_columnas, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_03_c8_c9_c9b_planos_vacio_barra_y_hojas_sin_duplicar, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_04_c10_es_sin_boton_volver_y_retorno_por_pestana, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_05_c13_modbus_cabecera_en_una_fila_y_texto_conectado, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_06_c15_traer_tabla_unica_con_sentido_auto_y_grupos_plegados, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_07_c17_config_directa_abierta_una_fila_y_cancelar_aceptar, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_08_cositas_b1_b2_b3_y_d1_d4, test_pulido_ciclo4.PulidoCiclo4Qt.test_PC4_09_candado_preparar_carga_y_refresco_catalogo, test_reglas_interfaz.ReglasArquitectura.test_ARQ01_todo_qdialog_deriva_de_dialogo_base, test_reglas_interfaz.ReglasArquitectura.test_ARQ02_sin_qinputdialog_ni_qmessagebox_directos, test_reglas_interfaz.ReglasArquitectura.test_ARQ03_sin_altura_fija_en_qlabel_con_wordwrap, test_reglas_interfaz.ReglasArquitectura.test_ARQ04_sin_resize_literal_en_dialogos, test_reglas_interfaz.ReglasArquitectura.test_ARQ05_botones_con_icono_declaran_iconsize, test_reglas_interfaz.ReglasArquitectura.test_ARQ06_descripciones_propiedades_desde_datos_por_tipo, test_reglas_interfaz.ReglasArquitectura.test_ARQ07_estilo_base_fijo_independiente_del_sistema, test_reglas_interfaz.ReglasArquitectura.test_ARQ08_control_pendientes_validos_y_activos, test_reglas_interfaz.ReglasArquitectura.test_ARQ09_ningun_combo_se_ensancha_con_el_contenido, test_sz_interfaz.InterfazZ.test_SZmas1_aviso_caduca_con_operaciones, test_sz_interfaz.InterfazZ.test_SZmas2_movimiento_no_recalcula, test_sz_interfaz.InterfazZ.test_SZmas3_nuevo_proyecto_y_otro_aviso, test_sz_interfaz.InterfazZ.test_SZmas4_franja_seleccion_nombre_borrado_y_estado, test_sz_interfaz.InterfazZ.test_SZmas5_recuento_ayuda_por_cambio_y_seleccion, test_t0b.TestT0bEstiloYComponentes.test_T0B01_fichas_color_alturas_radio_y_papeles_propuesta_10, test_t0b.TestT0bEstiloYComponentes.test_T0B02_cifras_tabulares_avance_identico_sin_propiedades_qss_invalidas, test_t0b.TestT0bEstiloYComponentes.test_T0B03_pastilla_booleana_widget_y_pintor, test_t0b.TestT0bEstiloYComponentes.test_T0B04_barra_papel_3_5x16_en_widget_pintor_e_icono, test_t0b.TestT0bEstiloYComponentes.test_T0B05_cabecera_y_pie_dialogo_orden_cancelar_aceptar, test_t0b.TestT0bEstiloYComponentes.test_T0B06_normalizar_botones_dialogo_reordena_qdialogbuttonbox, test_t0b.TestT0bEstiloYComponentes.test_T0B07_desplegable_acotado_a_300px_con_scroll, test_temporales_compuestas.BasesTemporalesCompuestas.test_coincidencia_lote_y_vencimiento_en_base_compuesta, test_temporales_compuestas.BasesTemporalesCompuestas.test_declared_state_rechaza_base_compuesta_verdadera, test_temporales_compuestas.BasesTemporalesCompuestas.test_etapas_conjuncion_disyuncion_y_negacion, test_temporales_compuestas.BasesTemporalesCompuestas.test_flanco_solo_o_en_base_compuesta_rechazado_con_texto_exacto, test_temporales_compuestas.BasesTemporalesCompuestas.test_mezcla_dos_etapas_y_p_imp_18_transitorio_no_reinicia, test_temporales_compuestas.BasesTemporalesCompuestas.test_mezcla_etapas_internas_y_salida_continua, test_temporales_compuestas.DobleNegacionVisual.test_dibujo_js_dibuja_barras_apiladas_y_compatibilidad, test_temporales_compuestas.DobleNegacionVisual.test_qt_y_descriptores_dibujan_dos_alturas_y_colores_independientes, test_temporales_compuestas.DobleNegacionVisual.test_view_norm_genera_niveles_apilados_e_ids_distintos, test_v2_e0.Bancos.test_genera_dos_imagenes_y_compara, test_v2_e0.Bancos.test_muestra_de_cada_operacion, test_v2_e0.ProyectoReferencia.test_construye_valida_y_simula_diez_pasos, test_vocabulario.Vocabulario.test_detecta_rotulos_y_respeta_los_atajos_de_qt, test_vocabulario.Vocabulario.test_vocabulario_de_escritorio

## Revisión bidireccional del paquete

Referencias que el paquete declara en un solo sentido. No son errores: el documento 11 no exige simetría fila a fila. Se listan para que el revisor decida si deben completarse.

- **requisito→caso sin retorno** (20): REQ-SEM-04→T-04c, REQ-SEM-08→T-24a, REQ-EXP-01→T-09c, REQ-JER-01→T-04c, REQ-JER-07→T-24a, REQ-EDT-03→T-04c, REQ-EDT-09→T-09c, REQ-EDT-12→T-25a, REQ-SIM-02→T-10b, REQ-SIM-03→T-02a, REQ-SIM-03→T-02b, REQ-SIM-03→T-02c, REQ-SIM-05→T-04a, REQ-SIM-08→T-08a, REQ-SIM-08→T-08b, REQ-SIM-08→T-16a, REQ-DAT-04→T-23c, REQ-DAT-05→T-24b, REQ-ARQ-01→T-24a, REQ-ROB-01→T-08b
- **caso→requisito sin retorno** (23): T-01c→REQ-SEM-01, T-01c→REQ-ACT-02, T-01d→REQ-SEM-01, T-01d→REQ-MOD-04, T-03d→REQ-SEM-03, T-05b→REQ-EVT-03, T-06a→REQ-SEM-02, T-06a→REQ-SEM-04, T-06b→REQ-SEM-02, T-06b→REQ-SEM-04, T-06c→REQ-SEM-03, T-07a→REQ-ACT-01, T-07b→REQ-ACT-02, T-07c→REQ-ACT-02, T-12c→REQ-ACT-01, T-12e→REQ-TMP-02, T-12f→REQ-TMP-02, T-13d→REQ-TMP-02, T-13d→REQ-SEM-04, T-18e→REQ-JER-04, T-18e→REQ-ACT-02, T-23f→REQ-SIM-04, T-23f→REQ-DAT-04
- **caso inexistente** (0): ninguna
- **requisito inexistente** (0): ninguna
