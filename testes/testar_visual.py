"""Ondas e sons: estados, cores e a ordem dos sons numa conversa. Nada é tocado nem gravado."""
import sys
import time

import numpy as np
from apoio import confere, fim, prefs

from PySide6.QtCore import QRectF  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402

import assistente as m  # noqa: E402
import efeitos  # noqa: E402
import ondas_visual  # noqa: E402

app = QGuiApplication(sys.argv)


# ---------- ondas ----------
def quadro(o, w=88, h=52):
    imagem = QImage(w * 2, h * 2, QImage.Format_ARGB32_Premultiplied)
    imagem.setDevicePixelRatio(2)
    imagem.fill(0)
    p = QPainter(imagem)
    o.pintar(p, QRectF(0, 0, w, h))
    p.end()
    return np.array(imagem.constBits(), np.uint8).reshape(h * 2, w * 2, 4).astype(int)  # azul, verde, vermelho, alfa


def altura(pontos):
    linhas = np.nonzero(pontos[:, :, 3].max(1) > 60)[0]
    return int(linhas[-1] - linhas[0]) if len(linhas) else 0


o = ondas_visual.Ondas()
poses = {}
for nome in ondas_visual.ESTADOS:
    o.fixar(nome)
    poses[nome] = quadro(o)
    confere(f"{nome} aparece", bool(poses[nome][:, :, 3].max() > 60))
confere("cada estado tem a sua pose", all((poses[a] != poses[b]).any() for a in poses for b in poses if a < b))
azul, _, vermelho = (poses["erro"][:, :, i].sum() for i in range(3))
confere("erro fica vermelho", bool(vermelho > azul))
confere("mudo é uma linha", altura(poses["mudo"]) < altura(poses["repouso"]) / 2)
for nome in ("ouvindo", "falando"):
    o.fixar(nome)
    baixo = altura(quadro(o))
    o.nivel(1)
    for _ in range(20):
        o.passo(0.033)
    confere(f"{nome} cresce com a voz", altura(quadro(o)) > baixo * 1.3)
o.estado("concluido")
for _ in range(31):
    o.passo(0.033)
confere("concluído volta sozinho ao repouso", o.nome, "repouso")
o.desligar()
for _ in range(60):
    o.passo(0.033)
confere("desligar recolhe tudo", int(quadro(o).max()), 0)
o.ligar()
for _ in range(60):
    o.passo(0.033)
confere("ligar abre de novo", altura(quadro(o)) > 0)
antes = quadro(o)
o.cores({"principal": "#00ff00", "secundaria": "#00ff00"})
confere("cor muda na hora", bool(quadro(o)[:, :, 1].sum() > antes[:, :, 1].sum()))
try:
    o.cores({"principal": "abacaxi"})
    confere("cor inválida é recusada", False)
except ValueError:
    confere("cor inválida é recusada", True)
inicio = time.perf_counter()
for _ in range(50):
    quadro(o)
print(f"     {(time.perf_counter() - inicio) * 20:.1f} ms por quadro (há 33 ms entre um e outro)")


# ---------- sons ----------
class Placa:
    """Placa de som de mentira: só anota o que tocaria."""

    def __init__(self):
        self.tocados = []

    def play(self, dados, taxa, loop=False):
        self.tocados.append(next(n for n in NOMES if efeitos.carregar(n)[0] is dados))

    def stop(self):
        self.tocados.append("parou")


NOMES = ("aviso", "concluido", "desligar", "erro", "ligar", "mudo", "ouvindo", "parou-de-ouvir", "pensando-loop")
confere("os nove sons abrem", all(efeitos.carregar(n)[1] == 48000 for n in NOMES))
placa = efeitos.sd = Placa()
efeitos.tocar("erro")
confere("desligados, não tocam", placa.tocados, [])
prefs["sons"] = True
efeitos.tocar("erro")
efeitos.tocar("erro")
confere("o mesmo som não toca por cima dele", placa.tocados, ["erro"])

dados = efeitos.carregar("erro")[0]
confere("volume no máximo não mexe no som", efeitos._no_volume(dados, 100) is dados)
confere("volume baixa o som", 0 < abs(efeitos._no_volume(dados, 50).astype(int)).max() <= abs(dados.astype(int)).max() * 0.26)
placa.tocados.clear()
prefs["volume_sons"], efeitos._ate = 0, 0.0
efeitos.tocar("erro")
efeitos.repetir("pensando-loop")
confere("volume zero não toca", (placa.tocados, efeitos._parar_loop), ([], None))
prefs["volume_sons"] = 100


def novo():
    efeitos._atual, efeitos._ate = "", 0.0
    placa.tocados.clear()
    avisos.clear()


avisos = []
a = m.Assistente(lambda estado, texto, desenho: avisos.append(estado), lambda v: None)
falas = [np.zeros(10, np.int16), None]
a.ouvir = lambda: (avisos.append("microfone"), placa.tocados.append("microfone"), falas.pop(0))[-1]
a.ouvido = type("Ouvido", (), {"pronto": True, "transcrever": lambda self, audio: "que horas são"})()


def responder(texto, em_voz):
    time.sleep(1.2)  # tempo de o som de espera começar
    a._usando("hora", "Vendo a hora…")
    a.avisar("falando", "São dez horas.")
    placa.tocados.append("voz")
    return "São dez horas."


a.responder = responder
novo()
a.conversar()
a.avisar("dormindo", "")
confere("ordem dos sons numa conversa", placa.tocados, [
    "ouvindo", "microfone", "parou-de-ouvir", "pensando-loop", "parou", "voz", "concluido", "ouvindo", "microfone", "desligar"])
confere("ordem dos estados", [e for i, e in enumerate(avisos) if not i or e != avisos[i - 1]], [
    "ouvindo", "microfone", "pensando", "tarefa", "falando", "feito", "ouvindo", "microfone", "dormindo"])
novo()
for _ in range(3):  # sem microfone, o ciclo repete
    a.avisar("dormindo", "")
    a.avisar("erro", "Sem acesso ao microfone ou fone")
confere("erro repetido só soa uma vez", placa.tocados, ["erro"])
novo()
a.avisar("pausado", "")
confere("pausar soa mudo", placa.tocados, ["mudo"])
fim()
