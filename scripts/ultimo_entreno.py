"""Genera ultimo.json (resumen + recorrido) a partir del FIT de una actividad de COROS.

Uso: python3 -I scripts/ultimo_entreno.py ACTIVIDAD.fit "Nombre" > ultimo.json
Necesita: pip install garmin-fit-sdk
Por privacidad recorta el primer y el último kilómetro del recorrido (la web es pública).
"""
import json, sys, datetime
from garmin_fit_sdk import Decoder, Stream

RECORTE_M = 1000      # metros que se ocultan al principio y al final
MAX_PUNTOS = 400
SC = 180 / 2**31      # semicírculos -> grados

fit, nombre = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
mesgs, errs = Decoder(Stream.from_file(fit)).read()
if errs:
    sys.exit(f"Error leyendo el FIT: {errs}")
s = mesgs["session_mesgs"][0]
recs = mesgs.get("record_mesgs", [])

pts = [(r["position_lat"] * SC, r["position_long"] * SC, r.get("distance") or 0)
       for r in recs if r.get("position_lat") is not None and r.get("position_long") is not None]
total = s.get("total_distance") or (pts[-1][2] if pts else 0)
pts = [p for p in pts if RECORTE_M <= p[2] <= total - RECORTE_M]
paso = max(1, len(pts) // MAX_PUNTOS)
track = [[round(a, 5), round(b, 5)] for a, b, _ in pts[::paso]]

alts = [r.get("enhanced_altitude", r.get("altitude")) for r in recs]
alts = [a for a in alts if a is not None]
perfil = [round(a) for a in alts[::max(1, len(alts) // 200)]]

def g(k, nd=0):
    v = s.get(k)
    return None if v is None else round(v, nd) if nd else round(v)

inicio = s["start_time"].astimezone(datetime.timezone(datetime.timedelta(hours=1)))
out = {
    "nombre": nombre,
    "deporte": s.get("sport"),
    "fecha": inicio.strftime("%Y-%m-%d"),
    "hora": inicio.strftime("%H:%M"),
    "duracion_s": g("total_timer_time"),
    "distancia_km": round((s.get("total_distance") or 0) / 1000, 1),
    "desnivel_m": g("total_ascent"),
    "vel_media_kmh": round((s.get("enhanced_avg_speed") or s.get("avg_speed") or 0) * 3.6, 1),
    "potencia_media": g("avg_power"),
    "potencia_normalizada": g("normalized_power"),
    "potencia_max": g("max_power"),
    "fc_media": g("avg_heart_rate"),
    "fc_max": g("max_heart_rate"),
    "cadencia_media": g("avg_cadence"),
    "calorias": g("total_calories"),
    "track": track,
    "perfil": perfil,
}
json.dump(out, sys.stdout, ensure_ascii=False)
