from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.pdf.juntar import juntar_pdfs


class TelaPdf(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.arquivos = []

        botao_adicionar = ctk.CTkButton(
            self, text="1. Adicionar PDFs", command=self.adicionar_pdfs
        )
        botao_adicionar.pack(anchor="w", pady=(20, 10))

        self.lista = ctk.CTkScrollableFrame(self, height=230)
        self.lista.pack(fill="x", pady=10)

        self.botao_juntar = ctk.CTkButton(
            self, text="2. Juntar PDFs", command=self.salvar_pdf, state="disabled"
        )
        self.botao_juntar.pack(anchor="w", pady=10)

        self.mensagem = ctk.CTkLabel(
            self, text="Adicione pelo menos dois PDFs.", wraplength=600, justify="left"
        )
        self.mensagem.pack(anchor="w", pady=10)

    def adicionar_pdfs(self):
        escolhidos = filedialog.askopenfilenames(
            title="Escolha os PDFs",
            filetypes=[("Arquivo PDF", "*.pdf")],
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

            nome = ctk.CTkLabel(
                linha, text=f"{posicao + 1}. {Path(arquivo).name}", anchor="w"
            )
            nome.pack(side="left", fill="x", expand=True)

        pode_juntar = len(self.arquivos) >= 2
        self.botao_juntar.configure(state="normal" if pode_juntar else "disabled")
        self.mensagem.configure(
            text=f"PDFs na lista: {len(self.arquivos)}"
            if pode_juntar
            else "Adicione pelo menos dois PDFs."
        )

    def salvar_pdf(self):
        nome = datetime.now().strftime("gctools_%Y%m%d_%H%M%S.pdf")
        destino = filedialog.asksaveasfilename(
            title="Onde salvar o PDF?",
            initialfile=nome,
            defaultextension=".pdf",
            filetypes=[("Arquivo PDF", "*.pdf")],
        )
        if not destino:
            return

        self.mensagem.configure(text="Juntando os PDFs...")
        self.update_idletasks()

        try:
            juntar_pdfs(self.arquivos, destino)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não foi possível juntar: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! PDF salvo em: {destino}")