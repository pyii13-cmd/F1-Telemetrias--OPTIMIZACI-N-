# Primer ajust matemàtic de la degradació d’Alpine

**GP d’Espanya 2024 · Model lineal per pilot i stint · Fase exploratòria**

> **Què hem fet?** Hem calculat sis rectes independents per resumir com varia el temps corregit amb l’edat del pneumàtic. Encara no hem calculat una estratègia òptima ni validat les prediccions amb dades noves.

## 1. Situació d’aquest pas dins del projecte

| Pas | Entrada | Resultat |
|---|---|---|
| Preparació prèvia | Dades originals de voltes. | CSV filtrat i corregit pel combustible. |
| Exploració prèvia | Voltes seleccionades d’Alpine. | Gràfics de punts per compost, pilot i stint. |
| **Pas actual: ajust lineal** | `data/voltes_model.csv`. | Coeficients de sis rectes, errors d’ajust i gràfics. |
| Passos futurs | Models revisats i validats. | Simulació i optimització de parades. |

Aquest pas aporta una aproximació del ritme al modelatge de Mitja de Curs. La formulació completa de les decisions d’estratègia, la literatura i l’anàlisi teòrica continuen sent necessàries.

## 2. Dades utilitzades i separació dels grups

Llegim la columna `LapTime_corregit_s`, que ja incorpora la correcció assumida del combustible:

$$
t_i^{\mathrm{corr}}=t_i^{\mathrm{obs}}+0{,}05(\ell_i-1)
$$

Aquí $\ell_i$ és la **volta de carrera**, no l’edat del pneumàtic. Aquesta correcció es va aplicar en preparar les dades; el script d’ajust **no la torna a aplicar**.

El CSV global conté 1.192 observacions seleccionades. D’aquestes, utilitzem les **122 d’Alpine**, sense afegir filtres ni eliminar punts addicionals.

| Compost | Gasly — grup independent | Ocon — grup independent | Total |
|---|---|---|---:|
| Soft | Stint 1: 12 observacions. | Stint 1: 11 observacions. | 23 |
| Medium | Stint 2: 22 observacions. | Stint 2: 22 observacions. | 44 |
| Hard | Stint 3: 27 observacions. | Stint 3: 28 observacions. | 55 |

En codi, cada grup s’identifica amb una tupla:

```python
# Dos pilots o dos stints diferents mai comparteixen la mateixa clau.
clau = (volta["Compound"], volta["Driver"], volta["Stint"])
```

Per exemple, `("SOFT", "GAS", "1")` seria diferent de `("SOFT", "GAS", "3")`. Si un pilot repetís Soft, els dos stints s’ajustarien per separat. Tampoc s’uneixen les observacions de Gasly i Ocon.

## 3. La recta: què vol dir cada símbol?

$$
\boxed{\widehat t(a)=b+d(a-a_{\mathrm{ref}})}
$$

| Símbol | Significat | Unitats | Com s’obté |
|---|---|---|---|
| $a$ | Edat del pneumàtic que volem avaluar. | Voltes d’ús. | Columna `TyreLife`. |
| $\widehat t(a)$ | Temps corregit estimat per la recta. | Segons. | Aplicant la fórmula. |
| $a_{\mathrm{ref}}$ | Menor edat observada en aquell grup. | Voltes d’ús. | `np.min(edats)`. |
| $b$ | Temps estimat quan $a=a_{\mathrm{ref}}$. | Segons. | Ajust per mínims quadrats. |
| $d$ | Canvi estimat del temps per cada volta addicional d’edat. | Segons per volta d’edat. | Ajust per mínims quadrats. |

Quan $a=a_{\mathrm{ref}}$, la diferència d’edats és zero i $\widehat t=b$. Per això **$b$ no és necessàriament el temps amb pneumàtic nou**, ni ha de coincidir exactament amb el primer temps observat.

El pendent compleix:

$$
\widehat t(a+1)-\widehat t(a)=d
$$

Si $d=0{,}10$, la recta estima un augment de 0,10 segons per volta addicional d’edat. Un pendent negatiu es conservaria: caldria interpretar-lo i no convertir-lo automàticament a zero.

### Per què restem l’edat de referència?

```python
# Escollim una edat que realment apareix a les dades del grup.
edat_ref = float(np.min(edats))

# x mesura quantes voltes d’edat ens allunyem de la referència.
x = edats - edat_ref
```

En els Soft d’Alpine, la primera edat disponible després dels filtres és 5. Els jocs ja estaven usats. Escollir aquesta referència ens permet interpretar $b$ dins del rang observat.

Aquest canvi d’origen no canvia la família de rectes que podem ajustar ni el pendent: canvia el significat del terme constant.

## 4. Exemple numèric real: Soft de Gasly

Els coeficients calculats són, arrodonits:

$$
a_{\mathrm{ref}}=5,\qquad b=80{,}9387,\qquad d=0{,}1330
$$

Per tant:

$$
\widehat t(a)=80{,}9387+0{,}1330(a-5)
$$

| Edat | Diferència respecte de la referència | Càlcul amb coeficients arrodonits | Temps estimat |
|---:|---:|---|---:|
| 5 | 0 | $80{,}9387+0{,}1330\cdot0$ | 80,9387 s |
| 6 | 1 | $80{,}9387+0{,}1330\cdot1$ | 81,0717 s |
| 10 | 5 | $80{,}9387+0{,}1330\cdot5$ | 81,6037 s |

El programa utilitza els coeficients sense arrodonir. Aquests valors són **prediccions del temps corregit**, no els temps observats d’aquelles voltes.

![Interpretació dels coeficients i dels residus amb les observacions del Soft de Gasly](resultats/grafics/exemple_recta_residus.png)

**Esquerra:** $b$ és el punt de referència de la recta i cinc voltes addicionals aporten $5d$ segons. **Dreta:** els segments mostren la separació entre cada observació i la predicció de la mateixa recta.

## 5. Què optimitzem per trobar b i d?

Definim el residu de cada observació:

$$
r_i=t_i^{\mathrm{corr}}-\widehat t(a_i)
$$

| Residu | Interpretació |
|---|---|
| $r_i>0$ | La volta observada és més lenta que la predicció. |
| $r_i<0$ | La volta observada és més ràpida que la predicció. |
| $r_i=0$ | La recta passa exactament pel punt. |

Busquem els dos coeficients que minimitzen la suma dels residus al quadrat:

$$
\boxed{\min_{b,d}\sum_{i=1}^{n}\left[t_i^{\mathrm{corr}}-b-d(a_i-a_{\mathrm{ref}})\right]^2}
$$

Els quadrats eviten que errors de signe contrari es cancel·lin i penalitzen més les desviacions grans. La recta no ha de passar pel primer punt: s’escull considerant totes les observacions del grup.

## 6. De la fórmula a la matriu del codi

Per a cada observació escrivim $\widehat t_i=1\cdot b+x_i\cdot d$, amb $x_i=a_i-a_{\mathrm{ref}}$:

$$
X=\begin{pmatrix}1&x_1\\1&x_2\\\vdots&\vdots\\1&x_n\end{pmatrix},\qquad
\theta=\begin{pmatrix}b\\d\end{pmatrix},\qquad
\widehat{\mathbf t}=X\theta
$$

```python
# La primera columna multiplica b i la segona multiplica d.
X = np.column_stack((np.ones(len(x)), x))
```

**Exemple de construcció de la matriu**, independent dels valors de temps: per edats `[5, 6, 7]` i referència 5, `x` és `[0, 1, 2]` i:

$$
X\theta=\begin{pmatrix}1&0\\1&1\\1&2\end{pmatrix}\begin{pmatrix}b\\d\end{pmatrix}
=\begin{pmatrix}b\\b+d\\b+2d\end{pmatrix}
$$

### Què fa linalg.lstsq?

```python
# Resol el problema de mínims quadrats per a aquesta matriu i aquests temps.
solucio = np.linalg.lstsq(X, temps, rcond=None)

# El primer element de la resposta conté el vector [b, d].
b, d = solucio[0]

# @ calcula les prediccions de totes les observacions alhora.
prediccions = X @ solucio[0]
```

| Expressió | Funció |
|---|---|
| `np` | Àlies de la biblioteca NumPy. |
| `linalg` | Mòdul d’àlgebra lineal. |
| `lstsq` | Calcula una solució de mínims quadrats. |
| `X` | Matriu de $n$ files i dues columnes. |
| `temps` | Vector dels $n$ temps corregits observats. |
| `rcond=None` | Criteri numèric per defecte per determinar el rang; no és un pas d’aprenentatge. |
| `solucio[0]` | Coeficients estimats en l’ordre `[b, d]`. |

La resposta també conté informació sobre la suma de residus quadràtics quan correspon, el rang i els valors singulars. El programa calcula els seus errors explícitament a partir de les prediccions.

No fixem iteracions ni una taxa d’aprenentatge: s’utilitza una rutina d’àlgebra lineal. Exigim almenys dues edats diferents perquè els dos coeficients siguin identificables.

## 7. Fórmules dels errors implementats

Tots aquests indicadors es calculen **sobre les mateixes observacions utilitzades per ajustar**.

| Indicador | Fórmula | Interpretació |
|---|---|---|
| RMSE | $\sqrt{\frac1n\sum_i r_i^2}$ | Magnitud de l’error en segons, amb més pes per a desviacions grans. |
| MAE | $\frac1n\sum_i \lvert r_i\rvert$ | Mitjana de les desviacions absolutes, en segons. |
| $R^2$ | $1-\frac{\sum_i r_i^2}{\sum_i(t_i^{\mathrm{corr}}-\overline t^{\mathrm{corr}})^2}$ | Millora d’ajust respecte de predir sempre el temps mitjà del grup. No té unitats. |

```python
# Calculem un error per observació.
residus = temps - prediccions

# Error quadràtic mitjà i arrel: retornem a unitats de segons.
rmse = float(np.sqrt(np.mean(residus ** 2)))

# Mitjana dels valors absoluts: els signes no es cancel·len.
mae = float(np.mean(np.abs(residus)))

# Comparem la suma d’errors quadràtics amb la variabilitat respecte de la mitjana.
sse = float(np.sum(residus ** 2))
sst = float(np.sum((temps - np.mean(temps)) ** 2))
r2 = 1.0 - sse / sst if sst > 0 else ""
```

Si tots els temps fossin iguals, el denominador de $R^2$ seria zero i el deixem buit. No hi ha un llindar universal de RMSE que garanteixi que el model és suficient: depèn de l’ús que en vulguem fer.

> Un RMSE de 0,26 s no garanteix errors inferiors a 0,26 s en totes les voltes. Tampoc és l’error del temps total de carrera ni un error de validació predictiva.

## 8. Resultats dels sis ajustos

Valors reproduïts amb les dades de partida i la correcció de combustible acordada. El CSV conserva més decimals.

| Compost | Pilot | Stint | n | Edats observades | b (s) | d (s/volta d’edat) | RMSE (s) | MAE (s) | R² |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| Soft | GAS | 1 | 12 | 5–16 | 80,9387 | 0,1330 | 0,2564 | 0,2336 | 0,7625 |
| Soft | OCO | 1 | 11 | 5–15 | 81,3687 | 0,1064 | 0,2910 | 0,1853 | 0,5723 |
| Medium | GAS | 2 | 22 | 2–23 | 80,8799 | 0,1172 | 0,3669 | 0,2609 | 0,8041 |
| Medium | OCO | 2 | 22 | 2–23 | 81,1737 | 0,1209 | 0,5473 | 0,3950 | 0,6627 |
| Hard | GAS | 3 | 27 | 2–28 | 81,2724 | 0,0732 | 0,5185 | 0,3188 | 0,5470 |
| Hard | OCO | 3 | 28 | 2–29 | 81,6829 | 0,0449 | 0,4680 | 0,3105 | 0,3749 |

La referència coincideix amb l’extrem inferior de l’interval: 5 per Soft i 2 per Medium i Hard.
Per això **no comparem els valors de b dels tres compostos com si fossin temps a la mateixa edat**.

![Observacions d’Alpine i sis rectes ajustades per mínims quadrats](resultats/grafics/ajustos_alpine.png)

### Lectura inicial

- Els sis pendents són positius sota la correcció de combustible utilitzada.
- Els pendents dels dos Medium són propers: aproximadament 0,117 i 0,121 s per volta d’edat. Això no demostra que siguin estadísticament iguals.
- Als Hard, els punts suggereixen una evolució que una recta única no recull completament. Els residus i possibles models alternatius s’hauran de revisar.
- Cap punt s’ha eliminat pel fet d’estar allunyat de la recta.
- Els indicadors descriuen grups amb intervals d’edat diferents; cal interpretar-ne les comparacions amb aquest context.

## 9. Fitxers i execució

| Fitxer del projecte | Paper |
|---|---|
| `src/ajustar_degradacio.py` | Implementa els ajustos, mètriques i gràfics. |
| `data/voltes_model.csv` | Entrada ja filtrada i corregida. |
| `resultats/taules/ajustos_alpine.csv` | Sortida dels coeficients i errors. |
| `resultats/grafics/ajustos_alpine.png` | Sortida del script amb els tres panells. |
| `resultats/grafics/exemple_recta_residus.png` | Figura didàctica addicional d’aquest README; el script actual no la regenera. |

Dependències: `numpy` i `matplotlib`. Des de la carpeta principal:

```powershell
# Instal·lem les biblioteques al mateix Python que executarà el programa.
python -m pip install numpy matplotlib

# Llegim el CSV preparat i calculem els ajustos.
python src/ajustar_degradacio.py
```

El programa desa els resultats i finalitza sense `plt.show()`. En repetir-lo substitueix els fitxers de sortida. Cal tancar el CSV de resultats a Excel abans de regenerar-lo.

Per mantenir visibles les imatges d’aquest document, conserva la carpeta `resultats/` al costat del README. El ZIP d’aquesta documentació manté aquesta estructura. A VS Code es pot obrir la previsualització Markdown amb `Ctrl+Shift+V`.

## 10. Limitacions i següent pas

| Què podem afirmar ara | Què encara no podem afirmar |
|---|---|
| Hem ajustat sis rectes a dades observades. | Que els pendents mesuren exclusivament degradació física. |
| Coneixem els errors sobre aquestes observacions. | Que tindrem els mateixos errors amb dades noves. |
| Les rectes descriuen una tendència dins de cada interval observat. | Que siguin fiables amb jocs nous o durades molt més llargues. |
| Hem mantingut separats pilots i stints. | Que ja existeixi una única corba validada d’Alpine per compost. |

El combustible és una hipòtesi fixa; el trànsit, la temperatura, l’evolució de pista i la gestió del pilot poden continuar afectant els temps. Cada compost s’ha observat en un moment diferent de carrera, de manera que la comparació entre compostos també té limitacions.

El següent pas és revisar els residus, valorar l’adequació de la forma lineal i definir una validació compatible amb la poca quantitat de stints disponibles. Aquest ajust encara no implementa les decisions de parades. Els 19 segons de boxes s’utilitzaran en el futur model d’estratègia, no en aquestes regressions.

## Fonts i reproducció

- Dades de partida: [TracingInsights-Archive/2024](https://github.com/TracingInsights-Archive/2024), còpia pública derivada de FastF1. Procedència detallada al fitxer `data/procedencia.json` del projecte.
- Codi utilitzat: `src/ajustar_degradacio.py`, sis regressions independents i mètriques d’ajust calculades explícitament.
- Referència de la funció: [documentació oficial de NumPy — numpy.linalg.lstsq](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html).
