#!/usr/bin/env python3
"""
=============================================================================
  MEDICIÓN DE CURVA I-V — DIODO ZENER (validación pre-SiPM)
=============================================================================
  Proyecto: Gamma Tracker — Caracterización de SiPMs
  Objetivo: Validar el setup y procedimiento de medición midiendo un diodo
            zener con V_br conocido (~21-24 V) antes de conectar los SiPMs.
            
  Dispositivo: Diodo zener, marcado "1E8C", encapsulado DO-41
  V_br esperado: 21–24 V (según indicación del director)
  
  Conexión (polarización INVERSA):
    - Pata con BANDA (cátodo) → terminal HI (+) del Keithley (banana roja)
    - Pata sin banda (ánodo)  → terminal LO (-) del Keithley (banana negra)
    
  Instrumento: Keithley 2450 SMU vía USB
  
  Uso: python iv_curve_zener.py
       (no requiere interacción, corre directo)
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
#  CONFIGURACIÓN — LISTA PARA CORRER
# =============================================================================

SAMPLE_ID       = "Zener_1E8C"
OPERATOR        = "PI_GammaTracker"
TEMPERATURE     = "ambiente"
NOTES           = "Validación de setup pre-SiPM. Zener DO-41 marcado 1E8C. Polarización inversa."

# Barrido grueso: 0 → 18 V, paso 1 V
V_COARSE_START  = -0.8
V_COARSE_STOP   = -0.7
V_COARSE_STEP   = 0.1

# Barrido fino: 18 → 26 V, paso 0.05 V
V_FINE_START    = -0.69
V_FINE_STOP     = 15.0
V_FINE_STEP     = 0.01

# Compliance: 5 mA (seguro para un zener; mucho más que para SiPM)
I_COMPLIANCE    = 20e-3

# Temporización
NPLC            = 1.0
DELAY_PER_POINT = 0.05

# Salida
OUTPUT_DIR      = "datos_iv"
SAVE_PLOT       = True
VISA_RESOURCE   = None  # Autodetectar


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


def generate_sweep():
    v_coarse = np.arange(V_COARSE_START, V_COARSE_STOP + V_COARSE_STEP / 2, V_COARSE_STEP)
    v_fine = np.arange(V_FINE_START, V_FINE_STOP + V_FINE_STEP / 2, V_FINE_STEP)
    fine_idx = len(v_coarse)
    return np.concatenate([v_coarse, v_fine]), fine_idx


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
    print("  CURVA I-V — DIODO ZENER (validación pre-SiPM)")
    print("=" * 68)
    print(f"  Muestra:    {SAMPLE_ID}")
    print(f"  Fecha:      {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Compliance: {I_COMPLIANCE*1e3:.1f} mA")
    print()
    print("  CONEXIÓN (verificar antes de continuar):")
    print("    Pata con BANDA (cátodo) → HI (+, banana roja)")
    print("    Pata sin banda (ánodo)  → LO (-, banana negra)")
    print()
    input("  Presioná Enter para iniciar la medición...")
    
    # Directorio de salida
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    
    # Generar sweep
    voltages_to_sweep, fine_idx = generate_sweep()
    n_points = len(voltages_to_sweep)
    print(f"\n  Barrido: {n_points} puntos")
    print(f"    Grueso: {V_COARSE_START}–{V_COARSE_STOP} V, paso {V_COARSE_STEP} V")
    print(f"    Fino:   {V_FINE_START}–{V_FINE_STOP} V, paso {V_FINE_STEP} V")
    
    # Conectar
    print("\n[1/4] Buscando Keithley 2450...")
    rm = pyvisa.ResourceManager('@py')
    resource = VISA_RESOURCE or find_keithley_2450(rm)
    
    if resource is None:
        print("\n  *** ERROR: No se encontró el Keithley 2450. ***")
        rm.close()
        return
    
    print(f"  Conectando a: {resource}")
    inst = rm.open_resource(resource)
    inst.timeout = 10000
    inst.write_termination = '\n'
    inst.read_termination = '\n'
    idn = inst.query("*IDN?").strip()
    print(f"  Instrumento: {idn}")
    
    # Configurar
    print("\n[2/4] Configurando instrumento...")
    setup_keithley(inst, V_FINE_STOP, I_COMPLIANCE, NPLC)
    
    # Preparar gráfico (2 paneles: lineal y log)
    print("\n[3/4] Iniciando medición...")
    plt.ion()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle(f"Curva I-V — {SAMPLE_ID} — {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                 fontsize=13, fontweight='bold')
    
    line1, = ax1.plot([], [], 'b.-', markersize=3, linewidth=0.8)
    ax1.set_xlabel("Voltaje [V]")
    ax1.set_ylabel("Corriente [A]")
    ax1.set_title("I-V (lineal)")
    ax1.grid(True, alpha=0.3)
    
    line2, = ax2.plot([], [], 'r.-', markersize=3, linewidth=0.8)
    ax2.set_xlabel("Voltaje [V]")
    ax2.set_ylabel("|Corriente| [A]")
    ax2.set_title("I-V (log)")
    ax2.set_yscale('log')
    ax2.grid(True, which='both', alpha=0.3)
    
    plt.tight_layout()
    plt.pause(0.1)
    
    # Medir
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
            
            # Compliance check
            if abs(current) >= I_COMPLIANCE * 0.95:
                compliance_hit = True
                compliance_voltage = voltage
                print(f"\n  ⚠ COMPLIANCE alcanzado a V = {voltage:.3f} V, "
                      f"I = {current*1e3:.3f} mA")
                print(f"    Deteniendo barrido.")
                break
            
            if idx == fine_idx:
                print(f"\n  → Inicio fase fina (V = {v_set:.2f} V)")
            
            # Actualizar gráfico cada 5 puntos
            if idx % 5 == 0 or idx == n_points - 1:
                v_arr = np.array(measured_v)
                i_arr = np.array(measured_i)
                
                line1.set_data(v_arr, i_arr)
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
            
            phase = "GRUESA" if idx < fine_idx else "FINA  "
            pct = (idx + 1) / n_points * 100
            print(f"\r  [{phase}] {pct:5.1f}% | V = {voltage:7.3f} V | "
                  f"I = {current:+12.4e} A ({current*1e3:+8.4f} mA)",
                  end="", flush=True)
        
        print("\n  Barrido completado.")
        
    except KeyboardInterrupt:
        print("\n\n  *** Medición interrumpida (Ctrl+C) ***")
    except Exception as e:
        print(f"\n\n  *** ERROR: {e} ***")
    finally:
        print("  Apagando salida...")
        inst.write(":SOUR:VOLT 0")
        time.sleep(0.2)
        inst.write(":OUTP OFF")
        print("  Salida APAGADA ✓")
    
    # Guardar
    if len(measured_v) < 2:
        print("\n  No hay datos para guardar.")
        inst.close()
        rm.close()
        return
    
    print(f"\n[4/4] Guardando datos ({len(measured_v)} puntos)...")
    
    timestamp_end = datetime.now()
    ts_str = timestamp_start.strftime("%Y%m%d_%H%M%S")
    filename_base = f"IV_{SAMPLE_ID}_{ts_str}"
    
    metadata = {
        "Muestra": SAMPLE_ID,
        "Tipo": "Diodo zener (validación pre-SiPM)",
        "Marcado": "1E8C, encapsulado DO-41",
        "Operador": OPERATOR,
        "Fecha_inicio": timestamp_start.strftime("%Y-%m-%d %H:%M:%S"),
        "Fecha_fin": timestamp_end.strftime("%Y-%m-%d %H:%M:%S"),
        "Instrumento": idn,
        "Temperatura": TEMPERATURE,
        "V_coarse": f"{V_COARSE_START}-{V_COARSE_STOP} V, paso {V_COARSE_STEP} V",
        "V_fine": f"{V_FINE_START}-{V_FINE_STOP} V, paso {V_FINE_STEP} V",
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
        # Actualizar gráfico final
        v_arr = np.array(measured_v)
        i_arr = np.array(measured_i)
        line1.set_data(v_arr, i_arr)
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
    print(f"  Muestra:        {SAMPLE_ID}")
    print(f"  Puntos:         {len(measured_v)}")
    print(f"  Rango V:        {min(measured_v):.3f} → {max(measured_v):.3f} V")
    print(f"  Rango I:        {min(measured_i)*1e3:.4f} → {max(measured_i)*1e3:.4f} mA")
    if compliance_hit:
        print(f"  ⚠ Compliance:  alcanzado a {compliance_voltage:.3f} V")
        print(f"    → V_breakdown ≈ {compliance_voltage:.2f} V")
    print(f"  CSV:            {csv_path}")
    if SAVE_PLOT:
        print(f"  PNG:            {png_path}")
    print("=" * 68)
    
    plt.ioff()
    print("\nCerrá la ventana del gráfico para terminar.")
    plt.show()
    
    inst.close()
    rm.close()
    print("Fin.")


if __name__ == "__main__":
    main()
