import logging
from dataclasses import dataclass

from blueholo.dominio.dispositivo import Dispositivo, Encontrado
from blueholo.dominio.erros import ErroDeBluetooth

registro_de_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Operacao:
    acao: str
    caminho: str | None = None


@dataclass(frozen=True)
class Repeticao:
    acao: str
    dispositivos: tuple[Dispositivo | Encontrado, ...] = ()


@dataclass(frozen=True)
class Resultado:
    sucesso: bool
    mensagem: str
    conectado: Dispositivo | Encontrado | None = None
    falhas: tuple[str, ...] = ()
    repeticao: Repeticao | None = None


class Conexoes:
    def __init__(self, fonte, ao_mudar, ao_terminar, busca=None, perguntar=None):
        self._fonte = fonte
        self._ao_mudar = ao_mudar
        self._ao_terminar = ao_terminar
        self._busca = busca
        self._perguntar = perguntar
        self._ocupado = False

    async def executar(self, repeticao):
        acoes = {
            "conectar": self._conectar,
            "desconectar": self._desconectar,
            "trocar": self._trocar,
            "ligar": self._ligar,
            "parear": self._parear,
        }
        if self._ocupado:
            return
        self._ocupado = True
        try:
            resultado = await acoes[repeticao.acao](*repeticao.dispositivos)
        except Exception:
            registro_de_log.exception("Falha inesperada em %s", repeticao.acao)
            resultado = Resultado(
                False, "Ocorreu um erro inesperado.", repeticao=repeticao
            )
        finally:
            self._ocupado = False
            self._ao_mudar(None)
        self._ao_terminar(resultado)

    async def _conectar(self, dispositivo):
        erro = await self._tentar_conectar(dispositivo)
        if erro is None:
            return Resultado(True, f"{dispositivo.nome} conectado.", dispositivo)
        return Resultado(
            False,
            f"Não foi possível conectar {dispositivo.nome}. {erro}",
            falhas=(dispositivo.caminho,),
            repeticao=Repeticao("conectar", (dispositivo,)),
        )

    async def _desconectar(self, dispositivo):
        erro = await self._tentar_desconectar(dispositivo)
        if erro is None:
            return Resultado(True, f"{dispositivo.nome} desconectado.")
        return Resultado(
            False,
            f"Não foi possível desconectar {dispositivo.nome}. {erro}",
            falhas=(dispositivo.caminho,),
            repeticao=Repeticao("desconectar", (dispositivo,)),
        )

    async def _trocar(self, atual, novo):
        erro = await self._tentar_desconectar(atual)
        if erro is not None:
            return Resultado(
                False,
                f"A troca parou: não foi possível desconectar {atual.nome}. {erro}",
                falhas=(atual.caminho,),
                repeticao=Repeticao("trocar", (atual, novo)),
            )
        erro = await self._tentar_conectar(novo)
        if erro is None:
            return Resultado(
                True, f"{atual.nome} desconectado e {novo.nome} conectado.", novo
            )
        falha = f"Não foi possível conectar {novo.nome}. {erro}"
        if await self._tentar_conectar(atual) is None:
            return Resultado(
                False,
                f"{falha} {atual.nome} foi reconectado.",
                conectado=atual,
                falhas=(novo.caminho,),
                repeticao=Repeticao("trocar", (atual, novo)),
            )
        return Resultado(
            False,
            f"{falha} {atual.nome} também não reconectou.",
            falhas=(novo.caminho, atual.caminho),
            repeticao=Repeticao("conectar", (novo,)),
        )

    async def _parear(self, novo):
        self._ao_mudar(Operacao("pareando", novo.caminho))
        await self._busca.parar()
        try:
            await self._fonte.parear(novo.caminho, self._perguntar)
        except ErroDeBluetooth as erro:
            return Resultado(
                False,
                f"Não foi possível parear {novo.nome}. {erro}",
                falhas=(novo.caminho,),
                repeticao=Repeticao("parear", (novo,)),
            )
        erro = await self._tentar_conectar(novo)
        if erro is None:
            return Resultado(True, f"{novo.nome} pareado e conectado.", novo)
        return Resultado(
            False,
            f"{novo.nome} foi pareado, mas não conectou. {erro}",
            falhas=(novo.caminho,),
            repeticao=Repeticao("conectar", (novo,)),
        )

    async def _ligar(self):
        self._ao_mudar(Operacao("ligando"))
        try:
            await self._fonte.ligar()
        except ErroDeBluetooth as erro:
            return Resultado(
                False,
                f"Não foi possível ligar o Bluetooth. {erro}",
                repeticao=Repeticao("ligar"),
            )
        return Resultado(True, "Bluetooth ligado.")

    async def _tentar_conectar(self, dispositivo):
        self._ao_mudar(Operacao("conectando", dispositivo.caminho))
        try:
            await self._fonte.conectar(dispositivo.caminho)
        except ErroDeBluetooth as erro:
            return erro
        return None

    async def _tentar_desconectar(self, dispositivo):
        self._ao_mudar(Operacao("desconectando", dispositivo.caminho))
        try:
            await self._fonte.desconectar(dispositivo.caminho)
        except ErroDeBluetooth as erro:
            return erro
        return None
