"""Interpretação das frases, só com texto: nada aqui executa ações nem usa a internet."""

from __future__ import annotations

import difflib
import re
from datetime import date, timedelta

from textos import simples

ABREVIACOES = {"agr": "agora", "hj": "hoje", "amnh": "amanha", "vc": "voce", "q": "que", "oq": "o que", "pq": "por que", "ta": "esta", "tao": "estao",
               "pra": "para", "pro": "para o", "eh": "e", "qto": "quanto", "qnt": "quanto", "qnto": "quanto", "msm": "mesmo", "mt": "muito", "mto": "muito"}
# Só palavras longas e sem vizinhas comuns: corrigir demais também é entender errado.
CORRIGIVEIS = ("temperatura", "computador", "previsao", "cotacao", "pesquisa", "internet")
_CERTAS = {"previsto", "previstos", "prevista"}

_ANTES = re.compile(
    r"^(?:(?:oi|ola|opa|e ai|bom dia|boa tarde|boa noite) (?:jarvis )?(?=\w+ \w)|(?:hey|ei|oi|ola|rei|ok|opa|olha|entao) (?=jarvis\b)|jarvis |por favor |(?:voce )?(?:pode|poderia|consegue|podia) (?:me )?|(?:da|daria|tem como) (?:para )?(?:voce )?(?=\w+r\b)"
    r"|(?:eu )?(?:quero|queria|preciso|gostaria) que (?:voce )?|(?:eu )?(?:quero|queria|preciso|gostaria de) (?:saber |(?=(?:abrir|fechar|ouvir|pesquisar|aumentar|abaixar|diminuir|desligar|reiniciar|pausar) ))|(?:me )?(?:diz|diga|fala|fale|informa|informe|conta|conte) (?:ai )?"
    r"(?=(?:que|qual|quais|quem|quanto|quantos|quantas|quando|onde|como|o|a|as|se|sobre as noticias) )|(?:voce )?(?:sabe|sabe me dizer|sabe dizer|lembra) "
    r"(?=(?:que horas|que dia|qual|quem|quanto|quando|onde|se)\b)|me |ai |se (?=vai |esta ))")
_DEPOIS = re.compile(r" (?:por favor|por gentileza|pf|pfv|para mim|ai|(?<! o )jarvis|obrigad[oa]|valeu|ne)$")


def preparar(texto: str) -> str:
    """Sem acentos, abreviações, cortesias e pequenos erros de digitação."""
    texto = re.sub(r"\b([Ee]m|[Nn]o|[Dd]o) Pará\b", r"\1 Belém PA", texto)  # sem o acento viraria "para"
    t = re.sub(r"\.(?!\w)|(?<!\w)\.", " ", simples(texto))  # o ponto fica dentro de "github.com" e "1.500"
    saida = []
    for p in t.split():
        p = ABREVIACOES.get(p, p)
        if len(p) > 5 and p not in _CERTAS and not any(p.startswith(c) or c.startswith(p) for c in CORRIGIVEIS):
            p = next(iter(difflib.get_close_matches(p, CORRIGIVEIS, 1, 0.86)), p)
        saida.append(p)
    t = " ".join(saida)
    t = re.sub(r"^(\w+[aei]) ai (?=[oa]s? )", r"\1 ", t)  # "abre aí o Steam"
    while (novo := _DEPOIS.sub("", _ANTES.sub("", t))) != t:
        t = novo
    return t


# ---------- tempo ----------
SEMANA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
_DIAS = (
    (r"(?:para |de )?depois de amanha", "depois de amanha"), (r"(?:para |de )?amanha", "amanha"), (r"(?:de )?ontem", "ontem"),
    (r"(?:para |n?es[st]e |no |do |o )*(?:fim|final) de semana", "fim de semana"),
    (rf"(?:para |n?es[st]a |na |no |da |de |a |o |proxim[ao] )*({'|'.join(SEMANA)})(?: feira)?(?: que vem)?(?! de \w)", None),
    (r"(?:para |n?es[st]a |na |da |de |a |proxima )*semana(?: toda| inteira| que vem)?|(?:para |n?os )*proximos dias", "semana"),
    (r"(?:para o |no |do )?(?:proximo )?feriado", "feriado"), (r"(?:para o |no |do )?dia (\d{1,2})(?: de \w+)?", None), (r"(?:para |de )?hoje", "hoje"),
)
_PERIODO = r"\b(?:(?:a|de|da|na|pela|durante a|es[st]a) )?(?:parte da )?(?:noite|tarde|manha|madrugada)\b"
_AQUI = (r"\b(?:(?:em |n)?(?:o|es[st]e) (?:exato )?(?:momento|instante)|agora(?: mesmo)?|atualmente|por aqui|aqui(?: perto| fora)?|la fora|(?:em|n[ao]|d[ao]|para) (?:a |o )?(?:minha|meu) "
         r"(?:cidade|regiao|casa|rua|bairro|localizacao)|em casa|n[ao] (?:cidade|regiao|rua|bairro|local)$|onde (?:eu )?(?:estou|moro))\b")
_QUALIFICA = r"\b(?:(?:em|n[ao]|d[ao]|para [ao]) )?(?:(?:zona|regiao) (?:sul|norte|leste|oeste|central)|regiao|bairro|cidade|municipio|distrito|estado) (?:de|do|da)\b"
_FENOMENO = r"(?:guarda chuva|previsao do tempo|previsao|clima|temperatura|quantos graus|chover|chovendo|chove|chuva|nevar|esfriar|esquentar)"
_PERGUNTA_TEMPO = re.compile(
    r"\bclima\b|\bprevisao\b|\btemperatura(?: (?:de|em|no|na|hoje|agora|atual|maxima|minima|aqui|la|amanha|para)\b|$)|\b(?:vai|esta|deve|sera|pode|ira) (?:chover|chovendo|nevar|esfriar|esquentar)\b"
    r"|^(?:sera que |quando )?chove(?:ra)?\b|\bparar de chover\b|^chuva(?: (?:hoje|amanha|agora|em|no|na)\b|$)|\b(?:vai|tem|chance de|previsao de|risco de) (?:ter )?chuva\b|^(?:sera que )?(?:esta|vai (?:fazer|estar)|faz|fazendo) (?:muito )?(?:frio|calor|sol|quente|nublado)\b"
    r"|\b(?:preciso|precisa|levo|levar|pegar?) (?:de |o |um )?guarda chuva\b|\bquantos graus(?: (?:esta|faz|fazendo|vai|em|no|na|hoje|agora|amanha|la)\b|$)"
    r"|\bcomo (?:e que )?(?:esta|vai estar|fica|vai ficar|sera|vai ser) o tempo\b|^(?:o )?tempo(?: (?:hoje|amanha|agora|em .+))?$")
_NAO_E_TEMPO = re.compile(
    r"\b(?:o que e|significa|por que|historia|estava|foi|era|tropical|subtropical|temperado|desertico|equatorial|arido|organizacional|politico|economico|tenso|pesado|ideal"
    r"|marte|venus|jupiter|saturno|urano|netuno|mercurio|lua|(?:d[oe]|no) sol|corpo|forno|processador|cpu|gpu|agua|media|aquecimento|mudanca|mudancas)\b"
    r"|\bprevisao (?:d[aeo]s? )(?!tempo\b|chuva\b|hoje\b|amanha\b|depois\b|semana\b|fim\b|final\b|proxim|segunda\b|terca\b|quarta\b|quinta\b|sexta\b|sabado\b|domingo\b|dia\b|temperatura\b)")
_SOBRAS = set("como qual quais e o a os as esta estao vai vao estar ficar fica ser sera ira deve pode faz fazer fazendo frio calor sol quente nublado que muito pouco tempo preciso precisa "
              "levo levar pegar um uma ter tem chance risco maxima minima atual previsao de do da em no na nos nas para por eu quero ver saber ao la mesmo grau graus agora quando parar parte".split())
_VAGOS = {"momento", "casa", "cidade", "regiao", "local", "rua", "bairro", "minha cidade", "minha regiao", "minha casa", "minha localizacao", "cidade atual", "local atual", "instante"}


def dia_pedido(t: str) -> tuple[str, str]:
    """(dia, frase sem ele). Sem dia dito, vale hoje."""
    for padrao, nome in _DIAS:
        if m := re.search(rf"\b(?:{padrao})\b", t):
            dia = nome or (f"dia {m.group(1)}" if m.group(1).isdigit() else m.group(1))
            return dia, re.sub(r"\s+", " ", t[:m.start()] + t[m.end():]).strip()
    return "", t


def lugar(t: str) -> str:
    """O que sobra de uma frase sobre o tempo quando saem os dias, os períodos e as palavras comuns."""
    t = re.sub(_AQUI, " ", re.sub(_PERIODO, " ", t))
    t = re.sub(_QUALIFICA, " em ", re.sub(r"\s+", " ", t).strip())
    achado = ""
    for parte in re.split(rf"\b{_FENOMENO}\b", t):
        p = parte.split()
        while p and p[0] in _SOBRAS:
            p.pop(0)
        while p and p[-1] in _SOBRAS:
            p.pop()
        achado = " ".join(p) or achado
    return "" if achado in _VAGOS else re.sub(r" em ", ", ", achado)


def clima(t: str) -> tuple[str, str] | None:
    """(lugar, dia) se a frase pergunta sobre o tempo. Lugar vazio = onde a pessoa está."""
    if not _PERGUNTA_TEMPO.search(t):
        return None
    dia, resto = dia_pedido(t)
    if _NAO_E_TEMPO.search(re.sub(_PERIODO, "", resto if dia else t)):
        return None
    if not dia and re.match(r"quando\b", t):
        dia = "semana"
    onde = lugar(resto)
    return None if len(onde.split()) > 6 else (onde, dia or "hoje")


# ---------- horas ----------
_HORA = re.compile(r"(?:(?:que|q) horas?(?: (?:sao|e))?|(?:as )?horas?|(?:qual )?(?:e )?a hora(?: certa| atual)?|(?:que|qual)(?: e)?(?: o)? dia(?: da semana| do mes)?(?: (?:e|foi))?|hoje e (?:que dia|dia quanto)"
                   r"|(?:qual )?(?:e )?a data(?: atual)?|dia de hoje|em que dia estamos|data)(?: (?:de )?(?:hoje|agora))*(?: mesmo)?")


def hora(t: str) -> str | None:
    """"" para a hora daqui, o nome do lugar para outro fuso, None se não é isso."""
    if _HORA.fullmatch(t) and t != "que dia":
        return ""
    if m := re.fullmatch(r"(?:que horas?|qual (?:e )?a hora)(?: (?:sao|e|esta))?(?: agora)? (?:em|no|na|la em) (.+?)(?: agora)?", t):
        return re.sub(_QUALIFICA, "", m.group(1)).strip()
    return None


# ---------- datas ----------
_FIXAS = {"natal": (25, 12), "vespera de natal": (24, 12), "ano novo": (1, 1), "reveillon": (31, 12), "tiradentes": (21, 4), "dia do trabalho": (1, 5), "dia do trabalhador": (1, 5),
          "dia dos namorados": (12, 6), "independencia": (7, 9), "dia das criancas": (12, 10), "finados": (2, 11), "proclamacao da republica": (15, 11),
          "consciencia negra": (20, 11), "halloween": (31, 10), "sao joao": (24, 6)}
_DA_PASCOA = {"pascoa": 0, "sexta feira santa": -2, "sexta santa": -2, "carnaval": -47, "quarta feira de cinzas": -46, "corpus christi": 60}
_DATAS = "|".join(sorted([*_FIXAS, *_DA_PASCOA, "dia das maes", "dia dos pais", "depois de amanha", "amanha"], key=len, reverse=True))


_NACIONAIS = ("ano novo", "sexta feira santa", "tiradentes", "dia do trabalho", "independencia", "dia das criancas", "finados", "proclamacao da republica", "consciencia negra", "natal")


def proximo_feriado(hoje: date) -> date:
    return min(data_de(nome, hoje) for nome in _NACIONAIS)


def data_pedida(t: str) -> str | None:
    m = re.fullmatch(rf"(?:(?:quando|(?:em )?que dia(?: da semana| do mes)?|qual (?:e )?a data)(?: (?:e|sera|cai|vai ser|vai cair|d[oae]))*|(?:quantos dias|quanto tempo) (?:faltam?|tem) (?:ate|para)|falta(?:m)? quant\w+ (?:dias |tempo )?(?:ate|para)) "
                     rf"(?:[oa] )?({_DATAS})(?: (?:deste|desse|este|esse) ano)?", t)
    return m.group(1) if m else None


def _pascoa(ano: int) -> date:
    a, b, c = ano % 19, ano // 100, ano % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    n = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * n) // 451
    return date(ano, (h + n - 7 * m + 114) // 31, (h + n - 7 * m + 114) % 31 + 1)


def data_de(nome: str, hoje: date) -> date:
    """A próxima vez que a data acontece, contando hoje."""
    if nome in ("amanha", "depois de amanha"):
        return hoje + timedelta(1 if nome == "amanha" else 2)
    for ano in (hoje.year, hoje.year + 1):
        if nome in _FIXAS:
            quando = date(ano, *_FIXAS[nome][::-1])
        elif nome in _DA_PASCOA:
            quando = _pascoa(ano) + timedelta(_DA_PASCOA[nome])
        else:  # segundo domingo de maio ou de agosto
            primeiro = date(ano, 5 if nome == "dia das maes" else 8, 1)
            quando = primeiro + timedelta((6 - primeiro.weekday()) % 7 + 7)
        if quando >= hoje:
            break
    return quando


# ---------- contas ----------
_SINAIS = (("multiplicado por", "*"), ("dividido por", "/"), ("vezes", "*"), ("mais", "+"), ("menos", "-"), ("x", "*"), ("÷", "/"), ("×", "*"))


def conta(texto: str) -> float | None:
    """Resultado de contas simples, como "15% de 200" e "7 vezes 8 mais 2"; None se não for uma conta."""
    t = re.sub(r"^\W*(?:jarvis\W+)?(?:quanto (?:é|e|eh|da|dá|são|sao|fica)|qual (?:é |e )?o resultado de|calcul[ae]r?)?\s+", "", " " + texto.strip().lower()).rstrip(" ?=.!")
    for nome, sinal in _SINAIS:
        t = re.sub(rf"(?<=[\d%\s]){re.escape(nome)}(?=[\s\d])", sinal, t)
    n = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
    ler = lambda v: float(v.replace(".", "").replace(",", ".")) if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", v) or "," in v else float(v)  # noqa: E731
    if m := re.fullmatch(rf"({n})\s*(?:%|por cento) (?:de|do) ({n})", t):
        return ler(m.group(1)) * ler(m.group(2)) / 100
    if m := re.fullmatch(rf"(?:a |o )?(metade|dobro|triplo|raiz quadrada) (?:de|do) ({n})", t):
        v = ler(m.group(2))
        return {"metade": v / 2, "dobro": v * 2, "triplo": v * 3, "raiz quadrada": v ** .5}[m.group(1)]
    if not re.fullmatch(rf"(?:{n})(?:\s*[-+*/]\s*(?:{n}))+", t):
        return None
    partes = re.findall(rf"{n}|[-+*/]", t)
    termos = [ler(partes[0])]
    for sinal, valor in zip(partes[1::2], map(ler, partes[2::2])):
        if sinal in "*/":  # antes da soma e da subtração
            if sinal == "/" and valor == 0:
                return None
            termos[-1] = termos[-1] * valor if sinal == "*" else termos[-1] / valor
        else:
            termos.append(valor if sinal == "+" else -valor)
    return sum(termos)


# ---------- vários pedidos numa frase ----------
_VERBO = r"(?:abr[aei]r?|fech[ae]r?|aument[ae]r?|abaix[ae]r?|diminu[ai]|paus[ae]r?|pul[ae]r?|toc[ae]r?|minimiz[ae]r?|bloquei[ae]r?|tir[ae]r? (?:um )?print|coloc[ae]r? o volume|coloque o volume)"


def separar(t: str) -> list[str]:
    """"abre o chrome e aumenta o volume" são dois pedidos; "abre o chrome e o discord" também."""
    partes = re.split(rf"(?: e)?(?: depois| tambem| ai)? (?={_VERBO}\b)", t)
    saida = []
    for p in partes:
        if m := re.match(r"((?:abr[aei]|fech[ae])r?) (.+ e [oa] .+)", p):
            saida += [f"{m.group(1)} {alvo}" for alvo in re.split(r" e (?=[oa] )", m.group(2))]
        else:
            saida.append(p)
    return saida


# Coisas do mundo, não do computador: "abre a janela" não é um programa.
DO_MUNDO = re.compile(r"^(?:(?:o|a|os|as|meu|minha|essa|esse) )?(?:um|uma|janela|porta|portao|cortina|geladeira|boca|conta|empresa|mao|olhos?|torneira|garrafa|negocio|loja fisica)\b(?! d[oa] )")
NAO_FAZ = re.compile(
    r"(?:desliga|desligue|liga|ligue|acende|acenda|apaga|apague|hiberna|suspende|deleta|delete|exclui|instala|instale|desinstala|abre|abra|fecha|feche|aumenta|aumente|abaixa|abaixe|diminui) (?!que\b)\w.*"
    r"|(?:manda|mande|envia|envie|escreve|escreva) (?:um |uma |a |o )?(?:mensagem|email|e mail|audio|foto|zap|whatsapp)\b.*")
DESISTIU = re.compile(r"(?:deixa(?: (?:para la|quieto|isso))?|esquece(?: isso)?|cancela(?: isso)?|nada(?: nao)?|nao precisa(?: mais)?|nenhum[a]?|para la|nao sei|agora nao|nao quero(?: mais)?|mudei de ideia|outra hora)")


def desistiu(texto: str) -> bool:
    return bool(DESISTIU.fullmatch(preparar(texto)))
