import pytest

from blueholo.aplicacao.avisos import Avisos
from blueholo.aplicacao.configuracoes import Configuracoes
from blueholo.dominio.avisos import avaliar
from blueholo.dominio.dispositivo import Dispositivo, Tipo


def percorrer(leituras):
    avisados, avisos = set(), []
    for bateria in leituras:
        novo, avisados = avaliar(bateria, avisados)
        if novo:
            avisos.append((bateria, novo))
    return avisos


@pytest.mark.parametrize(
    ("leituras", "avisos"),
    [
        ([50, 21, 20, 19, 11, 10, 9, 0], [(20, 20), (10, 10)]),
        ([20, 21, 20, 24, 20], [(20, 20)]),
        ([20, 25, 20], [(20, 20), (20, 20)]),
        ([8, 9, 14, 10], [(8, 10)]),
        ([8, 15, 10], [(8, 10), (10, 10)]),
        ([8, 15, 20], [(8, 10)]),
        ([20, None, 19], [(20, 20)]),
        ([None], []),
        ([8, 100, 18], [(8, 10), (18, 20)]),
    ],
)
def test_limites_e_recarga(leituras, avisos):
    assert percorrer(leituras) == avisos


def aparelho(bateria, conectado=True):
    return Dispositivo("/a", "AA", "Buds FE", Tipo.FONES_PEQUENOS, conectado, bateria)


def test_nao_repete_depois_de_reiniciar_ou_reconectar(tmp_path):
    caminho = tmp_path / "configuracoes.json"
    enviados = []
    for estado in (aparelho(20), aparelho(None, False), aparelho(18)):
        avisos = Avisos(Configuracoes(caminho), lambda *a: enviados.append(a))
        avisos.verificar([estado])
    assert enviados == [("Bateria baixa", "Buds FE está com 20%.")]


def test_nivel_critico_tem_titulo_proprio():
    enviados = []
    Avisos(Configuracoes(), lambda *a: enviados.append(a)).verificar([aparelho(8)])
    assert enviados == [("Bateria muito baixa", "Buds FE está com 8%.")]
