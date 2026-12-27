import asyncio

from blueholo.bluetooth.simulado import FonteSimulada, estado_inicial
from blueholo.dominio.dispositivo import EstadoBluetooth
from blueholo.terminal import diferencas, tabela, texto_seguro


def test_tabela_mostra_nao_disponivel():
    linha = next(l for l in tabela(estado_inicial()) if "Mouse" in l)
    assert linha.endswith("não disponível")


def test_mensagens_de_situacao():
    assert tabela(EstadoBluetooth()) == ["Serviço de Bluetooth parado"]
    assert tabela(EstadoBluetooth(servico_ativo=True)) == [
        "Nenhum adaptador Bluetooth encontrado"
    ]
    desligado = EstadoBluetooth(servico_ativo=True, adaptador_presente=True)
    assert tabela(desligado) == ["Bluetooth desligado", "Nenhum dispositivo pareado"]


def test_remove_caracteres_de_controle_do_nome():
    assert texto_seguro("Fone\x1b[2J") == "Fone?[2J"


async def test_encenacao_simulada_mostra_cada_mudanca():
    estados = []
    fonte = FonteSimulada(estados.append, intervalo=0, encenar=True)
    await fonte.iniciar()
    async with asyncio.timeout(2):
        while len(estados) < 8:
            await asyncio.sleep(0)
    await fonte.fechar()
    linhas = [l for a, b in zip(estados, estados[1:]) for l in diferencas(a, b)]
    assert "Controle simulado: bateria 10%" in linhas
    assert "Headset simulado: conectado" in linhas
    assert "Buds simulado: desconectado" in linhas
    assert "Bluetooth desligado" in linhas
    assert linhas[-1] == "Bluetooth ligado"
