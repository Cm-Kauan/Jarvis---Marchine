"""Ícone anterior, com as ondas dentro de um anel. Rodar isto substitui o ícone atual, que veio do pacote da marca."""
import struct
import sys

from apoio import RAIZ
from PySide6.QtCore import QBuffer, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPen, QRadialGradient

app = QGuiApplication(sys.argv)


def desenhar(lado: int) -> bytes:
    img = QImage(lado, lado, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(lado / 256, lado / 256)
    pequeno = lado < 40  # sem anel: em 16 e 32 pixels ele viraria um borrão
    fundo = QLinearGradient(0, 0, 0, 256)
    fundo.setColorAt(0, QColor("#1B2333"))
    fundo.setColorAt(1, QColor("#05070B"))
    p.setPen(Qt.NoPen)
    p.setBrush(fundo)
    p.drawRoundedRect(QRectF(4, 4, 248, 248), 60, 60)
    brilho = QRadialGradient(QPointF(128, 128), 125)
    brilho.setColorAt(0, QColor(10, 132, 255, 120))
    brilho.setColorAt(1, QColor(10, 132, 255, 0))
    p.setBrush(brilho)
    p.drawRoundedRect(QRectF(4, 4, 248, 248), 60, 60)
    if not pequeno:
        anel = QLinearGradient(40, 40, 216, 216)
        anel.setColorAt(0, QColor("#7CC4FF"))
        anel.setColorAt(1, QColor("#0A5BD6"))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(anel, 9))
        p.drawEllipse(QPointF(128, 128), 90, 90)
        p.setPen(Qt.NoPen)
    barra = QLinearGradient(0, 60, 0, 196)
    barra.setColorAt(0, QColor("#FFFFFF"))
    barra.setColorAt(1, QColor("#5FB4FF"))
    p.setBrush(barra)
    alturas = (80, 170, 110) if lado < 20 else (60, 120, 180, 130, 70) if pequeno else (36, 74, 108, 78, 42)
    largura, passo = (44, 66) if lado < 20 else (26, 42) if pequeno else (14, 25)
    for i, alto in enumerate(alturas):
        x = 128 + (i - len(alturas) // 2) * passo
        p.drawRoundedRect(QRectF(x - largura / 2, 128 - alto / 2, largura, alto), largura / 2, largura / 2)
    p.end()
    memoria = QBuffer()
    memoria.open(QBuffer.WriteOnly)
    img.save(memoria, "PNG")
    return bytes(memoria.data())


lados = (16, 24, 32, 48, 64, 128, 256)
figuras = [desenhar(n) for n in lados]
cabeca, corpo, inicio = struct.pack("<HHH", 0, 1, len(lados)), b"", 6 + 16 * len(lados)
for n, png in zip(lados, figuras):
    cabeca += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(png), inicio + len(corpo))
    corpo += png
(RAIZ / "jarvis" / "icone.ico").write_bytes(cabeca + corpo)
(RAIZ / "docs" / "icone.png").write_bytes(figuras[-1])
