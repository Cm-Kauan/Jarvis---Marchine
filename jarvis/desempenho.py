"""Quanto do computador o Jarvis pode usar, e quando ele deve sair da frente."""

from __future__ import annotations

import ctypes
import os

# modo: (tempo do modelo na placa de vídeo, parte dos núcleos usada para ouvir e falar)
MODOS = {"economico": ("2m", 0.25), "equilibrado": ("30m", 0.35), "rapido": (-1, 0.5)}


def _modo(pref: dict) -> tuple:
    return MODOS.get(pref["desempenho"], MODOS["equilibrado"])


def tempo_do_modelo(pref: dict):
    return _modo(pref)[0]


def threads(pref: dict) -> int:
    return max(2, round((os.cpu_count() or 4) * _modo(pref)[1] / 2 + 0.5))


def threads_para_ouvir(pref: dict) -> int:
    """Transcrever dura uns 2 segundos e é a maior espera da conversa: usa os núcleos físicos, menos no modo econômico."""
    if pref["desempenho"] == "economico":
        return threads(pref)
    import psutil

    return max(threads(pref), min(8, psutil.cpu_count(logical=False) or 2))


def baixar_prioridade() -> None:
    """Quando o processador estiver disputado, o programa que você usa ganha."""
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)  # BELOW_NORMAL


def tela_cheia() -> bool:
    """Jogo, vídeo ou apresentação em tela cheia, segundo o próprio Windows."""
    estado = ctypes.c_int()
    if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(estado)):
        return False
    return estado.value in (2, 3, 4)
