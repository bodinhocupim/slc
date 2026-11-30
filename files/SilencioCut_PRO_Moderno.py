#!/usr/bin/env python3
"""
SilêncioCut - detecta, CONTA, remove os silêncios, adiciona música de fundo e ajusta volumes.
Visual inspirado no CapCut: tema escuro, painéis, linha do tempo com forma de onda.

Novidades de corte manual (estilo CapCut):
  - Botão "✂ Cortar" ou Ctrl+B: divide o trecho no playhead
  - Clique em um trecho mantido (faixa Resultado, junta ao Original) para selecionar
  - Arraste as pontas brancas do trecho selecionado para aparar (trim)
  - Botão "🗑 Apagar" ou tecla Delete/Backspace: remove o trecho selecionado
  - Funciona junto com a detecção automática de silêncios

Legendas na exportação normal, fontes e forma do título (novo):
  - Exportar: opção "Gerar legendas automáticas" (Whisper offline; embaixo / centro / em cima).
    Estilo em Ajustes > Exportação > "Estilo da legenda"; o tamanho se ajusta à altura do vídeo
  - Título: contorno (espessura + cor) da forma e paleta maior de cores para a forma
  - Fontes: botão "Baixar novas fontes" no seletor de fonte (Google Fonts ou arquivo .ttf/.otf);
    ficam em ~/.silenciocut/fontes e valem para a legenda e o título (prévia e vídeo exportado)

Melhores momentos (novo):
  - Botão "★ Achar melhores momentos" (painel Ajustes): analisa volume, empolgação da voz,
    quantidade de fala e mudanças de cena e marca os trechos mais fortes em dourado na timeline
  - Aba "★ Top" lista os momentos; clique = pular para ele, duplo clique = tocar
  - "Manter só os melhores" deixa na timeline apenas esses trechos (pronto para exportar)
  - "Exportar Shorts" junta os momentos num único vídeo vertical 9:16; antes de exportar você
    desenha na prévia a área da WEBCAM, que é recortada e colocada no topo do Short
  - Opcional: "Usar transcrição" (pip install faster-whisper) ranqueia também pelo que é dito
  - Aprimorado: nota por "destaque local" (vale para quem fala baixo), penaliza pausas longas, intro/outro
    e enrolação (né, tipo, hum), reconhece frases de gancho e risadas, espalha os momentos pelo vídeo,
    corta em fim de frase e mostra POR QUÊ cada trecho foi escolhido; refazer a busca é instantâneo

Zoom dinâmico (novo):
  - Painel Ajustes > "ZOOM DINÂMICO": escolhe um efeito que é aplicado em CADA corte do vídeo
    (Pulso, Zoom in, Zoom out, Vai e volta, Punch-in, Respirar, Impacto, Push lento, Tremor,
    Deslize, Pulso + Flash ou Aleatório), com controle de
    intensidade e de duração. Vale na exportação normal e nos Shorts (a webcam não é afetada).

Baixar vídeos (novo):
  - Aba "⬇ Baixar": cole o link de um vídeo (YouTube, Reddit, TikTok, Twitch, Kick, X/Twitter, Instagram, Facebook, Vimeo… ou
    qualquer site que o yt-dlp suporte; link direto de .mp4 também), escolha a
    qualidade (Melhor, 4K, 2K, 1080p, 720p, 480p ou só áudio mp3) e baixe. O arquivo vai para a biblioteca
    de vídeos automaticamente (pip install yt-dlp; o app oferece instalar sozinho).

Short manual pela linha do tempo (novo):
  - Clique com o botão DIREITO na linha do tempo: marque o início e o fim do Short (ou use "Short rápido
    a partir daqui": 15/30/45/60/90 s) e escolha "Criar Short do trecho marcado". O trecho aparece em
    azul na régua. Arrastar com o botão direito continua movendo a linha do tempo.

Ajustes em janela flutuante (novo):
  - Botão "🗗 Janela" no topo do painel Ajustes solta o painel INTEIRO numa janela que você move e
    redimensiona (lembra tamanho e posição). Fechar a janela ou clicar em "📌 Encaixar" devolve ao lugar.

Janela flutuante por seção (novo):
  - Cada seção do painel Ajustes (Detecção, Melhores momentos, Corte & áudio, Zoom dinâmico, Exportação)
    tem um botão 🗗 no título que a solta numa janela só dela. 📌 (ou fechar a janela) encaixa de volta.

Live ao vivo (novo, aba 🔴 Live):
  - Cole o link da live, clique em "🔴 Gravar live" (grava em pedaços de 10 s, sem recodificar) e, a qualquer
    momento, clique em 15s / 30s / 60s / 90s (ou digite os segundos) para cortar os ÚLTIMOS segundos num clipe.
    O clipe vai para a biblioteca e, se marcado, já abre no Short. "Guardar só os últimos N min" limita o disco.

Clipes automáticos da live (novo): ligue "⚡ Clipes automáticos", escolha o tamanho (15–90 s) e a
  sensibilidade; o app detecta picos de SOM (grito, risada) e de CHAT (Twitch/YouTube) e corta sozinho,
  salvando em "Clips automáticos" e na biblioteca.

Clipes por tempo + título automático (novo, aba 🔴 Live):
  - "🕙 Clipar a live a cada X min" (padrão 10 min): enquanto grava, corta sozinho um clipe a cada 10 minutos
    (o resto final também é salvo ao parar). Cada clipe ganha um TÍTULO automático (lê a fala com o Whisper;
    usa a IA configurada, se houver; senão a biblioteca de títulos) e o título vira o nome do arquivo.
    Salva em "Clipes por tempo" e na biblioteca. Também há o botão manual "10 min" (últimos 10 minutos).

Requisito: Python e ffmpeg instalados (ffmpeg e ffprobe no PATH ou ao lado do script/.exe).
O módulo silenciocut_ffmpeg_setup.py deve ficar ao lado deste script (ou incluído no pacote .exe).
"""
import base64
import bisect
import importlib
import importlib.util
import json
import logging
import logging.handlers
import math
import os
import queue
import random
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from array import array

import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
from tkinter import font as tkfont
try:
    from silenciocut_ffmpeg_setup import install as instalar_ffmpeg
    _ERRO_MODULO_FFMPEG = ""
except Exception as _e_modulo_ffmpeg:
    # O app também pode ser distribuído como .exe sem este módulo auxiliar.
    instalar_ffmpeg = None
    _ERRO_MODULO_FFMPEG = str(_e_modulo_ffmpeg)

# ---------------------------------------------------------------- padrões
LIMIAR_PADRAO = -35.0         # dB. Mais negativo = só considera silêncio o que for MUITO baixo
DURACAO_PADRAO = 0.5          # segundos mínimos para contar como silêncio
MARGEM_PADRAO = 0.15          # folga mantida antes/depois da fala ao remover
VOLUME_MUSICA_PADRAO = 0.15   # 15% do volume original para não abafar a voz
VOLUME_VOZ_PADRAO = 1.0       # 1.0 = volume original, 1.5 = +50%, 2.0 = dobro
DESTAQUE_DUR_PADRAO = 30      # segundos de cada "melhor momento"
DESTAQUE_QTD_PADRAO = 5       # quantos melhores momentos procurar
# Palavras que costumam marcar gancho, revelação ou emoção (PT + EN + gírias de creators)
PALAVRAS_FORTES = (
    "incrível", "inacreditável", "importante", "atenção", "cuidado", "segredo", "dica", "erro",
    "nunca", "sempre", "olha", "nossa", "caramba", "meu deus", "impressionante", "melhor", "pior",
    "descobri", "verdade", "problema", "solução", "resultado", "surpresa", "ninguém", "espera",
    " mentira", "sério", "séria", "bomba", "viral", "hacks", "truque", "golpe", "alerta",
    "não acredito", "você não", "olha só", "presta atenção", "isso muda", "o que ninguém",
    "amazing", "important", "secret", "never", "always", "wow", "mistake", "best", "worst",
    "insane", "crazy", "unbelievable", "watch this", "you won't", "nobody talks", "game changer")
# Frases de GANCHO: abrem ou seguram a atenção; pesam mais que uma palavra forte solta
FRASES_GANCHO = (
    "você sabia", "voce sabia", "vou te mostrar", "vou mostrar", "o segredo", "a verdade é",
    "ninguém te conta", "ninguém fala", "olha isso", "olha o que", "antes de mais nada",
    "spoiler", "plot twist", "de repente", "acabou de", "não faça isso", "pare de", "para de",
    "o maior erro", "por que", "por quê", "como fazer", "passo a passo", "três coisas",
    "3 coisas", "você precisa", "você tem que", "did you know", "here's the thing",
    "the secret", "the truth", "stop doing", "let me show", "the biggest mistake", "how to",
    "you need to", "wait for it")
# Risadas e reações espontâneas (emoção real, ótimas para Shorts)
RE_REACAO = re.compile(r"(?<!\w)(?:k{3,}|(?:ha){2,}h?|(?:he){2,}h?|(?:rs){2,}|lol|lmao|aaa+h*"
                       r"|nossa|uau|caramba|wow)(?!\w)")
# Muletas de fala: muitas seguidas indicam trecho enrolado (a nota do texto cai)
MULETAS = frozenset(("né", "tipo", "hum", "ahn", "uhm", "éh", "aham", "uh", "sabe", "entendeu",
                     "like"))
# Rótulos (na ordem dos sinais de achar_destaques) para explicar POR QUE o trecho foi escolhido
ROTULOS_DEST = ("voz forte", "empolgação", "muita fala", "cenas", "o que é dito",
                "gancho forte", "picos de voz", "destaca-se do resto")
DEST_DIVERSIDADE = 0.25       # penaliza (até 25%) trechos colados em outro já escolhido
DEST_PAUSA_MIN = 2.0          # s de silêncio seguido que contam como "pausa longa" dentro do trecho
DEST_CONTRASTE_JANELA = 30.0  # s de cada lado usados para medir "mais alto que o entorno"
ZOOM_INTENSIDADE_PADRAO = 0.08   # 8% de aproximação no pico do efeito
ZOOM_DURACAO_PADRAO = 1.0        # segundos que a animação do zoom leva em cada corte
# (nome, descrição) dos efeitos de zoom aplicados a cada corte
EFEITOS_ZOOM = [
    ("Nenhum", "Sem zoom nos cortes."),
    ("Pulso", "Entra e sai: aproxima e volta ao normal no começo de cada corte."),
    ("Zoom in", "Aproxima suavemente no começo de cada corte e mantém."),
    ("Zoom out", "Começa aproximado e afasta suavemente no começo de cada corte."),
    ("Vai e volta", "Alterna entre cortes: um aproxima, o próximo afasta (movimento contínuo)."),
    ("Punch-in", "Estilo YouTuber: corte sim, corte não, com a imagem mais próxima."),
    ("Respirar", "Entra e sai devagar durante o corte inteiro."),
    ("Impacto", "Começa aproximado e quica até assentar, como uma batida."),
    ("Push lento", "Aproximação lenta e contínua durante o corte inteiro."),
    ("Tremor", "A câmera treme no começo do corte e depois acalma."),
    ("Deslize", "A câmera desliza de lado durante o corte (alterna a direção)."),
    ("Pulso + Flash", "Pulso de zoom com um clarão rápido no começo do corte."),
    ("Aleatório", "Mistura Pulso, Zoom in, Zoom out, Punch-in e Impacto a cada corte."),
]
PASSO_ENERGIA = 0.5           # resolução da análise de volume (segundos)
SELECT_MIN_TRECHOS = 24       # a partir de quantos cortes a exportação usa o modo rápido (select)
WHISPER_JUNTAR_GAP = 3.0      # s: faixas mais próximas que isso viram uma só chamada do Whisper
WHISPER_FOLGA = 0.75          # s extras em volta de cada faixa transcrita (não cortar palavra)
# Fração do início/fim do vídeo penalizada (intros/outros longos costumam engolir o ranking)
DEST_PENAL_BORDA = 0.08
# Espaço mínimo entre dois destaques (evita vários trechos colados no mesmo pico)
DEST_GAP_MIN = 1.5

# ---------------------------------------------------------------- visual (CapCut)
BG = "#0b1017"
TOPO = "#101720"
PANEL = "#171f2a"
PANEL2 = "#202b38"
BORDA = "#2c3a49"
TEXTO = "#f3f6fa"
MUDO = "#9aa9bb"
ACCENT = "#55e6d1"
ACCENT_H = "#84f3e3"
ACCENT_DIM = "#33c8b3"
CLIPE = "#132b31"
CLIPE_BORDA = "#35717a"
VERMELHO = "#ff4d6d"
VERMELHO_ESC = "#4d1a27"
MANTIDO = "#1aa7b0"
MANTIDO_BORDA = "#0f6f76"
DOURADO = "#ffc933"
FULL_CAM = "#c77dff"

F = "Segoe UI"
FONTE = (F, 10)
FONTE_B = (F, 10, "bold")
FONTE_S = (F, 8)
FONTE_MONO = ("Consolas", 9)

FLAGS = 0x08000000 if os.name == "nt" else 0  # esconde janela preta do ffmpeg no Windows

# ---------------------------------------------------------------- log de erros e preferências
PASTA_CFG = os.path.join(os.path.expanduser("~"), ".silenciocut")
PASTA_FONTES = os.path.join(PASTA_CFG, "fontes")   # fontes baixadas/instaladas pelo app
PASTA_FFMPEG = os.path.join(PASTA_CFG, "ffmpeg")   # ffmpeg baixado automaticamente pelo app
ARQ_LOG = os.path.join(PASTA_CFG, "silenciocut.log")
ARQ_CFG = os.path.join(PASTA_CFG, "config.json")
log = logging.getLogger("silenciocut")


def iniciar_log():
    """Grava erros e avisos em ~/.silenciocut/silenciocut.log (rotaciona sozinho)."""
    if log.handlers:
        return
    log.setLevel(logging.INFO)
    try:
        os.makedirs(PASTA_CFG, exist_ok=True)
        h = logging.handlers.RotatingFileHandler(ARQ_LOG, maxBytes=500_000, backupCount=2,
                                                 encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(threadName)s] %(message)s"))
        log.addHandler(h)
    except OSError:
        log.addHandler(logging.NullHandler())

    def _exc_global(tipo, valor, tb):
        if not issubclass(tipo, KeyboardInterrupt):
            log.critical("Erro não tratado", exc_info=(tipo, valor, tb))
        sys.__excepthook__(tipo, valor, tb)

    def _exc_thread(args):
        if args.exc_type is not SystemExit:
            log.error("Erro em thread '%s'", getattr(args.thread, "name", "?"),
                      exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    sys.excepthook = _exc_global
    if hasattr(threading, "excepthook"):
        threading.excepthook = _exc_thread


iniciar_log()

ESTILO_LEGENDA_PADRAO = {"fonte": "Arial", "tamanho": 80, "cor_texto": "#FFFFFF",
                         "cor_destaque": "#FFC933", "contorno": 7, "maiusculas": True,
                         "cor_contorno": "#000000"}
ESTILO_TITULO_PADRAO = {"fonte": "Arial", "tamanho": 98, "cor_texto": "#FFFFFF", "contorno": 7,
                        "maiusculas": True, "cor_contorno": "#000000",
                        # forma geométrica (caixa colorida) atrás do título
                        "caixa": False, "forma": 0, "cor_caixa": "#E62117",
                        "folga_caixa": 30, "opacidade_caixa": 100,
                        # contorno da forma (px do vídeo 1080x1920; 0 = sem contorno) e a cor dele
                        "contorno_caixa": 0, "cor_contorno_caixa": "#FFFFFF",
                        # quanto tempo o título fica na tela (0 = até o fim do Short)
                        "duracao": 3.0}
# fontes mais usadas (só aparecem as que estão instaladas); a lista completa vem do sistema
FONTES_POPULARES = [
    "Arial", "Arial Black", "Impact", "Verdana", "Georgia", "Tahoma", "Trebuchet MS", "Segoe UI",
    "Segoe UI Black", "Segoe UI Semibold", "Calibri", "Cambria", "Candara", "Consolas", "Comic Sans MS",
    "Courier New", "Times New Roman", "Century Gothic", "Franklin Gothic Medium", "Bahnschrift",
    "Lucida Sans", "Lucida Console", "Palatino Linotype", "Rockwell", "Gill Sans MT", "Ink Free",
    "Bookman Old Style", "Garamond", "Copperplate Gothic Bold", "Berlin Sans FB Demi", "Haettenschweiler",
    "Showcard Gothic", "Stencil", "Jokerman", "Bauhaus 93", "Broadway", "Cooper Black", "Gabriola",
    "Ravie", "Chiller", "Magneto", "Kristen ITC", "Segoe Print", "Segoe Script", "Mistral", "Papyrus",
    "Helvetica", "Roboto", "Montserrat", "Open Sans", "Poppins", "Oswald", "Bebas Neue", "Anton",
    "Lato", "Ubuntu", "DejaVu Sans", "Liberation Sans",
    "Bangers", "Luckiest Guy", "Permanent Marker", "Black Ops One", "Russo One", "Archivo Black",
    "Righteous", "Lilita One", "Fredoka", "Baloo 2", "Rubik", "Inter", "Nunito", "Raleway",
    "Bowlby One", "Paytone One", "Titan One", "Passion One", "Alfa Slab One", "Chewy", "Bungee",
    "Pacifico", "Lobster", "Dancing Script", "Caveat", "Kanit", "Barlow Condensed", "Staatliches",
    "Fjalla One", "League Gothic", "Teko", "Rowdies", "Fugaz One", "Knewave", "Sigmar One",
    "Press Start 2P", "Creepster", "Squada One", "Changa One", "Archivo Narrow", "Sora", "Outfit",
]
# fontes sugeridas para baixar (Google Fonts, licença livre). Digite qualquer outra no diálogo.
FONTES_BAIXAVEIS = [
    "Anton", "Bebas Neue", "Oswald", "Montserrat", "Poppins", "Bangers", "Luckiest Guy",
    "Permanent Marker", "Black Ops One", "Russo One", "Archivo Black", "Righteous", "Lilita One",
    "Fredoka", "Baloo 2", "Rubik", "Inter", "Roboto", "Open Sans", "Lato", "Nunito", "Raleway",
    "Bowlby One", "Paytone One", "Titan One", "Passion One", "Alfa Slab One", "Chewy", "Bungee",
    "Pacifico", "Lobster", "Dancing Script", "Caveat", "Kanit", "Barlow Condensed", "Staatliches",
    "Fjalla One", "League Gothic", "Teko", "Rowdies", "Fugaz One", "Knewave", "Sigmar One",
    "Press Start 2P", "Creepster", "Squada One", "Changa One", "Sora", "Outfit", "Big Shoulders Display",
    "Shrikhand", "Rammetto One", "Bungee Shade", "Orbitron", "Chakra Petch", "Exo 2", "Saira Condensed",
    "Playfair Display", "Merriweather", "Abril Fatface", "Satisfy", "Amatic SC", "Special Elite",
]
# Pacote com fontes gratuitas do Google Fonts para títulos e legendas.
FONTES_PACOTE = (
    "Anton", "Bebas Neue", "Oswald", "Montserrat", "Poppins",
    "Bangers", "Luckiest Guy", "Permanent Marker", "Black Ops One", "Russo One",
    "Archivo Black", "Righteous", "Lilita One", "Fredoka", "Baloo 2",
    "Inter", "Roboto", "Open Sans", "Lato", "Nunito",
    "Bowlby One", "Paytone One", "Alfa Slab One", "Chewy", "Bungee",
    "Kanit", "Barlow Condensed", "Staatliches", "League Gothic", "Teko",
)
# paleta maior para a forma atrás do título e o contorno dela
CORES_FORMA = ["#FFFFFF", "#000000", "#E62117", "#FF3B30", "#FF9500", "#FFC933", "#FFE600", "#7CFF6B",
               "#00C853", "#00FFA3", "#2DE2E6", "#0A84FF", "#1E3A8A", "#7B3FF2", "#FF2D95", "#FF5E8A",
               "#B0B0B0", "#4B5563", "#8B5A2B", "#F5E6C8", "#111827", "#0F766E", "#BE123C", "#FDE68A"]
CORES_LEGENDA = ["#FFFFFF", "#FFC933", "#2DE2E6", "#7CFF6B", "#FF5E8A", "#000000",
                 "#FF3B30", "#FF9500", "#FFE600", "#00C853", "#0A84FF", "#7B3FF2",
                 "#FF2D95", "#B0B0B0", "#8B5A2B", "#00FFA3"]

# Cores nomeadas para o título colorido por palavra: [dourado]palavra[/] ou [#FFC933]palavra
CORES_TITULO_NOME = {
    "dourado": "#FFC933", "amarelo": "#FFC933", "gold": "#FFC933", "yellow": "#FFC933",
    "vermelho": "#FF3B30", "red": "#FF3B30", "laranja": "#FF9500", "orange": "#FF9500",
    "verde": "#7CFF6B", "green": "#7CFF6B", "cyan": "#2DE2E6", "azulclaro": "#2DE2E6",
    "azul": "#0A84FF", "blue": "#0A84FF", "rosa": "#FF5E8A", "pink": "#FF5E8A",
    "roxo": "#7B3FF2", "purple": "#7B3FF2", "branco": "#FFFFFF", "white": "#FFFFFF",
    "preto": "#000000", "black": "#000000", "cinza": "#B0B0B0", "gray": "#B0B0B0",
    "grey": "#B0B0B0", "lima": "#00FFA3", "magenta": "#FF2D95",
}


def _resolver_cor_titulo(tag):
    """'[dourado]', '[#FFC933]', '[/]' → '#RRGGBB' ou None (volta à cor padrão)."""
    t = (tag or "").strip().lower()
    if t in ("/", "padrao", "padrão", "default", "normal", "reset", ""):
        return None
    if t.startswith("#") and re.fullmatch(r"#[0-9a-f]{6}", t):
        return t.upper()
    if re.fullmatch(r"[0-9a-f]{6}", t):
        return ("#" + t).upper()
    return CORES_TITULO_NOME.get(t)


def parse_titulo_colorido(texto):
    """Interpreta tags de cor no título. Retorna lista de (trecho, cor_hex|None).
    Exemplos:  'Olha [dourado]ISSO[/] aqui'  ·  '[#FF3B30]BOMBA[#FFFFFF] total'
    Tags: [nome], [#RRGGBB], [/] (volta à cor padrão do estilo)."""
    s = str(texto or "")
    # remove chaves ASS acidentais; tags de cor usam colchetes
    s = re.sub(r"[\{\}]", "", s)
    out = []
    cor = None
    pos = 0
    for m in re.finditer(r"\[([^\[\]]{0,24})\]", s):
        if m.start() > pos:
            out.append((s[pos:m.start()], cor))
        cor = _resolver_cor_titulo(m.group(1))
        pos = m.end()
    if pos < len(s):
        out.append((s[pos:], cor))
    # junta vazios
    limpo = [(t, c) for t, c in out if t]
    return limpo or [("", None)]


def titulo_texto_plano(texto):
    """Título sem tags de cor (para quebra de linha e medição de largura)."""
    return "".join(t for t, _ in parse_titulo_colorido(texto))


# Paleta da barra "pintar palavra" (janela do título e janela dos títulos dos Shorts)
CORES_TITULO_PALETA = ["#FFC933", "#FF3B30", "#FF9500", "#FFE600", "#7CFF6B", "#00C853", "#2DE2E6",
                       "#0A84FF", "#7B3FF2", "#FF2D95", "#FF5E8A", "#FFFFFF", "#000000", "#B0B0B0"]
_RE_TAG_TITULO = re.compile(r"\[([^\[\]]{0,24})\]")


def _titulo_para_chars(raw):
    """Texto bruto (com tags de cor) -> (chars, cores, mapa).
    chars/cores: um item por letra VISÍVEL (cor None = cor padrão do estilo);
    mapa[i] = posição dessa letra no texto bruto."""
    s = str(raw or "")
    chars, cores, mapa = [], [], []
    estado = {"cor": None}

    def add(seg, base):
        for k, ch in enumerate(seg):
            if ch in "{}":          # o parser também ignora chaves
                continue
            chars.append(ch)
            cores.append(estado["cor"])
            mapa.append(base + k)

    pos = 0
    for m in _RE_TAG_TITULO.finditer(s):
        add(s[pos:m.start()], pos)
        estado["cor"] = _resolver_cor_titulo(m.group(1))
        pos = m.end()
    add(s[pos:], pos)
    return chars, cores, mapa


def _chars_para_titulo(chars, cores):
    """Inverso: monta o texto bruto com o mínimo de tags. Retorna (texto, pos) onde pos[i] é a
    posição da i-ésima letra visível no texto novo."""
    out, pos, atual, n = [], [], None, 0
    for ch, cor in zip(chars, cores):
        if cor != atual:
            tag = "[/]" if cor is None else f"[{cor}]"
            out.append(tag)
            n += len(tag)
            atual = cor
        pos.append(n)
        out.append(ch)
        n += 1
    return "".join(out), pos


def pintar_titulo(raw, a, b, cor):
    """Pinta as letras visíveis a..b-1 com `cor` ('#RRGGBB' ou None = cor padrão).
    Retorna (texto_novo, pos) — ver _chars_para_titulo."""
    chars, cores, _mapa = _titulo_para_chars(raw)
    for k in range(max(a, 0), min(b, len(chars))):
        cores[k] = cor.upper() if cor else None
    return _chars_para_titulo(chars, cores)


def titulo_sem_cores(raw):
    """Remove todas as tags de cor, mantendo o texto."""
    return "".join(_titulo_para_chars(raw)[0])


def titulo_para_ass(texto, cor_padrao_hex="#FFFFFF", maiusculas=False):
    """Converte título com tags de cor em texto ASS (\\c&HBBGGRR&) linha a linha.
    Retorna (linhas_planas_para_medida, texto_ass_com_\\N)."""
    partes = parse_titulo_colorido(texto)
    # aplica maiúsculas só no texto
    if maiusculas:
        partes = [(t.upper(), c) for t, c in partes]
    plano = "".join(t for t, _ in partes)
    # monta ASS mantendo as cores; quebra de linha é feita depois no texto plano
    # Aqui devolve o texto colorido inteiro (sem quebra); quem chama quebra o plano
    # e reaplica — ver _titulo_ass_linhas
    return plano, partes


def _titulo_ass_linhas(partes, tam, cor_padrao_hex="#FFFFFF"):
    """Quebra o título colorido em até 4 linhas.
    Retorna (linhas_planas, texto_ass, linhas_segs) onde linhas_segs é
    lista de lista de (trecho, cor_hex) — útil na prévia."""
    tokens = []  # (palavra, cor)
    for trecho, cor in partes:
        bits = re.split(r"(\s+)", trecho)
        for b in bits:
            if not b:
                continue
            tokens.append((b, cor))
    palavras = []
    for b, cor in tokens:
        if b.isspace():
            if palavras:
                palavras[-1] = (palavras[-1][0] + b, palavras[-1][1])
            continue
        palavras.append((b, cor))
    lim = titulo_max_chars(tam)
    exp = []
    for p, cor in palavras:
        while len(p.strip()) > lim:
            exp.append((p[:lim], cor))
            p = p[lim:]
        if p:
            exp.append((p, cor))
    linhas_tok, atual = [], []
    for p, cor in exp:
        vis = len(re.sub(r"\s+", " ", " ".join(x[0] for x in atual) + (" " + p if atual else p)).strip())
        if atual and vis > lim:
            linhas_tok.append(atual)
            atual = [(p.strip(), cor)]
        else:
            if not atual:
                atual = [(p.strip(), cor)]
            else:
                atual.append((" " + p.strip(), cor))
    if atual:
        linhas_tok.append(atual)
    linhas_tok = linhas_tok[:4]
    linhas_planas = []
    partes_ass = []
    linhas_segs = []
    pad = (cor_padrao_hex or "#FFFFFF").upper()
    if not pad.startswith("#"):
        pad = "#" + pad
    for toks in linhas_tok:
        plano = "".join(t for t, _ in toks).strip()
        linhas_planas.append(plano)
        segs = []
        pedacos = []
        cor_ant = object()
        for t, c in toks:
            cor = (c or pad).upper()
            if not cor.startswith("#"):
                cor = "#" + cor
            segs.append((t, cor))
            if cor != cor_ant:
                pedacos.append(f"{{\\c{_ass_cor(cor, pad)}&}}")
                cor_ant = cor
            pedacos.append(t.replace("{", "(").replace("}", ")"))
        partes_ass.append("".join(pedacos).strip())
        linhas_segs.append(segs)
    return linhas_planas, "\\N".join(partes_ass), linhas_segs


def titulo_max_chars(tam):
    """Quantas letras cabem por linha do título (1080 px de largura) para o tamanho de fonte dado."""
    return int(min(max(940 / (max(tam, 10) * 0.56), 8), 40))


def quebrar_titulo(texto, tam):
    """Quebra o título em até 4 linhas (palavras gigantes são cortadas). Igual na prévia e no vídeo."""
    lim = titulo_max_chars(tam)
    palavras = []
    for p in str(texto).split():
        while len(p) > lim:
            palavras.append(p[:lim])
            p = p[lim:]
        palavras.append(p)
    linhas, atual = [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if len(teste) > lim and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    return linhas[:4]


FORMAS_TITULO = ["Retângulo", "Arredondado", "Pílula", "Faixa"]
_CACHE_LARG_TITULO = {}   # (linha, fonte, tamanho) -> largura em px de 1080x1920 (preenchido pela janela)


def fonte_titulo_ass(et):
    return re.sub(r"[,\r\n]", " ", str(et.get("fonte") or "Arial")).strip() or "Arial"


def tam_titulo_ass(et):
    return int(min(max(int(et.get("tamanho", 98)), 20), 260))


def linhas_do_titulo(titulo, et):
    """Linhas do título como vão para o vídeo (sem tags de cor; maiúsculas; até 4 linhas)."""
    partes = parse_titulo_colorido(titulo)
    if et.get("maiusculas"):
        partes = [(t.upper(), c) for t, c in partes]
    linhas, _ass, _segs = _titulo_ass_linhas(partes, tam_titulo_ass(et), et.get("cor_texto") or "#FFFFFF")
    return linhas


def largura_titulo(linha, fonte, tam):
    """Largura da linha (px do vídeo 1080x1920). Usa a medida real da fonte quando a janela já
    mediu (ver App._medir_titulo_linhas); senão, uma estimativa."""
    v = _CACHE_LARG_TITULO.get((linha, fonte, tam))
    return v if v is not None else len(linha) * tam * 0.60


def titulo_caixa(larguras, n_linhas, tam, et):
    """Geometria da forma atrás do título, em px do vídeo 1080x1920 (o espaçamento entre linhas do
    libass é igual ao tamanho da fonte): dict(w, h, x0, pad_y, raio). O topo da forma é o topo do título."""
    folga = min(max(float(et.get("folga_caixa", 30)), 0.0), 200.0)
    pad_x, pad_y = folga, folga * 0.55
    forma = int(et.get("forma", 0)) if str(et.get("forma", 0)).lstrip("-").isdigit() else 0
    forma = min(max(forma, 0), len(FORMAS_TITULO) - 1)
    texto_w = max(larguras) if larguras else 0.0
    h = n_linhas * tam + 2 * pad_y
    w = 1080.0 if forma == 3 else min(texto_w + 2 * pad_x, 1080.0)
    r = (0.0, 0.28 * min(w, h), min(w, h) / 2, 0.0)[forma]
    return {"w": w, "h": h, "x0": (1080.0 - w) / 2, "pad_y": pad_y, "raio": r}


def desenho_caixa(w, h, r, ox=0.0, oy=0.0, espelho=False):
    """Comandos de desenho do ASS (modo p1) para um retângulo, com cantos arredondados se r > 0.
    `ox, oy` deslocam o desenho; `espelho` inverte o sentido do traçado (usado para abrir o 'buraco'
    do anel do contorno: sentidos opostos = área vazada)."""
    def P(x, y):
        if espelho:
            x = w - x
        return f"{ox + x:.1f} {oy + y:.1f}"
    if r < 1.0:
        return f"m {P(0, 0)} l {P(w, 0)} {P(w, h)} {P(0, h)}"
    r = min(r, w / 2, h / 2)
    k = r * 0.5523
    return (f"m {P(r, 0)} l {P(w - r, 0)} b {P(w - r + k, 0)} {P(w, r - k)} {P(w, r)} "
            f"l {P(w, h - r)} b {P(w, h - r + k)} {P(w - r + k, h)} {P(w - r, h)} "
            f"l {P(r, h)} b {P(r - k, h)} {P(0, h - r + k)} {P(0, h - r)} "
            f"l {P(0, r)} b {P(0, r - k)} {P(r - k, 0)} {P(r, 0)}")


# (rótulo, modelo do faster-whisper, tamanho do download na 1ª vez)
MODELOS_WHISPER = [("Rápida", "base", "≈140 MB"), ("Boa", "small", "≈460 MB"),
                   ("Alta", "medium", "≈1,5 GB")]
# (rótulo, código do Whisper). None = o Whisper adivinha (erra com música/intro e vira inglês)
IDIOMAS_WHISPER = [("Português", "pt"), ("Inglês", "en"), ("Espanhol", "es"), ("Automático", None)]
IDIOMA_WHISPER_PADRAO = "pt"


# ---------------------------------------------------------------- fontes do usuário (baixar / instalar)
_EXT_FONTE = (".ttf", ".otf")
_FONTES_REGISTRADAS = set()


def nome_familia_fonte(caminho):
    """Nome da família lido da tabela 'name' de um .ttf/.otf (ID 1; se faltar, ID 16). None se falhar."""
    try:
        with open(caminho, "rb") as f:
            d = f.read(4_000_000)
        if d[:4] == b"ttcf":
            off = struct.unpack(">I", d[12:16])[0]
        else:
            off = 0
        n_tab = struct.unpack(">H", d[off + 4:off + 6])[0]
        tab = None
        for i in range(n_tab):
            r = d[off + 12 + i * 16: off + 28 + i * 16]
            if r[:4] == b"name":
                tab = struct.unpack(">II", r[8:16])
                break
        if not tab:
            return None
        o, _ln = tab
        cont, so = struct.unpack(">HH", d[o + 2:o + 6])
        achados = {}
        for i in range(cont):
            plat, enc, lang, nid, ln, eo = struct.unpack(">HHHHHH", d[o + 6 + i * 12:o + 18 + i * 12])
            if nid not in (1, 16):
                continue
            bruto = d[o + so + eo:o + so + eo + ln]
            try:
                txt = bruto.decode("utf-16-be") if plat in (0, 3) else bruto.decode("latin-1")
            except UnicodeDecodeError:
                continue
            txt = txt.strip()
            if txt and (nid not in achados or (plat == 3 and lang == 0x409)):
                achados[nid] = txt
        return achados.get(1) or achados.get(16)
    except Exception:
        return None


def listar_fontes_usuario():
    """[(caminho, família)] das fontes na pasta de fontes do app."""
    out = []
    try:
        for nome in sorted(os.listdir(PASTA_FONTES)):
            if nome.lower().endswith(_EXT_FONTE):
                c = os.path.join(PASTA_FONTES, nome)
                out.append((c, nome_familia_fonte(c) or os.path.splitext(nome)[0]))
    except OSError:
        pass
    return out


def registrar_fonte(caminho):
    """Deixa a fonte visível para ESTE programa (a prévia usa isso). O vídeo exportado usa a pasta
    de fontes direto (opção fontsdir do ffmpeg), então funciona em qualquer sistema."""
    if caminho in _FONTES_REGISTRADAS:
        return True
    ok = False
    try:
        if os.name == "nt":
            import ctypes
            ok = ctypes.windll.gdi32.AddFontResourceExW(caminho, 0x10, 0) > 0    # FR_PRIVATE
        elif sys.platform != "darwin":
            import ctypes
            import ctypes.util
            lib = ctypes.util.find_library("fontconfig")
            if lib:
                fc = ctypes.CDLL(lib)
                fc.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
                ok = bool(fc.FcConfigAppFontAddFile(None, caminho.encode("utf-8")))
    except Exception:
        log.warning("Não consegui registrar a fonte %s", caminho, exc_info=True)
    if ok:
        _FONTES_REGISTRADAS.add(caminho)
    return ok


def registrar_fontes_usuario():
    for c, _fam in listar_fontes_usuario():
        registrar_fonte(c)


def fontsdir_filtro():
    """Trecho ':fontsdir=...' para o filtro subtitles (vazio se não houver fontes do usuário)."""
    try:
        if not any(n.lower().endswith(_EXT_FONTE) for n in os.listdir(PASTA_FONTES)):
            return ""
    except OSError:
        return ""
    return ":fontsdir='" + PASTA_FONTES.replace("\\", "/").replace(":", "\\:") + "'"


def instalar_fonte_arquivo(origem):
    """Copia um .ttf/.otf para a pasta de fontes do app. Retorna (caminho_novo, família)."""
    import shutil
    if not origem.lower().endswith(_EXT_FONTE):
        raise ValueError("Escolha um arquivo .ttf ou .otf")
    fam = nome_familia_fonte(origem)
    if not fam:
        raise ValueError("Esse arquivo não parece ser uma fonte válida")
    os.makedirs(PASTA_FONTES, exist_ok=True)
    dest = os.path.join(PASTA_FONTES, os.path.basename(origem))
    if os.path.abspath(origem) != os.path.abspath(dest):
        shutil.copyfile(origem, dest)
    registrar_fonte(dest)
    return dest, fam


def _urls_fonte_css(css):
    """URLs .ttf/.otf de uma folha de estilo do Google Fonts (sem repetir)."""
    vistos, out = set(), []
    for u in re.findall(r"url\(\s*['\"]?(https://[^)'\"\s]+)", css or ""):
        if u.lower().split("?")[0].endswith(_EXT_FONTE) and u not in vistos:
            vistos.add(u)
            out.append(u)
    return out


def baixar_fonte_google(familia, cancelado=None):
    """Baixa uma família do Google Fonts (regular e negrito, se existirem) para a pasta de fontes.
    Retorna a lista de caminhos salvos. Levanta RuntimeError com mensagem amigável se falhar."""
    import urllib.error
    import urllib.parse
    import urllib.request
    familia = re.sub(r"\s+", " ", (familia or "").strip())
    if not familia or not re.fullmatch(r"[A-Za-z0-9 ]{2,60}", familia):
        raise RuntimeError("Nome de fonte inválido (use só letras, números e espaços).")
    nome_url = urllib.parse.quote_plus(familia)
    cab = {"User-Agent": "curl/8.4.0"}     # sem navegador moderno o Google devolve .ttf (e não .woff2)

    def pegar(url, binario=False):
        req = urllib.request.Request(url, headers=cab)
        with urllib.request.urlopen(req, timeout=30) as r:
            dados = r.read()
        return dados if binario else dados.decode("utf-8", "replace")

    css = None
    for q in (f"family={nome_url}:wght@400;700", f"family={nome_url}"):
        try:
            css = pegar(f"https://fonts.googleapis.com/css2?{q}")
            break
        except urllib.error.HTTPError as e:
            if e.code not in (400, 404):
                raise RuntimeError(f"O Google Fonts respondeu erro {e.code}.")
        except (urllib.error.URLError, OSError) as e:
            raise RuntimeError(f"Sem conexão com o Google Fonts ({e}).")
    urls = _urls_fonte_css(css)
    if not urls:
        raise RuntimeError(f"Não achei a fonte '{familia}' no Google Fonts (confira o nome).")
    os.makedirs(PASTA_FONTES, exist_ok=True)
    base = re.sub(r"[^A-Za-z0-9]+", "", familia)
    salvos = []
    for k, u in enumerate(urls[:4]):
        if cancelado and cancelado():
            break
        ext = os.path.splitext(u.split("?")[0])[1].lower() or ".ttf"
        dest = os.path.join(PASTA_FONTES, f"{base}_{k + 1}{ext}")
        try:
            dados = pegar(u, binario=True)
        except (urllib.error.URLError, OSError) as e:
            raise RuntimeError(f"Falha ao baixar o arquivo da fonte ({e}).")
        if len(dados) < 1000:
            continue
        with open(dest, "wb") as f:
            f.write(dados)
        registrar_fonte(dest)
        salvos.append(dest)
    if not salvos:
        raise RuntimeError(f"O download de '{familia}' veio vazio.")
    return salvos



def ler_config():
    try:
        with open(ARQ_CFG, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def gravar_config(dados):
    try:
        os.makedirs(PASTA_CFG, exist_ok=True)
        with open(ARQ_CFG, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    except OSError:
        log.warning("Não consegui salvar as preferências", exc_info=True)


# ---------------------------------------------------------------- utilidades
def rodar(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=FLAGS)


def tempo(seg):
    seg = max(seg, 0)
    h = int(seg // 3600)
    m = int((seg % 3600) // 60)
    s = seg % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def tempo_curto(seg, dec=0):
    seg = max(seg, 0)
    h = int(seg // 3600)
    m = int((seg % 3600) // 60)
    s = seg % 60
    ss = f"{s:04.1f}" if dec else f"{int(s):02d}"
    return f"{h}:{m:02d}:{ss}" if h else f"{m}:{ss}"


def memoria_processo_mb():
    """RAM usada por este processo (RSS) em MB. Sem dependências extras."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(pmc)
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
                return pmc.WorkingSetSize / (1024 * 1024)
        else:
            try:
                with open("/proc/self/status", encoding="utf-8") as f:
                    for linha in f:
                        if linha.startswith("VmRSS:"):
                            return int(linha.split()[1]) / 1024.0
            except OSError:
                pass
            import resource
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if sys.platform == "darwin":
                return rss / (1024 * 1024)
            return rss / 1024.0
    except Exception:
        return None
    return None


def _cpu_tempo_processo():
    """Tempo de CPU do processo (user + system) em segundos."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class FILETIME(ctypes.Structure):
                _fields_ = [("dwLowDateTime", wintypes.DWORD),
                            ("dwHighDateTime", wintypes.DWORD)]

            def _ft_to_sec(ft):
                v = (ft.dwHighDateTime << 32) | ft.dwLowDateTime
                return v / 10_000_000.0

            creation, exit_t, kernel, user = FILETIME(), FILETIME(), FILETIME(), FILETIME()
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.kernel32.GetProcessTimes(
                    handle, ctypes.byref(creation), ctypes.byref(exit_t),
                    ctypes.byref(kernel), ctypes.byref(user)):
                return _ft_to_sec(kernel) + _ft_to_sec(user)
            return None
        import resource
        u = resource.getrusage(resource.RUSAGE_SELF)
        return u.ru_utime + u.ru_stime
    except Exception:
        return None


def formatar_ram(mb):
    if mb is None:
        return "—"
    if mb >= 1024:
        return f"{mb / 1024:.1f} GB"
    return f"{mb:.0f} MB"


def preparar_path():
    """Coloca o diretório do script e o ffmpeg baixado pelo app no início do PATH."""
    pastas = []
    if getattr(sys, "frozen", False):
        pastas.append(os.path.dirname(sys.executable))
    else:
        pastas.append(os.path.dirname(os.path.abspath(__file__)))
    # ffmpeg instalado automaticamente em ~/.silenciocut/ffmpeg/bin
    bin_ff = os.path.join(PASTA_FFMPEG, "bin")
    if os.path.isdir(bin_ff):
        pastas.append(bin_ff)
    # também a própria pasta (às vezes o usuário coloca o .exe ali)
    if os.path.isdir(PASTA_FFMPEG):
        pastas.append(PASTA_FFMPEG)
    prefixo = os.pathsep.join(pastas)
    os.environ["PATH"] = prefixo + os.pathsep + os.environ.get("PATH", "")


def ffmpeg_ok():
    """True se ffmpeg e ffprobe respondem no PATH atual."""
    try:
        r1 = rodar(["ffmpeg", "-version"])
        r2 = rodar(["ffprobe", "-version"])
        return r1.returncode == 0 and r2.returncode == 0
    except Exception:
        return False


def instalar_ffmpeg_automatico(progresso=None, cancelado=None):
    """Delegates installation to a separate module with ZIP path and integrity checks."""
    if instalar_ffmpeg is None:
        return False, ("Não foi possível carregar o módulo auxiliar de instalação do FFmpeg. "
                       "Mantenha silenciocut_ffmpeg_setup.py ao lado do script ou inclua-o no .exe.\n\n"
                       + _ERRO_MODULO_FFMPEG)
    return instalar_ffmpeg(PASTA_FFMPEG, ffmpeg_ok, preparar_path, log, progresso, cancelado)


# ---------------------------------------------------------------- análise (ffmpeg)
def duracao_video(arquivo):
    r = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=noprint_wrappers=1:nokey=1", arquivo])
    return float(r.stdout.strip())


def tem_stream(arquivo, tipo):
    """tipo: 'a' (áudio) ou 'v' (vídeo)"""
    r = rodar(["ffprobe", "-v", "error", "-select_streams", tipo,
               "-show_entries", "stream=index", "-of", "csv=p=0", arquivo])
    return bool(r.stdout.strip())


def limiar_automatico(arquivo):
    """Estima um limiar de silêncio a partir do volume médio do próprio vídeo."""
    r = rodar(["ffmpeg", "-i", arquivo, "-af", "volumedetect", "-vn", "-f", "null", "-"])
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
    if not m:
        return LIMIAR_PADRAO
    media = float(m.group(1))
    return round(max(min(media - 12, -25), -60), 1)


def detectar_silencios(arquivo, limiar, minimo, total):
    """Retorna lista de (inicio, fim) de TODOS os silêncios encontrados."""
    r = rodar(["ffmpeg", "-i", arquivo, "-af",
               f"silencedetect=noise={limiar}dB:d={minimo}",
               "-vn", "-f", "null", "-"])
    silencios, inicio = [], None
    for linha in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", linha)
        if m:
            inicio = max(float(m.group(1)), 0.0)
            continue
        m = re.search(r"silence_end: ([\d.]+)", linha)
        if m and inicio is not None:
            silencios.append((inicio, float(m.group(1))))
            inicio = None
    if inicio is not None:  # silêncio que vai até o fim do vídeo
        silencios.append((inicio, total))
    return silencios


def extrair_picos(arquivo, n=None):
    """Forma de onda simplificada (0..1) para desenhar na linha do tempo.
    Otimizado: menos amostras, loop em C via array, menos objetos Python."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arquivo, "-vn", "-ac", "1",
                        "-ar", "800", "-f", "s16le", "-"],   # 800 Hz em vez de 1000
                       capture_output=True, creationflags=FLAGS)
    dados = p.stdout[: len(p.stdout) // 2 * 2]
    a = array("h")
    a.frombytes(dados)
    if sys.byteorder == "big":
        a.byteswap()
    if not a:
        return []
    # Máximo bem menor: 8k picos já é mais que suficiente para qualquer tela
    if n is None:
        n = min(8000, max(1500, len(a) // 40))
    n = min(n, len(a))
    passo = len(a) / n
    picos = [0.0] * n
    for i in range(n):
        ini = int(i * passo)
        fim = int((i + 1) * passo)
        if fim <= ini:
            fim = ini + 1
        # max abs sem criar fatia intermediária grande
        pico = 0
        for j in range(ini, min(fim, len(a))):
            v = a[j]
            if v < 0:
                v = -v
            if v > pico:
                pico = v
        picos[i] = pico / 32768.0
    m = max(picos) or 1.0
    # potência 0.6 fica visualmente mais "cheia" e é mais barato que 0.7
    return [min(1.0, (v / m) ** 0.6) for v in picos]


def energia_por_passo(arquivo, passo=PASSO_ENERGIA):
    """Volume médio (dB) a cada `passo` segundos do áudio. Otimizado (sem fatias extras)."""
    sr = 2000
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arquivo, "-vn", "-ac", "1",
                        "-ar", str(sr), "-f", "s16le", "-"],
                       capture_output=True, creationflags=FLAGS)
    a = array("h")
    a.frombytes(p.stdout[: len(p.stdout) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    n = int(sr * passo)
    if n < 1 or not a:
        return []
    out = []
    # loop direto sem criar fatias Python a cada passo (mais rápido em vídeos longos)
    for i in range(0, len(a) - n + 1, n):
        soma = 0
        fim = i + n
        for j in range(i, fim):
            v = a[j]
            soma += v * v
        rms = math.sqrt(soma / n) / 32768.0
        out.append(20 * math.log10(rms) if rms > 1e-5 else -100.0)
    return out


def whisper_instalado():
    try:
        return importlib.util.find_spec("faster_whisper") is not None
    except (ImportError, ValueError):
        return False


def _pip_cmd(*args):
    """Monta comando pip com o mesmo Python do app."""
    return [sys.executable, "-m", "pip", *args]


def _pip_rodar(args, extra=None):
    """Roda pip e devolve (ok, texto_erro)."""
    cmd = _pip_cmd(*args) + (extra or [])
    r = rodar(cmd)
    if r.returncode == 0:
        return True, ""
    return False, (r.stderr or r.stdout or "")[-1200:]


def nvidia_presente():
    """Há uma placa NVIDIA no PC? (nvidia-smi ou encoder NVENC)"""
    try:
        import shutil
        if shutil.which("nvidia-smi"):
            return True
    except Exception:
        pass
    try:
        return bool(nvenc_disponivel("h264"))
    except Exception:
        return False


PACOTES_GPU_WHISPER = ["ctranslate2", "nvidia-cublas-cu12", "nvidia-cudnn-cu12"]


def instalar_gpu_whisper():
    """Instala/atualiza o necessário para o Whisper usar a placa NVIDIA (CUDA 12 + cuDNN 9).
    Retorna (ok, erro). Não é fatal para as legendas: sem isso o Whisper roda na CPU."""
    if getattr(sys, "frozen", False):
        return False, "App empacotado: não consegue instalar pacotes sozinho."
    ultimo = ""
    for extra in ([], ["--user"], ["--user", "--break-system-packages"]):
        ok, erro = _pip_rodar(["install", "-U"] + PACOTES_GPU_WHISPER, extra)
        if ok:
            importlib.invalidate_caches()
            global _CUDA_DLLS_OK
            _CUDA_DLLS_OK = False       # reavalia as pastas das DLLs na próxima vez
            return True, ""
        ultimo = erro
    return False, ultimo


def instalar_pacote(pacote):
    """Instala um pacote pip de forma robusta (Windows + Python novo).
    Para 'faster-whisper' faz preparação extra (pip/av) para evitar erro de build do av.
    Retorna (ok, erro)."""
    if getattr(sys, "frozen", False):
        return False, ("Este app está empacotado (.exe) e não consegue instalar pacotes sozinho.\n"
                       "Abra o terminal e rode:  pip install " + pacote)

    # 1) Atualiza o pip (evita vários erros de build em Python novo)
    _pip_rodar(["install", "--upgrade", "pip", "setuptools", "wheel"])

    extras_list = [[], ["--user"], ["--user", "--break-system-packages"]]

    def tentar(pacotes, extras=None):
        ultimo = ""
        for extra in (extras or extras_list):
            ok, erro = _pip_rodar(["install"] + pacotes, extra)
            if ok:
                importlib.invalidate_caches()
                return True, ""
            ultimo = erro
            if "No module named pip" in erro:
                return False, erro
        return False, ultimo

    # Caso especial: legendas / faster-whisper
    if pacote in ("faster-whisper", "faster_whisper"):
        # O 'av' só deve ser instalado a partir de wheel pronta (--only-binary): compilar no
        # Windows quase sempre falha (Cython/FFmpeg) e só demora. Se não houver wheel, avisa.
        so_wheel = ["--only-binary=av"]
        ok_av, erro_av = False, ""
        for av_spec in ("av>=12", "av==14.2.0", "av==13.1.0", "av"):
            ok_av, erro_av = tentar([av_spec] + so_wheel)
            if ok_av:
                break
        if not ok_av:
            v = "%d.%d" % (sys.version_info[0], sys.version_info[1])
            return False, ("Não existe versão pré-compilada do pacote 'av' para o seu Python (%s),\n"
                           "e compilar no Windows não funciona.\n\n"
                           "SOLUÇÃO: instale o Python 3.12 (python.org, marque 'Add to PATH') e rode:\n"
                           "  py -3.12 -m pip install av faster-whisper\n"
                           "  py -3.12 SilencioCut.py\n\n"
                           "Detalhe técnico:\n%s" % (v, (erro_av or "")[-400:]))
        def _gpu_extra():
            # Com placa NVIDIA, já instala o suporte à GPU (cuBLAS/cuDNN + ctranslate2 recente).
            # Best-effort: se falhar, o Whisper continua funcionando na CPU.
            try:
                if nvidia_presente():
                    ok_g, err_g = instalar_gpu_whisper()
                    if not ok_g:
                        log.warning("Suporte à GPU do Whisper não instalado: %s", (err_g or "")[-300:])
            except Exception:
                log.warning("Falha ao instalar suporte à GPU do Whisper", exc_info=True)

        # Agora o faster-whisper (av já instalado; nunca deixa o pip tentar compilar o av)
        ok, erro = tentar(["faster-whisper"] + so_wheel)
        if ok:
            _gpu_extra()
            return True, ""
        # Última tentativa: força versão que costuma funcionar
        ok, erro2 = tentar(["faster-whisper==1.1.1"] + so_wheel)
        if ok:
            _gpu_extra()
            return True, ""
        return False, (erro or erro2 or "Falha ao instalar faster-whisper.\n"
                       "Dica: use Python 3.12 e rode no terminal:\n"
                       "  python -m pip install --upgrade pip\n"
                       "  python -m pip install av faster-whisper")

    # Pacote normal (yt-dlp etc.)
    ok, erro = tentar([pacote])
    if ok:
        return True, ""
    return False, erro


PASTA_YOUTUBE = os.path.join(os.path.expanduser("~"), "Music", "SilencioCut_YouTube")
URL_AUDIO_LIBRARY = "https://studio.youtube.com/channel/UC/music"


def yt_dlp_instalado():
    return importlib.util.find_spec("yt_dlp") is not None


def yt_buscar(consulta, n=8):
    """Busca no YouTube (ou lê um link/playlist). Retorna [(titulo, duracao_seg, url)]."""
    import yt_dlp
    q = consulta.strip()
    if not re.match(r"https?://", q):
        q = f"ytsearch{n}:{q}"
    opts = {"quiet": True, "no_warnings": True, "extract_flat": "in_playlist",
            "skip_download": True, "playlistend": 30}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(q, download=False)
    saida = []
    for e in (info.get("entries") or [info]):
        if not e:
            continue
        url = e.get("webpage_url") or e.get("url") or ""
        if url and not url.startswith("http"):
            url = f"https://www.youtube.com/watch?v={url}"
        if not url and e.get("id"):
            url = f"https://www.youtube.com/watch?v={e['id']}"
        if url:
            saida.append((e.get("title") or url, e.get("duration"), url))
    return saida


def yt_baixar_mp3(url, pasta=PASTA_YOUTUBE):
    """Baixa só o áudio de um vídeo do YouTube e converte para mp3. Retorna o caminho do mp3."""
    import yt_dlp
    os.makedirs(pasta, exist_ok=True)
    opts = {"format": "bestaudio/best", "outtmpl": os.path.join(pasta, "%(title).80s.%(ext)s"),
            "noplaylist": True, "quiet": True, "no_warnings": True,
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                "preferredquality": "192"}]}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        original = ydl.prepare_filename(info)
    mp3 = os.path.splitext(original)[0] + ".mp3"
    if not os.path.exists(mp3):
        raise RuntimeError("O download terminou, mas não achei o mp3 (o ffmpeg está instalado?).")
    return mp3


# ---------------------------------------------------------------- download de vídeos (YouTube, Twitch, TikTok, Kick, X, Instagram)
PASTA_DOWNLOADS = os.path.join(os.path.expanduser("~"), "Videos", "SilencioCut_Downloads")
QUALIDADES_DL = [("Melhor", None), ("4K", 2160), ("2K", 1440), ("1080p", 1080), ("720p", 720),
                 ("480p", 480), ("Áudio", "mp3")]
NAVEGADORES_COOKIES = ["Nenhum", "chrome", "edge", "firefox", "brave", "opera"]
_HOSTS_YT = ("youtube.com", "youtu.be", "youtube-nocookie.com")
_HOSTS_TWITCH = ("twitch.tv",)
# plataformas extras (todas suportadas pelo yt-dlp): nome -> domínios
_HOSTS_EXTRAS = (
    ("TikTok", ("tiktok.com",)),
    ("Kick", ("kick.com",)),
    ("X (Twitter)", ("twitter.com", "x.com", "t.co", "fxtwitter.com", "vxtwitter.com")),
    ("Instagram", ("instagram.com", "instagr.am")),
    ("Reddit", ("reddit.com", "redd.it", "v.redd.it", "i.redd.it")),
    ("Facebook", ("facebook.com", "fb.watch", "fb.com")),
    ("Vimeo", ("vimeo.com",)),
    ("Dailymotion", ("dailymotion.com", "dai.ly")),
    ("Streamable", ("streamable.com",)),
    ("Imgur", ("imgur.com",)),
    ("Rumble", ("rumble.com",)),
    ("Bilibili", ("bilibili.com", "b23.tv")),
    ("Pinterest", ("pinterest.com", "pin.it")),
    ("Threads", ("threads.net", "threads.com")),
)
PLATAFORMAS_TXT = "YouTube, Twitch, TikTok, Kick, X (Twitter), Instagram, Reddit, Facebook, Vimeo… ou qualquer site com vídeo"


class DownloadCancelado(Exception):
    pass


def plataforma_url(url):
    """Nome da plataforma (YouTube, Reddit, TikTok…), "Outro site" para qualquer link válido, ou None se o link for inválido."""
    m = re.match(r"^\s*(?:https?://)?([^/\s?#]+)", url or "", re.I)
    if not m:
        return None
    host = m.group(1).lower().split(":")[0]
    for h in _HOSTS_YT:
        if host == h or host.endswith("." + h):
            return "YouTube"
    for h in _HOSTS_TWITCH:
        if host == h or host.endswith("." + h):
            return "Twitch"
    for nome, hosts in _HOSTS_EXTRAS:
        for h in hosts:
            if host == h or host.endswith("." + h):
                return nome
    # qualquer outro endereço válido: o yt-dlp tenta (suporta +1000 sites e links diretos de arquivo)
    if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host) and not re.search(r"\s", url.strip()):
        return "Outro site"
    return None


def _formato_dl(qualidade, bitrate=None):
    if qualidade == "mp3":
        return "bestaudio/best"
    filtros = []
    if isinstance(qualidade, int):
        filtros.append(f"[height<={qualidade}]")
    if isinstance(bitrate, (int, float)) and bitrate > 0:
        filtros.append(f"[tbr<={int(bitrate)}]")
    filtro = "".join(filtros)
    if filtro:
        return f"bv*{filtro}+ba/b{filtro}"
    return "bv*+ba/b"


def dl_baixar(url, pasta, qualidade=None, navegador=None, progresso=None, cancelado=None, bitrate=None):
    """Baixa um vídeo (YouTube, Twitch, TikTok, Kick, X, Instagram). Retorna (caminho, titulo, duracao).
    progresso(pct|None, texto) é chamado durante o download; cancelado() -> bool interrompe.
    Sempre usa o `url` passado nesta chamada (sem cache de vídeo anterior)."""
    import yt_dlp
    url = (url or "").strip()
    if not url:
        raise RuntimeError("Nenhum link informado para baixar.")
    os.makedirs(pasta, exist_ok=True)
    log.info("Download iniciado: %s", url)

    def hook(d):
        if cancelado and cancelado():
            raise DownloadCancelado()
        if not progresso:
            return
        if d.get("status") == "downloading":
            feito = d.get("downloaded_bytes") or 0
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            pct = None
            if total:
                pct = min(feito / total * 100, 100.0)
            elif d.get("fragment_count"):            # Twitch/HLS: baixa em pedaços
                pct = (d.get("fragment_index") or 0) / d["fragment_count"] * 100
            vel = d.get("speed")
            eta = d.get("eta")
            partes = [f"{pct:.0f}%" if pct is not None else f"{feito / 1048576:.0f} MB"]
            if vel:
                partes.append(f"{vel / 1048576:.1f} MB/s")
            if eta is not None:
                partes.append(f"faltam {tempo_curto(eta)}")
            progresso(pct, "Baixando… " + " · ".join(partes))
        elif d.get("status") == "finished":
            progresso(100.0, "Processando (juntando áudio e vídeo)…")

    opts = {"format": _formato_dl(qualidade, bitrate),
            "outtmpl": os.path.join(pasta, "%(title).80s [%(id)s].%(ext)s"),
            "noplaylist": True, "quiet": True, "no_warnings": True, "noprogress": True,
            "windowsfilenames": True, "restrictfilenames": False,
            "merge_output_format": "mp4/mkv",   # 2K/4K (VP9/AV1) cai pra mkv se o mp4 não comportar
            "format_sort": ["res", "vcodec:h264", "acodec:m4a"],   # prefere h264/aac (abre em qualquer editor)
            "concurrent_fragment_downloads": 4, "retries": 5, "fragment_retries": 5,
            "progress_hooks": [hook],
            # evita reusar info/arquivo de um download anterior com outro link
            "cachedir": False,
            "overwrites": True,
            "no_cache_dir": True,
            "break_on_existing": False}
    if qualidade == "mp3":
        opts.pop("merge_output_format")
        opts.pop("format_sort")
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                   "preferredquality": "192"}]
    if navegador and navegador != "Nenhum":
        opts["cookiesfrombrowser"] = (navegador,)
    with yt_dlp.YoutubeDL(opts) as ydl:
        # extract_info SEMPRE com o url desta chamada (não reutiliza instância/info antiga)
        info = ydl.extract_info(url, download=False)
        if info.get("is_live"):
            raise RuntimeError("Esse link é uma transmissão AO VIVO. Espere acabar e baixe a VOD/replay.")
        if info.get("_type") == "playlist" and info.get("entries"):
            info = next((e for e in info["entries"] if e), info)
        titulo_lido = (info.get("title") or "").strip() or url
        if progresso:
            progresso(0.0, f"Baixando: {titulo_lido[:60]}…")
        info = ydl.process_ie_result(info, download=True) or info
        titulo = (info.get("title") or titulo_lido or url).strip()
        dur = info.get("duration")
        caminho = None
        for rd in (info.get("requested_downloads") or []):
            fp = rd.get("filepath") or rd.get("filename")
            if fp and os.path.exists(fp):
                caminho = fp
                break
        if not caminho:
            base = os.path.splitext(ydl.prepare_filename(info))[0]
            exts = ("mp3",) if qualidade == "mp3" else ("mp4", "mkv", "webm", "mov")
            for ext in exts:
                if os.path.exists(base + "." + ext):
                    caminho = base + "." + ext
                    break
    if not caminho:
        raise RuntimeError("O download terminou, mas não achei o arquivo final (o ffmpeg está instalado?).")
    log.info("Download concluído: %s → %s", url, caminho)
    return caminho, titulo, dur


def _sem_ansi(t):
    """Tira os códigos de cor do terminal (ESC[0;31m...) de mensagens do yt-dlp."""
    return re.sub("\x1b\\[[0-9;]*m", "", str(t))


class LiveErro(Exception):
    """Erro com mensagem já pronta para o usuário (live)."""


def live_resolver(url, qualidade=None, navegador=None):
    """Descobre o(s) endereço(s) direto(s) do stream de uma live. Retorna ([(url, headers)], titulo)."""
    import yt_dlp
    h = f"[height<={qualidade}]" if isinstance(qualidade, int) else ""
    # tenta formatos já com áudio+vídeo; se a live só oferece vídeo e áudio separados (comum no YouTube),
    # cai para "melhor vídeo + melhor áudio" (o ffmpeg junta os dois ao gravar)
    candidatos = [f"best{h}/best", f"bv*{h}+ba/bv*+ba", "b/bv*+ba", "worst"]
    ultimo = None
    for fmt in candidatos:
        opts = {"format": fmt, "noplaylist": True, "quiet": True, "no_warnings": True, "no_color": True}
        if navegador and navegador != "Nenhum":
            opts["cookiesfrombrowser"] = (navegador,)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as ex:
            ultimo = ex
            if "format is not available" in str(ex).lower():
                continue                                    # tenta o próximo formato
            raise
        if info.get("_type") == "playlist" and info.get("entries"):
            info = next((e for e in info["entries"] if e), info)
        if not (info.get("is_live") or info.get("live_status") == "is_live"):
            raise LiveErro("Esse link não está AO VIVO agora.\n"
                           "Para vídeos já gravados (VOD/replay) use o botão Baixar.")
        entradas = []
        for f in (info.get("requested_formats") or [info]):
            u = f.get("url")
            if "dash" in (f.get("protocol") or ""):
                u = f.get("manifest_url") or u
            if u:
                entradas.append((u, f.get("http_headers") or info.get("http_headers") or {}))
        if entradas and len(entradas) <= 2:
            return entradas, (info.get("title") or "live"), {
                "id": info.get("id"), "extractor": info.get("extractor_key") or info.get("extractor") or ""}
    raise LiveErro("O YouTube não liberou nenhum formato gravável dessa live.\n"
                   "Atualize o yt-dlp (pip install -U yt-dlp) e tente de novo. Se o aviso falar em "
                   "'JavaScript runtime', instale o Deno ou o Node.js." +
                   ("\n\n(" + _sem_ansi(ultimo)[:200] + ")" if ultimo else ""))


def live_montar_ffmpeg(entradas, pasta, seg=10):
    """Comando do ffmpeg que grava a live em pedaços de ~10 s (.ts) sem recodificar."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y"]
    for u, h in entradas:
        if u.lower().startswith("http"):
            cmd += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "10"]
            hd = "".join(f"{k}: {v}\r\n" for k, v in (h or {}).items())
            if hd:
                cmd += ["-headers", hd]
        cmd += ["-i", u]
    cmd += ["-map", "0:v:0?", "-map", ("0:a:0?" if len(entradas) == 1 else "1:a:0?")]
    cmd += ["-c", "copy", "-f", "segment", "-segment_time", str(seg), "-segment_format", "mpegts",
            "-reset_timestamps", "0", os.path.join(pasta, "live_%05d.ts")]
    return cmd


# ==== LIVE-AUTO-BEGIN (detecção automática dos melhores momentos da live) ====
LIVE_TAMANHOS = [15, 30, 45, 60, 90]
LIVE_SENS_NOMES = ["Baixa", "Média", "Alta"]
# sensibilidade -> (quantas vezes mais alto/ativo que o normal, mínimo de mensagens em 6 s no chat)
SENS_LIVE = {"Baixa": (3.5, 14), "Média": (2.5, 8), "Alta": (1.8, 5)}


def live_audio_rms(caminho):
    """Volume (RMS 0..1) de cada segundo do áudio de um pedaço gravado. Retorna (lista_rms, duracao_s)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", caminho, "-vn", "-ac", "1", "-ar", "8000",
                        "-f", "s16le", "-"], capture_output=True, creationflags=FLAGS)
    n = len(r.stdout) // 2
    if n <= 0:
        return [], 0.0
    a = array("h")
    a.frombytes(r.stdout[:n * 2])
    if sys.byteorder == "big":
        a.byteswap()
    rms = []
    for i in range(0, n, 8000):
        bloco = a[i:i + 8000]
        if len(bloco) < 2000:                      # sobra menor que 0,25 s
            break
        rms.append(math.sqrt(sum(x * x for x in bloco) / len(bloco)) / 32768.0)
    return rms, n / 8000.0


class LiveDetector:
    """Acha os melhores momentos: pico de volume (grito, risada, explosão) e/ou explosão de mensagens no chat.
    Tudo em tempo de relógio (time.time()), que é o eixo comum entre som, chat e arquivos gravados."""

    def __init__(self, sens="Média", usar_som=True, usar_chat=True, aquecer=60):
        self.k, self.min_msgs = SENS_LIVE.get(sens, SENS_LIVE["Média"])
        self.usar_som, self.usar_chat, self.aquecer = usar_som, usar_chat, aquecer
        self.som = []                               # [(w, rms)] um por segundo
        self.chat = []                              # instantes (w) das mensagens
        self.inicio = time.time()
        self._trava = threading.Lock()

    def add_chat(self, w=None):
        with self._trava:
            self.chat.append(time.time() if w is None else w)

    def add_audio(self, w_ini, rms):
        """Alimenta com os segundos de um pedaço (começa em w_ini); devolve eventos [(w, 'som')]."""
        eventos = []
        if not self.usar_som:
            return eventos
        for i, v in enumerate(rms):
            self.som.append((w_ini + i + 0.5, v))
            ev = self._avaliar_som()
            if ev:
                eventos.append(ev)
        if len(self.som) > 900:
            del self.som[:len(self.som) - 900]
        return eventos

    def _avaliar_som(self):
        n = len(self.som)
        if n < self.aquecer + 5:
            return None
        recente = [v for _, v in self.som[-4:]]
        base = sorted(v for _, v in self.som[max(0, n - 304):n - 4])     # ~5 min antes dos últimos 4 s
        mediana = base[len(base) // 2]
        media = sum(recente) / 4.0
        if media < 0.02 or media < self.k * max(mediana, 0.004):
            return None
        return (max(self.som[-6:], key=lambda x: x[1])[0], "som")

    def avaliar_chat(self, agora=None):
        if not self.usar_chat:
            return None
        agora = time.time() if agora is None else agora
        with self._trava:
            self.chat = [t for t in self.chat if t > agora - 600]
            ts = list(self.chat)
        if not ts or agora - self.inicio < self.aquecer:
            return None
        janela = 6.0
        ult = [t for t in ts if t > agora - janela]
        antes = [t for t in ts if agora - 306 < t <= agora - janela]
        dur_base = min(300.0, max(agora - self.inicio - janela, 1.0))
        esperado = max(len(antes) / dur_base * janela, 1.0)
        if len(ult) >= self.min_msgs and len(ult) >= self.k * esperado:
            return (sorted(ult)[len(ult) // 2] - 3.0, "chat")           # o chat reage ~3 s depois do fato
        return None


def live_escolher_segmentos(infos, w_ini, w_fim):
    """infos = [(caminho, w_inicio, w_fim)] em ordem. Retorna (arquivos, inicio_rel, duracao) da janela."""
    sel = [i for i in infos if i[2] > w_ini and i[1] < w_fim]
    if not sel:
        return None
    t0 = sel[0][1]
    return [i[0] for i in sel], max(w_ini - t0, 0.0), min(w_fim, sel[-1][2]) - max(w_ini, t0)


def live_corrigir_inicio(saida):
    """Rede de segurança: se o clipe começa com imagem PARADA (ou o vídeo entra depois do áudio),
    apara esse começo. Acontece quando a própria gravação da live traz vídeo atrasado/repetido no
    início (comum quando vídeo e áudio vêm de entradas separadas). Retorna os segundos aparados."""
    try:
        pr = rodar(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time",
                    "-of", "json", saida])
        info = json.loads(pr.stdout or "{}").get("streams", [])
        ini = {}
        for st in info:
            try:
                ini[st.get("codec_type")] = float(st.get("start_time"))
            except (TypeError, ValueError):
                pass
        corte = 0.0
        if "video" in ini and "audio" in ini and ini["video"] - ini["audio"] > 0.4:
            corte = ini["video"] - ini["audio"]               # vídeo entra depois do áudio

        fz = rodar(["ffmpeg", "-hide_banner", "-t", "15", "-i", saida, "-an",
                    "-vf", "freezedetect=n=0.003:d=1.5", "-f", "null", "-"])
        ini_f = fim_f = None
        for ln in (fz.stderr or "").splitlines():
            m = re.search(r"freeze_start:\s*([0-9.]+)", ln)
            if m and ini_f is None:
                ini_f = float(m.group(1))
            m = re.search(r"freeze_end:\s*([0-9.]+)", ln)
            if m and fim_f is None:
                fim_f = float(m.group(1))
        if ini_f is not None and ini_f <= 0.3 and fim_f is not None and fim_f < 14:
            corte = max(corte, fim_f)                         # começa parado até fim_f

        if corte < 0.4:
            return 0.0
        pd = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", saida])
        try:
            dur = float((pd.stdout or "0").strip())
        except ValueError:
            dur = 0.0
        if dur and corte > dur - 3.0:                         # não deixa o clipe sem conteúdo
            return 0.0
        tmp = saida + ".fix.mp4"
        r = live_recortar_preciso(saida, corte, None, tmp, _corrigir=False)
        if r is not None and r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, saida)
            return corte
        if os.path.exists(tmp):
            os.remove(tmp)
    except Exception:
        pass
    return 0.0


LIVE_CLIPE_KBPS = 0     # taxa de bits (kbps) dos clipes cortados da live; 0 = automático (qualidade constante)


def live_recortar_preciso(origem, inicio, duracao, saida, _corrigir=True):
    """Corta [inicio, inicio+duracao] de `origem` RECODIFICANDO só o clipe (GPU se houver, senão CPU).
    Com '-c copy' o corte só pode começar num quadro-chave: o vídeo fica CONGELADO (7-8 s) no início
    até chegar o primeiro quadro-chave de verdade. Recodificando, o 1º quadro do clipe já é um
    quadro-chave e o início fica exato. Retorna o resultado do ffmpeg."""
    def montar(venc):
        c = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        if inicio and inicio > 0.05:
            c += ["-ss", f"{inicio:.3f}"]
        c += ["-i", origem]
        if duracao and duracao > 0:
            c += ["-t", f"{duracao:.3f}"]
        c += ["-map", "0:v:0?", "-map", "0:a:0?", *venc, "-c:a", "aac", "-b:a", "192k",
              "-avoid_negative_ts", "make_zero", "-movflags", "+faststart", saida]
        return c

    tentativas = []
    kbps = _kbps_valido(LIVE_CLIPE_KBPS)
    try:
        if nvenc_disponivel("h264"):
            if kbps:
                tentativas.append(["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", *_args_taxa(kbps),
                                   "-pix_fmt", "yuv420p"])
            else:
                tentativas.append(["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "19", "-pix_fmt", "yuv420p"])
    except Exception:
        pass
    if kbps:
        tentativas.append(["-c:v", "libx264", "-preset", "veryfast", *_args_taxa(kbps), "-pix_fmt", "yuv420p"])
    else:
        tentativas.append(["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"])
    r = None
    for venc in tentativas:
        r = rodar(montar(venc))
        if r.returncode == 0 and os.path.exists(saida) and os.path.getsize(saida) > 0:
            if _corrigir:
                live_corrigir_inicio(saida)
            return r
    return r


def live_cortar(arquivos, inicio, duracao, saida):
    """Junta os pedaços (sem recodificar) e corta [inicio, inicio+duracao] num mp4."""
    lista = temp_ts = None
    try:
        fd, lista = tempfile.mkstemp(prefix="silenciocut_live_", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for a in arquivos:
                f.write("file '" + a.replace("\\", "/").replace("'", "'\\''") + "'\n")
        fd, temp_ts = tempfile.mkstemp(prefix="silenciocut_live_", suffix=".ts")
        os.close(fd)
        r = rodar(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                   "-i", lista, "-c", "copy", temp_ts])
        if r.returncode != 0:
            raise LiveErro("O ffmpeg não conseguiu juntar a gravação.\n" + (r.stderr or "")[-300:])
        r = live_recortar_preciso(temp_ts, inicio, duracao, saida)
        if r.returncode != 0 or not os.path.exists(saida):
            raise LiveErro("O ffmpeg não conseguiu criar o clipe.\n" + (r.stderr or "")[-300:])
    finally:
        for t in (lista, temp_ts):
            if t:
                try:
                    os.remove(t)
                except OSError:
                    pass


def live_canal_twitch(url):
    m = re.search(r"twitch\.tv/([A-Za-z0-9_]+)", url or "")
    if m and m.group(1).lower() not in ("videos", "directory", "downloads", "clips"):
        return m.group(1).lower()
    return None


def live_id_youtube(url):
    m = re.search(r"(?:[?&]v=|youtu\.be/|/live/|/shorts/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


class LiveChat(threading.Thread):
    """Conta as mensagens do chat da live: Twitch (anônimo, sem login) e YouTube (pacote pytchat)."""

    def __init__(self, tipo, alvo, ao_msg, ao_aviso=None, host="irc.chat.twitch.tv", porta=6667):
        super().__init__(daemon=True)
        self.tipo, self.alvo, self.ao_msg, self.ao_aviso = tipo, alvo, ao_msg, ao_aviso
        self.host, self.porta = host, porta
        self.parar = threading.Event()
        self.sock = None

    def encerrar(self):
        self.parar.set()
        try:
            if self.sock:
                self.sock.close()
        except OSError:
            pass

    def _aviso(self, txt):
        if self.ao_aviso:
            self.ao_aviso(txt)

    def run(self):
        try:
            if self.tipo == "twitch":
                self._twitch()
            else:
                self._youtube()
        except Exception as ex:
            self._aviso(f"Chat indisponível ({ex}). Usando só o som.")

    def _twitch(self):
        espera = 2
        while not self.parar.is_set():
            try:
                s = socket.create_connection((self.host, self.porta), timeout=15)
                self.sock = s
                s.settimeout(30)
                s.sendall(f"PASS SCHMOOPIIE\r\nNICK justinfan{random.randint(10000, 99999)}\r\n"
                          f"JOIN #{self.alvo}\r\n".encode())
                buf = b""
                espera = 2
                while not self.parar.is_set():
                    try:
                        dado = s.recv(4096)
                    except socket.timeout:
                        continue
                    if not dado:
                        break
                    buf += dado
                    while b"\r\n" in buf:
                        linha, buf = buf.split(b"\r\n", 1)
                        t = linha.decode("utf-8", "replace")
                        if t.startswith("PING"):
                            s.sendall(("PONG" + t[4:] + "\r\n").encode())
                        elif " PRIVMSG " in t:
                            self.ao_msg(time.time())
            except OSError:
                pass
            finally:
                try:
                    if self.sock:
                        self.sock.close()
                except OSError:
                    pass
            if self.parar.wait(espera):
                break
            espera = min(espera * 2, 30)

    def _youtube(self):
        import pytchat
        chat = pytchat.create(video_id=self.alvo, interruptable=False)
        while chat.is_alive() and not self.parar.is_set():
            for _ in chat.get().sync_items():
                self.ao_msg(time.time())
            self.parar.wait(1.0)
# ==== LIVE-AUTO-END ====


def dl_erro_amigavel(ex):
    t = str(ex)
    baixo = t.lower()
    if "confirm you" in baixo and "bot" in baixo or "sign in" in baixo:
        return ("O site pediu login/verificação. Escolha seu navegador em \"Cookies\" (onde você está "
                "logado) e tente de novo.")
    if "cookie" in baixo:
        return ("Não consegui ler os cookies do navegador (feche o navegador ou escolha \"Nenhum\" "
                "em Cookies).")
    if "private" in baixo or "members-only" in baixo or "subscriber" in baixo:
        return "Vídeo privado ou só para membros/inscritos. Use \"Cookies\" com o navegador logado."
    if "impersonat" in baixo or "cloudflare" in baixo or "curl_cffi" in baixo:
        return ("O site (Kick costuma fazer isso) bloqueou o download. Instale o suporte extra no terminal:  "
                "pip install -U \"yt-dlp[default,curl-cffi]\"   e tente de novo.")
    if "no video could be found" in baixo or "no video formats" in baixo:
        return "Esse link não tem vídeo (é só texto/imagem) ou o vídeo não está acessível."
    if ("login required" in baixo or "rate-limit" in baixo or "empty media response" in baixo
            or "requested content is not available" in baixo):
        return ("Instagram/X/TikTok pedem login para esse conteúdo. Escolha seu navegador em \"Cookies\" "
                "(onde você está logado) e tente de novo.")
    if "reddit" in baixo and any(k in baixo for k in ("403", "429", "blocked", "too many requests", "forbidden")):
        return ("O Reddit bloqueou o download. Escolha seu navegador em \"Cookies\" (logado no Reddit) e tente "
                "de novo; se persistir, atualize:  pip install -U yt-dlp")
    if "unsupported url" in baixo:
        return ("Não achei um vídeo nesse link (o site não é suportado ou a página não tem vídeo). Abra o "
                "post/vídeo direto, cole o link da página do vídeo, ou atualize:  pip install -U yt-dlp")
    if "ffmpeg" in baixo and ("not found" in baixo or "não" in baixo):
        return "O ffmpeg não foi encontrado para juntar áudio e vídeo."
    if "http error 403" in baixo or "unable to extract" in baixo:
        return ("O site mudou e o yt-dlp ficou desatualizado. Rode no terminal:  "
                "pip install -U yt-dlp   e tente de novo.")
    return t.replace("ERROR: ", "")[-300:]


def audio_16k(arquivo):
    """Áudio mono 16 kHz em float32 (formato que o Whisper espera), decodificado pelo ffmpeg."""
    import numpy as np
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arquivo, "-vn", "-ac", "1", "-ar", "16000",
                        "-f", "s16le", "-"], capture_output=True, creationflags=FLAGS)
    dados = p.stdout[: len(p.stdout) // 2 * 2]
    if not dados:
        raise RuntimeError("O ffmpeg não conseguiu extrair o áudio para a transcrição.")
    return np.frombuffer(dados, dtype=np.int16).astype(np.float32) / 32768.0


_WHISPER_GPU_ERRO = ""   # último erro ao tentar usar a GPU (mostrado no aviso)
_CUDA_DLLS_OK = False


def _preparar_cuda_dlls():
    """Windows: o ctranslate2 precisa das DLLs cuBLAS/cuDNN. Se foram instaladas via pip
    (nvidia-cublas-cu12 / nvidia-cudnn-cu12), elas ficam em site-packages/nvidia/*/bin, fora do
    caminho de busca do Windows. Adiciona essas pastas antes de carregar o modelo na GPU."""
    global _CUDA_DLLS_OK
    if _CUDA_DLLS_OK or os.name != "nt":
        return
    _CUDA_DLLS_OK = True
    try:
        import glob
        bases = set()
        for d in list(sys.path) + [os.path.join(sys.prefix, "Lib", "site-packages")]:
            if d and os.path.isdir(os.path.join(d, "nvidia")):
                bases.add(os.path.join(d, "nvidia"))
        for base in bases:
            for pasta in glob.glob(os.path.join(base, "*", "bin")):
                try:
                    os.add_dll_directory(pasta)
                except Exception:
                    pass
                if pasta not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = pasta + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        log.debug("Falha ao preparar DLLs CUDA", exc_info=True)


_MODELOS_CARREGADOS = {}
_WHISPER_GPU = None   # None = ainda não testou · True = funciona · False = falhou (usa CPU)


def _modelo_whisper(nome, dispositivo, tipo):
    chave = (nome, dispositivo, tipo)
    if chave not in _MODELOS_CARREGADOS:   # mantém em memória: não recarrega a cada transcrição
        # Download do modelo (Hugging Face): desativa o Xet (causa "Server disconnected" em muitas redes),
        # aumenta os timeouts e tenta de novo se a conexão cair. Precisa vir ANTES do import.
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "120")
        os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "30")
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        if dispositivo == "cuda":
            _preparar_cuda_dlls()
        from faster_whisper import WhisperModel
        # cpu_threads: por padrão o faster-whisper usa só 4 threads; usa os núcleos do PC
        kw = {"cpu_threads": min(os.cpu_count() or 4, 8)} if dispositivo == "cpu" else {}
        ultimo = None
        for tentativa in range(4):
            try:
                _MODELOS_CARREGADOS[chave] = WhisperModel(nome, device=dispositivo, compute_type=tipo, **kw)
                ultimo = None
                break
            except Exception as e:
                ultimo = e
                t = (type(e).__name__ + " " + str(e)).lower()
                rede = any(x in t for x in ("disconnected", "remoteprotocol", "connect", "timeout",
                                            "timed out", "reset", "ssl", "network", "incomplete", "read"))
                if not rede or tentativa == 3:
                    break
                log.warning("Falha de rede ao baixar o modelo '%s' (tentativa %d): %s", nome, tentativa + 1, e)
                time.sleep(3 * (tentativa + 1))
        if ultimo is not None:
            t = (type(ultimo).__name__ + " " + str(ultimo)).lower()
            if any(x in t for x in ("disconnected", "remoteprotocol", "connect", "timeout", "timed out")):
                raise RuntimeError(
                    "Não consegui baixar o modelo de legendas ('%s') — a conexão com o Hugging Face caiu.\n\n"
                    "Tente de novo em alguns minutos. Se persistir:\n"
                    "• desative VPN/antivírus/firewall que inspecione HTTPS e tente outra rede (ex.: 4G do celular)\n"
                    "• ou escolha um modelo menor (tiny/base/small) nas opções de legenda." % nome) from ultimo
            raise ultimo
    return _MODELOS_CARREGADOS[chave]


class TranscricaoCancelada(Exception):
    pass


def unir_faixas(faixas, folga=0.0, gap=0.0, limite=None):
    """Ordena e junta faixas (ini, fim) que se tocam (ou estão a menos de `gap` s uma da outra),
    com `folga` s extras em volta de cada uma."""
    fx = sorted((max(float(a) - folga, 0.0), float(b) + folga) for a, b in (faixas or []) if b > a)
    if limite is not None:
        fx = [(a, min(b, limite)) for a, b in fx if a < limite]
    out = []
    for a, b in fx:
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def subtrair_faixas(faixas, cobertas):
    """Partes de `faixas` que NÃO estão dentro de `cobertas` (ambas listas de (ini, fim))."""
    resto = []
    for a, b in faixas:
        pedacos = [(a, b)]
        for ca, cb in cobertas:
            novos = []
            for pa, pb in pedacos:
                if cb <= pa or ca >= pb:
                    novos.append((pa, pb))
                    continue
                if ca > pa:
                    novos.append((pa, ca))
                if cb < pb:
                    novos.append((cb, pb))
            pedacos = novos
        resto += [(pa, pb) for pa, pb in pedacos if pb - pa > 0.05]
    return resto


def transcrever(arquivo, modelo="base", idioma=IDIOMA_WHISPER_PADRAO, faixas=None,
                progresso=None, cancelado=None):
    """Transcreve a fala com faster-whisper (opcional) com timestamps por palavra.
    `idioma`: código ('pt', 'en', 'es'...) ou None para detecção automática.
    `faixas`: lista de (ini, fim) em segundos. Se dada, SÓ essas partes do áudio são
              transcritas (muito mais rápido que o vídeo inteiro); os tempos continuam
              sendo os do arquivo original.
    `progresso(0..1)` e `cancelado() -> bool` são opcionais.
    Retorna [(inicio, fim, texto, [(w_ini, w_fim, palavra), ...])]."""
    global _WHISPER_GPU
    import faster_whisper  # noqa: F401  (ImportError sobe para o chamador oferecer a instalação)
    t_ini = time.monotonic()
    audio = audio_16k(arquivo)
    SR = 16000
    dur_audio = len(audio) / SR
    if faixas:
        janelas = [(a, b) for a, b in unir_faixas(faixas, 0.0, WHISPER_JUNTAR_GAP, dur_audio)
                   if b - a >= 0.3]
    else:
        janelas = [(0.0, dur_audio)]
    if not janelas:
        return []
    total_jan = sum(b - a for a, b in janelas) or 1.0
    opcoes = ([("cuda", "float16")] if _WHISPER_GPU is not False else []) + [("cpu", "int8")]
    partes = None
    for disp, tipo in opcoes:
        try:
            m = _modelo_whisper(modelo, disp, tipo)
            partes, feito, info = [], 0.0, None
            for ja, jb in janelas:
                if cancelado and cancelado():
                    raise TranscricaoCancelada()
                pedaco = audio[int(ja * SR):int(jb * SR)]
                # beam_size=1 (busca gulosa) é ~3-4x mais rápido que o padrão (5) e quase
                # igual em qualidade; condition_on_previous_text=False evita travar/repetir
                gen, info = m.transcribe(
                    pedaco, language=idioma, vad_filter=True, word_timestamps=True,
                    beam_size=1, best_of=1, temperature=0.0, condition_on_previous_text=False,
                    vad_parameters={"min_silence_duration_ms": 500})
                for seg in gen:
                    if cancelado and cancelado():
                        raise TranscricaoCancelada()
                    partes.append((ja, seg))
                    if progresso:
                        progresso(min((feito + float(seg.end)) / total_jan, 1.0))
                feito += jb - ja
            if disp == "cuda":
                _WHISPER_GPU = True
            log.info("Transcrição concluída em %.1fs (modelo %s, %s, idioma %s%s, %.0fs de áudio de %.0fs)",
                     time.monotonic() - t_ini, modelo, disp, idioma or "auto",
                     "" if idioma else f" -> detectado {getattr(info, 'language', '?')}",
                     total_jan, dur_audio)
            break
        except TranscricaoCancelada:
            raise
        except Exception as ex:
            if disp == "cuda":
                _WHISPER_GPU = False
                global _WHISPER_GPU_ERRO
                _WHISPER_GPU_ERRO = (str(ex).strip().splitlines() or [type(ex).__name__])[0][:200]
                log.warning("GPU indisponível para o Whisper; usando a CPU", exc_info=True)
                continue
            raise
    res = []
    for off, sg in partes or []:
        txt = sg.text.strip()
        if not txt:
            continue
        ini, fim = off + float(sg.start), off + float(sg.end)
        palavras = []
        if getattr(sg, "words", None):
            for w in sg.words:
                wt = w.word.strip()
                if wt:
                    palavras.append((off + float(w.start), off + float(w.end), wt))
        if not palavras:
            ps = txt.split()
            d = max((fim - ini) / max(len(ps), 1), 0.05)
            palavras = [(ini + k * d, ini + (k + 1) * d, p) for k, p in enumerate(ps)]
        res.append((ini, fim, txt, palavras))
    return res


# ---- edição das legendas (funções puras: cada frase é [início, fim, texto, [(ini, fim, palavra), ...]])
def interpretar_tempo(txt):
    """'12.5', '1:02.5' ou '0:01:02,5' -> segundos. None se não for um tempo válido."""
    t = str(txt or "").strip().replace(",", ".")
    if not t:
        return None
    try:
        partes = [float(x) for x in t.split(":")]
    except ValueError:
        return None
    if len(partes) > 3 or any(x < 0 for x in partes):
        return None
    seg = 0.0
    for x in partes:
        seg = seg * 60 + x
    return seg


def formatar_tempo_edicao(seg):
    seg = max(float(seg), 0.0)
    return f"{int(seg // 60)}:{seg % 60:05.2f}"


def refazer_palavras(ini, fim, texto, antigas=None, ini_ant=None, fim_ant=None):
    """Tempo de cada palavra do texto editado (a legenda animada destaca palavra por palavra).
    Mesmo nº de palavras que antes: mantém as marcações do Whisper (só reescala se o tempo mudou).
    Senão: reparte o tempo da frase pelo tamanho de cada palavra."""
    ps = str(texto or "").split()
    if not ps or fim <= ini:
        return []
    velhas = [tuple(w) for w in (antigas or [])]
    if velhas and len(velhas) == len(ps):
        a0 = ini_ant if ini_ant is not None else velhas[0][0]
        a1 = fim_ant if fim_ant is not None else velhas[-1][1]
        esc = (fim - ini) / max(a1 - a0, 1e-6)
        out = []
        for (wi, wf, _w), pal in zip(velhas, ps):
            out.append((min(max(ini + (wi - a0) * esc, ini), fim),
                        min(max(ini + (wf - a0) * esc, ini), fim), pal))
        return out
    pesos = [max(len(x), 1) for x in ps]
    total, t, out = float(sum(pesos)), ini, []
    for pal, pe in zip(ps, pesos):
        d = (fim - ini) * pe / total
        out.append((t, t + d, pal))
        t += d
    return out


def dividir_seg(seg, antes, depois):
    """Divide uma frase em duas (texto antes/depois do cursor). None se alguma parte ficar vazia."""
    ini, fim = float(seg[0]), float(seg[1])
    words = list(seg[3]) if len(seg) > 3 and seg[3] else []
    pa, pd = str(antes).split(), str(depois).split()
    if not pa or not pd:
        return None
    if words and len(words) == len(pa) + len(pd):
        k = len(pa)
        corte = (words[k - 1][1] + words[k][0]) / 2
        w1, w2 = None, None
    else:
        corte = ini + (fim - ini) * len("".join(pa)) / max(len("".join(pa)) + len("".join(pd)), 1)
        w1, w2 = [], []
    corte = (ini + fim) / 2 if fim - ini <= 0.1 else min(max(corte, ini + 0.05), fim - 0.05)
    if w1 is None:
        w1, w2 = list(words[:len(pa)]), list(words[len(pa):])
    else:
        w1 = refazer_palavras(ini, corte, " ".join(pa))
        w2 = refazer_palavras(corte, fim, " ".join(pd))
    return [ini, corte, " ".join(pa), w1], [corte, fim, " ".join(pd), w2]


def juntar_segs(a, b):
    """Junta duas frases seguidas numa só."""
    texto = (str(a[2]) + " " + str(b[2])).strip()
    wa = list(a[3]) if len(a) > 3 and a[3] else []
    wb = list(b[3]) if len(b) > 3 and b[3] else []
    if wa and wb and len(wa) + len(wb) == len(texto.split()):
        words = wa + wb
    else:
        words = refazer_palavras(a[0], b[1], texto)
    return [a[0], b[1], texto, words]


def substituir_em_segs(segs, achar, novo, caso=False):
    """Troca um trecho de texto em todas as frases. Devolve (novas_frases, nº_de_trocas)."""
    if not achar:
        return segs, 0
    rx = re.compile(re.escape(achar), 0 if caso else re.IGNORECASE)
    total, out = 0, []
    for sg in segs:
        t, k = rx.subn(lambda _m: novo, str(sg[2]))
        if k:
            total += k
            t = " ".join(t.split())
            out.append([sg[0], sg[1], t, refazer_palavras(sg[0], sg[1], t, sg[3] if len(sg) > 3 else None,
                                                          sg[0], sg[1])])
        else:
            out.append(sg)
    return out, total


def _tempo_ass(seg):
    """Formata segundos para o padrão ASS: H:MM:SS.cc"""
    seg = max(seg, 0.0)
    h = int(seg // 3600)
    m = int((seg % 3600) // 60)
    s = seg % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _ass_cor(hexcor, padrao="#FFFFFF"):
    """'#RRGGBB' -> '&H00BBGGRR' (ordem de cor do ASS)."""
    h = str(hexcor or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        h = padrao.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def gerar_legenda_ass(segs, trechos, caminho_ass, margin_v=360, estilo=None, titulos=None, titulo_margin_v=60,
                      estilo_titulo=None, play_w=1080, play_h=1920, escala=1.0):
    """Cria legenda .ass dinâmica estilo Shorts/CapCut com destaque palavra por palavra.
    `titulos`: lista opcional de strings (um por trecho). Cada título aparece no topo
    durante todo o trecho correspondente (estilo grande, centralizado no topo)."""
    est = {**ESTILO_LEGENDA_PADRAO, **(estilo or {})}
    fonte = re.sub(r"[,\r\n]", " ", str(est["fonte"])).strip() or "Arial"
    esc = max(float(escala), 0.1)       # 1.0 = Short 1080x1920; vídeo horizontal usa menos
    tam = max(int(round(min(max(int(est["tamanho"]), 20), 200) * esc)), 8)
    contorno = int(round(min(max(int(est["contorno"]), 0), 20) * esc))
    margem_lr = max(int(round(60 * esc)), 10)
    c_txt = _ass_cor(est["cor_texto"], "#FFFFFF")
    c_dst = _ass_cor(est["cor_destaque"], "#FFC933")
    c_out = _ass_cor(est.get("cor_contorno"), "#000000")
    # Título: estilo próprio (fonte, tamanho, cores), alinhado no topo (Alignment 8)
    if estilo_titulo is None:      # compatibilidade: deriva do estilo da legenda
        estilo_titulo = {"fonte": est["fonte"], "tamanho": min(max(tam + 18, 48), 120),
                         "cor_texto": est["cor_texto"], "contorno": max(contorno, 6),
                         "maiusculas": est.get("maiusculas"), "cor_contorno": est.get("cor_contorno")}
    et = {**ESTILO_TITULO_PADRAO, **estilo_titulo}
    fonte_t = re.sub(r"[,\r\n]", " ", str(et["fonte"])).strip() or "Arial"
    tam_titulo = int(min(max(int(et["tamanho"]), 20), 260))
    contorno_titulo = int(min(max(int(et["contorno"]), 0), 24))
    c_txt_t = _ass_cor(et["cor_texto"], "#FFFFFF")
    c_out_t = _ass_cor(et.get("cor_contorno"), "#000000")
    cabecalho = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {int(play_w)}
PlayResY: {int(play_h)}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Shorts,{fonte},{tam},{c_txt},{c_dst},{c_out},&H80000000,-1,0,0,0,100,100,0,0,1,{contorno},2,2,{margem_lr},{margem_lr},{int(margin_v)},1
Style: Titulo,{fonte_t},{tam_titulo},{c_txt_t},{c_txt_t},{c_out_t},&H80000000,-1,0,0,0,100,100,0,0,1,{contorno_titulo},2,8,40,40,{int(titulo_margin_v)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    linhas = [cabecalho]
    tempo_acumulado = 0.0
    titulos = list(titulos or [])

    for idx_t, (t_ini, t_fim) in enumerate(trechos):
        dur_trecho = t_fim - t_ini
        # Título do Short (no topo). Duração limitada por estilo_titulo["duracao"] (0 = até o fim).
        # Suporta cores por palavra: [dourado]BOMBA[/]  ou  [#FF3B30]texto
        titulo = (titulos[idx_t] if idx_t < len(titulos) else "") or ""
        titulo = str(titulo).strip()
        if titulo:
            partes_tit = parse_titulo_colorido(titulo)
            if et.get("maiusculas"):
                partes_tit = [(t.upper(), c) for t, c in partes_tit]
            linhas_t, texto_titulo, _segs = _titulo_ass_linhas(
                partes_tit, tam_titulo, et.get("cor_texto") or "#FFFFFF")
            try:
                dur_tit = float(et.get("duracao", 0) or 0)
            except (TypeError, ValueError):
                dur_tit = 0.0
            if dur_tit > 0:
                dur_tit = min(dur_tit, dur_trecho)
            else:
                dur_tit = dur_trecho
            t_a, t_b = _tempo_ass(tempo_acumulado), _tempo_ass(tempo_acumulado + dur_tit)
            mv_texto = 0                                                      # 0 = margem do estilo
            if et.get("caixa"):
                larg_l = [largura_titulo(ln, fonte_t, tam_titulo) for ln in linhas_t]
                g = titulo_caixa(larg_l, len(linhas_t), tam_titulo, et)
                mv_texto = int(round(titulo_margin_v + g["pad_y"]))
                op = min(max(int(et.get("opacidade_caixa", 100)), 0), 100)
                alfa = int(round((100 - op) / 100.0 * 255))
                c_caixa = _ass_cor(et.get("cor_caixa"), "#E62117")
                try:
                    bc = int(round(float(et.get("contorno_caixa", 0) or 0)))
                except (TypeError, ValueError):
                    bc = 0
                bc = max(0, min(bc, int(min(g["w"], g["h"]) / 2) - 1))
                if bc > 0:
                    # contorno = anel (forma externa menos a interna), preenchimento = forma interna.
                    # Os dois ficam lado a lado, então a opacidade não "dobra" onde se encontram.
                    c_borda = _ass_cor(et.get("cor_contorno_caixa"), "#FFFFFF")
                    wi, hi, ri = g["w"] - 2 * bc, g["h"] - 2 * bc, max(g["raio"] - bc, 0.0)
                    anel = (desenho_caixa(g["w"], g["h"], g["raio"])
                            + " " + desenho_caixa(wi, hi, ri, bc, bc, espelho=True))
                    linhas.append(
                        f"Dialogue: 0,{t_a},{t_b},Titulo,,0,0,0,,"
                        f"{{\\an7\\pos({g['x0']:.1f},{int(titulo_margin_v)})\\p1\\bord0\\shad0"
                        f"\\1c{c_borda}&\\1a&H{alfa:02X}&}}{anel}{{\\p0}}\n")
                    linhas.append(
                        f"Dialogue: 0,{t_a},{t_b},Titulo,,0,0,0,,"
                        f"{{\\an7\\pos({g['x0'] + bc:.1f},{int(titulo_margin_v) + bc})\\p1\\bord0\\shad0"
                        f"\\1c{c_caixa}&\\1a&H{alfa:02X}&}}{desenho_caixa(wi, hi, ri)}{{\\p0}}\n")
                else:
                    linhas.append(
                        f"Dialogue: 0,{t_a},{t_b},Titulo,,0,0,0,,"
                        f"{{\\an7\\pos({g['x0']:.1f},{int(titulo_margin_v)})\\p1\\bord0\\shad0"
                        f"\\1c{c_caixa}&\\1a&H{alfa:02X}&}}{desenho_caixa(g['w'], g['h'], g['raio'])}{{\\p0}}\n")
            linhas.append(
                f"Dialogue: 1,{t_a},{t_b},Titulo,,0,0,{mv_texto},,{{\\an8}}{texto_titulo}\n"
            )

        # coleta todas as palavras que caem dentro deste trecho
        palavras_trecho = []
        for item in segs or []:
            s_ini, s_fim, texto = item[0], item[1], item[2]
            if s_fim <= t_ini or s_ini >= t_fim:
                continue
            words = item[3] if len(item) > 3 and item[3] else None
            if words:
                for w_ini, w_fim, w_txt in words:
                    if w_fim > t_ini and w_ini < t_fim:
                        ini_r = max(w_ini, t_ini) - t_ini
                        fim_r = min(w_fim, t_fim) - t_ini
                        if fim_r > ini_r + 0.01:
                            palavras_trecho.append((ini_r, fim_r, w_txt))
            else:
                ps = texto.split()
                if ps:
                    ini_r = max(s_ini, t_ini) - t_ini
                    fim_r = min(s_fim, t_fim) - t_ini
                    d = (fim_r - ini_r) / len(ps)
                    for idx_p, p in enumerate(ps):
                        palavras_trecho.append((ini_r + idx_p * d, ini_r + (idx_p + 1) * d, p))

        # agrupa em blocos de até 3 palavras e destaca a palavra ativa em amarelo/dourado
        for i in range(0, len(palavras_trecho), 3):
            bloco = palavras_trecho[i:i + 3]
            if not bloco:
                continue
            for idx_ativa, (w_ini, w_fim, _) in enumerate(bloco):
                ev_ini = tempo_acumulado + (bloco[0][0] if idx_ativa == 0 else w_ini)
                ev_fim = tempo_acumulado + (bloco[-1][1] if idx_ativa == len(bloco) - 1 else bloco[idx_ativa + 1][0])
                if ev_fim <= ev_ini + 0.01:
                    ev_fim = tempo_acumulado + w_fim
                partes_txt = []
                for j, (_, _, wt) in enumerate(bloco):
                    limpo = (wt.upper() if est["maiusculas"] else wt).replace("{", "(").replace("}", ")")
                    if j == idx_ativa:
                        partes_txt.append(f"{{\\c{c_dst}&\\fscx108\\fscy108}}{limpo}{{\\c{c_txt}&\\fscx100\\fscy100}}")
                    else:
                        partes_txt.append(limpo)
                linhas.append(
                    f"Dialogue: 0,{_tempo_ass(ev_ini)},{_tempo_ass(ev_fim)},Shorts,,0,0,0,,{{\\an2}}{' '.join(partes_txt)}\n"
                )
        tempo_acumulado += dur_trecho

    with open(caminho_ass, "w", encoding="utf-8") as f:
        f.writelines(linhas)
    return len(linhas) > 1


def _compilar_termos(termos):
    """Regex por termo, com limite de palavra (evita 'erro' casar com 'terror')."""
    out = []
    for t in termos:
        t = t.strip().lower()
        if not t:
            continue
        # palavra solta e longa aceita flexão (incrível -> incríveis); frase/curta só exata
        cauda = r"\w*" if (" " not in t and len(t) >= 5) else r"(?!\w)"
        if t.endswith("vel") and " " not in t:   # incrível -> incríveis, possível -> possíveis
            out.append((t, re.compile(r"(?<!\w)" + re.escape(t[:-3]) + r"(?:vel|veis)(?!\w)")))
            continue
        out.append((t, re.compile(r"(?<!\w)" + re.escape(t) + cauda)))
    return out


_RE_FORTES = _compilar_termos(PALAVRAS_FORTES)
_RE_GANCHOS = _compilar_termos(FRASES_GANCHO)


def nota_frase(txt, ini, fim):
    """Interesse (0..1) de UMA frase: ritmo + palavras/frases fortes + emoção - enrolação."""
    baixo = txt.lower()
    dur = max(fim - ini, 0.5)
    tokens = re.findall(r"\w+", baixo)
    n_pal = max(len(tokens), 1)
    curta = min(1.0, n_pal / 5.0)           # frase de 1-2 palavras não ganha nota só por ritmo
    ritmo = min(n_pal / dur / 3.5, 1.0) * curta
    acertos = 0.0
    for t, r in _RE_FORTES:
        if r.search(baixo):
            acertos += 1.4 if " " in t else 1.0   # frases compostas pesam mais
    for _t, r in _RE_GANCHOS:
        if r.search(baixo):
            acertos += 1.5
    acertos += txt.count("!") * 0.7 + txt.count("?") * 0.4
    if RE_REACAO.search(baixo):
        acertos += 0.8                        # risada / reação espontânea
    if re.search(r"\d", baixo):
        acertos += 0.3                        # número = informação concreta
    densidade = min(n_pal / max(dur, 0.8) / 5.0, 1.0) * curta
    v = 0.40 * ritmo + 0.45 * min(acertos, 4) / 4 + 0.15 * densidade
    muletas = sum(1 for w in tokens if w in MULETAS)
    enrolacao = min(max((muletas / n_pal - 0.10) / 0.25, 0.0), 1.0)
    return v * (1.0 - 0.6 * enrolacao)


def serie_texto(segs, n, passo):
    """Interesse do que é dito, por passo: nota de cada frase + reforço no começo (gancho)."""
    s = [0.0] * n
    for ini, fim, txt, *_ in segs:
        v = nota_frase(txt, ini, fim)
        i0 = max(int(ini / passo), 0)
        i1 = min(int(fim / passo) + 1, n)
        for k in range(i0, i1):
            s[k] = max(s[k], v)
        # reforça o início da frase (gancho nos primeiros 2 s)
        for k in range(i0, min(i0 + max(int(2.0 / passo), 1), i1)):
            s[k] = min(1.0, s[k] + 0.12)
    return s


def texto_do_trecho(segs, a, b, limite=140):
    if not segs:
        return ""
    t = " ".join(txt for ini, fim, txt, *_ in segs if fim > a and ini < b)
    return t if len(t) <= limite else t[:limite - 1].rstrip() + "…"


def texto_para_titulo(segs, limite=700):
    """Junta as frases mais fortes (em ordem de tempo) de uma transcrição longa: base do título."""
    if not segs:
        return ""
    ordem = sorted(range(len(segs)), key=lambda k: -nota_frase(segs[k][2], segs[k][0], segs[k][1]))[:8]
    txt = " ".join(segs[k][2].strip() for k in sorted(ordem))
    if len(txt) > limite:
        txt = txt[:limite].rsplit(" ", 1)[0]
    return txt


def nome_arquivo_seguro(t, limite=70):
    """Título -> trecho seguro para nome de arquivo (sem emojis nem caracteres proibidos)."""
    t = re.sub(r'[\\/:*?"<>|\r\n\t{}\[\]]+', " ", str(t or ""))
    t = "".join(c for c in t if ord(c) < 0x2000)
    t = re.sub(r"\s+", " ", t).strip(" .-_")
    if len(t) > limite:
        t = t[:limite].rsplit(" ", 1)[0].strip()
    return t


# ---- criação automática de títulos dos Shorts a partir de uma referência
_STOP_PT = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para pra com sem sobre entre e ou mas que
se como mais menos muito muita muitos muitas isso isto esse essa esses essas aquele aquela eu tu ele ela nós vocês eles
elas meu minha seu sua nosso nossa é são foi era ser estar está estão tá né então aí tipo assim também já só ainda
quando onde porque pois pq vai vou vamos tem têm tinha ter ao aos à às lá aqui cara gente mano""".split())


def _emojis_de(texto):
    return [c for c in texto if ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF]


def _estilo_referencia(ref):
    linhas = [l.strip(" -•*\t") for l in (ref or "").splitlines() if l.strip()]
    exemplos = [l for l in linhas if len(l) <= 90]
    if len(linhas) == 1 and re.search(r"\b(t[ií]tulos?|estilo|sobre|quero|crie|tipo|use|usar)\b", linhas[0], re.I):
        exemplos = []        # uma única frase de instrução ("títulos curtos sobre X"), não um título de exemplo
    letras = [c for l in exemplos for c in l if c.isalpha()]
    caps = bool(letras) and sum(c.isupper() for c in letras) / len(letras) > 0.7
    emojis = _emojis_de(" ".join(exemplos))
    contagens = [len([w for w in l.split() if any(ch.isalnum() for ch in w)]) for l in exemplos]
    nw = int(round(sum(contagens) / len(contagens))) if contagens else 6
    return {"caps": caps, "emojis": emojis, "palavras": min(max(nw, 3), 9), "exemplos": exemplos}


# biblioteca de títulos do modo offline (usada quando o trecho não tem fala transcrita)
BIBLIOTECA_TITULOS = {
    "geral": [
        "Ninguém esperava isso", "Isso vai bombar", "O momento mais louco da live", "Você não vai acreditar nisso",
        "Olha o que aconteceu", "Esse momento foi insano", "Impossível não rir", "Que cena absurda",
        "A reação foi épica", "Isso mudou tudo", "Assista até o final", "O melhor momento de hoje",
        "Isso aconteceu ao vivo", "Calma que piora", "Não dá pra explicar", "Acabou de acontecer",
        "Eu não acredito nisso", "Esse final ninguém previu", "Isso foi demais", "Tá pegando fogo",
        "Que loucura foi essa", "Não era pra isso acontecer", "Olha só a reação", "Deu muito errado",
        "Deu muito certo", "Perdi totalmente o controle", "Isso é surreal", "Prepare-se para o final",
        "Esse é o clipe do dia", "Nem eu entendi", "O chat enlouqueceu", "Ninguém conseguiu segurar",
        "Momento lendário", "Isso não é normal", "Spoiler: terminou mal", "Spoiler: terminou bem",
        "Você precisa ver isso", "Por essa eu não esperava", "Esse susto foi real", "Essa foi histórica",
        "A cena que todo mundo comenta", "Perfeito demais pra ser verdade", "Olha até onde isso chegou",
    ],
    "emocao": [
        "Gritei tanto nesse momento", "Que explosão foi essa", "Perdi a voz nessa hora", "Reação sem filtro",
        "Empolgação nível máximo", "Olha o tamanho desse grito", "Não consegui me segurar",
        "Que emoção foi essa", "Explodiu tudo aqui", "Adrenalina pura",
    ],
    "fala": [
        "Escuta essa história", "Ouve até o final", "Você precisa ouvir isso", "Falei o que ninguém fala",
        "A verdade sobre isso", "Isso eu preciso contar", "Essa história é maluca",
        "O que eu disse deu o que falar", "Opinião que ninguém pediu", "Contei tudo aqui",
    ],
    "cena": [
        "Olha essa cena", "Que virada foi essa", "A mudança que ninguém viu", "Isso apareceu do nada",
        "Olha o que surgiu na tela", "Cena de cinema", "Mudou tudo em segundos", "Do nada isso aconteceu",
    ],
    "destaque": [
        "O trecho que todo mundo vai ver", "O melhor pedaço da live", "O corte que vai viralizar",
        "Esse é o clipe principal",
    ],
}
_CAT_MOTIVO = {"voz forte": "emocao", "picos de voz": "emocao", "empolgação": "emocao",
               "muita fala": "fala", "o que é dito": "fala", "gancho forte": "fala",
               "cenas": "cena", "destaca-se do resto": "destaque"}
_TEMPLATES_TEMA = ["O momento mais louco de {t}", "{t}: ninguém esperava isso", "Olha o que rolou em {t}",
                   "Isso aconteceu em {t}", "O melhor de {t} hoje"]


_PALAVRAS_ESTILO = {"títulos", "titulos", "título", "titulo", "estilo", "curtos", "curto", "longos", "longo",
                    "engraçados", "engraçado", "divertidos", "divertido", "chamativos", "chamativo", "letras",
                    "minúsculas", "maiúsculas", "minusculas", "maiusculas", "emoji", "emojis", "criativos",
                    "criativo", "shorts", "short", "vídeos", "videos", "vídeo", "video", "sobre", "palavras"}


def _tema_da_referencia(ref):
    """Assunto de uma referência descritiva (não de uma lista de títulos de exemplo)."""
    linhas = [l for l in (ref or "").splitlines() if l.strip()]
    if len(linhas) >= 2 and all(len(l) <= 90 for l in linhas):
        return ""            # são exemplos de títulos, não uma descrição do assunto
    for m in re.finditer(r"\b(?:sobre|de|do|da|no|na|para|com)\s+([A-Za-zÀ-ÿ0-9]{4,})", ref or "", re.I):
        w = m.group(1).lower()
        if w not in _STOP_PT and w not in _PALAVRAS_ESTILO:
            return w
    cont = {}
    for w in re.findall(r"[A-Za-zÀ-ÿ]{5,}", ref or ""):
        wl = w.lower()
        if wl not in _STOP_PT and wl not in _PALAVRAS_ESTILO:
            cont[wl] = cont.get(wl, 0) + 1
    return max(cont, key=cont.get) if cont else ""


def exemplos_tem_caps(est):
    return bool(est.get("caps"))


def gerar_titulos_local(textos, referencia, motivos=None):
    """Modo offline. Usa a fala do trecho quando existe; quando não existe (trecho sem transcrição),
    sorteia da BIBLIOTECA_TITULOS conforme o motivo do destaque. Sempre no estilo da referência
    (maiúsculas, emojis, pontuação e tamanho médio). Clicar de novo gera outras opções."""
    import random
    est = _estilo_referencia(referencia)
    exemplos = est["exemplos"]
    fins = [e.rstrip()[-1] for e in exemplos if e.rstrip() and e.rstrip()[-1] in "!?"]
    pontuacao = max(set(fins), key=fins.count) if fins and len(fins) >= len(exemplos) / 2 else ""
    nw_alvo = est["palavras"] if exemplos else 5
    tema = _tema_da_referencia(referencia)
    ref_l = (referencia or "").lower()
    minus = ("minúscul" in ref_l or "minuscul" in ref_l) and not exemplos_tem_caps(est)
    if "maiúscul" in ref_l or "maiuscul" in ref_l:
        est["caps"] = True
    rnd = random.Random()
    pools = {k: list(v) for k, v in BIBLIOTECA_TITULOS.items()}
    if tema:
        pools["geral"] += [t.format(t=tema.capitalize()) for t in _TEMPLATES_TEMA]
    for v in pools.values():
        rnd.shuffle(v)
    if tema:     # títulos com o assunto vêm na frente da fila
        com_tema = [t for t in pools["geral"] if tema.capitalize() in t]
        pools["geral"] = com_tema + [t for t in pools["geral"] if t not in com_tema]
    usados, usados_base, saida = set(), set(), []

    def estilizar(t, i):
        t = t.strip(" ,;:-")
        t = t.upper() if est["caps"] else (t.lower() if minus else t[:1].upper() + t[1:])
        if pontuacao and t[-1] not in "!?":
            t += pontuacao
        if est["emojis"]:
            t += " " + est["emojis"][i % len(est["emojis"])]
        return t

    def da_biblioteca(i):
        mot = (motivos[i] if motivos and i < len(motivos) and motivos[i] else [None])[0]
        cat = _CAT_MOTIVO.get(mot, "geral")
        cands = [t for t in pools[cat] + [x for x in pools["geral"] if x not in pools[cat]]
                 if t not in usados_base]
        if not cands:
            return rnd.choice(pools["geral"])
        # prefere o tamanho parecido com o da referência; o resto é aleatório (já embaralhado)
        return min(cands[:12], key=lambda t: abs(len(t.split()) - nw_alvo))

    for i, txt in enumerate(textos):
        txt = re.sub(r"\s+", " ", (txt or "").replace("…", " ")).strip()
        titulo = ""
        if len(txt.split()) >= 4:
            frases = [f.strip() for f in re.split(r"[.!?]+", txt) if len(f.split()) >= 3] or [txt]

            def pontos(f):
                return len({w.lower().strip(",;:") for w in f.split()
                            if len(w) > 3 and w.lower() not in _STOP_PT})
            todas = max(frases, key=pontos).split()
            n_jan = min(max(est["palavras"], 4), len(todas))

            def eh_stop(w):
                return w.lower().strip(",;:") in _STOP_PT

            def nota_janela(ini):
                jan = todas[ini:ini + n_jan]
                return (sum(2 for w in jan if len(w) > 3 and not eh_stop(w))
                        - (3 if eh_stop(jan[0]) else 0) - (3 if eh_stop(jan[-1]) else 0) - ini * 0.01)
            ini_j = max(range(len(todas) - n_jan + 1), key=nota_janela)
            pal = todas[ini_j:ini_j + n_jan]
            while len(pal) > 2 and eh_stop(pal[-1]):
                pal.pop()
            while len(pal) > 2 and eh_stop(pal[0]):
                pal.pop(0)
            titulo = " ".join(pal)
        if not titulo.strip(" ,;:-"):
            titulo = da_biblioteca(i)
        base_t, k = titulo, 2
        while base_t in usados_base:
            base_t = f"{titulo} {k}"
            k += 1
        usados_base.add(base_t)
        saida.append(estilizar(base_t, i))
    return saida


# provedores de IA aceitos (tipo: anthropic | openai = formato OpenAI, serve p/ vários | gemini)
PROVEDORES_IA = {
    "Claude":     dict(tipo="anthropic", url="https://api.anthropic.com/v1/messages",
                       modelo="claude-haiku-5-5", env=("ANTHROPIC_API_KEY",),
                       onde="console.anthropic.com → API Keys"),
    "ChatGPT":    dict(tipo="openai", url="https://api.openai.com/v1/chat/completions",
                       modelo="gpt-4o-mini", env=("OPENAI_API_KEY",),
                       onde="platform.openai.com/api-keys"),
    "Gemini":     dict(tipo="gemini", url="https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                       modelo="gemini-2.0-flash", env=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
                       onde="aistudio.google.com/apikey (tem plano grátis)"),
    "Groq":       dict(tipo="openai", url="https://api.groq.com/openai/v1/chat/completions",
                       modelo="llama-3.3-70b-versatile", env=("GROQ_API_KEY",),
                       onde="console.groq.com/keys (tem plano grátis)"),
    "OpenRouter": dict(tipo="openai", url="https://openrouter.ai/api/v1/chat/completions",
                       modelo="openai/gpt-4o-mini", env=("OPENROUTER_API_KEY",),
                       onde="openrouter.ai/keys (um jeito de usar vários modelos)"),
    "Outra":      dict(tipo="openai", url="", modelo="", env=(),
                       onde="qualquer serviço compatível com a API da OpenAI (Ollama, LM Studio, DeepSeek...): "
                            "informe a URL completa de /chat/completions"),
}
PROVEDOR_IA_PADRAO = "Claude"


def ia_atual():
    """Config do provedor escolhido: dict(nome,tipo,url,modelo,chave) ou None se não houver chave.
    Modelos mudam com o tempo: o campo 'modelo' pode ser editado na janela de configuração."""
    cfg = ler_config()
    ia = cfg.get("ia") if isinstance(cfg.get("ia"), dict) else {}
    nome = ia.get("provedor") if ia.get("provedor") in PROVEDORES_IA else PROVEDOR_IA_PADRAO
    p = PROVEDORES_IA[nome]
    chave = (ia.get("chaves", {}).get(nome) or "").strip()
    if not chave and nome == "Claude":
        chave = (cfg.get("anthropic_api_key") or "").strip()       # versão anterior
    if not chave:
        for var in p["env"]:
            chave = (os.environ.get(var) or "").strip()
            if chave:
                break
    url = (ia.get("urls", {}).get(nome) or p["url"]).strip()
    modelo = (ia.get("modelos", {}).get(nome) or p["modelo"]).strip()
    if not chave or not url or not modelo:
        return None
    return {"nome": nome, "tipo": p["tipo"], "url": url, "modelo": modelo, "chave": chave}


def _extrair_lista_json(texto, n):
    m = re.search(r"\[.*\]", texto or "", re.S)
    lista = json.loads(m.group(0)) if m else []
    lista = [re.sub(r"[\{\}]", "", str(x)).strip() for x in lista]
    if len(lista) < n:
        raise ValueError("a IA devolveu menos títulos do que Shorts")
    return lista[:n]


def gerar_titulos_ia(textos, referencia, ia):
    """Pede a um provedor de IA (Claude, ChatGPT, Gemini, Groq, OpenRouter, outro) um título por Short,
    imitando a referência. `ia` vem de ia_atual(). Levanta exceção se falhar."""
    import urllib.request
    import urllib.error
    n = len(textos)
    blocos = "\n".join(f"{i + 1}. {(t or '(sem fala detectada)')}" for i, t in enumerate(textos))
    pedido = (f"REFERÊNCIA DO USUÁRIO (exemplos de títulos e/ou descrição do estilo):\n{referencia}\n\n"
              f"TRECHOS FALADOS DE CADA SHORT:\n{blocos}\n\n"
              f"Crie exatamente {n} títulos, um por Short, na mesma ordem, em português do Brasil. "
              "Imite o estilo da referência (tamanho, tom, maiúsculas, emojis). Máximo de 8 palavras cada, "
              "sem hashtags e sem aspas, e todos diferentes entre si. "
              f"Responda SOMENTE com um array JSON de {n} strings.")
    sistema = "Você cria títulos curtos e chamativos para Shorts/Reels/TikTok."
    tipo, url, modelo, chave = ia["tipo"], ia["url"], ia["modelo"], ia["chave"]
    cab = {"content-type": "application/json"}
    if tipo == "anthropic":
        cab.update({"x-api-key": chave, "anthropic-version": "2023-06-01"})
        corpo = {"model": modelo, "max_tokens": 1500, "system": sistema,
                 "messages": [{"role": "user", "content": pedido}]}
    elif tipo == "gemini":
        cab["x-goog-api-key"] = chave
        url = url.replace("{modelo}", modelo)
        corpo = {"systemInstruction": {"parts": [{"text": sistema}]},
                 "contents": [{"role": "user", "parts": [{"text": pedido}]}]}
    else:   # formato OpenAI (ChatGPT, Groq, OpenRouter, Ollama, LM Studio, DeepSeek...)
        cab["Authorization"] = f"Bearer {chave}"
        corpo = {"model": modelo, "max_tokens": 1500,
                 "messages": [{"role": "system", "content": sistema},
                              {"role": "user", "content": pedido}]}
    req = urllib.request.Request(url, data=json.dumps(corpo).encode("utf-8"), method="POST", headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detalhe = e.read().decode("utf-8", "replace")[:160]
        except Exception:
            detalhe = ""
        dica = " (chave inválida?)" if e.code in (401, 403) else " (modelo ou URL errado?)" if e.code == 404 else ""
        raise RuntimeError(f"erro {e.code}{dica} {detalhe}".strip())
    if tipo == "anthropic":
        texto = "".join(b.get("text", "") for b in dados.get("content", []) if b.get("type") == "text")
    elif tipo == "gemini":
        texto = "".join(pt.get("text", "") for c in dados.get("candidates", [])[:1]
                        for pt in c.get("content", {}).get("parts", []))
    else:
        texto = (dados.get("choices") or [{}])[0].get("message", {}).get("content", "")
    return _extrair_lista_json(texto, n)


def mudancas_de_cena(arquivo, limite=0.25, completo=False):
    """Instantes (s) em que a imagem muda bastante (cortes, ação, troca de cena).
    Rápido: decodifica só os quadros-chave (dezenas de vezes mais veloz que o vídeo inteiro).
    Se o vídeo tiver poucos quadros-chave (muito espaçados), usa o método completo."""
    if completo:
        return _mudancas_de_cena_completo(arquivo, limite)
    try:
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-skip_frame", "nokey", "-i", arquivo, "-an", "-sn", "-dn",
             "-vf", "scale=160:-2,select='gte(scene,0)',metadata=print:file=-", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=FLAGS)
        pares = [(float(t), float(v)) for t, v in
                 re.findall(r"pts_time:([\d.]+)\s*\n\s*lavfi\.scene_score=([\d.]+)", r.stdout)]
        # média de quadros-chave: precisa de um a cada ~6 s ou menos para a análise valer
        if len(pares) >= 5 and pares[-1][0] / len(pares) <= 6.0:
            lim = max(limite, 0.30)   # entre quadros-chave a diferença é maior que a 3 fps
            return [t for t, v in pares if v > lim]
    except Exception:
        pass
    return _mudancas_de_cena_completo(arquivo, limite)


def _mudancas_de_cena_completo(arquivo, limite=0.25):
    r = rodar(["ffmpeg", "-v", "info", "-i", arquivo, "-an", "-vf",
               f"fps=3,scale=160:-2,select='gt(scene,{limite})',showinfo",
               "-f", "null", "-"])
    return [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def _suavizar(v, raio=2):
    """Média móvel simples para reduzir ruído na série de notas."""
    if not v or raio <= 0:
        return list(v)
    n = len(v)
    out = [0.0] * n
    for i in range(n):
        a, b = max(i - raio, 0), min(i + raio + 1, n)
        out[i] = sum(v[a:b]) / (b - a)
    return out


def _picos_locais(serie, min_dist):
    """Índices de máximos locais com distância mínima entre eles."""
    n = len(serie)
    if n < 3:
        return list(range(n))
    picos = []
    for i in range(1, n - 1):
        if serie[i] >= serie[i - 1] and serie[i] >= serie[i + 1]:
            picos.append(i)
    if not picos:
        return [max(range(n), key=lambda k: serie[k])]
    picos.sort(key=lambda i: -serie[i])
    escolhidos = []
    for i in picos:
        if all(abs(i - j) >= min_dist for j in escolhidos):
            escolhidos.append(i)
    return escolhidos


def achar_destaques(db, cenas, total, passo, dur, qtd, segs=None, regioes=None, motivos=None):
    """Escolhe os `qtd` trechos de ~`dur` s com maior 'interesse'.

    Pontuação combina:
      - volume alto (energia)
      - empolgação (variação / picos de volume)
      - densidade de fala (não silêncio)
      - destaque local (mais alto/animado que o entorno: vale para quem fala baixo)
      - mudanças de cena
      - o que é dito (Whisper, opcional): palavras fortes, frases de gancho, risadas,
        e penalidade para enrolação (né, tipo, hum...)
      - gancho no começo do trecho
      - penalidade em intro/outro, em pausas longas e em trechos com muito silêncio
      - diversidade: evita juntar vários trechos colados no mesmo ponto do vídeo

    `regioes`: lista opcional de (ini, fim) já mantidos (respeita cortes de silêncio).
    `motivos`: lista opcional; é preenchida (na mesma ordem do retorno) com os rótulos dos
               sinais que mais pesaram em cada trecho, ex.: ["gancho forte", "voz forte"].
    Retorna [(inicio, fim, nota 0-100)] em ordem de tempo.
    """
    if motivos is not None:
        del motivos[:]
    n = len(db)
    if n < 4 or total < 2.0:
        return []

    def acum(v):
        a = [0.0]
        for x in v:
            a.append(a[-1] + x)
        return a

    # --- normalização robusta do volume ---
    ordem = sorted(db)
    piso = ordem[int(n * 0.12)]
    teto = ordem[min(int(n * 0.97), n - 1)]
    if teto - piso < 3:
        teto = piso + 3
    norm = [min(max((v - piso) / (teto - piso), 0.0), 1.0) for v in db]
    ativo = [1.0 if x > 0.22 else 0.0 for x in norm]
    # variação local (empolgação) + picos agudos
    var = [0.0] * n
    for i in range(1, n):
        var[i] = abs(norm[i] - norm[i - 1])
    pico = [0.0] * n
    for i in range(1, n - 1):
        if norm[i] > norm[i - 1] and norm[i] > norm[i + 1] and norm[i] > 0.45:
            pico[i] = norm[i]

    # destaque local: quanto este ponto está acima da média do entorno (~30 s para cada lado)
    pn = acum(norm)
    raio = max(int(DEST_CONTRASTE_JANELA / passo), 2)
    contraste = [0.0] * n
    for k in range(n):
        a, b = max(k - raio, 0), min(k + raio + 1, n)
        contraste[k] = max(norm[k] - (pn[b] - pn[a]) / (b - a), 0.0)

    # pausas longas: sequências de silêncio >= DEST_PAUSA_MIN dentro do trecho derrubam a nota
    pausa = [0.0] * n
    pmin = max(int(DEST_PAUSA_MIN / passo), 2)
    k = 0
    while k < n:
        if ativo[k] == 0.0:
            j = k
            while j < n and ativo[j] == 0.0:
                j += 1
            if j - k >= pmin:
                for x in range(k, j):
                    pausa[x] = 1.0
            k = j
        else:
            k += 1

    cena = [0.0] * n
    for t in cenas or []:
        i = int(t / passo)
        if 0 <= i < n:
            # espalha um pouco a cena nos vizinhos (corte "conta" por ~1 s)
            for k in range(max(i - 1, 0), min(i + 2, n)):
                cena[k] += 1.0 if k == i else 0.4

    tem_cena = bool(cenas)
    tem_txt = bool(segs)
    txt_s = serie_texto(segs, n, passo) if tem_txt else [0.0] * n
    # entrada forte = volume alto (e, se houver transcrição, frase forte) logo no começo
    gancho = [0.65 * norm[k] + 0.35 * txt_s[k] for k in range(n)] if tem_txt else list(norm)

    # máscara de regiões permitidas (após corte de silêncio)
    livre = [1.0] * n
    if regioes:
        livre = [0.0] * n
        for a, b in regioes:
            for k in range(max(int(a / passo), 0), min(int(math.ceil(b / passo)), n)):
                livre[k] = 1.0

    # janela alvo; também avalia 70% e 130% da duração para achar o "corte natural"
    w_base = min(max(int(dur / passo), 2), n)
    larguras = sorted({max(2, int(w_base * f)) for f in (0.7, 1.0, 1.3) if int(w_base * f) <= n})

    def escala(sr):
        lo, hi = min(sr), max(sr)
        return [(x - lo) / (hi - lo) for x in sr] if hi - lo > 1e-9 else [0.0] * len(sr)

    # pesos (mesma ordem de ROTULOS_DEST): energia, variação, fala ativa, cena, texto,
    # gancho, picos, destaque local
    if tem_txt:
        pesos = [0.14, 0.10, 0.12, 0.08 if tem_cena else 0.0, 0.28, 0.10, 0.08, 0.10]
    else:
        pesos = [0.22, 0.14, 0.16, 0.10 if tem_cena else 0.0, 0.0, 0.12, 0.10, 0.16]
    sp = sum(pesos) or 1.0
    pesos = [x / sp for x in pesos]

    pen_borda = max(int(n * DEST_PENAL_BORDA), 0)
    c_norm, c_var, c_ativo, c_cena = acum(norm), acum(var), acum(ativo), acum(cena)
    c_txt, c_gancho, c_pico, c_contr, c_pausa = (acum(txt_s), acum(gancho), acum(pico),
                                                 acum(contraste), acum(pausa))
    por_w = {}       # largura -> séries (para explicar os motivos depois)
    candidatos = []  # (nota, i_inicio, largura_em_passos)

    for w in larguras:
        nj = n - w + 1
        if nj < 1:
            continue
        w_hook = max(1, min(int(2.5 / passo), w // 3))
        series = [[(c[i + w] - c[i]) / w for i in range(nj)]
                  for c in (c_norm, c_var, c_ativo, c_cena, c_txt)]
        series.append([(c_gancho[i + w_hook] - c_gancho[i]) / w_hook for i in range(nj)])
        series.append([(c_pico[i + w] - c_pico[i]) / w for i in range(nj)])
        series.append([(c_contr[i + w] - c_contr[i]) / w for i in range(nj)])
        series = [escala(_suavizar(sr, 1)) for sr in series]
        por_w[w] = series

        notas = [0.0] * nj
        for i in range(nj):
            if regioes and sum(livre[i:i + w]) / w < 0.55:
                continue  # janela cai em grande parte já cortada
            if series[2][i] < 0.18:
                continue  # silêncio demais dentro da janela
            nota = sum(pesos[k] * series[k][i] for k in range(len(pesos)))
            nota += 0.05 * series[0][i]
            # pausas longas dentro do trecho (gente parada, pensando, enrolando)
            nota *= 1.0 - 0.45 * (c_pausa[i + w] - c_pausa[i]) / w
            # penaliza intro/outro (mais forte se o trecho cai inteiro dentro dele)
            if i + w <= pen_borda or i >= n - pen_borda:
                nota *= 0.55
            elif i < pen_borda or i + w > n - pen_borda:
                nota *= 0.72
            # prefere duração perto do pedido
            nota *= 1.0 - 0.08 * abs(w - w_base) / max(w_base, 1)
            notas[i] = nota
        # só interessa o melhor início de cada "região": evita centenas de janelas quase iguais
        for i in _picos_locais(notas, max(w // 3, 2)):
            if notas[i] > 0:
                candidatos.append((notas[i], i, w))

    if not candidatos:
        return []

    candidatos.sort(key=lambda t: -t[0])
    melhor = candidatos[0][0]
    # até 15 momentos: só os realmente fortes. Pedindo mais, o piso desce para dar conta da quantidade
    frac_piso = 0.22 if qtd <= 15 else max(0.22 * 15.0 / qtd, 0.03)
    piso_nota = max(melhor * frac_piso, 0.05)

    def sobrepoe(i, w, j, wj, gap_passos):
        return not (i + w + gap_passos <= j or j + wj + gap_passos <= i)

    gap_p = max(int(DEST_GAP_MIN / passo), 1)
    escolhidos = []
    restantes = list(candidatos)
    while len(escolhidos) < qtd and restantes:
        melhor_adj = None
        for c in restantes:
            nota, i, w = c
            if nota < piso_nota:
                continue
            if any(sobrepoe(i, w, j, wj, gap_p) for _, j, wj in escolhidos):
                continue
            # diversidade: quanto mais perto de um trecho já escolhido, maior o desconto
            prox = 0.0
            for _, j, wj in escolhidos:
                dist = max(j - (i + w), i - (j + wj), 0)
                prox = max(prox, 1.0 - dist / (2.0 * w_base))
            adj = nota * (1.0 - DEST_DIVERSIDADE * max(prox, 0.0))
            if melhor_adj is None or adj > melhor_adj[0]:
                melhor_adj = (adj, c)
        if melhor_adj is None:
            break
        escolhidos.append(melhor_adj[1])
        restantes.remove(melhor_adj[1])

    def vale_local(i, raio=5):
        """Índice do ponto mais silencioso perto de i (corte limpo)."""
        lo, hi = max(i - raio, 0), min(i + raio, n - 1)
        return min(range(lo, hi + 1), key=lambda k: db[k])

    def encaixar_frase(t, lado):
        """Aproxima t do início (lado='ini') ou fim (lado='fim') de uma frase do Whisper.
        Prefere começar onde a frase anterior terminou e terminar onde a frase fecha (. ! ?)."""
        if not segs:
            return t
        melhor_t, melhor_d = t, 3.5
        anterior = ""
        for s0, e0, txt, *_ in segs:
            if lado == "ini":
                alvo = s0
                custo = 0.0 if (not anterior or anterior.rstrip()[-1:] in ".!?…") else 0.8
            else:
                alvo = e0
                custo = 0.0 if txt.rstrip()[-1:] in ".!?…" else 0.8
            d = abs(alvo - t) + custo
            if d < melhor_d:
                melhor_t, melhor_d = alvo, d
            anterior = txt
        return melhor_t if melhor_d <= 3.2 else t

    maxn = max((c[0] for c in escolhidos), default=1.0) or 1.0
    res = []
    for nota, i, w in sorted(escolhidos, key=lambda t: t[1]):
        a = vale_local(i) * passo
        b = (vale_local(min(i + w, n - 1)) + 1) * passo
        a = encaixar_frase(a, "ini")
        b = encaixar_frase(b, "fim")
        a, b = max(a, 0.0), min(b, total)
        if res and a < res[-1][1] + DEST_GAP_MIN * 0.5:
            a = res[-1][1]
        # se ainda ficou curto demais, expande um pouco para o vale seguinte
        if b - a < max(2.0, dur * 0.45):
            b = min(a + max(dur * 0.6, 3.0), total)
        if b - a >= max(2.0, dur * 0.4):
            res.append((a, b, round(100 * nota / maxn)))
            if motivos is not None:
                series = por_w[w]
                forca = sorted(((pesos[k] * series[k][i], ROTULOS_DEST[k])
                                for k in range(len(pesos))
                                if pesos[k] > 0 and series[k][i] >= 0.6), reverse=True)
                motivos.append([r for _, r in forca[:3]])
    return res


def filtro_prev(zoom, px, py, cw_tela, ch_tela, aspecto):
    """Filtro do ffmpeg que ajusta o vídeo à tela da prévia, já com zoom e recorte."""
    CW, CH = max(int(cw_tela), 16), max(int(ch_tela), 16)
    if aspecto is None:
        return f"scale={CW}:{CH}:force_original_aspect_ratio=decrease"
    fw = min(CW, CH * aspecto)
    fh = fw / aspecto
    sw, sh = max(int(fw * zoom), 2), max(int(fh * zoom), 2)
    cw, ch = min(sw, CW), min(sh, CH)
    x, y = int((sw - cw) * px), int((sh - ch) * py)
    return f"scale={sw}:{sh}:flags=bicubic,crop={cw}:{ch}:{x}:{y}"


def frame_png(arquivo, t, zoom, px, py, cw_tela, ch_tela, aspecto):
    """Gera um quadro do vídeo em PNG, já com zoom e recorte, para a prévia."""
    vf = filtro_prev(zoom, px, py, cw_tela, ch_tela, aspecto)
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arquivo,
                        "-frames:v", "1", "-an", "-vf", vf,
                        "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, creationflags=FLAGS)
    return p.stdout if p.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None


# Imagens coladas sobre o Short (logo, sticker, print...). Posição/tamanho em frações do quadro 9:16:
# {"arq", "x", "y" (canto sup. esquerdo), "w" (largura), "op" (opacidade 0-1), "asp" (altura/largura)}
SHORTS_IMAGENS = []


def png_imagem_escalada(arq, largura, opacidade=1.0):
    """Imagem (png/jpg/webp/gif/bmp) reescalada para `largura` px, em PNG com transparência."""
    vf = f"scale={max(int(largura), 2)}:-2,format=rgba"
    if opacidade < 0.99:
        vf += f",colorchannelmixer=aa={max(min(opacidade, 1.0), 0.05):.2f}"
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-frames:v", "1", "-vf", vf,
                        "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, creationflags=FLAGS)
    return p.stdout if p.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None


def _png_vf(arquivo, t, vf):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arquivo,
                        "-frames:v", "1", "-an", "-vf", vf,
                        "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, creationflags=FLAGS)
    return p.stdout if p.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None


CAM_NITIDA = True      # webcam nos Shorts: não amplia demais (evita borrão) e usa fundo desfocado
CAM_MAX_AMP = 1.5      # ampliação máxima da webcam quando CAM_NITIDA está ligado
CAM_ZOOM = 1.0         # "cabeça grande": zoom no centro da webcam (1.0 = desligado)


def cam_layout(cw, ch):
    """(largura, altura, altura_da_faixa) da webcam no Short 1080x1920.
    Largura 1080 = preenche a faixa. Menor = webcam pequena e nítida, centralizada sobre fundo desfocado."""
    hw = min(int(round(1080 * ch / cw / 2)) * 2, 840)
    if CAM_ZOOM > 1.001 or not CAM_NITIDA or 1080 / max(cw, 1) <= CAM_MAX_AMP:
        return 1080, hw, hw
    tw = max(int(round(cw * CAM_MAX_AMP / 2)) * 2, 2)
    th = max(int(round(tw * ch / cw / 2)) * 2, 2)
    if th > 840:
        th = 840
        tw = max(int(round(th * cw / ch / 2)) * 2, 2)
    return min(tw, 1080), th, th


def cam_zoom_rect(x, y, cw, ch):
    """Recorte da webcam já com o zoom 'cabeça grande' (centralizado). Mesma proporção do original."""
    z = max(CAM_ZOOM, 1.0)
    if z <= 1.001:
        return x, y, cw, ch
    cw2 = max(int(cw / z) // 2 * 2, 16)
    ch2 = max(int(ch / z) // 2 * 2, 16)
    return x + (cw - cw2) // 2, y + (ch - ch2) // 2, cw2, ch2


# ---- efeitos de rosto (distorção localizada, estilo CapCut) aplicados na webcam
EFEITOS_ROSTO = [
    ("Off", None),
    ("😎 Cabeça grande", dict(cx=.50, cy=.42, rx=.55, ry=.55, sx=.50, sy=.50)),
    ("👄 Big mouth",     dict(cx=.50, cy=.70, rx=.30, ry=.20, sx=.62, sy=.50)),
    ("🦍 Gorila",        dict(cx=.50, cy=.60, rx=.42, ry=.34, sx=.60, sy=.55)),
    ("😳 Vergonha",      dict(cx=.50, cy=.62, rx=.50, ry=.30, sx=.55, sy=.05)),
]
FX_INTENSIDADES = (0.6, 1.0, 1.35)     # Leve / Médio / Forte
CAM_FX = 0            # índice em EFEITOS_ROSTO (0 = desligado)
CAM_FX_INT = 1        # índice em FX_INTENSIDADES
CAM_FX_TUDO = False   # export normal: aplica no vídeo inteiro (vídeo só de rosto), não só na webcam
_FX_DIMS = None       # (largura, altura) do vídeo, para o modo 'vídeo inteiro'
_FX_CACHE = {}
_FX_SEQ = [0]


def _fx_mapas(idx, mult, W, H):
    """Mapas de deslocamento (x e y de origem de cada pixel) como matrizes uint16."""
    p = EFEITOS_ROSTO[idx][1]
    sx, sy = min(p["sx"] * mult, 0.85), min(p["sy"] * mult, 0.85)
    cx, cy = p["cx"] * W, p["cy"] * H
    rx, ry = p["rx"] * W, p["ry"] * H
    try:
        import numpy as np
        X, Y = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(H, dtype=np.float64))
        u, v = (X - cx) / rx, (Y - cy) / ry
        r2 = u * u + v * v
        f = np.where(r2 < 1, (1 - r2) ** 2, 0.0)
        mx = np.clip(np.rint(cx + (X - cx) * (1 - sx * f)), 0, W - 1).astype(">u2")
        my = np.clip(np.rint(cy + (Y - cy) * (1 - sy * f)), 0, H - 1).astype(">u2")
        return mx.tobytes(), my.tobytes()
    except ImportError:
        bx, by = array("H"), array("H")
        for yy in range(H):
            v = (yy - cy) / ry
            for xx in range(W):
                u = (xx - cx) / rx
                r2 = u * u + v * v
                f = (1 - r2) ** 2 if r2 < 1 else 0.0
                bx.append(min(max(int(round(cx + (xx - cx) * (1 - sx * f))), 0), W - 1))
                by.append(min(max(int(round(cy + (yy - cy) * (1 - sy * f))), 0), H - 1))
        if sys.byteorder == "little":
            bx.byteswap()
            by.byteswap()
        return bx.tobytes(), by.tobytes()


def _fx_esc(p):
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "")


def _fx_arquivos(W, H):
    """(caminho_x, caminho_y) dos mapas PGM de 16 bits para o efeito atual (com cache)."""
    chave = (CAM_FX, CAM_FX_INT, W, H)
    if chave in _FX_CACHE and all(os.path.exists(p) for p in _FX_CACHE[chave]):
        return _FX_CACHE[chave]
    pasta = os.path.join(tempfile.gettempdir(), "silenciocut_fx")
    os.makedirs(pasta, exist_ok=True)
    bx, by = _fx_mapas(CAM_FX, FX_INTENSIDADES[CAM_FX_INT], W, H)
    base = os.path.join(pasta, f"fx{CAM_FX}_{CAM_FX_INT}_{W}x{H}")
    caminhos = []
    for nome, dados in (("x", bx), ("y", by)):
        c = f"{base}_{nome}.pgm"
        with open(c, "wb") as f:
            f.write(f"P5\n{W} {H}\n65535\n".encode("ascii"))
            f.write(dados)
        caminhos.append(c)
    _FX_CACHE[chave] = tuple(caminhos)
    return _FX_CACHE[chave]


def cam_fx_seg(src, dst, cw, ch, volta=False):
    """Trecho de filtergraph '[src]...[dst];' com o efeito de rosto. '' se o efeito está desligado.
    Amplia 2x antes de distorcer (o remap é 'vizinho mais próximo') para não ficar serrilhado."""
    if CAM_FX <= 0 or CAM_FX >= len(EFEITOS_ROSTO) or cw < 16 or ch < 16:
        return ""
    k = 2 if (cw * 2 <= 1920 and ch * 2 <= 1200) else 1
    W, H = max(int(cw * k) // 2 * 2, 2), max(int(ch * k) // 2 * 2, 2)
    try:
        px, py = _fx_arquivos(W, H)
    except OSError:
        log.warning("Não foi possível gravar os mapas do efeito de rosto", exc_info=True)
        return ""
    _FX_SEQ[0] += 1
    n = _FX_SEQ[0]
    return (f"[{src}]scale={W}:{H}:flags=lanczos,format=yuv444p[fxc{n}];"
            f"movie='{_fx_esc(px)}',format=gray16le[fxx{n}];"
            f"movie='{_fx_esc(py)}',format=gray16le[fxy{n}];"
            f"[fxc{n}][fxx{n}][fxy{n}]remap,"
            + (f"scale={cw}:{ch}:flags=lanczos," if volta and k != 1 else "")
            + f"format=yuv420p[{dst}];")


def _png_fc(arquivo, t, fc):
    pr = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arquivo,
                         "-frames:v", "1", "-an", "-filter_complex", fc, "-map", "[o]",
                         "-f", "image2pipe", "-vcodec", "png", "-"],
                        capture_output=True, creationflags=FLAGS)
    return pr.stdout if pr.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None


def _linhas_cam(src, dst, tag, x, y, cw, ch):
    """Filtros ffmpeg da webcam do Short (faixa 1080 x hw). Retorna uma string terminada em ';'."""
    tw, th, hw = cam_layout(cw, ch)
    nitido = "unsharp=5:5:0.7:5:5:0.0"
    if tw >= 1080:
        x, y, cw, ch = cam_zoom_rect(x, y, cw, ch)
        fx = cam_fx_seg(f"{tag}f0", f"{tag}f1", cw, ch)
        if fx:
            return (f"[{src}]crop={cw}:{ch}:{x}:{y}[{tag}f0];{fx}"
                    f"[{tag}f1]scale=1080:{hw}:force_original_aspect_ratio=increase:"
                    f"flags=lanczos,crop=1080:{hw},{nitido},setsar=1[{dst}];")
        return (f"[{src}]crop={cw}:{ch}:{x}:{y},scale=1080:{hw}:force_original_aspect_ratio=increase:"
                f"flags=lanczos,crop=1080:{hw},{nitido},setsar=1[{dst}];")
    fx = cam_fx_seg(f"{tag}f0", f"{tag}f1", cw, ch)
    if fx:
        cab = f"[{src}]crop={cw}:{ch}:{x}:{y}[{tag}f0];{fx}[{tag}f1]split=2[{tag}a][{tag}b];"
    else:
        cab = f"[{src}]crop={cw}:{ch}:{x}:{y},split=2[{tag}a][{tag}b];"
    return (cab +
            f"[{tag}a]scale=1080:{hw}:force_original_aspect_ratio=increase:flags=bilinear,crop=1080:{hw},"
            f"boxblur=25:3,eq=brightness=-0.08[{tag}c];"
            f"[{tag}b]scale={tw}:{th}:flags=lanczos,{nitido}[{tag}d];"
            f"[{tag}c][{tag}d]overlay=(W-w)/2:(H-h)/2,setsar=1[{dst}];")


def _modo_tela(m):
    """Normaliza o modo de tela do Short: 'preencher' | 'completo' | 'esticar' (aceita bool antigo)."""
    if isinstance(m, str):
        return m if m in ("preencher", "completo", "esticar") else "preencher"
    return "completo" if m else "preencher"


def fit_tela(src, dst, W, H, completo=False, flags="lanczos", blur="25:3"):
    """Filtro que põe o vídeo `src` numa área W x H (retorna texto terminado em ';').
    'preencher': PREENCHE a área com zoom (corta as bordas que sobram).
    'completo' : mostra o vídeo COMPLETO ajustado dentro da área; o resto é fundo desfocado do próprio vídeo.
    'esticar'  : ESTICA o vídeo para ocupar a área inteira (sem cortar e sem barras; deforma a proporção)."""
    modo = _modo_tela(completo)
    if modo == "esticar":
        return f"[{src}]scale={W}:{H}:flags={flags},setsar=1[{dst}];"
    if modo == "preencher":
        return (f"[{src}]scale={W}:{H}:force_original_aspect_ratio=increase:flags={flags},"
                f"crop={W}:{H},setsar=1[{dst}];")
    return (f"[{src}]split=2[{dst}_a][{dst}_b];"
            f"[{dst}_a]scale={W}:{H}:force_original_aspect_ratio=increase:flags=bilinear,"
            f"crop={W}:{H},boxblur={blur},eq=brightness=-0.08[{dst}_bg];"
            f"[{dst}_b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags={flags}[{dst}_fg];"
            f"[{dst}_bg][{dst}_fg]overlay=(W-w)/2:(H-h)/2,setsar=1[{dst}];")


def p916_filtro_play(webcam, pw, ph, topo_frac, completo=False):
    """filter_complex que monta o quadro do Short (gameplay + webcam) na escala da prévia, para o play."""
    completo = _modo_tela(completo)
    if not webcam:
        if completo != "preencher":
            return ("[0:v]fps=20[f0];" + fit_tela("f0", "jg", pw, ph, completo, "bilinear", "10:2").rstrip(";")
                    + ";[jg]format=rgb24[o]")
        return (f"[0:v]fps=20,scale={pw}:{ph}:force_original_aspect_ratio=increase,"
                f"crop={pw}:{ph},format=rgb24[o]")
    x, y, cw, ch = webcam
    tw, _th, hwe = cam_layout(cw, ch)
    hw = max(2, int(round(ph * hwe / 1920 / 2)) * 2)     # alturas pares (yuv420)
    hg = max(ph - hw, 2)
    topo = max(0, min(int(round(min(max(topo_frac, 0.0), 1.0) * ph / 2)) * 2, hg))
    L = ["[0:v]fps=20,split=2[g0][c0]",
         (fit_tela("g0", "g", pw, hg, completo, "bilinear", "10:2").rstrip(";") if completo != "preencher" else
          f"[g0]scale={pw}:{hg}:force_original_aspect_ratio=increase,crop={pw}:{hg}[g]")]
    if tw >= 1080:
        zx, zy, zw, zh = cam_zoom_rect(x, y, cw, ch)
        fx = cam_fx_seg("cf0", "cf1", zw, zh)
        if fx:
            L.append(f"[c0]crop={zw}:{zh}:{zx}:{zy}[cf0]")
            L.append(fx.rstrip(";"))
            L.append(f"[cf1]scale={pw}:{hw}:force_original_aspect_ratio=increase:"
                     f"flags=bilinear,crop={pw}:{hw}[cm]")
        else:
            L.append(f"[c0]crop={zw}:{zh}:{zx}:{zy},scale={pw}:{hw}:force_original_aspect_ratio=increase:"
                     f"flags=bilinear,crop={pw}:{hw}[cm]")
    else:
        ptw = max(2, int(round(pw * tw / 1080)))
        fx = cam_fx_seg("cf0", "cf1", cw, ch)
        if fx:
            L.append(f"[c0]crop={cw}:{ch}:{x}:{y}[cf0]")
            L.append(fx.rstrip(";"))
            ini_cam = "[cf1]split=2[ca][cb];"
        else:
            ini_cam = f"[c0]crop={cw}:{ch}:{x}:{y},split=2[ca][cb];"
        L.append(ini_cam +
                 f"[ca]scale={pw}:{hw}:force_original_aspect_ratio=increase:flags=bilinear,crop={pw}:{hw},"
                 f"boxblur=10:2,eq=brightness=-0.08[cc];"
                 f"[cb]scale={ptw}:{hw}:flags=bilinear[cd];"
                 f"[cc][cd]overlay=(W-w)/2:(H-h)/2[cm]")
    if topo <= 0:
        L.append("[cm][g]vstack=inputs=2,format=rgb24[o]")
    elif topo >= hg:
        L.append("[g][cm]vstack=inputs=2,format=rgb24[o]")
    else:
        L.append(f"[g]split=2[g1][g2];[g1]crop={pw}:{topo}:0:0[ga];[g2]crop={pw}:{hg - topo}:0:{topo}[gb];"
                 f"[ga][cm][gb]vstack=inputs=3,format=rgb24[o]")
    return ";".join(L)


def p916_png(arquivo, t, webcam, pw, ph, completo=False):
    """Quadro real do Short na escala da prévia: (png_do_jogo, png_da_webcam|None, altura_da_webcam).
    Usa a mesma geometria do export (webcam com no máx. 840/1920 da altura)."""
    hw = 0
    if webcam:
        x, y, cw, ch = webcam
        _tw, _th, _hw = cam_layout(cw, ch)
        hw = max(2, int(round(ph * _hw / 1920 / 2)) * 2)
    hg = max(ph - hw, 2)
    completo = _modo_tela(completo)
    if completo != "preencher":
        jogo = _png_fc(arquivo, t, "[0:v]" + "null[f0];" + fit_tela("f0", "o", pw, hg, completo, "bilinear", "10:2").rstrip(";"))
    else:
        jogo = _png_vf(arquivo, t, f"scale={pw}:{hg}:force_original_aspect_ratio=increase,crop={pw}:{hg}")
    cam = None
    if webcam:
        if _tw >= 1080:
            zx, zy, zw, zh = cam_zoom_rect(x, y, cw, ch)
            fx = cam_fx_seg("pf0", "pf1", zw, zh)
            if fx:
                cam = _png_fc(arquivo, t,
                              f"[0:v]crop={zw}:{zh}:{zx}:{zy}[pf0];{fx}"
                              f"[pf1]scale={pw}:{hw}:force_original_aspect_ratio=increase:flags=lanczos,"
                              f"crop={pw}:{hw},unsharp=5:5:0.7:5:5:0.0[o]")
            else:
                cam = _png_vf(arquivo, t, f"crop={zw}:{zh}:{zx}:{zy},scale={pw}:{hw}:"
                                          f"force_original_aspect_ratio=increase:flags=lanczos,crop={pw}:{hw},"
                                          f"unsharp=5:5:0.7:5:5:0.0")
        else:
            ptw = max(2, int(round(pw * _tw / 1080)))
            fx = cam_fx_seg("pf0", "pf1", cw, ch)
            ini_fc = (f"[0:v]crop={cw}:{ch}:{x}:{y}[pf0];{fx}[pf1]split=2[a][b];" if fx
                      else f"[0:v]crop={cw}:{ch}:{x}:{y},split=2[a][b];")
            fc = (ini_fc +
                  f"[a]scale={pw}:{hw}:force_original_aspect_ratio=increase:flags=bilinear,crop={pw}:{hw},"
                  f"boxblur=10:2,eq=brightness=-0.08[c];"
                  f"[b]scale={ptw}:{hw}:flags=lanczos,unsharp=5:5:0.7:5:5:0.0[d];"
                  f"[c][d]overlay=(W-w)/2:(H-h)/2[o]")
            pr = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arquivo,
                                 "-frames:v", "1", "-an", "-filter_complex", fc, "-map", "[o]",
                                 "-f", "image2pipe", "-vcodec", "png", "-"],
                                capture_output=True, creationflags=FLAGS)
            cam = pr.stdout if pr.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None
    if not jogo or (webcam and not cam):
        raise RuntimeError("O ffmpeg não gerou o quadro da prévia 9:16.")
    return jogo, cam, hw


def thumb_png(arquivo, t=1.0, w=160, h=90):
    """Miniatura rápida do vídeo (PNG) para a biblioteca de mídia."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", arquivo,
         "-frames:v", "1", "-an",
         "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0a0a0b",
         "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True, creationflags=FLAGS)
    return p.stdout if p.stdout and p.stdout[:8] == b"\x89PNG\r\n\x1a\n" else None


def montar_relatorio(arquivo, silencios, total, limiar, minimo):
    n = len(silencios)
    duracoes = [b - a for a, b in silencios]
    soma = sum(duracoes)
    linhas = [
        "RELATÓRIO DE SILÊNCIOS",
        "=" * 50,
        f"Arquivo: {os.path.basename(arquivo)}",
        f"Duração do vídeo: {tempo(total)}",
        f"Limiar usado: {limiar} dB | Silêncio mínimo: {minimo} s",
        "",
        f"Silêncios encontrados: {n}",
    ]
    if n:
        linhas += [
            f"Tempo total em silêncio: {tempo(soma)} ({soma / total * 100:.1f}% do vídeo)",
            f"Maior silêncio: {max(duracoes):.2f} s",
            f"Menor silêncio: {min(duracoes):.2f} s",
            f"Média: {soma / n:.2f} s",
            "",
            "LISTA COMPLETA",
            "-" * 50,
        ]
        for i, (a, b) in enumerate(silencios, 1):
            linhas.append(f"#{i:<4} {tempo(a)} -> {tempo(b)}   ({b - a:.2f} s)")
    return "\n".join(linhas)


# ---------------------------------------------------------------- remoção e mistura de áudio
def trechos_com_som(silencios, total, margem):
    cortes = []
    for ini, fim in silencios:
        a, b = ini + margem, fim - margem
        if b - a > 0.05:
            cortes.append((a, b))
    trechos, cursor = [], 0.0
    for a, b in cortes:
        if a - cursor > 0.05:
            trechos.append((cursor, a))
        cursor = b
    if total - cursor > 0.05:
        trechos.append((cursor, total))
    return trechos, len(cortes)


RESOLUCOES = [
    ("Original", None, "Mantém o tamanho do vídeo"),
    ("720p", 720, "HD"),
    ("1080p", 1080, "Full HD"),
    ("2K", 1440, "QHD · 1440p"),
    ("4K", 2160, "UHD · 2160p"),
]

FORMATOS = [
    ("MP4", "mp4", "Mais compatível"),
    ("MOV", "mov", "Apple / editores"),
    ("MKV", "mkv", "Aceita de tudo"),
    ("WebM", "webm", "Web (mais lento)"),
]


CODECS_VIDEO = [("H.264", "h264", "Compatível com tudo"),
                ("H.265", "hevc", "Arquivo bem menor"),
                ("AV1", "av1", "Menor ainda · mais lento")]
_NVENC = {"h264": "h264_nvenc", "hevc": "hevc_nvenc", "av1": "av1_nvenc"}
_CACHE_FF = {}


def _saida_ffmpeg(*args):
    """Saída de 'ffmpeg -hide_banner <args>' (guardada: roda uma vez por consulta)."""
    if args not in _CACHE_FF:
        try:
            r = rodar(["ffmpeg", "-hide_banner", *args])
            _CACHE_FF[args] = (r.stdout or "") + (r.stderr or "")
        except Exception:
            _CACHE_FF[args] = ""
    return _CACHE_FF[args]


def encoder_existe(nome):
    """O ffmpeg instalado tem esse encoder compilado? (libx265, libsvtav1, ...)"""
    return re.search(r"\s" + re.escape(nome) + r"\s", _saida_ffmpeg("-encoders")) is not None


def gpu_encoder_ok(nome):
    """O encoder NVENC existe E funciona de verdade neste PC (testa codificando 1 quadro).
    Só 'existir no ffmpeg' não basta: sem placa NVIDIA / driver, ele falha na hora de usar."""
    chave = ("probe", nome)
    if chave not in _CACHE_FF:
        ok = False
        if encoder_existe(nome):
            try:
                r = rodar(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.2",
                           "-frames:v", "2", "-c:v", nome, "-f", "null", "-"])
                ok = r.returncode == 0
            except Exception:
                ok = False
        _CACHE_FF[chave] = ok
    return _CACHE_FF[chave]


def nvenc_disponivel(codec="h264"):
    """Há GPU NVIDIA utilizável para codificar nesse codec (h264 / hevc / av1)?"""
    return gpu_encoder_ok(_NVENC.get(codec, "h264_nvenc"))


def cuda_decode_ok():
    """Decodificação por GPU (NVDEC/CUDA) disponível? Alivia a CPU com vídeos 1440p/4K."""
    return nvenc_disponivel("h264") and "cuda" in _saida_ffmpeg("-hwaccels")


def _args_taxa(kbps):
    """Taxa de bits do vídeo (kbps) com um teto 25% acima e buffer de 2 s, para o tamanho ficar previsível."""
    k = max(int(kbps), 100)
    return ["-b:v", f"{k}k", "-maxrate", f"{int(k * 1.25)}k", "-bufsize", f"{k * 2}k"]


def args_codec(formato, usar_gpu=False, codec="h264", kbps=0):
    """Argumentos de codificação. `codec`: 'h264' | 'hevc' | 'av1'. Se o encoder pedido não existir
    neste ffmpeg, cai para H.264 (sempre existe). `kbps` > 0 = taxa de bits fixa (kbps);
    0 = automático (qualidade constante, CRF/CQ)."""
    taxa = _args_taxa(kbps) if kbps and kbps > 0 else None
    if formato == "mov" and codec == "av1":
        codec = "hevc"                       # MOV não guarda AV1 direito
    if formato == "webm":
        if codec == "av1" and encoder_existe("libsvtav1"):
            return ["-c:v", "libsvtav1", "-preset", "8", *(taxa or ["-crf", "32"]), "-pix_fmt", "yuv420p",
                    "-c:a", "libopus", "-b:a", "160k"]
        return ["-c:v", "libvpx-vp9", *(taxa or ["-b:v", "0", "-crf", "32"]), "-row-mt", "1",
                "-deadline", "good", "-cpu-used", "5", "-c:a", "libopus", "-b:a", "160k"]
    audio = ["-c:a", "aac", "-b:a", "192k"]
    extra = ["-movflags", "+faststart"] if formato in ("mp4", "mov") else []
    tag = ["-tag:v", "hvc1"] if (codec == "hevc" and formato in ("mp4", "mov")) else []
    if codec == "hevc" and not (encoder_existe("libx265") or encoder_existe("hevc_nvenc")):
        codec = "h264"
    if codec == "av1" and not any(encoder_existe(e) for e in ("libsvtav1", "libaom-av1", "av1_nvenc")):
        codec = "h264"
    if usar_gpu and nvenc_disponivel(codec):
        if taxa:
            qual = ["-rc", "vbr", *taxa]
        else:
            cq = {"h264": "21", "hevc": "24", "av1": "30"}[codec]
            qual = ([] if codec == "h264" else ["-rc", "vbr", "-b:v", "0"]) + ["-cq", cq]
        return ["-c:v", _NVENC[codec], "-preset", "p4", *qual, "-pix_fmt", "yuv420p",
                *tag, *audio, *extra]
    if codec == "hevc" and encoder_existe("libx265"):
        return ["-c:v", "libx265", "-preset", "veryfast", *(taxa or ["-crf", "24"]), "-pix_fmt", "yuv420p",
                "-x265-params", "log-level=error", *tag, *audio, *extra]
    if codec == "av1" and encoder_existe("libsvtav1"):
        return ["-c:v", "libsvtav1", "-preset", "8", *(taxa or ["-crf", "32"]), "-pix_fmt", "yuv420p",
                *audio, *extra]
    if codec == "av1" and encoder_existe("libaom-av1"):
        return ["-c:v", "libaom-av1", "-cpu-used", "6", "-row-mt", "1", *(taxa or ["-crf", "32", "-b:v", "0"]),
                "-pix_fmt", "yuv420p", *audio, *extra]
    return ["-c:v", "libx264", "-preset", "veryfast", *(taxa or ["-crf", "20"]), "-pix_fmt", "yuv420p",
            *audio, *extra]


def filtro_escala(altura):
    return (f"scale=w='if(gt(iw,ih),-2,{altura})':h='if(gt(iw,ih),{altura},-2)'"
            f":flags=lanczos,setsar=1")


def extrair_audio_arquivo(arquivo, saida, trechos=None, cancel_event=None, proc_holder=None):
    """Extrai o áudio de um vídeo para MP3 ou WAV.
    `trechos`: lista opcional de (ini, fim) — concatena só esses pedaços (cortes mantidos).
    Retorna (ok, erro)."""
    ext = os.path.splitext(saida)[1].lower()
    if ext == ".wav":
        codec = ["-c:a", "pcm_s16le"]
    else:
        codec = ["-c:a", "libmp3lame", "-b:a", "192k"]
    if not trechos:
        cmd = ["ffmpeg", "-y", "-nostats", "-progress", "pipe:1",
               "-i", arquivo, "-vn", *codec, saida]
        return _ffmpeg_rodar_cmd(cmd, cancel_event, proc_holder,
                                 duracao_hint=duracao_video(arquivo))
    # só trechos mantidos: atrim + concat
    linhas, tags = [], []
    for i, (a, b) in enumerate(trechos):
        linhas.append(
            f"[0:a]atrim=start={a:.5f}:end={b:.5f},asetpts=PTS-STARTPTS[a{i}];")
        tags.append(f"[a{i}]")
    filtro = "\n".join(linhas) + "".join(tags) + f"concat=n={len(trechos)}:v=0:a=1[outa]"
    dur = sum(max(b - a, 0.0) for a, b in trechos) or 1.0
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(filtro)
        script = f.name
    try:
        cmd = ["ffmpeg", "-y", "-nostats", "-progress", "pipe:1",
               "-i", arquivo, "-filter_complex_script", script,
               "-map", "[outa]", *codec, saida]
        ok, erro = _ffmpeg_rodar_cmd(cmd, cancel_event, proc_holder, duracao_hint=dur)
        if not ok and "filter_complex_script" in (erro or "").lower():
            cmd = ["ffmpeg", "-y", "-nostats", "-progress", "pipe:1",
                   "-i", arquivo, "-filter_complex", filtro,
                   "-map", "[outa]", *codec, saida]
            ok, erro = _ffmpeg_rodar_cmd(cmd, cancel_event, proc_holder, duracao_hint=dur)
        return ok, erro
    finally:
        try:
            os.remove(script)
        except OSError:
            pass


def _ffmpeg_rodar_cmd(cmd, cancel_event=None, proc_holder=None, duracao_hint=1.0):
    """Roda um comando ffmpeg com progresso e cancelamento. Retorna (ok, erro)."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace",
                         creationflags=FLAGS)
    if proc_holder is not None:
        proc_holder[0] = p
    ultimas = []
    cancelado = False
    try:
        for linha in p.stdout:
            if cancel_event is not None and cancel_event.is_set():
                cancelado = True
                try:
                    p.kill()
                except Exception:
                    pass
                break
            if not re.match(r"^(frame|fps|stream_\d+|bitrate|total_size|out_time|out_time_us|"
                            r"out_time_ms|dup_frames|drop_frames|speed|progress)=", linha):
                ultimas = (ultimas + [linha])[-30:]
        try:
            p.wait(timeout=3)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass
    finally:
        if proc_holder is not None:
            proc_holder[0] = None
    if cancelado:
        return False, "CANCELADO"
    if p.returncode != 0:
        erro = "".join(ultimas)
        log.error("ffmpeg (extrair áudio) falhou:\n%s", erro[-1200:])
        return False, erro[-1200:]
    return True, ""


def _tempo_saida(t, trechos):
    """Converte tempo no arquivo original → tempo no vídeo exportado (após cortes)."""
    out = 0.0
    for a, b in trechos:
        if t <= a:
            return out
        if t >= b:
            out += b - a
            continue
        return out + (t - a)
    return out


def _tempo_saida_ext(t, trechos, total_orig=0.0):
    """Como _tempo_saida, mas para tempos DEPOIS do fim do vídeo (música/áudio mais longos que ele):
    continua contando para além do fim do vídeo exportado (usado quando o vídeo é ESTENDIDO)."""
    out = _tempo_saida(t, trechos)
    if not trechos:
        return out
    ref = max(float(total_orig or 0.0), max(b for _, b in trechos))
    if t > ref:
        return sum(b - a for a, b in trechos) + (t - ref)
    return out


def _lista_audios_x(audio2):
    return [audio2] if isinstance(audio2, dict) else [x for x in (audio2 or []) if x]


def _extra_extensao(trechos, musica, musica_ini, musica_fim, total_orig, audio2):
    """Segundos que faltam para o vídeo exportado cobrir a música e os áudios extras (0 = nada a estender)."""
    if not trechos:
        return 0.0
    out_video = sum(b - a for a, b in trechos)
    fins = []
    if musica and (musica_fim is not None or total_orig):
        m_fim = musica_fim if musica_fim is not None else total_orig
        fins.append(_tempo_saida_ext(m_fim, trechos, total_orig))
    for ax in _lista_audios_x(audio2):
        a_ini = float(ax.get("ini", 0.0))
        a_off = max(float(ax.get("off", 0.0)), 0.0)
        a_fim = ax.get("fim")
        a_fim = float(a_fim) if a_fim is not None else a_ini + max(float(ax.get("dur", 0.0)) - a_off, 0.1)
        if a_ini < 0:
            a_ini = 0.0
        fins.append(_tempo_saida_ext(a_ini, trechos, total_orig) + max(a_fim - a_ini, 0.05))
    return max(0.0, max(fins) - out_video) if fins else 0.0


def _expr_select(janelas):
    """Expressão do 'select' como árvore binária (if/lt): custo ~log2(N) por quadro em vez de N.
    Com milhares de cortes a versão 'a+b+c+...' deixava a exportação MUITO lenta."""
    if len(janelas) <= 4:
        return "+".join(f"gte(t,{a:.5f})*lt(t,{b:.5f})" for a, b in janelas)
    m = len(janelas) // 2
    return (f"if(lt(t,{janelas[m][0]:.5f}),{_expr_select(janelas[:m])},"
            f"{_expr_select(janelas[m:])})")


def _expr_shift(janelas):
    """Expressão do 'setpts' que desloca cada quadro pelo tempo cortado ANTES dele.
    Mantém o tempo real de cada quadro (vale também p/ vídeo de taxa variável), então o vídeo
    fica exatamente com a mesma duração e posição do áudio. (N/FRAME_RATE assumia taxa fixa e
    deixava o vídeo mais curto que o áudio => áudio atrasado e piorando ao longo do vídeo.)"""
    desl, acum = [], 0.0
    for ja, jb in janelas:
        desl.append(ja - acum)
        acum += jb - ja

    def arvore(lo, hi):
        if lo == hi:
            return f"{desl[lo]:.5f}"
        m = (lo + hi + 1) // 2
        return f"if(lt(T,{janelas[m][0]:.5f}),{arvore(lo, m - 1)},{arvore(m, hi)})"
    return arvore(0, len(janelas) - 1)


def _janelas_quadro(trechos, fps):
    """Alinha cada corte à grade de quadros (1/4 de quadro de folga: o ffmpeg arredonda o 'trim' para
    a base de tempo do vídeo — com 1/2 quadro caía num empate e alguns cortes ganhavam 1 quadro a mais).
    Vídeo (select) e áudio (atrim) usam EXATAMENTE essas janelas => mesma duração, sem drift."""
    out = []
    for a, b in trechos:
        na, nb = math.ceil(a * fps - 1e-6), math.ceil(b * fps - 1e-6)
        if nb <= na:
            nb = na + 1
        out.append((max((na - 0.25) / fps, 0.0), (nb - 0.25) / fps))
    return out


def filtro_zoom(modo, i, dur, intensidade, anim, larg, alt):
    """Trecho de filtro do ffmpeg com o efeito do corte nº `i` (dura `dur` s).
    O tempo `t` começa em 0 no início de cada corte (vem depois do setpts).
    Sempre devolve a imagem em larg x alt, para os cortes poderem ser concatenados."""
    p = min(max(float(intensidade), 0.0), 0.5)
    if modo == "Aleatório":
        modo = random.Random(i * 7919 + 13).choice(("Pulso", "Zoom in", "Zoom out", "Punch-in", "Impacto"))
    elif modo == "Vai e volta":
        modo = "Zoom in" if i % 2 == 0 else "Zoom out"
    a = max(min(float(anim), dur), 0.1)
    d = max(dur, 0.1)
    s = f"min(max(t/{a:.4f},0),1)"                # progresso 0..1 da animação (duração do zoom)
    sd = f"min(max(t/{d:.4f},0),1)"               # progresso 0..1 do corte inteiro
    suave = f"({s})*({s})*(3-2*({s}))"             # curva suave (ease in-out)
    fim = f"crop={larg}:{alt},setsar=1"

    def escala(z, fixo=False):
        return (f"scale=w='trunc(iw*({z})/2)*2':h='trunc(ih*({z})/2)*2':"
                f"eval={'init' if fixo else 'frame'}:flags=bicubic,")

    if modo in ("Pulso", "Pulso + Flash"):
        f = escala(f"1+{p:.4f}*sin(PI*{s})") + fim
        if modo == "Pulso + Flash":   # clarão que some rápido no começo do corte
            f += ",eq=brightness='0.30*exp(-9*t)':eval=frame"
        return f
    if modo == "Respirar":
        return escala(f"1+{p:.4f}*sin(PI*{sd})") + fim
    if modo == "Zoom in":
        return escala(f"1+{p:.4f}*({suave})") + fim
    if modo == "Zoom out":
        return escala(f"1+{p:.4f}*(1-({suave}))") + fim
    if modo == "Impacto":          # começa no pico e quica até assentar em 1
        return escala(f"1+{p:.4f}*exp(-4*{s})*(0.5+0.5*cos(3*PI*{s}))") + fim
    if modo == "Push lento":       # linear, durante o corte todo
        return escala(f"1+{p:.4f}*{sd}") + fim
    if modo == "Punch-in" and i % 2 == 1:
        return escala(f"{1 + p:.4f}", fixo=True) + fim
    if modo == "Tremor":           # zoom fixo + deslocamento que vai se apagando
        amp_x, amp_y = larg * p / 2 * 0.5, alt * p / 2 * 0.5
        return (escala(f"{1 + p:.4f}", fixo=True)
                + f"crop={larg}:{alt}:x='(iw-ow)/2+{amp_x:.2f}*(1-{s})*sin(t*55)'"
                  f":y='(ih-oh)/2+{amp_y:.2f}*(1-{s})*sin(t*67+1)',setsar=1")
    if modo == "Deslize":          # zoom fixo e a câmera anda de um lado ao outro
        pos = sd if i % 2 == 0 else f"(1-{sd})"
        return (escala(f"{1 + p * 1.5:.4f}", fixo=True)
                + f"crop={larg}:{alt}:x='(iw-ow)*{pos}':y='(ih-oh)/2',setsar=1")
    return fim


PREV_ZOOM_W, PREV_ZOOM_H = 160, 90    # tamanho de cada miniatura animada
PREV_ZOOM_FPS = 12
PREV_ZOOM_CORTES = 4                  # quantos cortes seguidos a demonstração mostra
PREV_ZOOM_DUR_CORTE = 1.5             # segundos de cada corte na demonstração


def _quadros_ppm(buf):
    """Separa a saída 'image2pipe ppm' do ffmpeg em quadros (cabeçalho + pixels)."""
    quadros, i, n = [], 0, len(buf)
    while i + 2 < n and buf[i:i + 2] == b"P6":
        j = i
        for _ in range(3):                      # P6 / largura altura / 255
            j = buf.index(b"\n", j) + 1
        larg, alt = (int(x) for x in buf[i:j].split()[1:3])
        fim = j + larg * alt * 3
        if fim > n:
            break
        quadros.append(buf[i:fim])
        i = fim
    return quadros


def previa_zoom_quadros(arquivo, t0, modo, intensidade, anim):
    """Mini-animação do efeito `modo` usando o vídeo real a partir de `t0`.
    Mostra PREV_ZOOM_CORTES cortes seguidos, com o mesmo filtro da exportação.
    Retorna a lista de quadros PPM."""
    w, h, n = PREV_ZOOM_W, PREV_ZOOM_H, PREV_ZOOM_CORTES
    c = PREV_ZOOM_DUR_CORTE
    partes = [f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,"
              f"fps={PREV_ZOOM_FPS},split={n}" + "".join(f"[s{k}]" for k in range(n)) + ";"]
    for k in range(n):
        zf = filtro_zoom(modo, k, c, intensidade, anim, w, h)
        partes.append(f"[s{k}]trim=start={k * c:.3f}:end={(k + 1) * c:.3f},"
                      f"setpts=PTS-STARTPTS,{zf}[v{k}];")
    partes.append("".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[o]")
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t0, 0):.3f}", "-t", f"{n * c + 0.5:.3f}",
                        "-i", arquivo, "-an", "-filter_complex", "".join(partes), "-map", "[o]",
                        "-f", "image2pipe", "-vcodec", "ppm", "-"],
                       capture_output=True, creationflags=FLAGS)
    quadros = _quadros_ppm(r.stdout)
    if not quadros:
        raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-400:] or "ffmpeg sem saída")
    return quadros


def montar_filtro(trechos, altura=None, musica=None, vol_musica=0.15, vol_voz=1.0,
                  musica_ini=0.0, musica_fim=None, total_orig=0.0, vertical=False, webcam=None,
                  legenda_ass=None, normalizar_voz=False, auto_ducking=False, webcam_y=0.0,
                  zoom=None, webcam_fulls=None, fps=None, audio2=None, tela_completa=False, estender=False):
    """`audio2`: faixa de áudio extra {arquivo, ini, fim, off, dur, vol} (entrada logo após a música).
    `zoom`: {modo,intensidade,anim,w,h}. `webcam_fulls`: trechos só com webcam em tela cheia.
    `fps`: fps do vídeo; habilita o modo rápido (select) quando há muitos cortes e nenhum zoom."""
    zoom_on = bool(zoom and zoom.get("modo") not in (None, "Nenhum"))
    fulls = list(webcam_fulls or [])

    def _is_full(a, b):
        if not fulls or not webcam:
            return False
        mid = (a + b) / 2.0
        for fa, fb in fulls:
            if fa <= mid <= fb:
                return True
        ov = sum(max(0.0, min(b, fb) - max(a, fa)) for fa, fb in fulls)
        return ov > (b - a) * 0.45

    tem_full = bool(webcam and fulls and any(_is_full(a, b) for a, b in trechos))
    cam_sep = bool(zoom_on and vertical and webcam and not tem_full)
    # Muitos cortes sem zoom: um único 'select' no vídeo. Um 'trim' por corte faz o ffmpeg guardar
    # quadros de todos os ramos (centenas de cortes = gigabytes de RAM / exportação eterna).
    # Só vale se os cortes estão em ordem e sem sobreposição (senão a ordem mudaria).
    usar_select = bool(not tem_full and not zoom_on and fps and fps > 0
                       and len(trechos) >= SELECT_MIN_TRECHOS
                       and all(trechos[k][1] <= trechos[k + 1][0] + 1e-6
                               for k in range(len(trechos) - 1)))
    linhas, juntar, juntar_g, juntar_c, juntar_a = [], [], [], [], []
    # estender=True: o vídeo (último quadro congelado) e a voz (silêncio) são prolongados até o fim da
    # música/áudios, que ficam mais longos que o vídeo
    extra_s = _extra_extensao(trechos, musica, musica_ini, musica_fim, total_orig, audio2) if estender else 0.0
    _t_out = (lambda t: _tempo_saida_ext(t, trechos, total_orig)) if estender else (lambda t: _tempo_saida(t, trechos))
    pad_voz = f",apad=pad_dur={extra_s:.3f}" if extra_s > 0.01 else ""

    # Caminhos com um 'trim' por corte: alinha cada corte à grade de quadros e força a quantidade
    # EXATA de quadros (fps + start_time=0 + end_frame). Sem isso, em vídeo de taxa variável o
    # vídeo de cada corte sai com duração diferente do áudio e o erro se acumula (áudio atrasado).
    quant = bool(fps and fps > 0 and not usar_select)
    trechos_j = _janelas_quadro(trechos, fps) if quant else list(trechos)
    # O vídeo inteiro vira taxa FIXA uma única vez, ANTES dos cortes. Converter corte a corte
    # (fps por trecho) clonava o 1º quadro de cada corte para trás e, em vídeo de taxa variável
    # (celular, gravador de tela, OBS), o vídeo adiantava até ~80 ms em relação ao áudio.
    if quant:
        n_ramos = max(len(trechos_j), 1)
        linhas.append(f"[0:v]fps={_fps_txt(fps)},split={n_ramos}"
                      + "".join(f"[vc{k}]" for k in range(n_ramos)) + ";")

    # A janela do vídeo é deslocada 1/4 de quadro (folga contra empate); o áudio usa a MESMA janela
    # + 1/4 de quadro, ou seja, começa exatamente no instante do 1º quadro mantido (sem adiantar o vídeo).
    meio = (0.25 / fps) if (fps and fps > 0 and (quant or usar_select)) else 0.0

    def _base_v(a, b, i=0):
        origem = f"[vc{i}]" if quant else "[0:v]"
        base = f"{origem}trim=start={a:.5f}:end={b:.5f},setpts=PTS-STARTPTS"
        if quant:
            n_q = max(int(round((b - a) * fps)), 1)
            base += (f",tpad=stop_mode=clone:stop_duration=2,"
                     f"trim=end_frame={n_q},setpts=PTS-STARTPTS")
        return base


    if tem_full:
        x, y, cw, ch = webcam
        ow = int(zoom["w"]) if zoom and zoom.get("w") else 1280
        oh = int(zoom["h"]) if zoom and zoom.get("h") else 720
        for i, (a, b) in enumerate(trechos_j):
            dur_t = max(b - a, 0.05)
            fade_d = min(0.015, dur_t * 0.25)
            st_out = max(dur_t - fade_d, 0.0)
            base_v = _base_v(a, b, i)
            zf = (filtro_zoom(zoom["modo"], i, dur_t, zoom["intensidade"], zoom["anim"],
                              zoom["w"], zoom["h"]) if zoom_on else None)
            if _is_full(a, b):
                fxs = cam_fx_seg(f"fa{i}", f"fb{i}", cw, ch)
                if fxs:
                    ini_full = f"{base_v},crop={cw}:{ch}:{x}:{y}[fa{i}];{fxs}[fb{i}]"
                else:
                    ini_full = f"{base_v},crop={cw}:{ch}:{x}:{y},"
                if vertical:
                    linhas.append(
                        ini_full +
                        f"scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                        f"crop=1080:1920,setsar=1[v{i}];")
                else:
                    linhas.append(
                        ini_full +
                        f"scale={ow}:{oh}:force_original_aspect_ratio=increase:flags=lanczos,"
                        f"crop={ow}:{oh},setsar=1[v{i}];")
            else:
                if vertical and webcam:
                    _tw, _th, hw = cam_layout(cw, ch)
                    hg = 1920 - hw
                    topo = int(round(min(max(float(webcam_y or 0.0), 0.0), 1.0) * 1920 / 2)) * 2
                    topo = max(0, min(topo, hg))
                    if zf:
                        linhas.append(f"{base_v},split=2[vg{i}][vc{i}];")
                        linhas.append(f"[vg{i}]{zf}[g{i}];")
                        sg, sc = f"g{i}", f"vc{i}"
                    else:
                        linhas.append(f"{base_v},split=2[g{i}][vc{i}];")
                        sg, sc = f"g{i}", f"vc{i}"
                    linhas.append(_linhas_cam(sc, f"cm{i}", f"w{i}", x, y, cw, ch))
                    linhas.append(fit_tela(sg, f"gj{i}", 1080, hg, tela_completa))
                    if topo <= 0:
                        linhas.append(f"[cm{i}][gj{i}]vstack=inputs=2[v{i}];")
                    elif topo >= hg:
                        linhas.append(f"[gj{i}][cm{i}]vstack=inputs=2[v{i}];")
                    else:
                        linhas.append(f"[gj{i}]split=2[ga{i}][gb{i}];")
                        linhas.append(f"[ga{i}]crop=1080:{topo}:0:0[gtop{i}];")
                        linhas.append(f"[gb{i}]crop=1080:{hg - topo}:0:{topo}[gbot{i}];")
                        linhas.append(f"[gtop{i}][cm{i}][gbot{i}]vstack=inputs=3[v{i}];")
                elif zf:
                    linhas.append(f"{base_v},{zf}[v{i}];")
                elif not vertical:
                    linhas.append(
                        f"{base_v},scale={ow}:{oh}:force_original_aspect_ratio=decrease:flags=lanczos,"
                        f"pad={ow}:{oh}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{i}];")
                else:
                    linhas.append(f"{base_v}[v{i}];")
            linhas.append(
                f"[0:a]atrim=start={a + meio:.5f}:end={b + meio:.5f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade_d:.4f},afade=t=out:st={st_out:.4f}:d={fade_d:.4f},"
                f"volume={vol_voz}[a{i}];")
            juntar.append(f"[v{i}][a{i}]")
        linhas.append("".join(juntar) + f"concat=n={len(trechos)}:v=1:a=1[basev][raw_a];")
        if vertical:
            linhas.append("[basev]null[vpre];")
        elif altura:
            linhas.append(f"[basev]{filtro_escala(altura)}[vpre];")
        else:
            linhas.append("[basev]null[vpre];")
    elif usar_select:
        janelas = _janelas_quadro(trechos, fps)
        linhas.append(f"[0:v]fps={_fps_txt(fps)},select='{_expr_select(janelas)}',"
                      f"setpts='PTS-({_expr_shift(janelas)})/TB'[basev];")
        for i, (ja, jb) in enumerate(janelas):
            d_j = max(jb - ja, 0.05)
            fade_d = min(0.015, d_j * 0.25)
            linhas.append(
                f"[0:a]atrim=start={ja + meio:.5f}:end={jb + meio:.5f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade_d:.4f},afade=t=out:st={max(d_j - fade_d, 0.0):.4f}:d={fade_d:.4f},"
                f"volume={vol_voz}[a{i}];")
            juntar_a.append(f"[a{i}]")
        linhas.append("".join(juntar_a) + f"concat=n={len(janelas)}:v=0:a=1[raw_a];")
    else:
        for i, (a, b) in enumerate(trechos_j):
            dur_t = max(b - a, 0.05)
            fade_d = min(0.015, dur_t * 0.25)
            st_out = max(dur_t - fade_d, 0.0)
            base_v = _base_v(a, b, i)
            zf = (filtro_zoom(zoom["modo"], i, dur_t, zoom["intensidade"], zoom["anim"],
                              zoom["w"], zoom["h"]) if zoom_on else None)
            if cam_sep:
                linhas.append(f"{base_v},split=2[vg{i}][vc{i}];")
                linhas.append(f"[vg{i}]{zf}[v{i}];")
                juntar_g.append(f"[v{i}]")
                juntar_c.append(f"[vc{i}]")
            elif zoom_on:
                linhas.append(f"{base_v},{zf}[v{i}];")
            else:
                linhas.append(f"{base_v}[v{i}];")
            linhas.append(
                f"[0:a]atrim=start={a + meio:.5f}:end={b + meio:.5f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fade_d:.4f},afade=t=out:st={st_out:.4f}:d={fade_d:.4f},"
                f"volume={vol_voz}[a{i}];")
            juntar.append(f"[v{i}][a{i}]")
            juntar_a.append(f"[a{i}]")
        if cam_sep:
            n = len(trechos)
            linhas.append("".join(juntar_g) + f"concat=n={n}:v=1:a=0[basev];")
            linhas.append("".join(juntar_c) + f"concat=n={n}:v=1:a=0[camsrc];")
            linhas.append("".join(juntar_a) + f"concat=n={n}:v=0:a=1[raw_a];")
        else:
            linhas.append("".join(juntar) + f"concat=n={len(trechos)}:v=1:a=1[basev][raw_a];")

    if normalizar_voz:
        linhas.append(f"[raw_a]dynaudnorm=f=150:g=15:p=0.9{pad_voz}[basea];")
    else:
        linhas.append(f"[raw_a]anull{pad_voz}[basea];")

    if musica:
        m_ini = max(musica_ini or 0.0, 0.0)
        m_fim = musica_fim if musica_fim is not None else (total_orig or 1e9)
        out_ini = _t_out(m_ini)
        out_fim = _t_out(m_fim)
        dur_m = max(out_fim - out_ini, 0.05)
        delay_ms = int(out_ini * 1000)
        linhas.append(
            f"[1:a]volume={vol_musica},atrim=duration={dur_m:.3f},asetpts=PTS-STARTPTS,"
            f"adelay={delay_ms}|{delay_ms},apad[mloop];"
        )
        if auto_ducking:
            linhas.append("[basea]asplit=2[voz_mix][voz_sc];")
            linhas.append(
                "[mloop][voz_sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=350[m_duck];"
            )
            linhas.append("[voz_mix][m_duck]amix=inputs=2:duration=first:dropout_transition=2[outa0];")
        else:
            linhas.append("[basea][mloop]amix=inputs=2:duration=first:dropout_transition=2[outa0];")
    else:
        linhas.append("[basea]anull[outa0];")

    extras = [audio2] if isinstance(audio2, dict) else [x for x in (audio2 or []) if x]
    if extras:
        # Áudios extras (Áudio 2, Áudio 3...): cada um começa no instante (já considerando os cortes) em que
        # foi colocado na timeline e toca com o tamanho que o usuário deixou (não é cortado pelos silêncios).
        nomes_x = []
        for j, ax in enumerate(extras):
            a_ini = float(ax.get("ini", 0.0))
            a_off = max(float(ax.get("off", 0.0)), 0.0)
            a_fim = ax.get("fim")
            a_fim = float(a_fim) if a_fim is not None else a_ini + max(float(ax.get("dur", 0.0)) - a_off, 0.1)
            if a_ini < 0:                   # começava antes do pedaço exportado: descarta o começo
                a_off += -a_ini
                a_ini = 0.0
            dur_a = max(a_fim - a_ini, 0.05)
            delay_a = int(max(_t_out(a_ini), 0.0) * 1000)
            idx_a = (2 if musica else 1) + j
            vol_a = min(max(float(ax.get("vol", 1.0)), 0.0), 3.0)
            linhas.append(
                f"[{idx_a}:a]atrim=start={a_off:.3f}:duration={dur_a:.3f},asetpts=PTS-STARTPTS,volume={vol_a},"
                f"aresample=48000,aformat=channel_layouts=stereo,adelay={delay_a}|{delay_a},apad[a2x{j}];")
            nomes_x.append(f"[a2x{j}]")
        # amix divide cada entrada por N: o volume=N devolve a voz/música ao nível normal
        n_mix = len(extras) + 1
        entradas_mix = "".join(nomes_x)
        linhas.append(f"[outa0]{entradas_mix}amix=inputs={n_mix}:duration=first:dropout_transition=0,"
                      f"volume={n_mix}[outa];")
    else:
        linhas.append("[outa0]anull[outa];")

    if tem_full:
        pass
    elif vertical and webcam:
        # Short 1080x1920: webcam recortada no topo + o vídeo preenchendo o resto
        x, y, cw, ch = webcam
        _tw, _th, hw = cam_layout(cw, ch)
        hg = 1920 - hw
        # posição (topo) do bloco da webcam no Short: 0 = colado no topo, máx = colado embaixo
        topo = int(round(min(max(float(webcam_y or 0.0), 0.0), 1.0) * 1920 / 2)) * 2
        topo = max(0, min(topo, hg))
        if cam_sep:     # webcam vem de uma cópia sem zoom
            src_cam, src_jogo = "camsrc", "basev"
        else:
            linhas.append("[basev]split=2[gj][cm];")
            src_cam, src_jogo = "cm", "gj"
        linhas.append(_linhas_cam(src_cam, "cmv", "wv", x, y, cw, ch))
        linhas.append(fit_tela(src_jogo, "gjv", 1080, hg, tela_completa))
        if topo <= 0:
            linhas.append("[cmv][gjv]vstack=inputs=2[vpre];")
        elif topo >= hg:
            linhas.append("[gjv][cmv]vstack=inputs=2[vpre];")
        else:
            # webcam no meio: o gameplay é dividido em duas partes ao redor dela
            linhas.append("[gjv]split=2[ga][gb];")
            linhas.append(f"[ga]crop=1080:{topo}:0:0[gtop];")
            linhas.append(f"[gb]crop=1080:{hg - topo}:0:{topo}[gbot];")
            linhas.append("[gtop][cmv][gbot]vstack=inputs=3[vpre];")
    elif vertical:  # 9:16 sem webcam: preenche 1080x1920 cortando o centro
        linhas.append(fit_tela("basev", "vpre", 1080, 1920, tela_completa))
    else:
        bv = "basev"
        if CAM_FX > 0 and CAM_FX_TUDO and not vertical and _FX_DIMS:
            fxs = cam_fx_seg("basev", "basefx", int(_FX_DIMS[0]), int(_FX_DIMS[1]), volta=True)
            if fxs:
                linhas.append(fxs)
                bv = "basefx"
        if altura:
            linhas.append(f"[{bv}]{filtro_escala(altura)}[vpre];")
        else:
            linhas.append(f"[{bv}]null[vpre];")

    fonte_v = "vpre"
    if extra_s > 0.01:          # congela o último quadro pelo tempo que falta
        linhas.append(f"[vpre]tpad=stop_mode=clone:stop_duration={extra_s:.3f}[vpre_e];")
        fonte_v = "vpre_e"
    if vertical:        # imagens do Short (ficam abaixo do título/legenda)
        for k, im in enumerate(list(SHORTS_IMAGENS)):
            arq_i = im.get("arq") or ""
            if not os.path.isfile(arq_i) or "'" in arq_i:
                continue
            w_i = max(int(round(float(im.get("w", 0.4)) * 1080 / 2)) * 2, 2)
            x_i = int(round(float(im.get("x", 0.0)) * 1080))
            y_i = int(round(float(im.get("y", 0.0)) * 1920))
            op_i = min(max(float(im.get("op", 1.0)), 0.05), 1.0)
            esc_i = arq_i.replace("\\", "/").replace(":", "\\:")
            mix = f",colorchannelmixer=aa={op_i:.2f}" if op_i < 0.99 else ""
            linhas.append(f"movie='{esc_i}',scale={w_i}:-2,format=rgba{mix}[simg{k}];")
            linhas.append(f"[{fonte_v}][simg{k}]overlay={x_i}:{y_i}[vimg{k}];")
            fonte_v = f"vimg{k}"
    if legenda_ass:
        caminho_esc = legenda_ass.replace("\\", "/").replace(":", "\\:")
        linhas.append(f"[{fonte_v}]subtitles='{caminho_esc}'{fontsdir_filtro()}[outv]")
    else:
        linhas.append(f"[{fonte_v}]null[outv]")

    return "\n".join(linhas)


def _ffmpeg_com_filtro(entradas, filtro, saida_args, duracao, progresso, cancel_event=None,
                       proc_holder=None, filtro_via_vf=False):
    """Roda o ffmpeg com um filter_complex grande (via arquivo) e devolve (ok, erro).
    Se cancel_event estiver setado, interrompe o processo e retorna (False, 'CANCELADO').
    `filtro_via_vf=True`: o filtro já está em saida_args (-vf ...), sem filter_complex."""
    script = None
    if filtro_via_vf or not filtro:
        tentativas = [(None, None)]  # uma só: entradas + saida_args (já com -vf se houver)
    else:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(filtro)
            script = f.name
        tentativas = [
            ("-filter_complex_script", script),
            ("-/filter_complex", script),
            ("-filter_complex", filtro),
        ]
    ok, erro = False, ""
    cancelado = False
    try:
        for opcao, valor in tentativas:
            if cancel_event is not None and cancel_event.is_set():
                cancelado = True
                break
            if opcao is None:
                cmd = ["ffmpeg", "-y", "-nostats", "-progress", "pipe:1", *entradas, *saida_args]
            else:
                cmd = ["ffmpeg", "-y", "-nostats", "-progress", "pipe:1", *entradas,
                       opcao, valor, *saida_args]
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace",
                                 creationflags=FLAGS)
            if proc_holder is not None:
                proc_holder[0] = p
            ultimas = []
            for linha in p.stdout:
                if cancel_event is not None and cancel_event.is_set():
                    cancelado = True
                    try:
                        p.kill()
                    except Exception:
                        pass
                    break
                m = re.match(r"out_time_(?:us|ms)=(\d+)", linha)
                if m:
                    progresso(min(int(m.group(1)) / 1e6 / max(duracao, 0.1), 1.0))
                elif re.match(r"^(frame|fps|stream_\d+_\d+_q|bitrate|total_size|out_time|out_time_us|"
                              r"out_time_ms|dup_frames|drop_frames|speed|progress)=", linha):
                    continue
                else:
                    ultimas = (ultimas + [linha])[-40:]
            try:
                p.wait(timeout=3)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
            if proc_holder is not None:
                proc_holder[0] = None
            if cancelado:
                break
            if p.returncode == 0:
                ok = True
                break
            erro = "".join(ultimas)
            texto = erro.lower()
            if not ("unrecognized option" in texto or "option not found" in texto
                    or "failed to set value" in texto or "error splitting the argument list" in texto):
                break
    finally:
        if proc_holder is not None:
            proc_holder[0] = None
        if script:
            try:
                os.remove(script)
            except OSError:
                pass
    if cancelado:
        return False, "CANCELADO"
    if not ok:
        log.error("ffmpeg falhou:\n%s\n--- filtro ---\n%s", erro[-1500:],
                  (filtro or "(vf)")[:4000])
    return ok, erro[-1500:]


def _gravar_legenda_em_video(entrada, saida, legenda_ass, formato, usar_gpu, codec, kbps,
                             progresso, cancel_event=None, proc_holder=None, duracao=None):
    """2º passo: grava o .ass no vídeo JÁ cortado, copiando o áudio sem reprocessar.
    Assim o áudio não atrasa — o filtro de legenda só mexe no vídeo.
    CPU only: o filtro 'subtitles' roda na CPU; reencode de vídeo + -c:a copy."""
    caminho_esc = legenda_ass.replace("\\", "/").replace(":", "\\:")
    vf = f"subtitles='{caminho_esc}'{fontsdir_filtro()}"
    # Sem GPU no 2º passo (filtro de legenda é CPU). Áudio só copiado → zero atraso.
    codec_args = args_codec(formato, False, codec, kbps)
    codec_v = []
    i = 0
    while i < len(codec_args):
        a = codec_args[i]
        if a in ("-c:a", "-b:a", "-ac", "-ar", "-aac_coder"):
            i += 2
            continue
        if a.startswith("-b:a") or a.startswith("-c:a"):
            i += 1
            continue
        codec_v.append(a)
        i += 1
    saida_args = ["-vf", vf, "-map", "0:v:0", "-map", "0:a:0?", *codec_v, "-c:a", "copy",
                  "-shortest", saida]
    entradas = ["-i", entrada]
    dur = duracao if duracao and duracao > 0 else max(duracao_video(entrada) or 1.0, 0.1)

    def prog(f):
        if progresso:
            # 2º passo = 80%..100% do progresso total
            progresso(0.80 + 0.20 * min(max(f, 0.0), 1.0))

    ok, erro = _ffmpeg_com_filtro(entradas, None, saida_args, dur, prog, cancel_event,
                                 proc_holder, filtro_via_vf=True)
    if not ok and erro != "CANCELADO":
        # fallback: se -c:a copy falhar (codec/container), reencode o áudio também
        codec_full = args_codec(formato, False, codec, kbps)
        saida_args2 = ["-vf", vf, "-map", "0:v:0", "-map", "0:a:0?", *codec_full, "-shortest", saida]
        ok, erro = _ffmpeg_com_filtro(entradas, None, saida_args2, dur, prog, cancel_event,
                                     proc_holder, filtro_via_vf=True)
    return ok, erro


def gerar_video(arquivo, trechos, saida, duracao_final, progresso, altura=None, formato="mp4",
                musica=None, vol_musica=0.15, vol_voz=1.0, musica_ini=0.0, musica_fim=None, total_orig=0.0,
                vertical=False, webcam=None, legenda_ass=None, normalizar_voz=False, auto_ducking=False,
                usar_gpu=False, webcam_y=0.0, cancel_event=None, proc_holder=None, zoom=None,
                webcam_fulls=None, codec="h264", kbps=0, audio2=None, tela_completa=False, estender=False):
    """Publish an export only after FFmpeg has produced a complete temporary file."""
    pasta = os.path.dirname(os.path.abspath(saida))
    extensao = os.path.splitext(saida)[1] or ".mp4"
    fd, temporario = tempfile.mkstemp(prefix="silenciocut_export_", suffix=extensao, dir=pasta)
    os.close(fd)
    try:
        os.remove(temporario)
        ok, erro = _gerar_video_impl(
            arquivo, trechos, temporario, duracao_final, progresso, altura, formato,
            musica, vol_musica, vol_voz, musica_ini, musica_fim, total_orig,
            vertical, webcam, legenda_ass, normalizar_voz, auto_ducking,
            usar_gpu, webcam_y, cancel_event, proc_holder, zoom, webcam_fulls,
            codec, kbps, audio2, tela_completa, estender)
        if not ok:
            return False, erro
        os.replace(temporario, saida)
        return True, ""
    except Exception as exc:
        return False, f"Falha ao finalizar a exportação: {exc}"
    finally:
        try:
            if os.path.exists(temporario):
                os.remove(temporario)
        except OSError:
            log.warning("Não consegui remover o arquivo temporário %s", temporario, exc_info=True)


def _gerar_video_impl(arquivo, trechos, saida, duracao_final, progresso, altura=None, formato="mp4",
                musica=None, vol_musica=0.15, vol_voz=1.0, musica_ini=0.0, musica_fim=None, total_orig=0.0,
                vertical=False, webcam=None, legenda_ass=None, normalizar_voz=False, auto_ducking=False,
                usar_gpu=False, webcam_y=0.0, cancel_event=None, proc_holder=None, zoom=None,
                webcam_fulls=None, codec="h264", kbps=0, audio2=None, tela_completa=False, estender=False):
    """Exporta o vídeo cortado. Com legenda: 1º corta silêncios e sincroniza áudio/vídeo
    (sem legenda); 2º grava a legenda no resultado, copiando o áudio — evita atraso do áudio."""
    global _FX_DIMS
    zoom_on = bool(zoom and zoom.get("modo") not in (None, "Nenhum"))
    zoom_cfg, fps = None, None
    _FX_DIMS = None
    if CAM_FX > 0 and CAM_FX_TUDO and not vertical:
        _l, _a, _f = info_video(arquivo)
        _FX_DIMS = (_l, _a)
    larg, alt, fps = info_video(arquivo)     # sempre: o fps alinha vídeo e áudio em cada corte
    if zoom_on:
        zoom_cfg = {**zoom, "w": larg, "h": alt}
    elif webcam_fulls and webcam:
        zoom_cfg = {"modo": "Nenhum", "intensidade": 0, "anim": 0, "w": larg, "h": alt}

    entradas = ["-i", arquivo]
    # Só usa um pedaço do vídeo (Shorts, melhores momentos, vídeo aparado)? Então PULA direto
    # para ele (-ss na entrada) em vez de decodificar tudo desde o 0:00 só para descartar.
    # Um Short no minuto 90 deixava de decodificar 90 min de vídeo à toa.
    if trechos:
        ini = max(min(a for a, _ in trechos) - 2.0, 0.0)
        fim = max(b for _, b in trechos) + 1.0
        if ini > 1.0 or (total_orig and fim < total_orig - 1.0):
            trechos = [(a - ini, b - ini) for a, b in trechos]
            if webcam_fulls:
                webcam_fulls = [(a - ini, b - ini) for a, b in webcam_fulls]
            musica_ini = (musica_ini or 0.0) - ini
            if musica_fim is not None:
                musica_fim -= ini
            if total_orig:
                total_orig -= ini
            def _desloca_ax(ax):
                ax = dict(ax)
                ax["ini"] = ax["ini"] - ini
                if ax.get("fim") is not None:
                    ax["fim"] = ax["fim"] - ini
                return ax
            if isinstance(audio2, dict):
                audio2 = _desloca_ax(audio2)
            elif audio2:
                audio2 = [_desloca_ax(x) for x in audio2 if x]
            entradas = ["-ss", f"{ini:.3f}", "-t", f"{fim - ini:.3f}", "-i", arquivo]

    if estender:        # a exportação fica mais longa: o progresso precisa saber
        duracao_final = duracao_final + _extra_extensao(trechos, musica, musica_ini, musica_fim, total_orig, audio2)

    # 1º passo: SEMPRE sem legenda no filter_complex (corta silêncio + áudio sincronizado)
    filtro = montar_filtro(trechos, altura, musica, vol_musica, vol_voz,
                           musica_ini, musica_fim, total_orig, vertical, webcam, None,
                           normalizar_voz, auto_ducking, webcam_y, zoom_cfg, webcam_fulls, fps, audio2,
                           tela_completa, estender)
    if musica:
        entradas += ["-stream_loop", "-1", "-i", musica]
    for _ax in ([audio2] if isinstance(audio2, dict) else (audio2 or [])):
        entradas += ["-i", _ax["arquivo"]]

    temp_sem_leg = None
    destino_1 = saida
    if legenda_ass:
        # arquivo intermediário sem legenda (mesmo container do destino)
        ext = os.path.splitext(saida)[1] or ".mp4"
        fd, temp_sem_leg = tempfile.mkstemp(prefix="silenciocut_noleg_", suffix=ext)
        os.close(fd)
        destino_1 = temp_sem_leg

    def prog1(f):
        if progresso:
            # com legenda: 1º passo = 0..80%; sem legenda: 0..100%
            progresso((0.80 if legenda_ass else 1.0) * min(max(f, 0.0), 1.0))

    # GPU ligada: decodifica o vídeo de origem na placa (NVDEC) também; o retry em CPU não usa
    entradas_gpu = (["-hwaccel", "cuda"] + entradas) if (usar_gpu and cuda_decode_ok()) else entradas
    ok, erro = _ffmpeg_com_filtro(entradas_gpu, filtro,
                                  ["-map", "[outv]", "-map", "[outa]",
                                   *args_codec(formato, usar_gpu, codec, kbps), destino_1],
                                  duracao_final, prog1, cancel_event, proc_holder)
    if not ok and erro == "CANCELADO":
        if temp_sem_leg:
            try:
                os.remove(temp_sem_leg)
            except OSError:
                pass
        return ok, erro
    if not ok and usar_gpu and (formato != "webm" or codec == "av1"):
        if cancel_event is not None and cancel_event.is_set():
            if temp_sem_leg:
                try:
                    os.remove(temp_sem_leg)
                except OSError:
                    pass
            return False, "CANCELADO"
        ok, erro = _ffmpeg_com_filtro(entradas, filtro,
                                      ["-map", "[outv]", "-map", "[outa]",
                                       *args_codec(formato, False, codec, kbps), destino_1],
                                      duracao_final, prog1, cancel_event, proc_holder)
    if not ok:
        if temp_sem_leg:
            try:
                os.remove(temp_sem_leg)
            except OSError:
                pass
        return ok, erro

    # 2º passo: grava legenda no vídeo já cortado (áudio só copiado → sem atraso)
    if legenda_ass and temp_sem_leg:
        if cancel_event is not None and cancel_event.is_set():
            try:
                os.remove(temp_sem_leg)
            except OSError:
                pass
            return False, "CANCELADO"
        ok, erro = _gravar_legenda_em_video(
            temp_sem_leg, saida, legenda_ass, formato, usar_gpu, codec, kbps,
            progresso, cancel_event, proc_holder, duracao_final)
        try:
            os.remove(temp_sem_leg)
        except OSError:
            pass
        if not ok:
            return ok, erro
    return True, ""


def info_video(arquivo):
    """(largura, altura, fps) do vídeo, já considerando a rotação de celular."""
    import json
    w, h, fps, rot = 1280, 720, 30.0, 0
    try:
        r = rodar(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                   "stream=width,height,r_frame_rate,avg_frame_rate:stream_tags=rotate:stream_side_data=rotation",
                   "-of", "json", arquivo])
        st = json.loads(r.stdout)["streams"][0]
        w, h = int(st["width"]), int(st["height"])

        def _frac(txt):
            a, _, b = str(txt or "0/1").partition("/")
            try:
                return float(a) / float(b or 1)
            except (ValueError, ZeroDivisionError):
                return 0.0
        fps = _escolher_fps(_frac(st.get("r_frame_rate")), _frac(st.get("avg_frame_rate")))
        rot = int(float(st.get("tags", {}).get("rotate", 0)))
        for sd in st.get("side_data_list", []):
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
    except Exception:
        log.warning("ffprobe falhou em %s; usando 1280x720", arquivo, exc_info=True)
    if abs(rot) % 180 == 90:
        w, h = h, w
    if not 1 <= fps <= 60:
        fps = 30.0
    return max(w - w % 2, 2), max(h - h % 2, 2), fps


def _escolher_fps(r, avg):
    """Taxa fixa (CFR) em que o corte é alinhado. `r_frame_rate` em vídeo de taxa variável pode vir
    absurdo (90000, 1000...) e `avg_frame_rate` é a média real; taxa > 60 cai pela metade (120 -> 60)."""
    for v in (r, avg):
        if 5 <= v <= 240:
            fps = v
            break
    else:
        return 30.0
    while fps > 60.5:
        fps /= 2.0
    return fps


def _fps_txt(fps):
    """fps como fração exata ('30000/1001'): 29.97003 em decimal acumularia erro em vídeo longo."""
    from fractions import Fraction
    f = Fraction(float(fps)).limit_denominator(1001)
    if abs(float(f) - float(fps)) > 1e-4 * float(fps):
        f = Fraction(float(fps)).limit_denominator(100000)
    return f"{f.numerator}/{f.denominator}"


def dims_saida(arquivo, altura=None):
    """(largura, altura) do vídeo exportado, igual ao que o filtro_escala produz."""
    w, h, _fps = info_video(arquivo)
    if not altura:
        return w, h
    if w > h:
        return max(int(round(w * altura / h / 2)) * 2, 2), int(altura)
    return int(altura), max(int(round(h * altura / w / 2)) * 2, 2)


POS_LEGENDA_EXPORT = ["Embaixo", "Centro", "Em cima"]
_MARGEM_LEG = (0.07, 0.47, 0.82)   # distância da base do texto até o fundo do quadro (fração da altura)


def unir_videos(lista, saida, duracao, progresso):
    """Junta vários vídeos em um só (mesma resolução/fps do primeiro), na ordem da lista."""
    larg, alt, fps = info_video(lista[0])
    n = len(lista)
    partes, pares, entradas = [], [], []
    for i, arq in enumerate(lista):
        entradas += ["-i", arq]
        partes.append(f"[{i}:v]scale={larg}:{alt}:force_original_aspect_ratio=decrease,"
                      f"pad={larg}:{alt}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps:.3f},format=yuv420p[v{i}];")
        partes.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}];")
        pares.append(f"[v{i}][a{i}]")
    partes.append("".join(pares) + f"concat=n={n}:v=1:a=1[outv][outa]")
    saida_args = ["-map", "[outv]", "-map", "[outa]", "-c:v", "libx264", "-preset", "ultrafast",
                  "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                  "-movflags", "+faststart", saida]
    return _ffmpeg_com_filtro(entradas, "\n".join(partes), saida_args, duracao, progresso)


def unir_audios(lista, saida, duracao, progresso):
    """Junta vários áudios em um só (.m4a), na ordem da lista."""
    n = len(lista)
    partes, ids, entradas = [], [], []
    for i, arq in enumerate(lista):
        entradas += ["-i", arq]
        partes.append(f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}];")
        ids.append(f"[a{i}]")
    partes.append("".join(ids) + f"concat=n={n}:v=0:a=1[outa]")
    saida_args = ["-map", "[outa]", "-c:a", "aac", "-b:a", "256k", saida]
    return _ffmpeg_com_filtro(entradas, "\n".join(partes), saida_args, duracao, progresso)


# ---------------------------------------------------------------- widgets customizados
class Botao(tk.Label):
    ESTILOS = {
        "primary": (ACCENT, ACCENT_H, "#001417"),
        "ghost": (PANEL2, BORDA, TEXTO),
    }

    def __init__(self, master, texto, comando, estilo="ghost", padx=18, pady=8, **kw):
        self._bg, self._hv, self._fg = self.ESTILOS[estilo]
        super().__init__(master, text=texto, bg=self._bg, fg=self._fg, font=FONTE_B,
                         padx=padx, pady=pady, cursor="hand2", **kw)
        self._cmd = comando
        self.ativo = True
        self.bind("<Enter>", lambda e: self.ativo and self.config(bg=self._hv))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg if self.ativo else PANEL2))
        self.bind("<ButtonRelease-1>", self._clique)

    def _clique(self, _e):
        if self.ativo and self._cmd:
            self._cmd()

    def habilitar(self, sim):
        self.ativo = sim
        if sim:
            self.config(bg=self._bg, fg=self._fg, cursor="hand2")
        else:
            self.config(bg=PANEL2, fg=MUDO, cursor="arrow")


class Slider(tk.Canvas):
    def __init__(self, master, minimo, maximo, passo, valor, comando, bg=PANEL):
        super().__init__(master, height=22, bg=bg, highlightthickness=0, cursor="hand2")
        self.min, self.max, self.passo, self.comando = minimo, maximo, passo, comando
        self.valor = valor
        self.ativo = True
        self.ao_bloqueado = None   # chamado se o usuário clicar no slider enquanto desativado
        self.bind("<Configure>", lambda e: self.desenhar())
        self.bind("<Button-1>", self._mover)
        self.bind("<B1-Motion>", self._mover)

    def _mover(self, e):
        if not self.ativo:
            if self.ao_bloqueado and e.type == tk.EventType.ButtonPress:
                self.ao_bloqueado()
            return
        w = max(self.winfo_width(), 30)
        x = min(max(e.x, 10), w - 10)
        v = self.min + (x - 10) / (w - 20) * (self.max - self.min)
        v = round(v / self.passo) * self.passo
        self.set(v)
        self.comando(self.valor)

    def set(self, v):
        self.valor = round(min(max(v, self.min), self.max), 4)
        self.desenhar()

    def habilitar(self, sim):
        self.ativo = sim
        self.config(cursor="hand2" if sim else "arrow")
        self.desenhar()

    def desenhar(self):
        self.delete("all")
        w = self.winfo_width()
        if w < 30:
            return
        frac = (self.valor - self.min) / (self.max - self.min)
        x = 10 + frac * (w - 20)
        cor = ACCENT if self.ativo else "#4a4a50"
        self.create_line(10, 11, w - 10, 11, fill=BORDA, width=4, capstyle="round")
        self.create_line(10, 11, x, 11, fill=cor, width=4, capstyle="round")
        self.create_oval(x - 7, 4, x + 7, 18, fill=TEXTO if self.ativo else MUDO, outline="")


class Chave(tk.Canvas):
    def __init__(self, master, comando, bg=PANEL):
        super().__init__(master, width=38, height=20, bg=bg, highlightthickness=0, cursor="hand2")
        self.on = False
        self.comando = comando
        self.bind("<Button-1>", self._alternar)
        self.desenhar()

    def _alternar(self, _e):
        self.on = not self.on
        self.desenhar()
        self.comando(self.on)

    def desenhar(self):
        self.delete("all")
        cor = ACCENT if self.on else BORDA
        self.create_line(10, 10, 28, 10, fill=cor, width=18, capstyle="round")
        x = 28 if self.on else 10
        self.create_oval(x - 7, 3, x + 7, 17, fill=TEXTO if self.on else MUDO, outline="")


class Chips(tk.Frame):
    def __init__(self, master, opcoes, sel, comando=None, bg=PANEL, colunas=None):
        super().__init__(master, bg=bg)
        colunas = colunas or len(opcoes)
        self.sel, self.comando, self.itens = sel, comando, []
        for i, txt in enumerate(opcoes):
            lb = tk.Label(self, text=txt, font=(F, 9, "bold"),
                          padx=4, pady=6, cursor="hand2")
            lin, col = divmod(i, colunas)
            lb.grid(row=lin, column=col, sticky="ew", padx=(0 if col == 0 else 4, 0),
                    pady=(0 if lin == 0 else 4, 0))
            self.grid_columnconfigure(col, weight=1, uniform="ch")
            lb.bind("<Button-1>", lambda e, i=i: self._clicar(i))
            self.itens.append(lb)
        self._pintar()

    def _clicar(self, i):
        self.sel = i
        self._pintar()
        if self.comando:
            self.comando(i)

    def set(self, i):
        self.sel = i
        self._pintar()

    def get(self):
        return self.sel

    def _pintar(self):
        for k, lb in enumerate(self.itens):
            if k == self.sel:
                lb.config(bg=ACCENT, fg="#001417")
            else:
                lb.config(bg=PANEL2, fg=TEXTO)


TAXAS_KBPS = [0, 4000, 6000, 8000, 12000, 16000, 25000, 40000]   # 0 = automático (qualidade constante)


def _kbps_valido(v):
    return int(v) if isinstance(v, (int, float)) and 0 <= v <= 200000 else 0


class SeletorTaxa(tk.Frame):
    """Escolha da taxa de bits do vídeo: Auto, valores prontos (Mbps) ou um valor digitado."""

    def __init__(self, master, kbps=0, comando=None, bg=PANEL):
        super().__init__(master, bg=bg)
        self.kbps, self.comando = _kbps_valido(kbps), comando
        rotulos = ["Auto"] + [str(k // 1000) for k in TAXAS_KBPS[1:]]
        self.chips = Chips(self, rotulos, self._indice(), self._preset, bg=bg, colunas=4)
        self.chips.pack(fill="x")
        # controle deslizante: 0 = Auto, 1 a 50 Mbps (acima disso, digite no campo abaixo)
        self.slider = Slider(self, 0, 50, 1, min(self.kbps / 1000.0, 50), self._slider, bg=bg)
        self.slider.pack(fill="x", pady=(6, 0))
        lin = tk.Frame(self, bg=bg)
        lin.pack(fill="x", pady=(5, 0))
        tk.Label(lin, text="Outro (Mbps):", bg=bg, fg=TEXTO, font=FONTE_S).pack(side="left")
        self.var = tk.StringVar(value=self._texto_custom())
        self.ent = tk.Entry(lin, textvariable=self.var, width=6, bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO,
                            relief="flat", font=(F, 10), highlightthickness=1, highlightbackground=BORDA,
                            highlightcolor=ACCENT)
        self.ent.pack(side="left", padx=6, ipady=2)
        self.ent.bind("<Return>", self._digitou)
        self.ent.bind("<FocusOut>", self._digitou)
        self.lbl = tk.Label(self, text=self._descricao(), bg=bg, fg=MUDO, font=FONTE_S, anchor="w",
                            justify="left", wraplength=230)
        self.lbl.pack(fill="x", pady=(3, 0))

    def _indice(self):
        return TAXAS_KBPS.index(self.kbps) if self.kbps in TAXAS_KBPS else -1

    def _texto_custom(self):
        return "" if self.kbps in TAXAS_KBPS else f"{self.kbps / 1000:g}"

    def _descricao(self):
        return "Auto: qualidade alta constante" if not self.kbps else f"{self.kbps / 1000:g} Mbps fixo"

    def _notificar(self):
        self.lbl.config(text=self._descricao())
        if self.comando:
            self.comando(self.kbps)

    def _slider(self, v):
        self.kbps = int(round(v)) * 1000
        self.chips.set(self._indice())
        self.var.set(self._texto_custom())
        self._notificar()

    def _preset(self, i):
        self.kbps = TAXAS_KBPS[i]
        self.var.set("")
        self.slider.set(min(self.kbps / 1000.0, 50))
        self._notificar()

    def _digitou(self, _e=None):
        txt = self.var.get().strip().replace(",", ".")
        if not txt:
            self.var.set(self._texto_custom())
            return
        try:
            v = float(txt)
        except ValueError:
            self.var.set(self._texto_custom())
            return
        self.kbps = int(round(min(max(v, 0.5), 200) * 1000))
        self.chips.set(self._indice())
        self.slider.set(min(self.kbps / 1000.0, 50))
        self.var.set(self._texto_custom())
        self._notificar()

    def get(self):
        self._digitou()
        return self.kbps

    def set(self, kbps):
        self.kbps = _kbps_valido(kbps)
        self.chips.set(self._indice())
        self.slider.set(min(self.kbps / 1000.0, 50))
        self.var.set(self._texto_custom())
        self.lbl.config(text=self._descricao())


class DialogoExportar(tk.Toplevel):
    def __init__(self, master, atual=0, fmt=0, usar_gpu=False, codec=0, legenda=False, leg_pos=0, kbps=0):
        super().__init__(master, bg=PANEL)
        self.title("Exportar")
        self.resizable(True, True)
        self.minsize(560, 380)
        self.transient(master)
        self.resultado = None
        self.sel = atual
        self.caixas = []
        self.tem_nvenc = nvenc_disponivel()
        self.usar_gpu = bool(usar_gpu and self.tem_nvenc)
        codec = codec if isinstance(codec, int) and 0 <= codec < len(CODECS_VIDEO) else 0

        # === BOTÕES NO TOPO (sempre visíveis) ===
        topo_btns = tk.Frame(self, bg=PANEL)
        topo_btns.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(topo_btns, text="Exportar vídeo", bg=PANEL, fg=TEXTO,
                 font=(F, 13, "bold")).pack(side="left")
        Botao(topo_btns, "Exportar", self._ok, "primary").pack(side="right")
        Botao(topo_btns, "Cancelar", self.destroy, "ghost").pack(side="right", padx=(0, 8))

        # linha divisória
        tk.Frame(self, bg=BORDA, height=1).pack(fill="x", padx=16, pady=(0, 4))

        # === área rolável com as opções ===
        corpo = tk.Frame(self, bg=PANEL)
        corpo.pack(fill="both", expand=True)
        canvas = tk.Canvas(corpo, bg=PANEL, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(corpo, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        mid = tk.Frame(canvas, bg=PANEL)
        win = canvas.create_window((0, 0), window=mid, anchor="nw")

        def _cfg_scroll(_e=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            try:
                canvas.itemconfigure(win, width=max(canvas.winfo_width(), 1))
            except tk.TclError:
                pass

        mid.bind("<Configure>", _cfg_scroll)
        canvas.bind("<Configure>", _cfg_scroll)

        def _roda(e):
            delta = getattr(e, "delta", 0)
            if delta:
                canvas.yview_scroll(-1 if delta > 0 else 1, "units")
            elif getattr(e, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(e, "num", None) == 5:
                canvas.yview_scroll(1, "units")

        def _bind_roda(_e=None):
            canvas.bind_all("<MouseWheel>", _roda)
            canvas.bind_all("<Button-4>", _roda)
            canvas.bind_all("<Button-5>", _roda)

        def _unbind_roda(_e=None):
            try:
                canvas.unbind_all("<MouseWheel>")
                canvas.unbind_all("<Button-4>")
                canvas.unbind_all("<Button-5>")
            except tk.TclError:
                pass

        self.bind("<Map>", lambda e: _bind_roda())
        self.bind("<Destroy>", lambda e: _unbind_roda() if e.widget is self else None)
        _bind_roda()

        # --- conteúdo das opções ---
        tk.Label(mid, text="Escolha a resolução do vídeo final.", bg=PANEL, fg=MUDO,
                 font=FONTE).pack(anchor="w", padx=20, pady=(8, 0))

        grade = tk.Frame(mid, bg=PANEL)
        grade.pack(fill="x", padx=20, pady=(10, 6))
        for i, (nome, _alt, desc) in enumerate(RESOLUCOES):
            caixa = tk.Frame(grade, bg=PANEL2, highlightthickness=2, cursor="hand2",
                             highlightbackground=BORDA)
            caixa.grid(row=0, column=i, padx=(0 if i == 0 else 8, 0), sticky="nsew")
            grade.grid_columnconfigure(i, weight=1, uniform="res")
            t = tk.Label(caixa, text=nome, bg=PANEL2, fg=TEXTO, font=(F, 13, "bold"),
                         cursor="hand2")
            t.pack(padx=16, pady=(14, 0))
            d = tk.Label(caixa, text=desc, bg=PANEL2, fg=MUDO, font=FONTE_S, cursor="hand2",
                         wraplength=96, justify="center")
            d.pack(padx=8, pady=(2, 14))
            for w in (caixa, t, d):
                w.bind("<Button-1>", lambda e, i=i: self._escolher(i))
            self.caixas.append(caixa)

        tk.Label(mid, text="Formato do arquivo", bg=PANEL, fg=TEXTO, font=FONTE_B).pack(
            anchor="w", padx=20, pady=(14, 6))
        self.chips_fmt = Chips(mid, [f"{n}  ·  {d}" for n, _e, d in FORMATOS], fmt)
        self.chips_fmt.pack(fill="x", padx=20)

        tk.Label(mid, text="Codec de vídeo", bg=PANEL, fg=TEXTO, font=FONTE_B).pack(
            anchor="w", padx=20, pady=(14, 6))
        self.chips_codec = Chips(mid, [f"{n}  ·  {d}" for n, _c, d in CODECS_VIDEO], codec,
                                 self._escolheu_codec)
        self.chips_codec.pack(fill="x", padx=20)
        self.lbl_codec = tk.Label(mid, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                  justify="left", wraplength=520)
        self.lbl_codec.pack(anchor="w", padx=20, pady=(4, 0))
        self._escolheu_codec(codec)

        tk.Label(mid, text="Taxa de bits do vídeo (Mbps)", bg=PANEL, fg=TEXTO, font=FONTE_B).pack(
            anchor="w", padx=20, pady=(14, 6))
        self.sel_taxa = SeletorTaxa(mid, kbps)
        self.sel_taxa.pack(fill="x", padx=20)
        tk.Label(mid, text="Auto mantém a qualidade e deixa o tamanho variar. Um valor fixo deixa o "
                            "tamanho previsível (ex.: 8 Mbps ≈ 60 MB por minuto de vídeo).",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=520).pack(
            anchor="w", padx=20, pady=(4, 0))

        tk.Label(mid, text="Legendas", bg=PANEL, fg=TEXTO, font=FONTE_B).pack(
            anchor="w", padx=20, pady=(14, 6))
        lin_leg = tk.Frame(mid, bg=PANEL)
        lin_leg.pack(fill="x", padx=20)
        self.chave_leg = Chave(lin_leg, lambda on: None)
        self.chave_leg.on = bool(legenda)
        self.chave_leg.desenhar()
        self.chave_leg.pack(side="left", padx=(0, 8))
        tk.Label(lin_leg, text="Gerar legendas automáticas no vídeo (Whisper, offline)", bg=PANEL, fg=TEXTO,
                 font=FONTE).pack(side="left")
        self.chips_leg_pos = Chips(mid, POS_LEGENDA_EXPORT, leg_pos if leg_pos in (0, 1, 2) else 0)
        self.chips_leg_pos.pack(fill="x", padx=20, pady=(6, 0))
        tk.Label(mid, text="Fonte, cor e tamanho: Ajustes › Exportação › 💬 Estilo da legenda. "
                            "Idioma e precisão: 🌐 Idioma da transcrição (Ajustes › Exportação).",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=520).pack(
            anchor="w", padx=20, pady=(4, 0))

        tk.Label(mid, text="Renderizar com", bg=PANEL, fg=TEXTO, font=FONTE_B).pack(
            anchor="w", padx=20, pady=(14, 6))
        opcoes_render = ["CPU", "GPU NVIDIA (NVENC)" if self.tem_nvenc else "GPU (indisponível)"]
        self.chips_render = Chips(mid, opcoes_render, 1 if self.usar_gpu else 0,
                                  self._escolheu_render)
        self.chips_render.pack(fill="x", padx=20)
        if self.tem_nvenc:
            tk.Label(mid, text="GPU = mais rápido · CPU = mais compatível",
                     bg=PANEL, fg=MUDO, font=FONTE_S).pack(anchor="w", padx=20, pady=(4, 0))
        else:
            tk.Label(mid, text="Sem NVENC neste PC — a exportação usará a CPU.",
                     bg=PANEL, fg=MUDO, font=FONTE_S).pack(anchor="w", padx=20, pady=(4, 0))

        tk.Frame(mid, bg=PANEL, height=16).pack()  # espaçador final

        self._escolher(atual)
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Return>", lambda e: self._ok())
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w = min(620, sw - 40)
        h = min(max(420, 520), int(sh * 0.82))
        x = master.winfo_rootx() + max(0, (master.winfo_width() - w) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - h) // 5)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.grab_set()
        self.focus_set()
        self.wait_window()

    def _escolher(self, i):
        self.sel = i
        for k, caixa in enumerate(self.caixas):
            caixa.config(highlightbackground=ACCENT if k == i else BORDA)

    def _escolheu_codec(self, i):
        c = CODECS_VIDEO[i][1]
        disp = {"h264": True,
                "hevc": encoder_existe("libx265") or nvenc_disponivel("hevc"),
                "av1": any(encoder_existe(e) for e in ("libsvtav1", "libaom-av1")) or nvenc_disponivel("av1")}[c]
        gpu = "sim" if nvenc_disponivel(c) else "não (usará a CPU)"
        dica = {"h264": "H.264: abre em qualquer lugar (YouTube, celular, editores).",
                "hevc": "H.265: ~30-40% menor na mesma qualidade; alguns editores/players antigos não abrem.",
                "av1": "AV1: o menor arquivo, mas a CPU é bem lenta; GPU só em placas RTX série 40+. "
                       "Em MOV vira H.265."}[c]
        aviso = "" if disp else "  ⚠ Este ffmpeg não tem esse encoder: vai exportar em H.264."
        self.lbl_codec.config(text=f"{dica}  GPU para este codec: {gpu}.{aviso}")

    def _escolheu_render(self, i):
        if i == 1 and not self.tem_nvenc:
            self.chips_render.set(0)
            self.usar_gpu = False
            return
        self.usar_gpu = (i == 1)

    def _ok(self):
        self.resultado = (self.sel, self.chips_fmt.get(), self.usar_gpu, self.chips_codec.get(),
                          bool(self.chave_leg.on), self.chips_leg_pos.get(), self.sel_taxa.get())
        self.destroy()


class DialogoYoutube(tk.Toplevel):
    """Busca/baixa músicas do YouTube (inclui faixas da YouTube Audio Library) como mp3."""

    def __init__(self, master, ao_baixar):
        super().__init__(master, bg=PANEL)
        self.title("Baixar música do YouTube")
        self.transient(master)
        self.ao_baixar = ao_baixar
        self.itens = []
        self.q = queue.Queue()
        self.ocupado = False

        tk.Label(self, text="Músicas do YouTube", bg=PANEL, fg=TEXTO,
                 font=(F, 13, "bold")).pack(anchor="w", padx=20, pady=(16, 2))
        tk.Label(self, text="A YouTube Audio Library só tem baixar dentro do YouTube Studio (precisa de login). "
                            "Aqui você cola o link de uma faixa ou pesquisa pelo nome, e o app baixa o mp3 "
                            "direto para a biblioteca de músicas. Use só músicas que você pode usar "
                            "(ex.: sem direitos autorais).",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=470).pack(
            anchor="w", padx=20)
        Botao(self, "↗ Abrir a YouTube Audio Library no navegador",
              lambda: webbrowser.open(URL_AUDIO_LIBRARY), "ghost", padx=10, pady=4).pack(
            anchor="w", padx=20, pady=(10, 0))

        linha = tk.Frame(self, bg=PANEL)
        linha.pack(fill="x", padx=20, pady=(12, 0))
        self.var = tk.StringVar()
        self.ent = tk.Entry(linha, textvariable=self.var, bg=PANEL2, fg=TEXTO, insertbackground=TEXTO,
                            relief="flat", font=FONTE, highlightthickness=1, highlightbackground=BORDA,
                            highlightcolor=ACCENT)
        self.ent.pack(side="left", fill="x", expand=True, ipady=5)
        self.btn_buscar = Botao(linha, "Buscar", self._buscar, "primary", padx=14, pady=4)
        self.btn_buscar.pack(side="left", padx=(8, 0))
        tk.Label(self, text="Cole um link (vídeo ou playlist) ou digite o nome da música.",
                 bg=PANEL, fg=MUDO, font=FONTE_S).pack(anchor="w", padx=20, pady=(2, 0))

        caixa = tk.Frame(self, bg=PANEL2)
        caixa.pack(fill="both", expand=True, padx=20, pady=(10, 0))
        sb = ttk.Scrollbar(caixa, orient="vertical")
        sb.pack(side="right", fill="y")
        self.lista = tk.Listbox(caixa, bg=PANEL2, fg=TEXTO, font=FONTE, bd=0, highlightthickness=0,
                                activestyle="none", selectmode="extended", height=9, exportselection=False,
                                selectbackground="#164a4d", selectforeground=TEXTO, yscrollcommand=sb.set)
        self.lista.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb.config(command=self.lista.yview)
        self.lista.bind("<Double-Button-1>", lambda e: self._baixar())

        self.lbl = tk.Label(self, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                            justify="left", wraplength=470)
        self.lbl.pack(fill="x", padx=20, pady=(8, 0))
        rodape = tk.Frame(self, bg=PANEL)
        rodape.pack(fill="x", padx=20, pady=14)
        self.btn_baixar = Botao(rodape, "⬇ Baixar selecionadas", self._baixar, "primary")
        self.btn_baixar.pack(side="right")
        Botao(rodape, "Fechar", self.destroy, "ghost").pack(side="right", padx=(0, 8))

        self.bind("<Escape>", lambda e: self.destroy())
        self.ent.bind("<Return>", lambda e: self._buscar())
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 4
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.ent.focus_set()
        self.after(100, self._poll)

    def _poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._poll)

    def _msg(self, txt, erro=False):
        if self.winfo_exists():
            self.lbl.config(text=txt, fg=VERMELHO if erro else MUDO)

    def _trabalho(self, on):
        self.ocupado = on
        self.btn_buscar.habilitar(not on)
        self.btn_baixar.habilitar(not on)

    def _garantir_ytdlp(self):
        if yt_dlp_instalado():
            return True
        if not messagebox.askyesno(
                "Instalar yt-dlp",
                "Para baixar do YouTube é preciso instalar o pacote 'yt-dlp'.\n\n"
                "Instalar agora? (precisa de internet; leva menos de um minuto)", parent=self):
            return False
        self._msg("Instalando yt-dlp...")
        self.update_idletasks()
        ok, erro = instalar_pacote("yt-dlp")
        if ok and yt_dlp_instalado():
            return True
        messagebox.showerror("Falha ao instalar", erro or "O pip falhou.", parent=self)
        self._msg("Não consegui instalar o yt-dlp.", erro=True)
        return False

    def _buscar(self):
        termo = self.var.get().strip()
        if self.ocupado or not termo:
            return
        if not self._garantir_ytdlp():
            return
        self._trabalho(True)
        self._msg("Buscando...")
        threading.Thread(target=self._t_buscar, args=(termo,), daemon=True).start()

    def _t_buscar(self, termo):
        try:
            itens = yt_buscar(termo)
            self.q.put(lambda: self._mostrar(itens))
        except Exception as ex:
            msg = str(ex)[-300:]
            self.q.put(lambda: (self._trabalho(False), self._msg(f"Erro na busca: {msg}", True)))

    def _mostrar(self, itens):
        self._trabalho(False)
        self.itens = itens
        self.lista.delete(0, "end")
        for titulo, dur, _url in itens:
            d = f"  [{tempo_curto(dur)}]" if dur else ""
            self.lista.insert("end", f"{titulo}{d}")
        if itens:
            self.lista.selection_set(0)
        self._msg(f"{len(itens)} resultado(s). Selecione e clique em Baixar (ou dê duplo clique)."
                  if itens else "Nada encontrado.")

    def _baixar(self):
        if self.ocupado:
            return
        sel = [int(i) for i in self.lista.curselection() if int(i) < len(self.itens)]
        if not sel:
            self._msg("Selecione pelo menos uma música da lista.")
            return
        if not self._garantir_ytdlp():
            return
        self._trabalho(True)
        threading.Thread(target=self._t_baixar, args=([self.itens[i] for i in sel],), daemon=True).start()

    def _t_baixar(self, itens):
        feitos = 0
        for k, (titulo, _d, url) in enumerate(itens, 1):
            self.q.put(lambda k=k, t=titulo: self._msg(f"Baixando {k}/{len(itens)}: {t}"))
            try:
                mp3 = yt_baixar_mp3(url)
                feitos += 1
                self.q.put(lambda m=mp3: self.ao_baixar(m))
            except Exception as ex:
                msg = str(ex)[-300:]
                self.q.put(lambda t=titulo, m=msg: self._msg(f"Falha em '{t}': {m}", True))
        self.q.put(lambda: (self._trabalho(False),
                            self._msg(f"{feitos} música(s) adicionada(s) à biblioteca. Pasta: {PASTA_YOUTUBE}")
                            if feitos else None))


class DialogoBaixarFontes(tk.Toplevel):
    """Baixa fontes do Google Fonts (grátis) ou instala arquivos .ttf/.otf. As fontes ficam na pasta
    do app e valem para a legenda e o título (prévia e vídeo exportado)."""

    def __init__(self, master, ao_mudar):
        super().__init__(master, bg=PANEL)
        self.title("Baixar novas fontes")
        self.transient(master)
        self.geometry("420x600")
        self.minsize(380, 480)
        self.ao_mudar = ao_mudar
        self.q = queue.Queue()
        self.ocupado = False
        self._cancel = threading.Event()
        tk.Label(self, text="Baixar novas fontes", bg=PANEL, fg=TEXTO, font=(F, 13, "bold")).pack(
            anchor="w", padx=16, pady=(14, 2))
        tk.Label(self, text="Escolha na lista (pode marcar várias) ou digite o nome de qualquer fonte do "
                            "Google Fonts. Precisa de internet. Confira a licença antes de usar em trabalho "
                            "comercial (a maioria é livre).",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=380).pack(anchor="w", padx=16)
        self.v_busca = tk.StringVar()
        e = tk.Entry(self, textvariable=self.v_busca, bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO,
                     relief="flat", font=(F, 10), highlightthickness=1, highlightbackground=BORDA,
                     highlightcolor=ACCENT)
        e.pack(fill="x", padx=16, pady=(10, 2), ipady=4)
        tk.Label(self, text="Filtrar a lista ou digitar um nome (ex.: Bebas Neue)", bg=PANEL, fg=MUDO,
                 font=FONTE_S).pack(anchor="w", padx=16)
        self.btn_pacote = Botao(self, "⬇  Baixar pacote de 30 fontes", self._baixar_pacote,
                                "primary", padx=12, pady=6)
        self.btn_pacote.pack(fill="x", padx=16, pady=(8, 0))
        self.v_busca.trace_add("write", lambda *_: self._preencher())
        caixa = tk.Frame(self, bg=PANEL)
        caixa.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        sb = tk.Scrollbar(caixa)
        sb.pack(side="right", fill="y")
        self.lista = tk.Listbox(caixa, bg="#0f0f11", fg=TEXTO, selectbackground=ACCENT,
                                selectforeground="#001417", relief="flat", highlightthickness=1,
                                highlightbackground=BORDA, activestyle="none", font=(F, 11),
                                selectmode="extended", exportselection=False, yscrollcommand=sb.set)
        self.lista.pack(side="left", fill="both", expand=True)
        sb.config(command=self.lista.yview)
        self.lbl = tk.Label(self, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                            wraplength=380)
        self.lbl.pack(fill="x", padx=16, pady=(8, 0))
        l1 = tk.Frame(self, bg=PANEL)
        l1.pack(fill="x", padx=16, pady=(8, 0))
        self.btn_baixar = Botao(l1, "⬇ Baixar selecionadas", self._baixar_sel, "primary", padx=12, pady=5)
        self.btn_baixar.pack(side="left")
        self.btn_nome = Botao(l1, "⬇ Baixar pelo nome digitado", self._baixar_nome, "ghost", padx=10, pady=5)
        self.btn_nome.pack(side="left", padx=(8, 0))
        l2 = tk.Frame(self, bg=PANEL)
        l2.pack(fill="x", padx=16, pady=(8, 14))
        Botao(l2, "＋ Instalar arquivo .ttf/.otf", self._instalar_arquivo, "ghost", padx=10, pady=4).pack(
            side="left")
        Botao(l2, "📂 Pasta", self._abrir_pasta, "ghost", padx=10, pady=4).pack(side="left", padx=(8, 0))
        Botao(l2, "Fechar", self.destroy, "ghost", padx=12, pady=4).pack(side="right")
        self.bind("<Escape>", lambda ev: self.destroy())
        self._nomes = []
        self._preencher()
        self.after(100, self._poll)
        e.focus_set()

    def _instaladas(self):
        return {fam.lower() for _c, fam in listar_fontes_usuario()}

    def _preencher(self):
        q = self.v_busca.get().strip().lower()
        ja = self._instaladas()
        self._nomes = [n for n in FONTES_BAIXAVEIS if q in n.lower()]
        self.lista.delete(0, "end")
        for n in self._nomes:
            self.lista.insert("end", ("✓ " if n.lower() in ja else "    ") + n)

    def _poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._poll)

    def _msg(self, txt, erro=False):
        if self.winfo_exists():
            self.lbl.config(text=txt, fg=VERMELHO if erro else MUDO)

    def _trabalho(self, on):
        self.ocupado = on
        self.btn_baixar.habilitar(not on)
        self.btn_nome.habilitar(not on)
        self.btn_pacote.habilitar(not on)

    def _baixar_pacote(self):
        if self.ocupado:
            return
        instaladas = self._instaladas()
        pendentes = [n for n in FONTES_PACOTE if n.lower() not in instaladas]
        if not pendentes:
            self._msg("O pacote de 30 fontes já está instalado.")
            return
        self._msg(f"Preparando {len(pendentes)} fontes do pacote...")
        self._iniciar(pendentes)

    def _baixar_sel(self):
        if self.ocupado:
            return
        nomes = [self._nomes[int(i)] for i in self.lista.curselection() if int(i) < len(self._nomes)]
        if not nomes:
            self._msg("Marque pelo menos uma fonte da lista (ou digite um nome e use o outro botão).")
            return
        self._iniciar(nomes)

    def _baixar_nome(self):
        if self.ocupado:
            return
        nome = re.sub(r"\s+", " ", self.v_busca.get().strip())
        if not nome:
            self._msg("Digite o nome da fonte (ex.: Bebas Neue).")
            return
        # usa a grafia da lista quando o nome bate (ignorando maiúsculas)
        nome = next((n for n in FONTES_BAIXAVEIS if n.lower() == nome.lower()), nome)
        self._iniciar([nome])

    def _iniciar(self, nomes):
        self._cancel.clear()
        self._trabalho(True)
        threading.Thread(target=self._t_baixar, args=(nomes,), daemon=True, name="fontes").start()

    def _t_baixar(self, nomes):
        ok_n, falhas = 0, []
        for k, n in enumerate(nomes, 1):
            self.q.put(lambda k=k, n=n: self._msg(f"Baixando {k}/{len(nomes)}: {n}…"))
            try:
                baixar_fonte_google(n, self._cancel.is_set)
                ok_n += 1
            except Exception as ex:
                log.warning("Falha ao baixar a fonte %s", n, exc_info=True)
                falhas.append(f"{n}: {ex}")
        self.q.put(lambda o=ok_n, f=falhas: self._fim(o, f))

    def _fim(self, ok_n, falhas):
        self._trabalho(False)
        self._preencher()
        txt = f"{ok_n} fonte(s) instalada(s)." if ok_n else "Nenhuma fonte instalada."
        if falhas:
            txt += "\n" + "\n".join(falhas)[:300]
        self._msg(txt, erro=bool(falhas and not ok_n))
        if ok_n:
            self.ao_mudar()

    def _instalar_arquivo(self):
        arqs = filedialog.askopenfilenames(parent=self, title="Escolha as fontes",
                                           filetypes=[("Fontes", "*.ttf *.otf"), ("Todos", "*.*")])
        if not arqs:
            return
        feitas, erros = [], []
        for a in arqs:
            try:
                feitas.append(instalar_fonte_arquivo(a)[1])
            except Exception as ex:
                erros.append(f"{os.path.basename(a)}: {ex}")
        txt = (f"Instalada(s): {', '.join(feitas)}." if feitas else "")
        if erros:
            txt += (" " if txt else "") + "Falhou: " + "; ".join(erros)
        self._msg(txt or "Nada instalado.", erro=bool(erros and not feitas))
        if feitas:
            self.ao_mudar()

    def _abrir_pasta(self):
        try:
            os.makedirs(PASTA_FONTES, exist_ok=True)
            if os.name == "nt":
                os.startfile(PASTA_FONTES)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", PASTA_FONTES])
            else:
                subprocess.Popen(["xdg-open", PASTA_FONTES])
        except Exception:
            self._msg(f"Pasta das fontes: {PASTA_FONTES}")


class DialogoFonte(tk.Toplevel):
    """Lista de fontes do computador, com busca e amostra. Aplica na hora ao clicar numa fonte."""

    def __init__(self, master, titulo, atual, ao_escolher):
        super().__init__(master, bg=PANEL)
        self.title(titulo)
        self.transient(master)
        self.geometry("360x520")
        self.minsize(320, 420)
        self._ao_escolher = ao_escolher
        todas = sorted({f for f in tkfont.families(master) if f and not f.startswith("@")}
                       | {fam for _c, fam in listar_fontes_usuario()}, key=str.lower)
        self._todas = todas
        minus = {f.lower(): f for f in todas}
        self._pop = [minus[f.lower()] for f in FONTES_POPULARES if f.lower() in minus]
        self._atual = atual
        tk.Label(self, text=titulo, bg=PANEL, fg=TEXTO, font=(F, 12, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        self.v_busca = tk.StringVar()
        e = tk.Entry(self, textvariable=self.v_busca, bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO, relief="flat",
                     font=(F, 10), highlightthickness=1, highlightbackground=BORDA, highlightcolor=ACCENT)
        e.pack(fill="x", padx=14, pady=(0, 6), ipady=4)

        lin = tk.Frame(self, bg=PANEL)
        lin.pack(fill="x", padx=14, pady=(0, 6))
        self.chave_pop = Chave(lin, lambda on: self._preencher(), bg=PANEL)
        self.chave_pop.pack(side="left", padx=(0, 6))
        self.lbl_cont = tk.Label(lin, text="", bg=PANEL, fg=MUDO, font=FONTE_S)
        tk.Label(lin, text="só as mais populares", bg=PANEL, fg=TEXTO, font=FONTE_S).pack(side="left")
        self.lbl_cont.pack(side="right")
        lin2 = tk.Frame(self, bg=PANEL)
        lin2.pack(fill="x", padx=14, pady=(0, 6))
        self.chave_usr = Chave(lin2, lambda on: self._preencher(), bg=PANEL)
        self.chave_usr.pack(side="left", padx=(0, 6))
        tk.Label(lin2, text="só as que eu baixei/instalei", bg=PANEL, fg=TEXTO, font=FONTE_S).pack(side="left")
        caixa = tk.Frame(self, bg=PANEL)
        caixa.pack(fill="both", expand=True, padx=14)
        sb = tk.Scrollbar(caixa)
        sb.pack(side="right", fill="y")
        self.lista = tk.Listbox(caixa, bg="#0f0f11", fg=TEXTO, selectbackground=ACCENT, selectforeground="#001417",
                                relief="flat", highlightthickness=1, highlightbackground=BORDA, activestyle="none",
                                font=(F, 11), yscrollcommand=sb.set, exportselection=False)
        self.lista.pack(side="left", fill="both", expand=True)
        sb.config(command=self.lista.yview)
        self.lista.bind("<<ListboxSelect>>", self._escolher)
        self.lbl_amostra = tk.Label(self, text="ISSO VAI BOMBAR  Isso vai bombar", bg="#0f0f11", fg=TEXTO,
                                    height=2, wraplength=330)
        self.lbl_amostra.pack(fill="x", padx=14, pady=(8, 6))
        rod = tk.Frame(self, bg=PANEL)
        rod.pack(fill="x", padx=14, pady=(0, 12))
        Botao(rod, "Fechar", self.destroy, "primary", padx=14, pady=4).pack(side="right")
        Botao(rod, "⬇ Pacote de 30 fontes", self._baixar_pacote, "primary", padx=10, pady=4).pack(side="left")
        Botao(rod, "Mais fontes", self._baixar, "ghost", padx=9, pady=4).pack(side="left", padx=(6, 0))
        self.bind("<Escape>", lambda e: self.destroy())
        self.chave_pop.on = atual in self._pop or not atual
        self.chave_pop.desenhar()
        self._preencher()
        self._amostra(atual)
        e.focus_set()

    def _baixar(self):
        DialogoBaixarFontes(self, self._recarregar)

    def _baixar_pacote(self):
        self._dialogo_download = DialogoBaixarFontes(self, self._recarregar)
        self._dialogo_download._baixar_pacote()

    def _recarregar(self):
        """Depois de baixar/instalar fontes: atualiza as listas (as novas aparecem na hora)."""
        try:
            self._todas = sorted({f for f in tkfont.families(self.master) if f and not f.startswith("@")}
                                 | {fam for _c, fam in listar_fontes_usuario()}, key=str.lower)
            minus = {f.lower(): f for f in self._todas}
            self._pop = [minus[f.lower()] for f in FONTES_POPULARES if f.lower() in minus]
            self._preencher()
        except tk.TclError:
            pass

    def _preencher(self):
        q = self.v_busca.get().strip().lower()
        if getattr(self, "chave_usr", None) is not None and self.chave_usr.on:
            base = sorted({fam for _c, fam in listar_fontes_usuario()}, key=str.lower)
        else:
            base = self._pop if self.chave_pop.on and not q else self._todas
        self._itens = [f for f in base if q in f.lower()]
        self.lista.delete(0, "end")
        for f in self._itens:
            self.lista.insert("end", f)
        if self._atual in self._itens:
            i = self._itens.index(self._atual)
            self.lista.selection_set(i)
            self.lista.see(i)
        self.lbl_cont.config(text=f"{len(self._itens)} fontes")

    def _amostra(self, nome):
        try:
            self.lbl_amostra.config(font=tkfont.Font(family=nome or "Arial", size=18, weight="bold"))
        except tk.TclError:
            pass

    def _escolher(self, _e=None):
        sel = self.lista.curselection()
        if not sel:
            return
        nome = self._itens[sel[0]]
        self._atual = nome
        self._amostra(nome)
        self._ao_escolher(nome)


class DialogoIA(tk.Toplevel):
    """Escolhe o provedor de IA (Claude, ChatGPT, Gemini, Groq, OpenRouter, outro), a chave e o modelo."""

    def __init__(self, master):
        super().__init__(master, bg=PANEL)
        self.title("Configurar IA dos títulos")
        self.transient(master)
        self.resizable(False, False)
        self._ia = dict((ler_config().get("ia") or {}))
        for k in ("chaves", "modelos", "urls"):
            self._ia[k] = dict(self._ia.get(k) or {})
        nomes = list(PROVEDORES_IA)
        atual = self._ia.get("provedor") if self._ia.get("provedor") in PROVEDORES_IA else PROVEDOR_IA_PADRAO
        self._nome = atual

        tk.Label(self, text="IA para criar os títulos", bg=PANEL, fg=TEXTO, font=(F, 13, "bold")).pack(
            anchor="w", padx=20, pady=(16, 2))
        tk.Label(self, text="Escolha o serviço e cole a chave de API dele. Cada serviço guarda a sua chave.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=440).pack(anchor="w", padx=20)
        self.chips = Chips(self, nomes, nomes.index(atual), self._trocar, bg=PANEL, colunas=3)
        self.chips.pack(fill="x", padx=20, pady=(10, 4))
        self.lbl_onde = tk.Label(self, text="", bg=PANEL, fg=ACCENT, font=FONTE_S, justify="left", wraplength=440)
        self.lbl_onde.pack(anchor="w", padx=20, pady=(0, 6))

        def campo(txt, show=None):
            tk.Label(self, text=txt, bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w").pack(fill="x", padx=20)
            v = tk.StringVar()
            e = tk.Entry(self, textvariable=v, show=show or "", bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO,
                         relief="flat", font=(F, 10), highlightthickness=1, highlightbackground=BORDA,
                         highlightcolor=ACCENT)
            e.pack(fill="x", padx=20, pady=(2, 8), ipady=4)
            return v, e
        self.v_chave, self.e_chave = campo("Chave da API", "*")
        self.v_modelo, self.e_modelo = campo("Modelo (os nomes mudam; troque aqui se o serviço atualizar)")
        self.v_url, self.e_url = campo("URL da API")

        rodape = tk.Frame(self, bg=PANEL)
        rodape.pack(fill="x", padx=20, pady=(4, 16))
        Botao(rodape, "Salvar", self._salvar, "primary").pack(side="right")
        Botao(rodape, "Cancelar", self.destroy, "ghost").pack(side="right", padx=(0, 8))
        Botao(rodape, "Remover chave", self._remover, "ghost").pack(side="left")
        self._carregar(atual)
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_reqwidth()) // 2
        y = master.winfo_rooty() + 80
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.wait_window()

    def _guardar_campos(self):
        n = self._nome
        self._ia["chaves"][n] = self.v_chave.get().strip()
        self._ia["modelos"][n] = self.v_modelo.get().strip()
        self._ia["urls"][n] = self.v_url.get().strip()

    def _carregar(self, nome):
        p = PROVEDORES_IA[nome]
        self._nome = nome
        self.v_chave.set(self._ia["chaves"].get(nome, ""))
        self.v_modelo.set(self._ia["modelos"].get(nome) or p["modelo"])
        self.v_url.set(self._ia["urls"].get(nome) or p["url"])
        self.lbl_onde.config(text=f"Onde pegar a chave: {p['onde']}")

    def _trocar(self, i):
        self._guardar_campos()
        self._carregar(list(PROVEDORES_IA)[i])

    def _remover(self):
        self.v_chave.set("")

    def _salvar(self):
        self._guardar_campos()
        self._ia["provedor"] = self._nome
        cfg = ler_config()
        if self._nome == "Claude" and not self._ia["chaves"].get("Claude"):
            cfg.pop("anthropic_api_key", None)
        cfg["ia"] = self._ia
        gravar_config(cfg)
        self.destroy()


class BarraCoresTitulo(tk.Frame):
    """Pinta palavras do título sem digitar tags.
    Escolha a palavra de um destes jeitos e clique numa cor:
      - selecione (ou dê 2 cliques) na prévia colorida daqui;
      - selecione no campo de texto do título;
      - ou só deixe o cursor na palavra (sem seleção, pinta a palavra do cursor)."""

    def __init__(self, master, bg=PANEL, cor_padrao=None, largura=300, ao_mudar=None,
                 por_linha=7, linhas_previa=2):
        super().__init__(master, bg=bg)
        self._bg = bg
        self._cor_padrao = cor_padrao or (lambda: "#FFFFFF")
        self._ao_mudar = ao_mudar
        self._ent = None            # campo (Entry) que está sendo editado
        self._vars = {}             # Entry -> StringVar
        self._ultimo = "ent"        # onde o usuário mexeu por último: "ent" ou "txt"
        self._tags = set()
        self._snap = None           # (texto, ini, fim) da última seleção feita no campo
        self._max_linhas = 3
        self._dica_padrao = ("Selecione a palavra (2 cliques) na prévia abaixo ou no campo de texto e clique "
                             "numa cor. Sem seleção, pinta a palavra onde está o cursor.")
        self.lbl = tk.Label(self, text=self._dica_padrao, bg=bg, fg=MUDO, font=FONTE_S, anchor="w",
                            justify="left", wraplength=largura)
        self.lbl.pack(fill="x")
        self.txt = tk.Text(self, height=linhas_previa, wrap="word", bg="#2a2a30", fg="#FFFFFF", relief="flat",
                           font=(F, 14, "bold"), highlightthickness=1, highlightbackground=BORDA,
                           highlightcolor=ACCENT, padx=8, pady=6, cursor="xterm", exportselection=False,
                           selectbackground=ACCENT, selectforeground="#001417",
                           inactiveselectbackground=ACCENT, takefocus=0, state="disabled")
        self.txt.pack(fill="x", pady=(6, 0))
        self.txt.bind("<ButtonRelease-1>", self._clicou_previa, add="+")

        grade = tk.Frame(self, bg=bg)
        grade.pack(anchor="w", pady=(8, 0))
        linha = None
        for k, cor in enumerate(CORES_TITULO_PALETA):
            if k % por_linha == 0:
                linha = tk.Frame(grade, bg=bg)
                linha.pack(anchor="w", pady=1)
            lb = tk.Label(linha, bg=cor, width=3, height=1, cursor="hand2", bd=0,
                          highlightthickness=2, highlightbackground=MUDO if cor == "#000000" else bg)
            lb.pack(side="left", padx=2)
            lb.bind("<Button-1>", lambda e, c=cor: self.aplicar(c))
        mais = tk.Label(linha, text="＋", bg=PANEL2, fg=TEXTO, font=FONTE_B, cursor="hand2", width=3)
        mais.pack(side="left", padx=2)
        mais.bind("<Button-1>", lambda e: self._custom())

        bt = tk.Frame(self, bg=bg)
        bt.pack(anchor="w", pady=(8, 0))
        Botao(bt, "↺ Cor padrão", lambda: self.aplicar(None), "ghost", padx=10, pady=3).pack(side="left")
        Botao(bt, "✕ Limpar cores", self.limpar, "ghost", padx=10, pady=3).pack(side="left", padx=(6, 0))
        self.atualizar()

    # ---- ligação com os campos de texto
    def vincular(self, ent, var):
        """Liga a barra a um campo (Entry + StringVar). Pode ligar vários; vale o que tiver o foco."""
        self._vars[ent] = var
        try:
            ent.config(exportselection=False)
        except tk.TclError:
            pass
        ent.bind("<FocusIn>", lambda e, w=ent: self.definir_alvo(w), add="+")
        for ev in ("<ButtonRelease-1>", "<KeyRelease>", "<FocusOut>"):
            ent.bind(ev, lambda e, w=ent: self._lembrar_sel(w), add="+")
        var.trace_add("write", lambda *_: self._var_mudou(ent))
        if self._ent is None:
            self.definir_alvo(ent)

    def _lembrar_sel(self, ent):
        self._ultimo = "ent"
        try:
            if ent.selection_present():
                self._snap = (ent.get(), int(ent.index("sel.first")), int(ent.index("sel.last")))
            else:
                self._snap = None           # clicou sem selecionar: vale a palavra do cursor
        except tk.TclError:
            pass

    def _clicou_previa(self, e):
        """1 clique numa palavra da prévia já a seleciona (arrastar/2 cliques também funcionam)."""
        self._ultimo = "txt"
        try:
            if self.txt.tag_ranges("sel"):
                return
            raw = self._ent.get() if self._ent is not None else ""
            chars, _c, _m = _titulo_para_chars(raw)
            if not chars:
                return
            p = len(self.txt.get("1.0", self.txt.index(f"@{e.x},{e.y}")))
            p = min(max(p, 0), len(chars) - 1)
            if chars[p].isspace():
                return
            a = b = p
            while a > 0 and not chars[a - 1].isspace():
                a -= 1
            while b < len(chars) and not chars[b].isspace():
                b += 1
            self.txt.tag_add("sel", f"1.0+{a}c", f"1.0+{b}c")
        except tk.TclError:
            pass

    def definir_alvo(self, ent):
        self._ent = ent
        self._ultimo = "ent"
        self.atualizar()

    def _var_mudou(self, ent):
        if ent is self._ent:
            self.atualizar()

    # ---- prévia colorida
    def atualizar(self):
        try:
            raw = self._ent.get() if self._ent is not None else ""
            chars, cores, _m = _titulo_para_chars(raw)
            pad = (self._cor_padrao() or "#FFFFFF").upper()
            self.txt.config(state="normal")
            self.txt.delete("1.0", "end")
            if not chars:
                self.txt.tag_config("vazio", foreground=MUDO)
                self.txt.insert("1.0", "(título vazio)", "vazio")
            else:
                i = 0
                while i < len(chars):
                    j = i
                    while j < len(chars) and cores[j] == cores[i]:
                        j += 1
                    cor = (cores[i] or pad).upper()
                    tag = "c" + cor.lstrip("#")
                    if tag not in self._tags:
                        r, g, b = (int(cor[k:k + 2], 16) for k in (1, 3, 5)) if len(cor) == 7 else (255, 255, 255)
                        escura = (0.299 * r + 0.587 * g + 0.114 * b) < 70
                        self.txt.tag_config(tag, foreground=cor, background="#d0d0d0" if escura else "#2a2a30")
                        self._tags.add(tag)
                    self.txt.insert("end", "".join(chars[i:j]), tag)
                    i = j
            try:
                self.txt.update_idletasks()
                n = self.txt.count("1.0", "end-1c", "displaylines")
                n = int(n[0]) if n else 1
                self.txt.config(height=min(max(n, 1), self._max_linhas))
            except (tk.TclError, TypeError, ValueError):
                pass
            self.txt.config(state="disabled")
        except tk.TclError:
            pass

    # ---- escolher a palavra
    def _faixa(self, chars, mapa):
        """(a, b) em letras visíveis (b exclusivo) ou None se não houver palavra."""
        if not chars:
            return None
        e = self._ent

        def da_previa():
            r = self.txt.tag_ranges("sel")
            if r:
                return (len(self.txt.get("1.0", r[0])), len(self.txt.get("1.0", r[1])))
            return None

        def do_campo():
            if e is not None and e.selection_present():
                return (bisect.bisect_left(mapa, int(e.index("sel.first"))),
                        bisect.bisect_left(mapa, int(e.index("sel.last"))))
            if e is not None and self._snap and self._snap[0] == e.get():     # seleção feita antes do clique na cor
                return (bisect.bisect_left(mapa, self._snap[1]), bisect.bisect_left(mapa, self._snap[2]))
            return None

        ordem = (da_previa, do_campo) if self._ultimo == "txt" else (do_campo, da_previa)
        a = b = None
        for f in ordem:
            try:
                r = f()
            except tk.TclError:
                r = None
            if r and r[1] > r[0]:
                a, b = r
                break
        if a is None:       # sem seleção: palavra do cursor
            try:
                if self._ultimo == "txt":
                    p = len(self.txt.get("1.0", "insert"))
                else:
                    p = bisect.bisect_left(mapa, int(e.index("insert"))) if e is not None else 0
            except tk.TclError:
                p = 0
            a = b = min(max(p, 0), len(chars))
            while a > 0 and not chars[a - 1].isspace():
                a -= 1
            while b < len(chars) and not chars[b].isspace():
                b += 1
        while a < b and chars[a].isspace():
            a += 1
        while b > a and chars[b - 1].isspace():
            b -= 1
        return (a, b) if b > a else None

    def _aviso(self, msg, ok=False):
        self.lbl.config(text=msg, fg=ACCENT if ok else DOURADO)
        self.after(2800, lambda: self.winfo_exists() and self.lbl.config(text=self._dica_padrao, fg=MUDO))

    # ---- ações
    def aplicar(self, cor, faixa=None):
        """Pinta a palavra escolhida com `cor` ('#RRGGBB'; None = cor padrão do estilo)."""
        e = self._ent
        if e is None or not e.winfo_exists():
            self._aviso("Clique primeiro no campo de texto do título.")
            return
        chars, _cores, mapa = _titulo_para_chars(e.get())
        faixa = faixa or self._faixa(chars, mapa)
        if not faixa:
            self._aviso("Selecione uma palavra primeiro (ou ponha o cursor nela).")
            return
        a, b = faixa
        novo, pos = pintar_titulo(e.get(), a, b, cor)
        usar_previa = (self._ultimo == "txt")
        var = self._vars.get(e)
        if var is not None:
            var.set(novo)
        else:
            e.delete(0, "end")
            e.insert(0, novo)
        try:                         # mantém a palavra selecionada para pintar de novo
            if usar_previa:
                e.selection_clear()
                self.txt.tag_add("sel", f"1.0+{a}c", f"1.0+{b}c")
            else:
                e.selection_range(pos[a], pos[b - 1] + 1)
                e.icursor(pos[b - 1] + 1)
        except (tk.TclError, IndexError):
            pass
        self.atualizar()
        if usar_previa:
            try:
                self.txt.tag_add("sel", f"1.0+{a}c", f"1.0+{b}c")
            except tk.TclError:
                pass
        self._snap = (e.get(), pos[a], pos[b - 1] + 1)
        palavra = "".join(chars[a:b])
        self._aviso(f"✔ “{palavra}” {'voltou à cor padrão' if cor is None else 'pintada'}", ok=True)
        if self._ao_mudar:
            self._ao_mudar()

    def _custom(self):
        e = self._ent
        if e is None:
            self._aviso("Clique primeiro no campo de texto do título.")
            return
        chars, _c, mapa = _titulo_para_chars(e.get())
        faixa = self._faixa(chars, mapa)      # guarda a palavra ANTES de abrir o seletor
        if not faixa:
            self._aviso("Selecione uma palavra primeiro (ou ponha o cursor nela).")
            return
        _rgb, hexa = colorchooser.askcolor(color=self._cor_padrao(), parent=self.winfo_toplevel(),
                                           title="Escolha a cor da palavra")
        if hexa:
            self.aplicar(hexa.upper(), faixa)

    def limpar(self):
        e = self._ent
        if e is None or not e.winfo_exists():
            return
        novo = titulo_sem_cores(e.get())
        var = self._vars.get(e)
        if var is not None:
            var.set(novo)
        else:
            e.delete(0, "end")
            e.insert(0, novo)
        self.atualizar()
        if self._ao_mudar:
            self._ao_mudar()


class DialogoTitulosShorts(tk.Toplevel):
    """Janela para escrever um título diferente para cada Short / melhor momento."""

    def __init__(self, master, destaques, titulos_atuais=None, textos=None, motivos=None, transcrever=None):
        super().__init__(master, bg=PANEL)
        self.title("Títulos dos Shorts")
        self.transient(master)
        self.resultado = None  # lista de strings ou None se cancelar
        n = len(destaques)
        titulos_atuais = list(titulos_atuais or [""] * n)
        while len(titulos_atuais) < n:
            titulos_atuais.append("")
        textos = list(textos or [""] * n)

        # cabeçalho: título à esquerda, botões SEMPRE visíveis no topo à direita
        topo = tk.Frame(self, bg=PANEL)
        topo.pack(fill="x", padx=20, pady=(14, 2))
        tk.Label(topo, text="Títulos dos Shorts", bg=PANEL, fg=TEXTO,
                 font=(F, 13, "bold")).pack(side="left")
        Botao(topo, "Continuar ▶", self._ok, "primary", padx=14, pady=4).pack(side="right")
        Botao(topo, "Pular títulos", self._pular, "ghost", padx=10, pady=4).pack(side="right", padx=(0, 6))
        Botao(topo, "Cancelar", self._cancelar, "ghost", padx=10, pady=4).pack(side="right", padx=(0, 6))
        tk.Label(self, text="Escreva um título para cada Short (topo do vídeo). Deixe em branco para não "
                            "ter título. Para colorir palavras, use a barra de cores abaixo.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, justify="left", wraplength=520).pack(
            anchor="w", padx=20, pady=(0, 8))
        cor_pad0 = (ler_config().get("estilo_titulo") or {}).get("cor_texto") or "#FFFFFF"
        cx = tk.Frame(self, bg=PANEL2, highlightthickness=1, highlightbackground=BORDA)
        cx.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(cx, text="🎨 Cores por palavra (vale para o título que estiver selecionado)", bg=PANEL2,
                 fg=TEXTO, font=FONTE_B, anchor="w").pack(fill="x", padx=10, pady=(6, 2))
        self.barra_cores = BarraCoresTitulo(cx, bg=PANEL2, cor_padrao=lambda: cor_pad0, largura=500,
                                            por_linha=15, linhas_previa=1)
        self.barra_cores.pack(fill="x", padx=10, pady=(0, 10))

        self._textos = list(textos)
        self._motivos = list(motivos or [])
        self._destaques = list(destaques)
        self._transcrever_cb = transcrever      # lê o áudio dos Shorts (Whisper local)
        self._msg = ""
        self._res = []
        ger = tk.Frame(self, bg=PANEL2, highlightthickness=1, highlightbackground=BORDA)
        ger.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(ger, text=f"✨ Criar os {n} títulos automaticamente", bg=PANEL2, fg=TEXTO,
                 font=FONTE_B, anchor="w").pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(ger, text="Cole uma referência: exemplos de títulos (um por linha) ou descreva o estilo/assunto. "
                           "O app cria um título para cada Short, seja 5 ou 15.",
                 bg=PANEL2, fg=MUDO, font=FONTE_S, justify="left", wraplength=520, anchor="w").pack(
            fill="x", padx=10, pady=(0, 4))
        self.txt_ref = tk.Text(ger, height=3, bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO, relief="flat",
                               font=(F, 10), highlightthickness=1, highlightbackground=BORDA,
                               highlightcolor=ACCENT, wrap="word")
        self.txt_ref.pack(fill="x", padx=10, pady=(0, 6))
        self.txt_ref.insert("1.0", ler_config().get("ref_titulos", ""))
        lg = tk.Frame(ger, bg=PANEL2)
        lg.pack(fill="x", padx=10, pady=(0, 8))
        self.btn_gerar = Botao(lg, f"✨ Criar {n} títulos", self._gerar, "primary", padx=12, pady=3)
        self.btn_gerar.pack(side="left")
        Botao(lg, "⚙ IA / chave", self._pedir_chave, "ghost", padx=10, pady=3).pack(side="left", padx=(8, 12))
        self.chave_vazios = Chave(lg, lambda on: None, bg=PANEL2)
        self.chave_vazios.pack(side="left", padx=(0, 4))
        tk.Label(lg, text="só preencher os vazios", bg=PANEL2, fg=TEXTO, font=FONTE_S).pack(side="left")
        lg2 = tk.Frame(ger, bg=PANEL2)
        lg2.pack(fill="x", padx=10, pady=(0, 6))
        self.chave_ler_audio = Chave(lg2, lambda on: None, bg=PANEL2)
        self.chave_ler_audio.on = bool(transcrever)
        self.chave_ler_audio.desenhar()
        self.chave_ler_audio.pack(side="left", padx=(0, 6))
        tk.Label(lg2, text="ler o áudio de cada Short para criar os títulos (offline, Whisper)", bg=PANEL2,
                 fg=TEXTO, font=FONTE_S).pack(side="left")
        self.lbl_ger = tk.Label(ger, text="", bg=PANEL2, fg=MUDO, font=FONTE_S, anchor="w",
                                justify="left", wraplength=520)
        self.lbl_ger.pack(fill="x", padx=10, pady=(0, 8))
        self._status_modo()

        # área com scroll
        frame_ext = tk.Frame(self, bg=PANEL)
        frame_ext.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        canvas = tk.Canvas(frame_ext, bg=PANEL, highlightthickness=0, height=min(300, 48 * n + 20))
        sb = ttk.Scrollbar(frame_ext, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        interior = tk.Frame(canvas, bg=PANEL)
        win = canvas.create_window((0, 0), window=interior, anchor="nw")

        def _cfg(_e=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(win, width=canvas.winfo_width())

        interior.bind("<Configure>", _cfg)
        canvas.bind("<Configure>", _cfg)

        self.entries = []
        self._hist_titulos_undo = []
        self._hist_titulos_redo = []
        self._hist_titulos_ignore = False
        self._hist_titulos_ultimo = []
        for i, (a, b, nota) in enumerate(destaques):
            row = tk.Frame(interior, bg=PANEL2, highlightthickness=1, highlightbackground=BORDA)
            row.pack(fill="x", pady=(0 if i == 0 else 6, 0), padx=2)
            info = f"Short {i + 1}  ·  ★{nota}  ·  {tempo_curto(a, 1)}→{tempo_curto(b, 1)}  ({b - a:.0f}s)"
            tk.Label(row, text=info, bg=PANEL2, fg=ACCENT, font=FONTE_B, anchor="w").pack(
                fill="x", padx=10, pady=(8, 0))
            trecho = (textos[i] if i < len(textos) else "") or ""
            if trecho:
                trecho = trecho if len(trecho) <= 70 else trecho[:68].rstrip() + "…"
                tk.Label(row, text=f'“{trecho}”', bg=PANEL2, fg=MUDO, font=FONTE_S, anchor="w").pack(
                    fill="x", padx=10, pady=(0, 2))
            var = tk.StringVar(value=titulos_atuais[i])
            ent = tk.Entry(row, textvariable=var, bg="#0f0f11", fg=TEXTO, insertbackground=TEXTO,
                           relief="flat", font=(F, 11), highlightthickness=1,
                           highlightbackground=BORDA, highlightcolor=ACCENT)
            ent.pack(fill="x", padx=10, pady=(2, 10), ipady=5)
            ent.bind("<Control-z>", self._titulo_undo, add="+")
            ent.bind("<Control-y>", self._titulo_redo, add="+")
            ent.bind("<Control-Shift-z>", self._titulo_redo, add="+")
            self.entries.append(var)
            self._hist_titulos_ultimo.append(var.get())
            var.trace_add("write", lambda *_args, idx=i: self._titulo_var_mudou(idx))
            self.barra_cores.vincular(ent, var)


        self.bind("<Control-z>", self._titulo_undo, add="+")
        self.bind("<Control-y>", self._titulo_redo, add="+")
        self.bind("<Control-Shift-z>", self._titulo_redo, add="+")
        self.bind("<Escape>", lambda e: self._cancelar())
        self.bind("<Return>", lambda e: self._ok())
        self.update_idletasks()
        tela_h = self.winfo_screenheight()
        w, h = max(self.winfo_reqwidth(), 560), min(self.winfo_reqheight() + 20, 760, tela_h - 90)
        x = master.winfo_rootx() + (master.winfo_width() - w) // 2
        y = max(min(master.winfo_rooty() + max((master.winfo_height() - h) // 4, 20), tela_h - h - 60), 0)
        self.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.focus_set()
        if self.entries:
            # foca no primeiro campo
            try:
                list(interior.winfo_children())[0].winfo_children()[-1].focus_set()
            except Exception:
                pass
        self.wait_window()

    def _titulo_var_mudou(self, i):
        if self._hist_titulos_ignore or not (0 <= i < len(self.entries)):
            return
        novo = self.entries[i].get()
        anterior = self._hist_titulos_ultimo[i]
        if novo == anterior:
            return
        self._hist_titulos_undo.append((i, anterior))
        if len(self._hist_titulos_undo) > 500:
            self._hist_titulos_undo.pop(0)
        self._hist_titulos_redo.clear()
        self._hist_titulos_ultimo[i] = novo

    def _titulo_undo(self, _e=None):
        if self._hist_titulos_undo:
            i, anterior = self._hist_titulos_undo.pop()
            self._hist_titulos_redo.append((i, self.entries[i].get()))
            self._hist_titulos_ignore = True
            try:
                self.entries[i].set(anterior)
                self._hist_titulos_ultimo[i] = anterior
            finally:
                self._hist_titulos_ignore = False
        return "break"

    def _titulo_redo(self, _e=None):
        if self._hist_titulos_redo:
            i, novo = self._hist_titulos_redo.pop()
            self._hist_titulos_undo.append((i, self.entries[i].get()))
            self._hist_titulos_ignore = True
            try:
                self.entries[i].set(novo)
                self._hist_titulos_ultimo[i] = novo
            finally:
                self._hist_titulos_ignore = False
        return "break"

    def _status_modo(self):
        ia = ia_atual()
        if ia:
            self.lbl_ger.config(text=f"Modo IA: {ia['nome']} ({ia['modelo']}). Títulos criativos a partir da fala "
                                     "de cada Short.", fg=ACCENT)
        else:
            self.lbl_ger.config(text="Modo offline: o app lê o áudio de cada Short (Whisper local) e cria títulos com "
                                     "as palavras faladas, no estilo da referência. Para títulos mais criativos, "
                                     "clique em ⚙ IA / chave.", fg=MUDO)

    def _pedir_chave(self):
        DialogoIA(self)
        self._status_modo()

    def _gerar(self):
        ref = self.txt_ref.get("1.0", "end").strip()
        if not ref:
            self.lbl_ger.config(text="Escreva uma referência primeiro (exemplos de títulos ou o estilo).", fg=DOURADO)
            return
        cfg = ler_config()
        cfg["ref_titulos"] = ref
        gravar_config(cfg)
        falta = [i for i, t in enumerate(self._textos) if len((t or "").split()) < 4]
        ler = bool(falta and self._transcrever_cb and getattr(self.chave_ler_audio, "on", False))
        instalar = False
        if ler and not whisper_instalado():
            instalar = messagebox.askyesno(
                "Ler o áudio dos Shorts",
                "Para ler o áudio e criar títulos sobre o que você fala, o app precisa instalar a transcrição "
                "offline (faster-whisper). Na primeira vez ele também baixa o modelo (~140 MB).\n\n"
                "Instalar agora?\n\n(Se escolher Não, uso a biblioteca de títulos.)", parent=self)
            ler = instalar
        self.btn_gerar.habilitar(False)
        self.lbl_ger.config(text="Criando títulos...", fg=ACCENT)
        self._res, self._msg = [], ""
        threading.Thread(target=self._t_gerar, args=(ref, ia_atual(), ler, instalar), daemon=True).start()
        self.after(200, self._poll)

    def _t_gerar(self, ref, ia, ler=False, instalar=False):
        aviso, modo, lidos = "", "offline", 0
        try:
            if ler:
                try:
                    if instalar:
                        self._msg = "Instalando a transcrição offline... (pode levar alguns minutos)"
                        ok, erro = instalar_pacote("faster-whisper")
                        if not ok or not whisper_instalado():
                            raise ImportError(erro or "instalou, mas o Python não achou o pacote: feche e abra o app")
                    self._msg = ("Lendo o áudio de cada Short... na 1ª vez baixa o modelo e pode demorar. "
                                 "Acompanhe a % na barra de status.")
                    novos = self._transcrever_cb(self._destaques) or []
                    for i, t in enumerate(novos):
                        if i < len(self._textos) and len((self._textos[i] or "").split()) < 4 and t:
                            self._textos[i] = t
                            lidos += 1
                except Exception as e:
                    log.warning("Falha ao ler o áudio dos Shorts", exc_info=True)
                    aviso += f" (não consegui ler o áudio: {str(e)[:100]})"
                self._msg = "Criando títulos..."
            if ia:
                try:
                    tit = gerar_titulos_ia(self._textos, ref, ia)
                    modo = ia["nome"]
                except Exception as e:
                    log.warning("Falha ao gerar títulos com a IA", exc_info=True)
                    aviso = f" (a IA falhou: {str(e)[:120]}; usei o modo offline)"
                    tit = gerar_titulos_local(self._textos, ref, self._motivos)
            else:
                tit = gerar_titulos_local(self._textos, ref, self._motivos)
            self._res.append((tit, modo, aviso, lidos))
        except Exception as e:
            log.warning("Falha ao gerar títulos", exc_info=True)
            self._res.append((None, modo, str(e)[:100], lidos))

    def _poll(self):
        if not self.winfo_exists():
            return
        if not self._res:
            if self._msg:
                self.lbl_ger.config(text=self._msg, fg=ACCENT)
            self.after(200, self._poll)
            return
        tit, modo, aviso, lidos = self._res.pop()
        self.btn_gerar.habilitar(True)
        if not tit:
            self.lbl_ger.config(text=f"Não consegui criar os títulos: {aviso}", fg=DOURADO)
            return
        so_vazios = bool(getattr(self.chave_vazios, "on", False))
        for var, t in zip(self.entries, tit):
            if so_vazios and var.get().strip():
                continue
            var.set(t)
        sem_fala = sum(1 for t in self._textos if len((t or "").split()) < 4)
        nota = f" Li o áudio de {lidos} Short(s)." if lidos else ""
        if modo == "offline" and sem_fala:
            nota = (f" {sem_fala} trecho(s) sem fala transcrita: usei a biblioteca de títulos. Para títulos "
                    "baseados no que você fala, ligue \"Usar transcrição\" ao buscar os melhores momentos.")
        self.lbl_ger.config(text=f"{len(self.entries)} títulos criados ({modo}). Edite o que quiser e clique em "
                                 f"Continuar.{nota}{aviso}", fg=ACCENT)

    def _ok(self):
        self.resultado = [v.get().strip() for v in self.entries]
        self.destroy()

    def _pular(self):
        self.resultado = [""] * len(self.entries)
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.destroy()


class DialogoLegendas(tk.Toplevel):
    """Edita as legendas criadas pela transcrição: corrigir o texto, ajustar os tempos, dividir, juntar,
    excluir, criar frases e trocar palavras em todas de uma vez. Vale para o vídeo comum e para os Shorts."""

    def __init__(self, master, segs, arquivo, ao_salvar, t_atual=0.0):
        super().__init__(master, bg=PANEL)
        self.title("✏ Editar legendas")
        self.transient(master)
        self.geometry("960x640")
        self.minsize(780, 540)
        self.arquivo, self.ao_salvar = arquivo, ao_salvar
        self.segs = [[float(x[0]), float(x[1]), " ".join(str(x[2]).split()),
                      [tuple(w) for w in (x[3] if len(x) > 3 and x[3] else [])]] for x in segs]
        self.segs.sort(key=lambda x: x[0])
        self._idx, self._carregando, self._proc, self._mudou = None, False, None, False
        self.protocol("WM_DELETE_WINDOW", self._cancelar)

        topo = tk.Frame(self, bg=PANEL)
        topo.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(topo, text="Editar legendas", bg=PANEL, fg=TEXTO, font=(F, 13, "bold")).pack(side="left")
        self.lbl_cont = tk.Label(topo, text="", bg=PANEL, fg=ACCENT, font=FONTE_B)
        self.lbl_cont.pack(side="right")
        tk.Label(self, text="Escolha uma frase à esquerda, corrija o texto ou os tempos e clique em Aplicar. "
                            "As mudanças valem para o vídeo comum e para os Shorts.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=900).pack(
            fill="x", padx=16, pady=(2, 0))

        def entrada(pai, var, larg, centro=False):
            return tk.Entry(pai, textvariable=var, width=larg, bg=PANEL2, fg=TEXTO, insertbackground=TEXTO,
                            relief="flat", font=FONTE, justify="center" if centro else "left")

        busca = tk.Frame(self, bg=PANEL)
        busca.pack(fill="x", padx=16, pady=(10, 0))
        tk.Label(busca, text="Trocar em todas:", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        self.v_achar, self.v_novo = tk.StringVar(), tk.StringVar()
        entrada(busca, self.v_achar, 18).pack(side="left", padx=(6, 4), ipady=3)
        tk.Label(busca, text="por", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        entrada(busca, self.v_novo, 18).pack(side="left", padx=4, ipady=3)
        self.v_caso = tk.BooleanVar(value=False)
        tk.Checkbutton(busca, text="Maiúsc./minúsc.", variable=self.v_caso, bg=PANEL, fg=TEXTO,
                       selectcolor=PANEL2, activebackground=PANEL, activeforeground=TEXTO, font=FONTE_S,
                       highlightthickness=0, bd=0).pack(side="left", padx=6)
        Botao(busca, "Trocar tudo", self._trocar_tudo, "ghost", padx=10, pady=4).pack(side="left", padx=4)

        corpo = tk.Frame(self, bg=PANEL)
        corpo.pack(fill="both", expand=True, padx=16, pady=10)
        esq = tk.Frame(corpo, bg=PANEL2)
        esq.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(esq, orient="vertical")
        sb.pack(side="right", fill="y")
        self.lista = tk.Listbox(esq, bg=PANEL2, fg=TEXTO, font=FONTE_MONO, bd=0, highlightthickness=0,
                                activestyle="none", selectbackground="#164a4d", selectforeground=TEXTO,
                                exportselection=False, yscrollcommand=sb.set)
        self.lista.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb.config(command=self.lista.yview)
        self.lista.bind("<<ListboxSelect>>", self._selecionou)

        dire = tk.Frame(corpo, bg=PANEL, width=340)
        dire.pack(side="left", fill="y", padx=(14, 0))
        dire.pack_propagate(False)
        tempos = tk.Frame(dire, bg=PANEL)
        tempos.pack(fill="x")
        self.v_ini, self.v_fim = tk.StringVar(), tk.StringVar()
        tk.Label(tempos, text="Início", bg=PANEL, fg=MUDO, font=FONTE_S).grid(row=0, column=0, sticky="w")
        tk.Label(tempos, text="Fim", bg=PANEL, fg=MUDO, font=FONTE_S).grid(row=0, column=1, sticky="w", padx=(10, 0))
        entrada(tempos, self.v_ini, 11, True).grid(row=1, column=0, ipady=4)
        entrada(tempos, self.v_fim, 11, True).grid(row=1, column=1, padx=(10, 0), ipady=4)
        tk.Label(dire, text="Formato: 83.5  ou  1:23.5", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w").pack(
            fill="x", pady=(2, 0))
        tk.Label(dire, text="Texto da legenda", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
            fill="x", pady=(10, 2))
        self.txt = tk.Text(dire, height=6, wrap="word", bg=PANEL2, fg=TEXTO, insertbackground=TEXTO,
                           relief="flat", font=FONTE, highlightthickness=1, highlightbackground=BORDA,
                           highlightcolor=ACCENT, padx=6, pady=6)
        self.txt.pack(fill="x")
        self.txt.bind("<Control-Return>", lambda e: (self._aplicar_e_mostrar(), "break")[1])
        Botao(dire, "✔  Aplicar nesta frase", self._aplicar_e_mostrar, "primary", pady=6).pack(fill="x", pady=(8, 0))
        Botao(dire, "▶  Ouvir esta frase", self._ouvir, "ghost", pady=5).pack(fill="x", pady=(6, 0))
        l1 = tk.Frame(dire, bg=PANEL)
        l1.pack(fill="x", pady=(6, 0))
        Botao(l1, "✂ Dividir no cursor", self._dividir, "ghost", padx=6, pady=5).pack(
            side="left", fill="x", expand=True)
        Botao(l1, "⛓ Juntar c/ próxima", self._juntar, "ghost", padx=6, pady=5).pack(
            side="left", fill="x", expand=True, padx=(6, 0))
        l2 = tk.Frame(dire, bg=PANEL)
        l2.pack(fill="x", pady=(6, 0))
        Botao(l2, "➕ Nova frase", self._nova, "ghost", padx=6, pady=5).pack(side="left", fill="x", expand=True)
        Botao(l2, "🗑 Excluir", self._excluir, "ghost", padx=6, pady=5).pack(
            side="left", fill="x", expand=True, padx=(6, 0))
        tk.Label(dire, text="Dica: Ctrl+Enter aplica. Ao trocar de frase, o que você mudou é aplicado sozinho.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=320).pack(
            fill="x", pady=(10, 0))

        rod = tk.Frame(self, bg=PANEL)
        rod.pack(fill="x", padx=16, pady=(0, 14))
        Botao(rod, "✓  Salvar e fechar", self._salvar, "primary", padx=16, pady=7).pack(side="right")
        Botao(rod, "Cancelar", self._cancelar, "ghost", padx=14, pady=7).pack(side="right", padx=(0, 8))

        alvo = None
        if self.segs:
            alvo = min(self.segs, key=lambda x: 0 if x[0] <= t_atual <= x[1] else min(abs(x[0] - t_atual),
                                                                                     abs(x[1] - t_atual)))
        self._repintar(alvo)
        self.after(120, self.lift)

    # -- lista
    def _linha(self, i):
        ini, fim, txt, _w = self.segs[i]
        resumo = txt if len(txt) <= 44 else txt[:43] + "…"
        return f"{i + 1:<4}{tempo_curto(ini, 1):>7} → {tempo_curto(fim, 1):<7} {resumo}"

    def _repintar(self, alvo=None):
        self.segs.sort(key=lambda x: x[0])
        self._carregando = True
        self.lista.delete(0, "end")
        for i in range(len(self.segs)):
            self.lista.insert("end", self._linha(i))
        self._idx = None
        if alvo is not None:
            for k, sg in enumerate(self.segs):
                if sg is alvo:
                    self._idx = k
                    break
        if self._idx is not None:
            self.lista.selection_set(self._idx)
            self.lista.see(self._idx)
        self._carregar_campos()
        self.lbl_cont.config(text=f"{len(self.segs)} frases")
        self._carregando = False

    def _carregar_campos(self):
        self.txt.delete("1.0", "end")
        if self._idx is None:
            self.v_ini.set("")
            self.v_fim.set("")
            return
        ini, fim, texto, _w = self.segs[self._idx]
        self.v_ini.set(formatar_tempo_edicao(ini))
        self.v_fim.set(formatar_tempo_edicao(fim))
        self.txt.insert("1.0", texto)

    def _selecionou(self, _e=None):
        if self._carregando:
            return
        sel = self.lista.curselection()
        alvo = self.segs[sel[0]] if sel else None
        if self._idx is not None and alvo is not self.segs[self._idx]:
            atual = self.segs[self._idx]
            if not self._aplicar():
                self._repintar(atual)          # tempo inválido: continua nesta frase
                return
        self._repintar(alvo)

    # -- ações
    def _aplicar(self):
        """Grava na frase selecionada o que está nos campos. False se o tempo for inválido."""
        if self._idx is None:
            return True
        sg = self.segs[self._idx]
        ini = interpretar_tempo(self.v_ini.get())
        fim = interpretar_tempo(self.v_fim.get())
        texto = " ".join(self.txt.get("1.0", "end").split())
        if ini is None or fim is None or fim <= ini + 0.05:
            messagebox.showwarning("Tempo inválido",
                                   "Confira o início e o fim: use números como 83.5 ou 1:23.5, "
                                   "e o fim precisa ser maior que o início.", parent=self)
            return False
        if abs(ini - sg[0]) > 1e-6 or abs(fim - sg[1]) > 1e-6 or texto != sg[2]:
            sg[3] = refazer_palavras(ini, fim, texto, sg[3], sg[0], sg[1])
            sg[0], sg[1], sg[2] = ini, fim, texto
            self._mudou = True
        return True

    def _aplicar_e_mostrar(self):
        if self._idx is None:
            return
        atual = self.segs[self._idx]
        if self._aplicar():
            self._repintar(atual)

    def _ouvir(self):
        if self._idx is None or not self._aplicar():
            return
        _ini, _fim = self.segs[self._idx][0], self.segs[self._idx][1]
        self._parar_audio()
        try:
            self._proc = subprocess.Popen(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-ss", f"{max(_ini - 0.3, 0):.2f}",
                 "-t", f"{_fim - _ini + 0.6:.2f}", self.arquivo],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=FLAGS)
        except (FileNotFoundError, OSError):
            self._proc = None
            messagebox.showinfo("Ouvir", "ffplay não encontrado (ele vem junto com o ffmpeg).", parent=self)

    def _parar_audio(self):
        p, self._proc = self._proc, None
        if p is not None:
            try:
                p.kill()
            except Exception:
                pass

    def _dividir(self):
        if self._idx is None:
            return
        # lê o cursor ANTES de aplicar (recarregar o campo joga o cursor para o fim do texto)
        antes = " ".join(self.txt.get("1.0", "insert").split())
        depois = " ".join(self.txt.get("insert", "end").split())
        if not self._aplicar():
            return
        atual = self.segs[self._idx]
        partes = dividir_seg(atual, antes, depois)
        if not partes:
            messagebox.showinfo("Dividir", "Clique com o cursor no meio do texto, entre duas palavras, "
                                           "e depois em Dividir.", parent=self)
            return
        self.segs[self._idx:self._idx + 1] = list(partes)
        self._mudou = True
        self._repintar(partes[0])

    def _juntar(self):
        if self._idx is None or not self._aplicar():
            return
        if self._idx + 1 >= len(self.segs):
            messagebox.showinfo("Juntar", "Esta é a última frase: não há próxima para juntar.", parent=self)
            return
        junto = juntar_segs(self.segs[self._idx], self.segs[self._idx + 1])
        self.segs[self._idx:self._idx + 2] = [junto]
        self._mudou = True
        self._repintar(junto)

    def _nova(self):
        if self._idx is not None and not self._aplicar():
            return
        ini = self.segs[self._idx][1] if self._idx is not None else 0.0
        nova = [ini, ini + 2.0, "Nova legenda", refazer_palavras(ini, ini + 2.0, "Nova legenda")]
        self.segs.append(nova)
        self._mudou = True
        self._repintar(nova)
        self.txt.focus_set()
        self.txt.tag_add("sel", "1.0", "end")

    def _excluir(self):
        if self._idx is None:
            return
        i = self._idx
        del self.segs[i]
        self._mudou = True
        self._idx = None
        self._repintar(self.segs[min(i, len(self.segs) - 1)] if self.segs else None)

    def _trocar_tudo(self):
        achar = self.v_achar.get()
        if not achar:
            messagebox.showinfo("Trocar", "Digite o trecho que você quer trocar.", parent=self)
            return
        if self._idx is not None and not self._aplicar():
            return
        atual = self.segs[self._idx] if self._idx is not None else None
        novas, n = substituir_em_segs(self.segs, achar, self.v_novo.get(), bool(self.v_caso.get()))
        if not n:
            messagebox.showinfo("Trocar", f"Não encontrei “{achar}” nas legendas.", parent=self)
            return
        self.segs[:] = novas
        self._mudou = True
        self._repintar(atual)
        messagebox.showinfo("Trocar", f"{n} troca(s) feita(s).", parent=self)

    def _salvar(self):
        if self._idx is not None and not self._aplicar():
            return
        saida = [(x[0], x[1], x[2], list(x[3])) for x in self.segs if x[2].strip()]
        self._parar_audio()
        try:
            self.ao_salvar(saida)
        finally:
            self.destroy()

    def _cancelar(self):
        if self._mudou and not messagebox.askyesno("Editar legendas",
                                                   "Descartar as mudanças feitas nas legendas?", parent=self):
            return
        self._parar_audio()
        self.destroy()


class DialogoZoomPrevia(tk.Toplevel):
    """Mostra todos os efeitos de zoom animados, com o vídeo do projeto, lado a lado."""

    def __init__(self, master, arquivo, t0, efeito, intensidade, duracao,
                 ao_escolher, ao_intensidade, ao_duracao):
        super().__init__(master, bg=PANEL)
        self.title("Prévia dos efeitos de zoom")
        self.transient(master)
        self.arquivo, self.t0 = arquivo, t0
        self.intens, self.dur = intensidade, duracao
        self.sel = efeito
        self.ao_escolher, self.ao_intensidade, self.ao_duracao = ao_escolher, ao_intensidade, ao_duracao
        self.q = queue.Queue()
        self.geracao = 0
        self._deb = None
        self.cards = []
        W, H = PREV_ZOOM_W, PREV_ZOOM_H

        tk.Label(self, text="Prévia dos efeitos", bg=PANEL, fg=TEXTO,
                 font=(F, 13, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(self, text=f"Mostra {PREV_ZOOM_CORTES} cortes seguidos do seu vídeo a partir de "
                            f"{tempo_curto(t0, 1)}. Clique num efeito para escolhê-lo.",
                 bg=PANEL, fg=MUDO, font=FONTE_S).pack(anchor="w", padx=18)

        grade = tk.Frame(self, bg=PANEL)
        grade.pack(padx=12, pady=(8, 0))
        for i, (nome, desc) in enumerate(EFEITOS_ZOOM):
            caixa = tk.Frame(grade, bg=PANEL2, highlightthickness=2, cursor="hand2",
                             highlightbackground=ACCENT if i == efeito else BORDA)
            caixa.grid(row=i // 5, column=i % 5, padx=5, pady=5, sticky="n")
            cv = tk.Canvas(caixa, width=W, height=H, bg="#050506", highlightthickness=0,
                           cursor="hand2")
            cv.pack(padx=4, pady=(4, 0))
            img_id = cv.create_image(0, 0, anchor="nw")
            txt_id = cv.create_text(W / 2, H / 2, text="gerando...", fill=MUDO, font=FONTE_S)
            corte_id = cv.create_text(6, 5, anchor="nw", text="", fill=DOURADO, font=FONTE_S)
            l1 = tk.Label(caixa, text=nome, bg=PANEL2, fg=TEXTO, font=FONTE_B, cursor="hand2")
            l1.pack(pady=(4, 0))
            l2 = tk.Label(caixa, text=desc, bg=PANEL2, fg=MUDO, font=FONTE_S, cursor="hand2",
                          wraplength=W, justify="center")
            l2.pack(padx=4, pady=(0, 6))
            for w in (caixa, cv, l1, l2):
                w.bind("<Button-1>", lambda e, i=i: self._escolher(i))
            self.cards.append({"caixa": caixa, "cv": cv, "img": img_id, "txt": txt_id,
                               "corte": corte_id, "imgs": [], "idx": 0})

        ctl = tk.Frame(self, bg=PANEL)
        ctl.pack(fill="x", padx=18, pady=(6, 0))
        tk.Label(ctl, text="Intensidade", bg=PANEL, fg=TEXTO, font=FONTE).pack(side="left")
        self.lv_int = tk.Label(ctl, text=f"{intensidade * 100:.0f}%", bg=PANEL, fg=ACCENT,
                               font=FONTE_B, width=5)
        self.lv_int.pack(side="left")
        self.s_int = Slider(ctl, 0.02, 0.25, 0.01, intensidade, self._mudou_int)
        self.s_int.config(width=150)
        self.s_int.pack(side="left", padx=(0, 24))
        tk.Label(ctl, text="Duração do zoom", bg=PANEL, fg=TEXTO, font=FONTE).pack(side="left")
        self.lv_dur = tk.Label(ctl, text=f"{duracao:.1f} s", bg=PANEL, fg=ACCENT,
                               font=FONTE_B, width=6)
        self.lv_dur.pack(side="left")
        self.s_dur = Slider(ctl, 0.3, 3.0, 0.1, duracao, self._mudou_dur)
        self.s_dur.config(width=150)
        self.s_dur.pack(side="left")

        rodape = tk.Frame(self, bg=PANEL)
        rodape.pack(fill="x", padx=18, pady=14)
        self.lbl = tk.Label(rodape, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w")
        self.lbl.pack(side="left")
        Botao(rodape, "Fechar", self._fechar, "primary").pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.bind("<Escape>", lambda e: self._fechar())
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.after(100, self._poll)
        self.after(150, self._tick)
        self._gerar()

    # ---- geração em segundo plano
    def _gerar(self):
        self._deb = None
        self.geracao += 1
        g, t0, inten, dur = self.geracao, self.t0, self.intens, self.dur
        for c in self.cards:
            c["imgs"], c["idx"] = [], 0
            c["cv"].itemconfig(c["img"], image="")
            c["cv"].itemconfig(c["txt"], text="gerando...")
            c["cv"].itemconfig(c["corte"], text="")
        self.lbl.config(text="Gerando as prévias...")
        threading.Thread(target=self._t_gerar, args=(g, t0, inten, dur), daemon=True).start()

    def _t_gerar(self, g, t0, inten, dur):
        for i, (nome, _d) in enumerate(EFEITOS_ZOOM):
            if g != self.geracao:
                return
            try:
                quadros = previa_zoom_quadros(self.arquivo, t0, nome, inten, dur)
            except Exception as ex:
                log.warning("Prévia do zoom '%s' falhou", nome, exc_info=True)
                quadros, erro = [], str(ex)[-120:]
            else:
                erro = ""
            self.q.put(lambda i=i, qs=quadros, er=erro: self._pronto(g, i, qs, er))

    def _pronto(self, g, i, quadros, erro):
        if g != self.geracao or not self.winfo_exists():
            return
        c = self.cards[i]
        try:
            c["imgs"] = [tk.PhotoImage(data=f, format="PPM") for f in quadros]
        except tk.TclError:
            c["imgs"] = []
        if c["imgs"]:
            c["cv"].itemconfig(c["txt"], text="")
        else:
            c["cv"].itemconfig(c["txt"], text="erro na prévia", fill=VERMELHO)
        if i == len(self.cards) - 1:
            self.lbl.config(text="")

    def _poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(100, self._poll)

    def _tick(self):
        if not self.winfo_exists():
            return
        for c in self.cards:
            imgs = c["imgs"]
            if not imgs:
                continue
            c["idx"] = (c["idx"] + 1) % len(imgs)
            c["cv"].itemconfig(c["img"], image=imgs[c["idx"]])
            por_corte = max(len(imgs) // PREV_ZOOM_CORTES, 1)
            c["cv"].itemconfig(c["corte"],
                               text=f"corte {min(c['idx'] // por_corte + 1, PREV_ZOOM_CORTES)}")
        self.after(int(1000 / PREV_ZOOM_FPS), self._tick)

    # ---- interação
    def _escolher(self, i):
        self.sel = i
        for k, c in enumerate(self.cards):
            c["caixa"].config(highlightbackground=ACCENT if k == i else BORDA)
        self.ao_escolher(i)

    def _agendar(self):
        if self._deb:
            self.after_cancel(self._deb)
        self._deb = self.after(600, self._gerar)

    def _mudou_int(self, v):
        self.intens = v
        self.lv_int.config(text=f"{v * 100:.0f}%")
        self.ao_intensidade(v)
        self._agendar()

    def _mudou_dur(self, v):
        self.dur = v
        self.lv_dur.config(text=f"{v:.1f} s")
        self.ao_duracao(v)
        self._agendar()

    def _fechar(self):
        self.geracao += 1          # interrompe a geração em andamento
        self.destroy()


# ------------------------------------------------------------ aplicativo
class App:
    def __init__(self, root):
        self.root = root
        root.title("SilêncioCut")
        alt = min(900, max(root.winfo_screenheight() - 100, 600))
        larg = min(1360, max(root.winfo_screenwidth() - 40, 900))
        root.geometry(f"{larg}x{alt}+{max(0, (root.winfo_screenwidth() - larg) // 2)}+{max(0, (root.winfo_screenheight() - alt) // 2)}")
        self._maximizar_janela()
        root.after(60, self._maximizar_janela)     # de novo depois de a janela aparecer (garante)
        root.after(400, self._maximizar_janela)
        root.minsize(860, 540)
        root.configure(bg=BG)

        self.q = queue.Queue()
        self.arquivo = None
        self.musica_arquivo = None
        self.musica_dur = 0.0
        self.musica_picos = []
        self.musica_ini = 0.0          # início da música na timeline do projeto
        self.musica_fim = None         # fim da música na timeline (None = fim do vídeo)
        self.vid_ini = 0.0             # início do vídeo original (trim do projeto)
        self.vid_fim = None            # fim do vídeo original (None = duração total)
        self._mus_y = None
        self._voz_y = None
        self._mus_handles = None       # (x_esq, x_dir) handles de trim da música
        # faixas de áudio EXTRA (0 = "Áudio 2", 1 = "Áudio 3"): {arquivo, ini, fim, off, dur, picos, vol}
        self.audios_x = [None] * self.N_AUDIOS_X
        self._ax_y = [None] * self.N_AUDIOS_X
        self._ax_handles = [None] * self.N_AUDIOS_X
        self._ax_arr = None
        self._ax_k = 0
        self._vid_handles = None       # (x_esq, x_dir) handles de trim do vídeo original
        self.total = 0.0
        self.tem_video = False
        self.picos = []
        self.silencios = None
        self.trechos = []
        self.n_cortes = 0
        self.sel = None
        self.sel_trecho = None          # índice do trecho selecionado na timeline (corte manual)
        self.destaques = []             # [(inicio, fim, nota)] melhores momentos
        self.dest_motivos = []          # [[rótulos]] por que cada momento foi escolhido
        self.dest_titulos = []          # título customizado por Short (exportação)
        self.short_manual = None        # trechos do Short manual (aba 📱 Short); None = usa melhores momentos
        self.short_ini = None           # início marcado na aba 📱 Short
        self.short_fim = None           # fim marcado na aba 📱 Short
        self.webcam_fulls = []          # [(inicio, fim)] Webcam Full
        self.sel_full = None
        self.modo_webcam = False
        self.webcam_n = None
        self._cam_para_export = False
        self._cam_ini = None
        self.sel_tl = None              # clipe selecionado NA linha do tempo: ("video", i) | ("musica", None)
        self.sel_midia = {"video": None, "musica": None}   # caminho selecionado em cada biblioteca
        self._cards_midia = {"video": {}, "musica": {}}    # caminho -> card (miniatura)
        self.dest_sel = None
        self._dest_drag = None
        self.dest_dur = DESTAQUE_DUR_PADRAO
        self.dest_qtd = DESTAQUE_QTD_PADRAO
        self.dest_cena = True
        self.dest_whisper = False
        self._p916_live = None            # quadro 9:16 em movimento durante o play
        self._pq916 = None
        self.dest_cena_completa = False   # False = rápido (quadros-chave); True = completo (mais preciso, lento)
        self.shorts_legenda = bool(ler_config().get("shorts_legenda", False))  # False = só transcreve se o usuário ligar
        self.shorts_modo_unico = True
        self.dest_textos = []
        self._whisper_cache = {}          # caminho -> segs transcritos
        self._whisper_cobertura = {}      # caminho -> [(ini, fim)] já transcritos (ausente = arquivo todo)
        self._historico_undo = []         # pilha para Ctrl+Z
        self._historico_redo = []         # pilha para Ctrl+Y
        self.normalizar_voz = False
        self.auto_ducking = False
        self.estender_video = False      # estende o vídeo (último quadro) até o fim da música/áudios mais longos
        self.usar_gpu = nvenc_disponivel()
        self.shorts_legenda_y = 0.78      # posição vertical normalizada da legenda no Short (0..1)
        self.shorts_titulo_y = 0.03       # topo do título no Short (0..1 da altura; arrastável na prévia)
        self._drag_titulo_cam = False
        self._drag_titulo_dy = 0.0
        self._drag_legenda_cam = False
        self.shorts_tela = "preencher"    # tela do Short: "preencher" (zoom) | "completo" (vídeo inteiro ajustado)
        self.shorts_webcam_y = 0.0        # topo do bloco da webcam no Short (0..1 da altura; 0 = no topo)
        self._drag_webcam_cam = False
        self._drag_webcam_dy = 0.0
        self._drag_legenda_dy = 0.0
        cfg = ler_config()
        self.estilo_legenda = {**ESTILO_LEGENDA_PADRAO,
                               **{k: v for k, v in (cfg.get("estilo_legenda") or {}).items()
                                  if k in ESTILO_LEGENDA_PADRAO}}
        el = self.estilo_legenda
        self.estilo_titulo = {**ESTILO_TITULO_PADRAO, "fonte": el["fonte"], "cor_texto": el["cor_texto"],
                              "tamanho": min(max(int(el["tamanho"]) + 18, 48), 120),
                              "contorno": max(int(el["contorno"]), 6), "maiusculas": el["maiusculas"],
                              **{k: v for k, v in (cfg.get("estilo_titulo") or {}).items()
                                 if k in ESTILO_TITULO_PADRAO}}
        self.titulo_prev_idx = 0
        self._ignora_trace_titulo = False
        self._historico_titulo_undo = []
        self._historico_titulo_redo = []
        self._titulo_ultimo_valor = None
        self._titulo_ajuste_job = None
        self._historico_short_titulo_undo = []
        self._historico_short_titulo_redo = []
        self._short_titulo_ultimo_valor = ""
        self._ignora_trace_short_titulo = False
        self._dlg_fonte = None
        try:
            self.modelo_whisper = min(max(int(cfg.get("modelo_whisper", 0)), 0), len(MODELOS_WHISPER) - 1)
        except (TypeError, ValueError):
            self.modelo_whisper = 0
        cod_idiomas = [c for _r, c in IDIOMAS_WHISPER]
        self.idioma_whisper = cfg.get("idioma_whisper", IDIOMA_WHISPER_PADRAO)
        if self.idioma_whisper not in cod_idiomas:
            self.idioma_whisper = IDIOMA_WHISPER_PADRAO
        zc = cfg.get("zoom") if isinstance(cfg.get("zoom"), dict) else {}
        nomes_z = [e[0] for e in EFEITOS_ZOOM]
        self.zoom_efeito = nomes_z.index(zc["modo"]) if zc.get("modo") in nomes_z else 0
        try:
            self.zoom_intensidade = min(max(float(zc.get("intensidade", ZOOM_INTENSIDADE_PADRAO)), 0.02), 0.25)
            self.zoom_dur = min(max(float(zc.get("duracao", ZOOM_DURACAO_PADRAO)), 0.3), 3.0)
        except (TypeError, ValueError):
            self.zoom_intensidade, self.zoom_dur = ZOOM_INTENSIDADE_PADRAO, ZOOM_DURACAO_PADRAO
        self._whisper_modelos = {}        # caminho -> modelo usado na transcrição em cache
        self._whisper_idiomas = {}        # caminho -> idioma usado na transcrição em cache
        self._p916 = None                 # imagens reais da prévia 9:16
        self._p916_tok = 0
        self._wh_cache = None
        self.ocupado = False
        self._cancel_event = threading.Event()
        self._ffmpeg_holder = [None]
        self._exportando = False
        self._ram_pico = 0.0
        self._cpu_amostra = (None, None)
        self._cpu_pct = 0.0
        self.limiar = LIMIAR_PADRAO
        self.minimo = DURACAO_PADRAO
        self.margem = MARGEM_PADRAO
        self.vol_musica = VOLUME_MUSICA_PADRAO
        self.vol_voz = VOLUME_VOZ_PADRAO
        self.limiar_auto = False
        self._geom = (0, 1, 1)
        self.idx_res = 0
        self.v_ini = 0.0
        self.v_dur = 1.0
        self.pos = 0.0
        self._drag = None
        self._pan_tl = None
        self.zoom_v = 1.0
        self.pan = [0.5, 0.5]
        self._img = None
        self._aspecto = None
        self._req = None
        self._prev_ocupado = False
        self._prev_falhou = False
        self._lock = threading.Lock()
        self._pan_prev = None
        self.idx_fmt = 0
        self.kbps_normal = _kbps_valido(cfg.get("kbps_normal", 0))
        self.kbps_shorts = _kbps_valido(cfg.get("kbps_shorts", 0))
        self.leg_export = bool(cfg.get("leg_export", False))
        _lp = cfg.get("leg_export_pos")
        self.leg_export_pos = _lp if _lp in (0, 1, 2) else 0
        _c = cfg.get("codec")
        self.idx_codec = _c if isinstance(_c, int) and 0 <= _c < len(CODECS_VIDEO) else 0
        self.tocando = False
        self.pular = False
        self._play_id = 0
        self._pq = queue.Queue(maxsize=4)
        self._vproc = None
        self._audio = None
        self._tick_job = None
        self._deb = None
        self._deb_an = None
        self._clock0 = None
        self._t_inicio = 0.0
        self._avisou_audio = False
        self._audio_src = None
        self.biblioteca_videos = []                 # importados (só biblioteca, NÃO timeline)
        self.biblioteca_musicas = []                # músicas na biblioteca
        self._dl_ocupado = False                    # download de URL em andamento
        self._dl_cancel = threading.Event()
        self._dl_pasta = PASTA_DOWNLOADS
        self._dl_qual = 0
        self._dl_url_atual = ""                     # link da tentativa atual (sempre o do campo)
        self.videos, self.musicas = [], []          # o que está NA TIMELINE (clipes unidos)
        self._videos_ok, self._musicas_ok = [], []  # última lista que funcionou
        self._tmp_video = self._tmp_musica = None   # arquivos temporários da união
        self.video_durs = {}                        # caminho -> duração (cache)
        self.musica_durs = {}                       # caminho -> duração (cache)
        self.video_thumbs = {}                      # caminho -> PhotoImage
        # miniaturas dos quadros na faixa de vídeo da timeline
        self.mostrar_quadros = True
        self._fr_cache = {}          # (arquivo, passo, k) -> PhotoImage (None = falhou)
        self._fr_ordem = []          # ordem de criação (para limitar a memória)
        self._fr_pend = set()        # pedidos já enfileirados
        self._fr_fila = []           # pilha de pedidos (o mais recente é atendido primeiro)
        self._fr_vis = set()         # quadros visíveis agora (pedidos fora daqui são descartados)
        self._fr_tmp = []            # recortes de miniaturas das pontas (mantém referência)
        self._fr_lock = threading.Lock()
        self._fr_ativo = False
        self._fr_redesenho = None
        self._thumb_refs = []                       # evita GC das imagens
        self._midia_drag = None                     # arraste da mídia → timeline
        self.nome_projeto, self.pasta_projeto = "", ""
        self.juncoes = []                           # instantes onde um vídeo termina e outro começa
        self.musica_juncoes = []                    # instantes onde uma música termina e outra começa
        self._mus_deb = None
        self._mus_proc = None
        self._mus_t0 = 0.0
        self._mus_job = None
        self._drag_lista = None                     # (listbox, from_index) p/ arrastar e soltar

        self._estilos()
        self._ui()
        root.bind("<Control-o>", lambda e: self.importar())
        root.bind("<Control-s>", lambda e: self.salvar_projeto())
        # bind_all também recebe atalhos nas janelas flutuantes e em qualquer controle focado.
        root.bind_all("<Control-z>", self._atalho_desfazer, add="+")
        root.bind_all("<Control-y>", self._atalho_refazer, add="+")
        root.bind_all("<Control-Shift-z>", self._atalho_refazer, add="+")
        root.bind("<space>", lambda e: self.alternar_play())
        root.bind("<Delete>", self._tecla_apagar)
        root.bind("<BackSpace>", self._tecla_apagar)
        root.bind("<Escape>", lambda e: self._cam_cancelar())
        root.bind("<Control-l>", lambda e: self.abrir_log())
        root.bind("<F5>", lambda e: self.reiniciar_app())
        root.report_callback_exception = self._exc_tk
        root.bind("<Control-b>", lambda e: self.cortar_no_playhead())  # atalho estilo CapCut (blade)
        root.bind("<Left>", lambda e: self._mover_playhead_tecla(-1.0))
        root.bind("<Right>", lambda e: self._mover_playhead_tecla(1.0))
        root.bind("<Shift-Left>", lambda e: self._mover_playhead_tecla(-0.05))
        root.bind("<Shift-Right>", lambda e: self._mover_playhead_tecla(0.05))
        root.bind("<i>", lambda e: self._marcar_in_out("I"))
        root.bind("<I>", lambda e: self._marcar_in_out("I"))
        root.bind("<o>", lambda e: self._marcar_in_out("O"))
        root.bind("<O>", lambda e: self._marcar_in_out("O"))
        root.protocol("WM_DELETE_WINDOW", self._fechar)
        root.after(100, self._poll)
        root.after(300, self._checar_ffmpeg)
        root.after(400, self._checar_python)
        root.after(500, self._atualizar_recursos)

    def _estilos(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure("Cut.Horizontal.TProgressbar", troughcolor=BORDA, background=ACCENT,
                     bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT, thickness=6)
        st.configure("Horizontal.TScrollbar", background=BORDA, troughcolor=PANEL2,
                     bordercolor=PANEL2, arrowcolor=MUDO, lightcolor=BORDA, darkcolor=BORDA)
        st.configure("Vertical.TScrollbar", background=BORDA, troughcolor=PANEL2,
                     bordercolor=PANEL2, arrowcolor=MUDO, lightcolor=BORDA, darkcolor=BORDA)
        st.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2,
                     foreground=TEXTO, arrowcolor=ACCENT, bordercolor=BORDA,
                     lightcolor=BORDA, darkcolor=BORDA, padding=(8, 5))
        st.map("TCombobox", fieldbackground=[("readonly", PANEL2)],
               foreground=[("readonly", TEXTO)], selectbackground=[("readonly", PANEL2)],
               selectforeground=[("readonly", TEXTO)])
        st.configure("TCheckbutton", background=PANEL, foreground=TEXTO,
                     focuscolor=PANEL, padding=(3, 3))
        st.map("TCheckbutton", background=[("active", PANEL)],
               foreground=[("disabled", MUDO)])
    def painel(self, parent, titulo):
        f = tk.Frame(parent, bg=PANEL, highlightbackground=BORDA, highlightthickness=1)
        hd = tk.Frame(f, bg=PANEL)
        hd.pack(fill="x")
        tk.Label(hd, text=titulo, bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="nw").pack(
            side="left", anchor="n", padx=14, pady=(12, 10))
        f.hd_extra = tk.Frame(hd, bg=PANEL)       # espaço ao lado do título (ex.: barra de estilo do Short)
        f.hd_extra.pack(side="left", fill="x", expand=True, padx=(0, 10))
        tk.Frame(f, bg=BORDA, height=1).pack(fill="x")
        corpo = tk.Frame(f, bg=PANEL)
        corpo.pack(fill="both", expand=True, padx=14, pady=12)
        return f, corpo

    def _ui(self):
        r = self.root

        top = tk.Frame(r, bg=TOPO, height=52)
        top.pack(fill="x")
        top.pack_propagate(False)
        logo = tk.Canvas(top, width=30, height=30, bg=TOPO, highlightthickness=0)
        logo.pack(side="left", padx=(16, 8), pady=11)
        logo.create_rectangle(1, 1, 29, 29, fill=ACCENT, outline="")
        logo.create_text(15, 15, text="✂", fill="#001417", font=(F, 13, "bold"))
        tk.Label(top, text="SilêncioCut", bg=TOPO, fg=TEXTO, font=(F, 13, "bold")).pack(side="left")
        Botao(top, "Funções", self._mostrar_funcoes, "ghost", padx=9, pady=6).pack(
            side="left", padx=(10, 0), pady=8)
        self.btn_exportar = Botao(top, "Exportar", self.exportar, "primary")
        self.btn_exportar.pack(side="right", padx=(6, 16), pady=9)
        Botao(top, "Salvar .scut", self.salvar_projeto, "ghost", padx=10, pady=8).pack(side="right", padx=3, pady=9)
        Botao(top, "Abrir .scut", self.abrir_projeto, "ghost", padx=10, pady=8).pack(side="right", padx=3, pady=9)
        Botao(top, "↷", self.refazer, "ghost", padx=9, pady=8).pack(side="right", padx=2, pady=9)
        Botao(top, "↶", self.desfazer, "ghost", padx=9, pady=8).pack(side="right", padx=2, pady=9)
        Botao(top, "⟲ Reiniciar", self.reiniciar_app, "ghost", padx=10, pady=8).pack(side="right", padx=(3, 10), pady=9)
        self.lbl_titulo = tk.Label(top, text="Sem título", bg=TOPO, fg=MUDO, font=FONTE,
                                   anchor="center")
        self.lbl_titulo.pack(side="left", fill="x", expand=True, padx=(12, 12))

        base = tk.Frame(r, bg=TOPO, height=30)
        base.pack(side="bottom", fill="x")
        base.pack_propagate(False)
        self.lbl_status = tk.Label(base, text="Pronto. Importe um vídeo para começar.",
                                   bg=TOPO, fg=MUDO, font=FONTE_S, anchor="w")
        self.lbl_status.pack(side="left", padx=14)
        self.lbl_recursos = tk.Label(base, text="CPU: —  ·  RAM: —", bg=TOPO, fg=MUDO,
                                     font=FONTE_S, anchor="e")
        self.lbl_recursos.pack(side="right", padx=(0, 10))
        self.btn_cancelar = Botao(base, "Cancelar", self.cancelar_operacao, "ghost", padx=10, pady=2)
        self.prog = ttk.Progressbar(base, style="Cut.Horizontal.TProgressbar",
                                    length=200, mode="determinate", maximum=100)
        self.prog.pack(side="right", padx=(0, 8))

        r = self._container_principal()

        # Ajustes ocupa toda a altura da direita: assim cabe tudo sem precisar maximizar a janela
        dir_, d_corpo = self.painel(r, "Ajustes")
        dir_.config(width=250)
        self._dir_painel = dir_
        dir_.pack(side="right", fill="y", padx=(0, 8), pady=8)
        dir_.pack_propagate(False)
        self._ajustes_flut = False
        self._btn_ajustes_flut = Botao(dir_.hd_extra, "🗗 Janela", self._ajustes_flutuante, "ghost",
                                       padx=8, pady=2)
        self._btn_ajustes_flut.pack(side="right", pady=(9, 0))
        self._ui_ajustes(self._rolavel(dir_, d_corpo))

        tl, tl_corpo = self.painel(r, "Linha do tempo")
        tl.pack(side="bottom", fill="x", padx=8, pady=(0, 8))
        tl.config(height=260)
        tl.pack_propagate(False)
        tl_corpo.pack_configure(padx=0, pady=0)
        leg = tk.Frame(tl_corpo, bg=PANEL)
        leg.pack(fill="x", padx=14, pady=(8, 0))
        self.btn_analisar = Botao(leg, "Analisar silêncios", self.analisar, "primary", padx=12, pady=3)
        self.btn_analisar.pack(side="left", padx=(0, 10))
        self.btn_cortar = Botao(leg, "✂ Cortar", self.cortar_no_playhead, "ghost", padx=10, pady=3)
        self.btn_cortar.pack(side="left", padx=(0, 6))
        self.btn_apagar_trecho = Botao(leg, "🗑 Apagar", self.apagar_trecho_selecionado, "ghost", padx=10, pady=3)
        self.btn_apagar_trecho.pack(side="left", padx=(0, 10))
        for cor, txt in ((VERMELHO, "Silêncio"), (MANTIDO, "Mantido")):
            tk.Frame(leg, bg=cor, width=10, height=10).pack(side="left", padx=(0, 5))
            tk.Label(leg, text=txt, bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left", padx=(0, 10))

        ctl = tk.Frame(leg, bg=PANEL)
        ctl.pack(side="right")
        ctl.lift()

        def mini(parent, txt, cmd):
            return Botao(parent, txt, cmd, "ghost", padx=10, pady=1)

        mini(ctl, "?", self._ajuda_timeline).pack(side="right", padx=(6, 0))
        mini(ctl, "Ajustar", self._tl_ajustar).pack(side="right", padx=(6, 0))
        mini(ctl, "🎞 Quadros", self._alternar_quadros).pack(side="right", padx=(6, 0))
        mini(ctl, "+", lambda: self._zoom_tl(1.5)).pack(side="right", padx=(6, 0))
        self.lbl_zoom_tl = tk.Label(ctl, text="100%", bg=PANEL, fg=ACCENT, font=FONTE_B, width=6)
        self.lbl_zoom_tl.pack(side="right", padx=(6, 0))
        mini(ctl, "−", lambda: self._zoom_tl(1 / 1.5)).pack(side="right", padx=(6, 0))
        tk.Label(ctl, text="Zoom", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="right")

        self.tl = tk.Canvas(tl_corpo, bg=PANEL, highlightthickness=0, height=175)
        # barra vertical (sobe/desce a linha do tempo quando há faixas demais para a altura da janela);
        # só aparece quando é necessária
        self._tl_sb = ttk.Scrollbar(tl_corpo, orient="vertical", command=self.tl.yview)
        self.tl.configure(yscrollcommand=self._tl_sb.set)
        self._tl_sb_visivel = False
        self._tl_h_cont = 0
        self.tl.pack(fill="both", expand=True)
        self.tl.bind("<Configure>", lambda e: self._desenhar_timeline())
        _cv = self._ev_cv      # converte o y do mouse (tela) para o y do canvas rolado
        self.tl.bind("<Motion>", lambda e: self._playhead(_cv(e)))
        self.tl.bind("<Leave>", lambda e: (self.tl.delete("head"), self.tl.config(cursor="")))
        self.tl.bind("<ButtonPress-1>", lambda e: self._tl_clique(_cv(e)))
        self.tl.bind("<B1-Motion>", lambda e: self._tl_arrasto(_cv(e)))
        self.tl.bind("<ButtonRelease-1>", lambda e: self._tl_soltar(_cv(e)))
        for b in ("2", "3"):
            self.tl.bind(f"<ButtonPress-{b}>", lambda e: self._tl_pan_ini(_cv(e)))
            self.tl.bind(f"<B{b}-Motion>", lambda e: self._tl_pan_mov(_cv(e)))
        # clique direito (sem arrastar) = menu para criar um Short manual neste ponto
        self.tl.bind("<ButtonRelease-3>", lambda e: self._tl_menu_solta(_cv(e)))
        if sys.platform == "darwin":
            self.tl.bind("<ButtonRelease-2>", lambda e: self._tl_menu_solta(_cv(e)))
            self.tl.bind("<Control-ButtonPress-1>", lambda e: self._tl_menu_solta(_cv(e)))
        self.tl.bind("<MouseWheel>", self._roda_tl)
        self.tl.bind("<Button-4>", self._roda_tl)
        self.tl.bind("<Button-5>", self._roda_tl)

        corpo = tk.Frame(r, bg=BG)
        corpo.pack(fill="both", expand=True, padx=8, pady=8)

        esq, e_corpo = self.painel(corpo, "Mídia")
        esq.config(width=240)
        esq.pack(side="left", fill="y")
        esq.pack_propagate(False)
        self._ui_midia(e_corpo)

        cen, c_corpo = self.painel(corpo, "Player")
        self._painel_player = cen
        cen.pack(side="left", fill="both", expand=True, padx=8)
        self._ui_player(c_corpo)

    def _mostrar_funcoes(self):
        atual = getattr(self, "_dlg_funcoes", None)
        if atual is not None:
            try:
                if atual.winfo_exists():
                    atual.deiconify()
                    atual.lift()
                    atual.focus_force()
                    return
            except tk.TclError:
                pass

        dlg = tk.Toplevel(self.root)
        self._dlg_funcoes = dlg
        dlg.title("Funções do SilêncioCut")
        dlg.configure(bg=BG)
        dlg.geometry("720x700")
        dlg.minsize(520, 420)
        dlg.transient(self.root)

        topo = tk.Frame(dlg, bg=TOPO, padx=18, pady=14)
        topo.pack(fill="x")
        tk.Label(topo, text="O que você pode fazer", bg=TOPO, fg=TEXTO,
                 font=(F, 15, "bold"), anchor="w").pack(fill="x")
        tk.Label(topo, text="Guia das funções organizado por modo de uso.", bg=TOPO, fg=MUDO,
                 font=FONTE_S, anchor="w").pack(fill="x", pady=(3, 0))

        corpo = tk.Frame(dlg, bg=BG)
        corpo.pack(fill="both", expand=True, padx=14, pady=12)
        cv = tk.Canvas(corpo, bg=BG, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(corpo, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        conteudo = tk.Frame(cv, bg=BG)
        janela = cv.create_window(0, 0, window=conteudo, anchor="nw")
        conteudo.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(janela, width=e.width))

        modos = [
            ("1 · Edição de vídeo", [
                "Importar vídeos e organizar a biblioteca.",
                "Montar a sequência na linha do tempo, juntar clipes, aparar pontas e cortar no playhead.",
                "Desfazer/refazer, salvar e abrir projetos .scut.",
            ]),
            ("2 · Remover silêncios", [
                "Analisar o áudio para encontrar pausas e silêncios.",
                "Ajustar limiar, duração mínima e margem antes/depois da fala.",
                "Manter ou remover trechos e revisar o resultado na linha do tempo.",
            ]),
            ("3 · Melhores momentos", [
                "Encontrar trechos fortes usando volume, empolgação da voz, fala e mudanças de cena.",
                "Opcionalmente usar transcrição para ajudar a pontuar o que foi dito.",
                "Ver a lista ranqueada, pular para cada trecho e manter só os melhores.",
            ]),
            ("4 · Shorts", [
                "Criar Shorts dos melhores momentos ou marcar um trecho manual na timeline.",
                "Escolher durações rápidas, formato vertical 9:16 e posição da webcam.",
                "Adicionar título e legendas, ajustar aparência e exportar um Short ou vários separados.",
            ]),
            ("5 · Músicas e áudio", [
                "Importar músicas, adicionar faixas à timeline e ajustar volume.",
                "Usar mais de uma faixa de áudio, controlar a música sem abafar a voz e organizar transições.",
                "Buscar e baixar áudio do YouTube pela biblioteca de músicas.",
            ]),
            ("6 · Baixar vídeos", [
                "Baixar vídeos por link de sites compatíveis com yt-dlp e adicionar à biblioteca.",
                "Escolher resolução, taxa de bits máxima, pasta de destino e cookies do navegador.",
                "Também baixar apenas o áudio em MP3.",
            ]),
            ("7 · Live e clipes", [
                "Gravar uma live sem recodificar e cortar os últimos segundos ou minutos em clipes.",
                "Detectar picos de som e de chat para criar clipes automáticos.",
                "Programar clipes por intervalo, gerar títulos e enviar os resultados à biblioteca ou ao modo Short.",
            ]),
            ("8 · Legendas e exportação", [
                "Gerar legendas automáticas com reconhecimento de fala e escolher posição, fonte e estilo.",
                "Exportar o vídeo editado ou Shorts com resolução, formato, codec, aceleração disponível e taxa de bits.",
                "Aplicar zoom dinâmico nos cortes e abrir os painéis de ajustes em janelas flutuantes.",
            ]),
        ]
        for titulo, itens in modos:
            card = tk.Frame(conteudo, bg=PANEL, highlightbackground=BORDA, highlightthickness=1)
            card.pack(fill="x", pady=(0, 9))
            tk.Label(card, text=titulo, bg=PANEL, fg=ACCENT, font=FONTE_B,
                     anchor="w").pack(fill="x", padx=13, pady=(10, 5))
            for item in itens:
                tk.Label(card, text="•  " + item, bg=PANEL, fg=TEXTO, font=FONTE_S,
                         anchor="w", justify="left", wraplength=630).pack(
                             fill="x", padx=15, pady=(0, 5))
            tk.Frame(card, bg=PANEL, height=5).pack()

        rodape = tk.Frame(dlg, bg=BG)
        rodape.pack(fill="x", padx=14, pady=(0, 12))
        Botao(rodape, "Fechar", dlg.destroy, "ghost", padx=14, pady=6).pack(side="right")
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)

    def _ajuda_timeline(self):
        messagebox.showinfo(
            "Dicas da linha do tempo",
            "• Roda do mouse: zoom na linha do tempo\n"
            "• Shift + roda: mover para os lados (ou botão do meio e arraste)\n"
            "• Arraste a linha laranja (voz) ou o volume da música para ajustar o volume\n"
            "• Clique nos clipes de vídeo/música ou nos trechos mantidos para selecionar\n"
            "• Arraste as pontas brancas para aparar\n"
            "• Ctrl+B corta no playhead · Delete apaga o selecionado\n"
            "• I / O marcam início e fim do vídeo · ← → movem o playhead\n"
            "• 🎞 Quadros: liga/desliga as miniaturas do vídeo na linha do tempo")

    def _container_principal(self):
        MIN_W, MIN_H = 860, 520
        self._rolagem = (False, False)
        area = tk.Frame(self.root, bg=BG)
        area.pack(fill="both", expand=True)
        area.grid_rowconfigure(0, weight=1)
        area.grid_columnconfigure(0, weight=1)
        cv = tk.Canvas(area, bg=BG, highlightthickness=0, xscrollincrement=20, yscrollincrement=20)
        cv.grid(row=0, column=0, sticky="nsew")
        vsb = ttk.Scrollbar(area, orient="vertical", command=cv.yview)
        hsb = ttk.Scrollbar(area, orient="horizontal", command=cv.xview)
        cv.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        inner = tk.Frame(cv, bg=BG)
        janela = cv.create_window(0, 0, window=inner, anchor="nw")

        def ajustar(_e=None):
            aw, ah = area.winfo_width(), area.winfo_height()
            if aw < 50 or ah < 50:
                return
            nv, nh = ah < MIN_H, aw < MIN_W
            if nv and not nh and aw - 16 < MIN_W:
                nh = True
            if nh and not nv and ah - 16 < MIN_H:
                nv = True
            w = max(aw - (16 if nv else 0), MIN_W)
            h = max(ah - (16 if nh else 0), MIN_H)
            cv.itemconfigure(janela, width=w, height=h)
            cv.configure(scrollregion=(0, 0, w, h))
            if nv:
                vsb.grid(row=0, column=1, sticky="ns")
            else:
                vsb.grid_remove()
                cv.yview_moveto(0)
            if nh:
                hsb.grid(row=1, column=0, sticky="ew")
            else:
                hsb.grid_remove()
                cv.xview_moveto(0)
            self._rolagem = (nv, nh)

        area.bind("<Configure>", ajustar)

        def roda(e):
            try:
                alvo = self.root.winfo_containing(e.x_root, e.y_root)
            except Exception:
                return
            livres = (getattr(self, "tl", None), getattr(self, "lista", None), getattr(self, "lista_videos", None),
                      getattr(self, "lista_musicas", None),
                      getattr(self, "mon", None), getattr(self, "_dir_painel", None))
            dentro = False
            while alvo is not None:
                if any(alvo is x for x in livres if x is not None):
                    return
                if alvo is inner:
                    dentro = True
                    break
                alvo = alvo.master
            if not dentro:
                return
            nv, nh = self._rolagem
            passo = -3 if (e.num == 4 or e.delta > 0) else 3
            if nh and (e.state & 0x0001 or not nv):
                cv.xview_scroll(passo, "units")
            elif nv:
                cv.yview_scroll(passo, "units")

        self.root.bind_all("<MouseWheel>", roda, add="+")
        self.root.bind_all("<Button-4>", roda, add="+")
        self.root.bind_all("<Button-5>", roda, add="+")
        return inner

    def _rolavel(self, painel, corpo):
        corpo.pack_configure(padx=0, pady=0)
        sb = ttk.Scrollbar(corpo, orient="vertical")
        cv = tk.Canvas(corpo, bg=PANEL, highlightthickness=0, yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.config(command=cv.yview)
        interno = tk.Frame(cv, bg=PANEL)
        janela = cv.create_window(14, 0, window=interno, anchor="nw")

        def ajustar(_e=None):
            cv.itemconfigure(janela, width=cv.winfo_width() - 28)
            cv.configure(scrollregion=(0, 0, 0, interno.winfo_reqheight() + 40))
            precisa = interno.winfo_reqheight() + 40 > cv.winfo_height()
            if precisa and not sb.winfo_ismapped():
                sb.pack(side="right", fill="y", before=cv)
            elif not precisa and sb.winfo_ismapped():
                sb.pack_forget()
                cv.yview_moveto(0)

        interno.bind("<Configure>", ajustar)
        cv.bind("<Configure>", ajustar)
        interno.pack_configure()
        interno.configure(padx=0)
        cv.configure(xscrollincrement=1)

        def roda(e):
            w = self.root.winfo_containing(e.x_root, e.y_root)
            while w is not None and w is not painel:
                w = w.master
            if w is None or not sb.winfo_ismapped():
                return
            passo = -1 if (e.num == 4 or e.delta > 0) else 1
            cv.yview_scroll(passo * 2, "units")

        self.root.bind_all("<MouseWheel>", roda, add="+")
        self.root.bind_all("<Button-4>", roda, add="+")
        self.root.bind_all("<Button-5>", roda, add="+")
        return interno

    def _ui_midia(self, p):
        self.chips_abas = Chips(p, ["Vídeos", "Músicas", "Silêncios", "★ Melhores", "📹 Full", "⬇ Baixar", "🔴 Live",
                                 "📱 Short", "💬 Legendas"], 0, self._aba, colunas=3)
        self.chips_abas.pack(fill="x", pady=(0, 10))
        area = tk.Frame(p, bg=PANEL)
        area.pack(fill="both", expand=True)
        self._abas_area = area
        fv, fm, fs, fd, ff, fb, fl, fsh, fleg = (tk.Frame(area, bg=PANEL) for _ in range(9))
        self._abas = [fv, fm, fs, fd, ff, fb, fl, fsh, fleg]
        self._abas_titulos = ["Vídeos", "Músicas", "Silêncios", "Melhores momentos", "Vídeo completo",
                              "Baixar", "Live", "Short", "Legendas"]
        self._abas_flutuantes = {}
        self._abas_placeholders = {}
        self._abas_auto_flutuar = False

        def caixa_lista(pai, **kw):
            caixa = tk.Frame(pai, bg=PANEL2)
            caixa.pack(fill="both", expand=True, pady=(8, 0))
            sb = ttk.Scrollbar(caixa, orient="vertical")
            sb.pack(side="right", fill="y")
            lb = tk.Listbox(caixa, bg=PANEL2, fg=TEXTO, font=FONTE_MONO, bd=0,
                            highlightthickness=0, activestyle="none",
                            selectbackground="#164a4d", selectforeground=TEXTO,
                            yscrollcommand=sb.set, **kw)
            lb.pack(side="left", fill="both", expand=True, padx=4, pady=4)
            sb.config(command=lb.yview)
            return lb

        # --- vídeos (miniaturas + lista)
        Botao(fv, "＋  Adicionar vídeos", self.importar, "primary").pack(fill="x")
        self._thumbs_vid_frame, self._thumbs_vid_inner = self._caixa_thumbs(fv)
        self.lista_videos = caixa_lista(fv, exportselection=False, selectmode="extended")
        self.lista_videos.bind("<Double-Button-1>", self._duplo_video)
        self.lista_videos.bind("<<ListboxSelect>>", lambda e: self._lista_sel_midia("video"))
        self.lista_videos.bind("<ButtonPress-1>", lambda e: self._lista_drag_ini(e, "videos"))
        self.lista_videos.bind("<B1-Motion>", lambda e: self._lista_drag_mov(e, "videos"))
        self.lista_videos.bind("<ButtonRelease-1>", lambda e: self._lista_drag_fim(e, "videos"))
        linha = tk.Frame(fv, bg=PANEL)
        linha.pack(fill="x", pady=(8, 0))
        Botao(linha, "▲", lambda: self.mover_video(-1), "ghost", padx=8, pady=4).pack(side="left")
        Botao(linha, "▼", lambda: self.mover_video(1), "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        Botao(linha, "🗑", self.remover_video, "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        Botao(linha, "Limpar", self.limpar_videos, "ghost", padx=8, pady=4).pack(side="right")
        self.lbl_info = tk.Label(fv, text="Biblioteca: importe e arraste para a timeline", bg=PANEL, fg=MUDO, font=FONTE_S,
                                 anchor="w", justify="left", wraplength=200)
        self.lbl_info.pack(fill="x", pady=(8, 0))
        tk.Label(fv, text="Importar = biblioteca · Arrastar miniatura = junta na timeline", bg=PANEL, fg=MUDO,
                 font=FONTE_S, anchor="w", justify="left", wraplength=200).pack(fill="x", pady=(2, 0))
        tk.Label(fv, text="Na timeline (ordem dos clipes):", bg=PANEL, fg=TEXTO, font=FONTE_S,
                 anchor="w").pack(fill="x", pady=(6, 0))

        # --- músicas (miniaturas + lista)
        Botao(fm, "♫  Adicionar músicas", self.importar_musica, "primary").pack(fill="x")
        Botao(fm, "⬇  Baixar do YouTube", self.baixar_youtube, "ghost", pady=5).pack(fill="x", pady=(6, 0))
        # Faixas de áudio extra (Áudio 2 / Áudio 3): ficam no TOPO do painel para não sumirem
        # quando a janela é baixa. Cada coluna: botão (adicionar/trocar) + ✕ (remover).
        self.btn_ax = []
        self.lbl_ax = [None, None]
        lin_ax = tk.Frame(fm, bg=PANEL)
        lin_ax.pack(fill="x", pady=(6, 0))
        lin_ax.grid_columnconfigure(0, weight=1, uniform="ax")
        lin_ax.grid_columnconfigure(1, weight=1, uniform="ax")
        for _k in range(self.N_AUDIOS_X):
            cel = tk.Frame(lin_ax, bg=PANEL)
            cel.grid(row=0, column=_k, sticky="ew", padx=(0, 4) if _k == 0 else (0, 0))
            b_add = Botao(cel, f"🎧 + {self.ROT_AX[_k]}",
                          (self.adicionar_audio2, self.adicionar_audio3)[_k], "ghost", padx=4, pady=5)
            b_add.pack(side="left", fill="x", expand=True)
            Botao(cel, "✕", (self.remover_audio2, self.remover_audio3)[_k], "ghost",
                  padx=6, pady=5).pack(side="left", padx=(2, 0))
            self.btn_ax.append(b_add)
        self._thumbs_mus_frame, self._thumbs_mus_inner = self._caixa_thumbs(fm)
        self.lista_musicas = caixa_lista(fm, exportselection=False, selectmode="extended")
        self.lista_musicas.bind("<Double-Button-1>", self._duplo_musica)
        self.lista_musicas.bind("<<ListboxSelect>>", lambda e: self._lista_sel_midia("musica"))
        self.lista_musicas.bind("<ButtonPress-1>", lambda e: self._lista_drag_ini(e, "musicas"))
        self.lista_musicas.bind("<B1-Motion>", lambda e: self._lista_drag_mov(e, "musicas"))
        self.lista_musicas.bind("<ButtonRelease-1>", lambda e: self._lista_drag_fim(e, "musicas"))
        linha = tk.Frame(fm, bg=PANEL)
        linha.pack(fill="x", pady=(8, 0))
        Botao(linha, "▲", lambda: self.mover_musica(-1), "ghost", padx=8, pady=4).pack(side="left")
        Botao(linha, "▼", lambda: self.mover_musica(1), "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        Botao(linha, "🗑", self.remover_musica, "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        Botao(linha, "Limpar", self.limpar_musicas, "ghost", padx=8, pady=4).pack(side="right")
        self.btn_ouvir_musica = Botao(fm, "▶  Ouvir músicas", self.alternar_prev_musica, "ghost", pady=5)
        self.btn_ouvir_musica.pack(fill="x", pady=(8, 0))
        self.lbl_musica = tk.Label(fm, text="Nenhuma música selecionada", bg=PANEL, fg=MUDO,
                                   font=FONTE_S, anchor="w", justify="left", wraplength=200)
        self.lbl_musica.pack(fill="x", pady=(6, 0))
        tk.Label(fm, text="Arraste a miniatura para a timeline · Playlist em sequência", bg=PANEL,
                 fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=200).pack(fill="x", pady=(2, 0))

        # --- silêncios
        caixa = tk.Frame(fs, bg=PANEL2)
        caixa.pack(fill="both", expand=True)
        sb = ttk.Scrollbar(caixa, orient="vertical")
        sb.pack(side="right", fill="y")
        self.lista = tk.Listbox(caixa, bg=PANEL2, fg=TEXTO, font=FONTE_MONO, bd=0,
                                highlightthickness=0, activestyle="none",
                                selectbackground="#164a4d", selectforeground=TEXTO,
                                yscrollcommand=sb.set)
        self.lista.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb.config(command=self.lista.yview)
        self.lista.bind("<<ListboxSelect>>", self._selecionou)

        # --- melhores momentos
        tk.Label(fd, text="Melhores momentos (ordenados por nota ★)", bg=PANEL, fg=MUDO, font=FONTE_S,
                 anchor="w", justify="left", wraplength=200).pack(fill="x", pady=(0, 6))
        caixa_d = tk.Frame(fd, bg=PANEL2)
        caixa_d.pack(fill="both", expand=True)
        sb_d = ttk.Scrollbar(caixa_d, orient="vertical")
        sb_d.pack(side="right", fill="y")
        self.lista_dest = tk.Listbox(caixa_d, bg=PANEL2, fg=DOURADO, font=FONTE_MONO, bd=0,
                                     highlightthickness=0, activestyle="none", exportselection=False,
                                     selectbackground="#4d3d10", selectforeground=TEXTO,
                                     yscrollcommand=sb_d.set)
        self.lista_dest.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb_d.config(command=self.lista_dest.yview)
        self.lista_dest.bind("<<ListboxSelect>>", self._selecionou_dest)
        self.lista_dest.bind("<Double-Button-1>", self._duplo_dest)
        self._dest_ordem_lista = []
        linha_dest = tk.Frame(fd, bg=PANEL)
        linha_dest.pack(fill="x", pady=(6, 0))
        Botao(linha_dest, "🗑 Apagar momento", self.apagar_destaque_selecionado, "ghost",
              padx=8, pady=4).pack(side="left")
        Botao(linha_dest, "Limpar todos", self.limpar_destaques_ui, "ghost",
              padx=8, pady=4).pack(side="right")
        tk.Label(fd, text="Clique = ir · Duplo clique = tocar · 🗑 = apaga o selecionado",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=200).pack(fill="x", pady=(6, 0))

        # --- Webcam Full
        tk.Label(ff, text="Webcam Full (export normal e Shorts)", bg=PANEL, fg=MUDO,
                 font=FONTE_S, anchor="w", wraplength=200).pack(fill="x", pady=(0, 6))
        Botao(ff, "📷 Definir área da webcam", self.definir_area_webcam, "ghost", pady=5).pack(fill="x")
        self.btn_webcam_full = Botao(ff, "📹 Marcar trecho selecionado", self.marcar_webcam_full,
                                     "primary", pady=5)
        self.btn_webcam_full.pack(fill="x", pady=(6, 0))
        Botao(ff, "Limpar todos", self.limpar_webcam_fulls, "ghost", pady=4).pack(fill="x", pady=(6, 0))
        tk.Label(ff, text="😜 Efeito de rosto (webcam / vídeo)", bg=PANEL, fg=MUDO, font=FONTE_S,
                 anchor="w").pack(fill="x", pady=(8, 2))
        self.chips_fx_a = Chips(ff, [e[0] for e in EFEITOS_ROSTO], CAM_FX, self._mudou_efeito_rosto,
                                bg=PANEL, colunas=2)
        self.chips_fx_a.pack(fill="x")
        self.chips_fxi_a = Chips(ff, ["Leve", "Médio", "Forte"], CAM_FX_INT, self._mudou_fx_int, bg=PANEL)
        self.chips_fxi_a.pack(fill="x", pady=(4, 0))
        lt = tk.Frame(ff, bg=PANEL)
        lt.pack(fill="x", pady=(6, 0))
        self.chave_fx_tudo = Chave(lt, self._ligou_fx_tudo)
        self.chave_fx_tudo.pack(side="left", padx=(0, 6))
        tk.Label(lt, text="Aplicar no vídeo inteiro (export normal, vídeo só de rosto)", bg=PANEL, fg=TEXTO,
                 font=FONTE_S, anchor="w", justify="left", wraplength=170).pack(side="left", fill="x", expand=True)
        caixa_f = tk.Frame(ff, bg=PANEL2)
        caixa_f.pack(fill="both", expand=True, pady=(8, 0))
        sb_f = ttk.Scrollbar(caixa_f, orient="vertical")
        sb_f.pack(side="right", fill="y")
        self.lista_full = tk.Listbox(caixa_f, bg=PANEL2, fg=FULL_CAM, font=FONTE_MONO, bd=0,
                                     highlightthickness=0, activestyle="none", exportselection=False,
                                     selectbackground="#3d2a5c", selectforeground=TEXTO,
                                     yscrollcommand=sb_f.set)
        self.lista_full.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb_f.config(command=self.lista_full.yview)
        self.lista_full.bind("<<ListboxSelect>>", self._selecionou_full)
        self.lista_full.bind("<Double-Button-1>", self._duplo_full)
        self.lbl_webcam_area = tk.Label(ff, text="Área da webcam: não definida", bg=PANEL, fg=MUDO,
                                        font=FONTE_S, anchor="w", wraplength=200)
        self.lbl_webcam_area.pack(fill="x", pady=(6, 0))
        tk.Label(ff, text="Dica: clique de novo num trecho já selecionado "
                          "na faixa Resultado para marcar/desmarcar Full.\n"
                          "1) Defina a área da webcam\n"
                          "2) Clique no trecho (Resultado) uma vez para selecionar\n"
                          "3) Clique de novo no mesmo trecho = Webcam Full",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=200).pack(fill="x", pady=(6, 0))

        # --- baixar vídeo por link (YouTube / Twitch)
        self._ui_baixar(fb, fl)
        self._ui_short_manual(fsh)
        self._ui_legendas(fleg)
        self._aba(0)
        self._abas_auto_flutuar = True

    def _ui_baixar(self, fb0, fl0):
        cfg = ler_config()
        self._live_proc = None
        self._live_iniciando = False
        self._live_clipando = False
        self._live_parar = threading.Event()
        self._live_short_pendente = None
        self._live_segdur = {}
        self._live_auto_stop = None
        self._live_chat = None
        self._live_chat_alvo = (None, None)
        self._live_auto_n = 0
        self._live_auto_on = bool(cfg.get("live_auto", False))
        self._live_auto_tam = min(max(int(cfg.get("live_auto_tam", 1)), 0), len(LIVE_TAMANHOS) - 1)
        _kb = _kbps_valido(cfg.get("live_kbps", 0))
        self._live_kbps_i = TAXAS_KBPS.index(_kb) if _kb in TAXAS_KBPS else 0
        global LIVE_CLIPE_KBPS
        LIVE_CLIPE_KBPS = TAXAS_KBPS[self._live_kbps_i]
        self._live_auto_sens = min(max(int(cfg.get("live_auto_sens", 1)), 0), len(LIVE_SENS_NOMES) - 1)
        self._live_per_on = bool(cfg.get("live_per", False))
        try:
            self._live_per_min = min(max(int(float(cfg.get("live_per_min", 10))), 1), 120)
        except (TypeError, ValueError):
            self._live_per_min = 10
        self._live_per_titulo = bool(cfg.get("live_per_titulo", True))
        self._live_per_stop = None
        self._live_per_n = 0
        pasta = cfg.get("dl_pasta")
        if isinstance(pasta, str) and pasta:
            self._dl_pasta = pasta
        nomes_dl = [n for n, _ in QUALIDADES_DL]
        q = cfg.get("dl_qual_nome")          # guarda o NOME (a lista ganhou 2K/4K e os índices mudaram)
        if q in nomes_dl:
            self._dl_qual = nomes_dl.index(q)
        else:
            antigo = {0: "Melhor", 1: "1080p", 2: "720p", 3: "480p", 4: "Áudio"}.get(cfg.get("dl_qualidade"))
            self._dl_qual = nomes_dl.index(antigo) if antigo in nomes_dl else 0
        _dl_kbps = _kbps_valido(cfg.get("dl_kbps", 0))
        self._dl_kbps_i = TAXAS_KBPS.index(_dl_kbps) if _dl_kbps in TAXAS_KBPS else 0

        # área rolável (uma por aba): o painel é baixo e nem tudo cabe
        def area_rolavel(pai):
            cv = tk.Canvas(pai, bg=PANEL, highlightthickness=0, bd=0)
            sb = ttk.Scrollbar(pai, orient="vertical", command=cv.yview)
            cv.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            cv.pack(side="left", fill="both", expand=True)
            interno = tk.Frame(cv, bg=PANEL)
            janela = cv.create_window(0, 0, window=interno, anchor="nw")
            interno.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
            cv.bind("<Configure>", lambda e: cv.itemconfigure(janela, width=e.width))

            def roda(e):
                w = self.root.winfo_containing(e.x_root, e.y_root)
                while w is not None and w is not cv:
                    w = w.master
                if w is None:
                    return
                cv.yview_scroll(-1 if (e.num == 4 or e.delta > 0) else 1, "units")

            self.root.bind_all("<MouseWheel>", roda, add="+")
            self.root.bind_all("<Button-4>", roda, add="+")
            self.root.bind_all("<Button-5>", roda, add="+")
            return interno

        raiz_dl = area_rolavel(fb0)          # aba ⬇ Baixar
        raiz_live = area_rolavel(fl0)        # aba 🔴 Live
        bloco_dl = tk.Frame(raiz_dl, bg=PANEL)
        bloco_live = tk.Frame(raiz_live, bg=PANEL)
        self._blocos_baixar = {}
        self._blocos_flut = {}
        self._baixar_ordem = ["dl", "live"]

        def cabeca(bloco, chave, titulo):
            """Título do bloco + botão 🗗 que solta só este bloco numa janela flutuante."""
            topo = tk.Frame(bloco, bg=PANEL)
            topo.pack(fill="x", pady=(0, 6))
            btn = tk.Label(topo, text="🗗", bg=PANEL, fg=MUDO, font=(F, 10), cursor="hand2", padx=6)
            btn.pack(side="right")
            btn.bind("<Enter>", lambda e: btn.config(fg=ACCENT))
            btn.bind("<Leave>", lambda e: btn.config(fg=MUDO))
            btn.bind("<Button-1>", lambda e, c=chave: self._baixar_bloco_flutuar(c))
            tk.Label(topo, text=titulo, bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
                side="left", fill="x", expand=True)
            ph = tk.Label(bloco.master, text=f"🗗  {titulo.strip()} está numa janela flutuante. Clique aqui para encaixar.",
                          bg=PANEL2, fg=MUDO, font=FONTE_S, wraplength=190, justify="left", anchor="w",
                          cursor="hand2", padx=8, pady=8)
            ph.bind("<Button-1>", lambda e, c=chave: self._baixar_bloco_encaixar(c))
            self._blocos_baixar[chave] = (bloco, titulo, btn, ph)

        fb = bloco_dl
        cabeca(bloco_dl, "dl", "⬇  Baixar vídeo")
        tk.Label(fb, text="Baixar vídeo por link (YouTube, Reddit, TikTok, Twitch, Instagram, X, Facebook… qualquer site com vídeo)", bg=PANEL, fg=MUDO, font=FONTE_S,
                 anchor="w", justify="left", wraplength=190).pack(fill="x", pady=(0, 6))
        linha = tk.Frame(fb, bg=PANEL)
        linha.pack(fill="x")
        self.var_dl_url = tk.StringVar()
        self.ent_dl = tk.Entry(linha, textvariable=self.var_dl_url, bg=PANEL2, fg=TEXTO,
                               insertbackground=TEXTO, relief="flat", font=FONTE, highlightthickness=1,
                               highlightbackground=BORDA, highlightcolor=ACCENT)
        self.ent_dl.pack(side="left", fill="x", expand=True, ipady=5)
        Botao(linha, "Colar", self._dl_colar, "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        self.ent_dl.bind("<Return>", lambda e: self.baixar_por_url())
        self.lbl_dl_plat = tk.Label(fb, text="Cole o link do vídeo, VOD ou clipe.", bg=PANEL, fg=MUDO,
                                    font=FONTE_S, anchor="w", justify="left", wraplength=190)
        self.lbl_dl_plat.pack(fill="x", pady=(3, 0))
        self.var_dl_url.trace_add("write", lambda *_: self._dl_url_mudou())

        # botão, progresso e mensagens logo no topo (sempre visíveis)
        self.btn_dl = Botao(fb, "⬇  Baixar", self.baixar_por_url, "primary", pady=6)
        self.btn_dl.pack(fill="x", pady=(8, 0))
        self.btn_dl_cancelar = Botao(fb, "✕  Cancelar", self._dl_cancelar, "ghost", pady=4)
        self.btn_dl_cancelar.habilitar(False)
        self.btn_dl_cancelar.pack(fill="x", pady=(4, 0))
        self.prog_dl = ttk.Progressbar(fb, style="Cut.Horizontal.TProgressbar", mode="determinate",
                                       maximum=100)
        self.prog_dl.pack(fill="x", pady=(8, 0))
        self.lbl_dl = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                               wraplength=190)
        self.lbl_dl.pack(fill="x", pady=(4, 0))

        # ---- live ao vivo: gravar e clipar os últimos segundos
        def _entrada(pai, var, larg):
            return tk.Entry(pai, textvariable=var, width=larg, bg=PANEL2, fg=TEXTO, insertbackground=TEXTO,
                            relief="flat", font=FONTE, justify="center")

        fb = bloco_live
        cabeca(bloco_live, "live", "🔴  Live e clipes")
        tk.Label(fb, text="Cole o link da live, grave e crie Shorts dos últimos "
                          "segundos (Twitch, YouTube, Kick…).", bg=PANEL, fg=MUDO, font=FONTE_S,
                 anchor="w", justify="left", wraplength=190).pack(fill="x", pady=(2, 0))
        lin_url = tk.Frame(fb, bg=PANEL)
        lin_url.pack(fill="x", pady=(6, 0))
        self.var_live_url = tk.StringVar()
        self.ent_live = tk.Entry(lin_url, textvariable=self.var_live_url, bg=PANEL2, fg=TEXTO,
                                 insertbackground=TEXTO, relief="flat", font=FONTE, highlightthickness=1,
                                 highlightbackground=BORDA, highlightcolor=ACCENT)
        self.ent_live.pack(side="left", fill="x", expand=True, ipady=5)
        self.ent_live.bind("<Return>", lambda e: self.live_alternar())
        Botao(lin_url, "Colar", self._live_colar, "ghost", padx=8, pady=4).pack(side="left", padx=(4, 0))
        self.lbl_live_qual = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                      justify="left", wraplength=190)
        self.lbl_live_qual.pack(fill="x", pady=(3, 0))
        self._live_qual_atualizar()
        self.btn_live = Botao(fb, "🔴  Gravar live", self.live_alternar, "primary", pady=6)
        self.btn_live.pack(fill="x", pady=(8, 0))
        self.lbl_live = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                                 wraplength=190)
        self.lbl_live.pack(fill="x", pady=(4, 0))
        tk.Label(fb, text="✂  Clipar os últimos…", bg=PANEL, fg=TEXTO, font=FONTE_S,
                 anchor="w").pack(fill="x", pady=(6, 2))
        grade = tk.Frame(fb, bg=PANEL)
        grade.pack(fill="x")
        for i, n in enumerate((15, 30, 60, 90)):
            Botao(grade, f"{n}s", lambda n=n: self.live_clipe(n), "ghost", padx=4, pady=5).grid(
                row=0, column=i, sticky="ew", padx=(0 if i == 0 else 3, 0))
            grade.grid_columnconfigure(i, weight=1, uniform="lv")
        Botao(grade, "10 min", lambda: self.live_clipe(600), "ghost", padx=4, pady=5).grid(
            row=1, column=0, columnspan=4, sticky="ew", pady=(3, 0))
        lin_seg = tk.Frame(fb, bg=PANEL)
        lin_seg.pack(fill="x", pady=(4, 0))
        self.var_live_seg = tk.StringVar(value=str(cfg.get("live_seg", 45)))
        _entrada(lin_seg, self.var_live_seg, 5).pack(side="left", ipady=3)
        tk.Label(lin_seg, text="s", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left", padx=(3, 8))
        Botao(lin_seg, "✂  Clipar", self.live_clipe, "ghost", padx=8, pady=3).pack(side="left")
        self.var_live_short = tk.BooleanVar(value=bool(cfg.get("live_enviar_short", True)))
        tk.Checkbutton(fb, text="Abrir o clipe no Short ao terminar", variable=self.var_live_short,
                       command=self._dl_salvar_cfg, bg=PANEL, fg=TEXTO, selectcolor=PANEL2,
                       activebackground=PANEL, activeforeground=TEXTO, font=FONTE_S, anchor="w",
                       highlightthickness=0, bd=0).pack(fill="x", pady=(6, 0))
        lin_buf = tk.Frame(fb, bg=PANEL)
        lin_buf.pack(fill="x", pady=(4, 0))
        tk.Label(lin_buf, text="Guardar só os últimos", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        self.var_live_buf = tk.StringVar(value=str(cfg.get("live_buf", 30)))
        _entrada(lin_buf, self.var_live_buf, 4).pack(side="left", padx=4, ipady=2)
        tk.Label(lin_buf, text="min (0 = tudo)", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        for _v in (self.var_live_seg, self.var_live_buf):
            _v.trace_add("write", lambda *_: self._dl_salvar_cfg())

        # ---- taxa de bits dos clipes cortados da live
        tk.Label(fb, text="🎞  Taxa de bits dos clipes", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
            fill="x", pady=(8, 0))
        self.chips_live_kbps = Chips(fb, ["Auto"] + [f"{k // 1000} Mb" for k in TAXAS_KBPS[1:]],
                                     self._live_kbps_i, self._live_set_kbps, colunas=4)
        self.chips_live_kbps.pack(fill="x", pady=(4, 0))
        self.lbl_live_kbps = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                      justify="left", wraplength=190)
        self.lbl_live_kbps.pack(fill="x", pady=(4, 0))
        self._live_kbps_rotulo()

        # ---- clipes automáticos (som + chat)
        tk.Label(fb, text="⚡  Clipes automáticos", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
            fill="x", pady=(8, 0))
        tk.Label(fb, text="O app acha os melhores momentos da live sozinho (grito/risada/explosão no som e "
                          "enxurrada de mensagens no chat) e já corta o clipe. Você só escolhe o tamanho.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=190).pack(
            fill="x", pady=(2, 0))
        self.btn_live_auto = Botao(fb, "", self._live_auto_alternar, "ghost", pady=6)
        self.btn_live_auto.pack(fill="x", pady=(8, 0))
        self._live_auto_pintar()
        tk.Label(fb, text="Tamanho do clipe", bg=PANEL, fg=TEXTO, font=FONTE_S, anchor="w").pack(
            fill="x", pady=(8, 2))
        self.chips_auto_tam = Chips(fb, [f"{n}s" for n in LIVE_TAMANHOS], self._live_auto_tam,
                                    lambda i: (setattr(self, "_live_auto_tam", i), self._live_auto_mudou()),
                                    colunas=5)
        self.chips_auto_tam.pack(fill="x")
        tk.Label(fb, text="Detectar por", bg=PANEL, fg=TEXTO, font=FONTE_S, anchor="w").pack(
            fill="x", pady=(8, 0))
        lin_det = tk.Frame(fb, bg=PANEL)
        lin_det.pack(fill="x")
        self.var_auto_som = tk.BooleanVar(value=bool(cfg.get("live_auto_som", True)))
        self.var_auto_chat = tk.BooleanVar(value=bool(cfg.get("live_auto_chat", True)))
        for txt, var in (("🔊 Som", self.var_auto_som), ("💬 Chat", self.var_auto_chat)):
            tk.Checkbutton(lin_det, text=txt, variable=var, command=self._live_auto_mudou, bg=PANEL, fg=TEXTO,
                           selectcolor=PANEL2, activebackground=PANEL, activeforeground=TEXTO, font=FONTE_S,
                           highlightthickness=0, bd=0).pack(side="left", padx=(0, 8))
        tk.Label(fb, text="Sensibilidade", bg=PANEL, fg=TEXTO, font=FONTE_S, anchor="w").pack(
            fill="x", pady=(6, 2))
        self.chips_auto_sens = Chips(fb, LIVE_SENS_NOMES, self._live_auto_sens,
                                     lambda i: (setattr(self, "_live_auto_sens", i), self._live_auto_mudou()),
                                     colunas=3)
        self.chips_auto_sens.pack(fill="x")
        self.lbl_live_auto = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                      justify="left", wraplength=190)
        self.lbl_live_auto.pack(fill="x", pady=(6, 0))

        # ---- clipes por TEMPO (ex.: a cada 10 min) com título automático
        tk.Label(fb, text="🕙  Clipar a cada X minutos", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
            fill="x", pady=(12, 0))
        tk.Label(fb, text="Enquanto grava, o app corta sozinho um clipe a cada X minutos (10 por padrão) e cria "
                          "um título automático para cada um. O título vira o nome do arquivo.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=190).pack(
            fill="x", pady=(2, 0))
        self.btn_live_per = Botao(fb, "", self._live_per_alternar, "ghost", pady=6)
        self.btn_live_per.pack(fill="x", pady=(8, 0))
        self._live_per_pintar()
        lin_per = tk.Frame(fb, bg=PANEL)
        lin_per.pack(fill="x", pady=(6, 0))
        tk.Label(lin_per, text="Um clipe a cada", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        self.var_per_min = tk.StringVar(value=str(self._live_per_min))
        _entrada(lin_per, self.var_per_min, 4).pack(side="left", padx=4, ipady=2)
        tk.Label(lin_per, text="min", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        self.var_per_titulo = tk.BooleanVar(value=self._live_per_titulo)
        tk.Checkbutton(fb, text="Criar título automático (lê a fala)", variable=self.var_per_titulo,
                       command=self._live_per_mudou, bg=PANEL, fg=TEXTO, selectcolor=PANEL2,
                       activebackground=PANEL, activeforeground=TEXTO, font=FONTE_S, anchor="w",
                       highlightthickness=0, bd=0).pack(fill="x", pady=(6, 0))
        Botao(fb, "⚙ IA / chave dos títulos", lambda: DialogoIA(self.root), "ghost", padx=8, pady=3).pack(
            anchor="w", pady=(4, 0))
        self.var_per_min.trace_add("write", self._live_per_mudou)
        self.lbl_live_per = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                     justify="left", wraplength=190)
        self.lbl_live_per.pack(fill="x", pady=(6, 0))
        fb = bloco_dl

        tk.Label(fb, text="Qualidade", bg=PANEL, fg=TEXTO, font=FONTE_S, anchor="w").pack(fill="x", pady=(8, 2))
        self.chips_dl = Chips(fb, [n for n, _ in QUALIDADES_DL], self._dl_qual, self._dl_set_qual, colunas=3)
        self.chips_dl.pack(fill="x")
        tk.Label(fb, text="Taxa de bits máxima do vídeo", bg=PANEL, fg=TEXTO, font=FONTE_S,
                 anchor="w").pack(fill="x", pady=(8, 2))
        self.chips_dl_kbps = Chips(fb, ["Auto"] + [f"{k // 1000} Mb" for k in TAXAS_KBPS[1:]],
                                   self._dl_kbps_i, self._dl_set_kbps, colunas=4)
        self.chips_dl_kbps.pack(fill="x")
        tk.Label(fb, text="Filtra as opções disponíveis no site; Auto mantém a melhor qualidade."
                          " A taxa final depende do vídeo original.", bg=PANEL, fg=MUDO, font=FONTE_S,
                 anchor="w", justify="left", wraplength=190).pack(fill="x", pady=(3, 0))

        self.var_dl_add = tk.BooleanVar(value=bool(cfg.get("dl_add_biblioteca", True)))
        tk.Checkbutton(fb, text="Adicionar à biblioteca ao terminar", variable=self.var_dl_add,
                       command=self._dl_salvar_cfg, bg=PANEL, fg=TEXTO, selectcolor=PANEL2,
                       activebackground=PANEL, activeforeground=TEXTO, font=FONTE_S, anchor="w",
                       highlightthickness=0, bd=0).pack(fill="x", pady=(8, 0))

        self.lbl_dl_pasta = tk.Label(fb, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                     justify="left", wraplength=190)
        self.lbl_dl_pasta.pack(fill="x", pady=(6, 0))
        linha = tk.Frame(fb, bg=PANEL)
        linha.pack(fill="x", pady=(2, 0))
        Botao(linha, "Trocar pasta…", self._dl_trocar_pasta, "ghost", padx=8, pady=3).pack(side="left")
        Botao(linha, "Abrir pasta", self._dl_abrir_pasta, "ghost", padx=8, pady=3).pack(side="left", padx=(4, 0))
        self._dl_atualizar_pasta()

        tk.Label(fb, text="Cookies do navegador (só se o vídeo exigir login; deixe \"Nenhum\" "
                          "e feche o navegador se usar)", bg=PANEL, fg=TEXTO, font=FONTE_S, anchor="w",
                 justify="left", wraplength=190).pack(fill="x", pady=(8, 2))
        self.var_dl_nav = tk.StringVar(value=cfg.get("dl_navegador", "Nenhum")
                                       if cfg.get("dl_navegador") in NAVEGADORES_COOKIES else "Nenhum")
        cb = ttk.Combobox(fb, textvariable=self.var_dl_nav, values=NAVEGADORES_COOKIES, state="readonly",
                          font=FONTE_S)
        cb.pack(fill="x")
        cb.bind("<<ComboboxSelected>>", lambda e: self._dl_salvar_cfg())
        tk.Label(fb, text="Twitch/Kick: vale VOD e clipes; transmissão ao vivo não é baixada. "
                          "Instagram e X costumam exigir login: escolha o navegador em Cookies. "
                          "Baixe só conteúdo seu ou que você tem permissão de usar.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=190).pack(fill="x", pady=(8, 10))
        self._baixar_rearrumar()

    # ------------------------------------------------ aba 📱 Short (sem melhores momentos)
    def _ui_short_manual(self, f):
        tk.Label(f, text="De onde vem o Short?", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(fill="x")
        self.chips_short = Chips(f, ["Vídeo todo", "Início→Fim", "Timeline"], 0,
                                 self._mudou_fonte_short, colunas=3)
        self.chips_short.pack(fill="x", pady=(4, 6))

        self.box_short_marcas = tk.Frame(f, bg=PANEL)
        self.box_short_marcas.pack(fill="x")
        Botao(self.box_short_marcas, "⟦ Início = cursor", lambda: self._short_marcar("I"), "ghost",
              padx=6, pady=3).pack(side="left", fill="x", expand=True)
        Botao(self.box_short_marcas, "Fim = cursor ⟧", lambda: self._short_marcar("O"), "ghost",
              padx=6, pady=3).pack(side="left", fill="x", expand=True, padx=(4, 0))
        Botao(self.box_short_marcas, "✕", self._short_limpar_marcas, "ghost",
              padx=6, pady=3).pack(side="left", padx=(4, 0))

        self.lbl_short_info = tk.Label(f, text="", bg=PANEL, fg=ACCENT, font=FONTE_S, anchor="w",
                                       justify="left", wraplength=200)
        self.lbl_short_info.pack(fill="x", pady=(6, 6))

        # botão logo acima do título: o painel não rola e o que fica embaixo some
        Botao(f, "📱 Abrir prévia do Short", self.short_manual_abrir, "primary", pady=6).pack(fill="x")

        tk.Label(f, text="Título no topo (opcional)", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w").pack(
            fill="x", pady=(8, 2))
        self.var_short_titulo = tk.StringVar()
        self.entry_short_titulo = tk.Entry(f, textvariable=self.var_short_titulo, bg=PANEL2, fg=TEXTO,
                                           insertbackground=TEXTO, relief="flat", font=FONTE,
                                           highlightthickness=1, highlightbackground=BORDA,
                                           highlightcolor=ACCENT)
        self.entry_short_titulo.pack(fill="x", ipady=3)
        self.entry_short_titulo.bind("<Control-z>", self._atalho_desfazer, add="+")
        self.entry_short_titulo.bind("<Control-y>", self._atalho_refazer, add="+")
        self.entry_short_titulo.bind("<Control-Shift-z>", self._atalho_refazer, add="+")
        self.var_short_titulo.trace_add("write", lambda *_: self._short_titulo_digitou())
        self._mudou_fonte_short(0)

    def _mudou_fonte_short(self, i):
        try:
            if i == 1:
                self.box_short_marcas.pack(fill="x", after=self.chips_short)
            else:
                self.box_short_marcas.pack_forget()
        except tk.TclError:
            pass
        self._atualizar_info_short()

    def _limites_video_short(self):
        vi = max(self.vid_ini, 0.0)
        vf = self.vid_fim if self.vid_fim is not None else self.total
        return vi, max(vf, vi + 0.1)

    def _trechos_short_manual(self):
        """Trechos do Short conforme a origem escolhida; None se inválido (já avisa o motivo)."""
        modo = self.chips_short.get()
        vi, vf = self._limites_video_short()
        if modo == 0:
            trechos = [(vi, vf)]
        elif modo == 1:
            a = self.short_ini if self.short_ini is not None else vi
            b = self.short_fim if self.short_fim is not None else vf
            if b - a < 0.5:
                self._aviso("O trecho do Short ficou curto demais (mínimo 0,5 s).\n"
                            "Mova o cursor e marque o início e o fim de novo.")
                return None
            trechos = [(a, b)]
        else:
            trechos = [(a, b) for a, b in (self.trechos or []) if b - a > 0.1]
            if not trechos:
                self._aviso("A timeline está vazia. Analise os silêncios ou use 'Vídeo todo' / 'Início→Fim'.")
                return None
        return trechos

    def _atualizar_info_short(self):
        if not hasattr(self, "lbl_short_info"):
            return
        if not self.arquivo or self.total <= 0:
            self.lbl_short_info.config(text="Importe um vídeo para começar.")
            return
        modo = self.chips_short.get()
        vi, vf = self._limites_video_short()
        if modo == 0:
            a, b = vi, vf
        elif modo == 1:
            a = self.short_ini if self.short_ini is not None else vi
            b = self.short_fim if self.short_fim is not None else vf
        else:
            tr = [(x, y) for x, y in (self.trechos or [])]
            if not tr:
                self.lbl_short_info.config(text="Timeline vazia.")
                return
            a, b = tr[0][0], tr[-1][1]
            dur = sum(y - x for x, y in tr)
            self.lbl_short_info.config(
                text=f"{len(tr)} trecho(s) · {tempo_curto(dur, 1)} no total")
            return
        dur = max(b - a, 0.0)
        aviso = "  ⚠ passa de 3 min" if dur > 180 else ""
        self.lbl_short_info.config(text=f"{tempo_curto(a, 1)} → {tempo_curto(b, 1)}  ({tempo_curto(dur, 1)}){aviso}")

    def _short_marcar(self, tipo):
        if not self.arquivo or self.total <= 0:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        vi, vf = self._limites_video_short()
        t = min(max(self.pos, vi), vf)
        if tipo == "I":
            self.short_ini = t
            if self.short_fim is not None and self.short_fim <= t + 0.5:
                self.short_fim = None
            self.set_status(f"Início do Short em {tempo_curto(t, 1)}")
        else:
            self.short_fim = t
            if self.short_ini is not None and self.short_ini >= t - 0.5:
                self.short_ini = None
            self.set_status(f"Fim do Short em {tempo_curto(t, 1)}")
        self._atualizar_info_short()
        self._desenhar_timeline()

    def _short_limpar_marcas(self):
        self.short_ini = self.short_fim = None
        self._atualizar_info_short()
        self._desenhar_timeline()

    def short_manual_abrir(self):
        """Abre a prévia 9:16 (webcam/legenda) usando o vídeo todo ou um trecho marcado."""
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            messagebox.showinfo("Importe um vídeo", "Escolha um arquivo antes de montar o Short.")
            return
        if not self.tem_video:
            self._aviso("O arquivo não tem vídeo.")
            return
        trechos = self._trechos_short_manual()
        if not trechos:
            return
        self.short_manual = trechos
        self.shorts_modo_unico = True
        self._titulo_salvar_undo()
        # Título: usa o campo do painel; se estiver vazio, mantém o que já foi escrito
        # na janela de estilo/prévia (senão reabrir a prévia apagava o título).
        titulo_painel = (self.var_short_titulo.get() or "").strip()
        if not titulo_painel:
            antigo = list(getattr(self, "dest_titulos_export", None) or [])
            titulo_painel = (antigo[0] if len(antigo) == 1 else "") or ""
            if titulo_painel:
                self._ignora_trace_short_titulo = True
                try:
                    self.var_short_titulo.set(titulo_painel)
                    self._short_titulo_ultimo_valor = titulo_painel
                finally:
                    self._ignora_trace_short_titulo = False
        self.dest_titulos_export = [titulo_painel]

        self._parar_play()
        self._prev_ajustar()
        self.modo_webcam, self.webcam_n, self._cam_ini = True, None, None
        self.barra_cam.pack(fill="x", pady=(8, 0), before=self._tr_player)
        self.titulo_prev_idx = 0
        self._titulo_carregar_campo()
        self.prev_caixa_titulo = False
        self._mostrar_previa_shorts()      # só a prévia; as janelas de estilo abrem sob demanda
        dur = sum(b - a for a, b in trechos)
        self.set_status(f"Short manual ({tempo_curto(dur, 1)}): arraste sobre a webcam e clique em "
                        "'✓ Exportar Shorts' (ou 'Sem webcam'). Esc cancela.")
        self._desenhar_monitor()
        self._pedir_p916()

    def _aba(self, i, abrir_flutuante=True):
        for n, f in enumerate(self._abas):
            if n not in self._abas_flutuantes:
                f.pack_forget()
            ph = self._abas_placeholders.get(n)
            if ph:
                ph.pack_forget()
        for n, ph in self._abas_placeholders.items():
            ph.pack(fill="both", expand=True)
        if abrir_flutuante and getattr(self, "_abas_auto_flutuar", False):
            self._aba_flutuar(i)
        elif i not in self._abas_flutuantes:
            self._abas[i].pack(fill="both", expand=True)
        self.chips_abas.set(i)
        if i == 7:
            self._atualizar_info_short()
        elif i == 8:
            self._leg_info()

    def _aba_flutuar(self, i):
        if i in self._abas_flutuantes:
            try:
                self.root.tk.call("wm", "deiconify", str(self._abas[i]))
                self.root.tk.call("raise", str(self._abas[i]))
            except tk.TclError:
                pass
            return
        painel = self._abas[i]
        ph = tk.Frame(self._abas_area, bg=PANEL2, cursor="hand2")
        tk.Label(ph, text=f"{self._abas_titulos[i]} está numa janela flutuante.\nClique aqui para encaixar.",
                 bg=PANEL2, fg=MUDO, font=FONTE_S, justify="center", anchor="center").pack(
                     fill="both", expand=True, padx=12, pady=12)
        ph.bind("<Button-1>", lambda _e, n=i: self._aba_encaixar(n))
        for filho in ph.winfo_children():
            filho.bind("<Button-1>", lambda _e, n=i: self._aba_encaixar(n))
        self._abas_placeholders[i] = ph
        painel.pack_forget()
        tkc = self.root.tk.call
        try:
            self.root.update_idletasks()
            x = self.root.winfo_rootx() + max(self.root.winfo_width() - 560, 20)
            y = self.root.winfo_rooty() + 70
            tkc("wm", "manage", str(painel))
            tkc("wm", "title", str(painel), self._abas_titulos[i] + " — SilencioCut")
            tkc("wm", "geometry", str(painel), f"520x650+{x}+{y}")
            tkc("wm", "minsize", str(painel), 360, 300)
            tkc("wm", "transient", str(painel), str(self.root))
            tkc("wm", "protocol", str(painel), "WM_DELETE_WINDOW",
                self.root.register(lambda n=i: self._aba_encaixar(n)))
            tkc("raise", str(painel))
            self._abas_flutuantes[i] = True
            ph.pack(fill="both", expand=True)
        except tk.TclError as ex:
            self._abas_placeholders.pop(i, None)
            ph.destroy()
            try:
                tkc("wm", "forget", str(painel))
                painel.pack(fill="both", expand=True)
            except tk.TclError:
                pass
            self._aviso(f"Não consegui abrir a aba numa janela flutuante.\n\n({ex})")

    def _aba_encaixar(self, i):
        if i not in self._abas_flutuantes:
            return
        painel = self._abas[i]
        try:
            self.root.tk.call("wm", "forget", str(painel))
        except tk.TclError:
            pass
        self._abas_flutuantes.pop(i, None)
        ph = self._abas_placeholders.pop(i, None)
        if ph:
            ph.destroy()
        painel.configure(padx=0, pady=0)
        self._aba(i, abrir_flutuante=False)

    # ------------------------------------------------ baixar vídeo por URL (YouTube / Twitch)
    # ---- Baixar vídeo e Live/clipes: cada bloco pode virar uma janela flutuante própria
    def _baixar_rearrumar(self):
        """Reposiciona os blocos na aba (os soltos viram um aviso clicável no lugar)."""
        for ch in self._baixar_ordem:
            bloco, _t, _b, ph = self._blocos_baixar[ch]
            if not self._blocos_flut.get(ch):
                bloco.pack_forget()
            ph.pack_forget()
        primeiro = True
        for ch in self._baixar_ordem:
            bloco, _t, _b, ph = self._blocos_baixar[ch]
            alvo = ph if self._blocos_flut.get(ch) else bloco
            alvo.pack(fill="x", pady=(0, 0))
            primeiro = False

    def _baixar_bloco_flutuar(self, chave):
        if self._blocos_flut.get(chave):
            self._baixar_bloco_encaixar(chave)
            return
        bloco, titulo, btn, _ph = self._blocos_baixar[chave]
        tkc = self.root.tk.call
        try:
            self.root.update_idletasks()
            alt = min(max(bloco.winfo_reqheight() + 28, 220), max(self.root.winfo_height() - 90, 380))
            n = len(self._blocos_flut)
            geo = (ler_config().get("baixar_flut_geom") or {}).get(chave)
            if not (isinstance(geo, str) and re.match(r"^\d+x\d+[+-]\d+[+-]\d+$", geo)):
                x = self.root.winfo_rootx() + max(self.root.winfo_width() - 340, 20) - n * 40
                y = self.root.winfo_rooty() + 80 + n * 40
                geo = f"300x{alt}+{x}+{y}"
            bloco.pack_forget()
            tkc("wm", "manage", str(bloco))
            bloco.configure(padx=12, pady=10)
            tkc("wm", "title", str(bloco), titulo.strip() + " — SilencioCut")
            tkc("wm", "geometry", str(bloco), geo)
            tkc("wm", "minsize", str(bloco), 250, 180)
            tkc("wm", "transient", str(bloco), str(self.root))
            tkc("wm", "protocol", str(bloco), "WM_DELETE_WINDOW",
                self.root.register(lambda c=chave: self._baixar_bloco_encaixar(c)))
        except tk.TclError as ex:
            try:
                self._baixar_rearrumar()
            except tk.TclError:
                pass
            self._aviso("Sua versão do Tk não suporta janela flutuante para este bloco.\n\n" f"({ex})")
            return
        self._blocos_flut[chave] = True
        btn.config(text="📌")
        self._baixar_rearrumar()

    def _baixar_bloco_encaixar(self, chave):
        if not self._blocos_flut.get(chave):
            return
        bloco, _t, btn, _ph = self._blocos_baixar[chave]
        tkc = self.root.tk.call
        try:
            cfg = ler_config()
            g = cfg.get("baixar_flut_geom") if isinstance(cfg.get("baixar_flut_geom"), dict) else {}
            g[chave] = str(tkc("wm", "geometry", str(bloco)))        # lembra tamanho e posição
            cfg["baixar_flut_geom"] = g
            gravar_config(cfg)
        except tk.TclError:
            pass
        try:
            tkc("wm", "forget", str(bloco))
        except tk.TclError:
            pass
        self._blocos_flut.pop(chave, None)
        try:
            bloco.configure(padx=0, pady=0)
        except tk.TclError:
            pass
        btn.config(text="🗗")
        self._baixar_rearrumar()

    def _live_colar(self):
        try:
            txt = self.root.clipboard_get().strip()
        except tk.TclError:
            return
        self.var_live_url.set(txt)
        self.ent_live.icursor("end")

    def _live_set_kbps(self, i):
        global LIVE_CLIPE_KBPS
        self._live_kbps_i = i
        LIVE_CLIPE_KBPS = TAXAS_KBPS[i]
        self._live_kbps_rotulo()
        self._dl_salvar_cfg()

    def _live_kbps_rotulo(self):
        k = TAXAS_KBPS[self._live_kbps_i]
        if hasattr(self, "lbl_live_kbps"):
            self.lbl_live_kbps.config(text=(
                "Auto: qualidade alta constante (o tamanho varia). " if not k else
                f"{k / 1000:g} Mbps fixo nos clipes. ") +
                "Vale para os clipes cortados da live (manuais e automáticos). A gravação da live em si "
                "não é recodificada: a taxa dela é a da transmissão, escolhida em Qualidade (aba ⬇ Baixar).")

    def _live_qual_atualizar(self):
        if hasattr(self, "lbl_live_qual"):
            self.lbl_live_qual.config(text=f"Qualidade: {QUALIDADES_DL[self._dl_qual][0]}  ·  qualidade, "
                                           "cookies e pasta são os da aba ⬇ Baixar.")

    def _dl_salvar_cfg(self):
        c = ler_config()
        c["dl_pasta"] = self._dl_pasta
        c["dl_qual_nome"] = QUALIDADES_DL[self._dl_qual][0]
        c["dl_kbps"] = TAXAS_KBPS[getattr(self, "_dl_kbps_i", 0)]
        c["dl_navegador"] = self.var_dl_nav.get()
        c["dl_add_biblioteca"] = bool(self.var_dl_add.get())
        if hasattr(self, "var_live_seg"):
            c["live_seg"] = self.var_live_seg.get().strip()
            c["live_buf"] = self.var_live_buf.get().strip()
            c["live_enviar_short"] = bool(self.var_live_short.get())
            c["live_kbps"] = TAXAS_KBPS[getattr(self, "_live_kbps_i", 0)]
            if hasattr(self, "var_auto_som"):
                c["live_auto"] = bool(self._live_auto_on)
                c["live_auto_tam"] = self._live_auto_tam
                c["live_auto_sens"] = self._live_auto_sens
                c["live_auto_som"] = bool(self.var_auto_som.get())
                c["live_auto_chat"] = bool(self.var_auto_chat.get())
            if hasattr(self, "var_per_min"):
                c["live_per"] = bool(self._live_per_on)
                c["live_per_min"] = self._live_per_min
                c["live_per_titulo"] = bool(self._live_per_titulo)
        gravar_config(c)

    def _dl_set_qual(self, i):
        self._dl_qual = i
        self._live_qual_atualizar()
        self._dl_salvar_cfg()

    def _dl_set_kbps(self, i):
        self._dl_kbps_i = i
        self._dl_salvar_cfg()

    def _dl_colar(self):
        try:
            txt = self.root.clipboard_get().strip()
        except tk.TclError:
            return
        self.var_dl_url.set(txt)
        self.ent_dl.icursor("end")

    def _dl_url_mudou(self):
        url = self.var_dl_url.get().strip()
        if not url:
            self.lbl_dl_plat.config(text="Cole o link do vídeo, VOD ou clipe.", fg=MUDO)
            return
        plat = plataforma_url(url)
        if plat == "Outro site":
            self.lbl_dl_plat.config(text="Site fora da lista: vou tentar baixar mesmo assim (link direto de arquivo também vale).", fg=DOURADO)
        elif plat:
            self.lbl_dl_plat.config(text=f"✔ Link do {plat} reconhecido.", fg=ACCENT)
        else:
            self.lbl_dl_plat.config(text="Isso não parece um link. Cole o endereço completo do vídeo.", fg=VERMELHO)

    def _dl_atualizar_pasta(self):
        self.lbl_dl_pasta.config(text=f"Salvar em: {self._dl_pasta}")

    def _dl_trocar_pasta(self):
        nova = filedialog.askdirectory(title="Pasta dos downloads", initialdir=self._dl_pasta
                                       if os.path.isdir(self._dl_pasta) else os.path.expanduser("~"))
        if nova:
            self._dl_pasta = nova
            self._dl_atualizar_pasta()
            self._dl_salvar_cfg()

    def _dl_abrir_pasta(self):
        try:
            os.makedirs(self._dl_pasta, exist_ok=True)
            if os.name == "nt":
                os.startfile(self._dl_pasta)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", self._dl_pasta])
            else:
                subprocess.Popen(["xdg-open", self._dl_pasta])
        except Exception:
            log.warning("Não consegui abrir a pasta de downloads", exc_info=True)
            self.set_status(f"Pasta: {self._dl_pasta}")

    def _dl_msg(self, txt, erro=False):
        self.lbl_dl.config(text=txt, fg=VERMELHO if erro else MUDO)
        if erro:
            self.set_status("Download: " + txt.replace("\n", " "))

    def _dl_trabalho(self, on):
        self._dl_ocupado = on
        self.btn_dl.habilitar(not on)
        self.btn_dl_cancelar.habilitar(on)
        if not on:
            self.prog_dl.stop()
            self.prog_dl.config(mode="determinate")
            self.prog_dl["value"] = 0

    def _dl_cancelar(self):
        if self._dl_ocupado:
            self._dl_cancel.set()
            self._dl_msg("Cancelando…")

    def _dl_garantir_ytdlp(self):
        if yt_dlp_instalado():
            return True
        if not messagebox.askyesno(
                "Instalar yt-dlp",
                "Para baixar por link é preciso instalar o pacote 'yt-dlp'.\n\n"
                "Instalar agora? (precisa de internet; leva menos de um minuto)"):
            return False
        self._dl_msg("Instalando yt-dlp…")
        self.root.update_idletasks()
        ok, erro = instalar_pacote("yt-dlp")
        if ok and yt_dlp_instalado():
            return True
        messagebox.showerror("Falha ao instalar", erro or "O pip falhou.")
        self._dl_msg("Não consegui instalar o yt-dlp.", erro=True)
        return False

    def baixar_por_url(self):
        if self._dl_ocupado:
            return
        # Lê o link DIRETO do campo no momento do clique (sempre o valor atualizado,
        # mesmo depois de trocar o link sem apertar Enter).
        try:
            url = (self.ent_dl.get() or self.var_dl_url.get() or "").strip()
        except (AttributeError, tk.TclError):
            url = (self.var_dl_url.get() or "").strip()
        # sincroniza o StringVar com o que está no campo
        if url and self.var_dl_url.get().strip() != url:
            self.var_dl_url.set(url)
        if not url:
            self._dl_msg("Cole o link do vídeo primeiro.", erro=True)
            return
        if not re.match(r"^https?://", url, re.I):
            url = "https://" + url
            self.var_dl_url.set(url)
        if not plataforma_url(url):
            self._dl_msg("Isso não parece um link válido. Cole o endereço completo do vídeo.", erro=True)
            return
        if not self._dl_garantir_ytdlp():
            return
        try:
            os.makedirs(self._dl_pasta, exist_ok=True)
        except OSError as ex:
            self._dl_msg(f"Não consegui criar a pasta: {ex}", erro=True)
            return
        self._dl_cancel.clear()
        self._dl_url_atual = url          # guarda o link desta tentativa (debug / status)
        self._dl_trabalho(True)
        self.prog_dl.config(mode="indeterminate")
        self.prog_dl.start(12)
        plat = plataforma_url(url) or "site"
        curto = url if len(url) <= 55 else url[:52] + "…"
        self._dl_msg(f"Lendo o link ({plat}):\n{curto}")
        self.set_status(f"Download: {curto}")
        qual = QUALIDADES_DL[self._dl_qual][1]
        bitrate = TAXAS_KBPS[self._dl_kbps_i]
        nav = self.var_dl_nav.get()
        self._baixar_bloco_flutuar("dl")
        # passa uma CÓPIA do url (string imutável) para a thread — nunca reutiliza o anterior
        threading.Thread(target=self._t_baixar_url, args=(str(url), self._dl_pasta, qual, nav, bitrate),
                         daemon=True, name="dl-url").start()

    def _dl_progresso(self, pct, txt):
        def ui():
            if not self._dl_ocupado:
                return
            if pct is not None:
                if str(self.prog_dl.cget("mode")) != "determinate":
                    self.prog_dl.stop()
                    self.prog_dl.config(mode="determinate")
                self.prog_dl["value"] = pct
            self._dl_msg(txt)
        self.q.put(ui)

    def _t_baixar_url(self, url, pasta, qual, nav, bitrate=0):
        try:
            caminho, titulo, dur = dl_baixar(url, pasta, qual, nav, self._dl_progresso,
                                             self._dl_cancel.is_set, bitrate)
        except DownloadCancelado:
            self.q.put(lambda: (self._dl_trabalho(False), self._dl_msg("Download cancelado.")))
            return
        except Exception as ex:
            if self._dl_cancel.is_set():
                self.q.put(lambda: (self._dl_trabalho(False), self._dl_msg("Download cancelado.")))
                return
            log.error("Falha no download de %s", url, exc_info=True)
            if nav and nav != "Nenhum" and "cookie" in str(ex).lower():
                self.q.put(lambda: self._dl_msg("Não consegui ler os cookies do navegador. "
                                                "Tentando sem cookies…"))
                try:
                    caminho, titulo, dur = dl_baixar(url, pasta, qual, None, self._dl_progresso,
                                                     self._dl_cancel.is_set, bitrate)
                    self.q.put(lambda: self._dl_concluido(caminho, titulo, dur))
                    return
                except DownloadCancelado:
                    self.q.put(lambda: (self._dl_trabalho(False), self._dl_msg("Download cancelado.")))
                    return
                except Exception as ex2:
                    log.error("Falha também sem cookies", exc_info=True)
                    ex = ex2
            msg = dl_erro_amigavel(ex)
            self.q.put(lambda: (self._dl_trabalho(False), self._dl_msg(msg, erro=True),
                                messagebox.showerror("Falha no download", msg)))
            return
        self.q.put(lambda: self._dl_concluido(caminho, titulo, dur))

    def _dl_concluido(self, caminho, titulo, dur):
        self._dl_trabalho(False)
        self._dl_url_atual = ""
        nome = os.path.basename(caminho)
        tit = (titulo or "").strip()
        rotulo = f"{tit}\n({nome})" if tit and tit != nome else nome
        eh_audio = caminho.lower().endswith((".mp3", ".m4a", ".wav"))
        if not self.var_dl_add.get():
            self._dl_msg(f"✔ Baixado: {rotulo}")
            self.set_status(f"Baixado: {tit or nome}")
            return
        if eh_audio:
            if caminho not in self.biblioteca_musicas:
                self.biblioteca_musicas.append(caminho)
            self.sel_midia["musica"] = caminho
            self._atualizar_thumbs_musicas()
            threading.Thread(target=self._t_durs_musica, args=([caminho],), daemon=True).start()
            self._dl_msg(f"✔ Baixado e adicionado às Músicas:\n{rotulo}")
            self.set_status(f"Áudio baixado: {tit or nome} — arraste a miniatura (aba Músicas) para a timeline.")
            return
        threading.Thread(target=self._t_dl_biblioteca, args=(caminho, dur), daemon=True).start()
        self._dl_msg(f"✔ Baixado: {rotulo}\nAdicionando à biblioteca…")

    def _t_dl_biblioteca(self, caminho, dur):
        try:
            if not tem_stream(caminho, "a"):
                self.q.put(lambda: self._dl_msg("Baixado, mas o vídeo não tem faixa de áudio; "
                                                "não foi adicionado à biblioteca.", erro=True))
                return
            try:
                d = duracao_video(caminho)
            except Exception:
                d = float(dur or 0.0)
            self.q.put(lambda: self._dl_na_biblioteca(caminho, d))
        except Exception:
            log.error("Falha ao adicionar download à biblioteca", exc_info=True)
            self.q.put(lambda: self._dl_msg("Baixado, mas não consegui adicionar à biblioteca.", erro=True))

    def _dl_na_biblioteca(self, caminho, dur):
        self.video_durs[caminho] = dur
        if caminho not in self.biblioteca_videos:
            self.biblioteca_videos.append(caminho)
        self.sel_midia["video"] = caminho
        self._atualizar_thumbs_videos()
        self._dl_msg(f"✔ {os.path.basename(caminho)}\nAdicionado à biblioteca (aba Vídeos).")
        self.set_status("Vídeo baixado — arraste a miniatura (aba Vídeos) para a LINHA DO TEMPO.")

    # ------------------------------------------------ live ao vivo: gravar e clipar os últimos segundos
    def _live_msg(self, txt, erro=False):
        self.lbl_live.config(text=txt, fg=VERMELHO if erro else MUDO)
        if erro:
            self.set_status("Live: " + txt.replace("\n", " "))

    def _live_pasta_buffer(self):
        return os.path.join(self._dl_pasta, "live_buffer")

    def _live_segmentos(self):
        pasta = self._live_pasta_buffer()
        try:
            return sorted(os.path.join(pasta, n) for n in os.listdir(pasta)
                          if n.startswith("live_") and n.endswith(".ts"))
        except OSError:
            return []

    def live_alternar(self):
        if self._live_proc is not None:
            self.live_parar()
            return
        if self._live_iniciando:
            return
        url = self.var_live_url.get().strip() or self.var_dl_url.get().strip()
        if not re.match(r"^https?://", url, re.I):
            self._live_msg("Cole o link da live no campo acima do botão.", erro=True)
            return
        if not self._dl_garantir_ytdlp():
            return
        try:
            buf = max(int(float(self.var_live_buf.get().replace(",", "."))), 0)
        except ValueError:
            buf = 30
        h = QUALIDADES_DL[self._dl_qual][1]
        h = h if isinstance(h, int) else None
        self._live_iniciando = True
        self.btn_live.habilitar(False)
        self._live_msg("Procurando a live…")
        threading.Thread(target=self._t_live_iniciar, args=(url, h, self.var_dl_nav.get(), buf),
                         daemon=True).start()

    def _t_live_iniciar(self, url, h, nav, buf):
        try:
            try:
                entradas, titulo, meta = live_resolver(url, h, nav)
            except LiveErro:
                raise
            except Exception as ex:
                if nav and nav != "Nenhum" and "cookie" in str(ex).lower():
                    entradas, titulo, meta = live_resolver(url, h, None)
                else:
                    raise
            pasta = self._live_pasta_buffer()
            os.makedirs(pasta, exist_ok=True)
            for a in self._live_segmentos():            # começa um buffer novo
                try:
                    os.remove(a)
                except OSError:
                    pass
            logp = os.path.join(pasta, "ffmpeg_live.log")
            logf = open(logp, "wb")
            proc = subprocess.Popen(live_montar_ffmpeg(entradas, pasta), stdin=subprocess.PIPE,
                                    stdout=subprocess.DEVNULL, stderr=logf, creationflags=FLAGS)
        except Exception as ex:
            log.error("Falha ao iniciar a gravação da live %s", url, exc_info=True)
            msg = str(ex) if isinstance(ex, LiveErro) else dl_erro_amigavel(ex)
            msg = _sem_ansi(msg)
            self.q.put(lambda: self._live_falhou(msg))
            return
        canal = live_canal_twitch(url)
        vid = live_id_youtube(url) or (meta.get("id") if "youtube" in meta.get("extractor", "").lower() else None)
        self._live_chat_alvo = ("twitch", canal) if canal else (("youtube", vid) if vid else (None, None))
        self._live_segdur = {}
        self._live_parar.clear()
        self.q.put(lambda: self._live_comecou(proc, titulo))
        self._t_live_monitor(proc, logf, logp, buf)

    def _live_falhou(self, msg):
        self._live_iniciando = False
        self.btn_live.habilitar(True)
        self._live_msg(msg, erro=True)
        messagebox.showerror("Live", msg)

    def _live_comecou(self, proc, titulo):
        self._live_iniciando = False
        self._live_proc = proc
        self.btn_live.config(text="■  Parar gravação")
        self.btn_live.habilitar(True)
        self._live_msg(f"🔴 Gravando: {titulo[:60]}")
        if self._live_auto_on:
            self._live_auto_iniciar(proc)
        if self._live_per_on:
            self._live_per_iniciar(proc)
        self.set_status("Gravando a live. Clique em 15s/30s/60s/90s para criar um clipe dos últimos segundos.")

    def _t_live_monitor(self, proc, logf, logp, buf):
        t0, i = time.monotonic(), 0
        while proc.poll() is None and not self._live_parar.is_set():
            time.sleep(1.0)
            i += 1
            segs = self._live_segmentos()
            try:
                tam = sum(os.path.getsize(a) for a in segs)
            except OSError:
                tam = 0
            txt = f"🔴 Gravando  {tempo_curto(time.monotonic() - t0)}  ·  {tam / 1048576:.0f} MB"
            self.q.put(lambda t=txt: self._live_msg(t) if self._live_proc is not None else None)
            if buf and i % 10 == 0 and len(segs) > 3:       # apaga o que passou do tempo guardado
                buf_ef = max(buf, self._live_per_min + 3) if self._live_per_on else buf
                limite = time.time() - buf_ef * 60
                for a in segs[:-2]:
                    try:
                        if os.path.getmtime(a) < limite:
                            os.remove(a)
                    except OSError:
                        pass
        try:
            logf.close()
        except OSError:
            pass
        if self._live_parar.is_set():
            return                                          # parada pelo usuário: _t_live_parar finaliza
        ultima = ""
        try:
            with open(logp, "rb") as f:
                f.seek(max(os.path.getsize(logp) - 800, 0))
                linhas = [x.strip() for x in f.read().decode("utf-8", "replace").splitlines() if x.strip()]
            ultima = linhas[-1][:160] if linhas else ""
        except OSError:
            pass
        msg = ("A live terminou ou a conexão caiu." + (f"\n{ultima}" if ultima else "")
               + "\nO que já foi gravado continua disponível para clipes.")
        self.q.put(lambda: self._live_terminou(msg, erro=True))

    def live_parar(self):
        p = self._live_proc
        if p is None:
            return
        self._live_parar.set()
        self._live_msg("Parando a gravação…")
        threading.Thread(target=self._t_live_parar, args=(p,), daemon=True).start()

    def _t_live_parar(self, proc):
        try:
            try:
                proc.stdin.write(b"q")
                proc.stdin.flush()
            except Exception:
                pass
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
        finally:
            self.q.put(lambda: self._live_terminou("■ Gravação parada. Você ainda pode clipar o que já foi gravado."))

    def _live_terminou(self, msg, erro=False):
        self._live_proc = None
        self._live_iniciando = False
        self._live_auto_parar()
        self.btn_live.config(text="🔴  Gravar live")
        self.btn_live.habilitar(True)
        self._live_msg(msg, erro=erro)

    def _live_parar_sync(self):
        """Ao fechar o app: não deixa o ffmpeg gravando em segundo plano."""
        p = self._live_proc
        self._live_auto_parar()
        self._live_per_parar()
        if p is not None:
            self._live_parar.set()
            try:
                p.terminate()
            except Exception:
                pass

    def live_clipe(self, seg=None):
        if seg is None:
            try:
                seg = int(float(self.var_live_seg.get().replace(",", ".")))
            except ValueError:
                seg = 0
        if not 3 <= seg <= 900:
            self._live_msg("Digite um tempo entre 3 e 900 segundos.", erro=True)
            return
        if self._live_clipando:
            self._live_msg("Aguarde: o clipe anterior ainda está sendo cortado.")
            return
        if not self._live_segmentos():
            self._live_msg("Ainda não há gravação. Clique em 🔴 Gravar live primeiro.", erro=True)
            return
        self._live_clipando = True
        self._live_msg(f"✂ Cortando os últimos {seg} s…")
        threading.Thread(target=self._t_live_clipe, args=(seg,), daemon=True).start()

    def _t_live_clipe(self, seg):
        lista = temp_ts = None
        try:
            escolhidos, soma = [], 0.0
            for a in reversed(self._live_segmentos()):
                try:
                    d = duracao_video(a)
                except Exception:
                    d = 0.0                                  # pedaço vazio / ainda sem dados
                if d <= 0:
                    continue
                escolhidos.insert(0, a)
                soma += d
                if soma >= seg + 1:
                    break
            if not escolhidos:
                raise LiveErro("A gravação ainda não tem vídeo suficiente. Espere alguns segundos.")
            inicio = max(soma - seg, 0.0)
            pasta = self._dl_pasta
            os.makedirs(pasta, exist_ok=True)
            saida = os.path.join(pasta, f"Clip live {time.strftime('%Y%m%d-%H%M%S')} "
                                        f"({int(min(seg, soma))}s).mp4")
            fd, lista = tempfile.mkstemp(prefix="silenciocut_live_", suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                for a in escolhidos:
                    f.write("file '" + a.replace("\\", "/").replace("'", "'\\''") + "'\n")
            fd, temp_ts = tempfile.mkstemp(prefix="silenciocut_live_", suffix=".ts")
            os.close(fd)
            r = rodar(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                       "-i", lista, "-c", "copy", temp_ts])
            if r.returncode != 0:
                raise LiveErro("O ffmpeg não conseguiu juntar a gravação.\n" + (r.stderr or "")[-300:])
            r = live_recortar_preciso(temp_ts, inicio, None, saida)
            if r.returncode != 0 or not os.path.exists(saida):
                raise LiveErro("O ffmpeg não conseguiu criar o clipe.\n" + (r.stderr or "")[-300:])
            try:
                dur = duracao_video(saida)
            except Exception:
                dur = min(seg, soma)
            self.q.put(lambda: self._live_clipe_pronto(saida, dur))
        except Exception as ex:
            log.error("Falha ao clipar a live", exc_info=True)
            msg = str(ex) if isinstance(ex, LiveErro) else f"Falha ao criar o clipe: {ex}"
            self.q.put(lambda: (setattr(self, "_live_clipando", False), self._live_msg(msg, erro=True)))
        finally:
            for t in (lista, temp_ts):
                if t:
                    try:
                        os.remove(t)
                    except OSError:
                        pass

    def _live_clipe_pronto(self, caminho, dur):
        self._live_clipando = False
        self.video_durs[caminho] = dur
        if caminho not in self.biblioteca_videos:
            self.biblioteca_videos.append(caminho)
        self.sel_midia["video"] = caminho
        self._atualizar_thumbs_videos()
        self._live_msg(f"✔ Clipe de {tempo_curto(dur)} salvo:\n{os.path.basename(caminho)}")
        if self.var_live_short.get():
            self._live_enviar_short(caminho, dur)
        else:
            self.set_status("Clipe da live na biblioteca (aba Vídeos) — arraste para a linha do tempo.")

    def _live_enviar_short(self, caminho, dur):
        """Coloca o clipe na linha do tempo (no fim, como o arrastar-e-soltar) e abre o Short dele."""
        if self.ocupado:
            self.set_status("Clipe salvo na biblioteca. Quando o processamento terminar, "
                            "arraste-o para a linha do tempo.")
            return
        antes = self.total if (self.videos and self.total > 0) else 0.0
        lista = list(self.videos)
        lista.append(caminho)
        self.videos = lista
        self._live_short_pendente = (antes, antes + dur)
        self._atualizar_lista_videos(len(lista) - 1)
        self._pintar_cards("video")
        self._montar_videos()
        self.set_status("Clipe da live na linha do tempo — abrindo o Short…")

    def _live_abrir_short(self, trecho):
        a, b = trecho
        if not self.arquivo or self.total <= 0:
            return
        a, b = min(max(a, 0.0), self.total), min(b, self.total)
        if b - a < 0.5:
            return
        self.short_ini, self.short_fim = a, b
        self._desenhar_timeline()
        self._short_criar_marcado()

    # ------------------------------------------------ clipes AUTOMÁTICOS da live (som + chat)
    def _live_auto_msg(self, txt, erro=False):
        try:
            self.lbl_live_auto.config(text=txt, fg=VERMELHO if erro else MUDO)
        except tk.TclError:
            pass

    def _live_auto_pintar(self):
        b, on = self.btn_live_auto, self._live_auto_on
        b._bg, b._hv, b._fg = (ACCENT, ACCENT_H, "#001417") if on else (PANEL2, BORDA, TEXTO)
        b.config(text="⚡  Clipes automáticos: LIGADO" if on else "⚡  Clipes automáticos: DESLIGADO",
                 bg=b._bg, fg=b._fg)

    def _live_auto_alternar(self):
        self._live_auto_on = not self._live_auto_on
        self._live_auto_pintar()
        self._dl_salvar_cfg()
        if not self._live_auto_on:
            self._live_auto_parar()
            self._live_auto_msg("Clipes automáticos desligados.")
        elif self._live_proc is not None:
            self._live_auto_iniciar(self._live_proc)
        else:
            self._live_auto_msg("Pronto: ao clicar em 🔴 Gravar live, o app passa a clipar sozinho.")

    def _live_auto_mudou(self):
        """Mudou tamanho/sensibilidade/fontes: salva e, se já está rodando, reinicia o detector."""
        self._dl_salvar_cfg()
        if self._live_auto_on and self._live_proc is not None:
            self._live_auto_iniciar(self._live_proc)

    def _live_auto_parar(self):
        ev = getattr(self, "_live_auto_stop", None)
        if ev is not None:
            ev.set()
        ch = getattr(self, "_live_chat", None)
        if ch is not None:
            ch.encerrar()
        self._live_auto_stop = None
        self._live_chat = None

    def _live_auto_iniciar(self, proc):
        self._live_auto_parar()
        usar_som, usar_chat = bool(self.var_auto_som.get()), bool(self.var_auto_chat.get())
        if not (usar_som or usar_chat):
            self._live_auto_msg("Marque Som e/ou Chat para o app saber o que detectar.", erro=True)
            return
        tam = LIVE_TAMANHOS[self._live_auto_tam]
        sens = LIVE_SENS_NOMES[self._live_auto_sens]
        det = LiveDetector(sens, usar_som, usar_chat)
        stop = threading.Event()
        self._live_auto_stop = stop
        aviso_chat = ""
        if usar_chat:
            tipo, alvo = getattr(self, "_live_chat_alvo", (None, None))
            if tipo == "youtube" and importlib.util.find_spec("pytchat") is None:
                if messagebox.askyesno("Chat do YouTube",
                                       "Para o app ler o chat da live do YouTube é preciso instalar o "
                                       "pacote 'pytchat'.\n\nInstalar agora? (precisa de internet)"):
                    self._live_auto_msg("Instalando pytchat…")
                    self.root.update_idletasks()
                    ok, erro = instalar_pacote("pytchat")
                    importlib.invalidate_caches()
                    if not ok:
                        tipo = None
                        aviso_chat = " (não consegui instalar o pytchat)"
                else:
                    tipo = None
            if tipo:
                ch = LiveChat(tipo, alvo, det.add_chat,
                              lambda t: self.q.put(lambda: self._live_auto_msg(t, erro=True)))
                ch.start()
                self._live_chat = ch
            elif not usar_som:
                self._live_auto_msg("O chat só funciona em lives da Twitch e do YouTube. "
                                    "Marque também o Som.", erro=True)
                return
            else:
                aviso_chat = aviso_chat or " (chat só na Twitch e no YouTube: usando só o som)"
        fontes = " + ".join(n for n, u in (("som", usar_som), ("chat", usar_chat and self._live_chat is not None)) if u)
        self._live_auto_msg(f"⚡ Procurando melhores momentos ({fontes}) · clipes de {tam}s · "
                            f"sensibilidade {sens}. O detector leva ~1 min para se calibrar.{aviso_chat}")
        threading.Thread(target=self._t_live_auto, args=(proc, det, tam, stop), daemon=True).start()

    def _t_live_auto(self, proc, det, tam, stop):
        analisados, pend, ultimo = set(), [], 0.0
        cooldown = max(tam, 20)
        while not stop.is_set() and self._live_proc is proc and proc.poll() is None:
            time.sleep(1.0)
            eventos = []
            for a in self._live_segmentos()[:-1]:                 # só os pedaços já fechados
                if a in analisados:
                    continue
                analisados.add(a)
                try:
                    rms, d = live_audio_rms(a)
                    fim = os.path.getmtime(a)
                except Exception:
                    continue
                if d <= 0:
                    continue
                self._live_segdur[a] = (fim - d, fim)
                eventos += det.add_audio(fim - d, rms)
            ev = det.avaliar_chat()
            if ev:
                eventos.append(ev)
            for w, motivo in eventos:
                agora = time.time()
                if agora - ultimo < cooldown:
                    continue
                ultimo = agora
                pend.append((w - 0.65 * tam, w + 0.35 * tam, motivo))
            for job in list(pend):
                if time.time() >= job[1] + 2:                       # já gravou o "depois" do momento
                    pend.remove(job)
                    self._t_live_auto_cortar(job)
        if not stop.is_set():                                       # gravação terminou: corta o que sobrou
            for job in pend:
                self._t_live_auto_cortar((job[0], min(job[1], time.time()), job[2]))

    def _t_live_auto_cortar(self, job):
        w_ini, w_fim, motivo = job
        try:
            segs = self._live_segmentos()
            agora = time.time()
            infos = []
            for i, a in enumerate(segs):
                if a in self._live_segdur:
                    ini, fim = self._live_segdur[a]
                else:
                    try:
                        d = duracao_video(a)
                    except Exception:
                        continue
                    fim = agora if (i == len(segs) - 1 and self._live_proc is not None) else os.path.getmtime(a)
                    ini = fim - d
                infos.append((a, ini, fim))
            esc = live_escolher_segmentos(infos, w_ini, w_fim)
            if not esc:
                return
            arqs, inicio, dur = esc
            if dur < 3:
                return
            pasta = os.path.join(self._dl_pasta, "Clips automáticos")
            os.makedirs(pasta, exist_ok=True)
            saida = os.path.join(pasta, f"Auto {time.strftime('%Y%m%d-%H%M%S')} ({motivo}) {int(dur)}s.mp4")
            live_cortar(arqs, inicio, dur, saida)
            try:
                d = duracao_video(saida)
            except Exception:
                d = dur
            self.q.put(lambda: self._live_auto_pronto(saida, d, motivo))
        except Exception:
            log.error("Falha ao criar clipe automático", exc_info=True)

    def _live_auto_pronto(self, caminho, dur, motivo):
        self.video_durs[caminho] = dur
        if caminho not in self.biblioteca_videos:
            self.biblioteca_videos.append(caminho)
        self.sel_midia["video"] = caminho
        self._atualizar_thumbs_videos()
        self._live_auto_n += 1
        self._live_auto_msg(f"⚡ {self._live_auto_n} clipe(s) automático(s) · último às "
                            f"{time.strftime('%H:%M:%S')} ({motivo}, {tempo_curto(dur)})")
        self.set_status(f"Clipe automático salvo ({motivo}): {os.path.basename(caminho)} — "
                        "está na biblioteca (aba Vídeos).")

    # ------------------------------------------------ clipes por TEMPO (ex.: a cada 10 min) + título automático
    def _live_per_msg(self, txt, erro=False):
        try:
            self.lbl_live_per.config(text=txt, fg=VERMELHO if erro else MUDO)
        except tk.TclError:
            pass

    def _live_per_pintar(self):
        b, on = self.btn_live_per, self._live_per_on
        b._bg, b._hv, b._fg = (ACCENT, ACCENT_H, "#001417") if on else (PANEL2, BORDA, TEXTO)
        b.config(text="🕙  Clipes por tempo: LIGADO" if on else "🕙  Clipes por tempo: DESLIGADO",
                 bg=b._bg, fg=b._fg)

    def _live_per_mudou(self, *_):
        try:
            v = int(float(self.var_per_min.get().replace(",", ".")))
            self._live_per_min = min(max(v, 1), 120)
        except ValueError:
            pass                                   # campo vazio enquanto digita
        self._live_per_titulo = bool(self.var_per_titulo.get())
        self._dl_salvar_cfg()

    def _live_per_alternar(self):
        self._live_per_on = not self._live_per_on
        self._live_per_pintar()
        self._dl_salvar_cfg()
        if not self._live_per_on:
            self._live_per_parar()
            self._live_per_msg("Clipes por tempo desligados.")
        elif self._live_proc is not None:
            self._live_per_iniciar(self._live_proc)
        else:
            self._live_per_msg("Pronto: ao clicar em 🔴 Gravar live, o app passa a cortar um clipe a cada "
                               f"{self._live_per_min} min.")

    def _live_per_parar(self):
        ev = getattr(self, "_live_per_stop", None)
        if ev is not None:
            ev.set()
        self._live_per_stop = None

    def _live_per_iniciar(self, proc):
        self._live_per_parar()
        stop = threading.Event()
        self._live_per_stop = stop
        self._live_per_n = 0
        aviso = ""
        if self._live_per_titulo and not whisper_instalado():
            aviso = ("\n(Sem o faster-whisper os títulos saem da biblioteca de títulos. Para títulos pela fala: "
                     "pip install faster-whisper)")
        self._live_per_msg(f"🕙 Cortando um clipe a cada {self._live_per_min} min. "
                           f"O primeiro sai em {self._live_per_min} min.{aviso}")
        threading.Thread(target=self._t_live_per, args=(proc, stop), daemon=True, name="live-per").start()

    def _t_live_per(self, proc, stop):
        w_ini, n = time.time(), 0
        while not stop.is_set() and self._live_proc is proc and proc.poll() is None:
            time.sleep(1.0)
            janela = self._live_per_min * 60.0
            if time.time() >= w_ini + janela + 3:           # +3 s: deixa o último pedaço fechar
                w_fim = w_ini + janela
                n += 1
                self._live_per_cortar(w_ini, w_fim, n)
                w_ini = w_fim
        if not stop.is_set():                               # gravação acabou: salva o que sobrou
            agora = time.time()
            if agora - w_ini >= 30:
                self._live_per_cortar(w_ini, agora, n + 1)

    def _live_per_cortar(self, w_ini, w_fim, n):
        try:
            segs = self._live_segmentos()
            agora = time.time()
            infos = []
            for i, a in enumerate(segs):
                if a in self._live_segdur:
                    ini, fim = self._live_segdur[a]
                else:
                    try:
                        d = duracao_video(a)
                    except Exception:
                        continue
                    fim = agora if (i == len(segs) - 1 and self._live_proc is not None) else os.path.getmtime(a)
                    ini = fim - d
                infos.append((a, ini, fim))
            esc = live_escolher_segmentos(infos, w_ini, w_fim)
            if not esc or esc[2] < 3:
                self.q.put(lambda: self._live_per_msg("Não havia gravação suficiente para esse clipe.", True))
                return
            arqs, inicio, dur = esc
            pasta = os.path.join(self._dl_pasta, "Clipes por tempo")
            os.makedirs(pasta, exist_ok=True)
            parte = f"Parte {n:02d}"
            tmp = os.path.join(pasta, f"{parte} {time.strftime('%Y%m%d-%H%M%S')}.mp4")
            self.q.put(lambda: self._live_per_msg(f"✂ Cortando a {parte} ({tempo_curto(dur)})…"))
            live_cortar(arqs, inicio, dur, tmp)
            titulo, final = "", tmp
            if self._live_per_titulo:
                self.q.put(lambda: self._live_per_msg(f"💬 {parte} cortada. Criando o título…"))
                titulo = self._live_per_gerar_titulo(tmp)
                base = nome_arquivo_seguro(titulo)
                if base:
                    cand = os.path.join(pasta, f"{parte} - {base} ({time.strftime('%H%M')}).mp4")
                    try:
                        os.replace(tmp, cand)
                        final = cand
                    except OSError:
                        pass
            try:
                d = duracao_video(final)
            except Exception:
                d = dur
            self.q.put(lambda: self._live_per_pronto(final, d, titulo, n))
        except Exception as ex:
            log.error("Falha ao criar clipe por tempo", exc_info=True)
            msg = str(ex)[:200]
            self.q.put(lambda: self._live_per_msg(f"Falha ao criar o clipe: {msg}", True))

    def _live_per_gerar_titulo(self, caminho):
        """Título do clipe: lê a fala (Whisper) e usa a IA configurada ou a geração offline."""
        ref = (ler_config().get("ref_titulos") or "").strip() or "títulos curtos e chamativos"
        segs = []
        if whisper_instalado():
            try:
                segs = transcrever(caminho, MODELOS_WHISPER[self.modelo_whisper][1], self.idioma_whisper)
            except Exception:
                log.warning("Não consegui ler a fala do clipe para o título", exc_info=True)
        texto = texto_para_titulo(segs)
        ia = ia_atual()
        if ia and texto:
            try:
                return gerar_titulos_ia([texto], ref, ia)[0]
            except Exception:
                log.warning("A IA falhou ao criar o título do clipe; usando o modo offline", exc_info=True)
        try:
            return gerar_titulos_local([texto], ref)[0]
        except Exception:
            log.warning("Falha ao criar o título offline", exc_info=True)
            return ""

    def _live_per_pronto(self, caminho, dur, titulo, n):
        self.video_durs[caminho] = dur
        if caminho not in self.biblioteca_videos:
            self.biblioteca_videos.append(caminho)
        self.sel_midia["video"] = caminho
        self._atualizar_thumbs_videos()
        nome = titulo or os.path.basename(caminho)
        self._live_per_msg(f"✔ Parte {n:02d} salva ({tempo_curto(dur)}) às {time.strftime('%H:%M:%S')}:\n{nome}")
        self.set_status(f"Clipe por tempo salvo: {os.path.basename(caminho)} — está na biblioteca (aba Vídeos).")

    def _caixa_thumbs(self, pai):
        """Área com miniaturas arrastáveis (estilo CapCut)."""
        caixa = tk.Frame(pai, bg=PANEL2, height=88)
        caixa.pack(fill="x", pady=(8, 0))
        caixa.pack_propagate(False)
        cv = tk.Canvas(caixa, bg=PANEL2, highlightthickness=0, height=80)
        sb = ttk.Scrollbar(caixa, orient="horizontal", command=cv.xview)
        cv.configure(xscrollcommand=sb.set)
        sb.pack(side="bottom", fill="x")
        cv.pack(side="top", fill="both", expand=True)
        inner = tk.Frame(cv, bg=PANEL2)
        win = cv.create_window(0, 0, window=inner, anchor="nw")

        def _aj(_e=None):
            cv.configure(scrollregion=cv.bbox("all"))
            cv.itemconfigure(win, height=max(cv.winfo_height(), 70))

        inner.bind("<Configure>", _aj)
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, height=max(e.height, 70)))
        return cv, inner

    def _atualizar_thumbs_videos(self):
        inner = getattr(self, "_thumbs_vid_inner", None)
        if inner is None:
            return
        self._cards_midia["video"] = {}
        for w in inner.winfo_children():
            w.destroy()
        if not self.biblioteca_videos:
            tk.Label(inner, text="Biblioteca vazia — importe vídeos", bg=PANEL2, fg=MUDO,
                     font=FONTE_S).pack(padx=12, pady=20)
            return
        for i, caminho in enumerate(self.biblioteca_videos):
            self._criar_card_midia(inner, caminho, i, "video")

    def _atualizar_thumbs_musicas(self):
        inner = getattr(self, "_thumbs_mus_inner", None)
        if inner is None:
            return
        self._cards_midia["musica"] = {}
        for w in inner.winfo_children():
            w.destroy()
        libs = self.biblioteca_musicas or self.musicas
        if not libs:
            tk.Label(inner, text="Biblioteca vazia — importe músicas", bg=PANEL2, fg=MUDO,
                     font=FONTE_S).pack(padx=12, pady=20)
            return
        for i, caminho in enumerate(libs):
            self._criar_card_midia(inner, caminho, i, "musica")

    def _criar_card_midia(self, pai, caminho, idx, tipo):
        # ~52px de largura: cabem ~4 miniaturas no painel de 240px
        card = tk.Frame(pai, bg="#121214", highlightbackground=BORDA, highlightthickness=1,
                        cursor="hand2", width=52, height=72)
        card.pack(side="left", padx=2, pady=4)
        card.pack_propagate(False)
        self._cards_midia[tipo][caminho] = card
        if self.sel_midia.get(tipo) == caminho:
            card.config(highlightbackground=ACCENT, highlightthickness=2)
        img_lbl = tk.Label(card, bg="#121214", width=6, height=2)
        img_lbl.pack(fill="both", expand=True, padx=1, pady=(1, 0))
        nome = os.path.basename(caminho)
        if len(nome) > 9:
            nome = nome[:7] + "…"
        durs = self.video_durs if tipo == "video" else self.musica_durs
        dur = durs.get(caminho)
        txt = nome if dur is None else f"{nome}\n{tempo_curto(dur)}"
        txt_lbl = tk.Label(card, text=txt, bg="#121214", fg=TEXTO, font=(F, 7),
                           justify="center", wraplength=48)
        txt_lbl.pack(pady=(0, 1))

        if tipo == "video":
            img = self.video_thumbs.get(caminho)
            # descarta miniaturas antigas (tamanho grande) para regenerar no tamanho novo
            if img is not None and (img.width() > 56 or img.height() > 36):
                self.video_thumbs.pop(caminho, None)
                img = None
            if img is not None:
                img_lbl.config(image=img, text="", width=0, height=0)
            else:
                img_lbl.config(text="🎬", fg=ACCENT, font=(F, 12))
                threading.Thread(target=self._t_thumb, args=(caminho, idx), daemon=True).start()
        else:
            img_lbl.config(text="♫", fg="#a78bfa", font=(F, 12))

        def press(e, i=idx, t=tipo, c=caminho):
            self._selecionar_midia(t, c)   # seleciona ao clicar (e continua valendo para arrastar)
            self._iniciar_drag_midia(t, i, c, e.x_root, e.y_root)

        for w in (card, img_lbl, txt_lbl):
            w.bind("<ButtonPress-1>", press)
            w.bind("<B1-Motion>", self._mover_drag_midia)
            w.bind("<ButtonRelease-1>", self._soltar_drag_midia)
            if tipo == "video":
                w.bind("<Double-Button-1>", lambda e, i=idx: (self._cancelar_drag_midia(), self.lista_videos.selection_clear(0, "end"), self.lista_videos.selection_set(i), self._duplo_video()))
            else:
                w.bind("<Double-Button-1>", lambda e: (self._cancelar_drag_midia(), self._duplo_musica()))

    def _pintar_cards(self, tipo):
        sel = self.sel_midia.get(tipo)
        for c, card in list(self._cards_midia[tipo].items()):
            try:
                on = (c == sel)
                card.config(highlightbackground=ACCENT if on else BORDA,
                            highlightthickness=2 if on else 1)
            except tk.TclError:
                pass

    def _selecionar_midia(self, tipo, caminho, status=True, sincronizar_lista=True):
        """Seleciona o clipe em TODOS os lugares: miniatura, lista e linha do tempo."""
        self.sel_midia[tipo] = caminho
        self._pintar_cards(tipo)
        lb, lista = ((self.lista_videos, self.videos) if tipo == "video"
                     else (self.lista_musicas, self.musicas))
        i = lista.index(caminho) if caminho in lista else None
        if sincronizar_lista:
            lb.selection_clear(0, "end")
            if i is not None:
                lb.selection_set(i)
                lb.see(i)
        if i is not None:
            self.sel_tl = (tipo, i if tipo == "video" else None)
        elif self.sel_tl and self.sel_tl[0] == tipo:
            self.sel_tl = None
        self._desenhar_timeline()
        if status:
            self.set_status(f"Selecionado: {os.path.basename(caminho)}")

    def _lista_sel_midia(self, tipo):
        """Clicou na lista → destaca a miniatura e o clipe na linha do tempo."""
        lb, lista = ((self.lista_videos, self.videos) if tipo == "video"
                     else (self.lista_musicas, self.musicas))
        sel = lb.curselection()
        if sel and sel[0] < len(lista):
            self._selecionar_midia(tipo, lista[sel[0]], status=False, sincronizar_lista=False)

    def _clique_clipe_tl(self, e):
        """Clique em cima de um clipe de vídeo/música na linha do tempo → seleciona. Retorna True se tratou."""
        if self._sobre_musica(e):
            if self.musicas:
                self.sel_trecho = None
                self.lista_musicas.selection_set(0, "end")
                self._selecionar_midia("musica", self.musicas[0], sincronizar_lista=False)
                self.sel_tl = ("musica", None)
                self._desenhar_timeline()
            return True
        if self._voz_y and self._vid_handles and self.videos:
            y1, y2 = self._voz_y
            xa_v, xb_v = self._vid_handles[0], self._vid_handles[1]
            if y1 <= e.y <= y2 and xa_v <= e.x <= xb_v:
                x0, _, sx = self._geom
                t = self.v_ini + (e.x - x0) / sx
                i = min(self._indice_pelo_tempo(t), len(self.videos) - 1)
                self.sel_trecho = None
                self._selecionar_midia("video", self.videos[i])
                self._drag = "seek"
                self._seek_x(e.x)
                return True
        return False

    def _iniciar_drag_midia(self, tipo, idx, caminho, x_root, y_root):
        self._cancelar_drag_midia()
        self._midia_drag = {
            "tipo": tipo, "idx": idx, "caminho": caminho,
            "x0": x_root, "y0": y_root, "moved": False, "ghost": None,
        }

    def _mover_drag_midia(self, e):
        d = self._midia_drag
        if not d:
            return
        if not d["moved"]:
            if abs(e.x_root - d["x0"]) < 8 and abs(e.y_root - d["y0"]) < 8:
                return
            d["moved"] = True
            nome = os.path.basename(d["caminho"])
            if len(nome) > 22:
                nome = nome[:20] + "…"
            ghost = tk.Label(self.root, text=f"{'🎬' if d['tipo'] == 'video' else '♫'}  {nome}",
                             bg=ACCENT, fg="#001417", font=FONTE_B, padx=10, pady=6,
                             relief="solid", bd=1)
            ghost.place(x=e.x_root - self.root.winfo_rootx() + 12,
                        y=e.y_root - self.root.winfo_rooty() + 12)
            d["ghost"] = ghost
            self.set_status("Solte na LINHA DO TEMPO para juntar / posicionar o clipe")
            try:
                self.tl.config(highlightbackground=ACCENT, highlightthickness=2)
            except tk.TclError:
                pass
        else:
            g = d.get("ghost")
            if g is not None:
                try:
                    g.place(x=e.x_root - self.root.winfo_rootx() + 12,
                            y=e.y_root - self.root.winfo_rooty() + 12)
                except tk.TclError:
                    pass
            # destaca timeline se o mouse está em cima dela
            try:
                sobre = self._ponto_na_timeline(e.x_root, e.y_root)
                self.tl.config(highlightbackground=ACCENT if sobre else BORDA,
                               highlightthickness=2 if sobre else 0)
            except tk.TclError:
                pass

    def _soltar_drag_midia(self, e):
        d = self._midia_drag
        self._cancelar_drag_midia()
        if not d:
            return
        if not d.get("moved"):
            # clique simples na biblioteca: só informa (não mexe na timeline)
            nome = os.path.basename(d["caminho"])
            self.set_status(f"Biblioteca: {nome} — arraste para a timeline para usar")
            return
        self._soltar_midia_na_timeline(e.x_root, e.y_root, d["tipo"], d["idx"], d["caminho"])

    def _cancelar_drag_midia(self):
        d = self._midia_drag
        self._midia_drag = None
        if d and d.get("ghost") is not None:
            try:
                d["ghost"].destroy()
            except tk.TclError:
                pass
        try:
            self.tl.config(highlightthickness=0, cursor="")
        except tk.TclError:
            pass

    def _ponto_na_timeline(self, x_root, y_root):
        try:
            wx, wy = self.tl.winfo_rootx(), self.tl.winfo_rooty()
            ww, wh = self.tl.winfo_width(), self.tl.winfo_height()
            return wx - 4 <= x_root <= wx + ww + 4 and wy - 4 <= y_root <= wy + wh + 4
        except tk.TclError:
            return False

    def _t_thumb(self, caminho, idx):
        try:
            dur = self.video_durs.get(caminho) or 2.0
            t = min(max(dur * 0.15, 0.3), max(dur - 0.2, 0.3))
            png = thumb_png(caminho, t=t, w=48, h=28)
            if not png:
                return
            b64 = base64.b64encode(png).decode("ascii")
            self.q.put(lambda: self._aplicar_thumb(caminho, b64, idx))
        except Exception:
            log.warning("Falha ao gerar miniatura de %s", caminho, exc_info=True)

    def _aplicar_thumb(self, caminho, b64, idx):
        try:
            img = tk.PhotoImage(data=b64)
            self.video_thumbs[caminho] = img
            self._thumb_refs.append(img)
            self._atualizar_thumbs_videos()
        except tk.TclError:
            pass

    def _indice_pelo_tempo(self, t):
        """Em qual posição da playlist o tempo t cai (para juntar/reordenar)."""
        if not self.videos:
            return 0
        limites = [0.0] + list(self.juncoes) + [self.total or 0.0]
        for i in range(len(limites) - 1):
            if t < limites[i + 1] - 1e-6:
                return i
        return max(len(self.videos) - 1, 0)

    def _soltar_midia_na_timeline(self, x_root, y_root, tipo, idx, caminho):
        """Solta a mídia na timeline: junta vídeos (estilo CapCut) ou posiciona música."""
        if self.ocupado:
            self.set_status("Aguarde o processamento atual terminar.")
            return
        sobre = self._ponto_na_timeline(x_root, y_root)
        # Se não soltou exatamente em cima, ainda aceita se arrastou (mais tolerante)
        if not sobre:
            # tenta painel da timeline (pai)
            try:
                # área maior: bottom timeline panel
                sobre = True  # aceita drop global após arraste intencional
            except Exception:
                pass

        x_local = 0
        try:
            x_local = x_root - self.tl.winfo_rootx()
        except tk.TclError:
            pass
        x0, x1, sx = self._geom
        if sx > 0:
            t = self.v_ini + (min(max(x_local, x0), x1) - x0) / sx
        else:
            t = self.pos

        if tipo == "video":
            # CapCut: arrastar da biblioteca → junta na timeline
            lista = list(self.videos)
            ja_tinha = caminho in lista
            if ja_tinha:
                # reordena conforme o ponto onde soltou
                lista.remove(caminho)
                pos = self._indice_pelo_tempo(t) if (self.juncoes and self.total > 0) else len(lista)
            else:
                # novo clipe: junta no final (ou na posição do playhead)
                if self.videos and self.total > 0 and self.juncoes:
                    pos = self._indice_pelo_tempo(t) + 1
                else:
                    pos = len(lista)
            pos = min(max(pos, 0), len(lista))
            lista.insert(pos, caminho)
            self.videos = lista
            self._atualizar_lista_videos(pos)
            self.sel_midia["video"] = caminho
            self._pintar_cards("video")
            self._montar_videos()  # une os clipes na timeline
            n = len(self.videos)
            self.set_status(
                f"{'Reordenado' if ja_tinha else 'Juntado na timeline'} ({pos + 1}/{n}): "
                f"{os.path.basename(caminho)}"
            )
        else:
            if caminho not in self.biblioteca_musicas:
                self.biblioteca_musicas.append(caminho)
            if caminho not in self.musicas:
                self.musicas.append(caminho)
            self._atualizar_lista_musicas(self.musicas.index(caminho))
            self.sel_midia["musica"] = caminho
            self._pintar_cards("musica")
            self._montar_musicas()
            self.musica_ini = min(max(t, 0.0), max(self._dur_vista() - 0.1, 0.0)) if self.total else 0.0
            self._desenhar_timeline()
            self.set_status(f"Música na timeline a partir de {tempo_curto(self.musica_ini)}")
            if self.tocando:
                self._reagendar_play()

    def _ui_estilo_legenda(self, p):
        """Cria 3 janelas flutuantes separadas: Legenda, Título e Webcam/Transcrição."""
        self._swatches = {}
        self.btn_fonte = {}
        self.janelas_estilo = {}  # nome -> Toplevel

        def nova_janela(titulo, minsize=(320, 280)):
            j = tk.Toplevel(self.root, bg=TOPO)
            j.title(titulo)
            j.resizable(True, True)
            j.minsize(*minsize)
            j.transient(self.root)
            j.protocol("WM_DELETE_WINDOW", lambda win=j: win.withdraw())
            j.withdraw()
            # scroll interno se o conteúdo for alto
            outer = tk.Frame(j, bg=TOPO)
            outer.pack(fill="both", expand=True)
            canvas = tk.Canvas(outer, bg=TOPO, highlightthickness=0)
            sb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
            body = tk.Frame(canvas, bg=TOPO)
            body.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
            canvas.create_window((0, 0), window=body, anchor="nw")
            canvas.configure(yscrollcommand=sb.set)
            canvas.pack(side="left", fill="both", expand=True)
            sb.pack(side="right", fill="y")

            def _on_mousewheel(e, c=canvas):
                if getattr(e, "delta", 0):
                    c.yview_scroll(int(-1 * (e.delta / 120)), "units")
                elif getattr(e, "num", None) == 4:
                    c.yview_scroll(-1, "units")
                elif getattr(e, "num", None) == 5:
                    c.yview_scroll(1, "units")

            canvas.bind("<Enter>", lambda e, c=canvas: c.bind_all("<MouseWheel>", lambda ev: _on_mousewheel(ev, c)))
            canvas.bind("<Leave>", lambda e, c=canvas: c.unbind_all("<MouseWheel>"))
            return j, body

        def cartao(pai, titulo):
            c = tk.Frame(pai, bg=PANEL, highlightbackground=BORDA, highlightthickness=1)
            c.pack(fill="x", padx=10, pady=10)
            tk.Label(c, text=titulo, bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(
                fill="x", padx=12, pady=(10, 6))
            tk.Frame(c, bg=BORDA, height=1).pack(fill="x", padx=12)
            return c

        def campo(c, titulo, dica=None):
            f = tk.Frame(c, bg=PANEL)
            f.pack(fill="x", padx=12, pady=(10, 0))
            tk.Label(f, text=titulo, bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w").pack(fill="x", pady=(0, 4))
            return f

        def dica_txt(pai, txt):
            tk.Label(pai, text=txt, bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                     wraplength=280).pack(fill="x", pady=(4, 0))

        def fecha(c):
            tk.Frame(c, bg=PANEL, height=12).pack()

        def botao_fonte(pai, alvo):
            b = Botao(pai, "", lambda: self._abrir_fonte(alvo), "ghost", padx=10, pady=4, anchor="w")
            b.pack(fill="x")
            self.btn_fonte[alvo] = b
            self._rotular_fonte(alvo)

        est = self.estilo_legenda

        # ---------- Janela 1: Legenda ----------
        j_leg, body_leg = nova_janela("💬 Estilo — Legenda", (340, 420))
        self.janelas_estilo["legenda"] = j_leg
        self.janela_estilo = j_leg  # compat (diálogos de fonte/cor usam como parent)
        self.barra_estilo = j_leg
        c1 = cartao(body_leg, "💬  Legenda (fala)")
        f = campo(c1, "Fonte (clique para ver todas)")
        botao_fonte(f, "legenda")
        f = campo(c1, "Tamanho")
        self.s_tam_leg = Slider(f, 24, 200, 2, int(est["tamanho"]), self._estilo_tamanho, bg=PANEL)
        self.s_tam_leg.config(width=200)
        self.s_tam_leg.pack(side="left", fill="x", expand=True)
        self.lv_tam_leg = tk.Label(f, text=str(int(est["tamanho"])), bg=PANEL, fg=ACCENT,
                                   font=FONTE_B, width=4)
        self.lv_tam_leg.pack(side="left")
        dica_txt(f, "Tamanho na escala do Short (1080×1920). Na exportação normal ele se ajusta sozinho "
                    "à altura do vídeo.")
        f = campo(c1, "Cor do texto")
        self._swatch_row(f, "cor_texto", "legenda")
        f = campo(c1, "Cor do destaque (palavra falada)")
        self._swatch_row(f, "cor_destaque", "legenda")
        f = campo(c1, "Cor do contorno")
        self._swatch_row(f, "cor_contorno", "legenda")
        f = campo(c1, "Espessura do contorno")
        self.s_cont_leg = Slider(f, 0, 20, 1, int(est["contorno"]), self._estilo_contorno, bg=PANEL)
        self.s_cont_leg.config(width=200)
        self.s_cont_leg.pack(fill="x", expand=True)
        f = campo(c1, "Letras")
        self.chave_maiusc = Chave(f, self._estilo_maiusc, bg=PANEL)
        self.chave_maiusc.on = bool(est["maiusculas"])
        self.chave_maiusc.desenhar()
        self.chave_maiusc.pack(side="left", padx=(0, 8))
        tk.Label(f, text="TUDO EM MAIÚSCULAS", bg=PANEL, fg=TEXTO, font=FONTE_S).pack(side="left")
        fecha(c1)

        # ---------- Janela 2: Título ----------
        j_tit, body_tit = nova_janela("🏷 Estilo — Título", (360, 520))
        self.janelas_estilo["titulo"] = j_tit
        et = self.estilo_titulo
        ct = cartao(body_tit, "🏷  Título do Short")
        f = campo(ct, "Texto do título (edite aqui ou dê 2 cliques no título da prévia)")
        self.v_titulo_edit = tk.StringVar()
        self.entry_titulo = tk.Entry(f, textvariable=self.v_titulo_edit, bg="#0f0f11", fg=TEXTO,
                                     insertbackground=TEXTO, relief="flat", font=(F, 10), highlightthickness=1,
                                     highlightbackground=BORDA, highlightcolor=ACCENT)
        self.entry_titulo.pack(fill="x", ipady=4)
        self.entry_titulo.bind("<Control-z>", self._atalho_desfazer, add="+")
        self.entry_titulo.bind("<Control-y>", self._atalho_refazer, add="+")
        self.entry_titulo.bind("<Control-Shift-z>", self._atalho_refazer, add="+")
        self.v_titulo_edit.trace_add("write", lambda *_: self._titulo_digitou())
        nav = tk.Frame(f, bg=PANEL)
        nav.pack(fill="x", pady=(6, 0))
        Botao(nav, "◀", lambda: self._titulo_navegar(-1), "ghost", padx=8, pady=2).pack(side="left")
        self.lbl_titulo_idx = tk.Label(nav, text="Short 1/1", bg=PANEL, fg=MUDO, font=FONTE_S, width=12)
        self.lbl_titulo_idx.pack(side="left", padx=6)
        Botao(nav, "▶", lambda: self._titulo_navegar(1), "ghost", padx=8, pady=2).pack(side="left")
        f = campo(ct, "Cores por palavra")
        self.barra_cores_titulo = BarraCoresTitulo(
            f, bg=PANEL, cor_padrao=lambda: self.estilo_titulo.get("cor_texto") or "#FFFFFF", largura=300)
        self.barra_cores_titulo.pack(fill="x")
        self.barra_cores_titulo.vincular(self.entry_titulo, self.v_titulo_edit)
        f = campo(ct, "Duração do título na tela (segundos)")
        dur0 = float(et.get("duracao", 3.0) or 0)
        self.s_dur_tit = Slider(f, 0, 15, 0.5, dur0, self._titulo_duracao, bg=PANEL)
        self.s_dur_tit.config(width=200)
        self.s_dur_tit.pack(side="left", fill="x", expand=True)
        self.lv_dur_tit = tk.Label(f, text=("até o fim" if dur0 <= 0 else f"{dur0:.1f} s"),
                                   bg=PANEL, fg=ACCENT, font=FONTE_B, width=9)
        self.lv_dur_tit.pack(side="left")
        dica_txt(f, "0 = o título fica até o final do Short. Ex.: 3 = some depois de 3 segundos.")
        f = campo(ct, "Fonte (clique para ver todas)")
        botao_fonte(f, "titulo")
        f = campo(ct, "Tamanho")
        self.s_tam_tit = Slider(f, 24, 240, 2, int(et["tamanho"]), self._titulo_tamanho, bg=PANEL)
        self.s_tam_tit.config(width=200)
        self.s_tam_tit.pack(side="left", fill="x", expand=True)
        self.lv_tam_tit = tk.Label(f, text=str(int(et["tamanho"])), bg=PANEL, fg=ACCENT, font=FONTE_B, width=4)
        self.lv_tam_tit.pack(side="left")
        f = campo(ct, "Cor do texto")
        self._swatch_row(f, "cor_texto", "titulo")
        f = campo(ct, "Cor do contorno")
        self._swatch_row(f, "cor_contorno", "titulo")
        f = campo(ct, "Espessura do contorno")
        self.s_cont_tit = Slider(f, 0, 24, 1, int(et["contorno"]), self._titulo_contorno, bg=PANEL)
        self.s_cont_tit.config(width=200)
        self.s_cont_tit.pack(fill="x", expand=True)
        f = campo(ct, "Letras")
        self.chave_maiusc_tit = Chave(f, self._titulo_maiusc, bg=PANEL)
        self.chave_maiusc_tit.on = bool(et["maiusculas"])
        self.chave_maiusc_tit.desenhar()
        self.chave_maiusc_tit.pack(side="left", padx=(0, 8))
        tk.Label(f, text="TUDO EM MAIÚSCULAS", bg=PANEL, fg=TEXTO, font=FONTE_S).pack(side="left")
        f = campo(ct, "Forma atrás do título")
        self.chave_caixa = Chave(f, self._caixa_ligou, bg=PANEL)
        self.chave_caixa.on = bool(et.get("caixa"))
        self.chave_caixa.desenhar()
        self.chave_caixa.pack(side="left", padx=(0, 8))
        tk.Label(f, text="Mostrar caixa colorida", bg=PANEL, fg=TEXTO, font=FONTE_S).pack(side="left")
        f = campo(ct, "Formato da forma")
        self.chips_forma = Chips(f, FORMAS_TITULO, int(et.get("forma", 0)), self._caixa_forma,
                                 bg=PANEL, colunas=2)
        self.chips_forma.pack(fill="x")
        f = campo(ct, "Cor da forma")
        self._swatch_row(f, "cor_caixa", "titulo", CORES_FORMA)
        f = campo(ct, "Contorno da forma (espessura; 0 = sem contorno)")
        self.s_cont_caixa = Slider(f, 0, 40, 1, int(et.get("contorno_caixa", 0)), self._caixa_contorno,
                                   bg=PANEL)
        self.s_cont_caixa.config(width=200)
        self.s_cont_caixa.pack(side="left", fill="x", expand=True)
        self.lv_cont_caixa = tk.Label(f, text=str(int(et.get("contorno_caixa", 0))), bg=PANEL, fg=ACCENT,
                                      font=FONTE_B, width=4)
        self.lv_cont_caixa.pack(side="left")
        f = campo(ct, "Cor do contorno da forma")
        self._swatch_row(f, "cor_contorno_caixa", "titulo", CORES_FORMA)
        f = campo(ct, "Tamanho da forma (folga em volta do texto)")
        self.s_folga = Slider(f, 0, 120, 2, int(et.get("folga_caixa", 30)), self._caixa_folga, bg=PANEL)
        self.s_folga.config(width=200)
        self.s_folga.pack(side="left", fill="x", expand=True)
        self.lv_folga = tk.Label(f, text=str(int(et.get("folga_caixa", 30))), bg=PANEL, fg=ACCENT,
                                 font=FONTE_B, width=4)
        self.lv_folga.pack(side="left")
        f = campo(ct, "Opacidade da forma")
        self.s_op_caixa = Slider(f, 10, 100, 5, int(et.get("opacidade_caixa", 100)), self._caixa_opac,
                                 bg=PANEL)
        self.s_op_caixa.config(width=200)
        self.s_op_caixa.pack(side="left", fill="x", expand=True)
        self.lv_op_caixa = tk.Label(f, text=f"{int(et.get('opacidade_caixa', 100))}%", bg=PANEL, fg=ACCENT,
                                    font=FONTE_B, width=5)
        self.lv_op_caixa.pack(side="left")
        f = campo(ct, "Atalho")
        Botao(f, "🔴  Estilo caixa vermelha (como na imagem)", self._caixa_preset, "ghost",
              padx=10, pady=4).pack(fill="x")
        fecha(ct)
        self._titulo_carregar_campo()

        # ---------- Janela 3: Webcam + Transcrição ----------
        j_cam, body_cam = nova_janela("📷 Estilo — Webcam e Transcrição", (360, 480))
        self.janelas_estilo["webcam"] = j_cam
        c2 = cartao(body_cam, "📷  Webcam")
        f = campo(c2, "😎 Cabeça grande (zoom no meio da webcam)")
        self.chips_cabeca = Chips(f, ["Off", "1.4x", "1.8x", "2.2x"], 0, self._mudou_cabeca, bg=PANEL)
        self.chips_cabeca.pack(fill="x")
        f = campo(c2, "😜 Efeito de rosto")
        self.chips_fx_b = Chips(f, [e[0] for e in EFEITOS_ROSTO], CAM_FX, self._mudou_efeito_rosto,
                                bg=PANEL, colunas=3)
        self.chips_fx_b.pack(fill="x")
        f = campo(c2, "Intensidade do efeito")
        self.chips_fxi_b = Chips(f, ["Leve", "Médio", "Forte"], CAM_FX_INT, self._mudou_fx_int, bg=PANEL)
        self.chips_fxi_b.pack(fill="x")
        dica_txt(f, "O efeito mira o centro da área da webcam que você desenhou.")
        fecha(c2)

        c3 = cartao(body_cam, "🎙  Transcrição (legendas automáticas)")
        f = campo(c3, "Precisão")
        self.chips_modelo = Chips(f, [m[0] for m in MODELOS_WHISPER], self.modelo_whisper,
                                  self._estilo_modelo, bg=PANEL)
        self.chips_modelo.pack(fill="x")
        self.lbl_modelo = tk.Label(f, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                   justify="left", wraplength=280)
        self.lbl_modelo.pack(fill="x", pady=(4, 0))
        self._estilo_modelo(self.modelo_whisper, salvar=False)
        f = campo(c3, "Idioma da fala")
        cods = [c for _r, c in IDIOMAS_WHISPER]
        self.chips_idioma = Chips(f, [r for r, _c in IDIOMAS_WHISPER], cods.index(self.idioma_whisper),
                                  self._estilo_idioma, bg=PANEL, colunas=2)
        self.chips_idioma.pack(fill="x")
        dica_txt(f, "Automático pode errar: escolha o idioma falado no vídeo.")
        fecha(c3)

        self._estilo_pos_ok = False

    def _mostrar_estilo(self, quais=None):
        """Abre as janelas de estilo. quais=None abre todas; ou 'legenda'/'titulo'/'webcam'."""
        js = getattr(self, "janelas_estilo", None) or {}
        if not js:
            j = getattr(self, "janela_estilo", None)
            if j is None:
                return
            js = {"legenda": j}
        nomes = list(js.keys()) if quais is None else ([quais] if isinstance(quais, str) else list(quais))
        primeira = not getattr(self, "_estilo_pos_ok", False)
        offsets = {"legenda": (0, 0), "titulo": (360, 0), "webcam": (720, 0)}
        for i, nome in enumerate(nomes):
            j = js.get(nome)
            if j is None:
                continue
            try:
                j.deiconify()
                if primeira:
                    j.update_idletasks()
                    w = max(j.winfo_reqwidth(), 340)
                    h = max(j.winfo_reqheight(), 320)
                    sw, sh = j.winfo_screenwidth(), j.winfo_screenheight()
                    dx, dy = offsets.get(nome, (i * 40, i * 40))
                    x = self.root.winfo_rootx() + 20 + dx
                    y = self.root.winfo_rooty() + 40 + dy
                    x = min(max(x, 0), max(sw - w, 0))
                    y = min(max(y, 0), max(sh - h - 40, 0))
                    j.geometry(f"{w}x{min(h, sh - 80)}+{x}+{y}")
                j.lift()
            except tk.TclError:
                pass
        if primeira:
            self._estilo_pos_ok = True
        if self.modo_webcam:
            self._mostrar_previa_shorts()

    def _esconder_estilo(self):
        for j in (getattr(self, "janelas_estilo", None) or {}).values():
            try:
                j.withdraw()
            except tk.TclError:
                pass
        j = getattr(self, "janela_estilo", None)
        if j is not None:
            try:
                j.withdraw()
            except tk.TclError:
                pass

    def _mostrar_estilo_legenda(self):
        self._mostrar_estilo("legenda")

    def _mostrar_estilo_titulo(self):
        self._mostrar_estilo("titulo")

    def _mostrar_estilo_webcam(self):
        self._mostrar_estilo("webcam")

    def _maximizar_janela(self):
        """Abre sempre maximizado (tela cheia da área de trabalho)."""
        r = self.root
        try:
            r.state("zoomed")
            return
        except tk.TclError:
            pass
        try:
            r.attributes("-zoomed", True)
            return
        except tk.TclError:
            pass
        try:
            r.geometry(f"{r.winfo_screenwidth()}x{r.winfo_screenheight()}+0+0")
        except tk.TclError:
            pass

    def _ui_previa_shorts(self):
        """Janela flutuante da prévia 9:16 do Short (redimensionável e minimizável)."""
        j = tk.Toplevel(self.root, bg="#0d0d10")
        j.title("📱 Prévia do Short (9:16)")
        j.resizable(True, True)
        j.minsize(440, 540)
        j.transient(self.root)
        j.protocol("WM_DELETE_WINDOW", self._esconder_previa_shorts)
        j.withdraw()
        # tamanho inicial ~ celular
        j.geometry("470x760")
        # barra de play no topo da prévia
        barra = tk.Frame(j, bg="#15151a")
        barra.pack(fill="x", side="top")
        self.btn_play_shorts = Botao(barra, "▶  Reproduzir", self.alternar_play, "primary",
                                     padx=12, pady=5)
        self.btn_play_shorts.pack(side="left", padx=8, pady=6)
        self.lbl_pos_shorts = tk.Label(barra, text="0:00 / 0:00", bg="#15151a", fg=MUDO,
                                       font=FONTE_S)
        self.lbl_pos_shorts.pack(side="left", padx=6)
        self.btn_tela_short = Botao(barra, "", self._alternar_tela_short, "ghost", padx=8, pady=5)
        self.btn_tela_short.pack(side="right", padx=(0, 8), pady=6)
        self._tela_short_pintar()
        BARRA_BG = "#15151a"

        def linha(side="top", pad=(8, 8)):
            f = tk.Frame(j, bg=BARRA_BG)
            f.pack(fill="x", side=side, padx=0)
            return f

        def esticar(pai, texto, cmd, estilo="ghost", expandir=True, padx=6):
            b = Botao(pai, texto, cmd, estilo, padx=padx, pady=4)
            b.pack(side="left", fill="x" if expandir else "none", expand=expandir, padx=3, pady=(0, 6))
            return b

        # linha 2: elementos do Short (caixas na prévia)
        l_el = linha()
        l_el.pack_configure(padx=5)
        esticar(l_el, "📷 Webcam", self._btn_caixa_webcam)
        esticar(l_el, "🏷 Título", self._btn_caixa_titulo)
        esticar(l_el, "💬 Legenda", self._btn_caixa_legenda)
        self.btn_sem_legenda = esticar(l_el, "🚫 Sem legenda", self._btn_sem_legenda)

        # linha 3: editar legenda + imagem
        l_im = linha()
        l_im.pack_configure(padx=5)
        esticar(l_im, "📝 Editar", self.abrir_editor_legendas)
        esticar(l_im, "🖼 Imagem", self._img_adicionar)
        esticar(l_im, "−", lambda: self._img_tamanho(0.9), expandir=False, padx=12)
        esticar(l_im, "+", lambda: self._img_tamanho(1.1), expandir=False, padx=12)
        esticar(l_im, "◐", self._img_opacidade, expandir=False, padx=12)
        esticar(l_im, "🗑", self._img_remover, expandir=False, padx=12)

        # embaixo (sempre visível): exportar
        l_ex = linha(side="bottom")
        l_ex.pack_configure(padx=5)
        tk.Frame(j, bg=BORDA, height=1).pack(fill="x", side="bottom")
        esticar(l_ex, "✓ Exportar com webcam", lambda: self._cam_confirmar(True), "primary")
        esticar(l_ex, "Exportar sem webcam", lambda: self._cam_confirmar(False))
        l_ex.pack_configure(pady=(6, 0))

        canvas = tk.Canvas(j, bg="#0d0d10", highlightthickness=0, takefocus=1)
        canvas.pack(fill="both", expand=True)
        canvas.bind("<MouseWheel>", lambda e: self._img_roda(1.08 if e.delta > 0 else 0.92))
        canvas.bind("<Button-4>", lambda e: self._img_roda(1.08))
        canvas.bind("<Button-5>", lambda e: self._img_roda(0.92))
        canvas.bind("<Delete>", lambda e: self._img_remover())
        canvas.bind("<Configure>", lambda e: self._on_previa_shorts_resize())
        canvas.bind("<ButtonPress-1>", self._cam_press_previa)
        canvas.bind("<B1-Motion>", self._cam_move_previa)
        canvas.bind("<ButtonRelease-1>", self._cam_soltar)
        canvas.bind("<Double-Button-1>", self._prev_duplo_previa)
        self.janela_previa_shorts = j
        self.canvas_previa_shorts = canvas
        self._previa_shorts_pos_ok = False
        self._previa_resize_after = None

    TELAS_SHORT = (("preencher", "🔍 Tela: Preencher", "preenchendo a tela com zoom (corta as bordas)"),
                   ("completo", "🖼 Tela: Vídeo completo", "vídeo completo ajustado (fundo desfocado)"),
                   ("esticar", "↔ Tela: Esticar", "vídeo esticado para ocupar a tela toda (sem cortar, deforma)"))

    def _tela_short_pintar(self):
        b = getattr(self, "btn_tela_short", None)
        if b is not None:
            txt = next((t for k, t, _d in self.TELAS_SHORT if k == self.shorts_tela), self.TELAS_SHORT[0][1])
            b.config(text=txt)

    def _alternar_tela_short(self):
        """Alterna a tela do Short: PREENCHER (zoom) → VÍDEO COMPLETO (fundo desfocado) → ESTICAR."""
        ordem = [k for k, _t, _d in self.TELAS_SHORT]
        i = ordem.index(self.shorts_tela) if self.shorts_tela in ordem else 0
        self.shorts_tela = ordem[(i + 1) % len(ordem)]
        self._tela_short_pintar()
        desc = next(d for k, _t, d in self.TELAS_SHORT if k == self.shorts_tela)
        self.set_status(f"Tela do Short: {desc}. Vale na prévia e na exportação.")
        self._p916 = None                      # descarta o quadro em cache e refaz no novo modo
        self._desenhar_previa_shorts_flutuante()
        self._pedir_p916()
        if self.tocando and self.modo_webcam:
            self._reagendar_play()             # o play da prévia 9:16 usa o filtro do modo atual

    def _mostrar_previa_shorts(self):
        j = getattr(self, "janela_previa_shorts", None)
        if j is None:
            return
        j.deiconify()
        if not getattr(self, "_previa_shorts_pos_ok", False):
            j.update_idletasks()
            w, h = 470, 760
            sw, sh = j.winfo_screenwidth(), j.winfo_screenheight()
            h = min(h, max(sh - 100, 540))
            x = self.root.winfo_rootx() + 40
            y = self.root.winfo_rooty() + 60
            x = min(max(x, 0), max(sw - w, 0))
            y = min(max(y, 0), max(sh - h - 40, 0))
            j.geometry(f"{w}x{h}+{x}+{y}")
            self._previa_shorts_pos_ok = True
        j.lift()
        self._sync_btn_play_shorts()
        self._pedir_p916()
        self._desenhar_previa_shorts_flutuante()

    def _esconder_previa_shorts(self):
        j = getattr(self, "janela_previa_shorts", None)
        if j is not None:
            j.withdraw()

    def _on_previa_shorts_resize(self):
        """Debounce: ao redimensionar a janela da prévia, redesenha e pede novo quadro."""
        if self._previa_resize_after:
            try:
                self.root.after_cancel(self._previa_resize_after)
            except Exception:
                pass
        self._previa_resize_after = self.root.after(180, self._apos_resize_previa_shorts)

    def _apos_resize_previa_shorts(self):
        self._previa_resize_after = None
        if not self.modo_webcam:
            return
        self._p916 = None  # força regenerar no novo tamanho
        self._desenhar_previa_shorts_flutuante()
        self._pedir_p916()

    def _canvas_previa_ativo(self):
        """Canvas onde a prévia 9:16 deve ser desenhada (flutuante se aberta, senão o monitor)."""
        c = getattr(self, "canvas_previa_shorts", None)
        j = getattr(self, "janela_previa_shorts", None)
        try:
            if c is not None and j is not None and j.winfo_viewable():
                return c
        except tk.TclError:
            pass
        return self.mon

    def _cam_press_previa(self, e):
        """Clique na janela flutuante da prévia (arrastar legenda/título/webcam)."""
        # reutiliza a lógica de _cam_press, mas o evento já está no canvas da prévia
        try:
            self.canvas_previa_shorts.focus_set()
        except (AttributeError, tk.TclError):
            pass
        self._cam_press(e)

    def _cam_move_previa(self, e):
        self._cam_move(e)

    def _prev_duplo_previa(self, e):
        # duplo clique no título da prévia flutuante → foca o campo de texto do estilo
        if self._titulo_hit(e):
            self._titulo_editar_previa()
        elif self.shorts_legenda and self._legenda_hit(e):
            self._mostrar_estilo("legenda")

    def _est(self, alvo):
        return self.estilo_legenda if alvo == "legenda" else self.estilo_titulo

    def _swatch_row(self, pai, chave, alvo="legenda", paleta=None):
        """Paleta de cores em linhas de 8 + botão ＋ (qualquer cor)."""
        f = tk.Frame(pai, bg=PANEL)
        f.pack(side="left")
        itens = []
        linha = None
        for k, cor in enumerate(paleta or CORES_LEGENDA):
            if k % 8 == 0:
                linha = tk.Frame(f, bg=PANEL)
                linha.pack(anchor="w", pady=1)
            lb = tk.Label(linha, bg=cor, width=2, height=1, cursor="hand2", bd=0,
                          highlightthickness=2, highlightbackground=PANEL)
            lb.pack(side="left", padx=2)
            lb.bind("<Button-1>", lambda e, c=cor: self._estilo_cor(chave, c, alvo))
            itens.append((lb, cor))
        mais = tk.Label(linha, text="＋", bg=PANEL2, fg=TEXTO, font=FONTE_B, cursor="hand2", width=2)
        mais.pack(side="left", padx=2)
        mais.bind("<Button-1>", lambda e: self._estilo_cor_custom(chave, alvo))
        self._swatches[f"{alvo}:{chave}"] = itens
        self._pintar_swatches(chave, alvo)

    def _pintar_swatches(self, chave, alvo="legenda"):
        atual = str(self._est(alvo).get(chave, "")).lower()
        for lb, cor in self._swatches.get(f"{alvo}:{chave}", []):
            lb.config(highlightbackground=ACCENT if cor.lower() == atual else PANEL)

    def _salvar_config(self):
        cfg = ler_config()
        cfg["estilo_legenda"] = dict(self.estilo_legenda)
        cfg["estilo_titulo"] = dict(self.estilo_titulo)
        cfg["modelo_whisper"] = self.modelo_whisper
        cfg["idioma_whisper"] = self.idioma_whisper
        gravar_config(cfg)

    def _estilo_mudou(self):
        self._salvar_config()
        if self.modo_webcam:
            self._desenhar_monitor()
            self._desenhar_previa_shorts_flutuante()
        elif getattr(self, "leg_export", False):
            self._desenhar_monitor()

    # ---- fonte (legenda e título): lista completa do computador
    def _rotular_fonte(self, alvo):
        b = self.btn_fonte.get(alvo)
        if b is not None:
            b.config(text=f"Aa  {self._est(alvo)['fonte']}  ▾")

    def _parent_estilo(self, alvo="legenda"):
        """Janela-pai correta para diálogos de fonte/cor (legenda ou título)."""
        js = getattr(self, "janelas_estilo", None) or {}
        chave = "titulo" if alvo == "titulo" else "legenda"
        j = js.get(chave) or getattr(self, "janela_estilo", None) or self.root
        try:
            if j.winfo_exists():
                return j
        except tk.TclError:
            pass
        return self.root

    def _abrir_fonte(self, alvo):
        if self._dlg_fonte is not None and self._dlg_fonte.winfo_exists():
            self._dlg_fonte.destroy()
        nome = "Fonte da legenda" if alvo == "legenda" else "Fonte do título"
        self._dlg_fonte = DialogoFonte(self._parent_estilo(alvo), nome, self._est(alvo)["fonte"],
                                       lambda f, a=alvo: self._escolheu_fonte(a, f))

    def _escolheu_fonte(self, alvo, fonte):
        if alvo == "titulo":
            self._titulo_salvar_undo()
        self._est(alvo)["fonte"] = fonte
        self._rotular_fonte(alvo)
        self._estilo_mudou()

    def _estilo_fonte(self, i):
        self._escolheu_fonte("legenda", FONTES_POPULARES[i])

    def _estilo_tamanho(self, v):
        self.estilo_legenda["tamanho"] = int(round(v))
        self.lv_tam_leg.config(text=str(int(round(v))))
        self._estilo_mudou()

    def _estilo_contorno(self, v):
        self.estilo_legenda["contorno"] = int(round(v))
        self._estilo_mudou()

    def _estilo_maiusc(self, on):
        self.estilo_legenda["maiusculas"] = bool(on)
        self._estilo_mudou()

    def _estilo_cor(self, chave, cor, alvo="legenda"):
        if alvo == "titulo":
            self._titulo_salvar_undo()
        self._est(alvo)[chave] = cor
        self._pintar_swatches(chave, alvo)
        self._estilo_mudou()
        if alvo == "titulo" and chave == "cor_texto" and getattr(self, "barra_cores_titulo", None):
            self.barra_cores_titulo.atualizar()

    def _estilo_cor_custom(self, chave, alvo="legenda"):
        rgb, hexa = colorchooser.askcolor(color=self._est(alvo).get(chave),
                                          parent=self._parent_estilo(alvo),
                                          title="Escolha a cor")
        if hexa:
            self._estilo_cor(chave, hexa.upper(), alvo)

    # ---- título do Short
    def _titulo_duracao(self, v):
        """Quanto tempo o título fica visível em cada Short (0 = até o fim)."""
        self._titulo_salvar_undo()
        v = float(v)
        self.estilo_titulo["duracao"] = 0.0 if v < 0.25 else round(v, 1)
        if hasattr(self, "lv_dur_tit"):
            self.lv_dur_tit.config(
                text="até o fim" if self.estilo_titulo["duracao"] <= 0 else f"{self.estilo_titulo['duracao']:.1f} s")
        self._estilo_mudou()

    def _titulo_tamanho(self, v):
        self._titulo_salvar_undo()
        self.estilo_titulo["tamanho"] = int(round(v))
        self.lv_tam_tit.config(text=str(int(round(v))))
        self._estilo_mudou()

    def _titulo_contorno(self, v):
        self._titulo_salvar_undo()
        self.estilo_titulo["contorno"] = int(round(v))
        self._estilo_mudou()

    def _titulo_maiusc(self, on):
        self._titulo_salvar_undo()
        self.estilo_titulo["maiusculas"] = bool(on)
        self._estilo_mudou()

    # ---- forma geométrica atrás do título
    def _caixa_ligou(self, on):
        self._titulo_salvar_undo()
        self.estilo_titulo["caixa"] = bool(on)
        self._estilo_mudou()

    def _caixa_forma(self, i):
        self._titulo_salvar_undo()
        self.estilo_titulo["forma"] = int(i)
        self._estilo_mudou()

    def _caixa_folga(self, v):
        self._titulo_salvar_undo()
        self.estilo_titulo["folga_caixa"] = int(round(v))
        self.lv_folga.config(text=str(int(round(v))))
        self._estilo_mudou()

    def _caixa_contorno(self, v):
        self._titulo_salvar_undo()
        self.estilo_titulo["contorno_caixa"] = int(round(v))
        self.lv_cont_caixa.config(text=str(int(round(v))))
        self._estilo_mudou()

    def _caixa_opac(self, v):
        self._titulo_salvar_undo()
        self.estilo_titulo["opacidade_caixa"] = int(round(v))
        self.lv_op_caixa.config(text=f"{int(round(v))}%")
        self._estilo_mudou()

    def _caixa_preset(self):
        """Texto branco em maiúsculas, sem contorno, sobre caixa vermelha (estilo da imagem de referência)."""
        self._titulo_salvar_undo()
        et = self.estilo_titulo
        et.update(caixa=True, forma=0, cor_caixa="#E62117", cor_texto="#FFFFFF", contorno=0,
                  maiusculas=True, folga_caixa=30, opacidade_caixa=100, contorno_caixa=0)
        self.s_cont_caixa.set(0)
        self.lv_cont_caixa.config(text="0")
        self.chave_caixa.on = True
        self.chave_caixa.desenhar()
        self.chips_forma.set(0)
        self.s_folga.set(30)
        self.lv_folga.config(text="30")
        self.s_op_caixa.set(100)
        self.lv_op_caixa.config(text="100%")
        self.s_cont_tit.set(0)
        self.chave_maiusc_tit.on = True
        self.chave_maiusc_tit.desenhar()
        for ch in ("cor_texto", "cor_caixa", "cor_contorno_caixa"):
            self._pintar_swatches(ch, "titulo")
        self._estilo_mudou()

    def _medir_titulo_linhas(self, linhas, fonte, tam):
        """Largura (px de 1080x1920) de cada linha como o libass vai desenhar. Só na thread principal
        (usa o Tk); guarda no cache que o gerador do .ass lê durante a exportação."""
        try:
            cache = self.__dict__.setdefault("_fontes_med", {})
            f = cache.get(fonte)
            if f is None:
                f = cache[fonte] = tkfont.Font(family=fonte, size=-100, weight="bold")
            ls = max(f.metrics("linespace"), 1)      # no ASS, Fontsize = altura da linha (ascent+descent)
            out = []
            for ln in linhas:
                w = f.measure(ln) * tam / ls
                _CACHE_LARG_TITULO[(ln, fonte, tam)] = w
                out.append(w)
            return out
        except tk.TclError:
            return [largura_titulo(ln, fonte, tam) for ln in linhas]

    def _pre_medir_titulos(self, titulos):
        """Mede os títulos na thread principal antes de a exportação começar."""
        et = self.estilo_titulo
        if not et.get("caixa"):
            return
        fonte, tam = fonte_titulo_ass(et), tam_titulo_ass(et)
        for t in titulos:
            ln = linhas_do_titulo(t, et)
            if ln:
                self._medir_titulo_linhas(ln, fonte, tam)

    def _titulos_lista(self):
        lista = getattr(self, "dest_titulos_export", None)
        if not lista:
            self.dest_titulos_export = [""]
            lista = self.dest_titulos_export
        return lista

    def _titulo_idx(self):
        lista = self._titulos_lista()
        self.titulo_prev_idx = min(max(int(self.titulo_prev_idx), 0), len(lista) - 1)
        return self.titulo_prev_idx

    def _titulo_carregar_campo(self):
        """Mostra no campo de texto o título do Short que está na prévia."""
        lista = self._titulos_lista()
        i = self._titulo_idx()
        self._ignora_trace_titulo = True
        try:
            self.v_titulo_edit.set(lista[i])
        finally:
            self._ignora_trace_titulo = False
        self._titulo_ultimo_valor = lista[i]
        self.lbl_titulo_idx.config(text=f"Short {i + 1}/{len(lista)}")

    def _titulo_digitou(self):
        if self._ignora_trace_titulo:
            return
        lista = self._titulos_lista()
        i = self._titulo_idx()
        novo = self.v_titulo_edit.get()
        anterior = self._titulo_ultimo_valor
        if anterior is not None and novo != anterior:
            self._titulo_salvar_undo(antes=anterior)
        lista[i] = novo
        self._titulo_ultimo_valor = novo
        # Short manual (1 título): espelha no campo do painel para não perder ao reabrir a prévia
        if getattr(self, "short_manual", None) and len(lista) == 1:
            try:
                if self.var_short_titulo.get() != novo:
                    self._ignora_trace_short_titulo = True
                    try:
                        self.var_short_titulo.set(novo)
                        self._short_titulo_ultimo_valor = novo
                    finally:
                        self._ignora_trace_short_titulo = False
            except (AttributeError, tk.TclError):
                pass
        if self.modo_webcam:
            self._desenhar_monitor()

    def _titulo_estado_atual(self):
        return {"titulos": list(self._titulos_lista()), "indice": self._titulo_idx(),
                "estilo": dict(self.estilo_titulo), "y": self.shorts_titulo_y}

    def _titulo_salvar_undo(self, antes=None):
        if antes is not None and self._titulo_ajuste_job is not None:
            try:
                self.root.after_cancel(self._titulo_ajuste_job)
            except tk.TclError:
                pass
            self._titulo_ajuste_job = None
        if antes is None and self._titulo_ajuste_job is not None:
            try:
                self.root.after_cancel(self._titulo_ajuste_job)
            except tk.TclError:
                pass
            self._titulo_ajuste_job = self.root.after(350, self._titulo_ajuste_terminou)
            self._historico_titulo_redo.clear()
            return
        estado = self._titulo_estado_atual()
        if antes is not None:
            estado["titulos"][estado["indice"]] = antes
        self._historico_titulo_undo.append(estado)
        if len(self._historico_titulo_undo) > 300:
            self._historico_titulo_undo.pop(0)
        self._historico_titulo_redo.clear()
        if antes is None:
            self._titulo_ajuste_job = self.root.after(350, self._titulo_ajuste_terminou)

    def _titulo_ajuste_terminou(self):
        self._titulo_ajuste_job = None

    def _titulo_restaurar_estado(self, estado):
        self.dest_titulos_export = list(estado["titulos"])
        if not self.dest_titulos_export:
            self.dest_titulos_export = [""]
        self.titulo_prev_idx = min(max(int(estado["indice"]), 0), len(self.dest_titulos_export) - 1)
        self.estilo_titulo = dict(estado["estilo"])
        self.shorts_titulo_y = estado["y"]
        self._titulo_carregar_campo()

        et = self.estilo_titulo
        controles = (("s_dur_tit", et.get("duracao", 3.0)),
                     ("s_tam_tit", et.get("tamanho", 72)),
                     ("s_cont_tit", et.get("contorno", 4)),
                     ("s_cont_caixa", et.get("contorno_caixa", 0)),
                     ("s_folga", et.get("folga_caixa", 30)),
                     ("s_op_caixa", et.get("opacidade_caixa", 100)))
        for nome, valor in controles:
            widget = getattr(self, nome, None)
            if widget is not None:
                widget.set(valor)
        for nome, texto in (("lv_dur_tit", "até o fim" if et.get("duracao", 3.0) <= 0
                             else f"{et.get('duracao', 3.0):.1f} s"),
                            ("lv_tam_tit", str(et.get("tamanho", 72))),
                            ("lv_cont_caixa", str(et.get("contorno_caixa", 0))),
                            ("lv_folga", str(et.get("folga_caixa", 30))),
                            ("lv_op_caixa", f"{et.get('opacidade_caixa', 100)}%")):
            widget = getattr(self, nome, None)
            if widget is not None:
                widget.config(text=texto)
        if hasattr(self, "chips_forma"):
            self.chips_forma.set(int(et.get("forma", 0)))
        for nome, chave in (("chave_caixa", "caixa"), ("chave_maiusc_tit", "maiusculas")):
            widget = getattr(self, nome, None)
            if widget is not None:
                widget.on = bool(et.get(chave))
                widget.desenhar()
        for chave in ("cor_texto", "cor_contorno", "cor_caixa", "cor_contorno_caixa"):
            self._pintar_swatches(chave, "titulo")
        self._salvar_config()
        self._estilo_mudou()
        self._redesenhar_previas()

    def _titulo_desfazer(self):
        if not self._historico_titulo_undo:
            return False
        if self._titulo_ajuste_job is not None:
            self.root.after_cancel(self._titulo_ajuste_job)
            self._titulo_ajuste_job = None
        self._historico_titulo_redo.append(self._titulo_estado_atual())
        self._titulo_restaurar_estado(self._historico_titulo_undo.pop())
        return True

    def _titulo_refazer(self):
        if not self._historico_titulo_redo:
            return False
        if self._titulo_ajuste_job is not None:
            self.root.after_cancel(self._titulo_ajuste_job)
            self._titulo_ajuste_job = None
        self._historico_titulo_undo.append(self._titulo_estado_atual())
        self._titulo_restaurar_estado(self._historico_titulo_redo.pop())
        return True

    def _short_titulo_digitou(self):
        if self._ignora_trace_short_titulo:
            return
        novo = self.var_short_titulo.get()
        if novo != self._short_titulo_ultimo_valor:
            self._historico_short_titulo_undo.append(self._short_titulo_ultimo_valor)
            if len(self._historico_short_titulo_undo) > 300:
                self._historico_short_titulo_undo.pop(0)
            self._historico_short_titulo_redo.clear()
            self._short_titulo_ultimo_valor = novo

    def _short_titulo_desfazer(self):
        if not self._historico_short_titulo_undo:
            return False
        self._historico_short_titulo_redo.append(self.var_short_titulo.get())
        self._ignora_trace_short_titulo = True
        try:
            self.var_short_titulo.set(self._historico_short_titulo_undo.pop())
            self._short_titulo_ultimo_valor = self.var_short_titulo.get()
        finally:
            self._ignora_trace_short_titulo = False
        return True

    def _short_titulo_refazer(self):
        if not self._historico_short_titulo_redo:
            return False
        self._historico_short_titulo_undo.append(self.var_short_titulo.get())
        self._ignora_trace_short_titulo = True
        try:
            self.var_short_titulo.set(self._historico_short_titulo_redo.pop())
            self._short_titulo_ultimo_valor = self.var_short_titulo.get()
        finally:
            self._ignora_trace_short_titulo = False
        return True

    def _foco_na_edicao_titulo(self):
        try:
            foco = self.root.focus_get()
        except tk.TclError:
            return False
        if foco in (getattr(self, "entry_titulo", None), getattr(self, "entry_short_titulo", None)):
            return True
        janela = (getattr(self, "janelas_estilo", None) or {}).get("titulo")
        canvas_prev = getattr(self, "canvas_previa_shorts", None)
        try:
            janela_prev = canvas_prev.winfo_toplevel() if canvas_prev is not None else None
        except tk.TclError:
            janela_prev = None
        while foco is not None:
            if foco is janela or foco is janela_prev:
                return True
            foco = getattr(foco, "master", None)
        return False

    def _titulo_navegar(self, passo):
        n = len(self._titulos_lista())
        self.titulo_prev_idx = (self._titulo_idx() + passo) % n
        self._titulo_carregar_campo()
        if self.modo_webcam:
            self._desenhar_monitor()

    def _titulo_editar_previa(self):
        """2 cliques no título da prévia: abre a janela de estilo já com o cursor no campo do título."""
        self._titulo_carregar_campo()
        self._mostrar_estilo("titulo")
        self.entry_titulo.focus_set()
        self.entry_titulo.select_range(0, "end")

    def _estilo_idioma(self, i):
        self.idioma_whisper = IDIOMAS_WHISPER[i][1]
        self._salvar_config()
        self.set_status("Idioma da fala: " + IDIOMAS_WHISPER[i][0]
                        + ". As legendas serão geradas de novo neste idioma na próxima exportação.")

    def _estilo_modelo(self, i, salvar=True):
        self.modelo_whisper = i
        _n, modelo, tam = MODELOS_WHISPER[i]
        dica = {"base": "mais rápida, erra mais palavras", "small": "recomendada para português",
                "medium": "mais precisa e bem mais lenta"}.get(modelo, "")
        self.lbl_modelo.config(text=f"{modelo} · {dica} · 1º uso baixa {tam}")
        if salvar:
            self._salvar_config()

    def _ui_ajustes(self, p):
        self._secoes_ajustes = []
        self._secoes_flut_abertas = set()
        self._secoes_auto_flut = bool(ler_config().get("secoes_auto_flut", True))

        self.btn_modo_secoes = Botao(p, "", self._alternar_modo_secoes, "primary", padx=4, pady=3)
        self.btn_modo_secoes.config(font=(F, 8, "bold"), wraplength=215, justify="center", anchor="center")
        self.btn_modo_secoes.pack(fill="x", pady=(0, 4))
        self._rotular_modo_secoes()

        raiz = p
        abertas = ler_config().get("secoes")
        abertas = abertas if isinstance(abertas, dict) else {}

        def secao(txt, aberto=True, flutuar_cmd=None):
            """Título clicável (▾/▸) que abre e fecha o grupo de ajustes logo abaixo.
            Tudo que for criado depois vai para dentro do grupo (a variável p é trocada)."""
            nonlocal p
            estado = [bool(abertas.get(txt, aberto))]
            cab = tk.Frame(raiz, bg=PANEL, cursor="hand2")
            cab.pack(fill="x", pady=(8, 0))
            tk.Frame(cab, bg=BORDA, height=1).pack(fill="x")
            flut = [False]                      # True = esta seção está solta numa janela flutuante
            btn = tk.Label(cab, text="🗗", bg=PANEL, fg=MUDO, font=(F, 10), cursor="hand2", padx=6)
            btn.pack(side="right", pady=(3, 0))
            btn.bind("<Enter>", lambda e: btn.config(fg=ACCENT))
            btn.bind("<Leave>", lambda e: btn.config(fg=MUDO))
            lb = tk.Label(cab, bg=PANEL, fg=TEXTO, font=(F, 9, "bold"), anchor="w", cursor="hand2")
            lb.pack(side="left", fill="x", expand=True, pady=(5, 2))
            corpo = tk.Frame(raiz, bg=PANEL)

            def pintar():
                if flut[0]:
                    lb.config(text=f"▸  {txt}   (em janela)")
                else:
                    lb.config(text=f"{'▾' if estado[0] else '▸'}  {txt}")
                btn.config(text="📌" if flut[0] else "🗗")

            def encaixar(_e=None):
                if not flut[0]:
                    return
                tkc = self.root.tk.call
                try:
                    cfg = ler_config()
                    g = cfg.get("secoes_flut_geom") if isinstance(cfg.get("secoes_flut_geom"), dict) else {}
                    g[txt] = str(tkc("wm", "geometry", str(corpo)))      # lembra tamanho e posição
                    cfg["secoes_flut_geom"] = g
                    gravar_config(cfg)
                except tk.TclError:
                    pass
                try:
                    tkc("wm", "forget", str(corpo))
                except tk.TclError:
                    pass
                flut[0] = False
                self._secoes_flut_abertas.discard(txt)
                try:
                    corpo.configure(padx=0, pady=0)
                except tk.TclError:
                    pass
                if estado[0]:
                    corpo.pack(fill="x", after=cab)
                pintar()

            def flutuar(_e=None):
                """Solta só esta seção numa janela própria (ou encaixa de volta)."""
                if flutuar_cmd:                 # Exportação já tem a sua (layout mais largo)
                    flutuar_cmd()
                    return
                if flut[0]:
                    encaixar()
                    return
                tkc = self.root.tk.call
                try:
                    self.root.update_idletasks()
                    alt = min(max(corpo.winfo_reqheight() + 34, 140), max(self.root.winfo_height() - 100, 320))
                    n = len(self._secoes_flut_abertas)
                    geo = (ler_config().get("secoes_flut_geom") or {}).get(txt)
                    if not (isinstance(geo, str) and re.match(r"^\d+x\d+[+-]\d+[+-]\d+$", geo)):
                        x = self.root.winfo_rootx() + max(self.root.winfo_width() - 400, 20) - n * 30
                        y = self.root.winfo_rooty() + 90 + n * 30
                        geo = f"340x{alt}+{x}+{y}"
                    corpo.pack_forget()
                    tkc("wm", "manage", str(corpo))
                    corpo.configure(padx=14, pady=12)
                    tkc("wm", "title", str(corpo), txt.capitalize())
                    tkc("wm", "geometry", str(corpo), geo)
                    tkc("wm", "minsize", str(corpo), 260, 100)
                    tkc("wm", "transient", str(corpo), str(self.root))
                    tkc("wm", "protocol", str(corpo), "WM_DELETE_WINDOW", self.root.register(encaixar))
                except tk.TclError as ex:
                    try:
                        if estado[0]:
                            corpo.pack(fill="x", after=cab)
                    except tk.TclError:
                        pass
                    self._aviso("Sua versão do Tk não suporta janela flutuante para esta seção.\n\n"
                                f"({ex})")
                    return
                flut[0] = True
                self._secoes_flut_abertas.add(txt)
                pintar()

            btn.bind("<Button-1>", flutuar)

            def alternar(_e=None):
                if flut[0]:                     # clicar no título de uma seção solta = encaixar de volta
                    encaixar()
                    return
                estado[0] = not estado[0]
                if estado[0]:
                    corpo.pack(fill="x", after=cab)
                else:
                    corpo.pack_forget()
                pintar()
                cfg = ler_config()
                sec = cfg.get("secoes") if isinstance(cfg.get("secoes"), dict) else {}
                sec[txt] = estado[0]
                cfg["secoes"] = sec
                gravar_config(cfg)

            pintar()
            if estado[0]:
                corpo.pack(fill="x")
            # O cabeçalho segue a escolha do usuário: flutuar automaticamente ou expandir no painel.
            # O ícone de janela sempre permite abrir/encaixar esta seção manualmente.
            def clicar_cabecalho(_e=None):
                if self._secoes_auto_flut:
                    flutuar()
                else:
                    alternar()

            for w in (cab, lb):
                w.bind("<Button-1>", clicar_cabecalho)
            self._secoes_ajustes.append((txt, cab, corpo, estado))
            p = corpo

        def ajuste(titulo, mn, mx, passo, valor, fmt, cb):
            linha = tk.Frame(p, bg=PANEL)
            linha.pack(fill="x", pady=(3, 0))
            tk.Label(linha, text=titulo, bg=PANEL, fg=TEXTO, font=FONTE).pack(side="left")
            lv = tk.Label(linha, text=fmt(valor), bg=PANEL, fg=ACCENT, font=FONTE_B)
            lv.pack(side="right")

            def mudou(v):
                lv.config(text=fmt(v))
                cb(v)

            s = Slider(p, mn, mx, passo, valor, mudou)
            s.pack(fill="x")
            return s, lv, fmt

        secao("DETECÇÃO")
        self.s_limiar, self.lv_limiar, self.f_limiar = ajuste(
            "Limiar", -60, -10, 1, LIMIAR_PADRAO, lambda v: f"{v:.0f} dB",
            lambda v: (setattr(self, "limiar", v), self._pedir_reanalise()))

        linha = tk.Frame(p, bg=PANEL)
        linha.pack(fill="x", pady=(3, 0))
        self.chave_auto = Chave(linha, self._auto)
        self.chave_auto.pack(side="left")
        self.s_limiar.ao_bloqueado = self._desligar_auto
        tk.Label(linha, text="Limiar automático", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)

        self.s_minimo, _, _ = ajuste(
            "Duração mínima", 0.1, 2.0, 0.1, DURACAO_PADRAO, lambda v: f"{v:.1f} s",
            lambda v: (setattr(self, "minimo", v), self._pedir_reanalise()))

        secao("MELHORES MOMENTOS", aberto=False)
        self.s_dest_dur, _, _ = ajuste(
            "Duração de cada", 10, 120, 5, DESTAQUE_DUR_PADRAO, lambda v: f"{v:.0f} s",
            lambda v: setattr(self, "dest_dur", v))
        self.v_dest_qtd = tk.StringVar(value=str(DESTAQUE_QTD_PADRAO))
        self.s_dest_qtd, self.lv_dest_qtd, _ = ajuste(
            "Quantidade", 1, 50, 1, DESTAQUE_QTD_PADRAO, lambda v: f"{v:.0f}", self._dest_qtd_slider)
        lin_q = tk.Frame(p, bg=PANEL)
        lin_q.pack(fill="x", pady=(3, 0))
        tk.Label(lin_q, text="Ou digite a quantidade (até 500):", bg=PANEL, fg=MUDO, font=FONTE_S).pack(
            side="left")
        ent_q = tk.Entry(lin_q, textvariable=self.v_dest_qtd, width=5, bg="#0f0f11", fg=TEXTO,
                         insertbackground=TEXTO, relief="flat", font=(F, 10), highlightthickness=1,
                         highlightbackground=BORDA, highlightcolor=ACCENT, justify="center")
        ent_q.pack(side="left", padx=6, ipady=2)
        ent_q.bind("<Return>", self._dest_qtd_digitada)
        ent_q.bind("<FocusOut>", self._dest_qtd_digitada)
        linha = tk.Frame(p, bg=PANEL)
        linha.pack(fill="x", pady=(3, 0))
        self.chave_cena = Chave(linha, lambda on: setattr(self, "dest_cena", on))
        self.chave_cena.pack(side="left")
        self.chave_cena.on = True
        self.chave_cena.desenhar()
        tk.Label(linha, text="Considerar cenas/movimento", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)
        self.chips_cena_modo = Chips(p, ["⚡ Rápido", "🎯 Completo"], 0,
                                     lambda i: setattr(self, "dest_cena_completa", i == 1), colunas=2)
        self.chips_cena_modo.pack(fill="x", pady=(3, 0))
        tk.Label(p, text="Rápido: lê só os quadros-chave (bem mais veloz). "
                         "Completo: lê o vídeo inteiro (mais preciso, pode demorar).",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=250).pack(
            fill="x", pady=(2, 0))
        linha = tk.Frame(p, bg=PANEL)
        linha.pack(fill="x", pady=(3, 0))
        self.chave_whisper = Chave(linha, self._ligou_whisper)
        self.chave_whisper.pack(side="left")
        tk.Label(linha, text="Usar transcrição (Whisper)", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)
        self.btn_melhores = Botao(p, "★ Achar melhores momentos", self.achar_melhores,
                                  "primary", pady=5)
        self.btn_melhores.pack(fill="x", pady=(8, 0))
        self.btn_manter_melhores = Botao(p, "Manter só os melhores", self.manter_destaques,
                                         "ghost", pady=5)
        self.btn_manter_melhores.pack(fill="x", pady=(6, 0))
        self.btn_clipes = Botao(p, "▶ Exportar Shorts", self.exportar_shorts,
                                "ghost", pady=5)
        self.btn_clipes.pack(fill="x", pady=(6, 0))
        # Caixa para ligar/desligar legendas dos Shorts (fica salva nas preferências)
        linha_leg_sh = tk.Frame(p, bg=PANEL)
        linha_leg_sh.pack(fill="x", pady=(8, 0))
        self.chave_legenda_shorts_ajustes = Chave(linha_leg_sh, self._ligou_legenda_shorts)
        self.chave_legenda_shorts_ajustes.on = bool(self.shorts_legenda)
        self.chave_legenda_shorts_ajustes.desenhar()
        self.chave_legenda_shorts_ajustes.pack(side="left")
        tk.Label(linha_leg_sh, text="Legendas nos Shorts", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)
        tk.Label(p, text="Desligue para exportar os Shorts sem legenda automática.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=210).pack(fill="x", pady=(2, 0))
        Botao(p, "↺ Recomeçar projeto", self.recomecar_projeto, "ghost", pady=5).pack(
            fill="x", pady=(10, 0))
        tk.Label(p, text="Pontua volume, empolgação, densidade de fala, ganchos e (opcional) "
                         "cenas + transcrição. Evita intro/outro e trechos silenciosos. "
                         "Se já houver cortes de silêncio, busca só no que sobrou. "
                         "Desligue cenas em vídeos longos para ir mais rápido.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=210).pack(fill="x", pady=(6, 0))

        secao("CORTE & ÁUDIO", aberto=False)
        self.s_margem, _, _ = ajuste(
            "Margem de folga", 0.0, 0.5, 0.05, MARGEM_PADRAO, lambda v: f"{v:.2f} s",
            self._mudou_margem)
        
        self.s_vol_voz, self.lv_vol_voz, self.f_vol_voz = ajuste(
            "Volume da voz", 0.0, 3.0, 0.1, VOLUME_VOZ_PADRAO, lambda v: f"{int(v*100)}%",
            self._mudou_vol_voz)

        self.s_vol_musica, self.lv_vol_musica, self.f_vol_musica = ajuste(
            "Volume da música", 0.01, 1.0, 0.01, VOLUME_MUSICA_PADRAO, lambda v: f"{int(v*100)}%",
            self._mudou_vol_musica)

        linha_norm = tk.Frame(p, bg=PANEL)
        linha_norm.pack(fill="x", pady=(6, 0))
        self.chave_norm = Chave(linha_norm, lambda on: setattr(self, "normalizar_voz", on))
        self.chave_norm.pack(side="left")
        tk.Label(linha_norm, text="Nivelar volume da voz", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)

        linha_duck = tk.Frame(p, bg=PANEL)
        linha_duck.pack(fill="x", pady=(4, 0))
        self.chave_duck = Chave(linha_duck, lambda on: setattr(self, "auto_ducking", on))
        self.chave_duck.pack(side="left")
        tk.Label(linha_duck, text="Auto-ducking (música)", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)

        linha_ext = tk.Frame(p, bg=PANEL)
        linha_ext.pack(fill="x", pady=(4, 0))
        self.chave_ext = Chave(linha_ext, lambda on: setattr(self, "estender_video", on))
        self.chave_ext.pack(side="left")
        tk.Label(linha_ext, text="Estender vídeo até o fim da música/áudio", bg=PANEL, fg=TEXTO,
                 font=FONTE).pack(side="left", padx=8)
        tk.Label(p, text="Se a música ou um Áudio 2/3 for mais longo que o vídeo, o último quadro fica "
                         "parado até o áudio terminar. Desligado: o áudio é cortado no fim do vídeo.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=210).pack(
            fill="x", pady=(2, 0))

        Botao(p, "🎵  Separar áudio do vídeo", self.separar_audio, "ghost", pady=5).pack(
            fill="x", pady=(10, 0))
        tk.Label(p, text="Extrai só o áudio (MP3 ou WAV). Se já houver cortes de silêncio, "
                         "pode exportar só os trechos mantidos.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=210).pack(fill="x", pady=(2, 0))

        secao("ZOOM DINÂMICO (A CADA CORTE)")
        self.chips_zoom = Chips(p, [e[0] for e in EFEITOS_ZOOM], self.zoom_efeito,
                                self._mudou_zoom_efeito, colunas=2)
        self.chips_zoom.pack(fill="x", pady=(4, 0))
        self.lbl_zoom_desc = tk.Label(p, text=EFEITOS_ZOOM[self.zoom_efeito][1], bg=PANEL, fg=MUDO,
                                      font=FONTE_S, anchor="w", justify="left", wraplength=210)
        self.lbl_zoom_desc.pack(fill="x", pady=(4, 0))
        self.s_zoom_int, self.lv_zoom_int, self.f_zoom_int = ajuste(
            "Intensidade", 0.02, 0.25, 0.01, self.zoom_intensidade, lambda v: f"{v * 100:.0f}%",
            self._mudou_zoom_intensidade)
        self.s_zoom_dur, self.lv_zoom_dur, self.f_zoom_dur = ajuste(
            "Duração do zoom", 0.3, 3.0, 0.1, self.zoom_dur, lambda v: f"{v:.1f} s",
            self._mudou_zoom_dur)
        Botao(p, "👁  Ver prévia dos efeitos", self.previa_zoom, "ghost", pady=5).pack(
            fill="x", pady=(8, 0))
        tk.Label(p, text="Cada trecho mantido (cada corte) ganha o efeito. Veja cada efeito "
                         "animado no botão acima. O player em si não mostra o zoom, só o "
                         "vídeo exportado. Nos Shorts a webcam fica sem zoom.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=210).pack(fill="x", pady=(4, 0))

        secao("EXPORTAÇÃO", aberto=False, flutuar_cmd=self._exportacao_flutuante)
        self._exp_pai = p                  # onde a seção vive no painel lateral
        self._exp_janela = None            # janela flutuante (se aberta)
        self._exp_corpo = self._montar_exportacao(p)

    def _rotular_modo_secoes(self):
        if hasattr(self, "btn_modo_secoes"):
            texto = ("Clique no título: janela flutuante" if self._secoes_auto_flut
                     else "Clique no título: abrir no painel")
            self.btn_modo_secoes.config(text=f"{texto}  ·  alterar")

    def _alternar_modo_secoes(self):
        self._secoes_auto_flut = not self._secoes_auto_flut
        self._rotular_modo_secoes()
        cfg = ler_config()
        cfg["secoes_auto_flut"] = self._secoes_auto_flut
        gravar_config(cfg)

    def _montar_exportacao(self, pai, largo=False):
        """Controles de exportação. Serve para o painel lateral e para a janela flutuante (largo=True).
        Todo o estado fica em self (idx_res, usar_gpu, kbps_shorts...), então dá para recriar à vontade."""
        corpo = tk.Frame(pai, bg=PANEL)
        corpo.pack(fill="both" if largo else "x", expand=bool(largo))
        p = corpo
        wl = 400 if largo else 210
        if not largo:
            Botao(p, "🗗  Abrir em janela flutuante", self._exportacao_flutuante, "ghost", pady=5).pack(
                fill="x", pady=(6, 0))
        # Interruptor bem visível (mesmo estilo das outras chaves)
        tem_nvenc = nvenc_disponivel()
        linha_gpu = tk.Frame(p, bg=PANEL)
        linha_gpu.pack(fill="x", pady=(6, 0))
        self.chave_gpu = Chave(linha_gpu, self._ligou_gpu)
        self.chave_gpu.pack(side="left")
        self.usar_gpu = bool(self.usar_gpu and tem_nvenc)
        self.chave_gpu.on = self.usar_gpu
        self.chave_gpu.desenhar()
        self.lbl_gpu = tk.Label(
            linha_gpu,
            text=("Usar GPU NVIDIA (NVENC)" if tem_nvenc else "GPU indisponível (só CPU)"),
            bg=PANEL, fg=TEXTO if tem_nvenc else MUDO, font=FONTE)
        self.lbl_gpu.pack(side="left", padx=8)
        tk.Label(p, text="Ligado = placa de vídeo · Desligado = processador (CPU)",
                 bg=PANEL, fg=MUDO, font=FONTE_S, wraplength=wl, justify="left").pack(
            anchor="w", pady=(2, 0))
        # chips_render opcional (sincronizado ao abrir projeto)
        self.chips_render = None
        tk.Label(p, text="Resolução", bg=PANEL, fg=TEXTO, font=FONTE).pack(anchor="w", pady=(8, 3))
        nomes = ["Orig." if r[1] is None else r[0] for r in RESOLUCOES]
        self.chips_res = Chips(p, nomes, self.idx_res, lambda i: setattr(self, "idx_res", i))
        self.chips_res.pack(fill="x")
        tk.Label(p, text="Formato", bg=PANEL, fg=TEXTO, font=FONTE).pack(anchor="w", pady=(8, 3))
        self.chips_fmt = Chips(p, [f[0] for f in FORMATOS], self.idx_fmt,
                               lambda i: setattr(self, "idx_fmt", i))
        self.chips_fmt.pack(fill="x")
        tk.Label(p, text="Taxa de bits dos Shorts (Mbps)", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            anchor="w", pady=(10, 3))
        self.sel_taxa_shorts = SeletorTaxa(p, self.kbps_shorts, self._taxa_shorts_mudou)
        self.sel_taxa_shorts.pack(fill="x")
        linha_le = tk.Frame(p, bg=PANEL)
        linha_le.pack(fill="x", pady=(10, 0))
        self.chave_leg_exp = Chave(linha_le, self._ligou_leg_export)
        self.chave_leg_exp.pack(side="left")
        self.chave_leg_exp.on = bool(self.leg_export)
        self.chave_leg_exp.desenhar()
        tk.Label(linha_le, text="Legendas no vídeo", bg=PANEL, fg=TEXTO, font=FONTE).pack(
            side="left", padx=8)
        self.chips_leg_exp_pos = Chips(p, POS_LEGENDA_EXPORT, self.leg_export_pos, self._leg_export_pos_mudou)
        self.chips_leg_exp_pos.pack(fill="x", pady=(4, 0))
        Botao(p, "🎙  Transcrever p/ prévia", self.transcrever_previa, "ghost", pady=5).pack(
            fill="x", pady=(6, 0))
        Botao(p, "💬  Estilo da legenda", self._mostrar_estilo_legenda, "ghost", pady=5).pack(
            fill="x", pady=(6, 0))
        Botao(p, "🌐  Idioma da transcrição", self._mostrar_estilo_webcam, "ghost", pady=5).pack(
            fill="x", pady=(6, 0))
        if largo:
            Botao(p, "📌  Encaixar de volta no painel", self._exportacao_encaixar, "ghost", pady=5).pack(
                fill="x", pady=(12, 0))
        return corpo

    def _exportacao_flutuante(self):
        """Abre os ajustes de exportação numa janela flutuante (mais larga que a coluna lateral)."""
        j = getattr(self, "_exp_janela", None)
        try:
            if j is not None and j.winfo_exists():
                j.lift()
                j.focus_force()
                return
        except tk.TclError:
            pass
        try:
            self._exp_corpo.destroy()
        except (AttributeError, tk.TclError):
            pass
        corpo = tk.Frame(self._exp_pai, bg=PANEL)
        corpo.pack(fill="x")
        tk.Label(corpo, text="Aberto em janela flutuante.", bg=PANEL, fg=MUDO, font=FONTE_S).pack(
            anchor="w", pady=(6, 0))
        Botao(corpo, "📌  Encaixar de volta", self._exportacao_encaixar, "ghost", pady=5).pack(
            fill="x", pady=(6, 0))
        self._exp_corpo = corpo
        j = tk.Toplevel(self.root, bg=PANEL)
        j.title("Exportação")
        j.transient(self.root)
        j.resizable(False, False)
        j.protocol("WM_DELETE_WINDOW", self._exportacao_encaixar)
        j.bind("<Escape>", lambda e: self._exportacao_encaixar())
        interno = tk.Frame(j, bg=PANEL)
        interno.pack(fill="both", expand=True, padx=18, pady=14)
        tk.Label(interno, text="Exportação", bg=PANEL, fg=TEXTO, font=(F, 13, "bold")).pack(anchor="w")
        self._exp_janela = j
        self._montar_exportacao(interno, largo=True)
        j.update_idletasks()
        try:
            x = self.root.winfo_rootx() + max(self.root.winfo_width() - j.winfo_reqwidth() - 30, 20)
            y = self.root.winfo_rooty() + 80
            j.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    def _exportacao_encaixar(self):
        """Fecha a janela flutuante e devolve os controles ao painel lateral."""
        j, self._exp_janela = getattr(self, "_exp_janela", None), None
        try:
            if j is not None:
                j.destroy()
        except tk.TclError:
            pass
        try:
            self._exp_corpo.destroy()
        except (AttributeError, tk.TclError):
            pass
        self._exp_corpo = self._montar_exportacao(self._exp_pai)

    # ---- painel Ajustes inteiro numa janela flutuante (wm manage: os mesmos controles, sem recriar nada)
    def _ajustes_flutuante(self):
        """Alterna: solta TODO o painel Ajustes numa janela flutuante ou encaixa de volta."""
        if self._ajustes_flut:
            self._ajustes_encaixar()
            return
        dir_ = self._dir_painel
        try:
            self.root.update_idletasks()
            irmaos = [w for w in dir_.master.pack_slaves()]
            i = irmaos.index(dir_) if dir_ in irmaos else -1
            self._ajustes_prox = irmaos[i + 1] if 0 <= i < len(irmaos) - 1 else None
            alt = max(min(self.root.winfo_height() - 110, 800), 420)
            larg = 360
            x = self.root.winfo_rootx() + max(self.root.winfo_width() - larg - 30, 20)
            y = self.root.winfo_rooty() + 70
            geo = ler_config().get("ajustes_flut_geom")
            if not (isinstance(geo, str) and re.match(r"^\d+x\d+[+-]\d+[+-]\d+$", geo)):
                geo = f"{larg}x{alt}+{x}+{y}"
            dir_.pack_forget()
            tkc = self.root.tk.call
            tkc("wm", "manage", str(dir_))
            tkc("wm", "title", str(dir_), "Ajustes — SilencioCut")
            tkc("wm", "geometry", str(dir_), geo)
            tkc("wm", "minsize", str(dir_), 300, 360)
            tkc("wm", "transient", str(dir_), str(self.root))
            tkc("wm", "protocol", str(dir_), "WM_DELETE_WINDOW", self.root.register(self._ajustes_encaixar))
        except tk.TclError as ex:
            # Tk muito antigo (sem 'wm manage'): volta o painel para o lugar e avisa
            try:
                self._ajustes_repack()
            except tk.TclError:
                pass
            self._aviso("Sua versão do Tk não suporta janela flutuante para o painel todo.\n\n"
                        f"({ex})\n\nA Exportação ainda tem a janela própria (Ajustes › Exportação).")
            return
        self._ajustes_flut = True
        self._btn_ajustes_flut.config(text="📌 Encaixar")
        self.set_status("Ajustes em janela flutuante. Feche a janela (ou clique em 📌 Encaixar) para voltar.")

    def _ajustes_repack(self):
        dir_ = self._dir_painel
        prox = getattr(self, "_ajustes_prox", None)
        try:
            ok = prox is not None and prox.winfo_exists() and prox.master is dir_.master
        except tk.TclError:
            ok = False
        if ok:
            dir_.pack(side="right", fill="y", padx=(0, 8), pady=8, before=prox)
        else:
            dir_.pack(side="right", fill="y", padx=(0, 8), pady=8)

    def _ajustes_encaixar(self):
        if not self._ajustes_flut:
            return
        dir_ = self._dir_painel
        tkc = self.root.tk.call
        try:
            geo = tkc("wm", "geometry", str(dir_))
            cfg = ler_config()
            cfg["ajustes_flut_geom"] = str(geo)       # lembra tamanho e posição da janela
            gravar_config(cfg)
        except tk.TclError:
            pass
        try:
            tkc("wm", "forget", str(dir_))
        except tk.TclError:
            pass
        self._ajustes_flut = False
        self._ajustes_repack()
        self._btn_ajustes_flut.config(text="🗗 Janela")
        self.set_status("Ajustes encaixados de volta no painel.")

    def _zoom_cfg(self):
        """Configuração do zoom dinâmico para o exportador."""
        return {"modo": EFEITOS_ZOOM[self.zoom_efeito][0],
                "intensidade": float(self.zoom_intensidade),
                "anim": float(self.zoom_dur)}

    def _salvar_zoom(self):
        cfg = ler_config()
        c = self._zoom_cfg()
        cfg["zoom"] = {"modo": c["modo"], "intensidade": c["intensidade"], "duracao": c["anim"]}
        gravar_config(cfg)

    def previa_zoom(self):
        """Abre a janela com todos os efeitos animados usando o vídeo do projeto."""
        if not self.arquivo or not self.tem_video:
            self.set_status("Importe um vídeo (e arraste para a linha do tempo) para ver a prévia dos efeitos.")
            messagebox.showinfo("Prévia dos efeitos",
                                "Coloque um vídeo na linha do tempo primeiro. A prévia usa o seu vídeo.")
            return
        j = getattr(self, "_dlg_zoom", None)
        try:
            if j is not None and j.winfo_exists():
                j.lift()
                return
        except tk.TclError:
            pass
        self._parar_play()
        t0 = min(max(self.pos, 0.0), max(self.total - (PREV_ZOOM_CORTES * PREV_ZOOM_DUR_CORTE + 0.5), 0.0))
        self._dlg_zoom = DialogoZoomPrevia(
            self.root, self.arquivo, t0, self.zoom_efeito, self.zoom_intensidade, self.zoom_dur,
            self._zoom_escolheu, self._zoom_set_intensidade, self._zoom_set_dur)

    def _zoom_escolheu(self, i):
        self.chips_zoom.set(i)
        self._mudou_zoom_efeito(i)

    def _zoom_set_intensidade(self, v):
        self.s_zoom_int.set(v)
        self.lv_zoom_int.config(text=self.f_zoom_int(v))
        self._mudou_zoom_intensidade(v)

    def _zoom_set_dur(self, v):
        self.s_zoom_dur.set(v)
        self.lv_zoom_dur.config(text=self.f_zoom_dur(v))
        self._mudou_zoom_dur(v)

    def _mudou_zoom_efeito(self, i):
        self.zoom_efeito = i
        nome, desc = EFEITOS_ZOOM[i]
        self.lbl_zoom_desc.config(text=desc)
        self._salvar_zoom()
        self.set_status("Zoom dinâmico desligado." if nome == "Nenhum"
                        else f"Zoom dinâmico: {nome} — vale na exportação.")

    def _mudou_zoom_intensidade(self, v):
        self.zoom_intensidade = v
        self._salvar_zoom()

    def _mudou_zoom_dur(self, v):
        self.zoom_dur = v
        self._salvar_zoom()

    def _ligou_gpu(self, on):
        if on and not nvenc_disponivel():
            self.chave_gpu.on = False
            self.chave_gpu.desenhar()
            self.usar_gpu = False
            self.set_status("GPU indisponível (precisa de NVIDIA + ffmpeg com NVENC).")
            return
        self.usar_gpu = bool(on)
        self.set_status("Exportação na GPU (NVENC)." if on else "Exportação na CPU (x264).")

    def _ui_player(self, p):
        self.mon = tk.Canvas(p, bg="#050506", highlightthickness=0)
        self.mon.pack(fill="both", expand=True)
        self.mon.bind("<Configure>", lambda e: (self._desenhar_monitor(), self._pedir_frame()))
        self.mon.bind("<MouseWheel>", self._roda_prev)
        self.mon.bind("<Button-4>", self._roda_prev)
        self.mon.bind("<Button-5>", self._roda_prev)
        self.mon.bind("<ButtonPress-1>", self._prev_press)
        self.mon.bind("<B1-Motion>", self._prev_move)
        self.mon.bind("<ButtonRelease-1>", self._prev_soltar)
        self.mon.bind("<Double-Button-1>", self._prev_duplo)
        self.mon.bind("<Motion>", self._mon_hover_play)

        tr = tk.Frame(p, bg=PANEL)
        tr.pack(fill="x", pady=(8, 0))
        self._tr_player = tr
        self.barra_cam = tk.Frame(p, bg=PANEL2)   # só aparece ao exportar Shorts
        self._montar_barra_cam()
        self._ui_estilo_legenda(p)
        self._ui_previa_shorts()
        self.btn_play = Botao(tr, "▶  Reproduzir", self.alternar_play, "primary", padx=14, pady=5)
        self.btn_play.pack(side="left")
        self.chave_pular = Chave(tr, lambda on: setattr(self, "pular", on))
        self.chave_pular.pack(side="left", padx=(14, 6))
        tk.Label(tr, text="Pular silêncios (ver como vai ficar)", bg=PANEL, fg=TEXTO,
                 font=FONTE).pack(side="left")
        tk.Label(tr, text="Espaço = play/pausa", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="right")

        zc = tk.Frame(p, bg=PANEL)
        zc.pack(fill="x", pady=(8, 0))
        tk.Label(zc, text="Zoom da prévia", bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        tk.Label(zc, text="  ·  roda do mouse: zoom  ·  arraste: mover  ·  duplo clique: ajustar",
                 bg=PANEL, fg=MUDO, font=FONTE_S).pack(side="left")
        Botao(zc, "Ajustar", self._prev_ajustar, "ghost", padx=10, pady=1).pack(side="right", padx=(6, 0))
        Botao(zc, "+", lambda: self._zoom_prev(1.5), "ghost", padx=10, pady=1).pack(side="right", padx=(6, 0))
        self.lbl_zoom_prev = tk.Label(zc, text="100%", bg=PANEL, fg=ACCENT, font=FONTE_B, width=6)
        self.lbl_zoom_prev.pack(side="right", padx=(6, 0))
        Botao(zc, "−", lambda: self._zoom_prev(1 / 1.5), "ghost", padx=10, pady=1).pack(side="right", padx=(6, 0))

        cards = tk.Frame(p, bg=PANEL)
        cards.pack(fill="x", pady=(12, 0))
        self.cards = []
        for i, titulo in enumerate(("Silêncios", "Cortes", "Tempo em silêncio", "Duração final")):
            c = tk.Frame(cards, bg=PANEL2)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            cards.grid_columnconfigure(i, weight=1, uniform="c")
            v = tk.Label(c, text="—", bg=PANEL2, fg=TEXTO, font=(F, 18, "bold"))
            v.pack(pady=(10, 0))
            tk.Label(c, text=titulo, bg=PANEL2, fg=MUDO, font=FONTE_S).pack(pady=(0, 10))
            self.cards.append(v)

    def _desenhar_monitor(self):
        c = self.mon
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 50:
            return
        if self.arquivo and self.tem_video:
            self._monitor_video(c, W, H)
            return
        cx, cy = W / 2, H / 2 - 14
        if not self.arquivo:
            c.create_oval(cx - 34, cy - 34, cx + 34, cy + 34, outline=BORDA, width=2)
            c.create_polygon(cx - 8, cy - 14, cx - 8, cy + 14, cx + 16, cy, fill=MUDO, outline="")
            c.create_text(cx, cy + 62, text="Importe um vídeo para começar", fill=TEXTO,
                          font=(F, 13, "bold"))
            c.create_text(cx, cy + 86, text="Clique em  ＋ Importar vídeo  ou aperte Ctrl+O",
                          fill=MUDO, font=FONTE)
        elif self.silencios is None:
            c.create_text(cx, cy - 6, text=os.path.basename(self.arquivo), fill=TEXTO,
                          font=(F, 14, "bold"), width=W - 60, justify="center")
            c.create_text(cx, cy + 36, text=f"Duração {tempo_curto(self.total)}", fill=ACCENT,
                          font=(F, 12, "bold"))
            c.create_text(cx, cy + 66, text="Ajuste as opções ao lado e clique em Analisar silêncios",
                          fill=MUDO, font=FONTE)
        elif not self.silencios:
            c.create_text(cx, cy - 6, text="Nenhum silêncio encontrado", fill=TEXTO,
                          font=(F, 16, "bold"))
            c.create_text(cx, cy + 30, text="Tente um limiar mais alto ou duração menor.",
                          fill=MUDO, font=FONTE, width=W - 60, justify="center")
        else:
            soma = sum(b - a for a, b in self.silencios)
            pct = soma / self.total * 100 if self.total else 0
            novo = sum(b - a for a, b in self.trechos)
            c.create_text(cx, cy - 20, text=f"{pct:.0f}%", fill=ACCENT, font=(F, 60, "bold"))
            c.create_text(cx, cy + 38, text="do vídeo é silêncio", fill=TEXTO, font=(F, 13))
            c.create_text(cx, cy + 72,
                          text=f"{self.n_cortes} cortes  ·  {tempo_curto(self.total)} → "
                               f"{tempo_curto(novo)}  ·  economia de {tempo_curto(self.total - novo)}",
                          fill=MUDO, font=FONTE)

    # ---- prévia da legenda do vídeo normal (aparece no player quando "Legendas no vídeo" está ligado)
    def _legenda_normal_palavras(self):
        """None = ainda sem transcrição (mostra um exemplo) · [] = sem fala agora ·
        (palavras, índice_da_ativa) = bloco de até 3 palavras como será gravado no vídeo."""
        segs = self._whisper_cache.get(self.arquivo)
        if not segs:
            return None
        t = self.pos
        for item in segs:
            s0, e0 = item[0], item[1]
            if not (s0 - 0.05 <= t <= e0 + 0.3):
                continue
            words = item[3] if len(item) > 3 and item[3] else None
            if not words:
                ps = item[2].split()
                d = (e0 - s0) / max(len(ps), 1)
                words = [(s0 + k * d, s0 + (k + 1) * d, w) for k, w in enumerate(ps)]
            achado = None
            for g in range(0, len(words), 3):          # vale o bloco mais recente que já começou
                bloco = words[g:g + 3]
                if bloco and bloco[0][0] - 0.05 <= t <= bloco[-1][1] + 0.3:
                    achado = bloco
            if achado:
                ativa = 0
                for k, (wi, _wf, _w) in enumerate(achado):
                    if wi <= t:
                        ativa = k
                return [w[2] for w in achado], ativa
        return []

    def _desenhar_legenda_normal(self, c, W, H):
        if not getattr(self, "leg_export", False) or self.modo_webcam:
            return
        x0, y0, w, h = self._area_imagem_prev()
        est = self.estilo_legenda
        px = max(8, int(round(est["tamanho"] * h / 1920)))       # mesma proporção do vídeo exportado
        try:
            fonte = self._fonte_titulo_prev(est["fonte"], px)
        except tk.TclError:
            fonte = tkfont.Font(family="Arial", size=-px, weight="bold")
        dados = self._legenda_normal_palavras()
        exemplo = dados is None
        if exemplo:
            palavras, ativa = ["Isso", "vai", "bombar"], 1
        elif not dados:
            return
        else:
            palavras, ativa = dados
        if est["maiusculas"]:
            palavras = [p.upper() for p in palavras]
        esp = fonte.measure(" ")
        larg = [fonte.measure(p) for p in palavras]
        total = sum(larg) + esp * (len(palavras) - 1)
        x = max(x0 + w / 2 - total / 2, 4)
        pos = self.leg_export_pos if self.leg_export_pos in (0, 1, 2) else 0
        ly = min(max(y0 + h * (1 - _MARGEM_LEG[pos]), px + 6), H - 6)
        o = int(round(est["contorno"] * h / 1920))
        cor_o = est.get("cor_contorno") or "#000000"
        for i, pal in enumerate(palavras):
            cor = est["cor_destaque"] if i == ativa else est["cor_texto"]
            if o > 0:
                for dx, dy in ((-o, -o), (o, -o), (-o, o), (o, o), (-o, 0), (o, 0), (0, -o), (0, o)):
                    c.create_text(x + dx, ly + dy, anchor="sw", text=pal, font=fonte, fill=cor_o)
            c.create_text(x, ly, anchor="sw", text=pal, font=fonte, fill=cor)
            x += larg[i] + esp
        if exemplo:
            self._etiqueta(c, W / 2, ly - px * 1.5, "exemplo · use 🎙 Transcrever (Ajustes › Exportação) "
                           "para ver a fala real", fg=MUDO, anchor="s")

    def _dest_qtd_slider(self, v):
        self.dest_qtd = int(v)
        self.v_dest_qtd.set(str(self.dest_qtd))

    def _dest_qtd_digitada(self, _e=None):
        """Quantidade de melhores momentos digitada (1 a 500); o controle deslizante acompanha até 50."""
        try:
            n = int(float(self.v_dest_qtd.get().strip().replace(",", ".")))
        except ValueError:
            n = int(self.dest_qtd)
        n = min(max(n, 1), 500)
        self.dest_qtd = n
        self.v_dest_qtd.set(str(n))
        self.lv_dest_qtd.config(text=str(n))
        self.s_dest_qtd.set(min(n, 50))

    def _montar_barra_cam(self):
        """(Re)constrói a barra do Short: linha 1 = botões; linha 2 = Legendas, Webcam nítida e taxa de bits.
        Duas linhas para o interruptor de legenda não ficar cortado quando a janela é estreita."""
        for w in list(self.barra_cam.winfo_children()):
            w.destroy()
        l1 = tk.Frame(self.barra_cam, bg=PANEL2)
        l1.pack(fill="x")
        Botao(l1, "Cancelar", self._cam_cancelar, "ghost", padx=10, pady=3).pack(side="right", padx=(0, 8))
        Botao(l1, "Sem webcam", lambda: self._cam_confirmar(False), "ghost",
              padx=10, pady=3).pack(side="right", padx=(0, 6))
        Botao(l1, "✓ Exportar Shorts", lambda: self._cam_confirmar(True), "primary",
              padx=10, pady=3).pack(side="right", padx=(0, 6))
        Botao(l1, "💬 Legenda", self._btn_caixa_legenda, "ghost", padx=8, pady=3).pack(side="right", padx=(0, 6))
        Botao(l1, "📝 Editar", self.abrir_editor_legendas, "ghost", padx=8, pady=3).pack(side="right", padx=(0, 4))
        Botao(l1, "🏷 Título", self._btn_caixa_titulo, "ghost", padx=8, pady=3).pack(side="right", padx=(0, 4))
        Botao(l1, "📷 Webcam", self._btn_caixa_webcam, "ghost", padx=8, pady=3).pack(side="right", padx=(0, 4))
        Botao(l1, "🎨 Todos", self._mostrar_estilo, "ghost", padx=8, pady=3).pack(side="right", padx=(0, 4))
        tk.Label(l1, text="📷 Arraste sobre a WEBCAM", bg=PANEL2, fg=DOURADO,
                 font=FONTE_B).pack(side="left", padx=10, pady=6)
        l2 = tk.Frame(self.barra_cam, bg=PANEL2)
        l2.pack(fill="x", pady=(0, 6))
        self.chave_legenda_shorts = Chave(l2, self._ligou_legenda_shorts, bg=PANEL2)
        self.chave_legenda_shorts.on = bool(self.shorts_legenda)
        self.chave_legenda_shorts.desenhar()
        self.chave_legenda_shorts.pack(side="left", padx=(10, 4))
        tk.Label(l2, text="Legendas nos Shorts", bg=PANEL2, fg=TEXTO, font=FONTE).pack(side="left")
        self.chave_cam_nitida = Chave(l2, self._ligou_cam_nitida, bg=PANEL2)
        self.chave_cam_nitida.on = CAM_NITIDA
        self.chave_cam_nitida.desenhar()
        self.chave_cam_nitida.pack(side="left", padx=(14, 4))
        tk.Label(l2, text="Webcam nítida", bg=PANEL2, fg=TEXTO, font=FONTE).pack(side="left")
        tk.Label(l2, text="Taxa de bits", bg=PANEL2, fg=TEXTO, font=FONTE).pack(side="left", padx=(16, 4))
        self._rotulos_taxa_bar = ["Auto"] + [f"{k // 1000} Mbps" for k in TAXAS_KBPS[1:]]
        self.cmb_taxa_bar = ttk.Combobox(l2, values=self._rotulos_taxa_bar, state="readonly", width=9)
        self._sincronizar_taxa_bar()
        self.cmb_taxa_bar.bind("<<ComboboxSelected>>", self._taxa_bar_escolheu)
        self.cmb_taxa_bar.pack(side="left")

    def _sincronizar_taxa_bar(self):
        try:
            k = self.kbps_shorts
            self.cmb_taxa_bar.set(self._rotulos_taxa_bar[TAXAS_KBPS.index(k)] if k in TAXAS_KBPS
                                  else f"{k / 1000:g} Mbps")
        except Exception:
            pass

    def _taxa_bar_escolheu(self, _e=None):
        try:
            i = self._rotulos_taxa_bar.index(self.cmb_taxa_bar.get())
        except ValueError:
            return
        self._taxa_shorts_mudou(TAXAS_KBPS[i])
        try:
            if self.sel_taxa_shorts.winfo_exists():
                self.sel_taxa_shorts.set(self.kbps_shorts)
        except Exception:
            pass

    def _taxa_shorts_mudou(self, kbps):
        self.kbps_shorts = _kbps_valido(kbps)
        cfg = ler_config()
        cfg["kbps_shorts"] = self.kbps_shorts
        gravar_config(cfg)
        self._sincronizar_taxa_bar()
        self.set_status("Shorts: " + ("taxa de bits automática." if not self.kbps_shorts
                                      else f"{self.kbps_shorts / 1000:g} Mbps fixo."))

    # ------------------------------------------------ aba 💬 LEGENDAS (vídeo comum e Shorts)
    def _ui_legendas(self, p):
        tk.Label(p, text="💬  Legendas", bg=PANEL, fg=TEXTO, font=FONTE_B, anchor="w").pack(fill="x")
        tk.Label(p, text="Cria as legendas da fala do vídeo e já abre a janela de edição para você corrigir "
                         "o texto e os tempos. Vale para o vídeo comum e para os Shorts.",
                 bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left", wraplength=210).pack(
            fill="x", pady=(2, 0))
        Botao(p, "💬  Criar legendas", self.criar_legendas, "primary").pack(fill="x", pady=(10, 0))
        Botao(p, "✏  Editar legendas", self.abrir_editor_legendas, "ghost", pady=5).pack(fill="x", pady=(6, 0))
        self.lbl_leg_info = tk.Label(p, text="", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w",
                                     justify="left", wraplength=210)
        self.lbl_leg_info.pack(fill="x", pady=(6, 0))

        l1 = tk.Frame(p, bg=PANEL)
        l1.pack(fill="x", pady=(12, 0))
        self.chave_leg_aba_video = Chave(l1, self._ligou_leg_export)
        self.chave_leg_aba_video.pack(side="left")
        self.chave_leg_aba_video.on = bool(self.leg_export)
        self.chave_leg_aba_video.desenhar()
        tk.Label(l1, text="Legendas no vídeo", bg=PANEL, fg=TEXTO, font=FONTE).pack(side="left", padx=8)
        self.chips_leg_aba_pos = Chips(p, POS_LEGENDA_EXPORT, self.leg_export_pos, self._leg_export_pos_mudou)
        self.chips_leg_aba_pos.pack(fill="x", pady=(4, 0))
        l2 = tk.Frame(p, bg=PANEL)
        l2.pack(fill="x", pady=(10, 0))
        self.chave_leg_aba_shorts = Chave(l2, self._ligou_legenda_shorts)
        self.chave_leg_aba_shorts.pack(side="left")
        self.chave_leg_aba_shorts.on = bool(self.shorts_legenda)
        self.chave_leg_aba_shorts.desenhar()
        tk.Label(l2, text="Legendas nos Shorts", bg=PANEL, fg=TEXTO, font=FONTE).pack(side="left", padx=8)

        Botao(p, "🎨  Estilo da legenda", self._mostrar_estilo_legenda, "ghost", pady=5).pack(fill="x", pady=(12, 0))
        Botao(p, "🌐  Idioma da transcrição", self._mostrar_estilo_webcam, "ghost", pady=5).pack(fill="x", pady=(6, 0))
        Botao(p, "🗑  Apagar legendas", self.apagar_legendas, "ghost", pady=5).pack(fill="x", pady=(6, 0))
        tk.Label(p, text="As correções que você fizer ficam salvas no projeto e são usadas na exportação do "
                         "vídeo e dos Shorts.", bg=PANEL, fg=MUDO, font=FONTE_S, anchor="w", justify="left",
                 wraplength=210).pack(fill="x", pady=(8, 0))
        self._dlg_leg = None

    def _leg_info(self):
        try:
            segs = self._whisper_cache.get(self.arquivo) if self.arquivo else None
            if not self.arquivo:
                self.lbl_leg_info.config(text="Importe um vídeo para criar as legendas.", fg=MUDO)
            elif segs:
                self.lbl_leg_info.config(text=f"✔ {len(segs)} frases prontas neste vídeo.", fg=ACCENT)
            else:
                self.lbl_leg_info.config(text="Este vídeo ainda não tem legendas.", fg=MUDO)
        except (AttributeError, tk.TclError):
            pass

    def criar_legendas(self):
        """Transcreve a fala (Whisper) e, ao terminar, liga as legendas e abre a janela de edição."""
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        arq = self.arquivo
        if self._whisper_cache.get(arq):
            r = messagebox.askyesnocancel(
                "Legendas", "Este vídeo já tem legendas.\n\nSim = abrir a edição\n"
                            "Não = criar tudo de novo (as correções feitas serão perdidas)\nCancelar = nada")
            if r is None:
                return
            if r:
                self.abrir_editor_legendas()
                return
            for d in (self._whisper_cache, self._whisper_modelos, self._whisper_idiomas, self._whisper_cobertura):
                d.pop(arq, None)
        instalar = False
        if not whisper_instalado():
            instalar = messagebox.askyesno(
                "Legendas", "As legendas usam o pacote 'faster-whisper', que ainda não está instalado.\n\n"
                            "Instalar agora? (precisa de internet; alguns minutos e ~200 MB)")
            if not instalar:
                return
        faixas = list(self.trechos) if self.trechos else None
        self._ocupar(True, "Criando as legendas (transcrevendo a fala)...", indeterminado=True, cancelavel=True)
        threading.Thread(target=self._t_criar_legendas, args=(arq, faixas, instalar),
                         daemon=True, name="criar-legendas").start()

    def _t_criar_legendas(self, arq, faixas, instalar):
        try:
            if instalar:
                ok, erro = instalar_pacote("faster-whisper")
                if not (ok and whisper_instalado()):
                    self.q.put(lambda: (self._ocupar(False),
                                        messagebox.showerror("Falha ao instalar",
                                                             (erro or "Feche e abra o app e tente de novo.")[-500:])))
                    return
            segs = self._obter_transcricao_cache(arq, "Criando as legendas (transcrevendo a fala)...",
                                                 faixas=faixas)
            self.q.put(lambda: self._pos_criar_legendas(bool(segs), arq))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: (self._ocupar(False), self._erro(err)))

    def _pos_criar_legendas(self, ok, arq):
        self._ocupar(False)
        self._leg_info()
        if self._cancel_event.is_set():
            self.set_status("Criação das legendas cancelada.")
            return
        if not ok:
            self.set_status("Nenhuma fala detectada (confira o idioma da transcrição).")
            return
        # criou as legendas = quer ver nos dois: liga no vídeo comum e nos Shorts
        if not self.leg_export:
            self.leg_export = True
            self._salvar_leg_export()
            self._sync_leg_export_ui()
        if not self.shorts_legenda:
            self.shorts_legenda = True
            self._sync_chaves_legenda_shorts(True)
            try:
                _c = ler_config()
                _c["shorts_legenda"] = True
                gravar_config(_c)
            except Exception:
                pass
        self._desenhar_monitor()
        self.set_status("Legendas criadas e ligadas no vídeo e nos Shorts. Revise na janela de edição.")
        if arq == self.arquivo:
            self.abrir_editor_legendas()

    def abrir_editor_legendas(self):
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        segs = self._whisper_cache.get(self.arquivo)
        if not segs:
            messagebox.showinfo("Legendas", "Este vídeo ainda não tem legendas.\n\n"
                                            "Clique em “Criar legendas” (aba 💬 Legendas) primeiro.")
            return
        dlg = getattr(self, "_dlg_leg", None)
        try:
            if dlg is not None and dlg.winfo_exists():
                dlg.lift()
                dlg.focus_force()
                return
        except tk.TclError:
            pass
        arq = self.arquivo
        self._dlg_leg = DialogoLegendas(self.root, segs, arq,
                                        lambda lista, a=arq: self._salvar_legendas_editadas(a, lista), self.pos)

    def _salvar_legendas_editadas(self, arq, lista):
        self._whisper_cache[arq] = [(a, b, t, list(w)) for a, b, t, w in lista]
        # o que o usuário corrigiu vale mais que uma nova transcrição: marca o cache como válido
        self._whisper_modelos[arq] = MODELOS_WHISPER[self.modelo_whisper][1]
        self._whisper_idiomas[arq] = getattr(self, "idioma_whisper", IDIOMA_WHISPER_PADRAO)
        self._leg_info()
        self._desenhar_monitor()
        self.set_status(f"Legendas salvas ({len(lista)} frases). Elas já valem na prévia e na exportação.")

    def apagar_legendas(self):
        if not self.arquivo or not self._whisper_cache.get(self.arquivo):
            self.set_status("Não há legendas neste vídeo.")
            return
        if not messagebox.askyesno("Apagar legendas", "Apagar as legendas deste vídeo (incluindo as correções)?\n\n"
                                                      "Você pode criar de novo quando quiser."):
            return
        for d in (self._whisper_cache, self._whisper_modelos, self._whisper_idiomas, self._whisper_cobertura):
            d.pop(self.arquivo, None)
        self._leg_info()
        self._desenhar_monitor()
        self.set_status("Legendas apagadas.")

    def _salvar_leg_export(self):
        cfg = ler_config()
        cfg["leg_export"] = bool(self.leg_export)
        cfg["leg_export_pos"] = self.leg_export_pos
        gravar_config(cfg)

    def _ligou_leg_export(self, on):
        self.leg_export = bool(on)
        self._salvar_leg_export()
        self._sync_leg_export_ui()
        self._desenhar_monitor()
        self.set_status("Legendas ligadas: aparecem na prévia e no vídeo exportado." if on
                        else "Legendas desligadas.")

    def _leg_export_pos_mudou(self, i):
        self.leg_export_pos = i
        self._salvar_leg_export()
        self._desenhar_monitor()

    def _sync_leg_export_ui(self):
        """Depois do diálogo de exportação: reflete o que foi escolhido nos controles do painel."""
        for nome in ("chave_leg_exp", "chave_leg_aba_video"):
            ch = getattr(self, nome, None)
            try:
                if ch is not None and ch.on != bool(self.leg_export):
                    ch.on = bool(self.leg_export)
                    ch.desenhar()
            except (AttributeError, tk.TclError):
                pass
        for nome in ("chips_leg_exp_pos", "chips_leg_aba_pos"):
            cp = getattr(self, nome, None)
            try:
                if cp is not None:
                    cp.set(self.leg_export_pos)
            except (AttributeError, tk.TclError):
                pass
        try:
            self._desenhar_monitor()
        except (AttributeError, tk.TclError):
            pass

    def transcrever_previa(self):
        """Transcreve a fala (nos trechos mantidos) para a prévia mostrar a legenda real."""
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        instalar = False
        if not whisper_instalado():
            instalar = messagebox.askyesno(
                "Transcrição", "A transcrição usa o pacote 'faster-whisper', que ainda não está instalado.\n\n"
                               "Instalar agora? (precisa de internet; alguns minutos e ~200 MB)")
            if not instalar:
                return
        faixas = list(self.trechos) if self.trechos else None
        self._ocupar(True, "Transcrevendo a fala para a prévia da legenda...", indeterminado=True,
                     cancelavel=True)
        threading.Thread(target=self._t_transcrever_previa, args=(self.arquivo, faixas, instalar),
                         daemon=True, name="transc-previa").start()

    def _t_transcrever_previa(self, arq, faixas, instalar):
        try:
            if instalar:
                ok, erro = instalar_pacote("faster-whisper")
                if not (ok and whisper_instalado()):
                    self.q.put(lambda: (self._ocupar(False),
                                        messagebox.showerror("Falha ao instalar",
                                                             (erro or "Feche e abra o app e tente de novo.")[-500:])))
                    return
            segs = self._obter_transcricao_cache(arq, "Transcrevendo a fala para a prévia da legenda...",
                                                 faixas=faixas)
            self.q.put(lambda: self._pos_transcrever_previa(bool(segs)))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: (self._ocupar(False), self._erro(err)))

    def _pos_transcrever_previa(self, ok):
        self._ocupar(False)
        self.set_status("Transcrição pronta: a legenda real aparece na prévia (dê play ou mova o cursor)."
                        if ok else "Nenhuma fala detectada (confira o idioma da transcrição).")
        self._desenhar_monitor()

    def _etiqueta(self, c, x, y, txt, fg=TEXTO, anchor="nw", fundo="#0d0d0f", fonte=FONTE_S):
        t = c.create_text(x, y, anchor=anchor, text=txt, fill=fg, font=fonte)
        x1, y1, x2, y2 = c.bbox(t)
        r = c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 3, fill=fundo, outline="")
        c.tag_lower(r, t)
        return x2 + 6

    def _regioes_corte(self):
        """Regiões que serão removidas (complemento dos trechos mantidos).
        Usado pelo 'Pular silêncios' na prévia e pela marcação visual."""
        if not self.trechos:
            # fallback antigo baseado só nos silêncios detectados
            out = []
            for a, b in (self.silencios or []):
                x, y = a + self.margem, b - self.margem
                if y - x > 0.05:
                    out.append((x, y))
            return out
        # complementos dos trechos atuais (inclui cortes manuais)
        out, cursor = [], 0.0
        for a, b in sorted(self.trechos):
            if a - cursor > 0.05:
                out.append((cursor, a))
            cursor = b
        if self.total - cursor > 0.05:
            out.append((cursor, self.total))
        return out

    def _em_corte(self):
        return any(a <= self.pos <= b for a, b in self._regioes_corte())

    def _monitor_video(self, c, W, H):
        if self._img is not None:
            c.create_image(W / 2, H / 2, image=self._img)
        else:
            msg = "Prévia indisponível" if self._prev_falhou else "Carregando prévia..."
            c.create_text(W / 2, H / 2, text=msg, fill=MUDO, font=FONTE)
        x = 10 + self._etiqueta(c, 10, 10, f"{tempo_curto(self.pos, 1)} / {tempo_curto(self._dur_play())}") - 10
        if self._em_corte():
            self._etiqueta(c, x + 6, 10, "SILÊNCIO · será cortado", fg="#ffffff", fundo=VERMELHO)
        if self.modo_webcam:
            self._desenhar_sel_webcam(c)
        if self.silencios is not None:
            novo = sum(b - a for a, b in self.trechos)
            info = f"{self.n_cortes} cortes  ·  {tempo_curto(self.total)} → {tempo_curto(novo)}"
            self._etiqueta(c, W - 10, 10, info, anchor="ne", fg=ACCENT)
        self._desenhar_legenda_normal(c, W, H)
        self._desenhar_botao_play_mon(c, W, H)

    def _desenhar_botao_play_mon(self, c, W, H):
        """Botão ▶/⏸ redondo sobre a prévia (canto inferior esquerdo)."""
        r = 22
        cx, cy = 14 + r, H - 14 - r
        self._play_box = (cx, cy, r)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#0d0d0f", outline=ACCENT,
                      width=2, tags="btnplay")
        if self.tocando:      # pausar: duas barras
            c.create_rectangle(cx - 8, cy - 9, cx - 3, cy + 9, fill=ACCENT, outline="", tags="btnplay")
            c.create_rectangle(cx + 3, cy - 9, cx + 8, cy + 9, fill=ACCENT, outline="", tags="btnplay")
        else:                 # play: triângulo
            c.create_polygon(cx - 6, cy - 10, cx - 6, cy + 10, cx + 11, cy,
                             fill=ACCENT, outline="", tags="btnplay")

    def _sobre_botao_play_mon(self, e):
        b = getattr(self, "_play_box", None)
        if not b or not (self.arquivo and self.tem_video):
            return False
        cx, cy, r = b
        return (e.x - cx) ** 2 + (e.y - cy) ** 2 <= (r + 2) ** 2

    def _mon_hover_play(self, e):
        try:
            self.mon.config(cursor="hand2" if self._sobre_botao_play_mon(e) else "")
        except tk.TclError:
            pass

    def _dur_tl(self):
        return self.total if self.arquivo else self.musica_dur

    @staticmethod
    def _folga_tl(total):
        """Espaço livre mostrado depois do fim do vídeo (para soltar outro vídeo e juntar)."""
        return min(max(total * 0.25, 6.0), 900.0)

    def _musica_fim_ef(self):
        """Fim da música na timeline. Sem aparo (None): vai até o fim do vídeo (repetindo se for curta);
        se a música é MAIOR que o vídeo, NÃO é cortada: segue até o fim dela (dá para juntar mais vídeos)."""
        if self.musica_fim is not None:
            return self.musica_fim
        if self.musica_arquivo and self.musica_dur > 0 and \
                (self.musica_ini or 0.0) + self.musica_dur > self.total + 0.05:
            return (self.musica_ini or 0.0) + self.musica_dur
        return self.total

    def _dur_play(self):
        """Até onde o play/timeline podem ir: o fim do vídeo OU o fim da música/áudios, se passarem dele."""
        d = self._dur_tl()
        if not self.arquivo:
            return d
        fim = d
        if self.musica_arquivo:
            fim = max(fim, self._musica_fim_ef())
        for k in range(self.N_AUDIOS_X):
            if self.audios_x[k]:
                fim = max(fim, self._ax_fim(k))
        return fim

    def _dur_vista(self):
        """Duração da área visível da timeline = o que for maior (vídeo, música, áudios) + espaço livre no fim."""
        d = self._dur_tl()
        if not (self.arquivo and d > 0):
            return d
        return max(d + self._folga_tl(d), self._dur_play() * 1.03)

    def _desenhar_timeline(self):
        c = self.tl
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 120 or self._dur_tl() <= 0:
            return
        L, R = 78, 16
        x0, x1 = L, W - R
        self.v_dur = min(max(self.v_dur, 1e-3), self._dur_vista())
        self._limitar_vista()
        sx = (x1 - x0) / self.v_dur
        self._geom = (x0, x1, sx)
        vi = self.v_ini
        vf = vi + self.v_dur
        self.lbl_zoom_tl.config(text=f"{self._dur_vista() / self.v_dur * 100:.0f}%")

        def X(t):
            return x0 + (min(max(t, vi), vf) - vi) * sx

        def visivel(a, b):
            return b > vi and a < vf

        passos = [0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200]
        passo = next((p for p in passos if p * sx >= 90), passos[-1])
        dec = 1 if passo < 1 else 0
        k = int(vi // passo)
        while True:
            t = k * passo
            if t > vf + 1e-9:
                break
            if t >= vi - 1e-9:
                x = x0 + (t - vi) * sx
                c.create_line(x, 20, x, 28, fill=MUDO)
                c.create_text(x + 3, 12, anchor="w", text=tempo_curto(t, dec), fill=MUDO, font=FONTE_S)
            k += 1

        # Faixa única: Original (forma de onda + silêncios) + Resultado (trechos mantidos embaixo)
        y1, y2 = 32, 108
        y_res = 86  # início da faixa de trechos mantidos (Resultado) dentro do mesmo bloco
        c.create_text(10, (y1 + y_res) / 2, anchor="w", text="Original", fill=MUDO, font=FONTE_S)
        c.create_text(10, (y_res + y2) / 2, anchor="w", text="Resultado", fill=MUDO, font=FONTE_S)
        c.create_rectangle(x0, y1, x1, y2, fill="#0c0c0e", outline=CLIPE_BORDA)
        # espaço livre depois do fim do vídeo: é onde se solta outro vídeo para juntar
        if self.arquivo and self.tem_video and vf > self.total + 0.01:
            xz0, xz1 = max(X(self.total), x0), x1
            if xz1 - xz0 > 8:
                c.create_rectangle(xz0 + 3, y1 + 3, xz1 - 2, y2 - 3, outline=BORDA, dash=(4, 4))
                if xz1 - xz0 > 150:
                    c.create_text((xz0 + xz1) / 2, (y1 + y2) / 2, text="＋ solte aqui outro vídeo\npara juntar",
                                  fill=MUDO, font=FONTE_S, justify="center")
        # linha divisória visual entre forma de onda e trechos mantidos
        c.create_line(x0, y_res, x1, y_res, fill=BORDA, width=1)
        # região ativa do vídeo (após trim nas pontas)
        v_ini = min(max(self.vid_ini, 0.0), max(self.total - 0.1, 0.0)) if self.arquivo else 0.0
        v_fim = self.vid_fim if (self.arquivo and self.vid_fim is not None) else (self.total or 1.0)
        v_fim = min(max(v_fim, v_ini + 0.1), max(self.total or 1.0, v_ini + 0.1))
        xa_v, xb_v = X(v_ini), X(v_fim)
        xa_v = max(xa_v, x0)
        xb_v = min(xb_v, x1)
        if self.arquivo and xb_v > xa_v:
            c.create_rectangle(xa_v, y1, xb_v, y_res, fill=CLIPE, outline=CLIPE_BORDA)
        self._vid_handles = (xa_v, xb_v, x0, x1) if self.arquivo else None
        for a, b in (self.silencios or []):
            if visivel(a, b) and b > v_ini and a < v_fim:
                c.create_rectangle(max(X(a), xa_v), y1 + 1, min(X(b), xb_v), y_res - 1,
                                   fill=VERMELHO_ESC, outline="")
                c.create_rectangle(max(X(a), xa_v), y1 + 1, min(X(b), xb_v), y1 + 4,
                                   fill=VERMELHO, outline="")
        # com miniaturas, elas ocupam o topo do "Original" e a forma de onda fica na parte de baixo
        fr_on = bool(self.arquivo and self.tem_video and self.mostrar_quadros and (xb_v - xa_v) > 20)
        zona_ini = y1 + (self.QD_H + 2 if fr_on else 0)
        if self.picos and self.arquivo:
            n = len(self.picos)
            colunas = min(max(int((xb_v - xa_v) // 3), 1), 400)
            meio = (zona_ini + y_res) / 2
            alto = (y_res - zona_ini - (6 if fr_on else 12)) / 2
            dur = self._dur_tl() or 1.0
            for k in range(colunas):
                ta = v_ini + (v_fim - v_ini) * k / colunas
                tb = v_ini + (v_fim - v_ini) * (k + 1) / colunas
                ia = min(int(ta / dur * n), n - 1)
                ib = max(min(int(tb / dur * n), n), ia + 1)
                v = 0.0
                for p in range(ia, ib):
                    if self.picos[p] > v:
                        v = self.picos[p]
                h = max(v * alto, 1)
                x = xa_v + 1 + k * max((xb_v - xa_v) / colunas, 1)
                c.create_line(x, meio - h, x, meio + h, fill=ACCENT_DIM)

        # miniaturas dos quadros do vídeo (faixa no topo do Original)
        self._fr_vis = set()
        self._fr_tmp = []
        if fr_on:
            QW, QH = self.QD_W, self.QD_H
            passo_q = next((p for p in self.QD_PASSOS if p * sx >= QW), self.QD_PASSOS[-1])
            a_vis, b_vis = max(vi, v_ini), min(vf, v_fim)
            chaves, pedir = [], []
            for k in range(int(a_vis // passo_q), int(b_vis // passo_q) + 1):
                xa_t = x0 + (k * passo_q - vi) * sx
                xb_t = x0 + ((k + 1) * passo_q - vi) * sx
                lo, hi = max(xa_t, xa_v), min(xb_t, xb_v)
                if hi - lo < 2:
                    continue
                chave = (self.arquivo, passo_q, k)
                chaves.append(chave)
                if chave not in self._fr_cache:
                    pedir.append(chave)
                    continue
                img = self._fr_cache[chave]
                if img is None:
                    continue
                ix = xa_t + (xb_t - xa_t - QW) / 2              # miniatura centralizada no seu pedaço
                vx0, vx1 = max(ix, lo), min(ix + QW, hi)
                if vx1 - vx0 < 1:
                    continue
                if vx0 <= ix + 0.5 and vx1 >= ix + QW - 0.5:
                    c.create_image(int(round(ix)), y1 + 1, anchor="nw", image=img)
                else:                                           # ponta cortada pela borda: recorta
                    ox, cw = int(round(vx0 - ix)), int(round(vx1 - vx0))
                    if cw >= 1:
                        try:
                            sub = tk.PhotoImage(width=cw, height=QH)
                            sub.tk.call(sub, "copy", img, "-from", ox, 0, min(ox + cw, QW), QH)
                            self._fr_tmp.append(sub)
                            c.create_image(int(round(vx0)), y1 + 1, anchor="nw", image=sub)
                        except tk.TclError:
                            pass
            self._fr_vis = set(chaves)
            self._fr_pedir(pedir)
            c.create_line(xa_v, y1 + QH + 1, xb_v, y1 + QH + 1, fill=BORDA)
            for a, b in (self.silencios or []):                 # silêncios continuam marcados em vermelho
                if visivel(a, b) and b > v_ini and a < v_fim:
                    c.create_rectangle(max(X(a), xa_v), y1 + QH - 2, min(X(b), xb_v), y1 + QH + 1,
                                       fill=VERMELHO, outline="")

        # Espelha os cortes do Resultado no Original: lacunas removidas ficam
        # sombreadas e cada divisão manual recebe um marcador vertical.
        if self.trechos and self.arquivo:
            mantidos = sorted((max(float(a), v_ini), min(float(b), v_fim))
                              for a, b in self.trechos
                              if float(b) > v_ini and float(a) < v_fim)
            cursor_corte = v_ini
            anterior = None
            for a, b in mantidos:
                if a > cursor_corte + 0.03 and visivel(cursor_corte, a):
                    xc0, xc1 = max(X(cursor_corte), xa_v), min(X(a), xb_v)
                    if xc1 > xc0:
                        c.create_rectangle(xc0, y1, xc1, y_res, fill="#542126",
                                           stipple="gray50", outline=VERMELHO, dash=(3, 2))
                        c.create_line(xc0, y1, xc1, y1, fill=VERMELHO, width=3)
                        if xc1 - xc0 > 58:
                            c.create_text((xc0 + xc1) / 2, y1 + 7, anchor="n", text="REMOVIDO",
                                          fill="#ffffff", font=FONTE_S)
                    for tc in (cursor_corte, a):
                        if vi <= tc <= vf:
                            xt = X(tc)
                            c.create_line(xt, y1, xt, y_res, fill=VERMELHO, dash=(3, 2), width=2)
                elif anterior is not None and abs(a - anterior) <= 0.03 and vi <= a <= vf:
                    xt = X(a)
                    c.create_line(xt, y1, xt, y_res, fill="#ffffff", dash=(2, 2), width=2)
                    c.create_line(xt, y_res - 5, xt, y_res, fill=ACCENT, width=3)
                cursor_corte = max(cursor_corte, b)
                anterior = b
            if cursor_corte < v_fim - 0.03 and visivel(cursor_corte, v_fim):
                xc0, xc1 = max(X(cursor_corte), xa_v), min(X(v_fim), xb_v)
                if xc1 > xc0:
                    c.create_rectangle(xc0, y1, xc1, y_res, fill="#542126",
                                       stipple="gray50", outline=VERMELHO, dash=(3, 2))
                    c.create_line(xc0, y1, xc1, y1, fill=VERMELHO, width=3)
                    if xc1 - xc0 > 58:
                        c.create_text((xc0 + xc1) / 2, y1 + 7, anchor="n", text="REMOVIDO",
                                      fill="#ffffff", font=FONTE_S)
                    if vi <= cursor_corte <= vf:
                        xt = X(cursor_corte)
                        c.create_line(xt, y1, xt, y_res, fill=VERMELHO, dash=(3, 2), width=2)

        # melhores momentos (dourado)
        for i, (a, b, _nota) in enumerate(self.destaques):
            if not (visivel(a, b) and b > v_ini and a < v_fim):
                continue
            xa_d, xb_d = max(X(a), xa_v), min(X(b), xb_v)
            if xb_d <= xa_d:
                continue
            c.create_rectangle(xa_d, y1, xb_d, y_res, outline=DOURADO,
                               width=3 if self.dest_sel == i else 1)
            c.create_rectangle(xa_d, y_res - 5, xb_d, y_res - 1, fill=DOURADO, outline="")
            c.create_text(xa_d + 5, y1 + 6, anchor="nw", text=f"★{i + 1}", fill=DOURADO, font=FONTE_B)

        # divisórias e nomes dos clipes unidos (estilo CapCut)
        if self.videos and self.arquivo:
            limites = [0.0] + list(self.juncoes) + [self.total]
            for i, caminho in enumerate(self.videos):
                a = limites[i] if i < len(limites) else 0.0
                b = limites[i + 1] if i + 1 < len(limites) else self.total
                if b > vi and a < vf:
                    xa_c, xb_c = X(max(a, vi)), X(min(b, vf))
                    if self.sel_tl == ("video", i):
                        c.create_rectangle(xa_c + 1, y1 + 1, xb_c - 1, y_res - 1,
                                           outline=ACCENT_H, width=3)
                    if i > 0 and vi < a < vf:
                        c.create_line(X(a), y1, X(a), y2, fill="#ffffff", dash=(3, 3), width=2)
                    if xb_c - xa_c > 40:
                        nm = os.path.basename(caminho)
                        if len(nm) > 18:
                            nm = nm[:16] + "…"
                        c.create_text(xa_c + 8, y_res - 4, anchor="sw",
                                      text=f"{i + 1}. {nm}", fill="#ffffff", font=FONTE_S)
        else:
            for tj in self.juncoes:
                if vi < tj < vf and v_ini < tj < v_fim:
                    xj = X(tj)
                    c.create_line(xj, y1, xj, y2, fill="#ffffff", dash=(3, 3))
        self._voz_y = (y1, y_res)
        if self.arquivo:
            # handles brancos nas pontas do vídeo original (arrastar para diminuir)
            if xb_v - xa_v > 14:
                c.create_rectangle(xa_v, y1, xa_v + 6, y_res, fill="#ffffff", outline="")
                c.create_rectangle(xb_v - 6, y1, xb_v, y_res, fill="#ffffff", outline="")
            yv = y_res - (min(max(self.vol_voz, 0.0), 3.0)) / 3.0 * (y_res - y1)
            c.create_line(xa_v, yv, xb_v, yv, fill="#ff9f43", width=2)
            c.create_oval(min(xb_v, x1) - 11, yv - 5, min(xb_v, x1) - 1, yv + 5, fill="#ff9f43", outline="")
            c.create_text(min(xb_v, x1) - 16, min(max(yv, y1 + 9), y_res - 9), anchor="e",
                          text=f"Voz {int(round(self.vol_voz * 100))}%", fill="#ff9f43", font=FONTE_B)
            if v_ini > 0.05 or v_fim < self.total - 0.05:
                c.create_text(xa_v + 10, y1 + 4, anchor="nw",
                              text=f"{tempo_curto(v_ini)}–{tempo_curto(v_fim)}",
                              fill="#ffffff", font=FONTE_S)
        else:
            c.create_text((x0 + x1) / 2, (y1 + y_res) / 2, text="Nenhum vídeo importado",
                          fill=MUDO, font=FONTE_S)

        # Resultado integrado: trechos mantidos na parte de baixo do mesmo bloco
        self._res_y = (y_res, y2)
        c.create_rectangle(x0, y_res, x1, y2, fill=PANEL2, outline="")
        if self.silencios is not None or self.trechos:
            for i, (a, b) in enumerate(self.trechos):
                if visivel(a, b):
                    xa, xb = X(a), max(X(b), X(a) + 1)
                    selecionado = (self.sel_trecho == i)
                    fill = ACCENT if selecionado else MANTIDO
                    outline = ACCENT_H if selecionado else MANTIDO_BORDA
                    c.create_rectangle(xa, y_res + 2, xb, y2 - 2, fill=fill, outline=outline, width=2 if selecionado else 1)
                    # handles de trim nas pontas (visual CapCut)
                    if selecionado and xb - xa > 16:
                        c.create_rectangle(xa, y_res + 2, xa + 5, y2 - 2, fill="#ffffff", outline="")
                        c.create_rectangle(xb - 5, y_res + 2, xb, y2 - 2, fill="#ffffff", outline="")

        for i, (a, b) in enumerate(getattr(self, "webcam_fulls", []) or []):
            if not visivel(a, b):
                continue
            xa_f, xb_f = max(X(a), x0), min(X(b), x1)
            if xb_f <= xa_f:
                continue
            sel_f = (getattr(self, "sel_full", None) == i)
            c.create_rectangle(xa_f, y_res + 1, xb_f, y2 - 1,
                               outline=FULL_CAM, width=3 if sel_f else 2)
            c.create_rectangle(xa_f, y_res + 1, xb_f, y_res + 6, fill=FULL_CAM, outline="")
            if xb_f - xa_f > 36:
                c.create_text(xa_f + 4, y_res + 8, anchor="nw", text="📹 FULL",
                              fill=FULL_CAM, font=FONTE_B)

        y5, y6 = y2 + 10, y2 + 10 + 28
        self._mus_y = (y5, y6)
        self._mus_handles = None
        c.create_text(10, (y5 + y6) / 2, anchor="w", text="Música", fill=MUDO, font=FONTE_S)
        if self.musica_arquivo:
            x_vol = x1 - 52
            # faixa total (fundo)
            c.create_rectangle(x0, y5, x_vol - 4, y6, fill="#1a1528", outline="#5b46a0")
            # região ativa da música (trim na timeline)
            m_ini = min(max(self.musica_ini, 0.0), max(self._dur_vista() - 0.1, 0.0))
            m_fim = self._musica_fim_ef()
            m_fim = min(max(m_fim, m_ini + 0.1), max(self._dur_vista(), m_ini + 0.1))
            xa_m, xb_m = X(m_ini), X(m_fim)
            xa_m = max(xa_m, x0)
            xb_m = min(xb_m, x_vol - 4)
            if xb_m > xa_m:
                c.create_rectangle(xa_m, y5, xb_m, y6, fill="#2a1f3d", outline="#5b46a0")
            self._mus_handles = (xa_m, xb_m, x0, x_vol - 4)
            nome = os.path.basename(self.musica_arquivo)
            if self.musica_picos and self.musica_dur > 0 and xb_m > xa_m:
                n = len(self.musica_picos)
                colunas = min(max(int((xb_m - xa_m) // 3), 1), 300)
                meio = (y5 + y6) / 2
                alto = (y6 - y5 - 8) / 2
                esc = min(max(self.vol_musica, 0.05), 1.0) ** 0.5
                passo_x = (xb_m - xa_m) / colunas
                seg = max(m_fim - m_ini, 0.01)
                for k in range(colunas):
                    t = m_ini + seg * (k + 0.5) / colunas
                    f = ((t - m_ini) % self.musica_dur) / self.musica_dur
                    v = self.musica_picos[min(int(f * n), n - 1)]
                    h = max(v * alto * esc, 1)
                    x = xa_m + 1 + k * passo_x
                    c.create_line(x, meio - h, x, meio + h, fill="#a78bfa")
            # handles brancos nas pontas (arrastar para diminuir)
            if xb_m - xa_m > 12:
                c.create_rectangle(xa_m, y5, xa_m + 6, y6, fill="#ffffff", outline="")
                c.create_rectangle(xb_m - 6, y5, xb_m, y6, fill="#ffffff", outline="")

            # divisórias nítidas entre músicas unidas + nome de cada faixa
            if len(self.musicas) > 1 and self.musica_dur > 0:
                # tempo da música no arquivo unido → tempo na timeline do projeto
                def t_tl(t_mus):
                    # a faixa ativa começa em m_ini; o arquivo unido começa em 0
                    return m_ini + t_mus

                limites_m = [0.0] + list(self.musica_juncoes) + [self.musica_dur]
                for i, caminho in enumerate(self.musicas):
                    a_m = limites_m[i] if i < len(limites_m) else 0.0
                    b_m = limites_m[i + 1] if i + 1 < len(limites_m) else self.musica_dur
                    a_tl, b_tl = t_tl(a_m), t_tl(b_m)
                    if not (b_tl > vi and a_tl < vf):
                        continue
                    xa_c, xb_c = max(X(a_tl), xa_m), min(X(b_tl), xb_m)
                    if xb_c <= xa_c:
                        continue
                    # fundo alternado para distinguir as faixas
                    if i % 2 == 1:
                        c.create_rectangle(xa_c, y5 + 1, xb_c, y6 - 1,
                                           fill="#3d2a5c", outline="", stipple="gray50")
                    # linha divisória bem visível entre músicas
                    if i > 0 and vi < a_tl < vf and xa_m < X(a_tl) < xb_m:
                        xj = X(a_tl)
                        c.create_line(xj, y5, xj, y6, fill="#e9d5ff", width=3)
                        c.create_line(xj, y5, xj, y6, fill="#ffffff", width=1, dash=(2, 2))
                        # marcador no topo
                        c.create_polygon(xj - 5, y5, xj + 5, y5, xj, y5 + 7,
                                         fill="#e9d5ff", outline="")
                    if xb_c - xa_c > 36:
                        nm = os.path.basename(caminho)
                        if len(nm) > 16:
                            nm = nm[:14] + "…"
                        c.create_text(xa_c + 8, (y5 + y6) / 2, anchor="w",
                                      text=f"{i + 1}. {nm}", fill="#ffffff", font=FONTE_S)
            else:
                label = f"♫ {nome}"
                if self.musica_dur:
                    label += f"  ·  {tempo_curto(self.musica_dur)}"
                if m_ini > 0.05 or m_fim < self.total - 0.05:
                    label += f"  [{tempo_curto(m_ini)}–{tempo_curto(m_fim)}]"
                c.create_text(xa_m + 10, y5 + 8, anchor="w", text=label, fill="#ffffff", font=FONTE_S)

            if self.sel_tl and self.sel_tl[0] == "musica" and xb_m > xa_m:
                c.create_rectangle(xa_m, y5, xb_m, y6, outline=ACCENT_H, width=3)
            vol = min(max(self.vol_musica, 0.0), 1.0)
            yv = y6 - vol * (y6 - y5)
            c.create_rectangle(x_vol, y5, x1, y6, fill="#1a1528", outline="#5b46a0")
            c.create_rectangle(x_vol + 2, yv, x1 - 2, y6 - 1, fill="#ffd166", outline="")
            c.create_line(x_vol + (x1 - x_vol) // 2, y5 + 3, x_vol + (x1 - x_vol) // 2, y6 - 3,
                          fill="#6b5b8a", width=3)
            cx = x_vol + (x1 - x_vol) // 2
            c.create_oval(cx - 6, yv - 6, cx + 6, yv + 6, fill="#ffd166", outline="#001417", width=1)
            c.create_text(cx, y5 + 2, anchor="n", text=f"{int(vol * 100)}%",
                          fill="#ffd166", font=FONTE_B)
        else:
            c.create_rectangle(x0, y5, x1, y6, fill=PANEL2, outline=BORDA, dash=(3, 3))
            c.create_text((x0 + x1) / 2, (y5 + y6) / 2, text="Nenhuma música adicionada",
                          fill=MUDO, font=FONTE_S)

        # ---- faixas de ÁUDIO extra (Áudio 2 e Áudio 3), logo abaixo da música
        self._ax_y = [None] * self.N_AUDIOS_X
        self._ax_handles = [None] * self.N_AUDIOS_X
        y_topo_x = y6 + 8
        for k in range(self.N_AUDIOS_X):
            a2 = self.audios_x[k]
            if not a2:
                continue
            y7, y8 = y_topo_x, y_topo_x + 28
            y_topo_x = y8 + 8
            cor_bg, cor_bd, cor_tr, cor_on = self.COR_AX[k]
            self._ax_y[k] = (y7, y8)
            x_vol2 = x1 - 52
            c.create_text(10, (y7 + y8) / 2, anchor="w", text=self.ROT_AX[k], fill=MUDO, font=FONTE_S)
            c.create_rectangle(x0, y7, x_vol2 - 4, y8, fill=cor_bg, outline=cor_bd)
            a_ini = max(a2["ini"], 0.0)
            a_fim = max(self._ax_fim(k), a_ini + 0.1)
            xa2, xb2 = max(X(a_ini), x0), min(X(a_fim), x_vol2 - 4)
            if xb2 > xa2:
                c.create_rectangle(xa2, y7, xb2, y8, fill=cor_tr, outline=cor_bd)
            self._ax_handles[k] = (xa2, xb2)
            if a2["picos"] and a2["dur"] > 0 and xb2 > xa2:
                n2 = len(a2["picos"])
                colunas = min(max(int((xb2 - xa2) // 3), 1), 300)
                meio2 = (y7 + y8) / 2
                alto2 = (y8 - y7 - 8) / 2
                esc2 = min(max(a2["vol"] / 2.0, 0.05), 1.0) ** 0.5
                passo2 = (xb2 - xa2) / colunas
                for kk in range(colunas):
                    xk = xa2 + 1 + kk * passo2
                    t_tl = vi + (xk + passo2 / 2 - x0) / sx          # instante na linha do tempo
                    t_src = a2["off"] + (t_tl - a_ini)               # instante dentro do áudio
                    if t_src < 0 or t_src > a2["dur"]:
                        continue
                    v = a2["picos"][min(int(t_src / a2["dur"] * n2), n2 - 1)]
                    h = max(v * alto2 * esc2, 1)
                    c.create_line(xk, meio2 - h, xk, meio2 + h, fill=cor_on)
            if xb2 - xa2 > 12:
                c.create_rectangle(xa2, y7, xa2 + 6, y8, fill="#ffffff", outline="")
                c.create_rectangle(xb2 - 6, y7, xb2, y8, fill="#ffffff", outline="")
            nome2 = os.path.basename(a2["arquivo"])
            if len(nome2) > 28:
                nome2 = nome2[:26] + "…"
            c.create_text(xa2 + 10, y7 + 8, anchor="w", fill="#ffffff", font=FONTE_S,
                          text=f"🎧 {nome2}  ·  {tempo_curto(a_fim - a_ini)}")
            vol2 = min(max(a2["vol"], 0.0), 2.0)
            yv2 = y8 - (vol2 / 2.0) * (y8 - y7)
            cx2 = x_vol2 + (x1 - x_vol2) // 2
            c.create_rectangle(x_vol2, y7, x1, y8, fill=cor_bg, outline=cor_bd)
            c.create_rectangle(x_vol2 + 2, yv2, x1 - 2, y8 - 1, fill="#ffd166", outline="")
            c.create_line(cx2, y7 + 3, cx2, y8 - 3, fill=cor_bd, width=3)
            c.create_oval(cx2 - 6, yv2 - 6, cx2 + 6, yv2 + 6, fill="#ffd166", outline="#001417", width=1)
            c.create_text(cx2, y7 + 2, anchor="n", text=f"{int(vol2 * 100)}%", fill="#ffd166", font=FONTE_B)

        # trecho marcado para o Short manual (clique direito na linha do tempo)
        if self.arquivo and (self.short_ini is not None or self.short_fim is not None):
            _vi, _vf = self._limites_video_short()
            sa = self.short_ini if self.short_ini is not None else _vi
            sb = self.short_fim if self.short_fim is not None else _vf
            if sb > sa and visivel(sa, sb):
                c.create_rectangle(X(sa), 28, X(sb), 32, fill=ACCENT, outline="")
            for tt, lado in ((self.short_ini, 1), (self.short_fim, -1)):
                if tt is not None and vi <= tt <= vf:
                    xx = X(tt)
                    c.create_line(xx, 24, xx, y2, fill=ACCENT, width=2, dash=(4, 3))
                    c.create_text(xx + 3 * lado, 22, anchor="w" if lado == 1 else "e",
                                  text="⟦ Short" if lado == 1 else "Short ⟧", fill=ACCENT, font=FONTE_S)

        self._tl_atualizar_rolagem(W, H, y_topo_x + 6)
        self._marcar_pos()

    def _marcar_pos(self):
        c = self.tl
        c.delete("pos")
        if not self.arquivo or self.total <= 0:
            return
        x0, x1, sx = self._geom
        if not (self.v_ini <= self.pos <= self.v_ini + self.v_dur):
            return
        x = x0 + (self.pos - self.v_ini) * sx
        H = max(c.winfo_height(), getattr(self, "_tl_h_cont", 0))
        c.create_line(x, 18, x, H - 16, fill=ACCENT_H, width=2, tags="pos")
        c.create_polygon(x - 7, 4, x + 7, 4, x + 7, 12, x, 18, x - 7, 12,
                         fill=ACCENT_H, outline="#001417", width=1, tags="pos")
        c.create_rectangle(x - 7, 4, x + 7, 11, fill=ACCENT_H, outline="", tags="pos")

    def _playhead(self, e):
        self.tl.delete("head")
        sobre_vol_mus = self._sobre_vol_musica(e)
        _ak, _atipo = self._ax_hit(e)
        sobre_vol_a2 = _atipo == "vol"
        sobre_a2_h = _atipo in ("L", "R")
        sobre_a2 = _atipo == "mv"
        sobre_mus_h = self._hit_musica_handle(e)
        sobre_vid_h = self._hit_video_handle(e)
        sobre_vol_voz = self._sobre_linha_voz(e)
        sobre_play = self._sobre_playhead(e)
        idx_t, handle_t = self._hit_trecho(e)
        di, dmodo = self._hit_destaque(e)
        if di is not None and not sobre_play:
            self.tl.config(cursor="fleur" if dmodo == "M" else "sb_h_double_arrow")
        elif sobre_vol_mus or sobre_vol_voz or sobre_vol_a2:
            self.tl.config(cursor="sb_v_double_arrow")
        elif sobre_a2_h:
            self.tl.config(cursor="sb_h_double_arrow")
        elif sobre_a2:
            self.tl.config(cursor="fleur")
        elif sobre_mus_h or sobre_vid_h or handle_t in ("L", "R"):
            self.tl.config(cursor="sb_h_double_arrow")
        elif sobre_play:
            self.tl.config(cursor="sb_h_double_arrow")
        else:
            self.tl.config(cursor="")
        if not self.arquivo or self.total <= 0:
            return
        x0, x1, sx = self._geom
        if not (x0 <= e.x <= x1):
            return
        if sobre_vol_mus or sobre_vol_a2:
            return
        H = max(self.tl.winfo_height(), getattr(self, "_tl_h_cont", 0))
        self.tl.create_line(e.x, 18, e.x, H - 16, fill=TEXTO, tags="head")
        self.tl.create_polygon(e.x - 6, 4, e.x + 6, 4, e.x + 6, 11, e.x, 17, e.x - 6, 11,
                               fill=TEXTO, outline="", tags="head")

    def _limitar_vista(self):
        self.v_ini = min(max(self.v_ini, 0.0), max(self._dur_vista() - self.v_dur, 0.0))

    def _zoom_tl(self, fator, ancora_x=None):
        if self._dur_tl() <= 0:
            return
        x0, x1, _ = self._geom
        frac = 0.5 if ancora_x is None else min(max((ancora_x - x0) / max(x1 - x0, 1), 0.0), 1.0)
        t_anc = self.v_ini + frac * self.v_dur
        nova = min(max(self.v_dur / fator, min(self._dur_vista(), 0.5)), self._dur_vista())
        self.v_ini = t_anc - frac * nova
        self.v_dur = nova
        self._limitar_vista()
        self._desenhar_timeline()

    def _tl_ajustar(self):
        if self._dur_tl() > 0:
            self.v_ini, self.v_dur = 0.0, self._dur_vista()
            self._desenhar_timeline()

    # ------------------------------------------------ miniaturas dos quadros na timeline
    QD_H, QD_W = 26, 46
    QD_PASSOS = (0.25, 0.5, 1, 1.5, 2, 3, 4, 5, 7.5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 300, 450,
                 600, 900, 1800, 3600, 7200)

    def _alternar_quadros(self):
        self.mostrar_quadros = not self.mostrar_quadros
        self.set_status("Miniaturas dos quadros: " + ("ligadas" if self.mostrar_quadros else "desligadas"))
        self._desenhar_timeline()

    def _fr_limpar(self):
        with self._fr_lock:
            self._fr_fila.clear()
        self._fr_pend.clear()
        self._fr_cache.clear()
        self._fr_ordem.clear()
        self._fr_vis = set()

    def _fr_pedir(self, chaves):
        novos = [k for k in chaves if k not in self._fr_cache and k not in self._fr_pend]
        if not novos:
            return
        self._fr_pend.update(novos)
        with self._fr_lock:
            self._fr_fila.extend(reversed(novos))        # o da esquerda sai primeiro
            if not self._fr_ativo:
                self._fr_ativo = True
                threading.Thread(target=self._fr_trabalho, daemon=True).start()

    def _fr_trabalho(self):
        while True:
            with self._fr_lock:
                if not self._fr_fila:
                    self._fr_ativo = False
                    return
                chave = self._fr_fila.pop()
            arq, passo, k = chave
            if chave not in self._fr_vis or arq != self.arquivo:     # saiu da tela: não gasta ffmpeg
                self._fr_pend.discard(chave)
                continue
            b64 = None
            try:
                t = min(max((k + 0.5) * passo, 0.0), max(self.total - 0.15, 0.0))
                png = thumb_png(arq, t=t, w=self.QD_W, h=self.QD_H)
                if png:
                    b64 = base64.b64encode(png).decode("ascii")
            except Exception:
                log.debug("Falha ao gerar quadro da timeline", exc_info=True)
            self.q.put(lambda ch=chave, b=b64: self._fr_pronto(ch, b))

    def _fr_pronto(self, chave, b64):
        self._fr_pend.discard(chave)
        if chave[0] != self.arquivo:
            return
        img = None
        if b64:
            try:
                img = tk.PhotoImage(data=b64)
            except tk.TclError:
                img = None
        self._fr_cache[chave] = img
        self._fr_ordem.append(chave)
        while len(self._fr_ordem) > 500:                    # limita a memória
            self._fr_cache.pop(self._fr_ordem.pop(0), None)
        if self._fr_redesenho is None:                      # redesenha em lote (não a cada quadro)
            self._fr_redesenho = self.root.after(120, self._fr_redesenhar)

    def _fr_redesenhar(self):
        self._fr_redesenho = None
        self._desenhar_timeline()

    def _ev_cv(self, e):
        """Cópia do evento com y já convertido para as coordenadas do canvas (considera a rolagem vertical)."""
        from types import SimpleNamespace
        d = {k: getattr(e, k, None) for k in ("x", "y", "delta", "num", "state", "widget",
                                              "x_root", "y_root", "keysym", "type", "time")}
        try:
            d["y"] = self.tl.canvasy(e.y)
        except Exception:
            pass
        return SimpleNamespace(**d)

    def _tl_atualizar_rolagem(self, W, H, y_conteudo):
        """Define a área rolável da linha do tempo e mostra/esconde a barra vertical."""
        c = self.tl
        self._tl_h_cont = max(int(y_conteudo), 1)
        precisa = self._tl_h_cont > H + 2
        c.configure(scrollregion=(0, 0, W, max(self._tl_h_cont, H)))
        if precisa and not self._tl_sb_visivel:
            self._tl_sb.pack(side="right", fill="y", before=c)
            self._tl_sb_visivel = True
        elif not precisa and self._tl_sb_visivel:
            self._tl_sb.pack_forget()
            self._tl_sb_visivel = False
            c.yview_moveto(0)
        if not precisa:
            c.yview_moveto(0)

    def _roda_tl(self, e):
        if self._dur_tl() <= 0:
            return
        sobe = e.num == 4 or e.delta > 0
        if e.state & 0x0001:
            self.v_ini += (-1 if sobe else 1) * self.v_dur * 0.1
            self._limitar_vista()
            self._desenhar_timeline()
        else:
            self._zoom_tl(1.25 if sobe else 1 / 1.25, e.x)

    def _tl_pan_ini(self, e):
        self._pan_tl = (e.x, self.v_ini)
        self._rc_ini = (e.x, e.y)

    # ---- clique direito na linha do tempo: criar Short manual
    def _tl_menu_solta(self, e):
        ini = getattr(self, "_rc_ini", None)
        self._rc_ini = None
        if ini is not None and (abs(e.x - ini[0]) > 4 or abs(e.y - ini[1]) > 4):
            return                      # foi arrasto (mover a linha do tempo), não clique
        if not self.arquivo or self.total <= 0 or not self.tem_video or not getattr(self, "_geom", None):
            return
        x0, x1, sx = self._geom
        if sx <= 0 or not (x0 - 8 <= e.x <= x1 + 8):
            return
        vi, vf = self._limites_video_short()
        t = min(max(self.v_ini + (min(max(e.x, x0), x1) - x0) / sx, vi), vf)
        m = tk.Menu(self.tl, tearoff=0, bg=PANEL2, fg=TEXTO, activebackground=ACCENT,
                    activeforeground="#001417", bd=0, font=FONTE)
        m.add_command(label=f"⟦  Início do Short aqui  ({tempo_curto(t, 1)})",
                      command=lambda: self._short_marcar_em("I", t))
        m.add_command(label=f"Fim do Short aqui  ({tempo_curto(t, 1)})  ⟧",
                      command=lambda: self._short_marcar_em("O", t))
        m.add_separator()
        tem = self.short_ini is not None or self.short_fim is not None
        completo = self.short_ini is not None and self.short_fim is not None
        a = self.short_ini if self.short_ini is not None else vi
        b = self.short_fim if self.short_fim is not None else vf
        m.add_command(label=f"📱  Criar Short do trecho marcado  ({tempo_curto(max(b - a, 0), 1)})"
                      if completo else "📱  Criar Short do trecho marcado (marque início e fim)",
                      state="normal" if completo else "disabled",
                      command=self._short_criar_marcado)
        rapido = tk.Menu(m, tearoff=0, bg=PANEL2, fg=TEXTO, activebackground=ACCENT,
                         activeforeground="#001417", bd=0, font=FONTE)
        for d in (15, 30, 45, 60, 90):
            rapido.add_command(label=f"{d} segundos",
                               command=lambda d=d: self._short_criar_a_partir(t, d))
        m.add_cascade(label="⚡  Short rápido a partir daqui", menu=rapido)
        m.add_separator()
        m.add_command(label="✕  Limpar marcas do Short", state="normal" if tem else "disabled",
                      command=self._short_limpar_marcas)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def _short_marcar_em(self, tipo, t):
        self.chips_short.set(1)
        self._mudou_fonte_short(1)
        if tipo == "I":
            self.short_ini = t
            if self.short_fim is not None and self.short_fim <= t + 0.5:
                self.short_fim = None
            self.set_status(f"Início do Short em {tempo_curto(t, 1)}. Clique direito de novo para marcar o fim.")
        else:
            self.short_fim = t
            if self.short_ini is not None and self.short_ini >= t - 0.5:
                self.short_ini = None
            self.set_status(f"Fim do Short em {tempo_curto(t, 1)}. Clique direito de novo para marcar o início.")
        self._atualizar_info_short()
        self._desenhar_timeline()

    def _short_criar_marcado(self):
        self.chips_short.set(1)
        self._mudou_fonte_short(1)
        self.short_manual_abrir()

    def _short_criar_a_partir(self, t, dur):
        vi, vf = self._limites_video_short()
        b = min(t + dur, vf)
        a = max(min(t, b - 0.5), vi)
        if b - a < 0.5:
            self._aviso("Não sobra trecho suficiente depois desse ponto. Clique mais para trás.")
            return
        self.short_ini, self.short_fim = a, b
        self._desenhar_timeline()
        self._short_criar_marcado()

    def _tl_pan_mov(self, e):
        if not self._pan_tl or self._dur_tl() <= 0:
            return
        sx = self._geom[2]
        self.v_ini = self._pan_tl[1] - (e.x - self._pan_tl[0]) / sx
        self._limitar_vista()
        self._desenhar_timeline()

    def _tl_clique(self, e):
        if self._dur_tl() <= 0:
            return
        if self._ax_clique(e):
            return
        if self._sobre_vol_musica(e):
            self._salvar_estado_undo()
            self._drag = "vol"
            self._vol_y(e.y)
            return
        # Handles de trim da música
        mh = self._hit_musica_handle(e)
        if mh:
            self._salvar_estado_undo()
            self._drag = "mus_l" if mh == "L" else "mus_r"
            return
        # Handles de trim do vídeo original
        vh = self._hit_video_handle(e)
        if vh:
            self._salvar_estado_undo()
            self._drag = "vid_l" if vh == "L" else "vid_r"
            return
        if self.arquivo and self._sobre_playhead(e):
            self._drag = "seek"
            self._seek_x(e.x)
            return
        di, dmodo = self._hit_destaque(e)
        if di is not None:
            self._salvar_estado_undo()
            a0, b0, _n = self.destaques[di]
            x0, x1, sx = self._geom
            self._dest_drag = (di, dmodo, self.v_ini + (e.x - x0) / sx, a0, b0)
            self._drag = "dest"
            self.dest_sel = di
            self._desenhar_timeline()
            return
        if self._sobre_linha_voz(e):
            self._salvar_estado_undo()
            self._drag = "voz"
            self._voz_y_set(e.y)
            return
        if self._clique_clipe_tl(e):
            return
        if not self.arquivo:
            return
        # Clique na faixa Resultado → selecionar / trim / 2º clique = Webcam Full
        idx, handle = self._hit_trecho(e)
        if idx is not None:
            ja_sel = (self.sel_trecho == idx)
            self.sel_trecho = idx
            self.sel_tl = None
            if handle == "L":
                self._salvar_estado_undo()
                self._drag = "trim_l"
                self._desenhar_timeline()
            elif handle == "R":
                self._salvar_estado_undo()
                self._drag = "trim_r"
                self._desenhar_timeline()
            elif ja_sel and handle is None:
                # segundo clique no mesmo trecho → marca/desmarca Webcam Full
                self._toggle_webcam_full_trecho(idx)
                self._drag = None
            else:
                self._drag = "seek"
                self._seek_x(e.x)
                self._desenhar_timeline()
            return
        # Clique fora → deseleciona
        if self.sel_trecho is not None or getattr(self, "sel_full", None) is not None:
            self.sel_trecho = None
            self.sel_full = None
            self._desenhar_timeline()
        self._drag = "seek"
        self._seek_x(e.x)

    def _tl_arrasto(self, e):
        if self._drag == "dest" and self._dest_drag:
            self._dest_arrastar(e)
        elif self._drag == "seek":
            self._seek_x(e.x)
        elif self._drag == "vol":
            self._vol_y(e.y)
        elif self._drag in ("a2_mv", "a2_l", "a2_r", "a2_vol"):
            self._ax_arrastar(e)
        elif self._drag == "voz":
            self._voz_y_set(e.y)
        elif self._drag == "trim_l":
            self._trim_trecho(e.x, lado="L")
        elif self._drag == "trim_r":
            self._trim_trecho(e.x, lado="R")
        elif self._drag == "mus_l":
            self._trim_musica(e.x, lado="L")
        elif self._drag == "mus_r":
            self._trim_musica(e.x, lado="R")
        elif self._drag == "vid_l":
            self._trim_video_original(e.x, lado="L")
        elif self._drag == "vid_r":
            self._trim_video_original(e.x, lado="R")

    def _tl_soltar(self, _e):
        acao_drag = self._drag
        era_trim = acao_drag in ("trim_l", "trim_r")
        era_dest = acao_drag == "dest"
        era_a2 = acao_drag in ("a2_mv", "a2_l", "a2_r", "a2_vol")
        self._drag = None
        if era_a2:
            self._ax_arr = None
            if self.tocando:
                self._reagendar_play()
        if era_dest:
            self._dest_soltou()
        if era_trim:
            self._atualizar_apos_corte_manual()
        if acao_drag in ("trim_l", "trim_r", "dest", "a2_mv", "a2_l", "a2_r", "a2_vol",
                         "mus_l", "mus_r", "vid_l", "vid_r", "vol", "voz"):
            if self._historico_undo and self._historico_undo[-1] == self._capturar_estado():
                self._historico_undo.pop()

    DEST_DUR_MIN = 1.0      # menor duração (s) que um melhor momento pode ter ao arrastar as pontas

    def _hit_destaque(self, e):
        """(índice, 'L'|'R'|'M') se o clique caiu numa ponta (±7 px) ou na faixa do ★ de um melhor momento."""
        if not self.destaques or not self._voz_y or not getattr(self, "_geom", None):
            return None, None
        y1, y_res = self._voz_y
        if not (y1 <= e.y <= y_res):
            return None, None
        x0, x1, sx = self._geom
        if sx <= 0 or not (x0 - 8 <= e.x <= x1 + 8):
            return None, None
        melhor = None
        for i, (a, b, _n) in enumerate(self.destaques):
            xa, xb = x0 + (a - self.v_ini) * sx, x0 + (b - self.v_ini) * sx
            if xb < x0 or xa > x1:
                continue
            if abs(e.x - xa) <= 7:
                cand = (abs(e.x - xa), i, "L")
            elif abs(e.x - xb) <= 7:
                cand = (abs(e.x - xb), i, "R")
            elif xa < e.x < xb and e.y <= y1 + 22:
                cand = (99, i, "M")
            else:
                continue
            if melhor is None or cand[0] < melhor[0]:
                melhor = cand
        return (melhor[1], melhor[2]) if melhor else (None, None)

    def _dest_limites(self, i):
        """Folga para mexer no momento i sem invadir o vizinho: (mínimo, máximo) em segundos."""
        a0, b0, _ = self.destaques[i]
        outros = [(a, b) for j, (a, b, _n) in enumerate(self.destaques) if j != i]
        lo = max([b for a, b in outros if b <= a0 + 1e-6], default=0.0)
        hi = min([a for a, b in outros if a >= b0 - 1e-6], default=float(self.total))
        return lo, hi

    def _dest_arrastar(self, e):
        i, modo, t_ini, a0, b0 = self._dest_drag
        if i >= len(self.destaques):
            return
        x0, x1, sx = self._geom
        t = self.v_ini + (e.x - x0) / sx
        lo, hi = self._dest_limites(i)
        nota = self.destaques[i][2]
        if modo == "L":
            a, b = min(max(t, lo), b0 - self.DEST_DUR_MIN), b0
        elif modo == "R":
            a, b = a0, max(min(t, hi), a0 + self.DEST_DUR_MIN)
        else:
            d = min(max(t - t_ini, lo - a0), hi - b0)
            a, b = a0 + d, b0 + d
        self.destaques[i] = (round(a, 3), round(b, 3), nota)
        self._desenhar_timeline()

    def _dest_soltou(self):
        """Depois de arrastar: atualiza o texto falado do trecho e a lista ao lado."""
        i = self._dest_drag[0] if self._dest_drag else None
        self._dest_drag = None
        if i is None or i >= len(self.destaques):
            return
        a, b, _n = self.destaques[i]
        segs = (getattr(self, "_whisper_cache", {}) or {}).get(self.arquivo)
        if segs and i < len(self.dest_textos):
            self.dest_textos[i] = texto_do_trecho(segs, a, b)
        self._preencher_lista_dest()
        self._desenhar_timeline()
        self.set_status(f"★{i + 1} ajustado: {tempo_curto(a, 1)} → {tempo_curto(b, 1)} ({b - a:.1f}s). "
                        "Arraste as pontas para ajustar e o topo para mover.")

    def _hit_trecho(self, e):
        """Retorna (índice, handle) se o clique caiu em um trecho do Resultado.
        handle = 'L' | 'R' | None (meio do clipe)."""
        if not getattr(self, "_res_y", None) or not self.trechos:
            return None, None
        y3, y4 = self._res_y
        if not (y3 <= e.y <= y4):
            return None, None
        x0, x1, sx = self._geom
        if not (x0 <= e.x <= x1) or sx <= 0:
            return None, None
        t = self.v_ini + (e.x - x0) / sx
        for i, (a, b) in enumerate(self.trechos):
            if a <= t <= b:
                xa = x0 + (a - self.v_ini) * sx
                xb = x0 + (b - self.v_ini) * sx
                if abs(e.x - xa) <= 8:
                    return i, "L"
                if abs(e.x - xb) <= 8:
                    return i, "R"
                return i, None
        return None, None

    def _trim_trecho(self, x, lado="L"):
        """Arrasta a ponta esquerda ou direita do trecho selecionado."""
        if self.sel_trecho is None or self.sel_trecho >= len(self.trechos):
            return
        x0, x1, sx = self._geom
        if sx <= 0:
            return
        t = self.v_ini + (min(max(x, x0), x1) - x0) / sx
        a, b = self.trechos[self.sel_trecho]
        if lado == "L":
            novo_a = min(max(t, 0.0), b - 0.05)
            if self.sel_trecho > 0:
                novo_a = max(novo_a, self.trechos[self.sel_trecho - 1][1] + 0.01)
            if abs(novo_a - a) < 0.001:
                return
            self.trechos[self.sel_trecho] = (novo_a, b)
        else:
            novo_b = max(min(t, self.total), a + 0.05)
            if self.sel_trecho < len(self.trechos) - 1:
                novo_b = min(novo_b, self.trechos[self.sel_trecho + 1][0] - 0.01)
            if abs(novo_b - b) < 0.001:
                return
            self.trechos[self.sel_trecho] = (a, novo_b)
        # Durante o arrasto só redesenha a timeline (cards atualizam no release)
        self.n_cortes = len(self.trechos)
        self._desenhar_timeline()
        # Atualiza o card de duração final de forma leve
        novo = sum(b - a for a, b in self.trechos)
        self.cards[3].config(text=tempo_curto(novo), fg=ACCENT)

    def cortar_no_playhead(self):
        """Divide o trecho sob o playhead em dois (estilo CapCut blade / Ctrl+B)."""
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro.")
            return
        # Se ainda não tem trechos (não analisou), começa com o intervalo ativo do vídeo
        if not self.trechos:
            vi = max(self.vid_ini, 0.0)
            vf = self.vid_fim if self.vid_fim is not None else self.total
            self.trechos = [(vi, max(vf, vi + 0.1))]
            self.n_cortes = 1
            self.silencios = self.silencios or []
        t = self.pos
        for i, (a, b) in enumerate(self.trechos):
            if a + 0.05 < t < b - 0.05:  # precisa de margem mínima
                self._salvar_estado_undo()
                self.trechos[i] = (a, t)
                self.trechos.insert(i + 1, (t, b))
                self.sel_trecho = i + 1
                self._atualizar_apos_corte_manual()
                self._desenhar_timeline()
                self.set_status(f"Corte em {tempo_curto(t, 1)} — agora há {len(self.trechos)} trechos.")
                return
        self.set_status("O playhead precisa estar dentro de um trecho mantido para cortar.")

    def _tecla_apagar(self, e=None):
        """Delete/Backspace: apaga o que estiver selecionado (vídeo, música, momento ★ ou trecho)."""
        try:
            w = self.root.focus_get()
        except (KeyError, tk.TclError):
            w = None
        if isinstance(w, (tk.Entry, tk.Text)):
            return None   # digitando em um campo de texto: não apaga clipes
        if getattr(self, "sel_full", None) is not None:
            self._apagar_full_selecionado()
        elif self.dest_sel is not None and self.destaques:
            self.apagar_destaque_selecionado()
        elif self.sel_tl and self.sel_tl[0] == "video" and self.videos:
            self.remover_video()
        elif self.sel_tl and self.sel_tl[0] == "musica" and self.musicas:
            self.remover_musica()
        elif self.sel_trecho is None and self._apagar_da_biblioteca():
            pass
        else:
            self.apagar_trecho_selecionado()
        return "break"

    def _apagar_da_biblioteca(self):
        """Miniatura selecionada que só está na biblioteca (fora da timeline) → remove dela."""
        for tipo, lib, na_tl in (("video", self.biblioteca_videos, self.videos),
                                 ("musica", self.biblioteca_musicas, self.musicas)):
            c = self.sel_midia.get(tipo)
            if c and c in lib and c not in na_tl:
                lib.remove(c)
                self.sel_midia[tipo] = None
                if tipo == "video":
                    self.video_thumbs.pop(c, None)
                    self.video_durs.pop(c, None)
                    self._atualizar_thumbs_videos()
                else:
                    self.musica_durs.pop(c, None)
                    self._atualizar_thumbs_musicas()
                self.set_status(f"Removido da biblioteca: {os.path.basename(c)}")
                return True
        return False

    def apagar_trecho_selecionado(self):
        """Remove o trecho selecionado (corta ele fora do resultado final)."""
        if self.sel_trecho is None or not self.trechos:
            self.set_status("Selecione um trecho mantido (clique na faixa Resultado, embaixo do Original) e depois Apagar.")
            return
        if self.sel_trecho >= len(self.trechos):
            self.sel_trecho = None
            return
        self._salvar_estado_undo()
        del self.trechos[self.sel_trecho]
        if self.sel_trecho >= len(self.trechos):
            self.sel_trecho = len(self.trechos) - 1 if self.trechos else None
        self._atualizar_apos_corte_manual()
        self._desenhar_timeline()
        self.set_status(f"Trecho apagado. Restam {len(self.trechos)} trechos.")

    def _atualizar_apos_corte_manual(self):
        """Atualiza contadores e cards depois de edição manual dos trechos."""
        self.n_cortes = len(self.trechos)
        soma_sil = sum(b - a for a, b in (self.silencios or []))
        novo = sum(b - a for a, b in self.trechos)
        self.cards[0].config(text=str(len(self.silencios or [])), fg=ACCENT if self.silencios else TEXTO)
        self.cards[1].config(text=str(self.n_cortes), fg=ACCENT if self.n_cortes else TEXTO)
        self.cards[2].config(text=tempo_curto(soma_sil), fg=TEXTO)
        self.cards[3].config(text=tempo_curto(novo), fg=ACCENT)
        if self.tocando:
            self._reagendar_play()

    def _sobre_playhead(self, e):
        if not self.arquivo or self.total <= 0:
            return False
        x0, x1, sx = self._geom
        if not (self.v_ini <= self.pos <= self.v_ini + self.v_dur):
            return False
        x = x0 + (self.pos - self.v_ini) * sx
        return abs(e.x - x) <= 10 and e.y <= 28

    def _sobre_linha_voz(self, e):
        if not self._voz_y or not self.arquivo:
            return False
        y1, y2 = self._voz_y
        x0, x1, _ = self._geom
        yv = y2 - (min(max(self.vol_voz, 0.0), 3.0)) / 3.0 * (y2 - y1)
        return x0 <= e.x <= x1 and abs(e.y - yv) <= 8

    def _voz_y_set(self, y):
        y1, y2 = self._voz_y
        v = (y2 - min(max(y, y1), y2)) / (y2 - y1) * 3.0
        v = round(min(max(v, 0.0), 3.0), 1)
        self.vol_voz = v
        self.s_vol_voz.set(v)
        self.lv_vol_voz.config(text=self.f_vol_voz(v))
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()

    def _mudou_vol_voz(self, v):
        self.vol_voz = v
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()

    def _sobre_vol_musica(self, e):
        if not self.musica_arquivo or not self._mus_y:
            return False
        y5, y6 = self._mus_y
        x0, x1, _ = self._geom
        return (x1 - 56) <= e.x <= x1 and y5 - 4 <= e.y <= y6 + 4

    def _sobre_musica(self, e):
        if not self.musica_arquivo or not self._mus_y:
            return False
        y5, y6 = self._mus_y
        x0, x1, _ = self._geom
        return x0 <= e.x <= x1 and y5 <= e.y <= y6

    def _hit_musica_handle(self, e):
        """Retorna 'L' ou 'R' se o clique está num handle de trim da música."""
        if not self._mus_handles or not self._mus_y:
            return None
        y5, y6 = self._mus_y
        if not (y5 - 2 <= e.y <= y6 + 2):
            return None
        xa, xb, _, _ = self._mus_handles
        if abs(e.x - xa) <= 10:
            return "L"
        if abs(e.x - xb) <= 10:
            return "R"
        return None

    def _hit_video_handle(self, e):
        """Retorna 'L' ou 'R' se o clique está num handle de trim do vídeo original."""
        if not self._vid_handles or not self._voz_y:
            return None
        y1, y2 = self._voz_y
        if not (y1 - 2 <= e.y <= y2 + 2):
            return None
        xa, xb, _, _ = self._vid_handles
        if abs(e.x - xa) <= 10:
            return "L"
        if abs(e.x - xb) <= 10:
            return "R"
        return None

    def _trim_video_original(self, x, lado="L"):
        """Arrasta as pontas do vídeo original para diminuir o tamanho do projeto."""
        if not self.arquivo or self.total <= 0:
            return
        x0, x1, sx = self._geom
        if sx <= 0:
            return
        t = self.v_ini + (min(max(x, x0), x1) - x0) / sx
        t = min(max(t, 0.0), self.total)
        v_ini = self.vid_ini
        v_fim = self.vid_fim if self.vid_fim is not None else self.total
        if lado == "L":
            novo = min(t, v_fim - 0.2)
            if abs(novo - v_ini) < 0.01:
                return
            self.vid_ini = max(0.0, novo)
        else:
            novo = max(t, v_ini + 0.2)
            if abs(novo - v_fim) < 0.01:
                return
            self.vid_fim = min(self.total, novo)
            if abs(self.vid_fim - self.total) < 0.05:
                self.vid_fim = None
        # ajusta trechos mantidos para ficar dentro do novo intervalo
        self._aplicar_limites_video()
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()
        vi = self.vid_ini
        vf = self.vid_fim if self.vid_fim is not None else self.total
        self.set_status(f"Vídeo: {tempo_curto(vi)} → {tempo_curto(vf)}  ({tempo_curto(vf - vi)})")

    def _aplicar_limites_video(self):
        """Recorta trechos e posição para o intervalo vid_ini..vid_fim."""
        vi = max(self.vid_ini, 0.0)
        vf = self.vid_fim if self.vid_fim is not None else self.total
        vf = max(vf, vi + 0.1)
        if self.trechos:
            novos = []
            for a, b in self.trechos:
                na, nb = max(a, vi), min(b, vf)
                if nb - na > 0.05:
                    novos.append((na, nb))
            if not novos:
                novos = [(vi, vf)]
            self.trechos = novos
            self.n_cortes = len(self.trechos)
            self._atualizar_apos_corte_manual()
        if self.pos < vi or self.pos > vf:
            self.pos = vi
            self._marcar_pos()

    def _trim_musica(self, x, lado="L"):
        """Arrasta a ponta da música na timeline para diminuir o trecho."""
        if not self.musica_arquivo or self.total <= 0:
            return
        x0, x1, sx = self._geom
        if sx <= 0:
            return
        t = self.v_ini + (min(max(x, x0), x1) - x0) / sx
        t = min(max(t, 0.0), self._dur_vista())
        m_ini = self.musica_ini
        m_fim = self._musica_fim_ef()
        if lado == "L":
            novo = min(t, m_fim - 0.15)
            if abs(novo - m_ini) < 0.01:
                return
            self.musica_ini = max(0.0, novo)
        else:
            novo = max(t, m_ini + 0.15)
            if abs(novo - m_fim) < 0.01:
                return
            self.musica_fim = min(self._dur_vista(), novo)
            if abs(self.musica_fim - self.total) < 0.05 and \
                    (self.musica_ini or 0.0) + max(self.musica_dur, 0.0) <= self.total + 0.05:
                self.musica_fim = None  # volta a ir até o fim
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()
        mi = self.musica_ini
        mf = self._musica_fim_ef()
        self.set_status(f"Música: {tempo_curto(mi)} → {tempo_curto(mf)}")

    def _vol_y(self, y):
        if not self._mus_y:
            return
        y5, y6 = self._mus_y
        if y6 <= y5:
            return
        v = (y6 - min(max(y, y5), y6)) / (y6 - y5)
        v = round(min(max(v, 0.01), 1.0), 2)
        self.vol_musica = v
        try:
            self.s_vol_musica.set(v)
            self.lv_vol_musica.config(text=self.f_vol_musica(v))
        except Exception:
            pass
        self.set_status(f"Volume da música: {int(v * 100)}%")
        self._desenhar_timeline()
        self._reiniciar_prev_musica()
        if self.tocando:
            self._reagendar_play()

    def _seek_x(self, x):
        x0, x1, sx = self._geom
        x = min(max(x, x0), x1)
        self._set_pos(self.v_ini + (x - x0) / sx)

    def _set_pos(self, t):
        self.pos = min(max(t, 0.0), max(self._dur_play() - 0.05, 0.0))
        self._marcar_pos()
        self._desenhar_monitor()
        self._pedir_frame()
        if self.tocando:
            self._reagendar_play()

    def _dims_prev(self, z):
        CW, CH = max(self.mon.winfo_width(), 16), max(self.mon.winfo_height(), 16)
        asp = self._aspecto or CW / CH
        fw = min(CW, CH * asp)
        fh = fw / asp
        sw, sh = fw * z, fh * z
        return CW, CH, sw, sh, min(sw, CW), min(sh, CH)

    def _zoom_prev(self, fator, mx=None, my=None):
        if not (self.arquivo and self.tem_video):
            return
        z = self.zoom_v
        z2 = min(max(z * fator, 1.0), 8.0)
        if abs(z2 - z) < 1e-6:
            return
        CW, CH, sw, sh, cw, ch = self._dims_prev(z)
        if mx is None:
            mx, my = CW / 2, CH / 2
        nu = ((sw - cw) * self.pan[0] + mx - (CW - cw) / 2) / sw
        nv = ((sh - ch) * self.pan[1] + my - (CH - ch) / 2) / sh
        CW, CH, sw2, sh2, cw2, ch2 = self._dims_prev(z2)
        px = (nu * sw2 - (mx - (CW - cw2) / 2)) / (sw2 - cw2) if sw2 - cw2 > 1 else 0.5
        py = (nv * sh2 - (my - (CH - ch2) / 2)) / (sh2 - ch2) if sh2 - ch2 > 1 else 0.5
        self.zoom_v = z2
        self.pan = [min(max(px, 0.0), 1.0), min(max(py, 0.0), 1.0)]
        self._zoom_prev_mudou()

    def _prev_ajustar(self):
        self.zoom_v, self.pan = 1.0, [0.5, 0.5]
        self._zoom_prev_mudou()

    def _zoom_prev_mudou(self):
        self.lbl_zoom_prev.config(text=f"{self.zoom_v * 100:.0f}%")
        self._desenhar_monitor()
        self._pedir_frame()

    def _roda_prev(self, e):
        if self.modo_webcam:
            return
        sobe = e.num == 4 or e.delta > 0
        self._zoom_prev(1.25 if sobe else 1 / 1.25, e.x, e.y)

    def _prev_duplo(self, e):
        if self._sobre_botao_play_mon(e):
            return
        if self.modo_webcam:
            px0, py0, pw, ph = self._caixa_preview_916(self.mon)
            if px0 <= e.x <= px0 + pw and py0 <= e.y <= py0 + ph:
                if self._titulo_hit(e):
                    self._titulo_editar_previa()
                elif self.shorts_legenda and self._legenda_hit(e):
                    self._mostrar_estilo("legenda")
            return
        self._prev_ajustar()

    def _prev_press(self, e):
        self._clicou_play_mon = False
        if self._sobre_botao_play_mon(e):
            self._clicou_play_mon = True
            self.alternar_play()
            self._desenhar_monitor()
            return
        if self.modo_webcam:
            self._cam_press(e)
            return
        self._pan_prev = (e.x, e.y, self.pan[0], self.pan[1])

    def _prev_soltar(self, e):
        if getattr(self, "_clicou_play_mon", False):
            self._clicou_play_mon = False
            return
        if self.modo_webcam:
            self._cam_soltar(e)

    def _prev_move(self, e):
        if getattr(self, "_clicou_play_mon", False):
            return
        if self.modo_webcam:
            self._cam_move(e)
            return
        if not self._pan_prev or self.zoom_v <= 1.001:
            return
        x, y, px, py = self._pan_prev
        CW, CH, sw, sh, cw, ch = self._dims_prev(self.zoom_v)
        if sw - cw > 1:
            self.pan[0] = min(max(px - (e.x - x) / (sw - cw), 0.0), 1.0)
        if sh - ch > 1:
            self.pan[1] = min(max(py - (e.y - y) / (sh - ch), 0.0), 1.0)
        self._pedir_frame()

    def _pedir_frame(self):
        if self.tocando:
            self._reagendar_play()
            return
        if not (self.arquivo and self.tem_video):
            return
        self._req = (self.arquivo, round(min(self.pos, max(self.total - 0.05, 0.0)), 3), round(self.zoom_v, 3),
                     round(self.pan[0], 4), round(self.pan[1], 4),
                     self.mon.winfo_width(), self.mon.winfo_height(), self._aspecto)
        with self._lock:
            if self._prev_ocupado:
                return
            self._prev_ocupado = True
        threading.Thread(target=self._t_frame, daemon=True).start()

    def _t_frame(self):
        while True:
            req = self._req
            try:
                png = frame_png(*req)
            except Exception:
                png = None
            self.q.put(lambda p=png, r=req: self._mostrar_frame(p, r))
            with self._lock:
                if self._req == req:
                    self._prev_ocupado = False
                    return

    def _mostrar_frame(self, png, req):
        if self.tocando or req != self._req:
            return
        aprendeu = False
        if not png:
            self._img, self._prev_falhou = None, True
        else:
            try:
                if self._aspecto is None:
                    w, h = struct.unpack(">II", png[16:24])
                    if h:
                        self._aspecto, aprendeu = w / h, True
                self._img = tk.PhotoImage(data=base64.b64encode(png).decode("ascii"))
                self._prev_falhou = False
            except tk.TclError:
                self._img, self._prev_falhou = None, True
        self._desenhar_monitor()
        if self.modo_webcam:
            self._pedir_p916()
        if aprendeu and self.zoom_v > 1.001:
            self._pedir_frame()

    def alternar_play(self):
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        if self.tocando:
            self._parar_play()
        else:
            self._iniciar_play(self.pos if self.pos < self.total - 0.2 else 0.0)

    def _matar_procs(self):
        for nome in ("_vproc", "_vproc2", "_audio", "_audio_src"):
            p = getattr(self, nome, None)
            setattr(self, nome, None)
            if p is not None:
                try:
                    p.kill()
                    p.wait(timeout=1)
                except Exception:
                    pass

    def _iniciar_play(self, t0):
        self._parar_prev_musica()
        self._matar_procs()
        self._play_id += 1
        pid = self._play_id
        self.pos = min(max(t0, 0.0), max(self._dur_play() - 0.05, 0.0))
        self.tocando = True
        self._t_inicio, self._clock0 = self.pos, None
        _na_cauda = self.pos >= self.total - 0.05      # já depois do fim do vídeo: só toca música/áudios
        if _na_cauda:
            self._clock0 = time.monotonic()
        self._pq = queue.Queue(maxsize=4)
        self.btn_play.config(text="⏸  Pausar")
        
        if self.tem_video and not _na_cauda:
            CW, CH = max(self.mon.winfo_width(), 16), max(self.mon.winfo_height(), 16)
            vf = "fps=20," + filtro_prev(self.zoom_v, self.pan[0], self.pan[1], CW, CH, self._aspecto)
            threading.Thread(target=self._t_play, args=(pid, self.arquivo, self.pos, vf, self._pq),
                             daemon=True).start()
            self._p916_live = None
            if self.modo_webcam:        # prévia 9:16 também em movimento (janela flutuante ou canto)
                try:
                    c9 = self._canvas_previa_ativo()
                    _px0, _py0, pw9, ph9 = self._caixa_preview_916(c9)
                    pw9 = max(int(pw9) // 2 * 2, 80)
                    ph9 = max(int(ph9) // 2 * 2, 140)
                    fc9 = p916_filtro_play(self._webcam_px(), pw9, ph9, self.shorts_webcam_y,
                                           self.shorts_tela)
                    self._pq916 = queue.Queue(maxsize=4)
                    threading.Thread(target=self._t_play,
                                     args=(pid, self.arquivo, self.pos, None, self._pq916, fc9, "_vproc2"),
                                     daemon=True).start()
                except Exception:
                    log.warning("Falha ao iniciar o play da prévia 9:16", exc_info=True)
        self._sync_btn_play_shorts()
        
        try:
            vol_v = min(max(self.vol_voz, 0.0), 3.0)
            vol_m = min(max(self.vol_musica, 0.01), 1.0)
            m_ini = max(self.musica_ini or 0.0, 0.0)
            m_fim = self._musica_fim_ef()
            cmd_src = ["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", self.arquivo]
            # Só mistura música se o playhead está (ou vai entrar) no trecho da música
            if self.musica_arquivo and t0 < m_fim - 0.05:
                ss_m = ((max(t0, m_ini) - m_ini) % self.musica_dur) if self.musica_dur > 0 else 0.0
                delay_ms = int(max(0.0, m_ini - t0) * 1000)
                rest = max(m_fim - max(t0, m_ini), 0.05)
                cmd_src += ["-stream_loop", "-1", "-ss", f"{ss_m:.3f}", "-i", self.musica_arquivo]
                filtro = (
                    f"[0:a]volume={vol_v}[a0];"
                    f"[1:a]volume={vol_m},atrim=duration={rest:.3f},asetpts=PTS-STARTPTS,"
                    f"adelay={delay_ms}|{delay_ms},apad[a1];"
                    f"[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[outa0]"
                )
                n_in = 2
            else:
                filtro = f"[0:a]volume={vol_v}[outa0]"
                n_in = 1
            # música/áudios mais longos que o vídeo continuam tocando depois do fim dele
            fim_play = self._dur_play()
            cauda = fim_play > self.total + 0.05
            if cauda:
                filtro = filtro.replace("[0:a]volume=", "[0:a]apad,volume=", 1)
            extras_p = [(k, self.audios_x[k]) for k in range(self.N_AUDIOS_X)
                        if self.audios_x[k] and t0 < self._ax_fim(k) - 0.05]
            if extras_p:
                # Áudios extras: cada um entra no instante em que foi colocado e toca até o fim aparado
                mix_in = "[outa0]"
                for j, (k, a2) in enumerate(extras_p):
                    ss_a = max(t0 - a2["ini"], 0.0) + a2["off"]
                    delay_a = int(max(0.0, a2["ini"] - t0) * 1000)
                    rest_a = max(self._ax_fim(k) - max(t0, a2["ini"]), 0.05)
                    cmd_src += ["-ss", f"{ss_a:.3f}", "-i", a2["arquivo"]]
                    vol_a = min(max(a2["vol"], 0.0), 3.0)
                    filtro += (
                        f";[{n_in}:a]volume={vol_a},atrim=duration={rest_a:.3f},asetpts=PTS-STARTPTS,"
                        f"aresample=48000,aformat=channel_layouts=stereo,adelay={delay_a}|{delay_a},apad[a2x{j}]"
                    )
                    mix_in += f"[a2x{j}]"
                    n_in += 1
                n_mix = len(extras_p) + 1
                filtro += f";{mix_in}amix=inputs={n_mix}:duration=first:dropout_transition=0,volume={n_mix}[outa]"
            else:
                filtro += ";[outa0]anull[outa]"
            cmd_src += ["-filter_complex", filtro, "-map", "[outa]", "-vn"]
            if cauda:
                cmd_src += ["-t", f"{max(fim_play - t0, 0.1):.3f}"]
            cmd_src += ["-c:a", "pcm_s16le", "-f", "nut", "-"]
            self._audio_src = subprocess.Popen(
                cmd_src, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, creationflags=FLAGS)
            threading.Thread(target=self._vigiar_audio_prev, args=(self._audio_src,), daemon=True).start()
            self._audio = subprocess.Popen(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-i", "-"],
                stdin=self._audio_src.stdout, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, creationflags=FLAGS)
            self._audio_src.stdout.close()
        except (FileNotFoundError, OSError):
            self._audio = None

        if self._tick_job:
            self.root.after_cancel(self._tick_job)
        self._tick_job = self.root.after(30, self._tick_play)

    def _vigiar_audio_prev(self, proc):
        """Registra no log (Ctrl+L) qualquer erro do ffmpeg que monta o áudio da prévia (antes ficava mudo)."""
        try:
            err = (proc.stderr.read() or b"").decode("utf-8", "replace").strip()
            if err:
                log.warning("Prévia de áudio (ffmpeg): %s", err[-600:])
        except Exception:
            pass

    def _t_play(self, pid, arq, t0, vf, pq, fc=None, attr="_vproc"):
        p = None
        try:
            filtro = ["-filter_complex", fc, "-map", "[o]"] if fc else ["-vf", vf]
            p = subprocess.Popen(
                ["ffmpeg", "-v", "error", "-re",
                 "-fflags", "nobuffer", "-flags", "low_delay",
                 "-ss", f"{t0:.3f}", "-i", arq, "-an"] + filtro +
                ["-f", "image2pipe", "-vcodec", "ppm", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=FLAGS,
                bufsize=1 << 20)
            if pid != self._play_id:
                return
            setattr(self, attr, p)
            f = p.stdout
            while pid == self._play_id:
                l1 = f.readline()
                if not l1:
                    break
                l2, l3 = f.readline(), f.readline()
                w, h = (int(x) for x in l2.split())
                buf = f.read(w * h * 3)
                if len(buf) < w * h * 3:
                    break
                item = (w, h, l1 + l2 + l3 + buf)
                try:
                    pq.put_nowait(item)
                except queue.Full:
                    try:
                        pq.get_nowait()
                        pq.put_nowait(item)
                    except (queue.Empty, queue.Full):
                        pass
        except Exception:
            pass
        finally:
            if p is not None:
                try:
                    p.kill()
                except Exception:
                    pass

    def _tick_play(self):
        self._tick_job = None
        if not self.tocando:
            return
        frame = None
        try:
            while True:
                frame = self._pq.get_nowait()
        except queue.Empty:
            pass
        agora = time.monotonic()
        if self._clock0 is None and (frame is not None or not self.tem_video):
            self._clock0 = agora
        if self._clock0 is not None:
            self.pos = self._t_inicio + (agora - self._clock0)
        if self.pos >= self._dur_play() - 0.05:
            self._parar_play(fim=True)
            return
        if self.pular:
            for a, b in self._regioes_corte():
                if a <= self.pos < b - 0.02:
                    self._iniciar_play(b)
                    return
        if frame is not None:
            w, h, data = frame
            try:
                self._img = tk.PhotoImage(width=w, height=h, data=data, format="PPM")
                self._prev_falhou = False
            except tk.TclError:
                pass
        if self.modo_webcam and getattr(self, "_pq916", None) is not None:
            f9 = None
            try:
                while True:
                    f9 = self._pq916.get_nowait()
            except queue.Empty:
                pass
            if f9 is not None:
                w9, h9, d9 = f9
                try:
                    self._p916_live = tk.PhotoImage(width=w9, height=h9, data=d9, format="PPM")
                except tk.TclError:
                    pass
        self._marcar_pos()
        if self.tem_video:
            self._desenhar_monitor()
        if self.modo_webcam:
            self._desenhar_previa_shorts_flutuante()
            self._atualizar_lbl_pos_shorts()
        self._tick_job = self.root.after(30, self._tick_play)

    def _sync_btn_play_shorts(self):
        b = getattr(self, "btn_play_shorts", None)
        if b is None:
            return
        try:
            b.config(text="⏸  Pausar" if self.tocando else "▶  Reproduzir")
        except tk.TclError:
            pass
        self._atualizar_lbl_pos_shorts()

    def _atualizar_lbl_pos_shorts(self):
        lb = getattr(self, "lbl_pos_shorts", None)
        if lb is None:
            return
        try:
            lb.config(text=f"{tempo_curto(self.pos, 1)} / {tempo_curto(self._dur_play(), 1)}")
        except tk.TclError:
            pass

    def _parar_play(self, fim=False):
        era = self.tocando
        self.tocando = False
        self._play_id += 1
        self._matar_procs()
        if self._tick_job:
            self.root.after_cancel(self._tick_job)
            self._tick_job = None
        self.btn_play.config(text="▶  Reproduzir")
        self._sync_btn_play_shorts()
        self._p916_live = None
        if fim:
            self.pos = 0.0
        if self.arquivo and (era or fim):
            self._marcar_pos()
            self._desenhar_monitor()
            self._pedir_frame()
            if self.modo_webcam:
                self._desenhar_previa_shorts_flutuante()
                self._pedir_p916()

    def _reagendar_play(self):
        if self._deb:
            self.root.after_cancel(self._deb)
        self._deb = self.root.after(150, self._retomar_play)

    def _retomar_play(self):
        self._deb = None
        if self.tocando:
            self._iniciar_play(self.pos)

    def _fechar(self):
        self._dl_cancel.set()
        self._live_parar_sync()
        self._parar_prev_musica()
        self._parar_play()
        self._apagar_tmp("_tmp_video")
        self._apagar_tmp("_tmp_musica")
        self.root.destroy()

    def reiniciar_app(self):
        """Fecha tudo (parando exportação, live, downloads e prévias) e abre o app do zero.
        TODO o progresso não salvo é perdido."""
        if not messagebox.askyesno(
                "Reiniciar",
                "Reiniciar o SilêncioCut vai PERDER todo o progresso que não foi salvo "
                "(vídeos, cortes, melhores momentos, ajustes da sessão).\n\n"
                "Se quiser guardar, cancele e use \"Salvar .scut\" antes.\n\n"
                "Reiniciar agora?", icon="warning", default="no"):
            return
        log.info("Reiniciando o aplicativo a pedido do usuário")
        # interrompe o que estiver rodando
        self._cancel_event.set()
        self._dl_cancel.set()
        try:
            p = self._ffmpeg_holder[0] if self._ffmpeg_holder else None
            if p is not None:
                p.kill()
        except Exception:
            pass
        for f in (self._live_parar_sync, self._parar_prev_musica, self._parar_play):
            try:
                f()
            except Exception:
                log.warning("Falha ao parar antes de reiniciar", exc_info=True)
        self._apagar_tmp("_tmp_video")
        self._apagar_tmp("_tmp_musica")
        # abre uma nova instância e fecha esta
        try:
            if getattr(sys, "frozen", False):
                cmd = [sys.executable] + sys.argv[1:]
            else:
                cmd = [sys.executable, os.path.abspath(sys.argv[0])]
            kw = {"close_fds": True}
            if os.name == "nt":
                kw["creationflags"] = 0x00000008 | 0x00000200   # DETACHED_PROCESS | NEW_PROCESS_GROUP
            subprocess.Popen(cmd, **kw)
        except Exception as ex:
            log.error("Não consegui reiniciar", exc_info=True)
            messagebox.showerror("Reiniciar", f"Não consegui abrir uma nova janela:\n{ex}\n\n"
                                              "Feche e abra o programa manualmente.")
            return
        self.root.destroy()

    def _apagar_tmp(self, attr):
        caminho = getattr(self, attr, None)
        setattr(self, attr, None)
        if caminho:
            try:
                os.remove(caminho)
            except OSError:
                pass

    def set_status(self, txt):
        self.lbl_status.config(text=txt)

    def _ocupar(self, on, msg="", indeterminado=True, cancelavel=False):
        self.ocupado = on
        for b in (self.btn_exportar, self.btn_analisar, self.btn_cortar, self.btn_apagar_trecho,
                  self.btn_melhores, self.btn_manter_melhores, self.btn_clipes):
            b.habilitar(not on)
        self.prog.stop()
        if on and indeterminado:
            self.prog.config(mode="indeterminate")
            self.prog.start(12)
        else:
            self.prog.config(mode="determinate")
            self.prog["value"] = 0
        if on and cancelavel:
            self._exportando = True
            self._cancel_event.clear()
            try:
                self.btn_cancelar.pack(side="right", padx=(0, 8), before=self.prog)
            except tk.TclError:
                pass
        else:
            self._exportando = False
            try:
                self.btn_cancelar.pack_forget()
            except tk.TclError:
                pass
        if msg:
            self.set_status(msg)

    def cancelar_operacao(self):
        """Interrompe a operação em andamento (exportação, melhores momentos, etc.)."""
        if not self.ocupado:
            return
        self._cancel_event.set()
        p = self._ffmpeg_holder[0] if self._ffmpeg_holder else None
        if p is not None:
            try:
                p.kill()
            except Exception:
                pass
        self.set_status("Cancelando... aguarde um instante.")

    def _atualizar_recursos(self):
        """Atualiza CPU e RAM na barra de status."""
        t_cpu = _cpu_tempo_processo()
        agora = time.monotonic()
        pct = self._cpu_pct
        if t_cpu is not None:
            t0, m0 = self._cpu_amostra
            if t0 is not None and m0 is not None:
                dt = agora - m0
                if dt > 0.2:
                    pct = max(0.0, min((t_cpu - t0) / dt * 100.0, 100.0 * (os.cpu_count() or 1)))
                    self._cpu_pct = pct
            self._cpu_amostra = (t_cpu, agora)
        mb = memoria_processo_mb()
        if mb is not None and mb > self._ram_pico:
            self._ram_pico = mb
        if (mb is not None and mb >= 1500) or pct >= 90:
            cor = VERMELHO
        elif (mb is not None and mb >= 800) or pct >= 60:
            cor = DOURADO
        else:
            cor = MUDO
        ram_txt = f"{formatar_ram(mb)} (pico {formatar_ram(self._ram_pico)})" if mb is not None else "—"
        self.lbl_recursos.config(text=f"CPU: {pct:.0f}%  ·  RAM: {ram_txt}", fg=cor)
        try:
            self.root.after(1500, self._atualizar_recursos)
        except tk.TclError:
            pass

    def _poll(self):
        try:
            while True:
                self.q.get_nowait()()
        except queue.Empty:
            pass
        self.root.after(80, self._poll)

    def _checar_ffmpeg(self):
        preparar_path()          # garante que o ffmpeg baixado pelo app entre no PATH
        if ffmpeg_ok():
            return
        # FFmpeg não encontrado → oferece instalação automática (Windows)
        self.btn_exportar.habilitar(False)
        self.btn_analisar.habilitar(False)
        self.btn_cortar.habilitar(False)
        self.btn_apagar_trecho.habilitar(False)
        self.set_status("ffmpeg não encontrado.")
        if os.name == "nt":
            if messagebox.askyesno(
                    "FFmpeg necessário",
                    "O FFmpeg não foi encontrado neste computador.\n\n"
                    "Quer que o SilêncioCut baixe e instale automaticamente?\n"
                    "(~80 MB, vai para a pasta do usuário e não precisa de admin)"):
                self._ocupar(True, "Baixando FFmpeg... (pode demorar 1–2 min)", cancelavel=True)
                threading.Thread(target=self._t_instalar_ffmpeg, daemon=True).start()
            else:
                self.set_status("ffmpeg não encontrado. Instale manualmente ou permita a instalação automática.")
        else:
            messagebox.showwarning(
                "FFmpeg necessário",
                "O FFmpeg não foi encontrado.\n\n"
                "No Linux:  sudo apt install ffmpeg\n"
                "No Mac:    brew install ffmpeg")

    def _t_instalar_ffmpeg(self):
        def prog(f):
            self.q.put(lambda: (self.prog.config(value=f * 100),
                                self.set_status(f"Baixando FFmpeg... {f * 100:.0f}%")))
        try:
            ok, msg = instalar_ffmpeg_automatico(progresso=prog, cancelado=self._cancel_event.is_set)
            self.q.put(lambda: self._pos_instalar_ffmpeg(ok, msg))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_instalar_ffmpeg(self, ok, msg):
        self._ocupar(False)
        if ok:
            preparar_path()
            self.btn_exportar.habilitar(True)
            self.btn_analisar.habilitar(True)
            self.btn_cortar.habilitar(True)
            self.btn_apagar_trecho.habilitar(True)
            self.set_status("FFmpeg instalado e pronto para usar!")
            messagebox.showinfo("Pronto", msg)
        else:
            self.set_status("Não consegui instalar o FFmpeg automaticamente.")
            messagebox.showerror("Falha ao instalar FFmpeg",
                                 (msg or "Erro desconhecido") +
                                 "\n\nVocê pode instalar manualmente:\n"
                                 "  winget install Gyan.FFmpeg --source winget")

    def _checar_python(self):
        """Detecta Python muito novo e oferece instalação automática do 3.12."""
        try:
            major, minor = sys.version_info[:2]
        except Exception:
            return
        # Python 3.14+ ainda quebra vários pacotes (av / faster-whisper)
        if not (major == 3 and minor >= 14):
            return
        if os.name != "nt":
            messagebox.showwarning(
                "Python muito novo",
                f"Você está usando Python {major}.{minor}.\n\n"
                "Recomendado: Python 3.12 para as legendas funcionarem bem.")
            return
        # Se o 3.12 já está instalado, não pergunta de novo: só reabre com ele
        try:
            if not os.environ.get("SILENCIOCUT_RELAUNCHED"):
                for ver in ("3.12", "3.13", "3.11"):
                    r = subprocess.run(["py", "-" + ver, "-c", "pass"], capture_output=True,
                                       timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    if r.returncode == 0:
                        if _reabrir_com_python_compativel():
                            self.root.destroy()
                        return
        except Exception:
            pass
        if not messagebox.askyesno(
                "Python muito novo",
                f"Você está usando Python {major}.{minor}.\n\n"
                "Versões 3.14+ ainda dão erro nas legendas (pacote 'av').\n\n"
                "Quer que o SilêncioCut instale o Python 3.12 automaticamente?\n"
                "(usa o winget do Windows, pode pedir permissão de admin)"):
            return
        self._ocupar(True, "Instalando Python 3.12... (pode demorar alguns minutos)", cancelavel=False)
        threading.Thread(target=self._t_instalar_python312, daemon=True).start()

    def _t_instalar_python312(self):
        try:
            # Tenta com --source winget (evita erro de certificado do msstore)
            cmds = [
                ["winget", "install", "Python.Python.3.12", "--source", "winget",
                 "--accept-package-agreements", "--accept-source-agreements", "-h"],
                ["winget", "install", "Python.Python.3.12",
                 "--accept-package-agreements", "--accept-source-agreements", "-h"],
            ]
            ok, saida = False, ""
            for cmd in cmds:
                r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", creationflags=FLAGS)
                saida = (r.stdout or "") + "\n" + (r.stderr or "")
                if r.returncode == 0 or "already installed" in saida.lower() or "já instalado" in saida.lower():
                    ok = True
                    break
            self.q.put(lambda: self._pos_instalar_python312(ok, saida[-600:]))
        except FileNotFoundError:
            self.q.put(lambda: self._pos_instalar_python312(
                False, "O winget não foi encontrado. Atualize o Windows ou instale o App Installer."))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_instalar_python312(self, ok, msg):
        self._ocupar(False)
        if ok:
            if messagebox.askyesno(
                    "Python 3.12 instalado",
                    "Python 3.12 foi instalado com sucesso!\n\n"
                    "Quer reabrir o SilêncioCut agora com o Python 3.12?"):
                if _reabrir_com_python_compativel():
                    self.root.destroy()
                    return
                messagebox.showinfo(
                    "Reabrir manualmente",
                    "Não consegui reabrir sozinho. Feche o app e rode no terminal:\n"
                    "  py -3.12 SilencioCut.py")
            self.set_status("Python 3.12 instalado. Feche e abra o app com o 3.12.")
        else:
            messagebox.showerror(
                "Falha ao instalar Python 3.12",
                "Não consegui instalar automaticamente.\n\n"
                "Abra o PowerShell e rode:\n\n"
                "winget install Python.Python.3.12 --source winget "
                "--accept-package-agreements --accept-source-agreements\n\n"
                + (msg or ""))
            self.set_status("Falha ao instalar Python 3.12. Veja a mensagem de erro.")

    def _oferecer_gpu_whisper(self):
        """A placa NVIDIA existe mas o Whisper caiu para a CPU: oferece instalar o suporte à GPU."""
        erro = _WHISPER_GPU_ERRO or "desconhecido"
        if getattr(sys, "frozen", False) or not messagebox.askyesno(
                "Legendas na GPU",
                "A placa NVIDIA foi detectada, mas o Whisper não conseguiu usá-la e rodou na CPU "
                "(bem mais lento).\n\nErro: " + erro + "\n\n"
                "Quer que o SilêncioCut instale o suporte à GPU agora?\n"
                "(ctranslate2 + CUDA/cuDNN via pip, ~1 GB, pode demorar)\n\n"
                "Obs.: placas RTX série 50 também precisam de driver NVIDIA recente (CUDA 12.8+)."):
            return
        self._ocupar(True, "Instalando suporte à GPU para as legendas... (pode demorar)", cancelavel=False)
        threading.Thread(target=self._t_instalar_gpu_whisper, daemon=True).start()

    def _t_instalar_gpu_whisper(self):
        try:
            ok, erro = instalar_gpu_whisper()
        except Exception:
            ok, erro = False, traceback.format_exc()
        self.q.put(lambda: self._pos_instalar_gpu_whisper(ok, erro))

    def _pos_instalar_gpu_whisper(self, ok, erro):
        self._ocupar(False)
        if ok:
            messagebox.showinfo(
                "Suporte à GPU instalado",
                "Pronto! Feche e abra o SilêncioCut de novo para as legendas usarem a placa NVIDIA.\n\n"
                "Se ainda cair na CPU, atualize o driver NVIDIA (RTX série 50 precisa de CUDA 12.8+).")
            self.set_status("Suporte à GPU instalado. Reabra o app.")
        else:
            messagebox.showerror(
                "Falha ao instalar o suporte à GPU",
                "Não consegui instalar automaticamente. As legendas continuam funcionando na CPU.\n\n"
                + (erro or "")[-600:])
            self.set_status("Falha ao instalar o suporte à GPU.")

    def _aviso(self, txt):
        self.set_status(txt)
        messagebox.showinfo("Exportar", txt)

    def _erro(self, txt):
        log.error("Erro mostrado ao usuário:\n%s", txt)
        self._ocupar(False)
        self.set_status("Ocorreu um erro. (Ctrl+L abre o arquivo de log)")
        messagebox.showerror("Erro", txt[-1500:] + f"\n\nDetalhes salvos em:\n{ARQ_LOG}")

    def _exc_tk(self, tipo, valor, tb):
        log.error("Erro na interface", exc_info=(tipo, valor, tb))
        traceback.print_exception(tipo, valor, tb)

    def abrir_log(self):
        try:
            if not os.path.exists(ARQ_LOG):
                self.set_status("Ainda não há erros registrados.")
                return
            if os.name == "nt":
                os.startfile(ARQ_LOG)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", ARQ_LOG])
            else:
                subprocess.Popen(["xdg-open", ARQ_LOG])
        except Exception:
            log.warning("Não consegui abrir o log", exc_info=True)
            self.set_status(f"Log em: {ARQ_LOG}")

    def importar(self):
        if self.ocupado:
            return
        self._parar_play()
        caminhos = filedialog.askopenfilenames(
            title="Escolha um ou mais vídeos",
            filetypes=[("Vídeos e áudios", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.flv *.wmv *.mp3 *.wav *.m4a"),
                       ("Todos", "*.*")])
        if not caminhos:
            return
        self._ocupar(True, "Verificando os arquivos...")
        threading.Thread(target=self._t_adicionar_videos, args=(list(caminhos),), daemon=True).start()

    def _t_adicionar_videos(self, novos):
        try:
            # importa só para a BIBLIOTECA (não vai direto pra timeline)
            base = list(self.biblioteca_videos)
            aceitos, recusados, durs = [], [], {}
            for c in novos:
                if c in base or c in aceitos:
                    continue
                if not tem_stream(c, "a"):
                    recusados.append((c, "não tem faixa de áudio"))
                    continue
                try:
                    durs[c] = duracao_video(c)
                except Exception:
                    durs[c] = 0.0
                aceitos.append(c)
            self.q.put(lambda: self._aplicar_videos(base + aceitos, bool(aceitos), recusados, durs))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _aplicar_videos(self, lista, mudou, recusados, durs=None):
        if recusados:
            msg = "\n".join(f"• {os.path.basename(c)}: {motivo}" for c, motivo in recusados)
            messagebox.showwarning("Alguns arquivos foram ignorados", msg)
        if not mudou:
            self._ocupar(False, "Nenhum arquivo foi adicionado.")
            return
        if durs:
            self.video_durs.update(durs)
        self.biblioteca_videos = lista
        self.sel_midia["video"] = lista[-1]   # seleciona o último importado
        self._atualizar_thumbs_videos()
        self._ocupar(False, f"{len(lista)} vídeo(s) na biblioteca. Arraste para a linha do tempo para usar.")
        self.set_status("Arraste a miniatura para a LINHA DO TEMPO para juntar os clipes.")

    def _rotulo_item(self, caminho, i, durs):
        nome = os.path.basename(caminho)
        if len(nome) > 28:
            nome = nome[:25] + "…"
        dur = durs.get(caminho)
        if dur is not None:
            return f"{i}. {nome}  ·  {tempo_curto(dur)}"
        return f"{i}. {nome}"

    def _atualizar_lista_videos(self, sel=None):
        self.lista_videos.delete(0, "end")
        for i, c in enumerate(self.videos, 1):
            self.lista_videos.insert("end", self._rotulo_item(c, i, self.video_durs))
        if sel is not None:
            if isinstance(sel, (list, tuple)):
                for s in sel:
                    if 0 <= s < len(self.videos):
                        self.lista_videos.selection_set(s)
            elif 0 <= sel < len(self.videos):
                self.lista_videos.selection_set(sel)
                self.lista_videos.see(sel)
        self._atualizar_thumbs_videos()

    def _montar_videos(self):
        """Carrega o vídeo (ou une vários) e atualiza o projeto inteiro."""
        self._parar_play()
        if not self.videos:
            self._limpar_video()
            return
        lista = list(self.videos)
        n = len(lista)
        if n == 1:
            self._ocupar(True, "Lendo o arquivo e gerando a forma de onda...")
        else:
            self._ocupar(True, f"Unindo {n} vídeos... (pode demorar um pouco)", indeterminado=False)
        threading.Thread(target=self._t_montar_videos, args=(lista,), daemon=True).start()

    def _t_montar_videos(self, lista):
        destino = None
        try:
            juncoes = []
            temp = len(lista) > 1
            # atualiza cache de durações
            durs_map = {}
            for a in lista:
                try:
                    durs_map[a] = duracao_video(a)
                except Exception:
                    durs_map[a] = 0.0
            self.q.put(lambda: (self.video_durs.update(durs_map), self._atualizar_lista_videos(
                list(self.lista_videos.curselection()) or None)))
            if not temp:
                destino = lista[0]
            else:
                durs = [durs_map.get(a, 0.0) for a in lista]
                acc = 0.0
                for d in durs[:-1]:
                    acc += d
                    juncoes.append(acc)
                com_video = tem_stream(lista[0], "v")
                fd, destino = tempfile.mkstemp(prefix="silenciocut_uniao_",
                                               suffix=".mp4" if com_video else ".m4a")
                os.close(fd)

                def prog(f):
                    self.q.put(lambda: (self.prog.config(value=f * 100),
                                        self.set_status(f"Unindo {len(lista)} vídeos... {f * 100:.0f}%")))

                if com_video:
                    ok, erro = unir_videos(lista, destino, sum(durs), prog)
                else:
                    ok, erro = unir_audios(lista, destino, sum(durs), prog)
                if not ok:
                    self._apagar(destino)
                    msg = "O ffmpeg não conseguiu unir os vídeos.\n\n" + erro
                    self.q.put(lambda: self._falha_montagem("videos", msg))
                    return
            self._t_carregar(destino, juncoes, temp)
        except Exception:
            if destino and len(lista) > 1:
                self._apagar(destino)
            err = traceback.format_exc()
            self.q.put(lambda: self._falha_montagem("videos", err))

    def _falha_montagem(self, quais, msg):
        """Desfaz a última alteração da lista (ela não pôde ser montada) e mostra o erro."""
        self._live_short_pendente = None
        if quais == "videos":
            self.videos = list(self._videos_ok)
            self._atualizar_lista_videos()
        else:
            self.musicas = list(self._musicas_ok)
            self._atualizar_lista_musicas()
        self._erro(msg)

    @staticmethod
    def _apagar(caminho):
        try:
            os.remove(caminho)
        except OSError:
            pass

    def _limpar_video(self):
        self._parar_play()
        self._apagar_tmp("_tmp_video")
        self.videos, self._videos_ok = [], []
        self._atualizar_lista_videos()
        self.arquivo, self.total, self.tem_video, self.picos = None, 0.0, False, []
        self.silencios, self.trechos, self.n_cortes, self.sel = None, [], 0, None
        self.sel_trecho = None
        self._limpar_destaques()
        self.webcam_fulls, self.sel_full = [], None
        try:
            self._atualizar_lista_full(); self._atualizar_lbl_webcam()
        except Exception:
            pass
        self.sel_tl = None
        self.vid_ini, self.vid_fim = 0.0, None
        self.juncoes, self.nome_projeto, self.pasta_projeto = [], "", ""
        self.pos = 0.0
        self.v_ini, self.v_dur = 0.0, max(self.musica_dur, 0.001)
        self.zoom_v, self.pan = 1.0, [0.5, 0.5]
        self._img, self._aspecto, self._prev_falhou, self._req = None, None, False, None
        self.lbl_titulo.config(text="Sem título", fg=MUDO)
        self.lbl_info.config(text="Ctrl+O para importar")
        self.lbl_zoom_prev.config(text="100%")
        self.lista.delete(0, "end")
        for v in self.cards:
            v.config(text="—", fg=TEXTO)
        self._ocupar(False, "Vídeos removidos. Importe outro para continuar.")
        self._desenhar_monitor()
        self._desenhar_timeline()
        self.tl.delete("pos")

    def remover_video(self):
        """Remove da timeline E da biblioteca de mídia."""
        if self.ocupado:
            return
        self.sel_tl = None
        # prioridade: seleção na lista da timeline; senão miniatura selecionada;
        # se timeline vazia, remove da biblioteca (respeita sel_midia)
        caminhos = []
        if self.videos:
            sel = list(self.lista_videos.curselection())
            if not sel:
                sel = [0] if len(self.videos) == 1 else [len(self.videos) - 1]
            indices = sorted({int(i) for i in sel if 0 <= int(i) < len(self.videos)}, reverse=True)
            for i in indices:
                caminhos.append(self.videos[i])
                del self.videos[i]
        elif self.biblioteca_videos:
            c = self.sel_midia.get("video")
            if c and c in self.biblioteca_videos:
                caminhos = [c]
            else:
                caminhos = [self.biblioteca_videos[-1]]
        else:
            self.set_status("Nenhum vídeo para remover.")
            return

        for c in caminhos:
            if c in self.biblioteca_videos:
                self.biblioteca_videos.remove(c)
            if self.sel_midia.get("video") == c:
                self.sel_midia["video"] = None
            self.video_thumbs.pop(c, None)
            self.video_durs.pop(c, None)

        nomes = [os.path.basename(c) for c in caminhos]
        self._atualizar_lista_videos()
        self._atualizar_thumbs_videos()
        if not self.videos:
            self._limpar_video()
            self.set_status(f"Removido da timeline e da mídia: {', '.join(nomes)}")
            return
        self.set_status(f"Removido da timeline e da mídia: {', '.join(nomes)}")
        self._montar_videos()

    def limpar_videos(self):
        """Remove tudo: timeline + biblioteca de vídeos."""
        if self.ocupado:
            return
        n_t = len(self.videos)
        n_b = len(self.biblioteca_videos)
        if n_t == 0 and n_b == 0:
            self.set_status("Nenhum vídeo para limpar.")
            return
        if not messagebox.askyesno(
                "Limpar vídeos",
                f"Apagar {n_t} da timeline e {n_b} da biblioteca de mídia?"):
            return
        self.videos = []
        self.biblioteca_videos = []
        self.video_thumbs.clear()
        self._atualizar_lista_videos()
        self._atualizar_thumbs_videos()
        self._limpar_video()
        self.set_status("Timeline e biblioteca de vídeos limpas.")

    def _duplo_video(self, _e=None):
        """Duplo clique: vai para o início desse clipe na timeline."""
        sel = self.lista_videos.curselection()
        if not sel or not self.arquivo:
            return
        idx = int(sel[0])
        if idx < 0 or idx >= len(self.videos):
            return
        # juncoes guarda o instante em que cada clipe seguinte começa
        if idx == 0:
            t = 0.0
        elif idx - 1 < len(self.juncoes):
            t = self.juncoes[idx - 1]
        else:
            t = 0.0
        self._set_pos(t)
        # centraliza a vista no clipe
        if self.v_dur < self.total:
            self.v_ini = max(0.0, t - self.v_dur * 0.2)
            self._limitar_vista()
            self._desenhar_timeline()
        self.set_status(f"Ir para clipe {idx + 1}: {os.path.basename(self.videos[idx])}")

    def mover_video(self, delta):
        if self.ocupado:
            return
        sel = self.lista_videos.curselection()
        if not sel:
            self.set_status("Clique em um vídeo da lista para mudar a posição dele.")
            return
        i = sel[0]
        j = i + delta
        if not 0 <= j < len(self.videos):
            return
        self.videos[i], self.videos[j] = self.videos[j], self.videos[i]
        self._atualizar_lista_videos(j)
        self._montar_videos()

    def importar_musica(self):
        if self.ocupado:
            return
        caminhos = filedialog.askopenfilenames(
            title="Escolha uma ou mais músicas de fundo",
            filetypes=[("Arquivos de Áudio", "*.mp3 *.wav *.m4a *.aac *.ogg *.flac"), ("Todos", "*.*")])
        if not caminhos:
            return
        for c in caminhos:
            if c not in self.biblioteca_musicas:
                self.biblioteca_musicas.append(c)
        self.sel_midia["musica"] = caminhos[-1]   # seleciona a última importada
        self._atualizar_thumbs_musicas()
        self.set_status(f"{len(self.biblioteca_musicas)} música(s) na biblioteca. Arraste para a timeline.")
        threading.Thread(target=self._t_durs_musica, args=(list(caminhos),), daemon=True).start()

    def baixar_youtube(self):
        """Abre a janela para buscar/baixar músicas do YouTube (Audio Library) como mp3."""
        j = getattr(self, "_dlg_youtube", None)
        try:
            if j is not None and j.winfo_exists():
                j.lift()
                return
        except tk.TclError:
            pass
        self._dlg_youtube = DialogoYoutube(self.root, self._youtube_baixou)

    def _youtube_baixou(self, caminho):
        if caminho not in self.biblioteca_musicas:
            self.biblioteca_musicas.append(caminho)
        self.sel_midia["musica"] = caminho
        self._atualizar_thumbs_musicas()
        self.set_status(f"Baixado: {os.path.basename(caminho)} — arraste a miniatura para a timeline.")
        threading.Thread(target=self._t_durs_musica, args=([caminho],), daemon=True).start()

    def _atualizar_lista_musicas(self, sel=None):
        self.lista_musicas.delete(0, "end")
        for i, c in enumerate(self.musicas, 1):
            self.lista_musicas.insert("end", self._rotulo_item(c, i, self.musica_durs))
        if sel is not None:
            if isinstance(sel, (list, tuple)):
                for s in sel:
                    if 0 <= s < len(self.musicas):
                        self.lista_musicas.selection_set(s)
            elif 0 <= sel < len(self.musicas):
                self.lista_musicas.selection_set(sel)
                self.lista_musicas.see(sel)
        self._atualizar_thumbs_musicas()

    def _rotulo_musicas(self):
        n = len(self.musicas)
        if n == 0:
            self.lbl_musica.config(text="Nenhuma música selecionada", fg=MUDO)
            return
        dur = f"  ·  {tempo_curto(self.musica_dur)}" if self.musica_dur else ""
        self.lbl_musica.config(text=(f"{n} músicas em sequência" if n > 1 else "1 música") + dur, fg=ACCENT)

    # ------------------------------------------------ ÁUDIOS EXTRAS (Áudio 2 e Áudio 3) na linha do tempo
    N_AUDIOS_X = 2
    ROT_AX = ("Áudio 2", "Áudio 3")
    # (fundo, borda, trecho, forma de onda) de cada faixa extra
    COR_AX = (("#0f1f1b", "#2f7d6b", "#173a31", "#5eead4"),
              ("#1f170f", "#a0692f", "#3a2817", "#fdba74"))
    TXT_AX = ("Faixa extra para narração, efeitos ou outra música: fica numa linha própria abaixo da música.",
              "Mais uma faixa extra (ex.: efeitos enquanto a narração toca): linha própria abaixo do Áudio 2.")

    @property
    def audio2(self):
        return self.audios_x[0]

    @audio2.setter
    def audio2(self, v):
        self.audios_x[0] = v

    @property
    def audio3(self):
        return self.audios_x[1]

    @audio3.setter
    def audio3(self, v):
        self.audios_x[1] = v

    def _ax_fim(self, k):
        """Fim (na linha do tempo) do áudio extra k: o ponto aparado ou o fim natural do arquivo."""
        a = self.audios_x[k]
        if not a:
            return 0.0
        if a["fim"] is not None:
            return a["fim"]
        return a["ini"] + max(a["dur"] - a["off"], 0.1)

    def _ax_ajustar_altura(self):
        """A altura visível é fixa: faixas a mais são alcançadas pela barra vertical da linha do tempo."""
        pass

    def _ax_rotulo(self):
        try:
            for k, btn in enumerate(getattr(self, "btn_ax", [])):
                a = self.audios_x[k]
                btn.config(text=(f"🎧 {self.ROT_AX[k]} ✔" if a else f"🎧 + {self.ROT_AX[k]}"),
                           fg=(ACCENT if a else TEXTO))
        except tk.TclError:
            pass

    def adicionar_audio2(self):
        self.adicionar_audio_x(0)

    def adicionar_audio3(self):
        self.adicionar_audio_x(1)

    def remover_audio2(self):
        self.remover_audio_x(0)

    def remover_audio3(self):
        self.remover_audio_x(1)

    def adicionar_audio_x(self, k):
        if self.ocupado:
            return
        rot = self.ROT_AX[k]
        arq = filedialog.askopenfilename(
            title=f"Escolha o áudio da faixa extra ({rot})",
            filetypes=[("Áudio ou vídeo", "*.mp3 *.wav *.m4a *.aac *.ogg *.flac *.opus *.wma *.mp4 *.mkv *.mov *.webm"),
                       ("Todos os arquivos", "*.*")])
        if not arq:
            return
        try:
            if not tem_stream(arq, "a"):
                messagebox.showwarning("Sem áudio", "Este arquivo não tem nenhuma faixa de áudio.")
                return
        except Exception:
            log.warning("Não consegui verificar o áudio de %s", arq, exc_info=True)
        self._salvar_estado_undo()
        ini = self.pos if (self.arquivo and self.total > 0) else 0.0
        self.audios_x[k] = {"arquivo": arq, "ini": float(ini), "fim": None, "off": 0.0,
                            "dur": 0.0, "picos": [], "vol": 1.0}
        self._ax_ajustar_altura()
        self._ax_rotulo()
        self.set_status(f"{rot} na timeline a partir de {tempo_curto(ini)}. Arraste para mover, "
                        "puxe as pontas brancas para aparar e o lado direito para o volume.")
        threading.Thread(target=self._t_audio_x, args=(k, arq), daemon=True).start()
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()

    def _t_audio_x(self, k, caminho):
        try:
            dur = duracao_video(caminho)
            picos = extrair_picos(caminho, n=1200)
            self.q.put(lambda: self._pos_audio_x(k, caminho, dur, picos))
        except Exception:
            log.warning("Não consegui ler a forma de onda do %s", self.ROT_AX[k], exc_info=True)
            self.q.put(lambda: self.set_status(f"Não consegui ler a forma de onda do {self.ROT_AX[k]}."))

    def _pos_audio_x(self, k, caminho, dur, picos):
        a = self.audios_x[k]
        if not a or a["arquivo"] != caminho:
            return
        a["dur"], a["picos"] = dur, picos
        if a["fim"] is not None:
            a["fim"] = min(a["fim"], a["ini"] + max(dur - a["off"], 0.1))
        self._ax_rotulo()
        self._desenhar_timeline()

    def remover_audio_x(self, k):
        if not self.audios_x[k]:
            self.set_status(f"Não há {self.ROT_AX[k]} na timeline.")
            return
        self._salvar_estado_undo()
        self.audios_x[k] = None
        self._ax_ajustar_altura()
        self._ax_rotulo()
        self.set_status(f"{self.ROT_AX[k]} removido.")
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()

    def _ax_hit(self, e):
        """Onde o mouse está sobre as faixas extras: (k, 'vol' | 'L' | 'R' | 'mv') ou (None, None)."""
        if not getattr(self, "_geom", None):
            return None, None
        x0, x1, _ = self._geom
        for k in range(self.N_AUDIOS_X):
            ya = self._ax_y[k]
            if not self.audios_x[k] or not ya:
                continue
            y7, y8 = ya
            if (x1 - 56) <= e.x <= x1 and y7 - 4 <= e.y <= y8 + 4:
                return k, "vol"
            hd = self._ax_handles[k]
            if hd and (y7 - 2 <= e.y <= y8 + 2) and (hd[1] - hd[0]) > 12:
                if abs(e.x - hd[0]) <= 8:
                    return k, "L"
                if abs(e.x - hd[1]) <= 8:
                    return k, "R"
            if x0 <= e.x <= x1 - 56 and y7 <= e.y <= y8:
                return k, "mv"
        return None, None

    def _ax_t(self, x):
        x0, x1, sx = self._geom
        t = self.v_ini + (min(max(x, x0), x1) - x0) / max(sx, 1e-9)
        return min(max(t, 0.0), max(self._dur_vista(), 0.0))

    def _ax_clique(self, e):
        """Trata clique nas faixas Áudio 2/3 (mover, aparar pontas, volume). True se tratou."""
        k, tipo = self._ax_hit(e)
        if k is None:
            return False
        self._salvar_estado_undo()
        self._ax_k = k
        if tipo == "vol":
            self._drag = "a2_vol"
            self._ax_vol_y(k, e.y)
        elif tipo in ("L", "R"):
            self._drag = "a2_l" if tipo == "L" else "a2_r"
        else:
            a = self.audios_x[k]
            self._ax_arr = (self._ax_t(e.x), a["ini"], a["fim"], self._ax_fim(k))
            self._drag = "a2_mv"
        return True

    def _ax_arrastar(self, e):
        k = self._ax_k
        a = self.audios_x[k]
        if not a:
            return
        rot = self.ROT_AX[k]
        if self._drag == "a2_vol":
            self._ax_vol_y(k, e.y)
            return
        t = self._ax_t(e.x)
        if self._drag == "a2_mv" and self._ax_arr:
            t0, ini0, fim0, fimef0 = self._ax_arr
            dt = t - t0
            novo = max(ini0 + dt, 0.0)
            dt = novo - ini0
            a["ini"] = novo
            a["fim"] = None if fim0 is None else fim0 + dt
            self.set_status(f"{rot} a partir de {tempo_curto(a['ini'])}")
        elif self._drag == "a2_l":
            fim = self._ax_fim(k)
            novo = min(max(t, a["ini"] - a["off"]), fim - 0.15)   # não passa do começo do arquivo
            delta = novo - a["ini"]
            a["ini"] = novo
            a["off"] = max(a["off"] + delta, 0.0)
            self.set_status(f"{rot}: {tempo_curto(a['ini'])} → {tempo_curto(self._ax_fim(k))}")
        elif self._drag == "a2_r":
            limite = a["ini"] + max(a["dur"] - a["off"], 0.15) if a["dur"] > 0 else t
            novo = min(max(t, a["ini"] + 0.15), limite)
            a["fim"] = None if (a["dur"] > 0 and abs(novo - limite) < 0.05) else novo
            self.set_status(f"{rot}: {tempo_curto(a['ini'])} → {tempo_curto(self._ax_fim(k))}")
        self._ax_rotulo()
        self._desenhar_timeline()

    def _ax_vol_y(self, k, y):
        if not self.audios_x[k] or not self._ax_y[k]:
            return
        y7, y8 = self._ax_y[k]
        if y8 <= y7:
            return
        frac = (y8 - min(max(y, y7), y8)) / (y8 - y7)
        v = round(min(max(frac * 2.0, 0.0), 2.0), 2)
        if abs(v - 1.0) < 0.04:
            v = 1.0                                   # ímã no 100%
        self.audios_x[k]["vol"] = v
        self.set_status(f"Volume do {self.ROT_AX[k]}: {int(v * 100)}%")
        self._desenhar_timeline()

    def _ax_para_exportar(self):
        """Lista dos áudios extras prontos para exportar (na ordem Áudio 2, Áudio 3)."""
        res = []
        for a in self.audios_x:
            if not a or not os.path.exists(a["arquivo"]):
                continue
            res.append({"arquivo": a["arquivo"], "ini": float(a["ini"]),
                        "fim": None if a["fim"] is None else float(a["fim"]),
                        "off": float(a["off"]), "dur": float(a["dur"]), "vol": float(a["vol"])})
        return res

    def _montar_musicas(self):
        """Define a música de fundo: uma só direto, ou várias unidas em sequência."""
        self._parar_prev_musica()
        lista = list(self.musicas)
        if not lista:
            self._apagar_tmp("_tmp_musica")
            self._musicas_ok = []
            self.musica_arquivo = None
            self.musica_dur, self.musica_picos = 0.0, []
            self.musica_ini, self.musica_fim = 0.0, None
            self.musica_juncoes = []
            self._rotulo_musicas()
            if not self.arquivo:
                self.v_ini, self.v_dur = 0.0, 1.0
            self.set_status("Músicas removidas.")
            self._desenhar_timeline()
            if self.tocando:
                self._reagendar_play()
            return
        if len(lista) == 1:
            caminho = lista[0]
            self._apagar_tmp("_tmp_musica")
            self._musicas_ok = lista
            self.musica_arquivo = caminho
            self.musica_dur, self.musica_picos = 0.0, []
            self.musica_ini, self.musica_fim = 0.0, None
            self.musica_juncoes = []
            self._rotulo_musicas()
            self.set_status(f"Música de fundo definida: {os.path.basename(caminho)}")
            self._desenhar_timeline()
            if self.tocando:
                self._reagendar_play()
            threading.Thread(target=self._t_musica, args=(caminho,), daemon=True).start()
            return
        self._ocupar(True, f"Unindo {len(lista)} músicas...", indeterminado=False)
        threading.Thread(target=self._t_unir_musicas, args=(lista,), daemon=True).start()

    def _t_unir_musicas(self, lista):
        destino = None
        try:
            durs = []
            for a in lista:
                try:
                    durs.append(duracao_video(a))
                except Exception:
                    durs.append(0.0)
            juncoes = []
            acc = 0.0
            for d in durs[:-1]:
                acc += max(d, 0.0)
                juncoes.append(acc)
            fd, destino = tempfile.mkstemp(prefix="silenciocut_musicas_", suffix=".m4a")
            os.close(fd)

            def prog(f):
                self.q.put(lambda: (self.prog.config(value=f * 100),
                                    self.set_status(f"Unindo {len(lista)} músicas... {f * 100:.0f}%")))

            ok, erro = unir_audios(lista, destino, sum(durs), prog)
            if not ok:
                self._apagar(destino)
                msg = "O ffmpeg não conseguiu unir as músicas.\n\n" + erro
                self.q.put(lambda: self._falha_montagem("musicas", msg))
                return
            dur = duracao_video(destino)
            picos = extrair_picos(destino, n=1200)
            self.q.put(lambda: self._fim_uniao_musicas(destino, lista, dur, picos, juncoes))
        except Exception:
            if destino:
                self._apagar(destino)
            err = traceback.format_exc()
            self.q.put(lambda: self._falha_montagem("musicas", err))

    def _fim_uniao_musicas(self, destino, lista, dur, picos, juncoes=None):
        self._ocupar(False)
        self._apagar_tmp("_tmp_musica")
        self._tmp_musica = destino
        self._musicas_ok = list(lista)
        self.musica_arquivo = destino
        self.musica_juncoes = list(juncoes or [])
        self._pos_musica(destino, dur, picos)
        if self.tocando:
            self._reagendar_play()

    def remover_musica(self):
        """Remove da timeline E da biblioteca de músicas."""
        if self.ocupado:
            return
        self.sel_tl = None
        caminhos = []
        if self.musicas:
            sel = list(self.lista_musicas.curselection())
            if not sel:
                sel = [0] if len(self.musicas) == 1 else [len(self.musicas) - 1]
            indices = sorted({int(i) for i in sel if 0 <= int(i) < len(self.musicas)}, reverse=True)
            for i in indices:
                caminhos.append(self.musicas[i])
                del self.musicas[i]
        elif self.biblioteca_musicas:
            c = self.sel_midia.get("musica")
            if c and c in self.biblioteca_musicas:
                caminhos = [c]
            else:
                caminhos = [self.biblioteca_musicas[-1]]
        else:
            self.set_status("Nenhuma música para remover.")
            return
        for c in caminhos:
            if c in self.biblioteca_musicas:
                self.biblioteca_musicas.remove(c)
            if self.sel_midia.get("musica") == c:
                self.sel_midia["musica"] = None
            self.musica_durs.pop(c, None)
        nomes = [os.path.basename(c) for c in caminhos]
        self._atualizar_lista_musicas()
        self._atualizar_thumbs_musicas()
        self.set_status(f"Removido da timeline e da mídia: {', '.join(nomes)}")
        self._montar_musicas()

    def limpar_musicas(self):
        """Remove tudo: músicas da timeline + biblioteca."""
        if self.ocupado:
            return
        n_t = len(self.musicas)
        n_b = len(self.biblioteca_musicas)
        if n_t == 0 and n_b == 0:
            self.set_status("Nenhuma música para limpar.")
            return
        if not messagebox.askyesno(
                "Limpar músicas",
                f"Apagar {n_t} da timeline e {n_b} da biblioteca?"):
            return
        self.musicas = []
        self.biblioteca_musicas = []
        self._atualizar_lista_musicas()
        self._atualizar_thumbs_musicas()
        self._montar_musicas()
        self.set_status("Timeline e biblioteca de músicas limpas.")

    def _duplo_musica(self, _e=None):
        """Duplo clique na música: só destaca / informa (prévia usa a sequência toda)."""
        sel = self.lista_musicas.curselection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.musicas):
            self.set_status(f"Música {idx + 1}: {os.path.basename(self.musicas[idx])}")
            self.alternar_prev_musica()

    def _t_durs_musica(self, caminhos):
        durs = {}
        for c in caminhos:
            try:
                durs[c] = duracao_video(c)
            except Exception:
                durs[c] = 0.0
        self.q.put(lambda: self._aplicar_durs_musica(durs))

    def _aplicar_durs_musica(self, durs):
        self.musica_durs.update(durs)
        sel = list(self.lista_musicas.curselection())
        self._atualizar_lista_musicas(sel if sel else None)

    # ---- arrastar e soltar na playlist ----
    def _lista_drag_ini(self, e, quais):
        lb = self.lista_videos if quais == "videos" else self.lista_musicas
        idx = lb.nearest(e.y)
        if idx < 0:
            self._drag_lista = None
            return
        # só inicia drag se não estiver com multi-seleção via modificadores
        if e.state & 0x0004 or e.state & 0x0001:  # Control ou Shift
            self._drag_lista = None
            return
        self._drag_lista = (quais, idx, e.y)

    def _lista_drag_mov(self, e, quais):
        if not self._drag_lista or self._drag_lista[0] != quais:
            return
        lb = self.lista_videos if quais == "videos" else self.lista_musicas
        # feedback visual: seleciona o item sob o cursor
        alvo = lb.nearest(e.y)
        if alvo >= 0:
            lb.selection_clear(0, "end")
            lb.selection_set(self._drag_lista[1])
            lb.selection_set(alvo)
            lb.see(alvo)

    def _lista_drag_fim(self, e, quais):
        if not self._drag_lista or self._drag_lista[0] != quais:
            self._drag_lista = None
            return
        if self.ocupado:
            self._drag_lista = None
            return
        origem = self._drag_lista[1]
        self._drag_lista = None
        lb = self.lista_videos if quais == "videos" else self.lista_musicas
        destino = lb.nearest(e.y)
        lista = self.videos if quais == "videos" else self.musicas
        if destino < 0 or origem == destino or not (0 <= origem < len(lista)):
            return
        destino = min(max(destino, 0), len(lista) - 1)
        item = lista.pop(origem)
        lista.insert(destino, item)
        if quais == "videos":
            self._atualizar_lista_videos(destino)
            self._montar_videos()
            self.set_status(f"Vídeo movido para a posição {destino + 1}")
        else:
            self._atualizar_lista_musicas(destino)
            self._montar_musicas()
            self.set_status(f"Música movida para a posição {destino + 1}")

    def mover_musica(self, delta):
        if self.ocupado:
            return
        sel = self.lista_musicas.curselection()
        if not sel:
            self.set_status("Clique em uma música da lista para mudar a posição dela.")
            return
        i = sel[0]
        j = i + delta
        if not 0 <= j < len(self.musicas):
            return
        self.musicas[i], self.musicas[j] = self.musicas[j], self.musicas[i]
        self._atualizar_lista_musicas(j)
        self._montar_musicas()

    def alternar_prev_musica(self):
        if self._mus_proc is not None:
            self._parar_prev_musica()
            return
        if not self.musica_arquivo:
            self.set_status("Adicione uma música primeiro.")
            return
        self._tocar_prev_musica(0.0)

    def _reiniciar_prev_musica(self):
        """Aplica o novo volume na prévia que já está tocando (continua de onde estava)."""
        if self._mus_proc is None:
            return
        if self._mus_deb:
            self.root.after_cancel(self._mus_deb)

        def go():
            self._mus_deb = None
            if self._mus_proc is None:
                return
            t = min(time.monotonic() - self._mus_t0, max(self.musica_dur - 0.2, 0.0))
            self._parar_prev_musica()
            self._tocar_prev_musica(t)

        self._mus_deb = self.root.after(150, go)

    def _tocar_prev_musica(self, inicio=0.0):
        if self.tocando:
            self._parar_play()
        vol = min(max(self.vol_musica, 0.01), 1.0)
        try:
            self._mus_proc = subprocess.Popen(
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                 "-ss", f"{inicio:.3f}", "-af", f"volume={vol}", self.musica_arquivo],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=FLAGS)
        except (FileNotFoundError, OSError):
            self._mus_proc = None
            self.set_status("ffplay não encontrado (ele vem junto com o ffmpeg).")
            return
        self._mus_t0 = time.monotonic() - inicio
        self.btn_ouvir_musica.config(text="■  Parar prévia")
        self.set_status("Ouvindo a música no volume escolhido...")
        self._tick_prev_musica()

    def _tick_prev_musica(self):
        self._mus_job = None
        p = self._mus_proc
        if p is None:
            return
        if p.poll() is not None:
            self._parar_prev_musica()
            return
        self._marcar_prev_musica()
        self._mus_job = self.root.after(50, self._tick_prev_musica)

    def _marcar_prev_musica(self):
        c = self.tl
        c.delete("mpos")
        if self._mus_proc is None or not self._mus_y or self.musica_dur <= 0:
            return
        x0, x1, sx = self._geom
        t = time.monotonic() - self._mus_t0
        x = x0 + (t - self.v_ini) * sx
        if t > self.musica_dur or x < x0 or x > x1 - 56:
            return
        y5, y6 = self._mus_y
        c.create_line(x, y5 - 2, x, y6 + 2, fill="#ffffff", width=2, tags="mpos")

    def _parar_prev_musica(self):
        p, self._mus_proc = self._mus_proc, None
        if p is not None:
            try:
                p.kill()
                p.wait(timeout=1)
            except Exception:
                pass
        if self._mus_job:
            self.root.after_cancel(self._mus_job)
            self._mus_job = None
        try:
            self.tl.delete("mpos")
            self.btn_ouvir_musica.config(text="▶  Ouvir música")
        except tk.TclError:
            pass

    def _t_musica(self, caminho):
        try:
            dur = duracao_video(caminho)
            picos = extrair_picos(caminho, n=1200)
            self.q.put(lambda: self._pos_musica(caminho, dur, picos))
        except Exception:
            self.q.put(lambda: self.set_status("Não consegui ler a forma de onda da música."))

    def _pos_musica(self, caminho, dur, picos):
        if caminho != self.musica_arquivo:
            return
        self.musica_dur, self.musica_picos = dur, picos
        self._rotulo_musicas()
        self.set_status(f"Música carregada ({tempo_curto(dur)}). Clique em Ouvir música para a prévia.")
        if not self.arquivo:
            self.v_ini, self.v_dur = 0.0, max(dur, 0.001)
        self._desenhar_timeline()

    def _mudou_vol_musica(self, v):
        self.vol_musica = v
        self._desenhar_timeline()
        self._reiniciar_prev_musica()
        if self.tocando:
            self._reagendar_play()

    def _t_carregar(self, arq, juncoes=None, temp=False):
        try:
            if not tem_stream(arq, "a"):
                msg = "Este arquivo não tem nenhuma faixa de áudio."
                self.q.put(lambda: (self._ocupar(False, "Arquivo sem áudio."),
                                    messagebox.showwarning("Sem áudio", msg)))
                return
            total = duracao_video(arq)
            video = tem_stream(arq, "v")
            picos = extrair_picos(arq)
            self.q.put(lambda: self._pos_carga(arq, total, video, picos, juncoes or [], temp))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_carga(self, arq, total, video, picos, juncoes=(), temp=False):
        antigo = self._tmp_video
        self._tmp_video = arq if temp else None
        if antigo and antigo != arq:
            self._apagar(antigo)
        self._fr_limpar()
        self.arquivo, self.total, self.tem_video, self.picos = arq, total, video, picos
        self.juncoes = list(juncoes)
        self._videos_ok = list(self.videos)
        self.silencios, self.trechos, self.n_cortes, self.sel = None, [], 0, None
        self.sel_trecho = None
        self._limpar_destaques()
        self.webcam_fulls, self.sel_full = [], None
        try:
            self._atualizar_lista_full(); self._atualizar_lbl_webcam()
        except Exception:
            pass
        self.sel_tl = None
        self.vid_ini, self.vid_fim = 0.0, None
        n = len(self.videos)
        primeiro = self.videos[0] if self.videos else arq
        stem = os.path.splitext(os.path.basename(primeiro))[0]
        self.nome_projeto = stem if n <= 1 else f"{stem}_unido"
        self.pasta_projeto = os.path.dirname(primeiro)
        titulo = os.path.basename(primeiro) if n <= 1 else f"{n} vídeos unidos"
        ext = os.path.splitext(arq)[1].lstrip(".").upper()
        self.lbl_titulo.config(text=titulo, fg=TEXTO)
        qtd = "1 arquivo" if n <= 1 else f"{n} arquivos unidos"
        self.lbl_info.config(text=f"{qtd}  ·  {tempo_curto(total)}  ·  {ext}  ·  {'vídeo' if video else 'só áudio'}")
        self.lista.delete(0, "end")
        for v, txt in zip(self.cards, ("—", "—", "—", tempo_curto(total))):
            v.config(text=txt, fg=TEXTO)
        self._ocupar(False, "Arquivo importado. Clique em Analisar silêncios." if n <= 1
                     else f"{n} vídeos unidos. Clique em Analisar silêncios.")
        self.pos, self.v_ini, self.v_dur = 0.0, 0.0, max(total + self._folga_tl(total), 0.001)
        self.zoom_v, self.pan = 1.0, [0.5, 0.5]
        self._img, self._aspecto, self._prev_falhou = None, None, False
        self.lbl_zoom_prev.config(text="100%")
        self._desenhar_monitor()
        self._desenhar_timeline()
        self._pedir_frame()
        pend = getattr(self, "_live_short_pendente", None)
        if pend:                                     # clipe de live: abre o Short logo que carregar
            self._live_short_pendente = None
            self.root.after(500, lambda t=pend: self._live_abrir_short(t))

    def _auto(self, on):
        self.limiar_auto = on
        self.s_limiar.habilitar(not on)
        if not on:
            self._pedir_reanalise()

    def _desligar_auto(self):
        """Clicou no slider do limiar com o modo automático ligado: desliga o automático."""
        self.chave_auto.on = False
        self.chave_auto.desenhar()
        self._auto(False)
        self.set_status("Limiar automático desligado. Arraste o limiar para ajustar.")

    def _pedir_reanalise(self):
        """Depois que o slider para de mexer, refaz a análise com os valores novos."""
        if not self.arquivo or self.silencios is None:
            return
        if self._deb_an:
            self.root.after_cancel(self._deb_an)
        self._deb_an = self.root.after(500, self._reanalisar)

    def _reanalisar(self):
        self._deb_an = None
        if not self.arquivo or self.silencios is None:
            return
        if self.ocupado:
            self._deb_an = self.root.after(500, self._reanalisar)
            return
        self.analisar()

    def analisar(self):
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            messagebox.showinfo("Importe um vídeo", "Escolha um arquivo antes de analisar.")
            return
        self._ocupar(True, "Analisando o áudio, aguarde...")
        args = (self.arquivo, self.total, self.limiar, self.minimo, self.limiar_auto)
        threading.Thread(target=self._t_analisar, args=args, daemon=True).start()

    def _t_analisar(self, arq, total, limiar, minimo, auto):
        try:
            if auto:
                limiar = limiar_automatico(arq)
            sil = detectar_silencios(arq, limiar, minimo, total)
            caminho = None
            if sil:
                pasta = self.pasta_projeto or os.path.dirname(arq)
                nome = self.nome_projeto or os.path.splitext(os.path.basename(arq))[0]
                caminho = os.path.join(pasta, f"{nome}_relatorio_silencios.txt")
                try:
                    with open(caminho, "w", encoding="utf-8") as f:
                        f.write(montar_relatorio(self.nome_projeto or arq, sil, total, limiar, minimo))
                except OSError:
                    caminho = None
            self.q.put(lambda: self._pos_analise(sil, limiar, auto, caminho))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_analise(self, sil, limiar, auto, caminho):
        self._salvar_estado_undo()
        self.silencios, self.sel = sil, None
        if auto:
            self.s_limiar.set(limiar)
            self.lv_limiar.config(text=self.f_limiar(limiar))
        self.lista.delete(0, "end")
        for i, (a, b) in enumerate(sil, 1):
            self.lista.insert("end", f"{i:<3} {tempo_curto(a, 1)}→{tempo_curto(b, 1)} {b - a:.1f}s")
        self._ocupar(False)
        self._recalcular()
        if sil:
            self._aba(2)
            self.set_status(f"{len(sil)} silêncios encontrados.")
        else:
            self.set_status("Nenhum silêncio encontrado com essas configurações.")

    # ------------------------------------------------------------ Webcam Full
    def _merge_intervals(self, intervals):
        if not intervals:
            return []
        s = sorted((float(a), float(b)) for a, b in intervals if b > a + 0.05)
        if not s:
            return []
        out = [list(s[0])]
        for a, b in s[1:]:
            if a <= out[-1][1] + 0.05:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return [(a, b) for a, b in out]

    def _atualizar_lista_full(self):
        try:
            self.lista_full.delete(0, "end")
        except (AttributeError, tk.TclError):
            return
        for i, (a, b) in enumerate(self.webcam_fulls, 1):
            self.lista_full.insert("end", f"{i}. {tempo_curto(a, 1)} → {tempo_curto(b, 1)}  ({b - a:.1f}s)")
        if self.sel_full is not None and 0 <= self.sel_full < len(self.webcam_fulls):
            self.lista_full.selection_set(self.sel_full)
            self.lista_full.see(self.sel_full)

    def _atualizar_lbl_webcam(self):
        try:
            if self._cam_valida():
                self.lbl_webcam_area.config(text="Área da webcam: definida ✓", fg=ACCENT)
            else:
                self.lbl_webcam_area.config(text="Área da webcam: não definida", fg=MUDO)
        except (AttributeError, tk.TclError):
            pass

    def _toggle_webcam_full_trecho(self, idx):
        """Marca ou remove Webcam Full do trecho Resultado nº idx (2º clique)."""
        if idx is None or not (0 <= idx < len(self.trechos)):
            return
        a, b = self.trechos[idx]
        # se já está coberto por um full, remove o(s) que cobrem o meio
        mid = (a + b) / 2.0
        removidos = []
        for i, (fa, fb) in enumerate(self.webcam_fulls):
            if fa <= mid <= fb:
                removidos.append(i)
        if removidos:
            self._salvar_estado_undo()
            for i in reversed(removidos):
                self.webcam_fulls.pop(i)
            self.sel_full = None
            self._atualizar_lista_full()
            self._desenhar_timeline()
            self.set_status(f"Webcam Full removido de {tempo_curto(a, 1)} → {tempo_curto(b, 1)}")
            return
        # marca
        self.sel_trecho = idx
        self.marcar_webcam_full()

    def definir_area_webcam(self):
        if self.ocupado:
            return
        if not self.arquivo or not self.tem_video:
            self.set_status("Importe um vídeo com imagem primeiro.")
            return
        self._parar_play()
        self._prev_ajustar()
        self._cam_para_export = True
        self.modo_webcam = True
        self._cam_ini = None
        try:
            self.barra_cam.pack(fill="x", pady=(8, 0), before=self._tr_player)
            for w in list(self.barra_cam.winfo_children()):
                w.destroy()
            tk.Label(self.barra_cam, text="📷 Arraste na prévia sobre a WEBCAM", bg=PANEL2, fg=DOURADO,
                     font=FONTE_B).pack(side="left", padx=8)
            Botao(self.barra_cam, "Cancelar", self._cam_cancelar_area, "ghost", padx=10, pady=3).pack(
                side="right", padx=4)
            Botao(self.barra_cam, "✓ Confirmar área", self._cam_confirmar_area, "primary", padx=12, pady=3).pack(
                side="right", padx=4)
        except Exception:
            pass
        self.set_status("Arraste na prévia sobre a webcam e confirme.")
        self._desenhar_monitor()

    def _cam_cancelar_area(self):
        self._cam_para_export = False
        self._cam_sair()
        self._montar_barra_cam()
        self._atualizar_lbl_webcam()
        self.set_status("Área da webcam cancelada.")

    def _cam_confirmar_area(self):
        if not self._cam_valida():
            self.set_status("Arraste um retângulo sobre a webcam na prévia.")
            return
        self._cam_para_export = False
        self.modo_webcam = False
        try:
            self.barra_cam.pack_forget()
            self._montar_barra_cam()
        except Exception:
            pass
        self._atualizar_lbl_webcam()
        self._desenhar_monitor()
        self.set_status("Área da webcam salva. Clique 2x no trecho Resultado para marcar Full.")

    def marcar_webcam_full(self):
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro.")
            return
        a = b = None
        if self.sel_trecho is not None and 0 <= self.sel_trecho < len(self.trechos):
            a, b = self.trechos[self.sel_trecho]
        elif self.dest_sel is not None and 0 <= self.dest_sel < len(self.destaques):
            a, b = self.destaques[self.dest_sel][0], self.destaques[self.dest_sel][1]
        if a is None:
            self.set_status("Selecione um trecho na faixa Resultado (após Analisar silêncios) ou um ★.")
            return
        self._salvar_estado_undo()
        self.webcam_fulls.append((a, b))
        self.webcam_fulls = self._merge_intervals(self.webcam_fulls)
        self.sel_full = None
        for i, (fa, fb) in enumerate(self.webcam_fulls):
            if abs(fa - a) < 0.05 and abs(fb - b) < 0.05:
                self.sel_full = i
                break
        self._atualizar_lista_full()
        self._desenhar_timeline()
        self.set_status(f"📹 Full: {tempo_curto(a, 1)} → {tempo_curto(b, 1)} (export normal e Shorts)")

    def limpar_webcam_fulls(self):
        if not self.webcam_fulls:
            self.set_status("Nenhum Webcam Full para limpar.")
            return
        self._salvar_estado_undo()
        n = len(self.webcam_fulls)
        self.webcam_fulls, self.sel_full = [], None
        self._atualizar_lista_full()
        self._desenhar_timeline()
        self.set_status(f"Removidos {n} Webcam Full.")

    def _apagar_full_selecionado(self):
        if self.sel_full is None or not (0 <= self.sel_full < len(self.webcam_fulls)):
            return False
        self._salvar_estado_undo()
        a, b = self.webcam_fulls.pop(self.sel_full)
        self.sel_full = None
        self._atualizar_lista_full()
        self._desenhar_timeline()
        self.set_status(f"Full removido: {tempo_curto(a, 1)} → {tempo_curto(b, 1)}")
        return True

    def _selecionou_full(self, _e=None):
        s = self.lista_full.curselection()
        if not s:
            self.sel_full = None
            self._desenhar_timeline()
            return
        self.sel_full = s[0]
        if 0 <= self.sel_full < len(self.webcam_fulls):
            a, b = self.webcam_fulls[self.sel_full]
            if a < self.v_ini or b > self.v_ini + self.v_dur:
                self.v_ini = (a + b) / 2 - self.v_dur / 2
                self._limitar_vista()
            self._desenhar_timeline()
            self._set_pos(a)

    def _duplo_full(self, _e=None):
        self._selecionou_full()
        if self.sel_full is not None and not self.tocando:
            self.alternar_play()

    # ------------------------------------------------------------ melhores momentos
    def _limpar_destaques(self):
        self._cam_sair()
        self.destaques, self.dest_sel, self.dest_textos = [], None, []
        self.dest_motivos = []
        self.dest_titulos = []
        self._dest_ordem_lista = []
        try:
            self.lista_dest.delete(0, "end")
        except (AttributeError, tk.TclError):
            pass

    def limpar_destaques_ui(self):
        """Botão 'Limpar todos' da aba ★ Top: remove os melhores momentos sem apagar o vídeo."""
        if self.ocupado:
            return
        if not self.destaques:
            self.set_status("Nenhum melhor momento para limpar.")
            return
        n = len(self.destaques)
        self._limpar_destaques()
        self._desenhar_timeline()
        self.set_status(f"{n} melhor(es) momento(s) removido(s). O vídeo continua carregado.")

    def apagar_destaque_selecionado(self):
        """Apaga só o melhor momento selecionado na lista ★ Top."""
        if self.ocupado:
            return
        if self.dest_sel is None or not (0 <= self.dest_sel < len(self.destaques)):
            self.set_status("Selecione um momento na lista ★ Top e clique em Apagar.")
            return
        i = self.dest_sel
        a, b, nota = self.destaques.pop(i)
        if i < len(self.dest_textos):
            self.dest_textos.pop(i)
        if i < len(getattr(self, "dest_motivos", [])):
            self.dest_motivos.pop(i)
        if i < len(getattr(self, "dest_titulos", [])):
            self.dest_titulos.pop(i)
        self.dest_sel = None
        self._preencher_lista_dest()
        self._desenhar_timeline()
        self.set_status(f"Momento removido: {tempo_curto(a, 1)}→{tempo_curto(b, 1)} (★{nota}). "
                        f"Restam {len(self.destaques)}.")

    def recomecar_projeto(self):
        """Zera vídeo, música e melhores momentos para começar de novo."""
        if self.ocupado:
            self.set_status("Aguarde a operação atual terminar (ou clique em Cancelar).")
            return
        tem_algo = bool(self.videos or self.biblioteca_videos or self.musicas
                        or self.biblioteca_musicas or self.destaques or self.arquivo)
        if not tem_algo:
            self.set_status("Projeto já está vazio.")
            return
        if not messagebox.askyesno(
                "Recomeçar projeto",
                "Apagar vídeo, música e melhores momentos da timeline e da biblioteca?\n\n"
                "Isso não apaga os arquivos do disco, só limpa o projeto no app."):
            return
        self._parar_play()
        self._parar_prev_musica()
        self.videos = []
        self.biblioteca_videos = []
        self.video_thumbs.clear()
        self.video_durs.clear()
        self.musicas = []
        self.biblioteca_musicas = []
        self.musica_durs.clear()
        self.sel_midia = {"video": None, "musica": None}
        self._atualizar_lista_videos()
        self._atualizar_thumbs_videos()
        self._atualizar_lista_musicas()
        self._atualizar_thumbs_musicas()
        self._montar_musicas()
        self._limpar_video()
        self.set_status("Projeto reiniciado. Importe um vídeo para começar.")

    def achar_melhores(self):
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            messagebox.showinfo("Importe um vídeo", "Escolha um arquivo antes de procurar os melhores momentos.")
            return
        self._parar_play()
        # se a duração pedida for maior que o vídeo, ajusta automaticamente
        dur = float(self.dest_dur)
        if self.total > 0 and dur > self.total * 0.85:
            dur = max(5.0, self.total * 0.35)
            self.dest_dur = dur
            try:
                self.s_dest_dur.set(dur)
            except Exception:
                pass
        self._ocupar(True, "Procurando os melhores momentos...  ·  clique em Cancelar para parar",
                     cancelavel=True)
        # respeita cortes de silêncio já feitos (só busca dentro do que ficou)
        regioes = list(self.trechos) if self.trechos else None
        args = (self.arquivo, self.total, self.tem_video and self.dest_cena,
                dur, int(self.dest_qtd), self.dest_whisper, regioes, self.dest_cena_completa)
        threading.Thread(target=self._t_destaques, args=args, daemon=True).start()

    def _obter_transcricao_cache(self, arq, msg_status, aceitar_qualquer=False, faixas=None):
        """Transcrição do cache se já existir para este arquivo (com modelo igual ou melhor que o
        escolhido E no mesmo idioma), evitando rodar o Whisper 2x. Com `aceitar_qualquer`
        (usado só para ranquear melhores momentos) qualquer transcrição em cache serve.
        `faixas` [(ini, fim)]: só transcreve essas partes do vídeo (bem mais rápido). O que já
        foi transcrito antes é reaproveitado e só o que falta é feito."""
        modelo = MODELOS_WHISPER[self.modelo_whisper][1]
        idioma = getattr(self, "idioma_whisper", IDIOMA_WHISPER_PADRAO)
        nomes = [m[1] for m in MODELOS_WHISPER]
        cobertura = self._whisper_cobertura.get(arq)       # None = arquivo inteiro
        valido = False
        if arq in self._whisper_cache:
            feito = self._whisper_modelos.get(arq, "base")
            # projetos antigos não guardavam o idioma: lá o Whisper tinha adivinhado (None)
            idioma_feito = self._whisper_idiomas.get(arq)
            valido = aceitar_qualquer or (feito in nomes and nomes.index(feito) >= nomes.index(modelo)
                                          and idioma_feito == idioma)
        if faixas:
            precisa = unir_faixas(faixas, WHISPER_FOLGA, WHISPER_JUNTAR_GAP)
        else:
            precisa = None                                   # arquivo inteiro
        if valido:
            if cobertura is None:
                return self._whisper_cache[arq]
            if precisa is not None:
                faltam = subtrair_faixas(precisa, cobertura)
                if not faltam:
                    return self._whisper_cache[arq]
            else:
                faltam = None
        else:
            cobertura, faltam = [], precisa
        ultimo = [-1]

        def prog(f):
            p = int(f * 100)
            if p != ultimo[0]:
                ultimo[0] = p
                self.q.put(lambda p=p: self.set_status(f"{msg_status}  {p}%"))

        self.q.put(lambda: self.set_status(msg_status))
        try:
            novos = transcrever(arq, modelo, idioma, faltam, progresso=prog,
                                cancelado=self._cancel_event.is_set) or []
        except TranscricaoCancelada:
            return self._whisper_cache.get(arq) if valido else []
        if _WHISPER_GPU is False and nvenc_disponivel("h264") and not getattr(self, "_avisou_wh_gpu", False):
            self._avisou_wh_gpu = True
            self.q.put(self._oferecer_gpu_whisper)
        base = list(self._whisper_cache[arq]) if valido else []
        segs = sorted(base + novos, key=lambda x: x[0])
        if segs or valido:
            self._whisper_cache[arq] = segs
            self._whisper_modelos[arq] = modelo
            self._whisper_idiomas[arq] = idioma
            if faltam is None:
                self._whisper_cobertura.pop(arq, None)       # agora é o arquivo inteiro
            else:
                self._whisper_cobertura[arq] = unir_faixas(list(cobertura) + list(faltam))
        return segs

    def _t_destaques(self, arq, total, usar_cena, dur, qtd, usar_txt=False, regioes=None, cena_completa=False):
        try:
            if self._cancel_event.is_set():
                self.q.put(lambda: self._pos_destaques_cancelado())
                return
            # a análise de volume/cenas é a parte lenta: guarda por arquivo, assim mudar a
            # duração/quantidade e procurar de novo é instantâneo
            cache = getattr(self, "_cache_dest", None)
            if cache is None:
                cache = self._cache_dest = {}
            try:
                chave = (arq, os.path.getmtime(arq), os.path.getsize(arq))
            except OSError:
                chave = None
            ent = cache.get(chave) if chave else None
            if ent is None:
                ent = {}
                if chave:
                    cache.clear()          # guarda só o arquivo atual (poupa memória)
                    cache[chave] = ent
            # cenas (vídeo) e volume (áudio) são independentes: rodam ao mesmo tempo
            th_cenas = None
            kc = "cenas_c" if cena_completa else "cenas_r"     # cache separado por modo
            if usar_cena and ent.get(kc) is None:
                def _calc_cenas():
                    try:
                        ent[kc] = mudancas_de_cena(arq, completo=cena_completa)
                    except Exception:
                        ent[kc] = []
                th_cenas = threading.Thread(target=_calc_cenas, daemon=True)
                th_cenas.start()
            db = ent.get("db")
            if db is None:
                self.q.put(lambda: self.set_status(
                    "Analisando volume e cenas...  ·  clique em Cancelar para parar"))
                db = ent["db"] = energia_por_passo(arq)
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_destaques_cancelado())
                    return
            cenas = []
            if usar_cena:
                if th_cenas is not None:
                    th_cenas.join()
                cenas = ent.get(kc)
                if cenas is None:
                    cenas = ent[kc] = mudancas_de_cena(arq, completo=cena_completa)
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_destaques_cancelado())
                    return
            segs = None
            if usar_txt:
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_destaques_cancelado())
                    return
                try:
                    segs = self._obter_transcricao_cache(
                        arq, "Transcrevendo a fala (na 1ª vez baixa o modelo, pode demorar)...  ·  Cancelar para parar",
                        aceitar_qualquer=True, faixas=regioes
                    ) or None
                except ImportError:
                    self.q.put(lambda: self._aviso(
                        "A transcrição não está instalada. Desligue e ligue a chave \"Usar transcrição\" para instalar.\n\n"
                        "Vou continuar só com áudio e cenas."))
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_destaques_cancelado())
                    return
            self.q.put(lambda: self.set_status("Ranqueando os melhores trechos..."))
            motivos = []
            res = achar_destaques(db, cenas, total, PASSO_ENERGIA, dur, qtd, segs,
                                  regioes=regioes, motivos=motivos)
            if self._cancel_event.is_set():
                self.q.put(lambda: self._pos_destaques_cancelado())
                return
            textos = [texto_do_trecho(segs, a, b) for a, b, _ in res]
            self.q.put(lambda: self._pos_destaques(res, textos, motivos))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_destaques_cancelado(self):
        self._ocupar(False)
        self.set_status("Busca dos melhores momentos cancelada.")

    def _preencher_lista_dest(self):
        res = self.destaques
        self.lista_dest.delete(0, "end")
        # ordena a lista por nota (maior primeiro) para achar o "top" rápido; índice interno
        # permanece o da timeline (ordem temporal em self.destaques)
        ordem_nota = sorted(range(len(res)), key=lambda i: -res[i][2])
        self._dest_ordem_lista = ordem_nota  # mapeia linha da listbox -> índice em self.destaques
        for rank, i in enumerate(ordem_nota, 1):
            a, b, nota = res[i]
            trecho = ((self.dest_textos[i] if i < len(self.dest_textos) else "") or "").strip()
            dm = self.dest_motivos[i] if i < len(getattr(self, "dest_motivos", [])) else []
            mot = dm[:1]      # só o motivo principal na lista (cabe melhor)
            tag = f" [{mot[0]}]" if mot else ""
            if trecho:
                trecho = trecho if len(trecho) <= 42 else trecho[:40].rstrip() + "…"
                linha = f"#{rank} ★{nota:3d}  {tempo_curto(a, 1)}→{tempo_curto(b, 1)}{tag}  {trecho}"
            else:
                linha = f"#{rank} ★{nota:3d}  {tempo_curto(a, 1)}→{tempo_curto(b, 1)}  ({b - a:.0f}s){tag}"
            self.lista_dest.insert("end", linha)
        if self.dest_sel is not None and self.dest_sel in ordem_nota:
            self.lista_dest.selection_set(ordem_nota.index(self.dest_sel))

    def _pos_destaques(self, res, textos=None, motivos=None):
        self._salvar_estado_undo()
        self.destaques, self.dest_sel = res, None
        self.dest_textos = textos or [""] * len(res)
        self.dest_motivos = list(motivos) if motivos and len(motivos) == len(res) else [[] for _ in res]
        # mantém títulos já escritos se a quantidade de momentos não mudou; senão reinicia
        if len(getattr(self, "dest_titulos", []) or []) != len(res):
            self.dest_titulos = [""] * len(res)
        else:
            self.dest_titulos = list(self.dest_titulos)
        self._preencher_lista_dest()
        self._ocupar(False)
        self._desenhar_timeline()
        if res:
            self._aba(3)
            media = sum(n for _, _, n in res) / len(res)
            self.set_status(
                f"{len(res)} melhores momentos (média ★{media:.0f}). "
                "Clique na lista para ir até o trecho · 'Manter só os melhores' corta o resto."
                + (f"  Você pediu {int(self.dest_qtd)}, mas o vídeo só tem {len(res)} trechos separados "
                   "com força suficiente: diminua a duração de cada um ou ligue a transcrição para achar mais."
                   if len(res) < int(self.dest_qtd) else ""))
        else:
            self.set_status(
                "Nenhum momento forte o bastante. Tente diminuir a duração, aumentar a quantidade "
                "ou ligar a transcrição.")

    def _selecionou_dest(self, _e):
        s = self.lista_dest.curselection()
        if not s:
            self.dest_sel = None
            self._desenhar_timeline()
            return
        linha = s[0]
        ordem = getattr(self, "_dest_ordem_lista", None)
        if ordem and 0 <= linha < len(ordem):
            self.dest_sel = ordem[linha]
        else:
            self.dest_sel = linha if linha < len(self.destaques) else None
        if self.dest_sel is not None and self.dest_sel < len(self.destaques):
            a, b, nota = self.destaques[self.dest_sel]
            if a < self.v_ini or b > self.v_ini + self.v_dur:
                self.v_ini = (a + b) / 2 - self.v_dur / 2
                self._limitar_vista()
            self._desenhar_timeline()
            self._set_pos(a)
            txt = self.dest_textos[self.dest_sel] if self.dest_sel < len(self.dest_textos) else ""
            mots = getattr(self, "dest_motivos", [])
            mot = mots[self.dest_sel] if self.dest_sel < len(mots) else []
            porque = f" · por quê: {', '.join(mot)}" if mot else ""
            if txt:
                self.set_status(f"★{nota} ({tempo_curto(a, 1)}→{tempo_curto(b, 1)}){porque}: “{txt}”")
            else:
                self.set_status(f"★{nota} · {tempo_curto(a, 1)} → {tempo_curto(b, 1)} ({b - a:.0f}s){porque}")
        else:
            self._desenhar_timeline()

    def _duplo_dest(self, _e=None):
        self._selecionou_dest(None)
        if self.dest_sel is not None and not self.tocando:
            self.alternar_play()

    def manter_destaques(self):
        """Deixa na timeline só os melhores momentos (respeitando cortes de silêncio já feitos)."""
        if self.ocupado:
            return
        if not self.destaques:
            self.set_status("Clique em '★ Achar melhores momentos' primeiro.")
            return
        base = list(self.trechos) if self.trechos else None
        novos = []
        for a, b, _ in self.destaques:
            if base is None:
                novos.append((a, b))
                continue
            for ta, tb in base:
                lo, hi = max(a, ta), min(b, tb)
                if hi - lo > 0.1:
                    novos.append((lo, hi))
        if not novos:
            self._aviso("Os melhores momentos caíram todos em partes já removidas.")
            return
        self._parar_play()
        self._salvar_estado_undo()
        juntos = []
        for a, b in sorted(novos):
            if juntos and a - juntos[-1][1] < 0.25:      # encosta no anterior: vira um só
                juntos[-1] = (juntos[-1][0], max(juntos[-1][1], b))
            else:
                juntos.append((a, b))
        self.trechos = juntos
        self.n_cortes = len(self.trechos)
        self.sel_trecho = None
        if self.silencios is None:
            self.silencios = []
        self._atualizar_apos_corte_manual()
        self._desenhar_timeline()
        novo = sum(b - a for a, b in self.trechos)
        self.set_status(f"Ficaram {len(self.trechos)} trechos ({tempo_curto(novo)}). "
                        "Exporte, ou clique em Analisar silêncios para voltar ao vídeo inteiro.")

    def _ligou_whisper(self, on):
        self.dest_whisper = on
        if not on or whisper_instalado():
            return
        if self.ocupado:
            self._desligar_whisper()
            return
        if not messagebox.askyesno(
                "Instalar transcrição",
                "A transcrição usa o pacote 'faster-whisper', que ainda não está instalado.\n\n"
                "Instalar agora? (precisa de internet; leva alguns minutos e uns 200 MB)"):
            self._desligar_whisper()
            return
        self._ocupar(True, "Instalando faster-whisper... (pode demorar alguns minutos)")
        threading.Thread(target=self._t_instalar_whisper, daemon=True).start()

    def _desligar_whisper(self):
        self.dest_whisper = False
        self.chave_whisper.on = False
        self.chave_whisper.desenhar()

    def _t_instalar_whisper(self):
        try:
            ok, erro = instalar_pacote("faster-whisper")
            self.q.put(lambda: self._pos_instalar_whisper(ok, erro))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_instalar_whisper(self, ok, erro):
        self._ocupar(False)
        if ok and whisper_instalado():
            self.set_status("Transcrição instalada! Agora clique em '★ Achar melhores momentos'.")
            return
        self._desligar_whisper()
        self.set_status("Não consegui instalar a transcrição.")
        if ok:
            erro = "Instalou, mas o Python não encontrou o pacote. Feche e abra o app de novo."
        messagebox.showerror("Falha ao instalar", erro or "O pip falhou.")

    def _transcrever_para_titulos(self, destaques_ord):
        """Roda na thread da janela de títulos: lê (offline) o áudio de cada Short e devolve o texto falado."""
        if not self.arquivo:
            return []
        self._cancel_event.clear()
        faixas = [(a, b) for a, b, _ in destaques_ord]
        segs = self._obter_transcricao_cache(
            self.arquivo, "Lendo o áudio dos Shorts (offline)...", aceitar_qualquer=True, faixas=faixas) or []
        return [texto_do_trecho(segs, a, b, limite=400) for a, b, _ in destaques_ord]

    # ------------------------------------------------------------ Shorts
    def exportar_shorts(self):
        """Passo 1: pergunta se quer juntar tudo ou separar → títulos → seleção da webcam."""
        if self.ocupado:
            return
        if not self.destaques:
            self.set_status("Clique em '★ Achar melhores momentos' primeiro.")
            return
        if not self.tem_video:
            self._aviso("O arquivo não tem vídeo.")
            return
        resp = messagebox.askyesnocancel(
            "Modo de Exportação de Shorts",
            "Como deseja exportar os melhores momentos?\n\n"
            "• Sim: Juntar todos os momentos em UM ÚNICO vídeo.\n"
            "• Não: Exportar cada momento em um SHORT SEPARADO.\n"
            "• Cancelar: Voltar."
        )
        if resp is None:
            return
        self.shorts_modo_unico = resp
        self.short_manual = None      # fluxo dos melhores momentos: ignora o Short manual

        # Janela de títulos (logo após escolher o modo)
        destaques_ord = sorted(self.destaques)
        titulos_map = {}
        for i, (a, b, _) in enumerate(self.destaques):
            t = (self.dest_titulos[i] if i < len(self.dest_titulos) else "") or ""
            titulos_map[(round(a, 3), round(b, 3))] = t
        titulos_ord = [titulos_map.get((round(a, 3), round(b, 3)), "") for a, b, _ in destaques_ord]
        textos_ord, motivos_ord = [], []
        for a, b, _ in destaques_ord:
            txt, mot = "", []
            for i, (xa, xb, _) in enumerate(self.destaques):
                if abs(xa - a) < 0.02 and abs(xb - b) < 0.02:
                    txt = self.dest_textos[i] if i < len(self.dest_textos) else ""
                    dm = getattr(self, "dest_motivos", []) or []
                    mot = dm[i] if i < len(dm) else []
                    break
            textos_ord.append(txt)
            motivos_ord.append(mot)
        dlg = DialogoTitulosShorts(self.root, destaques_ord, titulos_ord, textos_ord, motivos_ord,
                                   transcrever=self._transcrever_para_titulos)
        if dlg.resultado is None:
            return  # cancelou
        self._titulo_salvar_undo()
        self.dest_titulos_export = list(dlg.resultado)
        for i, (a, b, _) in enumerate(destaques_ord):
            for j, (xa, xb, _) in enumerate(self.destaques):
                if abs(xa - a) < 0.02 and abs(xb - b) < 0.02:
                    while len(self.dest_titulos) <= j:
                        self.dest_titulos.append("")
                    self.dest_titulos[j] = dlg.resultado[i]
                    break

        self._parar_play()
        self._prev_ajustar()  # zoom 100% para o retângulo bater certinho com a imagem
        self.modo_webcam, self.webcam_n, self._cam_ini = True, None, None
        self.barra_cam.pack(fill="x", pady=(8, 0), before=self._tr_player)
        self.titulo_prev_idx = 0
        self._titulo_carregar_campo()
        self.prev_caixa_titulo = False
        self._mostrar_previa_shorts()      # só a prévia; as janelas de estilo abrem sob demanda
        modo_txt = "juntos em 1 vídeo" if resp else "separados (1 por momento)"
        self.set_status(f"Shorts ({modo_txt}): arraste sobre a webcam e clique em '✓ Exportar Shorts' "
                        "(ou 'Sem webcam'). Esc cancela.")
        self._desenhar_monitor()
        self._pedir_p916()

    def _area_imagem_prev(self):
        """(esquerda, topo, largura, altura) da imagem na prévia com zoom 100%."""
        CW, CH, _sw, _sh, cw, ch = self._dims_prev(1.0)
        return (CW - cw) / 2, (CH - ch) / 2, cw, ch

    def _cam_uv(self, e):
        x0, y0, w, h = self._area_imagem_prev()
        return (min(max((e.x - x0) / max(w, 1), 0.0), 1.0),
                min(max((e.y - y0) / max(h, 1), 0.0), 1.0))

    def _caixa_preview_916(self, c=None):
        """Retorna (px0, py0, pw, ph) do preview vertical 9:16.
        Se a janela flutuante estiver aberta, usa ela (centralizado, quase tela cheia).
        Senão, desenha no canto direito do monitor principal."""
        if c is None:
            c = self._canvas_previa_ativo()
        W, H = max(c.winfo_width(), 16), max(c.winfo_height(), 16)
        # janela flutuante dedicada → ocupa quase toda a área (mantém 9:16)
        is_float = (c is getattr(self, "canvas_previa_shorts", None))
        if is_float:
            # margem pequena nas bordas
            margem = 8
            ph = max(H - 2 * margem, 120)
            pw = max(int(ph * 9 / 16), 70)
            if pw > W - 2 * margem:
                pw = max(W - 2 * margem, 70)
                ph = max(int(pw * 16 / 9), 120)
            px0 = (W - pw) / 2
            py0 = (H - ph) / 2
            return px0, py0, pw, ph
        # monitor principal: canto direito
        ph = max(int(H * 0.78), 140)
        pw = max(int(ph * 9 / 16), 80)
        px0 = W - pw - 16
        py0 = (H - ph) / 2
        return px0, py0, pw, ph

    def _cam_valida(self):
        n = self.webcam_n
        return bool(n) and (n[2] - n[0]) >= 0.03 and (n[3] - n[1]) >= 0.03

    def _cam_frac_altura(self):
        """Altura do bloco da webcam no Short, como fração de 1920 (igual ao export)."""
        n = self.webcam_n
        _x0, _y0, w, h = self._area_imagem_prev()
        vw, vh = self._dims_video()
        cw = max(int((n[2] - n[0]) * vw), 16)
        ch = max(int((n[3] - n[1]) * vh), 16)
        return cam_layout(cw, ch)[2] / 1920

    def _cam_topo_frac(self):
        if not self._cam_valida():
            return 0.0
        return min(max(self.shorts_webcam_y, 0.0), 1.0 - self._cam_frac_altura())

    def _dims_video(self):
        if not self._wh_cache or self._wh_cache[0] != self.arquivo:
            w, h, _fps = info_video(self.arquivo)
            self._wh_cache = (self.arquivo, w, h)
        return self._wh_cache[1], self._wh_cache[2]

    def _webcam_px(self):
        """Retângulo da webcam em pixels do vídeo (x, y, largura, altura) ou None."""
        if not self._cam_valida():
            return None
        n = self.webcam_n
        w, h = self._dims_video()
        x, y = int(n[0] * w) // 2 * 2, int(n[1] * h) // 2 * 2
        cw = max(int((n[2] - n[0]) * w) // 2 * 2, 16)
        ch = max(int((n[3] - n[1]) * h) // 2 * 2, 16)
        return (x, y, min(cw, w - x), min(ch, h - y))

    # ---- prévia 9:16 com o quadro real
    def _pedir_p916(self):
        if not (self.modo_webcam and self.arquivo and self.tem_video):
            return
        c = self._canvas_previa_ativo()
        _px0, _py0, pw, ph = self._caixa_preview_916(c)
        pw, ph = max(int(pw), 80), max(int(ph), 140)
        try:
            cam = self._webcam_px()
        except Exception:
            log.warning("Falha ao calcular a webcam para a prévia", exc_info=True)
            return
        self._p916_tok += 1
        threading.Thread(target=self._t_p916, args=(self._p916_tok, self.arquivo, self.pos, cam, pw, ph,
                                                    self.shorts_tela),
                         daemon=True).start()

    def _t_p916(self, tok, arq, t, cam, pw, ph, completo=False):
        try:
            jogo, camp, hw = p916_png(arq, t, cam, pw, ph, completo)
        except Exception:
            log.warning("Falha ao gerar a prévia 9:16", exc_info=True)
            return
        self.q.put(lambda: self._p916_pronto(tok, jogo, camp, hw, cam, pw, ph))

    def _p916_pronto(self, tok, jogo, camp, hw, cam, pw, ph):
        if tok != self._p916_tok or not self.modo_webcam:
            return
        try:
            gi = tk.PhotoImage(data=base64.b64encode(jogo).decode("ascii"))
            ci = tk.PhotoImage(data=base64.b64encode(camp).decode("ascii")) if camp else None
        except tk.TclError:
            log.warning("Tk não leu a imagem da prévia 9:16", exc_info=True)
            return
        self._p916 = {"game": gi, "cam": ci, "hw": hw, "cam_px": cam, "pw": pw, "ph": ph,
                      "comp": None, "comp_topo": None}
        self._desenhar_monitor()
        self._desenhar_previa_shorts_flutuante()

    def _p916_valido(self):
        d = self._p916
        if not d:
            return None
        c = self._canvas_previa_ativo()
        _px0, _py0, pw, ph = self._caixa_preview_916(c)
        if d["pw"] != int(pw) or d["ph"] != int(ph):
            return None
        try:
            return d if d["cam_px"] == self._webcam_px() else None
        except Exception:
            return None

    def _p916_compor(self, d):
        """Monta a imagem do Short: gameplay dividido em volta da webcam, na posição escolhida."""
        game, cam = d["game"], d["cam"]
        if not cam:
            return game
        pw = min(d["pw"], game.width(), cam.width())
        ph, hw = d["ph"], d["hw"]
        hg = game.height()
        topo = int(round(min(max(self.shorts_webcam_y, 0.0), 1.0) * ph))
        topo = max(0, min(topo, hg))
        if d["comp"] is not None and d["comp_topo"] == topo:
            return d["comp"]
        comp = tk.PhotoImage(width=pw, height=hg + hw)

        def copiar(src, x2, y1, y2, dy):
            if y2 > y1:
                self.root.tk.call(comp.name, "copy", src.name, "-from", 0, y1, x2, y2, "-to", 0, dy)

        copiar(game, pw, 0, topo, 0)
        copiar(cam, pw, 0, min(hw, cam.height()), topo)
        copiar(game, pw, topo, hg, topo + hw)
        d["comp"], d["comp_topo"] = comp, topo
        return comp

    # ---- legenda: tamanho de fonte na prévia e área de clique
    def _px_fonte_prev(self, ph):
        return max(8, int(round(self.estilo_legenda["tamanho"] * ph / 1920)))

    def _titulo_texto_prev(self):
        """Título do Short na prévia (com tags de cor). Vazio → texto-exemplo."""
        lista = self._titulos_lista()
        t = str(lista[self._titulo_idx()] or "").strip()
        if not t:
            t = "SEU [dourado]TÍTULO[/] AQUI"
        return t

    def _titulo_bloco_prev(self, texto, ph):
        """(linhas_planas, px_fonte, folga_vertical, altura_total, forma|None, linhas_segs).
        linhas_segs: lista de lista de (trecho, cor_hex) por linha."""
        et = self.estilo_titulo
        tam = tam_titulo_ass(et)
        s = ph / 1920.0
        px = max(8, int(round(tam * s)))
        partes = parse_titulo_colorido(texto)
        if et.get("maiusculas"):
            partes = [(t.upper(), c) for t, c in partes]
        linhas, _ass, linhas_segs = _titulo_ass_linhas(
            partes, tam, et.get("cor_texto") or "#FFFFFF")
        if et.get("caixa"):
            larg = self._medir_titulo_linhas(linhas, fonte_titulo_ass(et), tam)
            g = titulo_caixa(larg, len(linhas), tam, et)
            return linhas, px, g["pad_y"] * s, g["h"] * s, g, linhas_segs
        return linhas, px, 0.0, float(px * len(linhas)), None, linhas_segs

    def _fonte_titulo_prev(self, familia, px):
        """Fonte do Tk com a mesma altura de linha do ASS (Tk usa o corpo; o ASS usa a altura da linha)."""
        f = tkfont.Font(family=familia, size=-px, weight="bold")
        ls = f.metrics("linespace")
        if ls > px + 1:
            f = tkfont.Font(family=familia, size=-max(int(px * px / ls), 4), weight="bold")
        return f

    def _forma_prev(self, c, x1, y1, x2, y2, r, cor, opac, cor_borda=None, esp=0):
        """Desenha a forma (retângulo ou cantos arredondados) na prévia; opacidade por trama (stipple).
        Com `esp` > 0 o contorno fica por DENTRO da forma, como no vídeo exportado."""
        kw = {"fill": cor, "outline": ""}
        esp = min(float(esp), (x2 - x1) / 2 - 1, (y2 - y1) / 2 - 1)
        if esp >= 1:
            kw["outline"], kw["width"] = (cor_borda or "#FFFFFF"), int(round(esp))
            m = esp / 2.0
            x1, y1, x2, y2, r = x1 + m, y1 + m, x2 - m, y2 - m, max(r - m, 0)
        stip = "" if opac >= 90 else ("gray75" if opac >= 65 else ("gray50" if opac >= 40 else "gray25"))
        if stip:
            kw["stipple"] = stip
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        if r < 1.5:
            c.create_rectangle(x1, y1, x2, y2, **kw)
            return
        pts = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
               x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
               x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
        c.create_polygon(pts, smooth=True, **kw)

    def _canvas_do_evento(self, e):
        """Canvas que gerou o evento (prévia flutuante ou monitor)."""
        w = getattr(e, "widget", None)
        if w is getattr(self, "canvas_previa_shorts", None):
            return w
        return self.mon

    def _titulo_caixa_visivel(self):
        """O título só aparece na prévia se o usuário adicionou a caixa (botão 🏷 Título)
        ou se já existe um título escrito (que vai ser exportado)."""
        if getattr(self, "prev_caixa_titulo", False):
            return True
        try:
            return bool(str(self._titulos_lista()[self._titulo_idx()] or "").strip())
        except (IndexError, TypeError, AttributeError):
            return False

    def _btn_caixa_titulo(self):
        if not self._titulo_caixa_visivel():
            self.prev_caixa_titulo = True
            self._redesenhar_previas()
            self.set_status("Caixa do título adicionada na prévia: arraste para posicionar. "
                            "Clique em 🏷 Título de novo (ou duplo clique na caixa) para editar numa janela. "
                            "O texto de exemplo não é exportado.")
            return
        self._titulo_editar_previa()

    def _sync_btn_sem_legenda(self):
        b = getattr(self, "btn_sem_legenda", None)
        if b is None:
            return
        try:
            sem = not self.shorts_legenda
            b.config(text="✓ Sem legenda" if sem else "🚫 Sem legenda",
                     bg=ACCENT if sem else PANEL2, fg="#001417" if sem else TEXTO)
            b._bg, b._fg = (ACCENT, "#001417") if sem else (PANEL2, TEXTO)
        except (tk.TclError, AttributeError):
            pass

    def _btn_sem_legenda(self):
        """Liga/desliga 'sem legenda' no Short (tira a caixa da prévia e a legenda da exportação)."""
        if self.shorts_legenda:
            self._ligou_legenda_shorts(False)
            self.set_status("Short sem legenda: nenhuma legenda será gravada no vídeo. "
                            "Clique de novo para voltar a usar legenda.")
        else:
            self._ligou_legenda_shorts(True)
        self._redesenhar_previas()

    def _btn_caixa_legenda(self):
        if not self.shorts_legenda:
            self._ligou_legenda_shorts(True)      # liga a legenda: a caixa aparece na prévia
            self._redesenhar_previas()
            if self.shorts_legenda:
                self.set_status("Caixa da legenda adicionada na prévia: arraste ↕ para posicionar. "
                                "Clique em 💬 Legenda de novo (ou duplo clique nela) para editar numa janela.")
            return
        self._mostrar_estilo("legenda")

    def _btn_caixa_webcam(self):
        if not self._cam_valida():
            self.set_status("Para adicionar a caixa da webcam na prévia, arraste sobre a webcam no vídeo.")
            return
        self._mostrar_estilo("webcam")

    def _titulo_hit(self, e):
        if not self._titulo_caixa_visivel():
            return False
        texto = self._titulo_texto_prev()
        if not texto:
            return False
        _px0, py0, _pw, ph = self._caixa_preview_916(self._canvas_do_evento(e))
        _l, _px, _pad, alt, _g, _segs = self._titulo_bloco_prev(texto, ph)
        ty = py0 + ph * self.shorts_titulo_y
        return ty - 6 <= e.y <= ty + alt + 6

    def _titulo_clamp(self, v, ph):
        texto = self._titulo_texto_prev()
        _l, _px, _pad, alt, _g, _segs = self._titulo_bloco_prev(texto or "x", ph)
        return min(max(v, 0.0), max(0.0, 1.0 - alt / max(ph, 1)))

    def _legenda_hit(self, e):
        _px0, py0, _pw, ph = self._caixa_preview_916(self._canvas_do_evento(e))
        ly = py0 + ph * self.shorts_legenda_y
        return ly - self._px_fonte_prev(ph) * 1.4 <= e.y <= ly + 8

    def _redesenhar_previas(self):
        self._desenhar_monitor()
        self._desenhar_previa_shorts_flutuante()

    def _cam_press(self, e):
        cv = self._canvas_do_evento(e)
        px0, py0, pw, ph = self._caixa_preview_916(cv)
        self._drag_legenda_cam = False
        self._drag_webcam_cam = False
        self._drag_titulo_cam = False
        self._drag_img = None
        # na janela flutuante só arrasta legenda/título/posição da webcam do Short
        so_previa = (cv is getattr(self, "canvas_previa_shorts", None))
        if px0 <= e.x <= px0 + pw and py0 <= e.y <= py0 + ph:
            k_img = self._img_hit(e.x, e.y, px0, py0, pw, ph)
            if k_img is not None:
                im = SHORTS_IMAGENS[k_img]
                self.img_sel = k_img
                self._drag_img = (k_img, (e.x - px0) / max(pw, 1) - im["x"], (e.y - py0) / max(ph, 1) - im["y"])
                self._redesenhar_previas()
                return
            if self._titulo_hit(e):
                self._titulo_salvar_undo()
                self._drag_titulo_cam = True
                self._drag_titulo_dy = (e.y - py0) / max(ph, 1) - self.shorts_titulo_y
                self._redesenhar_previas()
                return
            if self.shorts_legenda and self._legenda_hit(e):
                self._drag_legenda_cam = True
                self._drag_legenda_dy = (e.y - py0) / max(ph, 1) - self.shorts_legenda_y
            elif self._cam_valida():
                topo = self._cam_topo_frac()
                fr = self._cam_frac_altura()
                if py0 + ph * topo <= e.y <= py0 + ph * (topo + fr):
                    self._drag_webcam_cam = True
                    self._drag_webcam_dy = (e.y - py0) / max(ph, 1) - topo
            if not self._drag_webcam_cam and not self._drag_legenda_cam and self.shorts_legenda:
                self._drag_legenda_cam = True
                self._drag_legenda_dy = 0.0
            if self._drag_legenda_cam:
                v = (e.y - py0) / max(ph, 1) - self._drag_legenda_dy
                self.shorts_legenda_y = min(max(v, 0.15), 0.92)
            if self._drag_legenda_cam or self._drag_webcam_cam:
                self._redesenhar_previas()
                return
            if so_previa:
                return
        if so_previa:
            return  # na flutuante não seleciona área da webcam do vídeo
        self._cam_ini = self._cam_uv(e)
        self.webcam_n = None
        self._desenhar_monitor()

    def _cam_move(self, e):
        cv = self._canvas_do_evento(e)
        if getattr(self, "_drag_img", None):
            k, dx, dy = self._drag_img
            if k < len(SHORTS_IMAGENS):
                px0, py0, pw, ph = self._caixa_preview_916(cv)
                im = SHORTS_IMAGENS[k]
                im["x"] = (e.x - px0) / max(pw, 1) - dx
                im["y"] = (e.y - py0) / max(ph, 1) - dy
                self._img_clamp(im)
                self._redesenhar_previas()
            return
        if self._drag_titulo_cam:
            _px0, py0, _pw, ph = self._caixa_preview_916(cv)
            v = (e.y - py0) / max(ph, 1) - self._drag_titulo_dy
            self.shorts_titulo_y = self._titulo_clamp(v, ph)
            self._redesenhar_previas()
            return
        if self._drag_legenda_cam:
            _px0, py0, _pw, ph = self._caixa_preview_916(cv)
            v = (e.y - py0) / max(ph, 1) - self._drag_legenda_dy
            self.shorts_legenda_y = min(max(v, 0.15), 0.92)
            self._redesenhar_previas()
            return
        if self._drag_webcam_cam and self._cam_valida():
            _px0, py0, _pw, ph = self._caixa_preview_916(cv)
            v = (e.y - py0) / max(ph, 1) - self._drag_webcam_dy
            self.shorts_webcam_y = min(max(v, 0.0), 1.0 - self._cam_frac_altura())
            self._redesenhar_previas()
            return
        if not self._cam_ini:
            return
        u, v = self._cam_uv(e)
        u0, v0 = self._cam_ini
        self.webcam_n = [min(u0, u), min(v0, v), max(u0, u), max(v0, v)]
        self._desenhar_monitor()

    def _cam_soltar(self, _e):
        desenhava = self._cam_ini is not None
        self._cam_ini = None
        self._drag_legenda_cam = self._drag_webcam_cam = self._drag_titulo_cam = False
        self._drag_img = None
        if desenhava:
            self._pedir_p916()   # webcam nova -> gera o quadro real do Short
        if self.tocando and self.modo_webcam:
            self._reagendar_play()   # refaz o play com a webcam/posição novas

    def _desenhar_legenda_prev(self, c, px0, py0, pw, ph):
        """Legenda de exemplo no estilo escolhido (fonte, tamanho, cores e contorno)."""
        est = self.estilo_legenda
        px = self._px_fonte_prev(ph)
        fonte = tkfont.Font(family=est["fonte"], size=-px, weight="bold")
        palavras = ["ISSO", "VAI", "BOMBAR"] if est["maiusculas"] else ["Isso", "vai", "bombar"]
        esp = fonte.measure(" ")
        larg = [fonte.measure(w) for w in palavras]
        total = sum(larg) + esp * (len(palavras) - 1)
        x = px0 + pw / 2 - total / 2
        ly = py0 + ph * self.shorts_legenda_y
        o = int(round(est["contorno"] * ph / 1920))
        for i, w in enumerate(palavras):
            cor = est["cor_destaque"] if i == 1 else est["cor_texto"]
            if o > 0:
                for dx, dy in ((-o, -o), (o, -o), (-o, o), (o, o), (-o, 0), (o, 0), (0, -o), (0, o)):
                    c.create_text(x + dx, ly + dy, anchor="sw", text=w, font=fonte,
                                  fill=est.get("cor_contorno") or "#000000")
            c.create_text(x, ly, anchor="sw", text=w, font=fonte, fill=cor)
            x += larg[i] + esp
        c.create_text(px0 + pw - 6, ly - px / 2, text="↕", fill=DOURADO, font=FONTE_B)

    def _desenhar_titulo_prev(self, c, px0, py0, pw, ph):
        """Título do Short na prévia (arrastável ↕; cores por palavra com tags [dourado]…)."""
        if not self._titulo_caixa_visivel():
            return
        texto = self._titulo_texto_prev()
        if not texto:
            return
        est = self.estilo_titulo
        linhas, px, pad, alt, g, linhas_segs = self._titulo_bloco_prev(texto, ph)
        fonte = self._fonte_titulo_prev(est["fonte"], px)
        o = int(round(int(est["contorno"]) * ph / 1920))
        ty = py0 + ph * self.shorts_titulo_y
        cx = px0 + pw / 2
        cor_o = est.get("cor_contorno") or "#000000"
        cor_pad = est.get("cor_texto") or "#FFFFFF"
        if g:       # forma geométrica atrás do texto
            s = ph / 1920.0
            xa = px0 + g["x0"] * s
            self._forma_prev(c, xa, ty, xa + g["w"] * s, ty + alt, g["raio"] * s,
                             est.get("cor_caixa") or "#E62117", int(est.get("opacidade_caixa", 100)),
                             est.get("cor_contorno_caixa") or "#FFFFFF",
                             float(est.get("contorno_caixa", 0) or 0) * s)
        for i, ln in enumerate(linhas):
            y = ty + pad + i * px
            segs = linhas_segs[i] if i < len(linhas_segs) else [(ln, cor_pad)]
            # largura total da linha para centralizar
            larg_total = sum(fonte.measure(t) for t, _ in segs)
            x = cx - larg_total / 2
            for trecho, cor in segs:
                if o > 0:
                    for dx, dy in ((-o, -o), (o, -o), (-o, o), (o, o), (-o, 0), (o, 0), (0, -o), (0, o)):
                        c.create_text(x + dx, y + dy, anchor="nw", text=trecho, font=fonte, fill=cor_o)
                c.create_text(x, y, anchor="nw", text=trecho, font=fonte, fill=cor or cor_pad)
                x += fonte.measure(trecho)
        c.create_text(px0 + pw - 6, ty + alt / 2, text="↕", fill=DOURADO, font=FONTE_B)
        c.create_text(px0 + 6, ty + 2, anchor="nw", text="✎ 2 cliques", fill=DOURADO, font=FONTE_S)

    def _desenhar_sel_webcam(self, c):
        """No monitor principal: só a seleção da área da webcam.
        A prévia 9:16 vai para a janela flutuante (se aberta)."""
        x0, y0, w, h = self._area_imagem_prev()
        n = self.webcam_n
        if not n:
            self._etiqueta(c, c.winfo_width() / 2, c.winfo_height() - 14,
                           "Arraste sobre a webcam · A prévia 9:16 está na janela flutuante",
                           fg=DOURADO, anchor="s")
        else:
            xa, ya, xb, yb = x0 + n[0] * w, y0 + n[1] * h, x0 + n[2] * w, y0 + n[3] * h
            c.create_rectangle(xa, ya, xb, yb, outline=DOURADO, width=3)
            for px, py in ((xa, ya), (xb, ya), (xa, yb), (xb, yb)):
                c.create_rectangle(px - 4, py - 4, px + 4, py + 4, fill=DOURADO, outline="")
            self._etiqueta(c, xa, max(ya - 4, 0), "WEBCAM", fg="#001417", anchor="sw", fundo=DOURADO)

        # se a janela flutuante estiver aberta, desenha lá; senão mantém mini-prévia no canto
        flutuante = False
        try:
            j = getattr(self, "janela_previa_shorts", None)
            flutuante = j is not None and j.winfo_viewable()
        except tk.TclError:
            flutuante = False
        if flutuante:
            self._desenhar_previa_shorts_flutuante()
            return

        # fallback: prévia 9:16 no canto direito do monitor
        self._desenhar_quadro_916(c)

    def _desenhar_quadro_916(self, c):
        """Desenha o quadro 9:16 + legenda + título no canvas `c`."""
        self._sync_btn_sem_legenda()
        px0, py0, pw, ph = self._caixa_preview_916(c)
        c.create_rectangle(px0, py0, px0 + pw, py0 + ph, fill="#0d0d10", outline=ACCENT, width=2)
        d = self._p916_valido()
        live = self._p916_live if self.tocando else None
        if live is not None:
            c.create_image(px0, py0, anchor="nw", image=live)
            c.create_rectangle(px0, py0, px0 + pw, py0 + ph, outline=ACCENT, width=2)
        elif d:
            c.create_image(px0, py0, anchor="nw", image=self._p916_compor(d))
            if d["cam"]:
                wt = py0 + d["comp_topo"]
                c.create_rectangle(px0 + 1, wt, px0 + pw - 1, wt + d["hw"], outline=DOURADO, width=2)
                self._etiqueta(c, px0 + 4, wt + 3, "📷 arraste ↕", fg="#001417", fundo=DOURADO)
            c.create_rectangle(px0, py0, px0 + pw, py0 + ph, outline=ACCENT, width=2)
        elif self._cam_valida():
            fr = self._cam_frac_altura()
            wt = py0 + ph * self._cam_topo_frac()
            wb = wt + ph * fr
            if wt > py0 + 3:
                c.create_rectangle(px0 + 2, py0 + 2, px0 + pw - 2, wt, fill="#10282c", outline=CLIPE_BORDA)
            if wb < py0 + ph - 3:
                c.create_rectangle(px0 + 2, wb, px0 + pw - 2, py0 + ph - 2, fill="#10282c",
                                   outline=CLIPE_BORDA)
            c.create_rectangle(px0 + 2, wt, px0 + pw - 2, wb, fill="#3a2e10", outline=DOURADO, width=2)
            c.create_text(px0 + pw / 2, (wt + wb) / 2, text="📷 WEBCAM ↕", fill=DOURADO, font=FONTE_S)
            c.create_text(px0 + pw / 2, py0 + ph * 0.45, text="carregando quadro...", fill=MUDO,
                          font=FONTE_S)
        else:
            c.create_text(px0 + pw / 2, py0 + ph * 0.45, text="🎬 VÍDEO 9:16\n(Tela cheia)",
                          fill=ACCENT, font=FONTE_S, justify="center")
        self._desenhar_imagens_prev(c, px0, py0, pw, ph)
        if self.shorts_legenda:
            self._desenhar_legenda_prev(c, px0, py0, pw, ph)
        self._desenhar_titulo_prev(c, px0, py0, pw, ph)
        self._etiqueta(c, px0 + pw / 2, py0 - 4, "PRÉVIA 9:16", fg="#001417",
                       anchor="s", fundo=ACCENT)

    # ---- imagens sobre o Short (adicionar / arrastar / redimensionar) ----
    def _img_hfrac(self, im):
        return float(im["w"]) * float(im.get("asp", 1.0)) * 1080.0 / 1920.0

    def _img_clamp(self, im):
        im["w"] = min(max(float(im["w"]), 0.05), 1.0)
        im["x"] = min(max(float(im["x"]), 0.0), max(0.0, 1.0 - im["w"]))
        im["y"] = min(max(float(im["y"]), 0.0), max(0.0, 1.0 - self._img_hfrac(im)))

    def _img_hit(self, ex, ey, px0, py0, pw, ph):
        for k in range(len(SHORTS_IMAGENS) - 1, -1, -1):
            im = SHORTS_IMAGENS[k]
            x1, y1 = px0 + im["x"] * pw, py0 + im["y"] * ph
            if x1 <= ex <= x1 + im["w"] * pw and y1 <= ey <= y1 + self._img_hfrac(im) * ph:
                return k
        return None

    def _img_foto(self, im, larg_px):
        cache = self.__dict__.setdefault("_img_cache", {})
        larg_px = max(int(round(larg_px / 4.0)) * 4, 8)
        chave = (im["arq"], larg_px, round(float(im.get("op", 1.0)), 2))
        if chave not in cache:
            png = png_imagem_escalada(im["arq"], larg_px, float(im.get("op", 1.0)))
            cache[chave] = tk.PhotoImage(data=base64.b64encode(png)) if png else None
            if len(cache) > 40:
                cache.pop(next(iter(cache)))
        return cache[chave]

    def _desenhar_imagens_prev(self, c, px0, py0, pw, ph):
        for k, im in enumerate(SHORTS_IMAGENS):
            if not os.path.isfile(im.get("arq", "")):
                continue
            foto = self._img_foto(im, im["w"] * pw)
            x1, y1 = px0 + im["x"] * pw, py0 + im["y"] * ph
            if foto is not None:
                c.create_image(x1, y1, anchor="nw", image=foto)
            if k == getattr(self, "img_sel", -1):
                c.create_rectangle(x1, y1, x1 + im["w"] * pw, y1 + self._img_hfrac(im) * ph,
                                   outline=DOURADO, dash=(4, 3), width=2)

    def _img_adicionar(self):
        arq = filedialog.askopenfilename(
            parent=getattr(self, "janela_previa_shorts", None) or self.root, title="Escolha a imagem",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp *.gif *.bmp"), ("Todos", "*.*")])
        if not arq:
            return
        try:
            import hashlib
            pasta = os.path.join(PASTA_CFG, "imagens_short")
            os.makedirs(pasta, exist_ok=True)
            ext = os.path.splitext(arq)[1].lower() or ".png"
            dest = os.path.join(pasta, hashlib.md5(arq.encode("utf-8")).hexdigest()[:12] + ext)
            shutil.copyfile(arq, dest)
            png = png_imagem_escalada(dest, 300)
            if not png:
                raise ValueError("o ffmpeg não conseguiu abrir essa imagem")
            foto = tk.PhotoImage(data=base64.b64encode(png))
            asp = foto.height() / max(foto.width(), 1)
        except Exception as ex:
            messagebox.showerror("Imagem", f"Não deu para usar essa imagem:\n{ex}")
            return
        im = {"arq": dest, "x": 0.3, "y": 0.35, "w": 0.4, "op": 1.0, "asp": asp}
        self._img_clamp(im)
        SHORTS_IMAGENS.append(im)
        self.img_sel = len(SHORTS_IMAGENS) - 1
        self.set_status("Imagem adicionada: arraste na prévia, roda do mouse (ou − / +) muda o tamanho, "
                        "◐ opacidade, 🗑 remove.")
        self._redesenhar_previas()

    def _img_atual(self):
        k = getattr(self, "img_sel", -1)
        if 0 <= k < len(SHORTS_IMAGENS):
            return SHORTS_IMAGENS[k]
        if SHORTS_IMAGENS:
            self.img_sel = len(SHORTS_IMAGENS) - 1
            return SHORTS_IMAGENS[-1]
        return None

    def _img_tamanho(self, fator):
        im = self._img_atual()
        if im is None:
            return
        cx = im["x"] + im["w"] / 2
        cy = im["y"] + self._img_hfrac(im) / 2
        im["w"] = min(max(im["w"] * fator, 0.05), 1.0)
        im["x"] = cx - im["w"] / 2
        im["y"] = cy - self._img_hfrac(im) / 2
        self._img_clamp(im)
        self._redesenhar_previas()

    def _img_roda(self, fator):
        c = getattr(self, "canvas_previa_shorts", None)
        try:
            px0, py0, pw, ph = self._caixa_preview_916(c)
            ex = c.winfo_pointerx() - c.winfo_rootx()
            ey = c.winfo_pointery() - c.winfo_rooty()
        except (AttributeError, tk.TclError):
            return
        k = self._img_hit(ex, ey, px0, py0, pw, ph)
        if k is not None:
            self.img_sel = k
            self._img_tamanho(fator)

    def _img_opacidade(self):
        im = self._img_atual()
        if im is None:
            return
        ordem = [1.0, 0.75, 0.5, 0.25]
        atual = min(ordem, key=lambda v: abs(v - float(im.get("op", 1.0))))
        im["op"] = ordem[(ordem.index(atual) + 1) % len(ordem)]
        self.set_status(f"Opacidade da imagem: {int(im['op'] * 100)}%")
        self._redesenhar_previas()

    def _img_remover(self):
        im = self._img_atual()
        if im is None:
            return
        SHORTS_IMAGENS.remove(im)
        self.img_sel = len(SHORTS_IMAGENS) - 1
        self._redesenhar_previas()

    def _desenhar_previa_shorts_flutuante(self):
        """Redesenha a prévia 9:16 na janela flutuante."""
        c = getattr(self, "canvas_previa_shorts", None)
        j = getattr(self, "janela_previa_shorts", None)
        if c is None or j is None:
            return
        try:
            if not j.winfo_viewable():
                return
        except tk.TclError:
            return
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 40 or H < 40:
            return
        self._desenhar_quadro_916(c)

    def _mudou_efeito_rosto(self, i):
        global CAM_FX
        CAM_FX = int(i)
        for nome in ("chips_fx_a", "chips_fx_b"):
            ch = getattr(self, nome, None)
            if ch is not None and ch.get() != CAM_FX:
                ch.set(CAM_FX)
        self._fx_atualizar_previa()

    def _mudou_fx_int(self, i):
        global CAM_FX_INT
        CAM_FX_INT = int(i)
        for nome in ("chips_fxi_a", "chips_fxi_b"):
            ch = getattr(self, nome, None)
            if ch is not None and ch.get() != CAM_FX_INT:
                ch.set(CAM_FX_INT)
        self._fx_atualizar_previa()

    def _ligou_fx_tudo(self, on):
        global CAM_FX_TUDO
        CAM_FX_TUDO = bool(on)

    def _fx_atualizar_previa(self):
        if self.modo_webcam:
            if self.tocando:
                self._reagendar_play()
            self._desenhar_monitor()
            self._pedir_p916()

    def _mudou_cabeca(self, i):
        global CAM_ZOOM
        CAM_ZOOM = (1.0, 1.4, 1.8, 2.2)[i]
        if self.modo_webcam:
            if self.tocando:
                self._reagendar_play()
            self._desenhar_monitor()
            self._pedir_p916()

    def _ligou_cam_nitida(self, on):
        global CAM_NITIDA
        CAM_NITIDA = bool(on)
        if self.modo_webcam:
            self._desenhar_monitor()
            self._pedir_p916()

    def _cam_sair(self):
        estava = self.modo_webcam
        self.modo_webcam, self.webcam_n, self._cam_ini = False, None, None
        self._p916, self._p916_tok = None, self._p916_tok + 1
        try:
            self.barra_cam.pack_forget()
            self._esconder_estilo()
            self._esconder_previa_shorts()
            if estava:
                self._desenhar_monitor()
        except (AttributeError, tk.TclError):
            pass

    def _cam_cancelar(self):
        if self.modo_webcam:
            self._cam_sair()
            self.short_manual = None
            self.set_status("Exportação de Shorts cancelada.")

    def _cam_confirmar(self, usar_webcam):
        """Passo 2: converte o retângulo em pixels do vídeo e segue para salvar."""
        webcam = None
        if usar_webcam:
            n = self.webcam_n
            if not n or (n[2] - n[0]) < 0.03 or (n[3] - n[1]) < 0.03:
                self.set_status("Arraste na prévia para desenhar um retângulo sobre a webcam "
                                "(ou clique em 'Sem webcam').")
                return
            webcam = self._webcam_px()
        self._cam_sair()
        self._salvar_shorts(webcam)

    def _trechos_shorts(self):
        """Momentos em ordem de tempo (respeitando cortes de silêncio já feitos, se houver)."""
        if getattr(self, "short_manual", None):
            return list(self.short_manual)
        base = list(self.trechos) if self.trechos else None
        out = []
        for a, b, _ in sorted(self.destaques):
            if base is None:
                out.append((a, b))
                continue
            for ta, tb in base:
                lo, hi = max(a, ta), min(b, tb)
                if hi - lo > 0.1:
                    out.append((lo, hi))
        return out

    def _grupos_shorts_separados(self):
        """Lista de grupos de trechos: 1 grupo por melhor momento (mantendo cortes internos de silêncio)."""
        if getattr(self, "short_manual", None):
            return [list(self.short_manual)]
        base = list(self.trechos) if self.trechos else None
        grupos = []
        for a, b, _ in sorted(self.destaques):
            if base is None:
                grupos.append([(a, b)])
                continue
            sub = []
            for ta, tb in base:
                lo, hi = max(a, ta), min(b, tb)
                if hi - lo > 0.1:
                    sub.append((lo, hi))
            if sub:
                grupos.append(sub)
        return grupos

    def _sync_chaves_legenda_shorts(self, on):
        """Mantém os dois interruptores (painel Ajustes e barra do Short) iguais."""
        for nome in ("chave_legenda_shorts", "chave_legenda_shorts_ajustes", "chave_leg_aba_shorts"):
            ch = getattr(self, nome, None)
            if ch is None:
                continue
            try:
                if ch.on != bool(on):
                    ch.on = bool(on)
                    ch.desenhar()
            except Exception:
                pass

    def _ligou_legenda_shorts(self, on):
        self.shorts_legenda = on
        self._sync_chaves_legenda_shorts(on)
        try:
            _c = ler_config()
            _c["shorts_legenda"] = bool(on)
            gravar_config(_c)
        except Exception:
            pass
        if not on or whisper_instalado():
            return
        if not messagebox.askyesno(
                "Instalar transcrição",
                "As legendas automáticas usam o pacote 'faster-whisper', que ainda não está instalado.\n\n"
                "Instalar agora? (precisa de internet; leva alguns minutos e uns 200 MB)"):
            self.shorts_legenda = False
            self._sync_chaves_legenda_shorts(False)
            return
        self._ocupar(True, "Instalando faster-whisper... (pode demorar alguns minutos)")
        threading.Thread(target=self._t_instalar_whisper_shorts, daemon=True).start()

    def _t_instalar_whisper_shorts(self):
        try:
            ok, erro = instalar_pacote("faster-whisper")
            self.q.put(lambda: self._pos_instalar_whisper_shorts(ok, erro))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_instalar_whisper_shorts(self, ok, erro):
        self._ocupar(False)
        if ok and whisper_instalado():
            self.set_status("Transcrição instalada! Legendas ativadas para os Shorts.")
            return
        self.shorts_legenda = False
        self._sync_chaves_legenda_shorts(False)
        self.set_status("Não consegui instalar a transcrição.")
        if ok:
            erro = "Instalou, mas o Python não encontrou o pacote. Feche e abra o app de novo."
        messagebox.showerror("Falha ao instalar", erro or "O pip falhou.")

    def _salvar_shorts(self, webcam):
        juntar = getattr(self, "shorts_modo_unico", True)
        if juntar:
            trechos = self._trechos_shorts()
            if not trechos:
                self._aviso("Os melhores momentos caíram todos em partes já removidas.")
                return
            dur = sum(b - a for a, b in trechos)
            if dur > 180 and not messagebox.askyesno(
                    "Short longo",
                    f"Os momentos somam {tempo_curto(dur)}, mais que os 3 minutos do YouTube Shorts.\n\n"
                    "Exportar mesmo assim? (Dica: diminua a quantidade ou a duração de cada momento.)"):
                return
        else:
            grupos = self._grupos_shorts_separados()
            if not grupos:
                self._aviso("Os melhores momentos caíram todos em partes já removidas.")
                return

        # títulos já foram definidos em exportar_shorts (dest_titulos_export)
        usar_legenda = self.shorts_legenda
        if usar_legenda and not whisper_instalado():
            if messagebox.askyesno(
                    "Instalar transcrição",
                    "Para gerar legendas automáticas é preciso instalar o 'faster-whisper'.\n\n"
                    "Deseja instalar agora? (Se clicar em Não, os Shorts serão exportados sem legendas.)"):
                self._ocupar(True, "Instalando faster-whisper... (pode demorar alguns minutos)")
                threading.Thread(target=self._t_instalar_whisper_shorts, daemon=True).start()
                return
            usar_legenda = False
            self.shorts_legenda = False
            self._sync_chaves_legenda_shorts(False)

        base = self.nome_projeto or os.path.splitext(os.path.basename(self.arquivo))[0]
        pasta_ini = self.pasta_projeto or os.path.dirname(self.arquivo)
        titulos = list(getattr(self, "dest_titulos_export", []) or [])
        self._pre_medir_titulos(titulos)

        if not juntar:
            pasta_saida = filedialog.askdirectory(
                title="Escolha a pasta para salvar os Shorts separados",
                initialdir=pasta_ini
            )
            if not pasta_saida:
                return
            self._ocupar(True, f"Exportando {len(grupos)} Shorts separados...",
                         indeterminado=False, cancelavel=True)
            args = (self.arquivo, grupos, pasta_saida, base, webcam, self.musica_arquivo,
                    self.vol_musica, self.vol_voz, self.total, usar_legenda, self._zoom_cfg(),
                    list(self.webcam_fulls) if self.webcam_fulls else None, titulos)
            threading.Thread(target=self._t_shorts_separados, args=args, daemon=True).start()
            return

        saida = filedialog.asksaveasfilename(
            title="Salvar Shorts", initialdir=pasta_ini,
            initialfile=f"{base}_shorts.mp4", defaultextension=".mp4",
            filetypes=[("Vídeo MP4", "*.mp4"), ("Todos os arquivos", "*.*")])
        if not saida:
            return
        self._ocupar(True, f"Exportando Shorts ({tempo_curto(dur)})...", indeterminado=False, cancelavel=True)
        args = (self.arquivo, trechos, saida, dur, webcam, self.musica_arquivo,
                self.vol_musica, self.vol_voz, self.total, usar_legenda, self._zoom_cfg(),
                list(self.webcam_fulls) if self.webcam_fulls else None, titulos)
        threading.Thread(target=self._t_shorts, args=args, daemon=True).start()

    def _t_shorts_separados(self, arq, grupos, pasta_saida, base, webcam, musica, vol_musica, vol_voz,
                            total, usar_legenda=True, zoom=None, webcam_fulls=None, titulos=None):
        n_total = len(grupos)
        segs = None
        gerados = 0
        titulos = list(titulos or [])
        try:
            if self._cancel_event.is_set():
                self.q.put(lambda: self._pos_exportar_separados(0, n_total, pasta_saida, cancelado=True))
                return
            if usar_legenda and whisper_instalado():
                segs = self._obter_transcricao_cache(
                    arq, "Transcrevendo fala para gerar legendas dos Shorts...",
                    faixas=[t for g in grupos for t in g]
                )
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_exportar_separados(0, n_total, pasta_saida, cancelado=True))
                    return
            elif not usar_legenda:
                self.q.put(lambda: self.set_status("Exportando Shorts separados sem legendas..."))

            for idx, sub_trechos in enumerate(grupos, 1):
                if self._cancel_event.is_set():
                    self.q.put(lambda g=gerados: self._pos_exportar_separados(g, n_total, pasta_saida, cancelado=True))
                    return
                dur_sub = sum(b - a for a, b in sub_trechos)
                saida = os.path.join(pasta_saida, f"{base}_short_{idx:02d}.mp4")
                caminho_ass = None
                titulo_este = (titulos[idx - 1] if idx - 1 < len(titulos) else "") or ""
                try:
                    # gera ASS se houver legenda OU título
                    if segs or titulo_este:
                        fd, caminho_ass = tempfile.mkstemp(prefix="silenciocut_leg_", suffix=".ass")
                        os.close(fd)
                        margin_v = int(max(120, min(1650, (1.0 - self.shorts_legenda_y) * 1920)))
                        # mesmo título em todos os pedaços do Short (caso haja corte de silêncio no meio)
                        titulos_sub = [titulo_este] * len(sub_trechos)
                        if not gerar_legenda_ass(segs, sub_trechos, caminho_ass, margin_v=margin_v,
                                                 estilo=dict(self.estilo_legenda),
                                                 titulos=titulos_sub,
                                                 titulo_margin_v=int(max(0, min(1700, self.shorts_titulo_y * 1920))),
                                                 estilo_titulo=dict(self.estilo_titulo)):
                            self._apagar(caminho_ass)
                            caminho_ass = None

                    def prog(f, i=idx):
                        if self._cancel_event.is_set():
                            return
                        geral = ((i - 1) + f) / n_total
                        self.q.put(lambda: (
                            self.prog.config(value=geral * 100),
                            self.set_status(f"Exportando Short {i}/{n_total}... {f * 100:.0f}%  ·  clique em Cancelar para parar")
                        ))

                    ok, erro = gerar_video(
                        arq, sub_trechos, saida, dur_sub, prog, None, "mp4", musica, vol_musica,
                        vol_voz, 0.0, None, total, vertical=True, webcam=webcam,
                        legenda_ass=caminho_ass, normalizar_voz=self.normalizar_voz,
                        auto_ducking=self.auto_ducking, usar_gpu=self.usar_gpu,
                        webcam_y=self.shorts_webcam_y, cancel_event=self._cancel_event,
                        proc_holder=self._ffmpeg_holder, zoom=zoom,
                        webcam_fulls=webcam_fulls, kbps=self.kbps_shorts,
                        tela_completa=self.shorts_tela
                    )
                    if not ok:
                        if erro == "CANCELADO" or self._cancel_event.is_set():
                            try:
                                if os.path.exists(saida):
                                    os.remove(saida)
                            except OSError:
                                pass
                            self.q.put(lambda g=gerados: self._pos_exportar_separados(g, n_total, pasta_saida, cancelado=True))
                            return
                        self.q.put(lambda e=erro: self._pos_exportar(False, e, saida))
                        return
                    gerados += 1
                finally:
                    if caminho_ass:
                        self._apagar(caminho_ass)

            self.q.put(lambda g=gerados: self._pos_exportar_separados(g, n_total, pasta_saida, cancelado=False))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_exportar_separados(self, gerados, n_total, pasta_saida, cancelado=False):
        self._ocupar(False)
        if cancelado:
            self.set_status(f"Exportação cancelada ({gerados}/{n_total} Shorts salvos).")
            return
        self.prog["value"] = 100
        self.set_status(f"{gerados} Shorts exportados em: {pasta_saida}")
        if messagebox.askyesno("Pronto!", f"{gerados} Shorts salvos em:\n{pasta_saida}\n\nAbrir a pasta?"):
            try:
                if os.name == "nt":
                    os.startfile(pasta_saida)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", pasta_saida])
                else:
                    subprocess.Popen(["xdg-open", pasta_saida])
            except Exception:
                pass

    def _t_shorts(self, arq, trechos, saida, dur, webcam, musica, vol_musica, vol_voz, total, usar_legenda=True,
                  zoom=None, webcam_fulls=None, titulos=None):
        def prog(f):
            if self._cancel_event.is_set():
                return
            self.q.put(lambda: (self.prog.config(value=f * 100),
                                self.set_status(f"Exportando Shorts... {f * 100:.0f}%  ·  clique em Cancelar para parar")))
        caminho_ass = None
        titulos = list(titulos or [])
        try:
            if self._cancel_event.is_set():
                self.q.put(lambda: self._pos_exportar(False, "CANCELADO", saida))
                return
            segs = None
            if usar_legenda and whisper_instalado():
                segs = self._obter_transcricao_cache(
                    arq, "Transcrevendo fala e gerando legendas...", faixas=list(trechos)
                )
                if self._cancel_event.is_set():
                    self.q.put(lambda: self._pos_exportar(False, "CANCELADO", saida))
                    return
            elif not usar_legenda:
                # usuário desligou legendas → não chama Whisper de jeito nenhum
                self.q.put(lambda: self.set_status("Exportando Shorts sem legendas..."))

            # Expande títulos para bater com a lista de trechos (um destaque pode virar vários
            # pedaços se houver cortes de silêncio no meio)
            titulos_exp = []
            if titulos and getattr(self, "short_manual", None):
                titulos_exp = [titulos[0]] * len(trechos)
            elif titulos:
                destaques_ord = sorted(self.destaques)
                for ta, tb in trechos:
                    mid = (ta + tb) / 2.0
                    escolhido = ""
                    for i, (da, db, _) in enumerate(destaques_ord):
                        if da - 0.05 <= mid <= db + 0.05:
                            escolhido = titulos[i] if i < len(titulos) else ""
                            break
                    titulos_exp.append(escolhido)

            if segs or any(titulos_exp):
                fd, caminho_ass = tempfile.mkstemp(prefix="silenciocut_leg_", suffix=".ass")
                os.close(fd)
                margin_v = int(max(120, min(1650, (1.0 - self.shorts_legenda_y) * 1920)))
                if not gerar_legenda_ass(segs, trechos, caminho_ass, margin_v=margin_v,
                                         estilo=dict(self.estilo_legenda),
                                         titulos=titulos_exp if titulos_exp else None,
                                         titulo_margin_v=int(max(0, min(1700, self.shorts_titulo_y * 1920))),
                                         estilo_titulo=dict(self.estilo_titulo)):
                    self._apagar(caminho_ass)
                    caminho_ass = None

            ok, erro = gerar_video(arq, trechos, saida, dur, prog, None, "mp4", musica, vol_musica,
                                   vol_voz, 0.0, None, total, vertical=True, webcam=webcam,
                                   legenda_ass=caminho_ass, normalizar_voz=self.normalizar_voz,
                                   auto_ducking=self.auto_ducking, usar_gpu=self.usar_gpu,
                                   webcam_y=self.shorts_webcam_y, cancel_event=self._cancel_event,
                                   proc_holder=self._ffmpeg_holder, zoom=zoom,
                                   webcam_fulls=webcam_fulls, kbps=self.kbps_shorts,
                        tela_completa=self.shorts_tela)
            self.q.put(lambda: self._pos_exportar(ok, erro, saida))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))
        finally:
            if caminho_ass:
                self._apagar(caminho_ass)

    def _mudou_margem(self, v):
        self.margem = v
        self._recalcular()

    def _recalcular(self):
        if self.silencios is None:
            return
        self.trechos, self.n_cortes = trechos_com_som(self.silencios, self.total, self.margem)
        self.sel_trecho = None
        # respeita trim do vídeo original
        self._aplicar_limites_video()
        soma = sum(b - a for a, b in self.silencios)
        novo = sum(b - a for a, b in self.trechos)
        n = len(self.silencios)
        self.cards[0].config(text=str(n), fg=ACCENT if n else TEXTO)
        self.cards[1].config(text=str(self.n_cortes), fg=ACCENT if self.n_cortes else TEXTO)
        self.cards[2].config(text=tempo_curto(soma), fg=TEXTO)
        self.cards[3].config(text=tempo_curto(novo), fg=ACCENT)
        self._desenhar_monitor()
        self._desenhar_timeline()
        if self.tocando:
            self._reagendar_play()

    def _selecionou(self, _e):
        s = self.lista.curselection()
        self.sel = s[0] if s else None
        if self.sel is not None and self.silencios and self.sel < len(self.silencios):
            a, b = self.silencios[self.sel]
            if a < self.v_ini or b > self.v_ini + self.v_dur:
                self.v_ini = (a + b) / 2 - self.v_dur / 2
                self._limitar_vista()
            self._desenhar_timeline()
            self._set_pos((a + b) / 2)
        else:
            self._desenhar_timeline()

    def separar_audio(self):
        """Extrai o áudio do vídeo atual (MP3/WAV). Opcional: só os trechos mantidos."""
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        if not tem_stream(self.arquivo, "a"):
            self._aviso("Este arquivo não tem faixa de áudio.")
            return
        usar_trechos = False
        if self.trechos and len(self.trechos) > 0:
            resp = messagebox.askyesnocancel(
                "Separar áudio",
                "Como deseja extrair o áudio?\n\n"
                "• Sim — só os trechos mantidos (após cortar silêncios)\n"
                "• Não — áudio do vídeo inteiro (original)\n"
                "• Cancelar")
            if resp is None:
                return
            usar_trechos = bool(resp)
        base = self.nome_projeto or os.path.splitext(os.path.basename(self.arquivo))[0]
        suf = "_audio_cortado" if usar_trechos else "_audio"
        saida = filedialog.asksaveasfilename(
            title="Salvar áudio separado",
            initialdir=self.pasta_projeto or os.path.dirname(self.arquivo),
            initialfile=f"{base}{suf}.mp3",
            defaultextension=".mp3",
            filetypes=[("MP3", "*.mp3"), ("WAV", "*.wav"), ("Todos", "*.*")])
        if not saida:
            return
        trechos = list(self.trechos) if usar_trechos else None
        self._ocupar(True, "Separando áudio do vídeo...", cancelavel=True)
        threading.Thread(target=self._t_separar_audio,
                         args=(self.arquivo, saida, trechos), daemon=True).start()

    def _t_separar_audio(self, arq, saida, trechos):
        try:
            if self._cancel_event.is_set():
                self.q.put(lambda: self._pos_separar_audio(False, "CANCELADO", saida))
                return
            ok, erro = extrair_audio_arquivo(arq, saida, trechos,
                                             cancel_event=self._cancel_event,
                                             proc_holder=self._ffmpeg_holder)
            self.q.put(lambda: self._pos_separar_audio(ok, erro, saida))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))

    def _pos_separar_audio(self, ok, erro, saida):
        self._ocupar(False)
        if not ok:
            if erro == "CANCELADO" or self._cancel_event.is_set():
                try:
                    if saida and os.path.exists(saida):
                        os.remove(saida)
                except OSError:
                    pass
                self.set_status("Separação de áudio cancelada.")
                return
            self.set_status("Erro ao separar o áudio.")
            messagebox.showerror("Erro ao separar áudio",
                                 (erro or "O ffmpeg falhou.") + f"\n\nLog: {ARQ_LOG}")
            return
        self.set_status(f"Áudio salvo: {saida}")
        if messagebox.askyesno("Pronto!", f"Áudio salvo em:\n{saida}\n\nAbrir a pasta?"):
            pasta = os.path.dirname(saida)
            try:
                if os.name == "nt":
                    os.startfile(pasta)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", pasta])
                else:
                    subprocess.Popen(["xdg-open", pasta])
            except Exception:
                pass

    def exportar(self):
        if self.ocupado:
            return
        if not self.arquivo:
            self.set_status("Importe um vídeo primeiro (Ctrl+O).")
            return
        if not self.tem_video:
            self._aviso("O arquivo não tem vídeo.")
            return
        # Se só aparou o original (sem analisar), cria um trecho com o intervalo ativo
        if not self.trechos:
            vi = max(self.vid_ini, 0.0)
            vf = self.vid_fim if self.vid_fim is not None else self.total
            if vf - vi < 0.15:
                self._aviso("O trecho do vídeo ficou muito curto.")
                return
            self.trechos = [(vi, vf)]
            self.n_cortes = 1
            self._atualizar_apos_corte_manual()
        if self.n_cortes == 0:
            self._aviso("Não há trechos mantidos para exportar.")
            return

        self._parar_play()
        dlg = DialogoExportar(self.root, self.idx_res, self.idx_fmt, self.usar_gpu, self.idx_codec,
                              self.leg_export, self.leg_export_pos, self.kbps_normal)
        if dlg.resultado is None:
            return
        (self.idx_res, self.idx_fmt, self.usar_gpu, self.idx_codec,
         self.leg_export, self.leg_export_pos, self.kbps_normal) = dlg.resultado
        _cfg = ler_config()
        _cfg["kbps_normal"] = self.kbps_normal
        _cfg["codec"] = self.idx_codec
        _cfg["leg_export"] = self.leg_export
        _cfg["leg_export_pos"] = self.leg_export_pos
        gravar_config(_cfg)
        self._sync_leg_export_ui()
        instalar_wh = False
        if self.leg_export and not whisper_instalado():
            instalar_wh = messagebox.askyesno(
                "Legendas automáticas",
                "As legendas usam o pacote 'faster-whisper', que ainda não está instalado.\n\n"
                "Instalar agora? (precisa de internet; leva alguns minutos e uns 200 MB. "
                "Na 1ª transcrição ele também baixa o modelo.)\n\n"
                "Se escolher Não, o vídeo é exportado sem legendas.")
            if not instalar_wh:
                self.leg_export = False
                self._sync_leg_export_ui()
        self.chips_res.set(self.idx_res)
        self.chips_fmt.set(self.idx_fmt)
        try:
            self.chave_gpu.on = self.usar_gpu
            self.chave_gpu.desenhar()
        except Exception:
            pass
        nome_res, altura, _ = RESOLUCOES[self.idx_res]
        nome_fmt, ext_fmt, _ = FORMATOS[self.idx_fmt]

        base = self.nome_projeto or os.path.splitext(os.path.basename(self.arquivo))[0]
        sufixo = f"_{nome_res.lower()}" if altura else ""
        nome_sugerido = f"{base}_editado{sufixo}.{ext_fmt}"
        saida = filedialog.asksaveasfilename(
            title="Salvar vídeo exportado",
            initialdir=self.pasta_projeto or os.path.dirname(self.arquivo),
            initialfile=nome_sugerido,
            defaultextension=f".{ext_fmt}",
            filetypes=[(f"Vídeo {nome_fmt}", f"*.{ext_fmt}"), ("Todos os arquivos", "*.*")]
        )
        if not saida:
            return
        novo = sum(b - a for a, b in self.trechos)
        
        msg_extra = " com música de fundo e ajustes" if self.musica_arquivo else ""
        self._ocupar(True, f"Exportando{msg_extra}... (pode demorar)", indeterminado=False, cancelavel=True)
        
        webcam_px, fulls = None, (list(self.webcam_fulls) if self.webcam_fulls else None)
        if fulls:
            if self._cam_valida():
                try:
                    webcam_px = self._webcam_px()
                except Exception:
                    webcam_px = None
            if not webcam_px:
                messagebox.showwarning(
                    "Webcam Full",
                    "Há trechos Full, mas a área da webcam não está definida.\n"
                    "Aba 📹 Full → Definir área da webcam.\nExporta sem o efeito Full.")
                fulls = None
        args = (self.arquivo, list(self.trechos), saida, novo, altura, ext_fmt,
                self.musica_arquivo, self.vol_musica, self.vol_voz,
                self.musica_ini, (self._musica_fim_ef() if self.estender_video else self.musica_fim), self.total,
                self.normalizar_voz, self.auto_ducking, self.usar_gpu, self._zoom_cfg(),
                webcam_px, fulls, CODECS_VIDEO[self.idx_codec][1],
                self.leg_export, self.leg_export_pos, instalar_wh, self.kbps_normal,
                self._ax_para_exportar(), bool(self.estender_video))
        threading.Thread(target=self._t_exportar, args=args, daemon=True).start()

    def _t_exportar(self, arq, trechos, saida, novo, altura=None, formato="mp4", musica=None,
                    vol_musica=0.15, vol_voz=1.0, musica_ini=0.0, musica_fim=None, total_orig=0.0,
                    normalizar_voz=False, auto_ducking=False, usar_gpu=False, zoom=None,
                    webcam=None, webcam_fulls=None, codec="h264",
                    usar_legenda=False, leg_pos=0, instalar_whisper=False, kbps=0, audio2=None,
                    estender=False):
        def prog(f):
            if self._cancel_event.is_set():
                return
            self.q.put(lambda: (self.prog.config(value=f * 100),
                                self.set_status(f"Exportando... {f * 100:.0f}%  ·  clique em Cancelar para parar")))
        caminho_ass = None
        try:
            if usar_legenda:
                if instalar_whisper and not whisper_instalado():
                    self.q.put(lambda: self.set_status("Instalando faster-whisper... (pode demorar alguns minutos)"))
                    ok_i, erro_i = instalar_pacote("faster-whisper")
                    if not (ok_i and whisper_instalado()):
                        self.q.put(lambda: messagebox.showwarning(
                            "Legendas", "Não consegui instalar o faster-whisper; exportando sem legendas.\n\n"
                                        + (erro_i or "Feche e abra o app e tente de novo.")[-400:]))
                if whisper_instalado():
                    segs = self._obter_transcricao_cache(
                        arq, "Transcrevendo fala para as legendas...", faixas=list(trechos))
                    if self._cancel_event.is_set():
                        self.q.put(lambda: self._pos_exportar(False, "CANCELADO", saida))
                        return
                    if segs:
                        W, H = dims_saida(arq, altura)
                        pos = leg_pos if leg_pos in (0, 1, 2) else 0
                        fd, caminho_ass = tempfile.mkstemp(prefix="silenciocut_leg_", suffix=".ass")
                        os.close(fd)
                        if not gerar_legenda_ass(segs, trechos, caminho_ass,
                                                 margin_v=int(H * _MARGEM_LEG[pos]),
                                                 estilo=dict(self.estilo_legenda),
                                                 play_w=W, play_h=H, escala=H / 1920.0):
                            self._apagar(caminho_ass)
                            caminho_ass = None
                    else:
                        self.q.put(lambda: self.set_status(
                            "Nenhuma fala detectada: exportando sem legendas (confira o idioma)."))
            else:
                # garante que NÃO transcreve nem gasta tempo com Whisper quando o usuário desligou
                self.q.put(lambda: self.set_status("Exportando sem legendas..."))
            ok, erro = gerar_video(arq, trechos, saida, novo, prog, altura, formato, musica,
                                   vol_musica, vol_voz, musica_ini, musica_fim, total_orig,
                                   normalizar_voz=normalizar_voz, auto_ducking=auto_ducking,
                                   usar_gpu=usar_gpu, cancel_event=self._cancel_event,
                                   proc_holder=self._ffmpeg_holder, zoom=zoom,
                                   webcam=webcam, webcam_fulls=webcam_fulls, codec=codec,
                                   legenda_ass=caminho_ass, kbps=kbps, audio2=audio2, estender=estender)
            self.q.put(lambda: self._pos_exportar(ok, erro, saida))
        except Exception:
            err = traceback.format_exc()
            self.q.put(lambda: self._erro(err))
        finally:
            if caminho_ass:
                self._apagar(caminho_ass)

    def _pos_exportar(self, ok, erro, saida):
        self._ocupar(False)
        if not ok:
            if erro == "CANCELADO" or self._cancel_event.is_set():
                self.set_status("Exportação cancelada. O arquivo anterior foi preservado.")
                return
            self.set_status("Erro ao gerar o vídeo. (Ctrl+L abre o arquivo de log)")
            messagebox.showerror("Erro ao gerar o vídeo",
                                 (erro or "O ffmpeg falhou.") +
                                 f"\n\nO arquivo anterior foi preservado. Corrija o problema e clique em "
                                 f"Exportar para tentar novamente.\n\nDetalhes salvos em:\n{ARQ_LOG}")
            return
        self.prog["value"] = 100
        self.set_status(f"Exportado: {saida}")
        if messagebox.askyesno("Pronto!", f"Vídeo salvo em:\n{saida}\n\nAbrir a pasta?"):
            pasta = os.path.dirname(saida)
            try:
                if os.name == "nt":
                    os.startfile(pasta)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", pasta])
                else:
                    subprocess.Popen(["xdg-open", pasta])
            except Exception:
                pass

    # ------------------------------------------------------------ desfazer / refazer / atalhos / projeto
    def _capturar_estado(self):
        return {
            "trechos": list(self.trechos),
            "silencios": list(self.silencios) if self.silencios is not None else None,
            "vid_ini": self.vid_ini,
            "vid_fim": self.vid_fim,
            "musica_ini": self.musica_ini,
            "musica_fim": self.musica_fim,
            "audio2": dict(self.audio2) if self.audio2 else None,
            "audio3": dict(self.audio3) if self.audio3 else None,
            "sel_trecho": self.sel_trecho,
            "destaques": list(self.destaques),
            "dest_textos": list(self.dest_textos),
            "webcam_fulls": list(self.webcam_fulls),
            "sel_full": self.sel_full,
        }

    def _restaurar_estado(self, st):
        self.trechos = list(st["trechos"])
        self.silencios = list(st["silencios"]) if st["silencios"] is not None else None
        self.vid_ini = st["vid_ini"]
        self.vid_fim = st["vid_fim"]
        self.musica_ini = st["musica_ini"]
        self.musica_fim = st["musica_fim"]
        self.vol_voz = st.get("vol_voz", self.vol_voz)
        self.vol_musica = st.get("vol_musica", self.vol_musica)
        if hasattr(self, "s_vol_voz"):
            self.s_vol_voz.set(self.vol_voz)
            self.lv_vol_voz.config(text=self.f_vol_voz(self.vol_voz))
        if hasattr(self, "s_vol_musica"):
            self.s_vol_musica.set(self.vol_musica)
            self.lv_vol_musica.config(text=self.f_vol_musica(self.vol_musica))
        if "audio2" in st or "audio3" in st:
            self.audios_x = [dict(st[n]) if st.get(n) else None for n in ("audio2", "audio3")]
            self._ax_ajustar_altura()
            self._ax_rotulo()
        self.sel_trecho = st["sel_trecho"]
        if "destaques" in st:
            self.destaques = list(st["destaques"])
            self.dest_textos = list(st.get("dest_textos", self.dest_textos))
            self._preencher_lista_dest()
        if "webcam_fulls" in st:
            self.webcam_fulls = list(st["webcam_fulls"])
            self.sel_full = st.get("sel_full")
            self._atualizar_lista_full()
        self._atualizar_apos_corte_manual()
        self._desenhar_timeline()

    def _salvar_estado_undo(self):
        if not self.arquivo:
            return
        self._historico_undo.append(self._capturar_estado())
        if len(self._historico_undo) > 40:
            self._historico_undo.pop(0)
        self._historico_redo.clear()

    def desfazer(self):
        if self.ocupado or not self._historico_undo:
            self.set_status("Nada para desfazer.")
            return
        self._historico_redo.append(self._capturar_estado())
        st = self._historico_undo.pop()
        self._restaurar_estado(st)
        self.set_status("Ação desfeita (Ctrl+Z).")

    def _atalho_desfazer(self, _e=None):
        try:
            foco = self.root.focus_get()
            if foco is getattr(self, "entry_short_titulo", None) and self._short_titulo_desfazer():
                return "break"
            if self._foco_na_edicao_titulo() and self._titulo_desfazer():
                return "break"
        except tk.TclError:
            pass
        self.desfazer()
        return "break"

    def refazer(self):
        if self.ocupado or not self._historico_redo:
            self.set_status("Nada para refazer.")
            return
        self._historico_undo.append(self._capturar_estado())
        st = self._historico_redo.pop()
        self._restaurar_estado(st)
        self.set_status("Ação refeita (Ctrl+Y).")

    def _atalho_refazer(self, _e=None):
        try:
            foco = self.root.focus_get()
            if foco is getattr(self, "entry_short_titulo", None) and self._short_titulo_refazer():
                return "break"
            if self._foco_na_edicao_titulo() and self._titulo_refazer():
                return "break"
        except tk.TclError:
            pass
        self.refazer()
        return "break"

    def _mover_playhead_tecla(self, delta):
        if not self.arquivo or self.total <= 0:
            return
        self._set_pos(self.pos + delta)
        if self.pos < self.v_ini or self.pos > self.v_ini + self.v_dur:
            self.v_ini = self.pos - self.v_dur * 0.2
            self._limitar_vista()
            self._desenhar_timeline()

    def _marcar_in_out(self, tipo):
        if not self.arquivo or self.total <= 0:
            return
        self._salvar_estado_undo()
        if tipo == "I":
            vf = self.vid_fim if self.vid_fim is not None else self.total
            self.vid_ini = min(max(self.pos, 0.0), max(vf - 0.2, 0.0))
            self.set_status(f"Início do vídeo marcado em {tempo_curto(self.vid_ini, 1)} (I)")
        else:
            self.vid_fim = max(min(self.pos, self.total), self.vid_ini + 0.2)
            if abs(self.vid_fim - self.total) < 0.05:
                self.vid_fim = None
            self.set_status(f"Fim do vídeo marcado em {tempo_curto(self.pos, 1)} (O)")
        self._aplicar_limites_video()
        self._desenhar_timeline()

    def salvar_projeto(self):
        import json
        if not self.videos and not self.biblioteca_videos and not self.musicas:
            self.set_status("Nada no projeto para salvar.")
            return
        base = self.nome_projeto or "projeto"
        caminho = filedialog.asksaveasfilename(
            title="Salvar projeto SilêncioCut",
            initialdir=self.pasta_projeto or os.getcwd(),
            initialfile=f"{base}.scut",
            defaultextension=".scut",
            filetypes=[("Projeto SilêncioCut", "*.scut"), ("JSON", "*.json")]
        )
        if not caminho:
            return
        dados = {
            "versao": 2,
            "biblioteca_videos": list(self.biblioteca_videos),
            "biblioteca_musicas": list(self.biblioteca_musicas),
            "videos": list(self.videos),
            "musicas": list(self.musicas),
            "limiar": self.limiar,
            "limiar_auto": self.limiar_auto,
            "minimo": self.minimo,
            "margem": self.margem,
            "vol_voz": self.vol_voz,
            "vol_musica": self.vol_musica,
            "normalizar_voz": self.normalizar_voz,
            "auto_ducking": self.auto_ducking,
            "estender_video": self.estender_video,
            "usar_gpu": self.usar_gpu,
            "zoom_efeito": EFEITOS_ZOOM[self.zoom_efeito][0],
            "zoom_intensidade": self.zoom_intensidade,
            "zoom_dur": self.zoom_dur,
            "vid_ini": self.vid_ini,
            "vid_fim": self.vid_fim,
            "musica_ini": self.musica_ini,
            "musica_fim": self.musica_fim,
            "vol_voz": self.vol_voz,
            "vol_musica": self.vol_musica,
            "audio2": ({k: v for k, v in self.audio2.items() if k != "picos"} if self.audio2 else None),
            "audio3": ({k: v for k, v in self.audio3.items() if k != "picos"} if self.audio3 else None),
            "silencios": self.silencios,
            "trechos": self.trechos,
            "destaques": self.destaques,
            "dest_motivos": getattr(self, "dest_motivos", []),
            "dest_textos": self.dest_textos,
            "webcam_n": self.webcam_n,
            "shorts_legenda_y": self.shorts_legenda_y,
            "shorts_titulo_y": self.shorts_titulo_y,
            "shorts_imagens": [dict(i) for i in SHORTS_IMAGENS],
            "shorts_webcam_y": self.shorts_webcam_y,
            "shorts_tela": self.shorts_tela,
            "whisper_cache": {k: v for k, v in self._whisper_cache.items()
                              if k in self.videos and k not in self._whisper_cobertura},
            "whisper_modelos": {k: v for k, v in self._whisper_modelos.items() if k in self.videos},
            "whisper_idiomas": {k: v for k, v in self._whisper_idiomas.items() if k in self.videos},
        }
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
            self.set_status(f"Projeto salvo: {os.path.basename(caminho)}")
        except Exception as e:
            messagebox.showerror("Erro ao salvar projeto", str(e))

    def abrir_projeto(self):
        import json
        if self.ocupado:
            return
        caminho = filedialog.askopenfilename(
            title="Abrir projeto SilêncioCut",
            filetypes=[("Projeto SilêncioCut", "*.scut *.json"), ("Todos", "*.*")]
        )
        if not caminho:
            return
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                dados = json.load(f)
        except Exception as e:
            messagebox.showerror("Erro ao ler projeto", str(e))
            return

        self._parar_play()
        self._parar_prev_musica()
        self.biblioteca_videos = [p for p in dados.get("biblioteca_videos", []) if os.path.exists(p)]
        self.biblioteca_musicas = [p for p in dados.get("biblioteca_musicas", []) if os.path.exists(p)]
        self.videos = [p for p in dados.get("videos", []) if os.path.exists(p)]
        self.musicas = [p for p in dados.get("musicas", []) if os.path.exists(p)]

        self.limiar = float(dados.get("limiar", LIMIAR_PADRAO))
        self.limiar_auto = bool(dados.get("limiar_auto", False))
        self.minimo = float(dados.get("minimo", DURACAO_PADRAO))
        self.margem = float(dados.get("margem", MARGEM_PADRAO))
        self.vol_voz = float(dados.get("vol_voz", VOLUME_VOZ_PADRAO))
        self.vol_musica = float(dados.get("vol_musica", VOLUME_MUSICA_PADRAO))
        self.normalizar_voz = bool(dados.get("normalizar_voz", False))
        self.auto_ducking = bool(dados.get("auto_ducking", False))
        self.estender_video = bool(dados.get("estender_video", False))
        self.usar_gpu = bool(dados.get("usar_gpu", nvenc_disponivel())) and nvenc_disponivel()

        self.s_limiar.set(self.limiar)
        self.lv_limiar.config(text=self.f_limiar(self.limiar))
        self.chave_auto.on = self.limiar_auto
        self.chave_auto.desenhar()
        self.s_limiar.habilitar(not self.limiar_auto)
        self.s_minimo.set(self.minimo)
        self.s_margem.set(self.margem)
        self.s_vol_voz.set(self.vol_voz)
        self.lv_vol_voz.config(text=self.f_vol_voz(self.vol_voz))
        self.s_vol_musica.set(self.vol_musica)
        self.lv_vol_musica.config(text=self.f_vol_musica(self.vol_musica))
        self.chave_norm.on = self.normalizar_voz
        self.chave_norm.desenhar()
        self.chave_duck.on = self.auto_ducking
        self.chave_duck.desenhar()
        self.chave_ext.on = self.estender_video
        self.chave_ext.desenhar()
        self.chave_gpu.on = self.usar_gpu
        self.chave_gpu.desenhar()

        nomes_z = [e[0] for e in EFEITOS_ZOOM]
        if dados.get("zoom_efeito") in nomes_z:
            self.zoom_efeito = nomes_z.index(dados["zoom_efeito"])
        try:
            self.zoom_intensidade = min(max(float(dados.get("zoom_intensidade", self.zoom_intensidade)), 0.02), 0.25)
            self.zoom_dur = min(max(float(dados.get("zoom_dur", self.zoom_dur)), 0.3), 3.0)
        except (TypeError, ValueError):
            pass
        self.chips_zoom.set(self.zoom_efeito)
        self.lbl_zoom_desc.config(text=EFEITOS_ZOOM[self.zoom_efeito][1])
        self.s_zoom_int.set(self.zoom_intensidade)
        self.lv_zoom_int.config(text=self.f_zoom_int(self.zoom_intensidade))
        self.s_zoom_dur.set(self.zoom_dur)
        self.lv_zoom_dur.config(text=self.f_zoom_dur(self.zoom_dur))

        self._atualizar_lista_videos()
        self._atualizar_thumbs_videos()
        self._atualizar_lista_musicas()
        self._atualizar_thumbs_musicas()

        if self.musicas:
            self._montar_musicas()

        if self.videos:
            self._ocupar(True, "Restaurando projeto...")
            threading.Thread(
                target=self._t_restaurar_projeto_videos,
                args=(list(self.videos), dados),
                daemon=True
            ).start()
        else:
            self._limpar_video()
            self.set_status(f"Projeto carregado: {os.path.basename(caminho)}")

    def _t_restaurar_projeto_videos(self, lista, dados):
        self._t_montar_videos(lista)
        def _aplicar_pos_carga():
            if self.ocupado:
                self.root.after(150, _aplicar_pos_carga)
                return
            self.vid_ini = float(dados.get("vid_ini", 0.0))
            self.vid_fim = dados.get("vid_fim", None)
            self.musica_ini = float(dados.get("musica_ini", 0.0))
            self.musica_fim = dados.get("musica_fim", None)
            for _k, _nome in enumerate(("audio2", "audio3")):
                a2 = dados.get(_nome)
                if isinstance(a2, dict) and a2.get("arquivo") and os.path.exists(a2["arquivo"]):
                    self.audios_x[_k] = {"arquivo": a2["arquivo"], "ini": float(a2.get("ini", 0.0)),
                                         "fim": a2.get("fim"), "off": float(a2.get("off", 0.0)),
                                         "dur": float(a2.get("dur", 0.0)), "picos": [],
                                         "vol": float(a2.get("vol", 1.0))}
                    threading.Thread(target=self._t_audio_x, args=(_k, a2["arquivo"]), daemon=True).start()
            self._ax_ajustar_altura()
            self._ax_rotulo()
            self.webcam_n = dados.get("webcam_n", None)
            self.shorts_legenda_y = float(dados.get("shorts_legenda_y", 0.78))
            self.shorts_titulo_y = float(dados.get("shorts_titulo_y", 0.03))
            SHORTS_IMAGENS[:] = [i for i in (dados.get("shorts_imagens") or [])
                                 if isinstance(i, dict) and os.path.isfile(i.get("arq", ""))]
            self.shorts_webcam_y = float(dados.get("shorts_webcam_y", 0.0))
            self.shorts_tela = _modo_tela(dados.get("shorts_tela"))
            self._tela_short_pintar()
            wc = dados.get("whisper_cache", {})
            if isinstance(wc, dict):
                self._whisper_cache.update(wc)
            wm = dados.get("whisper_modelos", {})
            if isinstance(wm, dict):
                self._whisper_modelos.update(wm)
            wi = dados.get("whisper_idiomas", {})
            if isinstance(wi, dict):
                self._whisper_idiomas.update(wi)
            sil = dados.get("silencios", None)
            tr = dados.get("trechos", [])
            if sil is not None:
                self.silencios = [tuple(x) for x in sil]
                self.lista.delete(0, "end")
                for i, (a, b) in enumerate(self.silencios, 1):
                    self.lista.insert("end", f"{i:<3} {tempo_curto(a, 1)}→{tempo_curto(b, 1)} {b - a:.1f}s")
            if tr:
                self.trechos = [tuple(x) for x in tr]
                self._atualizar_apos_corte_manual()
            dest = dados.get("destaques", [])
            if dest:
                self._pos_destaques([tuple(x) for x in dest], dados.get("dest_textos", []),
                                    dados.get("dest_motivos"))
            self._desenhar_timeline()
            self.set_status("Projeto restaurado com sucesso!")
        self.q.put(_aplicar_pos_carga)


def _reabrir_com_python_compativel():
    """Windows + Python 3.14+: se existir Python 3.12/3.13/3.11 instalado, reabre o app com ele.
    Retorna True se o novo processo foi iniciado (o atual deve encerrar)."""
    try:
        if os.name != "nt" or sys.version_info[:2] < (3, 14):
            return False
        if os.environ.get("SILENCIOCUT_RELAUNCHED") == "1":
            return False
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        for ver in ("3.12", "3.13", "3.11"):
            try:
                r = subprocess.run(["py", "-" + ver, "-c", "import sys;print(sys.executable)"],
                                   capture_output=True, text=True, timeout=20,
                                   creationflags=flags)
            except Exception:
                continue
            exe = (r.stdout or "").strip().splitlines()[-1:] 
            if r.returncode != 0 or not exe:
                continue
            exe = exe[0]
            # prefere pythonw.exe (sem janela de console)
            pw = os.path.join(os.path.dirname(exe), "pythonw.exe")
            if os.path.exists(pw):
                exe = pw
            env = dict(os.environ, SILENCIOCUT_RELAUNCHED="1")
            subprocess.Popen([exe, os.path.abspath(sys.argv[0])] + sys.argv[1:], env=env,
                             cwd=os.path.dirname(os.path.abspath(sys.argv[0])) or None)
            return True
    except Exception:
        pass
    return False


def main():
    if _reabrir_com_python_compativel():
        return
    preparar_path()
    registrar_fontes_usuario()
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    log.info("SilencioCut iniciado")
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.critical("Erro fatal ao iniciar", exc_info=True)
        traceback.print_exc()
        input("\nPressione Enter para fechar...")
