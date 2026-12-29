"""Frases do dia a dia, com erros de digitação e pegadinhas: o que o Jarvis entende de cada uma. Nada é executado.

Cada linha: frase, ferramenta esperada (None = conversa, fica com o modelo) e os argumentos, quando importam.
"""
import sys

from apoio import prefs  # noqa: F401

import ferramentas as f

CLIMA, HORA, CAMBIO, WEB, PAPO = "previsao_do_tempo", "data_e_hora", "cotacao", "pesquisar_internet", "bate_papo"
CASOS = [
    # clima: palavras que não são cidade
    ("clima no momento", CLIMA, "", "hoje"), ("clima", CLIMA, "", "hoje"), ("como está o clima no momento?", CLIMA, "", "hoje"),
    ("clima na minha região", CLIMA, "", "hoje"), ("como tá o tempo aqui em casa", CLIMA, "", "hoje"), ("clima na cidade", CLIMA, "", "hoje"),
    ("previsão do tempo de hoje à noite", CLIMA, "", "hoje"), ("vai chover na parte da tarde?", CLIMA, "", "hoje"),
    ("vai chover no fim de semana?", CLIMA, "", "fim de semana"), ("clima de amanhã", CLIMA, "", "amanha"),
    ("vai chover na sexta?", CLIMA, "", "sexta"), ("como vai estar o tempo depois de amanhã", CLIMA, "", "depois de amanha"),
    ("previsão da semana", CLIMA, "", "semana"), ("tá frio lá fora?", CLIMA, "", "hoje"), ("vai fazer calor amanhã?", CLIMA, "", "amanha"),
    ("preciso de guarda-chuva hoje?", CLIMA, "", "hoje"), ("quantos graus está fazendo?", CLIMA, "", "hoje"), ("qual a previsao", CLIMA, "", "hoje"),
    # clima: lugares
    ("qual o clima na regiaõ de parelheiros SP", CLIMA, "parelheiros sp", "hoje"), ("clima em São Paulo no momento", CLIMA, "sao paulo", "hoje"),
    ("Vai chover amanhã em São Paulo?", CLIMA, "sao paulo", "amanha"), ("clima no Rio de Janeiro", CLIMA, "rio de janeiro", "hoje"),
    ("clima no bairro de Pinheiros em São Paulo", CLIMA, "pinheiros sao paulo", "hoje"), ("como está o tempo em Campos do Jordão agora", CLIMA, "campos do jordao", "hoje"),
    ("temperatura em Curitiba", CLIMA, "curitiba", "hoje"), ("clima na cidade de Santos", CLIMA, "santos", "hoje"), ("previsão para Recife amanhã", CLIMA, "recife", "amanha"),
    ("em Belo Horizonte vai chover hoje?", CLIMA, "belo horizonte", "hoje"), ("clima Curitiba", CLIMA, "curitiba", "hoje"),
    ("qual o clima em Natal, RN?", CLIMA, "natal rn", "hoje"), ("qual a temperatura em Porto Alegre hoje à noite", CLIMA, "porto alegre", "hoje"),
    # parece clima, não é
    ("o clima de Marte", None), ("Por que o tempo passa rápido?", None), ("o que é clima tropical?", None), ("qual a previsão do dólar para 2027", WEB),
    ("Qual a temperatura do Sol?", WEB), ("quanto tempo falta para o natal", "quando_e", "natal"), ("qual a previsão de lançamento do GTA 6", WEB), ("o clima da festa estava bom", None),
    # hora e data
    ("Que horas são?", HORA), ("que horas sao agr", HORA), ("me diz as horas", HORA), ("sabe que horas são?", HORA), ("que dia é hoje?", HORA), ("hoje é que dia?", HORA),
    ("horas", HORA), ("qual a data de hoje", HORA), ("que horas são em Tóquio?", "hora_em", "toquio"), ("que horas é o jogo do Brasil?", WEB), ("que horas abre o mercado?", WEB),
    # dinheiro
    ("Quanto está o dólar hoje?", CAMBIO, "dolar", "1.0"), ("dólar", CAMBIO, "dolar", "1.0"), ("dolar hoje", CAMBIO, "dolar", "1.0"), ("preço do bitcoin", CAMBIO, "bitcoin", "1.0"),
    ("quanto ta o euro", CAMBIO, "euro", "1.0"), ("Quanto é 100 dólares em reais?", CAMBIO, "dolar", "100.0"), ("quanto vale 1.500 euros", CAMBIO, "euro", "1500.0"),
    ("cotação do dolar agora", CAMBIO, "dolar", "1.0"), ("me fala o valor do dólar", CAMBIO, "dolar", "1.0"), ("como está o dólar?", CAMBIO, "dolar", "1.0"),
    ("Por que o dólar sobe?", None), ("quanto custa um iphone de mil dólares", WEB), ("quanto é 100 reais em dólar", "converter_reais", "dolar", "100.0"), ("mil dólares em reais", CAMBIO, "dolar", "1000.0"),     ("quanto vale cinquenta euros", CAMBIO, "euro", "50.0"),
    # aplicativos
    ("Abre o Discord.", "abrir", "o discord"), ("abri o discord ai", "abrir", "o discord"), ("abre o spotify pra mim por favor", "abrir", "o spotify"),
    ("quero que você abra o Discord", "abrir", "o discord"), ("dá pra abrir o Discord?", "abrir", "o discord"), ("Jarvis abre o youtube", "abrir", "o youtube"),
    ("Jarvis, pode abrir o Visual Studio Code por favor?", "abrir", "o visual studio code"), ("Abra a pasta de downloads", "abrir", "a pasta de downloads"),
    ("abre o jogo Red Dead", "abrir", "o jogo red dead"), ("Fecha o Google Chrome.", "fechar", "google chrome"), ("fecha a janela do Discord", "fechar", "discord"),
    ("abre a janela que está calor", "nao_sei_fazer"), ("como abrir uma empresa?", None), ("como eu abro uma conta no banco", None), ("abre uma conta no banco", "nao_sei_fazer"),
    ("não abre o Discord", None), ("não fecha o Chrome", None), ("Abre o arquivo orçamento", "abrir_arquivo", "orcamento"),
    # som
    ("Coloca o volume em 30%.", "volume"), ("Aumenta o volume", "volume"), ("aumenta o som", "volume"), ("abaixa um pouco o som", "volume"), ("deixa o volume em 50", "volume"),
    ("volume 20", "volume"), ("tá muito alto o som, abaixa", "volume"), ("coloca no mudo", "volume"), ("volume no máximo", "volume"), ("volume máximo", "volume"),
    ("Qual é o volume de um cubo de 3 metros?", None), ("não aumenta o volume", None),
    ("Pula essa música.", "musica", "proxima"), ("próxima música", "musica", "proxima"), ("Pausa a música", "musica", "pausar"), ("volta a música", "musica", "anterior"),
    ("para a música", "musica", "pausar"), ("passa pra próxima", "musica", "proxima"), ("coloca a próxima música", "musica", "proxima"), ("para de falar", PAPO, "quieto"),
    # computador
    ("Desliga o computador.", "computador"), ("Desligue o PC", "computador"), ("desliga o pc pra mim", "computador"), ("reinicia o computador", "computador"),
    ("cancela o desligamento", "computador", "cancelar"), ("não desliga mais", None), ("Não desliga o computador", None), ("bloqueia a tela", "computador", "bloquear"),
    ("Tira um print da tela", "computador", "capturar tela"), ("tira print", "computador", "capturar tela"), ("minimiza tudo", "computador", "minimizar"),
    ("Como desligar o computador do trabalho pela rede?", None), ("por que o computador desliga sozinho?", None), ("quando desligar o computador?", None),
    # pesquisa
    ("Pesquisa na internet sobre buracos negros", WEB, "buracos negros"), ("pesquisa sobre Napoleão", WEB, "napoleao"), ("Quem foi Santos Dumont?", WEB),
    ("quem é o presidente do Brasil", WEB), ("quem ganhou o jogo do Palmeiras ontem", WEB), ("quanto custa um PS5", WEB), ("qual a capital da Austrália", WEB),
    ("quantos habitantes tem o Brasil", WEB), ("me fala as notícias de hoje", WEB), ("quando é o carnaval", "quando_e", "carnaval"), ("me diz quem foi Einstein", WEB),
    ("procura no google receita de bolo", WEB, "receita de bolo"), ("onde fica o Everest", WEB), ("qual a altura do Everest?", WEB), ("quem descobriu o Brasil?", WEB),
    # arquivos e memória
    ("O que os meus documentos dizem sobre finanças?", "procurar_arquivos"), ("Lembra que eu gosto de café", "lembrar", "eu gosto de café"),
    ("lembre-se que minha senha do cofre é secreta", "lembrar"), ("não esquece que tenho dentista amanhã", "lembrar"), ("me lembra de comprar pão", "anotar_tarefa", "comprar pão"),
    ("anota aí que o portão é azul", "lembrar"), ("você lembra que dia é hoje?", HORA), ("lembra daquele filme?", None),
    # conversa
    ("Me conta uma piada", PAPO, "piada"), ("Qual é o nome da sua voz?", None), ("oi tudo bem?", PAPO, "tudo bem"), ("quem é você?", PAPO, "quem sou"), ("obrigado", PAPO, "obrigado"), ("o que você sabe fazer?", PAPO, "sei fazer"),
    ("eu moro em Santos", "definir_cidade"), ("moro em um apartamento", None), ("Onde eu estou?", "onde_estou"), ("onde estou agora", "onde_estou"),
    ("Pergunta ao Claude qual a melhor época para plantar tomate", "perguntar_ao_claude"),
    # segunda leva: frases que não serviram de base para as regras
    ("como ta o clima hj", CLIMA, "", "hoje"), ("clima no Pará", CLIMA, "belem pa", "hoje"), ("clima em Salvador Bahia", CLIMA, "salvador bahia", "hoje"),
    ("previsão do tempo pra Florianópolis sábado", CLIMA, "florianopolis", "sabado"), ("será que chove amanhã?", CLIMA, "", "amanha"), ("chuva hoje?", CLIMA, "", "hoje"),
    ("qual a temperatura máxima de amanhã em Manaus", CLIMA, "manaus", "amanha"), ("clima em Feira de Santana na segunda-feira", CLIMA, "feira de santana", "segunda"),
    ("faz sol amanhã no Guarujá?", CLIMA, "guaruja", "amanha"), ("quando vai chover?", CLIMA, "", "semana"), ("quando vai parar de chover?", CLIMA, "", "semana"),
    ("que tempo bom", None), ("clima ontem em São Paulo", CLIMA, "sao paulo", "ontem"), ("qual a hora em Nova York", "hora_em", "nova york"),
    ("que dia da semana é amanhã", "quando_e", "amanha"), ("que dia é o natal", "quando_e", "natal"), ("quantos dias faltam para o ano novo?", "quando_e", "ano novo"),
    ("dolar pra real", CAMBIO, "dolar", "1.0"), ("quanto custa um dólar", CAMBIO, "dolar", "1.0"), ("quanto custa uma geladeira", WEB), ("o dólar vai subir?", None),
    ("abre o youtube e pesquisa gatos", "buscar_em", "youtube", "gatos"), ("toca Legião Urbana", "tocar_musica", "legiao urbana"), ("quero ouvir música", "escolher_musica"),
    ("abre aí o steam", "abrir", "o steam"), ("quero abrir o discord", "abrir", "o discord"), ("abre github.com", "abrir", "github.com"), ("próximo vídeo", "musica", "proxima"),
    ("desliga o som", "volume", "mudo"), ("desliga a luz", "nao_sei_fazer"), ("aumenta o brilho da tela", "nao_sei_fazer"), ("manda mensagem pra Ana", "enviar_mensagem", "Ana", "", ""), ("reinicia", "computador"),
    ("quanto é 15% de 200", "calcular", "30.0"), ("quanto é 7 vezes 8", "calcular", "56.0"), ("quanto é 2 + 3 x 4", "calcular", "14.0"), ("1.500 dividido por 4", "calcular", "375.0"), ("quanto é 10 dividido por 0", None),
    ("anota comprar leite", "anotar_tarefa", "comprar leite"), ("minhas tarefas", "ver_tarefas"), ("o que eu tenho que fazer hoje?", "ver_tarefas"), ("onde está meu currículo", "procurar_arquivos", "curriculo"),
    ("qual o maior país do mundo", WEB), ("quantos anos tem o Lula", WEB), ("me lembra amanhã de pagar a conta de luz", "criar_lembrete", "amanhã de pagar a conta de luz", "lembrete"),
    ("traduz bom dia para inglês", None), ("como faz bolo de cenoura", None), ("bom dia", PAPO, "bom dia"), ("é isso aí", None), ("esquece", PAPO, "deixa"), ("abre", None), ("me manda uma piada", PAPO, "piada"),
    # terceira leva
    ("clima em Ubatuba no feriado", CLIMA, "ubatuba", "feriado"), ("previsão pra amanhã de manhã em Osasco", CLIMA, "osasco", "amanha"), ("clima em Lisboa Portugal", CLIMA, "lisboa portugal", "hoje"),
    ("tá fazendo quantos graus em Brasília", CLIMA, "brasilia", "hoje"), ("o ar condicionado está frio", None), ("estou com frio", PAPO, "frio"), ("dólar canadense", CAMBIO, "dolar canadense", "1.0"),
    ("quanto é a metade de 90", "calcular", "45.0"), ("raiz quadrada de 81", "calcular", "9.0"), ("quanto é 2,5 vezes 4", "calcular", "10.0"), ("fala mais alto", "volume"), ("fala mais baixo", "volume"),
    ("abaixa essa música", "volume"), ("tira a música", "musica", "pausar"), ("troca de música", "musica", "proxima"), ("fecha o jarvis", "fechar", "jarvis"), ("desliga o Jarvis", "fechar", "jarvis"),
    ("toca uma música do Djavan", "tocar_musica", "djavan"), ("não toca música", None), ("resultado do jogo do Flamengo", WEB), ("qual o nome do presidente dos Estados Unidos", WEB),
    ("abrir empresa é difícil?", None), ("quem te criou?", PAPO, "criador"), ("escreve um poema", None), ("pode parar", PAPO, "quieto"),
    # conversa
    ("oi", PAPO, "oi"), ("Oi, Jarvis!", PAPO, "oi"), ("e aí", PAPO, "oi"), ("bom dia, tudo bem?", PAPO, "tudo bem"), ("como você está?", PAPO, "tudo bem"), ("tá aí?", PAPO, "presente"), ("Jarvis?", PAPO, "presente"),
    ("muito obrigado, Jarvis", PAPO, "obrigado"), ("valeu", PAPO, "obrigado"), ("até mais", PAPO, "tchau"), ("só isso, obrigado", PAPO, "tchau"), ("cala a boca", PAPO, "quieto"), ("não era isso", PAPO, "errado"),
    ("tô entediado", PAPO, "tedio"), ("estou muito triste", PAPO, "triste"), ("tô com fome", PAPO, "fome"), ("você é burro", PAPO, "critica"), ("você é muito legal", PAPO, "elogio"), ("me ajuda", PAPO, "sei fazer"),
    ("cara ou coroa", PAPO, "moeda"), ("joga um dado", PAPO, "numero", "1", "6"), ("escolhe um número de 1 a 10", PAPO, "numero", "1", "10"), ("meu nome é Ana", PAPO, "prazer", "Ana"), ("quero me matar", PAPO, "ajuda_ja"),
    ("repete", "repetir"), ("não entendi", "repetir"), ("o que você disse?", "repetir"), ("hã?", "repetir"),
    # parece conversa, mas é pedido ou assunto para o modelo
    ("oi, qual o clima em Santos?", CLIMA, "santos", "hoje"), ("bom dia Jarvis, abre o Chrome", "abrir", "o chrome"), ("obrigado por nada né", None), ("quero morrer de rir", None), ("estou triste porque perdi o jogo", None),
    ("como fazer uma piada", None), ("o que é uma curiosidade", None), ("explica melhor", None), ("sim", None), ("que tempo bom hein", None), ("meu nome é difícil de escrever?", None),
    # música
    ("bota um sonzinho aí", "escolher_musica"), ("toca alguma coisa", "escolher_musica"), ("bota uma música pra tocar", "escolher_musica"), ("quero música", "escolher_musica"), ("solta o som", "escolher_musica"),
    ("quero ouvir um rock", "buscar_em", "youtube", "rock"), ("põe um sertanejo", "buscar_em", "youtube", "sertanejo"), ("coloca uma playlist de estudo", "buscar_em", "youtube", "playlist de estudo"),
    ("coloca uma música do Djavan", "tocar_musica", "djavan"), ("quero uma música calma", "buscar_em", "youtube", "musica calma"), ("põe pra tocar Coldplay", "tocar_musica", "coldplay"),
    ("coloca o celular pra carregar", None), ("quero uma pizza", None), ("toca violão", None), ("bota a mesa", None), ("coloca na lista comprar pão", None),
    # conversa, segunda leva
    ("fala meu querido", PAPO, "oi"), ("opa, beleza?", PAPO, "oi"), ("tô de boa", PAPO, "tudo bem comigo"), ("brigadão", PAPO, "obrigado"), ("valeu demais", PAPO, "obrigado"), ("não, obrigado", PAPO, "tchau"), ("boa noite, até amanhã", PAPO, "tchau"),
    ("vou dormir", PAPO, "cansado"), ("não foi isso que eu falei", PAPO, "errado"), ("tô com muito tédio", PAPO, "tedio"), ("tô nervoso com a prova", PAPO, "triste"), ("hoje foi um dia difícil", PAPO, "triste"), ("sabe alguma piada?", PAPO, "piada"),
    ("me fala algo interessante", PAPO, "curiosidade"), ("me dá um número de 1 a 100", PAPO, "numero", "1", "100"), ("qual sua cor favorita?", PAPO, "gosto"), ("kkkk", PAPO, "riso"), ("sério?", PAPO, "serio"), ("posso te fazer uma pergunta?", PAPO, "pode perguntar"),
    ("desculpa, não ouvi", "repetir"), ("o quê?", "repetir"), ("bota um som pra gente", "escolher_musica"), ("mete um som aí", "escolher_musica"), ("liga uma música", "escolher_musica"), ("música", "escolher_musica"),
    ("toca Highway to Hell no Spotify", "tocar_musica", "highway to hell"), ("toca Coldplay no youtube", "buscar_em", "youtube", "coldplay"),
    ("que música é essa?", "que_musica"), ("qual o nome dessa música?", "que_musica"), ("o que está tocando?", "que_musica"), ("que música está tocando agora?", "que_musica"),
    ("quem canta essa música?", "que_musica"), ("que som é esse?", "que_musica"), ("qual é essa música?", "que_musica"),
    ("toca uma do Zeca Pagodinho", "tocar_musica", "zeca pagodinho"), ("bota aquela do Raça Negra", "tocar_musica", "raca negra"), ("quero ouvir alguma coisa animada", "buscar_em", "youtube", "musica animada"), ("coloca um pagodinho", "buscar_em", "youtube", "pagodinho"),
    ("para de tocar", "musica", "pausar"), ("oi, você tá aí?", PAPO, "presente"), ("tudo sim, e você?", PAPO, "tudo bem comigo"), ("vou sair que horas", None), ("liga a luz", "nao_sei_fazer"), ("por que o céu é azul", None), ("tenho uma dúvida sobre matemática", None),
]
erros = 0
for frase, nome, *args in CASOS:
    f._anterior = None
    pedidos = f.entender_pedidos(frase)
    veio = (pedidos[0][0].__name__, *pedidos[0][1:]) if pedidos else (None,)
    certo = veio[0] == nome and (not args or tuple(f.simples(str(x)) for x in veio[1:1 + len(args)]) == tuple(f.simples(x) for x in args))
    if not certo:
        erros += 1
        print(f"ERRO  {frase!r}\n      esperado {(nome, *args)}  veio {veio}")
    elif "-v" in sys.argv:
        print("ok   ", frase, "->", veio)


def confere(nome, veio, certo):
    global erros
    if veio != certo:
        erros += 1
        print(f"ERRO  {nome}\n      esperado {certo}  veio {veio}")


nomes = lambda frase: [(p[0].__name__, *p[1:]) for p in f.entender_pedidos(frase)]  # noqa: E731
f._anterior = None
confere("dois pedidos", nomes("abre o Chrome e aumenta o volume"), [("abrir", "o chrome"), ("volume", "aumenta o volume")])
confere("abre e avisa o que não faz", nomes("abre o gmail e manda mensagem pra Ana"), [("abrir", "gmail"), ("nao_sei_fazer", "manda mensagem para ana")])
confere("dois pedidos sem e", nomes("abre o vs code, pausa a música"), [("abrir", "o vs code"), ("musica", "pausar")])
confere("dois programas", nomes("abre o chrome e o discord"), [("abrir", "o chrome"), ("abrir", "o discord")])
for antes, frase, certo in (((f.previsao_do_tempo, "santos", "hoje"), "e amanhã?", (CLIMA, "santos", "amanha")), ((f.previsao_do_tempo, "", "amanha"), "e em Recife?", (CLIMA, "recife", "amanha")),
                            ((f.cotacao, "dolar", "1.0"), "e o euro?", (CAMBIO, "euro", "1.0")), ((f.previsao_do_tempo, "", "hoje"), "é verdade isso?", None)):
    f._anterior = f.time.monotonic(), antes
    confere(f"continuação {frase}", next(iter(nomes(frase)), None), certo)
teclas = []
f._tecla = lambda *c, vezes=1: teclas.append((c[0], vezes))
for frase, certo in (("ta muito alto o som, abaixa", [(0xAE, 8)]), ("deixa o som mais baixo", [(0xAE, 8)]), ("aumenta o som", [(0xAF, 8)]), ("volume maximo", [(0xAE, 50), (0xAF, 50)]),
                     ("aumenta o volume em 10", [(0xAF, 5)]), ("aumenta o volume para 60", [(0xAE, 50), (0xAF, 30)]), ("tira o som", [(0xAD, 1)]), ("ta muito baixo o som", [(0xAF, 8)])):
    teclas.clear()
    f.volume(frase)
    confere(f"volume: {frase}", teclas, certo)
quarta = f.date(2026, 12, 30)
for dia, certo in (("hoje", [0]), ("amanha", [1]), ("depois de amanha", [2]), ("sexta", [2]), ("quarta", [0]), ("fim de semana", [3, 4]), ("dia 2", [3]), ("dia 25", None)):
    confere(f"dia: {dia}", f._dias_pedidos(dia, quarta), certo)
for nome, certo in (("pascoa", (2027, 3, 28)), ("carnaval", (2027, 2, 9)), ("natal", (2027, 12, 25)), ("dia das maes", (2027, 5, 9)), ("dia dos pais", (2027, 8, 8)), ("ano novo", (2027, 1, 1))):
    confere(f"data: {nome}", f.entender.data_de(nome, quarta), f.date(*certo))
for nome, args, frase, certo in (("volume", {"acao": "aumentar"}, "deixa a tela mais clara", False), ("volume", {"acao": "aumentar"}, "nao to ouvindo nada, ta baixo", True),
                                 ("abrir", {"nome": "Spotify"}, "to entediado", False), ("abrir", {"nome": "Discord"}, "bora pro discord", True)):
    confere(f"modelo: {nome} em {frase!r}", f._pediu(nome, args, frase), certo)
confere("lugar vago do modelo", f.entender.lugar("momento"), "")
confere("desiste da pergunta", [f.entender.desistiu(x) for x in ("deixa pra lá", "Não, deixa.", "Santos")], [True, False, False])

# diálogos inteiros, sem modelo, navegador nem teclado
import assistente  # noqa: E402

abertos = []
f.tocando.tem_spotify = lambda: False
f.webbrowser.open = abertos.append
f.achar_lugar = lambda nome: {"name": nome, "country_code": "BR"}
f._tempo = lambda lugar, dia: f"tempo em {lugar['name']} {dia}"


def dialogo(*falas):
    a = assistente.Assistente(lambda *x: None, lambda v: None)
    a.pref = prefs | {"conversas": False}
    a._gerar = lambda *x, **k: {"content": "MODELO"}
    f._anterior, f.ultima_fala = None, ""
    abertos.clear()
    teclas.clear()
    return [a.perguntar(fala) for fala in falas]


pergunta = "O que você quer ouvir? Diga um artista, uma música ou um estilo."
for resposta, busca in (("Djavan", "djavan"), ("toca Coldplay", "coldplay"), ("pode ser um rock", "rock"), ("tanto faz", "playlist+de+musicas+mais+tocadas"), ("você escolhe", "playlist+de+musicas+mais+tocadas")):
    ditas = dialogo("bota um sonzinho aí", resposta)
    confere(f"sonzinho, {resposta}", (ditas[0], [u.split("=")[-1] for u in abertos]), (pergunta, [busca]))
confere("sonzinho, desiste", (dialogo("bota um sonzinho aí", "deixa pra lá")[1], abertos), ("Tudo bem.", []))
confere("sonzinho, o que estava tocando", (dialogo("bota um sonzinho aí", "o que estava tocando")[1], teclas), ("", [(0xB3, 1)]))
confere("sonzinho, muda de assunto", (dialogo("bota um sonzinho aí", "clima em Santos")[1], abertos), ("tempo em santos hoje", []))
confere("repete a pergunta e espera a resposta", (dialogo("bota um sonzinho aí", "não entendi", "Djavan")[1], len(abertos)), (pergunta, 1))
ditas = dialogo("me conta uma piada", "repete", "repete", "conta outra")
confere("repete a piada", (ditas[0] == ditas[1] == ditas[2], ditas[3] not in ("MODELO", ditas[0])), (True, True))
confere("agradece e continua o assunto", dialogo("clima em Santos", "obrigado", "e amanhã?")[2], "tempo em santos amanha")
confere("explica melhor fica com o modelo", dialogo("como nasce um vulcão", "explica melhor")[1], "MODELO")
confere("não inventa o motivo da curiosidade", dialogo("me conta uma curiosidade", "por quê?")[1][:22], "Não sei explicar o mot")
confere("outra depois de mudar de assunto", dialogo("me conta uma piada", "clima em Santos", "outra")[2], "MODELO")
confere("repete sem ter dito nada", dialogo("repete"), ["Eu ainda não disse nada. Pode falar."])
confere("todo assunto responde", [n for n, _, r in f.conversa._ASSUNTOS if not all(f.conversa.resposta(n) in r for _ in range(4))], [])
confere("sorteio dentro do pedido", all(1 <= int(f.conversa.resposta("numero", "10", "1")[4:-1]) <= 10 for _ in range(50)), True)
confere("encerra a conversa", [f.conversa.encerra(x) for x in ("Tchau!", "até mais", "cala a boca", "só isso", "obrigado", "tchau é uma palavra")], [True, True, True, True, False, False])
ditas, ouvidas = [], iter(["bota um sonzinho aí", "Djavan", "obrigado", "só isso"])
a = assistente.Assistente(lambda *x: None, lambda v: None)
a.pref, a.ouvir, a.ouvido = prefs | {"conversas": False}, lambda: b"", type("Ouvido", (), {"pronto": True, "transcrever": lambda self, som: next(ouvidas)})()
a.responder, a.falar, a.parar.wait = lambda texto, em_voz: ditas.append(a.perguntar(texto)) or ditas[-1], ditas.append, lambda t=0: False
assistente.efeitos.tocar = lambda *x, **k: None
abertos.clear()
a.conversar()  # a conversa por voz inteira, sem microfone: precisa terminar sozinha na despedida
confere("conversa por voz", (len(ditas), ditas[0], ditas[-1], len(abertos)), (4, pergunta, "Até logo!", 1))
print(f"erros: {erros} em {len(CASOS)} frases e mais 57 conferências")
if __name__ == "__main__":
    raise SystemExit(bool(erros))
