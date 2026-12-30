import threading
from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

from core.video.ferramentas import (
    Cancelado,
    Tarefa,
    colocar_legenda,
    comprimir,
    converter,
    cortar,
    escrever_tempo,
    extrair_audio,
    juntar,
    ler_tempo,
    ler_video,
    ver_momento,
)

TIPO_VIDEO = ("Vídeos", "*.mp4 *.mkv *.webm *.mov *.avi *.wmv *.m4v *.mpg *.mpeg *.3gp")
TIPO_LEGENDA = ("Legendas", "*.srt *.vtt *.ass")

# Para comprimir: menor lado da imagem e qualidade (maior = arquivo menor)
NIVEIS = {"Boa qualidade": (1080, 26), "Arquivo menor": (720, 30)}

# Tamanho máximo da imagem do vídeo na aba Cortar
LARGURA, ALTURA = 336, 189


class AbaVideo(ctk.CTkFrame):
    """O que todas as abas têm em comum: progresso, Cancelar e mensagem."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.tarefa = None
        self.resultado = ""
        self.botoes = []

        # Fica preso embaixo e só aparece enquanto um vídeo está sendo feito
        self.mensagem = ctk.CTkLabel(self, text="", wraplength=600, justify="left")
        self.mensagem.pack(side="bottom", anchor="w", pady=8)
        self.andamento = ctk.CTkFrame(self, fg_color="transparent")
        self.barra = ctk.CTkProgressBar(self.andamento, width=400)
        self.barra.pack(side="left", padx=(0, 15))
        ctk.CTkButton(
            self.andamento, text="Cancelar", width=90, command=self.cancelar
        ).pack(side="left")

    def criar_botao(self, texto, acao):
        botao = ctk.CTkButton(self, text=texto, command=acao)
        botao.pack(anchor="w", pady=8)
        self.botoes.append(botao)
        return botao

    def avisar(self, texto):
        self.mensagem.configure(text=texto)

    def perguntar_destino(self, extensao):
        return filedialog.asksaveasfilename(
            title="Onde salvar?",
            initialfile=datetime.now().strftime("gctools_%Y%m%d_%H%M%S") + extensao,
            defaultextension=extensao,
            filetypes=[(f"Arquivo {extensao[1:].upper()}", f"*{extensao}")],
        )

    def executar(self, funcao, *dados, extensao):
        destino = self.perguntar_destino(extensao)
        if not destino:
            return

        for botao in self.botoes:
            botao.configure(state="disabled")
        self.barra.set(0)
        self.andamento.pack(side="bottom", anchor="w", pady=8)

        # O vídeo é feito em paralelo, para a janela não travar
        self.tarefa = Tarefa()
        self.trabalho = threading.Thread(
            target=self.trabalhar, args=(funcao, *dados, destino)
        )
        self.trabalho.start()
        self.acompanhar()

    def trabalhar(self, funcao, *dados):
        # Esta parte roda em paralelo, por isso não mexe em nada da tela
        try:
            destino = funcao(self.tarefa, *dados)
        except Cancelado:
            self.resultado = "Cancelado. Nenhum arquivo foi criado."
        except (OSError, ValueError) as erro:
            self.resultado = f"Não deu certo: {erro}"
        except Exception as erro:
            self.resultado = f"Aconteceu um erro inesperado: {erro!r}"
        else:
            self.resultado = f"Pronto! Salvo em: {destino}"

    def acompanhar(self):
        # Olha o andamento cinco vezes por segundo, até o trabalho acabar
        if self.trabalho.is_alive():
            self.barra.set(self.tarefa.progresso)
            self.avisar(f"Trabalhando... {self.tarefa.progresso:.0%}")
            self.after(200, self.acompanhar)
            return

        self.andamento.pack_forget()
        for botao in self.botoes:
            botao.configure(state="normal")
        self.avisar(self.resultado)

    def cancelar(self):
        if self.tarefa:
            self.tarefa.cancelar()

    def destroy(self):
        # Se o GCTools for fechado no meio, o trabalho para junto
        self.cancelar()
        super().destroy()


class AbaUmVideo(AbaVideo):
    """Aba que trabalha com um vídeo só."""

    def __init__(self, pai):
        super().__init__(pai)
        self.video = None
        self.criar_botao("1. Escolher vídeo", self.escolher)
        self.nome = ctk.CTkLabel(self, text="Nenhum vídeo escolhido.", wraplength=600)
        self.nome.pack(anchor="w")

    def escolher(self):
        escolhido = filedialog.askopenfilename(
            title="Escolha o vídeo", filetypes=[TIPO_VIDEO]
        )
        if not escolhido:
            return
        try:
            dados = ler_video(escolhido)
        except (OSError, ValueError) as erro:
            self.avisar(f"Não deu certo: {erro}")
            return
        self.video = escolhido
        duracao = escrever_tempo(dados.duracao)
        self.nome.configure(text=f"{Path(escolhido).name} (duração: {duracao})")
        self.avisar("")
        self.ao_escolher(dados)

    def ao_escolher(self, dados):
        """Cada aba pode fazer algo a mais depois da escolha."""

    def fazer(self, funcao, *dados, extensao):
        if not self.video:
            self.avisar("Escolha o vídeo primeiro.")
            return
        self.executar(funcao, self.video, *dados, extensao=extensao)


class AbaCortar(AbaUmVideo):
    """Mostra a imagem do vídeo para escolher o começo e o fim do trecho."""

    def __init__(self, pai):
        super().__init__(pai)
        self.duracao = 0.0
        self.momento = 0
        self.pedido = None
        self.busca = None
        self.imagem = None

        painel = ctk.CTkFrame(self, fg_color="transparent")
        painel.pack(anchor="w")
        self.criar_visor(painel)

        lado = ctk.CTkFrame(painel, fg_color="transparent")
        lado.pack(side="left", anchor="n", padx=(20, 0))
        self.inicio = self.criar_campo(lado, "Começo do trecho", "Começar aqui")
        self.fim = self.criar_campo(lado, "Fim do trecho", "Terminar aqui")

        self.criar_botao("2. Salvar trecho", self.salvar)

    def criar_visor(self, painel):
        visor = ctk.CTkFrame(painel, fg_color="transparent")
        visor.pack(side="left")

        # A moldura preta tem tamanho fixo, para nada sair do lugar
        moldura = ctk.CTkFrame(visor, LARGURA, ALTURA, corner_radius=0, fg_color="black")
        moldura.pack()
        moldura.pack_propagate(False)
        self.quadro = ctk.CTkLabel(
            moldura, text="O vídeo aparece aqui.", text_color="white"
        )
        self.quadro.pack(expand=True)
        self.vazia = ctk.CTkImage(Image.new("RGB", (1, 1)), size=(1, 1))

        self.controle = ctk.CTkSlider(
            visor, width=LARGURA, from_=0, to=1, command=self.ir_para, state="disabled"
        )
        self.controle.set(0)
        self.controle.pack(pady=(8, 4))

        linha = ctk.CTkFrame(visor, fg_color="transparent")
        linha.pack()
        for passo in (-10, -1, 1, 10):
            if passo == 1:
                self.relogio = ctk.CTkLabel(linha, text="00:00:00", width=80)
                self.relogio.pack(side="left")
            ctk.CTkButton(
                linha,
                text=f"{passo:+} s",
                width=50,
                command=lambda p=passo: self.ir_para(self.momento + p),
            ).pack(side="left", padx=3)

    def criar_campo(self, lado, titulo, texto_botao):
        ctk.CTkLabel(lado, text=titulo).pack(anchor="w")
        campo = ctk.CTkEntry(lado, width=140)
        campo.insert(0, "00:00:00")
        campo.pack(anchor="w")
        # Apertar Enter no campo mostra a imagem daquele tempo
        campo.bind("<Return>", lambda evento: self.mostrar_campo(campo))
        ctk.CTkButton(
            lado, text=texto_botao, command=lambda: self.marcar(campo)
        ).pack(anchor="w", pady=(6, 14))
        return campo

    def ao_escolher(self, dados):
        self.duracao = dados.duracao
        segundos = max(int(dados.duracao), 1)
        self.controle.configure(state="normal", to=segundos, number_of_steps=segundos)
        self.escrever(self.inicio, 0)
        self.escrever(self.fim, dados.duracao)
        self.ir_para(0)

    def escrever(self, campo, segundos):
        campo.delete(0, "end")
        campo.insert(0, escrever_tempo(segundos))

    def marcar(self, campo):
        if not self.video:
            self.avisar("Escolha o vídeo primeiro.")
            return
        self.escrever(campo, self.momento)

    def mostrar_campo(self, campo):
        try:
            self.ir_para(ler_tempo(campo.get()))
        except ValueError as erro:
            self.avisar(f"Não deu certo: {erro}")

    def ir_para(self, segundos):
        if not self.video:
            return
        self.momento = min(max(round(segundos), 0), int(self.duracao))
        self.controle.set(self.momento)
        self.relogio.configure(text=escrever_tempo(self.momento))

        # Guarda só o último pedido, para não acumular ao arrastar
        self.pedido = (self.video, self.momento, self.duracao)
        if not self.busca:
            self.buscar_imagem()

    def buscar_imagem(self):
        # A imagem é buscada em paralelo, para o controle não travar
        pedido, self.pedido = self.pedido, None
        self.imagem = None
        self.busca = threading.Thread(target=self.pegar_imagem, args=pedido, daemon=True)
        self.busca.start()
        self.after(30, self.esperar_imagem)

    def pegar_imagem(self, *pedido):
        try:
            # Pega com o dobro do tamanho, para ficar nítida em telas com zoom
            self.imagem = ver_momento(*pedido, LARGURA * 2, ALTURA * 2)
        except (OSError, ValueError):
            self.imagem = None

    def esperar_imagem(self):
        if self.busca.is_alive():
            self.after(30, self.esperar_imagem)
            return

        self.busca = None
        if self.imagem:
            self.mostrar_imagem(self.imagem)
        else:
            self.quadro.configure(text="Sem imagem neste ponto.", image=self.vazia)
        if self.pedido:
            self.buscar_imagem()

    def mostrar_imagem(self, imagem):
        escala = min(LARGURA / imagem.width, ALTURA / imagem.height)
        tamanho = (round(imagem.width * escala), round(imagem.height * escala))
        self.quadro.configure(text="", image=ctk.CTkImage(imagem, size=tamanho))

    def salvar(self):
        self.fazer(cortar, self.inicio.get(), self.fim.get(), extensao=".mp4")


class AbaJuntar(AbaVideo):
    def __init__(self, pai):
        super().__init__(pai)
        self.videos = []
        self.criar_botao("1. Adicionar vídeos", self.adicionar)
        self.lista = ctk.CTkScrollableFrame(self, height=150)
        self.lista.pack(fill="x", pady=8)
        self.criar_botao("2. Juntar vídeos", self.salvar)
        self.avisar("O vídeo final fica com o tamanho do primeiro da lista.")

    def adicionar(self):
        escolhidos = filedialog.askopenfilenames(
            title="Escolha os vídeos", filetypes=[TIPO_VIDEO]
        )
        self.videos.extend(escolhidos)
        self.mostrar_lista()

    def mover(self, posicao, passo):
        nova = posicao + passo
        if 0 <= nova < len(self.videos):
            video = self.videos.pop(posicao)
            self.videos.insert(nova, video)
            self.mostrar_lista()

    def remover(self, posicao):
        self.videos.pop(posicao)
        self.mostrar_lista()

    def mostrar_lista(self):
        # Apaga as linhas antigas e desenha a lista de novo
        for linha in self.lista.winfo_children():
            linha.destroy()

        for posicao, video in enumerate(self.videos):
            linha = ctk.CTkFrame(self.lista, fg_color="transparent")
            linha.pack(fill="x", pady=2)
            acoes = [
                ("X", lambda p=posicao: self.remover(p)),
                ("↓", lambda p=posicao: self.mover(p, 1)),
                ("↑", lambda p=posicao: self.mover(p, -1)),
            ]
            for texto, acao in acoes:
                botao = ctk.CTkButton(linha, text=texto, width=32, command=acao)
                botao.pack(side="right", padx=2)
            nome = f"{posicao + 1}. {Path(video).name}"
            ctk.CTkLabel(linha, text=nome, anchor="w").pack(
                side="left", fill="x", expand=True
            )

    def salvar(self):
        if len(self.videos) < 2:
            self.avisar("Adicione pelo menos dois vídeos.")
            return
        # Manda uma cópia da lista, para ela poder mudar durante o trabalho
        self.executar(juntar, list(self.videos), extensao=".mp4")


class AbaConverter(AbaUmVideo):
    def __init__(self, pai):
        super().__init__(pai)
        ctk.CTkLabel(self, text="Novo formato:").pack(anchor="w", pady=(10, 0))
        self.formato = ctk.CTkSegmentedButton(self, values=["MP4", "MKV", "WEBM"])
        self.formato.set("MP4")
        self.formato.pack(anchor="w", pady=(0, 5))
        self.criar_botao("2. Converter", self.salvar)

    def salvar(self):
        self.fazer(converter, extensao=f".{self.formato.get().lower()}")


class AbaComprimir(AbaUmVideo):
    def __init__(self, pai):
        super().__init__(pai)
        ctk.CTkLabel(self, text="O que é mais importante?").pack(
            anchor="w", pady=(10, 0)
        )
        self.nivel = ctk.CTkSegmentedButton(self, values=list(NIVEIS))
        self.nivel.set("Boa qualidade")
        self.nivel.pack(anchor="w", pady=(0, 5))
        self.criar_botao("2. Salvar vídeo menor", self.salvar)

    def salvar(self):
        self.fazer(comprimir, *NIVEIS[self.nivel.get()], extensao=".mp4")


class AbaAudio(AbaUmVideo):
    def __init__(self, pai):
        super().__init__(pai)
        self.criar_botao("2. Salvar som em MP3", self.salvar)

    def salvar(self):
        self.fazer(extrair_audio, extensao=".mp3")


class AbaLegendas(AbaUmVideo):
    def __init__(self, pai):
        super().__init__(pai)
        self.legenda = None
        self.criar_botao("2. Escolher legenda", self.escolher_legenda)
        self.nome_legenda = ctk.CTkLabel(
            self, text="Nenhuma legenda escolhida.", wraplength=600
        )
        self.nome_legenda.pack(anchor="w")
        self.criar_botao("3. Salvar com legenda fixa (MP4)", lambda: self.salvar(".mp4"))
        self.criar_botao(
            "3. Salvar com legenda que liga e desliga (MKV)", lambda: self.salvar(".mkv")
        )

    def escolher_legenda(self):
        escolhida = filedialog.askopenfilename(
            title="Escolha a legenda", filetypes=[TIPO_LEGENDA]
        )
        if escolhida:
            self.legenda = escolhida
            self.nome_legenda.configure(text=Path(escolhida).name)

    def salvar(self, extensao):
        if not self.legenda:
            self.avisar("Escolha a legenda primeiro.")
            return
        self.fazer(colocar_legenda, self.legenda, extensao=extensao)


class TelaVideo(ctk.CTkFrame):
    """A tela Vídeo: junta todas as abas."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        abas = ctk.CTkTabview(self, anchor="w")
        abas.pack(fill="both", expand=True, pady=(5, 0))

        for nome, tipo in (
            ("Cortar", AbaCortar),
            ("Juntar", AbaJuntar),
            ("Converter", AbaConverter),
            ("Comprimir", AbaComprimir),
            ("Extrair áudio", AbaAudio),
            ("Legendas", AbaLegendas),
        ):
            tipo(abas.add(nome)).pack(fill="both", expand=True, padx=10)
        self.abas = abas