<img src="docs/icone.png" width="96" alt="Ícone do Jarvis">

# Jarvis

Assistente de voz em português para Windows, com uma ilha flutuante no topo da tela. O modelo de linguagem, o reconhecimento de voz e a fala rodam no próprio computador, sem contas nem chaves de API. É construído sobre o [OpenJarvis](https://github.com/open-jarvis/OpenJarvis).

![Demonstração da ilha](docs/demo.gif)

## O que ele faz

- Acorda com **"Hey Jarvis"**, **duas palmas** ou um clique na ilha. Também dá para **digitar**.
- **Lembra do que você pede**, em notas que o Obsidian abre.
- Tem **11 opções de voz**, todas locais, incluindo uma mistura que você ajusta.
- Mostra o que está fazendo com um desenho para cada tarefa e quatro etapas: ouvir, entender, fazer e responder.
- Responde sobre clima e pesquisa na internet.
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

## Privacidade e segurança

- O áudio é analisado na memória do computador e nunca é gravado. As conversas não são salvas; só fica o que você pede para lembrar.
- A memória é texto comum, sem criptografia. O Jarvis recusa o que parece senha ou número de cartão, mas esse filtro não pega tudo.
- As lembranças ajudam o modelo local a responder. Se ele tentar pôr em uma busca algo da memória que você não disse na conversa, a busca usa só a sua frase.
- Só o termo pesquisado vai para um buscador (Brave, Bing, Google ou Yahoo) e só a cidade vai para o Open-Meteo. O conteúdo dos arquivos não sai do computador.
- Ele não apaga arquivos nem executa comandos livres. Desligar e reiniciar pedem confirmação por voz.
- As vozes extras são baixadas do Hugging Face quando você as escolhe, com conferência de integridade.
- Texto vindo da internet ou de arquivos é resumido sem acesso às ferramentas, então não consegue acionar o computador.
- Internet, arquivos, memória e controle do computador podem ser desligados separadamente nas configurações.

## Instalação

Desenvolvido e testado em **um único computador**: Windows 11, Ryzen 5 5500, 16 GB de RAM e RX 580 de 8 GB. O instalador ainda não foi testado do zero em outra máquina; se algo falhar, abra uma issue. Reserve cerca de 20 GB, contando as ferramentas de compilação.

1. Baixe este repositório (Code > Download ZIP) e extraia em uma pasta definitiva.
2. Abra `Instalar.cmd`. Ele mostra o que falta, pede confirmação antes de baixar o OpenJarvis e pode ser aberto de novo: o que está pronto é pulado.
3. Abra o **Jarvis** pelo atalho criado na Área de Trabalho. A opção de iniciar com o Windows fica em Configurações > Geral.

Para só conferir o que falta, sem mudar nada: `.\Instalar.cmd -Verificar`.

<details>
<summary>Instalação manual</summary>

1. Instale o Microsoft Build Tools 2022 com a carga de trabalho de C++.
2. Instale o OpenJarvis pelo [instalador oficial para Windows](https://open-jarvis.github.io/OpenJarvis/getting-started/install/), que também instala o `uv` e o Ollama. Depois acrescente a voz:

   ```powershell
   cd "$env:LOCALAPPDATA\OpenJarvis\src"
   uv sync --extra desktop --extra voice --group desktop-native
   ollama pull qwen3.5:4b
   ```

3. Copie `config.exemplo.toml` para `%USERPROFILE%\.openjarvis\config.toml`.
4. Na pasta deste projeto:

   ```powershell
   $py = "$env:LOCALAPPDATA\OpenJarvis\src\.venv\Scripts\python.exe"
   uv pip install --python $py --target libs --no-deps -r requirements.txt
   & $py jarvis\baixar_modelos.py        # --todas-as-vozes inclui as do Piper
   & $py jarvis\atalhos.py               # monta o Jarvis.exe e cria o atalho
   ```

</details>

O `Jarvis.exe` é compilado no seu computador a partir de `jarvis/Jarvis.cs` e não é assinado. Se o Windows bloqueá-lo, use `Abrir Jarvis.cmd`.

Os modelos vão para `D:\OpenJarvis`, se essa pasta existir, ou para `%LOCALAPPDATA%\AssistenteVoz\modelos`. Para escolher outro lugar, defina a variável `JARVIS_MODELOS` antes.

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
| `desenhos.py` | Desenhos animados das tarefas |
| `assistente.py` | Ciclo de ouvir, entender, agir e falar |
| `ferramentas.py` | Comandos: clima, internet, arquivos, memória e computador |
| `memoria.py` | Segundo cérebro em Markdown |
| `vozes.py` | Kokoro, misturas e Piper |
| `atalhos.py` / `Jarvis.cs` | Atalhos do Windows / fonte do `Jarvis.exe` |
| `chamada.py` / `palmas.py` | Detectores de "Hey Jarvis" e das palmas |
| `preferencias.py` / `textos.py` | Preferências e pastas / comparação de textos |

Para acrescentar uma habilidade: crie a função em `jarvis/ferramentas.py`, inclua-a em `_TODAS` e `TAREFAS` e, se for um comando simples, em `comando_direto`.

## Testes

```powershell
$py = "$env:LOCALAPPDATA\OpenJarvis\src\.venv\Scripts\python.exe"
& $py testes\testar_memoria.py
& $py testes\testar_comandos.py
& $py testes\testar_palmas.py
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
- Carregar o modelo de um HD leva cerca de 40 segundos. Uma vez ele foi descarregado no meio de um teste, sem causa identificada.

## Licença

O código está sob a [licença MIT](LICENSE). Os modelos e bibliotecas têm licenças próprias. Atenção: os modelos do "Hey Jarvis" **não permitem uso comercial**.

## Créditos

[OpenJarvis](https://github.com/open-jarvis/OpenJarvis), [Ollama](https://ollama.com), [Qwen](https://ollama.com/library/qwen3.5), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [openWakeWord](https://github.com/dscripka/openWakeWord) (modelos prontos com licença não comercial, CC BY-NC-SA 4.0), [Piper](https://huggingface.co/rhasspy/piper-voices) (vozes Faber, Cadu e Jeff em CC0; Edresson em CC BY 4.0, do [TTS-Portuguese Corpus](https://github.com/Edresson/TTS-Portuguese-Corpus)), [Open-Meteo](https://open-meteo.com) e PySide6.
