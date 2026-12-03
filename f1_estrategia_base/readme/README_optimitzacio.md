# Primer model d’optimització de l’estratègia d’Alpine

**GP d’Espanya 2024 · 66 voltes · Una o dues parades · Enumeració completa**

> Aquest és un prototip matemàtic. Troba les millors alternatives dins d’un escenari explícit de jocs i models lineals, però encara no acredita una recomanació real de carrera. Les prediccions fora de les edats observades es comptabilitzen i no es consideren validades.

## 1. De l’ajust a la decisió

| Etapa | Què buscàvem? | Objectiu |
|---|---|---|
| Regressió anterior | b i d de cada pilot i compost. | Minimitzar els errors dels temps estimats. |
| Pas actual | Nombre de parades, seqüència i durades dels stints. | Minimitzar el temps total estimat de carrera. |

El nou script llegeix `resultats/taules/ajustos_alpine.csv`, amb els coeficients ajustats amb totes les observacions. No utilitza els coeficients de la prova 80/20: aquella prova descriu les limitacions predictives del model.

No es torna a ajustar cap recta durant la cerca d’estratègies.

## 2. Escenari inicial: decisions de modelatge

| Aspecte | Hipòtesi del prototip |
|---|---|
| Participants | GAS i OCO, resolts de manera independent. |
| Distància | 66 voltes per cotxe. |
| Nombre de parades | Una o dues: dos o tres stints. |
| Cost net per parada | 19 segons, importats de `model_temps.py`. |
| Combustible | Millora assumida de 0,05 s per volta, importada del mateix fitxer. |
| Inventari simplificat | Un joc Soft amb 3 voltes d’ús previ, un Medium nou i un Hard nou. |
| Reutilització | Cada joc s’utilitza com a màxim una vegada. |
| Seqüència | Qualsevol ordenació de dos o tres compostos diferents. |
| Inici de carrera | El primer compost també és una decisió; no imposem sortir amb Soft. |
| Trànsit, meteorologia i neutralitzacions | No modelats. |
| Sortida i escalfament | No hi ha una penalització addicional específica. |

**L’inventari és una hipòtesi d’aquest primer escenari**, inspirada en els jocs observats, no una reconstrucció de tots els jocs disponibles aquell diumenge. Per això no s’explora Soft–Medium–Soft: requeriria un segon joc Soft, que aquest escenari no inclou. Les restriccions són les del model; encara no s’ha auditat tota la normativa del GP.

El codi no imposa límits de durabilitat que les dades no permeten justificar. En conseqüència, pot afavorir stints més llargs que els observats. Les sortides indiquen aquesta extrapolació. Una versió operativa haurà d’incorporar i justificar aquestes restriccions.

## 3. Variables i restriccions

Per a cada pilot, definim:

| Símbol | Significat | Tipus |
|---|---|---|
| m | Nombre de parades. | 1 o 2. |
| c_j | Compost del stint j. | Soft, Medium o Hard. |
| n_j | Voltes del stint j. | Enter positiu. |
| p_j | Volta al final de la qual es fa la parada j. | Derivada de les durades. |

Restriccions del prototip:

$$
m\in\{1,2\},\qquad j=1,\ldots,m+1
$$

$$
n_j\in\mathbb Z_{\ge1},\qquad \sum_{j=1}^{m+1}n_j=66
$$

$$
c_j\in\{S,M,H\},\qquad c_j\ne c_k\quad\text{si }j\ne k
$$

$$
p_j=\sum_{h=1}^{j}n_h,\qquad j=1,\ldots,m
$$

Exemple: Soft 18 voltes, Medium 21 i Hard 27 sumen 66 i determinen parades al final de les voltes 18 i 39. La volta 19 inicia el segon stint.

## 4. Com calculem el temps d’un stint?

El model de cada pilot i compost és:

$$
\widehat t_c(a)=b_c+d_c(a-a_{\mathrm{ref},c})
$$

Definim u_c com les voltes que ja tenia el joc abans d’utilitzar-lo en carrera. Al prototip: u_S=3, u_M=0 i u_H=0. A la primera volta d’ús, l’edat és u_c+1.

Un stint de n voltes té aquest cost corregit:

$$
C_c(n)=\sum_{k=1}^{n}\left[b_c+d_c(u_c+k-a_{\mathrm{ref},c})\right]
$$

Com que el temps augmenta d_c entre termes consecutius, podem sumar la progressió:

$$
\boxed{C_c(n)=n\left[b_c+d_c(u_c+1-a_{\mathrm{ref},c})\right]
+d_c\frac{n(n-1)}2}
$$

```python
# Temps estimat de la primera volta d’aquest joc dins del stint.
primer_temps = model["b_s"] + model["d_s_per_volta"] * (us_previ + 1 - model["Edat_ref"])

# Suma de n termes: primer, primer+d, primer+2d, ..., primer+(n-1)d.
cost = n_voltes * primer_temps + model["d_s_per_volta"] * n_voltes * (n_voltes - 1) / 2
```

No multipliquem simplement el primer temps per n: també sumem l’increment estimat per l’edat creixent del pneumàtic.

## 5. Funció objectiu completa

Els coeficients es van ajustar amb els temps corregits pel combustible. Per tornar a l’escala de temps observat, restem el guany assumit de cada volta de carrera:

$$
F=0{,}05\sum_{\ell=1}^{66}(\ell-1)
=0{,}05\frac{66\cdot65}{2}=107{,}25\text{ s}
$$

L’objectiu és:

$$
\boxed{\min_{m,c_j,n_j}T
=\sum_{j=1}^{m+1}C_{c_j}(n_j)-F+19m}
$$

```python
# Temps de rodament en l’escala corregida de les regressions.
rodament_corregit = math.fsum(costos)

# Retorn a l’escala del model de carrera i addició de la pèrdua neta de boxes.
total = rodament_corregit - guany_combustible + PERDUA_BOXES_S * n_parades
```

La correcció del combustible es resta una sola vegada i no es reinicia quan parem. Com que F és igual per a totes les estratègies de 66 voltes del mateix cotxe, no en modifica la classificació. Sí que forma part de la coherència entre la correcció prèvia i el temps total estimat.

Excloure voltes d’entrada/sortida durant l’ajust no vol dir ometre-les de la distància simulada. Es modela una volta de ritme normal per cada volta de carrera i s’afegeix una pèrdua neta de 19 segons per parada. No es pretén reproduir tots els efectes d’aquelles voltes.

## 6. Com cerquem la millor alternativa?

El problema és discret: compostos i voltes de parada no prenen valors continus arbitraris. Resolem el conjunt finit enumerant totes les alternatives de l’escenari.

```python
# Totes les seqüències sense repetir compost, d’acord amb l’inventari.
for sequencia in permutations(JOCS, n_parades + 1):
    # Totes les durades positives que sumen la distància de carrera.
    for durades in generar_durades(n_parades):
        candidata = avaluar_estrategia(pilot, sequencia, durades, models)
```

| Categoria | Seqüències | Combinacions de parades | Alternatives per pilot |
|---|---:|---:|---:|
| Una parada | 6 | 65 | 390 |
| Dues parades | 6 | 2.080 | 12.480 |
| Total | | | 12.870 |

Les parades es generen com a combinacions d’una o dues voltes entre 1 i 65. Això evita parades repetides, stints buits i parades després de l’arribada.

La cerca proporciona el mínim global **dins d’aquest conjunt finit i amb aquesta funció de cost**, fins a la precisió numèrica. No és una garantia d’òptim de la carrera real.

Amb una seqüència fixada, el cost de cada stint és quadràtic en la durada. Els pendents positius actuals fan convexa la seva relaxació contínua. L’elecció de seqüències i la integralitat de les durades mantenen el problema complet com a problema de decisions discretes.

## 7. Resultats del prototip

Referències observades, avaluades sota el mateix model:

| Pilot | Seqüència històrica | Durades | Parades | Temps del model |
|---|---|---|---|---:|
| GAS | Soft–Medium–Hard | 14–24–28 | 14 i 38 | 5.346,020 s |
| OCO | Soft–Medium–Hard | 13–24–29 | 13 i 37 | 5.359,819 s |

Millors alternatives de cada categoria. Es mostra una representant quan hi ha empats:

| Pilot | Parades | Seqüència mostrada | Durades | Parades al final de | Temps del model | Diferència amb referència del model |
|---|---:|---|---|---|---:|---:|
| GAS | 1 | Medium–Hard | 28–38 | 28 | 5.354,409 s | +8,389 s |
| GAS | 2 | Soft–Medium–Hard | 18–21–27 | 18 i 39 | 5.344,294 s | −1,726 s |
| OCO | 1 | Medium–Hard | 22–44 | 22 | 5.357,359 s | −2,460 s |
| OCO | 2 | Soft–Medium–Hard | 17–17–32 | 17 i 34 | 5.355,697 s | −4,122 s |

Les diferències negatives són millores **simulades respecte de la referència simulada**, no segons que l’equip hagués pogut guanyar amb certesa. No comparem directament una carrera real amb tots els seus efectes contra una simulació simplificada.

En aquest escenari, les millors alternatives de dues parades tenen menys temps que les millors d’una parada per als dos pilots. La utilitat d’aquest resultat depèn de revisar l’extrapolació i les hipòtesis.

## 8. Dos diagnòstics que cal explicar a la memòria

### A. Extrapolació

| Pilot | Categoria | Voltes amb edat inferior al rang observat | Voltes amb edat superior al rang observat |
|---|---|---:|---:|
| GAS | Millor d’una parada | 2 | 15 |
| GAS | Millor de dues parades | 3 | 5 |
| OCO | Millor d’una parada | 2 | 15 |
| OCO | Millor de dues parades | 3 | 8 |

També la referència històrica té observacions que van quedar fora del rang dels punts filtrats. Per això, el màxim d’edat d’ajust no s’ha de confondre amb un límit físic de durabilitat.

Les alternatives d’una parada utilitzen Hard fins a edats de 38 o 44 voltes, mentre que els ajustos provenen d’edats màximes de 28 o 29. No hem validat aquestes extensions. La validació temporal anterior ja mostrava problemes al final dels Hard; aquí no podem ignorar-los.

### B. Empats i ordre de compostos

Hi ha dues estratègies òptimes empatades dins de cada categoria d’una parada, i sis a la de dues parades. Reordenar els mateixos stints amb les mateixes durades per compost no canvia el cost: cada stint depèn només del compost i l’edat, i la suma del combustible és constant.

Per exemple, Soft 18–Medium 21–Hard 27 i Hard 27–Medium 21–Soft 18 tenen el mateix temps sota el model. Les voltes de parada són diferents, però la suma dels costos és igual.

El codi mostra un representant amb un criteri de desempat convencional. **No ha identificat una única seqüència ni un únic calendari de parades superior a tots els altres.** Per discriminar aquests ordres caldria introduir efectes que depenguin del moment de carrera: trànsit, evolució de pista, arrencada o altres factors justificats.

## 9. On va el codi i com s’executa?

1. Substitueix el fitxer reservat `src/optimitzacio.py` pel nou script.
2. Mantén `src/model_temps.py`, amb les constants `PERDUA_BOXES_S` i `GUANY_COMBUSTIBLE_S_PER_VOLTA` dels passos anteriors.
3. Comprova que existeix `resultats/taules/ajustos_alpine.csv`. Si falta, executa el script d’ajust.
4. Executa des de la carpeta principal:

```powershell
# Utilitza els coeficients ja guardats i recorre les estratègies de l’escenari.
python src/optimitzacio.py
```

El nou script utilitza només biblioteques estàndard de Python; no afegeix dependències. Els valors del combustible han de ser coherents amb els utilitzats per preparar el CSV i ajustar les rectes. Canviar només la constant a l’optimitzador sense regenerar els ajustos faria inconsistent el model.

## 10. Fitxers generats

| Fitxer dins de `resultats/taules` | Contingut |
|---|---|
| `estrategies_alpine.csv` | Referències històriques simulades i millors alternatives d’una i dues parades, amb costos, empats i extrapolació. |
| `ranking_estrategies_alpine.csv` | Deu primeres alternatives de cada pilot i categoria. |
| `hipotesis_optimitzacio.csv` | Distància, constants, inventari simplificat i absència de límits de durabilitat. |

El programa no obre finestres i substitueix aquests CSV en cada execució. Cal tancar-los a Excel abans de regenerar-los. No modifica els CSV d’ajust ni validació.

El paquet d’aquest pas inclou el script, aquest README i els resultats reproduïts. Les constants i els coeficients continuen provenint dels fitxers del projecte; no es tornen a descarregar dades.

## 11. Què hem verificat?

- La fórmula tancada del cost de stint coincideix amb sumar els temps volta a volta.
- El tractament de l’edat inicial i del combustible coincideix amb una simulació explícita de les 66 voltes.
- Es generen 65 combinacions d’una parada i 2.080 de dues, per cada seqüència.
- Reordenar els mateixos stints conserva el temps, coherent amb les hipòtesis del model.
- Les alternatives completen les 66 voltes amb durades positives i sense reutilitzar jocs.

## 12. Bloc per al README acumulatiu i per al futur informe

> S’ha formulat i implementat un primer problema d’optimització discreta de l’estratègia d’Alpine. Utilitza els coeficients de ritme per pilot i compost, un inventari simplificat d’un joc de cada compost, una distància de 66 voltes i costos constants de boxes i combustible. S’enumeren totes les seqüències i voltes de parada d’una i dues parades. Es guarda l’òptim de cada categoria, una classificació d’alternatives i una comparació amb l’estratègia històrica sota el mateix model. S’han identificat extrapolacions i empats d’ordre que limiten la interpretació. L’òptim és del prototip, no una recomanació real validada. Script i resultats reproduïts amb les dades de partida; execució local pendent de confirmar.

Abans de convertir les alternatives en conclusions operatives, cal completar la literatura i la justificació de restriccions, revisar l’inventari i el comportament fora del rang observat, i fer sensibilitat. Aquest model ja aporta variables, objectiu, restriccions i un mètode de resolució a la memòria de Mitja de Curs.
