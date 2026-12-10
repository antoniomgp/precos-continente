# precos-continente

Preços de uma lista fixa de produtos do Continente.pt, lidos das páginas públicas de produto.
Um GitHub Action corre `atualizar.py` à sexta e atualiza `precos.json`.

- `produtos.json`: id → página do produto, nome, tamanho da embalagem.
- `precos.json`: id → preço atual (`ok: false` quando a página não pôde ser lida; fica o último preço conhecido).
