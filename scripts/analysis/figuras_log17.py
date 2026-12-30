#!/usr/bin/env python3
"""
FIGURAS DEL LOG 17 (05/11/2026) — primer espectro de fotoelectrones con la EVB-TIA v0
v1.0 (10/11/2026): generadas con estilo_pi.py v1.0 (GUIA_Estilo_Graficos.md), contexto "tesis".

Los números salen del mismo análisis del LOG 17 (analisis_spe_evb.py, 05/11), así que cada
figura respalda exactamente los valores escritos en el log. Las correcciones posteriores
(algoritmo de área v2.0) están en el LOG 18.

Uso: python figuras_log17.py <carpeta con los .trc del 05/11> <carpeta de salida>
     Necesita analisis_spe_evb.py y estilo_pi.py en la misma carpeta que este script.

Datos: C1SEQ_Vov2500000.trc, C1SEQ_Vov37500000.trc, C1SEQ_Vov500001.trc (Sequence, 1000 segmentos)
       C1M2_Vov2500000.trc (un solo segmento, solo para la figura 8)

Genera (PDF vectorial + PNG 300 dpi):
  17_fig1_espectros_amplitud   Picos de 1, 2 y 3 PE y ajuste (SPE = separación entre picos)
  17_fig2_forma_SPE            Forma promedio de 1 PE: amplitud y forma normalizada
  17_fig3_linealidad           SPE, amplitud y ganancia contra la tensión aplicada
  17_fig4_tiempos_trigger      Tiempo entre disparos → tasa
  17_fig5_segmentos            Segmentos individuales limpios y pulso promedio de 1 PE
  17_fig6_base_ruido           Base local y ruido rms por evento
  17_fig7_corriente_bias       Corriente de bias a 29.719 V contra el tiempo
  17_fig8_interferencia        Ráfaga de interferencia en la traza C1M2
"""
import os
import sys

import numpy as np

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analisis", "pulsos_EVB-TIA"))
import analisis_spe_evb as S  # noqa: E402
import estilo_pi as E  # noqa: E402

E_CARGA = 1.602176634e-19
I_BIAS_5V_UA = 2.46            # µA, monitoreo a 29.719 V (media de las dos tandas, LOG 17 §3.4)
RUIDO_LOG9_MV = 1.33           # mV rms, simulación del LOG 9 (R_F = 2.2 kΩ)
F_C1M2 = "C1M2_Vov2500000.trc"

# Corriente de bias a V_source = 29.719 V, transcripta de la consola del monitoreo de
# bias_sipm_needles.py (tiempo desde el inicio del monitoreo, mm:ss → s; corriente en nA).
I_TANDA_1 = [("14:43", 2465.4), ("14:46", 2404.0), ("14:48", 2420.6), ("14:50", 2429.7),
             ("14:52", 2440.4), ("14:54", 2450.8), ("14:56", 2468.9), ("14:58", 2415.4),
             ("15:00", 2460.9), ("15:02", 2422.0)]
I_TANDA_2 = [("61:47", 2464.2), ("61:50", 2499.5), ("61:52", 2472.5), ("61:54", 2473.6),
             ("61:56", 2482.5), ("61:58", 2492.4), ("62:00", 2462.9), ("62:02", 2454.5),
             ("62:04", 2484.2), ("62:06", 2469.9), ("62:08", 2459.0), ("62:10", 2504.4),
             ("62:12", 2489.1), ("62:15", 2547.3)]

VOV = r"$V_\mathrm{ov}$"
VSRC = r"$V_\mathrm{source}$"


def menos(x, dec=2):
    """Número con signo menos tipográfico (U+2212) y punto decimal."""
    return f"{x:.{dec}f}".replace("-", "\u2212")


def guardar(fig, nombre, datos):
    E.guardar(fig, nombre, SALIDA, script=__file__, datos=datos)


def cond(r):
    return f"{VOV} ≈ {NOM[r['etiqueta']]} V nominal"


# ---------------------------------------------------------------------------
def fig1(res, grafs, col):
    fig, axs = E.figura("tesis", alto=0.36, columnas=3)
    for ax, r, g, c in zip(axs, res, grafs, col):
        h, e = g["hist"]
        wb = e[1] - e[0]
        a = g["amp_limpio"]
        lo = e[0] - wb * np.ceil((e[0] - min(a.min(), -2.0)) / wb)
        bordes = np.arange(lo, e[-1] + wb / 2, wb)
        ax.hist(a, bins=bordes, color=c, label=f"limpios ({r['limpios']})")
        x = np.linspace(e[0], e[-1], 600)
        ax.plot(x, S.modelo_picos(x, *g["p"]), **E.MODELO, label="ajuste, 3 picos")
        mu0, de = g["p"][S.N_PICOS], g["p"][S.N_PICOS + 1]
        ytop = ax.get_ylim()[1]
        for k in range(1, S.N_PICOS + 1):
            ax.text(mu0 + k * de, 1.06 * ytop, f"{k} PE", ha="center", va="bottom", fontsize=7)
        ax.set_ylim(0, 1.45 * ytop)
        ax.set_xlim(bordes[0], e[-1])
        ax.set_xlabel("Amplitud $A$ (mV)")
        ax.set_title(cond(r), loc="right", pad=3, fontsize=7)
        ax.text(0.97, 0.66, f"$\\Delta$ = {r['SPE_delta_mV']:.2f} ± {r['e_SPE_delta_mV']:.2f} mV",
                transform=ax.transAxes, ha="right", va="top", fontsize=7)
    axs[0].set_ylabel("Eventos")
    axs[0].legend(loc="center right", bbox_to_anchor=(1.0, 0.42), fontsize=7)
    E.paneles(axs)
    guardar(fig, "17_fig1_espectros_amplitud", ARCHIVOS)


def fig2(res, grafs, col):
    fig, (a1, a2) = E.figura("tesis", alto=0.40, columnas=2)
    for r, g, c in zip(res, grafs, col):
        lab = f"{NOM[r['etiqueta']]} V ({r['eventos_1PE_forma']} eventos)"
        a1.plot(g["t_ns"], g["forma"], color=c, label=lab)
        a2.plot(g["t_ns"], g["forma"] / r["A_forma_mV"], color=c, label=f"{NOM[r['etiqueta']]} V")
    for a in (a1, a2):
        a.axhline(0, **E.CERO)
        a.set_xlim(-100, 495)
        a.set_xlabel("Tiempo desde el trigger, $t$ (ns)")
    a2.axvspan(150, 250, color=E.C[3], **E.REGION, label="hombro (§8)")
    a1.set_ylabel("Tensión $v$ (mV)")
    a2.set_ylabel("Tensión normalizada al pico")
    a1.legend(loc="upper right", title=f"{VOV} nominal", title_fontsize=7)
    a2.legend(loc="upper right", title=f"{VOV} nominal", title_fontsize=7)
    E.paneles([a1, a2])
    guardar(fig, "17_fig2_forma_SPE", ARCHIVOS)


def fig3(res, lin):
    fig, axs = E.figura("tesis", alto=0.36, columnas=3)
    x = np.array([r["V_source_V"] for r in res])
    casos = [("SPE_delta_mV", "e_SPE_delta_mV", 1.0, "SPE (separación entre picos) $\\Delta$ (mV)"),
             ("A_forma_mV", None, 1.0, "Amplitud del pulso de 1 PE (mV)"),
             ("G", None, 1e-6, "Ganancia $G$ ($10^6$)")]
    for ax, (k, ke, esc, yl) in zip(axs, casos):
        y = np.array([r[k] for r in res]) * esc
        f = lin[k]
        xx = np.linspace(f["V_br"] - 0.2, x.max() + 0.3, 50)
        ax.plot(xx, (f["pendiente"] * xx + f["ordenada"]) * esc, **E.MODELO, label="ajuste lineal")
        ax.axhline(0, **E.CERO)
        if ke:
            ax.errorbar(x, y, yerr=[r[ke] for r in res], fmt="o", color=E.C[0], label="medido (± error del ajuste)")
        else:
            ax.plot(x, y, "o", color=E.C[0], label="medido")
        ax.set_xlabel(f"Tensión aplicada {VSRC} (V)")
        ax.set_ylabel(yl)
        ax.set_xlim(24.4, 30.2)
        txt = f"$V_\\mathrm{{br}}$ = {f['V_br']:.2f} V"
        if k == "G":
            txt += f"\n$C_\\mathrm{{cel}}$ = {f['pendiente'] * E_CARGA * 1e15:.0f} fF"
        ax.text(0.05, 0.95, txt, transform=ax.transAxes, ha="left", va="top", fontsize=7)
    axs[0].legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), fontsize=7)
    E.paneles(axs)
    guardar(fig, "17_fig3_linealidad", ARCHIVOS)


def fig4(res, grafs, col):
    fig, axs = E.figura("tesis", alto=0.36, columnas=3)
    for ax, r, g, c in zip(axs, res, grafs, col):
        d = g["dts_us"]
        b = np.linspace(d.min(), np.percentile(d, 99.5), 35)
        ax.hist(d, bins=b, color=c, label="medido")
        R = r["tasa_trigger_MHz"]
        xx = np.linspace(b[0], b[-1], 200)
        ax.plot(xx, len(d) * (b[1] - b[0]) * R * np.exp(-R * (xx - d.min())), **E.MODELO,
                label="exponencial")
        ax.set_yscale("log")
        ax.set_xlabel("Tiempo entre disparos $\\Delta t$ (µs)")
        ax.set_title(cond(r), loc="right", pad=3, fontsize=7)
        ax.text(0.96, 0.96, f"tasa = {R:.2f} ± {r['e_tasa_MHz']:.2f} MHz\n"
                f"tiempo muerto = {r['t_muerto_us']:.2f} µs",
                transform=ax.transAxes, ha="right", va="top", fontsize=7)
        ax.set_ylim(0.5, 2e3)
    axs[0].set_ylabel("Segmentos")
    axs[0].legend(loc="upper right", bbox_to_anchor=(1.0, 0.80), fontsize=7)
    E.paneles(axs)
    guardar(fig, "17_fig4_tiempos_trigger", ARCHIVOS)


def fig5(res, grafs, col):
    fig, axs = E.figura("tesis", alto=0.80, filas=3, sharex=True)
    for ax, r, g, c in zip(axs, res, grafs, col):
        idx = np.nonzero(g["limpio"])[0][:8]
        for j in idx:
            ax.plot(g["t_ns"], g["v"][j] - g["base"][j], color=c, lw=0.5, alpha=0.3)
        ax.plot([], [], color=c, lw=0.5, alpha=0.6, label="8 segmentos limpios (base restada)")
        ax.plot(g["t_ns"], g["forma"], color=E.TINTA, lw=1.0, label=f"pulso promedio de 1 PE ({r['eventos_1PE_forma']})")
        ax.axhline(0, **E.CERO)
        ax.set_ylabel("$v$ (mV)")
        ax.set_title(cond(r) + f"; ruido rms = {r['ruido_rms_mV']:.2f} mV", loc="right", pad=3, fontsize=7)
    axs[-1].legend(loc="upper left", fontsize=7)
    axs[-1].set_xlabel("Tiempo desde el trigger, $t$ (ns)")
    axs[-1].set_xlim(-500, 500)
    E.paneles(axs)
    guardar(fig, "17_fig5_segmentos", ARCHIVOS)


def fig6(res, grafs, eventos, col):
    fig, (a1, a2) = E.figura("tesis", alto=0.40, columnas=2)
    b = np.arange(-9, 3, 0.2)
    for j, (r, ev, c) in enumerate(zip(res, eventos, col)):
        base = ev["base_mV"][ev["limpio"] == 1]
        kw = dict(color=c) if j == 0 else dict(histtype="step", color=c, lw=1.3)
        a1.hist(base, bins=b, label=f"{NOM[r['etiqueta']]} V (mediana {menos(np.median(base))} mV)", **kw)
    vref = -I_BIAS_5V_UA * 1e-6 * S.R_F * 1e3
    a1.axvline(vref, **E.MODELO, label=f"$-I_\\mathrm{{bias}} R_\\mathrm{{F}}$ a 29.719 V = {menos(vref, 1)} mV")
    a1.set_xlabel("Base local $v_\\mathrm{b}$ (mV)")
    a1.set_ylabel("Eventos")
    a1.legend(loc="upper right", fontsize=7, title=f"{VOV} nominal", title_fontsize=7)
    a1.set_ylim(0, a1.get_ylim()[1] * 1.9)
    b2 = np.arange(0.8, 2.2, 0.025)
    for j, (r, g, c) in enumerate(zip(res, grafs, col)):
        pre = g["v"][g["limpio"]][:, S.ventana(g["t_ns"], *S.VENTANA_PRE)]
        sd = (pre - pre.mean(1, keepdims=True)).std(1)
        kw = dict(color=c) if j == 0 else dict(histtype="step", color=c, lw=1.3)
        a2.hist(sd, bins=b2, label=f"{NOM[r['etiqueta']]} V (mediana {np.median(sd):.2f} mV)", **kw)
    a2.axvline(RUIDO_LOG9_MV, **E.LIMITE, label=f"simulación (LOG 9): {RUIDO_LOG9_MV:.2f} mV")
    a2.set_xlabel("Ruido rms de la base por evento (mV)")
    a2.set_ylabel("Eventos")
    a2.legend(loc="upper right", fontsize=7, title=f"{VOV} nominal", title_fontsize=7)
    a2.set_ylim(0, a2.get_ylim()[1] * 1.9)
    E.paneles([a1, a2])
    guardar(fig, "17_fig6_base_ruido", ARCHIVOS)


def fig7():
    def ts(lista):
        t = np.array([int(m) * 60 + int(s) for m, s in (x.split(":") for x, _ in lista)]) / 60
        return t, np.array([i for _, i in lista]) / 1e3

    fig, ax = E.figura("tesis", alto=0.38)
    medias = []
    for j, lista in enumerate((I_TANDA_1, I_TANDA_2)):
        t, i = ts(lista)
        m = i.mean()
        medias.append(m)
        ax.plot(t, i, "o", color=E.C[0], label="lecturas del monitoreo" if j == 0 else None)
        ax.plot([t.min() - 0.4, t.max() + 0.4], [m, m], **E.MODELO,
                label="media de cada tanda" if j == 0 else None)
        if j == 0:
            ax.text(t.max() + 0.9, m, f"media {m:.2f} µA", ha="left", va="center", fontsize=7)
        else:
            ax.text(t.min() - 0.9, m, f"media {m:.2f} µA", ha="right", va="center", fontsize=7)
    ax.text(0.5, 0.06, f"aumento entre tandas: {100 * (medias[1] / medias[0] - 1):+.1f} %",
            transform=ax.transAxes, ha="center", fontsize=7)
    ax.set_xlabel("Tiempo desde el inicio del monitoreo, $t$ (min)")
    ax.set_ylabel("Corriente de bias $I_\\mathrm{bias}$ (µA)")
    ax.set_ylim(2.37, 2.60)
    ax.set_title(f"{VSRC} = 29.719 V ({VOV} ≈ 5 V nominal)", loc="right", pad=3, fontsize=7)
    ax.legend(loc="upper center", ncol=2)
    guardar(fig, "17_fig7_corriente_bias", ["consola de bias_sipm_needles.py (05/11)"])
    return medias


def fig8():
    d = S.leer_trc(os.path.join(DATOS, F_C1M2))
    v, t = d["v"][0] * 1e3, d["t"][0] * 1e9
    b = np.median(v[t < -100])
    fig, (a1, a2) = E.figura("tesis", alto=0.40, columnas=2)
    for a, (lo, hi) in ((a1, (-500, 500)), (a2, (-420, -320))):
        m = (t >= lo) & (t <= hi)
        a.plot(t[m], v[m] - b, color=E.C[0], lw=0.6)
        a.axhline(0, **E.CERO)
        a.set_xlim(lo, hi)
        a.set_xlabel("Tiempo desde el trigger, $t$ (ns)")
        a.set_ylabel("Tensión $v - v_\\mathrm{b}$ (mV)")
    a1.axvspan(-400, -340, color=E.C[3], **E.REGION, label="ráfaga, ampliada en (b)")
    a1.set_ylim(-5.5, 13)
    a1.legend(loc="upper right")
    a1.set_title(f"{F_C1M2}, {VOV} ≈ 2.5 V nominal", loc="right", pad=3, fontsize=7)
    E.paneles([a1, a2])
    guardar(fig, "17_fig8_interferencia", [F_C1M2])


if __name__ == "__main__":
    DATOS, SALIDA = sys.argv[1], sys.argv[2]
    meds = sorted(S.MEDICIONES, key=lambda m: m["V_source"])
    NOM = {"Vov2p5": "2.5", "Vov3p75": "3.75", "Vov5p0": "5"}
    ARCHIVOS = [m["archivo"] for m in meds]
    res, ev, grafs = [], [], []
    for m in meds:
        r, e, g = S.analizar(m, DATOS)
        res.append(r)
        ev.append(e)
        grafs.append(g)
    x = [r["V_source_V"] for r in res]
    lin = {k: S.ajuste_lineal(x, [r[k] for r in res]) for k in ("SPE_delta_mV", "A_forma_mV", "G")}

    E.aplicar("tesis")
    col = E.secuencia(len(res))
    fig1(res, grafs, col)
    fig2(res, grafs, col)
    fig3(res, lin)
    fig4(res, grafs, col)
    fig5(res, grafs, col)
    fig6(res, grafs, ev, col)
    medias = fig7()
    fig8()

    print("\nValores (para verificar contra el LOG 17):")
    for r in res:
        print(f"  {r['etiqueta']}: Δ = {r['SPE_delta_mV']:.2f} ± {r['e_SPE_delta_mV']:.2f} mV, "
              f"G = {r['G']:.3g}, limpios = {r['limpios']}, 1 PE = {r['eventos_1PE_forma']}, "
              f"ruido = {r['ruido_rms_mV']:.2f} mV, base = {r['base_absoluta_mV']:.2f} mV, "
              f"tasa = {r['tasa_trigger_MHz']:.2f} MHz, CT = {100 * r['crosstalk_aparente']:.1f} %")
    for k, f in lin.items():
        print(f"  {k}: V_br = {f['V_br']:.2f} V, residuos relativos = "
              f"{np.array2string(100 * f['residuos'] / np.array([r[k] for r in res]), precision=2)} %")
    print(f"  C_cel = {lin['G']['pendiente'] * E_CARGA * 1e15:.0f} fF")
    print(f"  corriente: medias {medias[0]:.3f} y {medias[1]:.3f} µA")
