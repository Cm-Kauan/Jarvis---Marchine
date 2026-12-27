"""Sons curtos do assistente: os arquivos de jarvis/sons, tocados como vieram.

Um som por vez: o novo interrompe o anterior, e o mesmo som não recomeça enquanto toca.
Falha de áudio aqui nunca derruba a conversa.
"""

from __future__ import annotations

import threading
import time
import traceback
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
import sounddevice as sd

import preferencias

PASTA = Path(__file__).resolve().parent / "sons"
_trava = threading.Lock()
_parar_loop: threading.Event | None = None
_atual, _ate = "", 0.0  # último som e quando ele acaba


@lru_cache(maxsize=None)
def carregar(nome: str) -> tuple[np.ndarray, int]:
    with wave.open(str(PASTA / f"{nome}.wav")) as w:
        dados = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels())
        return dados, w.getframerate()


def tocando() -> bool:
    return time.monotonic() < _ate


def tocar(nome: str, esperar: bool = False) -> None:
    """`esperar` segura quem chamou até o som acabar, para o microfone não o captar."""
    global _atual, _ate, _parar_loop
    if not preferencias.ler()["sons"]:
        return
    try:
        dados, taxa = carregar(nome)
        duracao = len(dados) / taxa
        with _trava:
            agora = time.monotonic()
            if nome == _atual and agora < _ate:
                return
            if _parar_loop is not None:
                _parar_loop.set()
                _parar_loop = None
            _atual, _ate = nome, agora + duracao
            sd.play(dados, taxa)
        if esperar:
            time.sleep(duracao)
    except Exception:
        traceback.print_exc()


def repetir(nome: str) -> None:
    """Toca em repetição até `parar_repeticao`. Chamar de novo não muda nada."""
    global _parar_loop
    if not preferencias.ler()["sons"]:
        return
    with _trava:
        if _parar_loop is not None:
            return
        _parar_loop = parar = threading.Event()
    threading.Thread(target=_repetir, args=(nome, parar), daemon=True).start()


def _repetir(nome: str, parar: threading.Event) -> None:
    try:
        dados, taxa = carregar(nome)
        if parar.wait(max(0.0, _ate - time.monotonic())):  # deixa o som anterior terminar
            return
        with _trava:
            if parar.is_set():
                return
            sd.play(dados, taxa, loop=True)
    except Exception:
        traceback.print_exc()


def parar_repeticao() -> None:
    global _parar_loop
    with _trava:
        if _parar_loop is None:
            return
        _parar_loop.set()
        _parar_loop = None
        try:
            sd.stop()
        except Exception:
            traceback.print_exc()
