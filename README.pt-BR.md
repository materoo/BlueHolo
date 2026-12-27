# BlueHolo

[Read in English](README.md)

O BlueHolo mostra a bateria dos seus dispositivos Bluetooth no Linux Mint e gerencia as conexões, com cada aparelho desenhado como um holograma 3D.

![Janela principal com fones em 71% de bateria](docs/pt/main.png)

O app funciona em português e inglês. Na primeira abertura, ele segue o idioma do sistema, e você pode trocar quando quiser em **Configurações**.

## Recursos

- Bateria e status de todos os dispositivos pareados
- Conectar, desconectar ou trocar de um aparelho para outro em um clique
- Procurar aparelhos por perto e parear, incluindo códigos de confirmação
- Avisos de bateria fraca em 20% e 10%
- Sobreposição opcional com a bateria, sempre acima das outras janelas
- Modelo próprio em PNG ou GLB para cada dispositivo
- Ícone na bandeja e início opcional com o sistema

## Requisitos

- Linux Mint 22 com Cinnamon em X11. Foi desenvolvido e testado no Mint 22.3; outras distribuições não foram testadas.
- Python 3.12 ou mais novo em `/usr/bin/python3`
- BlueZ, que já vem no Mint
- [uv](https://docs.astral.sh/uv/getting-started/installation/), que prepara o ambiente Python
- Git e internet durante a instalação

## Instalar

1. Instale o uv, se ainda não tiver:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Baixe o BlueHolo e rode o instalador. Não use sudo:

   ```bash
   git clone https://github.com/materoo/BlueHolo.git
   cd BlueHolo
   ./install.sh
   ```

3. Abra o **BlueHolo** pelo menu de aplicativos ou pelo ícone na área de trabalho.

O app roda direto da pasta clonada, então não a apague. Se mudar a pasta de lugar, rode `./install.sh` de novo no novo local.

## Usar

### Gerenciar dispositivos

Clique em um dispositivo da lista para abrir os botões:

| Botão | O que faz |
|---|---|
| Conectar | Conecta o dispositivo |
| Desconectar | Desconecta o dispositivo |
| Trocar | Desconecta o dispositivo em destaque e conecta este |

Clicar em um dispositivo conectado também o mostra como holograma. O anel em volta da base é o nível da bateria. "Não disponível" significa que o aparelho não informa a bateria.

### Encontrar um aparelho novo

1. Coloque o aparelho em modo de pareamento.
2. Clique em **Procurar dispositivos**.
3. Escolha o aparelho e clique em **Parear e conectar**.
4. Se aparecer um código, siga as instruções na tela.

![Radar mostrando quatro aparelhos por perto](docs/pt/search.png)

Quanto mais perto do centro está o pino, mais forte é o sinal. A direção do pino não significa nada, porque o Bluetooth não a informa.

![Janela pedindo para comparar o código de pareamento](docs/pt/pairing.png)

### Mudar as configurações

Em **Configurações**, você escolhe o modelo de cada dispositivo, mostra a bateria sobre as outras janelas, define se o app inicia com o sistema e troca o idioma.

![Janela de configurações](docs/pt/settings.png)

Fechar a janela mantém o BlueHolo na bandeja. Para encerrar, use **Sair** no menu da bandeja.

### Experimentar sem aparelhos Bluetooth

Feche o BlueHolo antes, se estiver aberto, e inicie com aparelhos simulados:

```bash
./blueholo.sh --simular
```

## Desinstalar

```bash
./uninstall.sh
```

Isso remove os atalhos e o ambiente Python, e pergunta antes de apagar suas configurações. A pasta clonada continua no lugar; apague-a se não quiser mais o app.

## Rodar os testes

```bash
uv sync --python /usr/bin/python3
.venv/bin/python -m pytest
```

## Licença

O código usa a [licença MIT](LICENSE), em nome de materoo.

Os modelos 3D e a fonte Chakra Petch têm licenças próprias: CC BY 3.0, CC0 1.0 e SIL OFL 1.1. Veja autores e origens em [CREDITOS.md](CREDITOS.md).
