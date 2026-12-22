"""Leitura e validação dos arquivos de entrada."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

COLUNAS = ["data", "descricao", "documento", "valor"]


class ArquivoInvalido(ValueError):
    """O arquivo não pode ser conciliado. A mensagem diz onde está o problema."""


@dataclass(frozen=True)
class Lancamento:
    id: str
    data: date
    descricao: str
    documento: str
    valor: Decimal


def converter_valor(texto: str) -> Decimal:
    """Aceita `1.234,56` e `1234.56`. Usa Decimal para não perder centavos."""
    limpo = re.sub(r"(R\$|\s)", "", str(texto))
    if "," in limpo:
        if not re.fullmatch(r"[+-]?(\d+|\d{1,3}(\.\d{3})+),\d{1,2}", limpo):
            raise ValueError(f"valor inválido: {texto!r}")
        limpo = limpo.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"[+-]?\d{1,3}(\.\d{3})+", limpo):
        raise ValueError(f"valor ambíguo: {texto!r} (informe os centavos)")
    try:
        valor = Decimal(limpo)
    except InvalidOperation as erro:
        raise ValueError(f"valor inválido: {texto!r}") from erro
    if not valor.is_finite() or valor != valor.quantize(Decimal("0.01")):
        raise ValueError(f"valor inválido: {texto!r}")
    return valor.quantize(Decimal("0.01"))


def converter_data(texto: str) -> date:
    texto = str(texto).strip().removesuffix(" 00:00:00")
    formato = "%d/%m/%Y" if "/" in texto else "%Y-%m-%d"
    return pd.to_datetime(texto, format=formato).date()


def ler_lancamentos(caminho: Path, prefixo: str) -> list[Lancamento]:
    extensao = caminho.suffix.lower()
    if extensao == ".csv":
        tabela = pd.read_csv(caminho, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    elif extensao == ".xlsx":
        tabela = pd.read_excel(caminho, dtype=str)
    else:
        raise ArquivoInvalido(f"{caminho.name}: use CSV ou XLSX")

    tabela.columns = [str(c).strip().lower() for c in tabela.columns]
    faltando = [c for c in COLUNAS if c not in tabela.columns]
    if faltando:
        raise ArquivoInvalido(f"{caminho.name}: faltam as colunas {', '.join(faltando)}")

    lancamentos = []
    # A linha 1 é o cabeçalho, por isso a contagem começa em 2.
    for linha, registro in enumerate(tabela[COLUNAS].fillna("").to_dict("records"), start=2):
        try:
            lancamentos.append(
                Lancamento(
                    id=f"{prefixo}-{linha}",
                    data=converter_data(registro["data"]),
                    descricao=registro["descricao"].strip(),
                    documento=registro["documento"].strip(),
                    valor=converter_valor(registro["valor"]),
                )
            )
        except ValueError as erro:
            raise ArquivoInvalido(f"{caminho.name}, linha {linha}: {erro}") from erro
    return lancamentos
