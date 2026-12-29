"""Foto da tela em uso, para o Claude responder sobre ela. Só depois de um "sim", e nada é gravado em disco."""

from __future__ import annotations

import base64
import ctypes
import io
from ctypes import wintypes

import whatsapp

LADO_MAXIMO = 1568  # acima disso o Claude reduz a imagem de qualquer jeito
_u = ctypes.windll.user32


class _Monitor(ctypes.Structure):
    _fields_ = [("tamanho", wintypes.DWORD), ("tudo", wintypes.RECT), ("util", wintypes.RECT), ("modo", wintypes.DWORD)]


def titulos_visiveis() -> list[str]:
    achados = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def ver(janela, _):
        if _u.IsWindowVisible(janela) and not _u.IsIconic(janela):
            texto = ctypes.create_unicode_buffer(300)
            _u.GetWindowTextW(wintypes.HWND(janela), texto, 300)
            if texto.value:
                achados.append(texto.value)
        return True

    _u.EnumWindows(ver, 0)
    return achados


def tem_algo_proibido() -> bool:
    """Um banco ou gerenciador de senhas aberto, mesmo atrás de outra janela, impede a foto."""
    return any(not whatsapp.permitido(t) for t in titulos_visiveis())


def fotografar() -> str:
    """O monitor da janela em uso, em JPEG e base64."""
    from PIL import ImageGrab

    _u.MonitorFromWindow.restype = wintypes.HMONITOR
    _u.GetForegroundWindow.restype = wintypes.HWND
    monitor = _Monitor(tamanho=ctypes.sizeof(_Monitor))
    _u.GetMonitorInfoW(wintypes.HMONITOR(_u.MonitorFromWindow(wintypes.HWND(_u.GetForegroundWindow()), 1)), ctypes.byref(monitor))
    r = monitor.tudo
    imagem = ImageGrab.grab((r.left, r.top, r.right, r.bottom), all_screens=True).convert("RGB")
    imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=85)
    return base64.b64encode(saida.getvalue()).decode()
