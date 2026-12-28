"""O que está tocando no computador, segundo o próprio Windows, e como tocar uma música no Spotify.

O Windows avisa quando a música muda, então nada fica consultando: parado, isto não usa o processador.
Funciona com Spotify, navegador e qualquer programa que apareça nos controles de mídia do Windows.
"""

from __future__ import annotations

import asyncio
import difflib
import os
import re
import threading
import time
import winreg
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from textos import simples


@dataclass(frozen=True)
class Faixa:
    titulo: str
    artista: str
    tocando: bool
    capa: bytes = b""

    @property
    def nome(self) -> str:
        return f"{self.titulo}, de {self.artista}" if self.artista else self.titulo


atual: Faixa | None = None


async def _capa(referencia) -> bytes:
    from winrt.windows.storage.streams import Buffer, InputStreamOptions

    if referencia is None:
        return b""
    fluxo = await referencia.open_read_async()
    if not 0 < fluxo.size < 3_000_000:
        return b""
    dados = Buffer(fluxo.size)
    await fluxo.read_async(dados, fluxo.size, InputStreamOptions.READ_AHEAD)
    return bytes(memoryview(dados))


async def _ler(gerente) -> Faixa | None:
    sessao = gerente.get_current_session()
    if sessao is None:
        return None
    dados = await sessao.try_get_media_properties_async()
    if not dados.title:
        return None
    try:
        capa = await _capa(dados.thumbnail)
    except OSError:  # o programa ainda não entregou a imagem
        capa = b""
    return Faixa(dados.title, dados.artist, int(sessao.get_playback_info().playback_status) == 4, capa)


class Vigia(threading.Thread):
    """Chama `ao_mudar(faixa ou None)` quando a música muda, toca ou para."""

    def __init__(self, ao_mudar) -> None:
        super().__init__(name="musica", daemon=True)
        self.ao_mudar = ao_mudar

    def run(self) -> None:
        try:
            asyncio.run(self._vigiar())
        except Exception as erro:  # Windows sem controles de mídia: o Jarvis segue sem isso
            print("Música:", type(erro).__name__)

    async def _vigiar(self) -> None:
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Gerente

        global atual
        volta, mudou = asyncio.get_running_loop(), asyncio.Event()
        avisar = lambda *_: volta.call_soon_threadsafe(mudou.set)  # noqa: E731
        gerente = await Gerente.request_async()
        gerente.add_current_session_changed(avisar)
        sessao, sinais = None, ()
        while True:
            mudou.clear()
            nova = gerente.get_current_session()
            if nova is not None:
                if sessao is not None:
                    try:
                        sessao.remove_media_properties_changed(sinais[0])
                        sessao.remove_playback_info_changed(sinais[1])
                    except OSError:  # o programa já fechou
                        pass
                sessao, sinais = nova, (nova.add_media_properties_changed(avisar), nova.add_playback_info_changed(avisar))
            try:
                faixa = await _ler(gerente)
            except OSError:
                faixa = None
            if faixa != atual:
                atual = faixa
                self.ao_mudar(faixa)
            await mudou.wait()
            await asyncio.sleep(0.4)  # a troca de faixa vem em vários avisos seguidos


# ---------- tocar no Spotify ----------
def tem_spotify() -> bool:
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "spotify"))
        return True
    except OSError:
        return False


_SOLTAS = {"a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "um", "uma", "musica", "no", "na", "spotify", "the", "com"}


def _serve(termo: str, titulo: str) -> bool:
    """O título do resultado tem todas as palavras pedidas, aceitando nomes ouvidos quase certos, como "Chororó"."""
    achadas = set(re.findall(r"\w+", simples(titulo)))
    pedidas = [p for p in re.findall(r"\w+", simples(termo)) if p not in _SOLTAS]
    return bool(pedidas) and all(p in achadas or (len(p) > 4 and difflib.get_close_matches(p, achadas, 1, 0.75)) for p in pedidas)


def achar_no_spotify(termo: str) -> str | None:
    """O código da faixa, por uma busca comum na internet: não precisa de conta nem de chave."""
    from ddgs import DDGS

    def buscar(buscador: str) -> str | None:
        achados = DDGS(timeout=6).text(f"site:open.spotify.com/track {termo}", region="br-pt", max_results=6, backend=buscador)
        return next((m.group(1) for a in achados if (m := re.search(r"open\.spotify\.com/(?:intl-\w+/)?track/(\w{22})", a.get("href") or ""))
                     and _serve(termo, a.get("title") or "")), None)

    fila = ThreadPoolExecutor(2)
    try:
        for busca in as_completed([fila.submit(buscar, b) for b in ("bing", "yahoo")]):
            try:
                if codigo := busca.result():
                    return codigo
            except Exception as erro:
                print("Busca de música:", type(erro).__name__)
    finally:
        fila.shutdown(wait=False, cancel_futures=True)
    return None


def tocar_no_spotify(codigo: str, espera: float = 10.0) -> Faixa | None:
    """Abre a faixa e espera o Windows confirmar que uma música nova começou."""
    antes = atual
    os.startfile(f"spotify:track:{codigo}")
    fim = time.monotonic() + espera
    while time.monotonic() < fim:
        if atual is not None and atual.tocando and (antes is None or not antes.tocando or atual.titulo != antes.titulo):
            return atual
        time.sleep(0.15)
    return None
