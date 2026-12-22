"""Cria arquivos fictícios que passam por todas as regras de conciliação."""

from pathlib import Path

import pandas as pd

PASTA = Path(__file__).parent
COLUNAS = ["data", "descricao", "documento", "valor"]

EXTRATO = [
    ("01/12/2026", "PIX RECEBIDO CLIENTE ALFA", "10231", "4.850,00"),
    ("01/12/2026", "TED FORNECEDOR BETA", "88120", "-1.920,35"),
    ("02/12/2026", "BOLETO ENERGIA", "", "-742,18"),
    ("03/12/2026", "LIQUIDACAO CARTOES", "", "3.615,40"),
    ("04/12/2026", "PIX RECEBIDO CLIENTE GAMA", "", "1.200,00"),
    ("07/12/2026", "TARIFA PACOTE SERVICOS", "", "-89,90"),
    ("08/12/2026", "TED FORNECEDOR DELTA", "88135", "-5.300,00"),
    ("09/12/2026", "PIX RECEBIDO CLIENTE ALFA", "10260", "4.850,00"),
    ("10/12/2026", "RENDIMENTO APLICACAO", "", "31,27"),
    ("11/12/2026", "BOLETO INTERNET", "", "-219,90"),
]
ERP = [
    ("2026-12-01", "Recebimento NF 501 - Alfa", "10231", "4850.00"),
    ("2026-12-01", "Pagamento NF 7781 - Beta", "88120", "-1920.35"),
    ("2026-12-02", "Energia elétrica", "CP-310", "-742.18"),
    ("2026-12-02", "Venda cartão 0091", "", "1240.50"),
    ("2026-12-02", "Venda cartão 0092", "", "980.00"),
    ("2026-12-03", "Venda cartão 0093", "", "1394.90"),
    ("2026-12-05", "Recebimento NF 503 - Gama", "", "1200.00"),
    ("2026-12-08", "Pagamento NF 7790 - Delta", "88135", "-5300.00"),
    ("2026-12-09", "Recebimento NF 509 - Alfa", "10260", "4850.00"),
    ("2026-12-11", "Internet", "CP-318", "-219.90"),
    ("2026-12-11", "Pagamento NF 7802 - Épsilon", "88150", "-2410.00"),
]

if __name__ == "__main__":
    pd.DataFrame(EXTRATO, columns=COLUNAS).to_csv(PASTA / "extrato.csv", sep=";", index=False)
    pd.DataFrame(ERP, columns=COLUNAS).to_excel(PASTA / "erp.xlsx", index=False)
    print(f"Arquivos criados em {PASTA}")
