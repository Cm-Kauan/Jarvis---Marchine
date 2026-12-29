"""Claude pelo Claude Code instalado no computador, com a assinatura da própria pessoa: não há chave de API.

A conversa fica em um chat chamado "Jarvis", que aparece no histórico do Claude Code desta pasta.
O processo abre quando o Jarvis é chamado, para a espera não aparecer, e fecha depois de um tempo parado.
Ele só pode pesquisar na internet: não lê arquivos, não executa comandos e não carrega plugins.
"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

import preferencias

PASTA = Path(__file__).resolve().parent.parent  # o histórico do Claude Code é separado por pasta
NOME_DO_CHAT = "Jarvis"
MODELOS = {"rapido": "haiku", "melhor": "sonnet"}
PERGUNTAS_POR_CHAT = 40  # conversa muito longa fica lenta e gasta mais do limite da assinatura
ESPERA = 90.0            # segundos sem nenhuma notícia do Claude
DESCANSO_APOS_ERRO = 300.0
INSTRUCAO = (
    "Você é o Jarvis, um assistente de voz em português do Brasil. Sua resposta será lida em voz alta: texto corrido, sem "
    "listas, símbolos, links, markdown ou emojis, em uma a três frases curtas, a menos que a pessoa peça algo mais longo. "
    "Use algarismos para números. Para fatos que mudam, como preços, cargos, notícias e resultados, pesquise na internet sem "
    "anunciar que vai pesquisar, diga de quando é o dado e termine com \"Fonte: \" e o nome do site. Se as fontes discordarem "
    "ou não trouxerem a resposta, diga isso e não complete com suposições. Se o pedido estiver confuso, pergunte.\n"
    "Você não controla o computador diretamente. Se, e somente se, a pessoa pedir uma destas ações, responda apenas uma linha "
    "no formato ACAO {\"nome\": \"...\", \"dados\": {...}}, sem mais nada:\n"
    "abrir {nome}: abre um programa, jogo, site ou pasta\n"
    "volume {acao}: aumentar, diminuir, mudo ou um número de 0 a 100\n"
    "previsao_do_tempo {cidade, dia}: clima; cidade vazia é onde a pessoa mora\n"
    "procurar_arquivos {busca}: procura nos documentos da pessoa\n"
    "Para qualquer outra ação no computador, diga que ainda não sabe fazer. Nunca diga que fez algo."
)
_FRASE = re.compile(r"(?<=[.!?…])\s+")
_trava = threading.Lock()


class ErroClaude(RuntimeError):
    """O texto do erro já é o que deve ser dito."""


def comando() -> list[str] | None:
    achado = shutil.which("claude") or next(
        (str(c) for c in (Path.home() / ".local/bin/claude.exe", Path.home() / ".claude/local/claude.exe") if c.exists()), None)
    return [achado] if achado else None


_indisponivel_ate = 0.0


def pronto() -> bool:
    """Ligado, instalado e sem ter falhado há pouco."""
    return bool(preferencias.ler()["claude"]) and time.monotonic() >= _indisponivel_ate and comando() is not None


def _abrir(argumentos: list[str], pasta: Path = PASTA) -> subprocess.Popen:
    base = comando()
    if base is None:
        raise ErroClaude("Não achei o Claude Code neste computador.")
    # Sem as chaves de API do ambiente, vale sempre o login da assinatura.
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "CLAUDECODE"))}
    fixos = ["-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-chrome", "--permission-prompts", "none",
             "--effort", "low", "--model", MODELOS.get(preferencias.ler()["claude_modelo"], "haiku")]
    return subprocess.Popen([*base, *fixos, *argumentos], cwd=pasta, env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)


def _erro(texto: str) -> ErroClaude:
    print("Claude:", texto[:160])
    t = texto.lower()
    if "limit" in t:
        return ErroClaude("O limite de uso do Claude foi atingido por enquanto.")
    if any(p in t for p in ("login", "log in", "authenticat", "oauth", "401")):
        return ErroClaude("O Claude Code precisa de login. Abra um terminal e digite claude.")
    return ErroClaude("O Claude teve um problema agora.")


def falavel(texto: str) -> str:
    """Sem links nem marcações, que soariam estranhos em voz alta."""
    texto = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texto)
    texto = re.sub(r"\(?https?://\S+", "", texto)
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>|]+", "", texto)).strip()


def acao(texto: str) -> tuple[str, dict] | None:
    """A ação que o Claude pediu, se a resposta inteira for uma."""
    m = re.fullmatch(r"\W*A[CÇ][AÃ]O\W+(\{.*\})\W*", texto.strip(), re.S)
    try:
        pedido = json.loads(m.group(1)) if m else None
        dados = pedido.get("dados") if pedido else None
        return (str(pedido["nome"]), dados if isinstance(dados, dict) else {}) if pedido else None
    except (ValueError, KeyError, AttributeError):
        return None


class Chat:
    """O processo do Claude Code que guarda a conversa do Jarvis."""

    def __init__(self) -> None:
        self._processo: subprocess.Popen | None = None
        self._linhas: queue.Queue = queue.Queue()
        self._trava = threading.RLock()
        self.pesquisou = False

    def aquecer(self) -> None:
        """Abre o processo antes da pergunta. Não envia nada."""
        with self._trava:
            if self._processo is not None and self._processo.poll() is None:
                return
            guardado = preferencias.ler()["claude_chat"]
            novo = not guardado.get("id") or guardado.get("perguntas", 0) >= PERGUNTAS_POR_CHAT
            if novo:
                guardado = {"id": str(uuid.uuid4()), "perguntas": 0}
            argumentos = ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                          "--tools", "WebSearch", "--allowedTools", "WebSearch", "--system-prompt", INSTRUCAO, "--name", NOME_DO_CHAT,
                          *(["--session-id"] if novo else ["--resume"]), guardado["id"]]
            self._processo, self._linhas = _abrir(argumentos), queue.Queue()
            self._guardado = guardado
            threading.Thread(target=self._ler, args=(self._processo, self._linhas), daemon=True).start()

    @staticmethod
    def _ler(processo: subprocess.Popen, linhas: queue.Queue) -> None:
        try:
            for linha in processo.stdout:
                linhas.put(linha)
        except (OSError, ValueError):  # fechado durante a leitura
            pass
        linhas.put(None)

    def fechar(self) -> None:
        with self._trava:
            processo, self._processo = self._processo, None
        if processo is None:
            return
        try:
            processo.kill()
            processo.wait(3)
        except (OSError, subprocess.TimeoutExpired):
            pass

    def perguntar(self, texto: str, ao_dizer=None, interrompido=lambda: False) -> str:
        """`ao_dizer` recebe cada frase assim que ela fica pronta. Texto vazio = interrompido."""
        global _indisponivel_ate
        with self._trava:
            try:
                try:
                    return self._perguntar(texto, ao_dizer, interrompido)
                except _ChatPerdido:  # o chat foi apagado no Claude Code: começa outro
                    self.fechar()
                    preferencias.guardar(claude_chat={})
                    return self._perguntar(texto, ao_dizer, interrompido)
            except _ChatPerdido:
                self.fechar()
                _indisponivel_ate = time.monotonic() + DESCANSO_APOS_ERRO
                raise _erro("o processo fechou sem responder") from None
            except (ErroClaude, OSError) as erro:
                self.fechar()
                _indisponivel_ate = time.monotonic() + DESCANSO_APOS_ERRO
                raise erro if isinstance(erro, ErroClaude) else _erro(type(erro).__name__) from None

    def _perguntar(self, texto: str, ao_dizer, interrompido) -> str:
        self.aquecer()
        self.pesquisou = False
        conteudo = f"{texto}\n\n(Agora são {datetime.now():%H:%M de %d/%m/%Y}.)"
        try:
            self._processo.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": conteudo}}, ensure_ascii=False) + "\n")
            self._processo.stdin.flush()
        except OSError:
            raise _ChatPerdido from None
        parcial, dito, falou, limite = "", 0, False, time.monotonic() + ESPERA
        while True:
            if interrompido():
                self.fechar()  # o próximo pedido retoma o mesmo chat
                return ""
            try:
                linha = self._linhas.get(timeout=0.1)
            except queue.Empty:
                if time.monotonic() > limite:
                    raise ErroClaude("O Claude demorou demais para responder.") from None
                continue
            if linha is None:
                raise ErroClaude("O Claude parou no meio da resposta.") if falou else _ChatPerdido
            try:
                e = json.loads(linha)
            except ValueError:
                continue
            limite = time.monotonic() + ESPERA
            if e.get("type") == "stream_event":
                evento = e.get("event", {})
                if evento.get("type") == "message_start":
                    parcial, dito = "", 0
                elif evento.get("type") == "content_block_start" and "tool_use" in evento.get("content_block", {}).get("type", ""):
                    self.pesquisou = True
                elif evento.get("delta", {}).get("type") == "text_delta":
                    parcial += evento["delta"]["text"]
                    if ao_dizer and not re.match(r"\W*A[CÇ]", parcial):
                        while (corte := _FRASE.search(parcial, dito + 20)) is not None:
                            ao_dizer(falavel(parcial[dito:corte.start()]))
                            dito, falou = corte.end(), True
            elif e.get("type") == "result":
                if e.get("is_error"):
                    motivo = str(e.get("result") or e.get("errors") or e.get("subtype"))
                    if "No conversation found" in motivo:
                        raise _ChatPerdido
                    raise _erro(motivo)
                final = str(e.get("result") or "").strip()
                if not final:
                    raise ErroClaude("O Claude não trouxe uma resposta.")
                self._guardado["perguntas"] = self._guardado.get("perguntas", 0) + 1
                preferencias.guardar(claude_chat=dict(self._guardado))
                if self._guardado["perguntas"] >= PERGUNTAS_POR_CHAT:
                    self.fechar()
                if acao(final) is not None:
                    return final
                if ao_dizer and (resto := falavel(parcial[dito:])):
                    ao_dizer(resto)
                return falavel(final)


def uma_vez(instrucao: str, texto: str) -> str:
    """Uma tarefa curta fora do chat: nada fica guardado, e o Claude não tem nenhuma ferramenta."""
    processo = _abrir(["--no-session-persistence", "--tools", "", "--system-prompt", instrucao, "--output-format", "text"])
    try:
        saida, _ = processo.communicate(texto, timeout=30)
    except subprocess.TimeoutExpired:
        processo.kill()
        raise ErroClaude("O Claude demorou demais para responder.") from None
    if processo.returncode or not saida.strip():
        raise _erro(saida or "sem resposta")
    return saida.strip()


def ver_imagem(instrucao: str, texto: str, jpeg: str) -> str:
    """Uma pergunta sobre uma imagem, fora do chat e sem nenhuma ferramenta."""
    processo = _abrir(["--no-session-persistence", "--tools", "", "--system-prompt", instrucao, "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"])
    conteudo = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": jpeg}}, {"type": "text", "text": texto}]
    try:
        saida, _ = processo.communicate(json.dumps({"type": "user", "message": {"role": "user", "content": conteudo}}, ensure_ascii=False) + "\n", timeout=60)
    except subprocess.TimeoutExpired:
        processo.kill()
        raise ErroClaude("O Claude demorou demais para responder.") from None
    for linha in reversed(saida.splitlines()):
        try:
            e = json.loads(linha)
        except ValueError:
            continue
        if e.get("type") == "result":
            if e.get("is_error") or not e.get("result"):
                break
            return falavel(str(e["result"]))
    raise _erro(saida[-160:] if "limit" in saida[-2000:].lower() else "sem resposta para a imagem")


class _ChatPerdido(Exception):
    pass


chat = Chat()


def testar() -> str:
    """Confere a instalação e o login, sem gastar o limite da assinatura."""
    base = comando()
    if base is None:
        return "Não achei o Claude Code. Instale por claude.com/claude-code e entre com a sua conta."
    try:
        r = subprocess.run([*base, "auth", "status"], capture_output=True, encoding="utf-8", timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        dados = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "O Claude Code está instalado, mas não respondeu. Tente de novo."
    if not dados.get("loggedIn"):
        return "Falta entrar na conta: abra um terminal, digite claude e siga os passos."
    plano = str(dados.get("subscriptionType") or "").capitalize()
    return f"Funcionou. O Claude está pronto{f', no plano {plano}' if plano else ''}."
