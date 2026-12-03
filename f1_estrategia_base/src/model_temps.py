"""Hipòtesis inicials del model de carrera."""

PERDUA_BOXES_S = 19.0
GUANY_COMBUSTIBLE_S_PER_VOLTA = 0.05

# Aquestes escuderies només tindran aquests compostos disponibles al model.
COMPOSTOS_RESTRINGITS = {
    "McLaren": ("SOFT", "MEDIUM"),
    "Red Bull Racing": ("SOFT", "MEDIUM"),
}

COMPOSTOS_GENERALS = ("SOFT", "MEDIUM", "HARD")


def compostos_permesos(escuderia):
    return COMPOSTOS_RESTRINGITS.get(escuderia, COMPOSTOS_GENERALS)


def corregir_combustible(temps_volta, volta_carrera):
    """
    Porta el temps observat a la referència de combustible de la volta 1.

    Com que el cotxe es fa més ràpid amb menys combustible,
    afegim el guany acumulat per eliminar aquest avantatge.
    """
    guany_acumulat = GUANY_COMBUSTIBLE_S_PER_VOLTA * (volta_carrera - 1)
    return temps_volta + guany_acumulat