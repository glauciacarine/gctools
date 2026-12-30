import re
import shutil
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
from docx import Document
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

from core.compression.extrator import criar_pasta_nova

# Tamanho de uma folha A4, em polegadas
A4_MENOR, A4_MAIOR = 8.27, 11.69


# ---------- Partes usadas por todas as ferramentas ----------


@contextmanager
def explicar_erros(arquivo):
    """Troca os erros técnicos das bibliotecas por uma frase simples."""
    try:
        yield
    except (PyPdfError, pdfium.PdfiumError) as erro:
        nome = Path(arquivo).name
        raise ValueError(f"Não consegui ler {nome}. Ele pode estar danificado.") from erro


@contextmanager
def salvar_com_seguranca(destino, originais):
    """Grava com nome provisório e só troca para o nome final se der tudo certo."""
    destino = Path(destino)
    if destino.resolve() in [Path(original).resolve() for original in originais]:
        raise ValueError("O arquivo novo não pode substituir o original.")

    provisorio = destino.with_name(destino.name + ".parcial")
    try:
        yield provisorio
        provisorio.replace(destino)
    finally:
        provisorio.unlink(missing_ok=True)


@contextmanager
def salvar_em_pasta_nova(pasta_destino, nome):
    """Cria uma pasta nova e a apaga se algo falhar no meio do caminho."""
    pasta = criar_pasta_nova(Path(pasta_destino), nome)
    try:
        yield pasta
    except BaseException:
        shutil.rmtree(pasta, ignore_errors=True)
        raise


def abrir_pdf(arquivo):
    leitor = PdfReader(arquivo)
    if leitor.is_encrypted:
        raise ValueError(f"{Path(arquivo).name} está protegido por senha.")
    return leitor


# ---------- Dividir ----------


def ler_paginas(texto, total):
    """Transforma um texto como "1-3, 5" na lista de páginas [1, 2, 3, 5]."""
    paginas = []
    for parte in texto.split(","):
        achado = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+)\s*)?", parte)
        if not achado:
            raise ValueError("Escreva as páginas assim: 1-3, 5")
        inicio = int(achado[1])
        fim = int(achado[2] or inicio)
        if not 1 <= inicio <= fim <= total:
            raise ValueError(f"Confira as páginas. Este PDF tem {total}.")
        paginas.extend(range(inicio, fim + 1))
    return paginas


def separar_paginas(arquivo, texto_paginas, destino):
    """Cria um PDF novo só com as páginas pedidas."""
    with explicar_erros(arquivo):
        leitor = abrir_pdf(arquivo)
        pdf_novo = PdfWriter()
        for pagina in ler_paginas(texto_paginas, len(leitor.pages)):
            pdf_novo.add_page(leitor.pages[pagina - 1])
        with salvar_com_seguranca(destino, [arquivo]) as provisorio:
            pdf_novo.write(provisorio)
    return destino


def dividir_tudo(arquivo, pasta_destino):
    """Cria um PDF para cada página, dentro de uma pasta nova."""
    nome = Path(arquivo).stem
    with explicar_erros(arquivo):
        leitor = abrir_pdf(arquivo)
        with salvar_em_pasta_nova(pasta_destino, f"{nome}_paginas") as pasta:
            for numero, pagina in enumerate(leitor.pages, start=1):
                pdf_novo = PdfWriter()
                pdf_novo.add_page(pagina)
                pdf_novo.write(pasta / f"{nome}_{numero:03}.pdf")
    return pasta


# ---------- Imagens ----------


def imagens_para_pdf(imagens, destino):
    """Cria um PDF com uma imagem por página, no tamanho máximo de uma folha A4."""
    pdf_novo = PdfWriter()
    for arquivo in imagens:
        try:
            with Image.open(arquivo) as original:
                # Respeita a rotação da foto e troca a transparência por branco
                foto = ImageOps.exif_transpose(original).convert("RGBA")
        except (OSError, Image.DecompressionBombError) as erro:
            raise ValueError(f"Não consegui abrir a imagem {Path(arquivo).name}.") from erro
        pagina = Image.new("RGB", foto.size, "white")
        pagina.paste(foto, mask=foto.getchannel("A"))

        # Pontos por polegada necessários para a imagem caber na folha
        pontos = max(max(pagina.size) / A4_MAIOR, min(pagina.size) / A4_MENOR)
        memoria = BytesIO()
        pagina.save(memoria, "PDF", resolution=pontos, quality=90)
        pdf_novo.append(memoria)

    with salvar_com_seguranca(destino, imagens) as provisorio:
        pdf_novo.write(provisorio)
    return destino


def pdf_para_imagens(arquivo, pasta_destino):
    """Salva cada página como imagem PNG, dentro de uma pasta nova."""
    nome = Path(arquivo).stem
    with explicar_erros(arquivo):
        abrir_pdf(arquivo)
        with (
            pdfium.PdfDocument(arquivo) as pdf,
            salvar_em_pasta_nova(pasta_destino, f"{nome}_imagens") as pasta,
        ):
            for numero, pagina in enumerate(pdf, start=1):
                # O PDF usa 72 pontos por polegada; aqui a imagem sai com 200
                imagem = pagina.render(scale=200 / 72).to_pil()
                imagem.save(pasta / f"{nome}_{numero:03}.png")
    return pasta


# ---------- Texto e Word ----------


def ler_textos(arquivo):
    """Devolve uma lista com o texto de cada página."""
    textos = []
    with explicar_erros(arquivo):
        abrir_pdf(arquivo)
        with pdfium.PdfDocument(arquivo) as pdf:
            for pagina in pdf:
                texto = pagina.get_textpage().get_text_range()
                # Arruma quebras de linha e hifens e tira caracteres invisíveis
                texto = texto.replace("\r\n", "\n").replace("\r", "\n")
                texto = re.sub("[\x02\ufffe]", "-", texto)
                textos.append(re.sub(r"[\x00-\x08\x0b-\x1f\uffff]", "", texto))

    if not any(texto.strip() for texto in textos):
        raise ValueError("Este PDF não tem texto. Ele deve ser uma imagem escaneada.")
    return textos


def pdf_para_txt(arquivo, destino):
    textos = ler_textos(arquivo)
    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        provisorio.write_text("\n\n".join(textos), encoding="utf-8")
    return destino


def pdf_para_word(arquivo, destino):
    """Cria um Word com o texto do PDF, sem imagens nem formatação."""
    documento = Document()
    for numero, texto in enumerate(ler_textos(arquivo)):
        if numero > 0:
            documento.add_page_break()
        for linha in texto.split("\n"):
            documento.add_paragraph(linha)
    with salvar_com_seguranca(destino, [arquivo]) as provisorio:
        documento.save(str(provisorio))
    return destino


# ---------- Comprimir ----------


def comprimir_pdf(arquivo, destino):
    """Diminui as imagens grandes e compacta o conteúdo das páginas."""
    with explicar_erros(arquivo):
        pdf_novo = PdfWriter(clone_from=abrir_pdf(arquivo))
        ja_vistas = set()
        for pagina in pdf_novo.pages:
            pagina.compress_content_streams()
            for nome in pagina.images.keys():
                try:
                    diminuir_imagem(pagina.images[nome], ja_vistas)
                except Exception:
                    # Uma imagem em formato incomum continua como está
                    continue
        pdf_novo.compress_identical_objects()

        with salvar_com_seguranca(destino, [arquivo]) as provisorio:
            pdf_novo.write(provisorio)
            # Só vale a pena se ficar pelo menos 5% menor
            if provisorio.stat().st_size > Path(arquivo).stat().st_size * 0.95:
                raise ValueError("Este PDF já está compacto. Não dá para diminuir mais.")
    return destino


def diminuir_imagem(imagem, ja_vistas):
    referencia = imagem.indirect_reference
    if referencia is None or referencia.idnum in ja_vistas:
        return
    ja_vistas.add(referencia.idnum)

    # Imagens com transparência ou em preto e branco puro ficam como estão
    dados = referencia.get_object()
    if "/SMask" in dados or "/Mask" in dados or imagem.image.mode not in ("RGB", "L"):
        return

    menor = imagem.image.copy()
    menor.thumbnail((1600, 1600))
    teste = BytesIO()
    menor.save(teste, "JPEG", quality=65)
    if teste.tell() < len(imagem.data) * 0.9:
        imagem.replace(menor, quality=65)