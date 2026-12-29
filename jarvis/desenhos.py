"""Desenhos animados que mostram o que o assistente está fazendo.

Cada desenho cabe em 30x30 em volta da origem; `t` é o tempo em segundos e
`n` o volume do som, de 0 a 1.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen

BRANCO = QColor("#F2F2F7")  # traço principal; em tema claro fica escuro


def _caneta(p: QPainter, cor, grossura: float = 2.0) -> None:
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(cor), grossura, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))


def _cheio(p: QPainter, cor) -> None:
    p.setPen(Qt.NoPen)
    p.setBrush(cor if isinstance(cor, QLinearGradient) else QColor(cor))


def _clara(cor, alfa: float) -> QColor:
    c = QColor(cor)
    c.setAlphaF(max(0.0, min(1.0, alfa)))
    return c


def ondas(p, t, n, cor):
    g = QLinearGradient(0, -16, 0, 16)
    g.setColorAt(0, QColor(cor).lighter(125))
    g.setColorAt(1, QColor(cor).darker(125))
    _cheio(p, g)
    for i, peso in enumerate((0.55, 0.85, 1.0, 0.8, 0.5)):
        pulso = 0.6 + 0.4 * math.sin(t * 9 + i * 1.3)
        alto = 5 + 4 * pulso * peso + 22 * n * peso * pulso
        p.drawRoundedRect(QRectF(-15 + i * 6.4, -alto / 2, 4, alto), 2, 2)


def pensando(p, t, n, cor):
    for i in range(3):
        a = t * 3.2 + i * 2.094
        _cheio(p, _clara(cor, 0.55 + 0.45 * math.sin(a)))
        r = 3.2 + 1.2 * math.sin(a)
        p.drawEllipse(QPointF(9 * math.cos(a), 9 * math.sin(a)), r, r)
    _cheio(p, BRANCO)
    r = 3 + 0.8 * math.sin(t * 5)
    p.drawEllipse(QPointF(0, 0), r, r)


def internet(p, t, n, cor):
    _caneta(p, cor, 1.8)
    p.drawEllipse(QPointF(0, 0), 13, 13)
    p.drawLine(QPointF(-13, 0), QPointF(13, 0))
    for i in range(3):  # meridianos girando
        x = math.cos(t * 1.6 + i * math.pi / 3) * 13
        p.drawEllipse(QPointF(0, 0), abs(x), 13)


def clima(p, t, n, cor):
    p.save()
    p.translate(5, -4)
    p.rotate(t * 30)
    _caneta(p, "#FFD60A", 2)
    for _ in range(8):
        p.drawLine(QPointF(0, 8), QPointF(0, 10.5))
        p.rotate(45)
    _cheio(p, "#FFD60A")
    p.drawEllipse(QPointF(0, 0), 5.5, 5.5)
    p.restore()
    x = 1.2 * math.sin(t * 2)
    nuvem = QPainterPath()
    nuvem.setFillRule(Qt.WindingFill)
    nuvem.addEllipse(QPointF(-7 + x, 6), 5.5, 5.5)
    nuvem.addEllipse(QPointF(0 + x, 3), 7, 7)
    nuvem.addRoundedRect(QRectF(-12.5 + x, 5, 22, 6.5), 3.2, 3.2)
    _cheio(p, BRANCO)
    p.drawPath(nuvem)


def arquivos(p, t, n, cor):
    folha = QPainterPath()
    folha.moveTo(-9, -13)
    folha.lineTo(3, -13)
    folha.lineTo(9, -7)
    folha.lineTo(9, 13)
    folha.lineTo(-9, 13)
    folha.closeSubpath()
    _caneta(p, BRANCO, 1.6)
    p.drawPath(folha)
    _caneta(p, _clara(BRANCO, 0.45), 1.6)
    for y in (-4, 1, 6):
        p.drawLine(QPointF(-5, y), QPointF(5, y))
    _caneta(p, cor, 2.4)  # leitura descendo e subindo
    y = 10 * math.sin(t * 3)
    p.drawLine(QPointF(-12, y), QPointF(12, y))


def abrir(p, t, n, cor):
    for i in range(4):  # grade de aplicativos, um acende por vez
        aceso = int(t * 5) % 4 == (0, 1, 3, 2)[i]
        _cheio(p, cor if aceso else _clara(BRANCO, 0.35))
        lado = 11 + (1.5 if aceso else 0)
        x, y = (-6.5 if i % 2 == 0 else 6.5), (-6.5 if i < 2 else 6.5)
        p.drawRoundedRect(QRectF(x - lado / 2, y - lado / 2, lado, lado), 3.4, 3.4)


def musica(p, t, n, cor):
    p.rotate(9 * math.sin(t * 5))
    _cheio(p, cor)
    p.drawEllipse(QPointF(-6, 9), 4.2, 3.4)
    p.drawEllipse(QPointF(7, 6), 4.2, 3.4)
    _caneta(p, cor, 2.4)
    p.drawPolyline([QPointF(-2.4, 9), QPointF(-2.4, -9), QPointF(10.6, -12), QPointF(10.6, 6)])


def volume(p, t, n, cor):
    _cheio(p, BRANCO)
    p.drawPolygon([QPointF(-13, -4), QPointF(-8, -4), QPointF(-1, -10), QPointF(-1, 10), QPointF(-8, 4), QPointF(-13, 4)])
    for i in range(3):
        _caneta(p, _clara(cor, 0.35 + 0.65 * (math.sin(t * 6 - i) + 1) / 2), 2.2)
        r = 5 + i * 4.2
        p.drawArc(QRectF(-r + 1, -r, 2 * r, 2 * r), -45 * 16, 90 * 16)


def computador(p, t, n, cor):
    _caneta(p, BRANCO, 1.8)
    p.drawRoundedRect(QRectF(-14, -12, 28, 19), 3, 3)
    p.drawLine(QPointF(0, 7), QPointF(0, 12))
    p.drawLine(QPointF(-6, 12), QPointF(6, 12))
    _cheio(p, cor)
    p.drawRoundedRect(QRectF(-10, -4.5, 20 * ((t * 0.9) % 1), 4), 2, 2)


def hora(p, t, n, cor):
    _caneta(p, BRANCO, 1.8)
    p.drawEllipse(QPointF(0, 0), 13, 13)
    _caneta(p, cor, 2.4)
    for giro, tam in ((t * 2.5, 9), (t * 0.4, 6)):
        p.drawLine(QPointF(0, 0), QPointF(tam * math.sin(giro), -tam * math.cos(giro)))


def palmas(p, t, n, cor):
    bate = abs(math.sin(t * 5))
    for lado in (-1, 1):
        _cheio(p, BRANCO if lado < 0 else cor)
        p.save()
        p.translate(lado * (3 + 5 * bate), 2)
        p.rotate(lado * 14)
        p.drawRoundedRect(QRectF(-3.5, -11, 7, 20), 3.5, 3.5)
        p.restore()
    if bate < 0.25:
        _caneta(p, cor, 2)
        for x in (-7, 0, 7):
            p.drawLine(QPointF(x * 0.7, -11), QPointF(x, -15))


def erro(p, t, n, cor):
    p.translate(1.5 * math.sin(t * 8) * math.exp(-t % 3), 0)
    _caneta(p, "#FF9F0A", 2.2)
    p.drawPolygon([QPointF(0, -12), QPointF(13, 10), QPointF(-13, 10)])
    p.drawLine(QPointF(0, -4), QPointF(0, 3))
    p.drawPoint(QPointF(0, 6.5))


def engrenagem(p, t, n, cor):
    p.rotate(t * 40)
    _caneta(p, cor, 2.6)
    for _ in range(8):
        p.drawLine(QPointF(0, 5.6), QPointF(0, 7.6))
        p.rotate(45)
    _caneta(p, cor, 2)
    p.drawEllipse(QPointF(0, 0), 5, 5)


def memoria(p, t, n, cor):
    """Notas ligadas, como o grafo do Obsidian."""
    pontos = [QPointF(r * math.cos(a + t * 0.5), r * math.sin(a + t * 0.5)) for r, a in
              ((0, 0), (12, 0.3), (10, 1.7), (12.5, 2.9), (10.5, 4.1), (12, 5.3))]
    _caneta(p, _clara(BRANCO, 0.4), 1.4)
    for a, b in ((0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 2), (3, 4)):
        p.drawLine(pontos[a], pontos[b])
    for i, ponto in enumerate(pontos):
        _cheio(p, cor if i == 0 or int(t * 4) % 5 == i - 1 else BRANCO)
        r = 4.4 if i == 0 else 2.6
        p.drawEllipse(ponto, r, r)


def teclado(p, t, n, cor):
    _caneta(p, cor, 1.8)
    p.drawRoundedRect(QRectF(-13, -8, 26, 16), 3.5, 3.5)
    _cheio(p, cor)
    for y in (-3.4, 0.4):
        for i in range(4):
            p.drawEllipse(QPointF(-7.5 + i * 5, y), 1.2, 1.2)
    p.drawRoundedRect(QRectF(-5, 3.4, 10, 1.9), 0.9, 0.9)


def cadeado(p, t, n, cor):
    _caneta(p, cor, 2)
    p.drawArc(QRectF(-6, -13, 12, 14), 0, 180 * 16)
    p.drawRoundedRect(QRectF(-9, -5, 18, 15), 3.5, 3.5)
    p.drawLine(QPointF(0, 1), QPointF(0, 4))


def mensagem(p, t, n, cor):
    """Balão de conversa com três pontos que respiram."""
    balao = QPainterPath()
    balao.addRoundedRect(QRectF(-13, -11, 26, 19), 7, 7)
    ponta = QPainterPath(QPointF(-7, 5))
    ponta.lineTo(-9, 13)
    ponta.lineTo(0, 7)
    ponta.closeSubpath()
    _cheio(p, cor)
    p.drawPath(balao.united(ponta))
    for i in range(3):
        _cheio(p, _clara("#FFFFFF", 0.65 + 0.35 * math.sin(t * 5 - i * 0.9)))
        p.drawEllipse(QPointF(-6 + i * 6, -1.5), 1.8, 1.8)


def certo(p, progresso: float, x: float, y: float) -> None:
    """Selo verde de tarefa concluída, com o risco sendo desenhado."""
    f = max(0.0, min(1.0, progresso))
    _cheio(p, "#000000")
    p.drawEllipse(QPointF(x, y), 8.5 * f, 8.5 * f)
    _cheio(p, "#30D158")
    p.drawEllipse(QPointF(x, y), 6.8 * f, 6.8 * f)
    _caneta(p, "#FFFFFF", 1.8)
    a, b, c = QPointF(x - 3, y), QPointF(x - 0.8, y + 2.4), QPointF(x + 3.2, y - 2.4)
    if f > 0.4:
        p.drawPolyline([a, b, b + (c - b) * min(1.0, (f - 0.4) / 0.6)])


DESENHOS = {f.__name__: f for f in (ondas, pensando, internet, clima, arquivos, abrir, musica, volume, computador, hora, palmas, erro, engrenagem, memoria, teclado, cadeado, mensagem)}


def desenhar(p: QPainter, nome: str, centro: QPointF, t: float, cor, n: float = 0.0, escala: float = 1.0) -> None:
    p.save()
    p.translate(centro)
    p.scale(escala, escala)
    DESENHOS.get(nome, pensando)(p, t, n, cor)
    p.restore()
