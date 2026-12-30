#!/usr/bin/env python3
"""
FIGURAS DEL LOG 18 (06/11/2026) — barrido de V_ov y del banco de R_F en la placa 2

Uso: python figuras_log18.py <carpeta barrido V_ov> <carpeta barrido R_F> <carpeta I-V> <carpeta de salida>
     Necesita en la misma carpeta que este script: estilo_pi.py (v1.0), area_pulsos_evb.py (v2.0),
     analisis_picos_evb.py (v1.0) y area_pulsos_evb_v1.py (v1.0, solo para las figuras 3 y 7).
     En la carpeta I-V: m1.csv y m2.csv (IV_EVB_02_20261106_153647.csv e IV_EVB_02_m2_20261106_163056.csv).

Genera (PDF + PNG 300 dpi, estilo del PI, contexto "tesis"):
  18_fig1_IV_m1, 18_fig2_IV_m2       Curvas I-V con la EVB (artefactos del autorange)
  18_fig3_espectros_amplitud_v1      Espectros de amplitud con el algoritmo v1.0 (análisis preliminar)
  18_fig4_area_SPE                   Salida de area_pulsos_evb.py v2.0 a 5 V, 2.2 kΩ
  18_fig5_ajustes_conjuntos          Ajuste conjunto por máxima verosimilitud de cada secuencia
  18_fig6_carga_vs_V                Carga del SPE contra la tensión aplicada y residuos
  18_fig7_formas_RF                 Pulso promedio de 1 PE para cada R_F (v1.0, con la meseta)
  18_fig8_picos_vs_Vov              Crosstalk, tasa de oscuras, σ1/Δ y área 2 PE / 1 PE contra V_ov
  18_fig9_forma_1PE_vs_Vov          Forma normalizada del pulso de 1 PE contra V_ov
Las capturas del osciloscopio (18_captura_excursiones_1 a 4) no se generan acá.
"""
import os
import re
import sys

import numpy as np

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analisis", "pulsos_EVB-TIA"))
import estilo_pi as E                 # noqa: E402
import area_pulsos_evb as A           # noqa: E402
import area_pulsos_evb_v1 as A1       # noqa: E402
import analisis_picos_evb as P        # noqa: E402

V_BR_NOMINAL = 24.719                 # V: V_BR del script (SiPM #05); V_source = V_BR_NOMINAL + V_ov nominal
E.aplicar("tesis")


def trcs(carpeta):
    return sorted(os.path.join(carpeta, f) for f in os.listdir(carpeta) if f.lower().endswith(".trc"))


def rf_txt(rf):
    return f"{rf / 1e3:g} kΩ" if rf >= 1e3 and rf % 100 == 0 else f"{rf:g} Ω"


def etiqueta(ruta):
    return f"{P.vov_del_nombre(ruta):g} V, " + rf_txt(A.r_f_del_nombre(os.path.basename(ruta)))


def margen(ax, f=1.3):
    ax.set_ylim(top=f * ax.get_ylim()[1])


def guardar(fig, nombre, datos):
    E.guardar(fig, nombre, SALIDA, script=__file__, datos=[os.path.basename(d) for d in datos])


# ---------------------------------------------------------------------------
def fig_iv(csv, nombre, medicion):
    hdr, V, I = {}, [], []
    for ln in open(csv, encoding="latin-1"):
        ln = ln.strip().strip('"')
        if ln.startswith("#") and ":" in ln:
            k, v = ln[1:].split(":", 1)
            hdr[k.strip()] = v.strip()
            continue
        p = ln.split(",")
        try:
            V.append(float(p[0]))
            I.append(float(p[1]))
        except (ValueError, IndexError):
            pass
    V, I = np.array(V), np.array(I) * 1e6
    temp = re.match(r"[\d.]+", hdr.get("Temperatura", "")).group(0)
    fig, ax = E.figura("tesis", alto=0.5)
    ax.axhline(0, **E.CERO)
    ax.plot(V, I, color=E.C[0], lw=0.6, marker=".", ms=1.5)
    ax.set_xlabel("Tensión aplicada $V$ (V)")
    ax.set_ylabel("Corriente $I$ (µA)")
    ax.set_xlim(0, 30)
    fig.suptitle(f"Curva I-V con la EVB, placa 2 — medición {medicion}: {hdr['Fecha_inicio'][:16]}, {temp} °C "
                 f"(Keithley 2450, autorange)")
    guardar(fig, nombre, [os.path.basename(csv)])


def fig3():
    fs = trcs(VOV) + [f for f in trcs(RF) if "RF2200" not in f]
    fig, axs = E.figura("tesis", alto=1.15, filas=4, columnas=3)
    axs = axs.ravel()
    for ax, f in zip(axs, fs):
        r, _ = A1.analizar(f)
        a = r["amp_l"][np.isfinite(r["amp_l"])]
        ax.hist(a, bins=np.arange(0, np.percentile(a, 99.5), 0.25), color=E.C[0], lw=0)
        if r["fa"]:
            p, e = r["fa"][0], r["fa"][2][1]
            xf = np.linspace(e[0], e[-1], 400)
            ax.plot(xf, A1.picos(xf, *p) * 0.25 / (e[1] - e[0]), **E.MODELO)
        ax.text(0.97, 0.93, f"{etiqueta(f)}\n$\\sigma_\\mathrm{{s}}$ = {r['sigma_s']:.2f} mV", transform=ax.transAxes,
                ha="right", va="top", fontsize=7)
        ax.set_xlim(left=0)
        margen(ax)
    for ax in axs[len(fs):]:
        ax.set_axis_off()
    fig.supxlabel("Amplitud respecto de la base $A$ (mV)")
    fig.supylabel("Eventos")
    fig.suptitle("Espectros de amplitud de los eventos limpios con el algoritmo v1.0 (análisis preliminar)\n"
                 "y su ajuste de picos equiespaciados; $V_\\mathrm{ov}$ nominal y $R_\\mathrm{F}$ en cada panel")
    guardar(fig, "18_fig3_espectros_amplitud_v1", fs)


def fig4():
    f = os.path.join(VOV, "C1Vov5_RF2200_00000.trc")
    r, _ = A.analizar(f)
    mu1, s1, p = r["f1"]
    k = 1e3 / (r["rf"] * r["f_term"])
    fig, (a1, a2) = E.figura("tesis", alto=0.4, columnas=2)
    al = r["amp_l"][np.isfinite(r["amp_l"])]
    e = np.linspace(0, np.percentile(al, 99.5), 120)
    a1.hist(al, bins=e, color=E.C[0], lw=0, label=f"eventos limpios ({r['limpios']}/{r['nseg']})")
    a1.axvspan(mu1 - A.BANDA_1PE_SIGMAS * s1, mu1 + A.BANDA_1PE_SIGMAS * s1, color=E.C[3], **E.REGION,
               label="banda de 1 PE ($\\pm\\sigma_1$)")
    xf = np.linspace(mu1 - A.AJUSTE_NUCLEO_SIGMAS * s1, mu1 + A.AJUSTE_NUCLEO_SIGMAS * s1, 200)
    a1.plot(xf, A.gauss(xf, *p) * (e[1] - e[0]) / ((2 * A.AJUSTE_NUCLEO_SIGMAS * s1) / 25), **E.MODELO,
            label=f"ajuste del pico: $\\mu_1$ = {mu1:.1f} mV")
    a1.set_xlabel("Amplitud respecto de la base $A$ (mV)")
    a1.set_ylabel("Eventos")
    margen(a1, 1.45)
    a1.legend(loc="upper right")
    a2.axvspan(*A.BASE_NS, color=E.C[1], **E.REGION, label="base")
    a2.axvspan(*A.INTEGRACION_NS, color=E.C[3], **E.REGION, label="integración")
    a2.axhline(0, **E.CERO)
    a2.plot(r["tr"], r["forma"], color=E.C[0], label=f"promedio de {r['res'][2]} eventos de 1 PE")
    a2.set_xlabel("Tiempo respecto de $t_\\mathrm{cf}$ (ns)")
    a2.set_ylabel("Tensión $v$ (mV)")
    margen(a2, 1.9)
    a2.legend(loc="upper right")
    E.paneles([a1, a2])
    c0, ec0 = r["control0"]
    fig.suptitle(f"area_pulsos_evb.py v2.0 — 5 V nominal, $R_\\mathrm{{F}}$ = 2.2 kΩ\n"
                 f"Área del SPE = {r['res'][0]:.0f} ± {r['res'][1]:.0f} mV·ns = {r['res'][0] * k:.0f} ± "
                 f"{r['res'][1] * k:.0f} fC (control sin pulso: {c0:+.0f} ± {ec0:.0f} mV·ns)")
    guardar(fig, "18_fig4_area_SPE", [f])


def fig5(res):
    n = len(res)
    fig, axs = E.figura("tesis", alto=1.2, filas=(n + 1) // 2, columnas=2)
    axs = axs.ravel()
    for ax, o in zip(axs, res):
        m = o["fit"]
        bw = m["Delta"] / 15
        e = np.arange(m["lo"], m["hi"] + bw, bw)
        ax.hist(m["x"], bins=e, color=E.C[0], lw=0)
        xf = np.linspace(m["lo"], m["hi"], 600)
        dens = sum(w_ * np.exp(-0.5 * ((xf - mu_) / s_) ** 2) / (s_ * np.sqrt(2 * np.pi))
                   for w_, mu_, s_ in zip(m["w"], m["mu"], m["sg"]))
        Pt = (m["w"] * (P.ndtr((m["hi"] - m["mu"]) / m["sg"]) - P.ndtr((m["lo"] - m["mu"]) / m["sg"]))).sum()
        ax.plot(xf, dens / Pt * len(m["x"]) * bw, **E.MODELO)
        ax.text(0.97, 0.93, f"{etiqueta(o['archivo'])}\n$\\Delta$ = {m['Delta']:.2f} mV, crosstalk {100 * m['xt']:.1f} %",
                transform=ax.transAxes, ha="right", va="top", fontsize=7)
        margen(ax, 1.35)
    for ax in axs[n:]:
        ax.set_axis_off()
    fig.supxlabel("Amplitud respecto de la base $A$ (mV), rango del ajuste")
    fig.supylabel("Eventos")
    fig.suptitle("Ajuste conjunto por máxima verosimilitud del espectro de amplitudes "
                 "($\\mu_n = \\mu_0 + n\\Delta$, $\\sigma_n^2 = \\sigma_0^2 + n\\sigma_1^2$)")
    guardar(fig, "18_fig5_ajustes_conjuntos", [o["archivo"] for o in res])


def fig6():
    fs = trcs(VOV)
    V, Q, eQ = [], [], []
    for f in fs:
        r, _ = A.analizar(f)
        k = 1e3 / (r["rf"] * r["f_term"])
        V.append(V_BR_NOMINAL + P.vov_del_nombre(f))
        Q.append(r["res"][0] * k)
        eQ.append(r["res"][1] * k)
    V, Q, eQ = map(np.array, (V, Q, eQ))
    m = V > V_BR_NOMINAL + 1.75                  # 1.5 V nominal queda fuera (σ1/μ1 = 0.44)
    (a, b), cov = np.polyfit(V[m], Q[m], 1, w=1 / eQ[m], cov="unscaled")
    chi2 = (((Q[m] - (a * V[m] + b)) / eQ[m]) ** 2).sum() / (m.sum() - 2)
    J = np.array([b / a ** 2, -1 / a])
    eV0 = np.sqrt(J @ cov @ J * chi2)
    V0 = -b / a
    print(f"   V_0 = {V0:.3f} ± {eV0:.3f} V, C_cel = {a:.1f} fF, chi2_red = {chi2:.2f}")
    fig, (a1, a2) = E.figura("tesis", alto=0.4, columnas=2, gridspec_kw=dict(width_ratios=[1.5, 1]))
    x = np.linspace(V0 - 0.1, V.max() + 0.2, 10)
    a1.axhline(0, **E.CERO)
    a1.plot(x, a * x + b, **E.MODELO,
            label=f"ajuste 2–5 V: $V_0$ = {V0:.2f} ± {eV0:.2f} V, $C_\\mathrm{{cel}}$ = {a:.0f} fF")
    a1.errorbar(V[m], Q[m], yerr=eQ[m], fmt="o", color=E.C[0], label="carga del SPE (v2.0)")
    a1.errorbar(V[~m], Q[~m], yerr=eQ[~m], fmt="o", mfc="white", color=E.GRIS, label="1.5 V nominal (no confiable)")
    a1.set_xlabel("Tensión aplicada $V_\\mathrm{source}$ (V)")
    a1.set_ylabel("Carga del SPE $Q_\\mathrm{SPE}$ (fC)")
    a1.legend(loc="upper left")
    res = 100 * (Q[m] - (a * V[m] + b)) / (a * V[m] + b)
    a2.axhline(0, **E.CERO)
    a2.errorbar(V[m], res, yerr=100 * eQ[m] / Q[m], fmt="o", color=E.C[0])
    a2.set_xlabel("Tensión aplicada $V_\\mathrm{source}$ (V)")
    a2.set_ylabel("Residuo (%)")
    E.paneles([a1, a2])
    fig.suptitle(f"Carga del SPE contra la tensión aplicada — placa 2, $R_\\mathrm{{F}}$ = 2.2 kΩ "
                 f"($\\chi^2_\\mathrm{{red}}$ = {chi2:.1f}; barras: error estándar)")
    guardar(fig, "18_fig6_carga_vs_V", fs)


def fig7():
    fs = [os.path.join(RF, "C1Vov5_RF559_00000.trc"), os.path.join(RF, "C1Vov5_RF1269_00001.trc"),
          os.path.join(VOV, "C1Vov5_RF2200_00000.trc")]
    fig, (a1, a2) = E.figura("tesis", alto=0.4, columnas=2)
    for c, f in zip(E.secuencia(len(fs)), fs):
        r, _ = A1.analizar(f)
        tr, fo = r["tr"], r["forma"]
        pk = np.nanmax(fo[(tr > -20) & (tr < 100)])
        lab = "$R_\\mathrm{F}$ = " + rf_txt(A.r_f_del_nombre(os.path.basename(f)))
        a1.plot(tr, fo, color=c, label=f"{lab} ({r['n1']} eventos)")
        a2.plot(tr, fo / pk, color=c, label=lab)
    for a in (a1, a2):
        a.axhline(0, **E.CERO)
        a.set_xlim(-100, 350)
        a.set_xlabel("Tiempo respecto de $t_\\mathrm{cf}$ (ns)")
    margen(a1, 1.55)
    a1.legend(loc="upper right")
    a2.legend(loc="upper right")
    a1.set_ylabel("Tensión $v$ (mV)")
    a2.set_ylabel("Normalizado al pico")
    E.paneles([a1, a2])
    fig.suptitle("Pulso promedio de 1 PE para cada $R_\\mathrm{F}$ — 5 V nominal\n"
                 "(algoritmo v1.0: incluye los pulsos posteriores, de ahí la meseta)")
    guardar(fig, "18_fig7_formas_RF", fs)


def fig8(sub):
    V = np.array([o["Vov"] for o in sub])
    paneles = [
        ("Crosstalk (%)", [100 * o["fit"]["xt"] for o in sub], [100 * o["fit"]["ext"] for o in sub], None),
        ("Tasa de cuentas oscuras (MHz)", [o.get("tasa", np.nan) / 1e6 for o in sub],
         [o.get("e_tasa", np.nan) / 1e6 for o in sub], None),
        ("Dispersión de la ganancia $\\sigma_1/\\Delta$", [o["fit"]["s1"] / o["fit"]["Delta"] for o in sub],
         [o["fit"]["s1"] / o["fit"]["Delta"] * np.hypot(o["fit"]["es1"] / o["fit"]["s1"],
                                                        o["fit"]["eDelta"] / o["fit"]["Delta"]) for o in sub], None),
        ("Área 2 PE / área 1 PE", [o["lin"][0] for o in sub], [o["lin"][1] for o in sub], 2.0),
    ]
    fig, axs = E.figura("tesis", alto=0.62, filas=2, columnas=2, sharex=True)
    for ax, (yl, y, ey, ref) in zip(axs.ravel(), paneles):
        if ref is not None:
            ax.axhline(ref, **E.MODELO, label="lineal (2)")
            ax.legend(loc="upper left")
        ax.errorbar(V, y, yerr=ey, fmt="o", color=E.C[0])
        ax.set_ylabel(yl)
    for ax in axs[1]:
        ax.set_xlabel("Sobretensión nominal $V_\\mathrm{ov}$ (V)")
    E.paneles(axs)
    fig.suptitle("Parámetros del ajuste conjunto contra $V_\\mathrm{ov}$ — placa 2, $R_\\mathrm{F}$ = 2.2 kΩ "
                 "(barras: error estadístico)")
    guardar(fig, "18_fig8_picos_vs_Vov", [o["archivo"] for o in sub])


def fig9(sub):
    fig, ax = E.figura("tesis", alto=0.5)
    ax.axhline(0, **E.CERO)
    for c, o in zip(E.secuencia(len(sub)), sub):
        tr, fo, _ = o["forma"]
        ax.plot(tr, fo / np.nanmax(fo[(tr > -20) & (tr < 100)]), color=c, label=f"{o['Vov']:g} V")
    ax.set_xlim(-60, A.INTEGRACION_NS[1])
    ax.set_xlabel("Tiempo respecto de $t_\\mathrm{cf}$ (ns)")
    ax.set_ylabel("Normalizado al pico")
    ax.legend(loc="upper right", title="$V_\\mathrm{ov}$ nominal", ncol=2)
    fig.suptitle("Pulso promedio de 1 PE (eventos limpios, v2.0) contra $V_\\mathrm{ov}$ — $R_\\mathrm{F}$ = 2.2 kΩ")
    guardar(fig, "18_fig9_forma_1PE_vs_Vov", [o["archivo"] for o in sub])


if __name__ == "__main__":
    VOV, RF, IV, SALIDA = sys.argv[1:5]
    fig_iv(os.path.join(IV, "m1.csv"), "18_fig1_IV_m1", 1)
    fig_iv(os.path.join(IV, "m2.csv"), "18_fig2_IV_m2", 2)
    fig3()
    fig4()
    res = []
    for f in trcs(VOV) + trcs(RF):
        o, motivo = P.analizar(f)
        if o is None:
            print(f"   {os.path.basename(f)}: {motivo}")
            continue
        o["archivo"] = f
        res.append(o)
    res.sort(key=lambda o: (-o["rf"], o["Vov"]))
    fig5(res)
    fig6()
    fig7()
    sub = [o for o in res if o["rf"] == 2200]
    fig8(sub)
    fig9(sub)
