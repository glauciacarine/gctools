import ctypes
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

from desktop.tela_assinar import AbaAssinar
from desktop.tela_inicio import TelaInicio
from desktop.tela_pdf import TelaPdf
from desktop.tela_video import TelaVideo
from desktop.tela_zip import TelaZip

PASTA = Path(__file__).parent

SECOES = [
    "Início",
    "ZIP",
    "PDF",
    "Assinar",
    "Imagens",
    "Áudio",
    "Vídeo",
    "Organizador",
]


class GCToolsApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("GCTools")
        self.geometry("900x600")
        self.iconbitmap(str(PASTA / "gctools.ico"))
        self.logotipo = Image.open(PASTA / "gctools-logo.png")

        # A coluna 1 (área principal) e a linha 0 crescem com a janela
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.criar_menu()
        self.criar_area_principal()
        self.mostrar_secao("Início")

    def criar_menu(self):
        menu = ctk.CTkFrame(self, width=200, corner_radius=0)
        menu.grid(row=0, column=0, sticky="ns")

        nome = ctk.CTkLabel(menu, text="GCTools", font=("Arial", 24, "bold"))
        nome.pack(padx=20, pady=(20, 30))

        # Cria um botão para cada item da lista SECOES
        for secao in SECOES:
            botao = ctk.CTkButton(
                menu,
                text=secao,
                command=lambda s=secao: self.mostrar_secao(s),
            )
            botao.pack(padx=20, pady=6, fill="x")

        botao_fechar = ctk.CTkButton(
            menu,
            text="Fechar",
            fg_color="#B3261E",
            hover_color="#8C1D18",
            command=self.destroy,
        )
        botao_fechar.pack(side="bottom", padx=20, pady=20, fill="x")

    def criar_area_principal(self):
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.grid(row=0, column=1, sticky="nsew", padx=30, pady=30)

        self.titulo = ctk.CTkLabel(area, text="", font=("Arial", 28, "bold"))
        self.titulo.pack(anchor="w")

        # Liga cada seção à tela dela
        self.telas = {
            "Início": TelaInicio(area, self.logotipo),
            "ZIP": TelaZip(area),
            "PDF": TelaPdf(area),
            "Assinar": AbaAssinar(area),
            "Vídeo": TelaVideo(area),
        }
        # Aparece nas seções que ainda não têm tela
        self.em_construcao = ctk.CTkLabel(area, text="Em construção", font=("Arial", 20))

    def mostrar_secao(self, secao):
        self.titulo.configure(text=secao)

        # Esconde tudo e mostra só a tela da seção escolhida
        for tela in (*self.telas.values(), self.em_construcao):
            tela.pack_forget()
        tela = self.telas.get(secao, self.em_construcao)
        tela.pack(fill="both", expand=True)

    def report_callback_exception(self, tipo, erro, rastro):
        """Mostra os erros que nenhuma tela esperava, em vez de escondê-los."""
        if issubclass(tipo, tk.TclError):
            # Avisos internos da janela continuam só no terminal
            super().report_callback_exception(tipo, erro, rastro)
        else:
            messagebox.showerror("GCTools", f"Aconteceu um erro inesperado: {erro!r}")


if __name__ == "__main__":
    # Faz a barra de tarefas do Windows usar o ícone do GCTools, não o do Python
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GCTools")

    app = GCToolsApp()
    app.mainloop()