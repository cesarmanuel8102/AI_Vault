"""Aprendiz pareado ELON: decide tomar/saltar antes de conocer el resultado.

Política base idéntica en ambos brazos (ELON ORB10 SPCX congelada).
El brazo que aprende solo puede saltar una señal; nunca cambia dirección,
entrada, TP, SL ni tamaño. Actualiza únicamente con sesiones prospectivas
ya selladas anteriores a la señal actual.
"""
from statistics import median

MIN_OBS_CELDA = 10
PRIOR_R_X2 = 0.028       # esperanza x2 histórica declarada, no reestimada
PRIOR_PESO = 10.0        # pseudo-observaciones del prior


def celda(lado, rango_pct, rangos_previos):
    """Dirección x tamaño de rango frente a la mediana prospectiva previa."""
    if lado not in ("long", "short"):
        raise ValueError(f"lado inválido: {lado}")
    if len(rangos_previos) < MIN_OBS_CELDA:
        return f"{lado}|sin_clasificar"
    return f"{lado}|{'grande' if rango_pct >= median(rangos_previos) else 'pequeno'}"


def decision(lado, rango_pct, historial):
    """historial: sesiones selladas previas con lado, rango_pct y pnl_R_x2.

    Devuelve (tomar, detalle). Sin 10 observaciones en la celda toma, igual
    que el brazo congelado: la exploración es la propia política base.
    Con >=10, toma solo si la media posterior encogida de R x2 es > 0.
    """
    rangos = [h["rango_pct"] for h in historial]
    c = celda(lado, rango_pct, rangos)
    obs = []
    for i, h in enumerate(historial):
        if celda(h["lado"], h["rango_pct"], rangos[:i]) == c:
            obs.append(h["pnl_R_x2"])
    n = len(obs)
    media_post = (PRIOR_PESO * PRIOR_R_X2 + sum(obs)) / (PRIOR_PESO + n)
    tomar = n < MIN_OBS_CELDA or media_post > 0
    return tomar, {"celda": c, "n_celda": n, "media_post_R_x2": media_post,
                   "motivo": "exploracion" if n < MIN_OBS_CELDA else
                             ("posterior_positiva" if tomar else "posterior_no_positiva")}


def puntuar_senal(tomar_aprendiz, pnl_R_x2, pnl_usd_x2):
    """Diferencia pareada por oportunidad; saltar vale cero, nunca se omite."""
    aprendiz_R = pnl_R_x2 if tomar_aprendiz else 0.0
    aprendiz_usd = pnl_usd_x2 if tomar_aprendiz else 0.0
    return {"congelado_R_x2": pnl_R_x2, "aprendiz_R_x2": aprendiz_R,
            "diferencia_R_x2": aprendiz_R - pnl_R_x2,
            "congelado_usd_x2": pnl_usd_x2, "aprendiz_usd_x2": aprendiz_usd,
            "diferencia_usd_x2": aprendiz_usd - pnl_usd_x2}
