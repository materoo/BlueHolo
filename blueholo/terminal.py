from datetime import datetime


def texto_seguro(texto):
    return "".join(c if c.isprintable() else "?" for c in texto)


def situacao(estado):
    if not estado.servico_ativo:
        return "Serviço de Bluetooth parado"
    if not estado.adaptador_presente:
        return "Nenhum adaptador Bluetooth encontrado"
    return "Bluetooth ligado" if estado.ligado else "Bluetooth desligado"


def texto_da_bateria(dispositivo):
    if dispositivo.bateria is None:
        return "não disponível"
    return f"{dispositivo.bateria}%"


def texto_da_conexao(dispositivo):
    return "conectado" if dispositivo.conectado else "desconectado"


def tabela(estado):
    linhas = [situacao(estado)]
    if not estado.servico_ativo or not estado.adaptador_presente:
        return linhas
    if not estado.dispositivos:
        return [*linhas, "Nenhum dispositivo pareado"]
    celulas = [("NOME", "TIPO", "STATUS", "BATERIA")]
    celulas += [
        (
            texto_seguro(d.nome),
            d.tipo.value,
            texto_da_conexao(d),
            texto_da_bateria(d),
        )
        for d in estado.dispositivos
    ]
    larguras = [max(map(len, coluna)) for coluna in zip(*celulas)]
    linhas.append("")
    linhas += [
        "  ".join(c.ljust(n) for c, n in zip(linha, larguras)).rstrip()
        for linha in celulas
    ]
    return linhas


def diferencas(antes, depois):
    linhas = []
    if situacao(antes) != situacao(depois):
        linhas.append(situacao(depois))
    anteriores = {d.caminho: d for d in antes.dispositivos}
    atuais = {d.caminho: d for d in depois.dispositivos}
    for caminho, atual in atuais.items():
        anterior = anteriores.get(caminho)
        nome = texto_seguro(atual.nome)
        if anterior is None:
            linhas.append(
                f"{nome}: na lista, {texto_da_conexao(atual)}, "
                f"bateria {texto_da_bateria(atual)}"
            )
            continue
        if anterior.nome != atual.nome:
            linhas.append(f"{texto_seguro(anterior.nome)}: agora se chama {nome}")
        if anterior.conectado != atual.conectado:
            linhas.append(f"{nome}: {texto_da_conexao(atual)}")
        if anterior.bateria != atual.bateria:
            linhas.append(f"{nome}: bateria {texto_da_bateria(atual)}")
    linhas += [
        f"{texto_seguro(d.nome)}: saiu da lista"
        for caminho, d in anteriores.items()
        if caminho not in atuais
    ]
    return linhas


class Monitor:
    def __init__(self):
        self._anterior = None

    def mostrar(self, estado):
        if self._anterior is None:
            print("\n".join(tabela(estado)), flush=True)
            print("\nAguardando mudanças. Ctrl+C para sair.\n", flush=True)
        else:
            hora = datetime.now().strftime("%H:%M:%S")
            for linha in diferencas(self._anterior, estado):
                print(f"[{hora}] {linha}", flush=True)
        self._anterior = estado
