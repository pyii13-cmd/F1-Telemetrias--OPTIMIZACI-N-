# Llegim les observacions i guardem les taules de resultats.
import csv

# Construïm rutes des de la ubicació del programa, no des del terminal.
from pathlib import Path

# NumPy calcula vectors, prediccions i errors.
import numpy as np

# El motor Agg guarda imatges sense obrir finestres ni esperar que les tanquem.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Reutilitzem l'ajust anterior, però li passarem només les voltes d'ajust.
# Aquesta importació no executa el main d'ajustar_degradacio.py.
from ajustar_degradacio import ajustar_recta

# Els dos scripts han d'estar dins de src/.
ARREL = Path(__file__).resolve().parents[1]
ESCUDERIA = "Alpine"
COMPOSTOS = ("SOFT", "MEDIUM", "HARD")

# Regla fixada abans de veure els resultats: aproximadament 80% inicial per ajustar.
# La resta de voltes seleccionades de cada stint es reserva per validar.
FRACCIO_AJUST = 0.80


def calcular_errors(observats, predits):
    # Un error positiu significa que la volta observada és més lenta que la predicció.
    errors = observats - predits

    # Retornem les dues mètriques en segons: RMSE i MAE.
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    mae = float(np.mean(np.abs(errors)))
    return rmse, mae


def guardar_csv(ruta, files):
    # El mode w substitueix la sortida anterior: no duplica registres.
    # Els noms de columna provenen de les claus del primer diccionari.
    with ruta.open("w", encoding="utf-8", newline="") as fitxer:
        writer = csv.DictWriter(fitxer, fieldnames=list(files[0]))
        writer.writeheader()
        writer.writerows(files)


def main():
    # La correcció del combustible ja és al CSV: no la tornem a aplicar.
    entrada = ARREL / "data/voltes_model.csv"
    if not entrada.exists():
        raise FileNotFoundError("Falta data/voltes_model.csv. Executa src/preparar_dades.py.")

    # Llegim les files després de comprovar que les columnes necessàries existeixen.
    with entrada.open(encoding="utf-8", newline="") as fitxer:
        lector = csv.DictReader(fitxer)
        necessaries = {"Team", "Driver", "Stint", "Compound", "LapNumber",
                       "TyreLife", "LapTime_corregit_s"}
        if not necessaries.issubset(lector.fieldnames or []):
            raise ValueError("El CSV no conté totes les columnes necessàries.")
        voltes = list(lector)

    # Agrupem sense afegir filtres de qualitat ni eliminar punts allunyats de la recta.
    grups = {}
    for volta in voltes:
        if volta["Team"] != ESCUDERIA or volta["Compound"] not in COMPOSTOS:
            continue
        clau = (volta["Compound"], volta["Driver"], volta["Stint"])
        if clau not in grups:
            grups[clau] = []
        grups[clau].append(volta)

    # Evitem produir resultats buits si el nom de l'equip no coincideix.
    if not grups:
        raise ValueError(f"No hi ha observacions de {ESCUDERIA}.")

    # Cada grup tindrà el seu propi panell, inclosos eventuals stints repetits.
    claus = sorted(grups, key=lambda clau: (COMPOSTOS.index(clau[0]), clau[1], float(clau[2])))
    n_files = (len(claus) + 2) // 3
    fig, eixos = plt.subplots(n_files, 3, figsize=(16, 4.5 * n_files),
                             sharey=True, squeeze=False)

    # Una taula resumeix cada grup; l'altra conserva la predicció de cada volta.
    resum = []
    detall = []

    for posicio, clau in enumerate(claus):
        compost, pilot, stint = clau

        # Ordenem cronològicament: primer les voltes de carrera més antigues.
        # No dividim les files a l'atzar ni entrenem amb voltes posteriors a les de validació.
        observacions = sorted(grups[clau], key=lambda v: float(v["LapNumber"]))
        n = len(observacions)

        # int arrodoneix cap avall: per exemple, 12 * 0.8 = 9.6 -> 9 voltes d'ajust.
        tall = int(n * FRACCIO_AJUST)

        # Exigim almenys tres observacions d'ajust i dues de validació.
        if tall < 3 or n - tall < 2:
            raise ValueError(f"El grup {clau} té massa poques observacions per a aquesta divisió.")

        # [:tall] conserva les primeres files; [tall:] conserva les restants.
        voltes_ajust = observacions[:tall]
        voltes_validacio = observacions[tall:]

        # Convertim les columnes de text a vectors numèrics.
        edats = np.array([float(v["TyreLife"]) for v in observacions])
        temps = np.array([float(v["LapTime_corregit_s"]) for v in observacions])
        if not np.all(np.isfinite(edats)) or not np.all(np.isfinite(temps)):
            raise ValueError(f"Hi ha valors numèrics no finits al grup {clau}.")

        # Aquest és el pas clau: lstsq només rep les primeres observacions.
        # La referència d'edat també es calcula només amb les dades d'ajust.
        ajust = ajustar_recta(edats[:tall], temps[:tall])

        # Apliquem els mateixos b, d i edat_ref a totes les edats, sense tornar a ajustar.
        prediccions = ajust["b_s"] + ajust["d_s_per_volta"] * (edats - ajust["Edat_ref"])

        # Calculem errors sobre les observacions que sí han intervingut en l'ajust.
        rmse_ajust, mae_ajust = calcular_errors(temps[:tall], prediccions[:tall])

        # Ara avaluem les voltes reservades, que no han intervingut en els coeficients.
        rmse_val, mae_val = calcular_errors(temps[tall:], prediccions[tall:])

        # Referència senzilla: predir sempre el temps mitjà del tram d'ajust.
        # Aquesta mitjana NO utilitza els temps reservats per validar.
        mitjana_ajust = float(np.mean(temps[:tall]))
        prediccions_base = np.full(n, mitjana_ajust)
        rmse_base, mae_base = calcular_errors(temps[tall:], prediccions_base[tall:])

        # Un avantatge positiu significa que la recta té menys RMSE que la referència.
        avantatge = rmse_base - rmse_val

        # Guardem els coeficients d'aquesta prova i els límits de la divisió.
        resum.append({
            "Team": ESCUDERIA, "Driver": pilot, "Compound": compost, "Stint": stint,
            "N_ajust": tall, "N_validacio": n - tall,
            "Ultima_volta_ajust": voltes_ajust[-1]["LapNumber"],
            "Primera_volta_validacio": voltes_validacio[0]["LapNumber"],
            "Edat_ref_ajust": ajust["Edat_ref"],
            "b_ajust_s": ajust["b_s"], "d_ajust_s_per_volta": ajust["d_s_per_volta"],
            "RMSE_ajust_s": rmse_ajust, "MAE_ajust_s": mae_ajust,
            "RMSE_validacio_s": rmse_val, "MAE_validacio_s": mae_val,
            "Mitjana_base_s": mitjana_ajust,
            "RMSE_base_validacio_s": rmse_base, "MAE_base_validacio_s": mae_base,
            "Avantatge_RMSE_recta_s": avantatge,
        })

        # Conservem cada volta amb la seva partició per poder revisar qualsevol error.
        for i, volta in enumerate(observacions):
            particio = "ajust" if i < tall else "validacio"
            detall.append({
                "Team": ESCUDERIA, "Driver": pilot, "Compound": compost, "Stint": stint,
                "LapNumber": volta["LapNumber"], "TyreLife": edats[i], "Particio": particio,
                "Temps_observat_corregit_s": temps[i], "Temps_estimat_s": prediccions[i],
                "Residu_s": temps[i] - prediccions[i], "Temps_base_s": mitjana_ajust,
            })

        # Assignem un panell al grup; flat recorre la graella de figures fila a fila.
        ax = eixos.flat[posicio]

        # Gris: dades amb què calculem la recta. Taronja: dades reservades.
        ax.scatter(edats[:tall], temps[:tall], color="#63788a", s=28, label="Dades d'ajust")
        ax.scatter(edats[tall:], temps[tall:], color="#d87812", marker="x", s=45,
                   label="Dades de validació")

        # Línia contínua dins del rang d'ajust; discontínua cap a les edats reservades.
        ax.plot(edats[:tall], prediccions[:tall], color="#175c9e", label="Recta ajustada")
        ax.plot(edats[tall-1:], prediccions[tall-1:], color="#175c9e", linestyle="--",
                label="Predicció al tram reservat")

        # La línia horitzontal és la predicció constant del model de referència.
        ax.axhline(mitjana_ajust, color="#7b6c99", linestyle=":", label="Referència: mitjana d'ajust")
        ax.set_title(f"{compost} - {pilot} - stint {stint}\nRMSE validació: {rmse_val:.3f} s")
        ax.set_xlabel("Edat del pneumàtic (voltes)")
        ax.set_ylabel("Temps corregit (s)")
        ax.grid(True, alpha=0.2)
        ax.legend(fontsize=7)

        # Mostrem un resum curt sense presentar aquesta prova com a validació definitiva.
        print(f"{compost} | {pilot} | stint {stint} | ajust={tall}, validació={n-tall} | "
              f"RMSE ajust={rmse_ajust:.3f} s | RMSE validació={rmse_val:.3f} s | "
              f"RMSE base={rmse_base:.3f} s")

    # Si la graella té algun panell sobrant, l'amaguem.
    for ax in list(eixos.flat)[len(claus):]:
        ax.set_visible(False)

    # Títol i espaiat de la figura completa.
    fig.suptitle(f"{ESCUDERIA} - Validació temporal exploratòria dins de cada stint")
    fig.tight_layout(rect=(0, 0, 1, 0.95))

    # Les carpetes de resultats es creen si encara no existeixen.
    carpeta_taules = ARREL / "resultats/taules"
    carpeta_grafics = ARREL / "resultats/grafics"
    carpeta_taules.mkdir(parents=True, exist_ok=True)
    carpeta_grafics.mkdir(parents=True, exist_ok=True)
    nom = ESCUDERIA.lower().replace(" ", "_")

    # Usem noms nous: no sobreescrivim els ajustos amb totes les observacions.
    ruta_resum = carpeta_taules / f"validacio_{nom}.csv"
    ruta_detall = carpeta_taules / f"prediccions_validacio_{nom}.csv"
    ruta_grafic = carpeta_grafics / f"validacio_{nom}.png"
    guardar_csv(ruta_resum, resum)
    guardar_csv(ruta_detall, detall)
    fig.savefig(ruta_grafic, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # El programa acaba sense finestres obertes ni passos interactius.
    print(f"\nResum: {ruta_resum}")
    print(f"Detall per volta: {ruta_detall}")
    print(f"Gràfic: {ruta_grafic}")
    print("Prova retrospectiva dins del mateix stint; no acredita generalització a altres carreres.")


# Executem main només quan aquest fitxer s'executa directament.
if __name__ == "__main__":
    main()
