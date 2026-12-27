LIMITES = (10, 20)
MARGEM_DE_RECARGA = 5


def avaliar(bateria, avisados):
    if bateria is None:
        return None, avisados
    restantes = {
        limite for limite in avisados if bateria < limite + MARGEM_DE_RECARGA
    }
    for limite in LIMITES:
        if bateria <= limite:
            novo = None if limite in restantes else limite
            return novo, restantes | {l for l in LIMITES if l >= limite}
    return None, restantes
