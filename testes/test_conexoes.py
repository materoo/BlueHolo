import asyncio

import pytest

from blueholo.aplicacao.conexoes import Conexoes, Repeticao
from blueholo.dominio.dispositivo import Dispositivo, Tipo
from blueholo.dominio.erros import ErroDeBluetooth


def aparelho(nome):
    return Dispositivo(nome, nome, nome, Tipo.GENERICO, False, None)


A = aparelho("A")
B = aparelho("B")


class FonteFalsa:
    def __init__(self, falham=()):
        self.falham = falham
        self.chamadas = []

    async def _chamar(self, *chamada):
        self.chamadas.append(chamada)
        await asyncio.sleep(0)
        if chamada in self.falham:
            raise ErroDeBluetooth("Sem resposta.")

    async def conectar(self, caminho):
        await self._chamar("conectar", caminho)

    async def desconectar(self, caminho):
        await self._chamar("desconectar", caminho)

    async def ligar(self):
        await self._chamar("ligar")


async def executar(acao, *dispositivos, falham=()):
    fonte = FonteFalsa(falham)
    resultados = []
    conexoes = Conexoes(fonte, lambda _: None, resultados.append)
    await conexoes.executar(Repeticao(acao, dispositivos))
    return fonte.chamadas, resultados[0]


async def test_troca_com_sucesso():
    chamadas, resultado = await executar("trocar", A, B)
    assert chamadas == [("desconectar", "A"), ("conectar", "B")]
    assert resultado.sucesso
    assert resultado.conectado is B


async def test_troca_reconecta_a_uma_vez():
    chamadas, resultado = await executar(
        "trocar", A, B, falham=[("conectar", "B")]
    )
    assert chamadas == [("desconectar", "A"), ("conectar", "B"), ("conectar", "A")]
    assert not resultado.sucesso
    assert "A foi reconectado" in resultado.mensagem
    assert resultado.falhas == ("B",)
    assert resultado.repeticao == Repeticao("trocar", (A, B))


async def test_troca_sem_nenhum_conectado_no_fim():
    chamadas, resultado = await executar(
        "trocar", A, B, falham=[("conectar", "B"), ("conectar", "A")]
    )
    assert len(chamadas) == 3
    assert resultado.falhas == ("B", "A")
    assert resultado.repeticao == Repeticao("conectar", (B,))


async def test_troca_para_se_a_nao_desconecta():
    chamadas, resultado = await executar(
        "trocar", A, B, falham=[("desconectar", "A")]
    )
    assert chamadas == [("desconectar", "A")]
    assert "A troca parou" in resultado.mensagem


@pytest.mark.parametrize("acao", ["conectar", "desconectar"])
async def test_falha_pode_ser_repetida(acao):
    _, resultado = await executar(acao, A, falham=[(acao, "A")])
    assert not resultado.sucesso
    assert resultado.repeticao == Repeticao(acao, (A,))


async def test_uma_operacao_por_vez():
    fonte = FonteFalsa()
    resultados = []
    conexoes = Conexoes(fonte, lambda _: None, resultados.append)
    await asyncio.gather(
        conexoes.executar(Repeticao("conectar", (A,))),
        conexoes.executar(Repeticao("conectar", (B,))),
    )
    assert fonte.chamadas == [("conectar", "A")]
    assert len(resultados) == 1
