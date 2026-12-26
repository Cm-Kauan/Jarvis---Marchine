"""Testa a memória em um cofre temporário; não usa o modelo."""
from apoio import TEMP, confere, fim, prefs

import ferramentas as f
import memoria as m

cofre = TEMP / "cofre"


def diz(texto):
    r = f.comando_direto(texto)
    return r and r[1]


confere("lembrar fato", diz("Lembra que eu gosto de café sem açúcar."), "Certo, vou lembrar disso.")
confere("vai para o perfil", "- Eu gosto de café sem açúcar (" in (cofre / "Perfil.md").read_text(encoding="utf-8"))
confere("não repete", diz("Jarvis, lembre que eu gosto de cafe sem acucar"), "Isso eu já tinha guardado.")
diz("Lembra que minha irmã se chama Ana Souza e mora em Recife")
confere("pessoa ganha nota", (cofre / "Pessoas/Ana Souza.md").exists())
diz("Guarde que meu projeto Horta Viva começa em março")
confere("projeto ganha nota", (cofre / "Projetos/Horta Viva.md").exists())
diz("Lembra que eu almoço com Ana Souza aos domingos")
confere("cria link", "[[Ana Souza]]" in (cofre / "Perfil.md").read_text(encoding="utf-8"))
diz("Ana Souza não importa")
diz("Lembra que Ana Souza é alérgica a camarão")
confere("fato vai para a pessoa conhecida", "camarão" in (cofre / "Pessoas/Ana Souza.md").read_text(encoding="utf-8"))
confere("ideia", diz("Anota uma ideia: aplicativo de receitas"), "Ideia anotada.")
confere("diário", diz("Escreve no diário que hoje eu corri 5 km"), "Anotei no diário de hoje.")
confere("me lembra de = tarefa", "lista" in diz("Me lembra de comprar pão"))
confere("ver tarefas", diz("Quais são as minhas tarefas?"), "Você tem 1 tarefa: Comprar pão.")
confere("concluir", diz("Concluí a tarefa comprar pão"), "Marquei como feita: Comprar pão.")
confere("lista vazia", diz("O que eu tenho para fazer?"), "Sua lista de tarefas está vazia.")
confere("recusa senha", "sensível" in diz("Lembra que a minha senha do banco é abacaxi"))
confere("recusa cartão", "sensível" in diz("Lembra que meu cartão é 4111 1111 1111 1111"))
confere("nada sensível gravado", any("abacaxi" in p.read_text(encoding="utf-8") for p in cofre.rglob("*.md")), False)
confere("busca", m.buscar("onde mora a Ana?")[0].assunto, "Ana Souza")
confere("contexto traz perfil", "café" in m.contexto("me sugere uma bebida"))
confere("consulta", f.comando_direto("O que você sabe sobre a Ana Souza?")[0], "dados")
confere("consulta sobre mim", f.comando_direto("O que você sabe sobre mim?")[0], "dados")
confere("assunto fora da memória fica com o modelo", f.comando_direto("O que você sabe sobre buracos negros?"), None)
confere("pergunta pessoal vem da memória", f.comando_direto("Onde a minha irmã mora?")[0], "dados")
confere("meu nome vem da memória", f.comando_direto("Qual é o meu nome?")[0], "dados")
confere("pergunta geral não vem", f.comando_direto("Qual o melhor horário para eu tomar sol?"), None)
confere("vazamento barrado", m.sem_vazar("restaurantes Ana Souza camarão", "Procura restaurantes"), False)
confere("termo dito é permitido", m.sem_vazar("camarão receitas", "receitas de camarão"))
visto = []
original, f.FUNCOES["pesquisar_internet"] = f.pesquisar_internet, lambda busca="": visto.append(busca) or ("fala", "")
f.FUNCOES["pesquisar_internet"].__name__ = "pesquisar_internet"
f.usar("pesquisar_internet", {"busca": "presente para Ana Souza alérgica"}, "Me dá uma ideia de presente")
confere("busca do modelo usa a fala do usuário", visto, ["Me dá uma ideia de presente"])
l = m.buscar("café açúcar")[0]
confere("corrigir", m.corrigir(l, "Eu gosto de chá"))
confere("linha antiga não é mais alterável", m.corrigir(l, "x"), False)
p = f.comando_direto("Esquece que eu gosto de chá")
confere("esquecer pede confirmação", p[0], "pergunta")
confere("não confirma", p[2]("não")[1], "Tudo bem, continuo lembrando.")
confere("esquece", p[2]("sim")[1].startswith("Pronto"))
confere("saiu da memória", m.buscar("chá"), [])
confere("ficou no arquivo", "chá" in (cofre / "Arquivo/Esquecidas.md").read_text(encoding="utf-8"))
nota = cofre / "Viagens.md"
nota.write_text("---\r\ntags: x\r\n---\r\n# Viagens\r\n\r\n- Lisboa em julho\r\n", encoding="utf-8", newline="")
confere("lê nota feita no Obsidian", m.buscar("Lisboa")[0].texto, "Lisboa em julho")
confere("nome perigoso", m._nome_de_arquivo("..\\..\\a:b"), "ab")
prefs["memoria"] = False
confere("permissão desligada", "desligado" in diz("Lembra que eu gosto de uva"))
prefs["memoria"] = True
for frase in ("Você lembra que dia foi a independência?", "Lembra de mim?", "Esquece isso aí, deixa pra lá", "Grava um vídeo", "Anota"):
    f._ultima = None
    confere(f"não confunde: {frase}", (f.comando_direto(frase) or ("",))[0] not in ("pergunta",))
confere("nada fora do cofre", sorted(x.name for x in TEMP.iterdir()), ["cofre"])
fim()
