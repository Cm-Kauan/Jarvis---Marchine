"""Contatos, pedidos de mensagem, confirmação, envio e avisos. Nada é enviado e nenhuma janela é aberta."""
from apoio import TEMP, confere, fim, prefs

import assistente
import claude
import ferramentas as f
import whatsapp as w

prefs.update(whatsapp=True, claude=False)
w.conversas = lambda agora=False: naLista
w.procurar = lambda nome, parar=None: procurados.append(nome) or noAplicativo
naLista, noAplicativo, procurados = [], [], []

# ---------- contatos ----------
for dito, certo in (("11 91234-5678", "5511912345678"), ("(011) 91234 5678", "5511912345678"), ("+55 11 91234-5678", "5511912345678"), ("+351 912 345 678", "351912345678"),
                    ("5511912345678", "5511912345678"), ("912345678", ""), ("não sei", ""), ("190", "")):
    confere(f"número {dito}", w.numero(dito), certo)
vcf = TEMP / "agenda.vcf"
vcf.write_text("BEGIN:VCARD\nVERSION:3.0\nFN:Gabriel\nTEL;TYPE=CELL:11 91111-1111\nEND:VCARD\nBEGIN:VCARD\nFN:Gabriel Lucas Mercado\nitem1.TEL:+55 11 92222-2222\nEND:VCARD\n"
               "BEGIN:VCARD\nFN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Jos=C3=A9 =C3=82ngelo\nTEL;CELL:11933333333\nEND:VCARD\nBEGIN:VCARD\nFN:Sem Telefone\nEND:VCARD\n", encoding="utf-8")
confere("importa vcf", w.importar(vcf), 3)
tabela = TEMP / "google.csv"
tabela.write_text("First Name,Last Name,Phone 1 - Label,Phone 1 - Value\nGabriel,Venturim,Mobile,+55 27 94444-4444 ::: +55 27 3333-3333\nVazio,,,\n", encoding="utf-8")
confere("importa csv do Google", (w.importar(tabela), [c.nome for c in w.achar("gabriel")]), (1, ["Gabriel", "Gabriel Venturim", "Gabriel Lucas Mercado"]))
confere("acha sem acento", [c.numero for c in w.achar("jose angelo")], ["5511933333333"])
confere("arquivo sem contatos", w.importar(TEMP / "agenda.vcf") and w.guardar([]), 0)
w.guardar([w.Contato("Ana Souza", "5511955555555")])

# ---------- frases ----------
def pedido(frase):
    p = f.entender_pedidos(frase)
    return (p[0][0].__name__, *p[0][1:]) if p else None


E, R = "enviar_mensagem", "responder_mensagem"
for frase, certo in (
        ("Manda mensagem pro José Ângelo perguntando se ele vai estar em casa mais tarde.", (E, "José Ângelo", "perguntando se ele vai estar em casa mais tarde", "sim")),
        ("Manda mensagem para o Gabriel, perguntando se ele vem hoje.", (E, "Gabriel", "perguntando se ele vem hoje", "sim")), ("manda uma mensagem pro Gabriel", (E, "Gabriel", "", "")), ("Jarvis, envia um zap para a Ana: já estou chegando", (E, "Ana", "já estou chegando", "")),
        ("manda mensagem no WhatsApp pra Ana dizendo que eu vou atrasar", (E, "Ana", "dizendo que eu vou atrasar", "sim")),
        ("manda mensagem pra Ana Souza já estou indo aí", (E, "Ana Souza", "já estou indo aí", "")), ("manda oi pra Ana", (E, "Ana", "oi", "")),
        ("manda feliz aniversário pro Carlos no WhatsApp", (E, "Carlos", "feliz aniversário", "")), ("avisa a Ana que eu cheguei", (E, "Ana", "que eu cheguei", "sim")),
        ("pergunta pro Gabriel se ele vem", (E, "Gabriel", "perguntando se ele vem", "sim")), ("abre o WhatsApp e manda mensagem pra Ana", (E, "Ana", "", "")),
        ("manda uma mensagem", (E, "", "", "")), ("lê minhas mensagens", ("ler_mensagens",)), ("tem mensagem nova?", ("ler_mensagens",)), ("quem me mandou mensagem?", ("ler_mensagens",)),
        ("responde a Ana que eu já vou", (R, "Ana", "que eu já vou", "sim")), ("responde: combinado", (R, "", "combinado", "")), ("o que eu respondo?", ("sugerir_resposta", "")),
        ("o que eu respondo pra Ana?", ("sugerir_resposta", "ana")), ("salva o contato Bia, 11 96666-6666", ("salvar_contato", "Bia", "11 96666-6666"))):
    confere(f"frase: {frase}", pedido(frase), certo)
for frase in ("pergunta ao Claude se vai chover", "diga para mim que horas são", "manda um email pra Ana", "o que é uma mensagem criptografada?", "avisa a todos que acabou",
              "como mandar mensagem para um número novo?", "manda a foto pra Ana", "responde essa pergunta", "me fala que dia é hoje"):
    confere(f"não é mensagem: {frase}", (pedido(frase) or ("",))[0] in (E, R, "ler_mensagens", "sugerir_resposta"), False)

# ---------- conversa inteira ----------
enviadas = []
w.enviar = lambda contato, texto, parar=None: enviadas.append((contato.nome, contato.numero, texto)) or "enviada"


def dialogo(*falas):
    a = assistente.Assistente(lambda *x: None, lambda v: None)
    a.pref = dict(prefs) | {"conversas": False}
    a._gerar = lambda *x, **k: {"content": "MODELO"}
    enviadas.clear()
    return [a.perguntar(fala) for fala in falas]


ditas = dialogo("manda mensagem pro Gabriel", "esse terceiro aí", "e aí, cara, tá fazendo o que hoje?", "sim")
confere("como no vídeo: qual, o quê, posso", ditas, ["Qual Gabriel? 1, Gabriel; 2, Gabriel Venturim; 3, Gabriel Lucas Mercado.", "O que eu mando para Gabriel Lucas Mercado?",
                                                     "Para Gabriel Lucas Mercado: “E aí, cara, tá fazendo o que hoje?” Posso mandar?", "Enviei para Gabriel Lucas Mercado."])
confere("mandou para o número certo", enviadas, [("Gabriel Lucas Mercado", "5511922222222", "E aí, cara, tá fazendo o que hoje?")])
for escolha, nome in (("o Venturim", "Gabriel Venturim"), ("2", "Gabriel Venturim"), ("Gabriel", "Gabriel"), ("o último", "Gabriel Lucas Mercado")):
    confere(f"escolha: {escolha}", dialogo("manda mensagem pro Gabriel: oi", escolha)[1], f"Para {nome}: “Oi” Posso mandar?")
confere("escolha que não existe não manda", (dialogo("manda mensagem pro Gabriel: oi", "o Pedro", "sim")[1], enviadas), ("Não entendi qual contato é, então não mandei nada.", []))
for nao in ("não", "não manda", "espera", "cancela", "deixa pra lá", "hum", "pode não", "sim, mas espera"):
    dialogo("manda oi pra Ana", nao)
    confere(f"não manda com: {nao}", enviadas, [])
for sim in ("sim", "pode mandar", "manda", "isso", "Claro!"):
    dialogo("manda oi pra Ana", sim)
    confere(f"manda com: {sim}", enviadas, [("Ana Souza", "5511955555555", "Oi")])
confere("troca o texto e confirma de novo", dialogo("manda oi pra Ana", "muda para bom dia")[1], "Para Ana Souza: “Bom dia” Posso mandar?")
confere("trocar não envia", enviadas, [])
confere("contato novo", dialogo("manda mensagem pra Bia: oi", "11 96666 6666")[1], "Para Bia: “Oi” Posso mandar?")
confere("contato novo fica guardado", [c.numero for c in w.achar("bia")], ["5511966666666"])
confere("sem Claude, usa o que foi dito", dialogo("avisa a Ana que eu cheguei")[0], "Para Ana Souza: “Eu cheguei” Posso mandar?")
claude.pronto, claude.uma_vez = lambda: True, lambda instrucao, texto: vistos.append(texto) or "Você vai estar em casa hoje mais tarde?"
vistos = []
confere("com Claude, reescreve", dialogo("Manda mensagem pro José Ângelo perguntando se ele vai estar em casa")[0], "Para José Ângelo: “Você vai estar em casa hoje mais tarde?” Posso mandar?")
confere("o nome do contato não vai junto", "Ângelo" in vistos[0], False)
claude.pronto = lambda: False
noAplicativo[:] = [w.Contato("Rui Prado", "")]
confere("sem contato importado, acha no aplicativo", (dialogo("manda mensagem pro Rui dizendo que eu cheguei", "sim"), enviadas), (["Para Rui Prado: “Eu cheguei” Posso mandar?", "Enviei para Rui Prado."], [("Rui Prado", "", "Eu cheguei")]))
noAplicativo[:] = [w.Contato("Rui Prado", ""), w.Contato("Rui Tio", "")]
confere("dois com o nome: pergunta qual", dialogo("manda mensagem pro Rui: oi", "o tio")[1], "Para Rui Tio: “Oi” Posso mandar?")
noAplicativo.clear()
confere("ninguém com o nome: pede o número", "não tenho o número" in dialogo("manda mensagem pro Zeca: oi")[0])
confere("Discord desligado", dialogo("manda mensagem no Discord pro Rafa: bora jogar")[0][:20], "Isso está desligado ")
prefs["discord"] = True
escritas = []
f.discord.preparar = lambda nome, texto, parar=None: escritas.append((nome, texto)) or "Rafa"
confere("Discord pergunta antes", dialogo("manda mensagem no Discord pro Rafa: bora jogar", "não")[0], "No Discord, para Rafa: “Bora jogar” Posso escrever?")
confere("não escreve com não", escritas, [])
confere("Discord deixa o Enter para a pessoa", (dialogo("manda bora jogar pro Rafa no Discord", "pode")[1], escritas), ("Escrevi para Rafa no Discord. Confira e aperte Enter para enviar.", [("Rafa", "Bora jogar")]))
claude.pronto = lambda: True
prefs["whatsapp"] = False
confere("desligado não prepara nada", (dialogo("manda oi pra Ana", "sim")[0][:20], enviadas), ("Isso está desligado ", []))
prefs["whatsapp"] = True

# ---------- avisos ----------
chegaram = []
vigia = w.Vigia(chegaram.append)
vigia.conferir([(1, "WhatsApp", ["Antiga", "não conta"])])
vigia.conferir([(1, "WhatsApp", ["Antiga", "não conta"]), (2, "WhatsApp", ["Ana Souza", "Você vem hoje?"]), (3, "WhatsApp", ["WhatsApp", "Verificando mensagens"]), (4, "WhatsApp", ["só um texto"])])
vigia.conferir([(2, "WhatsApp", ["Ana Souza", "Você vem hoje?"])])
confere("só a mensagem nova, uma vez", chegaram, [w.Mensagem("Ana Souza", "Você vem hoje?")])
confere("lê as mensagens", dialogo("lê minhas mensagens")[0], "Ana Souza disse: Você vem hoje?.")
confere("responde a última", dialogo("responde: já estou indo", "pode")[0:2], ["Para Ana Souza: “Já estou indo” Posso mandar?", "Enviei para Ana Souza."])
w.recebidas.append(w.Mensagem("Rafa", "bora jogar", "Discord"))
confere("diz de qual aplicativo veio", "Rafa, no Discord, disse: bora jogar." in dialogo("lê minhas mensagens")[0])
for texto, escondido in (("Seu código de verificação é 482 913", True), ("482913 is your login code", True), ("A senha do wifi é 12345678", True), ("chego 18:30, mesa 12", False), ("me liga no 11 91234-5678", False)):
    confere(f"código não é lido: {texto}", w.sem_segredo(texto) == w.ESCONDIDA, escondido)
for app, pode in (("Discord", True), ("Outlook", True), ("Nubank", False), ("Microsoft Authenticator", False), ("Bitwarden", False), ("Banco do Brasil", False), ("", False)):
    confere(f"pode ler avisos de {app or 'ninguém'}", w.permitido(app), pode)
claude.uma_vez = lambda instrucao, texto: vistos.append(instrucao) or "Vou sim!"
prefs["whatsapp_estilo"] = "sem emoji"
confere("sugere, mas pergunta antes", (dialogo("o que eu respondo?")[0], enviadas, "sem emoji" in vistos[-1]), ("Para Ana Souza: “Vou sim!” Posso mandar?", [], True))
a = assistente.Assistente(lambda *x: None, lambda v: None)
assistente.desempenho.tela_cheia = lambda: True
a.chegou_mensagem(chegaram[0])
confere("em tela cheia, não aparece", a.pedidos.qsize(), 0)
assistente.desempenho.tela_cheia = lambda: False
a.chegou_mensagem(chegaram[0])
confere("fora dela, entra na fila", a.pedidos.get(), ("anunciar", (chegaram[0],)))

# ---------- a janela do WhatsApp, simulada ----------
import importlib  # noqa: E402

confere("lê uma linha com novas", w.ler_linha(["3 mensagens não lidas", "Ana Souza", "14:32"], ["Você vem", "hoje?", "3"]), w.Conversa("Ana Souza", 3, "Você vem hoje?"))
confere("lê o nome com emoji", w.ler_linha(["Mãe", "🤍", "Ontem"], ["Foto"]), w.Conversa("Mãe 🤍", 0, "Foto"))
importlib.reload(w)
confere("emoji distingue contatos", (w._mesmo_nome("Mãe🤍", "Mãe 🤍"), w._mesmo_nome("Mãe", "Mãe 🤍")), (True, False))
achadas = [w.Conversa("Ana Souza"), w.Conversa("Ana Lima"), w.Conversa("Mariana"), w.Conversa("Ana Souza")]
confere("procura por palavra inteira, sem repetir", [c.nome for c in w._servem("a Ana", achadas)], ["Ana Lima", "Ana Souza"])


class Tela:
    """Faz as vezes da janela: qual conversa está aberta, o que há no campo e quem está na frente."""

    def __init__(self, aberta="Ana", campo="", frente=True, linhas=("Ana",), erra=False):
        self.aberta, self.campo, self.frente, self.linhas, self.erra, self.enters = aberta, campo, frente, linhas, erra, 0
        w._na_frente, w._pronta = lambda: self.frente, lambda: self.frente
        w._campo = lambda: ("campo", self.aberta) if self.aberta else None
        w._texto = lambda _: self.campo
        w._linhas = lambda _: [(w.Conversa(n), n) for n in self.linhas]
        w._janela, w._buscar = lambda: None, lambda nome, parar: []
        w._clicar = self.clicar
        w.janelas.escrever = lambda texto: setattr(self, "campo", self.campo + texto)
        w.janelas.teclas = self.teclas

    def clicar(self, peca):
        if peca in self.linhas:
            self.aberta = "Outra pessoa" if self.erra else peca
        return self.frente

    def teclas(self, *codigos):
        if codigos == (w.ENTER,):
            self.enters += 1
            self.campo = ""


passos = []
w.os = type("so", (), {"startfile": staticmethod(passos.append)})
w.ESPERA_ABRIR = 0.5
ana, numero = w.Contato("Ana", ""), w.Contato("Ana", "5511955555555")
for nome, tela, quem, certo in (
        ("outra janela na frente", dict(frente=False, campo="oi & tchau"), numero, "pronta"), ("campo com outro texto", dict(campo="rascunho antigo"), numero, "pronta"),
        ("campo vazio", {}, numero, "pronta"), ("pessoa que não está na lista", dict(aberta="", linhas=("Bia",)), ana, "nada"),
        ("abriu a conversa errada", dict(aberta="", erra=True), ana, "nada"), ("já havia um rascunho", dict(campo="rascunho"), ana, "nada")):
    falsa = Tela(**tela)
    confere(f"não aperta Enter: {nome}", (w.enviar(quem, "oi & tchau"), falsa.enters), (certo, 0))
confere("rascunho da pessoa fica como estava", falsa.campo, "rascunho")
falsa = Tela(campo="oi & tchau\u200b\n")
confere("pelo número: aperta uma vez e confirma", (w.enviar(numero, "oi & tchau"), falsa.enters), ("enviada", 1))
confere("endereço", passos[-1], "whatsapp://send?phone=5511955555555&text=oi%20%26%20tchau")
falsa = Tela(aberta="Bia", linhas=("Bia", "Ana"))
confere("pelo nome: abre a conversa certa e envia", (w.enviar(ana, "oi"), falsa.aberta, falsa.enters), ("enviada", "Ana", 1))

# ---------- Discord ----------
import discord  # noqa: E402

for titulo, certo in (("@Rafa - Discord", "Rafa"), ("(3) @Rafa Lima - Discord", "Rafa Lima"), ("#geral | Servidor - Discord", ""), ("Amigos - Discord", ""), ("@Rafaela - Discord", "")):
    discord.janelas.titulo_na_frente, discord.janelas.programa_na_frente = (lambda v=titulo: v), (lambda: "discord.exe")
    confere(f"Discord, com quem é: {titulo}", discord._aberta_com("rafa"), certo)
fim()
