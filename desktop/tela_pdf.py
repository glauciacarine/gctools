from datetime import datetime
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
from desktop.tela_assinar import AbaAssinar

TIPO_PDF = ("Arquivo PDF", "*.pdf")
TIPO_WORD = ("Documento do Word", "*.docx")
TIPO_TEXTO = ("Arquivo de texto", "*.txt")
TIPO_IMAGEM = ("Imagens", "*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff")
TIPO_PDF_OU_FOTO = ("PDF ou foto", f"*.pdf {TIPO_IMAGEM[1]}")


class Aba(ctk.CTkFrame):
    """O que todas as abas têm em comum: botões, mensagem e aviso de erro."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.mensagem = ctk.CTkLabel(self, text="", wraplength=600, justify="left")

    def criar_botao(self, texto, acao, ativo=True):
        botao = ctk.CTkButton(
            self, text=texto, command=acao, state="normal" if ativo else "disabled"
        )
        botao.pack(anchor="w", pady=8)
        return botao

    def mostrar_mensagem(self, texto):
        self.mensagem.configure(text=texto)
        self.mensagem.pack(anchor="w", pady=8)
        self.update_idletasks()

    def perguntar_arquivo(self, tipo):
        extensao = tipo[1].removeprefix("*")
        return filedialog.asksaveasfilename(
            title="Onde salvar?",
            initialfile=datetime.now().strftime("gctools_%Y%m%d_%H%M%S") + extensao,
            defaultextension=extensao,
            filetypes=[tipo],
        )

    def perguntar_pasta(self):
        return filedialog.askdirectory(title="Em que pasta salvar?")

    def executar(self, funcao, *dados, destino):
        # Se a janela de salvar foi cancelada, não há destino
        if not destino:
            return
        self.mostrar_mensagem("Trabalhando...")
        try:
            resultado = funcao(*dados, destino)
        except (OSError, ValueError) as erro:
            self.mostrar_mensagem(f"Não deu certo: {erro}")
        else:
            self.mostrar_mensagem(f"Pronto! Salvo em: {resultado}")


class AbaLista(Aba):
    """Aba com uma lista que pode ser ordenada: juntar PDFs e imagens em PDF."""

    def __init__(self, pai, funcao, tipo, minimo):
        super().__init__(pai)
        self.funcao = funcao
        self.tipo = tipo
        self.minimo = minimo
        self.arquivos = []

        self.criar_botao("1. Adicionar arquivos", self.adicionar)
        self.lista = ctk.CTkScrollableFrame(self, height=170)
        self.lista.pack(fill="x", pady=8)
        self.botao_criar = self.criar_botao("2. Criar PDF", self.criar, ativo=False)

    def adicionar(self):
        escolhidos = filedialog.askopenfilenames(
            title="Escolha os arquivos", filetypes=[self.tipo]
        )
        self.arquivos.extend(escolhidos)
        self.mostrar_lista()

    def mover(self, posicao, passo):
        nova = posicao + passo
        if 0 <= nova < len(self.arquivos):
            arquivo = self.arquivos.pop(posicao)
            self.arquivos.insert(nova, arquivo)
            self.mostrar_lista()

    def remover(self, posicao):
        self.arquivos.pop(posicao)
        self.mostrar_lista()

    def mostrar_lista(self):
        # Apaga as linhas antigas e desenha a lista de novo
        for linha in self.lista.winfo_children():
            linha.destroy()

        for posicao, arquivo in enumerate(self.arquivos):
            linha = ctk.CTkFrame(self.lista, fg_color="transparent")
            linha.pack(fill="x", pady=2)

            # Os botões entram primeiro, para um nome longo não os esconder
            acoes = [
                ("X", lambda p=posicao: self.remover(p)),
                ("↓", lambda p=posicao: self.mover(p, 1)),
                ("↑", lambda p=posicao: self.mover(p, -1)),
            ]
            for texto, acao in acoes:
                botao = ctk.CTkButton(linha, text=texto, width=32, command=acao)
                botao.pack(side="right", padx=2)

            nome = f"{posicao + 1}. {Path(arquivo).name}"
            ctk.CTkLabel(linha, text=nome, anchor="w").pack(
                side="left", fill="x", expand=True
            )

        pronto = len(self.arquivos) >= self.minimo
        self.botao_criar.configure(state="normal" if pronto else "disabled")
        self.mostrar_mensagem(
            f"Na lista: {len(self.arquivos)}. Mínimo para criar: {self.minimo}."
        )

    def criar(self):
        destino = self.perguntar_arquivo(TIPO_PDF)
        self.executar(self.funcao, self.arquivos, destino=destino)


class AbaUmPdf(Aba):
    """Aba que trabalha com um PDF só. Os botões ligam depois da escolha."""

    tipo = TIPO_PDF
    texto_escolher = "1. Escolher PDF"

    def __init__(self, pai):
        super().__init__(pai)
        self.pdf = None
        self.botoes = []
        self.criar_botao(self.texto_escolher, self.escolher)
        self.nome = ctk.CTkLabel(self, text="Nenhum arquivo escolhido.", wraplength=600)
        self.nome.pack(anchor="w")

    def criar_acao(self, texto, acao):
        self.botoes.append(self.criar_botao(texto, acao, ativo=False))

    def escolher(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o arquivo", filetypes=[self.tipo]
        )
        if not escolhido:
            return
        self.pdf = escolhido
        self.nome.configure(text=Path(escolhido).name)
        self.mostrar_mensagem("")
        for botao in self.botoes:
            botao.configure(state="normal")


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
            self.mostrar_mensagem("Escreva as páginas antes de salvar.")
            return
        destino = self.perguntar_arquivo(TIPO_PDF)
        self.executar(separar_paginas, self.pdf, self.paginas.get(), destino=destino)

    def separar_todas(self):
        self.executar(dividir_tudo, self.pdf, destino=self.perguntar_pasta())


class AbaEmImagens(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar páginas como imagens", self.converter)

    def converter(self):
        self.executar(pdf_para_imagens, self.pdf, destino=self.perguntar_pasta())


class AbaTexto(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar em Word", self.salvar_word)
        self.criar_acao("2. Salvar em texto (TXT)", self.salvar_txt)

    def salvar_word(self):
        self.executar(pdf_para_word, self.pdf, destino=self.perguntar_arquivo(TIPO_WORD))

    def salvar_txt(self):
        self.executar(pdf_para_txt, self.pdf, destino=self.perguntar_arquivo(TIPO_TEXTO))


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
        # mostrar_mensagem vai junto para avisar qual página está sendo lida
        destino = self.perguntar_arquivo(tipo)
        self.executar(funcao, self.pdf, self.mostrar_mensagem, destino=destino)


class AbaComprimir(AbaUmPdf):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_acao("2. Salvar PDF menor", self.comprimir)

    def comprimir(self):
        self.executar(comprimir_pdf, self.pdf, destino=self.perguntar_arquivo(TIPO_PDF))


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