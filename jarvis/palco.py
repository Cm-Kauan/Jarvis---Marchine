"""A ilha aberta durante a conversa: ondas grandes sobre uma esfera de pontos, a pergunta,
a resposta, o valor principal num cartão e a trilha das quatro etapas.
"""

from __future__ import annotations

import math
import re
import time

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF

import desenhos

LARGURA, TOPO, RODAPE, TEXTO = 640, 46, 58, 560
VISUAL, VISUAL_MINIMO = 172, 124
LINHA = 22  # altura da pergunta e do tempo de resposta
ESTADOS = {"ouvindo": "Ouvindo", "pensando": "Entendendo", "tarefa": "Trabalhando", "falando": "Respondendo", "feito": "Pronto"}
ETAPAS = (("Ouvir", "ondas"), ("Entender", "pensando"), ("Fazer", "abrir"), ("Responder", "volume"))
ATUAL = {"ouvindo": 0, "pensando": 1, "tarefa": 2, "falando": 3, "feito": 4}
_DINHEIRO = r"(?:R\$|US\$|€)\s?\d[\d.]*(?:,\d+)?|\d[\d.]*(?:,\d+)?\s?reais"
VALORES = {"clima": ("Clima", re.compile(r"-?\d+(?:,\d+)?\s?graus")), "hora": ("Hora", re.compile(r"\b\d{1,2}:\d{2}\b")),
           "internet": ("Valor", re.compile(_DINHEIRO))}


def destaque(tarefa: str, texto: str) -> tuple[str, str] | None:
    """Primeiro valor dito na própria resposta. Nada é calculado nem buscado aqui."""
    rotulo, regra = VALORES.get(tarefa, ("", None))
    achado = regra.search(texto) if regra else None
    return (rotulo, re.sub(r"\s?graus", "°", achado.group())) if achado else None


class Palco:
    def __init__(self) -> None:
        self.titulo = QFont("Segoe UI Variable Text", 8, QFont.Bold)
        self.titulo.setLetterSpacing(QFont.AbsoluteSpacing, 2)
        self.miuda = QFont("Segoe UI Variable Text", 8)
        self.media = QFont("Segoe UI Variable Text", 10)
        self.grande = QFont("Segoe UI Variable Text", 13, QFont.DemiBold)
        self.compacta = QFont("Segoe UI Variable Text", 10, QFont.DemiBold)
        self.valor = QFont("Segoe UI Variable Display", 18, QFont.Bold)
        n = np.arange(560)
        y = 1 - (n + .5) / len(n) * 2
        raio, volta = np.sqrt(1 - y * y), n * 2.399963  # ângulo áureo: pontos bem espalhados
        self.pontos = np.cos(volta) * raio, y, np.sin(volta) * raio
        self.fase = np.random.default_rng(7).random(len(n)) * math.tau
        self.giro, self.veloz, self.tempo, self.nivel = 0.0, .1, 0.0, 0.0
        self.pergunta, self.demorou, self._inicio = "", 0.0, 0.0

    # ---------- dados ----------
    def mudou(self, estado: str, texto: str) -> None:
        if estado in ("ouvindo", "dormindo"):
            self.pergunta, self.demorou, self._inicio = "", 0.0, 0.0
        elif estado == "pensando" and texto and not texto.endswith("…"):  # com reticências é aviso, não pergunta
            self.pergunta, self.demorou, self._inicio = texto, 0.0, time.monotonic()
        elif estado in ("falando", "feito") and self._inicio and not self.demorou:
            self.demorou = time.monotonic() - self._inicio

    @staticmethod
    def frase(estado: str, texto: str) -> str:
        if estado == "pensando":
            return texto if texto.endswith("…") else "Entendendo…"
        return texto or {"ouvindo": "Pode falar…", "feito": "Feito"}.get(estado, "")

    def _medir(self, frase: str, maximo: float) -> tuple[QFont, float, float]:
        """Fonte, altura do texto e altura das ondas, que cedem espaço a respostas longas."""
        fixo = TOPO + 2 * LINHA + RODAPE + 8
        for fonte in (self.grande, self.compacta):
            alto = QFontMetrics(fonte).boundingRect(0, 0, TEXTO, 4000, Qt.TextWordWrap | Qt.AlignHCenter, frase).height()
            if fixo + VISUAL_MINIMO + alto <= maximo:
                break
        alto = min(alto, maximo - fixo - VISUAL_MINIMO)
        return fonte, alto, min(VISUAL, maximo - fixo - alto)

    def tamanho(self, frase: str, maximo: float) -> tuple[float, float]:
        _, alto, visual = self._medir(frase, maximo)
        return LARGURA, TOPO + visual + 2 * LINHA + alto + 8 + RODAPE

    def passo(self, dt: float, nivel: float, estado: str) -> None:
        self.tempo += dt
        trabalhando = estado in ("pensando", "tarefa")
        alvo = .18 + .1 * math.sin(self.tempo * 3.4) if trabalhando else max(nivel, .05)
        self.nivel += (alvo - self.nivel) * min(1.0, dt * 7)
        self.veloz += ((1.1 if trabalhando else .45 if estado == "falando" else .16) - self.veloz) * min(1.0, dt * 2)
        self.giro += self.veloz * dt

    # ---------- desenho ----------
    def pintar(self, p: QPainter, r: QRectF, ilha, maximo: float) -> None:
        texto, fraco = QColor(ilha.tema[6]), QColor(ilha.tema[7])
        frase = self.frase(ilha.estado, ilha.texto)
        fonte, alto, visual = self._medir(frase, maximo)
        area = QRectF(r.center().x() - LARGURA / 2 + 20, r.top() + TOPO, LARGURA - 40, visual)
        self._esfera(p, area, ilha)
        ilha._ondular(p, area)
        self._etiqueta(p, r, ilha, texto, fraco)

        y = area.bottom() + 2
        linha = lambda topo, altura: QRectF(r.center().x() - TEXTO / 2, topo, TEXTO, altura)  # noqa: E731
        p.setFont(self.media)
        p.setPen(fraco)
        if self.pergunta:
            p.drawText(linha(y, LINHA), Qt.AlignCenter, QFontMetrics(self.media).elidedText(f"“{self.pergunta}”", Qt.ElideRight, TEXTO))
        p.setFont(fonte)
        p.setPen(texto)
        p.drawText(linha(y + LINHA + 2, alto + 2), Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, frase)
        if self.demorou and ilha.estado in ("falando", "feito"):
            p.setFont(self.miuda)
            p.setPen(fraco)
            p.drawText(linha(y + LINHA + alto + 4, LINHA), Qt.AlignCenter, f"respondeu em {self.demorou:.1f} s".replace(".", ","))
        if ilha.estado in ("falando", "feito") and (achado := destaque(ilha.tarefa, frase)):
            self._cartao(p, QRectF(area.right() - 142, area.bottom() - 62, 142, 58), achado, ilha, texto, fraco)
        self._trilha(p, r, ilha, fraco)

    def _esfera(self, p: QPainter, area: QRectF, ilha) -> None:
        x, y, z = self.pontos
        onda = 1 + self.nivel * .55 * np.sin(self.fase + self.tempo * 6 + y * 5)
        x, y, z = x * onda, y * onda, z * onda
        c, s = math.cos(self.giro), math.sin(self.giro)
        x, z = x * c + z * s, z * c - x * s
        y, z = y * .913 - z * .407, y * .407 + z * .913  # inclinada para a frente
        raio = area.height() * .36 * (1 + self.nivel * .3)
        escala = 1.4 / (1.9 - z * .5) * raio
        px, py = area.center().x() + x * escala, area.center().y() + y * escala
        perto = np.clip((z + 1.3) / 2.6, 0, 1)
        cor = QColor("#FF4A3D" if ilha.estado == "erro" else ilha.cor)
        if ilha.p["tema"] != "claro":
            cor = cor.lighter(150)
        faixa = np.minimum((perto * 5).astype(int), 4)
        for i in range(5):  # do fundo para a frente: maiores e mais fortes
            quais = np.nonzero(faixa == i)[0]
            fundo = (i + .5) / 5
            cor.setAlphaF(.08 + .72 * fundo * fundo)
            p.setPen(QPen(cor, .8 + 1.5 * fundo, Qt.SolidLine, Qt.RoundCap))
            p.drawPoints(QPolygonF(list(map(QPointF, px[quais].tolist(), py[quais].tolist()))))

    def _etiqueta(self, p: QPainter, r: QRectF, ilha, texto: QColor, fraco: QColor) -> None:
        nome = ESTADOS.get(ilha.estado, "")
        largo = 128 + QFontMetrics(self.miuda).horizontalAdvance(nome)
        caixa = QRectF(r.center().x() - largo / 2, r.top() + 12, largo, 28)
        fundo = QColor(ilha.tema[2])
        fundo.setAlpha(200)
        p.setPen(Qt.NoPen)
        p.setBrush(fundo)
        p.drawRoundedRect(caixa, 14, 14)
        cor = QColor(ilha.cor)
        cor.setAlphaF(1 if ilha.estado in ("ouvindo", "falando", "feito") else .6 + .4 * math.sin(self.tempo * 6))
        p.setBrush(cor)
        p.drawEllipse(QPointF(caixa.left() + 15, caixa.center().y()), 3.5, 3.5)
        p.setFont(self.titulo)
        p.setPen(texto)
        p.drawText(caixa.adjusted(26, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, "JARVIS")
        p.setFont(self.miuda)
        p.setPen(fraco)
        p.drawText(caixa.adjusted(0, 0, -38, 0), Qt.AlignVCenter | Qt.AlignRight, nome)
        desenhos.desenhar(p, "ondas", QPointF(caixa.right() - 20, caixa.center().y()), self.tempo, ilha.cor, ilha.nivel, .5)

    def _cartao(self, p: QPainter, caixa: QRectF, achado: tuple[str, str], ilha, texto: QColor, fraco: QColor) -> None:
        surge = min(1.0, max(0.0, (ilha.tempo - ilha.desde) / .3))
        p.save()
        p.setOpacity(p.opacity() * surge)
        p.translate(0, 8 * (1 - surge))
        borda = QColor(ilha.tema[5])
        borda.setAlpha(150)
        p.setPen(QPen(borda, 1))
        p.setBrush(QColor(ilha.tema[2]))
        p.drawRoundedRect(caixa, 14, 14)
        desenhos.desenhar(p, ilha.tarefa, QPointF(caixa.left() + 24, caixa.center().y()), self.tempo, ilha.cor, 0, .8)
        p.setFont(self.miuda)
        p.setPen(fraco)
        p.drawText(caixa.adjusted(48, 8, -6, 0), Qt.AlignTop | Qt.AlignLeft, achado[0])
        fonte = QFont(self.valor)
        while QFontMetrics(fonte).horizontalAdvance(achado[1]) > caixa.width() - 56 and fonte.pointSize() > 9:
            fonte.setPointSize(fonte.pointSize() - 1)
        p.setFont(fonte)
        p.setPen(texto)
        p.drawText(caixa.adjusted(48, 18, -6, -4), Qt.AlignVCenter | Qt.AlignLeft, achado[1])
        p.restore()

    def _trilha(self, p: QPainter, r: QRectF, ilha, fraco: QColor) -> None:
        """Ouvir, entender, fazer e responder: o que já passou ganha o selo verde."""
        atual, vao, y = ATUAL.get(ilha.estado, 0), 92, r.bottom() - 38
        x0 = r.center().x() - 1.5 * vao
        apagada = QColor(fraco)
        apagada.setAlpha(70)
        for i in range(3):
            p.setPen(QPen(QColor(ilha.cor) if i < atual else apagada, 1.5))
            p.drawLine(QPointF(x0 + i * vao + 17, y), QPointF(x0 + (i + 1) * vao - 17, y))
        for i, (nome, desenho) in enumerate(ETAPAS):
            centro, agora = QPointF(x0 + i * vao, y), i == atual
            if agora:  # anel que pulsa na etapa atual
                halo = QColor(ilha.cor)
                halo.setAlphaF(.18 + .14 * math.sin(self.tempo * 5))
                p.setPen(Qt.NoPen)
                p.setBrush(halo)
                p.drawEllipse(centro, 18, 18)
            p.setPen(QPen(QColor(ilha.cor) if i <= atual else apagada, 1.5))
            p.setBrush(QColor(ilha.tema[2]))
            p.drawEllipse(centro, 13, 13)
            if i == 2 and ilha.tarefa:
                desenho = ilha.tarefa
            p.save()
            p.setOpacity(p.opacity() * (1 if i <= atual else .45))
            desenhos.desenhar(p, desenho, centro, self.tempo if agora else 0, ilha.cor if i <= atual else fraco, ilha.nivel if agora else .2, .48)
            p.restore()
            if i < atual and not (i == 2 and not ilha.tarefa):  # sem ferramenta, não houve o que fazer
                p.save()
                p.translate(centro.x() + 10, centro.y() - 9)
                p.scale(.72, .72)
                desenhos.certo(p, 1, 0, 0)
                p.restore()
            p.setFont(self.miuda)
            p.setPen(QColor(ilha.tema[6]) if agora else fraco)
            p.drawText(QRectF(centro.x() - vao / 2, y + 15, vao, 16), Qt.AlignCenter, nome)
