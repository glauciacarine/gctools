from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.compression.extrator import extrair_zip


class TelaExtrair(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.arquivo_zip = None

        botao_escolher = ctk.CTkButton(
            self, text="1. Escolher ZIP", command=self.escolher_zip
        )
        botao_escolher.pack(anchor="w", pady=(20, 10))

        self.botao_extrair = ctk.CTkButton(
            self, text="2. Extrair", command=self.extrair, state="disabled"
        )
        self.botao_extrair.pack(anchor="w", pady=10)

        self.mensagem = ctk.CTkLabel(
            self, text="Nenhum ZIP escolhido.", wraplength=600, justify="left"
        )
        self.mensagem.pack(anchor="w", pady=10)

    def escolher_zip(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o ZIP",
            filetypes=[("Arquivo ZIP", "*.zip")],
        )
        if not escolhido:
            return

        self.arquivo_zip = escolhido
        self.botao_extrair.configure(state="normal")
        self.mensagem.configure(text=f"ZIP escolhido: {Path(escolhido).name}")

    def extrair(self):
        destino = filedialog.askdirectory(title="Em que pasta extrair?")
        if not destino:
            return

        self.mensagem.configure(text="Extraindo...")
        self.update_idletasks()

        try:
            pasta_nova = extrair_zip(self.arquivo_zip, destino)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não foi possível extrair: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! Arquivos extraídos em: {pasta_nova}")