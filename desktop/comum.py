"""Partes usadas por todas as telas."""

import threading
from datetime import datetime
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk


def perguntar_destino(tipo, titulo="Onde salvar?"):
    """Abre a janela de salvar, já com um nome como gctools_20261231_143000.pdf."""
    extensao = tipo[1].removeprefix("*")
    return filedialog.asksaveasfilename(
        title=titulo,
        initialfile=datetime.now().strftime("gctools_%Y%m%d_%H%M%S") + extensao,
        defaultextension=extensao,
        filetypes=[tipo],
    )


class Aba(ctk.CTkFrame):
    """O que todas as abas têm em comum: botões, mensagem e trabalho em paralelo."""

    def __init__(self, pai):
        super().__init__(pai, fg_color="transparent")
        self.botoes = []
        self.trabalho = None
        self.recado = ""
        self.resultado = ""
        self.mensagem = ctk.CTkLabel(self, text="", wraplength=600, justify="left")

    def criar_botao(self, texto, acao, ativo=True):
        botao = ctk.CTkButton(
            self, text=texto, command=acao, state="normal" if ativo else "disabled"
        )
        botao.pack(anchor="w", pady=8)
        self.botoes.append(botao)
        return botao

    def avisar(self, texto):
        self.mensagem.configure(text=texto)
        # Na primeira vez, coloca a mensagem embaixo do que já está na aba
        if not self.mensagem.winfo_manager():
            self.mensagem.pack(anchor="w", pady=8)

    def executar(self, funcao, *dados, destino):
        """Faz o trabalho em paralelo, para a janela não travar."""
        # Sem destino, a janela de salvar foi cancelada
        if not destino or self.trabalho:
            return
        for botao in self.botoes:
            botao.configure(state="disabled")

        self.recado = "Trabalhando..."
        self.trabalho = threading.Thread(
            target=self.trabalhar, args=(funcao, *dados, destino)
        )
        self.trabalho.start()
        self.acompanhar()

    def trabalhar(self, funcao, *dados):
        # Esta parte roda em paralelo, por isso não mexe em nada da tela
        try:
            self.resultado = f"Pronto! Salvo em: {funcao(*dados)}"
        except Exception as erro:
            self.resultado = self.explicar(erro)

    def explicar(self, erro):
        """Transforma qualquer erro em uma frase para a tela."""
        if isinstance(erro, (OSError, ValueError)):
            return f"Não deu certo: {erro}"
        return f"Aconteceu um erro inesperado: {erro!r}"

    def anotar(self, texto):
        """Guarda um recado do trabalho, que a tela mostra na próxima olhada."""
        self.recado = texto

    def acompanhar(self):
        # Olha o andamento cinco vezes por segundo, até o trabalho acabar
        if self.trabalho.is_alive():
            self.mostrar_andamento()
            self.after(200, self.acompanhar)
            return

        self.trabalho = None
        self.atualizar_botoes()
        self.avisar(self.resultado)

    def mostrar_andamento(self):
        self.avisar(self.recado)

    def atualizar_botoes(self):
        for botao in self.botoes:
            botao.configure(state="normal")


class ListaDeArquivos(ctk.CTkScrollableFrame):
    """Lista em que dá para subir, descer e tirar arquivos."""

    def __init__(self, pai, altura, ao_mudar=None):
        super().__init__(pai, height=altura)
        self.arquivos = []
        self.ao_mudar = ao_mudar

    def adicionar(self, novos):
        self.arquivos.extend(novos)
        self.mostrar()

    def mover(self, posicao, passo):
        nova = posicao + passo
        if 0 <= nova < len(self.arquivos):
            arquivo = self.arquivos.pop(posicao)
            self.arquivos.insert(nova, arquivo)
            self.mostrar()

    def remover(self, posicao):
        self.arquivos.pop(posicao)
        self.mostrar()

    def mostrar(self):
        # Apaga as linhas antigas e desenha a lista de novo
        for linha in self.winfo_children():
            linha.destroy()

        for posicao, arquivo in enumerate(self.arquivos):
            linha = ctk.CTkFrame(self, fg_color="transparent")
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

        if self.ao_mudar:
            self.ao_mudar()