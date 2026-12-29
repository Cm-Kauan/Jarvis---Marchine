"""Conversas guardadas, se a pessoa ligar essa opção. Ficam no cofre, em Conversas/, um arquivo por dia.

Cada conversa é um bloco Markdown com os assuntos em [[links]]. Elas alimentam o cérebro
e a busca da pessoa, mas não entram no que o modelo recebe: só as lembranças entram.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import memoria
from textos import simples

PASTA = "Conversas"
# Assunto fixo de cada ferramenta; o resto sai das palavras da pergunta.
DA_FERRAMENTA = {"previsao_do_tempo": "Clima", "cotacao": "Cotações", "volume": "Computador", "computador": "Computador",
                 "abrir": "Aplicativos", "fechar": "Aplicativos", "musica": "Música", "procurar_arquivos": "Meus arquivos",
                 "abrir_arquivo": "Meus arquivos", "anotar_tarefa": "Tarefas", "ver_tarefas": "Tarefas", "concluir_tarefa": "Tarefas",
                 "anotar_ideia": "Ideias", "onde_estou": "Localização", "definir_cidade": "Localização"}
SEM_ASSUNTO = {"ver_tela", "olhar_tela", "ver_agenda", "marcar_na_agenda", "gravar_na_agenda", "resumo_do_dia", "bate_papo", "repetir", "data_e_hora", "abrir_memoria", "abrir_cerebro", "esquecer", "lembrar",
               "enviar_mensagem", "mandar", "responder_mensagem", "sugerir_resposta", "ler_mensagens", "salvar_contato"}
PARADAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para pra pro com sem sobre entre ate e ou mas se
que qual quais quem quando onde como quanto quanta quantos quantas porque eu voce ele ela eles elas nos me te lhe meu minha meus minhas
seu sua seus suas isso isto esse essa este esta aquele aquela ser foi era sao esta estao estou tem tinha ter ha vai vou pode poderia
quero queria preciso fazer faz faca fala falar diz dizer conta contar explique explica explicar frase frases favor jarvis hey oi ola bom boa
dia tarde noite hoje amanha ontem agora sim nao mais menos muito muita pouco bem mal ainda tambem ja so mesmo coisa coisas tudo nada
algum alguma melhor pior maior menor ideia lembra lembrar saber sabe gosto acha pesquisa pesquise pesquisar internet claude pergunta pergunte
sugere sugira sugestao mostra mostre qualquer outro outra depois antes certo legal obrigado obrigada tchau curta curto longa longo resumo resuma
ficou fica custa atual primeiro primeira ultimo ultima nome tipo exemplo vezes cada durante existe existem""".split())


@dataclass(frozen=True)
class Conversa:
    arquivo: Path
    bloco: str  # como está no arquivo

    @property
    def quando(self) -> str:
        hora = re.match(r"## (\d\d:\d\d)", self.bloco)
        return f"{self.arquivo.stem} {hora.group(1) if hora else ''}".strip()

    def _parte(self, nome: str) -> str:
        achado = re.search(rf"^\*\*{nome}:\*\* (.*)$", self.bloco, re.M)
        return achado.group(1).strip() if achado else ""

    @property
    def pergunta(self) -> str:
        return self._parte("Você")

    @property
    def resposta(self) -> str:
        return self._parte("Jarvis")

    @property
    def assuntos(self) -> list[str]:
        linha = re.search(r"^Assuntos: (.*)$", self.bloco, re.M)
        return re.findall(r"\[\[([^\]|]+)", linha.group(1)) if linha else []


def assuntos(texto: str, ferramenta: str = "") -> list[str]:
    """Até três assuntos: pessoas e projetos conhecidos, o tema da ferramenta e as palavras principais."""
    if ferramenta in SEM_ASSUNTO:
        return []
    achados = [n.stem for n in memoria.notas() if n.parent.name in ("Pessoas", "Projetos")
               and re.search(rf"\b{re.escape(simples(n.stem))}\b", simples(texto))]
    if ferramenta in DA_FERRAMENTA:
        return [*achados, DA_FERRAMENTA[ferramenta]][:3]
    ditos = " ".join(achados).lower()
    grupo: list[str] = []

    def fechar() -> None:
        if grupo:
            nome = memoria._nome_de_arquivo(" ".join(grupo))
            if nome.lower() not in ditos:
                achados.append(nome[0].upper() + nome[1:])
            grupo.clear()

    for palavra in re.findall(r"[\wÀ-ÿ-]+|[.,;:!?]", texto):
        nome_proprio = palavra[:1].isupper()
        if simples(palavra) in PARADAS or len(palavra) < (3 if nome_proprio else 4) or not palavra[0].isalpha():
            fechar()
            continue
        if grupo and not (nome_proprio and grupo[-1][:1].isupper()):  # só nomes próprios andam juntos
            fechar()
        grupo.append(palavra)
    fechar()
    # Nomes próprios primeiro; entre os comuns, os mais longos dizem mais.
    comuns = sorted((a for a in achados if a not in texto), key=len, reverse=True)
    return list(dict.fromkeys([a for a in achados if a in texto] + comuns))[:3]


def guardar(pergunta: str, resposta: str, ferramenta: str = "", agora: datetime | None = None) -> bool:
    """Falso se não guardou, por parecer dado sensível."""
    limpar = lambda t: re.sub(r"\s+", " ", t).strip().replace("[[", "[").replace("]]", "]")  # noqa: E731
    pergunta, resposta = limpar(pergunta), limpar(resposta)
    if not pergunta or memoria.SENSIVEL.search(pergunta) or memoria.SENSIVEL.search(resposta):
        return False
    if ferramenta in ("procurar_arquivos", "abrir_arquivo"):
        resposta = "(resposta tirada dos seus arquivos, não guardada)"
    agora = agora or datetime.now()
    temas = assuntos(pergunta, ferramenta)
    bloco = f"## {agora:%H:%M}\n**Você:** {pergunta}\n**Jarvis:** {resposta or 'Feito.'}\n"
    if temas:
        bloco += "Assuntos: " + ", ".join(f"[[{t}]]" for t in temas) + "\n"
    with memoria._trava:
        arquivo = memoria.preparar() / PASTA / f"{agora:%Y-%m-%d}.md"
        antes = arquivo.read_text(encoding="utf-8") if arquivo.exists() else f"---\ntipo: conversas\n---\n# Conversas de {agora:%d/%m/%Y}\n"
        memoria._gravar(arquivo, f"{antes.rstrip()}\n\n{bloco}")
    return True


def todas(maximo: int = 0) -> list[Conversa]:
    """Da mais antiga para a mais nova; `maximo` fica com as mais novas."""
    achadas: list[Conversa] = []
    for arquivo in sorted((memoria.cofre() / PASTA).glob("*.md"), reverse=True):
        try:
            texto = arquivo.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        except OSError:
            continue
        blocos = [b.rstrip() for b in re.split(r"^(?=## \d\d:\d\d)", texto, flags=re.M)[1:]]
        achadas = [Conversa(arquivo, b) for b in blocos] + achadas
        if maximo and len(achadas) >= maximo:
            return achadas[-maximo:]
    return achadas


def apagar(c: Conversa) -> bool:
    """Apaga de verdade: conversa não vai para o Arquivo."""
    with memoria._trava:
        texto = c.arquivo.read_text(encoding="utf-8").replace("\r\n", "\n")
        if c.bloco not in texto:
            return False
        resto = texto.replace(c.bloco, "", 1)
        if re.search(r"^## \d\d:\d\d", resto, re.M):
            memoria._gravar(c.arquivo, re.sub(r"\n{3,}", "\n\n", resto).rstrip() + "\n")
        else:
            c.arquivo.unlink()
    return True
