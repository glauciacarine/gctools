import pytest
from PIL import Image
from pypdf import PdfReader

from core.pdf.assinar import assinar_pdf, assinatura_de_tracos
from core.pdf.ferramentas import (
    dividir_tudo,
    imagens_para_pdf,
    ler_paginas,
    pdf_para_imagens,
    pdf_para_txt,
    separar_paginas,
)
from core.pdf.juntar import juntar_pdfs


@pytest.fixture
def pdf(tmp_path):
    """Cria um PDF de três páginas para os testes usarem."""
    imagem = tmp_path / "pagina.png"
    Image.new("RGB", (300, 400), "white").save(imagem)
    return imagens_para_pdf([imagem] * 3, tmp_path / "tres.pdf")


def contar(arquivo):
    return len(PdfReader(arquivo).pages)


def test_juntar_soma_as_paginas(pdf, tmp_path):
    assert contar(juntar_pdfs([pdf, pdf], tmp_path / "novo.pdf")) == 6


def test_separar_so_as_paginas_pedidas(pdf, tmp_path):
    assert contar(separar_paginas(pdf, "1, 3", tmp_path / "novo.pdf")) == 2


def test_um_arquivo_para_cada_pagina(pdf, tmp_path):
    assert len(list(dividir_tudo(pdf, tmp_path).iterdir())) == 3
    assert len(list(pdf_para_imagens(pdf, tmp_path).iterdir())) == 3


def test_entende_o_campo_de_paginas():
    assert ler_paginas("1-3, 5", 6) == [1, 2, 3, 5]


@pytest.mark.parametrize("texto", ["", "abc", "0", "3-1", "7"])
def test_recusa_paginas_erradas(texto):
    with pytest.raises(ValueError):
        ler_paginas(texto, 6)


def test_pdf_sem_texto_avisa(pdf, tmp_path):
    with pytest.raises(ValueError):
        pdf_para_txt(pdf, tmp_path / "novo.txt")


def test_pdf_danificado_nao_deixa_sobras(pdf, tmp_path):
    estragado = tmp_path / "estragado.pdf"
    estragado.write_text("isto não é um PDF", encoding="utf-8")

    with pytest.raises(ValueError):
        juntar_pdfs([pdf, estragado], tmp_path / "novo.pdf")

    assert not (tmp_path / "novo.pdf").exists()
    assert not list(tmp_path.glob("*parcial*"))


def test_assinar_mantem_as_paginas_e_o_original(pdf, tmp_path):
    antes = pdf.read_bytes()
    assinatura = assinatura_de_tracos([[(0, 0), (50, 30), (90, 5)]], (0, 0, 0), 4)

    novo = assinar_pdf(pdf, assinatura, 2, (0.5, 0.8), 0.3, tmp_path / "novo.pdf")

    assert contar(novo) == 3
    assert len(PdfReader(novo).pages[2].images) == 2
    assert pdf.read_bytes() == antes