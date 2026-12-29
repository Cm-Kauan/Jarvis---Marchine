"""O cérebro: um globo com tudo o que o Jarvis guardou e como cada coisa se liga."""

from __future__ import annotations

import math
import time

import numpy as np
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient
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
RAIO = {"centro": 11, "nota": 6.5, "lembranca": 4.2, "conversa": 4.4, "assunto": 4.6}
LONGE = 3.4  # distância de quem olha, em raios do globo
BORDA = LONGE / math.sqrt(LONGE**2 - 1)  # a perspectiva deixa o contorno um pouco maior que o raio


def _fazer_malha() -> np.ndarray:
    """Meridianos e paralelos, em pares de pontos."""
    linhas = [[(math.cos(f) * math.sin(l), math.sin(f), math.cos(f) * math.cos(l)) for f in np.linspace(-1.45, 1.45, 19)] for l in np.linspace(0, math.tau, 12, endpoint=False)]
    linhas += [[(math.cos(f) * math.sin(l), math.sin(f), math.cos(f) * math.cos(l)) for l in np.linspace(0, math.tau, 37)] for f in (-1.0, -0.5, 0.0, 0.5, 1.0)]
    return np.array([p for linha in linhas for par in zip(linha, linha[1:]) for p in par])


MALHA = _fazer_malha()


def _familia(tipo: str) -> str:
    return "lembranca" if tipo in ("nota", "centro") else tipo


def _curto(texto: str, tamanho: int) -> str:
    return texto if len(texto) <= tamanho else texto[:tamanho - 1].rstrip() + "…"


class Mapa(QWidget):
    """Um globo de vidro: tudo o que foi guardado fica dentro dele, e o que é novo entra voando.

    Arrastar gira, a roda aproxima e o clique traz o ponto para a frente."""

    escolhido = Signal(int)  # -1 quando nada está escolhido
    cresceu = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(260, 220)
        self.setAccessibleName("Globo do cérebro")
        self.relogio = QTimer(self, interval=33)
        self.relogio.timeout.connect(self._quadro)
        self.vigia = QTimer(self, interval=2500)  # guardou algo com o globo aberto: ele entra na hora
        self.vigia.timeout.connect(self._vigiar)
        self.escondidos: set[str] = set()
        self.busca = ""
        self.giro, self.inclinacao, self.impulso = 0.4, 0.32, 0.0
        self.zoom, self.margem, self._recuo = 1.0, 0.0, 0.0  # margem: largura coberta pelo cartão
        self.alvo: tuple[float, float] | None = None  # giro e inclinação que trazem o escolhido para a frente
        self.g: grafo.Grafo | None = None
        self.pos = np.zeros((0, 3))
        self._brilhos: dict[str, QPixmap] = {}
        self._pontos: dict[tuple, QPixmap] = {}
        self._corpo: tuple[tuple, QPixmap] | None = None
        self.recarregar()

    # ---------- dados ----------
    @staticmethod
    def _marca() -> tuple:
        """Muda quando alguma nota ou conversa muda."""
        try:
            return tuple((str(a), s.st_mtime_ns, s.st_size) for a in (*memoria.notas(), *sorted((memoria.cofre() / conversas.PASTA).glob("*.md"))) for s in (a.stat(),))
        except OSError:
            return ()

    def _vigiar(self) -> None:
        if self._marca() != self.marca and self.escolha < 0 and self._arrasto is None:
            self.recarregar()
            self.cresceu.emit()

    def recarregar(self) -> None:
        self.p = preferencias.ler()
        self.cores = CLARO if self.p["tema"] == "claro" else ESCURO
        antes = {} if self.g is None else {(n.tipo, n.nome, n.texto): i for i, n in enumerate(self.g.nos)}
        velhas = self.pos
        self.marca = self._marca()
        self.g = grafo.montar()
        iguais = [antes.get((n.tipo, n.nome, n.texto), -1) for n in self.g.nos]
        disposicao = grafo.Disposicao(self.g)
        while disposicao.passo():
            pass
        self.destino = disposicao.esfera()
        self.pos = np.array([velhas[j] if j >= 0 else d for j, d in zip(iguais, self.destino)])
        agora, novos = time.monotonic(), [i for i, j in enumerate(iguais) if j < 0]
        self.nasceu = np.full(len(self.g.nos), -1e9)  # quando cada ponto começa a entrar
        self.demora = 1.0 if not antes else 1.8
        if self.p["animacoes"]:
            for ordem, i in enumerate(novos):
                self.nasceu[i] = agora + min(1.6, 0.04 * len(novos)) * ordem / max(1, len(novos))
        self.novos = {i for i in novos if antes and self.g.nos[i].tipo != "assunto"}
        self.novos_ate = agora + 7
        acaso = np.random.default_rng(7)
        quantos = min(16, len(self.g.arestas))
        self.faiscas = (acaso.integers(0, len(self.g.arestas), quantos) if quantos else np.zeros(0, int), acaso.random(quantos), 0.25 + 0.35 * acaso.random(quantos))
        self.sobre = self.escolha = -1
        self.alvo = None
        self._arrasto: QPointF | None = None
        self._andou = False
        self._antes = agora
        self._espera = None if self.isVisible() else agora  # fora da tela, a entrada só começa quando a aba abrir
        self._projetar()
        self._ligar_relogio()
        self.update()

    # ---------- movimento ----------
    def _ligar_relogio(self) -> None:
        (self.relogio.start if self.p["animacoes"] and self.isVisible() else self.relogio.stop)()

    def showEvent(self, _) -> None:
        self._antes = time.monotonic()
        if self._espera is not None:
            self.nasceu += self._antes - self._espera
            self.novos_ate += self._antes - self._espera
            self._espera = None
        self._ligar_relogio()
        self.vigia.start()

    def hideEvent(self, _) -> None:
        self.relogio.stop()
        self.vigia.stop()

    def resizeEvent(self, _) -> None:
        self._projetar()

    def _quadro(self) -> None:
        if self.window().isMinimized():
            return
        agora = time.monotonic()
        dt, self._antes = min(0.1, agora - self._antes), agora
        suave = 1 - math.exp(-7 * dt)
        self.pos += (self.destino - self.pos) * suave
        self._recuo += (self.margem - self._recuo) * suave
        if self.alvo is not None:
            self.giro += math.remainder(self.alvo[0] - self.giro, math.tau) * suave
            self.inclinacao += (self.alvo[1] - self.inclinacao) * suave
        elif self._arrasto is None:
            self.impulso *= math.exp(-2.2 * dt)
            self.giro += (self.impulso + (0.16 if self.sobre < 0 else 0)) * dt  # parado sob o mouse, para dar para clicar
        self._projetar()
        self.update()

    def assentado(self) -> bool:
        """O escolhido já chegou à frente."""
        return self.alvo is None or (abs(math.remainder(self.alvo[0] - self.giro, math.tau)) + abs(self.alvo[1] - self.inclinacao) < 0.02
                                     and abs(self.margem - self._recuo) < 2)

    def _virar_para(self, i: int) -> None:
        x, y, z = self.destino[i]
        self.alvo = (math.atan2(-x, z) if abs(x) + abs(z) > 1e-6 else self.giro, max(-1.3, min(1.3, math.atan2(y, math.hypot(x, z)) + 0.3)))
        if not self.p["animacoes"]:
            (self.giro, self.inclinacao), self._recuo = self.alvo, self.margem
            self._projetar()

    # ---------- projeção ----------
    def _globo(self) -> tuple[float, float, float]:
        """Centro e raio na tela."""
        largo = self.width() - self._recuo
        return largo / 2, self.height() / 2, max(40.0, min(largo, self.height()) * 0.41 * self.zoom)

    def _girar(self, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """x e y na tela, profundidade (1 = perto) e aumento da perspectiva."""
        a, b = self.giro, self.inclinacao
        x = v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a)
        z = v[:, 2] * math.cos(a) - v[:, 0] * math.sin(a)
        y, z = v[:, 1] * math.cos(b) - z * math.sin(b), v[:, 1] * math.sin(b) + z * math.cos(b)
        cx, cy, raio = self._globo()
        aumento = LONGE / (LONGE - np.minimum(z, 2.4))
        return cx + x * raio * aumento, cy + y * raio * aumento, z, aumento

    def _projetar(self) -> None:
        self.entrou = np.clip((time.monotonic() - self.nasceu) / self.demora, 0, 1)
        falta = ((1 - self.entrou) ** 3)[:, None]
        direcao = self.pos / np.maximum(np.linalg.norm(self.pos, axis=1, keepdims=True), 1e-6)
        self.tx, self.ty, self.tz, self.ta = self._girar(self.pos * (1 - falta) + direcao * 2.1 * falta)

    def _tela(self, i: int) -> QPointF:
        return QPointF(self.tx[i], self.ty[i])

    def _raio(self, i: int) -> float:
        n = self.g.nos[i]
        cresce = min(4.0, math.sqrt(len(n.vizinhos))) if n.tipo in ("nota", "assunto") else 0
        return (RAIO[n.tipo] + cresce) * min(1.5, max(0.65, self._globo()[2] / 260)) * float(self.ta[i]) ** 1.6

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

    # ---------- desenho ----------
    def _brilho(self, cor: str) -> QPixmap:
        """Halo pronto de cada cor: desenhar um degradê por ponto a cada quadro pesaria."""
        if cor not in self._brilhos:
            m = QPixmap(64, 64)
            m.fill(Qt.transparent)
            p, luz = QPainter(m), QRadialGradient(32, 32, 32)
            for onde, forca in ((0, 0.75), (0.3, 0.32), (0.65, 0.08), (1, 0)):
                c = QColor(cor)
                c.setAlphaF(forca)
                luz.setColorAt(onde, c)
            p.fillRect(m.rect(), luz)
            p.end()
            self._brilhos[cor] = m
        return self._brilhos[cor]

    def _ponto(self, tipo: str, cor: str, r: float, halo: float, contorno: str, forte: bool, claro: bool) -> QPixmap:
        """O ponto com o seu halo, guardado pronto: são centenas por quadro."""
        chave = (tipo, cor, r, halo, contorno, forte, claro)
        if chave not in self._pontos:
            if len(self._pontos) > 600:
                self._pontos.clear()
            meio, escala = math.ceil(max(r * halo, r * 1.3 + 2)), self.devicePixelRatioF()
            m = QPixmap(round(2 * meio * escala), round(2 * meio * escala))
            m.setDevicePixelRatio(escala)
            m.fill(Qt.transparent)
            p = QPainter(m)
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            if halo:
                p.setOpacity(0.45 if claro else 0.9)
                p.drawPixmap(QRectF(meio - r * halo, meio - r * halo, 2 * r * halo, 2 * r * halo), self._brilho(cor), QRectF(0, 0, 64, 64))
                p.setOpacity(1.0)
            p.setPen(QPen(QColor(contorno), 2 if forte else 1))
            p.setBrush(QColor(cor))
            self._forma(p, tipo, QPointF(meio, meio), r)
            p.end()
            self._pontos[chave] = m
        return self._pontos[chave]

    def _vidro(self, cor: str, claro: bool) -> QPixmap:
        """Atmosfera e corpo do globo, refeitos só quando mudam de tamanho ou de cor."""
        cx, cy, raio = self._globo()
        chave = (self.width(), self.height(), round(cx), round(raio), cor, claro, self.devicePixelRatioF())
        if self._corpo is not None and self._corpo[0] == chave:
            return self._corpo[1]
        m = QPixmap(self.size() * self.devicePixelRatioF())
        m.setDevicePixelRatio(self.devicePixelRatioF())
        m.fill(Qt.transparent)
        p = QPainter(m)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        c, r = QPointF(cx, cy), raio * BORDA

        def tom(forca: float, base: str = cor) -> QColor:
            t = QColor(base)
            t.setAlphaF(forca)
            return t

        ar = QRadialGradient(c, r * 1.17)
        for onde, forca in ((0.8, 0.0), (0.853, 0.30), (0.92, 0.10), (1, 0.0)):
            ar.setColorAt(onde, tom(forca * (0.7 if claro else 1)))
        p.setBrush(ar)
        p.drawEllipse(c, r * 1.17, r * 1.17)
        corpo = QRadialGradient(c, r, c - QPointF(r * 0.35, r * 0.4))
        fundo = temas.tema(self.p)[1]
        p.setBrush(QColor(fundo))
        p.drawEllipse(c, r, r)
        for onde, forca in ((0, 0.20), (0.55, 0.07), (0.88, 0.10), (1, 0.34)):
            corpo.setColorAt(onde, tom(forca * (0.7 if claro else 1)))
        p.setBrush(corpo)
        p.drawEllipse(c, r, r)
        p.end()
        self._corpo = (chave, m)
        return m

    def _malha(self, p: QPainter, cor: QColor) -> None:
        x, y, z, _ = self._girar(MALHA)
        meio = (z[0::2] + z[1::2]) / 2
        linhas = [QLineF(*q) for q in np.stack([x[0::2], y[0::2], x[1::2], y[1::2]], 1).tolist()]
        for frente, forca in ((False, 0.07), (True, 0.17)):
            c = QColor(cor)
            c.setAlphaF(forca)
            p.setPen(QPen(c, 1))
            p.drawLines([linha for linha, perto in zip(linhas, (meio > 0).tolist()) if perto == frente])

    def _aneis(self, p: QPainter, cor: QColor) -> None:
        """Arcos em volta do globo, girando para lados opostos."""
        cx, cy, raio = self._globo()
        t = self._antes if self.p["animacoes"] else 0
        for vezes, inicio, tamanho, largura, forca in ((1.13, t * 14, 74, 1.6, 0.55), (1.13, t * 14 + 180, 40, 1.6, 0.35), (1.18, -t * 9, 120, 1, 0.25), (1.18, -t * 9 + 200, 22, 2.4, 0.5)):
            c, r = QColor(cor), raio * vezes
            c.setAlphaF(forca)
            p.setPen(QPen(c, largura, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(QRectF(cx - r, cy - r, 2 * r, 2 * r), round(inicio % 360 * 16), tamanho * 16)

    def paintEvent(self, _) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        _, fundo, _, _, _, _, texto, fraco = temas.tema(self.p)
        cor, claro, acesos, nos = QColor(temas.cor(self.p)), self.p["tema"] == "claro", self._acesos(), self.g.nos
        p.drawPixmap(0, 0, self._vidro(cor.name(), claro))
        linha = QColor(cor if not claro else texto)
        self._malha(p, linha)
        self._aneis(p, cor)
        mostra = np.array([self.visivel(i) for i in range(len(nos))])
        self._ligacoes(p, acesos, mostra, linha, QColor(texto))
        perto = np.clip((self.tz + 1) / 2, 0, 1)
        for i in np.argsort(self.tz).tolist():
            if not mostra[i] or self.entrou[i] <= 0:
                continue
            aceso, centro = acesos is None or i in acesos, nos[i].tipo == "centro"
            tinta = cor.name() if centro else self.cores[_familia(nos[i].tipo)]
            pulso = 1 + 0.16 * math.sin(self._antes * 2.2) if centro and self.p["animacoes"] else 1
            halo = (5.2 * pulso if centro else 3.4 if self.entrou[i] >= 1 else 6) if aceso else 0
            m = self._ponto(nos[i].tipo, tinta, round(self._raio(i) * 2) / 2, round(halo * 4) / 4, texto if i == self.escolha else fundo, i == self.escolha, claro)
            meio = m.width() / m.devicePixelRatio() / 2
            p.setOpacity(float(0.35 + 0.65 * perto[i]) if aceso else 0.13)
            p.drawPixmap(QPointF(self.tx[i] - meio, self.ty[i] - meio), m)
        p.setOpacity(1.0)
        self._nomes(p, acesos, texto, fraco)
        self._total(p, texto, fraco)

    def _ligacoes(self, p: QPainter, acesos, mostra: np.ndarray, linha: QColor, forte: QColor) -> None:
        if not len(self.g.arestas):
            return
        a, b = self.g.arestas.T
        pontas = np.stack([self.tx[a], self.ty[a], self.tx[b], self.ty[b]], 1)
        fundura = np.clip((self.tz[a] + self.tz[b]) / 4 + 0.5, 0, 0.999)
        vale = mostra[a] & mostra[b] & (self.entrou[a] >= 1) & (self.entrou[b] >= 1)
        foco = self.escolha if self.escolha >= 0 else self.sobre
        ligada = (a == foco) | (b == foco)
        if foco < 0 and acesos is not None:
            dentro = np.array([i in acesos for i in range(len(self.g.nos))])
            ligada = dentro[a] & dentro[b]
        for faixa in range(4):
            quais = vale & (np.floor(fundura * 4) == faixa) & ~(ligada & (acesos is not None))
            c = QColor(linha)
            c.setAlphaF((0.12 + 0.11 * faixa) * (1 if acesos is None else 0.3))
            p.setPen(QPen(c, 0.8 + 0.2 * faixa))
            p.drawLines([QLineF(*q) for q in pontas[quais].tolist()])
        if acesos is not None:
            forte.setAlphaF(0.75)
            p.setPen(QPen(forte, 1.5))
            p.drawLines([QLineF(*q) for q in pontas[vale & ligada].tolist()])
        if self.p["animacoes"]:  # faíscas que correm pelas ligações
            quais, fase, rapidez = self.faiscas if acesos is None else (np.flatnonzero(vale & ligada)[:12],) + ((np.zeros(12), np.full(12, 0.6)))
            for e, f, v in zip(quais.tolist(), fase.tolist(), rapidez.tolist()):
                if vale[e]:
                    onde = (self._antes * v + f) % 1
                    x, y = pontas[e][:2] * (1 - onde) + pontas[e][2:] * onde
                    p.setOpacity((0.3 + 0.7 * float(fundura[e])) * math.sin(math.pi * onde))
                    p.drawPixmap(QRectF(x - 7, y - 7, 14, 14), self._brilho(forte.name()), QRectF(0, 0, 64, 64))
            p.setOpacity(1.0)

    @staticmethod
    def _forma(p: QPainter, tipo: str, c: QPointF, r: float) -> None:
        if tipo == "conversa":  # losango
            r *= 1.25
            p.drawPolygon(QPolygonF([c + QPointF(0, -r), c + QPointF(r, 0), c + QPointF(0, r), c + QPointF(-r, 0)]))
        elif tipo == "assunto":  # quadrado
            p.drawRoundedRect(QRectF(c.x() - r * 0.88, c.y() - r * 0.88, r * 1.76, r * 1.76), 2, 2)
        else:
            p.drawEllipse(c, r, r)

    def _nomes(self, p: QPainter, acesos, texto: str, fraco: str) -> None:
        fonte = QFont("Segoe UI Variable Text")
        fonte.setPixelSize(12)
        medida, ocupado = QFontMetrics(fonte), [QRectF(0, 0, 150, 54)]  # o canto do total
        p.setFont(fonte)
        peso = {"centro": 1000, "nota": 100, "assunto": 40, "conversa": 0, "lembranca": 0}
        foco = self.escolha if self.escolha >= 0 else self.sobre
        novos = self.novos if self._antes < self.novos_ate else set()

        def ordem(i: int) -> float:
            return ((5000 if i == foco else 0) + (2000 if i in novos else 0) + (500 if acesos is not None and i in acesos else 0)
                    + peso[self.g.nos[i].tipo] + len(self.g.nos[i].vizinhos) + 30 * float(self.tz[i]))

        for i in sorted(range(len(self.g.nos)), key=ordem, reverse=True):
            n = self.g.nos[i]
            if not self.visivel(i) or self.entrou[i] < 1 or (acesos is not None and i not in acesos):
                continue
            if acesos is None and i not in novos and (self.tz[i] < -0.15 or (n.tipo in ("conversa", "lembranca") and self.zoom < 1.8)):
                continue
            nome = _curto(n.nome, 44 if i == foco or i in novos else 24)
            largo = medida.horizontalAdvance(nome) + 4
            q = QRectF(self.tx[i] - largo / 2, self.ty[i] + self._raio(i) + 3, largo, 16)
            q.moveLeft(min(max(q.left(), 4), max(4, self.width() - largo - 4)))
            if any(q.intersects(o) for o in ocupado):  # nome que cobriria outro não aparece
                continue
            ocupado.append(q)
            p.setOpacity(1.0 if acesos is not None or i in novos else min(1.0, 0.55 + 0.6 * max(0.0, float(self.tz[i]))))
            p.setPen(QColor(texto if n.tipo in ("centro", "nota") or i == foco or i in novos else fraco))
            p.drawText(q, Qt.AlignCenter, nome)
        p.setOpacity(1.0)

    def _total(self, p: QPainter, texto: str, fraco: str) -> None:
        """Sobe conforme as memórias entram."""
        n = sum(1 for no, e in zip(self.g.nos, self.entrou) if no.tipo in ("lembranca", "conversa") and e >= 1)
        fonte = QFont("Segoe UI Variable Display")
        fonte.setPixelSize(26)
        fonte.setWeight(QFont.DemiBold)
        p.setFont(fonte)
        p.setPen(QColor(texto))
        p.drawText(QRectF(4, 0, 200, 32), Qt.AlignLeft | Qt.AlignVCenter, str(n))
        fonte.setPixelSize(12)
        fonte.setWeight(QFont.Normal)
        p.setFont(fonte)
        p.setPen(QColor(fraco))
        p.drawText(QRectF(4, 32, 200, 18), Qt.AlignLeft | Qt.AlignVCenter, "memória guardada" if n == 1 else "memórias guardadas")

    # ---------- mouse ----------
    def _no_em(self, pos: QPointF) -> int:
        achado, frente = -1, -9.0
        for i in range(len(self.g.nos)):
            if self.visivel(i) and self.tz[i] > frente and math.hypot(pos.x() - self.tx[i], pos.y() - self.ty[i]) < self._raio(i) + 6:
                achado, frente = i, float(self.tz[i])  # o da frente ganha
        return achado

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._arrasto, self._andou, self.impulso = e.position(), False, 0.0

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
        self._andou, self.alvo, self._arrasto = True, None, e.position()
        raio = self._globo()[2]
        self.giro += d.x() / raio
        self.inclinacao = max(-1.4, min(1.4, self.inclinacao - d.y() / raio))
        self.impulso = 0.6 * self.impulso + 0.4 * max(-6.0, min(6.0, d.x() / raio * 40))  # continua girando ao soltar
        self._projetar()
        self.update()

    def mouseReleaseEvent(self, e) -> None:
        if self._arrasto is not None and not self._andou:
            self.escolher(self._no_em(e.position()))
        self._arrasto = None

    def leaveEvent(self, _) -> None:
        self.sobre = -1
        self.update()

    def wheelEvent(self, e) -> None:
        self.zoom = min(3.5, max(0.6, self.zoom * 1.0012 ** e.angleDelta().y()))
        self._projetar()
        self.update()

    def mouseDoubleClickEvent(self, _) -> None:
        self.zoom, self.inclinacao = 1.0, 0.32
        self._projetar()
        self.update()

    def escolher(self, i: int) -> None:
        self.escolha, self.impulso = i, 0.0
        self.escolhido.emit(i)  # o cartão abre e diz quanto cobre
        if i >= 0:
            self._virar_para(i)
        else:
            self.alvo = None
            if not self.p["animacoes"]:
                self._recuo = self.margem
                self._projetar()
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
    """Globo, busca, legenda e o cartão do que foi escolhido."""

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
        self.mapa.cresceu.connect(self._contar)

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
        self.vazio.setGeometry(0, self.mapa.height() // 2 + 50, self.mapa.width(), 50)

    def _contar(self) -> None:
        n, fora = len(self.mapa.g.nos) - 1, self.mapa.g.fora
        self.conta.setText(f"{fora} antigas fora do globo" if fora else "")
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
        self.mapa.margem = self.cartao.width() if i >= 0 else 0  # o globo vai para a parte livre
        if i < 0:
            return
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
