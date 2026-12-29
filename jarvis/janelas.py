"""Mexer na janela de outro programa como uma pessoa faria: trazer para a frente, clicar e escrever.

Nada aqui lê arquivos, senhas ou a sessão dos programas: só o que está na tela deles.
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

_u = ctypes.windll.user32


class _Tecla(ctypes.Structure):
    _fields_ = [("vk", ctypes.c_ushort), ("letra", ctypes.c_ushort), ("modo", ctypes.c_uint), ("hora", ctypes.c_uint), ("extra", ctypes.c_void_p)]


class _Entrada(ctypes.Structure):
    _fields_ = [("tipo", ctypes.c_uint), ("tecla", _Tecla), ("sobra", ctypes.c_ubyte * 8)]


def programa_na_frente() -> str:
    """Nome do programa da janela em uso, em minúsculas."""
    import psutil

    pid = ctypes.c_ulong()
    _u.GetWindowThreadProcessId(_u.GetForegroundWindow(), ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower()
    except psutil.Error:
        return ""


def titulo_na_frente() -> str:
    texto = ctypes.create_unicode_buffer(300)
    _u.GetWindowTextW(_u.GetForegroundWindow(), texto, 300)
    return texto.value


def mostrar(janela: int) -> bool:
    """Restaura a janela minimizada e a traz para a frente. Falso se o Windows não deixou."""
    if _u.IsIconic(janela):
        _u.ShowWindow(janela, 9)
        time.sleep(0.6)  # até a animação acabar, os lugares na tela estão errados
    if _u.GetForegroundWindow() != janela:
        _u.SetForegroundWindow(janela)
        time.sleep(0.2)
    return _u.GetForegroundWindow() == janela and not _u.IsIconic(janela)


def dentro(janela: int, x: int, y: int) -> bool:
    """O ponto está sobre essa janela, e não sobre outra."""
    ponto = wintypes.POINT(x, y)
    _u.WindowFromPoint.argtypes, _u.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    _u.GetAncestor.argtypes, _u.GetAncestor.restype = [wintypes.HWND, ctypes.c_uint], wintypes.HWND
    return _u.GetAncestor(_u.WindowFromPoint(ponto), 2) == janela


def escrever(texto: str) -> None:
    """Digita qualquer letra ou emoji no campo em foco. Quebra de linha vira espaço: em mensagens, ela enviaria."""
    dados = " ".join(texto.split()).encode("utf-16-le")
    for i in range(0, len(dados), 2):
        letra = dados[i] | dados[i + 1] << 8
        par = (_Entrada * 2)(_Entrada(1, _Tecla(0, letra, 4, 0, None)), _Entrada(1, _Tecla(0, letra, 6, 0, None)))
        _u.SendInput(2, par, ctypes.sizeof(_Entrada))
        time.sleep(0.004)


def teclas(*codigos: int) -> None:
    """Aperta juntas e solta: teclas(0x11, 0x41) é Ctrl+A."""
    for c in codigos:
        _u.keybd_event(c, 0, 0, 0)
    for c in reversed(codigos):
        _u.keybd_event(c, 0, 2, 0)


def esperar(condicao, limite: float, interrompido=lambda: False, passo: float = 0.2):
    """O primeiro resultado verdadeiro, ou None se o tempo acabar ou a pessoa desistir."""
    fim = time.monotonic() + limite
    while not interrompido():
        if achado := condicao():
            return achado
        if time.monotonic() > fim:
            return None
        time.sleep(passo)
    return None
