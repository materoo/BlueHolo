from enum import Enum


class Nivel(Enum):
    DESCONHECIDO = "desconhecido"
    NORMAL = "normal"
    BAIXO = "baixo"
    CRITICO = "critico"


def nivel_da_bateria(porcentagem):
    if porcentagem is None:
        return Nivel.DESCONHECIDO
    if porcentagem <= 10:
        return Nivel.CRITICO
    if porcentagem <= 20:
        return Nivel.BAIXO
    return Nivel.NORMAL
