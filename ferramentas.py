"""O que o assistente pode fazer além de conversar.

Cada ferramenta devolve ("fala", texto pronto), ("dados", material para o modelo
resumir) ou ("pergunta", texto, continuação). Não há ferramenta para apagar
arquivos nem para executar comandos livres, de propósito.
"""

from __future__ import annotations

import ctypes
import difflib
import json
import os
import re
import subprocess
import time
import unicodedata
import webbrowser
from datetime import date, datetime
from pathlib import Path

import httpx

import preferencias

CASA = Path.home()
PASTAS = {"documentos": CASA / "Documents", "area de trabalho": CASA / "Desktop", "downloads": CASA / "Downloads",
          "imagens": CASA / "Pictures", "videos": CASA / "Videos", "musicas": CASA / "Music"}
PASTAS_DE_BUSCA = [PASTAS["documentos"], PASTAS["area de trabalho"], PASTAS["downloads"]]
SITES = {"youtube": "https://www.youtube.com", "google": "https://www.google.com", "gmail": "https://mail.google.com",
         "instagram": "https://www.instagram.com", "facebook": "https://www.facebook.com", "netflix": "https://www.netflix.com",
         "twitch": "https://www.twitch.tv", "github": "https://github.com", "tiktok": "https://www.tiktok.com",
         "twitter": "https://x.com", "whatsapp web": "https://web.whatsapp.com", "mercado livre": "https://www.mercadolivre.com.br"}
LEGIVEIS = {".txt", ".md", ".csv", ".pdf", ".docx"}
ABRIVEIS = LEGIVEIS | {".xlsx", ".pptx", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".wav", ".mp4", ".mkv", ".mov"}
IGNORAR = {"node_modules", ".git", ".venv", "venv", "dist", "build", "__pycache__"}
SEGREDOS = re.compile(r"senha|password|credential|secret|token|\.env|private|recovery|backup.?code", re.I)
SEM_JANELA = subprocess.CREATE_NO_WINDOW
user32 = ctypes.windll.user32


def simples(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s.]", " ", "".join(c for c in texto if not unicodedata.combining(c)))).strip()


# ---------- internet ----------
CEU = {0: "céu limpo", 1: "céu quase limpo", 2: "parcialmente nublado", 3: "nublado", 45: "neblina", 48: "neblina",
       51: "garoa fraca", 53: "garoa", 55: "garoa forte", 61: "chuva fraca", 63: "chuva", 65: "chuva forte",
       71: "neve fraca", 73: "neve", 75: "neve forte", 80: "pancadas de chuva fracas", 81: "pancadas de chuva",
       82: "pancadas de chuva fortes", 95: "tempestade", 96: "tempestade com granizo", 99: "tempestade com granizo"}


def previsao_do_tempo(cidade: str = "", dia: str = "hoje"):
    salva = preferencias.ler().get("cidade", "")
    cidade = cidade.strip() or salva
    if not cidade:
        return "pergunta", "De qual cidade?", lambda resposta: previsao_do_tempo(nome_da_cidade(resposta), dia)
    achados = httpx.get("https://geocoding-api.open-meteo.com/v1/search", timeout=10,
                        params={"name": cidade.split(",")[0], "count": 5, "language": "pt"}).json().get("results")
    if not achados:
        return "fala", f"Não encontrei a cidade {cidade}."
    lugar = achados[0]
    if not salva:
        preferencias.guardar(cidade=lugar["name"])
    d = httpx.get("https://api.open-meteo.com/v1/forecast", timeout=10, params={
        "latitude": lugar["latitude"], "longitude": lugar["longitude"], "timezone": "auto", "forecast_days": 2,
        "current": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"}).json()
    i = 1 if "amanh" in simples(dia) else 0
    dd = d["daily"]
    minima, maxima, chuva = (round(dd[c][i] or 0) for c in ("temperature_2m_min", "temperature_2m_max", "precipitation_probability_max"))
    if i:
        inicio = f"Amanhã em {lugar['name']}: {CEU.get(dd['weather_code'][1], 'tempo variável')}"
    else:
        agora = d["current"]
        inicio = f"Agora em {lugar['name']} faz {round(agora['temperature_2m'])} graus, {CEU.get(agora['weather_code'], 'tempo variável')}"
    return "fala", f"{inicio}. Mínima de {minima} e máxima de {maxima} graus, com {chuva}% de chance de chuva."


def nome_da_cidade(texto: str) -> str:
    texto = re.sub(r"^\W*(eu )?(moro em|estou em|sou de|aqui em|é em|é|em|de|na|no)\s+", "", texto.strip(), flags=re.I)
    return texto.strip(" .!?,")


def definir_cidade(cidade: str = ""):
    preferencias.guardar(cidade=nome_da_cidade(cidade))
    return "fala", f"Certo, sua cidade agora é {nome_da_cidade(cidade)}."


def pesquisar_internet(busca: str = ""):
    from ddgs import DDGS

    achados = []
    for buscador in ("brave", "bing", "google", "yahoo"):  # sem chave; o primeiro que responder
        try:
            achados = DDGS(timeout=6).text(busca, region="br-pt", max_results=6, backend=buscador)
        except Exception as erro:
            print("Busca:", buscador, type(erro).__name__)
        if achados:
            break
    if not achados:
        return "fala", "Não encontrei nada na internet sobre isso."
    return "dados", "\n".join(f"- {a['title']}: {a['body'][:450]}" for a in achados)


# ---------- arquivos (somente leitura) ----------
def _arquivos(extensoes):
    for pasta in PASTAS_DE_BUSCA:
        for raiz, subpastas, nomes in os.walk(pasta):
            subpastas[:] = [s for s in subpastas if s.lower() not in IGNORAR and not s.startswith(".")]
            for nome in nomes:
                caminho = Path(raiz, nome)
                if caminho.suffix.lower() in extensoes and not SEGREDOS.search(nome):
                    yield caminho


def _texto(caminho: Path) -> str:
    try:
        if caminho.stat().st_size > 20_000_000:
            return ""
        if caminho.suffix.lower() == ".pdf":
            import pdfplumber

            with pdfplumber.open(caminho) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages[:30])
        if caminho.suffix.lower() == ".docx":
            import docx

            return "\n".join(p.text for p in docx.Document(str(caminho)).paragraphs)
        return caminho.read_text(encoding="utf-8", errors="replace")[:300_000]
    except Exception as erro:
        print("Não li", caminho.suffix, type(erro).__name__)
        return ""


COMUNS = {"meu", "meus", "minha", "minhas", "arquivo", "arquivos", "documento", "documentos", "sobre", "que", "com",
          "para", "uma", "dos", "das", "pasta", "pdf", "qual", "diz", "dizem", "procura", "procure", "nos", "meus", "tem", "falam", "fala", "busca", "como"}


def _palavras(busca: str) -> list[str]:
    # corta o final para casar "finanças" com "financeiro"
    return [p[:6] for p in simples(busca).split() if len(p) > 2 and p not in COMUNS]


def procurar_arquivos(busca: str = ""):
    palavras = _palavras(busca)
    if not palavras:
        return "pergunta", "Que arquivo você procura?", procurar_arquivos
    limite, notas = time.monotonic() + 15, []
    for caminho in _arquivos(LEGIVEIS):
        if time.monotonic() > limite:
            break
        texto = _texto(caminho)
        nome, corpo = simples(str(caminho.relative_to(CASA))), simples(texto)
        nota = sum(5 * (p in nome) + min(corpo.count(p), 5) for p in palavras)
        presentes = sum(p in nome or p in corpo for p in palavras)
        if presentes == len(palavras) or (len(palavras) > 2 and presentes >= len(palavras) * 0.6):
            notas.append((nota, caminho, texto))
    if not notas:
        return "fala", "Não encontrei nada sobre isso nos seus documentos."
    notas.sort(key=lambda n: -n[0])
    return "dados", "\n\n".join(f"Arquivo {c.name} (pasta {c.parent.name}):\n{_trecho(t, palavras)}" for _, c, t in notas[:3])


def _trecho(texto: str, palavras: list[str], tamanho: int = 1300) -> str:
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    boas = [i for i, l in enumerate(linhas) if any(p in simples(l) for p in palavras)]
    escolhidas = sorted({j for i in boas[:8] for j in range(i, min(i + 3, len(linhas)))}) or range(min(12, len(linhas)))
    return "\n".join(linhas[i][:300] for i in escolhidas)[:tamanho]


def abrir_arquivo(nome: str = ""):
    palavras = _palavras(nome)
    melhor, nota = None, 0
    for caminho in _arquivos(ABRIVEIS):
        n = sum(p in simples(caminho.name) for p in palavras)
        if n > nota:
            melhor, nota = caminho, n
    if melhor is None:
        return "fala", f"Não encontrei o arquivo {nome}."
    os.startfile(melhor)
    return "fala", f"Abrindo {melhor.stem}."


# ---------- computador ----------
_aplicativos: dict[str, tuple[str, str]] = {}


def _listar_aplicativos() -> dict[str, tuple[str, str]]:
    if not _aplicativos:
        saida = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | Select-Object Name,AppID | ConvertTo-Json"],
            capture_output=True, encoding="utf-8", creationflags=SEM_JANELA, timeout=30).stdout
        for a in json.loads(saida):
            if not re.search(r"uninstall|desinstalar", a["Name"], re.I):
                _aplicativos.setdefault(simples(a["Name"]), (a["Name"], a["AppID"]))
    return _aplicativos


APELIDOS = {"navegador": "google chrome", "chrome": "google chrome", "vscode": "visual studio code", "vs code": "visual studio code",
            "zap": "whatsapp", "explorador": "explorador de arquivos", "arquivos": "explorador de arquivos", "configuracao": "configuracoes",
            "loja": "microsoft store", "cmd": "prompt de comando", "red dead": "red dead redemption 2", "epic games": "epic games launcher",
            "minecraft": "minecraft launcher"}


def _achar(nome: str, opcoes) -> str | None:
    nome = APELIDOS.get(nome, nome)
    if nome in opcoes:
        return nome
    contem = sorted((o for o in opcoes if re.search(rf"\b{re.escape(nome)}\b", o)), key=len)
    if contem:
        return contem[0]
    perto = difflib.get_close_matches(nome, list(opcoes), 1, 0.75)
    return perto[0] if perto else None


def abrir(nome: str = ""):
    alvo = re.sub(r"^((o|a|os|as|meu|minha|meus|minhas|aplicativo|app|programa|site|jogo|pasta|do|da|de|dos|das)\s+)+", "", simples(nome))
    if not alvo:
        return "pergunta", "O que você quer abrir?", abrir
    if alvo in PASTAS:
        os.startfile(PASTAS[alvo])
        return "fala", f"Abrindo a pasta {alvo}."
    apps = _listar_aplicativos()
    if (chave := _achar(alvo, apps)) and (chave == APELIDOS.get(alvo, alvo) or alvo not in SITES):
        titulo, codigo = apps[chave]
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{codigo}"])
        return "fala", f"Abrindo {titulo}."
    if site := _achar(alvo, SITES):
        webbrowser.open(SITES[site])
        return "fala", f"Abrindo {site.capitalize()}."
    if re.fullmatch(r"[\w-]+(\.[\w-]+)+", alvo):
        webbrowser.open("https://" + alvo)
        return "fala", f"Abrindo {alvo}."
    return "fala", f"Não encontrei {nome} no seu computador."


def fechar(nome: str = ""):
    """Pede para as janelas fecharem, como clicar no X; o programa ainda pode perguntar se quer salvar."""
    import psutil

    alvo = simples(nome)
    alvo = APELIDOS.get(alvo, alvo)
    if len(alvo) < 3:
        return "pergunta", "O que você quer fechar?", fechar
    fechadas = 0
    Chamada = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def visitar(janela, _):
        nonlocal fechadas
        if not user32.IsWindowVisible(janela):
            return True
        titulo = ctypes.create_unicode_buffer(300)
        user32.GetWindowTextW(janela, titulo, 300)
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(janela, ctypes.byref(pid))
        try:
            processo = simples(psutil.Process(pid.value).name().removesuffix(".exe"))
        except psutil.Error:
            return True
        # O nome do programa fica no fim do título: "Página - Google Chrome"
        programa = simples(re.split(r" [-–—] ", titulo.value)[-1])
        if titulo.value and pid.value != os.getpid() and titulo.value != "Program Manager" and alvo in (processo, programa):
            user32.PostMessageW(ctypes.c_void_p(janela), 0x0010, 0, 0)  # WM_CLOSE
            fechadas += 1
        return True

    user32.EnumWindows(Chamada(visitar), 0)
    return "fala", f"Fechando {nome}." if fechadas else f"Não vi {nome} aberto."


def _tecla(*codigos: int, vezes: int = 1) -> None:
    for _ in range(vezes):
        for c in codigos:
            user32.keybd_event(c, 0, 0, 0)
        for c in reversed(codigos):
            user32.keybd_event(c, 0, 2, 0)
        time.sleep(0.004)


def volume(acao: str = ""):
    a = simples(str(acao))
    if numero := re.search(r"\d+", a):
        n = min(100, int(numero.group()))
        _tecla(0xAE, vezes=50)
        _tecla(0xAF, vezes=round(n / 2))
        return "fala", f"Volume em {n}%."
    if re.search(r"mudo|mut|silenc|tirar|desmut", a):
        _tecla(0xAD)
        return "fala", ""
    subir = re.search(r"aument|sub|alt|mais", a)
    _tecla(0xAF if subir else 0xAE, vezes=8)
    return "fala", "Aumentei o volume." if subir else "Abaixei o volume."


def musica(acao: str = ""):
    a = simples(acao)
    _tecla(0xB0 if re.search(r"prox|pul|avan", a) else 0xB1 if re.search(r"ant|volt", a) else 0xB3)
    return "fala", ""


def computador(acao: str = ""):
    a = simples(acao)
    if "cancel" in a:
        subprocess.run(["shutdown", "/a"], creationflags=SEM_JANELA, capture_output=True)
        return "fala", "Desligamento cancelado."
    if re.search(r"deslig|reinici", a):
        reiniciar = "reinici" in a
        verbo = "reiniciar" if reiniciar else "desligar"

        def confirmar(resposta: str):
            if not re.match(r"(sim|pode|confirmo|quero|isso|claro)\b", simples(resposta)) or re.search(r"\bnao\b", simples(resposta)):
                return "fala", "Tudo bem, não vou fazer isso."
            subprocess.run(["shutdown", "/r" if reiniciar else "/s", "/t", "30"], creationflags=SEM_JANELA)
            return "fala", f"Vou {verbo} em 30 segundos. Diga cancelar desligamento se mudar de ideia."

        return "pergunta", f"Quer mesmo {verbo} o computador?", confirmar
    if "bloque" in a:
        user32.LockWorkStation()
        return "fala", ""
    if re.search(r"captur|print|foto", a):
        _tecla(0x5B, 0x2C)
        return "fala", "Captura salva na pasta Imagens."
    if re.search(r"minimiz|area de trabalho|mostrar", a):
        _tecla(0x5B, 0x44)
        return "fala", ""
    return "fala", "Isso eu ainda não sei fazer no computador."


MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


def hoje_por_extenso() -> str:
    h = date.today()
    return f"{DIAS[h.weekday()]}, {h.day} de {MESES[h.month - 1]} de {h.year}"


def data_e_hora():
    return "fala", f"São {datetime.now():%H:%M} de {hoje_por_extenso()}."


# ---------- catálogo apresentado ao modelo ----------
def _f(funcao, descricao: str, opcionais=(), **campos):
    return funcao, {"type": "function", "function": {"name": funcao.__name__, "description": descricao, "parameters": {
        "type": "object", "properties": {c: {"type": "string", "description": d} for c, d in campos.items()},
        "required": [c for c in campos if c not in opcionais]}}}


_TODAS = [
    _f(previsao_do_tempo, "Clima, temperatura e chuva. Pode ser usada sem a cidade.", ("cidade", "dia"),
       cidade="cidade, só se o usuário disse", dia="hoje ou amanha"),
    _f(definir_cidade, "Guarda a cidade onde o usuário mora", cidade="cidade"),
    _f(pesquisar_internet, "Pesquisa fatos, notícias, preços, resultados e pessoas na internet", busca="termos de busca; para cargos, preços e resultados inclua a palavra atual"),
    _f(procurar_arquivos, "Lê e procura informações nos documentos do usuário", busca="palavras-chave"),
    _f(abrir_arquivo, "Abre um arquivo do usuário na tela", nome="nome do arquivo"),
    _f(abrir, "Abre um aplicativo, jogo, site ou pasta", nome="nome"),
    _f(fechar, "Fecha um aplicativo", nome="nome"),
    _f(volume, "Muda o volume do som", acao="aumentar, diminuir, mudo ou um número de 0 a 100"),
    _f(musica, "Controla a música ou o vídeo que está tocando", acao="tocar, pausar, proxima ou anterior"),
    _f(computador, "Controla o computador", acao="desligar, reiniciar, bloquear, capturar tela, minimizar janelas ou cancelar desligamento"),
    _f(data_e_hora, "Data e hora atuais"),
]
FUNCOES = {f.__name__: f for f, _ in _TODAS}
# O modelo só recebe estas; o resto é acionado apenas por comando claro (comando_direto).
DO_MODELO = {"previsao_do_tempo", "pesquisar_internet", "procurar_arquivos", "abrir", "volume"}
CATALOGO = [d for f, d in _TODAS if f.__name__ in DO_MODELO]


def comando_direto(texto: str) -> tuple | None:
    """Entende os comandos comuns por regras, sem o modelo. None = deixa para o modelo."""
    t = simples(texto).replace(".", " ").strip()
    t = re.sub(r"^((hey|ei|oi|rei) )?(jarvis )?(por favor )?((voce )?(pode|poderia|consegue) )?(me |ai )?", "", t)
    t = re.sub(r"( (por favor|pra mim|para mim|ai|agora|jarvis))+$", "", t).strip()
    pc = r"(o |meu |o meu )?(computador|pc|notebook|windows)"

    if re.match(r"(que horas|qual a hora|qual e a hora|que dia e hoje|qual a data|qual e a data|que dia da semana)", t):
        return tentar(data_e_hora)
    if re.search(r"\b(clima|previsao|vai chover|ta chovendo|esta chovendo|como (esta|ta|vai estar) o tempo|temperatura (de hoje|hoje|em|la fora|agora|amanha)|qual a temperatura$|qual e a temperatura$)", t):
        dia = "amanha" if "amanha" in t else "hoje"
        local = re.search(r"\b(?:em|no|na|de) (?!hoje|amanha|agora|dia)([a-z ]+?)(?: (?:hoje|amanha|agora))*$", t)
        return tentar(previsao_do_tempo, local.group(1) if local else "", dia)
    if m := re.match(r"(?:minha cidade e|eu moro em|moro em)(?: a)? ([a-z ]+)$", t):
        return tentar(definir_cidade, m.group(1).title())

    if re.search(r"cancel\w* (o )?(desligamento|reinicio)", t):
        return tentar(computador, "cancelar")
    if re.fullmatch(rf"(desliga|desligar|desligue|reinicia|reiniciar|reinicie) {pc}", t):
        return tentar(computador, t)
    if re.fullmatch(rf"(bloqueia|bloquear|bloqueie) ({pc}|(a )?tela)", t):
        return tentar(computador, "bloquear")
    if re.match(r"(tira|tirar|tire|faz|faca|captura|capturar|print)\b.*\b(print|tela|captura)", t):
        return tentar(computador, "capturar tela")
    if re.match(r"(minimiza|minimizar|minimize)\b|mostr\w+ a area de trabalho", t):
        return tentar(computador, "minimizar")

    if (re.search(r"\bvolume\b", t) and not re.match(r"(qual|quanto|quantos|como|calcul|o que)", t)) or re.fullmatch(r"(aumenta|aumente|abaixa|abaixe|diminui|diminua|tira|tire|muta|desmuta|silencia)( o som)?", t):
        if re.search(r"\d|aument|abaix|baix|dimin|sob|sub|mut|mudo|tir|silenc|mais|menos|alto", t):
            return tentar(volume, t)
    faixa = r"(a |essa |esta |de )?(musica|video|faixa|som)"
    if re.fullmatch(rf"(pausa|pausar|pause|para|pare|continua|continue|retoma|toca|da play|play|despausa)( {faixa})?", t):
        return tentar(musica, "pausar")
    if re.fullmatch(rf"(pula|pular|pule|proxima|avanca|passa)( {faixa})?", t):
        return tentar(musica, "proxima")
    if re.fullmatch(rf"((volta|voltar|volte)( {faixa})|musica anterior|anterior)", t):
        return tentar(musica, "anterior")

    if m := re.match(r"(?:abre|abra|abrir|abri|inicia|inicie|iniciar|executa|roda) (.+)", t):
        alvo = m.group(1)
        if len(alvo.split()) <= 7:
            if a := re.match(r"(?:o |meu |o meu )?(?:arquivo|documento) (.+)", alvo):
                return tentar(abrir_arquivo, a.group(1))
            return tentar(abrir, alvo)
    if m := re.match(r"(?:fecha|feche|fechar|encerra|encerre) (?:o |a |meu |minha )?(?:aplicativo |app |programa |jogo )?(.+)", t):
        if len(m.group(1).split()) <= 5:
            return tentar(fechar, m.group(1))

    if m := re.match(r"(?:pesquisa|pesquise|pesquisar|busca|busque|procura|procure)(?: na internet| no google)(?: sobre| por)? (.+)|(?:pesquisa|pesquise|pesquisar)(?: sobre| por)? (?!.*\b(?:arquivo|documento))(.+)", t):
        return tentar(pesquisar_internet, m.group(1) or m.group(2))
    if re.search(r"\b(meus|minhas|meu|nos) (arquivos?|documentos?|pastas?|anotacoes)\b", t):
        return tentar(procurar_arquivos, t)
    return None


# função: (desenho na ilha, texto, permissão exigida)
TAREFAS = {
    "previsao_do_tempo": ("clima", "Vendo o tempo…", "internet"), "pesquisar_internet": ("internet", "Pesquisando na internet…", "internet"),
    "procurar_arquivos": ("arquivos", "Procurando nos seus arquivos…", "arquivos"), "abrir_arquivo": ("arquivos", "Procurando o arquivo…", "arquivos"),
    "abrir": ("abrir", "Abrindo…", "computador"), "fechar": ("abrir", "Fechando…", "computador"),
    "volume": ("volume", "Ajustando o volume…", "computador"), "musica": ("musica", "Controlando a música…", "computador"),
    "computador": ("computador", "Falando com o computador…", "computador"),
    "data_e_hora": ("hora", "Vendo a hora…", ""), "definir_cidade": ("clima", "Guardando sua cidade…", ""),
}
ao_usar = None  # a interface é avisada por aqui: ao_usar(desenho, texto)


def tentar(funcao, *args, **kwargs) -> tuple:
    desenho, aviso, permissao = TAREFAS.get(getattr(funcao, "__name__", ""), ("", "", ""))
    if permissao and not preferencias.ler()[permissao]:
        return "fala", "Isso está desligado nas permissões. Você pode ligar nas configurações."
    if desenho and ao_usar:
        ao_usar(desenho, aviso)
    try:
        return funcao(*args, **kwargs)
    except httpx.HTTPError:
        return "fala", "Não consegui acessar a internet agora."
    except Exception as erro:
        print("Falha em", getattr(funcao, "__name__", "ferramenta"), type(erro).__name__)  # sem o conteúdo, por privacidade
        return "fala", "Não consegui fazer isso agora."


def usar(nome: str, argumentos) -> tuple:
    funcao = FUNCOES.get(nome)
    if funcao is None:
        return "fala", "Isso eu ainda não sei fazer."
    if isinstance(argumentos, str):
        try:
            argumentos = json.loads(argumentos or "{}")
        except ValueError:
            argumentos = {}
    aceitos = funcao.__code__.co_varnames[: funcao.__code__.co_argcount]
    return tentar(funcao, **{k: str(v) for k, v in (argumentos or {}).items() if k in aceitos})
