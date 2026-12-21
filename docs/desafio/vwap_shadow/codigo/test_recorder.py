"""Evidencia sintética sólo en TemporaryDirectory. Ningún socket."""
import asyncio
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, Mock, patch

import recorder as r
import recorder_ib as api


class Recorder(IsolatedAsyncioTestCase):
    def setUp(self):
        self.day = date(2026, 12, 24)
        self.e = datetime.fromisoformat("2026-12-24T10:30:00-05:00")
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cal = r.xcals.get_calendar("XNYS")

    async def test_tick_page_source_order_boundary_and_sensitivity(self):
        def tick(s, bid, ask):
            return NS(time=self.e+timedelta(seconds=s), priceBid=bid, priceAsk=ask,
                      sizeBid=1, sizeAsk=1)
        ib = Mock()
        ib.reqHistoricalTicksAsync = AsyncMock(side_effect=[
            [tick(0, 2, 1)] * 1000,
            [tick(1, 1, 2), tick(1, 1, 1), tick(2, 1, 1), tick(60, 1, 1)]])
        q = await api.historical_quote(ib, NS(conId=2), self.e,
                                       self.e+timedelta(seconds=1.5))
        self.assertEqual(q["ask"], 2)
        self.assertTrue(q["source_ts_before_notice"])
        self.assertTrue(q["same_second_as_notice"])
        self.assertEqual(q["post_notice_quote"]["ts"], tick(2,1,1).time.isoformat())
        ib.reqHistoricalTicksAsync = AsyncMock(return_value=[tick(-1,1,2), tick(60,1,2)])
        with self.assertRaisesRegex(ValueError, "sin_nbbo"):
            await api.historical_quote(ib, NS(conId=2), self.e, self.e)

    async def test_chain_filters_contract_details_not_grid(self):
        p = api.Paper()
        p.ib = Mock()
        p.stocks = {"SPY": NS(conId=1)}
        p.ib.reqSecDefOptParamsAsync = AsyncMock(return_value=[
            NS(exchange="SMART", tradingClass="SPY", multiplier="100", underlyingConId=1,
               expirations=["20270102","20270104"], strikes=[123,124,125])])
        c = NS(symbol="SPY", secType="OPT", right="C", strike=124, tradingClass="SPY",
               currency="USD", multiplier="100", lastTradeDateOrContractMonth="20270102", conId=6)
        p.ib.reqContractDetailsAsync = AsyncMock(return_value=[NS(contract=c,underConId=1)])
        _, expiry, sides = await p.chain("SPY", self.day)
        self.assertEqual(expiry, "2027-01-02")
        self.assertEqual(list(sides["C"]), ["124"])
        self.assertEqual(sides["P"], {})

    async def test_notice_and_both_phases_feed_economics(self):
        ar = r.Archive(self.root, self.day)
        clock = [self.e + timedelta(seconds=3)]
        async def wait(at):
            clock[0] = at
        async def quoted(c, at, notice):
            p = {"SPY":400, "BIL":90, "long":2, "short":1}[c]
            return dict(ts=at.isoformat(), bid=p, ask=p+.01, bid_size=1, ask_size=1)
        paper = NS(stocks={"SPY":"SPY","BIL":"BIL"},quote=quoted,
                   option_info=AsyncMock(return_value=dict(oi=None, delta=None)))
        catalogs = {"SPY": ([], "2027-01-02", {"C":{"400":"long","402":"short"}})}
        with patch.object(r, "now", side_effect=lambda: clock[0]), patch.object(r, "until", wait):
            n = ar.put("avisos", id="TEST-SPY", E=self.e.isoformat(), rol="evento", etf="SPY",
                       periodo="prospectivo", direccion=1, event_id="TEST-SPY",
                       bil=[], faltantes={"bil_yield":"ausente"})
            self.assertEqual(n["close_to_notice_ms"], 3000)
            await r.measure(paper, ar, n, catalogs)
        s, = r.read_stream(ar.folder, "snapshots")
        out, = r.read_stream(ar.folder, "resultados")
        self.assertLess(datetime.fromisoformat(s["written_utc"]), self.e+r.HOUR)
        self.assertEqual(set(out["cadena"]["2027-01-02"]), {"400","402"})
        self.assertIn("oi_400", s["faltantes"])
        rows = r.economia.calcular([s], [out])
        self.assertTrue(all(f["neto"] is None for f in rows))
        with self.assertRaises(FileExistsError):
            r.Archive(self.root, self.day)

    async def test_gateway_down_and_early_close(self):
        paper = Mock()
        paper.connect = AsyncMock(side_effect=OSError("offline"))
        with patch.object(r,"until",AsyncMock()), patch.object(r,"now",return_value=self.e):
            self.assertEqual(await r.session(self.day,self.root,self.cal,paper), 2)
        rows = list(r.read_stream(self.root/"vwap"/str(self.day),"sesion"))
        self.assertEqual([x["barras_esperadas"] for x in rows[1:]], [42,42])
        self.assertTrue(all(x["senales"] is None for x in rows[1:]))
        self.assertEqual(rows[0]["client_id"], 28372)

    async def test_complete_half_day_zero_and_missing_bar(self):
        clock = [self.e.replace(hour=9,minute=20)]
        async def wait(at):
            clock[0] = at
            await asyncio.sleep(0)
        async def bars(sym, start):
            if sym == "IWM" and start.hour == 11:
                raise TimeoutError()
            return dict(inicio=start,o=5,h=5,l=5,c=5,vol=100)
        paper = Mock(stocks={}, qualification_errors={})
        paper.connect = AsyncMock()
        paper.bar = bars
        paper.chain = AsyncMock(side_effect=ValueError("sin cadena"))
        with patch.object(r,"until",wait), patch.object(r,"now",side_effect=lambda:clock[0]):
            self.assertEqual(await r.session(self.day,self.root,self.cal,paper), 2)
        folder = self.root/"vwap"/str(self.day)
        by = {s["etf"]:s for s in list(r.read_stream(folder,"sesion"))[1:]}
        self.assertEqual(by["SPY"]["senales"], 0)
        self.assertIsNone(by["IWM"]["senales"])
        self.assertEqual(len(list(r.read_stream(folder,"barras"))),84)

    def test_fifo_replay_across_missing_sessions(self):
        event_day = r.FIRST
        ar = r.Archive(self.root, event_day)
        reg = dict(etf="SPY", E="2026-12-21T10:30:00-05:00", id="synthetic-event",
                   tipo="VWAP", d=1, franja=10, cubeta="media")
        ar.put("avisos", E=reg["E"], etf="SPY", rol="evento", registro=reg, event_id=reg["id"])
        next_ar = r.Archive(self.root, self.day)
        qs = r.queues(self.cal,self.day,next_ar)
        ctrl = dict(reg, E=self.e.isoformat(), tipo="CONTROL", id="synthetic-control")
        self.assertEqual(qs["SPY"].registrar(ctrl), reg["id"])
        self.assertEqual(qs["SPY"].registrar(ctrl), reg["id"])
        self.assertIsNone(qs["SPY"].registrar(dict(ctrl, id="other-control")))
        later = date(2026,12,31)
        later_ar = r.Archive(self.root,later)
        r.queues(self.cal,later,later_ar)
        expired, = r.read_stream(later_ar.folder,"controles_vencidos")
        self.assertEqual(expired["event_id"],reg["id"])

    async def test_paper_connection_invariants(self):
        p = api.Paper()
        p.ib = Mock()
        p.ib.managedAccounts.return_value = ["U123"]
        p.ib.connectAsync = AsyncMock()
        with self.assertRaisesRegex(ValueError,"PAPER"):
            await p.connect()
        p.ib.connectAsync.assert_awaited_once_with("127.0.0.1",4002,clientId=28372,
                                                   readonly=True,timeout=8)

    def test_preflight_sunday_and_planned_session_are_inert(self):
        root = self.root/"untouched"
        with patch.object(r,"Paper",side_effect=AssertionError):
            for args in (["--session","2026-12-20"], ["--session","2026-12-24","--preflight"]):
                self.assertEqual(r.main(["--private-dir",str(root),*args]),0)
        self.assertFalse(root.exists())


if __name__ == "__main__":
    main()
