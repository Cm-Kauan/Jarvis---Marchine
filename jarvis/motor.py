"""O modelo de linguagem local, pelo Ollama."""

from __future__ import annotations

import json
import queue
import re
import threading
from typing import Iterator

import httpx

HOST = "http://127.0.0.1:11434"
MODELO = "qwen3.5:4b"
CONTEXTO = 4096
# Sem mmap, o modelo fica só na placa de vídeo: sobraram 3,6 GB a mais de RAM no teste, na mesma velocidade.
# Os dois pedidos precisam das mesmas opções, ou o Ollama carrega o modelo de novo.
OPCOES = {"num_ctx": CONTEXTO, "use_mmap": False}


class ErroDoModelo(RuntimeError):
    pass


def conversar(parar, **pedido) -> Iterator[dict]:
    """Pedaços da resposta: {"content": ..., "tool_calls": [...]}. Termina assim que `parar()` for verdade.

    A leitura fica em outra thread: até a primeira palavra o Ollama não manda nada, e a
    conversa não pode ficar presa esperando por ela."""
    fila: queue.Queue = queue.Queue()
    chega = threading.Event()

    def ler() -> None:
        try:
            for parte in _pedir(**pedido):
                if chega.is_set():
                    return  # fechar a conexão faz o Ollama parar de gerar
                fila.put(parte)
            fila.put(None)
        except Exception as erro:
            fila.put(erro)

    threading.Thread(target=ler, daemon=True).start()
    try:
        while not parar():
            try:
                parte = fila.get(timeout=0.1)
            except queue.Empty:
                continue
            if parte is None:
                return
            if isinstance(parte, Exception):
                raise parte
            yield parte
    finally:
        chega.set()


def _pedir(mensagens: list[dict], maximo: int, criatividade: float, manter, tools=None) -> Iterator[dict]:
    pedido = {"model": MODELO, "messages": mensagens, "stream": True, "think": False, "keep_alive": manter,
              "options": OPCOES | {"num_predict": maximo, "temperature": criatividade}}
    if tools:
        pedido["tools"] = tools
    with httpx.stream("POST", f"{HOST}/api/chat", json=pedido, timeout=httpx.Timeout(180, connect=5)) as r:
        if r.status_code != 200:
            r.read()
            raise ErroDoModelo(f"Ollama {r.status_code}: {r.text[:200]}")
        for linha in r.iter_lines():
            if not linha:
                continue
            parte = json.loads(linha)
            if parte.get("error"):
                raise ErroDoModelo(str(parte["error"])[:200])
            yield parte.get("message") or {}


def carregar(tempo) -> None:
    """Deixa o modelo na placa de vídeo pelo tempo dado; 0 libera."""
    try:
        httpx.post(f"{HOST}/api/generate", json={"model": MODELO, "keep_alive": tempo, "options": OPCOES},
                   timeout=180).raise_for_status()
    except httpx.HTTPError as erro:
        print("Ollama:", type(erro).__name__)


def responde() -> bool:
    try:
        return httpx.get(f"{HOST}/api/version", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


_FRASE = re.compile(r"(?<=[.!?…])\s+")


def frases(texto: str) -> list[str]:
    """Separa em frases para falar aos poucos; as curtas demais vão junto da seguinte."""
    prontas, junto = [], ""
    for frase in _FRASE.split(texto.strip()):
        junto = f"{junto} {frase}".strip()
        if len(junto) >= 20:
            prontas.append(junto)
            junto = ""
    return prontas + ([junto] if junto else [])
