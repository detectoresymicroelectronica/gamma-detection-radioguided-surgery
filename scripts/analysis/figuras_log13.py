#!/usr/bin/env python3
"""
FIGURAS DEL LOG 13 (27/10/2026) — caracterización en lazo abierto de la planta térmica de BETA
v1.0 (11/11/2026), con estilo_pi.py v1.0 (GUIA_Estilo_Graficos.md), contexto "tesis".

Uso: python figuras_log13.py <carpeta con los CSV del 27/10> <carpeta de salida>
     Necesita estilo_pi.py en la misma carpeta que este script.
     Lee las columnas t_pc_s y temp_C de los CSV de logger_temperatura.py:
       BETA_prueba_*.csv         escalón de enfriamiento 0 → 1 A
       BETA_escalera_*.csv       escalones de enfriamiento 0 → 0.25 → 0.5 A
       BETA_calentamiento_*.csv  escalón de calentamiento 0 → 0.25 A

Genera (PDF vectorial + PNG 300 dpi):
  13_fig3_escalones  respuesta a los escalones con el ajuste de primer orden con tiempo muerto
  13_fig4_ganancia   cambio de temperatura en régimen contra la corriente
"""
import glob
import os
import sys

import numpy as np
from scipy.optimize import curve_fit

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estilo_pi as E  # noqa: E402

DATOS, SALIDA = sys.argv[1], sys.argv[2]

# Tiempos de los cambios de corriente (anotados en la consola del logger, LOG 13 §4)
ESCALONES = {
    "prueba":        [(112.7, 1074.6, 1.00)],                      # (t_on, t_fin, corriente)
    "escalera":      [(40.8, 987.2, 0.25), (987.2, 1693.5, 0.50)],
    "calentamiento": [(84.3, 828.7, 0.25)],
}
APAGADO = {"prueba": 1074.6, "escalera": 1693.5, "calentamiento": 828.7}


def leer(etiqueta):
    f = sorted(glob.glob(os.path.join(DATOS, f"BETA_{etiqueta}_*.csv")))[0]
    filas = [l.strip().split(",") for l in open(f, encoding="utf-8") if l.strip() and not l.startswith("#")]
    cab, filas = filas[0], filas[1:]
    d = np.array([[float(x) for x in r] for r in filas if len(r) == len(cab)])
    return d[:, cab.index("t_pc_s")], d[:, cab.index("temp_C")], os.path.basename(f)


def ajustar(t, T, t_on, t_fin):
    """Primer orden con tiempo muerto: T0 = promedio de los 10 s previos al cambio."""
    T0 = T[(t >= t_on - 10) & (t < t_on)].mean()
    m = (t >= t_on) & (t <= t_fin)

    def modelo(tt, dT, tau, L):
        return T0 + dT * (1 - np.exp(-np.clip(tt - t_on - L, 0, None) / tau))

    p, c = curve_fit(modelo, t[m], T[m], p0=[T[m][-20:].mean() - T0, 140, 5],
                     bounds=([-50, 10, 0], [50, 2000, 60]))
    return T0, p, np.sqrt(np.diag(c)), modelo


E.aplicar("tesis")
fig, axes = E.figura("tesis", alto=1.0, filas=3)
archivos, resultados = [], {}
for ax, (etiqueta, titulo) in zip(axes, [("prueba", "Enfriamiento, 0 → 1 A"),
                                         ("escalera", "Enfriamiento, 0 → 0.25 → 0.5 A"),
                                         ("calentamiento", "Calentamiento (polaridad invertida), 0 → 0.25 A")]):
    t, T, f = leer(etiqueta)
    archivos.append(f)
    marcas = []
    ax.plot(t, T, color=E.C[0], label="medido (DS18B20)")
    for i, (t_on, t_fin, I) in enumerate(ESCALONES[etiqueta]):
        T0, p, e, modelo = ajustar(t, T, t_on, t_fin)
        resultados[(etiqueta, I)] = (T0, p, e)
        tt = np.linspace(t_on, t_fin, 600)
        ax.plot(tt, modelo(tt, *p), **E.MODELO, label="primer orden con tiempo muerto" if i == 0 else None)
        marcas.append((t_on, f"{I:g} A"))
        print(f"{etiqueta:14s} {I:.2f} A: T0 = {T0:.2f} °C, ΔT = {p[0]:+.2f} ± {e[0]:.2f} °C, "
              f"τ = {p[1]:.0f} ± {e[1]:.0f} s, L = {p[2]:.1f} ± {e[2]:.1f} s")
    marcas.append((APAGADO[etiqueta], "0 A"))
    y0, y1 = ax.get_ylim()
    for tm, texto in marcas:                       # cambio de corriente; rótulo del lado libre de la curva
        ax.axvline(tm, **E.CERO)
        arriba = np.interp(tm, t, T) < (y0 + y1) / 2
        ax.annotate(texto, (tm, 0.97 if arriba else 0.03), xycoords=("data", "axes fraction"),
                    xytext=(3, 0), textcoords="offset points", va="top" if arriba else "bottom")
    ax.set_title(titulo, loc="right")
    ax.set_ylabel("Temperatura $T$ (°C)")
axes[0].legend(loc="center", bbox_to_anchor=(0.55, 0.6))
axes[-1].set_xlabel("Tiempo $t$ (s)")
E.paneles(axes)
E.guardar(fig, "13_fig3_escalones", SALIDA, script=__file__, datos=archivos)

# ---------------------------------------------------------------------------
# Ganancia: ΔT en régimen contra la corriente
# ---------------------------------------------------------------------------
dT1 = -resultados[("prueba", 1.00)][1][0]
dT025 = -resultados[("escalera", 0.25)][1][0]
T0_esc = resultados[("escalera", 0.25)][0]
T05 = resultados[("escalera", 0.50)]
dT05 = T0_esc - (T05[0] + T05[1][0])               # ΔT acumulado a 0.5 A desde el ambiente
dTcal = resultados[("calentamiento", 0.25)][1][0]

# Modelo ΔT = a·I − b·I² (Peltier − Joule) por los puntos de 0.25 A y 1 A
A = np.array([[0.25, -0.25**2], [1.0, -1.0]])
a, b = np.linalg.solve(A, [dT025, dT1])
print(f"ΔT = {a:.2f}·I − {b:.2f}·I²; predice {a*0.5 - b*0.25:.2f} °C a 0.5 A (medido {dT05:.2f} °C)")
print(f"Calentamiento a 0.25 A: {dTcal:.2f} °C ({dTcal/dT025 - 1:+.0%} respecto del enfriamiento)")

fig, ax = E.figura("media_tesis", alto=0.85)
I = np.linspace(0, 1.1, 200)
ax.plot(I, a * I - b * I**2, **E.MODELO, label=rf"$\Delta T = {a:.1f}\,I - {b:.1f}\,I^2$")
ax.plot([0.25, 0.5, 1.0], [dT025, dT05, dT1], "o", color=E.C[0], label="enfriamiento")
ax.plot([0.25], [dTcal], "s", color=E.C[2], label="calentamiento")
ax.set_xlabel("Corriente $I$ (A)")
ax.set_ylabel(r"$|\Delta T|$ en régimen (°C)")
ax.set_xlim(0, 1.1)
ax.set_ylim(0, 20)
ax.legend(loc="upper left")
E.guardar(fig, "13_fig4_ganancia", SALIDA, script=__file__, datos=archivos)
