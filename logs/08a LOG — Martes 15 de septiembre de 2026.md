
> [!NOTE]
> Este registro cubre la discusión de la electrónica de amplificación entre el 15 y el 22 de septiembre, que no tenía LOG propio. Lo reconstruí el 21/10/2026 a partir de mis notas de la reunión, los mails de Chernov, el chat de trabajo y los tres documentos de la época. Orden real: LOG 8 (14/09) → **8a (15–22/09)** → LOG 9 (23/09).

## Sesión de análisis: opciones de electrónica de amplificación para el MICROFC-60035-SMT y elección de la topología

**Tipo:** revisión bibliográfica, reunión con el director y análisis de circuitos. Primeras simulaciones en LTspice. Sin trabajo experimental.

---

## Objetivo

Definir con qué electrónica leer el SiPM. Para eso, evaluar las alternativas de amplificación, decidir qué salida del SiPM usar y llegar a un primer circuito simulado que sirva de base para una placa de evaluación.

---

## Contexto

- **LOG 7a (31/08):** sin amplificación no se pueden ver pulsos individuales del 60035. La capacidad de 3400 pF limita la señal a ~0,14 mV/PE en la salida estándar.
- **LOG 7 (09/09):** la placa BGA614 ×100 de Lara funciona: se ven pulsos de fotón individual por la **salida rápida**.
- **Propuesta del PI:** el objetivo 1 pide espectros de altura de pulso para separar los fotones de 511 keV de los dispersados. Eso requiere medir la **carga total** de cada evento, no solo detectarlo.

---

## 1. Pautas de la reunión con José y el jefe de comunicaciones ópticas

La idea es tener **dos o tres circuitos para probar**. Evaluar a fondo estas alternativas, implementarlas, medirlas y decidir cuál conviene es una parte importante de la tesis.

| Pauta | Detalle |
|---|---|
| Circuito con opamp rápido | **Obligatorio:** el que me pasó Chernov |
| Corrección térmica | En una plaquita aparte con jumper, para probarla sola y junto con la amplificación. Lo más sencilla posible |
| SMA | No se mandan a soldar: los soldamos en el laboratorio para bajar costos |
| Protecciones | Resistencias de protección que vengan de fábrica y que se puenteen (o se saquen) cuando esté verificado que los amplificadores no se queman. La placa de Lara es muy sensible a descargas |
| Impedancia de entrada | Analizar, para la salida rápida y para la estándar, si conviene que el preamplificador se vea como amperímetro (baja impedancia) o como voltímetro (alta impedancia) |
| Uso de los pulsos | Los pulsos largos van a ser para espectroscopía |

**Mis notas de la reunión:**
- Hay tres opciones a grandes rasgos: amplificador de RF, amplificador de tensión (Z_in alta, tipo voltímetro) y amplificador de transimpedancia (Z_in ≈ 0, tipo amperímetro). Hay que ver cuál conviene para cada salida, con su corrección de temperatura, pros y contras.
- Considerar opamps bien rápidos: ADA4895 contra OPA357 y BGA614.
- Fui a preguntar a comunicaciones ópticas qué amplificadores se usan en la lectura de señales ópticas. Me recomendaron revisar las soluciones de **Analog Devices** y prestarle atención al **circuito de quenching**.
- Corrección de temperatura: el circuito del Open Gamma parece demasiado complejo. Evaluar un zener como referencia de deriva térmica para armar algo más simple.

---

## 2. Antecedentes revisados

| Circuito | Origen | Salida del SiPM | Topología | Estado |
|---|---|---|---|---|
| BGA614 ×100 | Lara (Torletti, 2025) | Rápida | 2 MMIC de RF en cascada, Z_in ≈ 50 Ω | Fabricado y probado (LOG 7) |
| TIA con ADA4895 | Chernov (comunicación personal) | Rápida, en su simulación | Transimpedancia, R_F = 3,3 kΩ, C_F = 2,4 pF | Simulación de LTspice con su modelo del SiPM |
| OPA357 | Open Gamma Detector Rev 4.2 | Estándar | R_load = 1 kΩ + inversor ×10 + detector de pico | Open source, con resultados publicados |
| Amp. de tensión ×20 + diferencial | CLEANDEM (Rossi et al., 2023) | Estándar (cátodo, acople capacitivo) | Amplificador de tensión, filtro de 1 MHz | Publicado: mismo SiPM, 7,2 % FWHM a 662 keV con CsI(Tl) |
| TIA + inversor | Dixon et al. (2023) | Estándar | Dos etapas, compensación térmica con zener | Publicado |

El análisis completo está en `EVB-TIA_comparacion_de_amplificadores.md`.

---

## 3. Salida rápida vs salida estándar

| | Salida rápida (pin 2) | Salida estándar |
|---|---|---|
| Capacidad (datasheet, Tabla 1) | 48 pF (terminal rápido–cátodo) | **3400 pF** (ánodo–cátodo) |
| Duración del pulso | Pocos ns | ~100–500 ns |
| Información | Derivada de la señal (timing) | Carga total (energía) |
| Uso | Coincidencias, timing | **Espectroscopía** |

**Primer mail de Chernov:** no planean usar la salida rápida en sus trabajos futuros por las distorsiones de la forma de onda con señales de luz largas. Me compartió el circuito de LTspice de la salida rápida y recomendó que las pistas entre el SiPM y el opamp sean lo más cortas posible.

**Conclusión:** para el objetivo 1 del PI, la señal principal es la **salida estándar**. La salida rápida queda para timing.

> [!WARNING]
> En parte del chat de trabajo, Claude invirtió las capacidades de las dos salidas: puso 48 pF para la estándar y 3400 pF para la rápida. El origen probable es el modelo de Chernov, donde el nodo de 3400 pF está etiquetado `Fast_out`. Las corregí a mano en `EVB-TIA_comparacion_de_amplificadores.md`; por eso el documento tiene saltos entre secciones, y en dos lugares quedó el valor invertido (ver la nota de erratas del documento). Lo correcto, según la Tabla 1 del datasheet, es lo de la tabla de arriba. La simulación del LOG 9 y la EVB-TIA usan los 3400 pF en la entrada del TIA.

---

## 4. Las tres alternativas

| | Circuito 1 | Circuito 2 | Circuito 3 |
|---|---|---|---|
| Salida | Estándar | Estándar | Rápida |
| Topología | TIA (amperímetro) | R_s + LNA de 50 Ω | LNA de RF |
| Candidatos | ADA4895, OPA855, OPA814, LTC6268 | ADL5536, TRF37C73, BGA614 | BGA614 (Lara), módulos Mini-Circuits |
| Uso | Espectroscopía | Espectroscopía | Timing |

**Amperímetro o voltímetro en la salida estándar:**
- Con R_load (voltímetro), la resistencia integra la corriente, pero la tensión sobre ella cambia la sobretensión durante el pulso. Además, con 3400 pF forma una constante de tiempo larga: con 1 kΩ, como en el Open Gamma, τ = 3,4 µs, mucho más que los 40 ns del LYSO.
- Con TIA (amperímetro), el SiPM ve una tierra virtual: la sobretensión no se modifica durante el pulso y la conversión corriente-tensión la define R_F.

**El problema del ruido:** con 3400 pF en la entrada, la ganancia de ruido del TIA es alta, así que el parámetro crítico del opamp es su **ruido de tensión** (e_n).

---

## 5. Elección: TIA con ADA4895 sobre la salida estándar

### 5.1 Topología: TIA

1. **Validación de Chernov.** En su segundo mail me confirmó que el ADA4895 funciona estable con ganancias mayores a 10.
2. **Es uno de los dos esquemas de onsemi.** La AND9782/D plantea dos formas de leer la salida estándar: con un TIA (Fig. 13) o con una resistencia de sensado (Fig. 14), sin preferir ninguna. El TIA no tiene la desventaja de la resistencia de sensado: la tensión sobre ella modifica la sobretensión durante el pulso (§4).
3. **Estándar en comunicaciones ópticas.** El TIA es la topología habitual de los receptores ópticos, que es lo que me sugirieron revisar en comunicaciones ópticas.

### 5.2 Opamp: ADA4895

- Es el que validó Chernov.
- Tiene el ruido de tensión más bajo entre los candidatos (1 nV/√Hz), que es lo que más importa con 3400 pF en la entrada.
- Es de Analog Devices: el modelo funciona nativo en LTspice.

**Los otros candidatos no se simularon.** El OPA855 y el OPA814 son de Texas Instruments y sus modelos no están en LTspice (vienen en formato TINA-TI y hay que convertirlos). Antes de perder tiempo con eso, avancé con el ADA4895, que tenía todas las de ganar por las razones de arriba. El LTC6268 quedó descartado como TIA principal por ruido: 4,3 nV/√Hz contra 1 nV/√Hz del ADA4895.

### 5.3 Los circuitos 2 y 3 no se descartaron

Elegí empezar por el TIA por las razones de arriba, pero las otras dos topologías siguen siendo alternativas válidas. El circuito 3 ya existe: es la placa de Lara, que queda como referencia para comparar.

---

## 6. Evolución del circuito simulado

### 6.1 Plan de simulaciones (15/09)

Armé un plan en fases para los tres circuitos: preparar el modelo de Chernov, importar los opamps, adaptar el TIA a la salida estándar y comparar. Está en `Plan_Simulaciones_Amplificacion_SiPM.md`.

### 6.2 Primer circuito: TIA + inversor en Configuración B (21/09)

- Bias positivo en el cátodo y lectura por el **ánodo**: el pulso sale positivo, el TIA lo invierte y hace falta una **segunda etapa** inversora para que quede positivo.
- Dos ADA4895 con alimentación simple de 5 V y Uref = 2,5 V:
  - TIA: R_F = 3,3 kΩ, C_F = 2,4 pF;
  - inversor: 15 kΩ / 4,7 kΩ (ganancia ≈ −3,2), C_F = 1,2 pF. Llegué a esos valores iterando hasta que dejó de oscilar.
- Resultado: ~38 mV por fotoelectrón (PE) a la salida. Cambiando la resistencia entre etapas y la realimentación del inversor llegué a ~270 mV/PE.
- Detalle en `Diseno_Circuito_TIA_Inversor_StandardOutput.md`.

### 6.3 Segundo mail de Chernov

- El ADA4895 funciona estable con ganancias mayores a 10.
- Están desarrollando un circuito que toma la señal por el **cátodo**, con el ánodo a tensión negativa.
- Si el cable entre el SiPM y el amplificador supera los ~50 cm, conviene un buffer de ganancia baja (1–2). En nuestra placa no aplica, porque van juntos.

### 6.4 Configuración de bias (AND9782/D)

- **Polaridad:** lectura por ánodo → pulso positivo; lectura por cátodo → pulso negativo. Como el TIA invierte, leyendo por cátodo alcanza **una sola etapa** para tener el pulso positivo.
- **Para la salida estándar, la nota no prefiere ninguna configuración.** La ventaja de A y B es solo para el timing de la salida rápida, que no uso.
- **Configuración D** (la de Chernov: lectura por cátodo, ánodo a −V_bias): ahorra la segunda etapa, pero necesita una fuente de bias negativa.

### 6.5 Qué queremos del circuito

- Con ~2500 PE por gamma de 511 keV (estimación), 270 mV/PE satura el opamp. Esa ganancia sirve para ver fotones individuales (calibración con cuentas oscuras), no para espectroscopía.
- **Conclusión:** antes de seguir iterando hay que fijar el objetivo. Separé los parámetros fijos (SiPM, centellador, energía) de los que puedo elegir (R_F, C_F, número de etapas, configuración de bias, ensanchamiento del pulso) y de las métricas a registrar (amplitud por PE, amplitud a 511 keV, ancho de banda, ancho del pulso, rango dinámico). De ahí salen los criterios C1–C4 del LOG 9.
- El ADC y el procesamiento todavía no están definidos. La idea es dejar anotado qué etapa de amplificación hace falta para cada opción de muestreo.

### 6.6 Paso a la Configuración C de una etapa (→ LOG 9)

**Por qué una sola etapa:** al simular se vio que con una etapa debía bastar. Con dos etapas la ganancia sobra: 270 mV/PE satura a 511 keV (§6.5). Con una sola etapa y el banco de R_F, el fotopico de 511 keV queda dentro del rango del opamp y el fotoelectrón individual se sigue viendo sobre el ruido (SNR ≈ 7 con R_F = 2,2 kΩ). Los resultados están en el LOG 9 (§6).

Me quedé con **una sola etapa** leyendo por cátodo, como en D, pero **sin fuente negativa**: +V_bias → R_S → cátodo, ánodo a masa y lectura del cátodo con un capacitor de acople. Es la Configuración C del LOG 9, que es la que se fabricó en la EVB-TIA v0.

---

## Decisiones

| Decisión | Motivo |
|---|---|
| Leer la **salida estándar** | Tiene la carga total → energía. Chernov desaconseja la salida rápida para pulsos largos |
| Topología **TIA** | Validación de Chernov, uno de los dos esquemas de la AND9782/D (sin la desventaja de la resistencia de sensado), estándar en receptores ópticos |
| Opamp **ADA4895** | Validado por Chernov, el e_n más bajo, modelo nativo en LTspice |
| Circuitos 2 y 3 | **No descartados**: quedan como alternativas. La placa de Lara es la referencia |
| Opamps de TI sin simular | Sus modelos no están en LTspice; el ADA4895 ya cumplía |
| De dos etapas (B) a una (lectura por cátodo) | La simulación mostró que una etapa alcanza; además, menos componentes y pulso positivo con un solo opamp |
| Fijar objetivos antes de iterar la ganancia | La ganancia que resuelve fotones individuales satura con 511 keV |
| Corrección térmica en plaquita aparte | Pauta de la reunión. Se diseña después de medir dV_br/dT (Tarea 3) |

---

## Pendientes

- [x] Definir el rango de ganancia para espectroscopía → LOG 9 (banco de R_F).
- [x] Pasar a una etapa sin fuente negativa → LOG 9 (Configuración C).
- [ ] Evaluar los circuitos 2 (R_s + LNA) y 3 (LNA en la salida rápida).
- [ ] Circuito de corrección térmica (zener o NTC), después de la Tarea 3.
- [ ] Conseguir la cita completa del paper de Chernov (2022) con el modelo del SiPM.
- [ ] Circuito de quenching: sugerencia de comunicaciones ópticas, sin investigar todavía.
- [ ] Definir el ADC y el procesamiento, y con eso la etapa de conformación del pulso.

---

## Archivos

> [!IMPORTANT]
> Los documentos de soporte de esta etapa están en `logs/`:
> - `EVB-TIA_comparacion_de_amplificadores.md` (15/09): comparación de topologías y salidas;
> - `Plan_Simulaciones_Amplificacion_SiPM.md` (15/09): plan de simulaciones;
> - `Diseno_Circuito_TIA_Inversor_StandardOutput.md` (21/09): circuito de dos etapas en Configuración B.
>
> Cada uno tiene al principio una nota de erratas de la revisión del 21/10.

- Simulación local de LTspice: `SiPM_TIA_ADA4895.asc` (modelo de Chernov + TIA + inversor).

## Referencias

- Chernov, D. (Moscow State University). Comunicación personal (dos mails), septiembre de 2026. Modelo SPICE del SiPM y circuito TIA con ADA4895.
- onsemi, AND9782/D, Rev. 3 — *Biasing and Readout of ON Semiconductor SiPM Sensors*.
- onsemi, MICROC-SERIES/D, Rev. 9 (Tabla 1: capacidades).
- Torletti Daniluk, L. (2025). *Gamma Tracker*. Tesis de grado, Instituto Balseiro.
- Rossi, F. et al. (2023). *Sensors*, 23, 4210 (CLEANDEM).
- Dixon, N. E. J. et al. (2023). *Sensors*, 23, 4053.
- OpenGammaProject: Open Gamma Detector Rev 4.2 y Mini-SiD Rev 4.1 (GitHub).
- Hojas de datos: ADA4895-1, OPA357, LTC6268, BGA614.
