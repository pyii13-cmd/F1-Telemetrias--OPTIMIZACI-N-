"""Converteix la còpia JSON inclosa a un CSV petit. No descarrega ni filtra voltes."""

import csv
import json
from pathlib import Path
from model_temps import corregir_combustible

ARREL = Path(__file__).resolve().parents[1]

# Clau del fitxer d'origen: nom llegible de la columna al nostre projecte.
COLUMNES = {
    "drv": "Driver", "dNum": "DriverNumber", "team": "Team",
    "lap": "LapNumber", "time": "LapTime_s", "compound": "Compound",
    "life": "TyreLife", "stint": "Stint", "fresh": "FreshTyre",
    "pin": "PitInTime_s", "pout": "PitOutTime_s", "status": "TrackStatus",
    "iacc": "IsAccurate", "del": "Deleted", "ff1G": "FastF1Generated",
}


def preparar():
    origen = ARREL / "data/raw/espanya_2024_carrera.json"
    dades = json.loads(origen.read_text(encoding="utf-8"))
    n = len(dades["drv"])
    if any(len(dades[clau]) != n for clau in COLUMNES):
        raise ValueError("Les columnes del JSON no tenen la mateixa longitud.")

    desti = ARREL / "data/voltes_espanya_2024.csv"
    with desti.open("w", newline="", encoding="utf-8") as fitxer:
        writer = csv.DictWriter(fitxer, fieldnames=list(COLUMNES.values()))
        writer.writeheader()
        for i in range(n):
            fila = {}
            for clau, nom in COLUMNES.items():
                valor = dades[clau][i]
                # L'arxiu públic representa alguns absents amb la cadena 'None'.
                fila[nom] = "" if valor is None or valor == "None" else valor
            writer.writerow(fila)
    print(f"CSV generat: {n} files. No s'ha eliminat cap volta.")


def preparar_voltes_model():
    entrada = ARREL / "data/voltes_espanya_2024.csv"
    sortida = ARREL / "data/voltes_model.csv"

    with entrada.open(encoding="utf-8", newline="") as fitxer:
        lector = csv.DictReader(fitxer)
        columnes = list(lector.fieldnames)
        voltes = list(lector)

    seleccionades = []

    for volta in voltes:
        # Descartem observacions sense les dades essencials.
        if any(
            volta[camp] == ""
            for camp in ("LapNumber", "LapTime_s", "TyreLife")
        ):
            continue

        # Primera volta de carrera: sortida, acceleració i trànsit inicial.
        if float(volta["LapNumber"]) <= 1:
            continue

        # Excloem les voltes d'entrada i de sortida de boxes.
        if volta["PitInTime_s"] != "" or volta["PitOutTime_s"] != "":
            continue

        # Filtres inicials de qualitat i estat de pista.
        if volta["IsAccurate"] != "True":
            continue

        if volta["Deleted"] != "False":
            continue

        if volta["FastF1Generated"] != "False":
            continue

        if volta["TrackStatus"] != "1":
            continue

        if volta["Compound"] not in ("SOFT", "MEDIUM", "HARD"):
            continue

        # Conservem el temps observat i afegim una columna corregida.
        fila = volta.copy()
        fila["LapTime_corregit_s"] = round(
            corregir_combustible(
                float(volta["LapTime_s"]),
                float(volta["LapNumber"]),
            ),
            6,
        )
        seleccionades.append(fila)

    columnes.append("LapTime_corregit_s")

    with sortida.open("w", encoding="utf-8", newline="") as fitxer:
        writer = csv.DictWriter(fitxer, fieldnames=columnes)
        writer.writeheader()
        writer.writerows(seleccionades)

    print(f"Voltes originals: {len(voltes)}")
    print(f"Voltes seleccionades: {len(seleccionades)}")
    print(f"Voltes excloses: {len(voltes) - len(seleccionades)}")
    print(f"Dades per ajustar el model: {sortida}")

if __name__ == "__main__":
    preparar()
    preparar_voltes_model()
