"""Segundo cérebro: a memória do assistente em notas Markdown, prontas para o Obsidian.

O cofre é uma pasta comum. Só vira lembrança o que o usuário pede para guardar; as
conversas, se ele ligar essa opção, ficam à parte (conversas.py). Cada
lembrança é uma linha "- texto (data)". Esquecer move a linha para Arquivo/, nunca apaga.
"""

from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import preferencias
from textos import COMUNS, palavras, simples

ARQUIVO_MORTO = "Arquivo"
FORA = (ARQUIVO_MORTO, "Conversas")  # não são lembranças
MAX_NOTAS = 3000
MAX_BYTES = 200_000
SENSIVEL = re.compile(r"\b(senhas?|password|pin|cvv|token|c[oó]digo de seguran[cç]a|chave (privada|pix|de api)|"
                      r"n[uú]mero do (meu )?cart[aã]o)\b|\b(?:\d[ -]?){13,19}\b", re.I)
VAZIAS = COMUNS | {"voce", "sabe", "lembra", "minha", "quem", "quando", "onde", "isso", "esta", "esse", "essa", "ele",
                   "ela", "por", "mais", "foi", "ser", "sao", "hoje", "agora", "nao", "sim", "nome", "quero"}
PARENTES = (r"m[aã]e|pai|irm[aã]o?|filh[oa]|espos[oa]|marido|mulher|namorad[oa]|noiv[oa]|av[oóô]|ti[oa]|prim[oa]|"
            r"sobrinh[oa]|sogr[oa]|cunhad[oa]|amig[oa]|colega|chefe|vizinh[oa]|professora?|m[eé]dic[oa]|dentista")
NOME = r"[A-ZÀ-Ý][\wÀ-ÿ]+(?: (?:d[aeo]s? )?[A-ZÀ-Ý][\wÀ-ÿ]+){0,2}"
DATA = re.compile(r"\s*\((\d{4}-\d{2}-\d{2})\)\s*$")
_trava = threading.RLock()
_lidas: dict[Path, tuple[tuple[int, int], list[str]]] = {}


@dataclass(frozen=True)
class Lembranca:
    nota: Path
    linha: str  # como está no arquivo

    @property
    def texto(self) -> str:
        sem_data = DATA.sub("", re.sub(r"^\s*[-*+]\s+(\[.\]\s+)?", "", self.linha))
        return re.sub(r"\[\[(?:[^\]|]*\|)?([^\]|]+)\]\]", r"\1", sem_data).strip()

    @property
    def assunto(self) -> str:
        return self.nota.stem


def cofre() -> Path:
    escolhido = preferencias.ler()["cofre"]
    return Path(escolhido) if escolhido else Path.home() / "Documents" / "Jarvis"


def _gravar(nota: Path, texto: str) -> None:
    nota.parent.mkdir(parents=True, exist_ok=True)
    temporario = nota.with_name(f".{nota.name}.tmp")
    temporario.write_text(texto, encoding="utf-8", newline="\n")
    os.replace(temporario, nota)


def _nome_de_arquivo(nome: str) -> str:
    return re.sub(r'[<>:"/\\|?*#^\[\]\x00-\x1f]', "", nome).strip(" .")[:80] or "Sem nome"


CABECALHOS = {
    "Perfil": ("perfil", "# Perfil\n\nO que o Jarvis sabe sobre mim. Pode editar à vontade: uma lembrança por linha.\n\n"),
    "Ideias": ("ideias", "# Ideias\n\nIdeias de [[Perfil|quem me usa]].\n\n"),
    "Tarefas": ("tarefas", "# Tarefas\n\nPendências de [[Perfil|quem me usa]].\n\n"),
}


def _cabecalho(nota: Path) -> str:
    if nota.stem in CABECALHOS:
        tipo, corpo = CABECALHOS[nota.stem]
    else:
        tipo = {"Pessoas": "pessoa", "Projetos": "projeto", "Diário": "diario"}.get(nota.parent.name, "nota")
        corpo = f"# {nota.stem}\n\nLigado a [[Perfil]].\n\n"
    return f"---\ntipo: {tipo}\ncriado: {date.today():%Y-%m-%d}\n---\n{corpo}"


def preparar() -> Path:
    """Cria o cofre na primeira vez, sem mexer no que já existe."""
    pasta = cofre()
    with _trava:
        if not (pasta / "Perfil.md").exists():
            _gravar(pasta / "Perfil.md", _cabecalho(pasta / "Perfil.md"))
        if not (pasta / "Início.md").exists():
            _gravar(pasta / "Início.md", "# Memória do Jarvis\n\n- [[Perfil]]: fatos e gostos\n- [[Ideias]]\n- [[Tarefas]]\n\n"
                    "As pastas Pessoas, Projetos e Diário surgem conforme você pede para ele lembrar.\n"
                    "O que ele esquece vai para a pasta Arquivo.\n")
    return pasta


# ---------- leitura ----------
def _linhas(nota: Path) -> list[str]:
    try:
        s = nota.stat()
        marca = (s.st_mtime_ns, s.st_size)
        if nota in _lidas and _lidas[nota][0] == marca:
            return _lidas[nota][1]
        texto = "" if s.st_size > MAX_BYTES else nota.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    texto = re.sub(r"\A---\n.*?\n---\n", "", texto.replace("\r\n", "\n"), flags=re.S)
    achadas = [l for l in texto.split("\n") if re.match(r"\s*[-*+]\s+\S", l)]
    _lidas[nota] = (marca, achadas)
    return achadas


def notas() -> list[Path]:
    raiz, achadas = cofre(), []
    for pasta, sub, nomes in os.walk(raiz):
        sub[:] = sorted(s for s in sub if not s.startswith(".") and not (Path(pasta) == raiz and s in FORA))
        achadas += [Path(pasta, n) for n in sorted(nomes) if n.lower().endswith(".md") and not n.startswith(".") and n != "Início.md"]
        if len(achadas) >= MAX_NOTAS:
            break
    return achadas[:MAX_NOTAS]


def todas() -> list[Lembranca]:
    return [Lembranca(n, l) for n in notas() for l in _linhas(n)]


def buscar(texto: str, maximo: int = 6) -> list[Lembranca]:
    """Lembranças que têm a ver com o texto, da mais para a menos parecida."""
    procuradas = set(palavras(texto, VAZIAS))
    if not procuradas:
        return []
    notas_ = []
    for l in todas():
        if re.match(r"\s*[-*+]\s+\[[xX]\]", l.linha):  # tarefa concluída
            continue
        ponto = 2 * len(procuradas & set(palavras(l.assunto, VAZIAS))) + len(procuradas & set(palavras(l.texto, VAZIAS)))
        if ponto:
            notas_.append((ponto, l))
    notas_.sort(key=lambda x: -x[0])
    return [l for _, l in notas_[:maximo]]


def responde(pergunta: str) -> bool:
    """Se alguma lembrança cobre a maior parte das palavras da pergunta."""
    procuradas = set(palavras(pergunta, VAZIAS))
    achada = next(iter(buscar(pergunta, 1)), None)
    if achada is None:
        return False
    return len(procuradas & set(palavras(f"{achada.assunto} {achada.texto}", VAZIAS))) > len(procuradas) / 2


def contexto(texto: str, limite: int = 900) -> str:
    """O que vale lembrar ao responder: o perfil recente e o que combina com a pergunta."""
    perfil = [Lembranca(cofre() / "Perfil.md", l) for l in _linhas(cofre() / "Perfil.md")][-6:]
    partes, tamanho = [], 0
    for l in dict.fromkeys(buscar(texto) + perfil):
        trecho = f"- {'' if l.assunto == 'Perfil' else l.assunto + ': '}{l.texto[:240]}"
        if tamanho + len(trecho) > limite:
            break
        partes.append(trecho)
        tamanho += len(trecho)
    return "\n".join(partes)


def sem_vazar(argumento: str, falas: str) -> bool:
    """Falso se o termo leva algo da memória que o usuário não disse na conversa."""
    ditas = set(palavras(falas, VAZIAS))
    guardadas = {p for l in todas() for p in palavras(f"{l.assunto} {l.texto}", VAZIAS)}
    return not ((set(palavras(argumento, VAZIAS)) - ditas) & guardadas)


# ---------- escrita ----------
def _ligar(texto: str, propria: Path) -> str:
    """Transforma nomes de pessoas e projetos já conhecidos em [[links]]."""
    for nota in sorted(notas(), key=lambda n: -len(n.stem)):
        if nota != propria and nota.parent.name in ("Pessoas", "Projetos"):
            texto = re.sub(rf"(?<![\w\[|]){re.escape(nota.stem)}(?![\w\]|])", lambda _: f"[[{nota.stem}]]", texto, count=1)
    return texto


def _destino(texto: str) -> Path:
    raiz = cofre()
    if m := re.search(rf"\b(?i:minha|meu) (?i:{PARENTES}),? (?:(?i:se chama|chama|[eé] [ao]?|[ao]) )?({NOME})", texto):
        return raiz / "Pessoas" / f"{_nome_de_arquivo(m.group(1))}.md"
    if m := re.search(rf"\b(?i:projeto)(?: (?i:se chama|chamado|chama|[eé] o))? ({NOME})", texto):
        return raiz / "Projetos" / f"{_nome_de_arquivo(m.group(1))}.md"
    for nota in notas():  # assunto já conhecido
        if nota.parent.name in ("Pessoas", "Projetos") and re.match(rf"(?:[oa] )?{re.escape(nota.stem)}\b", texto, re.I):
            return nota
    return raiz / "Perfil.md"


def lembrar(texto: str, onde: str = "") -> Lembranca | None:
    """Guarda uma lembrança. `onde`: "", ideias, tarefas ou diario. None se já existia."""
    texto = re.sub(r"\s+", " ", texto).strip(" .,;:-")
    if not texto:
        raise ValueError("vazia")
    if SENSIVEL.search(texto):
        raise PermissionError("sensível")
    texto = texto[0].upper() + texto[1:]
    with _trava:
        raiz = preparar()
        nota = {"ideias": raiz / "Ideias.md", "tarefas": raiz / "Tarefas.md",
                "diario": raiz / "Diário" / f"{date.today():%Y-%m-%d}.md"}.get(onde) or _destino(texto)
        if any(simples(Lembranca(nota, l).texto) == simples(texto) for l in _linhas(nota)):
            return None
        linha = f"- {'[ ] ' if onde == 'tarefas' else ''}{_ligar(texto, nota)} ({date.today():%Y-%m-%d})"
        antes = nota.read_text(encoding="utf-8") if nota.exists() else _cabecalho(nota)
        _gravar(nota, antes.rstrip("\n") + ("\n" if _linhas(nota) else "\n\n") + linha + "\n")
    return Lembranca(nota, linha)


def _trocar(l: Lembranca, nova: str | None) -> bool:
    linhas = l.nota.read_text(encoding="utf-8").split("\n")
    limpas = [x.rstrip("\r") for x in linhas]
    if l.linha not in limpas:
        return False  # mudou no Obsidian nesse meio-tempo
    i = limpas.index(l.linha)
    linhas[i:i + 1] = [] if nova is None else [nova]
    _gravar(l.nota, "\n".join(linhas))
    return True


def corrigir(l: Lembranca, texto: str) -> bool:
    texto = re.sub(r"\s+", " ", texto).strip()
    if not texto:
        return False
    if SENSIVEL.search(texto):
        raise PermissionError("sensível")
    inicio = re.match(r"\s*[-*+]\s+(\[.\]\s+)?", l.linha).group()
    with _trava:
        return _trocar(l, f"{inicio}{_ligar(texto, l.nota)} ({date.today():%Y-%m-%d})")


def esquecer(l: Lembranca) -> bool:
    """Tira da memória e guarda em Arquivo/Esquecidas.md."""
    with _trava:
        morto = cofre() / ARQUIVO_MORTO / "Esquecidas.md"
        antes = morto.read_text(encoding="utf-8") if morto.exists() else "# Esquecidas\n\nO Jarvis não usa estas linhas.\n\n"
        if l.linha not in [x.rstrip("\r") for x in l.nota.read_text(encoding="utf-8").split("\n")]:
            return False
        _gravar(morto, f"{antes.rstrip()}\n- {l.assunto}: {l.texto} (esquecida em {date.today():%Y-%m-%d})\n")
        return _trocar(l, None)


def tarefas() -> list[Lembranca]:
    nota = cofre() / "Tarefas.md"
    return [Lembranca(nota, l) for l in _linhas(nota) if re.match(r"\s*[-*+]\s+\[ \]", l)]


def concluir(l: Lembranca) -> bool:
    with _trava:
        return _trocar(l, l.linha.replace("[ ]", "[x]", 1))


# ---------- Obsidian ----------
def obsidian_instalado() -> bool:
    import winreg

    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"obsidian\shell\open\command"))
        return True
    except OSError:
        return False


def abrir_cofre() -> None:
    """Abre no Obsidian se o cofre já for conhecido por ele; senão, no Explorador."""
    from urllib.parse import quote

    pasta = preparar()
    if obsidian_instalado() and (pasta / ".obsidian").exists():
        os.startfile("obsidian://open?path=" + quote(str(pasta / "Início.md"), safe=""))
    else:
        os.startfile(pasta)
