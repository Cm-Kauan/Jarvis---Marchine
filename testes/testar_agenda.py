"""Google Agenda e resumo do dia, com o Claude e a internet simulados. Não lê nem marca nada de verdade."""
import json
import time
from datetime import date, datetime, timedelta

from apoio import confere, fim, prefs

import agenda
import assistente
import ferramentas as f
import lembretes

prefs.update(claude=False, conversas=False, agenda=True, resumo_do_dia=False, cidade="Santos", internet=True, memoria=False)
hoje, amanha = date.today(), date.today() + timedelta(1)


def saida(ferramenta, pedido, resposta, erro=False):
    nome = agenda._PREFIXO + ferramenta
    return "\n".join(json.dumps(x) for x in (
        {"type": "system"}, {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": nome, "input": pedido}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "is_error": erro, "content": resposta if isinstance(resposta, str) else json.dumps(resposta)}]}},
        {"type": "result", "result": "ok"}))


def erro_de(funcao, *a):
    try:
        funcao(*a)
    except agenda.ErroAgenda as erro:
        return str(erro)
    return ""


L = agenda._PREFIXO + "list_events"
confere("lê o pedido e a resposta", agenda._ler_saida(saida("list_events", {"a": 1}, {"events": []}), L), ({"a": 1}, {"events": []}))
confere("erro da agenda", "recusou" in erro_de(agenda._ler_saida, saida("list_events", {}, "x", True), L))
confere("resposta estranha não vira agenda vazia", "Não entendi" in erro_de(agenda._ler_saida, saida("list_events", {}, "oi"), L))
confere("sem conexão explica", "Conectores" in erro_de(agenda._ler_saida, '{"type":"result","result":"no tool"}', L))

chamadas, respostas = [], {}


def chamar(ferramenta, dados):
    chamadas.append((ferramenta, dados))
    return respostas.get("pedido", dados), respostas.get(ferramenta, {"accessRole": "owner"})


agenda._chamar = chamar
respostas["list_events"] = {"events": [
    {"summary": "Reunião", "start": {"dateTime": f"{amanha}T15:00:00"}}, {"summary": "Feriado", "start": {"date": str(amanha)}},
    {"summary": "Dentista", "start": {"dateTime": f"{amanha}T09:30:00"}}, {"summary": "Cancelado", "status": "cancelled", "start": {"date": str(amanha)}}]}
confere("ordena e ignora cancelados", agenda.dizer(agenda.eventos(amanha)), "Feriado; 09:30, Dentista; 15:00, Reunião")
agenda.eventos(amanha)
confere("não pergunta de novo em seguida", len(chamadas), 1)
respostas["pedido"] = {"startTime": "2020-01-01T00:00:00"}
confere("dia trocado é recusado", "outro dia" in erro_de(agenda.eventos, hoje))
respostas.pop("pedido")
respostas["list_events"] = {"events": [{"summary": "X", "start": 5}]}
confere("horário estranho é recusado", "Não entendi" in erro_de(agenda.eventos, hoje))
respostas["list_events"] = {"accessRole": "owner"}
confere("agenda vazia", agenda.eventos(hoje), [])


def pedido(frase):
    p = f.entender_pedidos(frase)
    return p[0][0].__name__ if p else None


for frase, certo in (
        ("o que eu tenho amanhã?", "ver_agenda"), ("o que tem na minha agenda hoje?", "ver_agenda"), ("tenho algum compromisso na sexta?", "ver_agenda"), ("minha agenda", "ver_agenda"),
        ("o que eu tenho que fazer hoje?", "ver_tarefas"), ("marca dentista na quinta às 15h", "marcar_na_agenda"), ("agenda uma reunião com a Ana amanhã às 10", "marcar_na_agenda"),
        ("coloca na minha agenda academia hoje às 19h", "marcar_na_agenda"), ("marca um alarme para as 7", "criar_lembrete"), ("coloca uma música", None), ("resumo do dia", "resumo_do_dia"), ("como vai ser meu dia?", "resumo_do_dia")):
    achado = pedido(frase)
    confere(f"frase: {frase}", achado == certo if certo else achado not in ("marcar_na_agenda", "ver_agenda"), True)

a = assistente.Assistente(lambda *x: None, lambda v: None)
a.pref = dict(prefs)
a._gerar = lambda *x, **k: {"content": "MODELO"}
chamadas.clear()
confere("mostra antes de marcar", a.perguntar("marca dentista amanhã às 15h"), "“Dentista”, amanhã, das 15:00 às 16:00. Posso marcar na sua agenda?")
confere("nada marcado sem o sim", chamadas, [])
confere("com o não, não marca", (a.perguntar("não"), chamadas), ("Tudo bem, não marquei.", []))
a.perguntar("marca dentista amanhã às 15h")
confere("com o sim, marca", a.perguntar("sim"), "Pronto, está na sua agenda.")
confere("com os dados mostrados", chamadas, [("create_event", {"summary": "Dentista", "startTime": f"{amanha}T15:00:00", "endTime": f"{amanha}T16:00:00"})])
respostas["pedido"] = {"summary": "outro"}
a.perguntar("marca prova amanhã")
confere("se saiu diferente, avisa", "diferente" in a.perguntar("sim"))
respostas.pop("pedido")
prefs.update(agenda=False)
confere("desligada, não acessa", "desligado" in a.perguntar("o que eu tenho amanhã?"))

# ---------- resumo ----------
prefs.update(agenda=True, resumo_do_dia=True, ultimo_resumo="")
f.previsao_do_tempo = lambda: ("fala", "Agora em Santos faz 25 graus. Fonte: Open-Meteo.")
f.cotacao = lambda: ("fala", "O dólar está em R$ 5,00 (cotação de hoje às 9h). Fonte: AwesomeAPI.")
daqui = datetime.now().replace(hour=23, minute=59)
lembretes.criar("ligar pra Ana", daqui)
texto = a.perguntar("bom dia")
confere("primeiro bom dia traz tudo", [p for p in ("25 graus", "agenda está livre", "ligar pra Ana", "R$ 5,00", "Fontes: Open-Meteo e AwesomeAPI.") if p not in texto], [])
import preferencias  # noqa: E402

confere("guarda que já falou", preferencias.ler()["ultimo_resumo"], str(hoje))
confere("o segundo é só um bom dia", "graus" in a.perguntar("bom dia"), False)
f.previsao_do_tempo = lambda: 1 / 0
antes = time.monotonic()
confere("o que falha é dito e o resto continua", all(p in a.perguntar("resumo do dia") for p in ("Não consegui ver o clima", "R$ 5,00")) and time.monotonic() - antes < 5)
fim()
