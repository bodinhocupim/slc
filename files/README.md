# SilêncioCut PRO

Editor de vídeo para Windows, feito em Python (Tkinter) + FFmpeg:

- Remove silêncios automaticamente.
- Gera **Shorts 9:16** com prévia, webcam, título, legenda e imagens sobre o vídeo.
- Legendas automáticas (faster-whisper), títulos com IA, música e áudios extras.

## Requisitos

- Python 3.10 ou superior (com Tkinter)
- [FFmpeg](https://ffmpeg.org/) no PATH (o app também tenta baixar sozinho)
- Pacotes Python: `pip install -r requirements.txt`

## Como rodar

```bash
python SilencioCut_PRO_Moderno.py
```

O app abre maximizado. As configurações ficam em `~/.silenciocut`.

## Observações

- Legendas automáticas: o app oferece instalar o `faster-whisper` na primeira vez (≈200 MB).
- Chaves de IA (títulos) são digitadas no app e ficam só no seu computador, nunca neste repositório.

## Baixar o programa pronto (sem instalar Python)

Vá em **Releases** (barra lateral direita deste repositório) e baixe o `SilencioCut.exe`.
Dê dois cliques para abrir. O Windows pode mostrar um aviso de "aplicativo desconhecido":
clique em *Mais informações → Executar assim mesmo*.

## Para quem mantém o projeto: gerar uma nova versão

1. Aba **Releases → Draft a new release**.
2. Em *Choose a tag* digite `v1.0` (e depois `v1.1`, `v1.2`...) e clique em *Create new tag*.
3. Clique em **Publish release**.
4. Aba **Actions**: o `SilencioCut.exe` é gerado sozinho (uns 10–15 min) e anexado à release.

Também dá para gerar sem publicar: **Actions → Gerar SilencioCut.exe → Run workflow**
e baixar o arquivo em *Artifacts*.
