"""Testa a escolha das ferramentas. Ações no computador são simuladas; clima, busca e leitura são reais."""
import sys
import time

from apoio import prefs

import asyncio  # noqa: F401  (antes de trocar o Popen, que ele estende)

import assistente as m
import ferramentas as f

feitos = []
f.os.startfile = lambda p: feitos.append(("abrir", str(p)))
f.webbrowser.open = lambda u: feitos.append(("site", u))
f._tecla = lambda *c, vezes=1: feitos.append(("tecla", c, vezes))
_popen, _run = f.subprocess.Popen, f.subprocess.run
f.subprocess.Popen = lambda a, **k: feitos.append(("programa", a[-1])) if a[0] == "explorer.exe" else _popen(a, **k)
f.subprocess.run = lambda a, **k: feitos.append(tuple(a)) if a[0] == "shutdown" else _run(a, **k)
f.user32.PostMessageW = lambda *a: feitos.append(("fechar",))

a = m.Assistente(lambda *x: None, lambda v: None)
a.pref = prefs
if sys.argv[1] == "memoria":
    for fato in ("eu me chamo Rui", "eu sou vegetariano", "minha irmã se chama Ana Souza e mora em Recife", "meu projeto Horta Viva começa em março"):
        f.memoria.lembrar(fato)
grupos = {
    "memoria": [["Qual é o meu nome?"], ["O que você sabe sobre a Ana?"], ["Em que cidade a minha irmã mora?"], ["Me sugere um prato para o jantar."], ["Quando começa a Horta Viva?"], ["Quem foi Santos Dumont?"]],
    "internet": [["Como está o clima hoje?", "Moro em Curitiba."], ["E amanhã, vai chover?"], ["Quantos estados tem o Brasil?"], ["Quanto está o dólar hoje?"], ["Quem é o presidente da França?"], ["Quanto é 50 euros em reais?"], ["Qual é a população de Recife?"]],
    "arquivos": [["O que os meus documentos dizem sobre exportar os dados do aplicativo de finanças?"], ["Procura nos meus arquivos sobre xilofone quântico"], ["Fecha o Spotify"]],
    "pc": [["Abre o Discord"], ["Abre o YouTube"], ["Abre a pasta de downloads"], ["Coloca o volume em 30"], ["Pula essa música"], ["Desliga o computador", "Não, deixa."], ["Desliga o computador", "Sim."], ["Tira um print da tela"], ["Que horas são?"], ["Me conta uma piada"]],
}
for conversa in grupos[sys.argv[1]]:
    a.historico.clear()
    a.continuacao = None
    for fala in conversa:
        feitos.clear()
        frases = []
        t = time.time()
        print(f"{fala}\n   -> {a.perguntar(fala, frases.append)}  {feitos or ''}  ({len(frases)} frases)  [{time.time() - t:.1f}s]", flush=True)
