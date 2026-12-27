"""Confere o reconhecimento direto de comandos, sem executar nada."""
from apoio import prefs  # noqa: F401

import ferramentas as f

def tentar(fn,*a): return (fn.__name__,)+a
f.tentar=tentar
C=[('Que horas são?','data_e_hora'),('Como está o clima hoje?','previsao_do_tempo'),('Vai chover amanhã em São Paulo?','previsao_do_tempo'),('Qual é a temperatura agora?','previsao_do_tempo'),('Abre o Discord.','abrir'),('Jarvis, pode abrir o Visual Studio Code por favor?','abrir'),('Abra a pasta de downloads','abrir'),('Fecha o Google Chrome.','fechar'),('Coloca o volume em 30%.','volume'),('Aumenta o volume','volume'),('Pula essa música.','musica'),('Pausa a música','musica'),('Desliga o computador.','computador'),('Desligue o PC','computador'),('Cancelar desligamento','computador'),('Tira um print da tela','computador'),('Bloqueia o computador','computador'),('Pesquisa na internet sobre buracos negros','pesquisar_internet'),('O que os meus documentos dizem sobre finanças?','procurar_arquivos'),('Abre o arquivo orçamento','abrir_arquivo'),
('Como desligar o computador do trabalho pela rede?',None),('Me conta uma piada','bate_papo'),('Quem foi Santos Dumont?','pesquisar_internet'),('Qual é o volume de um cubo de 3 metros?',None),('Por que o tempo passa rápido?',None),('Qual a temperatura do Sol?','pesquisar_internet'),('Não desliga o computador',None),('Quanto está o dólar hoje?','cotacao'),('Quanto é 100 dólares em reais?','cotacao'),('Onde eu estou?','onde_estou'),('Abre o cérebro','abrir_cerebro'),('Pergunta ao Claude qual a melhor época para plantar tomate','perguntar_ao_claude'),('Por que o dólar sobe?',None),('Qual é o nome da sua voz?',None)]
e=0
for t,q in C:
    x=f.comando_direto(t); ok=(x[0] if x else None)==q; e+=not ok; print('ok  ' if ok else 'ERRO',t,'->',x)
print('erros:',e,'de',len(C))
raise SystemExit(bool(e))
