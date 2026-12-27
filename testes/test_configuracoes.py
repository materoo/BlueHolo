import pytest

from blueholo.aplicacao.configuracoes import Configuracoes


def test_salva_e_recupera(tmp_path):
    caminho = tmp_path / "pasta com espaço" / "configuracoes.json"
    Configuracoes(caminho).ultimo_dispositivo = "AA"
    assert Configuracoes(caminho).ultimo_dispositivo == "AA"


@pytest.mark.parametrize("conteudo", ["{quebrado", "[]", ""])
def test_arquivo_invalido_usa_padrao(tmp_path, conteudo):
    caminho = tmp_path / "configuracoes.json"
    caminho.write_text(conteudo)
    assert Configuracoes(caminho).ultimo_dispositivo is None
