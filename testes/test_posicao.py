import pytest

from blueholo.dominio.posicao import (
    Area,
    encaixar,
    manter_visivel,
    posicao_inicial,
)

TELA = Area(0, 0, 1920, 1080)
SEGUNDA = Area(1920, 0, 1280, 720)


@pytest.mark.parametrize(
    ("ponto", "areas", "esperado"),
    [
        ((100, 200), [TELA], (100, 200)),
        ((-10, 200), [TELA], (0, 200)),
        ((2500, 50), [TELA, SEGUNDA], (2500, 50)),
        ((2500, 50), [TELA], (1836, 12)),
        ((-900, 5000), [TELA], (12, 964)),
    ],
)
def test_mantem_na_area_visivel(ponto, areas, esperado):
    assert manter_visivel(*ponto, 72, 104, areas) == esperado


def test_encaixa_perto_das_bordas():
    assert encaixar(5, 30, 72, 104, TELA) == (12, 12)
    assert encaixar(1850, 500, 72, 104, TELA) == (1836, 500)


def test_posicoes_iniciais_nao_se_sobrepoem():
    primeira = posicao_inicial(0, 72, 104, TELA)
    segunda = posicao_inicial(1, 72, 104, TELA)
    assert primeira == (1836, 12)
    assert segunda[0] + 72 <= primeira[0]
