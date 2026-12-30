import shutil
import zlib
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def extrair_zip(arquivo_zip, pasta_destino):
    """Extrai o ZIP para uma pasta nova dentro de pasta_destino."""
    arquivo_zip = Path(arquivo_zip)

    try:
        with ZipFile(arquivo_zip) as zip_aberto:
            # O primeiro bit ligado indica um arquivo protegido por senha
            if any(item.flag_bits & 1 for item in zip_aberto.infolist()):
                raise ValueError("Este ZIP tem senha, e o GCTools ainda não abre ZIP com senha.")

            pasta_nova = criar_pasta_nova(Path(pasta_destino), arquivo_zip.stem)
            try:
                zip_aberto.extractall(pasta_nova)
            except BaseException:
                # Se algo falhar, apaga só a pasta que acabou de ser criada
                shutil.rmtree(pasta_nova, ignore_errors=True)
                raise
    except (BadZipFile, zlib.error, EOFError) as erro:
        raise ValueError("O arquivo está danificado ou não é um ZIP.") from erro
    except NotImplementedError as erro:
        raise ValueError("Este ZIP usa um tipo de compactação que não é aceito.") from erro

    return pasta_nova


def criar_pasta_nova(pasta_destino, nome):
    """Cria uma pasta que ainda não existe, para nunca substituir arquivos."""
    nome = nome.strip(" .") or "zip_extraido"
    pasta = pasta_destino / nome
    numero = 2
    while pasta.exists():
        pasta = pasta_destino / f"{nome} ({numero})"
        numero += 1
    pasta.mkdir()
    return pasta