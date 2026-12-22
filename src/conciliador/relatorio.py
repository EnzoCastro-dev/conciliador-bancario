"""Geração do relatório em Excel."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .leitura import Lancamento
from .motor import Resultado

MOEDA = "#,##0.00;[Red]-#,##0.00"
CABECALHO = PatternFill("solid", fgColor="1F4E5F")


def _texto_seguro(valor: object) -> object:
    """Impede que um texto vindo do extrato seja executado como fórmula no Excel."""
    if isinstance(valor, str) and valor.startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor


def _preencher(aba: Worksheet, titulos: list[str], linhas: list[list], moeda: tuple[int, ...] = ()) -> None:
    aba.append(titulos)
    for linha in linhas:
        aba.append([_texto_seguro(v) for v in linha])
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = CABECALHO
        celula.alignment = Alignment(vertical="center")
    for coluna in range(1, len(titulos) + 1):
        letra = get_column_letter(coluna)
        maior = max(len(str(c.value or "")) for c in aba[letra])
        aba.column_dimensions[letra].width = min(max(maior + 3, 12), 60)
        for celula in aba[letra][1:]:
            if coluna in moeda:
                celula.number_format = MOEDA
            elif celula.is_date:
                celula.number_format = "dd/mm/yyyy"
    aba.freeze_panes = "A2"
    aba.auto_filter.ref = aba.dimensions


def gerar_relatorio(resultado: Resultado, destino: Path) -> None:
    livro = Workbook()
    resumo = livro.active
    resumo.title = "Resumo"
    _preencher(
        resumo,
        ["Indicador", "Quantidade", "Valor (R$)"],
        [
            ["Conciliados", len(resultado.conciliados), sum(c.banco.valor for c in resultado.conciliados)],
            ["Só no banco", len(resultado.so_banco), sum(x.valor for x in resultado.so_banco)],
            ["Só no ERP", len(resultado.so_erp), sum(x.valor for x in resultado.so_erp)],
            ["Diferença banco - ERP", None, resultado.diferenca],
        ],
        moeda=(3,),
    )
    _preencher(
        livro.create_sheet("Conciliados"),
        ["Regra", "Data banco", "Descrição banco", "Valor (R$)", "Linhas do ERP", "Descrição ERP"],
        [
            [
                c.regra,
                c.banco.data,
                c.banco.descricao,
                c.banco.valor,
                ", ".join(e.id for e in c.erp),
                " + ".join(e.descricao for e in c.erp),
            ]
            for c in resultado.conciliados
        ],
        moeda=(4,),
    )
    ambiguos = {x.id for x in resultado.ambiguos}

    def pendentes(itens: list[Lancamento]) -> list[list]:
        return [
            [x.id, x.data, x.descricao, x.documento, x.valor, "Mais de uma soma possível" if x.id in ambiguos else ""]
            for x in itens
        ]

    for nome, itens in (("Só no banco", resultado.so_banco), ("Só no ERP", resultado.so_erp)):
        _preencher(
            livro.create_sheet(nome),
            ["Linha", "Data", "Descrição", "Documento", "Valor (R$)", "Observação"],
            pendentes(itens),
            moeda=(5,),
        )
    destino.parent.mkdir(parents=True, exist_ok=True)
    livro.save(destino)
