"""
╔══════════════════════════════════════════════════════════════════╗
║         SCREENSAVER PARALLAX VIDEO GENERATOR                     ║
║         Formato: VERTICAL 9:16 para celular (1080x1920)          ║
║         Estilo: Apple TV Screensaver + Parallax Cinematográfico   ║
╚══════════════════════════════════════════════════════════════════╝

Dependências:
    pip install moviepy opencv-python numpy Pillow tqdm

Uso:
    python screensaver_parallax.py

    Ou com argumentos customizados:
    python screensaver_parallax.py \
        --input "G:/Meu Drive/..." \
        --output "output.mp4" \
        --duration 18 \
        --width 1080 \
        --height 1920 \
        --fps 30 \
        --music "musica.mp3"
"""

import os
import sys
import argparse
import warnings
warnings.filterwarnings("ignore")

import cv2
import numpy as np
from PIL import Image
from tqdm import tqdm

try:
    from moviepy.editor import (
        ImageClip, VideoFileClip, CompositeVideoClip,
        AudioFileClip, concatenate_videoclips, ColorClip
    )
    from moviepy.video.fx.all import fadein, fadeout
except ImportError:
    print("❌ moviepy não encontrado. Instale com: pip install moviepy")
    sys.exit(1)


# ─────────────────────────────────────────────
#  CONFIGURAÇÕES PADRÃO
# ─────────────────────────────────────────────
DEFAULT_INPUT = r"G:\Meu Drive\Job&Design\IBMaranata\Meninas da Palavra\arquivos\2605-encontro-maio"
DEFAULT_OUTPUT = "output_meninas_palavra.mp4"
DEFAULT_TRAVERSE = 18.0      # segundos para a camada frontal cruzar a tela
PHOTO_SPACING_RATIO = 1.05   # distância vertical entre entradas (1.0 = sem sobreposição)
DEFAULT_WIDTH = 1080         # largura vertical (9:16)
DEFAULT_HEIGHT = 1920        # altura vertical (9:16)
DEFAULT_FPS = 30
DEFAULT_SPEED = 1.0          # multiplicador de velocidade (1.0 = padrão)
DEFAULT_MUSIC = None         # caminho para música de fundo (opcional)

SUPPORTED_IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
SUPPORTED_VIDEOS = {".mp4", ".mov", ".avi", ".mkv", ".m4v"}


# ─────────────────────────────────────────────
#  1. CARREGAR MÍDIA
# ─────────────────────────────────────────────
def load_media(input_path: str) -> dict:
    """
    Carrega todos os arquivos de mídia de uma pasta.
    Retorna dict com listas separadas de imagens e vídeos.
    """
    images, videos = [], []

    if not os.path.isdir(input_path):
        print(f"❌ Pasta não encontrada: {input_path}")
        sys.exit(1)

    for fname in sorted(os.listdir(input_path)):
        fpath = os.path.join(input_path, fname)
        ext = os.path.splitext(fname)[1].lower()
        if ext in SUPPORTED_IMAGES:
            images.append(fpath)
        elif ext in SUPPORTED_VIDEOS:
            videos.append(fpath)

    print(f"📂 Pasta: {input_path}")
    print(f"   🖼️  Imagens encontradas : {len(images)}")
    print(f"   🎬 Vídeos encontrados  : {len(videos)}")

    if not images and not videos:
        print("❌ Nenhuma mídia encontrada na pasta.")
        sys.exit(1)

    return {"images": images, "videos": videos}


# ─────────────────────────────────────────────
#  2. PREPARAR FRAME DE IMAGEM
# ─────────────────────────────────────────────
def prepare_image(path: str, target_w: int, target_h: int) -> np.ndarray:
    """Carrega, redimensiona (cover crop) e retorna RGB no tamanho exato."""
    try:
        img = Image.open(path).convert("RGB")
    except Exception as e:
        print(f"⚠️  Erro ao abrir {path}: {e}")
        return None

    img_w, img_h = img.size
    aspect = img_w / img_h
    canvas_aspect = target_w / target_h

    if aspect > canvas_aspect:
        new_h = target_h
        new_w = int(new_h * aspect)
    else:
        new_w = target_w
        new_h = int(new_w / aspect)

    img = img.resize((new_w, new_h), Image.BILINEAR)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    img = img.crop((left, top, left + target_w, top + target_h))
    return np.array(img)


# ─────────────────────────────────────────────
#  3. CRIAR BACKGROUND BOKEH / GRADIENTE
# ─────────────────────────────────────────────
def create_background(width: int, height: int,
                       img_array: np.ndarray = None) -> np.ndarray:
    """Cria fundo bokeh (pré-calculado uma vez)."""
    if img_array is not None:
        small = cv2.resize(img_array, (width // 4, height // 4), interpolation=cv2.INTER_LINEAR)
        blurred = cv2.GaussianBlur(small, (0, 0), sigmaX=12, sigmaY=12)
        bg = cv2.resize(blurred, (width, height), interpolation=cv2.INTER_LINEAR)
        return (bg * 0.45).astype(np.uint8)
    bg = np.zeros((height, width, 3), dtype=np.uint8)
    ys = np.linspace(10, 15, height, dtype=np.uint8)
    gs = np.linspace(5, 15, height, dtype=np.uint8)
    bs = np.linspace(20, 50, height, dtype=np.uint8)
    bg[:, :, 0] = ys[:, None]
    bg[:, :, 1] = gs[:, None]
    bg[:, :, 2] = bs[:, None]
    return bg


# ─────────────────────────────────────────────
#  5. ADICIONAR MOLDURA / SOMBRA
# ─────────────────────────────────────────────
def add_frame_shadow(img_array: np.ndarray,
                     frame_color: tuple = (255, 255, 255),
                     frame_thickness: int = 5,
                     shadow_offset: int = 6) -> np.ndarray:
    """Adiciona moldura branca e sombra leve (pré-calculado uma vez)."""
    h, w = img_array.shape[:2]
    pad = frame_thickness + shadow_offset + 2
    canvas_h = h + pad * 2
    canvas_w = w + pad * 2
    canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)

    sx, sy = pad + shadow_offset, pad + shadow_offset
    canvas[sy:sy + h, sx:sx + w, :3] = 20
    canvas[sy:sy + h, sx:sx + w, 3] = 70

    fx, fy = pad - frame_thickness, pad - frame_thickness
    fw, fh = w + frame_thickness * 2, h + frame_thickness * 2
    canvas[fy:fy + fh, fx:fx + fw, :3] = frame_color
    canvas[fy:fy + fh, fx:fx + fw, 3] = 255

    canvas[pad:pad + h, pad:pad + w, :3] = img_array
    canvas[pad:pad + h, pad:pad + w, 3] = 255
    return canvas


# ─────────────────────────────────────────────
#  6. COMPOSIÇÃO ALPHA (blend com fundo)
# ─────────────────────────────────────────────
def alpha_composite_inplace(background: np.ndarray, overlay: np.ndarray,
                           pos_x: int, pos_y: int) -> None:
    """Compõe RGBA sobre fundo RGB in-place (sem cópia do canvas)."""
    bg_h, bg_w = background.shape[:2]
    ov_h, ov_w = overlay.shape[:2]

    x1d = max(0, pos_x)
    y1d = max(0, pos_y)
    x2d = min(bg_w, pos_x + ov_w)
    y2d = min(bg_h, pos_y + ov_h)
    if x2d <= x1d or y2d <= y1d:
        return

    x1s, y1s = x1d - pos_x, y1d - pos_y
    x2s = x1s + (x2d - x1d)
    y2s = y1s + (y2d - y1d)

    ov = overlay[y1s:y2s, x1s:x2s]
    alpha = ov[:, :, 3:4].astype(np.float32) * (1.0 / 255.0)
    bg = background[y1d:y2d, x1d:x2d]
    np.copyto(bg, (ov[:, :, :3].astype(np.float32) * alpha +
                   bg.astype(np.float32) * (1.0 - alpha)).astype(np.uint8))


# ─────────────────────────────────────────────
#  4. HELPERS DE ANIMAÇÃO
# ─────────────────────────────────────────────
_vignette_mul_cache = {}

def _make_vignette_multiplier(width: int, height: int) -> np.ndarray:
    """Multiplicador de vinheta pré-calculado (float32, shape H×W×1)."""
    key = (width, height)
    if key not in _vignette_mul_cache:
        Y, X = np.ogrid[:height, :width]
        cx, cy = width / 2, height / 2
        dist = np.sqrt(((X - cx) / cx) ** 2 + ((Y - cy) / cy) ** 2)
        mul = 1.0 - np.clip(dist, 0, 1) * 0.35
        _vignette_mul_cache[key] = mul.astype(np.float32)[:, :, None]
    return _vignette_mul_cache[key]


def _photo_size_for_depth(width: int, depth: int) -> tuple[int, int]:
    """Tamanho da foto por profundidade (fundo maior, frente menor)."""
    ratios = {0: 0.54, 1: 0.44, 2: 0.34}
    pw = int(width * ratios.get(depth, 0.44))
    ph = int(pw * 1.3)
    return pw, ph


# Fatores de velocidade por camada parallax (fundo lento → frente rápido)
LAYER_SPEED_FACTOR = {0: 0.55, 1: 0.78, 2: 1.0}
DEPTH_X_OFFSET = {0: 0.10, 1: 0.05, 2: 0.0}


def _photo_y_at_time(
    height: int, fh: int, layer_speed: float, enter_time: float, t: float
) -> int | None:
    """
    Traçado vertical de uma foto:
      - Antes de enter_time: abaixo da tela, subindo até encostar na base
      - Depois: sobe linearmente até sair completamente pelo topo
    Retorna None se a foto está totalmente fora da área visível.
    """
    if layer_speed <= 0:
        return None

    bottom_enter_y = height - fh  # base da foto encosta no rodapé do frame

    if t < enter_time:
        py = bottom_enter_y + layer_speed * (enter_time - t)
    else:
        py = bottom_enter_y - layer_speed * (t - enter_time)

    # Totalmente abaixo ou acima → não desenhar
    if py >= height or py + fh <= 0:
        return None
    return int(py)


# ─────────────────────────────────────────────
#  5. GERAR ANIMAÇÃO SCREENSAVER
# ─────────────────────────────────────────────
def create_screensaver_animation(
    media: dict,
    traverse_seconds: float,
    width: int,
    height: int,
    fps: int,
    speed: float,
    output_path: str,
    music_path: str = None,
    max_photos: int = None,
):
    """
    Pipeline principal:
    1. Prepara todas as mídias
    2. Distribui em camadas parallax
    3. Renderiza frame a frame
    4. Exporta vídeo final
    """
    all_images = media["images"]
    # Para vídeos, extrair frames como imagens
    for vpath in media["videos"]:
        try:
            cap = cv2.VideoCapture(vpath)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            mid_frame = total_frames // 2
            cap.set(cv2.CAP_PROP_POS_FRAMES, mid_frame)
            ret, frame = cap.read()
            if ret:
                # Salvar frame temporário
                tmp_path = vpath + "_thumb.jpg"
                cv2.imwrite(tmp_path, frame)
                all_images.append(tmp_path)
            cap.release()
        except Exception as e:
            print(f"⚠️  Erro ao processar vídeo {vpath}: {e}")

    if not all_images:
        print("❌ Nenhuma imagem disponível para animação.")
        sys.exit(1)

    if max_photos and max_photos > 0:
        all_images = all_images[:max_photos]

    print(f"\n🎬 Iniciando renderização...")
    print(f"   📐 Resolução : {width}x{height} (Vertical 9:16)")
    print(f"   🎞️  FPS       : {fps}")
    print(f"   🖼️  Mídias    : {len(all_images)} arquivos")

    # Profundidade só altera escala visual (parallax estático)
    depth_cycle = [0, 1, 2]

    # Pré-processar assets (foto + moldura) uma única vez
    print("\n📦 Pré-processando imagens...")
    photo_assets = []
    max_framed_h = 0
    max_framed_w = 0

    for i, img_path in enumerate(tqdm(all_images)):
        depth = depth_cycle[i % 3]
        photo_w, photo_h = _photo_size_for_depth(width, depth)
        arr = prepare_image(img_path, photo_w, photo_h)
        if arr is None:
            continue
        framed = add_frame_shadow(arr)
        fh, fw = framed.shape[:2]
        max_framed_h = max(max_framed_h, fh)
        max_framed_w = max(max_framed_w, fw)
        photo_assets.append({
            "rgba": framed,
            "fw": fw,
            "fh": fh,
            "depth": depth,
            "col": i % 2,
            "speed_factor": LAYER_SPEED_FACTOR[depth],
        })

    if not photo_assets:
        print("❌ Falha ao carregar imagens.")
        sys.exit(1)

    n = len(photo_assets)
    slot = int(max_framed_h * PHOTO_SPACING_RATIO)

    # Velocidade fixa: camada frontal cruza a tela em traverse_seconds (não depende de n)
    base_scroll_speed = ((height + max_framed_h) / traverse_seconds) * speed

    # Intervalo fixo entre entradas — densidade constante, mais fotos = vídeo mais longo
    stagger = slot / base_scroll_speed

    col_x = [int(width * 0.05), int(width * 0.48)]

    layer_starts = []
    for i, asset in enumerate(photo_assets):
        depth = asset["depth"]
        col = asset["col"]
        px = col_x[col] + int(width * DEPTH_X_OFFSET[depth])
        px = min(px, width - asset["fw"] - 10)
        enter_time = i * stagger
        layer_speed = base_scroll_speed * asset["speed_factor"]
        fh = asset["fh"]
        cross_time = (height + fh) / layer_speed
        exit_time = enter_time + cross_time
        layer_starts.append({
            "px": px,
            "enter_time": enter_time,
            "exit_time": exit_time,
            "asset_idx": i,
            "depth": depth,
            "speed_factor": asset["speed_factor"],
        })

    total_duration = max(layer["exit_time"] for layer in layer_starts)
    total_frames = max(1, int(np.ceil(total_duration * fps)))

    # Background e vinheta pré-calculados
    first_img = prepare_image(all_images[0], width // 4, height // 4)
    static_bg = create_background(width, height, first_img)
    vignette_mul = _make_vignette_multiplier(width, height)

    overlap_pct = max(0, (1.0 - PHOTO_SPACING_RATIO) * 100)
    spacing_note = (
        f"~{overlap_pct:.0f}% sobreposição"
        if PHOTO_SPACING_RATIO <= 1.0
        else f"~{(PHOTO_SPACING_RATIO - 1.0) * 100:.0f}% de folga"
    )
    print(f"   ⏱️  Duração total : {total_duration:.1f}s (até última foto sair)")
    print(f"   🚀 Velocidade base : {base_scroll_speed:.1f} px/s (camada frente)")
    print(f"   📏 Entrada fotos   : a cada {stagger:.1f}s ({spacing_note})")
    print(f"   📐 Tamanhos        : fundo 54% · meio 44% · frente 34%")
    print(f"   🎭 Parallax        : fundo {LAYER_SPEED_FACTOR[0]:.0%} · "
          f"meio {LAYER_SPEED_FACTOR[1]:.0%} · frente {LAYER_SPEED_FACTOR[2]:.0%}")

    # ── Renderizar frames ────────────────────────────────────
    print("\n🎨 Renderizando frames...")

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    tmp_video_path = output_path.replace(".mp4", "_tmp.mp4")
    out = cv2.VideoWriter(tmp_video_path, fourcc, fps, (width, height))

    for frame_idx in tqdm(range(total_frames), desc="Frames"):
        t = frame_idx / fps
        frame = static_bg.copy()

        # Compor fundo → frente (parallax por profundidade)
        layers_sorted = sorted(layer_starts, key=lambda x: x["depth"])

        for layer in layers_sorted:
            asset = photo_assets[layer["asset_idx"]]
            layer_speed = base_scroll_speed * layer["speed_factor"]
            py = _photo_y_at_time(
                height, asset["fh"], layer_speed, layer["enter_time"], t
            )
            if py is None:
                continue

            alpha_composite_inplace(frame, asset["rgba"], layer["px"], py)

        # Vinheta in-place
        np.multiply(frame, vignette_mul, out=frame, casting="unsafe")

        out.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

    out.release()
    print(f"\n✅ Vídeo bruto salvo: {tmp_video_path}")

    export_video(tmp_video_path, output_path, music_path, total_duration)

    # Limpar arquivo temporário
    if os.path.exists(tmp_video_path):
        os.remove(tmp_video_path)

    # Limpar thumbs temporários
    for vpath in media["videos"]:
        tmp = vpath + "_thumb.jpg"
        if os.path.exists(tmp):
            os.remove(tmp)


# ─────────────────────────────────────────────
#  6. EXPORTAR VÍDEO FINAL
# ─────────────────────────────────────────────
def export_video(tmp_path: str, output_path: str,
                 music_path: str = None, duration: float = None):
    """Finaliza o vídeo: adiciona áudio (se houver) e exporta."""
    print("\n🎞️  Finalizando e exportando vídeo...")

    if not music_path or not os.path.isfile(music_path):
        if music_path:
            print(f"   ⚠️  Arquivo de música não encontrado: {music_path}")
        import shutil
        shutil.move(tmp_path, output_path)
        print(f"\n🎉 Vídeo exportado com sucesso!")
        print(f"   📁 Arquivo : {os.path.abspath(output_path)}")
        print(f"   ⏱️  Duração : {duration:.1f}s")
        return

    try:
        video = VideoFileClip(tmp_path)
        print(f"   🎵 Adicionando música: {music_path}")
        audio = AudioFileClip(music_path)

        if audio.duration < video.duration:
            n_loops = int(np.ceil(video.duration / audio.duration))
            from moviepy.editor import concatenate_audioclips
            audio = concatenate_audioclips([audio] * n_loops)

        audio = audio.subclip(0, video.duration)
        from moviepy.audio.fx.all import audio_fadeout, audio_fadein
        audio = audio_fadein(audio, 2)
        audio = audio_fadeout(audio, 2)
        video = video.set_audio(audio)

        video.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            bitrate="8000k",
            preset="medium",
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
            logger="bar"
        )

        print(f"\n🎉 Vídeo exportado com sucesso!")
        print(f"   📁 Arquivo : {os.path.abspath(output_path)}")
        print(f"   📐 Formato : {int(video.w)}x{int(video.h)} (Vertical 9:16)")
        print(f"   ⏱️  Duração : {video.duration:.1f}s")
        video.close()

    except Exception as e:
        print(f"\n❌ Erro na exportação: {e}")
        import traceback
        traceback.print_exc()
        import shutil
        if os.path.exists(tmp_path):
            shutil.copy(tmp_path, output_path.replace(".mp4", "_raw.mp4"))
            print(f"   💾 Vídeo bruto salvo como fallback: {output_path.replace('.mp4', '_raw.mp4')}")


# ─────────────────────────────────────────────
#  9. ENTRY POINT
# ─────────────────────────────────────────────
def parse_args():
    parser = argparse.ArgumentParser(
        description="Screensaver Parallax Video Generator — Formato Vertical 9:16"
    )
    parser.add_argument(
        "--input", "-i",
        default=DEFAULT_INPUT,
        help="Pasta com fotos e vídeos"
    )
    parser.add_argument(
        "--output", "-o",
        default=DEFAULT_OUTPUT,
        help="Arquivo de saída (ex: output.mp4)"
    )
    parser.add_argument(
        "--duration", "-d",
        type=float,
        default=DEFAULT_TRAVERSE,
        help="Tempo de travessia de cada foto, camada frontal, em segundos (padrão: 18). "
             "A duração total do vídeo é calculada automaticamente."
    )
    parser.add_argument(
        "--width", "-W",
        type=int,
        default=DEFAULT_WIDTH,
        help="Largura do vídeo em pixels (padrão: 1080)"
    )
    parser.add_argument(
        "--height", "-H",
        type=int,
        default=DEFAULT_HEIGHT,
        help="Altura do vídeo em pixels (padrão: 1920)"
    )
    parser.add_argument(
        "--fps", "-f",
        type=int,
        default=DEFAULT_FPS,
        help="Frames por segundo (padrão: 30)"
    )
    parser.add_argument(
        "--speed", "-s",
        type=float,
        default=DEFAULT_SPEED,
        help="Velocidade de movimento 0.5=lento, 1.0=normal, 2.0=rápido"
    )
    parser.add_argument(
        "--music", "-m",
        default=DEFAULT_MUSIC,
        help="Caminho para arquivo de música de fundo (MP3, WAV, etc.)"
    )
    parser.add_argument(
        "--max-photos",
        type=int,
        default=None,
        help="Limitar número de fotos usadas (útil para testes)"
    )
    return parser.parse_args()


def main():
    print("""
╔══════════════════════════════════════════════════════╗
║   🎬 SCREENSAVER PARALLAX — Formato Vertical 9:16   ║
║   Meninas da Palavra · Encontro Maio 2025            ║
╚══════════════════════════════════════════════════════╝
""")
    args = parse_args()

    # Verificar dependências
    try:
        import cv2, numpy, PIL, moviepy, tqdm
    except ImportError as e:
        print(f"❌ Dependência faltando: {e}")
        print("   Instale com: pip install moviepy opencv-python numpy Pillow tqdm")
        sys.exit(1)

    # 1. Carregar mídia
    media = load_media(args.input)

    # 2. Gerar animação e exportar
    create_screensaver_animation(
        media=media,
        traverse_seconds=args.duration,
        width=args.width,
        height=args.height,
        fps=args.fps,
        speed=args.speed,
        output_path=args.output,
        music_path=args.music,
        max_photos=args.max_photos,
    )


if __name__ == "__main__":
    main()
