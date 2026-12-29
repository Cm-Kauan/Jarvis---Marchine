"""Prepara mensagens no Discord. O Enter é sempre da pessoa.

O Discord não mostra a outros programas o que está escrito nele, então não dá para conferir a mensagem antes de
enviar; e ele proíbe contas controladas por programas. O Jarvis abre a conversa, confere o nome no título e escreve.
"""

from __future__ import annotations

import os
import re
import time

import janelas
from textos import simples

CTRL, K, ESC, ENTER = 0x11, 0x4B, 0x1B, 0x0D


def _na_frente() -> bool:
    return janelas.programa_na_frente().startswith("discord")


def _aberta_com(nome: str) -> str:
    """O nome de quem está na conversa aberta, se for quem foi pedido."""
    m = re.match(r"(?:\(\d+\) )?@(.+?)(?: - Discord)?$", janelas.titulo_na_frente())
    return m.group(1) if m and _na_frente() and all(p in simples(m.group(1)).split() for p in simples(nome).split()) else ""


def preparar(nome: str, texto: str, interrompido=lambda: False) -> str:
    """O nome da conversa em que a mensagem ficou escrita; vazio se não deu para confirmar com quem é."""
    os.startfile("discord://-/channels/@me")
    if not janelas.esperar(_na_frente, 20, interrompido):
        return ""
    time.sleep(1.0)
    janelas.teclas(CTRL, K)
    time.sleep(0.6)
    if not _na_frente():
        return ""
    janelas.escrever("@" + nome)  # o @ procura só pessoas, e não servidores ou canais
    time.sleep(1.2)
    if interrompido() or not _na_frente():
        return ""
    janelas.teclas(ENTER)
    achado = janelas.esperar(lambda: _aberta_com(nome), 4, interrompido)
    if not achado:
        if _na_frente():
            janelas.teclas(ESC)
        return ""
    time.sleep(0.6)
    if _aberta_com(nome) != achado:
        return ""
    janelas.escrever(texto)
    return achado
