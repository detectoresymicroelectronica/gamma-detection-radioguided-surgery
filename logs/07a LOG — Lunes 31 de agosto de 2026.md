
## Objetivo del día

Medir pulsos individuales (dark counts) del SiPM MICROFC-60035-SMT en el testbench con agujas de contacto, observándolos en el osciloscopio Rigol DS1204B a través del Fast Output (pin 2).

---

## Contexto

- En LOG 6 (25/08) se descubrió que el SiPM #05 fue destruido por daño térmico durante la soldadura. Quedan 9 dispositivos aptos.
- La PCB breakout no está disponible (pendiente de fabricar una nueva). Se trabaja exclusivamente con agujas de contacto sobre un SiPM sin soldar.
- Configuración física de las agujas: HI → pin 3 (cátodo), LO → pin 1 (ánodo). Esto corresponde a **Config B** (AND9782/D): voltaje positivo aplicado al cátodo.
- El script `bias_sipm_05.py` (creado en LOG 6) fue diseñado para **Config A** (voltaje negativo, PCB). No era compatible con el setup de agujas.

---

## Trabajo realizado

### 1. Intento de medición con punta ×10 en Fast Output

**Setup inicial:**
- Punta ×10 del osciloscopio conectada al cable del pin 2 (Fast Output).
- Pinza de tierra de la punta conectada a la tierra de la caja/setup.
- Bias aplicado con `bias_sipm_05.py` (Config A, voltaje negativo).

**Resultado:** no se observaron pulsos. Solo ruido de fondo.

**Diagnóstico del ruido:**
- Se detectó una oscilación periódica a **~1.18 MHz**, con amplitud de **40–60 mV pico a pico** a 20 mV/div.
- Al conmutar el coupling del osciloscopio a GND, el ruido desapareció completamente → el ruido ingresa por la punta, no es interno del osciloscopio.
- Al apagar el SMU Keithley 2450, algunas componentes de frecuencia desaparecieron, pero no todas → múltiples fuentes de switching contribuyen al ruido.
- Girar la conexión BNC del osciloscopio redujo significativamente el nivel de ruido → confirmación del mecanismo de loop antenna.

**Análisis de la fuente de ruido:**
La frecuencia de ~1.18 MHz es consistente con el oscilador de la fuente switching interna del Keithley 2450 u otras fuentes conmutadas del laboratorio. El cable de tierra de la punta ×10 forma un lazo abierto (loop antenna) cuya área encierra campo magnético variable. Por ley de Faraday, este lazo induce una FEM proporcional al área del lazo y a la derivada temporal del campo. La amplitud del ruido inducido (~40–60 mV) es comparable o mayor que la señal esperada del SiPM (~1–3 mV por PE en Fast Output).

**Problema fundamental de la punta ×10:** la denominación "×10" indica **atenuación ×10**, no amplificación. La punta divide la señal por 10 internamente (mediante un divisor resistivo de 9 MΩ + 1 MΩ del osciloscopio). El osciloscopio compensa multiplicando la lectura por 10, pero la señal eléctrica que llega al ADC es 10× menor. Un pulso de 3 mV se convierte en 0.3 mV en el ADC — invisible a cualquier escala vertical del osciloscopio.

### 2. Descubrimiento del error de polaridad — Polarización en directa

Durante el troubleshooting, al revisar la correspondencia entre las conexiones físicas y el script, se identificó un **error crítico de polaridad**:

| Parámetro | Config A (script) | Config B (agujas, real) |
|---|---|---|
| HI del SMU | Ánodo (pin 1) = −Vbias | **Cátodo (pin 3) = +Vbias** |
| LO del SMU | Cátodo (pin 3) = GND | **Ánodo (pin 1) = GND** |
| V_source | Negativo | **Positivo** |

El script `bias_sipm_05.py` aplicaba tensión **negativa** (Config A), pero las agujas estaban conectadas en Config B. Resultado: el SiPM estaba polarizado **en directa** durante todas las mediciones anteriores de la sesión. En directa no hay avalancha → no hay pulsos. El compliance de 100 µA protegió al dispositivo de daño.

**Este era el motivo principal por el cual no se observaban pulsos**, independientemente del problema de ruido.

### 3. Modificación del script — `bias_sipm_needles.py`

Se creó una copia modificada del script `bias_sipm_05.py` adaptada para Config B (agujas, voltaje positivo).

**Cambios realizados (9 ediciones):**

| # | Ubicación | Cambio |
|---|---|---|
| 1 | Docstring general | Diagrama y descripción actualizados para Config B (agujas) |
| 2 | `setup_instrument` docstring | "Config A" → "Config B (agujas)", voltajes positivos |
| 3 | `ramp_voltage` docstring | Voltajes descritos como positivos |
| 4 | Encabezado en pantalla | `Config B (agujas): cátodo = +Vbias, ánodo = GND` |
| 5 | Diagrama de conexión | Reescrito para setup con agujas y pines (no J1/J2/J3) |
| 6 | **Cálculo de V_source** (línea 541) | `v_source = +(V_BR + v_ov)` en lugar de `-(V_BR + v_ov)` |
| 7 | Etiqueta de V_source | "Config B → positivo" |
| 8 | Check de consistencia aritmética | `abs(v_source - v_bias)` en lugar de `abs(v_source + v_bias)` |
| 9 | Check de signo | Verifica V_source > 0 (error si ≤ 0) en lugar de V_source < 0 |

**Cambio funcional clave:** la línea 541 es la única que afecta el comportamiento eléctrico. Las demás son consistencia en documentación y mensajes de seguridad.

### 4. Verificación de operación del SiPM

Con el script corregido (`bias_sipm_needles.py`) y la polaridad correcta (Config B), se verificó que el SiPM responde correctamente mediante la **lectura de corriente del Keithley**. La corriente medida es consistente con el rango esperado del datasheet para dark current a la temperatura y sobretensión aplicadas.

**Nota:** la verificación fue por corriente DC, no por observación de pulsos individuales.

### 5. Análisis de factibilidad — Medición de pulsos sin amplificador

Se realizó un análisis cuantitativo para determinar si es posible observar pulsos individuales del MicroFC-60035-SMT sin etapa de amplificación, utilizando los datos del datasheet.

#### 5.1 Fast Output con punta ×10

- Amplitud esperada del pulso (1 PE, 50 Ω): ~1–3 mV
- Atenuación de la punta ×10: señal / 10 → ~0.1–0.3 mV en el ADC
- Ruido medido: 40–60 mV pp (loop antenna)
- **SNR << 1 → imposible detectar**

#### 5.2 Fast Output con punta ×1

- Sin atenuación de señal
- Capacitancia de la punta ×1: ~100–150 pF
- Capacitancia del Fast Output del 60035 (datasheet): 48 pF
- La punta carga el nodo con 3× la capacitancia intrínseca → señal severamente degradada
- Pulso ensanchado de ~3.2 ns (intrínseco) a ~20–50 ns
- Amplitud estimada: ~1–5 mV, marginal respecto al ruido

#### 5.3 Standard Output con punta ×1 y R_load

**Datos del datasheet para el MicroFC-60035-SMT:**

| Parámetro | Valor |
|---|---|
| Gain (Vov = 2.5 V) | 3 × 10⁶ |
| Capacitancia ánodo-cátodo | **3400 pF** |
| Microceldas | 18,980 |
| Microcell recharge τ | 95 ns |
| Dark count rate (Vov = 2.5 V) | 1200–3400 kHz |

**Cálculo de amplitud por PE (Standard Output):**

Carga por fotoelectrón:
Q = Gain × e = 3×10⁶ × 1.6×10⁻¹⁹ C = 0.48 pC

Pico de tensión (limitado por la capacitancia terminal):
V_pico ≈ Q / C_d = 0.48 pC / 3400 pF = **0.14 mV**

Este valor es independiente de R_load — la capacitancia terminal de 3.4 nF domina la conversión carga-tensión.

**Comparación con la nota técnica (Figure 16 del datasheet):**
La figura muestra pulsos de ~25 mV para el MicroFC-**10020** (Standard Output, 50 Ω, SMA Board). Las diferencias clave:

| Parámetro | 10020 (figura) | 60035 (nuestro) | Factor |
|---|---|---|---|
| Capacitancia terminal | 50 pF | 3400 pF | **68×** mayor |
| Microceldas | 1,296 | 18,980 | 15× más |
| Gain (Vov = 2.5 V) | 2 × 10⁵ | 3 × 10⁶ | 15× mayor |
| Readout | SMA Board, 50 Ω | Agujas, punta ×1 | — |

El 60035 tiene 15× más ganancia pero 68× más capacitancia. El resultado neto es una señal ~4.5× menor por PE, agravado por la ausencia de terminación 50 Ω y la degradación adicional de la punta.

#### 5.4 Standard Output con R_load = 10 kΩ — Prueba experimental

Se armó el circuito con una resistencia de 10 kΩ intercalada entre pin 1 (ánodo) y SMU LO, con la punta ×1 midiendo la caída de tensión sobre la resistencia.

**Resultado:** ruido de **varios volts**, imposible ver señal.

**Causa:** la resistencia de 10 kΩ convierte cualquier corriente parásita de ground loop en una tensión significativa. Con corrientes de ground loop típicas de laboratorio (~10–100 µA entre osciloscopio y SMU):

V_ruido = I_ground_loop × R_load = 100 µA × 10 kΩ = **1 V**

Con resistencias más bajas (50–100 Ω), el ruido de ground loop se reduce, pero la señal del SiPM (0.14 mV/PE) queda igualmente invisible.

### 6. Conclusión experimental

**La hipótesis de que es posible leer pulsos individuales del MicroFC-60035-SMT sin etapa de amplificación queda descartada.**

La causa fundamental es la **capacitancia terminal de 3400 pF** del 60035 (la mayor de toda la familia C-Series), que limita la conversión carga-tensión a ~0.14 mV por fotoelectrón en Standard Output. En Fast Output, la señal intrínseca es de ~1–3 mV en 50 Ω, pero la carga capacitiva de cualquier punta de osciloscopio (~100–150 pF para ×1, alta impedancia con loop antenna para ×10) degrada la señal por debajo del piso de ruido.

**Para observar pulsos individuales se requiere:**
- **Opción A:** Cable BNC con terminación de 50 Ω en la entrada del osciloscopio, conectado al Fast Output. Señal esperada: ~1–3 mV por PE. Marginal pero posiblemente visible a 1–2 mV/div.
- **Opción B:** Amplificador de transimpedancia (TIA) o amplificador de voltaje, que es la solución estándar para SiPMs de gran área y alta capacitancia como el 60035.

---

## Decisiones técnicas de la sesión

- **Creación de `bias_sipm_needles.py` separado de `bias_sipm_05.py`:** se mantuvo el script original intacto (Config A, PCB) y se creó una copia independiente para Config B (agujas). Esto evita confusión entre configuraciones y permite reutilizar ambos scripts según el setup físico.
- **Verificación de operación por corriente DC:** ante la imposibilidad de ver pulsos, se usó la lectura de corriente del Keithley 2450 como método alternativo de verificación. Es un método válido: la dark current integra el efecto de todas las avalanchas y su valor (centenas de nA a Vov = 2.5 V) confirma que el SiPM opera en modo Geiger.

---

## Lecciones aprendidas

### 1. Punta ×10 = atenuación ×10, no amplificación

La designación "×10" de las puntas de osciloscopio indica que la punta **atenúa** la señal por un factor 10. El osciloscopio compensa en pantalla multiplicando la lectura, pero la señal eléctrica en el ADC es 10× menor, degradando la SNR. Las puntas ×10 están diseñadas para medir señales grandes (centenas de mV a V) con baja carga capacitiva sobre el circuito. Para señales de pocos mV, son la peor opción posible.

### 2. Verificar la correspondencia entre conexión física y script ANTES de medir

El error de polaridad (Config A en script vs Config B en agujas) causó polarización en directa durante toda la primera parte de la sesión. El SiPM no sufrió daño (protegido por compliance de 100 µA), pero el tiempo se perdió. En futuros setups: verificar explícitamente qué pin está conectado a HI y cuál a LO, y confirmar que el signo del voltaje en el script corresponde.

### 3. El MicroFC-60035 requiere amplificación para lectura de pulsos

La capacitancia terminal de 3400 pF del 60035 es 68× mayor que la del 10020 (50 pF). Esto hace que la conversión carga-tensión sin amplificador sea de ~0.14 mV/PE, muy por debajo de cualquier piso de ruido práctico. Las notas técnicas de onsemi que muestran pulsos de decenas de mV sin amplificador (Figure 16 del datasheet) corresponden al 10020, no al 60035.

### 4. Impedancias altas en circuitos de medición amplifican el ruido de ground loop

Una R_load de 10 kΩ en el camino de señal convierte corrientes parásitas de ground loop (~µA) en tensiones de volts. Para mediciones en entornos con múltiples instrumentos conectados a tierra, las impedancias del circuito de señal deben ser lo más bajas posible (50 Ω idealmente).

---

## Scripts utilizados / generados

| Script | Función | Estado |
|---|---|---|
| `bias_sipm_05.py` | Bias DC Config A (PCB, voltaje negativo) | Sin cambios — es la referencia para Config A |
| `bias_sipm_needles.py` | Bias DC Config B (agujas, voltaje positivo) | **Nuevo** — adaptado de `bias_sipm_05.py` con 9 ediciones |

---

## Pendientes del LOG anterior (25/08) — estado

- [ ] ~~Soldar un nuevo SiPM en la PCB breakout~~ → pendiente (no se dispone de PCB nueva aún)
- [ ] Reintentar medición de pulsos → **BLOQUEADO**: requiere amplificador o cable BNC + 50 Ω
- [ ] Repetir medición de drift temporal con SiPM soldado en PCB → pendiente
- [ ] Escribir sketch de Arduino para logging de temperatura → pendiente
- [ ] Armar el setup térmico completo y ejecutar Tarea 3 → pendiente
- [ ] Consultar al director sobre el comportamiento no lineal del drift temporal → pendiente
- [ ] Verificar dimensiones del footprint de SnapEDA → pendiente
- [x] Definir modelo del amplificador RF para fast output → **relevancia elevada** tras los resultados de esta sesión

---

## Pendientes

- [ ] **PRIORITARIO: Conseguir cable BNC + terminador 50 Ω** para probar Fast Output con terminación adecuada (señal esperada: ~1–3 mV/PE)
- [ ] **PRIORITARIO: Definir y conseguir amplificador** (TIA o amplificador de voltaje) para el readout del 60035
- [ ] Adaptar `bias_sipm_needles.py` al dispositivo específico que se esté usando (cambiar V_BR, DEVICE_ID)
- [ ] Fabricar nueva PCB breakout y soldar SiPM con perfil térmico correcto (≤250 °C, ≤10 s)
- [ ] Repetir medición de drift temporal con SiPM soldado en PCB
- [ ] Escribir sketch de Arduino para logging de temperatura (`temp_logger.ino`)
- [ ] Armar setup térmico completo y ejecutar Tarea 3 (dV_br/dT)
- [ ] Consultar al director sobre el comportamiento no lineal del drift temporal
- [ ] Verificar dimensiones del footprint de SnapEDA contra plano mecánico oficial

---

## Referencias consultadas

- **DataSheet MICROC-SERIES/D** (onsemi, Rev. 9, Feb. 2022) — Table 1: capacitancia terminal (3400 pF para 60035), gain, dark count rate, Fast Output timing. Figure 16: pulse response del 10020 (Standard Output, 50 Ω, SMA Board).
- **AND9782/D** — Biasing and Readout of ON Semiconductor SiPM Sensors. Configuraciones A y B, diagrama de conexión.

---

*Log generado al finalizar la sesión del 31 de agosto de 2026.*
