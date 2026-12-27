"""Ondas: o visual do assistente, portado de motor/ondas.js (pacote da marca) para o Qt.

Malhas de linhas finas em forma de onda sonora, com camadas desfocadas atrás.

    ondas = Ondas(cores)
    ondas.estado("ouvindo")   # repouso | ouvindo | pensando | falando | concluido | erro | mudo
    ondas.nivel(0.6)          # volume da voz, de 0 a 1
    ondas.passo(0.033)        # avança a animação, em segundos
    ondas.pintar(painter, retangulo)

Os números dos estados e das fitas são os do arquivo original.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient

import preferencias

TAU = 2 * math.pi
PONTOS = 56  # o original usa 170; na ilha pequena a diferença não aparece, e a aberta usa mais
REDUCAO = 8  # o brilho é desenhado em 1/8 do tamanho e ampliado: sai desfocado e barato

BASE = {"amp": .36, "voz": 0, "freq": 1.55, "sim": 0, "dobra": 1, "larg": .95, "foco": 0, "agudo": 0, "falha": 0, "fluxo": .3,
        "brilho": .85, "tom": 0, "alerta": 0, "cinza": 0, "anda": 1 / 6, "passeio": 0, "resp": 1 / 6}
ESTADOS = {nome: BASE | muda for nome, muda in {
    "repouso": {},
    "ouvindo": {"amp": .10, "voz": .72, "freq": 1.7, "sim": 1, "dobra": .8, "agudo": .2, "fluxo": .5, "brilho": .95, "anda": -1 / 2, "resp": 1 / 4},
    "pensando": {"amp": .50, "freq": 3.4, "dobra": 1.3, "foco": 1, "brilho": .95, "tom": .55, "anda": 3 / 4, "passeio": 1 / 4, "resp": 1 / 4},
    "falando": {"amp": .28, "voz": .72, "freq": 2.0, "agudo": .5, "fluxo": .5, "brilho": 1, "anda": 1 / 2, "resp": 1 / 4},
    "concluido": {"amp": .66, "dobra": 1.2, "fluxo": .8, "brilho": 1.2},
    "erro": {"amp": .52, "freq": 1.7, "dobra": .7, "falha": 1, "fluxo": 0, "brilho": .95, "alerta": 1, "anda": 1 / 4, "resp": 1 / 4},
    "mudo": {"amp": .015, "fluxo": 0, "brilho": .5, "cinza": 1, "anda": 0, "resp": 0},
}.items()}


@dataclass(frozen=True)
class Fita:
    """Uma malha de linhas: da crista (a linha viva) até o vale."""
    n: int
    cor: int  # 0 = principal, 1 = secundária
    forca: float
    alt: float
    f: float
    fase: float
    fv: float
    vale: float
    sentido: int
    fundo: bool = False  # só aparece desfocada


FITAS = (
    Fita(9, 1, .55, 1.05, .62, .10, .55, .30, 1, True),
    Fita(9, 0, .45, .90, .80, .62, .40, .20, -1, True),
    Fita(20, 1, .62, .82, .86, .43, .24, .34, -1),
    Fita(24, 0, 1, 1, 1, 0, .30, .26, 1),
)


def _mix(a, b, k):
    return a + (b - a) * k


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _acaso(s):
    x = np.sin(np.asarray(s, float) * 127.1 + 11.7) * 43758.5453
    return x - np.floor(x)


def _rgb(cor: str) -> np.ndarray:
    c = QColor(cor)
    if not c.isValid():
        raise ValueError(f"Cor inválida: {cor}")
    return np.array([c.red(), c.green(), c.blue()], float)


def _tinta(c: np.ndarray, alfa: float) -> QColor:
    return QColor(int(c[0]), int(c[1]), int(c[2]), int(255 * max(0.0, min(1.0, alfa))))


class Ondas:
    def __init__(self, cores: dict | None = None) -> None:
        self._cores = dict(preferencias.PADRAO["cores_ondas"])
        self.cores(cores or {})
        self.nome, self.p, self.alvo = "repouso", dict(ESTADOS["repouso"]), ESTADOS["repouso"]
        self.fase = {"anda": 0.0, "passeio": 0.0, "resp": 0.0}
        self.n = self.n_alvo = self.relogio = 0.0
        self.trama = self.trama_alvo = 1.0  # quanto da linha já existe, do centro para fora
        self._volta: float | None = None

    # ---------- comandos ----------
    def estado(self, nome: str) -> None:
        self.alvo, self.nome = ESTADOS[nome], nome
        self._volta = self.relogio + 0.9 if nome == "concluido" else None

    def nivel(self, x: float) -> None:
        self.n_alvo = max(0.0, min(1.0, x))

    def cores(self, novas: dict) -> None:
        for cor in novas.values():
            _rgb(cor)  # recusa antes de guardar
        self._cores.update(novas)

    def ligar(self) -> None:
        self.trama, self.trama_alvo = 0.0, 1.0
        self.p = ESTADOS["repouso"] | {"amp": .004}
        self.estado("repouso")

    def desligar(self) -> None:
        self.estado("repouso")
        self.trama_alvo = 0.0

    def fixar(self, nome: str) -> None:
        """Pose parada, sem gastar processador com animação."""
        self.estado(nome)
        self.p, self.n, self.n_alvo, self.trama, self.trama_alvo = dict(ESTADOS[nome]), 0.0, 0.0, 1.0, 1.0

    def passo(self, dt: float) -> None:
        self.relogio += dt
        if self._volta is not None and self.relogio >= self._volta:
            self.estado("repouso")
        k = 1 - math.exp(-dt * 5)
        self.p = {c: _mix(v, self.alvo[c], k) for c, v in self.p.items()}
        self.n += (self.n_alvo - self.n) * (1 - math.exp(-dt * (28 if self.n_alvo > self.n else 9)))  # sobe rápido, desce devagar
        falta = self.trama_alvo - self.trama
        self.trama += math.copysign(min(abs(falta), dt / 1.8), falta)
        for t in self.fase:
            self.fase[t] += self.p[t] * dt

    # ---------- desenho ----------
    def _bordas(self, x: np.ndarray, r: Fita, k: int, centro: float, quadro: int) -> tuple[np.ndarray, np.ndarray]:
        """Altura da crista e do vale da fita; as outras linhas ficam entre as duas."""
        p, falha = self.p, self.p["falha"]
        xx = _mix(x, np.round(x * 10) / 10, falha) if falha > .02 else x
        env = np.maximum(0, 1 - (x / p["larg"]) ** 2) ** 1.35
        s = _mix(xx, np.sqrt(xx * xx + .010), p["sim"])
        f, a, g = p["freq"] * r.f, self.fase["anda"] * r.sentido, p["agudo"] * self.n * .30

        def onda(q: float) -> np.ndarray:
            return (.56 * np.sin((f * s - a + q) * TAU) + .34 * np.sin((f * 1.71 * s - a * 2 + q * 1.4 + .21) * TAU)
                    + .22 * np.sin((f * .47 * s + a + q * .7 + .55) * TAU) + g * np.sin((f * 3.3 * s - a * 4 + q * 2) * TAU))

        forma, degrau = env * _mix(1, np.exp(-((x - centro) / .34) ** 2), p["foco"]) * r.alt * 1.15, 0.0
        if falha > .02:  # onda quebrada em degraus
            degrau = 1.15 * falha * env * (_acaso(np.round(x * 10) + quadro * 37 + k * 7) - .5) * (.9 if _acaso(quadro + 5) > .45 else .15)
        return onda(r.fase) * forma + degrau, onda(r.fase + r.fv * p["dobra"]) * r.vale * forma + degrau

    def _paleta(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Principal, secundária e luz, já puxadas para o erro ou para o cinza."""
        p, c = self.p, {nome: _rgb(cor) for nome, cor in self._cores.items()}

        def pinta(cor, erro, cinza):
            return _mix(_mix(cor, erro, p["alerta"]), np.array(cinza, float), p["cinza"])

        cinza = (138, 146, 160)
        return (pinta(_mix(c["principal"], c["secundaria"], p["tom"]), c["erro"], cinza), pinta(c["secundaria"], c["erro"], cinza),
                pinta(c["luz"], _mix(c["erro"], np.full(3, 255.0), .75), (205, 210, 220)))

    def pintar(self, tela: QPainter, area: QRectF, fundo_claro: bool = False) -> None:
        w, h = area.width(), area.height()
        if self.trama <= .001 or min(w, h) < 2:
            return
        p, lado = self.p, min(w, h)
        cx, cy, u = w / 2, h / 2, lado / 2
        ux = u * max(1.0, min(2.8 if h > 100 else 1.8, w / lado * .95))
        amp = (p["amp"] + p["voz"] * self.n) * (1 + .08 * math.sin(self.fase["resp"] * TAU))
        largura = p["larg"] * self.trama
        centro, quadro = .5 * math.sin(self.fase["passeio"] * TAU), math.floor(self.fase["anda"] * 12 % 12 + 1e-6)
        c0, c1, luz = self._paleta()
        if fundo_claro:
            luz = c0  # a luz quase branca sumiria
        # com a onda baixa as linhas se empilham; a força cai para não estourar em branco
        forca = p["brilho"] * (1 + .2 * self.n) * _mix(.34, 1, _suave(amp / .34)) * min(1.0, self.trama * 6)

        def grad(base, claro: float) -> QBrush:
            g, b = QLinearGradient(cx - largura * ux, 0, cx + largura * ux, 0), _mix(base, luz, claro)
            for pos, cor, alfa in ((0, luz, 0), (.05, b, .8), (.25, base, 1), (.42, b, 1), (.58, b, 1), (.75, base, 1), (.95, b, .8), (1, luz, 0)):
                g.setColorAt(pos, _tinta(cor, alfa * forca))
            return QBrush(g)

        x = np.linspace(-1, 1, max(PONTOS, min(130, int(w / 5))) + 1) * largura
        xs = (cx + x * ux).tolist()
        linhas, contas = [], []
        salto = 2 if u < 100 else 1  # pequena, metade das linhas já preenche a malha; todas virariam um borrão branco
        for k, r in enumerate(FITAS):
            crista, vale = self._bordas(x, r, k, centro, quadro)
            for i in range(r.n):
                m = i / (r.n - 1)
                if r.fundo or i % salto == 0:
                    ys = (cy - _mix(crista, vale, m) * amp * u).tolist()
                    linhas.append((QPolygonF(list(map(QPointF, xs, ys))), r, m, i))
                if p["fluxo"] > .01 and k == 3 and i % 3 == 0 and self.trama > .98:  # pontos de luz que correm pela linha
                    v = float((_acaso(i + 3) + self.fase["anda"] * 2) % 1)
                    px = (v * (1 if i % 2 else -1) if p["sim"] > .5 else v * 2 - 1) * largura
                    alfa = p["fluxo"] * math.sin(math.pi * v) * (.4 + .6 * float(_acaso(i + 40)))
                    if alfa > .02:
                        py = float(np.interp(px, x, _mix(crista, vale, m)))
                        contas.append((cx + px * ux, cy - py * amp * u, alfa))

        tela.save()
        tela.translate(area.topLeft())
        tela.setClipRect(QRectF(0, 0, w, h), Qt.IntersectClip)
        tela.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base = tela.opacity()
        if not fundo_claro:  # soma as luzes, como no original; sobre branco, a soma apagaria tudo
            tela.setCompositionMode(QPainter.CompositionMode_Plus)
        brilho = self._brilho(linhas, (grad(c0, 0), grad(c1, 0)), w, h, u)
        tela.drawImage(QRectF(0, 0, brilho.width() * REDUCAO, brilho.height() * REDUCAO), brilho)

        fino = max(.55, u / 420)
        finas, vivas = (grad(c0, .22), grad(c1, .15)), (grad(_mix(c0, luz, .45), .75), grad(_mix(c1, luz, .25), .4))
        for linha, r, m, i in linhas:
            if not r.fundo:
                viva = i == 0
                tela.setOpacity(base * r.forca * (.95 if viva else _mix(.85, .38, m)))
                tela.setPen(QPen((vivas if viva else finas)[r.cor], fino * (2 if viva else 1.15), Qt.SolidLine, Qt.FlatCap, Qt.BevelJoin))
                tela.drawPolyline(linha)
        tela.setOpacity(base)
        tela.setPen(Qt.NoPen)
        raio = fino * 11
        for px, py, alfa in contas:
            g = QRadialGradient(px, py, raio)
            for pos, cor, parte in ((0, luz, 1), (.2, luz, .8), (.32, c0, .3), (1, c0, 0)):
                g.setColorAt(pos, _tinta(cor, alfa * parte))
            tela.setBrush(g)
            tela.drawEllipse(QPointF(px, py), raio, raio)
        tela.restore()

    @staticmethod
    def _brilho(linhas: list, tintas: tuple[QBrush, QBrush], w: float, h: float, u: float) -> QImage:
        """Halo e fitas do fundo: desenhados pequenos e espalhados em volta, o que os desfoca."""
        tamanho = math.ceil(w / REDUCAO), math.ceil(h / REDUCAO)
        soma = QImage(*tamanho, QImage.Format_ARGB32_Premultiplied)
        soma.fill(0)
        ps = QPainter(soma)
        ps.setCompositionMode(QPainter.CompositionMode_Plus)
        ps.setRenderHint(QPainter.SmoothPixmapTransform)
        for fundo in (True, False):
            nitida = QImage(*tamanho, QImage.Format_ARGB32_Premultiplied)
            nitida.fill(0)
            pn = QPainter(nitida)
            pn.setRenderHint(QPainter.Antialiasing)
            pn.setCompositionMode(QPainter.CompositionMode_Plus)
            pn.scale(1 / REDUCAO, 1 / REDUCAO)
            for linha, r, m, i in linhas:
                if r.fundo == fundo and (fundo or i % 2 == 0):
                    pn.setOpacity(r.forca * (.42 if fundo else .28) * _mix(1, .5, m))
                    pn.setPen(QPen(tintas[r.cor], u / (34 if fundo else 60), Qt.SolidLine, Qt.FlatCap, Qt.BevelJoin))
                    pn.drawPolyline(linha)
            pn.end()
            raio = max(1.0, u / REDUCAO / (22 if fundo else 34))
            for k in range(16):
                angulo, d = k / 16 * TAU, raio * (1 if k % 2 else 2.3)
                ps.setOpacity((.085 if k % 2 else .05) * (1 if fundo else 1.1))
                ps.drawImage(QPointF(math.cos(angulo) * d, math.sin(angulo) * d), nitida)
        ps.end()
        return soma
