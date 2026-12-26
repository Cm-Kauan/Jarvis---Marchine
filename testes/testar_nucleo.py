"""Núcleo de ponta a ponta com o modelo e a voz reais; o som não é tocado."""
import time

from apoio import confere, fim, prefs

import torch  # noqa: F401
import assistente as m

avisos, tocados = [], []
a = m.Assistente(lambda *x: avisos.append((time.monotonic(), *x)), lambda v: None)
a.preparar()
a.tocar = lambda som, taxa: tocados.append((time.monotonic(), len(som) / taxa))

a.digitado("Lembra que eu gosto de samba")
confere("digitado sem voz", tocados, [])
confere("resposta na tela", avisos[-1][1:3], ("feito", "Certo, vou lembrar disso."))
a.digitado("Desliga o computador")
confere("confirmação volta como pergunta", avisos[-1][1:3], ("pergunta", "Quer mesmo desligar o computador?"))
a.digitado("não")
confere("continuação digitada", avisos[-1][2], "Tudo bem, não vou fazer isso.")

fim_do_texto = []
original = a._gerar
a._gerar = lambda *x, **k: (original(*x, **k), fim_do_texto.append(time.monotonic()))[0]
a.historico.clear()
inicio = time.monotonic()
resposta = a.responder("Explique em três frases por que o céu é azul.", em_voz=True)
confere("falou alguma coisa", len(tocados) >= 1)
confere("texto da tela é a resposta inteira", avisos[-1][2].split(), resposta.split())
print(f"     primeira fala em {tocados[0][0] - inicio:.1f}s; texto completo em {fim_do_texto[0] - inicio:.1f}s; {len(tocados)} partes")
if len(tocados) > 2:
    confere("começa a falar antes de terminar o texto", tocados[0][0] < fim_do_texto[0])
tocados.clear()
m.threading.Timer(1.0, a.parar.set).start()
inicio = time.monotonic()
a.parar.clear()
a.responder("Conte uma história bem longa sobre um navio.", em_voz=True)
confere("clique interrompe a geração", time.monotonic() - inicio < 6)
a.parar.clear()
prefs["voz"] = "piper_que_nao_existe"
confere("voz desconhecida cai para a padrão", len(a.sintetizador.sintetizar("Oi, tudo bem?", prefs)) > 0)
fim()
