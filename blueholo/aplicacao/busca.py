import asyncio
import logging
from dataclasses import dataclass

from blueholo.dominio.erros import ErroDeBluetooth
from blueholo.idioma import t

DURACAO = 60

registro_de_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class EstadoDaBusca:
    ativa: bool
    erro: str = ""


class Busca:
    def __init__(self, fonte, ao_mudar, duracao=DURACAO):
        self._fonte = fonte
        self._ao_mudar = ao_mudar
        self._duracao = duracao
        self._ativa = False
        self._prazo = None
        self._trava = asyncio.Lock()

    async def iniciar(self):
        async with self._trava:
            if self._ativa:
                return
            try:
                await self._fonte.iniciar_busca()
            except ErroDeBluetooth as erro:
                self._ao_mudar(
                    EstadoDaBusca(
                        False, t("Não foi possível procurar. {erro}", erro=erro)
                    )
                )
                return
            self._ativa = True
            self._ao_mudar(EstadoDaBusca(True))
            self._prazo = asyncio.create_task(self._esgotar())

    async def parar(self):
        if self._prazo and self._prazo is not asyncio.current_task():
            self._prazo.cancel()
        self._prazo = None
        async with self._trava:
            if not self._ativa:
                return
            self._ativa = False
            try:
                await self._fonte.parar_busca()
            except ErroDeBluetooth as erro:
                registro_de_log.info("Busca não encerrada: %s", erro)
            self._ao_mudar(EstadoDaBusca(False))

    async def encerrar(self):
        await self.parar()
        self._fonte.limpar_busca()

    async def _esgotar(self):
        await asyncio.sleep(self._duracao)
        await self.parar()
