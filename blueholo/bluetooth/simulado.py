import asyncio
from dataclasses import replace

from blueholo.dominio.dispositivo import (
    Dispositivo,
    Encontrado,
    EstadoBluetooth,
    identificar_tipo,
)
from blueholo.dominio.erros import ErroDeBluetooth
from blueholo.dominio.pareamento import Pedido
from blueholo.idioma import t

APARELHOS = (
    ("Buds simulado", "audio-headset", True, 71),
    ("Headset simulado", "audio-headset", False, None),
    ("Controle simulado", "input-gaming", True, 21),
    ("Mouse simulado", "input-mouse", True, None),
    ("Teclado simulado", "input-keyboard", False, None),
    ("Caixa de som simulada", "audio-card", False, None),
    ("Celular simulado", "phone", False, None),
    ("Aparelho simulado", None, False, None),
)

SEM_RESPOSTA = ("Caixa de som simulada", "Aparelho simulado")
POR_PERTO = (
    ("Fone novo", "audio-headset", 4, None),
    ("Celular novo", "phone", 3, Pedido("confirmar", "482913")),
    ("", None, 1, None),
    ("Teclado novo", "input-keyboard", 2, Pedido("mostrar", "061527")),
    ("Controle antigo", "input-gaming", 2, Pedido("digitar")),
)
BATERIA_AO_CONECTAR = {"Headset simulado": 18, "Teclado simulado": 8}
CENARIOS = ("normal", "desligado", "vazio", "sem-adaptador", "parado")


def desconectar_todos(estado):
    return replace(
        estado,
        dispositivos=tuple(
            replace(d, conectado=False, bateria=None) for d in estado.dispositivos
        ),
    )


def estado_do_cenario(cenario):
    if cenario == "parado":
        return EstadoBluetooth()
    if cenario == "sem-adaptador":
        return EstadoBluetooth(servico_ativo=True)
    if cenario == "desligado":
        return replace(desconectar_todos(estado_inicial()), ligado=False)
    if cenario == "vazio":
        return desconectar_todos(estado_inicial())
    return estado_inicial()


def estado_inicial():
    return EstadoBluetooth(
        servico_ativo=True,
        adaptador_presente=True,
        ligado=True,
        dispositivos=tuple(
            Dispositivo(
                caminho=f"/simulado/{indice}",
                endereco=f"00:00:00:00:00:{indice:02X}",
                nome=nome,
                tipo=identificar_tipo(icone, nome),
                conectado=conectado,
                bateria=bateria,
            )
            for indice, (nome, icone, conectado, bateria) in enumerate(APARELHOS)
        ),
    )


def com_nomes_traduzidos(estado):
    return replace(
        estado,
        dispositivos=tuple(replace(d, nome=t(d.nome)) for d in estado.dispositivos),
        encontrados=tuple(replace(e, nome=t(e.nome)) for e in estado.encontrados),
    )


class FonteSimulada:
    def __init__(self, ao_mudar, intervalo=2, cenario="normal", encenar=False):
        self._ao_mudar = ao_mudar
        self._intervalo = intervalo
        self._encenar_mudancas = encenar
        self._estado = estado_do_cenario(cenario)
        self._tarefa = None
        self._busca = None
        self._cancelado = asyncio.Event()

    async def iniciar(self):
        self._ao_mudar(com_nomes_traduzidos(self._estado))
        if self._encenar_mudancas:
            self._tarefa = asyncio.create_task(self._encenar())

    async def fechar(self):
        await self.parar_busca()
        if self._tarefa:
            self._tarefa.cancel()
            await asyncio.gather(self._tarefa, return_exceptions=True)

    async def conectar(self, caminho):
        await asyncio.sleep(self._intervalo)
        nome = self._nome(caminho)
        if nome in SEM_RESPOSTA:
            raise ErroDeBluetooth(
                "O dispositivo não respondeu. Verifique se está ligado e por perto."
            )
        self._alterar(
            nome, conectado=True, bateria=BATERIA_AO_CONECTAR.get(nome, 65)
        )

    async def desconectar(self, caminho):
        await asyncio.sleep(self._intervalo / 2)
        self._alterar(self._nome(caminho), conectado=False, bateria=None)

    async def iniciar_busca(self):
        self.limpar_busca()
        self._busca = asyncio.create_task(self._descobrir())

    async def parar_busca(self):
        if self._busca:
            self._busca.cancel()
            await asyncio.gather(self._busca, return_exceptions=True)
            self._busca = None

    def limpar_busca(self):
        self._publicar(replace(self._estado, encontrados=()))

    async def _descobrir(self):
        for indice, (nome, icone, sinal, _) in enumerate(POR_PERTO):
            await asyncio.sleep(self._intervalo / 3)
            endereco = f"00:00:00:00:01:{indice:02X}"
            novo = Encontrado(
                f"/simulado/novo/{indice}",
                endereco,
                nome,
                identificar_tipo(icone, nome),
                sinal,
            )
            if all(d.endereco != endereco for d in self._estado.dispositivos):
                self._publicar(
                    replace(
                        self._estado, encontrados=(*self._estado.encontrados, novo)
                    )
                )

    async def parear(self, caminho, perguntar):
        self._cancelado.clear()
        novo = next(e for e in self._estado.encontrados if e.caminho == caminho)
        pedido = next(p for n, _, _, p in POR_PERTO if n == novo.nome)
        await asyncio.sleep(self._intervalo / 2)
        if pedido and not await perguntar(pedido):
            raise ErroDeBluetooth("O pareamento foi cancelado.")
        try:
            async with asyncio.timeout(self._intervalo * 2):
                await self._cancelado.wait()
            raise ErroDeBluetooth("O pareamento foi cancelado.")
        except TimeoutError:
            pass
        self._publicar(
            replace(
                self._estado,
                encontrados=tuple(
                    e for e in self._estado.encontrados if e != novo
                ),
                dispositivos=(
                    Dispositivo(
                        caminho, novo.endereco, novo.nome, novo.tipo, False, None
                    ),
                    *self._estado.dispositivos,
                ),
            )
        )

    async def cancelar_pareamento(self, caminho):
        self._cancelado.set()

    async def ligar(self):
        await asyncio.sleep(self._intervalo / 2)
        self._publicar(replace(self._estado, ligado=True))

    def _nome(self, caminho):
        return next(
            d.nome for d in self._estado.dispositivos if d.caminho == caminho
        )

    async def _encenar(self):
        passos = (
            lambda: self._alterar("Controle simulado", bateria=20),
            lambda: self._alterar("Controle simulado", bateria=10),
            lambda: self._alterar("Headset simulado", conectado=True),
            lambda: self._alterar("Headset simulado", bateria=88),
            lambda: self._alterar("Buds simulado", conectado=False, bateria=None),
            self._desligar,
            lambda: self._publicar(replace(self._estado, ligado=True)),
        )
        for passo in passos:
            await asyncio.sleep(self._intervalo)
            passo()

    def _alterar(self, nome, **mudancas):
        self._publicar(
            replace(
                self._estado,
                dispositivos=tuple(
                    replace(d, **mudancas) if d.nome == nome else d
                    for d in self._estado.dispositivos
                ),
            )
        )

    def _desligar(self):
        self._publicar(replace(desconectar_todos(self._estado), ligado=False))

    def _publicar(self, estado):
        self._estado = estado
        self._ao_mudar(com_nomes_traduzidos(estado))
