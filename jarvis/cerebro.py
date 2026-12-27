"""O cérebro: um mapa navegável do que o Jarvis guardou e de como tudo se liga."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

import conversas
import grafo
import memoria
import preferencias
import temas
from textos import simples

# Três cores que se distinguem também com daltonismo; a forma repete a informação.
ESCURO = {"lembranca": "#338CED", "conversa": "#E76624", "assunto": "#00A888"}
CLARO = {"lembranca": "#257DE0", "conversa": "#F47230", "assunto": "#00B894"}
LEGENDA = (("lembranca", "Lembranças"), ("conversa", "Conversas"), ("assunto", "Assuntos"))
RAIO = {"centro": 15, "nota": 11, "lembranca": 5.5, "conversa": 6, "assunto": 7}


def _familia(tipo: str) -> str:
    return "lembranca" if tipo in ("nota", "centro") else tipo


def _curto(texto: str, tamanho: int) -> str:
    return texto if len(texto) <= tamanho else texto[:tamanho - 1].rstrip() + "…"


class Mapa(QWidget):
    escolhido = Signal(int)  # -1 quando nada está escolhido

    def __init__(self) -> None:
        super().__init__()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(260, 220)
        self.setAccessibleName("Mapa do cérebro")
        self.relogio = QTimer(self, interval=33)
        self.relogio.timeout.connect(self._quadro)
        self.escondidos: set[str] = set()
        self.busca = ""
        self.recarregar()

    def recarregar(self) -> None:
        self.p = preferencias.ler()
        self.cores = CLARO if self.p["tema"] == "claro" else ESCURO
        self.g = grafo.montar()
        self.disposicao = grafo.Disposicao(self.g)
        self.zoom, self.desvio = 1.0, QPointF(0, 0)
        self.sobre = self.escolha = -1
        self._arrasto: QPointF | None = None
        self._andou = self.mexeu = False  # mexeu: a pessoa já ajustou a vista
        for _ in range(60 if self.p["animacoes"] else 400):  # não começa do zero na tela
            if not self.disposicao.passo():
                break
        self._enquadrar()
        self.relogio.start()
        self.update()

    def showEvent(self, _) -> None:
        self.relogio.start()

    def hideEvent(self, _) -> None:
        self.relogio.stop()

    def resizeEvent(self, _) -> None:
        if not self.mexeu:
            self._enquadrar()

    def _quadro(self) -> None:
        if not self.disposicao.passo():
            self.relogio.stop()
        if not self.mexeu:
            self._enquadrar()
        self.update()

    def _enquadrar(self) -> None:
        pos = self.disposicao.pos
        margem = 46
        largo, alto = (float(v) for v in abs(pos).max(0) * 2 + 1)
        self.zoom = min(1.6, max(0.15, min((self.width() - 2 * margem) / largo, (self.height() - 2 * margem) / alto)))
        self.desvio = QPointF(0, 0)

    # ---------- desenho ----------
    def _tela(self, i: int) -> QPointF:
        x, y = self.disposicao.pos[i]
        return QPointF(self.width() / 2 + self.desvio.x() + x * self.zoom, self.height() / 2 + self.desvio.y() + y * self.zoom)

    def _raio(self, i: int) -> float:
        n = self.g.nos[i]
        cresce = min(5.0, math.sqrt(len(n.vizinhos))) if n.tipo in ("nota", "assunto") else 0
        return (RAIO[n.tipo] + cresce) * min(1.25, max(0.62, self.zoom))

    def visivel(self, i: int) -> bool:
        n = self.g.nos[i]
        return n.tipo == "centro" or _familia(n.tipo) not in self.escondidos

    def _combina(self, i: int) -> bool:
        n = self.g.nos[i]
        return self.busca in simples(f"{n.nome} {n.texto}")

    def _acesos(self) -> set[int] | None:
        """Nós em destaque; None = todos."""
        foco = self.escolha if self.escolha >= 0 else self.sobre
        if foco >= 0:
            return {foco} | self.g.nos[foco].vizinhos
        if self.busca:
            return {i for i in range(len(self.g.nos)) if self._combina(i)}
        return None

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        _, fundo, _, _, _, borda, texto, fraco = temas.tema(self.p)
        acesos = self._acesos()
        nos = self.g.nos
        pontos = [self._tela(i) for i in range(len(nos))]
        for a, b in self.g.arestas:
            if self.visivel(a) and self.visivel(b):
                forte = acesos is not None and a in acesos and b in acesos
                cor = QColor(texto if forte else borda)
                cor.setAlphaF(0.8 if forte else 0.9 if acesos is None else 0.16)
                p.setPen(QPen(cor, 1.5 if forte else 1.0))
                p.drawLine(pontos[a], pontos[b])
        ordem = sorted((i for i in range(len(nos)) if self.visivel(i)), key=lambda i: acesos is not None and i in acesos)
        for i in ordem:
            p.setOpacity(1.0 if acesos is None or i in acesos else 0.18)
            cor = QColor(temas.cor(self.p) if nos[i].tipo == "centro" else self.cores[_familia(nos[i].tipo)])
            p.setPen(QPen(QColor(texto if i == self.escolha else fundo), 2))  # anel do fundo separa nós encostados
            p.setBrush(cor)
            self._forma(p, nos[i].tipo, pontos[i], self._raio(i))
        p.setOpacity(1.0)
        self._nomes(p, pontos, acesos, texto, fraco)

    @staticmethod
    def _forma(p: QPainter, tipo: str, c: QPointF, r: float) -> None:
        if tipo == "conversa":  # losango
            r *= 1.25
            p.drawPolygon(QPolygonF([c + QPointF(0, -r), c + QPointF(r, 0), c + QPointF(0, r), c + QPointF(-r, 0)]))
        elif tipo == "assunto":  # quadrado
            p.drawRoundedRect(QRectF(c.x() - r * 0.88, c.y() - r * 0.88, r * 1.76, r * 1.76), 3, 3)
        else:
            p.drawEllipse(c, r, r)

    def _nomes(self, p: QPainter, pontos, acesos, texto: str, fraco: str) -> None:
        fonte = QFont("Segoe UI Variable Text")
        fonte.setPixelSize(12)
        medida, ocupado = QFontMetrics(fonte), []
        p.setFont(fonte)
        peso = {"centro": 1000, "nota": 100, "assunto": 40, "conversa": 0, "lembranca": 0}
        foco = self.escolha if self.escolha >= 0 else self.sobre

        def ordem(i: int) -> float:
            return (5000 if i == foco else 0) + (500 if acesos is not None and i in acesos else 0) + peso[self.g.nos[i].tipo] + len(self.g.nos[i].vizinhos)

        for i in sorted(range(len(self.g.nos)), key=ordem, reverse=True):
            n = self.g.nos[i]
            if not self.visivel(i) or (acesos is not None and i not in acesos):
                continue
            if n.tipo in ("conversa", "lembranca") and acesos is None and self.zoom < 1.5:
                continue
            nome = _curto(n.nome, 44 if i == foco else 24)
            largo = medida.horizontalAdvance(nome) + 4
            q = QRectF(pontos[i].x() - largo / 2, pontos[i].y() + self._raio(i) + 3, largo, 16)
            q.moveLeft(min(max(q.left(), 4), max(4, self.width() - largo - 4)))
            if any(q.intersects(o) for o in ocupado):  # nome que cobriria outro não aparece
                continue
            ocupado.append(q)
            p.setPen(QColor(texto if n.tipo in ("centro", "nota") or i == foco else fraco))
            p.drawText(q, Qt.AlignCenter, nome)

    # ---------- mouse ----------
    def _no_em(self, pos: QPointF) -> int:
        perto, menor = -1, 1e9
        for i in range(len(self.g.nos)):
            if self.visivel(i):
                d = pos - self._tela(i)
                distancia = math.hypot(d.x(), d.y()) - self._raio(i)
                if distancia < 7 and distancia < menor:
                    perto, menor = i, distancia
        return perto

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._arrasto, self._andou = e.position(), False
            i = self._no_em(e.position())
            self.disposicao.preso = i if i > 0 else None

    def mouseMoveEvent(self, e) -> None:
        if self._arrasto is None:
            antes, self.sobre = self.sobre, self._no_em(e.position())
            self.setCursor(Qt.PointingHandCursor if self.sobre >= 0 else Qt.OpenHandCursor)
            if antes != self.sobre:
                self.setToolTip(_curto(self.g.nos[self.sobre].nome, 120) if self.sobre >= 0 else "")
                self.update()
            return
        d = e.position() - self._arrasto
        if not self._andou and abs(d.x()) + abs(d.y()) < 5:
            return
        self._andou = self.mexeu = True
        self._arrasto = e.position()
        if self.disposicao.preso is None:
            self.desvio += d
        else:
            self.disposicao.pos[self.disposicao.preso] += (d.x() / self.zoom, d.y() / self.zoom)
            self.disposicao.esquentar()
            self.relogio.start()
        self.update()

    def mouseReleaseEvent(self, e) -> None:
        if self._arrasto is not None and not self._andou:
            self.escolher(self._no_em(e.position()))
        self._arrasto = self.disposicao.preso = None

    def leaveEvent(self, _) -> None:
        self.sobre = -1
        self.update()

    def wheelEvent(self, e) -> None:
        self.mexeu = True
        novo = min(4.0, max(0.15, self.zoom * 1.0015 ** e.angleDelta().y()))
        c = e.position() - QPointF(self.width() / 2, self.height() / 2) - self.desvio
        self.desvio += c * (1 - novo / self.zoom)  # o ponto sob o mouse fica parado
        self.zoom = novo
        self.update()

    def mouseDoubleClickEvent(self, _) -> None:
        self.mexeu = False
        self._enquadrar()
        self.update()

    def escolher(self, i: int) -> None:
        self.escolha = i
        self.escolhido.emit(i)
        self.update()

    def procurar(self, texto: str) -> int:
        self.busca = simples(texto)
        self.escolher(-1)
        return sum(self._combina(i) for i in range(1, len(self.g.nos))) if self.busca else 0

    def proximo_achado(self) -> None:
        achados = [i for i in range(1, len(self.g.nos)) if self.busca and self._combina(i) and self.visivel(i)]
        if achados:
            depois = [i for i in achados if i > self.escolha]
            self.escolher((depois or achados)[0])


class Marca(QPushButton):
    """Item da legenda: mostra a forma e a cor, e liga ou desliga o tipo."""

    def __init__(self, tipo: str, nome: str, mapa: Mapa) -> None:
        super().__init__(nome)
        self.tipo, self.mapa = tipo, mapa
        self.setObjectName("miudo")
        self.setCheckable(True)
        self.setChecked(True)
        self.setStyleSheet("padding-left: 24px")
        self.setToolTip(f"Mostrar ou esconder {nome.lower()}")
        self.toggled.connect(self._trocar)

    def _trocar(self, ligado: bool) -> None:
        (self.mapa.escondidos.discard if ligado else self.mapa.escondidos.add)(self.tipo)
        self.mapa.update()

    def paintEvent(self, e) -> None:
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1 if self.isChecked() else 0.35)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.mapa.cores[self.tipo]))
        Mapa._forma(p, self.tipo, QPointF(13, self.height() / 2), 4.5)


class Cerebro(QWidget):
    """Mapa, busca, legenda e o cartão do que foi escolhido."""

    abrir_janela = Signal()
    ligar_conversas = Signal()

    def __init__(self, em_janela: bool = False) -> None:
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.mapa = Mapa()
        topo = QHBoxLayout()
        self.campo = QLineEdit()
        self.campo.setPlaceholderText("Buscar no cérebro")
        self.campo.setAccessibleName("Buscar no cérebro")
        self.campo.textChanged.connect(self._buscar)
        self.campo.returnPressed.connect(self.mapa.proximo_achado)
        topo.addWidget(self.campo, 1)
        atualizar = QPushButton("Atualizar")
        atualizar.clicked.connect(self.recarregar)
        topo.addWidget(atualizar)
        if not em_janela:
            janela = QPushButton("Abrir em janela")
            janela.clicked.connect(self.abrir_janela)
            topo.addWidget(janela)
        v.addLayout(topo)
        v.addWidget(self.mapa, 1)

        self.cartao = QFrame(self.mapa)
        self.cartao.setObjectName("cartao")
        c = QVBoxLayout(self.cartao)
        c.setContentsMargins(12, 10, 12, 10)
        c.setSpacing(4)
        cabeca = QHBoxLayout()
        self.tipo = QLabel()
        self.tipo.setObjectName("fraco")
        fechar = QPushButton("✕")
        fechar.setObjectName("miudo")
        fechar.setAccessibleName("Fechar detalhes")
        fechar.clicked.connect(lambda: self.mapa.escolher(-1))
        cabeca.addWidget(self.tipo, 1)
        cabeca.addWidget(fechar)
        c.addLayout(cabeca)
        self.nome, self.texto = QLabel(), QLabel()
        for r in (self.nome, self.texto):
            r.setWordWrap(True)
            r.setTextFormat(Qt.PlainText)
            r.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.nome.setStyleSheet("font-weight: 600")
        dentro = QWidget()
        self._dentro = QVBoxLayout(dentro)
        self._dentro.setContentsMargins(0, 0, 6, 0)
        self._dentro.addWidget(self.nome)
        self._dentro.addWidget(self.texto)
        self.ligados = QVBoxLayout()
        self.ligados.setSpacing(2)
        self._dentro.addLayout(self.ligados)
        self._dentro.addStretch()
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rolagem.setWidget(dentro)
        c.addWidget(rolagem, 1)
        self.tirar = QPushButton()
        self.tirar.setObjectName("miudo")
        self.tirar.clicked.connect(self._tirar)
        c.addWidget(self.tirar)
        self.cartao.hide()
        self.mapa.escolhido.connect(self._mostrar)

        self.vazio = QLabel("Ainda não há nada para ligar.\nDiga “lembra que…” ou guarde as conversas para o cérebro crescer.", self.mapa)
        self.vazio.setObjectName("fraco")
        self.vazio.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.vazio.setAttribute(Qt.WA_TransparentForMouseEvents)

        base = QHBoxLayout()
        base.setSpacing(6)
        for tipo, nome in LEGENDA:
            base.addWidget(Marca(tipo, nome, self.mapa))
        base.addStretch()
        self.conta = QLabel()
        self.conta.setObjectName("fraco")
        base.addWidget(self.conta)
        self.ligar = QPushButton("Guardar conversas")
        self.ligar.setObjectName("miudo")
        self.ligar.setToolTip("Guarda no seu computador o texto do que vocês conversarem a partir de agora")
        self.ligar.clicked.connect(self.ligar_conversas)
        base.addWidget(self.ligar)
        v.addLayout(base)
        self._contar()

    def resizeEvent(self, _) -> None:
        self._acomodar()

    def showEvent(self, _) -> None:
        QTimer.singleShot(0, self._acomodar)
        self._contar()

    def _acomodar(self) -> None:
        largo = min(270, max(200, self.mapa.width() // 2 - 8))
        self.cartao.setGeometry(self.mapa.width() - largo, 0, largo, min(self.mapa.height(), 340))
        self.vazio.setGeometry(0, self.mapa.height() // 2 + 60, self.mapa.width(), 50)

    def _contar(self) -> None:
        n, fora = len(self.mapa.g.nos) - 1, self.mapa.g.fora
        self.conta.setText(f"{n} {'ponto' if n == 1 else 'pontos'}" + (f", {fora} antigos fora do mapa" if fora else ""))
        self.vazio.setVisible(n == 0)
        self.ligar.setVisible(not preferencias.ler()["conversas"])

    def recarregar(self) -> None:
        self.mapa.recarregar()
        self.cartao.hide()
        self.mapa.procurar(self.campo.text())
        self._contar()

    def _buscar(self, texto: str) -> None:
        n = self.mapa.procurar(texto)
        if texto.strip():
            self.conta.setText(f"{n} {'encontrado' if n == 1 else 'encontrados'}")
        else:
            self._contar()

    def _mostrar(self, i: int) -> None:
        self.cartao.setVisible(i >= 0)
        if i < 0:
            return
        # O cartão cobre a direita: traz o ponto e os vizinhos para a parte livre.
        meio = QPointF((self.mapa.width() - self.cartao.width()) / 2, self.mapa.height() / 2)
        if any(self.mapa._tela(j).x() > self.cartao.x() - 60 for j in {i} | self.mapa.g.nos[i].vizinhos):
            self.mapa.desvio += meio - self.mapa._tela(i)
            self.mapa.mexeu = True
        n = self.mapa.g.nos[i]
        rotulo = {"centro": "Perfil", "nota": "Nota", "lembranca": "Lembrança", "conversa": "Conversa", "assunto": "Assunto"}[n.tipo]
        if n.tipo == "conversa":
            dia, _, hora = n.origem.quando.partition(" ")
            rotulo += " de " + "/".join(reversed(dia.split("-"))) + (f" às {hora}" if hora else "")
        self.tipo.setText(rotulo)
        self.nome.setText(n.nome)
        self.texto.setText(n.texto if n.tipo == "conversa" else "")
        self.texto.setVisible(n.tipo == "conversa")
        while (item := self.ligados.takeAt(0)) is not None:
            item.widget().hide()
            item.widget().deleteLater()
        for v in sorted(n.vizinhos, key=lambda j: -len(self.mapa.g.nos[j].vizinhos))[:12]:
            b = QPushButton(_curto(self.mapa.g.nos[v].nome, 28))
            b.setObjectName("discreto")
            b.setToolTip(self.mapa.g.nos[v].nome)
            b.clicked.connect(lambda _, j=v: self.mapa.escolher(j))
            self.ligados.addWidget(b)
        self.tirar.setText("Apagar conversa" if n.tipo == "conversa" else "Esquecer")
        self.tirar.setVisible(n.origem is not None)

    def _tirar(self) -> None:
        if not self.tirar.text().startswith("Confirmar"):  # o segundo clique confirma
            self.tirar.setText("Confirmar: apagar de vez" if self.tirar.text().startswith("Apagar") else "Confirmar")
            return
        origem = self.mapa.g.nos[self.mapa.escolha].origem
        try:
            (conversas.apagar if isinstance(origem, conversas.Conversa) else memoria.esquecer)(origem)
        except OSError as erro:
            print("Cérebro:", type(erro).__name__)
        self.recarregar()


class JanelaCerebro(QWidget):
    fechou = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("janela")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle("Cérebro do Jarvis")
        self.setStyleSheet(temas.estilo(preferencias.ler()))
        self.resize(1080, 720)
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 16, 16, 14)
        self.cerebro = Cerebro(em_janela=True)
        v.addWidget(self.cerebro)

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape:
            self.close()

    def closeEvent(self, e) -> None:
        self.fechou.emit()
        super().closeEvent(e)
