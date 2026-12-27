from dataclasses import dataclass

MARGEM = 12
DISTANCIA_DE_ENCAIXE = 28


@dataclass(frozen=True)
class Area:
    x: int
    y: int
    largura: int
    altura: int

    @property
    def direita(self):
        return self.x + self.largura

    @property
    def baixo(self):
        return self.y + self.altura


def _limitar(valor, minimo, maximo):
    return max(minimo, min(valor, maximo))


def manter_visivel(x, y, largura, altura, areas):
    centro_x, centro_y = x + largura / 2, y + altura / 2
    for area in areas:
        if area.x <= centro_x < area.direita and area.y <= centro_y < area.baixo:
            return (
                _limitar(x, area.x, area.direita - largura),
                _limitar(y, area.y, area.baixo - altura),
            )
    cantos = [
        (canto_x, canto_y)
        for area in areas
        for canto_x in (area.x + MARGEM, area.direita - largura - MARGEM)
        for canto_y in (area.y + MARGEM, area.baixo - altura - MARGEM)
    ]
    return min(cantos, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)


def encaixar(x, y, largura, altura, area):
    def aproximar(valor, inicio, fim):
        for alvo in (inicio + MARGEM, fim - MARGEM):
            if abs(valor - alvo) <= DISTANCIA_DE_ENCAIXE:
                return alvo
        return valor

    return (
        aproximar(x, area.x, area.direita - largura),
        aproximar(y, area.y, area.baixo - altura),
    )


def posicao_inicial(ordem, largura, altura, area):
    return (
        area.direita - MARGEM - (largura + MARGEM) * (ordem + 1) + MARGEM,
        area.y + MARGEM,
    )
