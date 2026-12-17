"""Señal pura de la familia determinista ``COMBO_85_15_TSMOM`` (spec congelada v2).

Implementa exactamente la §2 de la ficha de medición de la combinación 85/15
(2026-12-16, corrección 2026-12-17):

- Componente REGULAR (85 % del capital combinado overlay): para cada uno de
  los 9 ETFs, fracción de los retornos trailing de 63/126/252 días hábiles
  que son positivos, dividida entre 9. Volatility targeting del 10 %:
  escala ``min(1, 0.10 / vol)`` con vol realizada de la cartera bruta en
  ventana de 60 días, anualizada con ``sqrt(252)``, sin apalancamiento.
- Componente CONTINUOUS (15 %): BTC largo con el 100 % del componente si el
  retorno de las últimas 252 observaciones diarias (252 días calendario en
  la serie diaria de BTC, tal como se midió en el backtest) es positivo;
  en caso contrario, flat (todo cash).
- Combinado overlay 0.85/0.15 con cash residual explícito. La contabilidad
  overlay (sin mover capital entre sleeves) es decisión de Csar del
  2026-12-16; este módulo solo calcula pesos objetivo, no mueve capital.

Equivalencia con el backtest corregido (``strat_tsmom_etf`` / ``vol_scale``
/ ``mop_btc`` del paquete v2):

- Fracción ETF: ``mean([s[-1]/s[-64]-1 > 0, s[-1]/s[-127]-1 > 0,
  s[-1]/s[-253]-1 > 0]) / 9`` — idéntica, incluidos los desplazamientos
  (63/126/252 pasos hacia atrás) y la exigencia estricta ``> 0`` (un
  retorno exactamente cero no cuenta como positivo).
- BTC: ``s[-1]/s[-253]-1 > 0`` — idéntica (252 observaciones diarias).
- Vol targeting: el backtest calcula retornos diarios brutos
  ``gross_t = sum(w_{t-1} * rets_t)`` donde ``w`` es la tabla de pesos
  crudos de fin de mes rellenada hacia adelante (ceros genuinos
  preservados tras la corrección v2), y ``rvol`` es la desviación típica
  muestral (``ddof=1``, como ``pandas.rolling(60).std()``) de los últimos
  60 valores de ``gross``, anualizada con ``sqrt(252)``. Este módulo
  reconstruye esa misma historia de pesos crudos de fin de mes a partir
  de las series suministradas y aplica la misma fórmula en la fecha
  ``as_of`` (última fecha de la serie ETF).

Desviaciones documentadas respecto al backtest (ninguna cambia la spec):

1. Fail-closed en vez de relleno: el backtest asigna fracción 0 cuando hay
   menos de 253 observaciones y mantiene la escala anterior cuando la vol
   no está disponible; aquí datos insuficientes/corruptos lanzan
   :class:`ComboSignalError` y nunca se fabrican pesos.
2. Vol exactamente cero (p. ej. precios constantes o retornos brutos
   constantes): el backtest conserva la escala previa (inicial 1.0); aquí
   se usa escala 1.0, que es el límite ``min(1, 0.10/0)`` con cap. Si los
   pesos crudos actuales son todos cero, la escala es irrelevante y los
   pesos resultantes son cero exacto en cualquier caso.
3. El primer retorno de cada serie no existe; el backtest lo rellena con
   0.0 (``pct_change().fillna(0.0)``). Aquí la ventana de 60 retornos
   brutos exige 61 precios con pesos previos definidos; si la historia
   suministrada no alcanza, se falla cerrado en vez de rellenar con ceros.
   Con historia suficiente el resultado coincide con el backtest, porque
   el cero inicial queda fuera de la ventana.
4. La señal se calcula en la última fecha suministrada (``as_of``); el
   llamante es responsable de invocarla al cierre del último día hábil del
   mes (ETF) / del mes (BTC) y de aplicar el efecto en t+1, como dice la
   ficha. Este módulo no conoce calendarios de mercado.

Este módulo es una señal pura de la biblioteca estándar: no importa
numpy/pandas, no lee archivos ni red y **no tiene ninguna autoridad de
ejecución** — no crea órdenes, no toca el broker ni el ledger. Quien lo
consuma decide qué hacer con los pesos objetivo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime
from types import MappingProxyType
from typing import Mapping, Sequence

__all__ = [
    "BTC_LOOKBACK_OBSERVATIONS",
    "BTC_SYMBOL",
    "COMBINED_BTC_WEIGHT",
    "COMBINED_ETF_WEIGHT",
    "ETF_LOOKBACKS",
    "ETF_UNIVERSE",
    "FAMILY_ID",
    "FAMILY_VERSION",
    "MIN_BTC_OBSERVATIONS",
    "MIN_ETF_OBSERVATIONS",
    "TARGET_VOLATILITY",
    "VOLATILITY_WINDOW",
    "ComboSignal",
    "ComboSignalError",
    "CloseSeries",
    "compute_combo_signal",
]

FAMILY_ID = "COMBO_85_15_TSMOM"
FAMILY_VERSION = 1

ETF_UNIVERSE: tuple[str, ...] = (
    "SPY",
    "QQQ",
    "IWM",
    "EFA",
    "EEM",
    "TLT",
    "IEF",
    "GLD",
    "DBC",
)
BTC_SYMBOL = "BTC"

ETF_LOOKBACKS: tuple[int, ...] = (63, 126, 252)
BTC_LOOKBACK_OBSERVATIONS = 252
VOLATILITY_WINDOW = 60
TARGET_VOLATILITY = 0.10
TRADING_DAYS_PER_YEAR = 252

COMBINED_ETF_WEIGHT = 0.85
COMBINED_BTC_WEIGHT = 0.15

# Para el retorno de 252 pasos hacen falta 253 cierres (índices -253..-1).
MIN_ETF_OBSERVATIONS = max(ETF_LOOKBACKS) + 1
MIN_BTC_OBSERVATIONS = BTC_LOOKBACK_OBSERVATIONS + 1


class ComboSignalError(ValueError):
    """Datos insuficientes o corruptos: no se fabrican pesos (fail-closed)."""


@dataclass(frozen=True)
class CloseSeries:
    """Serie de cierres diarios con fechas, en orden cronológico estricto."""

    dates: tuple[date, ...]
    closes: tuple[float, ...]


@dataclass(frozen=True)
class ComboSignal:
    """Pesos objetivo overlay de la familia en ``as_of`` (sin autoridad de ejecución).

    ``regular_weights`` son los pesos dentro del componente REGULAR (tras
    vol targeting; suman ``<= 1`` y el resto es ``regular_cash_weight``).
    ``combined_weights`` son los pesos sobre el capital combinado overlay:
    cada ETF pesa ``0.85 * regular_weights[etf]``, BTC pesa
    ``0.15 * continuous_btc_weight`` y ``combined_cash_weight`` es el
    residual explícito; la suma total es 1.
    """

    family_id: str
    family_version: int
    as_of: date
    btc_as_of: date
    etf_fractions: Mapping[str, float]
    etf_trailing_returns: Mapping[str, Mapping[int, float]]
    regular_raw_weights: Mapping[str, float]
    realized_volatility: float
    volatility_scale: float
    regular_weights: Mapping[str, float]
    regular_cash_weight: float
    btc_trailing_return: float
    continuous_btc_weight: float
    continuous_cash_weight: float
    combined_weights: Mapping[str, float]
    combined_cash_weight: float

    def to_dict(self) -> dict[str, object]:
        """Representación JSON-serializable de la señal (solo lectura)."""
        return {
            "family_id": self.family_id,
            "family_version": self.family_version,
            "as_of": self.as_of.isoformat(),
            "btc_as_of": self.btc_as_of.isoformat(),
            "etf_fractions": dict(self.etf_fractions),
            "etf_trailing_returns": {
                symbol: {str(lookback): value for lookback, value in returns.items()}
                for symbol, returns in self.etf_trailing_returns.items()
            },
            "regular_raw_weights": dict(self.regular_raw_weights),
            "realized_volatility": self.realized_volatility,
            "volatility_scale": self.volatility_scale,
            "regular_weights": dict(self.regular_weights),
            "regular_cash_weight": self.regular_cash_weight,
            "btc_trailing_return": self.btc_trailing_return,
            "continuous_btc_weight": self.continuous_btc_weight,
            "continuous_cash_weight": self.continuous_cash_weight,
            "combined_weights": dict(self.combined_weights),
            "combined_cash_weight": self.combined_cash_weight,
        }


def _coerce_series(symbol: str, raw: object) -> CloseSeries:
    """Acepta ``CloseSeries`` o un mapping con claves ``dates``/``closes``."""
    if isinstance(raw, CloseSeries):
        dates, closes = raw.dates, raw.closes
    elif isinstance(raw, Mapping):
        if "dates" not in raw or "closes" not in raw:
            raise ComboSignalError(
                f"{symbol}: se requiere CloseSeries o mapping con 'dates' y 'closes'"
            )
        dates, closes = raw["dates"], raw["closes"]  # type: ignore[assignment]
    else:
        raise ComboSignalError(
            f"{symbol}: tipo de serie no soportado: {type(raw).__name__}"
        )
    if isinstance(dates, (str, bytes)) or isinstance(closes, (str, bytes)):
        raise ComboSignalError(f"{symbol}: dates/closes no pueden ser texto")
    try:
        date_tuple = tuple(dates)  # type: ignore[arg-type]
        close_tuple = tuple(closes)  # type: ignore[arg-type]
    except TypeError as exc:
        raise ComboSignalError(f"{symbol}: dates/closes no iterables") from exc
    return CloseSeries(dates=date_tuple, closes=close_tuple)  # type: ignore[arg-type]


def _validate_series(symbol: str, series: CloseSeries, minimum: int) -> None:
    if len(series.dates) != len(series.closes):
        raise ComboSignalError(
            f"{symbol}: {len(series.dates)} fechas pero {len(series.closes)} cierres"
        )
    if len(series.dates) < minimum:
        raise ComboSignalError(
            f"{symbol}: historia insuficiente: {len(series.dates)} observaciones, "
            f"se requieren al menos {minimum}"
        )
    previous: date | None = None
    for when in series.dates:
        # datetime es subclase de date; se exige date puro para evitar
        # ambigüedad intradía en una señal de cierre diario.
        if not isinstance(when, date) or isinstance(when, datetime):
            raise ComboSignalError(f"{symbol}: fecha no válida: {when!r}")
        if previous is not None and when <= previous:
            raise ComboSignalError(
                f"{symbol}: fechas no estrictamente crecientes: "
                f"{previous.isoformat()} >= {when.isoformat()}"
            )
        previous = when
    for close in series.closes:
        if isinstance(close, bool) or not isinstance(close, (int, float)):
            raise ComboSignalError(f"{symbol}: cierre no numérico: {close!r}")
        value = float(close)
        if not math.isfinite(value):
            raise ComboSignalError(f"{symbol}: cierre no finito: {close!r}")
        if value <= 0.0:
            raise ComboSignalError(f"{symbol}: cierre no positivo: {close!r}")


def _fraction_at(closes: Sequence[float], end_index: int) -> float | None:
    """Fracción de retornos 63/126/252 positivos terminando en ``end_index``.

    Devuelve ``None`` si no hay historia suficiente hasta ese índice
    (equivalente al ``len(s) > 252`` del backtest, que allí daba 0; aquí
    el llamante decide: para la señal actual es error, para la historia de
    pesos previos es peso crudo 0 como en el backtest).
    """
    if end_index < max(ETF_LOOKBACKS):
        return None
    last = closes[end_index]
    positives = sum(
        1 for lookback in ETF_LOOKBACKS if last / closes[end_index - lookback] - 1.0 > 0.0
    )
    return positives / len(ETF_LOOKBACKS)


def _month_end_indices(dates: Sequence[date]) -> list[int]:
    """Índice de la última observación de cada mes calendario presente."""
    indices: list[int] = []
    for index, when in enumerate(dates):
        if index + 1 == len(dates) or (dates[index + 1].year, dates[index + 1].month) != (
            when.year,
            when.month,
        ):
            indices.append(index)
    return indices


def _realized_volatility(
    etf_closes: Mapping[str, tuple[float, ...]], dates: tuple[date, ...]
) -> float:
    """Vol anualizada de la cartera bruta, ventana 60d, como ``vol_scale``.

    Reconstruye los pesos crudos de fin de mes (fracción/9, cero genuino
    preservado, cero antes de tener 253 observaciones como en el backtest),
    los rellena hacia adelante y calcula
    ``gross_t = sum(w_{t-1} * rets_t)`` para los últimos 60 días; la vol es
    la desviación típica muestral (ddof=1) por ``sqrt(252)``.
    """
    n = len(dates)
    # Peso crudo vigente en cada día (ffill desde el último fin de mes).
    daily_weights: list[dict[str, float]] = []
    current: dict[str, float] = {symbol: 0.0 for symbol in ETF_UNIVERSE}
    month_ends = set(_month_end_indices(dates))
    for index in range(n):
        if index in month_ends:
            current = {}
            for symbol in ETF_UNIVERSE:
                fraction = _fraction_at(etf_closes[symbol], index)
                # Sin historia suficiente el backtest pone fracción 0.
                current[symbol] = (fraction or 0.0) / len(ETF_UNIVERSE)
        daily_weights.append(current)

    if n - 1 < VOLATILITY_WINDOW:
        raise ComboSignalError(
            f"historia insuficiente para vol de {VOLATILITY_WINDOW} días: "
            f"{n} observaciones"
        )
    gross: list[float] = []
    for index in range(n - VOLATILITY_WINDOW, n):
        previous_weights = daily_weights[index - 1]
        total = 0.0
        for symbol in ETF_UNIVERSE:
            weight = previous_weights[symbol]
            if weight == 0.0:
                continue
            closes = etf_closes[symbol]
            total += weight * (closes[index] / closes[index - 1] - 1.0)
        gross.append(total)
    mean = sum(gross) / len(gross)
    variance = sum((value - mean) ** 2 for value in gross) / (len(gross) - 1)
    return math.sqrt(variance) * math.sqrt(TRADING_DAYS_PER_YEAR)


def compute_combo_signal(
    etf_series: Mapping[str, object],
    btc_series: object,
) -> ComboSignal:
    """Calcula los pesos objetivo overlay 85/15 en la última fecha ETF.

    ``etf_series`` debe contener exactamente los 9 ETFs del universo, cada
    uno un :class:`CloseSeries` (o mapping ``dates``/``closes``) con las
    mismas fechas y al menos 253 cierres positivos finitos en orden
    estrictamente creciente. ``btc_series`` igual con al menos 253 cierres
    diarios. Cualquier desviación lanza :class:`ComboSignalError`
    (fail-closed: nunca pesos fabricados).

    Sin autoridad de ejecución: devuelve pesos objetivo; no crea órdenes.
    """
    if not isinstance(etf_series, Mapping):
        raise ComboSignalError("etf_series debe ser un mapping símbolo -> serie")
    symbols = set(etf_series.keys())
    expected = set(ETF_UNIVERSE)
    if symbols != expected:
        missing = sorted(expected - symbols)
        extra = sorted(str(symbol) for symbol in symbols - expected)
        raise ComboSignalError(
            f"universo ETF incorrecto: faltan={missing} sobran={extra}"
        )

    series_by_symbol: dict[str, CloseSeries] = {}
    reference_dates: tuple[date, ...] | None = None
    for symbol in ETF_UNIVERSE:
        series = _coerce_series(symbol, etf_series[symbol])
        _validate_series(symbol, series, MIN_ETF_OBSERVATIONS)
        if reference_dates is None:
            reference_dates = series.dates
        elif series.dates != reference_dates:
            raise ComboSignalError(
                f"{symbol}: fechas no alineadas con el resto del universo ETF"
            )
        series_by_symbol[symbol] = series
    assert reference_dates is not None  # universo no vacío, validado arriba

    btc = _coerce_series(BTC_SYMBOL, btc_series)
    _validate_series(BTC_SYMBOL, btc, MIN_BTC_OBSERVATIONS)

    etf_closes = {
        symbol: tuple(float(close) for close in series_by_symbol[symbol].closes)
        for symbol in ETF_UNIVERSE
    }
    last_index = len(reference_dates) - 1

    fractions: dict[str, float] = {}
    trailing: dict[str, Mapping[int, float]] = {}
    raw_weights: dict[str, float] = {}
    for symbol in ETF_UNIVERSE:
        closes = etf_closes[symbol]
        fraction = _fraction_at(closes, last_index)
        if fraction is None:  # inalcanzable tras validar el mínimo; fail-closed
            raise ComboSignalError(f"{symbol}: historia insuficiente para la fracción")
        fractions[symbol] = fraction
        trailing[symbol] = MappingProxyType(
            {
                lookback: closes[last_index] / closes[last_index - lookback] - 1.0
                for lookback in ETF_LOOKBACKS
            }
        )
        # Cero genuino: fracción 0 -> peso 0.0 exacto (corrección v2).
        raw_weights[symbol] = fraction / len(ETF_UNIVERSE)

    volatility = _realized_volatility(etf_closes, reference_dates)
    if volatility > 0.0:
        scale = min(1.0, TARGET_VOLATILITY / volatility)
    else:
        # Desviación documentada n.º 2: límite con cap en vez de escala previa.
        scale = 1.0
    regular_weights = {
        symbol: raw_weights[symbol] * scale for symbol in ETF_UNIVERSE
    }
    regular_cash = 1.0 - sum(regular_weights.values())

    btc_closes = tuple(float(close) for close in btc.closes)
    btc_return = btc_closes[-1] / btc_closes[-1 - BTC_LOOKBACK_OBSERVATIONS] - 1.0
    continuous_btc = 1.0 if btc_return > 0.0 else 0.0
    continuous_cash = 1.0 - continuous_btc

    combined: dict[str, float] = {
        symbol: COMBINED_ETF_WEIGHT * regular_weights[symbol]
        for symbol in ETF_UNIVERSE
    }
    combined[BTC_SYMBOL] = COMBINED_BTC_WEIGHT * continuous_btc
    combined_cash = 1.0 - sum(combined.values())

    return ComboSignal(
        family_id=FAMILY_ID,
        family_version=FAMILY_VERSION,
        as_of=reference_dates[-1],
        btc_as_of=btc.dates[-1],
        etf_fractions=MappingProxyType(fractions),
        etf_trailing_returns=MappingProxyType(trailing),
        regular_raw_weights=MappingProxyType(raw_weights),
        realized_volatility=volatility,
        volatility_scale=scale,
        regular_weights=MappingProxyType(regular_weights),
        regular_cash_weight=regular_cash,
        btc_trailing_return=btc_return,
        continuous_btc_weight=continuous_btc,
        continuous_cash_weight=continuous_cash,
        combined_weights=MappingProxyType(combined),
        combined_cash_weight=combined_cash,
    )
