import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from core.arquivos import salvar_com_seguranca
from core.pdf.ferramentas import abrir_desenho, abrir_pdf, explicar_erros

# Fontes com jeito de letra à mão. O Windows traz as primeiras; o Office, as outras.
FONTES = {
    "Segoe Script": "segoesc.ttf",
    "Ink Free": "Inkfree.ttf",
    "Segoe Print": "segoepr.ttf",
    "Gabriola": "Gabriola.ttf",
    "Brush Script": "BRUSHSCI.TTF",
    "Lucida Handwriting": "LHANDW.TTF",
    "Monotype Corsiva": "MTCORSVA.TTF",
    "Freestyle Script": "FREESCPT.TTF",
    "French Script": "FRSCRIPT.TTF",
    "Edwardian Script": "ITCEDSCR.TTF",
    "Mistral": "MISTRAL.TTF",
    "Bradley Hand": "BRADHITC.TTF",
}


# ---------- Três formas de criar a assinatura ----------


def assinatura_de_imagem(arquivo, tirar_fundo):
    """Abre a imagem da assinatura, tira o fundo branco e corta as sobras."""
    try:
        with Image.open(arquivo) as original:
            assinatura = ImageOps.exif_transpose(original).convert("RGBA")
    except (OSError, Image.DecompressionBombError) as erro:
        raise ValueError("Não consegui abrir a imagem da assinatura.") from erro
    assinatura.thumbnail((1500, 1500))

    if tirar_fundo:
        # Quanto mais claro o ponto, mais transparente ele fica
        brilho = assinatura.convert("L")
        visivel = brilho.point(lambda v: 255 if v < 120 else max(0, (190 - v) * 255 // 70))
        assinatura.putalpha(ImageChops.darker(visivel, assinatura.getchannel("A")))
    return cortar_sobras(assinatura)


def assinatura_de_tracos(tracos, cor, grossura):
    """Transforma o desenho feito com o mouse em imagem.

    Cada traço é uma lista de pontos (x, y).
    """
    pontos = [ponto for traco in tracos for ponto in traco]
    if not pontos:
        raise ValueError("Desenhe a assinatura primeiro.")

    # Desenha 4 vezes maior, para a linha ficar lisa no PDF
    vezes = 4
    menor_x = min(x for x, _ in pontos) - grossura
    menor_y = min(y for _, y in pontos) - grossura
    largura = max(x for x, _ in pontos) + grossura - menor_x
    altura = max(y for _, y in pontos) + grossura - menor_y
    imagem = Image.new("RGBA", (int(largura * vezes), int(altura * vezes)), (*cor, 0))
    lapis = ImageDraw.Draw(imagem)

    raio = grossura * vezes / 2
    for traco in tracos:
        maiores = [((x - menor_x) * vezes, (y - menor_y) * vezes) for x, y in traco]
        if len(maiores) > 1:
            lapis.line(maiores, fill=(*cor, 255), width=int(raio * 2))
        # Uma bolinha em cada ponto arredonda as curvas e as pontas
        for x, y in maiores:
            lapis.ellipse((x - raio, y - raio, x + raio, y + raio), fill=(*cor, 255))
    return cortar_sobras(imagem)


def fontes_disponiveis():
    """Devolve só as fontes que existem neste computador."""
    disponiveis = {}
    for nome, arquivo in FONTES.items():
        try:
            disponiveis[nome] = ImageFont.truetype(arquivo, 160)
        except OSError:
            continue
    return disponiveis


def assinatura_de_nome(nome, fonte, cor):
    """Escreve o nome com a fonte escolhida."""
    nome = nome.strip()
    if not nome:
        raise ValueError("Digite o seu nome primeiro.")
    # A folga em volta evita cortar as voltas maiores das letras
    folga = 160
    esquerda, topo, direita, base = fonte.getbbox(nome)
    tamanho = (int(direita - esquerda) + 2 * folga, int(base - topo) + 2 * folga)
    imagem = Image.new("RGBA", tamanho, (*cor, 0))
    ImageDraw.Draw(imagem).text(
        (folga - esquerda, folga - topo), nome, font=fonte, fill=(*cor, 255)
    )
    return cortar_sobras(imagem)


def cortar_sobras(imagem):
    """Tira a parte vazia em volta da assinatura."""
    sobra = imagem.getchannel("A").getbbox()
    if sobra is None:
        raise ValueError("A assinatura ficou invisível. Tente de outra forma.")
    return imagem.crop(sobra)


# ---------- Colocar a assinatura no PDF ----------


def contar_paginas(arquivo):
    with explicar_erros(arquivo):
        return len(abrir_pdf(arquivo).pages)


def desenhar_pagina(arquivo, numero, largura_maxima, altura_maxima):
    """Transforma uma página em imagem, para mostrar na tela."""
    with explicar_erros(arquivo), abrir_desenho(arquivo) as pdf:
        pagina = pdf[numero]
        largura, altura = pagina.get_size()
        escala = min(largura_maxima / largura, altura_maxima / altura)
        return pagina.render(scale=escala).to_pil().convert("RGB")


def calcular_caixa(assinatura, tamanho_pagina, centro, largura):
    """Calcula esquerda, topo, direita e base da assinatura, sem sair da página.

    O centro e a largura vão de 0 a 1: 0.5 é o meio da página.
    """
    largura_pagina, altura_pagina = tamanho_pagina
    proporcao = assinatura.height / assinatura.width
    w = largura * largura_pagina
    h = w * proporcao
    if h > altura_pagina:
        w, h = altura_pagina / proporcao, altura_pagina

    esquerda = min(max(centro[0] * largura_pagina - w / 2, 0), largura_pagina - w)
    topo = min(max(centro[1] * altura_pagina - h / 2, 0), altura_pagina - h)
    return esquerda, topo, esquerda + w, topo + h


def assinar_pdf(arquivo, assinatura, numero, centro, largura, destino):
    """Coloca a assinatura na página escolhida e salva um PDF novo."""
    with explicar_erros(arquivo):
        abrir_pdf(arquivo)
        with abrir_desenho(arquivo) as pdf:
            pagina = pdf[numero]

            # Mede a página em pontos bem pequenos, para a posição ficar exata
            tamanho = tuple(round(medida * 100) for medida in pagina.get_size())
            caixa = calcular_caixa(assinatura, tamanho, centro, largura)
            esquerda, topo, direita, base = (round(lado) for lado in caixa)

            # Converte os cantos para as medidas do PDF, mesmo com a página girada
            conversor = pdfium.PdfPosConv(pagina, (0, 0, *tamanho, 0))
            x0, y0 = conversor.to_page(esquerda, base)
            x1, y1 = conversor.to_page(direita, base)
            x2, y2 = conversor.to_page(esquerda, topo)

            imagem = pdfium.PdfImage.new(pdf)
            imagem.set_bitmap(pdfium.PdfBitmap.from_pil(assinatura))
            imagem.set_matrix(
                pdfium.PdfMatrix(x1 - x0, y1 - y0, x2 - x0, y2 - y0, x0, y0)
            )
            pagina.insert_obj(imagem)
            pagina.gen_content()

            with salvar_com_seguranca(destino, [arquivo]) as provisorio:
                pdf.save(provisorio)
    return destino