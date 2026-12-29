"""Ilha flutuante do assistente de voz, no topo da tela."""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import preferencias  # noqa: E402

preferencias.DADOS.mkdir(parents=True, exist_ok=True)
if sys.stdout is None or sys.stderr is None:  # aberto sem janela preta
    # Só avisos e erros; recomeça a cada abertura.
    sys.stdout = sys.stderr = open(preferencias.DADOS / "registro.txt", "w", encoding="utf-8", buffering=1)

from PySide6.QtCore import QEasingCurve, QLockFile, QObject, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal  # noqa: E402
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient  # noqa: E402
from PySide6.QtWidgets import QApplication, QLineEdit, QMenu, QMessageBox, QWidget  # noqa: E402

import desempenho  # noqa: E402
import desenhos  # noqa: E402
import efeitos  # noqa: E402
import tocando  # noqa: E402
import temas  # noqa: E402
from apresentacao import Apresentacao  # noqa: E402
from cerebro import JanelaCerebro  # noqa: E402
from ondas_visual import Ondas  # noqa: E402
from painel import Painel  # noqa: E402
from palco import ESTADOS as ABERTOS, Palco  # noqa: E402

LARGURA, ALTURA, TOPO = 900, 620, 10
PAINEL = (700, 530)
TEXTO_MAXIMO = 420  # largura das respostas
ETAPAS = {"ouvindo": 0, "pensando": 1, "tarefa": 2, "falando": 3, "feito": 3}
CARTAO_DA_MUSICA = 5000  # milissegundos com a capa à mostra
PARADOS = ("dormindo", "pausado")
VISUAL = {"ouvindo": "ouvindo", "pensando": "pensando", "tarefa": "pensando", "falando": "falando", "feito": "concluido",
          "erro": "erro", "pausado": "mudo"}  # estado do assistente -> estado das ondas; o resto é repouso


class Ponte(QObject):
    """Leva os avisos da thread do assistente para a interface."""

    estado = Signal(str, str, str)
    volume = Signal(float)
    cerebro = Signal()
    musica = Signal(object)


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
        self.campo: QLineEdit | None = None  # texto digitado
        self.dica = ""  # pergunta mostrada acima do campo
        self.sobre = False
        self.estado, self.texto, self.tarefa = "carregando", "Iniciando", "pensando"
        self.janela: JanelaCerebro | None = None
        self.ondas, self.palco = Ondas(), Palco()
        self.faixa: tocando.Faixa | None = None
        self.capa = QPixmap()
        self.cartao = QTimer(self, singleShot=True, interval=CARTAO_DA_MUSICA)
        self.cartao.timeout.connect(self._ajustar)
        self.ondas.ligar()
        self._ler_aparencia()
        self.nivel = self.alvo = self.tempo = self.desde = 0.0
        self.w, self.h = 60.0, 30.0
        self.anim = QVariantAnimation(self, duration=420 if self.p["animacoes"] else 1, startValue=0.0, endValue=1.0)
        self.anim.valueChanged.connect(self._crescer)
        self.anim.finished.connect(self._chegou)
        self.relogio = QTimer(self, interval=33 if self.p["animacoes"] else 120)
        self.relogio.timeout.connect(self._quadro)
        QGuiApplication.primaryScreen().geometryChanged.connect(self.posicionar)
        self.posicionar()
        self.relogio.start()
        self._ajustar()

    def _ler_aparencia(self) -> None:
        self.p = preferencias.ler()
        self.cor, self.tema = temas.cor(self.p), temas.tema(self.p)
        desenhos.BRANCO = QColor(self.tema[6])
        self.ondas.cores(temas.ondas(self.p))

    def posicionar(self, *_) -> None:
        tela = QGuiApplication.primaryScreen()
        g = tela.geometry() if self.p["borda"] == "topo" else tela.availableGeometry()  # embaixo, fica acima da barra
        x = {"esquerda": g.left() + TOPO, "direita": g.right() - LARGURA - TOPO}.get(self.p["lado"], g.center().x() - LARGURA // 2)
        self.move(x, g.top() + TOPO if self.p["borda"] == "topo" else g.bottom() - ALTURA - TOPO)

    @property
    def escala(self) -> float:
        return 1.0 if self.painel is not None else self.p["tamanho"] / 100

    def _area(self, w: float, h: float) -> QRectF:
        """Onde a ilha de tamanho w x h fica na janela, antes da escala."""
        e = self.escala
        x = {"esquerda": 1, "direita": LARGURA / e - w - 1}.get(self.p["lado"], (LARGURA / e - w) / 2)
        return QRectF(x, 1 if self.p["borda"] == "topo" else ALTURA / e - h - 1, w, h)

    # ---------- estados ----------
    def mudar(self, estado: str, texto: str, tarefa: str = "") -> None:
        if (estado, texto, tarefa) == (self.estado, self.texto, self.tarefa):
            return
        if self.campo is not None and estado not in PARADOS:  # começou outra coisa, como uma chamada por voz
            self.parar_de_digitar()
        if estado != self.estado or tarefa != self.tarefa:
            self.desde = self.tempo
        if estado != self.estado:
            self._mudar_ondas(estado)
        self.estado, self.texto, self.tarefa = estado, texto, tarefa
        self.palco.mudou(estado, texto)
        self._ajustar()
        if estado == "pergunta" and self.painel is None:
            self.digitar(texto)

    def _mudar_ondas(self, estado: str) -> None:
        if estado == "dormindo":
            self.ondas.desligar()
        elif estado == "pausado":
            self.ondas.fixar("mudo")
        else:
            if self.estado in PARADOS:
                self.ondas.ligar()
            self.ondas.estado(VISUAL.get(estado, "repouso"))

    def _aberta(self) -> bool:
        """Conversa na tela grande, com as ondas em destaque."""
        return self.p["tela_aberta"] and self.estado in ABERTOS and self.painel is None and self.campo is None

    def _recolhendo(self) -> bool:
        """As ondas ainda estão se fechando depois da conversa."""
        return self.estado == "dormindo" and self.ondas.trama > 0.001

    # ---------- música ----------
    def musica(self, faixa: tocando.Faixa | None) -> None:
        """Trocou a música: mostra a capa por alguns segundos e depois só o nome."""
        antes, self.faixa = self.faixa, faixa
        if faixa is None or not faixa.tocando:
            self.cartao.stop()
        elif antes is None or (antes.titulo, antes.artista, antes.tocando) != (faixa.titulo, faixa.artista, True):
            if not desempenho.tela_cheia():
                self.cartao.start()
        if faixa is not None and (antes is None or antes.capa != faixa.capa):
            self.capa = QPixmap()
            self.capa.loadFromData(faixa.capa)
            if not self.capa.isNull():  # já no tamanho do cartão: guardar a imagem inteira gastaria memória
                self.capa = self.capa.scaled(96, 96, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        if self.estado == "dormindo" and not self.sobre:
            self._ajustar()

    def _musica_a_mostra(self) -> str:
        """"cartao", "nome" ou vazio."""
        if (self.estado != "dormindo" or self.sobre or self.painel is not None or self.campo is not None
                or not self.p["musica_na_ilha"] or self.faixa is None or not self.faixa.tocando):
            return ""
        return "cartao" if self.cartao.isActive() else "" if self.p["ilha_minima"] else "nome"

    def _pintar_musica(self, p: QPainter, r: QRectF, modo: str) -> None:
        meio, grande = r.center().y(), modo == "cartao"
        lado = 48 if grande else 18
        caixa = QRectF(r.left() + (12 if grande else 8), meio - lado / 2, lado, lado)
        if self.capa.isNull():
            desenhos.desenhar(p, "musica", caixa.center(), 0, self.cor, 0, lado / 34)
        else:
            canto = QPainterPath()
            canto.addRoundedRect(caixa, lado / 5, lado / 5)
            p.save()
            p.setClipPath(canto, Qt.IntersectClip)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawPixmap(caixa, self.capa, QRectF(self.capa.rect()))
            p.restore()
        texto = QRectF(caixa.right() + 10, r.top(), r.right() - caixa.right() - (44 if grande else 40), r.height())
        cortado = lambda fonte, t: QFontMetrics(fonte).elidedText(t, Qt.ElideRight, int(texto.width()))  # noqa: E731
        fonte = self.fonte if grande else self.miuda
        p.setFont(fonte)
        p.setPen(QColor(self.tema[6]))
        com_artista = grande and self.faixa.artista
        p.drawText(texto.adjusted(0, 12, 0, -r.height() / 2) if com_artista else texto, Qt.AlignVCenter | Qt.AlignLeft, cortado(fonte, self.faixa.titulo))
        if com_artista:
            p.setFont(self.miuda)
            p.setPen(QColor(self.tema[7]))
            p.drawText(texto.adjusted(0, r.height() / 2, 0, -12), Qt.AlignVCenter | Qt.AlignLeft, cortado(self.miuda, self.faixa.artista))
        p.setPen(Qt.NoPen)  # barrinhas paradas: animá-las gastaria processador o tempo todo
        p.setBrush(QColor(self.cor))
        for i, alto in enumerate((6, 11, 8)):
            p.drawRoundedRect(QRectF(r.right() - 24 + i * 4.5, meio + 5.5 - alto, 2.6, alto), 1.3, 1.3)

    def _ajustar(self) -> None:
        self._de, self._para = (self.w, self.h), self._tamanho()
        # Só há balanço ao abrir; ao fechar, um movimento seco.
        abrindo = self._para[1] >= self.h and self.painel is None and self.campo is None
        self.anim.setEasingCurve(QEasingCurve.OutBack if abrindo else QEasingCurve.OutCubic)
        self.anim.stop()
        self.anim.start()
        if self.estado in PARADOS and not self.sobre:  # parada, não gasta processador
            self.nivel = self.alvo = 0.0
            if self._recolhendo():
                self.relogio.start()
            else:
                self.relogio.stop()
        else:
            self.relogio.start()
        self.update()

    def _tamanho(self) -> tuple[float, float]:
        if self.painel is not None:
            return PAINEL
        if self.campo is not None:
            return 460, 54 + self._altura_da_dica()
        if modo := self._musica_a_mostra():
            if modo == "cartao":
                return 300, 72
            return min(230, QFontMetrics(self.miuda).horizontalAdvance(self.faixa.titulo) + 80), 28
        if self.estado in PARADOS:
            return (336, 46) if self.sobre else (72, 12) if self.p["ilha_minima"] else (96, 28)
        if self.estado == "carregando":
            return 160, 36
        if self._aberta():
            return self.palco.tamanho(self.palco.frase(self.estado, self.texto), ALTURA / self.escala - 4)
        medida = QFontMetrics(self.fonte).boundingRect(0, 0, TEXTO_MAXIMO, 1000, Qt.TextWordWrap, self._frase())
        return max(300, medida.width() + 152), min(360, max(70, medida.height() + 48))

    def _frase(self) -> str:
        return self.texto or {"ouvindo": "Pode falar…", "pensando": "Entendendo…", "feito": "Feito"}.get(self.estado, "")

    def _crescer(self, v: float) -> None:
        self.w = self._de[0] + (self._para[0] - self._de[0]) * v
        self.h = self._de[1] + (self._para[1] - self._de[1]) * v
        self.update()

    def _chegou(self) -> None:
        if self.painel is not None and not self.painel.isVisible():
            self.painel.show()
        elif self.campo is not None and not self.campo.isVisible():
            self.campo.show()
            self.campo.setFocus()

    def som(self, nivel: float) -> None:
        self.alvo = nivel

    def _quadro(self) -> None:
        self.tempo += self.relogio.interval() / 1000
        self.nivel += (self.alvo - self.nivel) * 0.45
        self.ondas.nivel(self.alvo)
        self.ondas.passo(self.relogio.interval() / 1000)
        self.palco.passo(self.relogio.interval() / 1000, self.alvo, self.estado)
        if self.estado in PARADOS and not self.sobre and not self._recolhendo():
            self.relogio.stop()
        if self.painel is None:  # só a parte da ilha: redesenhar a janela toda pesava à toa
            e, r = self.escala, self._area(self.w, self.h)
            self.update(QRectF(r.x() * e, r.y() * e, r.width() * e, r.height() * e).toAlignedRect().adjusted(-3, -3, 3, 3))

    # ---------- desenho ----------
    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self._area(self.w, self.h)
        p.scale(self.escala, self.escala)
        if self.estado in PARADOS and not self.sobre and self.painel is None and self.campo is None:
            p.setOpacity(self.p["opacidade"] / 100)
        raio = min(self.h / 2, 32)
        forma = QPainterPath()
        forma.addRoundedRect(r, raio, raio)
        fundo = QLinearGradient(r.topLeft(), r.bottomLeft())
        fundo.setColorAt(0, QColor(self.tema[0]))
        fundo.setColorAt(1, QColor(self.tema[1]))
        p.fillPath(forma, fundo)
        ativa = self.estado not in PARADOS and self.estado != "carregando" and self.painel is None
        borda = QColor(self.cor if ativa else self.tema[6])
        borda.setAlphaF(0.35 + 0.45 * self.nivel if ativa else 0.15)
        p.setPen(QPen(borda, 1.4 if ativa else 1))
        p.drawPath(forma)
        if self.painel is not None:
            return
        p.setClipPath(forma)
        if self._aberta():
            self.palco.pintar(p, r, self, ALTURA / self.escala - 4)
            return
        meio = r.center().y()
        if self.campo is not None:
            if self.dica:
                self._escrever(p, QRectF(r.left() + 54, r.top() + 10, 380, self._altura_da_dica()), self.dica)
            desenhos.desenhar(p, "teclado", QPointF(r.left() + 30, r.bottom() - 27), 0, self.cor, 0, 0.9)
            return
        if ativa and self.estado != "erro":  # brilho que acompanha a voz
            brilho = QRadialGradient(QPointF(r.left() + 40, meio), 120 + 60 * self.nivel)
            luz = QColor(self.cor)
            luz.setAlphaF(0.16 + 0.22 * self.nivel)
            brilho.setColorAt(0, luz)
            brilho.setColorAt(1, QColor(0, 0, 0, 0))
            p.fillPath(forma, brilho)

        if (modo := self._musica_a_mostra()) and not self._recolhendo():
            self._pintar_musica(p, r, modo)
            return
        if self.estado in PARADOS:
            acordado = self.estado == "dormindo"
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#30D158" if acordado else "#8E8E93"))
            if self.h < 20:  # ilha mínima: um traço da cor do estado
                p.drawRoundedRect(QRectF(r.center().x() - 14, meio - 1.5, 28, 3), 1.5, 1.5)
                return
            if self.w < 200:
                if not acordado or self._recolhendo():
                    self._ondular(p, r.adjusted(10, 2, -10, -2))
                else:
                    p.drawEllipse(QRectF(r.right() - 20, meio - 3.5, 7, 7))
                return
            if acordado:
                p.drawEllipse(QRectF(r.left() + 20, meio - 4, 8, 8))
            else:
                self._ondular(p, QRectF(r.left() + 8, meio - 10, 28, 20))
            self._escrever(p, r.adjusted(40, 0, -88, 0), "Clique ou diga “Hey Jarvis”" if acordado else "Pausado. Clique para voltar")
            desenhos.desenhar(p, "engrenagem", QPointF(r.right() - 28, meio), self.tempo if self._alvo_mouse == "ajustes" else 0, self.tema[7])
            if acordado:
                desenhos.desenhar(p, "teclado", QPointF(r.right() - 64, meio), 0, self.tema[6] if self._alvo_mouse == "teclado" else self.tema[7], 0, 0.75)
            return
        if self.estado == "carregando":
            self._ondular(p, QRectF(r.left() + 8, meio - 14, 40, 28))
            self._escrever(p, r.adjusted(50, 0, -10, 0), self._frase())
            return

        com_tarefa = self.tarefa and self.estado not in ("pensando", "erro")
        self._ondular(p, QRectF(r.left() + 12, meio - 29, 60 if com_tarefa else 88, 52))
        if com_tarefa:  # o que está fazendo, ao lado das ondas
            centro = QPointF(r.left() + 88, meio - 3)
            desenhos.desenhar(p, self.tarefa, centro, self.tempo, self.cor, self.nivel, 0.75)
            if self.estado in ("feito", "falando"):
                desenhos.certo(p, (self.tempo - self.desde) / 0.35, centro.x() + 9, centro.y() + 12)
        self._escrever(p, r.adjusted(110, 4, -24, -12), self._frase())
        if self.estado in ETAPAS:
            self._etapas(p, r, ETAPAS[self.estado])

    def _ondular(self, p: QPainter, area: QRectF) -> None:
        self.ondas.pintar(p, area, fundo_claro=self.p["tema"] == "claro")

    def _etapas(self, p: QPainter, r: QRectF, atual: int) -> None:
        """Ouvir, entender, fazer e responder: quatro traços que se completam."""
        largo, vao = 26, 6
        x0 = r.center().x() - (4 * largo + 3 * vao) / 2
        p.setPen(Qt.NoPen)
        for i in range(4):
            traco = QRectF(x0 + i * (largo + vao), r.bottom() - 12, largo, 3)
            fraca = QColor(self.tema[6])
            fraca.setAlpha(45)
            p.setBrush(fraca)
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
        p.setPen(QColor(self.tema[6]))
        p.drawText(area, Qt.AlignVCenter | Qt.AlignLeft | Qt.TextWordWrap, texto)

    # ---------- mouse ----------
    _alvo_mouse = ""

    def _sobre_botao(self, pos) -> str:
        if self.estado not in PARADOS or self.w <= 200 or self.painel is not None or self.campo is not None:
            return ""
        distancia = self._area(self.w, self.h).right() - pos.x() / self.escala
        return "ajustes" if distancia < 46 else "teclado" if distancia < 84 and self.estado == "dormindo" else ""

    def enterEvent(self, _) -> None:
        self.sobre = True
        self.setCursor(Qt.PointingHandCursor)
        if self.estado in PARADOS and self.painel is None:
            self._ajustar()

    def leaveEvent(self, _) -> None:
        self.sobre, self._alvo_mouse = False, ""
        if self.estado in PARADOS and self.painel is None:
            self._ajustar()

    def mouseMoveEvent(self, e) -> None:
        self._alvo_mouse = self._sobre_botao(e.position())

    def mousePressEvent(self, e) -> None:
        a = self.assistente
        if e.button() != Qt.LeftButton or self.painel is not None or self.campo is not None:
            return
        botao = self._sobre_botao(e.position())
        if botao == "ajustes":
            self.abrir_painel()
        elif botao == "teclado":
            self.digitar()
        elif a is None:
            return
        elif self.estado == "pausado":
            a.pausado.clear()
        elif self.estado == "dormindo":
            a.chamar.set()
        elif self.estado != "erro":
            a.parar.set()

    def contextMenuEvent(self, e) -> None:
        if self.painel is not None or self.campo is not None:
            return
        menu = QMenu(self)
        if self.assistente is not None and self.estado == "dormindo":
            menu.addAction("Digitar", self.digitar)
        menu.addAction("Configurações", self.abrir_painel)
        menu.addAction("Cérebro", self.abrir_cerebro)
        if self.assistente is not None:
            pausado = self.assistente.pausado.is_set()
            menu.addAction("Voltar a ouvir" if pausado else "Pausar", self._pausar)
        menu.addAction("Fechar assistente", QApplication.quit)
        menu.exec(e.globalPos())

    # ---------- texto digitado ----------
    def digitar(self, dica: str = "") -> None:
        if self.painel is not None or self.campo is not None or self.assistente is None:
            return
        self.dica = dica or ""
        c = self.campo = QLineEdit(self)
        c.setStyleSheet(temas.estilo(self.p) + f"QLineEdit {{ border: none; background: transparent; font-size: {round(14 * self.escala)}px; }}")
        c.setPlaceholderText("Sua resposta" if dica else "Escreva para o Jarvis e aperte Enter")
        c.setAccessibleName("Escrever para o Jarvis")
        c.setMaxLength(500)
        e, r = self.escala, self._area(*self._tamanho())
        c.setGeometry(round((r.left() + 54) * e), round((r.bottom() - 47) * e), round(390 * e), round(40 * e))
        c.hide()
        c.returnPressed.connect(self._enviar, Qt.QueuedConnection)  # recria a janela: só depois da tecla
        self._aceitar_teclado(True)
        self._ajustar()

    def _altura_da_dica(self) -> int:
        if not self.dica:
            return 0
        return QFontMetrics(self.fonte).boundingRect(0, 0, 380, 1000, Qt.TextWordWrap, self.dica).height() + 8

    def _enviar(self) -> None:
        texto = self.campo.text().strip()
        self.parar_de_digitar()
        if texto:
            self.assistente.pedir("digitado", texto)

    def parar_de_digitar(self) -> None:
        if self.campo is None:
            return
        campo, self.campo = self.campo, None
        campo.hide()
        campo.deleteLater()
        self.sobre = False
        self._aceitar_teclado(False)
        self._ajustar()

    # ---------- configurações ----------
    def _aceitar_teclado(self, sim: bool) -> None:
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, not sim)  # recria a janela
        self.show()
        if sim:
            self.activateWindow()

    def _trocar_escala(self, vezes: float) -> None:
        """O painel não muda de tamanho; isto evita um salto na passagem da ilha para ele."""
        self.w, self.h = self.w * vezes, self.h * vezes

    def abrir_cerebro(self) -> None:
        if self.janela is None:
            self.janela = JanelaCerebro()
            self.janela.fechou.connect(self._cerebro_fechou)
            self.janela.cerebro.ligar_conversas.connect(self._ligar_conversas)
            self.janela.show()
        self.janela.raise_()
        self.janela.activateWindow()

    def _cerebro_fechou(self) -> None:
        self.janela = None

    def _ligar_conversas(self) -> None:
        preferencias.guardar(conversas=True)
        self._mudou("conversas")
        self.janela.cerebro._contar()

    def abrir_painel(self, pagina: int = 0) -> None:
        if self.painel is not None:
            return
        self.parar_de_digitar()
        self._trocar_escala(self.p["tamanho"] / 100)
        n = self.painel = Painel(self)
        n.ir(pagina)
        n.setGeometry(self._area(*PAINEL).toRect())
        n.hide()
        n.fechar.connect(self.fechar_painel, Qt.QueuedConnection)
        n.sair.connect(QApplication.quit)
        n.pausar.connect(lambda: (self.fechar_painel(), self._pausar()))
        n.mudou.connect(self._mudou)
        n.cerebro.connect(lambda: (self.fechar_painel(), self.abrir_cerebro()), Qt.QueuedConnection)
        n.provar_voz.connect(lambda: self.assistente and self.assistente.pedir("provar_voz"))
        n.apresentar.connect(lambda: (self.fechar_painel(), self.apresentar()))
        n.calibrar.connect(lambda: (self.fechar_painel(), self.assistente and self.assistente.pedir("calibrar_palmas")))
        self._aceitar_teclado(True)
        self._ajustar()

    def apresentar(self) -> None:
        self.parar_de_digitar()
        self._trocar_escala(self.p["tamanho"] / 100)
        n = self.painel = Apresentacao(self)
        n.setGeometry(self._area(*PAINEL).toRect())
        n.hide()
        n.fechar.connect(self.fechar_painel, Qt.QueuedConnection)
        self._aceitar_teclado(True)
        self._ajustar()

    def fechar_painel(self) -> None:
        if self.painel is None:
            return
        self.painel.setFocus()  # conclui o campo que estava sendo editado
        self.painel.hide()
        self.painel.deleteLater()
        self.painel = None
        self._trocar_escala(100 / self.p["tamanho"])
        self.sobre = False
        self._aceitar_teclado(False)
        self._ajustar()

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape:
            QTimer.singleShot(0, self.fechar_painel)
            QTimer.singleShot(0, self.parar_de_digitar)

    def _mudou(self, chave: str) -> None:
        self._ler_aparencia()
        if chave in ("lado", "borda") and self.painel is not None:
            self.painel.setGeometry(self._area(*PAINEL).toRect())
            self.posicionar()
        if chave == "animacoes":
            self.anim.setDuration(420 if self.p["animacoes"] else 1)
            self.relogio.setInterval(33 if self.p["animacoes"] else 120)
        self.update()
        if self.assistente is not None:
            self.assistente.recarregar(chave)

    def _pausar(self) -> None:
        a = self.assistente
        if a is not None:
            a.pausado.clear() if a.pausado.is_set() else a.pausado.set()


def trocar_versao(trava: QLockFile) -> bool:
    """Já há um Jarvis aberto: avisa e, se for outra versão, oferece a troca."""
    import psutil

    outra = None
    try:
        processo = psutil.Process(trava.getLockInfo()[0])
        ilhas = [Path(a) for a in processo.cmdline() if a.lower().endswith("ilha.pyw")]
        if ilhas and ilhas[0].resolve() != Path(__file__).resolve():
            outra = processo
    except (psutil.Error, OSError, IndexError, TypeError, ValueError):
        pass
    caixa = QMessageBox()
    caixa.setWindowTitle("Jarvis")
    caixa.setWindowFlag(Qt.WindowStaysOnTopHint)
    if outra is None:
        caixa.setText("O Jarvis já está aberto. Procure a ilha no topo da tela.")
        caixa.exec()
        return False
    caixa.setText("Outra versão do Jarvis está aberta, e só uma funciona por vez.")
    caixa.setInformativeText("Quer fechar a outra e abrir esta?")
    trocar = caixa.addButton("Trocar", QMessageBox.AcceptRole)
    caixa.addButton("Cancelar", QMessageBox.RejectRole)
    caixa.exec()
    if caixa.clickedButton() is not trocar:
        return False
    try:
        outra.terminate()
        outra.wait(5)
    except psutil.Error as erro:
        print("Outra versão não fechou:", type(erro).__name__)
    trava.removeStaleLockFile()
    return trava.tryLock(3000)


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(str(AQUI / "icone.ico")))
    desempenho.baixar_prioridade()
    trava = QLockFile(str(preferencias.DADOS / "aberto.lock"))
    if not trava.tryLock(100) and not trocar_versao(trava):
        return 0
    ilha = Ilha()
    ilha.show()
    threading.Thread(target=efeitos.tocar, args=("ligar",), daemon=True).start()
    if not preferencias.ler()["apresentado"]:
        ilha.apresentar()

    def iniciar() -> None:  # importa os modelos com a ilha já na tela
        try:
            import avisos_pc
            import ferramentas
            import lembretes
            import whatsapp
            from assistente import Assistente
        except Exception as erro:
            print("Falha ao iniciar:", repr(erro))
            ilha.mudar("erro", "Não consegui iniciar. Veja registro.txt")
            return
        ponte = ilha.ponte = Ponte()
        ponte.estado.connect(ilha.mudar)
        ponte.volume.connect(ilha.som)
        ponte.cerebro.connect(ilha.abrir_cerebro)
        ponte.musica.connect(ilha.musica)
        tocando.Vigia(ponte.musica.emit).start()
        ferramentas.ao_abrir_cerebro = ponte.cerebro.emit
        ilha.assistente = Assistente(ponte.estado.emit, ponte.volume.emit)
        ilha.assistente.start()
        whatsapp.Vigia(ilha.assistente.chegou_mensagem).start()
        lembretes.Vigia(ilha.assistente.chegou_lembrete).start()
        avisos_pc.Vigia(ilha.assistente.chegou_aviso_pc).start()

    QTimer.singleShot(50, iniciar)
    codigo = app.exec()
    a = ilha.assistente
    if a is not None:
        a.sair.set()
        a.join(3)
        import claude
        import motor

        claude.chat.fechar()
        if a.usou_local:
            motor.carregar(0)
    return codigo


if __name__ == "__main__":
    codigo = main()
    sys.stdout.flush()
    os._exit(codigo)  # encerra sem esperar threads de áudio
