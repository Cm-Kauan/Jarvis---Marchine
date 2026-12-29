"""Mensagens pelo aplicativo do WhatsApp instalado no Windows, sem conta extra e sem programas não oficiais.

Enviar: abre a conversa pelo número ou pelo nome, na janela do próprio aplicativo. O Enter só é apertado se a
conversa e o texto forem exatamente os confirmados. Qualquer dúvida deixa a mensagem lá, sem enviar.
Receber: lê os avisos que os aplicativos permitidos mostram no Windows. Eles ficam só na memória do programa.
"""

from __future__ import annotations

import asyncio
import csv
import json
import os
import re
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

import janelas
import preferencias
from textos import simples

ESPERA_ABRIR = 20.0
CTRL, ESC, ENTER = 0x11, 0x1B, 0x0D
INTERVALO = 3.0  # o Windows só avisa na hora os programas da loja; os outros precisam perguntar
_trava = threading.Lock()


# ---------- contatos ----------
@dataclass(frozen=True)
class Contato:
    nome: str
    numero: str  # vazio: a conversa é achada pelo nome, no aplicativo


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
    ja = {simples(c.nome) for c in iguais}
    iguais += [c for c in _servem(nome, conversas()) if simples(c.nome) not in ja]
    return sorted(iguais, key=lambda c: (len(c.nome), c.nome))


# ---------- a janela do WhatsApp ----------
_CAMPO = re.compile(r"(?:digite|escreva|type) (?:uma |a )?(?:mensagem|message)(?: (?:para|to) (.+?))?\.?$", re.I)
_NAO_LIDAS = re.compile(r"(\d+) (?:mensage(?:m|ns) não lidas?|unread messages?)", re.I)
_HORA = re.compile(r"\d{1,2}:\d{2}|\d{1,2}/\d{1,2}(?:/\d{2,4})?|ontem|hoje|(?:segunda|terça|quarta|quinta|sexta)(?:-feira)?|sábado|domingo", re.I)


@dataclass(frozen=True)
class Conversa:
    nome: str
    novas: int = 0
    previa: str = ""


def _igual(a: str, b: str) -> bool:
    limpo = lambda t: " ".join(re.sub(r"[\u200b-\u200f\u2060\ufeff\ufffc]", "", t).split())  # noqa: E731
    return bool(limpo(b)) and limpo(a) == limpo(b)


def _mesmo_nome(a: str, b: str) -> bool:
    """Compara com os emojis, que distinguem contatos, mas sem os espaços, que mudam de um lugar para outro da tela."""
    limpo = lambda t: re.sub(r"\((?:você|you)\)$|[\s\u200b-\u200f\u2060\ufe0f\ufeff\ufffc]", "", t.strip())  # noqa: E731
    return bool(limpo(b)) and limpo(a) == limpo(b)


def _na_frente() -> bool:
    """A janela em uso é a do WhatsApp."""
    return janelas.programa_na_frente().startswith("whatsapp")


def _janela():
    import psutil
    import uiautomation as ui

    for janela in ui.GetRootControl().GetChildren():
        try:
            if janela.ClassName.startswith("WinUI") and psutil.Process(janela.ProcessId).name().lower().startswith("whatsapp"):
                return janela
        except psutil.Error:
            continue
    return None


def _pecas(raiz, *tipos: str, fundo: int = 60, maximo: int = 5000) -> list:
    """Partes da janela, sem repetir: a mesma aparece mais de uma vez na árvore."""
    import uiautomation as ui

    achadas, vistas = [], set()
    if raiz is None:
        return achadas
    try:
        for n, (peca, _) in enumerate(ui.WalkControl(raiz, maxDepth=fundo)):
            if n > maximo:
                break
            if peca.ControlTypeName in tipos and (marca := tuple(peca.GetRuntimeId())) not in vistas:
                vistas.add(marca)
                achadas.append(peca)
    except Exception as erro:  # a janela mudou durante a leitura
        print("WhatsApp:", type(erro).__name__)
    return achadas


def ler_linha(titulo: list[str], resto: list[str] = ()) -> Conversa | None:
    """Uma linha da lista. `titulo` traz [não lidas], nome em um ou mais pedaços e hora; `resto`, a prévia."""
    titulo, novas = [t.strip() for t in titulo if t.strip()], 0
    if titulo and (m := _NAO_LIDAS.match(titulo[0])):
        novas, titulo = int(m.group(1)), titulo[1:]
    if len(titulo) > 1 and _HORA.fullmatch(titulo[-1]):
        titulo = titulo[:-1]
    previa = [t.strip() for t in resto if t.strip() and not (novas and t.strip() == str(novas))]
    return Conversa(" ".join(titulo), novas, " ".join(previa)) if titulo else None


def _linhas(janela) -> list[tuple[Conversa, object]]:
    def textos(peca) -> list[str]:
        return [p.Name for p in _pecas(peca, "TextControl", "ImageControl", fundo=10, maximo=80)
                if p.Name and (p.ControlTypeName == "TextControl" or "emoji" in p.ClassName)]

    achadas = []
    for tabela in _pecas(janela, "DataGridControl")[:1]:
        for linha in tabela.GetChildren():
            celula = next((c for c in _pecas(linha, "DataItemControl", fundo=10, maximo=80)[1:] if len(_pecas(c, "DataItemControl", fundo=8, maximo=80)) <= 1
                           and not re.search(r"DataItem", " ".join(f.ControlTypeName for f in c.GetChildren()))), None)
            if celula is None:
                continue
            titulo = textos(celula)
            if c := ler_linha(titulo, textos(linha)[len(titulo):]):
                achadas.append((c, linha))
    return achadas


_lidas: tuple[float, list[Conversa]] = (-1e9, [])


def conversas(agora: bool = False) -> list[Conversa]:
    """As conversas à mostra na lista do aplicativo aberto, sem trazê-lo para a frente. Nada é guardado em disco."""
    global _lidas
    if not preferencias.ler()["whatsapp"]:
        return []
    if agora or time.monotonic() - _lidas[0] > 60:
        import uiautomation as ui

        with ui.UIAutomationInitializerInThread():
            _lidas = time.monotonic(), [c for c, _ in _linhas(_janela())]
    return _lidas[1]


def _campo():
    """(campo da mensagem, nome de quem está na conversa aberta)."""
    for peca in _pecas(_janela(), "EditControl"):
        if m := _CAMPO.match(peca.Name or ""):
            return peca, (m.group(1) or "").strip()
    return None


def _texto(campo) -> str:
    import uiautomation as ui

    try:
        p = campo.GetPattern(ui.PatternId.TextPattern)
        return p.DocumentRange.GetText(-1) if p is not None else ""
    except Exception as erro:
        print("WhatsApp:", type(erro).__name__)
        return ""


def _clicar(peca) -> bool:
    """Clica só se a peça estiver mesmo à vista, na janela do WhatsApp."""
    janela, lugar = _janela(), peca.BoundingRectangle
    if janela is None or lugar.width() <= 0 or not janelas.dentro(janela.NativeWindowHandle, lugar.xcenter(), lugar.ycenter()):
        return False
    peca.Click(simulateMove=False, waitTime=0.3)
    return _na_frente()


def _pronta() -> bool:
    """O WhatsApp está aberto, na frente e já carregado."""
    janela = _janela()
    return janela is not None and janelas.mostrar(janela.NativeWindowHandle) and bool(_pecas(janela, "EditControl"))


def _buscar(texto: str, interrompido) -> list[tuple[Conversa, object]]:
    """Digita na busca do WhatsApp, que precisa estar na frente."""
    campo = lambda: next((p for p in _pecas(_janela(), "EditControl") if not _CAMPO.match(p.Name or "")), None)  # noqa: E731
    for _ in range(3):  # com a janela ainda abrindo, o primeiro clique pode se perder
        busca = campo()
        if busca is None or interrompido() or not _na_frente():
            return []
        if not _clicar(busca):
            time.sleep(0.5)
            continue
        time.sleep(0.3)
        janelas.teclas(CTRL, 0x41)
        time.sleep(0.05)
        janelas.escrever(texto)
        if janelas.esperar(lambda: (b := campo()) and _igual(_texto(b), texto), 1.5, interrompido):
            time.sleep(1.2)  # os resultados chegam aos poucos
            return _linhas(_janela()) if _na_frente() else []
    return []


def _limpar_busca() -> None:
    if _na_frente():
        janelas.teclas(ESC)


def _abrir(endereco: str, interrompido) -> bool:
    os.startfile(endereco)
    return bool(janelas.esperar(_pronta, ESPERA_ABRIR, interrompido))


def _servem(nome: str, achadas: list[Conversa]) -> list[Contato]:
    pedidas = [p for p in simples(nome).split() if p not in ("o", "a", "meu", "minha")]
    nomes = dict.fromkeys(c.nome for c in achadas if pedidas and all(p in re.findall(r"\w+", simples(c.nome)) for p in pedidas))
    return sorted((Contato(n, "") for n in nomes), key=lambda c: (len(c.nome), c.nome))


def procurar(nome: str, interrompido=lambda: False) -> list[Contato]:
    """Quem tem esse nome no WhatsApp da pessoa, usando a busca do próprio aplicativo."""
    import uiautomation as ui

    with ui.UIAutomationInitializerInThread():
        if not _abrir("whatsapp://", interrompido):
            return []
        achadas = _servem(nome, [c for c, _ in _buscar(nome, interrompido)])
        _limpar_busca()
        return achadas


def _abrir_conversa(nome: str, interrompido) -> bool:
    """Abre a conversa com exatamente esse nome."""
    if (aberta := _campo()) and _mesmo_nome(aberta[1], nome):
        return True
    for linhas in (lambda: _linhas(_janela()), lambda: _buscar(nome, interrompido)):
        linha = next((peca for c, peca in linhas() if _mesmo_nome(c.nome, nome)), None)
        if linha is not None and _clicar(linha):
            if janelas.esperar(lambda: (c := _campo()) and _mesmo_nome(c[1], nome), 5, interrompido):
                return True
    return False


def enviar(contato: Contato, texto: str, interrompido=lambda: False) -> str:
    """"enviada", "pronta" (ficou no campo, sem enviar), "nada" (nem chegou a escrever) ou "duvida" (Enter dado, sem confirmação)."""
    import uiautomation as ui

    texto = " ".join(texto.split())
    with ui.UIAutomationInitializerInThread():
        if contato.numero:
            os.startfile(f"whatsapp://send?phone={contato.numero}&text={quote(texto, safe='')}")
            janelas.esperar(_pronta, ESPERA_ABRIR, interrompido)
        else:
            if not _abrir("whatsapp://", interrompido) or not _abrir_conversa(contato.nome, interrompido):
                return "nada"
            campo, quem = _campo() or (None, "")
            if campo is None or not _mesmo_nome(quem, contato.nome) or _texto(campo).strip():  # rascunho da pessoa fica como está
                return "nada"
            if interrompido() or not _clicar(campo):
                return "nada"
            janelas.escrever(texto)

        def conferido() -> bool:
            achado = _campo()
            return bool(achado and _na_frente() and _igual(_texto(achado[0]), texto) and (contato.numero or _mesmo_nome(achado[1], contato.nome)))

        if not janelas.esperar(conferido, ESPERA_ABRIR if contato.numero else 5, interrompido, 0.3):
            return "pronta"
        if not _clicar(_campo()[0]) or interrompido() or not conferido():  # a pessoa pode ter trocado de janela
            return "pronta"
        janelas.teclas(ENTER)
        saiu = lambda: _na_frente() and (achado := _campo()) and not _texto(achado[0]).strip()  # noqa: E731
        return "enviada" if janelas.esperar(saiu, 4) else "duvida"


# ---------- receber ----------
@dataclass(frozen=True)
class Mensagem:
    de: str
    texto: str
    app: str = "WhatsApp"


vistos_agora: set[str] = set()  # nomes dos aplicativos que mostraram avisos, para a pessoa escolher nas configurações
# Destes nada é lido, mesmo que alguém tente liberar: dinheiro, senhas e códigos de entrada.
_PROIBIDOS = re.compile(r"\b(banco|bank|nubank|nu|itau|bradesco|santander|caixa|inter|c6|sicoob|sicredi|picpay|paypal|mercado pago|pix|carteira|wallet|binance|corretora"
                        r"|authenticator|autenticador|authy|bitwarden|1password|lastpass|keepass\w*|dashlane|proton pass|senhas?|password\w*|seguranca do windows|windows security)\b")
_CODIGO = re.compile(r"\b(codigo|code|senha|password|token|otp|pin|verifica\w*|verification)\b")
ESCONDIDA = "mensagem com um código ou senha, que eu não leio"


def permitido(app: str) -> bool:
    return bool(app.strip()) and not _PROIBIDOS.search(simples(app))


def sem_segredo(texto: str) -> str:
    """Códigos de acesso e senhas nunca são ditos nem mandados ao Claude."""
    return ESCONDIDA if re.search(r"\d[\d -]{2,}\d", texto) and _CODIGO.search(simples(texto)) else texto


recebidas: deque[Mensagem] = deque(maxlen=20)  # só nesta memória; some ao fechar o Jarvis


def acesso_aos_avisos() -> bool:
    try:
        from winrt.windows.ui.notifications.management import UserNotificationListener

        return int(UserNotificationListener.current.get_access_status()) == 1
    except Exception as erro:
        print("Avisos:", type(erro).__name__)
        return False


def aplicativos_com_avisos() -> set[str]:
    """Só os nomes de quem tem avisos no Windows agora, para a tela de configurações."""
    try:
        asyncio.run(Vigia._avisos())
    except Exception as erro:
        print("Avisos:", type(erro).__name__)
    return set(vistos_agora)


class Vigia(threading.Thread):
    """Chama `ao_chegar(mensagem)` quando um aplicativo permitido mostra um aviso. Sem nenhum, só dorme."""

    def __init__(self, ao_chegar) -> None:
        super().__init__(name="whatsapp", daemon=True)
        self.ao_chegar = ao_chegar
        self.vistos: set[int] | None = None

    def run(self) -> None:
        while True:
            p = preferencias.ler()
            if not (p["whatsapp"] and p["whatsapp_avisos"]) and not p["avisos_apps"]:
                self.vistos = None
                time.sleep(INTERVALO * 3)
                continue
            try:
                self.conferir(asyncio.run(self._avisos()))
            except Exception as erro:
                print("Avisos:", type(erro).__name__)
                time.sleep(60)
            time.sleep(INTERVALO)

    def conferir(self, avisos: list[tuple[int, str, list[str]]]) -> None:
        novos = [] if self.vistos is None else [a for a in avisos if a[0] not in self.vistos]  # os antigos não são novidade
        self.vistos = {codigo for codigo, *_ in avisos}
        for _, app, textos in novos:
            if len(textos) >= 2 and textos[0] != app:
                mensagem = Mensagem(textos[0], sem_segredo(" ".join(textos[1:])), app)
                recebidas.append(mensagem)
                self.ao_chegar(mensagem)

    @staticmethod
    async def _avisos() -> list[tuple[int, str, list[str]]]:
        from winrt.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
        from winrt.windows.ui.notifications.management import UserNotificationListener

        p, achados = preferencias.ler(), []
        for aviso in await UserNotificationListener.current.get_notifications_async(NotificationKinds.TOAST):
            try:
                do_zap = "whatsapp" in aviso.app_info.app_user_model_id.lower()
                app = "WhatsApp" if do_zap else aviso.app_info.display_info.display_name
                if not permitido(app):
                    continue
                vistos_agora.add(app)
                if not (p["whatsapp"] and p["whatsapp_avisos"] if do_zap else app in p["avisos_apps"]):
                    continue
                parte = aviso.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
                achados.append((aviso.id, app, [t.text for t in parte.get_text_elements() if t.text] if parte else []))
            except OSError:  # programa desinstalado ou aviso já fechado
                continue
        return achados
