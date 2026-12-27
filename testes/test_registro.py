import pytest

from blueholo.bluetooth.registro import BATERIA, DISPOSITIVO, Registro

CAMINHO = "/org/bluez/hci0/dev_AA"
UPOWER = "/org/freedesktop/UPower/devices/headset_dev_AA"


def criar(bateria=71, **props):
    interfaces = {
        DISPOSITIVO: {
            "Address": "AA",
            "Alias": "Buds FE",
            "Icon": "audio-headset",
            "Paired": True,
            "Connected": True,
            **props,
        }
    }
    if bateria is not None:
        interfaces[BATERIA] = {"Percentage": bateria}
    registro = Registro()
    registro.carregar_bluez(
        {"/org/bluez/hci0": {"org.bluez.Adapter1": {"Powered": True}},
         CAMINHO: interfaces}
    )
    return registro


def upower(**props):
    return {
        UPOWER: {
            "NativePath": CAMINHO,
            "Percentage": 64.0,
            "State": 0,
            "IsPresent": True,
            "BatteryLevel": 1,
            **props,
        }
    }


def bateria(registro):
    return registro.estado().dispositivos[0].bateria


def test_bluez_tem_prioridade_sobre_upower():
    registro = criar()
    registro.carregar_upower(upower())
    assert bateria(registro) == 71


def test_usa_upower_sem_bateria_no_bluez():
    registro = criar(bateria=None)
    registro.carregar_upower(upower())
    assert bateria(registro) == 64


@pytest.mark.parametrize(
    "props",
    [
        {"Percentage": 0.0},
        {"IsPresent": False},
        {"BatteryLevel": 8, "Percentage": 100.0},
        {"NativePath": "hidpp_battery_0"},
    ],
)
def test_upower_sem_dado_confiavel(props):
    registro = criar(bateria=None)
    registro.carregar_upower(upower(**props))
    assert bateria(registro) is None


def test_zero_do_upower_vale_com_estado_conhecido():
    registro = criar(bateria=None)
    registro.carregar_upower(upower(Percentage=0.0, State=2))
    assert bateria(registro) == 0


def test_desconectado_nao_mostra_bateria_antiga():
    registro = criar()
    registro.bluez_mudou(CAMINHO, DISPOSITIVO, {"Connected": False}, [])
    assert bateria(registro) is None


def test_ignora_nao_pareado():
    assert criar(Paired=False).estado().dispositivos == ()


def test_bateria_chega_e_sai_por_interface():
    registro = criar(bateria=None)
    registro.interfaces_adicionadas(CAMINHO, {BATERIA: {"Percentage": 50}})
    assert bateria(registro) == 50
    registro.interfaces_removidas(CAMINHO, [BATERIA])
    assert bateria(registro) is None


def test_usa_endereco_quando_nao_ha_nome():
    assert criar(Alias="").estado().dispositivos[0].nome == "AA"
