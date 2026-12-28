"""Cotações, checagem de números, conversas, cérebro e Claude. Não usa internet nem conta."""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from apoio import TEMP, confere, fim, prefs

import claude
import conversas
import cotacoes
import ferramentas as f
import fontes
import grafo
import localizacao
import memoria

# ---------- cotações ----------
for frase, esperado in (("Quanto está o dólar hoje?", ("dolar", 1)), ("Quanto é 1.250,50 euros em reais?", ("euro", 1250.5)),
                        ("Quanto vale 2 mil dólares?", ("dolar", 2000)), ("cotação do bitcoin", ("bitcoin", 1)), ("Por que o dólar subiu?", None),
                        ("Quanto o dólar estava ontem?", None), ("Quem criou o bitcoin?", None), ("Quanto custa um iPhone?", None)):
    confere(f"cotação: {frase}", cotacoes.pedido(frase), esperado)
confere("reais", cotacoes.em_reais(1234567.891), "R$ 1.234.567,89")


class _Resposta:
    def __init__(self, dado): self.dado = dado
    def raise_for_status(self): pass
    def json(self): return self.dado


agora = datetime.now()
original = cotacoes.httpx.get
cotacoes.httpx.get = lambda *a, **k: _Resposta({"USDBRL": {"bid": "5.6487", "timestamp": str(int(datetime(2020, 1, 3, 9, 30).timestamp()))}})
confere("cotação velha diz a data", cotacoes.frase("dolar"), "O dólar está em R$ 5,65 (cotação de 03/01 às 09:30, a última disponível). Fonte: AwesomeAPI.")
cotacoes.httpx.get = lambda *a, **k: _Resposta({"EURBRL": {"bid": "6", "timestamp": str(int(agora.timestamp()))}})
confere("conversão", cotacoes.frase("euro", 100).startswith("100 euros são R$ 600,00"))


def _cai(*a, **k): raise cotacoes.httpx.ConnectError("sem rede")


cotacoes.httpx.get = _cai
confere("sem rede não inventa valor", f.comando_direto("Quanto está o euro?")[1], "Não consegui a cotação agora, e prefiro não chutar um valor.")
cotacoes.httpx.get = original

# ---------- números conferidos ----------
material = "O Brasil tem 26 estados e o Distrito Federal. População de 203.080.756 pessoas em 2022. Cotação 5,6497. São duas casas."
for resposta, sobra in (("São 26 estados.", set()), ("São 27 estados.", {"27"}), ("Eram 203.080.756 em 2022.", set()), ("Vale 5,65.", set()),
                        ("Vale 5,70.", {"5.7"}), ("São 2 casas.", set())):
    confere(f"números: {resposta}", fontes.sem_apoio(resposta, material), sobra)
achados = [{"titulo": "Receita de bolo", "texto": "farinha", "site": "a.com"}, {"titulo": "Estados do Brasil", "texto": "26 estados", "site": "b.com"}]
confere("fonte certa", fontes.melhor("O Brasil tem 26 estados.", achados)["site"], "b.com")

# ---------- localização ----------
confere("localização desligada por padrão", "desligada" in f.comando_direto("Onde eu estou?")[1] or "desligado" in f.comando_direto("Onde eu estou?")[1])
prefs["localizacao"] = True
localizacao._do_windows = lambda: {"negada": True, "achou": False, "lat": "0", "lon": "0", "metros": "0"}
confere("Windows negou", "O Windows está com a localização desligada" in f.comando_direto("Onde eu estou?")[1])
enviado = []
localizacao._do_windows = lambda: {"negada": False, "achou": True, "lat": "-25.43128", "lon": "-49.27312", "metros": "3289"}
localizacao._cidade = lambda lat, lon: enviado.append((lat, lon)) or ("Curitiba", "Paraná")
confere("onde estou", f.comando_direto("Onde eu estou?")[1], "Pelo Windows, você está em Curitiba, Paraná, com margem de erro de uns 3 km.")
confere("posição sai arredondada", enviado, [(-25.43, -49.27)])
prefs["localizacao"] = False

# ---------- conversas ----------
memoria.lembrar("Minha irmã se chama Ana Souza e mora em Recife")
memoria.lembrar("Eu toco violão")
dia = datetime(2026, 1, 5, 14, 30)
confere("guarda", conversas.guardar("Quais as praias perto da Ana Souza?", "Boa Viagem fica perto.", "", dia))
conversas.guardar("Como afinar um violão?", "Comece pela corda mi.", "", dia.replace(hour=15))
conversas.guardar("Como está o clima?", "Sol.", "previsao_do_tempo", dia.replace(day=6))
confere("recusa senha", conversas.guardar("minha senha é 1234", "ok"), False)
conversas.guardar("O que dizem meus arquivos sobre salário?", "O salário é 9999", "procurar_arquivos", dia.replace(day=6))
todas = conversas.todas()
confere("lê de volta", [c.pergunta for c in todas][:2], ["Quais as praias perto da Ana Souza?", "Como afinar um violão?"])
confere("assuntos", "Ana Souza" in todas[0].assuntos and "Violão" in todas[1].assuntos and todas[2].assuntos == ["Clima"])
confere("conteúdo de arquivo não é copiado", any("9999" in p.read_text(encoding="utf-8") for p in (TEMP / "cofre").rglob("*.md")), False)
confere("conversa não vira lembrança", any("praias" in l.texto for l in memoria.todas()), False)
confere("mais novas", [c.quando for c in conversas.todas(1)], ["2026-01-06 14:30"])

# ---------- cérebro ----------
g = grafo.montar()
nomes = {n.nome: i for i, n in enumerate(g.nos)}
confere("conversa liga à pessoa", nomes["Ana Souza"] in g.nos[nomes["Quais as praias perto da Ana Souza?"]].vizinhos)
confere("assunto liga conversa e lembrança", {g.nos[v].tipo for v in g.nos[nomes["Violão"]].vizinhos}, {"conversa", "lembranca"})
alcancados, fila = {0}, [0]
while fila:
    novos = g.nos[fila.pop()].vizinhos - alcancados
    alcancados |= novos
    fila += novos
confere("nada fica solto", len(alcancados), len(g.nos))
confere("apaga conversa", (conversas.apagar(todas[1]), len(conversas.todas())), (True, len(todas) - 1))
for i in range(300):
    conversas.guardar(f"Pergunta sobre assunto{i % 40} número {i}", "resposta", "", dia.replace(month=2, day=1 + i % 20))
inicio = time.perf_counter()
g = grafo.montar()
montou = time.perf_counter() - inicio
d = grafo.Disposicao(g)
inicio, passos = time.perf_counter(), 0
while d.passo():
    passos += 1
cada = (time.perf_counter() - inicio) / passos
confere("limita os nós", len(g.nos) < 340 and g.fora > 0)
confere("para sozinho", passos < 600)
print(f"     {len(g.nos)} nós: montar {montou * 1000:.0f} ms, {passos} passos de {cada * 1000:.1f} ms")

# ---------- música ----------
import tocando  # noqa: E402

for termo, titulo, certo in (("highway to hell", "Highway to Hell - song and lyrics by AC/DC | Spotify", True), ("evidências do chitãozinho", "Evidências - song by Chitãozinho & Xororó", True),
                             ("evidências do chitãozinho e chororó", "Evidências - song by Chitãozinho & Xororó", True), ("evidências", "Boate Azul - song by Bruno & Marrone", False), ("a música", "A Música", False)):
    confere(f"faixa certa: {termo} / {titulo[:12]}", tocando._serve(termo, titulo), certo)
tocando.tem_spotify, tocando.achar_no_spotify = lambda: True, lambda termo: "x" * 22
tocando.tocar_no_spotify = lambda codigo: tocando.Faixa("Evidências", "Chitãozinho & Xororó", True)
confere("toca no Spotify", f.comando_direto("toca evidências")[1], "Tocando Evidências, de Chitãozinho & Xororó.")
tocando.atual = tocando.Faixa("Oceano", "Djavan", False)
confere("que música é essa", f.comando_direto("que música é essa?")[1], "Está pausada Oceano, de Djavan.")
tocando.atual = None

# ---------- Claude, contra um Claude Code falso ----------
roteiro = TEMP / "roteiro.json"
os.environ["JARVIS_ROTEIRO"], os.environ["ANTHROPIC_API_KEY"] = str(roteiro), "nao-pode-passar"
claude.comando = lambda: [sys.executable, str(Path(__file__).with_name("claude_falso.py"))]


def ensaiar(*passos):
    claude.chat.fechar()
    claude._indisponivel_ate = 0.0
    roteiro.with_suffix(".registro").unlink(missing_ok=True)
    roteiro.write_text(json.dumps(passos), encoding="utf-8")


def visto(campo):
    return [o[campo] for o in map(json.loads, roteiro.with_suffix(".registro").read_text(encoding="utf-8").splitlines()) if campo in o]


prefs["claude"] = False
confere("desligado, não chama", "desligado" in f.comando_direto("Pergunta ao Claude como fazer pão")[1])
prefs["claude"] = True
ditas = []
ensaiar({"texto": "São 26 estados e o Distrito Federal. Fonte: [IBGE](https://www.ibge.gov.br/x).", "pesquisa": True}, {"texto": "De nada!"})
r = claude.chat.perguntar("Quantos estados tem o Brasil?", ditas.append)
confere("resposta sem links", r, "São 26 estados e o Distrito Federal. Fonte: IBGE.")
confere("falada por frases", ditas, ["São 26 estados e o Distrito Federal.", "Fonte: IBGE."])
confere("mesmo processo na segunda", (claude.chat.perguntar("obrigado"), len(visto("argumentos"))), ("De nada!", 1))
args = visto("argumentos")[0]
confere("só pesquisa na internet", [args[args.index(a) + 1] for a in ("--tools", "--permission-prompts", "--name")], ["WebSearch", "none", "Jarvis"])
confere("sem personalizações nem chave de API", ("--safe-mode" in args, visto("chaves")), (True, [[]]))
confere("memória não é enviada", any(x in json.dumps(visto("pergunta"), ensure_ascii=False) for x in ("Ana", "Recife", "violão")), False)
chat = prefs["claude_chat"]["id"]
ensaiar({"texto": "Oi."})
claude.chat.perguntar("oi")
confere("retoma o mesmo chat", visto("argumentos")[0][-2:], ["--resume", chat])
ensaiar({"erro": "No conversation found with session ID"}, {"texto": "Oi de novo."})
confere("chat apagado: abre outro", (claude.chat.perguntar("oi"), visto("argumentos")[1][-2], prefs["claude_chat"]["id"] != chat), ("Oi de novo.", "--session-id", True))
prefs["claude_chat"]["perguntas"] = claude.PERGUNTAS_POR_CHAT
ensaiar({"texto": "Oi."})
claude.chat.perguntar("oi")
confere("chat longo: abre outro", (visto("argumentos")[0][-2], prefs["claude_chat"]["perguntas"]), ("--session-id", 1))
for passos, trecho in ((({"erro": "You've hit your session limit"},), "limite"), (({"erro": "Please run /login"},), "login"),
                       (({"erro": "boom"},), "problema"), (("cai", "cai"), "problema"), (({"texto": " "},), "não trouxe")):
    ensaiar(*passos)
    try:
        claude.chat.perguntar("oi")
        confere(f"erro {trecho}", "sem erro", trecho)
    except claude.ErroClaude as erro:
        confere(f"erro {trecho}, e descansa", (trecho in str(erro), claude.pronto()), (True, False))
ensaiar({"texto": "Oi."})
confere("interrompido", claude.chat.perguntar("oi", interrompido=lambda: True), "")
confere("ação", claude.acao('ACAO {"nome": "abrir", "dados": {"nome": "Spotify"}}'), ("abrir", {"nome": "Spotify"}))
confere("não é ação", [claude.acao(x) for x in ("Abri o Spotify.", "ACAO abrir", 'Diga ACAO {"nome": "abrir"}')], [None] * 3)

import assistente  # noqa: E402

feitas = []
f.abrir, f.FUNCOES["abrir"] = (lambda nome="": feitas.append(nome) or ("fala", "Abrindo.")), (lambda nome="": feitas.append(nome) or ("fala", "Abrindo."))
f.FUNCOES["abrir"].__name__ = "abrir"
a = assistente.Assistente(lambda *x: None, lambda v: None)
a.pref = dict(prefs) | {"conversas": False}
a._gerar = lambda *x, **k: {"content": "MODELO LOCAL"}
pedido = {"texto": 'ACAO {"nome": "abrir", "dados": {"nome": "Spotify"}}'}
ditas = []
ensaiar(pedido, pedido | {"pesquisa": True}, {"texto": 'ACAO {"nome": "computador", "dados": {"acao": "desligar"}}'}, {"texto": "Oi, tudo certo por aqui."})
confere("o Claude pede e o Jarvis faz", (a.perguntar("bora pro spotify", ditas.append), feitas, ditas), ("Abrindo.", ["Spotify"], ["Abrindo."]))
confere("ação depois de ler a internet não vale", (a.perguntar("bora pro spotify"), feitas), ("Isso eu ainda não sei fazer.", ["Spotify"]))
confere("ação fora da lista não vale", a.perguntar("bora descansar a máquina"), "Isso eu ainda não sei fazer.")
ditas.clear()
confere("fala uma vez só", (a.perguntar("e aí, novidade boa", ditas.append), ditas), ("Oi, tudo certo por aqui.", ["Oi, tudo certo por aqui."]))
ensaiar({"erro": "boom"})
confere("Claude caiu: modelo local", a.perguntar("me explica um buraco negro"), "MODELO LOCAL")
carregou = []
assistente.motor.carregar = carregou.append
a.ouvido = a.sintetizador = type("Falso", (), {"carregar": lambda self: None, "soltar": lambda self: None})()
ensaiar()
a.descansando, a.usou_local = False, False
a._carregar_em_fila(True)
a.descansar()
confere("com o Claude, o modelo local nem entra na memória", (carregou, a.usou_local), ([], False))
claude._indisponivel_ate, a.descansando = time.monotonic() + 60, False
a._carregar_em_fila(True)
a.descansar()
confere("sem o Claude, entra e depois sai", carregou, ["30m", 0])
soltou = []
a.ouvido = type("Falso", (), {"pronto": True, "soltar": lambda self: soltou.append(1)})()
for modo, parado in (("equilibrado", 200), ("rapido", 400), ("equilibrado", 400)):
    a.pref, a.descansando, a.usado = prefs | {"desempenho": modo, "liberar_em_jogos": False}, False, time.monotonic() - parado
    a._talvez_descansar()
    time.sleep(0.1)
    confere(f"ouvido sai da memória: {modo}, {parado} s parado", len(soltou), int(modo == "equilibrado" and parado == 400))
import ouvido  # noqa: E402

confere("só letras latinas", [ouvido._estrangeiro(x) for x in (" ção", "ü", "25%", "<blk>", "да", "λ", "<unk>")], [False] * 4 + [True] * 3)
import ddgs  # noqa: E402

ddgs.DDGS = lambda **k: type("D", (), {"text": lambda *a, **k: [{"title": "T", "body": "B 26", "href": "https://www.x.com/1"}]})()
ensaiar({"erro": "boom"})
confere("Claude caiu: pesquisa comum", f.pesquisar_internet("x")[2][0]["site"], "x.com")
claude.chat.fechar()
fim()
