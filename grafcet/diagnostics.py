"""Catálogo de diagnósticos (documento 08) y códigos propuestos por la implementación.

Cada diagnóstico conserva código, gravedad, elemento, evidencia y una corrección
recomendada (REQ-EDT-09, REQ-SIM-08). Los códigos marcados con origen distinto de
"08" están citados en otros documentos o son propuestas P-IMP-01 (hallazgo H-01).
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field
from typing import Any

# Gravedades: "error" impide iniciar; "bloqueo" impide iniciar por capacidad no
# cerrada; "pausa" detiene una ejecución conservando el contexto; "advertencia"
# solo informa.
CATALOGO: dict[str, tuple[str, str, str]] = {
    # código: (gravedad, origen, corrección recomendada)
    "D-REF": ("error", "08", "Vuelve a elegir el elemento al que apunta la referencia."),
    "D-ID": ("error", "08", "Revisa el elemento duplicado o recupera una copia válida del archivo."),
    "D-TIPO": ("error", "08", "Revisa el tipo de los valores de la fórmula o de la variable de destino."),
    "D-UNIDAD": ("error", "08", "Usa valores con unidades compatibles."),
    "D-NUM": ("error", "08", "Revisa el rango, la precisión o el divisor."),
    "D-EXP-PENDIENTE": ("bloqueo", "08", "Completa la expresión con los bloques de la paleta."),
    "D-SEM-PENDIENTE": ("bloqueo", "08", "Revisa el ajuste correspondiente en Ajustes de simulación."),
    "D-LOTE": ("error", "08", "Indica si los cambios ocurren a la vez o en secuencia."),
    "D-ESCRITURA-CONFLICTO": ("error", "08", "Cambia las condiciones para evitar asignaciones contradictorias."),
    "D-MODO-SALIDA": ("error", "08", "Usa un solo tipo de acción para esta variable."),
    "D-FORZADO-CONFLICTO": ("bloqueo", "08", "Evita que las órdenes de forzado contradictorias coincidan."),
    "D-FORZADO-RECINTO": ("error", "hoja 08, 7.4", "Fuerza el recinto solo cuando su encapsulante esté activa."),
    "D-JERARQUIA-RAMA": ("error", "hoja 08, 7.5", "Sincroniza las ramas antes de la etapa de salida."),
    "D-JERARQUIA-CICLO": ("bloqueo", "08", "Quita la relación que cierra el ciclo en la jerarquía."),
    "D-LIM-EVOL": ("pausa", "08", "Revisa las receptividades de las transiciones que se repiten."),
    "D-TRAZA-LIM": ("pausa", "08", "Guarda la traza que necesites y reinicia la simulación."),
    "D-INSTANTANEA-INCOMPATIBLE": ("error", "08", "Abre el proyecto con el que guardaste el estado."),
    "D-INSTANTANEA-FASE": ("error", "08", "Deja que la simulación llegue a una situación estable antes de guardar."),
    "D-FORMATO": ("error", "08", "Revisa los datos indicados o recupera una copia válida del archivo."),
    "D-INTEGRIDAD": ("error", "08", "Recupera una copia válida del archivo."),
    # Citados fuera del catálogo de 08 (H-01)
    "D-EXP-DIVERGENTE": ("bloqueo", "09", "Elige si quieres conservar el texto o la fórmula guardada."),
    "D-ESCRITURA-ROL": ("error", "05", "Elige una variable que puedas cambiar con esta operación."),
    "D-TIPO-EVENTO": ("error", "11", "Configura el evento en una acción memorizada."),
    "D-PROPIETARIO": ("error", "11", "Asigna el elemento a un solo propietario."),
    "D-RUTA": ("error", "09", "Elige un archivo dentro de la carpeta del proyecto."),
    "D-LIM-DATOS": ("error", "10", "Reduce el tamaño o la complejidad de los datos."),
    # Propuestos por la implementación (P-IMP-01), pendientes de ratificación
    "D-SIMULTANEIDAD": ("error", "REQ-MOD-03", "Une una sola transición con las etapas anteriores o siguientes."),
    "D-BARRA-SUELTA": ("advertencia", "REQ-MOD-03", "Une la barra a lo que va por encima y por debajo, o elimínala."),
    "D-ALTERNANCIA": ("error", "P-IMP-01", "Inserta la transición o la etapa intermedia."),
    "D-NOMBRE-COLISION": ("error", "P-IMP-01", "Elige un nombre que todavía no esté en uso."),
    "D-JERARQUIA-INICIAL": ("error", "P-IMP-01", "Revisa las etapas iniciales del recinto y de su encapsulante."),
    "D-RECINTO-SIN-ENLACE": (
        "advertencia", "N-115", "Marca con * la etapa que debe activarse al entrar en la encapsulante.",
    ),
    "D-RECINTO-ACTIVIDAD": (
        "advertencia", "N-115", "Revisa las etapas activas del recinto y de su encapsulante.",
    ),
    "D-ENTRADA-SIN-VALOR": ("error", "P-IMP-01", "Indica el valor inicial de la entrada en el escenario."),
    "D-CAPACIDAD-NO-SOPORTADA": ("bloqueo", "P-IMP-01", "Consulta el detalle técnico sobre esta limitación."),
    "D-DEPENDENCIA-CRUZADA": (
        "error", "hoja 08, 2.2", "Usa una variable auxiliar o separa las asignaciones en evoluciones distintas.",
    ),
}

GRAVEDADES_QUE_IMPIDEN_INICIO = {"error", "bloqueo"}


@dataclass
class Diagnostic:
    code: str
    message: str
    element: str | None = None
    field: str | None = None
    question: str | None = None  # U-xx o H-xx cuando el bloqueo depende de una cuestión
    evidence: dict[str, Any] = dc_field(default_factory=dict)
    severity: str | None = None  # permite rebajar a "advertencia" un código del catálogo

    def __post_init__(self) -> None:
        if self.code not in CATALOGO:
            raise ValueError(f"código de diagnóstico desconocido: {self.code}")
        if self.severity is None:
            self.severity = CATALOGO[self.code][0]

    @property
    def correction(self) -> str:
        return CATALOGO[self.code][2]

    @property
    def blocks_start(self) -> bool:
        return self.severity in GRAVEDADES_QUE_IMPIDEN_INICIO

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"code": self.code, "severity": self.severity, "message": self.message,
                             "correction": self.correction}
        if self.element is not None:
            d["element"] = self.element
        if self.field is not None:
            d["field"] = self.field
        if self.question is not None:
            d["question"] = self.question
        if self.evidence:
            d["evidence"] = self.evidence
        return d

    def __str__(self) -> str:
        loc = f" [{self.element}]" if self.element else ""
        q = f" ({self.question})" if self.question else ""
        return f"{self.code}{q}{loc}: {self.message}"


class DiagnosticError(Exception):
    """Excepción que transporta uno o varios diagnósticos."""

    def __init__(self, *diags: Diagnostic) -> None:
        super().__init__("; ".join(str(d) for d in diags))
        self.diagnostics = list(diags)


def has_blocking(diags: list[Diagnostic]) -> bool:
    return any(d.blocks_start for d in diags)


def codes(diags: list[Diagnostic]) -> list[str]:
    return [d.code for d in diags]
