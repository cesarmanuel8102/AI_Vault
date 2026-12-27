#!/usr/bin/env python3
"""Matrix V3 pagador-primero: captura prospectiva NBBO IBKR, SOLO LECTURA.

Prerregistro: PREREGISTRO_MATRIX_V3_PAGADOR_PRIMERO_2026-12-27.md
Uso: captura_matrix_v3.py [host] [YYYY-MM-DD]   (correr ~10:30 ET)
Client ID 19764, Gateway paper 4002, cuenta DU verificada.
placeOrder/cancelOrder prohibidos en codigo. Registra denominador
completo de ambas rutas (seguro, term) en registro_matrix_v3.jsonl
append-only: candidato, senal, patas NBBO bid/ask/tamano, IV y
griegas del modelo IBKR, VIX, guardas y motivo de no-ejecucion.
Sin captura -> capture_failure, nunca cero. Anti-duplicado fecha+ruta.
La seleccion de patas por delta usa tickOptionComputation (modelo
IBKR); si no hay griegas, el candidato se registra sin ejecutar
(motivo sin_griegas), nunca se inventa un delta.
"""
import json, os, socket, sys, threading, time
from datetime import datetime, date
from zoneinfo import ZoneInfo
try:
    from ibapi import connection as ib_connection
    from ibapi.client import EClient
    from ibapi.contract import Contract
    from ibapi.wrapper import EWrapper
except ImportError:
    ib_connection = None
    class EClient: pass
    class EWrapper: pass
    class Contract: pass

CLIENT_ID, HOST_DEF = 19764, "100.89.225.103"
ET = ZoneInfo("America/New_York")
DIR = os.path.dirname(os.path.abspath(__file__))
REGISTRO = os.path.join(DIR, "registro_matrix_v3.jsonl")

# Spec congelada (espejo del prerregistro y del codigo QC)
RUTAS = {
    "seguro": {"dte": (14, 21), "delta": (-0.16, -0.10, -0.13)},
    "term": {"dte": (7, 14), "delta": (-0.45, -0.35, -0.40)},
}

def tunnel_socket(host, port):
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not proxy:
        return socket.create_connection((host, port), timeout=30)
    import base64
    from urllib.parse import urlparse, unquote
    x = urlparse(proxy)
    s = socket.create_connection((x.hostname, 3130), timeout=30)
    auth = ""
    if x.username:
        cred = base64.b64encode(f"{unquote(x.username)}:{unquote(x.password or '')}".encode()).decode()
        auth = f"Proxy-Authorization: Basic {cred}\r\n"
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n{auth}\r\n".encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk: raise ConnectionError("proxy cerro durante CONNECT")
        resp += chunk
    if b" 200" not in resp.split(b"\r\n", 1)[0]:
        raise ConnectionError(f"CONNECT rechazado: {resp[:120]!r}")
    return s

if ib_connection:
    ib_connection.Connection.connect = lambda self: setattr(
        self, "socket", tunnel_socket(self.host, self.port))

# ---------- logica pura (testeable sin ibapi) ----------
def ya_registrado(fecha, ruta, path=REGISTRO):
    if not os.path.exists(path): return False
    with open(path) as f:
        for line in f:
            try: r = json.loads(line)
            except ValueError: continue
            if r.get("fecha") == fecha and r.get("ruta") == ruta:
                return True
    return False

def sellar(registro, path=REGISTRO):
    """Append-only con anti-duplicado; devuelve True si sello."""
    if ya_registrado(registro["fecha"], registro["ruta"], path):
        return False
    with open(path, "a") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return True

def elegir_corta(contratos, ruta, hoy):
    """contratos: dicts con expiry(date), strike, delta, bid, ask.
    Devuelve el put en banda DTE/delta mas cercano al objetivo."""
    dmin, dmax = RUTAS[ruta]["dte"]
    dlo, dhi, dobj = RUTAS[ruta]["delta"]
    cand = [c for c in contratos
            if dmin <= (c["expiry"] - hoy).days <= dmax
            and c.get("delta") is not None and dlo <= c["delta"] <= dhi]
    if not cand: return None
    mid = (dmin + dmax) / 2.0
    return min(cand, key=lambda c: (abs((c["expiry"] - hoy).days - mid),
                                    abs(c["delta"] - dobj)))

def evaluar_guardas(ruta, patas):
    """patas: [(qty, bid, ask, strike)] corta primero. Devuelve
    (ejecutable, motivo, flujo_cruzado, horquilla_total)."""
    if any(bid <= 0 or ask <= 0 for _, bid, ask, _ in patas):
        return False, "sin_nbbo", None, None
    flujo = sum(-qty * (bid if qty < 0 else ask) for qty, bid, ask, _ in patas)
    horq = sum(ask - bid for _, bid, ask, _ in patas)
    if ruta == "seguro":
        width = abs(patas[0][3] - patas[1][3])
        if flujo < 0.08 * width: return False, "credito_bajo", flujo, horq
        if horq > 0.50 * flujo: return False, "horquilla_alta", flujo, horq
    else:
        debito = -flujo
        if debito <= 0 or debito > 3.00: return False, "debito_fuera", flujo, horq
        if horq > 0.50 * debito: return False, "horquilla_alta", flujo, horq
    return True, None, flujo, horq

# ---------- captura viva ----------
class Cap(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)
        self.cuenta_paper = None
        self.quotes = {}      # reqId -> dict bid/ask/sizes/last
        self.greeks = {}      # reqId -> dict delta/iv/...
        self.opt_params = []
        self.errors = []
        self.done = threading.Event()
    def placeOrder(self, *a, **k): raise RuntimeError("SOLO LECTURA")
    def cancelOrder(self, *a, **k): raise RuntimeError("SOLO LECTURA")
    def reqGlobalCancel(self, *a, **k): raise RuntimeError("SOLO LECTURA")
    def managedAccounts(self, accountsList):
        self.cuenta_paper = any(a.startswith("DU")
                                for a in accountsList.split(","))
    def error(self, reqId, errorCode, errorString, *a):
        if errorCode not in (2104, 2106, 2158):
            self.errors.append(f"{reqId}:{errorCode}:{errorString}")
    def tickPrice(self, reqId, tickType, price, attrib):
        q = self.quotes.setdefault(reqId, {})
        q[{1: "bid", 2: "ask", 4: "last"}.get(tickType, str(tickType))] = price
    def tickSize(self, reqId, tickType, size):
        q = self.quotes.setdefault(reqId, {})
        q[{0: "bid_size", 3: "ask_size"}.get(tickType, str(tickType))] = float(size)
    def tickOptionComputation(self, reqId, tickType, tickAttrib, impliedVol,
                              delta, optPrice, pvDividend, gamma, vega,
                              theta, undPrice):
        if tickType == 13:  # modelo
            self.greeks[reqId] = {"iv": impliedVol, "delta": delta,
                                  "gamma": gamma, "vega": vega,
                                  "theta": theta, "und_price": undPrice}
    def securityDefinitionOptionParameter(self, reqId, exchange, underlyingConId,
                                          tradingClass, multiplier, expirations,
                                          strikes):
        if exchange == "SMART":
            self.opt_params.append({"expirations": sorted(expirations),
                                    "strikes": sorted(strikes)})
    def securityDefinitionOptionParameterEnd(self, reqId):
        self.done.set()

def contrato_stk(symbol):
    c = Contract(); c.symbol = symbol; c.secType = "STK"
    c.exchange = "SMART"; c.currency = "USD"; return c

def contrato_opt(expiry_yyyymmdd, strike):
    c = Contract(); c.symbol = "SPY"; c.secType = "OPT"
    c.exchange = "SMART"; c.currency = "USD"; c.right = "P"
    c.lastTradeDateOrContractMonth = expiry_yyyymmdd; c.strike = strike
    c.multiplier = "100"; return c

def capturar(host, fecha):
    hoy = date.fromisoformat(fecha)
    base = {"fecha": fecha, "ts_et": datetime.now(ET).isoformat(),
            "fuente": "ibkr_nbbo_snapshot", "ordenes": 0}
    if ib_connection is None:
        for ruta in RUTAS:
            sellar({**base, "ruta": ruta, "estado": "capture_failure",
                    "motivo": "sin_ibapi"})
        return "capture_failure sin_ibapi"
    app = Cap(); app.connect(host, 4002, CLIENT_ID)
    t = threading.Thread(target=app.run, daemon=True); t.start()
    time.sleep(3)
    try:
        if not app.cuenta_paper:
            raise RuntimeError("cuenta no verificada paper DU")
        # SPY + VIX snapshot
        app.reqMktData(1, contrato_stk("SPY"), "", True, False, [])
        vix = Contract(); vix.symbol = "VIX"; vix.secType = "IND"
        vix.exchange = "CBOE"; vix.currency = "USD"
        app.reqMktData(2, vix, "", True, False, [])
        app.reqSecDefOptParams(3, "SPY", "", "STK", 0)
        app.done.wait(20); time.sleep(3)
        spot = app.quotes.get(1, {}).get("last") or app.quotes.get(1, {}).get("bid")
        vix_px = app.quotes.get(2, {}).get("last")
        if not spot or not app.opt_params:
            raise RuntimeError(f"sin spot/cadena spot={spot} params={len(app.opt_params)}")
        params = app.opt_params[0]
        # Candidatos: puts DTE 5-45, strikes 0.80-1.02 x spot
        req = 100; meta = {}
        for exp in params["expirations"]:
            d = datetime.strptime(exp, "%Y%m%d").date()
            if not (5 <= (d - hoy).days <= 45): continue
            for k in params["strikes"]:
                if 0.80 * spot <= k <= 1.02 * spot:
                    app.reqMktData(req, contrato_opt(exp, k), "", True, False, [])
                    meta[req] = {"expiry": d, "strike": k}
                    req += 1
        time.sleep(15)
        contratos = []
        for rid, m in meta.items():
            q, g = app.quotes.get(rid, {}), app.greeks.get(rid, {})
            contratos.append({**m, "bid": q.get("bid"), "ask": q.get("ask"),
                              "bid_size": q.get("bid_size"),
                              "ask_size": q.get("ask_size"),
                              "delta": g.get("delta"), "iv": g.get("iv"),
                              "gamma": g.get("gamma"), "vega": g.get("vega"),
                              "theta": g.get("theta")})
        con_nbbo = sum(1 for c in contratos
                       if c["bid"] and c["ask"] and c["bid"] > 0 and c["ask"] > 0)
        for ruta in RUTAS:
            reg = {**base, "ruta": ruta, "estado": "captura_completa",
                   "spot": spot, "vix": vix_px,
                   "candidatos": len(contratos), "con_nbbo": con_nbbo,
                   "cobertura_nbbo": con_nbbo / len(contratos) if contratos else None,
                   "ejecutable": False, "motivo": None, "patas": []}
            corta = elegir_corta([c for c in contratos if c["bid"] and c["ask"]],
                                 ruta, hoy)
            if corta is None:
                reg["motivo"] = "sin_corta_en_banda_o_sin_griegas"
            else:
                if ruta == "seguro":
                    largas = [c for c in contratos
                              if c["expiry"] == corta["expiry"]
                              and c["strike"] < corta["strike"]
                              and c["bid"] and c["ask"]]
                    larga = (min(largas, key=lambda c: abs(
                        abs(corta["strike"] - c["strike"]) - 5.0))
                        if largas else None)
                else:
                    largas = [c for c in contratos
                              if c["strike"] == corta["strike"]
                              and 28 <= (c["expiry"] - hoy).days <= 42
                              and c["bid"] and c["ask"]]
                    larga = (min(largas, key=lambda c: abs(
                        (c["expiry"] - hoy).days - 35)) if largas else None)
                if larga is None:
                    reg["motivo"] = "sin_pata_larga"
                    reg["patas"] = [{**corta, "expiry": str(corta["expiry"]), "qty": -1}]
                else:
                    patas = [(-1, corta["bid"], corta["ask"], corta["strike"]),
                             (1, larga["bid"], larga["ask"], larga["strike"])]
                    ok, motivo, flujo, horq = evaluar_guardas(ruta, patas)
                    reg.update({"ejecutable": ok, "motivo": motivo,
                                "flujo_cruzado": flujo, "horquilla_total": horq,
                                "patas": [{**corta, "expiry": str(corta["expiry"]), "qty": -1},
                                          {**larga, "expiry": str(larga["expiry"]), "qty": 1}]})
            sellar(reg)
        return f"captura_completa spot={spot} vix={vix_px} candidatos={len(contratos)} con_nbbo={con_nbbo}"
    except Exception as e:
        for ruta in RUTAS:
            sellar({**base, "ruta": ruta, "estado": "capture_failure",
                    "motivo": f"{type(e).__name__}: {e}"[:200]})
        return f"capture_failure {e}"
    finally:
        try: app.disconnect()
        except Exception: pass

if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else HOST_DEF
    fecha = sys.argv[2] if len(sys.argv) > 2 else datetime.now(ET).date().isoformat()
    print(capturar(host, fecha))
