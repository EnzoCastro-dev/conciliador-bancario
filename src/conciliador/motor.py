"""Regras de conciliação, da mais segura para a menos segura."""

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import combinations

from .leitura import Lancamento

MAX_ITENS_GRUPO = 4
MAX_CANDIDATOS_GRUPO = 25  # limita o número de combinações testadas


@dataclass(frozen=True)
class Conciliacao:
    regra: str
    banco: Lancamento
    erp: tuple[Lancamento, ...]


@dataclass
class Resultado:
    conciliados: list[Conciliacao] = field(default_factory=list)
    so_banco: list[Lancamento] = field(default_factory=list)
    so_erp: list[Lancamento] = field(default_factory=list)
    ambiguos: list[Lancamento] = field(default_factory=list)

    @property
    def diferenca(self) -> Decimal:
        """Quanto o banco tem a mais (ou a menos) do que o ERP."""
        pendente_banco = sum((x.valor for x in self.so_banco), Decimal(0))
        return pendente_banco - sum((x.valor for x in self.so_erp), Decimal(0))


def conciliar(banco: list[Lancamento], erp: list[Lancamento], dias: int = 3) -> Resultado:
    if dias < 0:
        raise ValueError("A tolerância de dias não pode ser negativa")
    resultado = Resultado()
    livres_banco = {x.id: x for x in banco}
    livres_erp = {x.id: x for x in erp}

    def distancia(a: Lancamento, b: Lancamento) -> int:
        return abs((a.data - b.data).days)

    def registrar(regra: str, b: Lancamento, itens: tuple[Lancamento, ...]) -> None:
        resultado.conciliados.append(Conciliacao(regra, b, itens))
        del livres_banco[b.id]
        for item in itens:
            del livres_erp[item.id]

    def casar_pares(regra: str, combina: Callable[[Lancamento, Lancamento], bool]) -> None:
        # Ordena todos os pares pela distância: o mais próximo no tempo é casado primeiro.
        pares = [(distancia(b, e), b, e) for b in livres_banco.values() for e in livres_erp.values() if combina(b, e)]
        for _, b, e in sorted(pares, key=lambda p: p[0]):
            if b.id in livres_banco and e.id in livres_erp:
                registrar(regra, b, (e,))

    casar_pares(
        "Documento e valor",
        lambda b, e: bool(b.documento) and b.documento == e.documento and b.valor == e.valor,
    )
    casar_pares("Valor e data", lambda b, e: b.valor == e.valor and b.data == e.data)
    casar_pares("Valor e data próxima", lambda b, e: b.valor == e.valor and distancia(b, e) <= dias)

    for b in list(livres_banco.values()):
        grupos = _procurar_grupos(b, [e for e in livres_erp.values() if distancia(b, e) <= dias])
        if len(grupos) == 1:
            registrar("Soma de lançamentos", b, grupos[0])
        elif grupos:
            # Mais de uma soma possível: uma pessoa precisa decidir.
            resultado.ambiguos.append(b)

    resultado.so_banco = list(livres_banco.values())
    resultado.so_erp = list(livres_erp.values())
    return resultado


def _procurar_grupos(alvo: Lancamento, candidatos: list[Lancamento]) -> list[tuple[Lancamento, ...]]:
    """Procura até duas combinações, o bastante para saber se há dúvida."""
    mesmos_sinal = [c for c in candidatos if c.valor * alvo.valor > 0 and abs(c.valor) < abs(alvo.valor)]
    if len(mesmos_sinal) > MAX_CANDIDATOS_GRUPO:
        return []
    achados = []
    for tamanho in range(2, MAX_ITENS_GRUPO + 1):
        for grupo in combinations(mesmos_sinal, tamanho):
            if sum(x.valor for x in grupo) == alvo.valor:
                achados.append(grupo)
                if len(achados) == 2:
                    return achados
    return achados
