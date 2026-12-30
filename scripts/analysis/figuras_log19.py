#!/usr/bin/env python3
"""
FIGURAS DEL LOG 19 (10/11/2026) — validación de la EVB-TIA v0 con eventos de centelleo (LYSO, Lu-176)
v2.0 (10/11/2026): regeneradas con estilo_pi.py v1.0 (GUIA_Estilo_Graficos.md), contexto "tesis".

Uso: python figuras_log19.py <carpeta con los .trc del 10/11> <carpeta de salida>
     Necesita area_pulsos_evb.py (v2.0) y estilo_pi.py en la misma carpeta que este script.

Genera (PDF vectorial + PNG 300 dpi):
  19_fig1_SPE_referencia     RQ2: SPE sin cristal (amplitud y pulso promedio de 1 PE)
  19_fig2_estabilidad        C4: pulsos de centelleo con 216 Ω y cola del pulso promedio
  19_fig3_rango_dinamico     C1: saturación con 2.2 kΩ y amplitudes con 216 Ω
  19_fig4_linealidad         Amplitud contra carga (216 Ω)
  19_fig5_espectro_carga     RQ3/RQ4: espectro de carga del Lu-176 y fotopico predicho
  19_fig6_forma_modelo       Forma del pulso contra el modelo del LOG 9
  19_fig7_ruido_carga        Ruido en carga contra el ancho estadístico del fotopico
"""
import os
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analisis", "pulsos_EVB-TIA"))
import area_pulsos_evb as A  # noqa: E402
import estilo_pi as E  # noqa: E402

# ---------------------------------------------------------------------------
# Parámetros (los mismos del LOG 19)
# ---------------------------------------------------------------------------
Q_SPE_FC = 481.0                  # fC, LOG 18 (calibración provisoria, LOG 19 §3.2)
MU1_LOG18 = 22.2 * 481 / 924      # mV: amplitud de 1 PE esperada a 2.5 V nominal con 2.2 kΩ
LIM_LINEAL, SATURACION, C1 = 2300.0, 2585.0, 2200.0   # mV
LOG9_10, LOG9_1 = 255.0, 365.0    # ns: duración del pulso de LYSO al 10 % y al 1 % (LOG 9)
F_TERM = 10e3 * 1e6 / (10e3 + 1e6) / (50 + 10e3 * 1e6 / (10e3 + 1e6))
F216 = ["C1Vov2p5_RF216_LYSO00000.trc", "C1Vov2p5_RF216_LYSO_00000.trc"]
F_SAT = "C1Vov2p5_RF2200_gamma_saturando00000.trc"
F_025 = "C1Vov0p25_RF2200_LYSO00000.trc"
F_SPE = "C1Vov2p5_RF2200_00000.trc"
F_CUAD = ["C1Vov2p5_RF216_LYSO_trigg2p400001.trc", "C1Vov2p5_RF216_LYSO_trigg2p400002.trc"]

RF = r"$R_\mathrm{F}$"
DOS = dict(alto=0.40, columnas=2)          # dos paneles al ancho de la tesis


def guardar(fig, nombre, datos):
    E.guardar(fig, nombre, SALIDA, script=__file__, datos=datos)


def leer(f):
    v, t, _ = A.leer_trc(os.path.join(DATOS, f))
    return v * 1e3, t * 1e9


def eventos(f, rf):
    """Base local, amplitud (mV), carga (pC) y t_cf de cada segmento (ventanas del LOG 19)."""
    v, t = leer(f)
    dt = t[1] - t[0]
    vs = uniform_filter1d(v, 25, axis=1)
    b = v[:, (t > -300) & (t < -60)].mean(1)
    zona = (t > -60) & (t < 400)
    amp = vs[:, zona].max(1) - b
    q = (v[:, zona] - b[:, None]).sum(1) * dt / (rf * F_TERM)
    tcf = np.full(len(v), np.nan)
    for i in range(len(v)):
        k = np.nonzero(zona)[0][0] + vs[i, zona].argmax()
        deb = np.nonzero(vs[i, :k + 1] - b[i] < 0.5 * amp[i])[0]
        if len(deb):
            tcf[i] = t[deb[-1]]
    return v, t, b, amp, q, tcf


def forma_promedio(v, t, b, amp, tcf, sel, ventana=(-100, 480)):
    """Pulso promedio normalizado al pico, alineado en t_cf."""
    tr = np.arange(*ventana, t[1] - t[0])
    w = [np.interp(tr + tcf[i], t, (v[i] - b[i]) / amp[i], left=np.nan, right=np.nan)
         for i in np.nonzero(sel & np.isfinite(tcf))[0]]
    return tr, uniform_filter1d(np.nanmean(w, 0), 10)


def duracion(tr, w, nivel):
    idx = np.nonzero(w > nivel)[0]
    return tr[idx[-1]] - tr[idx[0]]


# ---------------------------------------------------------------------------
def fig1():
    r, _ = A.analizar(os.path.join(DATOS, F_SPE))
    mu1, s1, p = r["f1"]
    fig, (a1, a2) = E.figura("tesis", **DOS)
    al = r["amp_l"][np.isfinite(r["amp_l"])]
    bw = 0.5
    a1.hist(al, bins=np.arange(0, 45, bw), color=E.C[0], label=f"limpios ({r['limpios']}/{r['nseg']})")
    a1.axvline(mu1, color=E.TINTA, lw=1.0, label=f"ajuste: {mu1:.1f} mV")
    a1.axvline(MU1_LOG18, **E.LIMITE, label=f"LOG 18: {MU1_LOG18:.1f} mV")
    a1.set_xlabel("Amplitud $A$ (mV)")
    a1.set_ylabel("Eventos")
    a1.legend(loc="upper right")
    a2.plot(r["tr"], r["forma"], color=E.C[0], label=f"promedio de {r['res'][2]} eventos de 1 PE")
    a2.axhline(0, **E.CERO)
    a2.set_xlabel(r"Tiempo desde $t_\mathrm{cf}$, $t$ (ns)")
    a2.set_ylabel("Tensión $v$ (mV)")
    a2.set_ylim(-1, 13)
    a2.legend(loc="upper left")
    E.paneles([a1, a2])
    guardar(fig, "19_fig1_SPE_referencia", [F_SPE])


def fig2():
    v, t, b, amp, q, tcf = eventos(F216[0], 216)
    sel = (amp > 500) & (amp < 1500)
    fig, (a1, a2) = E.figura("tesis", **DOS)
    rng = np.random.default_rng(0)
    for i in rng.choice(np.nonzero(sel)[0], 40, replace=False):
        a1.plot(t, (v[i] - b[i]) / 1e3, color=E.C[0], lw=0.5, alpha=0.3)
    tr, w = forma_promedio(v, t, b, amp, tcf, sel)
    a1.axhline(0, **E.CERO)
    a1.set_xlim(-200, 514)
    a1.set_xlabel("Tiempo desde el trigger, $t$ (ns)")
    a1.set_ylabel("Tensión $v$ (V)")
    a1.plot([], [], color=E.C[0], lw=0.5, alpha=0.6, label="40 eventos (0.5–1.5 V)")
    a1.legend(loc="upper right")
    for k, (f, lab) in enumerate([(F216[0], "promedio, 16:57"), (F216[1], "promedio, 17:28")]):
        v, t, b, amp, q, tcf = eventos(f, 216)
        tr, w = forma_promedio(v, t, b, amp, tcf, (amp > 500) & (amp < 1500))
        a2.plot(tr, 100 * w, color=E.C[k], label=lab)
    a2.axhline(-5, **E.LIMITE, label="límite C4: undershoot de 5 %")
    a2.axhline(0, **E.CERO)
    a2.set_xlim(150, 480)
    a2.set_ylim(-6, 20)
    a2.set_xlabel(r"Tiempo desde $t_\mathrm{cf}$, $t$ (ns)")
    a2.set_ylabel("Fracción del pico (%)")
    a2.legend(loc="upper right")
    E.paneles([a1, a2])
    guardar(fig, "19_fig2_estabilidad", F216)


def fig3():
    v, t = leer(F_SAT)
    b = v[:, (t > -450) & (t < -60)].mean(1)
    fig, (a1, a2) = E.figura("tesis", **DOS)
    rng = np.random.default_rng(1)
    for i in rng.choice(len(v), 60, replace=False):
        a1.plot(t, (v[i] - b[i]) / 1e3, color=E.C[0], lw=0.5, alpha=0.3)
    a1.plot([], [], color=E.C[0], lw=0.5, alpha=0.6, label=f"60 eventos, {RF} = 2.2 kΩ")
    a1.axhline(SATURACION / 1e3, **E.LIMITE, label="saturación ≈ 2.6 V")
    a1.axhline(0, **E.CERO)
    a1.set_xlim(-200, 514)
    a1.set_ylim(-1.2, 3.4)
    a1.set_xlabel("Tiempo desde el trigger, $t$ (ns)")
    a1.set_ylabel("Tensión $v$ (V)")
    a1.legend(loc="upper right", ncol=2, fontsize=7)
    amps = np.concatenate([eventos(f, 216)[3] for f in F216]) / 1e3
    e = np.arange(0, 2.7, 0.025)
    a2.hist(amps, bins=e, color=E.C[0], label=f"Lu-176, {RF} = 216 Ω ({len(amps)})")
    ac = np.concatenate([leer(f)[0].max(1) for f in F_CUAD]) / 1e3
    a2.hist(ac, bins=e, histtype="step", color=E.C[1], lw=1.3, label=f"pulsos cuadrados ({len(ac)})")
    a2.axvline(C1 / 1e3, **E.LIMITE, label="C1 de diseño: 2.2 V")
    a2.axvline(LIM_LINEAL / 1e3, color=E.TINTA, lw=0.8, ls="-.", label="límite lineal ≈ 2.3 V")
    a2.set_yscale("log")
    a2.set_ylim(0.7, 2000)
    a2.set_xlabel("Amplitud $A$ (V)")
    a2.set_ylabel("Eventos")
    a2.legend(loc="upper left", fontsize=7)
    E.paneles([a1, a2])
    guardar(fig, "19_fig3_rango_dinamico", [F_SAT] + F216 + F_CUAD)


def fig4():
    AM, Q = [], []
    for f in F216:
        _, _, _, amp, q, _ = eventos(f, 216)
        m = amp < LIM_LINEAL
        AM += list(amp[m])
        Q += list(q[m])
    AM, Q = np.array(AM) / 1e3, np.array(Q) / 1e3          # V, nC
    p, cov = np.polyfit(Q, AM, 1, cov=True)
    fig, (a1, a2) = E.figura("tesis", **DOS)
    a1.scatter(Q, AM, s=3, color=E.C[0], alpha=0.4, rasterized=True, label=f"{len(Q)} eventos")
    x = np.linspace(0, Q.max(), 10)
    a1.plot(x, np.polyval(p, x), **E.MODELO, label=f"ajuste: {p[0]:.3f} ± {np.sqrt(cov[0, 0]):.3f} V/nC")
    a1.set_xlabel("Carga $Q$ (nC)")
    a1.set_ylabel("Amplitud $A$ (V)")
    a1.legend(loc="upper left")
    bordes = np.array([100, 300, 500, 700, 900, 1100, 1400]) / 1e3
    c, m_, e_ = [], [], []
    r = AM / Q
    for lo, hi in zip(bordes[:-1], bordes[1:]):
        s = (Q >= lo) & (Q < hi)
        c.append(Q[s].mean())
        m_.append(r[s].mean())
        e_.append(r[s].std() / np.sqrt(s.sum()))
    ref = np.mean(m_[1:])
    a2.axhspan(0.99 * ref, 1.01 * ref, color=E.C[3], **E.REGION, label="±1 % (0.3–1.4 nC)")
    a2.errorbar(c, m_, yerr=e_, fmt="o", color=E.C[0], label="media por intervalo (± error estándar)")
    a2.set_xlabel("Carga $Q$ (nC)")
    a2.set_ylabel("Amplitud / carga, $A/Q$ (V/nC)")
    a2.set_ylim(1.545, 1.615)
    a2.legend(loc="upper right")
    E.paneles([a1, a2])
    guardar(fig, "19_fig4_linealidad", F216)


def fig5():
    fig, ax = E.figura("tesis", alto=0.45)
    k = 1e3 / Q_SPE_FC / 1e3                  # pC → 10³ avalanchas
    e = np.arange(0, 3.3, 0.05)
    lim = LIM_LINEAL / 1.56 * k               # 1.56 mV/pC (fig. 4)
    ax.axvspan(1.4, 2.8, color=E.C[3], **E.REGION, label="fotopico de 511 keV predicho (LOG 9, LCE 25–50 %)")
    for j, (f, lab) in enumerate([(F216[0], "16:57"), (F216[1], "17:28")]):
        _, _, _, amp, q, _ = eventos(f, 216)
        n = q[amp < LIM_LINEAL] * k
        kw = dict(color=E.C[0], alpha=0.85) if j == 0 else dict(histtype="step", color=E.C[1], lw=1.3)
        ax.hist(n, bins=e, label=f"Lu-176, {lab} (mediana {1e3 * np.median(n):.0f})", **kw)
    ax.axvline(lim, **E.LIMITE, label=f"límite lineal ≈ {1e3 * lim:.0f} avalanchas")
    ax.set_xlabel(r"Avalanchas $N = Q/Q_\mathrm{SPE}$ ($10^3$), con $Q_\mathrm{SPE}$ = 481 fC (provisoria)")
    ax.set_ylabel("Eventos por intervalo de 50")
    top = ax.secondary_xaxis("top", functions=(lambda n: n * Q_SPE_FC / 1e3, lambda q: q * 1e3 / Q_SPE_FC))
    top.set_xlabel("Carga $Q$ (nC)")
    top.tick_params(direction="in", which="both")
    ax.tick_params(top=False, which="both")
    ax.set_xlim(0, 3.3)
    ax.set_ylim(0, 90)
    ax.legend(loc="upper right", bbox_to_anchor=(0.91, 1.0))
    guardar(fig, "19_fig5_espectro_carga", F216)


def fig6():
    fig, (a1, a2) = E.figura("tesis", **DOS)
    casos = [(F216[0], 216, (500, 1500), f"{RF} = 216 Ω, 2.5 V"),
             (F_025, 2200, (300, 1500), f"{RF} = 2.2 kΩ, 0.25 V")]
    filas = []
    for k, (f, rf, (lo, hi), lab) in enumerate(casos):
        v, t, b, amp, q, tcf = eventos(f, rf)
        tr, w = forma_promedio(v, t, b, amp, tcf, (amp > lo) & (amp < hi))
        x = tr - tr[np.nonzero(w > 0.1)[0][0]]           # alineado en el 10 % de la subida
        a1.plot(x, w, color=E.C[k], label=lab)
        a2.semilogy(x, np.clip(w, 1e-4, None), color=E.C[k], label=lab)
        filas.append((lab, duracion(tr, w, 0.1), duracion(tr, w, 0.01)))
    v, t, b, amp, q, tcf = eventos(F216[1], 216)
    tr, w = forma_promedio(v, t, b, amp, tcf, (amp > 500) & (amp < 1500))
    extra = ("216 Ω, 2.5 V (17:28, sin graficar)", duracion(tr, w, 0.1), duracion(tr, w, 0.01))
    for a in (a1, a2):
        a.set_xlim(-30, 450)
        a.set_xlabel("Tiempo desde el 10 % de la subida, $t$ (ns)")
    a1.axhline(0, **E.CERO)
    a1.set_ylabel("Tensión normalizada al pico")
    a1.legend(loc="upper right")
    for j, (nivel, pred) in enumerate([(0.1, LOG9_10), (0.01, LOG9_1)]):
        a2.axhline(nivel, **E.CERO)
        a2.axvline(pred, **E.MODELO, label="predicha (LOG 9)" if j == 0 else None)
        a2.text(pred - 4, 0.04, f"{pred:.0f} ns", ha="right", va="bottom", fontsize=7,
                transform=a2.get_xaxis_transform())
    a2.set_ylim(3e-3, 1.5)
    a2.set_ylabel("Tensión normalizada al pico")
    txt = "\n".join(f"{lab.split(',')[0]}: {d10:.0f} / {d1:.0f} ns" for lab, d10, d1 in filas)
    a2.text(0.10, 0.36, "duración medida (10 % / 1 %):\n" + txt, transform=a2.transAxes, ha="left", va="top", fontsize=7)
    h, l = a2.get_legend_handles_labels()
    a2.legend(h[-1:], l[-1:], loc="upper left", bbox_to_anchor=(0.08, 0.50), fontsize=7)
    E.paneles([a1, a2])
    guardar(fig, "19_fig6_forma_modelo", [F216[0], F_025, F216[1]])
    return filas + [extra]


def fig7():
    v, t = leer(F216[0])
    dt = t[1] - t[0]
    pre = uniform_filter1d(v, 50, axis=1)[:, (t > -480) & (t < -60)]   # media móvil de 10 ns
    ok = (pre.max(1) - pre.min(1)) < 40                                  # sin otro evento en la zona previa
    bb = v[:, (t > -480) & (t < -380)].mean(1)
    a = (v[:, (t > -370) & (t < -60)] - bb[:, None]).sum(1) * dt / (216 * F_TERM)
    n = a[ok] * 1e3 / Q_SPE_FC * np.sqrt(440 / 310)
    s = A.escala(n)
    fig, ax = E.figura("tesis", alto=0.42)
    ax.hist(n, bins=np.arange(-200, 200, 4), density=True, color=E.C[0],
            label=f"carga sin pulso: $\\sigma$ ≈ {s:.0f} avalanchas")
    x = np.linspace(-200, 200, 400)
    for N, kw in [(1400, E.MODELO), (2800, dict(color=E.TINTA, lw=1.0, ls="-."))]:
        sg = np.sqrt(N)
        ax.plot(x, np.exp(-0.5 * (x / sg) ** 2) / (sg * np.sqrt(2 * np.pi)), **kw,
                label=f"fotopico con {N} avalanchas: $\\sigma = \\sqrt{{N}}$ ≈ {sg:.0f}")
    ax.set_xlabel("Avalanchas respecto de la media, $\\Delta N$")
    ax.set_ylabel("Densidad de probabilidad")
    ax.legend(loc="upper right")
    guardar(fig, "19_fig7_ruido_carga", [F216[0]])
    return s


if __name__ == "__main__":
    DATOS, SALIDA = sys.argv[1], sys.argv[2]
    E.aplicar("tesis")
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    print("   duraciones (10 % / 1 %):", [(a, round(b), round(c)) for a, b, c in fig6()])
    print("   sigma de carga sin pulso [avalanchas]:", round(fig7(), 1))
