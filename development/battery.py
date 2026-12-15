#!/usr/bin/env python3
"""Compara três pares de medições do PowerTOP em watts."""
import argparse
import csv
import math
from pathlib import Path
import statistics


def compare(path):
    with path.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 3 or [r["ordem"] for r in rows] not in (["AB","BA","AB"], ["BA","AB","BA"]):
        raise ValueError("Use três pares em ordem alternada")
    gains = []
    for r in rows:
        a, b = float(r["base_w"]), float(r["economia_w"])
        if any(not math.isfinite(v) or v <= 0 for v in [a, b]):
            raise ValueError("Potência inválida")
        for field in ("base_csv", "economia_csv"):
            file = path.parent / r[field]
            if not file.is_file() or not file.stat().st_size:
                raise ValueError("Falta a medição bruta")
        gains.append(100 * (a-b) / a)
    return gains, statistics.median(gains)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    values, result = compare(parser.parse_args().csv)
    print("Pares", ", ".join(f"{v:.2f}%" for v in values))
    print(f"Redução mediana {result:.2f}% · meta de engenharia de 10% " + ("atingida" if result >= 10 else "pendente"))
