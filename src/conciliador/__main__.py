"""Uso: python -m conciliador extrato.csv erp.xlsx -o relatorio.xlsx"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from .leitura import ArquivoInvalido, ler_lancamentos
from .motor import conciliar
from .relatorio import gerar_relatorio


def formatar(valor) -> str:
    return f"R$ {valor:,.2f}".translate(str.maketrans(",.", ".,"))


def principal(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="conciliador", description="Concilia extrato bancário e ERP.")
    parser.add_argument("extrato", type=Path)
    parser.add_argument("erp", type=Path)
    parser.add_argument("-o", "--saida", type=Path, default=Path("relatorio.xlsx"))
    parser.add_argument("--dias", type=int, default=3, help="tolerância entre as datas (padrão: 3)")
    opcoes = parser.parse_args(argumentos)
    if opcoes.dias < 0:
        parser.error("--dias não pode ser negativo")
    try:
        banco = ler_lancamentos(opcoes.extrato, "BANCO")
        erp = ler_lancamentos(opcoes.erp, "ERP")
        resultado = conciliar(banco, erp, opcoes.dias)
        gerar_relatorio(resultado, opcoes.saida)
    except (ArquivoInvalido, OSError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2

    print(f"Extrato: {len(banco)} lançamentos | ERP: {len(erp)} lançamentos\n")
    for regra, quantidade in Counter(c.regra for c in resultado.conciliados).items():
        print(f"  {regra:<24}{quantidade:>4}")
    print(f"\n  {'Só no banco':<24}{len(resultado.so_banco):>4}")
    print(f"  {'Só no ERP':<24}{len(resultado.so_erp):>4}")
    print(f"  {'Diferença':<24}{formatar(resultado.diferenca)}")
    print(f"\nRelatório salvo em {opcoes.saida}")
    # 1 avisa a automação (cron, RPA, CI) que alguém precisa olhar as pendências.
    return 1 if resultado.so_banco or resultado.so_erp else 0


if __name__ == "__main__":
    sys.exit(principal())
