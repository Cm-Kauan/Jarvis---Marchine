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
    """Nós se repelem, ligações puxam. Esfria até parar, para não gastar processador."""

    def __init__(self, grafo: Grafo) -> None:
        n = len(grafo.nos)
        acaso = np.random.default_rng(4)
        angulo = np.arange(n) * 2.39996  # espiral: começa espalhado e sempre igual
        raio = 26 * np.sqrt(np.arange(n))
        self.pos = np.stack([raio * np.cos(angulo), raio * np.sin(angulo)], 1) + acaso.normal(0, 1, (n, 2))
        self.vel = np.zeros((n, 2))
        self.arestas = grafo.arestas
        grau = np.bincount(grafo.arestas.ravel(), minlength=n) if len(grafo.arestas) else np.zeros(n)
        self.forca = 1 / np.sqrt(np.maximum(1, np.minimum(grau[grafo.arestas[:, 0]], grau[grafo.arestas[:, 1]]))) if len(grafo.arestas) else np.zeros(0)
        self.calor = 1.0
        self.preso: int | None = None  # nó que o mouse segura

    def passo(self) -> bool:
        """Anda um pouco; falso quando já parou."""
        if self.calor < 0.012 and self.preso is None:
            return False
        dif = self.pos[:, None] - self.pos[None]
        dist2 = (dif**2).sum(2) + 60
        puxao = (dif * (2600 / dist2)[..., None]).sum(1)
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
        if self.preso is not None:
            self.vel[self.preso] = 0
        self.pos += self.vel
        self.pos[0] = 0
        self.calor *= 0.982
        return True

    def esquentar(self, quanto: float = 0.3) -> None:
        self.calor = max(self.calor, quanto)
