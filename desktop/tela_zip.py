from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.compression.compactador import criar_zip
from core.compression.extrator import extrair_zip

TIPO_ZIP = ("Arquivo ZIP", "*.zip")


class AbaCompactar(ctk.CTkFrame):
    """Escolhe arquivos e cria um ZIP com eles."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.arquivos = []

        ctk.CTkButton(
            self, text="1. Escolher arquivos", command=self.escolher_arquivos
        ).pack(anchor="w", pady=8)

        self.lista = ctk.CTkTextbox(self, height=200, state="disabled")
        self.lista.pack(fill="x", pady=8)

        self.botao_criar = ctk.CTkButton(
            self, text="2. Criar ZIP", command=self.salvar_zip, state="disabled"
        )
        self.botao_criar.pack(anchor="w", pady=8)

        self.mensagem = ctk.CTkLabel(
            self, text="Nenhum arquivo escolhido.", wraplength=600, justify="left"
        )
        self.mensagem.pack(anchor="w", pady=8)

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
        self.mensagem.configure(text=f"Arquivos escolhidos: {len(nomes)}")

    def salvar_zip(self):
        destino = filedialog.asksaveasfilename(
            title="Onde salvar o ZIP?",
            initialfile=datetime.now().strftime("gctools_%Y%m%d_%H%M%S.zip"),
            defaultextension=".zip",
            filetypes=[TIPO_ZIP],
        )
        if not destino:
            return

        self.mensagem.configure(text="Criando o ZIP...")
        self.update_idletasks()

        try:
            criar_zip(self.arquivos, destino)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não deu certo: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! Salvo em: {destino}")


class AbaExtrair(ctk.CTkFrame):
    """Escolhe um ZIP e tira os arquivos de dentro dele."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.arquivo_zip = None

        ctk.CTkButton(self, text="1. Escolher ZIP", command=self.escolher_zip).pack(
            anchor="w", pady=8
        )
        self.nome = ctk.CTkLabel(self, text="Nenhum ZIP escolhido.", wraplength=600)
        self.nome.pack(anchor="w")

        self.botao_extrair = ctk.CTkButton(
            self, text="2. Extrair", command=self.extrair, state="disabled"
        )
        self.botao_extrair.pack(anchor="w", pady=8)

        self.mensagem = ctk.CTkLabel(self, text="", wraplength=600, justify="left")
        self.mensagem.pack(anchor="w", pady=8)

    def escolher_zip(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o ZIP", filetypes=[TIPO_ZIP]
        )
        if not escolhido:
            return

        self.arquivo_zip = escolhido
        self.nome.configure(text=Path(escolhido).name)
        self.botao_extrair.configure(state="normal")
        self.mensagem.configure(text="")

    def extrair(self):
        destino = filedialog.askdirectory(title="Em que pasta extrair?")
        if not destino:
            return

        self.mensagem.configure(text="Extraindo...")
        self.update_idletasks()

        try:
            pasta_nova = extrair_zip(self.arquivo_zip, destino)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não deu certo: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! Salvo em: {pasta_nova}")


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