from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.pdf.ferramentas import (
    comprimir_pdf,
    dividir_tudo,
    imagens_para_pdf,
    pdf_para_imagens,
    pdf_para_txt,
    pdf_para_word,
    separar_paginas,
)
from core.pdf.juntar import juntar_pdfs
from core.pdf.ocr import ocr_para_pdf, ocr_para_txt, ocr_para_word
from desktop.comum import Aba, ListaDeArquivos, perguntar_destino
from desktop.tela_assinar import AbaAssinar

TIPO_PDF = ("Arquivo PDF", "*.pdf")
TIPO_WORD = ("Documento do Word", "*.docx")
TIPO_TEXTO = ("Arquivo de texto", "*.txt")
TIPO_IMAGEM = ("Imagens", "*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff")
TIPO_PDF_OU_FOTO = ("PDF ou foto", f"*.pdf {TIPO_IMAGEM[1]}")


def perguntar_pasta():
    return filedialog.askdirectory(title="Em que pasta salvar?")


class AbaLista(Aba):
    """Aba com uma lista que pode ser ordenada: juntar PDFs e imagens em PDF."""

    def __init__(self, pai, funcao, tipo, minimo):
        super().__init__(pai)
        self.funcao = funcao
        self.tipo = tipo
        self.minimo = minimo

        self.criar_botao("1. Adicionar arquivos", self.adicionar)
        self.lista = ListaDeArquivos(self, altura=170, ao_mudar=self.lista_mudou)
        self.lista.pack(fill="x", pady=8)
        self.botao_criar = self.criar_botao("2. Criar PDF", self.criar, ativo=False)

    def adicionar(self):
        escolhidos = filedialog.askopenfilenames(
            title="Escolha os arquivos", filetypes=[self.tipo]
        )
        self.lista.adicionar(escolhidos)

    def lista_mudou(self):
        # Durante um trabalho, os botões continuam apagados
        if self.trabalho:
            return
        self.atualizar_botoes()
        quantos = len(self.lista.arquivos)
        self.avisar(f"Na lista: {quantos}. Mínimo para criar: {self.minimo}.")

    def atualizar_botoes(self):
        super().atualizar_botoes()
        if len(self.lista.arquivos) < self.minimo:
            self.botao_criar.configure(state="disabled")

    def criar(self):
        # Manda uma cópia da lista, para ela poder mudar durante o trabalho
        arquivos = list(self.lista.arquivos)
        self.executar(self.funcao, arquivos, destino=perguntar_destino(TIPO_PDF))


class AbaUmPdf(Aba):
    """Aba que trabalha com um PDF só. Os botões ligam depois da escolha."""

    tipo = TIPO_PDF
    texto_escolher = "1. Escolher PDF"

    def __init__(self, pai):
        super().__init__(pai)
        self.pdf = None
        self.criar_botao(self.texto_escolher, self.escolher)
        self.nome = ctk.CTkLabel(self, text="Nenhum arquivo escolhido.", wraplength=600)
        self.nome.pack(anchor="w")

    def criar_acao(self, texto, acao):
        self.criar_botao(texto, acao, ativo=False)

    def escolher(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o arquivo", filetypes=[self.tipo]
        )
        if not escolhido:
            return
        self.pdf = escolhido
        self.nome.configure(text=Path(escolhido).name)
        self.avisar("")
        self.atualizar_botoes()


class AbaDividir(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        ctk.CTkLabel(self, text="Páginas que você quer, por exemplo: 1-3, 5").pack(
            anchor="w", pady=(15, 0)
        )
        self.paginas = ctk.CTkEntry(self, width=200)
        self.paginas.pack(anchor="w")
        self.criar_acao("2. Salvar só essas páginas", self.separar)
        ctk.CTkLabel(self, text="Ou crie um PDF para cada página:").pack(
            anchor="w", pady=(15, 0)
        )
        self.criar_acao("2. Separar todas", self.separar_todas)

    def separar(self):
        if not self.paginas.get().strip():
            self.avisar("Escreva as páginas antes de salvar.")
            return
        destino = perguntar_destino(TIPO_PDF)
        self.executar(separar_paginas, self.pdf, self.paginas.get(), destino=destino)

    def separar_todas(self):
        self.executar(dividir_tudo, self.pdf, destino=perguntar_pasta())


class AbaEmImagens(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar páginas como imagens", self.converter)

    def converter(self):
        self.executar(pdf_para_imagens, self.pdf, destino=perguntar_pasta())


class AbaTexto(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar em Word", self.salvar_word)
        self.criar_acao("2. Salvar em texto (TXT)", self.salvar_txt)

    def salvar_word(self):
        self.executar(pdf_para_word, self.pdf, destino=perguntar_destino(TIPO_WORD))

    def salvar_txt(self):
        self.executar(pdf_para_txt, self.pdf, destino=perguntar_destino(TIPO_TEXTO))


class AbaOcr(AbaUmPdf):
    """Lê o texto de PDFs escaneados e fotos."""

    tipo = TIPO_PDF_OU_FOTO
    texto_escolher = "1. Escolher PDF ou foto"

    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar em Word", self.salvar_word)
        self.criar_acao("2. Salvar em texto (TXT)", self.salvar_txt)
        self.criar_acao("2. Salvar PDF pesquisável", self.salvar_pdf)

    def salvar_word(self):
        self.ler(ocr_para_word, TIPO_WORD)

    def salvar_txt(self):
        self.ler(ocr_para_txt, TIPO_TEXTO)

    def salvar_pdf(self):
        self.ler(ocr_para_pdf, TIPO_PDF)

    def ler(self, funcao, tipo):
        # anotar vai junto para avisar qual página está sendo lida
        destino = perguntar_destino(tipo)
        self.executar(funcao, self.pdf, self.anotar, destino=destino)


class AbaComprimir(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar PDF menor", self.comprimir)

    def comprimir(self):
        self.executar(comprimir_pdf, self.pdf, destino=perguntar_destino(TIPO_PDF))


class TelaPdf(ctk.CTkFrame):
    """A tela Ferramentas PDF: junta todas as abas."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        abas = ctk.CTkTabview(self, anchor="w")
        abas.pack(fill="both", expand=True, pady=(5, 0))

        juntar = AbaLista(abas.add("Juntar"), juntar_pdfs, TIPO_PDF, minimo=2)
        imagens = AbaLista(
            abas.add("Imagens em PDF"), imagens_para_pdf, TIPO_IMAGEM, minimo=1
        )
        dividir = AbaDividir(abas.add("Dividir"))
        em_imagens = AbaEmImagens(abas.add("PDF em imagens"))
        texto = AbaTexto(abas.add("Word e texto"))
        ocr = AbaOcr(abas.add("OCR"))
        comprimir = AbaComprimir(abas.add("Comprimir"))
        assinar = AbaAssinar(abas.add("Assinar"))

        self.abas = abas
        for aba in (
            juntar, imagens, dividir, em_imagens, texto, ocr, comprimir, assinar
        ):
            aba.pack(fill="both", expand=True, padx=10)