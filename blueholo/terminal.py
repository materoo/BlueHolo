from datetime import datetime

from blueholo.idioma import t


def texto_seguro(texto):
    return "".join(c if c.isprintable() else "?" for c in texto)


def situacao(estado):
    if not estado.servico_ativo:
        return t("Serviço de Bluetooth parado")
    if not estado.adaptador_presente:
        return t("Nenhum adaptador Bluetooth encontrado")
    return t("Bluetooth ligado") if estado.ligado else t("Bluetooth desligado")


def texto_da_bateria(dispositivo):
    if dispositivo.bateria is None:
        return t("não disponível")
    return f"{dispositivo.bateria}%"


def texto_da_conexao(dispositivo):
    return t("conectado") if dispositivo.conectado else t("desconectado")


def tabela(estado):
    linhas = [situacao(estado)]
    if not estado.servico_ativo or not estado.adaptador_presente:
        return linhas
    if not estado.dispositivos:
        return [*linhas, t("Nenhum dispositivo pareado")]
    celulas = [(t("NOME"), t("TIPO"), t("STATUS"), t("BATERIA"))]
    celulas += [
        (
            texto_seguro(d.nome),
            t(d.tipo.value),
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
                t(
                    "{nome}: na lista, {conexao}, bateria {bateria}",
                    nome=nome,
                    conexao=texto_da_conexao(atual),
                    bateria=texto_da_bateria(atual),
                )
            )
            continue
        if anterior.nome != atual.nome:
            linhas.append(
                t(
                    "{antigo}: agora se chama {nome}",
                    antigo=texto_seguro(anterior.nome),
                    nome=nome,
                )
            )
        if anterior.conectado != atual.conectado:
            linhas.append(f"{nome}: {texto_da_conexao(atual)}")
        if anterior.bateria != atual.bateria:
            linhas.append(
                t(
                    "{nome}: bateria {bateria}",
                    nome=nome,
                    bateria=texto_da_bateria(atual),
                )
            )
    linhas += [
        t("{nome}: saiu da lista", nome=texto_seguro(d.nome))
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
            print(f"\n{t('Aguardando mudanças. Ctrl+C para sair.')}\n", flush=True)
        else:
            hora = datetime.now().strftime("%H:%M:%S")
            for linha in diferencas(self._anterior, estado):
                print(f"[{hora}] {linha}", flush=True)
        self._anterior = estado
