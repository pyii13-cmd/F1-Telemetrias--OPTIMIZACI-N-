import csv
from pathlib import Path

# Localitzem les carpetes respecte d'aquest script.
ARREL = Path(__file__).resolve().parents[1]
entrada = ARREL / "data/voltes_espanya_2024.csv"
sortida = ARREL / "data/cobertura_pneumatics.csv"

with entrada.open(encoding="utf-8", newline="") as fitxer:
    voltes = list(csv.DictReader(fitxer))

escuderies = sorted({v["Team"] for v in voltes})
compostos = ["SOFT", "MEDIUM", "HARD"]

# Filtres inicials per explorar la cobertura.
# Encara no garanteixen que una volta sigui adequada per estimar degradació.
def volta_util(v):
    return (
        v["LapTime_s"] != ""
        and float(v["LapNumber"]) > 1
        and v["IsAccurate"] == "True"
        and v["Deleted"] == "False"
        and v["FastF1Generated"] == "False"
        and v["TrackStatus"] == "1"
        and v["PitInTime_s"] == ""
        and v["PitOutTime_s"] == ""
        and v["TyreLife"] != ""
    )

taula = []

for equip in escuderies:
    for compost in compostos:
        # Observacions originals d'aquesta combinació.
        originals = [
            v for v in voltes
            if v["Team"] == equip and v["Compound"] == compost
        ]

        # Observacions que passen els filtres inicials.
        utils = [v for v in originals if volta_util(v)]

        # Identifiquem el stint amb pilot + número de stint.
        # El stint 1 d'un pilot és diferent del stint 1 del seu company.
        stints = {
            (v["Driver"], v["Stint"])
            for v in utils if v["Stint"] != ""
        }

        edats = [float(v["TyreLife"]) for v in utils]

        taula.append({
            "Escuderia": equip,
            "Compost": compost,
            "Voltes_totals": len(originals),
            "Voltes_utils": len(utils),
            "Stints_representats": len(stints),
            "Edat_min": min(edats) if edats else "",
            "Edat_max": max(edats) if edats else "",
        })

with sortida.open("w", encoding="utf-8", newline="") as fitxer:
    writer = csv.DictWriter(fitxer, fieldnames=list(taula[0]))
    writer.writeheader()
    writer.writerows(taula)

for fila in taula:
    print(
        f"{fila['Escuderia']:<18} "
        f"{fila['Compost']:<7} "
        f"voltes útils: {fila['Voltes_utils']:>3} | "
        f"stints: {fila['Stints_representats']}"
    )

print(f"\nTaula guardada a: {sortida}")