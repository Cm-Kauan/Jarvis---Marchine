# Jarvis

Assistente de voz em português para Windows, com uma ilha flutuante no topo da tela. O modelo de linguagem, o reconhecimento de voz e a fala rodam no próprio computador, sem contas nem chaves de API. É construído sobre o [OpenJarvis](https://github.com/open-jarvis/OpenJarvis).

![Estados da ilha](docs/ilha.png)

## O que ele faz

- Acorda com **"Hey Jarvis"**, **duas palmas** ou um clique na ilha.
- Mostra o que está fazendo com um desenho para cada tarefa e quatro etapas: ouvir, entender, fazer e responder.
- Responde sobre clima e pesquisa na internet.
- Lê documentos (`.txt`, `.md`, `.csv`, `.pdf`, `.docx`) de Documentos, Área de Trabalho e Downloads.
- Abre e fecha aplicativos, sites e pastas; controla volume e música; captura a tela; bloqueia, reinicia e desliga.

Passe o mouse na ilha e clique na engrenagem para trocar voz, velocidade, tom, formas de chamar, permissões, cidade e cor.

![Configurações](docs/configuracoes.png)

## Privacidade e segurança

- O áudio é analisado na memória e nunca é gravado. As conversas não são salvas.
- Só o termo pesquisado vai para um buscador (Brave, Bing, Google ou Yahoo) e só a cidade vai para o Open-Meteo. O conteúdo dos arquivos não sai do computador.
- Ele não apaga arquivos nem executa comandos livres. Desligar e reiniciar pedem confirmação por voz.
- Texto vindo da internet ou de arquivos é resumido sem acesso às ferramentas, então não consegue acionar o computador.
- Internet, arquivos e controle do computador podem ser desligados separadamente nas configurações.

## Instalação

Desenvolvido e testado em **um único computador**: Windows 11, Ryzen 5 5500, 16 GB de RAM e RX 580 de 8 GB. Os passos abaixo reúnem o que foi feito nele, mas ainda não foram repetidos do zero em outra máquina. Reserve cerca de 20 GB, contando as ferramentas de compilação.

1. Instale o Python 3.13 e o Microsoft Build Tools 2022 com a carga de trabalho de C++.
2. Instale o OpenJarvis pelo [instalador oficial para Windows](https://open-jarvis.github.io/OpenJarvis/getting-started/install/), que também instala o `uv` e o Ollama. Depois acrescente a voz:

   ```powershell
   cd "$env:LOCALAPPDATA\OpenJarvis\src"
   uv sync --extra desktop --extra voice --group desktop-native
   ollama pull qwen3.5:4b
   ```

3. Copie `config.exemplo.toml` para `%USERPROFILE%\.openjarvis\config.toml`.
4. Na pasta deste projeto, instale a interface e baixe os modelos:

   ```powershell
   $py = "$env:LOCALAPPDATA\OpenJarvis\src\.venv\Scripts\python.exe"
   uv pip install --python $py --target libs --no-deps -r requirements.txt
   & $py baixar_modelos.py
   ```

   Os modelos vão para `D:\OpenJarvis`, se essa pasta existir, ou para `%LOCALAPPDATA%\AssistenteVoz\modelos`. Para escolher outro lugar, defina a variável `JARVIS_MODELOS` antes.
5. Abra `Iniciar assistente.cmd`. A opção de iniciar com o Windows fica em Configurações > Geral.

## Arquivos

| Arquivo | Papel |
|---|---|
| `ilha.pyw` | Janela, animações e mouse |
| `painel.py` | Configurações |
| `desenhos.py` | Desenhos animados das tarefas |
| `assistente.py` | Ciclo de ouvir, entender, agir e falar |
| `ferramentas.py` | Clima, internet, arquivos e controle do computador |
| `chamada.py` / `palmas.py` | Detectores de "Hey Jarvis" e das palmas |
| `preferencias.py` | Preferências e pastas |

Para acrescentar uma habilidade: crie a função em `ferramentas.py`, inclua-a em `_TODAS` e `TAREFAS` e, se for um comando simples, em `comando_direto`.

## Testes

```powershell
& $py testar_palmas.py
& $py testar_comandos.py
& $py testar_ferramentas.py pc        # ou: internet, arquivos (precisam do Ollama)
```

Nos testes, as ações no computador são simuladas.

## Limitações conhecidas

- O modelo de 4b erra fatos. Confira o que for importante.
- "Hey Jarvis" precisa do H soprado, quase "rei Jarvis".
- Headsets com redução de ruído podem abafar as palmas. Use "Calibrar palmas".
- Na RX 580, o modelo às vezes devolveu texto sem sentido ou erro 500. Há uma proteção em `assistente.py`, mas a causa não foi confirmada.
- Carregar o modelo de um HD leva cerca de 40 segundos. Uma vez ele foi descarregado no meio de um teste, sem causa identificada.

## Créditos

[OpenJarvis](https://github.com/open-jarvis/OpenJarvis), [Ollama](https://ollama.com), [Qwen](https://ollama.com/library/qwen3.5), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [openWakeWord](https://github.com/dscripka/openWakeWord) (modelos prontos com licença não comercial, CC BY-NC-SA 4.0), [Open-Meteo](https://open-meteo.com) e PySide6.
