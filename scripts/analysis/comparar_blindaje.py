#!/usr/bin/env python3
"""
COMPARACIÓN CON Y SIN BLINDAJE DE TUNGSTENO — comparar_blindaje.py — v0.1 (2026-11-21)

Compara los espectros en energía de dos mediciones del mismo punto (p. ej. GSO3 y GSO3W en X0_Y5):
  - Cada medición se analiza con la misma función que exploratorio_intecnus.py (eventos limpios).
  - Energía: calibración de un punto con el fotopico propio de cada medición (= 511 keV), lineal por cero.
  - Normalización por cantidad de mediciones: cuentas / número de archivos .trc (cada archivo = 1000 disparos).
  - Diferencia (con W − sin W) por intervalo, con su incertidumbre de Poisson, y significancia z = dif / σ.
    Se informan, sin elegir de antemano dónde mirar, las zonas con ≥ 2 intervalos seguidos con |z| > 3.
  - Pico de baja energía: ajuste gaussiano de la diferencia entre E_MIN_AJUSTE y E_MAX_AJUSTE; se compara con
    los rayos X K del tungsteno (Kα 58.0/59.3 keV, Kβ 67.2 keV) y con el ancho esperado si la resolución
    escala como 1/√E (σ_E ∝ √E) desde el fotopico (supuesto).

Uso: python comparar_blindaje.py <carpeta sin W> <carpeta con W> [carpeta de salida]
     Necesita exploratorio_intecnus.py (v0.6 o posterior) y estilo_pi.py en la misma carpeta que este script.
"""
import os
import sys

import numpy as np
from scipy.optimize import curve_fit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "figuras"))
import estilo_pi as E  # noqa: E402
import exploratorio_intecnus as X  # noqa: E402

ANCHO_KEV = 5.0
E_MAX = 700.0
Z_UMBRAL = 3.0
E_MIN_AJUSTE, E_MAX_AJUSTE = 35.0, 110.0          # keV, ventana del ajuste del pico de baja energía
W_KA, W_KB = 59.3, 67.2                           # keV (Kα1, Kβ1 del tungsteno)


def cargar(carpeta):
    q, nseg, nfuera, tasas, archivos = [], 0, 0, [], []
    for f in sorted(x for x in os.listdir(carpeta) if x.lower().endswith(".trc")):
        try:
            r = X.analizar(os.path.join(carpeta, f))
        except X.ArchivoIncompleto as ex:
            print(f"  ⚠ se omite {f}: {ex}")
            continue
        q.append(r["q"][r["limpio"]])
        nseg += r["nseg"]
        nfuera += int((~r["limpio"]).sum())
        tasas.append(r["tasa"])
        archivos.append(f)
    q = np.concatenate(q)
    _, mu, s, _ = X.fotopico(q)
    en = 511.0 * q / mu
    return {"E": en, "n_arch": len(archivos), "nseg": nseg, "apilados": nfuera, "tasa": np.median(tasas),
            "mu": mu, "fwhm": 235.5 * s / mu, "umbral": np.percentile(en, 0.5), "archivos": archivos,
            "titulo": X.titulo(archivos[0])}


def gauss(x, a, m, s):
    return a * np.exp(-0.5 * ((x - m) / s) ** 2)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sin, con = cargar(sys.argv[1]), cargar(sys.argv[2])
    salida = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(sys.argv[2]))
    for nom, m in (("Sin W", sin), ("Con W", con)):
        print(f"{nom} ({m['titulo']}): {m['n_arch']} mediciones, {m['nseg']} disparos, tasa mediana {m['tasa']:.0f} /s, "
              f"apilados/descartados {100 * m['apilados'] / m['nseg']:.2f} %, fotopico {m['mu']:.2f} V·ns, "
              f"FWHM {m['fwhm']:.1f} %, umbral efectivo ≈ {m['umbral']:.0f} keV (percentil 0.5)")

    e = np.arange(0, E_MAX + ANCHO_KEV, ANCHO_KEV)
    c = 0.5 * (e[1:] + e[:-1])
    h0, h1 = np.histogram(sin["E"], e)[0], np.histogram(con["E"], e)[0]
    n0, n1 = h0 / sin["n_arch"], h1 / con["n_arch"]                       # cuentas por medición
    dif = n1 - n0
    sig = np.sqrt(h1 / con["n_arch"] ** 2 + h0 / sin["n_arch"] ** 2)
    z = np.divide(dif, sig, out=np.zeros_like(dif), where=sig > 0)
    umbral = max(sin["umbral"], con["umbral"])

    print(f"\nZonas con ≥ 2 intervalos de {ANCHO_KEV:g} keV seguidos con |z| > {Z_UMBRAL:g} (con W − sin W, por medición):")
    marca = np.abs(z) > Z_UMBRAL
    i = 0
    while i < len(c):
        if marca[i]:
            j = i
            while j + 1 < len(c) and marca[j + 1] and np.sign(z[j + 1]) == np.sign(z[i]):
                j += 1
            if j > i:
                net, s_net = dif[i:j + 1].sum(), np.sqrt((sig[i:j + 1] ** 2).sum())
                ref = n0[i:j + 1].sum()
                print(f"  {e[i]:.0f}–{e[j + 1]:.0f} keV: {'exceso' if net > 0 else 'déficit'} de {abs(net):.1f} ± {s_net:.1f} "
                      f"cuentas/medición ({100 * net / ref:+.0f} % respecto de sin W)"
                      + ("  [por debajo del umbral más alto: no interpretable]" if e[j + 1] <= umbral + 10 else ""))
            i = j + 1
        else:
            i += 1

    sel = (c >= E_MIN_AJUSTE) & (c <= E_MAX_AJUSTE)
    pico = None
    try:
        p, cov = curve_fit(gauss, c[sel], dif[sel], p0=[dif[sel].max(), 55, 12], sigma=sig[sel], absolute_sigma=True)
        pico = p
        s511 = con["fwhm"] / 235.5 * 511
        s_esp = s511 * np.sqrt(p[1] / 511)
        area = p[0] * abs(p[2]) * np.sqrt(2 * np.pi) / ANCHO_KEV
        print(f"\nPico de baja energía (ajuste gaussiano de la diferencia entre {E_MIN_AJUSTE:g} y {E_MAX_AJUSTE:g} keV):")
        print(f"  centro {p[1]:.1f} ± {np.sqrt(cov[1, 1]):.1f} keV, σ {abs(p[2]):.1f} ± {np.sqrt(cov[2, 2]):.1f} keV "
              f"(FWHM {2.355 * abs(p[2]):.0f} keV); área {area:.1f} cuentas/medición")
        print(f"  referencia: W Kα {W_KA} keV, Kβ {W_KB} keV; σ esperada a {p[1]:.0f} keV si σ_E ∝ √E desde el fotopico: "
              f"{s_esp:.1f} keV")
    except RuntimeError:
        print("\nPico de baja energía: el ajuste no convergió")

    E.aplicar("tesis")
    fig, (a, b) = E.figura("tesis", alto=0.85, filas=2, sharex=True)
    a.stairs(n0, e, color=E.C[0], lw=1.0, label=f"sin W ({sin['n_arch']} mediciones)")
    a.stairs(n1, e, color=E.C[2], lw=1.0, label=f"con W ({con['n_arch']} mediciones)")
    for ax in (a, b):
        ax.axvspan(W_KA - 1.5, W_KB + 1.5, color=E.C[3], **E.REGION)
    a.axvline(W_KA, **E.LIMITE)
    a.axvline(W_KB, **E.LIMITE)
    a.text(W_KB + 4, a.get_ylim()[1] * 0.92, "rayos X K del W\n(Kα 59.3, Kβ 67.2 keV)", fontsize=7, va="top")
    a.set_ylabel(f"Cuentas por medición\npor {ANCHO_KEV:g} keV")
    a.legend(loc="upper center", bbox_to_anchor=(0.47, 1.0))
    b.fill_between(c, dif - sig, dif + sig, step="mid", color=E.C[4], alpha=0.25, lw=0, label="±1σ")
    b.stairs(dif, e, color=E.C[4], lw=1.0, label="con W − sin W")
    if pico is not None:
        xf = np.linspace(E_MIN_AJUSTE, E_MAX_AJUSTE, 200)
        b.plot(xf, gauss(xf, *pico), **E.MODELO, label=f"ajuste gaussiano: {pico[1]:.0f} keV")
    b.axhline(0, **E.CERO)
    b.axvspan(0, umbral, color=E.GRIS, **E.REGION, label="debajo del umbral")
    b.set_xlabel("Energía (keV), calibración de un punto con el fotopico propio (= 511 keV)")
    b.set_ylabel(f"Diferencia por medición\npor {ANCHO_KEV:g} keV")
    b.set_xlim(0, E_MAX)
    b.legend(loc="lower right", ncol=2)
    E.paneles([a, b])
    E.guardar(fig, f"comparacion_blindaje_{sin['titulo']}_vs_{con['titulo']}", salida, script=__file__,
              datos=sin["archivos"][:1] + con["archivos"][:1] + ["…"])


if __name__ == "__main__":
    main()
