from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def criar_zip(arquivos, destino):
    """Cria um ZIP em destino com cópias dos arquivos. Os originais não mudam."""
    arquivos = [Path(arquivo) for arquivo in arquivos]
    destino = Path(destino)

    if not arquivos:
        raise ValueError("Escolha pelo menos um arquivo.")
    if destino.resolve() in [arquivo.resolve() for arquivo in arquivos]:
        raise ValueError("O ZIP não pode substituir um dos arquivos escolhidos.")

    # Grava com um nome provisório, para nunca deixar um ZIP pela metade
    provisorio = destino.with_name(destino.name + ".parcial")
    try:
        with ZipFile(provisorio, "w", ZIP_DEFLATED, strict_timestamps=False) as zip_novo:
            nomes_usados = set()
            for arquivo in arquivos:
                nome = nome_livre(arquivo, nomes_usados)
                zip_novo.write(arquivo, nome)
        provisorio.replace(destino)
    finally:
        provisorio.unlink(missing_ok=True)

    return destino


def nome_livre(arquivo, nomes_usados):
    """Evita dois arquivos com o mesmo nome dentro do ZIP."""
    nome = arquivo.name
    numero = 2
    while nome.lower() in nomes_usados:
        nome = f"{arquivo.stem} ({numero}){arquivo.suffix}"
        numero += 1
    nomes_usados.add(nome.lower())
    return nome