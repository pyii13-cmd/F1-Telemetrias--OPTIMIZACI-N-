# Llegim un CSV amb les eines estàndard de Python.
import csv

# Path permet construir rutes sense dependre de Windows o Linux.
from pathlib import Path

# Matplotlib dibuixa els gràfics; plt és el nom curt que li donem.
import matplotlib.pyplot as plt

# Pugem de src a la carpeta principal del projecte.
ARREL = Path(__file__).resolve().parents[1]

# Comencem amb una escuderia per revisar els gràfics pas a pas.
ESCUDERIA = "Alpine"

# Cada compost tindrà un gràfic independent dins de la mateixa imatge.
COMPOSTOS = ("SOFT", "MEDIUM", "HARD")


def main():
    # Llegim les dades que ja hem filtrat i corregit pel combustible.
    entrada = ARREL / "data/voltes_model.csv"

    # Si falta el CSV, expliquem què cal executar abans de continuar.
    if not entrada.exists():
        raise FileNotFoundError("Falta data/voltes_model.csv. Executa src/preparar_dades.py.")

    # DictReader converteix les files en diccionaris; list les guarda a memòria.
    with entrada.open(encoding="utf-8", newline="") as fitxer:
        voltes = list(csv.DictReader(fitxer))

    # Conservem només les observacions de l'escuderia seleccionada.
    voltes_equip = [v for v in voltes if v["Team"] == ESCUDERIA]

    # Un nom mal escrit o una escuderia absent no ha de produir un gràfic buit.
    if not voltes_equip:
        raise ValueError(f"No hi ha dades de l'escuderia: {ESCUDERIA}")

    # Cada grup serà una combinació de compost, pilot i stint.
    grups = {}

    # Recorrem les voltes de l'equip i les afegim al grup corresponent.
    for volta in voltes_equip:
        # La tupla identifica el grup sense barrejar els stints dels dos pilots.
        clau = (volta["Compound"], volta["Driver"], volta["Stint"])

        # La primera observació d'un grup necessita una llista nova.
        if clau not in grups:
            grups[clau] = []

        # Guardem la volta dins de la llista del seu grup.
        grups[clau].append(volta)

    # set elimina pilots repetits i sorted els ordena per abreviatura.
    pilots = sorted({v["Driver"] for v in voltes_equip})

    # Preparem colors perquè un pilot mantingui el mateix color als tres gràfics.
    paleta = plt.get_cmap("tab10")
    colors = {pilot: paleta(i % 10) for i, pilot in enumerate(pilots)}

    # La forma del punt distingirà els números de stint.
    marques = ("o", "s", "^", "D", "v", "P")

    # fig és la imatge completa; eixos conté els tres gràfics individuals.
    # Compartim l'escala vertical per comparar els temps entre compostos.
    fig, eixos = plt.subplots(1, 3, figsize=(15, 5), sharey=True)

    # enumerate proporciona la posició del gràfic i el nom del compost.
    for posicio, compost in enumerate(COMPOSTOS):
        # Seleccionem el gràfic que correspon a aquest compost.
        ax = eixos[posicio]

        # Comptarem els punts per indicar la cobertura de cada compost.
        n_punts = 0

        # sorted fa que dibuixem els grups sempre en el mateix ordre.
        for clau in sorted(grups):
            # Desempaquetem els tres components de la clau.
            compost_grup, pilot, stint = clau

            # Els altres compostos es dibuixen als seus propis gràfics.
            if compost_grup != compost:
                continue

            # Recuperem la llista de voltes del grup.
                        # Recuperem només les voltes d'aquest compost, pilot i stint.
            observacions = grups[clau]

            # Preparem les coordenades X: edat del pneumàtic.
            edats = [float(v["TyreLife"]) for v in observacions]

            # Preparem les coordenades Y: temps corregit pel combustible.
            temps = [
                float(v["LapTime_corregit_s"])
                for v in observacions
            ]

            # Escollim una forma de punt segons el número de stint.
            marca = marques[(int(float(stint)) - 1) % len(marques)]

            # Dibuixem aquest grup al gràfic del compost actual.
            # És important cridar scatter amb els parèntesis i els arguments.
            ax.scatter(
                edats,
                temps,
                color=colors[pilot],
                marker=marca,
                s=30,
                alpha=0.75,
                label=f"{pilot} - stint {stint}",
            )

            # Comptem les observacions que acabem de dibuixar.
            n_punts += len(observacions)

            # Mostrem els intervals per comprovar què enviem al gràfic.
            print(
                f"{compost} | {pilot} | stint {stint} | "
                f"edats: {min(edats):.0f}-{max(edats):.0f} | "
                f"temps: {min(temps):.3f}-{max(temps):.3f} s"
            )

        # Posem títol, etiqueta horitzontal i quadrícula a cada gràfic.
        ax.set_title(f"{compost}: {n_punts} voltes")
        ax.set_xlabel("Edat del pneumàtic (voltes)")
        ax.grid(True, alpha=0.25)

        # Només mostrem una llegenda si el compost té observacions.
        if n_punts > 0:
            ax.legend(fontsize=8)
        else:
            # També podem detectar visualment compostos sense dades de l'equip.
            ax.text(0.5, 0.5, "Sense dades", transform=ax.transAxes, ha="center")

    # L'etiqueta vertical compartida s'escriu al primer gràfic.
    eixos[0].set_ylabel("Temps corregit pel combustible (s)")

    # El títol general recorda que encara és una exploració sense model ajustat.
    fig.suptitle(f"{ESCUDERIA} - GP d'Espanya 2024 - Exploració per stint")

    # Repartim l'espai per evitar solapaments i deixem marge al títol general.
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    # Creem la carpeta de resultats si no existeix; si existeix, la reutilitzem.
    carpeta = ARREL / "resultats/grafics"
    carpeta.mkdir(parents=True, exist_ok=True)

    # Construïm un nom senzill a partir de l'escuderia seleccionada.
    nom_equip = ESCUDERIA.lower().replace(" ", "_")
    sortida = carpeta / f"degradacio_{nom_equip}.png"

    # Guardem abans d'obrir la finestra; 150 dpi defineix la resolució de la imatge.
    # Si repetim l'execució per al mateix equip, se substitueix la imatge anterior.
    fig.savefig(sortida, dpi=150, bbox_inches="tight")
    print(f"\nGràfic guardat a: {sortida}")

    # Mostrem la figura en una finestra; tanca-la per acabar l'execució.
    plt.show()

    # Alliberem la figura quan la finestra ja s'ha tancat.
    plt.close(fig)


# Executem main només quan aquest fitxer s'executa directament.
if __name__ == "__main__":
    main()
