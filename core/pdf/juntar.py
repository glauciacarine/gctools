from pathlib import Path

from pypdf import PdfWriter
from pypdf.errors import PyPdfError

from core.arquivos import salvar_com_seguranca
from core.pdf.ferramentas import abrir_pdf


def juntar_pdfs(arquivos, destino):
    """Junta os PDFs, na ordem da lista, em um PDF novo. Os originais não mudam."""
    arquivos = [Path(arquivo) for arquivo in arquivos]
    if len(arquivos) < 2:
        raise ValueError("Escolha pelo menos dois PDFs.")

    pdf_novo = PdfWriter()
    for arquivo in arquivos:
        try:
            pdf_novo.append(abrir_pdf(arquivo))
        except PyPdfError as erro:
            raise ValueError(f"{arquivo.name} está danificado ou não é um PDF.") from erro

    with salvar_com_seguranca(destino, arquivos) as provisorio:
        pdf_novo.write(provisorio)
    return destino