from dataclasses import dataclass
from enum import Enum


class Tipo(Enum):
    HEADSET = "Headset"
    FONES_PEQUENOS = "Fones pequenos"
    CONTROLE = "Controle"
    MOUSE = "Mouse"
    TECLADO = "Teclado"
    CAIXA_DE_SOM = "Caixa de som"
    CELULAR = "Celular"
    GENERICO = "Genérico"


TIPOS_POR_ICONE = {
    "audio-headset": Tipo.HEADSET,
    "audio-headphones": Tipo.HEADSET,
    "input-gaming": Tipo.CONTROLE,
    "input-mouse": Tipo.MOUSE,
    "input-keyboard": Tipo.TECLADO,
    "audio-card": Tipo.CAIXA_DE_SOM,
    "audio-speakers": Tipo.CAIXA_DE_SOM,
    "phone": Tipo.CELULAR,
}

NOMES_DE_FONES_PEQUENOS = ("buds", "airpods", "earpods", "airdots")


def identificar_tipo(icone, nome):
    tipo = TIPOS_POR_ICONE.get(icone, Tipo.GENERICO)
    if tipo is Tipo.HEADSET and any(
        termo in nome.lower() for termo in NOMES_DE_FONES_PEQUENOS
    ):
        return Tipo.FONES_PEQUENOS
    return tipo


@dataclass(frozen=True)
class Dispositivo:
    caminho: str
    endereco: str
    nome: str
    tipo: Tipo
    conectado: bool
    bateria: int | None


@dataclass(frozen=True)
class Encontrado:
    caminho: str
    endereco: str
    nome: str
    tipo: Tipo
    sinal: int


@dataclass(frozen=True)
class EstadoBluetooth:
    servico_ativo: bool = False
    adaptador_presente: bool = False
    ligado: bool = False
    dispositivos: tuple[Dispositivo, ...] = ()
    encontrados: tuple[Encontrado, ...] = ()
