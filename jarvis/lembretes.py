"""Alarmes, timers e lembretes com hora. Ficam em um arquivo deste computador e não usam a internet."""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

import preferencias
from textos import simples

MAXIMO = 200
SEMANA = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
_NUMEROS = {p: n for n, grupo in enumerate(("zero", "um uma", "dois duas", "tres três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze",
                                            "quatorze catorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove", "vinte")) for p in grupo.split()}
_NUMEROS |= {"trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60, "noventa": 90}
_N = rf"(?:\d+(?!\d)|(?:{'|'.join(sorted(_NUMEROS, key=len, reverse=True))})(?: e (?:um|uma|dois|duas|tr[eê]s|quatro|cinco|seis|sete|oito|nove))?\b)"
_UNIDADES = {"seg": 1, "min": 60, "h": 3600, "dia": 86400, "sem": 604800}
_UNIDADE = r"(segundos?|minutos?|min|horas?|h|dias?|semanas?)\b"
_DURACAO = re.compile(rf"(?:(meia hora)|({_N})\s*{_UNIDADE}(?: e (?:(mei[ao])\b|({_N})\s*(?:minutos?|min|segundos?)?\b))?)", re.I)
_DAQUI = re.compile(rf"\b(?:em|daqui a|daqui|dentro de|depois de)\s+(?:uns\s+|umas\s+)?{_DURACAO.pattern}", re.I)
_RELOGIO = re.compile(
    rf"(?:\b(?:para |pra |por volta d)?(?:[àa]s|[àa]|as|ao)\s+|\bpras\s+|\bpelas\s+)(?:(meio[- ]dia|meia[- ]noite)|({_N}))(?:\s*(?:h(?:oras?)?|:)(?![a-z])\s*(\d{{2}})?\b)?(?:\s*(?:e|:)\s*(meia|{_N})(?:\s*minutos)?)?(\s*(?:da|de|do) (?:manh[ãa]|tarde|noite|madrugada))?", re.I)
_SOLTA = re.compile(r"\s*(?:$|[,.;:!?]|(?:hoje|amanh[ãa]|depois|todos?|toda|para|pra|que|de|do|da|em|no|na|e|me|eu|por)\b)", re.I)  # "as 7 pessoas" não é hora
_DIA = re.compile(r"\b(?:para |pra |de )?(?:(depois de amanh[ãa])|(amanh[ãa])|(hoje)|(?:n?[ao]s? |n?es[st][ae] |pr[óo]xim[ao] )*(segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)(?:[- ]feira)?(?: que vem)?|(?:no )?dia (\d{1,2})\b)", re.I)
_REPETE = re.compile(r"\b(?:(todos os dias|todo (?:santo )?dia|diariamente)|(de segunda a sexta|(?:em |nos )?dias [úu]teis|(?:nos )?dias de semana)|(?:tod[ao]s?(?: as| os)?) (segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)s?(?:[- ]feiras?)?)", re.I)


@dataclass
class Lembrete:
    texto: str
    quando: str  # data e hora, em ISO
    tipo: str = "lembrete"  # lembrete, timer ou alarme
    repete: str = ""  # "", "dia", "uteis" ou "0" a "6", de segunda a domingo
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    @property
    def hora(self) -> datetime:
        return datetime.fromisoformat(self.quando)


# ---------- entender ----------
def _numero(t: str) -> int:
    t = t.lower().strip()
    return int(t) if t.isdigit() else sum(_NUMEROS.get(p, 0) for p in t.split(" e "))


def _segundos(m: re.Match, i: int = 1) -> int:
    meia_hora, n, unidade, meia, mais = m.group(i, i + 1, i + 2, i + 3, i + 4)
    if meia_hora:
        return 1800
    base = next(v for k, v in _UNIDADES.items() if unidade.lower().startswith(k))
    return _numero(n) * base + (base // 2 if meia else _numero(mais) * max(1, base // 60) if mais else 0)


def duracao(texto: str) -> tuple[int, str]:
    """(segundos, o que sobrou) para "10 minutos do bolo"; 0 se não há duração."""
    m = _DURACAO.search(texto)
    return (_segundos(m), _limpo(texto[:m.start()] + " " + texto[m.end():])) if m else (0, texto)


def _limpo(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip(" ,.;:!?")
    antes = None
    while antes != t:
        antes, t = t, re.sub(r"^(?:de|que|para|pra|eu|do|da|e|por favor)\s+|\s+(?:de|que|para|pra|e|por favor)$", "", t, flags=re.I).strip(" ,.;:!?")
    return "" if simples(t) in ("de", "que", "para", "pra", "e", "eu", "por favor", "isso") else t


def _achar_hora(texto: str) -> re.Match | None:
    return next((m for m in _RELOGIO.finditer(texto) if m.group(1) or m.group(4) or m.group(5) or re.search(r"\dh|[\s\d]h(?:oras?)?\b|:", m.group(0), re.I)
                 or _SOLTA.match(texto, m.end())), None)


def tem_hora(texto: str) -> bool:
    return _achar_hora(texto) is not None or bool(_DAQUI.search(texto))


def entender(texto: str, agora: datetime | None = None, manha: bool = False) -> tuple[datetime | None, str, str]:
    """(quando, o que sobrou da frase, repetição). `manha`: hora solta é a próxima, sem virar tarde (despertador)."""
    agora = agora or datetime.now()
    repete = ""
    if m := _REPETE.search(texto):
        repete = "dia" if m.group(1) else "uteis" if m.group(2) else str(SEMANA.index(simples(m.group(3))))
        texto = texto[:m.start()] + " " + texto[m.end():]
    if not repete and (m := _DAQUI.search(texto)):
        return agora + timedelta(seconds=_segundos(m)), _limpo(texto[:m.start()] + " " + texto[m.end():]), ""
    relogio = _achar_hora(texto)
    hora = minuto = None
    if relogio:
        nome, h, depois, mais, periodo = relogio.groups()
        hora = {"dia": 12, "noite": 0}[re.split(r"[- ]", nome.lower())[-1]] if nome else _numero(h)
        minuto = int(depois) if depois else 30 if (mais or "").lower() == "meia" else _numero(mais) if mais else 0
        p = simples(periodo or "")
        if re.search(r"tarde|noite", p) and hora < 12:
            hora += 12
        if hora > 23 or minuto > 59:
            relogio = hora = None
        else:
            texto = texto[:relogio.start()] + " " + texto[relogio.end():]
    dia = _DIA.search(texto)
    if hora is None and not (dia and not dia.group(3)) and not repete:  # "hoje", sem hora, é só uma tarefa
        return None, texto, ""
    data = agora.date()
    if dia:
        depois_de_amanha, amanha, _, semana, numero = dia.groups()
        if depois_de_amanha or amanha:
            data += timedelta(2 if depois_de_amanha else 1)
        elif semana:
            data += timedelta((SEMANA.index(simples(semana)) - data.weekday()) % 7 or 7)
        elif numero:
            for _ in range(62):
                if data.day == int(numero):
                    break
                data += timedelta(1)
            else:
                return None, texto, ""
        texto = texto[:dia.start()] + " " + texto[dia.end():]
    quando = datetime(data.year, data.month, data.day, 9 if hora is None else hora, minuto or 0)
    if quando <= agora and not (dia and not dia.group(3)):
        tarde = quando + timedelta(hours=12)
        quando = tarde if hora and hora < 12 and not manha and not repete and not (relogio and relogio.group(5)) and tarde > agora else quando + timedelta(1)
    if repete and repete != "dia":
        while not _vale(repete, quando):
            quando += timedelta(1)
    return quando, _limpo(texto), repete


def _vale(repete: str, dia: datetime) -> bool:
    return repete == "dia" or (repete == "uteis" and dia.weekday() < 5) or repete == str(dia.weekday())


def dizer_quando(quando: datetime, agora: datetime | None = None) -> str:
    agora = agora or datetime.now()
    falta = (quando.date() - agora.date()).days
    if 0 < (quando - agora).total_seconds() < 90 * 60 and falta <= 1:
        return f"às {quando:%H:%M}"
    nomes = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
    dia = {0: "hoje", 1: "amanhã"}.get(falta, f"{nomes[quando.weekday()]}, dia {quando.day}" if 0 < falta < 7 else f"dia {quando:%d/%m}")
    return f"{dia} às {quando:%H:%M}"


def dizer_repeticao(repete: str) -> str:
    if repete in ("", "dia", "uteis"):
        return {"": "", "dia": ", todos os dias", "uteis": ", de segunda a sexta"}[repete]
    return f", toda semana, {('segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo')[int(repete)]}"


# ---------- guardar ----------
_trava = threading.RLock()
_lista: list[Lembrete] | None = None


def _arquivo():
    return preferencias.DADOS / "lembretes.json"


def todos() -> list[Lembrete]:
    global _lista
    with _trava:
        if _lista is None:
            try:
                _lista = [Lembrete(**x) for x in json.loads(_arquivo().read_text(encoding="utf-8"))]
            except (OSError, ValueError, TypeError):
                _lista = []
        return sorted(_lista, key=lambda l: l.quando)


def _guardar(lista: list[Lembrete]) -> None:
    global _lista
    preferencias.DADOS.mkdir(parents=True, exist_ok=True)
    temporario = _arquivo().with_suffix(".tmp")
    temporario.write_text(json.dumps([asdict(l) for l in lista], ensure_ascii=False, indent=1), encoding="utf-8")
    temporario.replace(_arquivo())
    _lista = lista


def criar(texto: str, quando: datetime, tipo: str = "lembrete", repete: str = "") -> Lembrete:
    with _trava:
        if len(todos()) >= MAXIMO:
            raise OverflowError
        novo = Lembrete(texto, quando.isoformat(timespec="seconds"), tipo, repete)
        _guardar([*todos(), novo])
        return novo


def cancelar(quais: list[Lembrete]) -> None:
    ids = {l.id for l in quais}
    with _trava:
        _guardar([l for l in todos() if l.id not in ids])


def vencidos(agora: datetime | None = None) -> list[Lembrete]:
    """Os que chegaram na hora. Os que se repetem já ficam marcados para a próxima vez."""
    agora = agora or datetime.now()
    with _trava:
        chegou = [l for l in todos() if l.hora <= agora]
        if chegou:
            ficam = [l for l in todos() if l.hora > agora]
            for l in chegou:
                if l.repete:
                    proxima = l.hora + timedelta(1)
                    while proxima <= agora or not _vale(l.repete, proxima):
                        proxima += timedelta(1)
                    ficam.append(Lembrete(l.texto, proxima.isoformat(timespec="seconds"), l.tipo, l.repete, l.id))
            _guardar(ficam)
        return chegou


class Vigia(threading.Thread):
    """Chama `ao_chegar(lembrete)` na hora. Se o computador estava desligado ou dormindo, avisa assim que voltar."""

    def __init__(self, ao_chegar) -> None:
        super().__init__(name="lembretes", daemon=True)
        self.ao_chegar = ao_chegar

    def run(self) -> None:
        while True:
            try:
                for l in vencidos():
                    self.ao_chegar(l)
            except Exception as erro:  # sem gravar, ele tocaria de novo a cada segundo
                print("Lembretes:", type(erro).__name__)
                time.sleep(30)
            time.sleep(0.5)
