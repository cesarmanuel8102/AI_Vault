"""Serie benchmark congelada y cálculo de gap/regret (spec Verdad Económica §2).

Benchmarks congelados por decisión de Csar (2026-11-15, no se reabren):

- Sleeve REGULAR: cash (0 %) y SPY.
- Sleeve CONTINUOUS: cash (0 %) y BTC.
- Combinado overlay: mezcla 85/15 SPY/BTC buy-and-hold con rebalanceo
  contable mensual (los pesos derivan dentro del mes y se resetean a
  85/15 al empezar cada mes calendario), fijada antes de arrancar.

La diferencia cartera − benchmark se reporta como **benchmark gap** y su
negativo como **regret**; nunca como PnL perdido ni como PnL real.

Diseño mínimo elegido: almacén **append-only en memoria** (stdlib puro).
Cada precio diario lleva símbolo, fecha, precio (``Decimal``), fuente,
timestamp de registro y hash encadenado al registro anterior, como el
resto del sistema. No hay actualización ni borrado: re-registrar el mismo
(símbolo, fecha) con idéntico precio y fuente es idempotente (devuelve el
registro existente); con precio o fuente distintos es un duplicado
conflictivo y se rechaza. La persistencia (p. ej. SQLite) queda fuera a
propósito: el colector que escriba en el ledger/tabla propia puede
reconstruir este almacén reproduciendo los registros en orden, y
:meth:`BenchmarkStore.verify_chain` detecta manipulación de la cadena.

Un día sin precio es **ausente con código**
(``MISSING_BENCHMARK_PRICE``): nunca se interpola, nunca se rellena con
cero y nunca se usa el precio de otro día. El gap acumulado solo se
declara completo si todos los periodos tienen precio; en caso contrario
se marca ``PARTIAL_MISSING_PRICES`` y el acumulado cubre solo los
periodos completos, declarado como tal.

Este módulo no tiene ninguna autoridad de ejecución: no crea órdenes, no
toca el broker ni el ledger; solo registra precios que le entregan y
calcula diferencias contra retornos de cartera dados por el llamante.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Iterable, Mapping

__all__ = [
    "BENCHMARK_SYMBOLS",
    "COMBINED_BTC_WEIGHT",
    "COMBINED_SPY_WEIGHT",
    "MISSING_BENCHMARK_PRICE",
    "PARTIAL_MISSING_PRICES",
    "SLEEVE_BENCHMARKS",
    "BenchmarkConflictError",
    "BenchmarkError",
    "BenchmarkGap",
    "BenchmarkPeriod",
    "BenchmarkRecord",
    "BenchmarkStore",
    "compute_benchmark_gap",
]

BENCHMARK_SYMBOLS: tuple[str, ...] = ("SPY", "BTC")
SLEEVE_BENCHMARKS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "REGULAR": ("CASH", "SPY"),
        "CONTINUOUS": ("CASH", "BTC"),
        "COMBINED": ("CASH", "SPY_BTC_85_15"),
    }
)
COMBINED_SPY_WEIGHT = Decimal("0.85")
COMBINED_BTC_WEIGHT = Decimal("0.15")

MISSING_BENCHMARK_PRICE = "MISSING_BENCHMARK_PRICE"
PARTIAL_MISSING_PRICES = "PARTIAL_MISSING_PRICES"
OK = "OK"

_GENESIS_HASH = "0" * 64


class BenchmarkError(ValueError):
    """Precio o petición benchmark inválidos (fail-closed)."""


class BenchmarkConflictError(BenchmarkError):
    """Duplicado conflictivo: mismo símbolo/fecha, precio o fuente distintos."""


@dataclass(frozen=True)
class BenchmarkRecord:
    """Un precio benchmark diario append-only con hash encadenado."""

    symbol: str
    price_date: date
    price: Decimal
    source: str
    recorded_at_utc: datetime
    previous_hash: str
    record_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "symbol": self.symbol,
            "price_date": self.price_date.isoformat(),
            "price": str(self.price),
            "source": self.source,
            "recorded_at_utc": self.recorded_at_utc.isoformat(),
            "previous_hash": self.previous_hash,
            "record_hash": self.record_hash,
        }


@dataclass(frozen=True)
class BenchmarkPeriod:
    """Un periodo (fecha anterior -> fecha) de comparación cartera/benchmark.

    Si falta algún precio, ``status`` es ``MISSING_BENCHMARK_PRICE`` y
    ``benchmark_return``/``gap``/``regret`` son ``None``: ausente, nunca
    interpolado ni cero fabricado. ``missing`` nombra los (símbolo, fecha)
    ausentes.
    """

    period_end: date
    portfolio_return: Decimal
    benchmark_return: Decimal | None
    gap: Decimal | None
    regret: Decimal | None
    status: str
    missing: tuple[tuple[str, date], ...] = ()


@dataclass(frozen=True)
class BenchmarkGap:
    """Gap/regret por periodos y acumulado contra un benchmark congelado.

    ``cumulative_gap`` compone (1+r) de cartera y benchmark solo sobre los
    periodos completos; si alguno falta, ``status`` es
    ``PARTIAL_MISSING_PRICES`` y el acumulado no pretende cubrir el rango
    entero. Gap = cartera − benchmark; regret = benchmark − cartera.
    Ninguno de los dos es PnL.
    """

    sleeve: str
    benchmark: str
    baseline_date: date
    periods: tuple[BenchmarkPeriod, ...]
    cumulative_portfolio_return: Decimal | None
    cumulative_benchmark_return: Decimal | None
    cumulative_gap: Decimal | None
    cumulative_regret: Decimal | None
    status: str


def _record_hash(
    symbol: str,
    price_date: date,
    price: Decimal,
    source: str,
    recorded_at_utc: datetime,
    previous_hash: str,
) -> str:
    payload = json.dumps(
        {
            "symbol": symbol,
            "price_date": price_date.isoformat(),
            "price": str(price),
            "source": source,
            "recorded_at_utc": recorded_at_utc.isoformat(),
            "previous_hash": previous_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _coerce_price(symbol: str, raw: object) -> Decimal:
    if isinstance(raw, bool):
        raise BenchmarkError(f"{symbol}: precio no numérico: {raw!r}")
    try:
        price = raw if isinstance(raw, Decimal) else Decimal(str(raw))
    except (InvalidOperation, ValueError) as exc:
        raise BenchmarkError(f"{symbol}: precio no numérico: {raw!r}") from exc
    if not price.is_finite():
        raise BenchmarkError(f"{symbol}: precio no finito: {raw!r}")
    if price <= 0:
        raise BenchmarkError(f"{symbol}: precio no positivo: {raw!r}")
    return price


def _coerce_return(raw: object, when: date) -> Decimal:
    if isinstance(raw, bool):
        raise BenchmarkError(f"retorno de cartera no numérico en {when}: {raw!r}")
    try:
        value = raw if isinstance(raw, Decimal) else Decimal(str(raw))
    except (InvalidOperation, ValueError) as exc:
        raise BenchmarkError(
            f"retorno de cartera no numérico en {when}: {raw!r}"
        ) from exc
    if not value.is_finite():
        raise BenchmarkError(f"retorno de cartera no finito en {when}: {raw!r}")
    if value < -1:
        raise BenchmarkError(
            f"retorno de cartera menor que -100% en {when}: {raw!r}"
        )
    return value


class BenchmarkStore:
    """Almacén append-only en memoria de precios benchmark diarios.

    Sin autoridad de ejecución y sin persistencia propia: quien colecta
    precios decide dónde persistirlos y puede reconstruir el almacén
    reproduciendo :meth:`append` en orden de registro.
    """

    def __init__(self) -> None:
        self._records: list[BenchmarkRecord] = []
        self._by_key: dict[tuple[str, date], BenchmarkRecord] = {}

    def append(
        self,
        symbol: str,
        price_date: date,
        price: object,
        source: str,
        recorded_at_utc: datetime | None = None,
    ) -> BenchmarkRecord:
        """Registra un precio diario; duplicado idéntico es idempotente.

        Rechaza símbolos fuera de {SPY, BTC}, precios no positivos/no
        finitos, fuente vacía, fechas no ``date`` y duplicados conflictivos
        (mismo símbolo/fecha con precio o fuente distintos).
        """
        if symbol not in BENCHMARK_SYMBOLS:
            raise BenchmarkError(
                f"símbolo benchmark no congelado: {symbol!r} "
                f"(válidos: {', '.join(BENCHMARK_SYMBOLS)})"
            )
        if not isinstance(price_date, date) or isinstance(price_date, datetime):
            raise BenchmarkError(f"{symbol}: fecha no válida: {price_date!r}")
        if not isinstance(source, str) or not source.strip():
            raise BenchmarkError(f"{symbol}: fuente vacía o no textual")
        value = _coerce_price(symbol, price)
        when = recorded_at_utc or datetime.now(timezone.utc)
        if not isinstance(when, datetime) or when.tzinfo is None:
            raise BenchmarkError("recorded_at_utc debe ser datetime con zona horaria")
        when = when.astimezone(timezone.utc)

        key = (symbol, price_date)
        existing = self._by_key.get(key)
        if existing is not None:
            if existing.price == value and existing.source == source:
                return existing
            raise BenchmarkConflictError(
                f"{symbol} {price_date.isoformat()}: ya registrado "
                f"{existing.price} desde {existing.source!r}; "
                f"conflicto con {value} desde {source!r}"
            )
        previous_hash = self._records[-1].record_hash if self._records else _GENESIS_HASH
        record = BenchmarkRecord(
            symbol=symbol,
            price_date=price_date,
            price=value,
            source=source,
            recorded_at_utc=when,
            previous_hash=previous_hash,
            record_hash=_record_hash(
                symbol, price_date, value, source, when, previous_hash
            ),
        )
        self._records.append(record)
        self._by_key[key] = record
        return record

    def price_on(self, symbol: str, price_date: date) -> Decimal | None:
        """Precio exacto de ese día o ``None`` si ausente (sin interpolar)."""
        record = self._by_key.get((symbol, price_date))
        return record.price if record is not None else None

    def record_on(self, symbol: str, price_date: date) -> BenchmarkRecord | None:
        return self._by_key.get((symbol, price_date))

    def records(self) -> tuple[BenchmarkRecord, ...]:
        """Todos los registros en orden de append (copia inmutable)."""
        return tuple(self._records)

    def dates(self, symbol: str) -> tuple[date, ...]:
        return tuple(
            sorted(day for (sym, day) in self._by_key if sym == symbol)
        )

    def verify_chain(self) -> bool:
        """True si la cadena de hashes y los índices son íntegros."""
        previous_hash = _GENESIS_HASH
        seen: set[tuple[str, date]] = set()
        for record in self._records:
            if record.previous_hash != previous_hash:
                return False
            expected = _record_hash(
                record.symbol,
                record.price_date,
                record.price,
                record.source,
                record.recorded_at_utc,
                record.previous_hash,
            )
            if record.record_hash != expected:
                return False
            key = (record.symbol, record.price_date)
            if key in seen or self._by_key.get(key) is not record:
                return False
            seen.add(key)
            previous_hash = record.record_hash
        return len(seen) == len(self._by_key)

    def simple_return(
        self, symbol: str, start: date, end: date
    ) -> Decimal | None:
        """Retorno ``precio(end)/precio(start)-1`` o ``None`` si falta un precio."""
        start_price = self.price_on(symbol, start)
        end_price = self.price_on(symbol, end)
        if start_price is None or end_price is None:
            return None
        return end_price / start_price - 1


def _benchmark_period_return(
    store: BenchmarkStore,
    benchmark: str,
    start: date,
    end: date,
    combined_state: dict[str, Decimal] | None,
) -> tuple[Decimal | None, tuple[tuple[str, date], ...]]:
    """Retorno benchmark del periodo o (None, ausentes) si falta precio."""
    if benchmark == "CASH":
        return Decimal(0), ()
    if benchmark in BENCHMARK_SYMBOLS:
        value = store.simple_return(benchmark, start, end)
        if value is not None:
            return value, ()
        missing = tuple(
            (benchmark, day)
            for day in (start, end)
            if store.price_on(benchmark, day) is None
        )
        return None, missing
    # SPY_BTC_85_15: rebalanceo contable mensual. combined_state guarda el
    # valor contable de cada pata; al cambiar de mes se resetea a 85/15
    # sobre el valor total alcanzado (sin transferencia real: overlay).
    assert combined_state is not None
    returns: dict[str, Decimal] = {}
    missing_list: list[tuple[str, date]] = []
    for symbol in BENCHMARK_SYMBOLS:
        value = store.simple_return(symbol, start, end)
        if value is None:
            missing_list.extend(
                (symbol, day)
                for day in (start, end)
                if store.price_on(symbol, day) is None
            )
        else:
            returns[symbol] = value
    if missing_list:
        return None, tuple(missing_list)
    if (end.year, end.month) != (start.year, start.month) or not combined_state:
        total = sum(combined_state.values()) if combined_state else Decimal(1)
        combined_state.clear()
        combined_state["SPY"] = total * COMBINED_SPY_WEIGHT
        combined_state["BTC"] = total * COMBINED_BTC_WEIGHT
    before = sum(combined_state.values())
    for symbol in BENCHMARK_SYMBOLS:
        combined_state[symbol] *= 1 + returns[symbol]
    after = sum(combined_state.values())
    return after / before - 1, ()


def compute_benchmark_gap(
    store: BenchmarkStore,
    sleeve: str,
    benchmark: str,
    baseline_date: date,
    portfolio_returns: Mapping[date, object],
) -> BenchmarkGap:
    """Gap/regret de una cartera contra su benchmark congelado.

    ``portfolio_returns`` mapea fecha de fin de periodo -> retorno de la
    cartera en ese periodo (desde la fecha anterior, o desde
    ``baseline_date`` para el primero). Las fechas deben ser posteriores a
    ``baseline_date``. Periodos sin precio benchmark quedan ausentes con
    código; el acumulado compone solo periodos completos y se marca
    parcial si falta alguno. Sin autoridad de ejecución.
    """
    if sleeve not in SLEEVE_BENCHMARKS:
        raise BenchmarkError(
            f"sleeve no conocido: {sleeve!r} (válidos: {', '.join(SLEEVE_BENCHMARKS)})"
        )
    if benchmark not in SLEEVE_BENCHMARKS[sleeve]:
        raise BenchmarkError(
            f"benchmark {benchmark!r} no congelado para {sleeve} "
            f"(válidos: {', '.join(SLEEVE_BENCHMARKS[sleeve])})"
        )
    if not isinstance(baseline_date, date) or isinstance(baseline_date, datetime):
        raise BenchmarkError(f"baseline_date no válida: {baseline_date!r}")
    if not isinstance(portfolio_returns, Mapping):
        raise BenchmarkError("portfolio_returns debe ser un mapping fecha -> retorno")

    period_ends = sorted(portfolio_returns.keys())
    for when in period_ends:
        if not isinstance(when, date) or isinstance(when, datetime):
            raise BenchmarkError(f"fecha de periodo no válida: {when!r}")
        if when <= baseline_date:
            raise BenchmarkError(
                f"periodo {when.isoformat()} no posterior a baseline "
                f"{baseline_date.isoformat()}"
            )

    combined_state: dict[str, Decimal] = {}
    periods: list[BenchmarkPeriod] = []
    start = baseline_date
    portfolio_growth = Decimal(1)
    benchmark_growth = Decimal(1)
    complete = 0
    for end in period_ends:
        portfolio_return = _coerce_return(portfolio_returns[end], end)
        benchmark_return, missing = _benchmark_period_return(
            store, benchmark, start, end, combined_state
        )
        if benchmark_return is None:
            periods.append(
                BenchmarkPeriod(
                    period_end=end,
                    portfolio_return=portfolio_return,
                    benchmark_return=None,
                    gap=None,
                    regret=None,
                    status=MISSING_BENCHMARK_PRICE,
                    missing=missing,
                )
            )
        else:
            gap = portfolio_return - benchmark_return
            periods.append(
                BenchmarkPeriod(
                    period_end=end,
                    portfolio_return=portfolio_return,
                    benchmark_return=benchmark_return,
                    gap=gap,
                    regret=-gap,
                    status=OK,
                )
            )
            portfolio_growth *= 1 + portfolio_return
            benchmark_growth *= 1 + benchmark_return
            complete += 1
        start = end

    if complete == 0:
        return BenchmarkGap(
            sleeve=sleeve,
            benchmark=benchmark,
            baseline_date=baseline_date,
            periods=tuple(periods),
            cumulative_portfolio_return=None,
            cumulative_benchmark_return=None,
            cumulative_gap=None,
            cumulative_regret=None,
            status=PARTIAL_MISSING_PRICES if periods else OK,
        )
    cumulative_portfolio = portfolio_growth - 1
    cumulative_benchmark = benchmark_growth - 1
    cumulative_gap = cumulative_portfolio - cumulative_benchmark
    return BenchmarkGap(
        sleeve=sleeve,
        benchmark=benchmark,
        baseline_date=baseline_date,
        periods=tuple(periods),
        cumulative_portfolio_return=cumulative_portfolio,
        cumulative_benchmark_return=cumulative_benchmark,
        cumulative_gap=cumulative_gap,
        cumulative_regret=-cumulative_gap,
        status=OK if complete == len(periods) else PARTIAL_MISSING_PRICES,
    )


def gaps_for_sleeve(
    store: BenchmarkStore,
    sleeve: str,
    baseline_date: date,
    portfolio_returns: Mapping[date, object],
) -> tuple[BenchmarkGap, ...]:
    """Gap contra todos los benchmarks congelados del sleeve (cash incluido)."""
    if sleeve not in SLEEVE_BENCHMARKS:
        raise BenchmarkError(
            f"sleeve no conocido: {sleeve!r} (válidos: {', '.join(SLEEVE_BENCHMARKS)})"
        )
    return tuple(
        compute_benchmark_gap(store, sleeve, benchmark, baseline_date, portfolio_returns)
        for benchmark in SLEEVE_BENCHMARKS[sleeve]
    )


def rebuild_store(records: Iterable[Mapping[str, object]]) -> BenchmarkStore:
    """Reconstruye el almacén reproduciendo registros serializados en orden.

    Útil para rehidratar desde la persistencia del colector; cualquier
    conflicto o dato corrupto lanza :class:`BenchmarkError` (fail-closed).
    """
    store = BenchmarkStore()
    for raw in records:
        try:
            symbol = raw["symbol"]
            price_date = date.fromisoformat(str(raw["price_date"]))
            price = raw["price"]
            source = raw["source"]
            recorded = datetime.fromisoformat(str(raw["recorded_at_utc"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise BenchmarkError(f"registro benchmark corrupto: {raw!r}") from exc
        if not isinstance(symbol, str) or not isinstance(source, str):
            raise BenchmarkError(f"registro benchmark corrupto: {raw!r}")
        store.append(symbol, price_date, price, source, recorded)
    return store
