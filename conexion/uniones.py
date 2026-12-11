"""Identidad y compatibilidad de las uniones con el simulador de fábricas."""
from dataclasses import dataclass


TIPOS = {"bit": "bool", "int": "int", "float": "decimal"}
PAPELES = {"input": "input", "output": "output"}


@dataclass
class Union:
    variable: str
    id: str
    nombre: str
    tipo: str
    papel: str
    motivo: str = ""

    def redondea_salida(self, variable) -> bool:
        """True si una salida Decimal está unida a una señal entera del simulador."""
        return (
            variable is not None
            and self.papel == "output"
            and variable["role"] == "output"
            and self.tipo.lower() == "int"
            and variable["type"]["kind"] == "decimal"
        )

    def compatible(self, variable):
        if variable is None or variable["role"] != self.papel:
            return False
        return variable["type"]["kind"] == TIPOS.get(self.tipo.lower()) or self.redondea_salida(variable)

    @property
    def area(self):
        return "directo"

    @property
    def direccion(self):
        return self.id

    @property
    def formato(self):
        return "BOOL" if self.tipo.lower() == "bit" else "REAL"

    @property
    def escala(self):
        return "1"


def aviso_decimal_entero(nombre_var: str, nombre_senal: str) -> str:
    """Aviso cuando una salida Decimal está unida a una señal entera del simulador."""
    return (
        f"«{nombre_var}» es Decimal y la señal «{nombre_senal}» del simulador es entera: "
        "se enviará redondeado al entero más cercano."
    )


def avisos_redondeo_directo(config, doc) -> list[tuple[str, str, str]]:
    """Lista de (variable_id, nombre_variable, mensaje) para salidas Decimal unidas a señales Int en directa."""
    if config is None or doc is None or config.modo != "directo":
        return []
    variables = {v["id"]: v for v in doc.get("variables", [])}
    out = []
    for union in config.uniones:
        if union.motivo:
            continue
        variable = variables.get(union.variable)
        if union.redondea_salida(variable):
            out.append((union.variable, variable["name"], aviso_decimal_entero(variable["name"], union.nombre)))
    return out
