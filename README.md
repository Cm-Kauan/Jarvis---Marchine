<img src="docs/icone.png" width="96" alt="Ícone do Jarvis">

# Jarvis

Assistente de voz em português para Windows, com uma ilha flutuante no topo da tela. O modelo de linguagem, o reconhecimento de voz e a fala rodam no próprio computador, sem contas nem chaves de API. Se quiser, o Claude ajuda nas pesquisas.

![Demonstração da ilha](docs/demo.gif)

## O que ele faz

- Acorda com **"Hey Jarvis"**, **duas palmas** ou um clique na ilha. Também dá para **digitar**.
- **Lembra do que você pede**, em notas que o Obsidian abre.
- Tem **11 opções de voz**, todas locais, incluindo uma mistura que você ajusta.
- Mostra o que está fazendo com um desenho para cada tarefa e quatro etapas: ouvir, entender, fazer e responder.
- Responde sobre clima, **cotações** e pesquisas na internet, **dizendo a fonte**.
- Tem um **cérebro** navegável, que liga lembranças, conversas e assuntos.
- Na conversa, abre uma **tela grande com ondas que acompanham a sua voz e a dele**, a pergunta, a resposta e o valor principal em destaque. Dá para voltar à versão pequena.
- As ondas seguem a cor da interface, ou quatro cores à sua escolha. Há também sons curtos que dá para desligar.
- Muda de cara: 4 temas, qualquer cor, tamanho, posição na tela, opacidade e uma versão mínima.
- **Sai da frente** quando há um jogo em tela cheia e libera a memória quando fica parado.
- Lê documentos (`.txt`, `.md`, `.csv`, `.pdf`, `.docx`) de Documentos, Área de Trabalho e Downloads.
- Abre e fecha aplicativos, sites e pastas; controla volume e música; captura a tela; bloqueia, reinicia e desliga.

![Estados da ilha](docs/ilha.png)

Passe o mouse na ilha: o teclado abre o campo de texto e a engrenagem, as configurações.

![Configurações](docs/configuracoes.png)

## Segundo cérebro

A memória é uma pasta de notas Markdown, por padrão `Documentos\Jarvis`. O Obsidian é opcional: para ver o grafo, use "Abrir pasta como cofre" e escolha essa pasta.

| Diga | O que acontece |
|---|---|
| "Lembra que eu gosto de café sem açúcar" | Vai para `Perfil.md` |
| "Lembra que minha irmã se chama Ana e mora em Recife" | Cria `Pessoas/Ana.md` |
| "Lembra que meu projeto Horta começa em março" | Cria `Projetos/Horta.md` |
| "Anota uma ideia: …" / "Escreve no diário que …" | `Ideias.md` / `Diário/` com a data |
| "Me lembra de comprar pão" / "Quais são as minhas tarefas?" | Lista em `Tarefas.md`, ainda sem aviso por horário |
| "O que você sabe sobre a Ana?" | Responde com o que está guardado |
| "Esquece que …" | Pede confirmação e move para `Arquivo/` |

Nomes de pessoas e projetos já conhecidos viram `[[links]]`. Você pode editar as notas à mão: cada linha iniciada por `- ` é uma lembrança.

### Cérebro

Diga "abre o cérebro" ou use Configurações > Cérebro. Arraste os pontos, role para aproximar, clique para ver os detalhes e busque para destacar.

![Cérebro](docs/cerebro.png)

As conversas só aparecem se você ligar **Guardar as conversas**, que vem desligado e vale dali em diante. Elas ficam em `Conversas/`, um arquivo por dia, com os assuntos em `[[links]]`, e podem ser apagadas uma a uma pelo cérebro.

## De onde vêm as informações

| Pedido | Fonte |
|---|---|
| "Quanto está o dólar?", "Quanto é 100 euros em reais?" | AwesomeAPI, com a data e a hora da cotação; se ela falhar, o dólar vem do Banco Central |
| "Como está o clima?" | Open-Meteo |
| "Quem é o presidente da França?" | Pesquisa na internet, com o site citado |
| "Pergunta ao Claude…" | Claude, com os sites que ele consultou |

Perguntas de fato vão direto para a pesquisa. Antes de falar, o Jarvis confere se **cada número da resposta existe no material lido**. Se não existir, ele tenta de novo e, se continuar, diz que não conseguiu confirmar. Essa checagem vale para números, não para nomes nem para a interpretação do texto.

## Claude (opcional)

Em Configurações > Claude, ligue "Usar o Claude nas pesquisas". É preciso uma conta de API, que é **paga por uso e separada da assinatura do Claude**. Você pode colar uma chave criada em [platform.claude.com](https://platform.claude.com) ou, no terminal:

```powershell
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

- Vai para a Anthropic só a pergunta atual, com a data e a hora. A cidade vai junto apenas se a localização estiver ligada e a pergunta falar em "perto" ou "aqui".
- O modelo é o `claude-opus-5-6`, que exige retenção dos dados por 30 dias. Se ele recusar um pedido, a própria API pode passá-lo a outro modelo Claude.
- Sem Claude, ou se ele falhar, a pesquisa comum continua funcionando.

## Privacidade e segurança

- O áudio é analisado na memória do computador e nunca é gravado. Fica guardado o que você pede para lembrar e, só se você ligar essa opção, o texto das conversas.
- Memória e conversas são texto comum, sem criptografia. Pedir para esquecer uma lembrança não apaga conversas que falem dela. O Jarvis recusa o que parece senha ou número de cartão, mas esse filtro não pega tudo.
- As lembranças ajudam o modelo local a responder. Se ele tentar pôr em uma busca algo da memória que você não disse na conversa, a busca usa só a sua frase.
- Só o termo pesquisado vai para um buscador (Brave, Bing, Google ou Yahoo) e só a cidade vai para o Open-Meteo. Das cotações, sai apenas o nome da moeda. O conteúdo dos arquivos não sai do computador.
- A **localização** vem desligada. Ligada, a posição do Windows é arredondada para cerca de 1 km e enviada ao Open-Meteo e ao Nominatim (OpenStreetMap), para achar o clima e o nome da cidade. Ela não é gravada, mas o nome da cidade pode aparecer em uma conversa guardada.
- A chave do Claude fica no Gerenciador de Credenciais do Windows, nunca em arquivo.
- Ele não apaga os seus arquivos nem executa comandos livres. Desligar e reiniciar pedem confirmação por voz.
- Bibliotecas, vozes e modelos do "Hey Jarvis" são baixados com conferência de integridade.
- Texto vindo da internet ou de arquivos é resumido sem acesso às ferramentas, então não consegue acionar o computador.
- Internet, arquivos, memória e controle do computador podem ser desligados separadamente nas configurações.

## Instalação

Não precisa de compilador nem de administrador. Baixa cerca de 5 GB, mais o Ollama:

| | Tamanho |
|---|---|
| Bibliotecas | 0,6 GB |
| Modelo de linguagem | 3,1 GB |
| Voz (ouvir e falar) | 0,8 GB |
| Ollama | 3,7 GB, dos quais até 3,6 GB são de placas de vídeo que você pode não ter |

Desenvolvido e testado em **um único computador**: Windows 11, Ryzen 5 5500, 16 GB de RAM e RX 580 de 8 GB. O instalador ainda não foi testado do zero em outra máquina; se algo falhar, abra uma issue.

1. Baixe este repositório (Code > Download ZIP) e extraia em uma pasta definitiva.
2. Abra `Instalar.cmd`. Ele mostra o que falta, pede confirmação e pode ser aberto de novo: o que está pronto é pulado.
3. Abra o **Jarvis** pelo atalho criado na Área de Trabalho. A opção de iniciar com o Windows fica em Configurações > Geral.

| Comando | O que faz |
|---|---|
| `.\Instalar.cmd -Verificar` | Mostra o que falta e o espaço usado, sem mudar nada |
| `.\Instalar.cmd -EnxugarOllama` | Apaga do Ollama as bibliotecas das placas que você não tem. Uma atualização do Ollama as traz de volta |
| `.\Instalar.cmd -TodasAsVozes` | Baixa também as vozes do Piper |

**Vem da versão 2.0?** O OpenJarvis, o compilador C++ e o Rust não são mais usados. Depois de instalar esta versão, você pode remover o que não usar em outros projetos.

<details>
<summary>Instalação manual</summary>

Instale o [uv](https://docs.astral.sh/uv/) e o [Ollama](https://ollama.com) e, na pasta deste projeto:

```powershell
$amb = "$env:LOCALAPPDATA\AssistenteVoz\ambiente"; $py = "$amb\Scripts\python.exe"
uv venv --python 3.13 $amb
uv pip install --python $py --require-hashes -r requirements.lock
ollama pull qwen3.5:4b
& $py jarvis\baixar_modelos.py        # --todas-as-vozes inclui as do Piper
& $py jarvis\atalhos.py               # monta o Jarvis.exe e cria o atalho
```

</details>

O `Jarvis.exe` é compilado no seu computador a partir de `jarvis/Jarvis.cs` e não é assinado. Se o Windows bloqueá-lo, use `Abrir Jarvis.cmd`.

Os modelos vão para `D:\OpenJarvis`, se essa pasta existir, ou para `%LOCALAPPDATA%\AssistenteVoz\modelos`. Para escolher outro lugar, defina a variável `JARVIS_MODELOS` antes. Se puder, deixe os modelos em um SSD: de um HD antigo, a primeira resposta pode levar mais de um minuto.

### Se o computador ficar lento

Em Configurações > Geral, **Desempenho** define quanto o Jarvis segura:

| Modo | Libera a placa de vídeo e a memória |
|---|---|
| Econômico | após 2 minutos parado |
| Equilibrado (padrão) | após 30 minutos parado |
| Rápido | só ao pausar ou em tela cheia |

Medido no computador acima: parado e descansado, 0,2% do processador e cerca de 220 MB de RAM.

## Organização

```text
Instalar.cmd, instalar.ps1    instalação
Jarvis.exe                    abre o Jarvis (criado na instalação)
Abrir Jarvis.cmd              alternativa ao Jarvis.exe
jarvis/                       código
testes/                       testes
docs/                         imagens
```

| Em `jarvis/` | Papel |
|---|---|
| `ilha.pyw` | Janela, animações, mouse e campo de texto |
| `painel.py` / `apresentacao.py` | Configurações / primeira abertura |
| `palco.py` | Tela grande da conversa: esfera, resposta, valor e etapas |
| `ondas_visual.py` | Ondas que mostram o estado e o volume da voz |
| `efeitos.py` / `sons/` | Quando cada som toca / arquivos de som |
| `desenhos.py` | Desenhos animados das tarefas |
| `assistente.py` | Ciclo de ouvir, entender, agir e falar |
| `conversa.py` | Conversa do dia a dia respondida na hora: cumprimentos, piadas, sorteios |
| `entender.py` | Interpreta frases: dias, lugares, datas, contas e pedidos em sequência |
| `ferramentas.py` | Comandos: clima, internet, arquivos, memória e computador |
| `memoria.py` / `conversas.py` | Lembranças / conversas guardadas, em Markdown |
| `grafo.py` / `cerebro.py` | Nós e ligações / mapa na tela |
| `motor.py` | Ollama e faster-whisper |
| `vozes.py` | Kokoro, misturas e Piper |
| `cotacoes.py` / `localizacao.py` / `claude.py` | Moedas / posição do Windows / Claude |
| `fontes.py` | Confere os números e escolhe a fonte |
| `desempenho.py` | Uso do processador e da placa de vídeo |
| `cofre_chaves.py` / `temas.py` | Chave no Windows / cores e temas |
| `atalhos.py` / `Jarvis.cs` | Atalhos do Windows / fonte do `Jarvis.exe` |
| `chamada.py` / `palmas.py` | Detectores de "Hey Jarvis" e das palmas |
| `preferencias.py` / `textos.py` | Preferências e pastas / comparação de textos |

Para acrescentar uma habilidade: crie a função em `jarvis/ferramentas.py`, inclua-a em `_TODAS` e `TAREFAS` e, se for um comando simples, em `comando_direto`.

## Testes

```powershell
$py = "$env:LOCALAPPDATA\AssistenteVoz\ambiente\Scripts\python.exe"
& $py testes\testar_memoria.py
& $py testes\testar_comandos.py
& $py testes\testar_interpretacao.py       # mais de 300 frases do dia a dia, sem executar nada
& $py testes\testar_palmas.py
& $py testes\testar_novidades.py           # cotações, fontes, conversas, cérebro e Claude simulado
& $py testes\testar_visual.py              # ondas, cores e ordem dos sons, sem tocar nada
& $py testes\testar_interface.py            # --imagens refaz as figuras de docs/
& $py testes\testar_vozes.py                # gera e transcreve cada voz instalada
& $py testes\testar_nucleo.py               # precisa do Ollama
& $py testes\testar_ferramentas.py memoria  # ou: pc, internet, arquivos (Ollama)
```

Os testes usam preferências e memória temporárias, e as ações no computador são simuladas. `testar_ferramentas.py arquivos` lê os seus documentos de verdade.

## Limitações conhecidas

- O modelo de 4b erra fatos. Confira o que for importante.
- A memória busca por palavras parecidas, não por significado.
- "Hey Jarvis" precisa do H soprado, quase "rei Jarvis".
- Headsets com redução de ruído podem abafar as palmas. Use "Calibrar palmas".
- Na RX 580, o modelo às vezes devolveu texto sem sentido ou erro 500, e uma vez ficou cerca de 2 minutos parado antes de responder. Há uma proteção em `assistente.py`, mas a causa não foi confirmada.
- O Claude foi testado só contra um servidor simulado, ainda sem uma conta de verdade.
- A localização de um computador sem GPS é aproximada; o Jarvis diz a margem de erro.

## Licença

O código está sob a [licença MIT](LICENSE). Os modelos e bibliotecas têm licenças próprias. Atenção: os modelos do "Hey Jarvis" **não permitem uso comercial**.

## Créditos

[OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (base das primeiras versões), [Ollama](https://ollama.com), [Qwen](https://ollama.com/library/qwen3.5), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [openWakeWord](https://github.com/dscripka/openWakeWord) (modelos prontos com licença não comercial, CC BY-NC-SA 4.0), [Piper](https://huggingface.co/rhasspy/piper-voices) (vozes Faber, Cadu e Jeff em CC0; Edresson em CC BY 4.0, do [TTS-Portuguese Corpus](https://github.com/Edresson/TTS-Portuguese-Corpus)), [Open-Meteo](https://open-meteo.com), [AwesomeAPI](https://docs.awesomeapi.com.br), Banco Central do Brasil, [Nominatim](https://nominatim.org) (dados © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright)) e PySide6.
