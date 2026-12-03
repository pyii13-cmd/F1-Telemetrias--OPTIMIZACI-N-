# Validació temporal exploratòria de la degradació d’Alpine

**GP d’Espanya 2024 · Sis grups independents · Voltes finals reservades**

> **Objectiu:** comprovar si una recta calculada amb les primeres observacions d’un stint estima raonablement els temps del tram final. És una prova retrospectiva dins del mateix stint, no una validació definitiva en altres carreres.

## 1. Per què fem aquest pas?

En el pas anterior, ajustàvem cada recta amb totes les observacions del grup i calculàvem el RMSE sobre aquelles mateixes dades. Això descriu com encaixa el model, però no avalua prediccions de temps que no han intervingut en els seus coeficients.

Ara dividim les observacions abans de calcular la recta:

| Bloc | Observacions seleccionades del stint | Ús |
|---|---|---|
| Ajust | Aproximadament el primer 80%, en ordre de volta de carrera. | Calcular b, d i l’edat de referència. |
| Validació | La resta d’observacions, al tram final. | Comparar els temps observats amb les prediccions de la recta ja fixada. |

Els coeficients es recalculen exclusivament amb el bloc d’ajust. No es llegeixen els coeficients del CSV de l’ajust complet anterior.

El percentatge és una regla inicial fixada per a aquesta prova. No es canvia per aconseguir un resultat més favorable.

## 2. Què mesurem i què no mesurem?

| Aquesta prova avalua… | Aquesta prova no acredita… |
|---|---|
| Predicció del final d’un stint a partir de les seves primeres observacions. | Predicció d’un altre stint independent, d’un altre circuit o d’una altra carrera. |
| Errors en edats una mica superiors a les utilitzades per ajustar. | Que puguem extrapolar molt més enllà de totes les edats observades. |
| Si la recta millora una referència constant sobre les mateixes voltes reservades. | Que haguem identificat la degradació física sense trànsit ni altres factors. |

Ja havíem explorat els gràfics amb totes les observacions. Per això parlem de **validació exploratòria retrospectiva**: les voltes reservades no participen en els coeficients d’aquesta prova, però no són un conjunt final completament desconegut durant tot el desenvolupament.

## 3. Entrada, dependències i ubicació

| Fitxer | Funció |
|---|---|
| `data/voltes_model.csv` | Observacions ja filtrades i corregides pel combustible. |
| `src/ajustar_degradacio.py` | Conté la funció `ajustar_recta`, utilitzada al pas anterior. |
| `src/validar_degradacio.py` | Nou script de partició temporal, predicció, comparació i gràfics. |

Els dos scripts han d’estar al costat l’un de l’altre dins de `src`. L’entrada continua sent el CSV global de 1.192 files; seleccionem les **122 observacions d’Alpine**.

Utilitzem només les dependències ja introduïdes: `numpy` i `matplotlib`. No cal instal·lar scikit-learn.

## 4. Separació temporal: com ho fem al codi?

Cada clau continua sent `(Compound, Driver, Stint)`. Els grups no es barregen entre pilots, compostos ni stints.

```python
# Primer ordenem el grup per volta de carrera.
observacions = sorted(grups[clau], key=lambda v: float(v["LapNumber"]))

# Escollim el punt de tall: int arrodoneix cap avall per a aquests valors positius.
n = len(observacions)
tall = int(n * FRACCIO_AJUST)

# Les primeres observacions s’utilitzen per ajustar.
voltes_ajust = observacions[:tall]

# Les observacions del final es reserven per comprovar les prediccions.
voltes_validacio = observacions[tall:]
```

Per a les 12 observacions del Soft de Gasly:

$$
n_{\mathrm{ajust}}=\lfloor0{,}8\cdot12\rfloor=9,
\qquad n_{\mathrm{val}}=12-9=3
$$

`[:9]` agafa les posicions 0 a 8; `[9:]` agafa de la posició 9 fins al final. No es repeteix cap fila entre els dos blocs.

| Compost | Pilot | Ajust | Validació | Total |
|---|---|---:|---:|---:|
| Soft | GAS | 9 | 3 | 12 |
| Soft | OCO | 8 | 3 | 11 |
| Medium | GAS | 17 | 5 | 22 |
| Medium | OCO | 17 | 5 | 22 |
| Hard | GAS | 21 | 6 | 27 |
| Hard | OCO | 22 | 6 | 28 |
| **Total** | | **94** | **28** | **122** |

El 80% es refereix a les **observacions que han passat els filtres**, no al 80% de la durada real del stint. No es fa una divisió aleatòria perquè volem simular una predicció cap endavant en el temps.

## 5. Tornem a estimar b i d amb les dades d’ajust

Mantenim la forma del model:

$$
\widehat t(a)=b+d(a-a_{\mathrm{ref}})
$$

Però ara b, d i la referència provenen només de les primeres observacions:

```python
# La funció importada aplica mínims quadrats només al bloc inicial.
ajust = ajustar_recta(edats[:tall], temps[:tall])

# Utilitzem els mateixos coeficients a les edats d’ajust i de validació.
prediccions = ajust["b_s"] + ajust["d_s_per_volta"] * (edats - ajust["Edat_ref"])
```

No cridem `ajustar_recta` amb totes les edats i temps, ni tornem a ajustar amb les voltes de validació.
Consultar les seves edats per calcular una predicció és necessari; utilitzar els seus temps per trobar els coeficients invalidaria aquesta separació.

La correcció del combustible es va fixar com a hipòtesi de 0,05 s per volta. El nou script no la recalcula ni la torna a sumar. No s’han afegit filtres ni eliminat punts allunyats de la recta.

### Per què poden canviar els coeficients respecte de l’ajust anterior?

L’ajust anterior utilitzava tots els punts. Aquesta prova en reserva alguns. Per tant, les dues rectes no resolen exactament el mateix problema de mínims quadrats.

Per exemple, al Soft de Gasly, el pendent calculat amb les nou observacions inicials és aproximadament **0,1804 s/volta d’edat**, mentre que amb les dotze era aproximadament **0,1330**. No és una contradicció: el tram final modifica la tendència quan es permet que participi en l’ajust complet.

## 6. Dos errors diferents: ajust i validació

Per qualsevol bloc B, el residu és:

$$
r_i=t_i^{\mathrm{corr}}-\widehat t(a_i)
$$

I calculem:

$$
RMSE_B=\sqrt{\frac1{|B|}\sum_{i\in B}r_i^2},
\qquad MAE_B=\frac1{|B|}\sum_{i\in B}\lvert r_i\rvert
$$

| Indicador | Quines observacions utilitza? | Què ens diu? |
|---|---|---|
| RMSE d’ajust | Primeres observacions, que han intervingut en b i d. | Com encaixa la recta amb el que ha utilitzat per aprendre. |
| RMSE de validació | Observacions finals reservades. | Com prediu el final d’aquell stint sense utilitzar-ne els temps per ajustar. |

```python
# Errors sobre les dades que han intervingut en els coeficients.
rmse_ajust, mae_ajust = calcular_errors(temps[:tall], prediccions[:tall])

# Errors sobre dades reservades.
rmse_val, mae_val = calcular_errors(temps[tall:], prediccions[tall:])
```

Els dos errors poden ser diferents. El de validació també pot ser més petit: no és un error de programació, perquè es mesuren observacions diferents i, en aquest cas, molt poques de validació.

## 7. Referència senzilla: predir sempre el temps mitjà inicial

Per saber si la recta aporta informació, la comparem amb una predicció constant:

$$
\overline t_{\mathrm{ajust}}=
\frac1{n_{\mathrm{ajust}}}\sum_{i\in\mathrm{ajust}}t_i^{\mathrm{corr}},
\qquad \widehat t_{\mathrm{base}}(a)=\overline t_{\mathrm{ajust}}
$$

```python
# La mitjana només utilitza les observacions d’ajust.
mitjana_ajust = float(np.mean(temps[:tall]))

# Repetim aquest únic valor per construir la predicció constant.
prediccions_base = np.full(n, mitjana_ajust)

# Avaluem la referència en les mateixes voltes reservades que la recta.
rmse_base, mae_base = calcular_errors(temps[tall:], prediccions_base[tall:])
```

És una referència inicial que ignora la tendència d’edat; no és l’única possible ni necessàriament la més competitiva. Guanyar aquesta comparació no acredita per si sol la utilitat del model per decidir parades.

El CSV també guarda:

$$
\Delta=RMSE_{\mathrm{base,val}}-RMSE_{\mathrm{recta,val}}
$$

- **Δ positiu:** la recta comet menys error que la referència.
- **Δ negatiu:** la recta comet més error que la referència.

## 8. Resultats reproduïts amb les dades i hipòtesis actuals

| Compost | Pilot | Ajust / validació | RMSE ajust (s) | RMSE validació (s) | RMSE referència (s) | Menor error de validació |
|---|---|---|---:|---:|---:|---|
| Soft | GAS | 9 / 3 | 0,239 | 0,512 | 0,605 | Recta |
| Soft | OCO | 8 / 3 | 0,340 | 0,077 | 0,620 | Recta |
| Medium | GAS | 17 / 5 | 0,257 | 0,611 | 1,470 | Recta |
| Medium | OCO | 17 / 5 | 0,518 | 1,050 | 0,872 | Referència constant |
| Hard | GAS | 21 / 6 | 0,220 | 1,338 | 1,686 | Recta |
| Hard | OCO | 22 / 6 | 0,423 | 0,874 | 1,075 | Recta |

Les xifres estan arrodonides; els CSV guarden els resultats amb més decimals. Aquestes comprovacions s’han reproduït amb la còpia de les dades de partida; cal executar el script a l’entorn local per verificar-ne els mateixos resultats.

![Sis validacions temporals independents d’Alpine](resultats/grafics/validacio_alpine.png)

| Element del gràfic | Significat |
|---|---|
| Punts grisos | Temps que han participat en l’ajust. |
| Creus taronges | Temps reservats per validar. |
| Línia blava contínua | Recta dins del tram utilitzat per ajustar. |
| Línia blava discontínua | La mateixa recta estesa cap a les edats del tram reservat. |
| Línia morada horitzontal | Predicció constant amb la mitjana d’ajust. |

### Interpretació

1. La recta millora la referència constant en cinc dels sis grups.
2. Al Medium d’Ocon, la recta ajustada al tram inicial sobreestima els temps finals i funciona pitjor que la referència. Un punt lent del tram d’ajust pot influir en el pendent, però aquesta prova no aïlla la causa.
3. Als Hard, les rectes ajustades al tram inicial tendeixen a subestimar els temps finals. És compatible amb una evolució no uniforme; no demostra per si sol quina és la causa física.
4. El RMSE de 0,077 s del Soft d’Ocon correspon només a tres observacions reservades. No s’ha d’interpretar com una garantia general.
5. Aquests resultats no permeten concloure que un model quadràtic sigui millor. Si provem alternatives, les comparacions s’hauran de documentar i aquestes mateixes voltes ja no seran un test final independent.

## 9. Sortides i com revisar-les

| Fitxer | Contingut |
|---|---|
| `resultats/taules/validacio_alpine.csv` | Sis grups, mides dels blocs, voltes de tall, coeficients de la prova, errors i comparació amb la referència. |
| `resultats/taules/prediccions_validacio_alpine.csv` | Les 122 observacions amb partició, temps observat, predicció i residu. |
| `resultats/grafics/validacio_alpine.png` | Sis panells, un per grup independent. |

Per investigar un grup concret, filtra el detall per `Driver`, `Compound` i `Stint`. La columna `Particio` distingeix `ajust` i `validacio`. Les voltes reservades són posteriors a totes les voltes d’ajust del mateix grup.

No sobreescrivim `ajustos_alpine.csv` ni el seu gràfic: aquells resultats descriuen l’ajust amb totes les observacions. Les sortides de validació tenen noms diferents.

## 10. Execució pas a pas

1. Col·loca `validar_degradacio.py` a la carpeta `src`, al costat d’`ajustar_degradacio.py`.
2. Comprova que existeix `data/voltes_model.csv`, generat en el pas de preparació.
3. Executa des de la carpeta principal:

```powershell
# Només si aquestes dependències encara no estan instal·lades en aquest Python.
python -m pip install numpy matplotlib

# Executa la divisió temporal i la validació.
python src/validar_degradacio.py
```

El programa no executa el `main()` del script importat, perquè aquell està protegit per `if __name__ == "__main__"`. Només reutilitza la funció d’ajust.

No s’obren finestres. La figura es guarda i es tanca automàticament. Repetir l’execució substitueix els resultats de validació, sense duplicar files. Tanca els CSV de sortida a Excel abans de regenerar-los.

El ZIP d’aquest pas inclou els dos scripts, aquest README i els resultats reproduïts. Les dades d’entrada continuen sent les del projecte i no es tornen a descarregar.

## 11. Limitacions i encaix al lliurament de Mitja de Curs

- Només hi ha un stint de cada compost per pilot en aquest cas d’estudi. La independència entre carreres o stints no s’avalua aquí.
- Les observacions consecutives poden estar correlacionades. Mantenir l’ordre temporal no elimina tota aquesta dependència.
- Les voltes s’han filtrat amb criteris de qualitat; la prova no avalua entrades i sortides de boxes, neutralitzacions ni temps de totes les voltes de carrera.
- El combustible continua sent una hipòtesi fixa. Altres efectes poden explicar part dels pendents i dels errors.
- No calculem intervals de confiança ni errors acumulats de carrera.
- Un error en segons per volta no es converteix directament en una garantia d’error de l’estratègia completa.

Aquest pas aporta evidència a l’**anàlisi de viabilitat i limitacions**. No substitueix la formulació matemàtica de les decisions de parades ni la revisió de literatura requerides a Mitja de Curs. Després d’interpretar la prova, cal prioritzar aquesta formulació i la preparació del document i la presentació.

## 12. Bloc per afegir al README acumulatiu

> S’ha incorporat `src/validar_degradacio.py`. Per cada compost, pilot i stint d’Alpine, es reserven les observacions finals i s’ajusta una recta només amb el primer 80% aproximat de les voltes seleccionades. Es calculen RMSE i MAE d’ajust i de validació, i es compara la recta amb una predicció constant basada exclusivament en la mitjana del tram d’ajust. Les sortides es guarden en CSV de resum, CSV per volta i una figura de sis panells. La comprovació és retrospectiva dins del mateix stint i no acredita generalització a altres carreres. Script i resultats reproduïts amb les dades de partida; pendent d’executar i revisar a l’entorn local.

## Referències metodològiques

- [scikit-learn: separació de dades i prevenció de filtració d’informació](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage).
- [scikit-learn: validació de dades ordenades en el temps](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

Les fonts justifiquen la separació temporal i el fet de no ajustar amb les dades reservades; la proporció 80/20 és una decisió exploratòria d’aquest projecte, no una exigència d’aquestes fonts. La implementació utilitza NumPy i Matplotlib, no l’objecte TimeSeriesSplit.
