"""Refaz docs/demo.gif com a interface real e falas de exemplo. Precisa do Pillow."""
import importlib.machinery
import importlib.util
import math
import sys

from apoio import RAIZ, prefs

prefs["cor"], prefs["apresentado"] = "azul", True
carregador = importlib.machinery.SourceFileLoader("ilha", str(RAIZ / "jarvis" / "ilha.pyw"))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("ilha", carregador))
carregador.exec_module(m)
from PIL import Image  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
ilha = m.Ilha()
CENAS = (("dormindo", "", "", 0.6), ("ouvindo", "", "", 1.4), ("pensando", "Lembra que eu gosto de café sem açúcar", "", 1.3),
         ("falando", "Certo, vou lembrar disso.", "memoria", 1.8), ("ouvindo", "", "", 1.2),
         ("pensando", "Como está o clima em Curitiba?", "", 1.2), ("tarefa", "Vendo o tempo…", "clima", 1.0),
         ("falando", "Agora em Curitiba faz 27 graus, parcialmente nublado.", "clima", 2.4), ("dormindo", "", "", 0.8))
quadros, passo = [], 70
for estado, texto, tarefa, dura in CENAS:
    ilha.mudar(estado, texto, tarefa)
    for i in range(int(dura * 1000 / passo)):
        QTest.qWait(passo)
        ilha.sobre = False  # o mouse de quem grava não entra na cena
        ilha.som(0.35 + 0.3 * math.sin(i * 1.1) if estado in ("ouvindo", "falando") else 0)
        img = QImage(ilha.width(), 380, QImage.Format_RGB888)
        img.fill(QColor("#4A6B8A"))
        ilha.render(img)
        quadros.append(Image.frombuffer("RGB", (img.width(), 380), bytes(img.constBits()), "raw", "RGB", img.bytesPerLine(), 1).crop((110, 0, 790, 380)).resize((544, 304), Image.Resampling.LANCZOS))
AMOSTRA = [len(quadros) * i // 12 for i in range(12)]  # as ondas têm muitos tons: um quadro de cada trecho
base = Image.new("RGB", (544, 304 * 12))
for i, n in enumerate(AMOSTRA):
    base.paste(quadros[n], (0, i * 304))
for i, cor in enumerate(("#30D158", "#FFD60A", "#F2F2F7", "#0A84FF", "#7B3DFF", "#5A2FC0", "#3A2080", "#A98BFF")):  # cores pequenas que a paleta perderia
    base.paste(cor, (i * 20, 0, i * 20 + 20, 60))
paleta = base.quantize(160)
quadros = [q.quantize(palette=paleta, dither=Image.Dither.NONE) for q in quadros]
quadros[0].save(RAIZ / "docs" / "demo.gif", save_all=True, append_images=quadros[1:], duration=passo, loop=0, optimize=True)
print(len(quadros), "quadros")
