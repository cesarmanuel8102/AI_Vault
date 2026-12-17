"""Reporte económico diario con las 4 categorías separadas (spec §3).

Construye el reporte de un día desde eventos tipo ``sleeve_ledger_events``
(la fuente económica autoritativa) sin tocar el ledger: el llamante pasa un
iterable de mappings con ``sleeve``, ``event_type``, ``payload`` (dict) o
``payload_json`` (texto JSON) y ``created_at_utc``.

Las cuatro categorías del veredicto de Csar (2026-11-15) van **siempre
separadas y nunca se suman entre sí**; el total económico es solo la 1:

1. ``ECONOMIC_FILLS`` — fills económicos del modelo (PnL neto real).
2. ``TECHNICAL_CANARIES`` — fills técnicos de canarios (costo de
   cualificación, no PnL de estrategia).
3. ``SHADOW`` — simulaciones shadow, marcadas siempre como no reales
   (``is_real=False``); jamás se mezclan con fills reales.
4. ``UNEXECUTED_PROPOSALS`` — propuestas que nunca llegaron al broker,
   con conteo y motivos (expiración, validación, NO_TRADE, ...).

Clasificación, en orden de prioridad (campos explícitos primero):

1. ``payload.category`` explícito (valores 1-4 o nombres conocidos).
2. Flags explícitos: ``is_canary``/``canary`` verdadero -> 2;
   ``shadow``/``is_shadow`` verdadero o ``family``/``method_family`` que
   empieza por ``SHADOW`` -> 3.
3. ``event_type``: contiene ``CANARY`` -> 2; contiene ``SHADOW`` -> 3;
   contiene ``PROPOSAL``/``REJECTED``/``NO_TRADE``/``EXPIRED`` (sin fill)
   -> 4; contiene ``FILL``/``EXECUTION`` -> 1.
4. Fallback conservador documentado: lo que no se puede clasificar con lo
   anterior **no** entra en ninguna categoría ni en ningún total; cuenta
   como incidencia ``UNCLASSIFIED_EVENT``. Nunca se asume económico por
   defecto, porque eso contaminaría el PnL real.

Cifras: dinero en ``Decimal``. PnL neto desde ``net_pnl``/``pnl_net``/
``realized_pnl_net``; si falta pero hay ``gross_pnl``/``realized_pnl`` y
comisión, neto = bruto − comisión. Comisión desde
``commission``/``commissions``/``fee``/``fees`` (se toma el valor absoluto:
una comisión es costo). Si un fill no trae cifra de PnL (p. ej. apertura
de lote), cuenta en el conteo, su PnL queda como desconocido
(``pnl_unknown_count``) y el subtotal conocido se declara como tal: no se
inventa un cero. Eventos corruptos (payload JSON inválido, fecha
ilegible, sleeve ausente, cifras no numéricas/no finitas) cuentan como
incidencias con motivo y no aportan cifras.

Este módulo no tiene ninguna autoridad de ejecución: no crea órdenes, no
toca el broker ni escribe en el ledger; solo proyecta eventos dados.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Iterable, Mapping

__all__ = [
    "CATEGORY_ECONOMIC_FILLS",
    "CATEGORY_NAMES",
    "CATEGORY_SHADOW",
    "CATEGORY_TECHNICAL_CANARIES",
    "CATEGORY_UNEXECUTED_PROPOSALS",
    "CategoryTotals",
    "DailyEconomicReport",
    "ReportIncident",
    "SleeveDailyReport",
    "build_daily_economic_report",
    "classify_event",
]

CATEGORY_ECONOMIC_FILLS = 1
CATEGORY_TECHNICAL_CANARIES = 2
CATEGORY_SHADOW = 3
CATEGORY_UNEXECUTED_PROPOSALS = 4

CATEGORY_NAMES: Mapping[int, str] = MappingProxyType(
    {
        CATEGORY_ECONOMIC_FILLS: "ECONOMIC_FILLS",
        CATEGORY_TECHNICAL_CANARIES: "TECHNICAL_CANARIES",
        CATEGORY_SHADOW: "SHADOW",
        CATEGORY_UNEXECUTED_PROPOSALS: "UNEXECUTED_PROPOSALS",
    }
)

_CATEGORY_ALIASES: Mapping[str, int] = MappingProxyType(
    {
        "1": 1,
        "ECONOMIC": 1,
        "ECONOMIC_FILL": 1,
        "ECONOMIC_FILLS": 1,
        "MODEL_FILL": 1,
        "MODEL_FILLS": 1,
        "2": 2,
        "CANARY": 2,
        "CANARIES": 2,
        "TECHNICAL_CANARY": 2,
        "TECHNICAL_CANARIES": 2,
        "3": 3,
        "SHADOW": 3,
        "4": 4,
        "PROPOSAL": 4,
        "PROPOSALS": 4,
        "UNEXECUTED": 4,
        "UNEXECUTED_PROPOSAL": 4,
        "UNEXECUTED_PROPOSALS": 4,
    }
)

_NET_PNL_FIELDS = ("net_pnl", "pnl_net", "realized_pnl_net", "net_realized_pnl")
_GROSS_PNL_FIELDS = ("gross_pnl", "pnl_gross", "realized_pnl", "pnl")
_COMMISSION_FIELDS = ("commission", "commissions", "fee", "fees", "total_fees")
_REASON_FIELDS = ("reason", "rejection_reason", "outcome_reason", "status", "outcome")
_FAMILY_FIELDS = ("family", "method_family", "family_id")


@dataclass(frozen=True)
class CategoryTotals:
    """Totales de una categoría en un sleeve (o combinado).

    ``net_pnl_known`` suma solo eventos con cifra conocida;
    ``pnl_unknown_count`` dice cuántos no la traían (no se inventa cero).
    ``is_real`` es False solo para shadow. Las categorías nunca se suman.
    """

    category: int
    name: str
    is_real: bool
    event_count: int
    net_pnl_known: Decimal
    pnl_unknown_count: int
    commissions_known: Decimal
    commission_unknown_count: int
    reasons: Mapping[str, int]
    families: Mapping[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category,
            "name": self.name,
            "is_real": self.is_real,
            "event_count": self.event_count,
            "net_pnl_known": str(self.net_pnl_known),
            "pnl_unknown_count": self.pnl_unknown_count,
            "commissions_known": str(self.commissions_known),
            "commission_unknown_count": self.commission_unknown_count,
            "reasons": dict(self.reasons),
            "families": dict(self.families),
        }


@dataclass(frozen=True)
class SleeveDailyReport:
    """Las 4 categorías de un sleeve (o del combinado) en el día."""

    sleeve: str
    categories: Mapping[int, CategoryTotals]

    @property
    def economic_net_pnl_known(self) -> Decimal:
        """Total económico conocido: solo categoría 1, nunca suma de categorías."""
        return self.categories[CATEGORY_ECONOMIC_FILLS].net_pnl_known

    def to_dict(self) -> dict[str, object]:
        return {
            "sleeve": self.sleeve,
            "categories": {
                str(category): totals.to_dict()
                for category, totals in sorted(self.categories.items())
            },
            "economic_net_pnl_known": str(self.economic_net_pnl_known),
        }


@dataclass(frozen=True)
class ReportIncident:
    """Evento corrupto o no clasificable: cuenta como incidencia, sin cifras."""

    code: str
    detail: str
    sleeve: str | None = None
    event_type: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "detail": self.detail,
            "sleeve": self.sleeve,
            "event_type": self.event_type,
        }


@dataclass(frozen=True)
class DailyEconomicReport:
    """Reporte diario completo: por sleeve, combinado overlay e incidencias."""

    report_date: date
    sleeves: Mapping[str, SleeveDailyReport]
    combined: SleeveDailyReport
    incidents: tuple[ReportIncident, ...]
    events_seen: int
    events_in_day: int
    events_out_of_day: int

    @property
    def economic_net_pnl_known(self) -> Decimal:
        """PnL económico conocido del día (solo categoría 1 combinada)."""
        return self.combined.economic_net_pnl_known

    def to_dict(self) -> dict[str, object]:
        return {
            "report_date": self.report_date.isoformat(),
            "sleeves": {
                sleeve: report.to_dict() for sleeve, report in self.sleeves.items()
            },
            "combined": self.combined.to_dict(),
            "incidents": [incident.to_dict() for incident in self.incidents],
            "events_seen": self.events_seen,
            "events_in_day": self.events_in_day,
            "events_out_of_day": self.events_out_of_day,
            "economic_net_pnl_known": str(self.economic_net_pnl_known),
        }


@dataclass
class _Accumulator:
    event_count: int = 0
    net_pnl_known: Decimal = Decimal(0)
    pnl_unknown_count: int = 0
    commissions_known: Decimal = Decimal(0)
    commission_unknown_count: int = 0
    reasons: dict[str, int] = field(default_factory=dict)
    families: dict[str, int] = field(default_factory=dict)

    def freeze(self, category: int) -> CategoryTotals:
        return CategoryTotals(
            category=category,
            name=CATEGORY_NAMES[category],
            is_real=category != CATEGORY_SHADOW,
            event_count=self.event_count,
            net_pnl_known=self.net_pnl_known,
            pnl_unknown_count=self.pnl_unknown_count,
            commissions_known=self.commissions_known,
            commission_unknown_count=self.commission_unknown_count,
            reasons=MappingProxyType(dict(sorted(self.reasons.items()))),
            families=MappingProxyType(dict(sorted(self.families.items()))),
        )


def _truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().upper() in {"TRUE", "YES", "Y", "1"}
    return False


def classify_event(event_type: str, payload: Mapping[str, object]) -> int | None:
    """Categoría 1-4 del evento o ``None`` si no es clasificable.

    Prioridad: ``payload.category`` explícito, flags explícitos
    (canary/shadow/familia SHADOW), ``event_type``, y fallback conservador
    ``None`` (incidencia, nunca económico por defecto). Un ``category``
    explícito pero desconocido también devuelve ``None``: no se adivina.
    """
    raw_category = payload.get("category")
    if raw_category is not None:
        if isinstance(raw_category, bool):
            return None
        if isinstance(raw_category, int):
            return raw_category if raw_category in CATEGORY_NAMES else None
        if isinstance(raw_category, str):
            return _CATEGORY_ALIASES.get(raw_category.strip().upper())
        return None

    if _truthy(payload.get("is_canary")) or _truthy(payload.get("canary")):
        return CATEGORY_TECHNICAL_CANARIES
    if _truthy(payload.get("shadow")) or _truthy(payload.get("is_shadow")):
        return CATEGORY_SHADOW
    for family_field in _FAMILY_FIELDS:
        family = payload.get(family_field)
        if isinstance(family, str) and family.strip().upper().startswith("SHADOW"):
            return CATEGORY_SHADOW

    upper = event_type.strip().upper()
    if "CANARY" in upper:
        return CATEGORY_TECHNICAL_CANARIES
    if "SHADOW" in upper:
        return CATEGORY_SHADOW
    is_fill = "FILL" in upper or "EXECUTION" in upper
    if not is_fill and any(
        token in upper
        for token in ("PROPOSAL", "REJECTED", "NO_TRADE", "EXPIRED", "UNEXECUTED")
    ):
        return CATEGORY_UNEXECUTED_PROPOSALS
    if is_fill:
        return CATEGORY_ECONOMIC_FILLS
    return None


def _parse_event_date(raw: object) -> date | None:
    if isinstance(raw, datetime):
        moment = raw if raw.tzinfo is not None else raw.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).date()
    if isinstance(raw, date):
        return raw
    if isinstance(raw, str) and raw.strip():
        text = raw.strip()
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
        try:
            moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(timezone.utc).date()
    return None


def _parse_payload(
    event: Mapping[str, object],
) -> tuple[Mapping[str, object] | None, str | None]:
    payload = event.get("payload")
    if payload is not None:
        if isinstance(payload, Mapping):
            return payload, None
        return None, f"payload no es mapping: {type(payload).__name__}"
    payload_json = event.get("payload_json")
    if payload_json is None:
        return {}, None
    if isinstance(payload_json, Mapping):
        return payload_json, None
    if isinstance(payload_json, (bytes, bytearray)):
        try:
            payload_json = bytes(payload_json).decode("utf-8")
        except UnicodeDecodeError:
            return None, "payload_json no es UTF-8 válido"
    if not isinstance(payload_json, str):
        return None, f"payload_json no textual: {type(payload_json).__name__}"
    if not payload_json.strip():
        return {}, None
    try:
        parsed = json.loads(payload_json)
    except json.JSONDecodeError as exc:
        return None, f"payload_json inválido: {exc.msg}"
    if not isinstance(parsed, Mapping):
        return None, "payload_json no es un objeto JSON"
    return parsed, None


def _decimal_field(
    payload: Mapping[str, object], fields: tuple[str, ...]
) -> tuple[Decimal | None, bool]:
    """(valor, corrupto): primer campo presente; corrupto si no es número finito."""
    for name in fields:
        if name not in payload or payload[name] is None:
            continue
        raw = payload[name]
        if isinstance(raw, bool):
            return None, True
        try:
            value = raw if isinstance(raw, Decimal) else Decimal(str(raw))
        except (InvalidOperation, ValueError):
            return None, True
        if not value.is_finite():
            return None, True
        return value, False
    return None, False


def build_daily_economic_report(
    events: Iterable[Mapping[str, object]],
    report_date: date,
) -> DailyEconomicReport:
    """Reporte del día ``report_date`` (UTC) desde eventos del ledger.

    Solo cuentan eventos cuya fecha UTC es ``report_date``; el resto se
    cuenta en ``events_out_of_day``. Sin autoridad de ejecución.
    """
    if not isinstance(report_date, date) or isinstance(report_date, datetime):
        raise ValueError(f"report_date no válida: {report_date!r}")

    per_sleeve: dict[str, dict[int, _Accumulator]] = {}
    combined: dict[int, _Accumulator] = {
        category: _Accumulator() for category in CATEGORY_NAMES
    }
    incidents: list[ReportIncident] = []
    events_seen = 0
    events_in_day = 0
    events_out_of_day = 0

    for event in events:
        events_seen += 1
        if not isinstance(event, Mapping):
            incidents.append(
                ReportIncident("CORRUPT_EVENT", f"evento no mapping: {type(event).__name__}")
            )
            continue
        raw_sleeve = event.get("sleeve")
        sleeve = (
            raw_sleeve.strip().upper()
            if isinstance(raw_sleeve, str) and raw_sleeve.strip()
            else None
        )
        raw_type = event.get("event_type")
        event_type = raw_type.strip() if isinstance(raw_type, str) else None

        event_day = _parse_event_date(event.get("created_at_utc"))
        if event_day is None:
            incidents.append(
                ReportIncident(
                    "CORRUPT_EVENT",
                    f"created_at_utc ilegible: {event.get('created_at_utc')!r}",
                    sleeve=sleeve,
                    event_type=event_type,
                )
            )
            continue
        if event_day != report_date:
            events_out_of_day += 1
            continue
        events_in_day += 1

        if sleeve is None:
            incidents.append(
                ReportIncident(
                    "CORRUPT_EVENT", "sleeve ausente o vacío", event_type=event_type
                )
            )
            continue
        if not event_type:
            incidents.append(
                ReportIncident(
                    "CORRUPT_EVENT", "event_type ausente o vacío", sleeve=sleeve
                )
            )
            continue
        payload, payload_error = _parse_payload(event)
        if payload is None:
            incidents.append(
                ReportIncident(
                    "CORRUPT_EVENT",
                    payload_error or "payload corrupto",
                    sleeve=sleeve,
                    event_type=event_type,
                )
            )
            continue

        category = classify_event(event_type, payload)
        if category is None:
            incidents.append(
                ReportIncident(
                    "UNCLASSIFIED_EVENT",
                    "sin categoría explícita ni event_type clasificable; "
                    "no entra en ningún total (fallback conservador)",
                    sleeve=sleeve,
                    event_type=event_type,
                )
            )
            continue

        commission, commission_corrupt = _decimal_field(payload, _COMMISSION_FIELDS)
        net_pnl, net_corrupt = _decimal_field(payload, _NET_PNL_FIELDS)
        gross_pnl, gross_corrupt = _decimal_field(payload, _GROSS_PNL_FIELDS)
        if commission_corrupt or net_corrupt or gross_corrupt:
            incidents.append(
                ReportIncident(
                    "CORRUPT_EVENT",
                    "cifra de PnL/comisión no numérica o no finita; "
                    "el evento no aporta cifras",
                    sleeve=sleeve,
                    event_type=event_type,
                )
            )
            continue
        if net_pnl is None and gross_pnl is not None and commission is not None:
            net_pnl = gross_pnl - abs(commission)

        reason: str | None = None
        if category == CATEGORY_UNEXECUTED_PROPOSALS:
            for reason_field in _REASON_FIELDS:
                raw_reason = payload.get(reason_field)
                if isinstance(raw_reason, str) and raw_reason.strip():
                    reason = raw_reason.strip()
                    break
            if reason is None:
                reason = "UNSPECIFIED"
        family: str | None = None
        for family_field in _FAMILY_FIELDS:
            raw_family = payload.get(family_field)
            if isinstance(raw_family, str) and raw_family.strip():
                family = raw_family.strip()
                break

        sleeve_accumulators = per_sleeve.setdefault(
            sleeve, {cat: _Accumulator() for cat in CATEGORY_NAMES}
        )
        for accumulator in (sleeve_accumulators[category], combined[category]):
            accumulator.event_count += 1
            if net_pnl is None:
                accumulator.pnl_unknown_count += 1
            else:
                accumulator.net_pnl_known += net_pnl
            if commission is None:
                accumulator.commission_unknown_count += 1
            else:
                accumulator.commissions_known += abs(commission)
            if reason is not None:
                accumulator.reasons[reason] = accumulator.reasons.get(reason, 0) + 1
            if family is not None:
                accumulator.families[family] = accumulator.families.get(family, 0) + 1

    sleeves = {
        sleeve: SleeveDailyReport(
            sleeve=sleeve,
            categories=MappingProxyType(
                {
                    category: accumulator.freeze(category)
                    for category, accumulator in sorted(accumulators.items())
                }
            ),
        )
        for sleeve, accumulators in sorted(per_sleeve.items())
    }
    return DailyEconomicReport(
        report_date=report_date,
        sleeves=MappingProxyType(sleeves),
        combined=SleeveDailyReport(
            sleeve="COMBINED",
            categories=MappingProxyType(
                {
                    category: accumulator.freeze(category)
                    for category, accumulator in sorted(combined.items())
                }
            ),
        ),
        incidents=tuple(incidents),
        events_seen=events_seen,
        events_in_day=events_in_day,
        events_out_of_day=events_out_of_day,
    )
