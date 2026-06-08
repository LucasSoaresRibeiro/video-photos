# 🎬 Screensaver Parallax — Formato Vertical 9:16
### Meninas da Palavra · Encontro Maio 2025

Gera um vídeo estilo **Apple TV Screensaver** com efeito **parallax cinematográfico**,
no formato **vertical 1080×1920 (9:16)** para celular/Reels/Stories.

---

## 📦 Instalação

Instale as dependências com um único comando:

```bash
pip install moviepy opencv-python numpy Pillow tqdm
```

> **Requer Python 3.8+**  
> Se tiver problemas com moviepy e ffmpeg: `pip install moviepy[optional]`

---

## 🚀 Uso Rápido

```bash
python screensaver_parallax.py
```

O script já vem configurado com o caminho da pasta do evento:
```
G:\Meu Drive\Job&Design\IBMaranata\Meninas da Palavra\arquivos\2605-encontro-maio
```

---

## ⚙️ Parâmetros Opcionais

| Parâmetro | Atalho | Padrão | Descrição |
|-----------|--------|--------|-----------|
| `--input` | `-i` | pasta padrão | Pasta com fotos e vídeos |
| `--output` | `-o` | `output_meninas_palavra.mp4` | Arquivo de saída |
| `--duration` | `-d` | `90` | Duração total em segundos |
| `--width` | `-W` | `1080` | Largura (pixels) |
| `--height` | `-H` | `1920` | Altura (pixels) — formato vertical |
| `--fps` | `-f` | `30` | Frames por segundo |
| `--speed` | `-s` | `1.0` | Velocidade (0.5=lento · 1.0=normal · 2.0=rápido) |
| `--music` | `-m` | nenhuma | Caminho para música de fundo |

### Exemplos

```bash
# Vídeo de 2 minutos com música
python screensaver_parallax.py --duration 120 --music "trilha.mp3"

# Movimento mais lento e suave
python screensaver_parallax.py --speed 0.6

# Pasta diferente, saída customizada
python screensaver_parallax.py \
  --input "C:/fotos/evento" \
  --output "video_final.mp4" \
  --duration 60

# 4K vertical (se tiver hardware potente)
python screensaver_parallax.py --width 2160 --height 3840
```

---

## 🎨 Efeitos Aplicados

### 1. Movimento Flutuante (Screensaver Style)
- Fotos aparecem com **moldura branca** e **sombra suave**
- Se deslocam em **direções únicas** por camada (horizontal, vertical, diagonal)
- **Fade in/out** ao trocar imagens (a cada 8–15 segundos por foto)

### 2. Parallax por Camadas
| Camada | Profundidade | Tamanho | Velocidade |
|--------|-------------|---------|------------|
| Fundo | Distante | 55% da tela | Lenta |
| Meio | Médio | 65% da tela | Média |
| Frente | Próximo | 70% da tela | Rápida |

### 3. Efeitos Adicionais
- **Background Bokeh**: a própria foto serve de fundo com blur extremo + escurecimento
- **Zoom sinusoidal**: respira levemente (±3%)
- **Vinheta cinemática**: bordas suavemente escurecidas
- **Fade global**: 1.5s de fade in e fade out no início/fim do vídeo

---

## 📐 Formato de Saída

| Propriedade | Valor |
|-------------|-------|
| Resolução | **1080 × 1920 px** |
| Proporção | **9:16** (vertical para celular) |
| Codec | H.264 (libx264) |
| Bitrate | 8 Mbps |
| Áudio | AAC (se música fornecida) |
| Compatível | Instagram Reels, TikTok, WhatsApp Status, YouTube Shorts |

---

## 🗂️ Arquivos Suportados

**Imagens:** `.jpg` `.jpeg` `.png` `.webp` `.bmp` `.tiff`  
**Vídeos:** `.mp4` `.mov` `.avi` `.mkv` `.m4v`  
*(Vídeos: o frame do meio é extraído e usado como foto)*

---

## ⚠️ Notas Importantes

- **Tempo de renderização**: ~2–5 minutos para 90 segundos em 1080p (depende do hardware)
- **RAM necessária**: ~2–4 GB para 1080p
- O arquivo temporário `*_tmp.mp4` é criado e apagado automaticamente
- Se a exportação falhar, um arquivo `*_raw.mp4` de fallback é salvo

---

## 🛠️ Solução de Problemas

**MoviePy não encontra o ffmpeg:**
```bash
pip install imageio[ffmpeg]
python -c "import imageio; imageio.plugins.ffmpeg.download()"
```

**Erro de memória (RAM):**
Reduza a resolução ou o número de camadas simultâneas no código (variável `N_LAYERS`).

**Vídeo saiu escuro:**
Aumente o valor de `alpha_fade` ou reduza o `alpha=0.55` na função `create_background`.
