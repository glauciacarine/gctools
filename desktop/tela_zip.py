from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.compression.compactador import criar_zip


class TelaZip(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.arquivos = []

        botao_escolher = ctk.CTkButton(
            self, text="1. Escolher arquivos", command=self.escolher_arquivos
        )
        botao_escolher.pack(anchor="w", pady=(20, 10))

        self.lista = ctk.CTkTextbox(self, height=250, state="disabled")
        self.lista.pack(fill="x", pady=10)

        self.botao_criar = ctk.CTkButton(
            self, text="2. Criar ZIP", command=self.salvar_zip, state="disabled"
        )
        self.botao_criar.pack(anchor="w", pady=10)

        self.mensagem = ctk.CTkLabel(
            self, text="Nenhum arquivo escolhido.", wraplength=600, justify="left"
        )
        self.mensagem.pack(anchor="w", pady=10)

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
        nome = datetime.now().strftime("gctools_%Y%m%d_%H%M%S.zip")
        destino = filedialog.asksaveasfilename(
            title="Onde salvar o ZIP?",
            initialfile=nome,
            defaultextension=".zip",
            filetypes=[("Arquivo ZIP", "*.zip")],
        )
        if not destino:
            return

        self.mensagem.configure(text="Criando o ZIP...")
        self.update_idletasks()

        try:
            criar_zip(self.arquivos, destino)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não foi possível criar o ZIP: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! ZIP salvo em: {destino}")