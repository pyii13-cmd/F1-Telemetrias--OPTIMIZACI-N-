"""Punt d'entrada inicial: comprovar les dades locals, sense fer optimització."""

import csv
from collections import Counter
from pathlib import Path


def main():
    arrel = Path(__file__).resolve().parent
    ruta = arrel / "data/voltes_espanya_2024.csv"
    with ruta.open(encoding="utf-8", newline="") as fitxer:
        voltes = list(csv.DictReader(fitxer))

    print("Projecte F1: base inicial — GP d'Espanya 2024, carrera")
    print(f"Registres de voltes: {len(voltes)}")
    print(f"Pilots: {len({v['Driver'] for v in voltes})}")
    print(f"Escuderies: {len({v['Team'] for v in voltes})}")
    print("Compostos:", ", ".join(sorted({v['Compound'] for v in voltes})))
    print("\nRegistres per escuderia (inclouen voltes encara sense filtrar):")
    for equip, n in sorted(Counter(v["Team"] for v in voltes).items()):
        print(f"  {equip}: {n}")
    print("\nSegüent pas: entendre les columnes i acordar els filtres de qualitat.")


if __name__ == "__main__":
    main()
    