"""Cotações, checagem de números, conversas, cérebro, chave e Claude. Não usa internet nem conta."""
import json
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

from apoio import TEMP, confere, fim, prefs

import claude
import cofre_chaves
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

# ---------- chave ----------
cofre_chaves.NOME = "Jarvis/Teste"
cofre_chaves.guardar("chave-de-teste-ção")
confere("chave vai e volta", cofre_chaves.ler(), "chave-de-teste-ção")
cofre_chaves.apagar()
confere("chave apagada", cofre_chaves.ler(), "")

# ---------- Claude, contra um servidor falso ----------
pedidos, roteiro = [], []


class Falso(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        pedidos.append((json.loads(self.rfile.read(int(self.headers["content-length"]))), dict(self.headers)))
        codigo, corpo = roteiro.pop(0)
        self.send_response(codigo)
        self.send_header("content-type", "text/event-stream" if codigo == 200 else "application/json")
        self.end_headers()
        if codigo != 200:
            self.wfile.write(json.dumps({"type": "error", "error": {"type": corpo, "message": corpo}}).encode())
            return
        blocos, motivo = corpo
        eventos = [{"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": claude.MODELO, "content": [],
                                                         "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}}]
        for i, b in enumerate(blocos):
            eventos += [{"type": "content_block_start", "index": i, "content_block": b}, {"type": "content_block_stop", "index": i}]
        eventos += [{"type": "message_delta", "delta": {"stop_reason": motivo, "stop_sequence": None}, "usage": {"output_tokens": 5}}, {"type": "message_stop"}]
        for e in eventos:
            self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())


import anthropic  # noqa: E402

servidor = HTTPServer(("127.0.0.1", 0), Falso)
threading.Thread(target=servidor.serve_forever, daemon=True).start()
cliente = anthropic.Anthropic(api_key="teste", base_url=f"http://127.0.0.1:{servidor.server_port}", max_retries=0)
busca = [{"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": "x"}},
         {"type": "web_search_tool_result", "tool_use_id": "s1", "content": [
             {"type": "web_search_result", "url": "https://www.exemplo.com.br/a", "title": "A", "encrypted_content": "x", "page_age": None}]}]
certo = {"type": "text", "text": "São 26 estados.", "citations": [{"type": "web_search_result_location", "url": "https://www.exemplo.com.br/a",
                                                                   "title": "A", "encrypted_index": "x", "cited_text": "26 estados"}]}
roteiro += [(200, ([{"type": "text", "text": "Vou pesquisar.", "citations": None}, *busca], "pause_turn")), (200, ([certo], "end_turn"))]
r = claude.perguntar("Quantos estados tem o Brasil?", cliente=cliente)
confere("resposta sem o anúncio da busca", (r.texto, r.fontes), ("São 26 estados.", ["exemplo.com.br"]))
corpo, cabecalhos = pedidos[0]
confere("pedido", (corpo["model"], corpo["tools"][0]["type"], corpo["fallbacks"], corpo["output_config"]["effort"]),
        ("claude-opus-5-6", "web_search_20260318", "default", "low"))
confere("retoma a pausa", pedidos[1][0]["messages"][-1]["role"], "assistant")
confere("memória não é enviada", any(x in json.dumps([p for p, _ in pedidos], ensure_ascii=False) for x in ("Ana", "Recife", "violão")), False)
for codigo, corpo_, trecho in ((401, "authentication_error", "não aceitou"), (429, "rate_limit_error", "limite"), (500, "api_error", "problema"),
                               (200, ([], "refusal"), "preferiu não"), (200, ([], "end_turn"), "não trouxe")):
    roteiro.append((codigo, corpo_))
    try:
        claude.perguntar("oi", cliente=cliente)
        confere(f"erro {codigo}", "sem erro", trecho)
    except claude.ErroClaude as erro:
        confere(f"erro {codigo} {trecho}", trecho in str(erro))
confere("desligado, não chama", "desligado" in f.comando_direto("Pergunta ao Claude como fazer pão")[1])
prefs["claude"] = True
perguntar, claude.perguntar = claude.perguntar, lambda *a: (_ for _ in ()).throw(claude.ErroClaude("caiu"))
import ddgs  # noqa: E402

ddgs.DDGS = lambda **k: type("D", (), {"text": lambda *a, **k: [{"title": "T", "body": "B 26", "href": "https://www.x.com/1"}]})()
confere("Claude caiu: pesquisa comum", f.pesquisar_internet("x")[2][0]["site"], "x.com")
fim()
