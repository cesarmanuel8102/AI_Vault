from aprendiz_elon import decision, puntuar_senal


def hist(n, pnl, lado="long", rango=1.0):
    return [{"lado": lado, "rango_pct": rango, "pnl_R_x2": pnl} for _ in range(n)]


# Sin historia: idéntico al congelado (exploración).
assert decision("long", 1.0, [])[0] is True
# Celda con pérdidas repetidas: aprende a saltar solo tras el mínimo.
tomar, d = decision("long", 1.0, hist(25, -0.4))
assert tomar is False and d["n_celda"] >= 10, d
# Celda ganadora: sigue tomando.
assert decision("short", 2.0, hist(25, 0.2, "short", 2.0))[0] is True
# Saltar una perdedora suma la diferencia pareada completa; saltar una
# ganadora la resta. Ninguna oportunidad sale del denominador.
assert puntuar_senal(False, -0.4, -50)["diferencia_usd_x2"] == 50
assert puntuar_senal(False, 0.2, 50)["diferencia_usd_x2"] == -50
assert puntuar_senal(True, 0.2, 50)["diferencia_usd_x2"] == 0
print("OK 6/6")
