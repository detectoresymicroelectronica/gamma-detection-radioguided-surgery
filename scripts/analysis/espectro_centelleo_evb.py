#!/usr/bin/env python3
"""
ESPECTRO DE CARGA DE EVENTOS DE CENTELLEO — EVB-TIA v0     espectro_centelleo_evb.py — v1.0 (2026-11-10)

Para cada .trc (modo SEQUENCE) de la carpeta con al menos MIN_SEGMENTOS:
  - en la consola: eventos, rechazados, fuera del rango lineal, tasa de disparo;
  - una figura <archivo>_espectro.png: espectro de carga de los eventos limpios
    (eje inferior en pC; eje superior en avalanchas = Q / Q_SPE).

Uso: python espectro_centelleo_evb.py  [carpeta]   (por defecto, la del script)
     Necesita area_pulsos_evb.py en la misma carpeta (lector .trc y R_F del nombre).

Método (mismas ideas que area_pulsos_evb.py v2.0, con ventanas para un pulso de centelleo):
  1. t_cf: cruce del 50 % de la amplitud de cada pulso.
  2. Base local: media de la señal entre t_cf + BASE_NS.
  3. Carga = Σ (v − base)·dt entre t_cf + INTEGRACION_NS, dividido R_F · f_term.
     La ventana sale de la forma promedio del LYSO con 216 Ω (10/11): el pulso
     vuelve a la base a ~400 ns del trigger (100 % del área).
  4. Evento limpio:
       · sin otro pulso antes (máximo antes − base < mediana + K·σ robusta);
       · sin un segundo pulso dentro de la ventana (flanco v(t) − v(t − 30 ns)
         después del pico < mediana + K·σ robusta);
       · dentro del rango lineal de la salida (máximo < LIMITE_LINEAL_MV);
         los que lo superan se cuentan aparte.
  5. Avalanchas = Q / Q_SPE. Q_SPE es un parámetro: el valor de la calibración
     de la sesión (anotar en el LOG cuál se usó).
"""

import os
import struct
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pulsos_EVB-TIA"))
import area_pulsos_evb as A  # noqa: E402

# ============================================================================
#  PARÁMETROS (si se cambia uno, anotarlo en el LOG). Tiempos en ns desde t_cf.
# ============================================================================
Q_SPE_FC = 481.0                 # fC, V_ov = 2,5 V nominal (LOG 18, v2.0). REVISAR por sesión
LIMITE_LINEAL_MV = 2300.0        # salida lineal hasta ~2,3 V (LOG 19)
MIN_SEGMENTOS = 50
SUAVIZADO_NS = 5.0
BUSQUEDA_PICO_TRIG_NS = (-50.0, 150.0)
BASE_NS = (-300.0, -60.0)
INTEGRACION_NS = (-40.0, 400.0)
SUBIDA_NS = 30.0
K_PRE, K_POST = 5.0, 5.0


def t_trigger(ruta):
    with open(ruta, "rb") as fh:
        d = fh.read()
    d = d[d.find(b"WAVEDESC"):]
    end = "<" if struct.unpack("<h", d[34:36])[0] == 1 else ">"
    u = lambda f, o: struct.unpack(end + f, d[o:o + struct.calcsize(end + f)])[0]
    wdl, ut, trt = u("l", 36), u("l", 40), u("l", 48)
    return np.frombuffer(d[wdl + ut:wdl + ut + trt], dtype=end + "f8").reshape(-1, 2)[:, 0] if trt > 0 else None


def analizar(ruta):
    v, t, acople = A.leer_trc(ruta)
    v, t = v * 1e3, t * 1e9
    nseg, ns = v.shape
    if nseg < MIN_SEGMENTOS:
        return None
    dt = t[1] - t[0]
    ix = lambda x: int(np.clip(np.searchsorted(t, x), 0, ns - 1))
    vs = uniform_filter1d(v, max(1, round(SUAVIZADO_NS / dt)), axis=1, mode="nearest")
    L = max(1, round(SUBIDA_NS / dt))

    j0, j1 = ix(BUSQUEDA_PICO_TRIG_NS[0]), ix(BUSQUEDA_PICO_TRIG_NS[1])
    kpk = j0 + vs[:, j0:j1].argmax(1)
    base0 = v[:, ix(-300):ix(-80)].mean(1)
    q, amp, pre, post = (np.full(nseg, np.nan) for _ in range(4))
    for i in range(nseg):
        nivel = base0[i] + 0.5 * (vs[i, kpk[i]] - base0[i])
        debajo = np.nonzero(vs[i, :kpk[i] + 1] < nivel)[0]
        if not len(debajo):
            continue
        tc = t[debajo[-1]]
        if tc + BASE_NS[0] < t[0] or tc + INTEGRACION_NS[1] > t[-1]:
            continue
        b = v[i, ix(tc + BASE_NS[0]):ix(tc + BASE_NS[1])].mean()
        a, z = ix(tc + INTEGRACION_NS[0]), ix(tc + INTEGRACION_NS[1])
        amp[i] = v[i, a:z].max() - b
        q[i] = (v[i, a:z] - b).sum() * dt
        pre[i] = vs[i, ix(tc + BASE_NS[0]):ix(tc + INTEGRACION_NS[0])].max() - b
        desde = max(kpk[i] + L + round(5 / dt), a + L)
        post[i] = (vs[i, desde:z] - vs[i, desde - L:z - L]).max() if z > desde else -np.inf

    ok = np.isfinite(q)
    sin_pre = ok & (pre < A.cota(pre[ok], K_PRE))
    sin_post = sin_pre & (post < A.cota(post[sin_pre], K_POST))
    fuera = sin_post & (amp >= LIMITE_LINEAL_MV)
    limpio = sin_post & ~fuera

    rin = A.R_ENTRADA.get(acople, 1e6)
    zt = A.R11 * rin / (A.R11 + rin)
    k_pC = 1.0 / (A.r_f_del_nombre(ruta) * zt / (A.R10 + zt))      # mV·ns / Ω = pC
    tt = t_trigger(ruta)
    tasa = (len(tt) - 1) / (tt[-1] - tt[0]) if tt is not None and len(tt) > 1 else np.nan
    return {"nseg": nseg, "Q": q[limpio] * k_pC, "n_pre": int((ok & ~sin_pre).sum()),
            "n_post": int((sin_pre & ~sin_post).sum()), "n_fuera": int(fuera.sum()), "tasa": tasa,
            "rf": A.r_f_del_nombre(ruta)}


def figura(ruta, r, salida):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    Q = r["Q"]
    e = np.linspace(0, np.percentile(Q, 99.9) * 1.05, 100)
    ax.hist(Q, bins=e, color="#2a78d6")
    ax.set_xlabel("carga [pC]")
    ax.set_ylabel("eventos")
    top = ax.secondary_xaxis("top", functions=(lambda x: x * 1e3 / Q_SPE_FC, lambda n: n * Q_SPE_FC / 1e3))
    top.set_xlabel(f"avalanchas  (Q / Q_SPE, Q_SPE = {Q_SPE_FC:.0f} fC)", fontsize=9)
    ax.set_title(f"{os.path.basename(ruta)}   R_F = {r['rf']:.0f} Ω   {len(Q)} eventos limpios; "
                 f"{r['n_fuera']} fuera del rango lineal", fontsize=9)
    ax.grid(color="#e4e3df", lw=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(salida, os.path.splitext(os.path.basename(ruta))[0] + "_espectro.png"), dpi=150)
    plt.close(fig)


def main():
    carpeta = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    salida = sys.argv[2] if len(sys.argv) > 2 else carpeta
    for f in sorted(x for x in os.listdir(carpeta) if x.lower().endswith(".trc")):
        r = analizar(os.path.join(carpeta, f))
        if r is None:
            continue
        figura(os.path.join(carpeta, f), r, salida)
        Q = r["Q"]
        print(f"{f}: {len(Q)}/{r['nseg']} limpios (pulso previo {r['n_pre']}, segundo pulso {r['n_post']}, "
              f"fuera del rango lineal {r['n_fuera']}) | tasa de disparo {r['tasa']:.1f}/s | "
              f"Q mediana {np.median(Q):.0f} pC, percentil 99,5 {np.percentile(Q, 99.5):.0f} pC "
              f"(= {np.percentile(Q, 99.5) * 1e3 / Q_SPE_FC:.0f} avalanchas)")


if __name__ == "__main__":
    main()
