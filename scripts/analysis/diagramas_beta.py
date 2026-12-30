#!/usr/bin/env python3
"""
DIAGRAMAS EN BLOQUES DE BETA — v1.0 (11/11/2026)
Blanco y negro, letra STIX (GUIA_Estilo_Graficos.md §9), con estilo_pi.py v1.0.

Uso: python diagramas_beta.py <carpeta de salida>

Genera (PDF vectorial + PNG 300 dpi):
  13_fig1_arquitectura        arquitectura v1 tal como se definió el 27/10 (LOG 13)
  BETA_fig1_arquitectura      arquitectura v1 actualizada (tres sensores de temperatura)
  BETA_fig2_diagrama_general  versión genérica para el registro del laboratorio
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib.patches import Rectangle  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estilo_pi as E  # noqa: E402

SALIDA = sys.argv[1]
H = 56                       # alto de cada bloque (unidades del plano: 760 × 648)
GRUESA, FINA = 1.0, 0.6      # pt: contornos de bloques / flechas y zona punteada

# (x, y, ancho) de cada bloque; y crece hacia abajo
BLOQUES = {"pc": (260, 56, 240), "ctrl": (100, 168, 280), "inst": (460, 168, 220),
           "puente": (100, 272, 120), "fuente": (252, 272, 144), "dut": (240, 408, 280),
           "peltier": (200, 480, 360), "disip": (200, 552, 360)}
FLECHAS = [[(320, 112), (320, 140), (240, 140), (240, 168)],      # PC → controlador
           [(440, 112), (440, 140), (570, 140), (570, 168)],      # PC → instrumento
           [(160, 224), (160, 272)],                              # controlador → puente H
           [(252, 300), (220, 300)],                              # fuente → puente H
           [(160, 328), (160, 508), (200, 508)],                  # puente H → Peltier
           [(570, 224), (570, 436), (520, 436)],                  # instrumento → DUT
           [(424, 408), (424, 196), (380, 196)]]                  # sensores → controlador

COMUN = {"puente": ("Puente H", "BTS7960"), "fuente": ("Fuente", "programable, < 6 A")}
VERSIONES = {
    "13_fig1_arquitectura": {
        "pc": ("PC (Python)", "coordina y guarda los datos"),
        "ctrl": ("Arduino UNO", "PID, protecciones y comandos por serie"),
        "inst": ("Keithley 2450", "curvas I-V; voltímetro"),
        "dut": ("SiPM (dispositivo bajo prueba)", "DS18B20 al lado; humedad en la cámara"),
        "peltier": ("Peltier TEC1-12706", "enfría o calienta según el sentido de la corriente"),
        "disip": ("Disipador Foxconn + ventilador", "ventilador a 12 V, siempre encendido"),
        "sensores": "T y humedad", "medicion": "barrido I-V"},
    "BETA_fig1_arquitectura": {
        "pc": ("PC (Python)", "coordina y guarda los datos"),
        "ctrl": ("Arduino UNO", "PID, protecciones y comandos por serie"),
        "inst": ("Keithley 2450", "curvas I-V; voltímetro"),
        "dut": ("SiPM en la breakout (DUT)", r"$T_\mathrm{DUT}$ al costado; humedad en la cámara"),
        "peltier": ("Peltier TEC1-12706", r"enfría o calienta; $T_\mathrm{frío}$ (control del PID)"),
        "disip": ("Disipador Foxconn + ventilador", r"ventilador siempre encendido; $T_\mathrm{caliente}$"),
        "sensores": "sensores", "medicion": "barrido I-V"},
    "BETA_fig2_diagrama_general": {
        "pc": ("PC (Python)", "secuencia de ensayo y registro"),
        "ctrl": ("Controlador térmico", "PID, protecciones y comandos por serie"),
        "inst": ("Instrumento de medición", "SMU, multímetro, osciloscopio…"),
        "dut": ("DUT (dispositivo bajo prueba)", r"$T_\mathrm{DUT}$ al costado; humedad en la cámara"),
        "peltier": ("Peltier", r"enfría o calienta; $T_\mathrm{frío}$ (control del PID)"),
        "disip": ("Disipador", r"ventilador siempre encendido; $T_\mathrm{caliente}$"),
        "sensores": "sensores", "medicion": "medición"},
}


def flecha(ax, pts):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1], ys[:-1], color="k", lw=FINA, solid_capstyle="butt")
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.22", color="k", lw=FINA,
                                shrinkA=0, shrinkB=0))


def rotulo(ax, x, y, texto, ha="left"):
    ax.text(x, y, texto, ha=ha, va="center", fontsize=8)


E.aplicar("tesis")
for nombre, v in VERSIONES.items():
    X0, X1, Y0, Y1 = 30, 700, 44, 616                 # recorte del plano al contenido
    fig, ax = E.figura("tesis", alto=(Y1 - Y0) / (X1 - X0))
    fig.set_constrained_layout(False)
    ax.set_position([0, 0, 1, 1])
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y1, Y0)
    ax.axis("off")
    ax.set_aspect("equal")
    # zona oscura alrededor del DUT
    ax.add_patch(Rectangle((184, 376), 392, 100, fill=False, ls="--", lw=FINA, ec="k"))
    ax.text(192, 392, "Cámara oscura", ha="left", va="center", fontsize=8, style="italic")
    for pts in FLECHAS:
        flecha(ax, pts)
    for clave, (x, y, w) in BLOQUES.items():
        nombre_b, cuerpo = COMUN.get(clave) or v[clave]
        ax.add_patch(Rectangle((x, y), w, H, fc="white", ec="k", lw=GRUESA, zorder=3))
        ax.text(x + w / 2, y + 20, nombre_b, ha="center", va="center", fontsize=9, weight="bold", zorder=4)
        ax.text(x + w / 2, y + 40, cuerpo, ha="center", va="center", fontsize=8, zorder=4)
    rotulo(ax, 280, 128, "USB", "center")
    rotulo(ax, 505, 128, "USB", "center")
    rotulo(ax, 152, 248, "PWM + dirección", "right")
    rotulo(ax, 152, 440, "potencia", "right")
    rotulo(ax, 578, 320, v["medicion"])
    rotulo(ax, 432, 300, v["sensores"])
    E.guardar(fig, nombre, SALIDA, script=__file__)
