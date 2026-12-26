"""Testa a escolha das ferramentas. Ações no computador são simuladas; clima, busca e leitura são reais."""
import sys
import time

import torch  # noqa: F401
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
prefs = dict(f.preferencias.PADRAO)
f.preferencias.ler = lambda: dict(prefs)
f.preferencias.guardar = lambda **n: prefs.update(n)

a = m.Assistente(lambda *x: None, lambda v: None)
a.config = m.load_config()
a.host, a.modelo = "http://127.0.0.1:11434", a.config.intelligence.default_model
a.motor = m.setup_security(a.config, m.get_engine(a.config, "ollama")[1], m.EventBus(record_history=False)).engine
grupos = {
    "internet": [["Como está o clima hoje?", "Moro em Curitiba."], ["E amanhã, vai chover?"], ["Quantos estados tem o Brasil?"], ["Quanto está o dólar hoje?"], ["Quem é o presidente da França?"]],
    "arquivos": [["O que os meus documentos dizem sobre exportar os dados do aplicativo de finanças?"], ["Procura nos meus arquivos sobre xilofone quântico"], ["Fecha o Spotify"]],
    "pc": [["Abre o Discord"], ["Abre o YouTube"], ["Abre a pasta de downloads"], ["Coloca o volume em 30"], ["Pula essa música"], ["Desliga o computador", "Não, deixa."], ["Desliga o computador", "Sim."], ["Tira um print da tela"], ["Que horas são?"], ["Me conta uma piada"]],
}
for conversa in grupos[sys.argv[1]]:
    a.historico.clear()
    a.continuacao = None
    for fala in conversa:
        feitos.clear()
        t = time.time()
        print(f"{fala}\n   -> {a.perguntar(fala)}  {feitos or ''}  [{time.time() - t:.1f}s]", flush=True)
