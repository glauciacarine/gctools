from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.compression.compactador import criar_zip
from core.compression.extrator import extrair_zip
from desktop.comum import Aba, perguntar_destino

TIPO_ZIP = ("Arquivo ZIP", "*.zip")


class AbaCompactar(Aba):
    """Escolhe arquivos e cria um ZIP com eles."""

    def __init__(self, pai):
        super().__init__(pai)
        self.arquivos = []
        self.criar_botao("1. Escolher arquivos", self.escolher_arquivos)
        self.lista = ctk.CTkTextbox(self, height=200, state="disabled")
        self.lista.pack(fill="x", pady=8)
        self.botao_criar = self.criar_botao("2. Criar ZIP", self.salvar_zip, ativo=False)
        self.avisar("Nenhum arquivo escolhido.")

    def escolher_arquivos(self):
        escolhidos = filedialog.askopenfilenames(title="Escolha os arquivos")
        if not escolhidos:
            return

        self.arquivos = list(escolhidos)
        nomes = [Path(arquivo).name for arquivo in self.arquivos]

        self.lista.configure(state="normal")
        self.lista.delete("1.0", "end")
        self.lista.insert("1.0", "\n".join(nomes))
        self.lista.configure(state="disabled")

        self.botao_criar.configure(state="normal")
        self.avisar(f"Arquivos escolhidos: {len(nomes)}")

    def salvar_zip(self):
        destino = perguntar_destino(TIPO_ZIP, "Onde salvar o ZIP?")
        self.executar(criar_zip, self.arquivos, destino=destino)


class AbaExtrair(Aba):
    """Escolhe um ZIP e tira os arquivos de dentro dele."""

    def __init__(self, pai):
        super().__init__(pai)
        self.arquivo_zip = None
        self.criar_botao("1. Escolher ZIP", self.escolher_zip)
        self.nome = ctk.CTkLabel(self, text="Nenhum ZIP escolhido.", wraplength=600)
        self.nome.pack(anchor="w")
        self.botao_extrair = self.criar_botao("2. Extrair", self.extrair, ativo=False)

    def escolher_zip(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o ZIP", filetypes=[TIPO_ZIP]
        )
        if not escolhido:
            return

        self.arquivo_zip = escolhido
        self.nome.configure(text=Path(escolhido).name)
        self.botao_extrair.configure(state="normal")
        self.avisar("")

    def extrair(self):
        destino = filedialog.askdirectory(title="Em que pasta extrair?")
        self.executar(extrair_zip, self.arquivo_zip, destino=destino)


class TelaZip(ctk.CTkFrame):
    """A tela ZIP: junta as abas Compactar e Extrair."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        abas = ctk.CTkTabview(self, anchor="w")
        abas.pack(fill="both", expand=True, pady=(5, 0))

        self.compactar = AbaCompactar(abas.add("Compactar"))
        self.extrair = AbaExtrair(abas.add("Extrair"))

        self.abas = abas
        for aba in (self.compactar, self.extrair):
            aba.pack(fill="both", expand=True, padx=10)