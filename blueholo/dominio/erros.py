from blueholo.idioma import t


class ErroTraduzido(Exception):
    def __str__(self):
        return t(super().__str__())


class ErroDeBluetooth(ErroTraduzido):
    pass
