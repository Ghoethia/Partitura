"""Ejecuta los escenarios y guarda las métricas del informe.

Uso, desde la raíz del proyecto:

    python -m partitura
"""

from __future__ import annotations

import json
from pathlib import Path

from partitura.escenarios import ejecutar_todos, tabla


def main() -> None:
    datos = ejecutar_todos()
    destino = Path(__file__).resolve().parents[1] / "resultados" / "metricas.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(tabla(datos))
    print(f"\nMétricas escritas en {destino}")


if __name__ == "__main__":
    main()
