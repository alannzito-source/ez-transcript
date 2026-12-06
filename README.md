<p align="center">
  <img src="EZT-VTT.png" width="128" alt="EZ Transcript" />
</p>

<h1 align="center">EZ Transcript</h1>

<p align="center">
  <strong>Transcreva qualquer vídeo, em segundos.</strong><br/>
  <em>Transcribe any video, in seconds.</em>
</p>

<p align="center">
  <a href="https://github.com/alannzito-source/ez-transcript/releases/latest"><strong>Download macOS &amp; Windows (Releases)</strong></a>
</p>

---

## Português (PT-BR)

Aplicativo desktop local e autossuficiente para extrair legendas e transcrever vídeos ou arquivos de áudio sem precisar instalar Python ou configurar ambiente.

### O que faz
- **Extração local gratuita:** obtém legendas nativas ou automáticas diretamente do YouTube e plataformas compatíveis com `yt-dlp`, sem usar API externa e sem baixar o vídeo completo.
- **Múltiplos idiomas:** detecta os idiomas disponíveis e gera um arquivo por idioma selecionado.
- **Modo Whisper HD (opcional):** quando não há legenda local disponível — ou ao enviar arquivos de vídeo/áudio do computador — converte o áudio localmente via FFmpeg embutido e transcreve com `whisper-large-v3-turbo` usando sua própria chave gratuita da API [Groq](https://console.groq.com/keys).
- **Execução em lote:** aceita várias URLs (uma por linha, de plataformas diferentes) com barra de progresso em tempo real.
- **Formatos de saída:** `.txt`, `.md`, `.srt` e `.vtt`, com opção de incluir ou remover timecodes.
- **Preferências salvas:** escolha a pasta de saída uma vez e o aplicativo lembra da sua configuração.

### Como usar
1. Acesse [**Releases**](https://github.com/alannzito-source/ez-transcript/releases/latest) e baixe o arquivo do seu sistema:
   - **Windows:** `EZ_Transcript_Windows.zip` -> extraia e dê dois cliques em `EZ_Transcript.exe`.
   - **macOS:** `EZ_Transcript_macOS.zip` -> extraia e dê dois cliques em `EZ_Transcript.app`. *(Na primeira abertura, caso o macOS exiba aviso de segurança, clique com o botão direito -> Abrir).*
2. Cole uma ou mais URLs (ou anexe um arquivo local), escolha a pasta de saída e clique em **Transcrever Agora**.
3. Opcional: clique em **API Groq** no topo para inserir sua chave caso queira usar o Whisper em vídeos sem legenda ou arquivos locais.

---

## English (EN)

Standalone local desktop app to extract subtitles and transcribe videos or audio files without installing Python or setting up dependencies.

### Features
- **Free local extraction:** pulls native or auto-generated subtitles directly from YouTube and `yt-dlp`-supported platforms without external APIs or downloading full video files.
- **Multi-language support:** detects available subtitle languages and saves one output file per selected language.
- **Optional Whisper HD mode:** when local subtitles are unavailable — or for local video/audio files — compresses audio locally via bundled FFmpeg and transcribes with `whisper-large-v3-turbo` using your own [Groq](https://console.groq.com/keys) API key.
- **Batch processing:** paste multiple URLs (one per line, mixed platforms) with live progress tracking.
- **Output formats:** `.txt`, `.md`, `.srt`, and `.vtt`, with a toggle to include or strip timecodes.
- **Saved preferences:** pick your output folder once and reuse it across sessions.

### Quick Start
1. Go to [**Releases**](https://github.com/alannzito-source/ez-transcript/releases/latest) and download the build for your OS:
   - **Windows:** `EZ_Transcript_Windows.zip` -> unzip and double-click `EZ_Transcript.exe`.
   - **macOS:** `EZ_Transcript_macOS.zip` -> unzip and double-click `EZ_Transcript.app`. *(On first launch, if macOS shows a security prompt, right-click -> Open).*
2. Paste one or more video URLs (or attach a local media file), select your output folder, and click **Transcrever Agora**.
3. Optional: click **API Groq** in the header to add your key for Whisper transcription on videos without captions or local files.

---

### Run from source / Rodar via código-fonte

    python3 ez_transcript.py

---

<p align="center">
  Desenvolvido por <a href="https://www.vclsdigital.com">VCLS Digital</a> • VTT Tool
</p>
