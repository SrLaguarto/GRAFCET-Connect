"""Auditoría completa de maquetación sobre los 12 perfiles reales de Windows (`tools/hoja_contactos.PERFILES`).

Uso:
    python tools/auditoria_completa.py
    python tools/auditoria_completa.py --sin-excepciones-n2
    python tools/auditoria_completa.py --json ruta/informe.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if str(RAIZ / "tests") not in sys.path:
    sys.path.insert(0, str(RAIZ / "tests"))

from tools import hoja_contactos as HC  # noqa: E402
import test_auditoria_maquetacion as aud  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audita todas las pantallas de GRAFCET Connect en los 12 perfiles reales.")
    ap.add_argument("--sin-excepciones-n2", action="store_true", help="Muestra también los hallazgos anotados en EXCEPCIONES_N2.")
    ap.add_argument("--perfil", action="append", default=[], help="Limita a uno o más nombres de PERFILES.")
    ap.add_argument("--paralelo", type=int, default=3, help="Número máximo de subprocesos en paralelo (por defecto 3).")
    ap.add_argument("--json", metavar="RUTA", help="Guarda el detalle en JSON.")
    args = ap.parse_args(argv)

    perfiles = tuple(p for p in HC.PERFILES if not args.perfil or p[0] in args.perfil)
    if not perfiles:
        print("Ningún perfil coincide con --perfil.", file=sys.stderr)
        return 2

    t0 = time.monotonic()
    res = aud.ejecutar_perfiles_en_subprocesos(perfiles, max_paralelo=max(1, args.paralelo), progreso=True)
    dur = time.monotonic() - t0
    incluir_n2 = not args.sin_excepciones_n2

    pendientes: dict[str, list[str]] = {}
    aprobados = 0
    perdonados_n2 = 0
    for regla, items in res["hallazgos"].items():
        malos = []
        for h in items:
            if aud.permitida(regla, h, incluir_n2=False):
                aprobados += 1
            elif aud.permitida(regla, h, incluir_n2=True):
                if incluir_n2:
                    perdonados_n2 += 1
                else:
                    malos.append(h)
            else:
                malos.append(h)
        if malos:
            pendientes[regla] = malos

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {
                    "duracion_s": round(dur, 2),
                    "perfiles": [p[0] for p in perfiles],
                    "vistas": len(res["vistas"]),
                    "aprobados": aprobados,
                    "perdonados_n2": perdonados_n2,
                    "hallazgos": res["hallazgos"],
                    "sin_cubrir": pendientes,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    total_sin_cubrir = sum(len(v) for v in pendientes.values())
    print(f"Auditoría completa: {len(perfiles)} perfiles, {len(res['vistas'])} capturas lógicas en {dur:.1f}s")
    print(f"Aprobados (EXCEPCIONES): {aprobados} | Anotados N2 (EXCEPCIONES_N2): {perdonados_n2} | Fallos sin cubrir: {total_sin_cubrir}")
    for regla, malos in pendientes.items():
        print(f"\n[{regla}] ({len(malos)}):")
        for h in malos[:40]:
            print(f"  - {h}")
        if len(malos) > 40:
            print(f"  ... y {len(malos) - 40} más")
    return 1 if total_sin_cubrir else 0


if __name__ == "__main__":
    raise SystemExit(main())
