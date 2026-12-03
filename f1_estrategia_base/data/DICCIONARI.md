# Columnes del CSV

Una fila és un registre d'una volta d'un pilot. Els temps estan en segons.
No s'ha aplicat cap filtre de qualitat ni s'ha ajustat cap model.

| Columna | Significat |
|---|---|
| Driver | Abreviatura del pilot. |
| DriverNumber | Dorsal del pilot. |
| Team | Escuderia registrada a la font. |
| LapNumber | Número de volta de carrera del pilot. |
| LapTime_s | Temps per volta en segons; no és una predicció. |
| Compound | Compost registrat. |
| TyreLife | Edat registrada del joc en voltes; pot incloure ús anterior. |
| Stint | Tram entre canvis de joc segons la font. |
| FreshTyre | Indica si el joc era nou a l'inici del stint. |
| PitInTime_s | Instant d'entrada a boxes respecte del rellotge de sessió. |
| PitOutTime_s | Instant de sortida de boxes respecte del rellotge de sessió. |
| TrackStatus | Codi d'estat de pista de la font, preservat com a text. |
| IsAccurate | Indicador de precisió de FastF1 preservat de l'arxiu. |
| Deleted | Indicador de volta eliminada preservat de l'arxiu. |
| FastF1Generated | Indicador de registre generat per FastF1 preservat de l'arxiu. |

Les cel·les buides representen dades absents: no s'han convertit a zero.
Els booleans s'escriuen com True/False. Cada volta pot tenir diversos indicadors.

PitInTime_s i PitOutTime_s són instants, no la pèrdua neta d'una parada.
La seva diferència tampoc equival automàticament a la pèrdua respecte de continuar en pista.
La sortida inicial a pista no s'ha de comptar automàticament com una parada de carrera.

No hi ha columna de càrrega real de combustible. La representarem més endavant
amb hipòtesis documentades o estimacions i una anàlisi de sensibilitat.
La neteja i el contrast de qualitat de la còpia pública encara estan pendents.
