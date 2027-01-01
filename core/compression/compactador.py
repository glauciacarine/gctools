from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from core.arquivos import salvar_com_seguranca


def criar_zip(arquivos, destino):
    """Cria um ZIP em destino com cópias dos arquivos. Os originais não mudam."""
    arquivos = [Path(arquivo) for arquivo in arquivos]
    if not arquivos:
        raise ValueError("Escolha pelo menos um arquivo.")

    with salvar_com_seguranca(destino, arquivos) as provisorio:
        with ZipFile(provisorio, "w", ZIP_DEFLATED, strict_timestamps=False) as zip_novo:
            nomes_usados = set()
            for arquivo in arquivos:
                nome = nome_livre(arquivo, nomes_usados)
                zip_novo.write(arquivo, nome)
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