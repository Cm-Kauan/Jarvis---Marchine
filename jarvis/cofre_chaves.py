"""Guarda a chave do Claude no Gerenciador de Credenciais do Windows, nunca em arquivo."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

NOME = "Jarvis/ClaudeAPI"


class _Credencial(ctypes.Structure):
    _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
                ("LastWritten", wintypes.FILETIME), ("CredentialBlobSize", wintypes.DWORD), ("CredentialBlob", ctypes.c_void_p),
                ("Persist", wintypes.DWORD), ("AttributeCount", wintypes.DWORD), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", wintypes.LPWSTR), ("UserName", wintypes.LPWSTR)]


_api = ctypes.WinDLL("advapi32", use_last_error=True)
_api.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(_Credencial))]
_api.CredWriteW.argtypes = [ctypes.POINTER(_Credencial), wintypes.DWORD]
_api.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
_api.CredFree.argtypes = [ctypes.c_void_p]


def guardar(chave: str) -> None:
    dados = ctypes.create_string_buffer(chave.encode("utf-8"))
    c = _Credencial(Type=1, TargetName=NOME, CredentialBlobSize=len(dados) - 1, CredentialBlob=ctypes.cast(dados, ctypes.c_void_p),
                    Persist=2, UserName="jarvis")  # genérica, só neste computador
    if not _api.CredWriteW(ctypes.byref(c), 0):
        raise OSError(ctypes.get_last_error(), "não guardei a chave")


def ler() -> str:
    c = ctypes.POINTER(_Credencial)()
    if not _api.CredReadW(NOME, 1, 0, ctypes.byref(c)):
        return ""
    try:
        return ctypes.string_at(c.contents.CredentialBlob, c.contents.CredentialBlobSize).decode("utf-8")
    finally:
        _api.CredFree(c)


def apagar() -> None:
    _api.CredDeleteW(NOME, 1, 0)
