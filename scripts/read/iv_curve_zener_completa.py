#!/usr/bin/env python3
"""
=============================================================================
  CURVA I-V COMPLETA — DIODO ZENER 1N4742 (directa + inversa)
=============================================================================
  Barrido en 3 fases:
    1. FINO en directa:   -0.8 → 0 V,  paso 0.01 V  (exponencial de encendido)
    2. GRUESO en medio:    1   → 8 V,   paso 1 V     (zona de fuga, sin interés)
    3. FINO en breakdown:  8   → 15 V,  paso 0.02 V  (zona de breakdown zener)
    
  Conexión (NO cambiar entre mediciones):
    Pata con BANDA (cátodo) → HI (+, banana roja)
    Pata sin banda (ánodo)  → LO (-, banana negra)
    
    Con esta conexión:
      V < 0  →  directa  (corriente negativa)
      V > 0  →  inversa  (breakdown zener a ~12 V)

  Compliance: 50 mA (P_max en breakdown: 12V × 50mA = 600mW < 1W max)
  
  Uso: python iv_curve_zener_completa.py
=============================================================================
"""

import pyvisa
import numpy as np
import matplotlib.pyplot as plt
import csv
import time
import os
from datetime import datetime

# =============================================================================
#  CONFIGURACIÓN (editar acá)
# =============================================================================

SAMPLE_ID       = "Zener_1N4742"
OPERATOR        = "PI_GammaTracker"
TEMPERATURE     = "ambiente"
NOTES           = "Curva completa directa+inversa. Zener 1N4742 (Vz=12V). DO-41."

# --- Fase 1: Fino en directa (tensiones negativas) ---
V_FINE_FWD_START = -0.86
V_FINE_FWD_STOP  = 0.0
V_FINE_FWD_STEP  = 0.01

# --- Fase 2: Grueso en el medio (zona de fuga) ---
V_COARSE_START   = 1.0
V_COARSE_STOP    = 11.0
V_COARSE_STEP    = 1.0

# --- Fase 3: Fino en breakdown (inversa) ---
V_FINE_REV_START = 11.05
V_FINE_REV_STOP  = 15.0
V_FINE_REV_STEP  = 0.02

# --- Protección ---
I_COMPLIANCE     = 50e-3   # 50 mA

# --- Temporización ---
NPLC             = 1.0
DELAY_PER_POINT  = 0.05

# --- Salida ---
OUTPUT_DIR       = "datos_iv_zener"
SAVE_PLOT        = True
VISA_RESOURCE    = None


# =============================================================================
#  FUNCIONES
# =============================================================================

def find_keithley_2450(rm):
    resources = rm.list_resources()
    print(f"  Recursos VISA detectados: {resources}")
    if len(resources) == 0:
        return None
    for res in resources:
        try:
            inst = rm.open_resource(res)
            inst.timeout = 5000
            idn = inst.query("*IDN?").strip()
            print(f"    {res} -> {idn}")
            inst.close()
            if "2450" in idn or "MODEL 2450" in idn.upper():
                return res
        except Exception as e:
            print(f"    {res} -> Error: {e}")
    return None


def setup_keithley(inst, v_max, i_compliance, nplc):
    inst.write("*RST")
    inst.write("*CLS")
    time.sleep(1)
    inst.write(":SOUR:FUNC VOLT")
    inst.write(":SENS:FUNC 'CURR'")

    if v_max <= 20:
        inst.write(":SOUR:VOLT:RANG 20")
    else:
        inst.write(":SOUR:VOLT:RANG 200")

    inst.write(":SENS:CURR:RANG:AUTO ON")
    inst.write(f":SOUR:VOLT:ILIM {i_compliance}")
    inst.write(f":SENS:CURR:NPLC {nplc}")
    inst.write(":SOUR:VOLT:RANG:AUTO OFF")
    inst.write(":SOUR:VOLT 0")
    inst.write(":ROUT:TERM FRON")
    inst.write(":SENS:CURR:RSEN OFF")

    print(f"\n  --- Configuración ---")
    print(f"  Fuente: VOLTAJE | Medición: CORRIENTE")
    print(f"  Compliance: {i_compliance*1e3:.1f} mA")
    print(f"  NPLC: {nplc} | Sensing: 2-wire | Terminales: frontales")


def generate_three_phase_sweep():
    """
    Genera sweep en 3 fases: fino directo → grueso medio → fino breakdown.
    Retorna: array de voltajes, lista de tuplas (nombre, idx_start, idx_end)
    """
    v_fine_fwd = np.arange(V_FINE_FWD_START, 
                           V_FINE_FWD_STOP + V_FINE_FWD_STEP / 2, 
                           V_FINE_FWD_STEP)
    v_coarse = np.arange(V_COARSE_START, 
                         V_COARSE_STOP + V_COARSE_STEP / 2, 
                         V_COARSE_STEP)
    v_fine_rev = np.arange(V_FINE_REV_START, 
                           V_FINE_REV_STOP + V_FINE_REV_STEP / 2, 
                           V_FINE_REV_STEP)

    n1 = len(v_fine_fwd)
    n2 = len(v_coarse)
    n3 = len(v_fine_rev)

    phases = [
        ("FINO DIRECTA ", 0, n1),
        ("GRUESO       ", n1, n1 + n2),
        ("FINO INVERSA ", n1 + n2, n1 + n2 + n3),
    ]

    voltages = np.concatenate([v_fine_fwd, v_coarse, v_fine_rev])
    return voltages, phases


def save_data_csv(filepath, voltages, currents, metadata):
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        for key, value in metadata.items():
            writer.writerow([f"# {key}: {value}"])
        writer.writerow([])
        writer.writerow(["Voltage_V", "Current_A", "Current_mA", "AbsCurrent_A"])
        for v, i in zip(voltages, currents):
            writer.writerow([f"{v:.6f}", f"{i:.12e}", f"{i*1e3:.6f}", f"{abs(i):.12e}"])
    print(f"  Datos guardados: {filepath}")


# =============================================================================
#  MEDICIÓN
# =============================================================================

def main():
    voltages_to_sweep, phases = generate_three_phase_sweep()
    n_points = len(voltages_to_sweep)

    print("=" * 68)
    print("  CURVA I-V COMPLETA — DIODO ZENER 1N4742")
    print("=" * 68)
    print(f"  Muestra:     {SAMPLE_ID}")
    print(f"  Fecha:       {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Compliance:  {I_COMPLIANCE*1e3:.1f} mA")
    print(f"  Total:       {n_points} puntos en 3 fases:")
    for name, i_start, i_end in phases:
        n = i_end - i_start
        v0 = voltages_to_sweep[i_start]
        v1 = voltages_to_sweep[i_end - 1]
        print(f"    {name}: {v0:+.2f} → {v1:+.2f} V ({n} pts)")
    print()
    print("  CONEXIÓN:")
    print("    Pata con BANDA (cátodo) → HI (+, roja)")
    print("    Pata sin banda (ánodo)  → LO (-, negra)")
    print()
    input("  Enter para iniciar...")

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    # Conectar
    print("\n[1/4] Buscando Keithley 2450...")
    rm = pyvisa.ResourceManager('@py')
    resource = VISA_RESOURCE or find_keithley_2450(rm)
    if resource is None:
        print("  *** ERROR: No se encontró el Keithley 2450. ***")
        rm.close()
        return

    inst = rm.open_resource(resource)
    inst.timeout = 10000
    inst.write_termination = '\n'
    inst.read_termination = '\n'
    idn = inst.query("*IDN?").strip()
    print(f"  Instrumento: {idn}")

    print("\n[2/4] Configurando...")
    v_abs_max = max(abs(voltages_to_sweep[0]), abs(voltages_to_sweep[-1]))
    setup_keithley(inst, v_abs_max, I_COMPLIANCE, NPLC)

    # Gráfico: 2 paneles (lineal y log)
    print("\n[3/4] Iniciando medición...")
    plt.ion()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Curva I-V completa — {SAMPLE_ID} — "
                 f"{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                 fontsize=13, fontweight='bold')

    line1, = ax1.plot([], [], 'b.-', markersize=3, linewidth=0.8)
    ax1.set_xlabel("Voltaje [V]")
    ax1.set_ylabel("Corriente [mA]")
    ax1.set_title("I-V completa (lineal)")
    ax1.grid(True, alpha=0.3)
    ax1.axhline(y=0, color='k', linewidth=0.5)
    ax1.axvline(x=0, color='k', linewidth=0.5)

    line2, = ax2.plot([], [], 'r.-', markersize=3, linewidth=0.8)
    ax2.set_xlabel("Voltaje [V]")
    ax2.set_ylabel("|Corriente| [A]")
    ax2.set_title("I-V completa (log)")
    ax2.set_yscale('log')
    ax2.grid(True, which='both', alpha=0.3)

    plt.tight_layout()
    plt.pause(0.1)

    measured_v = []
    measured_i = []
    compliance_hit = False
    compliance_voltage = None
    timestamp_start = datetime.now()

    # Determinar fase actual para cada punto
    def get_phase_name(idx):
        for name, i_start, i_end in phases:
            if i_start <= idx < i_end:
                return name
        return "???"

    try:
        inst.write(":OUTP ON")
        print("  Salida ENCENDIDA")
        time.sleep(0.5)

        for idx, v_set in enumerate(voltages_to_sweep):
            inst.write(f":SOUR:VOLT {v_set:.6f}")
            time.sleep(DELAY_PER_POINT)

            reading = inst.query(":READ?").strip()
            current = float(reading)
            voltage = v_set

            measured_v.append(voltage)
            measured_i.append(current)

            # Compliance check
            if abs(current) >= I_COMPLIANCE * 0.95:
                compliance_hit = True
                compliance_voltage = voltage
                print(f"\n  ⚠ COMPLIANCE alcanzado a V = {voltage:+.3f} V, "
                      f"I = {current*1e3:+.3f} mA")
                print(f"    Deteniendo barrido.")
                break

            # Anunciar cambio de fase
            for name, i_start, i_end in phases:
                if idx == i_start and idx > 0:
                    print(f"\n  → {name} (V = {v_set:+.2f} V)")

            # Actualizar gráfico cada 5 puntos
            if idx % 5 == 0 or idx == n_points - 1:
                v_arr = np.array(measured_v)
                i_arr = np.array(measured_i)

                line1.set_data(v_arr, i_arr * 1e3)
                ax1.relim()
                ax1.autoscale_view()

                abs_i = np.abs(i_arr)
                mask = abs_i > 0
                if np.any(mask):
                    line2.set_data(v_arr[mask], abs_i[mask])
                    ax2.relim()
                    ax2.autoscale_view()

                fig.canvas.draw_idle()
                fig.canvas.flush_events()

            phase_name = get_phase_name(idx)
            pct = (idx + 1) / n_points * 100
            print(f"\r  [{phase_name}] {pct:5.1f}% | V = {voltage:+7.3f} V | "
                  f"I = {current*1e3:+10.4f} mA", end="", flush=True)

        print("\n  Barrido completado.")

    except KeyboardInterrupt:
        print("\n\n  *** Medición interrumpida (Ctrl+C) ***")
    except Exception as e:
        print(f"\n\n  *** ERROR: {e} ***")
    finally:
        inst.write(":SOUR:VOLT 0")
        time.sleep(0.2)
        inst.write(":OUTP OFF")
        print("  Salida APAGADA ✓")

    if len(measured_v) < 2:
        inst.close()
        rm.close()
        return

    # Guardar
    print(f"\n[4/4] Guardando ({len(measured_v)} puntos)...")
    timestamp_end = datetime.now()
    duration_s = (timestamp_end - timestamp_start).total_seconds()
    ts_str = timestamp_start.strftime("%Y%m%d_%H%M%S")
    filename_base = f"IV_{SAMPLE_ID}_completa_{ts_str}"

    metadata = {
        "Muestra": SAMPLE_ID,
        "Tipo": "Diodo zener 1N4742 (Vz=12V) — curva completa",
        "Operador": OPERATOR,
        "Fecha_inicio": timestamp_start.strftime("%Y-%m-%d %H:%M:%S"),
        "Fecha_fin": timestamp_end.strftime("%Y-%m-%d %H:%M:%S"),
        "Duracion_s": f"{duration_s:.1f}",
        "Instrumento": idn,
        "Temperatura": TEMPERATURE,
        "Fase1_fino_directa": f"{V_FINE_FWD_START} a {V_FINE_FWD_STOP} V, paso {V_FINE_FWD_STEP} V",
        "Fase2_grueso": f"{V_COARSE_START} a {V_COARSE_STOP} V, paso {V_COARSE_STEP} V",
        "Fase3_fino_inversa": f"{V_FINE_REV_START} a {V_FINE_REV_STOP} V, paso {V_FINE_REV_STEP} V",
        "I_compliance_A": f"{I_COMPLIANCE:.6e}",
        "NPLC": NPLC,
        "Delay_s": DELAY_PER_POINT,
        "Sensing": "2-wire",
        "Terminales": "frontales (banana)",
        "Compliance_alcanzado": compliance_hit,
        "Compliance_voltage_V": f"{compliance_voltage:.3f}" if compliance_voltage else "N/A",
        "Puntos_medidos": len(measured_v),
        "Notas": NOTES,
    }

    csv_path = os.path.join(OUTPUT_DIR, filename_base + ".csv")
    save_data_csv(csv_path, measured_v, measured_i, metadata)

    if SAVE_PLOT:
        v_arr = np.array(measured_v)
        i_arr = np.array(measured_i)
        line1.set_data(v_arr, i_arr * 1e3)
        ax1.relim()
        ax1.autoscale_view()
        abs_i = np.abs(i_arr)
        mask = abs_i > 0
        if np.any(mask):
            line2.set_data(v_arr[mask], abs_i[mask])
            ax2.relim()
            ax2.autoscale_view()
        png_path = os.path.join(OUTPUT_DIR, filename_base + ".png")
        fig.savefig(png_path, dpi=150, bbox_inches='tight')
        print(f"  Gráfico guardado: {png_path}")

    # Resumen
    print("\n" + "=" * 68)
    print("  RESUMEN")
    print("=" * 68)
    print(f"  Muestra:   {SAMPLE_ID}")
    print(f"  Puntos:    {len(measured_v)}")
    print(f"  Rango V:   {min(measured_v):+.3f} → {max(measured_v):+.3f} V")
    print(f"  Rango I:   {min(measured_i)*1e3:+.4f} → {max(measured_i)*1e3:+.4f} mA")
    if compliance_hit:
        print(f"  ⚠ Compliance alcanzado a {compliance_voltage:+.3f} V")
    print(f"  Duración:  {duration_s:.0f} s")
    print(f"  CSV:       {csv_path}")
    print("=" * 68)

    plt.ioff()
    print("\nCerrá la ventana del gráfico para terminar.")
    plt.show()
    inst.close()
    rm.close()
    print("Fin.")


if __name__ == "__main__":
    main()
