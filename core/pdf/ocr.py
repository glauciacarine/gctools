from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdf import PdfReader, PdfWriter, Transformation
from tesserocr import PyTessBaseAPI

from core.arquivos import salvar_com_seguranca
from core.pdf.ferramentas import (
    abrir_desenho,
    abrir_pdf,
    explicar_erros,
    imagens_para_pdf,
    pdf_para_txt,
    pdf_para_word,
)

# Pasta com os dados do idioma português
DADOS = Path(__file__).parent / "ocr_dados"


def ocr_para_pdf(arquivo, avisar, destino):
    """Cria uma cópia do PDF em que dá para pesquisar e copiar o texto."""
    with pdf_com_texto(arquivo, avisar) as pdf_novo:
        with salvar_com_seguranca(destino, [arquivo]) as provisorio:
            provisorio.write_bytes(pdf_novo.read_bytes())
    return destino


def ocr_para_word(arquivo, avisar, destino):
    with pdf_com_texto(arquivo, avisar) as pdf_novo:
        return pdf_para_word(pdf_novo, destino)


def ocr_para_txt(arquivo, avisar, destino):
    with pdf_com_texto(arquivo, avisar) as pdf_novo:
        return pdf_para_txt(pdf_novo, destino)


@contextmanager
def pdf_com_texto(arquivo, avisar):
    """Faz o OCR e entrega um PDF temporário, apagado no final."""
    for nome in ("por.traineddata", "pdf.ttf"):
        if not (DADOS / nome).exists():
            raise ValueError(f"Falta o arquivo {nome} na pasta core/pdf/ocr_dados.")

    with TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
        pasta = Path(pasta)
        original = Path(arquivo)
        if original.suffix.lower() != ".pdf":
            # Uma foto vira primeiro um PDF de uma página
            original = Path(imagens_para_pdf([arquivo], pasta / "foto.pdf"))
        with explicar_erros(arquivo):
            yield reconhecer(original, pasta, avisar)


def reconhecer(arquivo, pasta, avisar):
    """Lê cada página sem texto e coloca o texto por cima, invisível."""
    pdf_novo = PdfWriter(clone_from=abrir_pdf(arquivo))
    total = len(pdf_novo.pages)
    lidas = 0
    achou_texto = False

    with PyTessBaseAPI(path=str(DADOS), lang="por") as leitor:
        # Pede ao leitor um PDF só com o texto, sem a imagem
        leitor.SetVariable("tessedit_create_pdf", "1")
        leitor.SetVariable("textonly_pdf", "1")

        for numero in range(total):
            avisar(f"Lendo a página {numero + 1} de {total}...")
            desenho = pasta / f"pagina_{numero}.png"
            pontos = desenhar_se_precisar(arquivo, numero, desenho)
            if pontos is None:
                # Esta página já tem texto de verdade
                continue
            lidas += 1

            leitor.SetVariable("user_defined_dpi", str(int(pontos)))
            saida = pasta / f"texto_{numero}"
            leitor.ProcessPages(str(saida), str(desenho))
            desenho.unlink()
            achou_texto = achou_texto or bool(leitor.GetUTF8Text().strip())
            colocar_texto(pdf_novo.pages[numero], saida.with_suffix(".pdf"))

    if lidas == 0:
        raise ValueError("Este PDF já tem texto. Use a aba Word e texto.")
    if not achou_texto:
        raise ValueError("Não encontrei texto legível. Tente uma imagem mais nítida.")

    resultado = pasta / "resultado.pdf"
    pdf_novo.write(resultado)
    return resultado


def desenhar_se_precisar(arquivo, numero, desenho):
    """Salva a página como imagem e devolve a nitidez, ou None se já tem texto."""
    with abrir_desenho(arquivo) as pdf:
        pagina = pdf[numero]
        if len(pagina.get_textpage().get_text_range().strip()) >= 20:
            return None
        # Usa 300 pontos por polegada, ou menos se a página for enorme
        pontos = min(300, 5000 * 72 / max(pagina.get_size()))
        pagina.render(scale=pontos / 72).to_pil().convert("RGB").save(desenho)
    return pontos


def colocar_texto(pagina, pdf_do_texto):
    """Encaixa o texto invisível exatamente sobre a página."""
    if pagina.rotation:
        pagina.transfer_rotation_to_content()
    texto = PdfReader(pdf_do_texto).pages[0]
    area = pagina.cropbox
    encaixe = Transformation().scale(
        float(area.width) / float(texto.mediabox.width),
        float(area.height) / float(texto.mediabox.height),
    )
    pagina.merge_transformed_page(
        texto, encaixe.translate(float(area.left), float(area.bottom))
    )