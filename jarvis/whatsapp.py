"""Mensagens pelo aplicativo do WhatsApp instalado no Windows, sem conta extra e sem programas não oficiais.

Enviar: abre a conversa pelo número, com o texto pronto, pelo endereço oficial whatsapp://. O Enter só é
apertado se o campo em foco tiver exatamente o texto confirmado. Qualquer dúvida deixa a mensagem lá, sem enviar.
Receber: lê os avisos que o próprio WhatsApp mostra no Windows. Eles ficam só na memória do programa.
"""

from __future__ import annotations

import asyncio
import csv
import ctypes
import json
import os
import re
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import preferencias
from textos import simples

ESPERA_ABRIR = 20.0
INTERVALO = 3.0  # o Windows só avisa na hora os programas da loja; os outros precisam perguntar
_trava = threading.Lock()


# ---------- contatos ----------
@dataclass(frozen=True)
class Contato:
    nome: str
    numero: str


def _arquivo() -> Path:
    return preferencias.DADOS / "contatos.json"


def numero(texto: str) -> str:
    """Só os dígitos, com o país. Sem país, vale o Brasil. Vazio se não parece um telefone."""
    n = re.sub(r"\D", "", texto)
    if texto.strip().startswith("+") or texto.strip().startswith("00"):
        n = n.lstrip("0")
        return n if 8 <= len(n) <= 15 else ""
    n = n.lstrip("0")
    if len(n) in (10, 11):
        return "55" + n
    return n if len(n) in (12, 13) and n.startswith("55") else ""


def contatos() -> list[Contato]:
    try:
        return [Contato(c["nome"], c["numero"]) for c in json.loads(_arquivo().read_text(encoding="utf-8"))]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def guardar(novos: list[Contato]) -> int:
    """Junta à lista; o mesmo nome fica com o número novo. Devolve quantos entraram."""
    with _trava:
        todos = {simples(c.nome): c for c in contatos()}
        validos = {simples(c.nome): c for c in novos if simples(c.nome) and c.numero}
        todos |= validos
        preferencias.DADOS.mkdir(parents=True, exist_ok=True)
        temporario = _arquivo().with_suffix(".tmp")
        lista = sorted(todos.values(), key=lambda c: simples(c.nome))
        temporario.write_text(json.dumps([c.__dict__ for c in lista], ensure_ascii=False, indent=1), encoding="utf-8")
        temporario.replace(_arquivo())
        return len(validos)


def importar(caminho: str | Path) -> int:
    """Lê a agenda exportada do celular ou do Google, em .vcf ou .csv."""
    bruto = Path(caminho).read_bytes()
    texto = next((t for c in ("utf-8-sig", "cp1252") if (t := _decodificar(bruto, c)) is not None), "")
    achados = _do_vcf(texto) if "BEGIN:VCARD" in texto.upper() else _do_csv(texto)
    return guardar(achados) if achados else 0


def _decodificar(bruto: bytes, codigo: str) -> str | None:
    try:
        return bruto.decode(codigo)
    except UnicodeDecodeError:
        return None


def _do_vcf(texto: str) -> list[Contato]:
    import quopri

    texto = re.sub(r"=\r?\n", "", re.sub(r"\r?\n[ \t]", "", texto))  # linhas quebradas no meio
    achados = []
    for cartao in re.split(r"(?i)BEGIN:VCARD", texto)[1:]:
        nome, fones = "", []
        for linha in cartao.splitlines():
            campo, _, valor = linha.partition(":")
            chave = campo.split(";")[0].split(".")[-1].upper()
            if "QUOTED-PRINTABLE" in campo.upper():
                valor = quopri.decodestring(valor.encode()).decode("utf-8", "replace")
            if chave == "FN":
                nome = valor.replace("\\,", ",").strip()
            elif chave == "TEL" and (n := numero(valor.removeprefix("tel:"))):
                fones.append(n)
        if nome and fones:
            achados.append(Contato(nome, fones[0]))
    return achados


def _do_csv(texto: str) -> list[Contato]:
    achados = []
    for linha in csv.DictReader(texto.splitlines()):
        campos = {simples(k or ""): (v or "").strip() for k, v in linha.items() if isinstance(v, str)}
        nome = campos.get("nome") or campos.get("name") or " ".join(
            filter(None, (campos.get(k) for k in ("first name", "middle name", "last name"))))
        fone = next((n for k, v in campos.items() if re.search(r"phone.*value|telefone|numero|celular|mobile phone|^phone", k)
                     for parte in v.split(":::") if (n := numero(parte))), "")
        if nome and fone:
            achados.append(Contato(nome, fone))
    return achados


def achar(nome: str) -> list[Contato]:
    """Contatos com todas as palavras ditas, do nome mais curto ao mais longo."""
    pedidas = [p for p in simples(nome).split() if p not in ("o", "a", "meu", "minha")]
    if not pedidas:
        return []
    iguais = [c for c in contatos() if all(p in simples(c.nome).split() for p in pedidas)]
    return sorted(iguais, key=lambda c: (len(c.nome), c.nome))


# ---------- enviar ----------
def _igual(a: str, b: str) -> bool:
    limpo = lambda t: " ".join(re.sub(r"[\u200b-\u200f\u2060\ufeff\ufffc]", "", t).split())  # noqa: E731
    return bool(limpo(b)) and limpo(a) == limpo(b)


def _na_frente() -> bool:
    """A janela em uso é a do WhatsApp."""
    import psutil

    pid = ctypes.c_ulong()
    ctypes.windll.user32.GetWindowThreadProcessId(ctypes.windll.user32.GetForegroundWindow(), ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower().startswith("whatsapp")
    except psutil.Error:
        return False


def _campo_em_foco() -> str:
    import uiautomation as ui

    try:
        campo = ui.GetFocusedControl()
        if campo is None:
            return ""
        texto = campo.GetPattern(ui.PatternId.TextPattern)
        if texto is not None:
            return texto.DocumentRange.GetText(-1)
        valor = campo.GetPattern(ui.PatternId.ValuePattern)
        return valor.Value if valor is not None else ""
    except Exception as erro:  # a janela mudou durante a leitura
        print("WhatsApp:", type(erro).__name__)
        return ""


def _enter() -> None:
    for solta in (0, 2):
        ctypes.windll.user32.keybd_event(0x0D, 0, solta, 0)


def enviar(contato: Contato, texto: str, interrompido=lambda: False) -> str:
    """"enviada", "pronta" (ficou no campo, sem enviar) ou "duvida" (Enter dado, sem confirmação na tela)."""
    import uiautomation as ui

    texto = " ".join(texto.split())
    os.startfile(f"whatsapp://send?phone={contato.numero}&text={quote(texto, safe='')}")
    with ui.UIAutomationInitializerInThread():
        fim = time.monotonic() + ESPERA_ABRIR
        while not (_na_frente() and _igual(_campo_em_foco(), texto)):
            if interrompido() or time.monotonic() > fim:
                return "pronta"
            time.sleep(0.3)
        time.sleep(0.4)
        if interrompido() or not (_na_frente() and _igual(_campo_em_foco(), texto)):  # a pessoa pode ter trocado de janela
            return "pronta"
        _enter()
        for _ in range(10):
            time.sleep(0.3)
            if _na_frente() and not _igual(_campo_em_foco(), texto):
                return "enviada"
    return "duvida"


# ---------- receber ----------
@dataclass(frozen=True)
class Mensagem:
    de: str
    texto: str


recebidas: deque[Mensagem] = deque(maxlen=20)  # só nesta memória; some ao fechar o Jarvis


def acesso_aos_avisos() -> bool:
    try:
        from winrt.windows.ui.notifications.management import UserNotificationListener

        return int(UserNotificationListener.current.get_access_status()) == 1
    except Exception as erro:
        print("Avisos:", type(erro).__name__)
        return False


class Vigia(threading.Thread):
    """Chama `ao_chegar(mensagem)` quando o WhatsApp mostra um aviso. Desligado nas preferências, só dorme."""

    def __init__(self, ao_chegar) -> None:
        super().__init__(name="whatsapp", daemon=True)
        self.ao_chegar = ao_chegar
        self.vistos: set[int] | None = None

    def run(self) -> None:
        while True:
            p = preferencias.ler()
            if not (p["whatsapp"] and p["whatsapp_avisos"]):
                self.vistos = None
                time.sleep(INTERVALO * 3)
                continue
            try:
                self.conferir(asyncio.run(self._avisos()))
            except Exception as erro:
                print("Avisos do WhatsApp:", type(erro).__name__)
                time.sleep(60)
            time.sleep(INTERVALO)

    def conferir(self, avisos: list[tuple[int, list[str]]]) -> None:
        novos = [] if self.vistos is None else [a for a in avisos if a[0] not in self.vistos]  # os antigos não são novidade
        self.vistos = {codigo for codigo, _ in avisos}
        for _, textos in novos:
            if len(textos) >= 2 and textos[0] != "WhatsApp":
                mensagem = Mensagem(textos[0], " ".join(textos[1:]))
                recebidas.append(mensagem)
                self.ao_chegar(mensagem)

    @staticmethod
    async def _avisos() -> list[tuple[int, list[str]]]:
        from winrt.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
        from winrt.windows.ui.notifications.management import UserNotificationListener

        achados = []
        for aviso in await UserNotificationListener.current.get_notifications_async(NotificationKinds.TOAST):
            try:
                if "whatsapp" not in aviso.app_info.app_user_model_id.lower():
                    continue
                parte = aviso.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
                achados.append((aviso.id, [t.text for t in parte.get_text_elements() if t.text] if parte else []))
            except OSError:  # programa desinstalado ou aviso já fechado
                continue
        return achados
