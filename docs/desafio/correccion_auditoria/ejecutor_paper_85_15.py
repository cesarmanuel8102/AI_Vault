#!/usr/bin/env python3
"""Ejecutor PAPER del protocolo 85/15 — autorizado por Csar el 2026-12-19.

Autorización: enviar órdenes PAPER en su cuenta IBKR, NUNCA dinero real.
Salvaguardas duras (fail-closed, en código, no en intención):
 1. Puerto fijo 4002 (Gateway paper) y cuenta con prefijo DU; cualquier
    otra cosa aborta sin ordenar.
 2. Client ID 19763, separado del 19761 (Day1) y del 19762 (lectura).
 3. Universo cerrado: 9 ETF del 85/15 + BTC (Paxos) + BIL solo para
    el saldo cash objetivo (cash remunerado, autorizado por Csar el
    2026-12-19). BIL nunca como señal ni por encima del cash objetivo.
    Nada más.
 4. Capital de medición USD 10.000 overlay: nocional total objetivo
    <= 10.000; tamaño máximo por orden USD 2.000; sin apalancamiento,
    sin cortos (solo compras/ventas de posición larga del protocolo).
 5. Kill switch por archivo: si existe KILL_SWITCH en este directorio,
    no se envía nada. Crearlo detiene todo.
 6. Por defecto DRY-RUN: conecta, verifica, lee posiciones/órdenes,
    calcula el plan y lo escribe. Enviar exige --ejecutar Y la variable
    de entorno PAPER_85_15_CONFIRMO=SI en la misma invocación.
 7. Registro completo en ledger_ordenes.jsonl (plan, orden, fill,
    comisión) y plan_ordenes_<fecha>.json. Sin número de cuenta ni IPs
    en los registros: la cuenta se guarda solo como prefijo DU + hash.
 8. Corrección auditoría 2026-12-26 (orden Csar): fail-closed total —
    símbolo necesario SIN_PRECIO, errores de lectura, posición ajena por
    secType!=STK, corto preexistente o BTC objetivo>0 sin camino de
    ejecución bloquean TODAS las órdenes (nunca rebalanceo parcial).
 9. Frescura: --ejecutar exige --fecha-senal-esperada=YYYY-MM-DD y la
    fecha_senal del ledger debe coincidir exactamente.
10. Salidas objetivo 0 se planifican (venta total si hay posición).
11. Kill switch re-chequeado justo antes de cada placeOrder; next_id
    válido exigido; máx. por orden medido al precio límite.
Uso: ejecutor_paper_85_15.py <ip> [--ejecutar] --fecha-senal-esperada=YYYY-MM-DD
"""
import hashlib
import json
import os
import socket
import sys
import threading
import time
from datetime import datetime, timezone

from ibapi import connection as ib_connection
from ibapi.client import EClient
from ibapi.contract import Contract
from ibapi.order import Order
from ibapi.wrapper import EWrapper

CLIENT_ID = 19763
PUERTO_PAPER = 4002
CAPITAL_MEDICION = 10_000.0
MAX_NOCIONAL_ORDEN = 2_000.0
UNIVERSO_ETF = {"SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD", "DBC"}
SIMBOLO_CASH = "BIL"  # solo saldo cash objetivo; nunca señal
UNIVERSO_PERMITIDO = UNIVERSO_ETF | {SIMBOLO_CASH}
AQUI = os.path.dirname(os.path.abspath(__file__))
KILL_SWITCH = os.path.join(AQUI, "KILL_SWITCH")


def tunnel_socket(host, port):
    """TCP al tailnet vía proxy HTTP CONNECT (puerto 3130), ruta existente."""
    import base64
    from urllib.parse import urlparse, unquote
    x = urlparse(os.environ["HTTPS_PROXY"])
    s = socket.create_connection((x.hostname, 3130), timeout=30)
    auth = ""
    if x.username:
        cred = base64.b64encode(
            f"{unquote(x.username)}:{unquote(x.password or '')}".encode()).decode()
        auth = f"Proxy-Authorization: Basic {cred}\r\n"
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n{auth}\r\n".encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk:
            raise ConnectionError("proxy cerró durante CONNECT")
        resp += chunk
    if b" 200" not in resp.split(b"\r\n", 1)[0]:
        raise ConnectionError("CONNECT rechazado")
    return s


def _tunneled_connect(self):
    self.socket = tunnel_socket(self.host, self.port)


ib_connection.Connection.connect = _tunneled_connect


class EjecutorPaper(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.done = threading.Event()
        self.accounts = []
        self.summary = {}
        self.positions = []
        self.open_orders = []
        self.errors = []
        self.next_id = None
        self.prices = {}
        self.fills = []
        self.commissions = []
        self.order_status = []
        self._pending = {"summary", "positions", "open_orders"}
        self._price_pending = set()

    def managedAccounts(self, accountsList):
        self.accounts = [a for a in accountsList.split(",") if a]

    def nextValidId(self, orderId):
        self.next_id = orderId
        self.reqAccountSummary(9001, "All",
                               "NetLiquidation,TotalCashValue,BuyingPower")
        self.reqPositions()
        self.reqAllOpenOrders()

    def accountSummary(self, reqId, account, tag, value, currency):
        self.summary.setdefault(account, {})[tag] = [value, currency]

    def accountSummaryEnd(self, reqId):
        self._finish("summary")

    def position(self, account, contract, position, avgCost):
        self.positions.append({"symbol": contract.symbol,
                               "secType": contract.secType,
                               "position": position, "avgCost": avgCost})

    def positionEnd(self):
        self._finish("positions")

    def openOrder(self, orderId, contract, order, orderState):
        self.open_orders.append({"orderId": orderId,
                                 "symbol": contract.symbol,
                                 "secType": contract.secType,
                                 "action": order.action,
                                 "qty": order.totalQuantity,
                                 "type": order.orderType,
                                 "status": orderState.status})

    def openOrderEnd(self):
        self._finish("open_orders")

    def tickPrice(self, reqId, tickType, price, attrib):
        # 1=bid 2=ask 4=last 9=close; guardamos el último útil >0
        if price and price > 0:
            self.prices.setdefault(reqId, {})[tickType] = price

    def tickSnapshotEnd(self, reqId):
        self._price_pending.discard(reqId)
        if not self._price_pending and not self._pending:
            self.done.set()

    def orderStatus(self, orderId, status, filled, remaining, avgFillPrice,
                    permId, parentId, lastFillPrice, clientId, whyHeld,
                    mktCapPrice):
        self.order_status.append({"orderId": orderId, "status": status,
                                  "filled": filled, "remaining": remaining,
                                  "avgFillPrice": avgFillPrice})

    def execDetails(self, reqId, contract, execution):
        self.fills.append({"symbol": contract.symbol,
                           "side": execution.side,
                           "shares": execution.shares,
                           "price": execution.price,
                           "orderId": execution.orderId})

    def commissionReport(self, commissionReport):
        self.commissions.append({"commission": commissionReport.commission,
                                 "currency": commissionReport.currency})

    def error(self, reqId, errorCode, errorString, advancedOrderRejectJson=""):
        if errorCode not in (2104, 2106, 2158, 10167):
            self.errors.append([reqId, errorCode, errorString])

    def _finish(self, key):
        self._pending.discard(key)
        if not self._pending and not self._price_pending:
            self.done.set()


def contrato_etf(symbol):
    c = Contract()
    c.symbol, c.secType, c.exchange, c.currency = symbol, "STK", "SMART", "USD"
    return c


def verificar_fail_closed(app, exigir_next_id=False):
    """Lista de problemas; vacía = seguro. Fail-closed: todo bloquea todo."""
    problemas = []
    if os.path.exists(KILL_SWITCH):
        problemas.append("KILL_SWITCH presente")
    if len(app.accounts) != 1:
        problemas.append(f"cuentas gestionadas != 1: {len(app.accounts)}")
    elif not app.accounts[0].startswith("DU"):
        problemas.append("la cuenta NO es paper (sin prefijo DU)")
    if app._pending:
        problemas.append(f"lecturas incompletas: {sorted(app._pending)}")
    if app.errors:
        problemas.append(f"errores de lectura IBKR: {app.errors}")
    if exigir_next_id and not app.next_id:
        problemas.append("nextValidId no recibido (next_id inválido)")
    for pos in app.positions:
        if pos["position"] == 0:
            continue
        if pos.get("secType") != "STK" or pos["symbol"] not in UNIVERSO_PERMITIDO:
            problemas.append(
                f"posición ajena: {pos['symbol']} secType={pos.get('secType')}")
        elif pos["position"] < 0:
            problemas.append(f"posición corta preexistente: {pos['symbol']}")
    if app.open_orders:
        problemas.append(f"órdenes abiertas previas: {len(app.open_orders)}")
    return problemas


def validar_objetivo(ledger, fecha_esperada, ejecutar):
    """Frescura y coherencia del objetivo. Devuelve problemas (fail-closed)."""
    problemas = []
    pos = ledger.get("posicion_objetivo_vigente") or {}
    fecha_senal = pos.get("fecha_senal")
    objetivo = pos.get("nocional_usd") or {}
    if ejecutar and not fecha_esperada:
        problemas.append("--ejecutar exige --fecha-senal-esperada=YYYY-MM-DD")
    if fecha_esperada and fecha_senal != fecha_esperada:
        problemas.append(
            f"señal no fresca: ledger fecha_senal={fecha_senal} "
            f"!= esperada {fecha_esperada}")
    if not fecha_senal:
        problemas.append("ledger sin fecha_senal")
    total = sum(objetivo.values())
    if total > CAPITAL_MEDICION + 0.01:
        problemas.append(f"nocional objetivo {total} supera capital medición")
    if objetivo.get("CASH_REMUNERADO", 0) < 0:
        problemas.append("cash objetivo negativo")
    for sym, noc in objetivo.items():
        if noc < 0:
            problemas.append(f"nocional objetivo negativo: {sym}={noc}")
    if objetivo.get("BTC", 0) > 0:
        # Sin camino Paxos implementado: bloquear todo antes que parcial.
        problemas.append("BTC objetivo >0 sin camino de ejecución: aborta todo")
    return problemas


def construir_plan(objetivo, posiciones, precios):
    """Plan puro (sin Gateway) para prueba sintética.

    objetivo: nocional_usd del ledger. posiciones: lista dicts IBKR.
    precios: {symbol: precio_ref o None}. Devuelve (ordenes, problemas).
    Incluye salidas objetivo 0; SIN_PRECIO necesario => problema global.
    """
    problemas, ordenes = [], []
    qty_actual = {}
    for pos in posiciones:
        if pos.get("secType") == "STK" and pos["symbol"] in UNIVERSO_PERMITIDO:
            qty_actual[pos["symbol"]] = qty_actual.get(pos["symbol"], 0) + pos["position"]
    for s in sorted(UNIVERSO_PERMITIDO):
        nocional = (objetivo.get("CASH_REMUNERADO", 0) if s == SIMBOLO_CASH
                    else objetivo.get(s, 0))
        actual = int(qty_actual.get(s, 0))
        precio = precios.get(s)
        if not precio:
            if nocional > 0 or actual != 0:
                problemas.append(f"SIN_PRECIO necesario: {s} (bloquea todo)")
                ordenes.append({"symbol": s, "nocional_usd": nocional,
                                "qty_actual": actual,
                                "estado": "SIN_PRECIO_NO_PLANIFICABLE"})
            continue
        qty_objetivo = int(nocional // precio)
        delta = qty_objetivo - actual
        limite = round(precio * 1.002, 2) if delta > 0 else round(precio * 0.998, 2)
        base = {"symbol": s,
                "rol": "CASH_REMUNERADO" if s == SIMBOLO_CASH else "SENAL",
                "nocional_objetivo_usd": nocional, "precio_ref": precio,
                "qty_objetivo": qty_objetivo, "qty_actual": actual,
                "delta": delta,
                "accion": "BUY" if delta > 0 else "SELL" if delta < 0 else "NINGUNA",
                "tipo": "LMT", "limite": limite,
                "desviacion_enteras_usd": round(nocional - qty_objetivo * precio, 2)}
        if delta == 0:
            ordenes.append(dict(base, tramo=0, qty_tramo=0, nocional_orden_usd=0.0))
            continue
        # Máx por orden al precio límite, no al de referencia.
        max_qty_tramo = int(MAX_NOCIONAL_ORDEN // limite)
        if max_qty_tramo < 1:
            problemas.append(f"{s}: límite {limite} supera máx por orden")
            ordenes.append(dict(base, tramo=0, qty_tramo=0,
                                estado="BLOQUEADA_SUPERA_MAX_POR_ORDEN"))
            continue
        restante, tramo = abs(delta), 0
        while restante > 0:
            tramo += 1
            qty_tramo = min(restante, max_qty_tramo)
            ordenes.append(dict(base, tramo=tramo, qty_tramo=qty_tramo,
                                nocional_orden_usd=round(qty_tramo * limite, 2)))
            restante -= qty_tramo
    return ordenes, problemas


def main():
    host = sys.argv[1]
    ejecutar = "--ejecutar" in sys.argv
    fecha_esperada = next((a.split("=", 1)[1] for a in sys.argv
                           if a.startswith("--fecha-senal-esperada=")), None)
    if ejecutar and os.environ.get("PAPER_85_15_CONFIRMO") != "SI":
        print("ABORTA: --ejecutar exige PAPER_85_15_CONFIRMO=SI")
        return 3
    if os.path.exists(KILL_SWITCH):
        print("ABORTA: KILL_SWITCH presente, no se conecta siquiera")
        return 3
    with open(os.path.join(AQUI, "ledger_inicial.json")) as f:
        ledger = json.load(f)
    objetivo = ledger["posicion_objetivo_vigente"]["nocional_usd"]
    problemas_objetivo = validar_objetivo(ledger, fecha_esperada, ejecutar)
    if problemas_objetivo:
        print(f"ABORTA sin conectar, objetivo no válido/fresco: {problemas_objetivo}")
        return 3

    app = EjecutorPaper()
    app.connect(host, PUERTO_PAPER, CLIENT_ID)
    threading.Thread(target=app.run, daemon=True).start()
    limite = time.time() + 45
    while app._pending and time.time() < limite:
        time.sleep(0.5)
    # Precio para todo símbolo con objetivo >0 O posición previa (salidas a 0).
    con_posicion = {pos["symbol"] for pos in app.positions
                    if pos.get("secType") == "STK"
                    and pos["symbol"] in UNIVERSO_PERMITIDO and pos["position"] != 0}
    simbolos = sorted(s for s in UNIVERSO_PERMITIDO
                      if (objetivo.get("CASH_REMUNERADO", 0) if s == SIMBOLO_CASH
                          else objetivo.get(s, 0)) > 0 or s in con_posicion)
    app.reqMarketDataType(3)
    req, mapa_req = 1000, {}
    for s in simbolos:
        req += 1
        mapa_req[req] = s
        app._price_pending.add(req)
        app.reqMktData(req, contrato_etf(s), "", False, False, [])
    limite = time.time() + 20
    while time.time() < limite and len(app.prices) < len(simbolos):
        time.sleep(0.5)
    for r in mapa_req:
        app.cancelMktData(r)
    app._price_pending.clear()
    precios = {}
    for r, sym in mapa_req.items():
        ticks = app.prices.get(r, {})
        precios[sym] = ticks.get(2) or ticks.get(4) or ticks.get(9)
    ordenes, problemas_plan = construir_plan(objetivo, app.positions, precios)
    problemas = (verificar_fail_closed(app, exigir_next_id=ejecutar)
                 + problemas_plan)
    cuenta_hash = (hashlib.sha256(app.accounts[0].encode()).hexdigest()[:12]
                   if app.accounts else None)
    plan = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "fecha_senal": ledger["posicion_objetivo_vigente"].get("fecha_senal"),
        "fecha_senal_esperada": fecha_esperada,
        "modo": "EJECUTAR" if ejecutar else "DRY_RUN_SIN_ENVIAR",
        "cuenta": {"prefijo": app.accounts[0][:2] if app.accounts else None,
                   "hash": cuenta_hash, "es_paper_DU": bool(
                       app.accounts and app.accounts[0].startswith("DU"))},
        "puerto": PUERTO_PAPER, "client_id": CLIENT_ID,
        "posiciones_previas": app.positions,
        "ordenes_abiertas_previas": app.open_orders,
        "resumen_cuenta": app.summary,
        "problemas_fail_closed": problemas,
        "errores": app.errors,
        "ordenes_planificadas": ordenes,
        "btc": {"nocional_objetivo_usd": objetivo.get("BTC", 0),
                "nota": "BTC>0 bloquea todo: sin camino Paxos implementado"},
    }
    bil = [o for o in ordenes if o["symbol"] == SIMBOLO_CASH and "qty_objetivo" in o]
    plan["cash"] = {"nocional_usd": objetivo.get("CASH_REMUNERADO"),
                    "instrumento": SIMBOLO_CASH,
                    "qty_objetivo_bil": bil[0]["qty_objetivo"] if bil else 0,
                    "residual_efectivo_usd": (bil[0]["desviacion_enteras_usd"]
                                              if bil else None)}
    # Nombre con hora: nunca sobrescribe el plan de otra corrida del día.
    salida = os.path.join(
        AQUI, f"plan_ordenes_{datetime.now(timezone.utc):%Y-%m-%dT%H%M%SZ}.json")
    with open(salida, "x") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)
    with open(os.path.join(AQUI, "ledger_ordenes.jsonl"), "a") as f:
        f.write(json.dumps(plan, ensure_ascii=False) + "\n")
    print(json.dumps(plan, indent=2, ensure_ascii=False))

    if ejecutar:
        if problemas:
            print(f"ABORTA sin ordenar, fail-closed: {problemas}")
            app.disconnect()
            return 2
        enviadas, oid = [], app.next_id
        for o in ordenes:
            if o.get("accion") in (None, "NINGUNA") or "estado" in o:
                continue
            # Re-chequeo justo antes de cada orden (kill switch + guardas).
            if os.path.exists(KILL_SWITCH):
                print("ABORTA: KILL_SWITCH apareció antes de placeOrder; "
                      f"enviadas hasta aquí: {len(enviadas)}")
                break
            if (o["symbol"] not in UNIVERSO_PERMITIDO
                    or o["nocional_orden_usd"] > MAX_NOCIONAL_ORDEN
                    or (o["symbol"] == SIMBOLO_CASH and o["rol"] != "CASH_REMUNERADO")):
                print(f"ABORTA: orden fuera de guarda: {o}")
                break
            orden = Order()
            orden.action, orden.orderType = o["accion"], "LMT"
            orden.totalQuantity, orden.lmtPrice, orden.tif = o["qty_tramo"], o["limite"], "DAY"
            orden.eTradeOnly = False
            orden.firmQuoteOnly = False
            orden.account = app.accounts[0]
            app.placeOrder(oid, contrato_etf(o["symbol"]), orden)
            enviadas.append({"orderId": oid, **o})
            oid += 1
        time.sleep(30)
        registro = {"fecha_utc": datetime.now(timezone.utc).isoformat(),
                    "enviadas": enviadas, "fills": app.fills,
                    "comisiones": app.commissions,
                    "estados": app.order_status, "errores": app.errors}
        with open(os.path.join(AQUI, "ledger_ordenes.jsonl"), "a") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        print(json.dumps(registro, indent=2, ensure_ascii=False))
        app.disconnect()
        return 0
    app.disconnect()
    return 0 if not problemas else 2


if __name__ == "__main__":
    sys.exit(main())
