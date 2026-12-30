"""Monta uma versão do GCTools que abre em computadores sem Python."""

import importlib
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TRABALHO = RAIZ / "build"
SAIDA = RAIZ / "dist"

# O programa pronto começa por este arquivinho, criado na hora
INICIO = """from desktop.main import GCToolsApp

GCToolsApp().mainloop()
"""

# Arquivos que não são código, mas que o GCTools precisa levar junto
EXTRAS = ["desktop/gctools.ico", "desktop/gctools-logo.png", "core/pdf/ocr_dados"]


def conferir():
    """Para antes de começar se o GCTools não abriria nem neste computador."""
    try:
        importlib.import_module("desktop.main")
        montador = importlib.import_module("PyInstaller.__main__")
    except ImportError as erro:
        sys.exit(f"\nFalta uma peça: {erro}\nMande esta mensagem para o Claude.")

    for nome, modulo in (("OCR", "core.pdf.ocr"), ("Vídeo", "core.video.ferramentas")):
        print(f"{nome}: {'vai junto' if modulo in sys.modules else 'ainda não faz parte'}")
    return montador


def montar(montador):
    # A pasta fica fora do GitHub, porque o programa pronto é muito grande
    for pasta in (TRABALHO, SAIDA):
        pasta.mkdir(exist_ok=True)
        (pasta / ".gitignore").write_text("*\n", encoding="utf-8")

    inicio = TRABALHO / "GCTools.py"
    inicio.write_text(INICIO, encoding="utf-8")

    opcoes = [
        str(inicio),
        "--name=GCTools",
        "--windowed",
        "--noconfirm",
        "--clean",
        f"--icon={RAIZ / 'desktop' / 'gctools.ico'}",
        f"--paths={RAIZ}",
        f"--workpath={TRABALHO}",
        f"--specpath={TRABALHO}",
        f"--distpath={SAIDA}",
    ]
    for extra in EXTRAS:
        origem = RAIZ / extra
        if origem.exists():
            destino = extra if origem.is_dir() else str(Path(extra).parent)
            opcoes.append(f"--add-data={origem}:{destino}")
    montador.run(opcoes)


def compactar():
    print("\nCriando o ZIP para levar. Pode demorar um pouco...")
    return shutil.make_archive(str(SAIDA / "GCTools"), "zip", SAIDA, "GCTools")


if __name__ == "__main__":
    montar(conferir())
    print(f"\nPronto! Leve este arquivo para o outro computador:\n{compactar()}")