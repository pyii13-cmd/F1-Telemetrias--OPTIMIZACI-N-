# Llegim i escrivim taules CSV amb la biblioteca estàndard de Python.
import csv

# Construïm rutes relatives a la carpeta del projecte.
from pathlib import Path

# NumPy treballa amb vectors, matrius i mínims quadrats.
import numpy as np

# Configurem un motor que guarda imatges sense obrir finestres interactives.
import matplotlib
matplotlib.use("Agg")

# Importem les funcions de dibuix després de seleccionar el motor.
import matplotlib.pyplot as plt

# Aquest fitxer s'ha de col·locar dins de src/.
ARREL = Path(__file__).resolve().parents[1]

# En aquesta fase estudiem únicament Alpine.
ESCUDERIA = "Alpine"
COMPOSTOS = ("SOFT", "MEDIUM", "HARD")


def ajustar_recta(edats, temps):
    # El model és: temps_estimat = b + d * (edat - edat_ref).
    # Necessitem dues edats diferents per identificar una recta.
    if len(edats) < 2 or np.unique(edats).size < 2:
        raise ValueError("Calen almenys dues observacions amb edats diferents.")

    # Evitem que valors infinits o absents numèrics contaminin l'ajust.
    if not np.all(np.isfinite(edats)) or not np.all(np.isfinite(temps)):
        raise ValueError("Les edats i els temps han de ser nombres finits.")

    # La referència és la menor edat observada; no suposem un joc nou.
    edat_ref = float(np.min(edats))

    # Traslladem l'origen de les edats a la referència escollida.
    x = edats - edat_ref

    # Cada fila de X és [1, edat - edat_ref].
    # La primera columna multiplica b; la segona multiplica d.
    X = np.column_stack((np.ones(len(x)), x))

    # Busquem b i d que minimitzen la suma (temps - X @ coeficients)^2.
    # rcond=None deixa que NumPy utilitzi el llindar numèric per defecte.
    solucio = np.linalg.lstsq(X, temps, rcond=None)

    # El primer element de la resposta és el vector [b, d].
    b, d = solucio[0]

    # @ és el producte matriu-vector: calcula les prediccions a les edats observades.
    prediccions = X @ solucio[0]

    # Un residu positiu indica que la volta observada és més lenta que la recta.
    residus = temps - prediccions

    # RMSE: arrel de l'error quadràtic mitjà, expressada en segons.
    rmse = float(np.sqrt(np.mean(residus ** 2)))

    # MAE: mitjana del valor absolut dels errors, també en segons.
    mae = float(np.mean(np.abs(residus)))

    # R2 compara l'error de la recta amb el de predir sempre el temps mitjà.
    sse = float(np.sum(residus ** 2))
    sst = float(np.sum((temps - np.mean(temps)) ** 2))

    # Si tots els temps són iguals, R2 no està definit; deixem la cel·la buida.
    r2 = 1.0 - sse / sst if sst > 0 else ""

    # Retornem les quantitats necessàries per interpretar i dibuixar la recta.
    return {
        "N_voltes": len(edats),
        "Edat_ref": edat_ref,
        "Edat_min": float(np.min(edats)),
        "Edat_max": float(np.max(edats)),
        "b_s": float(b),
        "d_s_per_volta": float(d),
        "RMSE_ajust_s": rmse,
        "MAE_ajust_s": mae,
        "R2_ajust": r2,
    }


def main():
    # Llegim els temps JA corregits: no tornem a aplicar la correcció de combustible.
    entrada = ARREL / "data/voltes_model.csv"
    if not entrada.exists():
        raise FileNotFoundError("Falta data/voltes_model.csv. Executa src/preparar_dades.py.")

    # Guardem les files del CSV com una llista de diccionaris.
    with entrada.open(encoding="utf-8", newline="") as fitxer:
        lector = csv.DictReader(fitxer)

        # Comprovem les columnes imprescindibles abans de començar.
        necessaries = {"Team", "Driver", "Stint", "Compound", "TyreLife", "LapTime_corregit_s"}
        if not necessaries.issubset(lector.fieldnames or []):
            raise ValueError("El CSV no conté totes les columnes necessàries per a l'ajust.")
        voltes = list(lector)

    # Seleccionem l'equip i els compostos de sec, sense altres filtres ni eliminació de punts.
    voltes_equip = [v for v in voltes
                    if v["Team"] == ESCUDERIA and v["Compound"] in COMPOSTOS]
    if not voltes_equip:
        raise ValueError(f"No hi ha voltes de {ESCUDERIA} al CSV del model.")

    # Cada grup manté separat un compost, un pilot i un stint.
    grups = {}
    for volta in voltes_equip:
        clau = (volta["Compound"], volta["Driver"], volta["Stint"])
        if clau not in grups:
            grups[clau] = []
        grups[clau].append(volta)

    # Assignem un color constant a cada pilot, igual als tres panells.
    pilots = sorted({v["Driver"] for v in voltes_equip})
    paleta = plt.get_cmap("tab10")
    colors = {pilot: paleta(i % 10) for i, pilot in enumerate(pilots)}

    # Utilitzem formes diferents si un pilot repeteix compost en diversos stints.
    marques = ("o", "s", "^", "D", "v", "P")

    # Creem tres panells amb la mateixa escala vertical.
    fig, eixos = plt.subplots(1, 3, figsize=(16, 5), sharey=True)

    # Aquí acumularem una fila de coeficients i errors per cada grup.
    resultats = []

    # El bucle exterior tria el panell corresponent a cada compost.
    for posicio, compost in enumerate(COMPOSTOS):
        ax = eixos[posicio]
        n_punts = 0

        # El bucle interior recorre grups independents de pilot i stint.
        for clau in sorted(grups):
            compost_grup, pilot, stint = clau
            if compost_grup != compost:
                continue

            # Convertim els textos del CSV a vectors de nombres decimals.
            observacions = grups[clau]
            edats = np.array([float(v["TyreLife"]) for v in observacions])
            temps = np.array([float(v["LapTime_corregit_s"]) for v in observacions])

            # Ajustem només amb les observacions d'aquest grup.
            ajust = ajustar_recta(edats, temps)

            # Guardem els identificadors i les estadístiques en una fila del resultat.
            fila = {"Team": ESCUDERIA, "Driver": pilot,
                    "Compound": compost, "Stint": stint}
            fila.update(ajust)
            resultats.append(fila)

            # Cada grup es dibuixa separat; el color identifica el pilot.
            marca = marques[(int(float(stint)) - 1) % len(marques)]
            ax.scatter(edats, temps, color=colors[pilot], marker=marca,
                       s=28, alpha=0.65, label=f"{pilot} - stint {stint}: dades")

            # Dibuixem la recta NOMÉS dins de l'interval d'edats observat.
            edats_linia = np.linspace(ajust["Edat_min"], ajust["Edat_max"], 100)
            temps_linia = ajust["b_s"] + ajust["d_s_per_volta"] * (edats_linia - ajust["Edat_ref"])
            ax.plot(edats_linia, temps_linia, color=colors[pilot], linewidth=2,
                    label=f"{pilot} - stint {stint}: ajust lineal")

            # Mostrem els coeficients sense confondre'ls amb validació predictiva.
            print(f"{compost} | {pilot} | stint {stint} | "
                  f"b={ajust['b_s']:.4f} s | d={ajust['d_s_per_volta']:.4f} s/volta | "
                  f"RMSE d'ajust={ajust['RMSE_ajust_s']:.4f} s")
            n_punts += len(observacions)

        # Etiquetes i llegenda; també tractem un compost sense observacions.
        ax.set_title(f"{compost}: {n_punts} voltes")
        ax.set_xlabel("Edat del pneumàtic (voltes)")
        ax.grid(True, alpha=0.25)
        if n_punts:
            ax.legend(fontsize=7)
        else:
            ax.text(0.5, 0.5, "Sense dades", transform=ax.transAxes, ha="center")

    # Afegim el títol general i repartim l'espai de la figura.
    eixos[0].set_ylabel("Temps corregit pel combustible (s)")
    fig.suptitle(f"{ESCUDERIA} - Ajustos lineals independents per pilot i stint")
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    # Creem les carpetes de sortida si encara no existeixen.
    carpeta_taules = ARREL / "resultats/taules"
    carpeta_grafics = ARREL / "resultats/grafics"
    carpeta_taules.mkdir(parents=True, exist_ok=True)
    carpeta_grafics.mkdir(parents=True, exist_ok=True)

    # Preparem els noms de sortida sense espais.
    nom_equip = ESCUDERIA.lower().replace(" ", "_")
    csv_sortida = carpeta_taules / f"ajustos_{nom_equip}.csv"
    png_sortida = carpeta_grafics / f"ajustos_{nom_equip}.png"

    # w substitueix la taula anterior; no acumula files en repetir l'execució.
    with csv_sortida.open("w", encoding="utf-8", newline="") as fitxer:
        writer = csv.DictWriter(fitxer, fieldnames=list(resultats[0]))
        writer.writeheader()
        writer.writerows(resultats)

    # Guardem i tanquem: no utilitzem plt.show() i el programa finalitza sol.
    fig.savefig(png_sortida, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"\nTaula guardada a: {csv_sortida}")
    print(f"Gràfic guardat a: {png_sortida}")
    print("Errors calculats sobre les dades d'ajust; encara no són errors de validació.")


# Aquest bloc només s'executa quan arrenquem directament aquest script.
if __name__ == "__main__":
    main()
