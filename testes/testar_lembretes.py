"""Alarmes, timers e lembretes: frases, horas, repetição e avisos. Não toca nada."""
from datetime import datetime, timedelta

from apoio import confere, fim, prefs

import lembretes as l

AGORA = datetime(2026, 12, 28, 15, 0)  # segunda-feira, 15h
D = lambda dia, h, m=0: datetime(2026, 12, dia, h, m)  # noqa: E731
for frase, quando, resto, repete in (
        ("em 20 minutos", D(28, 15, 20), "", ""), ("daqui a meia hora de tirar o bolo", D(28, 15, 30), "tirar o bolo", ""), ("daqui a uma hora e meia", D(28, 16, 30), "", ""),
        ("em vinte e cinco minutos para sair", D(28, 15, 25), "sair", ""), ("em 2 horas e 10 minutos", D(28, 17, 10), "", ""), ("daqui a 3 dias de renovar o seguro", D(31, 15), "renovar o seguro", ""),
        ("às 18h de ligar pra Ana", D(28, 18), "ligar pra Ana", ""), ("de ligar pra Ana às 18:30", D(28, 18, 30), "ligar pra Ana", ""), ("às 6 e meia de sair", D(28, 18, 30), "sair", ""),
        ("às 7 da manhã", D(29, 7), "", ""), ("às oito da noite de ver o jogo", D(28, 20), "ver o jogo", ""), ("amanhã às 10 de ir ao médico", D(29, 10), "ir ao médico", ""),
        ("ao meio-dia de almoçar", D(29, 12), "almoçar", ""), ("à meia-noite", D(29, 0), "", ""), ("amanhã de pagar a conta de luz", D(29, 9), "pagar a conta de luz", ""),
        ("na quinta às 15h dentista", D(31, 15), "dentista", ""), ("na segunda às 9 de reunião", datetime(2027, 1, 4, 9), "reunião", ""), ("dia 5 às 14h de pagar", datetime(2027, 1, 5, 14), "pagar", ""),
        ("todo dia às 8 de tomar o remédio", D(29, 8), "tomar o remédio", "dia"), ("todos os dias às 22h", D(28, 22), "", "dia"), ("de segunda a sexta às 7", D(29, 7), "", "uteis"),
        ("toda sexta às 17h de mandar o relatório", datetime(2027, 1, 1, 17), "mandar o relatório", "4"), ("hoje de estudar", None, "hoje de estudar", ""), ("de comprar pão", None, "de comprar pão", ""),
        ("de dar comida a 2 gatos", None, "de dar comida a 2 gatos", ""), ("às 25h", None, "às 25h", "")):
    confere(f"entende: {frase}", l.entender(frase, AGORA), (quando, resto, repete))
confere("despertador: 7 é a próxima manhã", l.entender("às 7", AGORA, manha=True)[0], D(29, 7))
confere("sem ser despertador, 7 é hoje à noite", l.entender("às 7", AGORA)[0], D(28, 19))
for frase, certo in (("10 minutos", (600, "")), ("1 minuto e meio", (90, "")), ("dez minutos do macarrão", (600, "macarrão")), ("45 segundos", (45, "")), ("do bolo", (0, "do bolo"))):
    confere(f"duração: {frase}", l.duracao(frase), certo)
for quando, certo in ((D(28, 15, 20), "às 15:20"), (D(28, 20), "hoje às 20:00"), (D(29, 7), "amanhã às 07:00"), (D(31, 15), "quinta, dia 31 às 15:00"), (datetime(2027, 2, 3, 8), "dia 03/02 às 08:00")):
    confere(f"diz: {certo}", l.dizer_quando(quando, AGORA), certo)

# ---------- guardar e vencer ----------
um, todo = l.criar("sair", D(28, 15, 20)), l.criar("remédio", D(28, 8), repete="uteis")
l._lista = None  # relê do arquivo
confere("fica guardado", [x.texto for x in l.todos()], ["remédio", "sair"])
confere("vence o que passou", [x.texto for x in l.vencidos(AGORA)], ["remédio"])
confere("o que repete vai para o próximo dia", [(x.texto, x.hora) for x in l.todos()], [("sair", D(28, 15, 20)), ("remédio", D(29, 8))])
confere("não vence duas vezes", l.vencidos(AGORA), [])
sexta = datetime(2027, 1, 1, 9)
l.vencidos(sexta)
confere("dias úteis pulam o fim de semana", [x.hora for x in l.todos()], [datetime(2027, 1, 4, 8)])
l.cancelar(l.todos())
confere("cancela", l.todos(), [])

# ---------- pela conversa ----------
import assistente  # noqa: E402
import ferramentas as f  # noqa: E402

prefs.update(claude=False, conversas=False)


def pedido(frase):
    p = f.entender_pedidos(frase)
    return p[0][0].__name__ if p else None


for frase, certo in (
        ("me avisa em 20 minutos", "criar_lembrete"), ("Jarvis, me lembra às 18h de ligar pra Ana", "criar_lembrete"), ("me lembra de ligar pra Ana às 18h", "criar_lembrete"), ("me acorda às 7", "criar_lembrete"),
        ("coloca um timer de 10 minutos", "criar_lembrete"), ("timer de 5 minutos pro macarrão", "criar_lembrete"), ("cria um alarme para as 6 e meia", "criar_lembrete"), ("bota um alarme", "criar_lembrete"),
        ("me lembra amanhã de pagar a conta de luz", "criar_lembrete"), ("me lembra todo dia às 8 de tomar o remédio", "criar_lembrete"), ("quais são os meus lembretes?", "ver_lembretes"), ("quanto falta pro timer?", "ver_lembretes"),
        ("tenho algum alarme?", "ver_lembretes"), ("cancela o timer", "cancelar_lembrete"), ("cancela todos os lembretes", "cancelar_lembrete"), ("apaga o lembrete do remédio", "cancelar_lembrete"),
        ("me lembra de comprar pão", "anotar_tarefa"), ("lembra que eu gosto de café", "lembrar"), ("cancela o desligamento", "computador")):
    confere(f"frase: {frase}", pedido(frase), certo)
for frase in ("o que é um timer?", "como funciona um alarme de carro?", "me avisa se vai chover"):
    confere(f"não cria: {frase}", pedido(frase) == "criar_lembrete", False)
ditos = []
a = assistente.Assistente(lambda *x: ditos.append(x), lambda v: None)
a.pref = dict(prefs)
a._gerar = lambda *x, **k: {"content": "MODELO"}
confere("cria falando", a.perguntar("me avisa em 20 minutos de tirar o bolo").startswith("Certo, às "))
confere("guardou o texto", [(x.texto, x.tipo) for x in l.todos()], [("tirar o bolo", "lembrete")])
confere("pergunta a hora", a.perguntar("bota um alarme"), "Para que horas?")
confere("completa com a hora", a.perguntar("às 7").startswith("Certo, alarme para "))
confere("lista", all(p in a.perguntar("quais são os meus lembretes?") for p in ("tirar o bolo", "alarme")))
confere("cancela só um", (a.perguntar("cancela o alarme"), [x.tipo for x in l.todos()]), ("Pronto, cancelei o alarme.", ["lembrete"]))
a.perguntar("coloca um timer de 10 minutos")
confere("quanto falta", "minutos" in a.perguntar("quanto falta pro timer?"))
confere("cancela todos", (a.perguntar("cancela todos os lembretes"), l.todos()), ("Pronto, cancelei todos.", []))

# ---------- o aviso ----------
tocados, falas = [], []
assistente.efeitos.tocar = lambda nome, **k: tocados.append((nome, k.get("sempre")))
assistente.efeitos.repetir = lambda nome, **k: tocados.append((nome, k.get("sempre")))
assistente.efeitos.parar_repeticao = lambda: None
a.falar = falas.append
a.parar.wait = lambda t=None: False
passou = datetime.now()
a.avisar_lembrete(l.Lembrete("tirar o bolo", passou.isoformat()))
confere("avisa com som e voz", (tocados, falas), ([("aviso", True)], ["Está na hora: tirar o bolo."]))
tocados.clear(), falas.clear()
a.avisar_lembrete(l.Lembrete("", passou.isoformat(), "alarme"))
confere("alarme repete até parar", tocados[0], ("aviso", True))
falas.clear()
a.avisar_lembrete(l.Lembrete("ligar pra Ana", (passou - timedelta(hours=3)).isoformat()))
confere("atrasado diz a hora que era", falas[0].startswith("Isto era para "))
fim()
