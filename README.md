# GCTools

Central de ferramentas para o dia a dia, que funciona no seu computador e sem internet.

## O que ele faz

- **ZIP:** compactar e extrair.
- **PDF:** juntar, dividir, converter, comprimir, ler texto de imagens (OCR).
- **Assinar:** colocar a sua assinatura em um PDF.
- **Vídeo:** cortar, juntar, converter, comprimir, extrair áudio e colocar legendas.
- **Em construção:** Imagens, Áudio e Organizador.

Os arquivos originais nunca são alterados. O resultado é sempre um arquivo novo.

## Como instalar

É preciso ter Windows 10 ou 11 de 64 bits e Python 3.13. No terminal, dentro da pasta do projeto:

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

O OCR precisa também dos arquivos `por.traineddata` e `pdf.ttf` na pasta `core/pdf/ocr_dados`.

## Como abrir

    .\.venv\Scripts\python.exe -m desktop.main

## Como testar

    .\.venv\Scripts\python.exe -m pytest

## Como gerar o programa pronto

    .\.venv\Scripts\python.exe gerar_programa.py

O resultado é o arquivo `dist/GCTools.zip`, que abre em computadores sem Python.

## Como o projeto é organizado

- `core`: faz o trabalho, sem saber nada das telas.
- `desktop`: mostra as telas e chama o `core`.
- `tests`: confere se tudo continua funcionando.

As licenças das bibliotecas estão em `THIRD_PARTY_LICENSES.md`.