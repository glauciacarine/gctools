import re
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

import imageio_ffmpeg
from PIL import Image

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# No Windows, evita que uma janela preta apareça a cada tarefa
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# O formato mais aceito: vídeo H.264 e áudio AAC. O filtro deixa a largura e a
# altura com números pares, como esse formato exige.
TAMANHO_PAR = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
VIDEO_H264 = ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
AUDIO_AAC = ["-c:a", "aac", "-b:a", "192k"]
PARA_MP4 = ["-movflags", "+faststart"]

# Pega o primeiro vídeo (sem contar a imagem de capa) e o primeiro áudio, se houver
PRINCIPAIS = ["-map", "0:V:0", "-map", "0:a:0?"]


class Cancelado(Exception):
    """Avisa que a pessoa clicou em Cancelar."""


@dataclass
class Video:
    duracao: float
    largura: int
    altura: int
    tem_audio: bool


class Tarefa:
    """Roda o FFmpeg, acompanha o progresso (de 0 a 1) e permite cancelar."""

    def __init__(self):
        self.progresso = 0.0
        self.cancelada = False
        self.processo = None

    def cancelar(self):
        self.cancelada = True
        if self.processo:
            self.processo.kill()

    def rodar(self, argumentos, duracao, pasta=None):
        comando = [FFMPEG, "-y", "-nostdin", "-loglevel", "error"]
        comando += ["-progress", "pipe:1", *map(str, argumentos)]

        with TemporaryFile() as erros:
            with subprocess.Popen(
                comando,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=erros,
                encoding="utf-8",
                errors="replace",
                cwd=pasta,
                creationflags=SEM_JANELA,
            ) as self.processo:
                if self.cancelada:
                    self.processo.kill()
                # O FFmpeg informa até que ponto do vídeo já chegou
                for linha in self.processo.stdout:
                    achado = re.match(r"out_time_us=(\d+)", linha)
                    if achado and duracao:
                        feito = int(achado[1]) / 1_000_000 / duracao
                        self.progresso = min(feito, 1.0)

            if self.cancelada:
                raise Cancelado
            if self.processo.returncode != 0:
                erros.seek(0)
                linhas = erros.read().decode("utf-8", "replace").strip().splitlines()
                detalhe = linhas[-1] if linhas else "sem detalhes"
                raise ValueError(f"o FFmpeg não conseguiu terminar. Detalhe: {detalhe}")


@contextmanager
def salvar_com_seguranca(destino, originais):
    """Grava com nome provisório e só troca para o nome final se der tudo certo."""
    destino = Path(destino)
    if destino.resolve() in [Path(original).resolve() for original in originais]:
        raise ValueError("o arquivo novo não pode substituir o original.")

    provisorio = destino.with_name(f"{destino.stem}.parcial{destino.suffix}")
    try:
        yield provisorio
        provisorio.replace(destino)
    finally:
        provisorio.unlink(missing_ok=True)


def ler_video(arquivo):
    """Descobre a duração, o tamanho e se o vídeo tem som."""
    resposta = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostdin", "-i", str(arquivo)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        creationflags=SEM_JANELA,
    ).stderr

    nome = Path(arquivo).name
    video = re.search(r"Stream #0:.*Video: (?!.*attached pic).*?(\d{2,5})x(\d{2,5})", resposta)
    if not video:
        raise ValueError(f"{nome} não é um vídeo que eu consiga abrir.")
    largura, altura = int(video[1]), int(video[2])

    # Vídeos de celular em pé são gravados deitados, com um aviso para girar
    giro = re.search(r"rotation of (-?\d+)", resposta)
    if giro and abs(int(giro[1])) in (90, 270):
        largura, altura = altura, largura

    tempo = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", resposta)
    duracao = 0.0
    if tempo:
        duracao = int(tempo[1]) * 3600 + int(tempo[2]) * 60 + float(tempo[3])
    return Video(duracao, largura, altura, "Audio:" in resposta)


def ver_momento(arquivo, segundos, duracao, largura, altura):
    """Pega a imagem que aparece no vídeo em um certo momento."""
    ajuste = f"scale=iw*sar:ih,scale={largura}:{altura}:force_original_aspect_ratio=decrease"
    # Bem no finalzinho pode não haver imagem, então tenta um pouco antes
    for momento in (segundos, duracao - 0.2, duracao - 1, 0):
        dados = subprocess.run(
            [FFMPEG, "-nostdin", "-loglevel", "error"]
            + ["-ss", str(max(min(momento, segundos), 0)), "-i", str(arquivo)]
            + ["-map", "0:V:0", "-frames:v", "1", "-vf", ajuste]
            + ["-f", "image2pipe", "-c:v", "ppm", "pipe:1"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            creationflags=SEM_JANELA,
        ).stdout
        if dados:
            return Image.open(BytesIO(dados))
    raise ValueError("não consegui mostrar a imagem deste momento.")


def ler_tempo(texto):
    """Transforma "00:01:30", "1:30" ou "90" em segundos."""
    partes = texto.strip().replace(",", ".").split(":")
    if len(partes) > 3 or not all(re.fullmatch(r"\d+(\.\d+)?", p) for p in partes):
        raise ValueError("escreva o tempo assim: 00:01:30")
    segundos = 0.0
    for parte in partes:
        segundos = segundos * 60 + float(parte)
    return segundos


def escrever_tempo(segundos):
    """Transforma 90 em "00:01:30"."""
    segundos = int(segundos)
    return f"{segundos // 3600:02}:{segundos // 60 % 60:02}:{segundos % 60:02}"


# ---------- As seis ferramentas ----------


def cortar(tarefa, arquivo, inicio, fim, destino):
    """Salva só o trecho entre o início e o fim."""
    video = ler_video(arquivo)
    comeco, final = ler_tempo(inicio), ler_tempo(fim)
    if final <= comeco:
        raise ValueError("o fim precisa vir depois do começo.")
    # Aceita até 1 segundo a mais, porque a duração mostrada é arredondada
    if video.duracao and final > video.duracao + 1:
        raise ValueError(f"o vídeo termina em {escrever_tempo(video.duracao)}.")

    trecho = final - comeco
    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        tarefa.rodar(
            ["-ss", comeco, "-i", arquivo, "-t", trecho, *PRINCIPAIS]
            + ["-vf", TAMANHO_PAR, *VIDEO_H264, "-crf", "20"]
            + [*AUDIO_AAC, *PARA_MP4, provisorio],
            trecho,
        )
    return destino


def juntar(tarefa, arquivos, destino):
    """Junta os vídeos na ordem da lista, no tamanho do primeiro."""
    videos = [ler_video(arquivo) for arquivo in arquivos]
    largura = videos[0].largura // 2 * 2
    altura = videos[0].altura // 2 * 2

    entradas, filtros, ordem = [], [], ""
    for arquivo in arquivos:
        entradas += ["-i", arquivo]

    proxima = len(arquivos)
    for i, video in enumerate(videos):
        # Ajusta cada vídeo ao tamanho do primeiro, com faixas pretas se precisar
        filtros.append(
            f"[{i}:V:0]scale=iw*sar:ih,"
            f"scale={largura}:{altura}:force_original_aspect_ratio=decrease,"
            f"pad={largura}:{altura}:(ow-iw)/2:(oh-ih)/2,"
            f"setsar=1,fps=30,format=yuv420p[v{i}]"
        )
        som = f"{i}:a:0"
        if not video.tem_audio:
            # Um vídeo mudo recebe silêncio, para o som dos outros não sair do lugar
            entradas += ["-f", "lavfi", "-t", video.duracao or 1]
            entradas += ["-i", "anullsrc=r=48000:cl=stereo"]
            som = f"{proxima}:a:0"
            proxima += 1
        filtros.append(
            f"[{som}]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]"
        )
        ordem += f"[v{i}][a{i}]"
    filtros.append(f"{ordem}concat=n={len(videos)}:v=1:a=1[v][a]")

    with salvar_com_seguranca(destino, arquivos) as provisorio:
        tarefa.rodar(
            [*entradas, "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]"]
            + [*VIDEO_H264, "-crf", "20", *AUDIO_AAC, *PARA_MP4, provisorio],
            sum(video.duracao for video in videos),
        )
    return destino


def converter(tarefa, arquivo, destino):
    """Converte para MP4, MKV ou WEBM, conforme o final do nome do destino."""
    video = ler_video(arquivo)
    if Path(destino).suffix.lower() == ".webm":
        formato = ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-pix_fmt", "yuv420p"]
        formato += ["-deadline", "realtime", "-cpu-used", "5", "-row-mt", "1"]
        formato += ["-c:a", "libopus", "-b:a", "128k", "-ac", "2"]
    else:
        formato = [*VIDEO_H264, "-crf", "20", *AUDIO_AAC]
        if Path(destino).suffix.lower() == ".mp4":
            formato += PARA_MP4

    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        tarefa.rodar(
            ["-i", arquivo, *PRINCIPAIS, "-vf", TAMANHO_PAR, *formato, provisorio],
            video.duracao,
        )
    return destino


def comprimir(tarefa, arquivo, lado_menor, qualidade, destino):
    """Diminui o arquivo. Na qualidade, número maior quer dizer arquivo menor."""
    video = ler_video(arquivo)
    # Reduz a imagem só se ela for maior que o limite
    escala = min(1, lado_menor / min(video.largura, video.altura))
    largura = max(round(video.largura * escala / 2) * 2, 2)
    altura = max(round(video.altura * escala / 2) * 2, 2)

    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        tarefa.rodar(
            ["-i", arquivo, *PRINCIPAIS, "-vf", f"scale={largura}:{altura}"]
            + ["-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p"]
            + ["-crf", qualidade, "-c:a", "aac", "-b:a", "128k", "-ac", "2"]
            + [*PARA_MP4, provisorio],
            video.duracao,
        )
        if provisorio.stat().st_size > Path(arquivo).stat().st_size * 0.95:
            raise ValueError("este vídeo já está compacto. Tente a opção Arquivo menor.")
    return destino


def extrair_audio(tarefa, arquivo, destino):
    """Salva só o som do vídeo, em MP3."""
    video = ler_video(arquivo)
    if not video.tem_audio:
        raise ValueError("este vídeo não tem som.")
    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        tarefa.rodar(
            ["-i", arquivo, "-map", "0:a:0", "-c:a", "libmp3lame", "-q:a", "2", provisorio],
            video.duracao,
        )
    return destino


def colocar_legenda(tarefa, arquivo, legenda, destino):
    """Em MP4, a legenda fica fixa na imagem. Em MKV, dá para ligar e desligar."""
    video = ler_video(arquivo)
    with TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
        # Usa uma cópia com nome simples, porque o FFmpeg estranha alguns caminhos
        copia = f"legenda{Path(legenda).suffix.lower()}"
        (Path(pasta) / copia).write_text(ler_legenda(legenda), encoding="utf-8")

        if Path(destino).suffix.lower() == ".mkv":
            argumentos = ["-i", copia, *PRINCIPAIS, "-map", "1:s:0", "-c", "copy"]
            argumentos += ["-c:s", "srt", "-metadata:s:s:0", "language=por"]
            argumentos += ["-disposition:s:0", "default"]
        else:
            argumentos = [*PRINCIPAIS, "-vf", f"{TAMANHO_PAR},subtitles={copia}"]
            argumentos += [*VIDEO_H264, "-crf", "20", *AUDIO_AAC, *PARA_MP4]

        with salvar_com_seguranca(destino, [arquivo]) as provisorio:
            tarefa.rodar(
                ["-i", Path(arquivo).resolve(), *argumentos, provisorio.resolve()],
                video.duracao,
                pasta,
            )
    return destino


def ler_legenda(arquivo):
    """Lê a legenda com os acentos certos, mesmo em arquivos antigos."""
    dados = Path(arquivo).read_bytes()
    if dados.startswith((b"\xff\xfe", b"\xfe\xff")):
        return dados.decode("utf-16")
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("cp1252", errors="replace")