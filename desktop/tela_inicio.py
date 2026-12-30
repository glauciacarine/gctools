import customtkinter as ctk

# De 0 (invisível) a 1 (cor normal)
OPACIDADE = 0.25


class TelaInicio(ctk.CTkFrame):
    def __init__(self, pai, logotipo):
        super().__init__(pai, fg_color="transparent")

        # Usa uma cópia clarinha, para o logotipo do menu continuar normal
        suave = logotipo.convert("RGBA")
        transparencia = suave.getchannel("A").point(lambda valor: int(valor * OPACIDADE))
        suave.putalpha(transparencia)

        # Mostra o logotipo grande no centro da tela
        #imagem = ctk.CTkImage(suave, size=(300, 300))
        #desenho = ctk.CTkLabel(self, text="", image=imagem)
        #desenho.pack(pady=(30, 10))

        #frase = ctk.CTkLabel(
        #    self, text="Todos os seus arquivos, uma só caixa.", font=("Arial", 20)
        #)
        #frase.pack()