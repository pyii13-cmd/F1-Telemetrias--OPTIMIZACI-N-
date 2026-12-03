# Llegim els coeficients i escrivim les estratègies en format CSV.
import csv

# Generem totes les seqüències sense repetir compost i totes les voltes de parada.
from itertools import permutations, combinations

# fsum suma els costos reduint diferències numèriques per l'ordre de suma.
import math

# Construïm rutes relatives a la carpeta principal del projecte.
from pathlib import Path

# Reutilitzem les hipòtesis ja acordades al fitxer del model.
from model_temps import PERDUA_BOXES_S, GUANY_COMBUSTIBLE_S_PER_VOLTA

ARREL = Path(__file__).resolve().parents[1]
VOLTESCARRERA = 66
ESCUDERIA = "Alpine"
PILOTS = ("GAS", "OCO")
PARADES_A_COMPARAR = (1, 2)

# ESCENARI SIMPLIFICAT: un joc de cada compost, amb aquest ús anterior.
# No és una reconstrucció de tot l'inventari real del cap de setmana.
# Soft comença amb 3 voltes prèvies: a la seva primera volta tindrà edat 4.
JOCS = {"SOFT": 3, "MEDIUM": 0, "HARD": 0}

# Referències històriques per avaluar amb el MATEIX model, no temps reals de carrera.
REFERENCIES = {
    "GAS": (("SOFT", "MEDIUM", "HARD"), (14, 24, 28)),
    "OCO": (("SOFT", "MEDIUM", "HARD"), (13, 24, 29)),
}


def carregar_models(ruta):
    # Cada entrada identifica el pilot i el compost; no usem el CSV de validació.
    models = {}
    with ruta.open(encoding="utf-8", newline="") as fitxer:
        lector = csv.DictReader(fitxer)
        camps = {"Team", "Driver", "Compound", "b_s", "d_s_per_volta",
                 "Edat_ref", "Edat_min", "Edat_max"}
        if not camps.issubset(lector.fieldnames or []):
            raise ValueError("El CSV d'ajustos no conté les columnes necessàries.")
        for fila in lector:
            if fila["Team"] != ESCUDERIA or fila["Driver"] not in PILOTS:
                continue
            if fila["Compound"] not in JOCS:
                continue
            clau = (fila["Driver"], fila["Compound"])

            # Més d'un stint d'un mateix compost requeriria decidir com combinar models.
            if clau in models:
                raise ValueError(f"Hi ha diversos ajustos per a {clau}; no els agrupem automàticament.")
            models[clau] = {camp: float(fila[camp]) for camp in
                           ("b_s", "d_s_per_volta", "Edat_ref", "Edat_min", "Edat_max")}
            if not all(math.isfinite(v) for v in models[clau].values()):
                raise ValueError(f"Coeficients no finits a {clau}.")

    # Necessitem els tres compostos dels dos pilots per a aquest escenari concret.
    for pilot in PILOTS:
        for compost in JOCS:
            if (pilot, compost) not in models:
                raise ValueError(f"Falta l'ajust de {pilot} amb {compost}.")
    return models


def cost_stint(model, n_voltes, us_previ):
    # A la volta k del stint, l'edat és us_previ + k, amb k=1,...,n_voltes.
    # La primera predicció utilitza l'edat us_previ + 1.
    primer_temps = model["b_s"] + model["d_s_per_volta"] * (us_previ + 1 - model["Edat_ref"])

    # Sumem la progressió: primer + (primer+d) + ... + (primer+(n-1)d).
    # És equivalent a sumar cada volta, però evita repetir el mateix bucle milers de vegades.
    return n_voltes * primer_temps + model["d_s_per_volta"] * n_voltes * (n_voltes - 1) / 2


def avaluar_estrategia(pilot, sequencia, durades, models):
    # Comprovem les restriccions de l'escenari abans de calcular-ne el cost.
    if len(sequencia) != len(durades) or len(sequencia) not in (2, 3):
        raise ValueError("L'escenari considera dos o tres stints.")
    if len(set(sequencia)) != len(sequencia) or any(c not in JOCS for c in sequencia):
        raise ValueError("Només hi ha un joc de cada compost a l'escenari.")
    if sum(durades) != VOLTESCARRERA or any(not isinstance(n, int) or n < 1 for n in durades):
        raise ValueError("Les durades han de ser enters positius que sumin 66.")

    costos = []
    fora_inferior = 0
    fora_superior = 0
    for compost, n in zip(sequencia, durades):
        model = models[(pilot, compost)]
        us_previ = JOCS[compost]
        costos.append(cost_stint(model, n, us_previ))

        # Comptem les prediccions fora del suport observat; NO les presentem com a validades.
        for edat in range(us_previ + 1, us_previ + n + 1):
            if edat < model["Edat_min"]:
                fora_inferior += 1
            if edat > model["Edat_max"]:
                fora_superior += 1

    # Recuperem una estimació en escala de temps de carrera restant el guany de combustible.
    # La correcció es va SUMAR abans de l'ajust. Ara la RESTEM una sola vegada.
    # La suma (volta-1) de la volta 1 a la 66 és 66*65/2.
    guany_combustible = GUANY_COMBUSTIBLE_S_PER_VOLTA * VOLTESCARRERA * (VOLTESCARRERA - 1) / 2
    rodament_corregit = math.fsum(costos)
    n_parades = len(sequencia) - 1
    total = rodament_corregit - guany_combustible + PERDUA_BOXES_S * n_parades

    # Una parada es fa al final de les voltes acumulades de cada stint excepte l'últim.
    parades = []
    acumulades = 0
    for n in durades[:-1]:
        acumulades += n
        parades.append(acumulades)

    return {
        "Pilot": pilot, "Parades": n_parades,
        "Sequencia": " > ".join(sequencia),
        "Durades": " + ".join(str(n) for n in durades),
        "Voltes_parada": ", ".join(str(v) for v in parades),
        "Rodament_corregit_s": rodament_corregit,
        "Guany_combustible_s": guany_combustible,
        "Perdua_boxes_s": PERDUA_BOXES_S * n_parades,
        "Temps_total_model_s": total,
        "Voltes_extrap_inferior": fora_inferior,
        "Voltes_extrap_superior": fora_superior,
    }


def generar_durades(n_parades):
    # Escollim una o dues voltes de parada entre 1 i 65, ordenades i sense repetició.
    for parades in combinations(range(1, VOLTESCARRERA), n_parades):
        # Afegim inici i final: les diferències són les durades dels stints.
        limits = (0,) + parades + (VOLTESCARRERA,)
        yield tuple(limits[i + 1] - limits[i] for i in range(len(limits) - 1))


def guardar_csv(ruta, files):
    # Substituïm el CSV anterior; no dupliquem registres en reexecutar.
    with ruta.open("w", encoding="utf-8", newline="") as fitxer:
        writer = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        writer.writeheader()
        writer.writerows(files)


def main():
    # Aquest CSV conté els ajustos amb totes les observacions de cada grup.
    ruta_models = ARREL / "resultats/taules/ajustos_alpine.csv"
    if not ruta_models.exists():
        raise FileNotFoundError("Falta resultats/taules/ajustos_alpine.csv. Executa src/ajustar_degradacio.py.")
    models = carregar_models(ruta_models)
    resum = []
    ranking = []

    # Cada pilot s'optimitza independentment: no modelem conflictes de boxes entre companys.
    for pilot in PILOTS:
        seq_real, dur_real = REFERENCIES[pilot]
        referencia = avaluar_estrategia(pilot, seq_real, dur_real, models)
        fila_ref = referencia.copy()
        fila_ref.update({"Cas": "Estrategia_historica_en_el_model", "Alternatives": "",
                         "Empats_optims": "", "Diferencia_referencia_model_s": 0.0})
        resum.append(fila_ref)

        for n_parades in PARADES_A_COMPARAR:
            candidates = []

            # permutations genera totes les seqüències de dos o tres compostos diferents.
            for sequencia in permutations(JOCS, n_parades + 1):
                for durades in generar_durades(n_parades):
                    candidates.append(avaluar_estrategia(pilot, sequencia, durades, models))

            # Ordenem pel temps; per als empats usem l'ordre Soft, Medium, Hard.
            # Aquest desempat és convencional: no afegeix informació de rendiment.
            ordre_compostos = {c: i for i, c in enumerate(JOCS)}
            candidates.sort(key=lambda f: (f["Temps_total_model_s"],
                            tuple(ordre_compostos[c] for c in f["Sequencia"].split(" > ")),
                            f["Durades"]))
            millor = candidates[0]
            n_empats = sum(abs(f["Temps_total_model_s"] - millor["Temps_total_model_s"]) < 1e-8
                          for f in candidates)
            fila = millor.copy()
            fila.update({"Cas": f"Millor_{n_parades}_parades", "Alternatives": len(candidates),
                         "Empats_optims": n_empats,
                         "Diferencia_referencia_model_s": millor["Temps_total_model_s"] - referencia["Temps_total_model_s"]})
            resum.append(fila)

            # Conservem les deu primeres de cada categoria per veure alternatives properes.
            for lloc, candidata in enumerate(candidates[:10], start=1):
                fila_top = candidata.copy()
                fila_top["Posicio_categoria"] = lloc
                ranking.append(fila_top)

            print(f"{pilot} | {n_parades} parada/es | {millor['Sequencia']} | "
                  f"durades: {millor['Durades']} | parar a: {millor['Voltes_parada']} | "
                  f"temps model: {millor['Temps_total_model_s']:.3f} s | "
                  f"empats: {n_empats} | extrapolació superior: {millor['Voltes_extrap_superior']} voltes")

    # Guardem els resultats i tota la configuració necessària per interpretar-los.
    carpeta = ARREL / "resultats/taules"
    carpeta.mkdir(parents=True, exist_ok=True)
    guardar_csv(carpeta / "estrategies_alpine.csv", resum)
    guardar_csv(carpeta / "ranking_estrategies_alpine.csv", ranking)
    guardar_csv(carpeta / "hipotesis_optimitzacio.csv", [
        {"Parametre": "VOLTESCARRERA", "Valor": VOLTESCARRERA},
        {"Parametre": "PERDUA_BOXES_S", "Valor": PERDUA_BOXES_S},
        {"Parametre": "GUANY_COMBUSTIBLE_S_PER_VOLTA", "Valor": GUANY_COMBUSTIBLE_S_PER_VOLTA},
        {"Parametre": "Parades_permeses", "Valor": "1 o 2"},
        {"Parametre": "Inventari_simplificat", "Valor": "1 Soft amb 3 voltes previes; 1 Medium nou; 1 Hard nou"},
        {"Parametre": "Limits_durabilitat", "Valor": "No imposats; extrapolacio comptabilitzada"},
    ])
    print(f"\nResultats a: {carpeta}")
    print("PROTOTIP: òptim dins del model lineal i l'inventari simplificat, no recomanació real validada.")
    print("Els temps no inclouen una penalització específica de sortida ni trànsit o neutralitzacions.")


# Només arrenquem la cerca quan executem directament aquest fitxer.
if __name__ == "__main__":
    main()
