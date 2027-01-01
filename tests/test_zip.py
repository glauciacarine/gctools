import pytest

from core.compression.compactador import criar_zip
from core.compression.extrator import extrair_zip


def test_zip_guarda_e_devolve_os_arquivos(tmp_path):
    carta = tmp_path / "carta.txt"
    carta.write_text("Olá!", encoding="utf-8")

    novo = criar_zip([carta], tmp_path / "teste.zip")
    pasta = extrair_zip(novo, tmp_path)

    assert (pasta / "carta.txt").read_text(encoding="utf-8") == "Olá!"


def test_nomes_repetidos_nao_se_perdem(tmp_path):
    arquivos = []
    for nome in ("a", "b"):
        (tmp_path / nome).mkdir()
        arquivo = tmp_path / nome / "foto.txt"
        arquivo.write_text(nome)
        arquivos.append(arquivo)

    pasta = extrair_zip(criar_zip(arquivos, tmp_path / "teste.zip"), tmp_path)

    assert (pasta / "foto.txt").read_text() == "a"
    assert (pasta / "foto (2).txt").read_text() == "b"


def test_zip_nao_substitui_o_original(tmp_path):
    original = tmp_path / "original.zip"
    original.write_text("importante")

    with pytest.raises(ValueError):
        criar_zip([original], original)

    assert original.read_text() == "importante"


def test_zip_danificado_avisa_e_nao_deixa_sobras(tmp_path):
    estragado = tmp_path / "estragado.zip"
    estragado.write_text("isto não é um ZIP", encoding="utf-8")

    with pytest.raises(ValueError):
        extrair_zip(estragado, tmp_path)

    assert list(tmp_path.iterdir()) == [estragado]