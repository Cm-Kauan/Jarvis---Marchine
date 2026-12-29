"""Conversa do dia a dia: cumprimentos, desabafos, piadas e sorteios, respondidos na hora e sem o modelo."""

from __future__ import annotations

import random
import re

from textos import simples

_EU = r"(?:eu )?(?:estou|to|tou|ando) (?:me sentindo )?(?:com )?(?:muit[oa] |tao |bem |meio |um pouco |mt |mto )?"
_VOCE = r"(?:voce|vc|tu|ce) (?:e|eh) (?:muito |mt |mto |tao |bem |um |uma |o |a )*"
_CONTA = r"(?:(?:(?:voce |vc )?(?:sabe|conhece|tem)(?: me contar| contar)?|(?:me )?(?:conta|conte|fala|diz|manda|faz))(?: ai)?(?: para mim| pra mim)? )?"
_SORTEIA = r"(?:(?:me )?(?:escolhe|escolha|sorteia|sorteie|diz|diga|da|fala|pensa em) )"

# (assunto, frase inteira sem acentos nem "jarvis", respostas)
_ASSUNTOS = [(nome, re.compile(padrao), respostas) for nome, padrao, respostas in (
    ("ajuda_ja", r"(?:.* )?(?:quero|vou|pensando em|penso em|vontade de) (?:me matar|morrer|suicidio|suicidar|me suicidar|tirar (?:a )?minha (?:propria )?vida|acabar com (?:a )?minha vida)",
     ("Sinto muito que você esteja passando por isso. Fale agora com o CVV pelo telefone 188: é de graça, sigiloso e funciona 24 horas. Se houver perigo imediato, ligue 192.",)),
    ("bom dia", r"(?:(?:oi|ola|opa) )?bom dia", ("Bom dia! Em que posso ajudar?",)),
    ("boa tarde", r"(?:(?:oi|ola|opa) )?boa tarde", ("Boa tarde! Em que posso ajudar?",)),
    ("boa noite", r"(?:(?:oi|ola|opa) )?boa noite", ("Boa noite! Em que posso ajudar?",)),
    ("tudo bem", r"(?:(?:oi|ola|opa|e ai|bom dia|boa tarde|boa noite) )?(?:tudo (?:bem|bom|certo|joia|tranquilo|beleza)(?: com (?:voce|vc))?|td bem|beleza e voce|como (?:voce |vc )?(?:esta|ta|vai)(?: voce| vc)?|como (?:voce|vc) (?:esta|ta) se sentindo)",
     ("Tudo certo por aqui! E com você?", "Tudo ótimo! Em que posso ajudar?")),
    ("tudo bem comigo", r"(?:tudo (?:bem|certo|otimo|sim)|estou bem|to bem|bem)(?: tambem| sim)?(?: e (?:voce|vc))?(?: obrigad[oa])?|(?:estou |to )?de boa", ("Que bom! Em que posso ajudar?",)),
    ("oi", r"(?:oi+|ola|opa|e ai|eae|iae|fala(?: ai)?|salve|hey|ei|alo)(?: (?:meu )?(?:cara|amigo|parceiro|mano|querido|chapa|bom))?(?: beleza)?", ("Oi! Em que posso ajudar?", "Oi! Pode falar.")),
    ("presente", r"(?:jarvis|(?:voce |vc )?(?:esta|ta) (?:ai|me ouvindo|me escutando|acordado|online|funcionando)|(?:voce|vc) (?:me ouve|me escuta|esta ai|consegue me ouvir)|(?:esta|ta) (?:me )?ouvindo)", ("Estou aqui. Pode falar.",)),
    ("obrigado", r"(?:muito |mt )?(?:obrigad[oa]|obrigadao|obg|brigad(?:o|a|ao|inho)|valeu|vlw|agradecido)(?: (?:mesmo|demais|muito|viu|cara|mano|por tudo|pela ajuda|amigo))*", ("De nada!", "Por nada!", "Disponha!")),
    ("tchau", r"(?:(?:obrigad[oa]|valeu) )?(?:tchau(?: tchau)?|ate (?:logo|mais|depois|amanha|a proxima|breve)|falou|flw|adeus|fui|pode dormir|vai dormir|encerrar|encerra)|(?:era |e )?so isso(?: mesmo)?(?: obrigad[oa]| por enquanto)?", ("Até logo!",)),
    ("tchau", r"(?:nao|ta bom|esta bom|ok|beleza|certo) (?:obrigad[oa]|valeu)|(?:boa noite )(?:e )?(?:tchau|ate (?:amanha|mais|logo|depois))|(?:ja |pode )?(?:chega|ir)|(?:eu )?(?:vou|tenho que) (?:sair|ir)(?: (?:agora|embora|nessa))?", ("Até logo!",)),
    ("quieto", r"par[ae](?: (?:ai|ja|agora))?|(?:cala|cale|fecha) a boca|(?:para|pare|chega) de falar|(?:fica|fique) (?:quieto|calado|em silencio)|silencio|cala(?:do)?|shh*|quieto|(?:pode parar|chega)(?: (?:de falar|por hoje))?", ("Tudo bem, fico quieto.",)),
    ("deixa", r"(?:nao )?(?:deixa(?: (?:pra la|para la|quieto|isso))?|esquece(?: isso)?|cancela(?: isso)?|nada(?: nao)?|nao precisa(?: mais)?|agora nao|mudei de ideia)", ("Tudo bem.",)),
    ("espera", r"(?:espera|espere|pera|perai|calma|aguarda|aguarde)(?: (?:ai|um pouco|um pouquinho|um instante|um momento|um minuto))?|so um (?:minuto|momento|instante|segundo)", ("Sem pressa, estou aqui.",)),
    ("certo", r"(?:ah )?(?:ok(?:ay)?|certo|entendi|beleza|blz|legal|bacana|show(?: de bola)?|massa|top|joia|perfeito|otimo|maravilha|que (?:legal|bom|massa|show)|ta bom|esta bom|ta certo|combinado|tranquilo|interessante)", ("Certo!", "Combinado!")),
    ("errado", r"nao (?:era|e|foi) (?:isso que eu (?:falei|pedi|disse|perguntei|quis dizer)|isso|bem isso|o que eu (?:pedi|quis dizer|falei|perguntei))(?: (?:nao|que eu (?:pedi|queria|quis dizer|perguntei)))?|(?:isso )?(?:esta|ta) errado|errado|errou|(?:voce|vc) (?:errou|entendeu (?:errado|tudo errado)|nao (?:entendeu|entende)(?: nada)?)",
     ("Desculpe, entendi errado. Pode dizer de outro jeito?",)),
    ("quem sou", r"quem (?:e|eh) (?:voce|vc)|o que (?:voce|vc) (?:e|eh)|(?:qual (?:e |eh )?(?:o )?)?seu nome|como (?:voce|vc) se chama|se apresent[ae]", ("Sou o Jarvis, um assistente de voz que funciona aqui no seu computador.",)),
    ("criador", r"quem (?:te |foi que te )(?:criou|fez|inventou|programou)|quem (?:criou|fez|inventou|programou) (?:voce|vc)|quem (?:e|eh) (?:o )?seu (?:criador|dono|pai)", ("Sou um projeto de código aberto, feito para funcionar no seu computador.",)),
    ("robo", r"(?:voce|vc) (?:e|eh) (?:um |uma )?(?:robo|humano|pessoa|gente|real|ia|inteligencia artificial|de verdade)|quantos anos (?:voce|vc) tem|(?:qual (?:e |eh )?(?:a )?)?sua idade|(?:onde (?:voce|vc) mora)|(?:voce|vc) (?:dorme|come|sente|pensa|sonha|tem (?:sentimentos|familia|namorada|corpo))", ("Sou um programa, moro no seu computador e não tenho idade.",)),
    ("gosto", r"(?:qual (?:e |eh )?(?:o |a )?)?(?:seu|sua) (?:time|cor|comida|musica|filme|jogo|animal|banda|cantor)(?: (?:favorit[oa]|preferid[oa]))?|(?:voce|vc) torce (?:para|pra) (?:quem|que time|qual time)", ("Não tenho preferência, sou um programa. E você, qual é o seu?",)),
    ("gosta de mim", r"(?:voce|vc) (?:gosta de mim|me ama|e meu amigo)", ("Gosto de ajudar você. Conte comigo!",)),
    ("riso", r"(?:k{2,}|(?:ha){2,}h?|(?:rs)+|(?:he){2,}|que engracado|muito engracad[oa]|boa essa|essa foi boa)", ("Que bom que gostou!",)),
    ("serio", r"(?:e |eh )?serio(?: mesmo)?|(?:e )?verdade(?: mesmo)?|jura|mentira", ("Foi o que encontrei. Se quiser confirmar, peça para eu pesquisar.",)),
    ("pode perguntar", r"(?:eu )?posso (?:te )?(?:fazer|perguntar) (?:uma (?:pergunta|coisa)|algo)|me ajuda(?: com| em)? (?:uma coisa|algo|aqui)|preciso (?:de )?(?:te )?(?:perguntar|falar|pedir) (?:uma coisa|algo)|tenho uma (?:duvida|pergunta)", ("Claro, pode falar.",)),
    ("sei fazer", r"(?:o )?(?:que|q) (?:mais )?(?:voce|vc) (?:sabe|consegue|pode|faz)(?: fazer)?(?: por mim| para mim)?|(?:me )?ajuda(?: ai)?|(?:voce |vc )?(?:pode|poderia) me ajudar|preciso de ajuda|como (?:voce|vc) (?:funciona|pode (?:me )?ajudar)|(?:quais (?:sao )?)?(?:os )?(?:seus )?comandos",
     ("Vejo o clima, a hora e a cotação, faço contas e pesquiso na internet. Também abro programas, cuido do volume e da música, e guardo tarefas e lembretes. É só pedir.",)),
    ("elogio", rf"{_VOCE}(?:legal|demais|incrivel|otimo|bom|boa|inteligente|esperto|foda|fera|melhor|engracado|top|massa|lindo|fofo|gente boa)|(?:eu )?(?:te amo|amo (?:voce|vc)|gosto (?:muito )?de (?:voce|vc)|te adoro)|(?:muito bem|bom trabalho|mandou bem|parabens|boa|boa jarvis|arrasou)",
     ("Obrigado! Fico feliz em ajudar.", "Valeu! Conte comigo.")),
    ("critica", rf"{_VOCE}(?:burro|chato|ruim|pessimo|inutil|lento|idiota|besta|feio|lerdo|horrivel)|(?:que |seu |sua )?(?:burro|inutil|idiota)|(?:voce|vc) nao (?:serve (?:para|pra) nada|ajuda em nada)|(?:te |eu te )odeio", ("Desculpe. Me diga o que deu errado e eu tento de novo.",)),
    ("tedio", rf"{_EU}(?:entediad[oa]|tedio|sem nada (?:para|pra) fazer|de bobeira)|que tedio|(?:nao tenho|sem) nada (?:para|pra) fazer|me (?:diverte|distrai|anima)|o que (?:eu )?(?:posso fazer|faco) (?:agora|hoje|para passar o tempo|quando (?:estou|to) entediado)",
     ("Vamos resolver isso. Peça uma piada, uma curiosidade ou uma música.",)),
    ("triste", rf"{_EU}(?:triste|mal|chatead[oa]|deprimid[oa]|para baixo|pra baixo|desanimad[oa]|sozinh[oa]|ansios[oa]|nervos[oa]|estressad[oa]|preocupad[oa]|medo)(?: com (?:a |o |as |os )?(?:prova|trabalho|escola|faculdade|entrevista|tudo|vida))?|(?:hoje )?(?:o )?(?:meu )?(?:dia )?(?:foi|esta sendo) um dia (?:ruim|pessimo|horrivel|dificil)|(?:meu )?dia (?:foi|esta sendo|ta sendo) (?:ruim|pessimo|horrivel|dificil)|tive um dia (?:ruim|pessimo|horrivel|dificil)",
     ("Sinto muito. Se quiser, me conta o que aconteceu.",)),
    ("feliz", rf"{_EU}(?:feliz|animad[oa]|content[ea]|empolgad[oa])|(?:meu )?dia foi (?:bom|otimo|incrivel)|tive um dia (?:bom|otimo|incrivel)", ("Que bom ouvir isso! Me conta o motivo.",)),
    ("cansado", rf"{_EU}(?:cansad[oa]|sono|preguica|exaust[oa]|mort[oa] de (?:sono|cansaco))|que (?:sono|preguica)|(?:eu )?vou (?:dormir|descansar)(?: agora)?", ("Então descanse um pouco. O que precisar, eu anoto para depois.",)),
    ("fome", rf"{_EU}(?:fome|mort[oa] de fome|famint[oa])|que fome", ("Me diga o que você tem em casa e eu pesquiso uma receita.",)),
    ("frio", rf"{_EU}frio|(?:mas )?que frio", ("Se quiser, eu vejo a previsão do tempo.",)),
    ("calor", rf"{_EU}calor|(?:mas )?que calor", ("Beba bastante água! Se quiser, eu vejo a previsão do tempo.",)),
    ("doente", rf"{_EU}(?:doente|dor de cabeca|dor|febre|gripe|gripad[oa])", ("Melhoras! Descanse e beba água. Se piorar ou não passar, procure um médico.",)),
    ("cantar", r"(?:voce (?:sabe|pode) )?(?:canta|cante|cantar)(?: (?:uma musica|algo|alguma coisa|para mim|pra mim))*", ("Cantar eu não sei, mas posso procurar uma música para você. É só dizer qual.",)),
    ("motivo", r"(?!)", ("Não sei explicar o motivo de cabeça. Peça para eu pesquisar, que eu respondo com a fonte.",)),
    ("natal", r"(?:um )?feliz natal(?: para (?:voce|vc))?|boas festas", ("Feliz Natal para você e sua família!",)),
    ("ano novo", r"(?:um )?feliz ano novo|feliz 20\d\d", ("Feliz ano novo! Que seja um ótimo ano para você.",)),
    ("piada", rf"{_CONTA}(?:uma |outra |mais uma |alguma )?piada(?: (?:boa|engracada|curta|nova))?|me faz rir", (
        "Por que o livro de matemática vivia triste? Porque tinha muitos problemas.",
        "O que o zero disse para o oito? Belo cinto!",
        "Por que o computador foi ao médico? Porque pegou um vírus.",
        "O que é um pontinho amarelo no céu? Um yellowcóptero.",
        "Qual é o cúmulo da rapidez? Fechar a gaveta com a chave dentro.",
        "O que o pato disse para a pata? Vem quá!",
        "Por que a plantinha não foi ao médico? Porque só tinha médico de plantão.",
        "O que a impressora disse para a outra? Essa folha é sua ou é impressão minha?")),
    ("curiosidade", rf"{_CONTA}(?:uma |outra |mais uma |alguma )?(?:curiosidade|(?:coisa|algo) (?:interessante|legal|curios[oa]))|me (?:ensina|surpreende)(?: (?:algo|alguma coisa)(?: novo| nova)?)?", (
        "O polvo tem três corações e o sangue azul.",
        "Um dia em Vênus dura mais que um ano em Vênus.",
        "O mel bem guardado pode durar muitos anos sem estragar.",
        "A luz do Sol leva cerca de 8 minutos para chegar até nós.",
        "As bananas são levemente radioativas, por causa do potássio, mas não fazem mal nenhum.",
        "O coração da baleia-azul pesa mais de 100 quilos.",
        "O Brasil faz fronteira com quase todos os países da América do Sul, menos Chile e Equador.")),
)]
_MOEDA = re.compile(r"(?:(?:joga|jogue|lanca|gira|tira) (?:uma |a )?(?:moeda|cara ou coroa)|cara ou coroa)")
_DADO = re.compile(r"(?:joga|jogue|lanca|rola|role) (?:um |o )?dado")
_NUMERO = re.compile(rf"{_SORTEIA}(?:um )?numero(?: (?:aleatorio|qualquer))?(?: (?:de|entre) (\d{{1,9}}) (?:a|e|ate) (\d{{1,9}}))?")
_NOME = re.compile(r"\s*(?:(?:oi|olá|ola)\W+)?(?:(?:o )?meu nome é|(?:eu )?me chamo|pode me chamar de)\s+([^\W\d_]{2,}(?: [^\W\d_]{2,}){0,2})\s*[.!]?\s*", re.I)
_REPETE = re.compile(r"(?:(?:pode |poderia )?(?:repete|repetir|repita)(?: (?:isso|por favor|de novo|a pergunta|a resposta|o que (?:voce|vc) (?:disse|falou)))*|(?:fala|fale|diz|diga)(?: isso)? (?:de novo|novamente|outra vez)|(?:o )?que (?:foi )?(?:que )?(?:voce|vc) (?:disse|falou)"
                     r"|nao (?:entendi|ouvi|escutei)(?: (?:nada|direito|bem|o que (?:voce|vc) (?:disse|falou)))?|ha+n?|hein|como(?: e| assim)?|oi que|(?:o )?que)")
_OUTRA = re.compile(r"(?:(?:me )?(?:conta|conte|fala|diz|manda) )?(?:outra|mais uma)(?: vez)?|de novo")

_ultimo = ""        # assunto anterior, para "conta outra"
_ditas: dict[str, str] = {}  # última resposta de cada assunto, para não repetir em seguida


def _limpo(texto: str) -> str:
    """Sem acentos, pontuação, cortesia e o nome do assistente."""
    t = " ".join(re.sub(r"[^\w\s]", " ", simples(texto)).split())
    t = re.sub(r"\b(?:por favor|por gentileza)\b", " ", t)
    t = re.sub(r"^ *(?:(?:ah|poxa|nossa|cara(?! ou)|desculpa|desculpe|perdao|entao) )+(?=\w)", "", re.sub(r"(?<=\w\w\w) ai *$", "", t))
    sem_nome = " ".join(re.sub(r"\bjarvis\b", " ", t).split())
    return sem_nome or " ".join(t.split())


def mudou_de_assunto() -> None:
    global _ultimo
    _ultimo = ""


def pede_repetir(texto: str) -> bool:
    return bool(_REPETE.fullmatch(_limpo(texto)))


def assunto(texto: str) -> tuple | None:
    """(assunto, dados...) quando a frase inteira é conversa conhecida; None deixa para os comandos e o modelo."""
    t = _limpo(texto)
    if _MOEDA.fullmatch(t):
        return ("moeda",)
    if _DADO.fullmatch(t):
        return "numero", "1", "6"
    if m := _NUMERO.fullmatch(t):
        return "numero", m.group(1) or "1", m.group(2) or "100"
    if m := _NOME.fullmatch(texto):
        return "prazer", m.group(1)
    if _OUTRA.fullmatch(t) and _ultimo in ("piada", "curiosidade", "moeda"):
        return (_ultimo,)
    if _ultimo == "curiosidade" and re.fullmatch(r"(?:mas )?(?:por que|porque|como assim|explica(?: (?:melhor|isso))?|(?:me )?(?:fala|conta) mais)", t):  # o modelo inventaria o motivo
        return ("motivo",)
    sem_oi = re.sub(r"^(?:oi|ola|opa|e ai) (?=\w)", "", t)
    return next(((nome,) for frase in (t, sem_oi) for nome, padrao, _ in _ASSUNTOS if padrao.fullmatch(frase)), None)


def encerra(texto: str) -> bool:
    """A pessoa se despediu ou pediu silêncio: a conversa por voz termina."""
    return assunto(texto) in (("tchau",), ("quieto",))


def resposta(nome: str, *dados: str) -> str:
    global _ultimo
    _ultimo = nome
    if nome == "moeda":
        return f"Deu {random.choice(('cara', 'coroa'))}."
    if nome == "numero":
        return f"Deu {random.randint(*sorted(map(int, dados)))}."
    if nome == "prazer":
        quem = " ".join(p[:1].upper() + p[1:] for p in dados[0].split())
        return f"Prazer, {quem}! Se quiser que eu guarde, diga: lembra que meu nome é {quem}."
    opcoes = next(r for n, _, r in _ASSUNTOS if n == nome)
    _ditas[nome] = random.choice([r for r in opcoes if r != _ditas.get(nome)] or opcoes)
    return _ditas[nome]
