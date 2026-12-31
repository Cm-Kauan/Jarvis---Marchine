<div align="center">

<img src="docs/icone.png" width="110" alt="Ícone do Jarvis">

# Jarvis

**Um assistente de voz em português que roda no seu próprio computador.**

Fale "Hey Jarvis", bata duas palmas ou digite. Sem conta, sem mensalidade e com o código aberto.

[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-0A84FF)](LICENSE) ![Windows 11](https://img.shields.io/badge/Windows-11-0A84FF) ![Python 3.13](https://img.shields.io/badge/Python-3.13-7B3DFF) ![Em português](https://img.shields.io/badge/idioma-portugu%C3%AAs-30D158) [![Contribuições bem-vindas](https://img.shields.io/badge/contribui%C3%A7%C3%B5es-bem--vindas-30D158)](#código-aberto)

**[Instalar](#instalação)** · [Primeiro uso](#primeiro-uso) · [O que dizer](#o-que-dizer) · [Problemas comuns](#problemas-comuns) · [Privacidade](#privacidade-e-segurança) · [Código aberto](#código-aberto)

![Jarvis respondendo sobre o clima](docs/capa.png)

</div>

O modelo de linguagem, o reconhecimento de voz e a fala rodam na sua máquina. A internet só entra para o que precisa dela, como clima, cotações e pesquisas. Se você já usa o Claude Code, o Jarvis pode conversar por ele, com a sua assinatura e sem chave de API.

## O que ele faz

| | |
|---|---|
| 🎙️ **Conversa** | Acorda com "Hey Jarvis", duas palmas, um clique ou o teclado. Entende "e amanhã?", "repete" e "deixa pra lá", e pergunta quando o pedido é vago |
| 🌦️ **Informa** | Clima, hora, datas, contas, cotações e pesquisas na internet, dizendo a fonte |
| 💻 **Controla o computador** | Abre e fecha programas, sites e pastas; cuida do volume e da música; captura a tela; bloqueia, reinicia e desliga |
| 🎵 **Toca música** | "Toca Highway to Hell" toca direto no Spotify, sem senha; a ilha mostra a capa e o nome do que está tocando |
| ⏰ **Avisa na hora** | Alarmes, timers e lembretes, com data e repetição, que tocam, falam e aparecem na ilha |
| 📅 **Organiza o dia** | No primeiro "bom dia", conta o clima, a agenda, os lembretes, as tarefas e o dólar. Lê e marca no Google Agenda |
| 💬 **Cuida do WhatsApp** | Manda mensagem por voz, sempre confirmando antes; avisa quando chega uma, lê e sugere a resposta no seu estilo. No Discord, deixa a mensagem pronta |
| ⚙️ **Faz rotinas** | "Modo jogo" abre os programas, ajusta o volume e toca a música que você escolheu |
| 👁️ **Vê a tela** | "O que é esse erro?" manda uma foto ao Claude, depois do seu "sim" |
| 🩺 **Cuida do PC** | Avisa quando o disco enche, a memória acaba, o processador trava no máximo ou a bateria está no fim |
| 🧠 **Lembra** | Guarda o que você pede em notas que o Obsidian abre, com um cérebro navegável que liga pessoas, projetos e conversas |
| 📄 **Lê seus documentos** | `.txt`, `.md`, `.csv`, `.pdf` e `.docx` de Documentos, Área de Trabalho e Downloads |
| 🔊 **Fala do seu jeito** | 11 opções de voz, todas locais, incluindo uma mistura que você ajusta |
| 🎨 **Muda de cara** | 4 temas, qualquer cor, tamanho, posição e opacidade. A tela da conversa pode ser grande, com ondas, ou pequena |
| 🎮 **Sai da frente** | Some quando há um jogo em tela cheia e libera a memória quando fica parado |

![Demonstração da ilha](docs/demo.gif)

Cada etapa aparece na tela: ouvir, entender, fazer e responder.

![Estados da conversa](docs/ilha.png)

As ondas acompanham a cor escolhida, em qualquer um dos quatro temas.

![Os quatro temas](docs/temas.png)

![Música na ilha](docs/musica.png)

## Instalação

### Antes de começar

| | |
|---|---|
| Sistema | Windows 11 de 64 bits (foi onde testei) |
| Espaço livre | cerca de 9 GB durante a instalação |
| Memória | testado com 16 GB |
| Placa de vídeo | ajuda bastante, mas não é obrigatória: sem ela as respostas demoram mais |
| Microfone | qualquer um; sem ele dá para digitar |
| Internet | para baixar tudo e, depois, para clima, cotações e pesquisas |

Não precisa de conta, de administrador, nem de ter Python instalado. O que será baixado:

| | Tamanho |
|---|---|
| Bibliotecas | 0,7 GB |
| Modelo de linguagem (`qwen3.5:4b`) | 3,1 GB |
| Voz (ouvir e falar) | 1 GB |
| [Ollama](https://ollama.com), que roda o modelo | 3,7 GB, dos quais até 3,6 GB são de placas de vídeo que você pode não ter |

> Testado em **um único computador**: Windows 11, Ryzen 5 5500, 16 GB de RAM e RX 580 de 8 GB. A instalação das bibliotecas foi repetida do zero em uma pasta limpa, mas o instalador inteiro ainda não rodou em outra máquina. Se algo falhar, [abra uma issue](https://github.com/Cm-Kauan/Jarvis---Marchine/issues).

### Passo 1: baixe o projeto

No topo desta página, clique em **Code** > **Download ZIP**. Depois, clique com o botão direito no arquivo, escolha **Extrair Tudo** e ponha em uma pasta definitiva, como `Documentos\Jarvis-programa`. O atalho aponta para essa pasta, então não a mova depois.

Quem usa Git pode clonar:

```powershell
git clone https://github.com/Cm-Kauan/Jarvis---Marchine.git
```

### Passo 2: abra o `Instalar.cmd`

Dê dois cliques em **`Instalar.cmd`**, dentro da pasta extraída. Se o Windows mostrar "O Windows protegeu o computador", clique em **Mais informações** > **Executar assim mesmo**: o aviso aparece porque o arquivo veio da internet e não é assinado.

Ele mostra o que já existe e o que falta. Digite **`s`** e aperte Enter:

![Instalador mostrando o que falta](docs/instalar.png)

*Neste exemplo, o uv, o Ollama e o modelo já estavam no computador. Na primeira vez, é normal aparecer tudo como `[falta]`.*

### Passo 3: espere terminar

São alguns gigabytes, então o tempo depende da sua internet. Deixe a janela aberta. No fim aparece:

```text
Pronto! Abra o Jarvis pelo atalho da Área de Trabalho.
```

Se a internet cair ou algo falhar, abra o `Instalar.cmd` de novo: o que já está pronto é pulado.

### Passo 4: confira (opcional)

Clique com o botão direito dentro da pasta, escolha **Abrir no Terminal** e rode `.\Instalar.cmd -Verificar`. Tudo deve estar `[ok]`:

![Verificação com tudo instalado](docs/verificar.png)

Se o Ollama ocupar vários gigabytes, `.\Instalar.cmd -EnxugarOllama` apaga as partes feitas para placas que você não tem. Ele mostra a lista e pergunta antes.

| Comando | O que faz |
|---|---|
| `.\Instalar.cmd -Verificar` | Mostra o que falta e o espaço usado, sem mudar nada |
| `.\Instalar.cmd -EnxugarOllama` | Apaga do Ollama as bibliotecas das placas que você não tem. Uma atualização do Ollama as traz de volta |
| `.\Instalar.cmd -TodasAsVozes` | Baixa também as vozes do Piper |

<details>
<summary>Instalação manual, sem o instalador</summary>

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

<details>
<summary>Onde ficam os arquivos e como mudar a pasta dos modelos</summary>

Os modelos de voz vão para `%LOCALAPPDATA%\AssistenteVoz\modelos` ou para `E:\OpenJarvis` ou `D:\OpenJarvis`, a primeira que existir. O modelo que já estiver na primeira pasta é usado antes, então basta copiar para ela as pastas `parakeet` e `kokoro` para levá-las ao SSD. Para escolher outro lugar, defina a variável `JARVIS_MODELOS` antes de instalar. Se puder, deixe os modelos em um SSD: de um HD antigo, a primeira resposta pode levar mais de um minuto.

O `Jarvis.exe` é compilado no seu computador a partir de `jarvis/Jarvis.cs` e não é assinado.

</details>

## Primeiro uso

**1. Abra o Jarvis** pelo atalho da Área de Trabalho. Uma ilha pequena aparece no topo da tela, e uma apresentação curta mostra o básico. O nome é opcional.

![As quatro telas da apresentação](docs/apresentacao.png)

**2. Libere o microfone**, se ele não ouvir: Configurações do Windows > Privacidade e segurança > Microfone, e ligue "Permitir que aplicativos da área de trabalho acessem o microfone".

**3. Chame.** Diga **"Hey Jarvis"** (com o H soprado, quase "rei Jarvis"), bata **duas palmas** ou **clique na ilha**. Quando aparecer "Pode falar…", faça o pedido. Para digitar, passe o mouse na ilha e clique no teclado.

**4. Ajuste ao seu gosto.** Passe o mouse na ilha e clique na engrenagem. As mudanças valem na hora. Vale começar por estas:

| Onde | O que ajustar |
|---|---|
| Geral | Sua cidade, para o clima, e iniciar com o Windows |
| Chamada | "Calibrar palmas" e a sensibilidade do "Hey Jarvis" |
| Permissões | O que ele pode usar: internet, arquivos, computador, localização |
| Voz | Escolha uma e clique em "Ouvir esta voz" |

![Chamada, Permissões, Geral e Voz](docs/primeiros-ajustes.png)

Para fechar, clique com o botão direito na ilha e escolha **Fechar assistente**.

## O que dizer

| Para | Diga |
|---|---|
| Clima | "Vai chover amanhã em Santos?", e depois "e no fim de semana?" |
| Hora, datas e contas | "Que horas são em Nova York?", "Quando é o Carnaval?", "Quanto é 15% de 200?" |
| Moedas | "Quanto está o dólar?", "Quanto é 100 euros em reais?" |
| Programas e sites | "Abre o Chrome e aumenta o volume", "Fecha o Discord" |
| Música | "Bota um sonzinho aí", "Toca Djavan" (abre a busca no YouTube), "Próxima música" |
| Memória | "Lembra que eu gosto de café sem açúcar", "O que você sabe sobre a Ana?" |
| Tarefas | "Me lembra de comprar pão", "Quais são as minhas tarefas?" |
| Lembretes | "Me avisa em 20 minutos", "Me lembra às 18h de ligar pra Ana", "Me lembra todo dia às 8 de tomar o remédio" |
| Dia e agenda | "Bom dia", "Resumo do dia", "O que eu tenho amanhã?", "Marca dentista na quinta às 15h" |
| Alarmes e timers | "Me acorda às 7", "Timer de 10 minutos", "Quanto falta pro timer?", "Cancela o alarme" |
| Pesquisa | "Quem é o presidente da França?" |
| Arquivos | "Procura nos meus documentos o contrato de aluguel" |
| Rotinas | "Cria a rotina modo jogo: abre o Discord, a Steam e coloca o volume em 40", "Modo jogo", "Quais são as minhas rotinas?" |
| Tela | "O que é esse erro?", "Lê a tela pra mim" |
| Computador | "Tira um print da tela", "Bloqueia o computador" |
| Conversa | "Me conta uma piada", "Cara ou coroa", "Repete", "Deixa pra lá" |

No meio de uma resposta, diga "Hey Jarvis" para ele parar e ouvir; depois, "para" encerra. Para encerrar, diga "só isso" ou "tchau". Se ficar em silêncio, ele também encerra.

![Configurações](docs/configuracoes.png)

### Lembretes

O alarme toca mesmo com os sons desligados, com o Jarvis pausado ou com um jogo em tela cheia; um clique na ilha o faz parar. O Jarvis precisa estar aberto: se o computador estava desligado ou dormindo na hora, ele avisa assim que voltar. Sem hora ("me lembra amanhã de…"), o aviso é às 9h. Fica tudo em `%LOCALAPPDATA%\AssistenteVoz\lembretes.json`.

## Problemas comuns

| O que acontece | O que fazer |
|---|---|
| O Windows bloqueia o `Jarvis.exe` | Abra pelo `Abrir Jarvis.cmd`, na pasta do projeto |
| "Instale o … pelo site oficial" | Falta o winget. Instale o [uv](https://docs.astral.sh/uv/) ou o [Ollama](https://ollama.com/download) pelo site e rode o `Instalar.cmd` de novo |
| "O Ollama não abriu" | Abra o Ollama pelo menu Iniciar e tente outra vez |
| "Sem acesso ao microfone ou fone" | Veja o passo 2 do primeiro uso e confira o microfone padrão do Windows |
| Não responde ao "Hey Jarvis" | Aumente a sensibilidade em Configurações > Chamada. Se acordar sozinho, diminua |
| Não reconhece as palmas | Use "Calibrar palmas". Headsets com redução de ruído podem abafá-las |
| Responde só por escrito | Ligue "Falar quando eu digitar" em Configurações > Voz e confira o volume |
| A primeira resposta demora | É o modelo carregando. Veja [Se o computador ficar lento](#se-o-computador-ficar-lento) |
| "Não consegui iniciar" | O motivo está em `%LOCALAPPDATA%\AssistenteVoz\registro.txt`. Confira se não há nada pessoal antes de colar em uma issue |

### Atualizar

Feche o Jarvis, baixe o ZIP novo, extraia por cima da mesma pasta e abra o `Instalar.cmd`. Suas preferências e lembranças ficam fora dessa pasta, então continuam lá.

### Desinstalar

1. Feche o Jarvis. Se ligou "Iniciar com o Windows", desligue antes em Configurações > Geral.
2. Apague o atalho, a pasta do projeto e `%LOCALAPPDATA%\AssistenteVoz` (preferências, bibliotecas e modelos de voz).
3. Para remover o modelo de linguagem, rode `ollama rm qwen3.5:4b`. O Ollama sai em Configurações do Windows > Aplicativos.
4. As lembranças ficam em `Documentos\Jarvis`. Apague só se não quiser mais essas notas.

**Vem da versão 2.0?** O OpenJarvis, o compilador C++ e o Rust não são mais usados. Depois de instalar esta versão, você pode remover o que não usar em outros projetos.

## Segundo cérebro

A memória é uma pasta de notas Markdown, por padrão `Documentos\Jarvis`. O Obsidian é opcional: para ver o grafo, use "Abrir pasta como cofre" e escolha essa pasta.

| Diga | O que acontece |
|---|---|
| "Lembra que eu gosto de café sem açúcar" | Vai para `Perfil.md` |
| "Lembra que minha irmã se chama Ana e mora em Recife" | Cria `Pessoas/Ana.md` |
| "Lembra que meu projeto Horta começa em março" | Cria `Projetos/Horta.md` |
| "Anota uma ideia: …" / "Escreve no diário que …" | `Ideias.md` / `Diário/` com a data |
| "Me lembra de comprar pão" / "Quais são as minhas tarefas?" | Lista em `Tarefas.md`. Dizendo a hora, vira um lembrete, com aviso |
| "O que você sabe sobre a Ana?" | Responde com o que está guardado |
| "Esquece que …" | Pede confirmação e move para `Arquivo/` |

Nomes de pessoas e projetos já conhecidos viram `[[links]]`. Você pode editar as notas à mão: cada linha iniciada por `- ` é uma lembrança.

### Cérebro

Diga "abre o cérebro" ou use Configurações > Cérebro. Suas memórias ficam dentro de um globo que gira. Arraste para girar, role para aproximar, clique para ver os detalhes e busque para destacar. Com ele aberto, o que você guardar entra voando.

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

O Jarvis pode usar o [Claude Code](https://claude.com/claude-code) instalado no computador, com a **sua assinatura**. Não há chave de API nem cobrança à parte, mas o uso conta no limite do seu plano.

1. Instale o Claude Code e entre na sua conta: abra um terminal e digite `claude`.
2. Em Configurações > Claude, ligue "Conversar pelo Claude" e clique em "Testar conexão".

- **Fica mais leve:** com o Claude ligado, o modelo local só é carregado se o Claude falhar. Medido aqui: respostas em cerca de 1 segundo, 7 a 11 quando ele pesquisa na internet, com 123 MB de RAM só enquanto o Jarvis está em uso.
- **Um chat só dele:** a conversa fica no chat "Jarvis", no histórico do Claude Code da pasta do projeto. A cada 40 perguntas ele começa outro, para não ficar lento.
- **Sem poderes a mais:** nesse chat o Claude só pesquisa na internet. Ele pode pedir ao Jarvis para abrir um programa, mudar o volume, ver o clima ou procurar nos documentos, e o Jarvis confere o pedido antes.
- **O que é enviado:** o que você fala ou digita e que o Jarvis não resolve sozinho, com a data e a hora. A cidade vai junto apenas em pesquisas, se a localização estiver ligada e a pergunta falar em "perto" ou "aqui". A memória e o conteúdo dos arquivos só vão se você ligar "Deixar o Claude ler memória e arquivos".
- Sem Claude, ou se ele falhar, o modelo local e a pesquisa comum continuam funcionando.

### Ver a tela

Vem desligado: ligue em Configurações > Claude. O Jarvis pergunta antes de cada foto, que é do monitor em uso, vai para o Claude e não é gravada em disco por ele. Se uma janela com título de banco, carteira ou gerenciador de senhas estiver aberta, ele não olha. O filtro usa só os títulos, então confira o que está na tela antes do "sim".

### Google Agenda

Usa a conexão que você já tem na conta do Claude: em claude.ai, abra Configurações > Conectores e conecte o Google Agenda. Depois ligue "Usar o Google Agenda" em Configurações > Claude, no Jarvis.

- Para ler, o Claude só recebe a ferramenta de listar eventos; para marcar, só a de criar, e depois do seu "sim". Ele não apaga nem convida ninguém.
- Os eventos passam pelo Claude e pelo Google, e no computador ficam só na memória do programa, por 10 minutos.
- Sem hora, o evento é do dia todo; com hora, dura 1 hora. Cada consulta leva uns 9 segundos.

## WhatsApp, Discord e outros aplicativos (opcional)

![WhatsApp](docs/whatsapp.png)

1. Instale o WhatsApp da Microsoft Store e entre na sua conta.
2. Em Configurações > Aplicativos, ligue "Usar o WhatsApp". O Jarvis acha a pessoa pelo nome nas suas conversas. Se preferir pelo número, importe a agenda em `.vcf` ou `.csv`, ou diga "salva o contato Ana, 11 91234 5678".

| Diga | O que acontece |
|---|---|
| "Manda mensagem pro Gabriel perguntando se ele vem hoje" | Escreve "Você vem hoje?", mostra e pergunta se pode mandar |
| "Manda mensagem pro Gabriel" | Se houver mais de um, pergunta qual; depois, o que mandar |
| "Muda para…" / "Não" | Troca o texto e confirma de novo / não manda |
| "Lê minhas mensagens" | Lê as que você ainda não abriu |
| "Manda oi pro Gabriel no Discord" | Abre a conversa e escreve; o Enter é seu |
| "Responde a Ana que eu já vou" | Prepara a resposta e confirma |
| "O que eu respondo?" | O Claude sugere uma resposta no seu estilo, e você confirma |

- **Nada sai sem o seu "sim".** O Jarvis só aperta Enter se a conversa aberta for a da pessoa certa e o campo tiver exatamente o texto confirmado. Na dúvida, deixa a mensagem escrita e avisa.
- Usa o aplicativo oficial e os avisos do Windows, e não programas que imitam o WhatsApp, que podem levar ao bloqueio da conta. Por isso o WhatsApp aparece na tela na hora de enviar, e o computador precisa estar desbloqueado.
- No Discord ele não aperta Enter: o programa não deixa conferir qual conversa está aberta, e as regras do Discord proíbem contas controladas por programas.
- **Avisos de outros aplicativos** são escolhidos um a um, e todos começam desligados. Bancos, carteiras, gerenciadores de senhas e autenticadores nunca entram, e mensagens que parecem trazer senha ou código não são lidas em voz alta.
- As mensagens recebidas ficam só na memória do programa. Os contatos ficam em `%LOCALAPPDATA%\AssistenteVoz\contatos.json`, em texto comum.
- O Claude recebe a mensagem que chegou só quando você pede uma sugestão. Em pedidos como "avisa que…", recebe o que você quer dizer, sem o nome do contato.

## Privacidade e segurança

- O áudio é analisado na memória do computador e nunca é gravado. Fica guardado o que você pede para lembrar e, só se você ligar essa opção, o texto das conversas.
- Memória e conversas são texto comum, sem criptografia. Pedir para esquecer uma lembrança não apaga conversas que falem dela. O Jarvis recusa o que parece senha ou número de cartão, mas esse filtro não pega tudo.
- As lembranças ajudam o modelo local a responder. Se ele tentar pôr em uma busca algo da memória que você não disse na conversa, a busca usa só a sua frase.
- Só o termo pesquisado vai para um buscador (Brave, Bing, Google ou Yahoo) e só a cidade vai para o Open-Meteo. Das cotações, sai apenas o nome da moeda; das músicas, o nome pedido, para o Bing e o Yahoo. O conteúdo dos arquivos não sai do computador, a não ser que você deixe o Claude lê-los.
- A **localização** vem desligada. Ligada, a posição do Windows é arredondada para cerca de 1 km e enviada ao Open-Meteo e ao Nominatim (OpenStreetMap), para achar o clima e o nome da cidade. Ela não é gravada, mas o nome da cidade pode aparecer em uma conversa guardada.
- Com o Claude ligado, as perguntas enviadas a ele ficam no histórico do Claude Code, em `.claude\projects` na sua pasta de usuário, mesmo com "Guardar as conversas" desligado.
- Ele não apaga os seus arquivos nem executa comandos livres. Desligar e reiniciar pedem confirmação por voz.
- Bibliotecas, vozes e modelos do "Hey Jarvis" são baixados com conferência de integridade.
- Texto vindo da internet ou de arquivos é resumido sem acesso às ferramentas, então não consegue acionar o computador.
- Internet, arquivos, memória e controle do computador podem ser desligados separadamente nas configurações.

## Se o computador ficar lento

Em Configurações > Geral, **Desempenho** define quanto o Jarvis segura:

| Modo | Libera a placa de vídeo e a memória |
|---|---|
| Econômico | após 2 minutos parado |
| Equilibrado (padrão) | após 30 minutos parado |
| Rápido | só ao pausar ou em tela cheia |

Medido no computador acima: parado e descansado, 0,2% do processador e cerca de 220 MB de RAM. Com o Claude ligado, o modelo local de 3,3 GB fica fora da memória. Entender uma frase leva cerca de 0,3 segundo. O modelo de ouvir ocupa uns 700 MB de RAM durante a conversa e sai da memória 5 minutos depois, menos no modo rápido. Voltar leva uns 3 segundos, ou até 9 se os modelos estiverem em um HD, e isso acontece enquanto você fala.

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
| `grafo.py` / `cerebro.py` | Nós e ligações / globo na tela |
| `motor.py` / `ouvido.py` | Ollama / transcrição da fala com o Parakeet |
| `vozes.py` | Kokoro, misturas, Mordomo e Piper |
| `tocando.py` | O que está tocando, segundo o Windows, e tocar no Spotify |
| `agenda.py` | Google Agenda, pela conta do Claude |
| `rotinas.py` / `tela.py` / `avisos_pc.py` | Rotinas / foto da tela para o Claude / avisos do computador |
| `lembretes.py` | Alarmes, timers e lembretes: entende a hora, guarda e avisa |
| `whatsapp.py` | Contatos, envio com confirmação e avisos de mensagem |
| `discord.py` / `janelas.py` | Mensagem pronta no Discord / janelas e teclado do Windows |
| `cotacoes.py` / `localizacao.py` / `claude.py` | Moedas / posição do Windows / Claude |
| `fontes.py` | Confere os números e escolhe a fonte |
| `desempenho.py` | Uso do processador e da placa de vídeo |
| `temas.py` | Cores e temas |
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
& $py testes\testar_novidades.py           # cotações, fontes, música, conversas, cérebro e Claude simulado
& $py testes\testar_whatsapp.py            # contatos, confirmação e avisos, sem enviar nada
& $py testes\testar_lembretes.py           # horas, repetição e avisos, sem tocar nada
& $py testes\testar_agenda.py              # agenda e resumo do dia, simulados
& $py testes\testar_rotinas.py             # rotinas, interromper, avisos do PC e tela, simulados
& $py testes\testar_visual.py              # ondas, cores e ordem dos sons, sem tocar nada
& $py testes\testar_interface.py            # --imagens refaz as figuras de docs/
& $py testes\gerar_instalacao.py            # refaz as imagens do instalador, sem instalar nada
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
- No WhatsApp de verdade, achar a conversa e escrever foi testado; a tecla Enter, só simulada. No Discord, tudo foi testado com o aplicativo simulado.
- Tocar direto funciona com faixas e com o Spotify instalado. Estilos, playlists e faixas não encontradas abrem uma busca no YouTube.
- A localização de um computador sem GPS é aproximada; o Jarvis diz a margem de erro.
- Interromper com "Hey Jarvis" foi testado com o microfone simulado. Com caixa de som alta, a voz do Jarvis pode atrapalhar; com fone, não.
- Marcar na agenda e ler eventos foram testados com respostas simuladas; na conta de verdade, só a leitura de dias vazios.

## Código aberto

O Jarvis é de todo mundo. **Use, copie, mude, distribua ou venda o código como quiser**, em projetos pessoais ou comerciais, sem pedir autorização. A [licença MIT](LICENSE) só pede que o aviso de autoria continue junto nas cópias, e o código vem sem garantia.

**Só um cuidado:** isso vale para o código deste projeto. Os modelos e as bibliotecas têm licenças próprias, e os modelos prontos do "Hey Jarvis" **não permitem uso comercial**. Para usar em um produto pago, troque-os ou deixe só as palmas, o clique e o teclado.

**Quer participar?** Toda ajuda é bem-vinda:

- **Achou um erro?** [Abra uma issue](https://github.com/Cm-Kauan/Jarvis---Marchine/issues) com a frase que você disse e o que esperava.
- **Tem uma ideia ou correção?** Faça um fork, crie uma branch e abra um pull request. Rode os [testes](#testes) antes.
- **Instalou em outro computador?** Conte como foi, principalmente se a sua placa de vídeo for diferente.

## Créditos

[OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (base das primeiras versões), [Ollama](https://ollama.com), [Qwen](https://ollama.com/library/qwen3.5), [Parakeet TDT 0.6b v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), da NVIDIA (CC BY 4.0, [convertido para ONNX em int8](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx) por istupakov), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [openWakeWord](https://github.com/dscripka/openWakeWord) (modelos prontos com licença não comercial, CC BY-NC-SA 4.0), [Piper](https://huggingface.co/rhasspy/piper-voices) (vozes Faber, Cadu e Jeff em CC0; Edresson em CC BY 4.0, do [TTS-Portuguese Corpus](https://github.com/Edresson/TTS-Portuguese-Corpus)), [Open-Meteo](https://open-meteo.com), [AwesomeAPI](https://docs.awesomeapi.com.br), Banco Central do Brasil, [Nominatim](https://nominatim.org) (dados © colaboradores do [OpenStreetMap](https://www.openstreetmap.org/copyright)) e PySide6.
