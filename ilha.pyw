"""Ilha flutuante do assistente de voz, no topo da tela."""

from __future__ import annotations

import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.append(str(AQUI / "libs"))

import preferencias  # noqa: E402

preferencias.DADOS.mkdir(exist_ok=True)
if sys.stdout is None or sys.stderr is None:  # aberto sem janela preta
    # Só avisos e erros; recomeça a cada abertura.
    sys.stdout = sys.stderr = open(preferencias.DADOS / "registro.txt", "w", encoding="utf-8", buffering=1)

import torch  # noqa: F401,E402  (precisa vir antes do Qt no Windows)
from PySide6.QtCore import QEasingCurve, QLockFile, QObject, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal  # noqa: E402
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QWidget  # noqa: E402

import desenhos  # noqa: E402
from painel import CORES, Painel  # noqa: E402

LARGURA, ALTURA, TOPO = 560, 420, 10
PAINEL = (500, 390)
ETAPAS = {"ouvindo": 0, "pensando": 1, "tarefa": 2, "falando": 3, "feito": 3}
PARADOS = ("dormindo", "pausado")


class Ponte(QObject):
    """Leva os avisos da thread do assistente para a interface."""

    estado = Signal(str, str, str)
    volume = Signal(float)


class Ilha(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(LARGURA, ALTURA)
        self.setMouseTracking(True)
        self.fonte = QFont("Segoe UI Variable Text", 10)
        self.fonte.setWeight(QFont.DemiBold)
        self.miuda = QFont("Segoe UI Variable Text", 8)
        self.assistente = self.painel = None
        self.sobre = False
        self.estado, self.texto, self.tarefa = "carregando", "Iniciando", "pensando"
        self.cor = CORES.get(preferencias.ler()["cor"], CORES["azul"])
        self.nivel = self.alvo = self.tempo = self.desde = 0.0
        self.w, self.h = 60.0, 30.0
        self.anim = QVariantAnimation(self, duration=420, startValue=0.0, endValue=1.0)
        self.anim.valueChanged.connect(self._crescer)
        self.anim.finished.connect(self._chegou)
        self.relogio = QTimer(self, interval=16)
        self.relogio.timeout.connect(self._quadro)
        QGuiApplication.primaryScreen().geometryChanged.connect(self.posicionar)
        self.posicionar()
        self.relogio.start()
        self._ajustar()

    def posicionar(self, *_) -> None:
        tela = QGuiApplication.primaryScreen().geometry()
        self.move(tela.center().x() - LARGURA // 2, tela.top() + TOPO)

    # ---------- estados ----------
    def mudar(self, estado: str, texto: str, tarefa: str = "") -> None:
        if (estado, texto, tarefa) == (self.estado, self.texto, self.tarefa):
            return
        if estado != self.estado or tarefa != self.tarefa:
            self.desde = self.tempo
        self.estado, self.texto, self.tarefa = estado, texto, tarefa
        self._ajustar()

    def _ajustar(self) -> None:
        self._de, self._para = (self.w, self.h), self._tamanho()
        # Só há balanço ao abrir; ao fechar, um movimento seco.
        abrindo = self._para[1] >= self.h and self.painel is None
        self.anim.setEasingCurve(QEasingCurve.OutBack if abrindo else QEasingCurve.OutCubic)
        self.anim.stop()
        self.anim.start()
        if self.estado in PARADOS and not self.sobre:  # parada, não gasta processador
            self.relogio.stop()
            self.nivel = self.alvo = 0.0
        else:
            self.relogio.start()
        self.update()

    def _tamanho(self) -> tuple[float, float]:
        if self.painel is not None:
            return PAINEL
        if self.estado in PARADOS:
            return (300, 46) if self.sobre else (96, 28)
        if self.estado == "carregando":
            return 160, 36
        medida = QFontMetrics(self.fonte).boundingRect(0, 0, 380, 1000, Qt.TextWordWrap, self._frase())
        return min(LARGURA - 20, max(280, medida.width() + 120)), min(300, max(70, medida.height() + 48))

    def _frase(self) -> str:
        return self.texto or {"ouvindo": "Pode falar…", "pensando": "Entendendo…", "feito": "Feito"}.get(self.estado, "")

    def _crescer(self, v: float) -> None:
        self.w = self._de[0] + (self._para[0] - self._de[0]) * v
        self.h = self._de[1] + (self._para[1] - self._de[1]) * v
        self.update()

    def _chegou(self) -> None:
        if self.painel is not None and not self.painel.isVisible():
            self.painel.show()

    def som(self, nivel: float) -> None:
        self.alvo = nivel

    def _quadro(self) -> None:
        self.tempo += 0.016
        self.nivel += (self.alvo - self.nivel) * 0.25
        self.update()

    # ---------- desenho ----------
    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF((LARGURA - self.w) / 2, 1, self.w, self.h)
        raio = min(self.h / 2, 32)
        forma = QPainterPath()
        forma.addRoundedRect(r, raio, raio)
        p.fillPath(forma, QColor("black"))
        ativa = self.estado not in PARADOS and self.estado != "carregando" and self.painel is None
        borda = QColor(self.cor if ativa else "white")
        borda.setAlphaF(0.35 + 0.45 * self.nivel if ativa else 0.15)
        p.setPen(QPen(borda, 1.4 if ativa else 1))
        p.drawPath(forma)
        if self.painel is not None:
            return
        p.setClipPath(forma)
        meio = r.center().y()

        if self.estado in PARADOS:
            acordado = self.estado == "dormindo"
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#30D158" if acordado else "#8E8E93"))
            if self.w < 200:
                p.drawEllipse(QRectF(r.right() - 20, meio - 3.5, 7, 7))
                return
            p.drawEllipse(QRectF(r.left() + 20, meio - 4, 8, 8))
            self._escrever(p, r.adjusted(40, 0, -52, 0), "Clique ou diga “Hey Jarvis”" if acordado else "Pausado. Clique para voltar")
            desenhos.desenhar(p, "engrenagem", QPointF(r.right() - 28, meio), self.tempo if self._na_engrenagem else 0, "#D1D1D6")
            return
        if self.estado == "carregando":
            desenhos.desenhar(p, "pensando", QPointF(r.left() + 26, meio), self.tempo, self.cor, 0, 0.7)
            self._escrever(p, r.adjusted(50, 0, -10, 0), self._frase())
            return

        centro = QPointF(r.left() + 40, meio - 3)
        falando = self.estado == "falando"
        nome = {"ouvindo": "ondas", "pensando": "pensando", "erro": "erro"}.get(self.estado) or self.tarefa or "ondas"
        if self.estado == "ouvindo" and self.tarefa:
            nome = self.tarefa
        desenhos.desenhar(p, nome, centro, self.tempo, self.cor, self.nivel)
        if self.estado == "feito" or (falando and self.tarefa):
            desenhos.certo(p, (self.tempo - self.desde) / 0.35, centro.x() + 13, centro.y() + 12)
        self._escrever(p, r.adjusted(78, 4, -24, -12), self._frase())
        if self.estado in ETAPAS:
            self._etapas(p, r, ETAPAS[self.estado])

    def _etapas(self, p: QPainter, r: QRectF, atual: int) -> None:
        """Ouvir, entender, fazer e responder: quatro traços que se completam."""
        largo, vao = 26, 6
        x0 = r.center().x() - (4 * largo + 3 * vao) / 2
        p.setPen(Qt.NoPen)
        for i in range(4):
            traco = QRectF(x0 + i * (largo + vao), r.bottom() - 12, largo, 3)
            p.setBrush(QColor(255, 255, 255, 45))
            p.drawRoundedRect(traco, 1.5, 1.5)
            if i < atual or self.estado == "feito":
                p.setBrush(QColor(self.cor))
                p.drawRoundedRect(traco, 1.5, 1.5)
            elif i == atual:  # a etapa atual corre de um lado ao outro
                p.setBrush(QColor(self.cor))
                ida = (self.tempo * 1.1) % 1.0
                p.save()
                p.setClipRect(traco, Qt.IntersectClip)
                p.drawRoundedRect(traco.translated((ida * 2 - 1) * largo, 0), 1.5, 1.5)
                p.restore()

    def _escrever(self, p: QPainter, area: QRectF, texto: str) -> None:
        p.setFont(self.fonte)
        p.setPen(QColor("#F2F2F7"))
        p.drawText(area, Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap, texto)

    # ---------- mouse ----------
    _na_engrenagem = False

    def _sobre_engrenagem(self, pos) -> bool:
        return self.estado in PARADOS and self.w > 200 and pos.x() > (LARGURA + self.w) / 2 - 50

    def enterEvent(self, _) -> None:
        self.sobre = True
        self.setCursor(Qt.PointingHandCursor)
        if self.estado in PARADOS and self.painel is None:
            self._ajustar()

    def leaveEvent(self, _) -> None:
        self.sobre = self._na_engrenagem = False
        if self.estado in PARADOS and self.painel is None:
            self._ajustar()

    def mouseMoveEvent(self, e) -> None:
        self._na_engrenagem = self._sobre_engrenagem(e.position())

    def mousePressEvent(self, e) -> None:
        a = self.assistente
        if e.button() != Qt.LeftButton or self.painel is not None:
            return
        if self._sobre_engrenagem(e.position()):
            self.abrir_painel()
        elif a is None:
            return
        elif self.estado == "pausado":
            a.pausado.clear()
        elif self.estado == "dormindo":
            a.chamar.set()
        elif self.estado != "erro":
            a.parar.set()

    def contextMenuEvent(self, e) -> None:
        if self.painel is not None:
            return
        menu = QMenu(self)
        menu.addAction("Configurações", self.abrir_painel)
        if self.assistente is not None:
            pausado = self.assistente.pausado.is_set()
            menu.addAction("Voltar a ouvir" if pausado else "Pausar", self._pausar)
        menu.addAction("Fechar assistente", QApplication.quit)
        menu.exec(e.globalPos())

    # ---------- configurações ----------
    def _aceitar_teclado(self, sim: bool) -> None:
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, not sim)  # recria a janela
        self.show()
        if sim:
            self.activateWindow()

    def abrir_painel(self, pagina: int = 0) -> None:
        if self.painel is not None:
            return
        n = self.painel = Painel(self)
        n.setGeometry((LARGURA - PAINEL[0]) // 2, 1, *PAINEL)
        n.hide()
        n.fechar.connect(self.fechar_painel)
        n.sair.connect(QApplication.quit)
        n.pausar.connect(lambda: (self.fechar_painel(), self._pausar()))
        n.mudou.connect(self._mudou)
        n.provar_voz.connect(lambda: self.assistente and self.assistente.pedir("provar_voz"))
        n.calibrar.connect(lambda: (self.fechar_painel(), self.assistente and self.assistente.pedir("calibrar_palmas")))
        self._aceitar_teclado(True)
        self._ajustar()

    def fechar_painel(self) -> None:
        if self.painel is None:
            return
        self.painel.setFocus()  # conclui o campo que estava sendo editado
        self.painel.hide()
        self.painel.deleteLater()
        self.painel = None
        self.sobre = False
        self._aceitar_teclado(False)
        self._ajustar()

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape:
            self.fechar_painel()

    def _mudou(self, chave: str) -> None:
        if chave == "cor":
            self.cor = CORES[preferencias.ler()["cor"]]
        if self.assistente is not None:
            self.assistente.recarregar(chave)

    def _pausar(self) -> None:
        a = self.assistente
        if a is not None:
            a.pausado.clear() if a.pausado.is_set() else a.pausado.set()


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    trava = QLockFile(str(preferencias.DADOS / "aberto.lock"))
    if not trava.tryLock(100):
        return 0  # já está aberto
    ilha = Ilha()
    ilha.show()

    def iniciar() -> None:  # importa os modelos com a ilha já na tela
        try:
            from assistente import Assistente
        except Exception as erro:
            print("Falha ao iniciar:", repr(erro))
            ilha.mudar("erro", "Não consegui iniciar. Veja registro.txt")
            return
        ponte = ilha.ponte = Ponte()
        ponte.estado.connect(ilha.mudar)
        ponte.volume.connect(ilha.som)
        ilha.assistente = Assistente(ponte.estado.emit, ponte.volume.emit)
        ilha.assistente.start()

    QTimer.singleShot(50, iniciar)
    codigo = app.exec()
    a = ilha.assistente
    if a is not None:
        a.sair.set()
        a.join(3)
        if hasattr(a, "modelo"):
            a.modelo_na_memoria(0)
    return codigo


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)  # encerra sem esperar threads de áudio
