"""Partes usadas por todas as ferramentas que criam arquivos."""

import shutil
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def salvar_com_seguranca(destino, originais):
    """Grava com nome provisório e só troca para o nome final se der tudo certo."""
    destino = Path(destino)
    if destino.resolve() in [Path(original).resolve() for original in originais]:
        raise ValueError("O arquivo novo não pode substituir um dos originais.")

    # O final do nome continua por último, porque o FFmpeg escolhe o formato por ele
    provisorio = destino.with_name(f"{destino.stem}.parcial{destino.suffix}")
    try:
        yield provisorio
        provisorio.replace(destino)
    finally:
        provisorio.unlink(missing_ok=True)


@contextmanager
def salvar_em_pasta_nova(pasta_destino, nome):
    """Cria uma pasta nova e a apaga se algo falhar no meio do caminho."""
    pasta = criar_pasta_nova(Path(pasta_destino), nome)
    try:
        yield pasta
    except BaseException:
        shutil.rmtree(pasta, ignore_errors=True)
        raise


def criar_pasta_nova(pasta_destino, nome):
    """Cria uma pasta que ainda não existe, para nunca substituir arquivos."""
    nome = nome.strip(" .") or "arquivos"
    pasta = pasta_destino / nome
    numero = 2
    while pasta.exists():
        pasta = pasta_destino / f"{nome} ({numero})"
        numero += 1
    pasta.mkdir()
    return pasta