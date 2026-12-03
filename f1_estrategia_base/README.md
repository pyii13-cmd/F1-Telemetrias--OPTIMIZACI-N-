# Optimització d'estratègia F1 — base inicial

Projecte d'optimització: decidir compostos, nombre de parades i voltes de parada
per minimitzar el temps estimat de carrera, amb degradació diferenciada i combustible.

## Com començar

1. Descomprimeix el ZIP i obre la carpeta `f1_estrategia_base` amb VS Code.
2. Amb Python 3.10 o superior, executa des d'aquesta carpeta:

```bash
python main.py
```

A Ubuntu també pots utilitzar `python3 main.py`.
No cal instal·lar paquets ni tenir Internet per executar aquesta base.
El programa només comprova el CSV i mostra un resum. Encara no calcula estratègies.

## Què hi ha

| Arxiu o carpeta | Finalitat |
|---|---|
| `main.py` | Punt d'entrada inicial: resum de les dades locals. |
| `data/voltes_espanya_2024.csv` | CSV reduït amb les columnes per començar. |
| `data/raw/espanya_2024_carrera.json` | Còpia original pública descarregada. |
| `data/procedencia.json` | Font, data de descàrrega, transformacions i comprovacions. |
| `data/DICCIONARI.md` | Explicació de les columnes i les unitats. |
| `data/LICENCIA_FONT.txt` | Llicència publicada pel repositori d'origen. |
| `src/preparar_dades.py` | Regenera el CSV a partir del JSON local, sense descarregar. |
| `src/model_temps.py` | Fitxer reservat per al model, amb comentaris inicials. |
| `src/optimitzacio.py` | Fitxer reservat per a l'optimitzador, amb comentaris inicials. |
| `docs/guio_mitja_curs.md` | Índex provisional de la memòria, pendent de redactar. |
| `requirements.txt` | Sense dependències externes per ara. |

Per reconstruir el CSV a partir de la còpia inclosa:

```bash
python src/preparar_dades.py
```

## Dades i límits d'aquesta base

Cas inicial provisional: carrera del GP d'Espanya 2024.
S'han descarregat dades públiques arxivades per TracingInsights-Archive,
derivades de FastF1; no són una descàrrega directa amb FastF1 en aquesta sessió.
La càrrega directa es va intentar i la font de cronometratge va retornar un error d'accés.

Font: https://github.com/TracingInsights-Archive/2024
S'ha conservat el JSON original i s'ha generat un CSV de 15 columnes.
No s'han filtrat voltes, imputat temps, estimat combustible ni ajustat degradació.
La selecció final del GP i de les escuderies dependrà de la qualitat de les dades.

## Ordre per implementar-ho junts

1. Executar `main.py` i entendre `data/DICCIONARI.md`.
2. Revisar voltes, stints i cobertura de compostos per escuderia/pilot.
3. Acordar abast, filtres i hipòtesis de combustible.
4. Desenvolupar la memòria de Mitja de Curs: literatura i formulació matemàtica.
5. Implementar i validar el model de temps, i després l'optimitzador, a la fase final.

No hi ha dashboard, API, estratègies calculades ni memòria redactada en aquesta versió.

## Visualització exploratòria de les voltes

S’ha incorporat `src/visualitzar_degradacio.py`, amb comentaris explicatius.

El script llegeix `data/voltes_model.csv` i selecciona inicialment Alpine.
Genera tres gràfics, un per compost, relacionant l’edat del pneumàtic amb
el temps corregit pel combustible. Les observacions es distingeixen
per pilot i stint.

Dependència afegida: matplotlib.

Execució:
`python src/visualitzar_degradacio.py`

Sortida:
`resultats/grafics/degradacio_alpine.png`

Aquest pas és exploratori: encara no ajusta cap model de degradació.
La seva finalitat és revisar les observacions abans de seleccionar
i justificar la forma del model.

Estat: script incorporat; pendent d’executar i interpretar localment.
### Comprovació dels stints d’Alpine

S’ha executat la visualització i contrastat els stints amb el CSV original.

Gasly segueix Soft (14 voltes), Medium (24) i Hard (28).
Ocon segueix Soft (13 voltes), Medium (24) i Hard (29).

Els gràfics contenen respectivament 12/11 observacions de Soft,
22/22 de Medium i 27/28 de Hard després dels filtres.

Els dos pilots comencen amb Soft usats: FreshTyre=False i
TyreLife=4 a la primera volta de carrera. L’edat acumulada del
pneumàtic s’ha de distingir de la durada del stint.