from dataclasses import dataclass


@dataclass(frozen=True)
class Pedido:
    tipo: str
    codigo: str = ""
    numerico: bool = False
