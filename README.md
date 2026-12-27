# BlueHolo

[Leia em português](README.pt-BR.md)

BlueHolo shows the battery level of your Bluetooth devices on Linux Mint and manages their connections, with each device drawn as a 3D hologram.

![Main window with earbuds at 71% battery](docs/main.png)

The app's interface is in Portuguese. This guide gives the button names as they appear on screen, with a translation.

## Features

- Battery level and status of every paired device
- Connect, disconnect, or switch from one device to another in one click
- Search for nearby devices and pair them, including confirmation codes
- Low battery notifications at 20% and 10%
- Optional small battery overlay that stays on top of other windows
- Your own PNG or GLB model for each device
- Tray icon and optional start at login

## Requirements

- Linux Mint 22 with Cinnamon on X11. It was developed and tested on Mint 22.3; other distributions are untested.
- Python 3.12 or newer at `/usr/bin/python3`
- BlueZ, which Mint already includes
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which sets up the Python environment
- Git and an internet connection for the installation

## Install

1. Install uv, if you don't have it:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Download BlueHolo and run the installer. Don't use sudo:

   ```bash
   git clone https://github.com/materoo/BlueHolo.git
   cd BlueHolo
   ./install.sh
   ```

3. Open **BlueHolo** from the applications menu or the desktop icon.

The app runs from the folder you cloned, so keep it. If you move the folder, run `./install.sh` again from the new location.

## Use

### Manage devices

Click a device in the list to open its buttons:

| Button | What it does |
|---|---|
| Conectar | Connects the device |
| Desconectar | Disconnects the device |
| Trocar | Disconnects the highlighted device and connects this one |

Clicking a connected device also shows it as the hologram. The ring around the base is its battery level. "Não disponível" means the device does not report its battery.

### Find a new device

1. Put the device in pairing mode.
2. Click **Procurar dispositivos** (Search for devices).
3. Select the device and click **Parear e conectar** (Pair and connect).
4. If a code appears, follow the instructions on screen.

![Radar showing four nearby devices](docs/search.png)

The closer a pin is to the center, the stronger the signal. The direction of a pin has no meaning, because Bluetooth does not report it.

![Dialog asking to compare a pairing code](docs/pairing.png)

### Change settings

**Configurações** (Settings) lets you choose the model of each device, show its battery over other windows (**Mostrar bateria sobre as janelas**) and start the app at login (**Iniciar com o sistema**).

![Settings window](docs/settings.png)

Closing the window keeps BlueHolo in the tray. To quit, choose **Sair** in the tray menu.

### Try it without Bluetooth devices

Quit BlueHolo first if it is running, then start it with simulated devices:

```bash
./blueholo.sh --simular
```

## Uninstall

```bash
./uninstall.sh
```

This removes the shortcuts and the Python environment, and asks before deleting your settings. The folder you cloned stays, so delete it yourself if you no longer want it.

## Run the tests

```bash
uv sync --python /usr/bin/python3
.venv/bin/python -m pytest
```

## License

The code is under the [MIT License](LICENSE), copyright materoo.

The 3D models and the Chakra Petch font have their own licenses: CC BY 3.0, CC0 1.0 and SIL OFL 1.1. See [CREDITOS.md](CREDITOS.md) for authors and sources.
