#!/usr/bin/env python3
"""
TASA DE CUENTAS CONTRA DISTANCIA A LA FUENTE (F-18, INTECNUS) — tasa_distancia_intecnus.py — v0.6 (2026-11-20)

Busca los .trc en la carpeta dada y sus subcarpetas y los agrupa por la distancia del título
(…_Y<d>…, en cm: C102_X0_Y2000007.trc → 20 cm). Tasa de cuentas de cada archivo = tasa de disparo
(triggers / tiempo entre el primero y el último). Tasa de cada distancia: MISMOS números que
exploratorio_intecnus.py: media de los archivos, sin los que están a más de 5σ de Poisson de la mediana
(fuente retirada mientras se adquiría); dispersión = desviación estándar entre archivos.
Incertidumbre de la tasa media (la que usa el ajuste) = dispersión / √n.
Ajustes: tasa = A / d² (para comparar) y tasa = A / (d + d0)²; d0 es el corrimiento entre la distancia medida d
y la distancia efectiva.

Uso: python tasa_distancia_intecnus.py [carpeta] [carpeta de salida]
     Sin argumentos busca desde la carpeta del script. Necesita exploratorio_intecnus.py y estilo_pi.py
     en la misma carpeta que este script.
"""
import os
import re
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import curve_fit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "figuras"))
import estilo_pi as E  # noqa: E402
from exploratorio_intecnus import ArchivoIncompleto, leer_trc, titulo  # noqa: E402


def inv2(d, a):
    return a / d ** 2


def modelo(d, a, d0):
    return a / (d + d0) ** 2


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    carpeta = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    salida = sys.argv[2] if len(sys.argv) > 2 else carpeta

    tasas = defaultdict(list)
    for raiz, _, fs in os.walk(carpeta):
        for f in sorted(fs):
            m = re.search(r"Y(\d+(?:p\d+)?)", titulo(f)) if f.lower().endswith(".trc") else None
            if m:
                try:
                    tt = leer_trc(os.path.join(raiz, f))[2]
                except ArchivoIncompleto as ex:
                    print(f"⚠ se omite {f}: {ex}")
                    continue
                tasas[float(m.group(1).replace("p", "."))].append(((len(tt) - 1) / tt[-1], len(tt)))

    D = np.array(sorted(tasas))
    R, DISP, S, N = [], [], [], []
    for d in D:
        r, n = np.array(tasas[d]).T
        dentro = np.abs(r - np.median(r)) <= 5 * r / np.sqrt(n - 1)
        R.append(r[dentro].mean())
        DISP.append(r[dentro].std(ddof=1))
        N.append(dentro.sum())
        S.append(DISP[-1] / np.sqrt(N[-1]))
    R, DISP, S = map(np.array, (R, DISP, S))
    p1, c1 = curve_fit(inv2, D, R, p0=[R[0] * D[0] ** 2], sigma=S, absolute_sigma=True)
    p, c = curve_fit(modelo, D, R, p0=[R[0] * D[0] ** 2, 0.0], sigma=S, absolute_sigma=True)
    for d, r, disp, s, n in zip(D, R, DISP, S, N):
        print(f"{d:g} cm: media {r:.0f} /s, dispersión {disp:.0f} /s, {n} archivos → tasa media {r:.0f} ± {s:.0f} /s "
              f"| A/d²: {inv2(d, *p1):.0f} /s | A/(d + d0)²: {modelo(d, *p):.0f} /s")
    print(f"Ajuste A/d²: A = {p1[0]:.4g} ± {np.sqrt(c1[0, 0]):.2g} cm²/s; "
          f"χ² = {np.sum(((R - inv2(D, *p1)) / S) ** 2):.1f} con {len(D) - 1} g.l.")
    print(f"Ajuste A/(d + d0)²: A = {p[0]:.4g} ± {np.sqrt(c[0, 0]):.2g} cm²/s, d0 = {p[1]:.2f} ± {np.sqrt(c[1, 1]):.2f} cm; "
          f"χ² = {np.sum(((R - modelo(D, *p)) / S) ** 2):.1f} con {len(D) - 2} g.l.")

    E.aplicar("tesis")
    fig, ax = E.figura("media_tesis", alto=0.8)
    x = np.linspace(D.min() * 0.85, D.max() * 1.1, 200)
    ax.errorbar(D, R, S, fmt="o", color=E.C[0], label="medido", zorder=3)
    ax.plot(x, inv2(x, *p1), **E.MODELO, label=r"ajuste $A/d^2$")
    ax.plot(x, modelo(x, *p), color=E.C[2], lw=1.0, label=rf"ajuste $A/(d+d_0)^2$, $d_0$ = {p[1]:.2f} cm")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Distancia fuente–placa $d$ (cm)")
    ax.set_ylabel("Tasa de cuentas (1/s)")
    ax.legend(loc="lower left")
    E.guardar(fig, "tasa_distancia", salida, script=__file__, datos=[f"Y{d:g}" for d in D])


if __name__ == "__main__":
    main()
