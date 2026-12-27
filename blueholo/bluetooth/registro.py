from blueholo.dominio.dispositivo import (
    Dispositivo,
    Encontrado,
    EstadoBluetooth,
    identificar_tipo,
)

ADAPTADOR = "org.bluez.Adapter1"
DISPOSITIVO = "org.bluez.Device1"
BATERIA = "org.bluez.Battery1"

UPOWER_ESTADO_DESCONHECIDO = 0
UPOWER_NIVEIS_COM_PORCENTAGEM = (0, 1)

LIMITES_DE_SINAL = (-80, -67, -55)
PESO_DO_SINAL_ANTERIOR = 0.7


def nivel_do_sinal(rssi):
    return 1 + sum(rssi >= limite for limite in LIMITES_DE_SINAL)


class Registro:
    def __init__(self):
        self.servico_ativo = False
        self._bluez = {}
        self._upower = {}
        self._procurando = False
        self._sinais = {}

    def carregar_bluez(self, objetos):
        self.servico_ativo = True
        self._bluez = {
            caminho: {nome: dict(props) for nome, props in interfaces.items()}
            for caminho, interfaces in objetos.items()
        }

    def limpar_bluez(self):
        self.servico_ativo = False
        self._bluez = {}

    def carregar_upower(self, dispositivos):
        self._upower = {
            caminho: dict(props) for caminho, props in dispositivos.items()
        }

    def interfaces_adicionadas(self, caminho, interfaces):
        self._bluez.setdefault(caminho, {}).update(
            {nome: dict(props) for nome, props in interfaces.items()}
        )
        self._anotar_sinal(caminho, interfaces.get(DISPOSITIVO, {}))

    def interfaces_removidas(self, caminho, nomes):
        interfaces = self._bluez.get(caminho, {})
        for nome in nomes:
            interfaces.pop(nome, None)
        if not interfaces:
            self._bluez.pop(caminho, None)
            self._sinais.pop(caminho, None)

    def bluez_mudou(self, caminho, interface, mudancas, invalidadas):
        props = self._bluez.get(caminho, {}).get(interface)
        self._atualizar(props, mudancas, invalidadas)
        if interface == DISPOSITIVO:
            self._anotar_sinal(caminho, mudancas)

    def upower_mudou(self, caminho, mudancas, invalidadas):
        self._atualizar(self._upower.get(caminho), mudancas, invalidadas)

    @staticmethod
    def _atualizar(props, mudancas, invalidadas):
        if props is None:
            return
        props.update(mudancas)
        for nome in invalidadas:
            props.pop(nome, None)

    def iniciar_busca(self):
        self._procurando = True
        self._sinais = {}
        for caminho, interfaces in self._bluez.items():
            self._anotar_sinal(caminho, interfaces.get(DISPOSITIVO, {}))

    def parar_busca(self):
        self._procurando = False

    def limpar_busca(self):
        self._procurando = False
        self._sinais = {}

    def _anotar_sinal(self, caminho, props):
        rssi = props.get("RSSI")
        if self._procurando and rssi is not None:
            anterior = self._sinais.get(caminho, rssi)
            self._sinais[caminho] = (
                PESO_DO_SINAL_ANTERIOR * anterior
                + (1 - PESO_DO_SINAL_ANTERIOR) * rssi
            )

    def _encontrados(self):
        for caminho, rssi in self._sinais.items():
            props = self._bluez.get(caminho, {}).get(DISPOSITIVO)
            if props is None or props.get("Paired"):
                continue
            nome = props.get("Name") or ""
            yield Encontrado(
                caminho=caminho,
                endereco=props["Address"],
                nome=nome,
                tipo=identificar_tipo(props.get("Icon"), nome),
                sinal=nivel_do_sinal(rssi),
            )

    def adaptador(self):
        for caminho, interfaces in self._bluez.items():
            if ADAPTADOR in interfaces:
                return caminho
        return None

    def estado(self):
        adaptadores = [
            interfaces[ADAPTADOR]
            for interfaces in self._bluez.values()
            if ADAPTADOR in interfaces
        ]
        dispositivos = [
            self._dispositivo(caminho, interfaces)
            for caminho, interfaces in self._bluez.items()
            if interfaces.get(DISPOSITIVO, {}).get("Paired")
        ]
        return EstadoBluetooth(
            servico_ativo=self.servico_ativo,
            adaptador_presente=bool(adaptadores),
            ligado=any(props.get("Powered") for props in adaptadores),
            dispositivos=tuple(
                sorted(
                    dispositivos,
                    key=lambda d: (not d.conectado, d.nome.lower(), d.endereco),
                )
            ),
            encontrados=tuple(self._encontrados()),
        )

    def _dispositivo(self, caminho, interfaces):
        props = interfaces[DISPOSITIVO]
        endereco = props["Address"]
        nome = props.get("Alias") or props.get("Name") or endereco
        conectado = bool(props.get("Connected"))
        return Dispositivo(
            caminho=caminho,
            endereco=endereco,
            nome=nome,
            tipo=identificar_tipo(props.get("Icon"), nome),
            conectado=conectado,
            bateria=self._bateria(caminho, interfaces) if conectado else None,
        )

    def _bateria(self, caminho, interfaces):
        porcentagem = interfaces.get(BATERIA, {}).get("Percentage")
        if porcentagem is not None:
            return porcentagem
        for props in self._upower.values():
            if props.get("NativePath") == caminho:
                return self._bateria_upower(props)
        return None

    @staticmethod
    def _bateria_upower(props):
        porcentagem = props.get("Percentage")
        if porcentagem is None or not props.get("IsPresent"):
            return None
        if props.get("BatteryLevel", 0) not in UPOWER_NIVEIS_COM_PORCENTAGEM:
            return None
        desconhecido = props.get("State", 0) == UPOWER_ESTADO_DESCONHECIDO
        if porcentagem == 0 and desconhecido:
            return None
        return round(porcentagem)
