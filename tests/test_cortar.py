import subprocess

import pytest

from core.video.ferramentas import FFMPEG, Tarefa, cortar, ler_video


@pytest.mark.parametrize(
    "duracao, inicio, fim, esperado",
    [
        ("3.7", "00:00:00", "00:00:03", 3.7),
        ("3.7", "00:00:01", "00:00:02", 1.0),
        ("0.8", "00:00:00", "00:00:00", 0.8),
    ],
)
def test_cortar_vai_ate_o_fim_de_verdade(tmp_path, duracao, inicio, fim, esperado):
    video = tmp_path / "video.mp4"
    subprocess.run(
        [FFMPEG, "-loglevel", "error", "-f", "lavfi"]
        + ["-i", f"testsrc=size=320x240:duration={duracao}", str(video)],
        check=True,
    )

    novo = cortar(Tarefa(), video, inicio, fim, tmp_path / "novo.mp4")

    assert ler_video(novo).duracao == pytest.approx(esperado, abs=0.1)