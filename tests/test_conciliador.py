from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from conciliador.__main__ import principal
from conciliador.leitura import ArquivoInvalido, Lancamento, converter_data, converter_valor, ler_lancamentos
from conciliador.motor import conciliar
from conciliador.relatorio import gerar_relatorio


def lanc(id_, dia, valor, documento="", descricao="x"):
    return Lancamento(id_, date(2026, 12, dia), descricao, documento, Decimal(valor))


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("1.234,56", "1234.56"), ("-89,9", "-89.90"), ("1234.56", "1234.56"), ("R$ 10,00", "10.00"), ("7", "7.00")],
)
def test_converte_formatos_de_valor(texto, esperado):
    assert converter_valor(texto) == Decimal(esperado)


@pytest.mark.parametrize("texto", ["", "abc", "1.234", "1,234,56", "NaN", "10.999"])
def test_recusa_valor_duvidoso(texto):
    with pytest.raises(ValueError, match="valor"):
        converter_valor(texto)


def test_data_brasileira_nao_troca_dia_e_mes():
    assert converter_data("05/12/2026") == converter_data("2026-12-05 00:00:00") == date(2026, 12, 5)


def test_documento_tem_prioridade_sobre_a_data():
    banco = [lanc("B1", 10, "100.00", "A")]
    erp = [lanc("E1", 10, "100.00", "B"), lanc("E2", 1, "100.00", "A")]
    conciliado = conciliar(banco, erp).conciliados[0]
    assert (conciliado.regra, conciliado.erp[0].id) == ("Documento e valor", "E2")


def test_escolhe_a_data_mais_proxima():
    resultado = conciliar([lanc("B1", 5, "50.00")], [lanc("E1", 2, "50.00"), lanc("E2", 6, "50.00")])
    assert resultado.conciliados[0].erp[0].id == "E2"
    assert [x.id for x in resultado.so_erp] == ["E1"]


def test_respeita_o_limite_de_dias():
    banco, erp = [lanc("B1", 1, "50.00")], [lanc("E1", 5, "50.00")]
    assert not conciliar(banco, erp, dias=3).conciliados
    assert conciliar(banco, erp, dias=4).conciliados


def test_soma_varios_lancamentos():
    erp = [lanc("E1", 1, "10.10"), lanc("E2", 1, "20.20"), lanc("E3", 2, "99.00")]
    resultado = conciliar([lanc("B1", 2, "30.30")], erp)
    assert {x.id for x in resultado.conciliados[0].erp} == {"E1", "E2"}


def test_soma_ambigua_fica_pendente():
    erp = [lanc("E1", 1, "10.00"), lanc("E2", 1, "20.00"), lanc("E3", 1, "12.00"), lanc("E4", 1, "18.00")]
    resultado = conciliar([lanc("B1", 1, "30.00")], erp)
    assert not resultado.conciliados
    assert [x.id for x in resultado.ambiguos] == ["B1"]


def test_um_lancamento_do_erp_nao_e_usado_duas_vezes():
    resultado = conciliar([lanc("B1", 1, "10.00"), lanc("B2", 1, "10.00")], [lanc("E1", 1, "10.00")])
    assert (len(resultado.conciliados), len(resultado.so_banco), resultado.diferenca) == (1, 1, Decimal("10.00"))


def test_erro_de_leitura_mostra_a_linha(tmp_path):
    arquivo = tmp_path / "extrato.csv"
    arquivo.write_text("data;descricao;documento;valor\n01/12/2026;ok;1;10,00\n01/12/2026;ruim;2;abc\n")
    with pytest.raises(ArquivoInvalido, match="linha 3"):
        ler_lancamentos(arquivo, "B")


def test_relatorio_neutraliza_formulas(tmp_path):
    destino = tmp_path / "r.xlsx"
    gerar_relatorio(conciliar([lanc("B1", 1, "1.00", descricao="=1+1")], []), destino)
    assert load_workbook(destino)["Só no banco"]["C2"].value == "'=1+1"


def test_linha_de_comando_de_ponta_a_ponta(tmp_path):
    cabecalho = "data;descricao;documento;valor\n"
    (tmp_path / "b.csv").write_text(cabecalho + "01/12/2026;a;1;10,00\n")
    (tmp_path / "e.csv").write_text(cabecalho + "01/12/2026;a;1;10,00\n")
    argumentos = [str(tmp_path / "b.csv"), str(tmp_path / "e.csv"), "-o", str(tmp_path / "saida" / "r.xlsx")]
    assert principal(argumentos) == 0
    assert load_workbook(tmp_path / "saida" / "r.xlsx").sheetnames == [
        "Resumo",
        "Conciliados",
        "Só no banco",
        "Só no ERP",
    ]
    assert principal([str(tmp_path / "nada.csv"), argumentos[1]]) == 2
