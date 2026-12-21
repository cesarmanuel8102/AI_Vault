"""Regresiones del prerregistro. Barras sintéticas solo en memoria."""
import unittest
from datetime import date, datetime, time, timezone
from math import sqrt

from senales import Barra, Controles, ET, MIN, PASO, Punto, Secuencia, Sesion, costes_nbbo, cubeta


def sesion(dia=date(2026, 3, 9), cierre=time(16)):
    return Sesion("SPY", dia, cierre)


def alimentar(s, precio, vol=100):
    t = s.siguiente
    return s.ingerir(Barra(t, precio, precio, precio, precio, vol), observado=t+PASO)


def patron(s, r, d=1):
    while s.siguiente.time() < r:
        objetivo = datetime.combine(s.siguiente.date(), r, ET)
        distancia = (objetivo-s.siguiente)/PASO
        if distancia in (4, 3, 2):
            p = 100+d*(5-distancia)
        elif distancia == 1:
            p = s.media
        else:
            p = 100
        alimentar(s, p)
    return alimentar(s, 100+4*d)


class MotorTest(unittest.TestCase):
    def test_vwap_ponderado_y_barra_cerrada(self):
        s = sesion()
        t = s.siguiente.astimezone(timezone.utc)
        b = Barra(t, 99, 103, 97, 100, 1)
        with self.assertRaises(ValueError):
            s.ingerir(b, observado=t+PASO-MIN)
        s.ingerir(b, observado=t+PASO)
        self.assertIsNone(s.puntos[-1].z)
        alimentar(s, 104, 3)
        p = s.puntos[-1]
        self.assertEqual(p.vwap, 103)
        self.assertAlmostEqual(p.sigma, sqrt(3))
        self.assertAlmostEqual(p.z, 1/sqrt(3))

    def test_simetrias_y_rv_previa(self):
        for d in (-1, 1):
            s = sesion()
            r, = patron(s, time(11), d)
            self.assertEqual((r["tipo"], r["d"], r["franja"]), ("VWAP", d, 11))
            self.assertEqual(r["E"], "2026-03-09T11:05:00-04:00")
            from math import log
            precios = [q.barra.c for q in s.puntos[-14:-1]]
            rv = sqrt(sum(log(y/x)**2 for x,y in zip(precios, precios[1:])))
            self.assertEqual(r["rv60"], rv)
            self.assertEqual(r["cubeta"], cubeta(rv))

    def test_dst_y_ventanas(self):
        for dia, cierre, hora, tipo, offset in (
                (date(2026,3,6), time(16), time(10), "VWAP", "-05:00"),
                (date(2026,3,9), time(16), time(14,50), "VWAP", "-04:00"),
                (date(2026,10,30), time(16), time(14,55), "suppressed_late", "-04:00"),
                (date(2026,11,27), time(13), time(11,50), "VWAP", "-05:00"),
                (date(2026,11,27), time(13), time(11,55), "suppressed_late", "-05:00")):
            s = sesion(dia, cierre)
            r, = patron(s, hora)
            self.assertEqual(r["tipo"], tipo)
            self.assertTrue(r["E"].endswith(offset))

    def test_repetidas_en_ambas_direcciones(self):
        for retraso, num, esperado in ((60,1,"suppressed_repeat"), (65,1,"VWAP"),
                                        (70,2,"suppressed_repeat")):
            s = sesion()
            e = s.siguiente.replace(hour=13, minute=5)
            s.eventos = [e-(retraso+65*(num-i-1))*MIN for i in range(num)]
            self.assertEqual(patron(s, time(13), -1)[0]["tipo"], esperado)

    def test_fallos_irreversibles_por_sesion(self):
        t = sesion().siguiente
        casos = [(Barra(t+PASO,1,1,1,1,2), "barra_ausente"),
                 (Barra(t,1,1,1,1,0), "volumen_no_positivo"),
                 (Barra(t,1,1,1,2,1), "ohlc_incoherente"),
                 (Barra(t,1,1,1,float("nan"),1), "dato_no_finito")]
        for barra, motivo in casos:
            s = sesion()
            self.assertEqual(s.ingerir(barra, observado=t+2*PASO), [])
            self.assertEqual(s.error[1], motivo)
            self.assertEqual(alimentar(s, 1), [])
            self.assertFalse(s.puntos)
        s = sesion()
        alimentar(s, 1)
        self.assertEqual(s.finalizar(), ((t+PASO).isoformat(), "barra_ausente"))

    def test_volumen_y_expiraciones(self):
        def punto(z, precio, vol=100):
            return Punto(Barra(sesion().siguiente,precio,precio,precio,precio,vol),
                         precio-z, 1., z)
        for modo in ("expiracion_tendencia","expiracion_retroceso","invalidacion"):
            m = Secuencia(1)
            ps = []
            def avanzar(z, precio, vol=100):
                ps.append(punto(z, precio, vol))
                return m.avanzar(ps)
            for p in (101,102,103):
                avanzar(1, p)
            self.assertEqual(m.estado, "ESTABLECIDA")
            if modo == "expiracion_tendencia":
                for _ in range(6):
                    cambio = avanzar(1, 103)
            elif modo == "invalidacion":
                cambio = avanzar(-.51, 100)
            else:
                avanzar(.25, 101)
                self.assertEqual(m.estado, "RETROCESO")
                for _ in range(3):
                    cambio = avanzar(.5, 104, 1)
            self.assertEqual(cambio, modo)
            avanzar(1, 105)
            avanzar(1, 106)
            self.assertEqual(m.estado, "IDLE")
            avanzar(1, 107)
            self.assertEqual(m.estado, "ESTABLECIDA")

    def test_ultima_barra_de_cada_plazo(self):
        m = Secuencia(1)
        puntos = []
        def avanzar(z, c, vol=100):
            b = Barra(sesion().siguiente,c,c,c,c,vol)
            puntos.append(Punto(b, c-z, 1., z))
            return m.avanzar(puntos)
        for c in (101,102,103):
            avanzar(1., c)
        for _ in range(5):
            avanzar(1.,103)
        avanzar(-.5,101)
        self.assertEqual(m.estado, "RETROCESO")
        avanzar(.5,101)  # Sin ruptura estricta.
        avanzar(.5,104,99)  # Volumen inferior a la mediana previa.
        self.assertEqual(avanzar(.5,104,100), "recuperacion")

    def test_candidatos_y_cubetas(self):
        s = sesion()
        candidatos = []
        for i in range(50):
            candidatos.extend(alimentar(s, 100+i))
        horas = [datetime.fromisoformat(r["E"]) for r in candidatos]
        self.assertGreaterEqual(len(horas), 3)
        self.assertIsNone(candidatos[0]["rv60"])
        self.assertTrue(all(b-a == 60*MIN for a,b in zip(horas,horas[1:])))
        self.assertEqual([cubeta(x) for x in (.00249,.0025,.0045,.00451)],
                         ["baja","media","media","alta"])

    def test_asignacion_fifo_y_quinta_sesion(self):
        cola = Controles("SPY")
        def reg(tipo, nombre, **kwargs):
            r = dict(id=nombre, tipo=tipo, etf="SPY", d=1, franja=11, cubeta="media",
                     E=datetime.combine(cola.dia,time(11,5),ET).isoformat())
            return dict(r, **kwargs)
        for n in range(1,4):
            cola.abrir(date(2026,6,n))
            cola.registrar(reg("VWAP",str(n)))
        for n in (4,5,8):
            cola.abrir(date(2026,6,n))
        for campo in (dict(d=-1),dict(franja=12),dict(cubeta=None)):
            self.assertIsNone(cola.registrar(reg("CONTROL","otro",**campo)))
        self.assertEqual(cola.registrar(reg("CONTROL","C")), "1")
        self.assertEqual(cola.registrar(reg("CONTROL","C")), "1")
        self.assertEqual(cola.abrir(date(2026,6,9)), [])
        self.assertEqual(cola.abrir(date(2026,6,10)), ["2"])

    def test_atribucion_x2(self):
        uno,dos = costes_nbbo([(99,101)], [(102,104)], 10, 1, bil=.01)
        self.assertEqual((uno["pnl_mid"],uno["spread"],uno["comisiones"]), (30,20,2))
        self.assertAlmostEqual(dos["neto"], 30-40-4+.01)
        uno,dos = costes_nbbo([(1.18,1.22),(.42,.46)], [(1.55,1.59),(.55,.59)],
                              2, 1, vertical=True, bil=0)
        self.assertAlmostEqual(uno["neto"], 26.8)
        self.assertAlmostEqual(dos["spread"], 2*uno["spread"])
        self.assertEqual(dos["cantidad"], uno["cantidad"])


if __name__ == "__main__":
    unittest.main()
