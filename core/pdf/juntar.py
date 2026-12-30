from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError


def juntar_pdfs(arquivos, destino):
    """Junta os PDFs, na ordem da lista, em um PDF novo. Os originais não mudam."""
    arquivos = [Path(arquivo) for arquivo in arquivos]
    destino = Path(destino)

    if len(arquivos) < 2:
        raise ValueError("Escolha pelo menos dois PDFs.")
    if destino.resolve() in [arquivo.resolve() for arquivo in arquivos]:
        raise ValueError("O PDF novo não pode substituir um dos PDFs escolhidos.")

    pdf_novo = PdfWriter()
    for arquivo in arquivos:
        try:
            leitor = PdfReader(arquivo)
            if leitor.is_encrypted:
                raise ValueError(f"{arquivo.name} está protegido por senha.")
            pdf_novo.append(leitor)
        except PyPdfError as erro:
            raise ValueError(f"{arquivo.name} está danificado ou não é um PDF.") from erro

    # Grava com um nome provisório, para nunca deixar um PDF pela metade
    provisorio = destino.with_name(destino.name + ".parcial")
    try:
        with open(provisorio, "wb") as saida:
            pdf_novo.write(saida)
        provisorio.replace(destino)
    finally:
        provisorio.unlink(missing_ok=True)

    return destino