# 23 LOG — Miércoles 30 de diciembre de 2026

## Análisis de la campaña con F-18 en INTECNUS: espectro, altura y área, umbral, largo del cristal, distancia, direccionalidad y tiempo de integración

**Tipo:** análisis de datos (26, 27 y 30/12). No hay mediciones nuevas. Los datos son los de la campaña del 20/11, que medimos con Lara Torletti en el marco de su tesis de maestría.
**Continúa:** LOG 22 (campaña y análisis exploratorio).

**Estado al cierre:** se analizó toda la campaña desde los .trc, salvo el fantoma NEMA. La placa resuelve el fotopico de 511 keV del F-18 con una FWHM de 11.79 ± 0.05 % (GSO de 6 mm, sin tungsteno). La altura del pulso es proporcional al área y resuelve 0.89 ± 0.06 puntos peor. Un umbral en 400 keV conserva todo el fotopico, e integrar hasta 150 ns después del trigger da la misma resolución que integrar hasta 400 ns. Las cuentas bajan con la distancia como K/(r + δ)², con K proporcional al largo del cristal. Con el tungsteno, el detector discrimina cerca del frente pero no al costado, donde el blindaje no llegaba al fondo del cristal.

---

## 1. Objetivo

Analizar los datos de INTECNUS de cero, con un método único para toda la campaña, y convertirlos en resultados para la tesis, las charlas del ICTP y de EAMTA y mi charla de avance. No se usó la reducción ni el exploratorio del LOG 22.

Preguntas:

- ¿La placa reconstruye el espectro del F-18?
- ¿Da lo mismo medir la altura o el área del pulso? De eso depende si se construye un integrador o alcanza con un trigger a una altura suficiente.
- ¿Dónde poner el umbral y hasta cuándo integrar?
- ¿Qué cambia con el largo del cristal?
- ¿Cómo responde el detector con la distancia, la posición, el ángulo y el blindaje?

## 2. Datos

| Serie | Carpeta | Cristal | Tungsteno | Archivos | Hora |
|---|---|---|---|---|---|
| Distancia, mañana | `01_distancia_GSO_20mm_manana` | 20 mm | No | 85 | 11:10 a 12:01 |
| Distancia | `02_distancia_GSO_15mm` | 15 mm | No | 217 | 12:33 a 13:38 |
| Distancia | `03_distancia_GSO_20mm` | 20 mm | No | 270 | 13:44 a 14:51 |
| Distancia | `04_distancia_GSO_6mm` | 6 mm | No | 237 | 15:04 a 15:39 |
| Lateral | `05_lateral_GSO_6mm_blindado` | 6 mm | Sí | 176 | 16:02 a 16:37 |
| Frente y costado | `06_frente_y_costado_GSO_6mm_blindado` | 6 mm | Sí | 135 | 16:39 a 16:52 |
| Angular | `07_angular_GSO_6mm_blindado` | 6 mm | Sí | 221 | 16:59 a 17:27 |
| Fantoma NEMA | `08_fantoma_NEMA_GSO_6mm` | 6 mm | No | 181 | 17:33 a 18:06 |
| Distancia y lateral | `09_distancia_y_lateral_GSO_12mm_blindado` | 12 mm | Sí | 236 | 18:33 a 19:31 |

Son 1758 archivos .trc y 17.5 GB. Los nombres de las carpetas son los de la carpeta ordenada, y el LOG 22 usa los anteriores.

- **Los datos no se modificaron.** Se calculó la huella SHA-256 de cada .trc antes del análisis y se repitió el 27/12, y las 1758 son iguales.
- **El setup es el del LOG 22:** EVB-TIA v0, MICROFC-60035-SMT, V_bias = 27.219 V, R_F = 216 Ω, LeCroy en modo SEQUENCE con 1000 segmentos de 1 µs por archivo.

### 2.1 Actividad de la fuente

Se usaron dos viales. La actividad sale de cuatro lecturas del activímetro para cada uno, llevadas a las 13:00 con el semiperíodo de 109.77 min.

| Vial | Cristales | Lecturas (µCi) | A las 13:00 | Desvío entre lecturas |
|---|---|---|---|---|
| 1 | 15 y 20 mm | 1307 (10:25), 882 (11:19), 732 (11:47), 561 (12:34) | 17.5 MBq | 2.8 % |
| 2 | 6 y 12 mm | 892 (13:45), 574 (14:56), 283 (16:47), 106.2 (19:23) | 44.0 MBq | 0.4 % |

### 2.2 Calidad de los datos

En la revisión general de toda la campaña quedaron 1685 archivos y 1 682 013 pulsos limpios. No se usaron los siguientes:

- 11 archivos incompletos, cortados al grabarse.
- 5 archivos con menos de 1000 pulsos.
- Los de 10 cm de la mañana, que tienen la señal recortada (LOG 22).
- 20 archivos con una tasa muy distinta de la de su punto. En 14 hay ráfagas de disparos separados por menos de 100 µs, de pocos milivolts y con muy pocos pulsos de 511 keV.

Además se vio lo siguiente:

- **Trigger:** según las capturas del osciloscopio que se pudieron leer (48 de 76), fue de 10.5 mV hasta las 15:14, de 10 mV desde las 15:17 y de 12 mV desde las 16:59.
- **Ruido:** en el primer cambio se pasó de 50 a 100 mV/div, y el ruido por muestra subió de aproximadamente 1.6 a 4.2 mV. Desde ahí hay disparos de ruido en los puntos con pocas cuentas. Quedan por debajo de 100 keV.
- **Estabilidad:** el fotopico se mueve entre 2 y 5 % dentro de cada montaje. En el cristal de 20 mm fue 10 % más alto a la mañana que a la tarde (16.95 y 15.40 V·ns).
- **Superposición:** los pulsos descartados por tener otro encima son 1.6 % en el peor punto y menos de 0.5 % en casi todos.

Cada figura indica si además se dejó algún archivo afuera.

## 3. Método

| Paso | Criterio |
|---|---|
| Tiempo | Se cuenta desde el trigger |
| Base | Media de −490 a −60 ns, pulso por pulso |
| Área | Integral de −50 a +400 ns, en V·ns |
| Altura | Máximo entre −20 y 200 ns, con una media móvil de 10 ns |
| Pulso limpio | Sin otro pulso antes ni después y sin tocar el límite del osciloscopio |
| Fotopico | Ajuste por máxima verosimilitud de un pico con distinto ancho a cada lado, más un escalón y una constante |
| Escala de energía | Fotopico de cada punto en 511 keV y recta por cero. Es un solo punto de calibración |
| Cuentas | En cuentas/s/MBq, corregidas por tiempo muerto (1.32 µs por pulso) y por decaimiento |
| Errores | Remuestreo de archivos completos, salvo donde se indica |

Decisiones sobre el método:

- **Se compara siempre en la misma condición.** Misma distancia y todos con tungsteno o todos sin tungsteno.
- **Las cuentas se normalizan por actividad,** ya que hubo dos viales y la fuente decae durante la campaña.
- **Para los rayos X del tungsteno se usan sólo las mediciones de distancia,** sin las angulares ni el fantoma.
- **El fantoma queda afuera** por ahora.

## 4. Resultados

### 4.1 Espectro del F-18, con y sin tungsteno

![Espectro dividido por el fotopico](../docs/images/logs/23_fig1_espectro_F18_por_fotopico.png)

*Figura 1. Espectro del F-18 con el cristal de 6 mm, con y sin tungsteno. Suma de las mediciones a 2.5, 5 y 15 cm. Cada espectro está dividido por las cuentas de su fotopico y multiplicado por 100, por lo que compara la forma y no cuántas cuentas se pierden.*

| | Pulsos | Cuentas del fotopico | Pico de rayos X / fotopico | Significancia |
|---|---|---|---|---|
| Con tungsteno | 85 856 | 22 107 | 0.109 ± 0.008 | 13σ |
| Sin tungsteno | 92 528 | 21 515 | 0.008 ± 0.007 | 1.3σ |

- **El fotopico de 511 keV está resuelto,** con y sin tungsteno.
- **Con tungsteno aparece un pico en 53.7 ± 0.7 keV.** Se ve en las tres distancias (11.0σ a 2.5 cm, 9.6σ a 5 cm y 4.2σ a 15 cm). Sin tungsteno no aparece. Es compatible con los rayos X K del tungsteno (58 a 67 keV), aunque queda entre 4 y 5 keV por debajo de Kα.
- **El cociente depende del ajuste.** Con otros fondos y zonas va de 0.08 a 0.12, y la significancia, de 9 a 17σ. La posición va de 53.6 a 54.6 keV.
- **Por cada cuenta del fotopico, con tungsteno hay 32 % menos de cuentas entre 150 y 210 keV,** la zona de la retrodispersión. Por distancia es 19 % a 2.5 cm, 33 % a 5 cm y 41 % a 15 cm.

![Espectro por unidad de actividad](../docs/images/logs/23_fig2_espectro_F18_por_actividad.png)

*Figura 2. Los mismos espectros en cuentas por segundo y por MBq, a (a) 2.5, (b) 5 y (c) 15 cm. Cada panel tiene su propia escala vertical.*

| Distancia (cm) | Fotopico, con / sin tungsteno (440 a 640 keV) | Retrodispersión, con / sin tungsteno (150 a 210 keV) |
|---|---|---|
| 2.5 | 0.47 | 0.35 |
| 5 | 1.01 | 0.67 |
| 15 | 1.20 | 0.72 |

- **A 15 cm hay 20 % más de fotopico con tungsteno que sin él.** La causa está abierta. Son series distintas y no está registrado si la distancia se midió desde el mismo punto en las dos.
- **Por eso no se puede decir cuánto frena el tungsteno de frente** con estos datos.

### 4.2 Altura o área del pulso

![Altura contra área](../docs/images/logs/23_fig3_altura_vs_area.png)

*Figura 3. Energía de cada pulso según su área y según su altura, con el cristal de 6 mm sin tungsteno. Son 233 419 pulsos, de las ocho distancias. El color es la cantidad de pulsos en cada celda de 5 × 5 keV. A los costados, los dos espectros.*

| | Área | Altura |
|---|---|---|
| FWHM a 511 keV | 11.79 ± 0.05 % | 12.67 ± 0.09 % |

- **La altura es proporcional al área.** Entre 75 y 575 keV, el cociente entre las dos se aparta menos de 1 %.
- **El área resuelve mejor,** por 0.89 ± 0.06 puntos de FWHM.
- **Para separar por encima o por debajo de 400 keV dan casi lo mismo.** Clasifican igual el 99.7 % de los pulsos.

### 4.3 Umbral

![Umbral](../docs/images/logs/23_fig4_umbral.png)

*Figura 4. Fotopico que se conserva (violeta) y parte de las cuentas que es fotopico (verde), según el umbral de altura. La línea es el promedio de las ocho distancias y la banda va del valor más bajo al más alto. No es una barra de error. La línea punteada es el mismo corte en área.*

| Umbral | Fotopico que se conserva | Cuentas que son del fotopico |
|---|---|---|
| 200 keV (122 mV) | 100.0 % | 39.7 % (35.2 a 46.4) |
| 300 keV (183 mV) | 100.0 % | 63.2 % (59.1 a 68.4) |
| 400 keV (244 mV) | 100.0 % | 84.2 % (82.0 a 88.2) |
| 440 keV (268 mV) | 98.7 % (98.2 a 99.1) | 89.0 % (87.2 a 91.9) |
| 480 keV (293 mV) | 81.9 % (79.7 a 84.0) | 92.8 % (91.1 a 94.6) |

- **Un umbral en 400 keV conserva todo el fotopico,** y el 84 % de lo que se cuenta es fotopico.
- **La banda verde es ancha con umbrales bajos** porque las cuentas de baja energía pesan más cuanto más lejos está la fuente. Por cada cuenta sobre 400 keV hay 2.72 sobre 100 keV a 2.5 cm, y 4.05 a 35 cm.
- **Los mV valen para este cristal,** V_bias = 27.219 V y R_F = 216 Ω.

### 4.4 Largo del cristal

![Cristales](../docs/images/logs/23_fig5_cristales.png)

*Figura 5. Espectro del F-18 a 15 cm, de frente, con cristales de distinto largo. (a) Sin tungsteno. (b) Con tungsteno.*

| Condición | Cristal (mm) | FWHM a 511 keV | Fotopico (cuentas/s/MBq) | Área del fotopico (V·ns) |
|---|---|---|---|---|
| Sin tungsteno | 6 | 12.0 ± 0.3 % | 11.9 ± 0.2 | 45.9 |
| Sin tungsteno | 15 | 18.1 ± 0.7 % | 26.8 ± 0.4 | 29.0 |
| Sin tungsteno | 20 | 18.6 ± 0.6 % | 32.8 ± 0.6 | 15.3 |
| Con tungsteno | 6 | 11.7 ± 0.3 % | 14.5 ± 0.3 | 45.6 |
| Con tungsteno | 12 | 16.1 ± 0.5 % | 30.7 ± 0.4 | 34.7 |

- **El cristal de 6 mm es el que mejor resuelve y los más largos cuentan más.** Sin tungsteno, el de 20 mm cuenta 2.8 veces más que el de 6 mm.
- **El área del fotopico es menor en los cristales más largos,** dentro de cada condición. Hay un solo cristal de cada largo y no se midió cuánto cambia la luz al volver a montar el mismo, por lo que no se puede atribuir al largo.
- **La FWHM no alcanza para elegir el cristal,** ya que el que mejor resuelve es el que menos cuenta.
- **El fotopico del cristal de 15 mm tiene una cola hacia energías altas.** La causa está abierta. El ajuste no la describe, así que en esta figura la FWHM se lee directo en el espectro, con el mismo método en los cinco.
- **El de 12 mm sólo se compara con el de 6 mm con tungsteno,** porque no se midió sin él.

### 4.5 Distancia

![Distancia](../docs/images/logs/23_fig6_distancia.png)

*Figura 6. (a) Cuentas del fotopico contra la distancia, sin tungsteno, con los cristales de 6, 15 y 20 mm. (b) Lo medido dividido por el ajuste. (c) δ contra el largo.*

El ajuste es K/(r + δ)², donde r es la distancia anotada.

- **K** es la constante de proporcionalidad entre las cuentas y 1/(r + δ)². Mide la sensibilidad del detector. A igual distancia y actividad, con más K se registran más cuentas en el fotopico.
- **δ** es lo que hay que sumarle a r para que valga la ley del cuadrado de la distancia. Puede ser un error de posición, el centro geométrico del cristal u otra cosa, así que se decidió dejarlo libre en cada cristal y no fijarlo en la mitad del largo.
- **El error de posición** también se ajusta, uno para los tres cristales. Da 0.45 cm. Como sale de los mismos datos, la calidad del ajuste no es una prueba independiente del modelo.

| Cristal (mm) | K (cm² · cuentas/s/MBq) | K / largo (por mm) | δ (cm) |
|---|---|---|---|
| 6 | 2708 ± 89 | 451 ± 15 | 0.19 ± 0.31 |
| 15 | 6765 ± 213 | 451 ± 14 | 0.56 ± 0.32 |
| 20 | 9216 ± 320 | 461 ± 16 | 1.45 ± 0.35 |

![Ajustes y largo](../docs/images/logs/23_fig7_ajustes_y_largo.png)

*Figura 7. (a) Los tres ajustes en un mismo gráfico. Con 1/√cuentas el modelo es una recta que corta el eje horizontal en r = −δ. (b) K contra el largo. (c) δ contra el largo.*

- **K es proporcional al largo del cristal,** dentro del error, con 454 ± 9 por mm. Contando los pulsos entre 440 y 640 keV, sin ajustar el fotopico, la proporcionalidad se mantiene. La causa está abierta.
- **δ aumenta con el largo.** Entre el de 6 y el de 20 mm hay 1.26 ± 0.47 cm (2.7σ). La causa está abierta.
- **A 2.5 cm, el cristal de 20 mm da 59 % más que el ajuste.**
- **La comparación entre cristales depende de las actividades,** porque el de 6 mm se midió con un vial y los otros dos con el otro.

### 4.6 Direccionalidad, con tungsteno

![Direccionalidad](../docs/images/logs/23_fig8_direccionalidad.png)

*Figura 8. Cuentas del fotopico en % de las de frente, en escala logarítmica. (a) Fuente corrida al costado, a 15 cm. (b) Fuente girada alrededor del detector, a 7.5 cm.*

El ángulo se cuenta desde el frente. El LOG 22 no define A, y se tomó como frente A = 90°, así que A = 0° es −90° y A = 180° es 90°.

| X (cm), a 15 cm | −7.5 | −5 | −2.5 | 0 | 2.5 | 5 | 7.5 |
|---|---|---|---|---|---|---|---|
| Cristal de 6 mm (%) | 6.4 ± 0.3 | 2.9 ± 0.3 | 7.6 ± 1.3 | 100 | 27.5 ± 0.8 | 1.0 ± 0.2 | 4.3 ± 0.4 |
| Cristal de 12 mm (%) | 5.3 ± 0.3 | 2.4 ± 0.7 | 13.6 ± 0.5 | 100 | 45.3 ± 0.9 | 1.5 ± 0.2 | 4.1 ± 0.1 |

| Ángulo, a 7.5 cm | −90° | −60° | −30° | 0° | 30° | 60° | 90° |
|---|---|---|---|---|---|---|---|
| Cristal de 6 mm (%) | 94.8 ± 2.2 | 28.7 ± 0.9 | 12.3 ± 0.5 | 100 | 5.5 ± 0.2 | 27.9 ± 0.8 | 83.0 ± 2.2 |

- **Cerca del frente el detector discrimina.** A 15 cm, con la fuente corrida 5 cm, cuenta entre 1 y 3 % de lo que cuenta de frente, con los dos cristales.
- **Al costado no.** A ±90° cuenta 83 y 95 %. El tungsteno no llegaba al fondo del cristal, porque la EVB tiene un capacitor al lado del SiPM que lo impide.
- **La respuesta no es simétrica.** A 2.5 cm, los dos cristales cuentan más del lado positivo. A 30°, el de 6 mm cuenta menos de la mitad que a −30°. La causa está abierta.
- **Elección del frente:** la tasa es máxima en A = 90°. Además, al apartarse 30° el fotopico cae a 5 y 12 % desde A = 90°, y sólo a aproximadamente 30 % desde A = 0° y A = 180°. Falta confirmarlo con las anotaciones de Lara.
- **Archivos que no se usan:** 16, porque su tasa difiere más de 1.5 veces de la mediana de su punto, y los que quedaron cortados.

![Espectros por ángulo](../docs/images/logs/23_fig9_espectros_por_angulo.png)

*Figura 9. Espectros a ±30, ±60 y ±90°, con el del frente en gris. Arriba, por segundo y por MBq. Abajo, divididos por el fotopico, para comparar la forma.*

| Ángulo | −90° | −60° | −30° | 0° | 30° | 60° | 90° |
|---|---|---|---|---|---|---|---|
| Fotopico (cuentas/s/MBq) | 39.2 | 11.9 | 5.1 | 41.4 | 2.3 | 11.6 | 34.3 |
| Cuentas de 140 a 220 keV por cuenta de fotopico | 0.93 ± 0.01 | 1.35 ± 0.02 | 2.05 ± 0.03 | 0.69 ± 0.01 | 4.20 ± 0.04 | 1.51 ± 0.02 | 1.02 ± 0.01 |
| Cuentas de 140 a 220 keV (% de las de frente) | 128 ± 2 | 57 ± 1 | 37 ± 1 | 100 | 34 ± 1 | 61 ± 1 | 123 ± 2 |

- **A ±30° cambia la forma del espectro.** Lo más alto deja de ser el fotopico y pasa a ser un pico en 175 keV, 1.6 veces (−30°) y 3.1 veces (30°) más alto. Un fotón de 511 keV que rebota hacia atrás queda con 170 keV.
- **Con el ángulo cambia más el fotopico que las cuentas de 140 a 220 keV.** A ±30° queda en 5.5 y 12.3 % del de frente, y esas cuentas, en 34 y 37 %. En ese rango también hay continuo Compton, que no se resta.
- **A ±90° el espectro se parece al del frente.**
- **No está medido dónde rebota** lo que forma el pico de 175 keV.

### 4.7 Tiempo de integración

![Tiempo de integración](../docs/images/logs/23_fig10_tiempo_integracion.png)

*Figura 10. (a) Pulso medio y parte del área ya integrada en cada momento. (b) FWHM a 511 keV según hasta cuándo se integra. La franja gris es el valor a 400 ns con su error, y la línea verde, la FWHM con la altura. Mismos pulsos que en la figura 3.*

| Se integra hasta (ns) | Parte del área (%) | FWHM (%) | Diferencia con 400 ns (puntos) |
|---|---|---|---|
| 50 | 23.8 | 13.36 ± 0.07 | 1.57 ± 0.08 |
| 75 | 41.0 | 12.45 ± 0.07 | 0.66 ± 0.06 |
| 100 | 55.2 | 12.05 ± 0.06 | 0.27 ± 0.05 |
| 125 | 67.5 | 11.83 ± 0.06 | 0.04 ± 0.04 |
| 150 | 76.2 | 11.75 ± 0.06 | −0.03 ± 0.03 |
| 200 | 87.9 | 11.72 ± 0.06 | −0.07 ± 0.03 |
| 300 | 97.3 | 11.74 ± 0.05 | −0.04 ± 0.01 |
| 400 | 100 | 11.79 ± 0.05 | 0 |

- **Alcanza con integrar hasta 150 ns.** Ahí se juntó el 76 % del área y la FWHM es la misma que a 400 ns. No es un límite exacto, ya que a 125 ns la diferencia ya es compatible con cero.
- **El área resuelve mejor que la altura** si se integra al menos hasta 75 ns.
- **La FWHM sirve como criterio acá** porque se comparan los mismos pulsos y sólo cambia cómo se mide su energía. Las cuentas no cambian.

## 5. Diferencias con el LOG 22

El LOG 22 no se modifica. Lo que cambia con este análisis es lo siguiente:

| Tema | LOG 22 | Ahora |
|---|---|---|
| FWHM | 11.8 a 18.6 %, según el cristal y la configuración | Por cristal y en la misma condición (figura 5) |
| Pico de rayos X | 54.8 ± 1.4 keV, de la diferencia de espectros a 5 cm | 53.7 ± 0.7 keV, con las tres distancias |
| Distancia | Tasa total sin corregir, contra A/d² y A/(d + d0)² | Cuentas del fotopico por MBq, corregidas por decaimiento y tiempo muerto, con el error de posición incluido |
| Actividad y viales | Sin completar | Dos viales, con sus lecturas |
| Trigger de `med_37` | Se supuso de 12 mV | 10 mV. El cambio a 12 mV es de las 16:59 y `med_37` es de las 16:39 |
| Base de aproximadamente 1.6 mV | Se atribuyó al escalón del ADC de 8 bits | Es ruido. El escalón de los datos guardados es de 0.006 mV |
| Archivos con la tasa disparada | Hipótesis de otra fuente o un paciente cerca | En 14 de 20 hay ráfagas de pocos milivolts, con muy pocos pulsos de 511 keV |
| Archivos con tasa baja del de 12 mm en X = −5 cm | No se sabía si la fuente estaba en otro lugar | Entre 440 y 640 keV tienen la misma tasa que el resto. Lo que cambia son los disparos de ruido |

## 6. Limitaciones

| Tema | Detalle |
|---|---|
| Escala de energía | Un solo punto, 511 keV, con recta por cero. Las energías bajas no están verificadas |
| Cristales | Uno solo de cada largo. No se midió cuánto cambia la luz al desmontarlo y volver a montarlo |
| Tungsteno | No hay mediciones laterales ni angulares sin él, por lo que no se sabe cuánto de la direccionalidad se debe al blindaje |
| Geometría | No está registrado desde dónde se midió la distancia ni dónde están los ceros de X y del ángulo |
| Cerca del frente | No hay puntos entre 0 y 2.5 cm ni entre 0 y 30°, por lo que no se puede dar el ancho de la respuesta |
| Temperatura | Sólo se anotó una vez (22.8 °C) |
| Electrónica | El umbral, la altura y el tiempo de integración se calculan sobre pulsos grabados. No se midieron con un comparador ni con un integrador |
| Aire | Todo lo que se analizó acá se midió con un vial en aire. No dice cómo responde con actividad alrededor, como en un paciente |

## Decisiones técnicas

| Decisión | Justificación | Impacto futuro |
|---|---|---|
| Empezar de los .trc y no del exploratorio de noviembre | Hacer un análisis ordenado y completo, ya pensado para la tesis | Los resultados para la tesis y las charlas salen de acá |
| K y δ libres en cada cristal | No se sabe qué es δ, y cómo cambia con el largo es información | Queda como pregunta para medir |
| Comparar sólo en la misma condición | Con y sin tungsteno son series distintas | Vale para todas las figuras |
| No incluir la actividad mínima detectable como resultado | Es una extrapolación desde un vial de muchos MBq | Queda como pregunta para el próximo cuatrimestre |
| Dejar el fantoma afuera | No es prioritario ahora | Los datos quedan disponibles |

---

## Pendientes

Preguntas que quedan para el próximo cuatrimestre. La lista completa está en `Preguntas_proximo_cuatrimestre.md`.

- [ ] ¿Qué FWHM necesita la sonda? De eso depende el largo del cristal y si alcanza con la altura
- [ ] ¿Cuánto cambia la luz al desmontar y volver a montar el mismo cristal?
- [ ] ¿Por qué K es proporcional al largo y qué es δ?
- [ ] ¿Por qué el cristal de 15 mm tiene una cola hacia energías altas?
- [ ] ¿La escala de energía es lineal a baja energía?
- [ ] ¿Un comparador, un detector de pico o un integrador reales dan lo mismo que los pulsos grabados?
- [ ] ¿Sirve el mismo umbral de un montaje a otro?
- [ ] ¿Qué pasa si el blindaje cubre también el fondo del cristal?
- [ ] ¿Cuánto de la direccionalidad se debe al tungsteno? Falta medir lateral y angular sin él
- [ ] ¿Hacia dónde apunta el detector y qué tan ancho ve? Falta medir con pasos finos cerca del frente
- [ ] ¿Por qué a 15 cm hay más fotopico con tungsteno que sin él?
- [ ] ¿Dónde rebota lo que forma el pico de 175 keV?
- [ ] ¿Cuánta actividad puede detectar la sonda, y cuánto empeora con actividad alrededor?

Para preguntarle a Lara:

- [ ] Cómo se midió la distancia, con y sin blindaje
- [ ] Qué ángulo es el frente y dónde está el cero de X
- [ ] Si el cristal de 20 mm se desmontó entre la mañana y la tarde
- [ ] Si el cristal de 15 mm tuvo algo distinto

---

## Archivos

Las figuras van en `docs/images/logs/`. Los scripts están en el repositorio `PI-tesis-y-charlas`, en `comun/scripts_figuras/`, donde las figuras y sus fichas (`comun/figuras/figuras.md`) llevan el prefijo `22_`, por el LOG de la medición. Todos parten de los .trc, usan las funciones de `evb_log22.py` y fueron escritos por Claude.

| Figura | Script | Qué hace |
|---|---|---|
| `23_fig1_espectro_F18_por_fotopico.png` | `22_fig1_espectro_F18_por_fotopico.py` | Espectro con y sin tungsteno dividido por el fotopico, y ajuste del pico de rayos X |
| `23_fig2_espectro_F18_por_actividad.png` | `22_fig2_espectro_F18_por_actividad.py` | Los mismos espectros por segundo y por MBq |
| `23_fig3_altura_vs_area.png` | `22_fig3_altura_vs_area.py` | Energía por altura y por área, y FWHM de cada una |
| `23_fig4_umbral.png` | `22_fig4_umbral.py` | Fotopico conservado y parte de fotopico según el umbral |
| `23_fig5_cristales.png` | `22_fig5_cristales.py` | Espectros a 15 cm con cada cristal |
| `23_fig6_distancia.png` | `22_fig6_distancia.py` | Fotopico contra distancia y ajuste de K y δ |
| `23_fig7_ajustes_y_largo.png` | `22_fig7_ajustes_y_largo.py` | Los tres ajustes juntos, y K y δ contra el largo |
| `23_fig8_direccionalidad.png` | `22_fig8_direccionalidad.py` | Respuesta lateral y angular con tungsteno |
| `23_fig9_espectros_por_angulo.png` | `22_fig9_espectros_por_angulo.py` | Espectros por ángulo |
| `23_fig10_tiempo_integracion.png` | `22_fig10_tiempo_integracion.py` | FWHM según hasta cuándo se integra |

Constantes externas que usan los scripts: semiperíodo del F-18 de 109.77 min y las lecturas del activímetro de la sección 2.1.

## Referencias

- **LOG 22 (20/11):** campaña en INTECNUS, setup y análisis exploratorio.
- **LOG 17 (05/11):** tiempo muerto del osciloscopio en modo SEQUENCE.
- Rayos X K del tungsteno: Kα2 57.98 keV, Kα1 59.32 keV y Kβ1 67.24 keV (valores tabulados, LOG 22).

---

*Log generado a partir del análisis del 26, 27 y 30 de diciembre de 2026.*
