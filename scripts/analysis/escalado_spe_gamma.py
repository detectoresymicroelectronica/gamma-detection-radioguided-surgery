#!/usr/bin/env python3
"""
escalado_spe_gamma.py
=====================
Escala la respuesta a UN fotón (SPE) simulada en LTspice con el modelo del SiPM
a la respuesta a un gamma de 511 keV, fuera de LTspice.

Principio (válido mientras el sistema sea lineal):
    V_gamma(t) = N_aval * [ h_SPE(t) (*) p_scint(t) ]
donde
    h_SPE(t)   : respuesta de salida a una avalancha (exportada de LTspice, sin línea de base)
    p_scint(t) : distribución temporal de emisión del centellador (pdf normalizada, integral = 1)
    (*)        : convolución
    N_aval     : avalanchas por gamma (cadena LY -> LCE -> PDE -> saturación -> crosstalk)

La carga por celda NO se multiplica acá: ya está dentro de h_SPE (la fija el modelo con V1 - V3).

Uso:
    python escalado_spe_gamma.py spe_vov2p5.txt --vov 2.5
    python escalado_spe_gamma.py spe_vov5p0.txt --vov 5.0 --noise ruido.csv

Entrada: archivo exportado desde el visor de LTspice (File > Export data as text),
con la traza de la salida del TIA (antes de R8/C8), con o sin .step.
Opcional: CSV de ruido con columnas RF,vn_rms_V (de la corrida .noise).

Salida: tabla por escenario x R_F en consola + CSV + figura PNG.
"""
import argparse, re, sys
import numpy as np

# ---------------------------------------------------------------------------
# 1. PARÁMETROS (editar acá; cada uno con su fuente o supuesto)
# ---------------------------------------------------------------------------
E_KEV     = 511.0
N_CELLS   = 18980                       # datasheet MICROFC-60035
PDE       = {2.5: 0.31, 5.0: 0.41}      # datasheet Tabla 1 (420 nm)
XTALK     = {2.5: 0.07, 5.0: 0.20}      # 2.5 V: datasheet; 5 V: SUPUESTO
GSO_PDE_FACTOR = 0.95                   # 440 nm vs 420 nm: ESTIMACIÓN (Fig. 3)

CRYSTALS = {  # componentes de decaimiento: lista de (fracción, tau)
    "GSO":  [(0.90, 56e-9), (0.10, 400e-9)],   # Knoll Tabla 8.3
    "LYSO": [(1.00, 40e-9)],                   # Knoll / Moszynski
}

# (nombre, cristal, LY [fotones/MeV], LCE, V_ov)
SCENARIOS = [
    ("S1 GSO-min",  "GSO",   8000, 0.250, 2.5),
    ("S2 GSO-nom",  "GSO",   9000, 0.375, 2.5),
    ("S3 GSO-max",  "GSO",  10000, 0.500, 5.0),
    ("S4 LYSO-min", "LYSO", 27000, 0.250, 2.5),
    ("S5 LYSO-nom", "LYSO", 32000, 0.375, 2.5),
]

# Criterios
V_SAT   = 2.2    # V sobre línea de base (C1)
V_MIN   = 0.5    # V (C2)
SNR_MIN = 5.0    # SPE / ruido rms (C3)
UND_MAX = 0.05   # undershoot relativo (C4)

DT = 0.1e-9      # paso de la grilla uniforme [s]

# ---------------------------------------------------------------------------
# 2. FUNCIONES
# ---------------------------------------------------------------------------
def n_avalanches(crystal, ly, lce, vov):
    pde = PDE[vov] * (GSO_PDE_FACTOR if crystal == "GSO" else 1.0)
    n_ph  = E_KEV * 1e-3 * ly
    n_pe  = n_ph * lce * pde
    fired = N_CELLS * (1 - np.exp(-n_pe / N_CELLS))     # saturación de celdas
    return n_ph, n_pe, fired * (1 + XTALK[vov])

def scint_pdf(crystal, t):
    p = np.zeros_like(t)
    for f, tau in CRYSTALS[crystal]:
        p += f / tau * np.exp(-t / tau)
    return p

def read_ltspice_export(path):
    """Devuelve lista de (etiqueta_step, t, v). Soporta exportes con y sin .step."""
    steps, label, t, v = [], "sin_step", [], []
    with open(path, encoding="latin-1") as fh:
        header = fh.readline()
        for line in fh:
            if line.startswith("Step Information"):
                if t:
                    steps.append((label, np.array(t), np.array(v)))
                m = re.search(r"Step Information:\s*(.*?)\s*\((?:Run|Step)", line)
                label = m.group(1) if m else line.strip()
                t, v = [], []
                continue
            parts = line.replace(",", " ").split()
            if len(parts) >= 2:
                try:
                    t.append(float(parts[0])); v.append(float(parts[1]))
                except ValueError:
                    pass
    if t:
        steps.append((label, np.array(t), np.array(v)))
    return steps

def rf_from_label(label):
    m = re.search(r"R[Ff]\s*=\s*([0-9.]+)\s*([kKmM]?)", label)
    if not m:
        return None
    mult = {"k": 1e3, "K": 1e3, "m": 1e-3, "M": 1e6, "": 1}[m.group(2)]
    return float(m.group(1)) * mult

def crossing_after(tg, y, level, i0):
    idx = np.where(y[i0:] <= level)[0]
    return tg[i0 + idx[0]] if idx.size else np.nan

def load_noise(path):
    d = {}
    if path:
        for row in np.genfromtxt(path, delimiter=",", names=True):
            d[float(row["RF"])] = float(row["vn_rms_V"])
    return d

# ---------------------------------------------------------------------------
# 3. PRINCIPAL
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archivo")
    ap.add_argument("--vov", type=float, required=True, choices=[2.5, 5.0])
    ap.add_argument("--noise", default=None, help="CSV con columnas RF,vn_rms_V")
    ap.add_argument("--baseline_desde", type=float, default=50e-9,
                    help="inicio de la ventana de línea de base [s]")
    ap.add_argument("--baseline_hasta", type=float, default=95e-9,
                    help="fin de la ventana de línea de base [s] (antes del disparo del SPE, a 100 ns)")
    ap.add_argument("--q_scale", type=float, default=1.0,
                    help="factor para reescalar la carga del SPE del modelo (ej. Q_datasheet/Q_modelo)")
    ap.add_argument("--out", default="resultado_escalado")
    a = ap.parse_args()

    steps = read_ltspice_export(a.archivo)
    if not steps:
        sys.exit("No se leyeron datos del archivo.")
    noise = load_noise(a.noise)
    scen = [s for s in SCENARIOS if s[4] == a.vov]

    print(f"\nV_ov = {a.vov} V | escenarios: {[s[0] for s in scen]}")
    print("Cadena por gamma:")
    for name, cr, ly, lce, vov in scen:
        n_ph, n_pe, nav = n_avalanches(cr, ly, lce, vov)
        print(f"  {name:12s} fotones={n_ph:6.0f}  PE={n_pe:6.0f}  avalanchas={nav:6.0f}")

    rows, curves = [], []
    for label, t, v in steps:
        rf = rf_from_label(label)
        tg = np.arange(0, t[-1], DT)
        vg = np.interp(tg, t, v)
        win = (tg >= a.baseline_desde) & (tg <= a.baseline_hasta)
        base = vg[win].mean()
        h = vg - base                                   # respuesta SPE sin línea de base
        h[tg < a.baseline_hasta] = 0.0                  # descarta transitorios de arranque
        h *= a.q_scale                                  # sensibilidad a la ganancia del SiPM
        spe_pk = h.max()
        q_eff = h.sum() * DT / rf if rf else np.nan     # carga efectiva vista por R_F
        vn = noise.get(rf, np.nan)
        snr = spe_pk / vn if vn == vn else np.nan

        for name, cr, ly, lce, vov in scen:
            _, _, nav = n_avalanches(cr, ly, lce, vov)
            p = scint_pdf(cr, tg)
            y = nav * np.convolve(h, p)[:tg.size] * DT
            ipk = int(np.argmax(y)); vpk = y[ipk]
            t_on = tg[np.argmax(h > 0.5 * spe_pk)]      # referencia: 50 % del SPE
            t10 = crossing_after(tg, y, 0.10 * vpk, ipk) - t_on
            t01 = crossing_after(tg, y, 0.01 * vpk, ipk) - t_on
            und = -y[ipk:].min() / vpk if vpk > 0 else np.nan
            ok = {
                "C1": vpk <= V_SAT,
                "C2": vpk >= V_MIN,
                "C3": (snr >= SNR_MIN) if snr == snr else None,
                "C4": und <= UND_MAX,
            }
            rows.append(dict(escenario=name, RF=rf, SPE_mV=spe_pk*1e3, Qeff_pC=q_eff*1e12,
                             N_aval=nav, Vpk_V=vpk, factor_conv=vpk/(nav*spe_pk),
                             T10_ns=t10*1e9, T01_ns=t01*1e9, undershoot=und,
                             SNR_SPE=snr, **ok))
            curves.append((name, rf, tg, y))

    # tabla
    hdr = f"{'escenario':12s} {'RF':>7s} {'SPE mV':>7s} {'Qeff pC':>8s} {'Vpk V':>7s} {'F conv':>6s} {'T10 ns':>7s} {'T01 ns':>7s} {'und':>5s} {'SNR':>5s}  C1 C2 C3 C4"
    print("\n" + hdr + "\n" + "-" * len(hdr))
    f = lambda b: " - " if b is None else (" ok" if b else " NO")
    for r in sorted(rows, key=lambda r: (r["escenario"], r["RF"] or 0)):
        print(f"{r['escenario']:12s} {r['RF']:7.0f} {r['SPE_mV']:7.2f} {r['Qeff_pC']:8.3f} {r['Vpk_V']:7.3f} "
              f"{r['factor_conv']:6.3f} {r['T10_ns']:7.0f} {r['T01_ns']:7.0f} {r['undershoot']:5.2f} "
              f"{r['SNR_SPE']:5.1f} {f(r['C1'])}{f(r['C2'])}{f(r['C3'])}{f(r['C4'])}")

    # CSV
    import csv
    keys = list(rows[0].keys())
    with open(a.out + ".csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print(f"\nCSV: {a.out}.csv")

    # figura
    try:
        import matplotlib; matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        names = sorted({c[0] for c in curves})
        fig, axs = plt.subplots(len(names), 1, figsize=(8, 2.6 * len(names)), sharex=True)
        axs = np.atleast_1d(axs)
        for ax, n in zip(axs, names):
            for name, rf, tg, y in curves:
                if name == n:
                    ax.plot(tg * 1e9, y, lw=1, label=f"R_F={rf:.0f} Ω")
            ax.axhline(V_SAT, ls="--", lw=0.8, color="k"); ax.axhline(V_MIN, ls=":", lw=0.8, color="k")
            ax.set_title(n, fontsize=9); ax.set_ylabel("V sobre base")
            ax.legend(fontsize=7, ncol=4)
        axs[-1].set_xlabel("t [ns]"); axs[-1].set_xlim(0, 1500)
        fig.tight_layout(); fig.savefig(a.out + ".png", dpi=130)
        print(f"Figura: {a.out}.png")
    except Exception as e:
        print("No se generó la figura:", e)

if __name__ == "__main__":
    main()
