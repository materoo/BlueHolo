from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt

PAPEL = Qt.ItemDataRole.UserRole + 1


class Lista(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._itens = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._itens)

    def data(self, indice, papel=PAPEL):
        return self._itens[indice.row()] if papel == PAPEL else None

    def roleNames(self):
        return {PAPEL: b"dados"}

    def sincronizar(self, itens):
        novos = {item["caminho"] for item in itens}
        for linha in reversed(range(len(self._itens))):
            if self._itens[linha]["caminho"] not in novos:
                self.beginRemoveRows(QModelIndex(), linha, linha)
                del self._itens[linha]
                self.endRemoveRows()
        for linha, item in enumerate(itens):
            atual = self._posicao(item["caminho"])
            if atual is None:
                self.beginInsertRows(QModelIndex(), linha, linha)
                self._itens.insert(linha, item)
                self.endInsertRows()
                continue
            if atual != linha:
                self.beginMoveRows(QModelIndex(), atual, atual, QModelIndex(), linha)
                self._itens.insert(linha, self._itens.pop(atual))
                self.endMoveRows()
            if self._itens[linha] != item:
                self._itens[linha] = item
                self.dataChanged.emit(self.index(linha), self.index(linha), [PAPEL])

    def _posicao(self, caminho):
        return next(
            (i for i, item in enumerate(self._itens) if item["caminho"] == caminho),
            None,
        )
