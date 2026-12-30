#!/usr/bin/env python3
"""
=============================================================================
  MEDICIÓN DE CURVA I-V — DIODO ZENER EN DIRECTA
=============================================================================
  Objetivo: Verificar comportamiento del diodo en directa (curva exponencial
            con encendido ~0.6 V) para confirmar que el componente y el 
            contacto eléctrico son correctos.
            
  Dispositivo: Diodo zener, marcado "1E8C", encapsulado DO-41
  
  Conexión (polarización DIRECTA — diodo dado vuelta respecto a inversa):
    - Pata con BANDA (cátodo) → terminal LO (-, banana negra)
    - Pata sin banda (ánodo)  → terminal HI (+, banana roja)
    
  Barrido: 0 → 1.2 V, paso 0.01 V (120 puntos)
  Compliance: 5 mA
  
  Uso: python iv_curve_zener_directa.py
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
#  CONFIGURACIÓN
# =============================================================================

SAMPLE_ID       = "Zener_1E8C_directa"
OPERATOR        = "PI_GammaTracker"
TEMPERATURE     = "ambiente"
NOTES           = "Medición en directa para verificar curva exponencial del diodo."

V_START         = 0.0
V_STOP          = 1.2
V_STEP          = 0.01    # Paso fino para resolver la exponencial

I_COMPLIANCE    = 5e-3    # 5 mA
NPLC            = 1.0
DELAY_PER_POINT = 0.05

OUTPUT_DIR      = "datos_iv_zener_directa"
SAVE_PLOT       = True
VISA_RESOURCE   = None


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
    inst.write(":SOUR:VOLT:RANG 20")  # Rango 20V sobra para 1.2V
    inst.write(":SENS:CURR:RANG:AUTO ON")
    inst.write(f":SOUR:VOLT:ILIM {i_compliance}")
    inst.write(f":SENS:CURR:NPLC {nplc}")
    inst.write(":SOUR:VOLT:RANG:AUTO OFF")
    inst.write(":SOUR:VOLT 0")
    inst.write(":ROUT:TERM FRON")
    inst.write(":SENS:CURR:RSEN OFF")
    print(f"\n  --- Configuración ---")
    print(f"  Fuente: VOLTAJE (rango 20 V) | Medición: CORRIENTE")
    print(f"  Compliance: {i_compliance*1e3:.1f} mA | NPLC: {nplc}")
    print(f"  Sensing: 2-wire | Terminales: frontales")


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
    print("=" * 68)
    print("  CURVA I-V — DIODO ZENER EN DIRECTA")
    print("=" * 68)
    print(f"  Muestra:    {SAMPLE_ID}")
    print(f"  Barrido:    {V_START} → {V_STOP} V, paso {V_STEP*1e3:.0f} mV")
    print(f"  Compliance: {I_COMPLIANCE*1e3:.1f} mA")
    print()
    print("  CONEXIÓN (DIRECTA — inversa a la medición anterior):")
    print("    Pata sin banda (ánodo)  → HI (+, banana roja)")
    print("    Pata con BANDA (cátodo) → LO (-, banana negra)")
    print()
    input("  Presioná Enter para iniciar...")

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    voltages_to_sweep = np.arange(V_START, V_STOP + V_STEP / 2, V_STEP)
    n_points = len(voltages_to_sweep)
    print(f"\n  Barrido: {n_points} puntos")

    # Conectar
    print("\n[1/4] Buscando Keithley 2450...")
    rm = pyvisa.ResourceManager('@py')
    resource = VISA_RESOURCE or find_keithley_2450(rm)
    if resource is None:
        print("\n  *** ERROR: No se encontró el Keithley 2450. ***")
        rm.close()
        return

    inst = rm.open_resource(resource)
    inst.timeout = 10000
    inst.write_termination = '\n'
    inst.read_termination = '\n'
    idn = inst.query("*IDN?").strip()
    print(f"  Instrumento: {idn}")

    print("\n[2/4] Configurando...")
    setup_keithley(inst, V_STOP, I_COMPLIANCE, NPLC)

    # Gráfico
    print("\n[3/4] Iniciando medición...")
    plt.ion()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Curva I-V directa — {SAMPLE_ID} — "
                 f"{datetime.now().strftime('%Y-%m-%d %H:%M')}",
                 fontsize=13, fontweight='bold')

    line1, = ax1.plot([], [], 'b.-', markersize=4, linewidth=0.8)
    ax1.set_xlabel("Voltaje [V]")
    ax1.set_ylabel("Corriente [mA]")
    ax1.set_title("I-V directa (lineal)")
    ax1.grid(True, alpha=0.3)

    line2, = ax2.plot([], [], 'r.-', markersize=4, linewidth=0.8)
    ax2.set_xlabel("Voltaje [V]")
    ax2.set_ylabel("|Corriente| [A]")
    ax2.set_title("I-V directa (log)")
    ax2.set_yscale('log')
    ax2.grid(True, which='both', alpha=0.3)

    plt.tight_layout()
    plt.pause(0.1)

    measured_v = []
    measured_i = []
    compliance_hit = False
    compliance_voltage = None
    timestamp_start = datetime.now()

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

            if abs(current) >= I_COMPLIANCE * 0.95:
                compliance_hit = True
                compliance_voltage = voltage
                print(f"\n  ⚠ COMPLIANCE alcanzado a V = {voltage:.3f} V, "
                      f"I = {current*1e3:.3f} mA")
                break

            if idx % 5 == 0 or idx == n_points - 1:
                v_arr = np.array(measured_v)
                i_arr = np.array(measured_i)

                line1.set_data(v_arr, i_arr * 1e3)  # Mostrar en mA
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

            pct = (idx + 1) / n_points * 100
            print(f"\r  {pct:5.1f}% | V = {voltage:.3f} V | "
                  f"I = {current*1e3:+8.4f} mA", end="", flush=True)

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
    ts_str = timestamp_start.strftime("%Y%m%d_%H%M%S")
    filename_base = f"IV_{SAMPLE_ID}_{ts_str}"

    metadata = {
        "Muestra": SAMPLE_ID,
        "Tipo": "Diodo zener en DIRECTA (verificación)",
        "Marcado": "1E8C, encapsulado DO-41",
        "Operador": OPERATOR,
        "Fecha_inicio": timestamp_start.strftime("%Y-%m-%d %H:%M:%S"),
        "Fecha_fin": timestamp_end.strftime("%Y-%m-%d %H:%M:%S"),
        "Instrumento": idn,
        "Temperatura": TEMPERATURE,
        "V_start_V": V_START,
        "V_stop_V": V_STOP,
        "V_step_V": V_STEP,
        "I_compliance_A": f"{I_COMPLIANCE:.6e}",
        "NPLC": NPLC,
        "Delay_s": DELAY_PER_POINT,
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

    print("\n" + "=" * 68)
    print("  RESUMEN")
    print("=" * 68)
    print(f"  Puntos:   {len(measured_v)}")
    print(f"  Rango V:  {min(measured_v):.3f} → {max(measured_v):.3f} V")
    print(f"  Rango I:  {min(measured_i)*1e3:.4f} → {max(measured_i)*1e3:.4f} mA")
    if compliance_hit:
        print(f"  ⚠ Compliance alcanzado a {compliance_voltage:.3f} V")
    print(f"  CSV:      {csv_path}")
    print("=" * 68)

    plt.ioff()
    print("\nCerrá la ventana del gráfico para terminar.")
    plt.show()
    inst.close()
    rm.close()
    print("Fin.")


if __name__ == "__main__":
    main()
