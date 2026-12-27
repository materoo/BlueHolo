import pytest

from blueholo.dominio.dispositivo import Tipo, identificar_tipo


@pytest.mark.parametrize(
    ("icone", "nome", "tipo"),
    [
        ("audio-headset", "Buds FE de Fulano", Tipo.FONES_PEQUENOS),
        ("audio-headphones", "AirPods Pro", Tipo.FONES_PEQUENOS),
        ("audio-headset", "WH-1000XM4", Tipo.HEADSET),
        ("input-gaming", "Controle", Tipo.CONTROLE),
        ("input-mouse", "Mouse Buds", Tipo.MOUSE),
        ("input-keyboard", "Teclado", Tipo.TECLADO),
        ("audio-card", "Caixa", Tipo.CAIXA_DE_SOM),
        ("phone", "Celular", Tipo.CELULAR),
        ("camera-photo", "Câmera", Tipo.GENERICO),
        (None, "Sem ícone", Tipo.GENERICO),
    ],
)
def test_identifica_tipo(icone, nome, tipo):
    assert identificar_tipo(icone, nome) is tipo
