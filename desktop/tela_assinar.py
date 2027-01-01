import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

from core.pdf.assinar import (
    assinar_pdf,
    calcular_caixa,
    contar_paginas,
    desenhar_pagina,
)
from desktop.comum import Aba, perguntar_destino
from desktop.janela_assinatura import JanelaAssinatura

TIPO_PDF = ("Arquivo PDF", "*.pdf")

# As cores do logotipo do GCTools
AZUL = "#2777BB"
LARANJA = "#E5572F"
AMARELO = "#F7B83D"
VERDE = "#30A46C"

# Nos pares, a primeira cor é do modo claro e a segunda, do modo escuro
CARTAO = ("#FFFFFF", "#2B2B2B")
CARTAO_MOUSE = ("#E3EEF8", "#3A3A3A")
BORDA = ("#C9D3DC", "#4A4A4A")
MESA = ("#DCE4EB", "#1E1E1E")
TEXTO = ("#33414E", "#DCE4EB")

# Texto do botão, aba que ele abre na janela de criar assinatura e cor do ícone
FORMAS = [
    ("Desenhar", "Desenhar", LARANJA),
    ("Digitar", "Digitar o nome", AMARELO),
    ("Imagem", "Enviar imagem", VERDE),
]

# Medidas da coluna de miniaturas
LARGURA_MINI = 84
ALTURA_MINI = 112


def cor_do_modo(par):
    """Escolhe a cor certa para o modo claro ou escuro."""
    return par[0] if ctk.get_appearance_mode() == "Light" else par[1]


def criar_icone(nome, cor):
    """Desenha o ícone de cada forma de assinar."""
    imagem = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    lapis = ImageDraw.Draw(imagem)
    if nome == "Desenhar":
        lapis.polygon([(30, 50), (68, 12), (84, 28), (46, 66), (24, 72)], fill=cor)
        lapis.line([(10, 86), (86, 86)], fill=cor, width=8)
    elif nome == "Digitar":
        lapis.rectangle((16, 14, 80, 28), fill=cor)
        lapis.rectangle((41, 14, 55, 84), fill=cor)
    else:
        lapis.rounded_rectangle((8, 14, 88, 82), radius=12, fill=cor)
        lapis.ellipse((58, 24, 74, 40), fill="white")
        lapis.polygon([(18, 72), (40, 38), (54, 56), (62, 48), (78, 72)], fill="white")
    return ctk.CTkImage(imagem, size=(26, 26))


class AbaAssinar(Aba):
    def __init__(self, pai):
        super().__init__(pai)
        self.pdf = None
        self.assinatura = None
        self.pagina = 0
        self.total = 0
        # Onde a assinatura foi colocada: número da página e centro
        self.lugar = None
        self.desenho = None
        self.canto = (0, 0)
        self.miniaturas = {}
        self.espera = None

        self.criar_barra()
        self.criar_painel()
        self.criar_miniaturas()
        self.criar_mesa()
        self.atualizar_tela()

    def zoom(self):
        """Devolve o zoom usado pelo Windows: 1.25 quer dizer 125%."""
        return ctk.ScalingTracker.get_widget_scaling(self)

    # ---------- Montagem da tela ----------

    def criar_barra(self):
        """A barra de cima: abrir o PDF e trocar de página."""
        barra = ctk.CTkFrame(self, fg_color=CARTAO, border_width=1, border_color=BORDA)
        barra.pack(fill="x", pady=(5, 10))

        self.botao_pdf = ctk.CTkButton(
            barra, text="Escolher PDF", width=120, command=self.escolher_pdf
        )
        self.botao_pdf.pack(side="left", padx=8, pady=8)

        self.botao_proxima = ctk.CTkButton(
            barra, text=">", width=32, command=lambda: self.abrir_pagina(self.pagina + 1)
        )
        self.botao_proxima.pack(side="right", padx=(0, 8))
        self.texto_pagina = ctk.CTkLabel(barra, text="", width=70, text_color=TEXTO)
        self.texto_pagina.pack(side="right")
        self.botao_anterior = ctk.CTkButton(
            barra, text="<", width=32, command=lambda: self.abrir_pagina(self.pagina - 1)
        )
        self.botao_anterior.pack(side="right")

        self.nome_pdf = ctk.CTkLabel(barra, text="", anchor="w", text_color=TEXTO)
        self.nome_pdf.pack(side="left", fill="x", expand=True, padx=5)

    def criar_painel(self):
        """O painel da direita: criar, arrastar, mudar o tamanho e assinar."""
        painel = ctk.CTkFrame(
            self, width=228, fg_color=CARTAO, border_width=1, border_color=BORDA
        )
        painel.pack(side="right", fill="y", padx=(10, 0))
        painel.pack_propagate(False)

        # O botão e o aviso entram primeiro, para nunca sumirem em janelas baixas
        self.botao_salvar = ctk.CTkButton(
            painel,
            text="Assinar",
            height=44,
            font=("Arial", 16, "bold"),
            command=self.salvar,
        )
        self.botao_salvar.pack(side="bottom", fill="x", padx=12, pady=12)
        self.mensagem = ctk.CTkLabel(
            painel,
            text="",
            fg_color="#FDE9BF",
            text_color="#4A3A12",
            corner_radius=8,
            wraplength=180,
            justify="left",
        )
        self.mensagem.pack(side="bottom", fill="x", padx=12, ipady=6)

        self.criar_titulo(painel, "Criar assinatura")
        linha = ctk.CTkFrame(painel, fg_color="transparent")
        linha.pack(fill="x", padx=9)
        self.botoes = [self.botao_pdf, self.botao_salvar]
        for coluna, (texto, aba, cor) in enumerate(FORMAS):
            # As três colunas ficam sempre com a mesma largura
            linha.grid_columnconfigure(coluna, weight=1, uniform="formas")
            botao = ctk.CTkButton(
                linha,
                text=texto,
                image=criar_icone(texto, cor),
                compound="top",
                width=60,
                height=64,
                font=("Arial", 11),
                fg_color="transparent",
                hover_color=CARTAO_MOUSE,
                text_color=TEXTO,
                border_width=1,
                border_color=BORDA,
                command=lambda a=aba: self.criar_assinatura(a),
            )
            botao.grid(row=0, column=coluna, sticky="ew", padx=3)
            self.botoes.append(botao)

        self.criar_titulo(painel, "Sua assinatura")
        moldura = ctk.CTkFrame(
            painel, fg_color="white", border_width=2, border_color=AZUL
        )
        moldura.pack(fill="x", padx=12)
        self.cartao = tk.Canvas(
            moldura,
            width=10,
            height=int(56 * self.zoom()),
            background="white",
            highlightthickness=0,
        )
        self.cartao.pack(fill="x", padx=6, pady=6)
        self.cartao.bind("<B1-Motion>", self.posicionar)
        self.cartao.bind("<Configure>", lambda _: self.mostrar_cartao())

        self.criar_titulo(painel, "Tamanho")
        self.tamanho = ctk.CTkSlider(
            painel, from_=0.1, to=0.8, command=lambda _: self.mostrar_assinatura()
        )
        self.tamanho.set(0.3)
        self.tamanho.pack(fill="x", padx=12)

    def criar_titulo(self, painel, texto):
        titulo = ctk.CTkLabel(
            painel, text=texto, font=("Arial", 14, "bold"), text_color=TEXTO
        )
        titulo.pack(anchor="w", padx=12, pady=(8, 2))

    def criar_miniaturas(self):
        """A coluna da esquerda, com todas as páginas em tamanho pequeno."""
        coluna = ctk.CTkFrame(self, fg_color="transparent")
        coluna.pack(side="left", fill="y", padx=(0, 10))
        self.lista = tk.Canvas(
            coluna, width=int(LARGURA_MINI * self.zoom()), height=10, highlightthickness=0
        )
        self.lista.pack(side="left", fill="y", expand=True)
        self.barra_lista = ctk.CTkScrollbar(coluna, width=14, command=self.rolar_lista)
        self.lista.configure(yscrollcommand=self.barra_lista.set)

        self.lista.bind("<Button-1>", self.clicar_miniatura)
        self.lista.bind("<MouseWheel>", self.girar_roda)
        self.lista.bind("<Configure>", lambda _: self.mostrar_miniaturas())

    def criar_mesa(self):
        """O espaço do meio, onde a página aparece grande."""
        self.mesa = tk.Canvas(self, width=10, height=10, highlightthickness=0)
        self.mesa.pack(side="left", fill="both", expand=True)
        self.mesa.bind("<Button-1>", self.clicar_mesa)
        self.mesa.bind("<B1-Motion>", self.posicionar)
        self.mesa.bind("<Configure>", self.mudou_tamanho)

    # ---------- Abrir o PDF e trocar de página ----------

    def escolher_pdf(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o PDF", filetypes=[TIPO_PDF]
        )
        if not escolhido:
            return
        try:
            total = contar_paginas(escolhido)
        except (OSError, ValueError) as erro:
            self.avisar(str(erro))
            return

        self.pdf, self.total = escolhido, total
        self.lugar = None
        self.miniaturas.clear()
        # Começa na última página, onde costuma ficar a assinatura
        self.abrir_pagina(total - 1)

    def abrir_pagina(self, numero):
        if not 0 <= numero < self.total:
            return
        self.pagina = numero
        self.mostrar_pagina()
        # Se a página não abriu, o aviso do erro continua na tela
        if self.pdf:
            self.atualizar_tela()
            self.ir_para_miniatura()

    def mudou_tamanho(self, _):
        # Espera a janela parar de mudar de tamanho para desenhar uma vez só
        if self.espera:
            self.after_cancel(self.espera)
        self.espera = self.after(150, self.mostrar_pagina)

    def mostrar_pagina(self):
        """Desenha a página grande, do maior tamanho que couber."""
        self.espera = None
        self.mesa.delete("all")
        self.mesa.configure(background=cor_do_modo(MESA))
        largura, altura = self.mesa.winfo_width(), self.mesa.winfo_height()
        if not self.pdf:
            self.mostrar_convite(largura, altura)
            return

        folga = int(24 * self.zoom())
        try:
            self.desenho = desenhar_pagina(
                self.pdf, self.pagina, max(largura - folga, 50), max(altura - folga, 50)
            )
        except (OSError, ValueError):
            self.fechar_pdf()
            return

        x = (largura - self.desenho.width) // 2
        y = (altura - self.desenho.height) // 2
        self.canto = (x, y)
        self.imagem_pagina = ImageTk.PhotoImage(self.desenho)
        # Um retângulo um pouco deslocado faz a sombra da folha
        self.mesa.create_rectangle(
            x + 4,
            y + 4,
            x + self.desenho.width + 4,
            y + self.desenho.height + 4,
            fill=cor_do_modo(("#B4C0CB", "#0E0E0E")),
            outline="",
        )
        self.mesa.create_image(x, y, image=self.imagem_pagina, anchor="nw")
        self.mostrar_assinatura()

    def mostrar_convite(self, largura, altura):
        """Aparece no lugar da página enquanto nenhum PDF foi aberto."""
        self.mesa.configure(cursor="hand2")
        self.mesa.create_rectangle(
            20, 20, largura - 20, altura - 20, dash=(6, 4), width=2, outline=AZUL
        )
        self.mesa.create_text(
            largura // 2,
            altura // 2,
            text="Clique aqui para\nescolher o PDF",
            justify="center",
            fill=cor_do_modo(TEXTO),
            font=("Arial", -int(18 * self.zoom()), "bold"),
        )

    def fechar_pdf(self):
        """Volta ao começo quando o PDF não pode mais ser lido."""
        self.pdf = self.desenho = self.lugar = None
        self.pagina = self.total = 0
        self.miniaturas.clear()
        self.mostrar_pagina()
        self.atualizar_tela()
        self.avisar("Não consegui mais ler este PDF. Escolha o arquivo de novo.")

    # ---------- Miniaturas ----------

    def altura_da_vaga(self):
        """Espaço que cada miniatura ocupa, contando o número embaixo."""
        return int((ALTURA_MINI + 28) * self.zoom())

    def mostrar_miniaturas(self):
        """Desenha só as miniaturas visíveis, para abrir rápido PDFs grandes."""
        self.lista.delete("all")
        self.lista.configure(
            background=cor_do_modo(("gray92", "gray14")),
            scrollregion=(0, 0, 1, self.total * self.altura_da_vaga()),
        )
        vaga = self.altura_da_vaga()
        primeira = int(self.lista.canvasy(0) // vaga)
        ultima = int(self.lista.canvasy(self.lista.winfo_height()) // vaga)
        # A barra de rolagem só aparece quando as páginas não cabem na coluna
        if self.total * vaga > self.lista.winfo_height():
            self.barra_lista.pack(side="left", fill="y")
        else:
            self.barra_lista.pack_forget()

        for numero in range(max(primeira, 0), min(ultima + 1, self.total)):
            self.mostrar_miniatura(numero, numero * vaga)

    def mostrar_miniatura(self, numero, topo):
        zoom = self.zoom()
        imagem = self.pegar_miniatura(numero)
        if not imagem:
            return
        meio = int(LARGURA_MINI * zoom) // 2
        metade = imagem.width() // 2 + 2
        centro = topo + int(ALTURA_MINI * zoom) // 2 + 4
        alto = imagem.height() // 2 + 2

        aberta = numero == self.pagina
        self.lista.create_image(meio, centro, image=imagem)
        self.lista.create_rectangle(
            meio - metade,
            centro - alto,
            meio + metade,
            centro + alto,
            width=3 if aberta else 1,
            outline=AZUL if aberta else cor_do_modo(BORDA),
        )
        self.lista.create_text(
            meio,
            centro + alto + int(11 * zoom),
            text=str(numero + 1),
            fill=cor_do_modo(TEXTO),
            font=("Arial", -int(12 * zoom), "bold" if aberta else "normal"),
        )
        # Uma bolinha amarela marca a página que vai receber a assinatura
        if self.lugar and self.lugar[0] == numero:
            raio = int(7 * zoom)
            x, y = meio + metade - raio, centro - alto + raio
            self.lista.create_oval(
                x - raio, y - raio, x + raio, y + raio, fill=AMARELO, outline="white"
            )

    def pegar_miniatura(self, numero):
        """Desenha a miniatura na primeira vez e a guarda para as próximas."""
        if numero not in self.miniaturas:
            zoom = self.zoom()
            try:
                pequena = desenhar_pagina(
                    self.pdf,
                    numero,
                    int((LARGURA_MINI - 12) * zoom),
                    int((ALTURA_MINI - 8) * zoom),
                )
            except (OSError, ValueError):
                return None
            self.miniaturas[numero] = ImageTk.PhotoImage(pequena)
        return self.miniaturas[numero]

    def rolar_lista(self, *movimento):
        self.lista.yview(*movimento)
        self.mostrar_miniaturas()

    def girar_roda(self, roda):
        # Com poucas páginas, todas já aparecem e não há o que rolar
        if self.lista.yview() != (0.0, 1.0):
            self.rolar_lista("scroll", -1 if roda.delta > 0 else 1, "units")

    def clicar_miniatura(self, clique):
        self.abrir_pagina(int(self.lista.canvasy(clique.y) // self.altura_da_vaga()))

    def ir_para_miniatura(self):
        """Rola a coluna até a página aberta, se ela estiver escondida."""
        inicio, fim = self.lista.yview()
        if not inicio <= self.pagina / self.total <= fim - 1 / self.total:
            self.lista.yview_moveto(self.pagina / self.total)
        self.mostrar_miniaturas()

    # ---------- Assinatura ----------

    def criar_assinatura(self, aba):
        janela = JanelaAssinatura(self, self.usar_assinatura)
        janela.abas.set(aba)

    def usar_assinatura(self, assinatura):
        self.assinatura = assinatura
        self.mostrar_cartao()
        self.mostrar_assinatura()
        self.atualizar_tela()

    def mostrar_cartao(self):
        """Mostra a assinatura pronta no painel, para você arrastar."""
        self.cartao.delete("all")
        zoom = self.zoom()
        largura, altura = self.cartao.winfo_width(), self.cartao.winfo_height()
        if not self.assinatura:
            self.cartao.create_text(
                largura // 2,
                altura // 2,
                text="Ela aparece aqui\ndepois de criada",
                justify="center",
                fill="#6B7885",
                font=("Arial", -int(13 * zoom)),
            )
            return

        # Seis pontinhos mostram que o cartão pode ser arrastado
        self.cartao.configure(cursor="fleur")
        raio = 1.5 * zoom
        for coluna in (6, 13):
            for linha in (-8, 0, 8):
                x, y = coluna * zoom, altura / 2 + linha * zoom
                self.cartao.create_oval(
                    x - raio, y - raio, x + raio, y + raio, fill=AZUL, outline=""
                )

        esquerda = int(24 * zoom)
        pequena = self.assinatura.copy()
        pequena.thumbnail((max(largura - esquerda - 8, 1), max(altura - 8, 1)))
        self.imagem_cartao = ImageTk.PhotoImage(pequena)
        self.cartao.create_image(
            (esquerda + largura) // 2, altura // 2, image=self.imagem_cartao
        )

    def clicar_mesa(self, clique):
        if self.pdf:
            self.posicionar(clique)
        elif not self.trabalho:
            self.escolher_pdf()

    def posicionar(self, mouse):
        """Coloca a assinatura embaixo do mouse, se ele estiver sobre a página."""
        if not (self.pdf and self.assinatura):
            return
        # A posição na tela serve para o cartão e para a página
        x = mouse.x_root - self.mesa.winfo_rootx() - self.canto[0]
        y = mouse.y_root - self.mesa.winfo_rooty() - self.canto[1]
        largura, altura = self.desenho.size
        if not (0 <= x <= largura and 0 <= y <= altura):
            return

        mudou_de_pagina = not self.lugar or self.lugar[0] != self.pagina
        self.lugar = (self.pagina, (x / largura, y / altura))
        self.mostrar_assinatura()
        if mudou_de_pagina:
            self.atualizar_tela()

    def mostrar_assinatura(self):
        """Desenha a assinatura por cima da página aberta."""
        self.mesa.delete("assinatura")
        if not self.pdf:
            return
        self.mesa.configure(cursor="fleur" if self.assinatura else "")
        if not (self.assinatura and self.lugar and self.lugar[0] == self.pagina):
            return

        caixa = calcular_caixa(
            self.assinatura, self.desenho.size, self.lugar[1], self.tamanho.get()
        )
        esquerda, topo, direita, base = (round(lado) for lado in caixa)
        pequena = self.assinatura.resize(
            (max(direita - esquerda, 1), max(base - topo, 1))
        )
        self.imagem_assinatura = ImageTk.PhotoImage(pequena)
        x, y = self.canto
        self.mesa.create_image(
            x + esquerda,
            y + topo,
            image=self.imagem_assinatura,
            anchor="nw",
            tags="assinatura",
        )
        # O tracejado aparece só na tela, nunca no PDF
        self.mesa.create_rectangle(
            x + esquerda - 3,
            y + topo - 3,
            x + direita + 3,
            y + base + 3,
            dash=(4, 3),
            outline=AZUL,
            tags="assinatura",
        )

    # ---------- Avisos, botões e salvar ----------

    def atualizar_tela(self):
        """Atualiza os textos, os botões, as miniaturas e o aviso amarelo."""
        nome = Path(self.pdf).name if self.pdf else "Nenhum PDF aberto"
        self.nome_pdf.configure(text=nome if len(nome) <= 32 else nome[:31] + "…")
        self.texto_pagina.configure(
            text=f"{self.pagina + 1} de {self.total}" if self.pdf else "-"
        )
        self.botao_salvar.configure(
            text=f"Assinar página {self.lugar[0] + 1}" if self.lugar else "Assinar"
        )
        self.mostrar_miniaturas()
        if not self.trabalho:
            self.atualizar_botoes()
            self.avisar(self.proximo_passo())

    def proximo_passo(self):
        if not self.pdf:
            return "Comece escolhendo o PDF."
        if not self.assinatura:
            return "Agora crie a assinatura: desenhe, digite o nome ou envie uma imagem."
        if not self.lugar:
            return "Arraste a assinatura para a página ou clique onde ela deve ficar."
        if self.lugar[0] != self.pagina:
            return (
                f"A assinatura está na página {self.lugar[0] + 1}. "
                "Para trazê-la para esta página, clique onde ela deve ficar."
            )
        return "Arraste para ajustar. Se estiver bom, clique no botão abaixo."

    def atualizar_botoes(self):
        super().atualizar_botoes()
        pronto = self.pdf and self.assinatura and self.lugar
        self.botao_salvar.configure(state="normal" if pronto else "disabled")
        self.botao_anterior.configure(state="normal" if self.pagina > 0 else "disabled")
        tem_proxima = self.pagina + 1 < self.total
        self.botao_proxima.configure(state="normal" if tem_proxima else "disabled")

    def salvar(self):
        pagina, centro = self.lugar
        self.executar(
            assinar_pdf,
            self.pdf,
            self.assinatura,
            pagina,
            centro,
            self.tamanho.get(),
            destino=perguntar_destino(TIPO_PDF, "Onde salvar o PDF assinado?"),
        )