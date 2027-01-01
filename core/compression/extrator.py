import zlib
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from core.arquivos import salvar_em_pasta_nova


def extrair_zip(arquivo_zip, pasta_destino):
    """Extrai o ZIP para uma pasta nova dentro de pasta_destino."""
    arquivo_zip = Path(arquivo_zip)

    try:
        with ZipFile(arquivo_zip) as zip_aberto:
            # O primeiro bit ligado indica um arquivo protegido por senha
            if any(item.flag_bits & 1 for item in zip_aberto.infolist()):
                raise ValueError("Este ZIP tem senha, e o GCTools ainda não abre ZIP com senha.")

            with salvar_em_pasta_nova(pasta_destino, arquivo_zip.stem) as pasta_nova:
                zip_aberto.extractall(pasta_nova)
    except (BadZipFile, zlib.error, EOFError) as erro:
        raise ValueError("O arquivo está danificado ou não é um ZIP.") from erro
    except NotImplementedError as erro:
        raise ValueError("Este ZIP usa um tipo de compactação que não é aceito.") from erro

    return pasta_nova