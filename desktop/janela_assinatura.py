import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from core.pdf.assinar import (
    assinatura_de_imagem,
    assinatura_de_nome,
    assinatura_de_tracos,
    fontes_disponiveis,
)

# Cores da caneta, em vermelho, verde e azul
CORES = {"Azul": (20, 40, 130), "Preto": (20, 20, 20)}


class JanelaAssinatura(ctk.CTkToplevel):
    """Janela para criar a assinatura: desenhar, digitar o nome ou enviar imagem."""

    def __init__(self, pai, ao_terminar):
        super().__init__(pai)
        self.ao_terminar = ao_terminar
        self.tracos = []

        self.title("Criar assinatura")
        self.geometry("560x430")
        self.resizable(False, False)
        self.iconbitmap(str(Path(__file__).parent / "gctools.ico"))

        # Mantém esta janela na frente até a assinatura ficar pronta
        self.transient(pai.winfo_toplevel())
        self.after(200, self.ficar_na_frente)

        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(12, 0))
        ctk.CTkLabel(topo, text="Cor da caneta:").pack(side="left", padx=(0, 10))
        self.cor = ctk.CTkSegmentedButton(
            topo, values=list(CORES), command=lambda _: self.trocar_cor()
        )
        self.cor.set("Azul")
        self.cor.pack(side="left")

        self.mensagem = ctk.CTkLabel(self, text="", wraplength=500)
        self.mensagem.pack(side="bottom", pady=(0, 8))

        abas = ctk.CTkTabview(self)
        abas.pack(fill="both", expand=True, padx=20, pady=(5, 5))
        self.criar_aba_desenhar(abas.add("Desenhar"))
        self.criar_aba_digitar(abas.add("Digitar o nome"))
        self.criar_aba_imagem(abas.add("Enviar imagem"))
        self.abas = abas

    def ficar_na_frente(self):
        self.lift()
        self.focus()
        self.grab_set()

    def cor_atual(self):
        return CORES[self.cor.get()]

    def trocar_cor(self):
        self.quadro.itemconfigure("traco", fill=self.cor_do_quadro())
        self.mostrar_nomes()

    def terminar(self, criar, *dados):
        """Cria a assinatura, entrega para a aba Assinar e fecha a janela."""
        try:
            assinatura = criar(*dados)
        except (OSError, ValueError) as erro:
            self.mensagem.configure(text=str(erro))
            return
        self.destroy()
        self.ao_terminar(assinatura)

    # ---------- Desenhar ----------

    def criar_aba_desenhar(self, aba):
        zoom = ctk.ScalingTracker.get_widget_scaling(self)
        self.grossura = 4 * zoom
        self.quadro = tk.Canvas(
            aba,
            width=int(480 * zoom),
            height=int(200 * zoom),
            background="white",
            highlightthickness=0,
            cursor="pencil",
        )
        self.quadro.pack(pady=(5, 10))
        self.quadro.bind("<Button-1>", self.comecar_traco)
        self.quadro.bind("<B1-Motion>", self.continuar_traco)

        botoes = ctk.CTkFrame(aba, fg_color="transparent")
        botoes.pack()
        ctk.CTkButton(botoes, text="Limpar", command=self.limpar).pack(
            side="left", padx=5
        )
        ctk.CTkButton(botoes, text="Usar este desenho", command=self.usar_desenho).pack(
            side="left", padx=5
        )

    def cor_do_quadro(self):
        # O tkinter usa a cor escrita assim: #142882
        return "#{:02x}{:02x}{:02x}".format(*self.cor_atual())

    def comecar_traco(self, mouse):
        self.tracos.append([(mouse.x, mouse.y)])
        self.riscar(mouse.x, mouse.y, mouse.x, mouse.y)

    def continuar_traco(self, mouse):
        x, y = self.tracos[-1][-1]
        self.tracos[-1].append((mouse.x, mouse.y))
        self.riscar(x, y, mouse.x, mouse.y)

    def riscar(self, x1, y1, x2, y2):
        self.quadro.create_line(
            x1, y1, x2, y2,
            width=self.grossura,
            fill=self.cor_do_quadro(),
            capstyle="round",
            tags="traco",
        )

    def limpar(self):
        self.tracos.clear()
        self.quadro.delete("all")

    def usar_desenho(self):
        self.terminar(
            assinatura_de_tracos, self.tracos, self.cor_atual(), self.grossura
        )

    # ---------- Digitar o nome ----------

    def criar_aba_digitar(self, aba):
        self.nome = ctk.CTkEntry(aba, width=480, placeholder_text="Digite o seu nome")
        self.nome.pack(pady=(5, 8))
        self.nome.bind("<KeyRelease>", lambda _: self.mostrar_nomes())

        lista = ctk.CTkScrollableFrame(aba, label_text="Clique na letra que preferir")
        lista.pack(fill="both", expand=True)

        # Um botão para cada fonte encontrada no computador
        self.opcoes = []
        for fonte in fontes_disponiveis().values():
            botao = ctk.CTkButton(
                lista,
                text="",
                height=60,
                fg_color="white",
                hover_color="#D6E6F5",
                command=lambda f=fonte: self.usar_nome(f),
            )
            botao.pack(fill="x", pady=3)
            self.opcoes.append((botao, fonte))
        if not self.opcoes:
            ctk.CTkLabel(lista, text="Nenhuma fonte de assinatura encontrada.").pack()
        self.mostrar_nomes()

    def mostrar_nomes(self):
        nome = self.nome.get().strip() or "Seu nome"
        for botao, fonte in self.opcoes:
            escrito = assinatura_de_nome(nome, fonte, self.cor_atual())
            # Reduz para caber no botão, sem deformar
            escala = min(400 / escrito.width, 44 / escrito.height)
            tamanho = (max(escrito.width * escala, 1), max(escrito.height * escala, 1))
            botao.configure(image=ctk.CTkImage(escrito, size=tamanho))

    def usar_nome(self, fonte):
        self.terminar(assinatura_de_nome, self.nome.get(), fonte, self.cor_atual())

    # ---------- Enviar imagem ----------

    def criar_aba_imagem(self, aba):
        ctk.CTkLabel(
            aba,
            text="Assine em um papel branco, tire uma foto bem iluminada\n"
            "e escolha a imagem aqui. A cor continua a da foto.",
        ).pack(pady=(25, 15))
        self.tirar_fundo = ctk.CTkSwitch(aba, text="Tirar o fundo branco")
        self.tirar_fundo.select()
        self.tirar_fundo.pack(pady=(0, 15))
        ctk.CTkButton(aba, text="Escolher imagem", command=self.usar_imagem).pack()

    def usar_imagem(self):
        escolhida = filedialog.askopenfilename(
            parent=self,
            title="Escolha a imagem da assinatura",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.bmp *.webp")],
        )
        if escolhida:
            self.terminar(
                assinatura_de_imagem, escolhida, bool(self.tirar_fundo.get())
            )