# Conciliador Bancário

![testes](https://github.com/EnzoCastro-dev/conciliador-bancario/actions/workflows/testes.yml/badge.svg)

Compara o extrato do banco com os lançamentos do ERP e gera um Excel mostrando **o que bateu, o que falta e qual é a diferença**.

```text
$ conciliador exemplos/extrato.csv exemplos/erp.xlsx
Extrato: 10 lançamentos | ERP: 11 lançamentos

  Documento e valor          4
  Valor e data               2
  Valor e data próxima       1
  Soma de lançamentos        1

  Só no banco                2
  Só no ERP                  1
  Diferença               R$ 2.351,37

Relatório salvo em relatorio.xlsx
```

## Como ele decide

As regras vão da mais segura para a menos segura:

1. **Documento e valor** iguais
2. **Valor e data** iguais
3. **Valor igual e data próxima**, com até 3 dias de diferença (ajustável com `--dias`)
4. **Soma de 2 a 4 lançamentos**, como um depósito único da operadora de cartão que reúne várias vendas

Se houver mais de uma soma possível, ele **não escolhe**: deixa pendente e avisa no relatório.

## Como rodar

Precisa de Python 3.12 ou mais novo.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
conciliador exemplos/extrato.csv exemplos/erp.xlsx -o relatorio.xlsx
```

Aceita CSV e XLSX com as colunas `data`, `descricao`, `documento` e `valor`. Saídas são negativas. Os dados da pasta `exemplos` são fictícios.

O código de saída ajuda a encaixar em uma automação: `0` tudo conciliado, `1` há pendências, `2` erro nos arquivos.

## Decisões

- **`Decimal` em vez de `float`:** centavos não se perdem na soma.
- **Valor ambíguo é erro:** `1.234` pode ser mil ou um. O programa para e mostra a linha, em vez de adivinhar.
- **Proteção no Excel:** um texto do extrato que comece com `=` não vira fórmula.

## Próximos passos

- Ler arquivos OFX e CNAB
- Aprender apelidos de fornecedores a partir das conciliações manuais

Testes: `pytest`
