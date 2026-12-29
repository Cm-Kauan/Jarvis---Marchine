"""O que o cérebro mostra: nós e ligações tirados das notas e das conversas. Sem interface."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

import conversas
import memoria
from textos import simples

MAX_CONVERSAS, MAX_LEMBRANCAS = 120, 160


@dataclass
class No:
    chave: str
    tipo: str  # centro, nota, lembranca, conversa ou assunto
    nome: str
    texto: str = ""
    origem: object = None  # Lembranca ou Conversa, para corrigir ou apagar
    vizinhos: set[int] = field(default_factory=set)


@dataclass
class Grafo:
    nos: list[No]
    arestas: np.ndarray  # n x 2
    fora: int  # quantos itens antigos ficaram de fora


def montar() -> Grafo:
    nos = [No("centro", "centro", "Você")]
    indice: dict[str, int] = {}
    ligacoes: set[tuple[int, int]] = set()

    def no(tipo: str, nome: str, texto: str = "", origem=None, chave: str = "") -> int:
        chave = chave or simples(nome)
        if chave not in indice:
            indice[chave] = len(nos)
            nos.append(No(chave, tipo, nome, texto, origem))
        return indice[chave]

    def ligar(a: int, b: int) -> None:
        if a != b:
            ligacoes.add((min(a, b), max(a, b)))

    lembrancas = memoria.todas()
    papos = conversas.todas()
    fora = max(0, len(lembrancas) - MAX_LEMBRANCAS) + max(0, len(papos) - MAX_CONVERSAS)
    for l in lembrancas:  # primeiro as notas, para os links acharem o destino certo
        if l.assunto != "Perfil":
            ligar(0, no("nota", l.assunto))
    for i, l in enumerate(lembrancas[-MAX_LEMBRANCAS:]):
        n = no("lembranca", l.texto, l.texto, l, f"lembranca:{i}")
        ligar(n, 0 if l.assunto == "Perfil" else no("nota", l.assunto))
        for link in re.findall(r"\[\[([^\]|]+)", l.linha):
            if simples(link) != "perfil":
                ligar(n, no("nota", link))
    recentes = papos[-MAX_CONVERSAS:]
    vezes = Counter(simples(t) for c in recentes for t in c.assuntos)
    falado = simples(" ".join(l.texto for l in lembrancas))
    for i, c in enumerate(recentes):
        n = no("conversa", c.pergunta, c.resposta, c, f"conversa:{i}")
        # Assunto que não liga nada é só uma palavra; fica o primeiro, para a conversa ter um lugar.
        temas = [t for t in c.assuntos if vezes[simples(t)] > 1 or simples(t) in indice or re.search(rf"\b{re.escape(simples(t))}\b", falado)]
        temas = temas or c.assuntos[:1]
        for tema in temas:
            ligar(n, no("assunto", tema))
        if not temas:
            ligar(n, 0)
    # Um assunto também encontra as lembranças que falam dele.
    for j, tema in [(j, n) for j, n in enumerate(nos) if n.tipo == "assunto"]:
        for i, n in enumerate(nos):
            if n.tipo == "lembranca" and re.search(rf"\b{re.escape(simples(tema.nome))}\b", simples(n.texto)):
                ligar(j, i)
    for a, b in ligacoes:
        nos[a].vizinhos.add(b)
        nos[b].vizinhos.add(a)
    for i, n in enumerate(nos):  # assunto solto do resto fica preso ao centro, para nada voar longe
        if n.tipo == "assunto" and not any(nos[v].tipo in ("nota", "lembranca") for v in n.vizinhos):
            ligacoes.add((0, i))
            n.vizinhos.add(0)
            nos[0].vizinhos.add(i)
    return Grafo(nos, np.array(sorted(ligacoes), np.int32).reshape(-1, 2), fora)


class Disposicao:
    """Nós se repelem e ligações puxam, em três dimensões. Esfria até parar."""

    def __init__(self, grafo: Grafo) -> None:
        n = len(grafo.nos)
        ordem = np.arange(n)
        lugar = np.random.default_rng(4).permutation(n)  # sem isto, cada tipo se juntaria em um polo
        altura, angulo = 1 - 2 * (lugar + 0.5) / n, lugar * 2.39996  # espalhados por igual e sempre no mesmo lugar
        largura = np.sqrt(1 - altura**2)
        self.pos = np.stack([largura * np.cos(angulo), altura, largura * np.sin(angulo)], 1) * (40 * np.cbrt(ordem))[:, None]
        self.vel = np.zeros((n, 3))
        self.arestas = grafo.arestas
        grau = np.bincount(grafo.arestas.ravel(), minlength=n) if len(grafo.arestas) else np.zeros(n)
        self.forca = 1 / np.sqrt(np.maximum(1, np.minimum(grau[grafo.arestas[:, 0]], grau[grafo.arestas[:, 1]]))) if len(grafo.arestas) else np.zeros(0)
        self.calor = 1.0

    def passo(self) -> bool:
        """Anda um pouco; falso quando já parou."""
        if self.calor < 0.03:
            return False
        dist2 = -2 * self.pos @ self.pos.T
        quadrado = (self.pos**2).sum(1)
        dist2 += quadrado[:, None] + quadrado[None] + 60
        peso = 2600 / dist2
        puxao = self.pos * peso.sum(1)[:, None] - peso @ self.pos
        if len(self.arestas):
            a, b = self.arestas.T
            d = self.pos[b] - self.pos[a]
            tamanho = np.sqrt((d**2).sum(1)) + 1e-6
            f = d * ((tamanho - 62) / tamanho * self.forca * 0.55)[:, None]
            np.add.at(puxao, a, f)
            np.add.at(puxao, b, -f)
        puxao -= self.pos * 0.035
        self.vel = (self.vel + puxao * self.calor) * 0.55
        rapidez = np.sqrt((self.vel**2).sum(1, keepdims=True))
        self.vel *= np.minimum(1, 26 / np.maximum(rapidez, 1e-6))
        self.vel[0] = 0  # você fica no centro
        self.pos += self.vel
        self.pos[0] = 0
        self.calor *= 0.965
        return True

    def esfera(self) -> np.ndarray:
        """As posições dentro de um globo de raio 1: a ordem de distância fica, o espaço é preenchido por igual."""
        distancia = np.linalg.norm(self.pos, axis=1)
        lugar = np.empty(len(distancia))
        lugar[np.argsort(distancia, kind="stable")] = np.arange(len(distancia))
        raio = 0.34 + 0.56 * np.sqrt(lugar / max(1, len(distancia) - 1))
        raio[0] = 0
        return self.pos / np.maximum(distancia, 1e-6)[:, None] * raio[:, None]
