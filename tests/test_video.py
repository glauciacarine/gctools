import subprocess

import pytest

from core.video.ferramentas import (
    FFMPEG,
    Cancelado,
    Tarefa,
    converter,
    escrever_tempo,
    extrair_audio,
    juntar,
    ler_tempo,
    ler_video,
)


@pytest.fixture
def video(tmp_path):
    """Cria um vídeo colorido de 2 segundos, com som."""
    arquivo = tmp_path / "video.mp4"
    subprocess.run(
        [FFMPEG, "-loglevel", "error"]
        + ["-f", "lavfi", "-i", "testsrc=size=320x240:duration=2"]
        + ["-f", "lavfi", "-i", "sine=duration=2", str(arquivo)],
        check=True,
    )
    return arquivo


def test_ler_e_escrever_tempo():
    assert ler_tempo("00:01:30") == ler_tempo("1:30") == ler_tempo("90") == 90
    assert escrever_tempo(3725) == "01:02:05"


def test_tempo_errado_avisa():
    with pytest.raises(ValueError):
        ler_tempo("um minuto")


def test_ler_os_dados_do_video(video):
    dados = ler_video(video)
    assert (dados.largura, dados.altura, dados.tem_audio) == (320, 240, True)
    assert dados.duracao == pytest.approx(2, abs=0.1)


def test_juntar_soma_as_duracoes(video, tmp_path):
    novo = juntar(Tarefa(), [video, video], tmp_path / "novo.mp4")
    assert ler_video(novo).duracao == pytest.approx(4, abs=0.2)


def test_converter_e_extrair_audio(video, tmp_path):
    assert ler_video(converter(Tarefa(), video, tmp_path / "novo.mkv")).largura == 320
    assert extrair_audio(Tarefa(), video, tmp_path / "som.mp3").stat().st_size > 0


def test_cancelar_nao_deixa_sobras(video, tmp_path):
    tarefa = Tarefa()
    tarefa.cancelar()

    with pytest.raises(Cancelado):
        converter(tarefa, video, tmp_path / "novo.mp4")

    assert list(tmp_path.iterdir()) == [video]