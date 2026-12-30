import tkinter as tk
from datetime import datetime
from tkinter import filedialog

import customtkinter as ctk
from PIL import ImageTk

from core.pdf.assinar import (
    assinar_pdf,
    calcular_caixa,
    contar_paginas,
    desenhar_pagina,
)
from desktop.janela_assinatura import JanelaAssinatura


class AbaAssinar(ctk.CTkFrame):
    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.pdf = None
        self.assinatura = None
        self.pagina = 0
        self.total = 0
        self.centro = (0.5, 0.8)

        self.criar_controles()

        # Do lado direito fica a página, onde você clica para posicionar
        self.folha = tk.Label(self, borderwidth=0, cursor="hand2")
        self.folha.bind("<Button-1>", self.posicionar)
        self.folha.bind("<B1-Motion>", self.posicionar)

    def criar_controles(self):
        lado = ctk.CTkFrame(self, fg_color="transparent")
        lado.pack(side="left", fill="y", padx=(0, 15))

        ctk.CTkButton(lado, text="1. Escolher PDF", command=self.escolher_pdf).pack(
            anchor="w", pady=(5, 8)
        )
        ctk.CTkButton(lado, text="2. Criar assinatura", command=self.criar_assinatura).pack(
            anchor="w", pady=(0, 12)
        )

        paginas = ctk.CTkFrame(lado, fg_color="transparent")
        paginas.pack(anchor="w", pady=(0, 8))
        ctk.CTkButton(
            paginas, text="<", width=32, command=lambda: self.mudar_pagina(-1)
        ).pack(side="left")
        self.texto_pagina = ctk.CTkLabel(paginas, text="Página -", width=120)
        self.texto_pagina.pack(side="left")
        ctk.CTkButton(
            paginas, text=">", width=32, command=lambda: self.mudar_pagina(1)
        ).pack(side="left")

        ctk.CTkLabel(lado, text="Tamanho da assinatura").pack(anchor="w")
        self.tamanho = ctk.CTkSlider(
            lado, from_=0.1, to=0.8, width=190, command=lambda _: self.mostrar_folha()
        )
        self.tamanho.set(0.3)
        self.tamanho.pack(anchor="w", pady=(0, 10))

        self.botao_salvar = ctk.CTkButton(
            lado, text="3. Salvar PDF assinado", command=self.salvar, state="disabled"
        )
        self.botao_salvar.pack(anchor="w", pady=(0, 8))

        self.mensagem = ctk.CTkLabel(
            lado, text="Comece escolhendo o PDF.", wraplength=210, justify="left"
        )
        self.mensagem.pack(anchor="w")

    def escolher_pdf(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o PDF", filetypes=[("Arquivo PDF", "*.pdf")]
        )
        if not escolhido:
            return
        try:
            total = contar_paginas(escolhido)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=str(erro))
            return

        # Começa na última página, onde costuma ficar a assinatura
        self.pdf, self.total, self.pagina = escolhido, total, total - 1
        self.carregar_folha()

    def criar_assinatura(self):
        JanelaAssinatura(self, self.usar_assinatura)

    def usar_assinatura(self, assinatura):
        self.assinatura = assinatura
        self.mostrar_folha()

    def mudar_pagina(self, passo):
        if 0 <= self.pagina + passo < self.total:
            self.pagina += passo
            self.carregar_folha()

    def carregar_folha(self):
        # Ajusta a página ao zoom usado pelo Windows
        zoom = ctk.ScalingTracker.get_widget_scaling(self)
        try:
            self.desenho = desenhar_pagina(
                self.pdf, self.pagina, int(380 * zoom), int(390 * zoom)
            )
        except (OSError, ValueError) as erro:
            self.pdf = None
            self.total = 0
            self.folha.pack_forget()
            self.botao_salvar.configure(state="disabled")
            self.mensagem.configure(text=str(erro))
            return
        self.texto_pagina.configure(text=f"Página {self.pagina + 1} de {self.total}")
        self.folha.pack(side="left", anchor="n", pady=5)
        self.mostrar_folha()

    def mostrar_folha(self):
        """Desenha a página com a assinatura por cima."""
        pronto = bool(self.pdf and self.assinatura)
        self.botao_salvar.configure(state="normal" if pronto else "disabled")
        if not self.pdf:
            self.mensagem.configure(text="Agora escolha o PDF.")
            return

        folha = self.desenho.copy()
        if self.assinatura:
            caixa = calcular_caixa(
                self.assinatura, folha.size, self.centro, self.tamanho.get()
            )
            esquerda, topo, direita, base = (round(lado) for lado in caixa)
            pequena = self.assinatura.resize(
                (max(direita - esquerda, 1), max(base - topo, 1))
            )
            folha.paste(pequena, (esquerda, topo), pequena)
            self.mensagem.configure(text="Clique na página onde quer a assinatura.")
        else:
            self.mensagem.configure(text="Agora crie a assinatura.")

        self.imagem_folha = ImageTk.PhotoImage(folha)
        self.folha.configure(image=self.imagem_folha)

    def posicionar(self, clique):
        largura, altura = self.desenho.size
        self.centro = (clique.x / largura, clique.y / altura)
        self.mostrar_folha()

    def salvar(self):
        destino = filedialog.asksaveasfilename(
            title="Onde salvar o PDF assinado?",
            initialfile=datetime.now().strftime("gctools_%Y%m%d_%H%M%S.pdf"),
            defaultextension=".pdf",
            filetypes=[("Arquivo PDF", "*.pdf")],
        )
        if not destino:
            return
        try:
            assinar_pdf(
                self.pdf,
                self.assinatura,
                self.pagina,
                self.centro,
                self.tamanho.get(),
                destino,
            )
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=f"Não deu certo: {erro}")
        else:
            self.mensagem.configure(text=f"Pronto! Salvo em: {destino}")