# G19 · Hoja de montaje del soporte RGB-D

Revisión de diseño 2. Unidades en milímetros. El sistema de referencia del STEP sitúa el origen en el centro de la cara inferior de la base. X recorre el ancho; la cámara mira hacia −Y; Z apunta hacia arriba. La altura del ensamblaje metálico es 168. Las coordenadas siguientes usan ese origen común.

| Pieza | Envolvente X × Y × Z | Referencia | Operación |
|---|---|---|---|
| Base | 100 × 80 × 8 | x = ±38, y = ±28 | Cuatro Ø6,6 pasantes para fijación al banco |
| Base | | x = ±6, y = 0 | Dos Ø4,5 pasantes; desde la cara inferior, cajeado Ø7,5 × 4,5 |
| Columna | 24 × 24 × 160 | x = ±6, y = 0, cara z = 8 | Dos taladros previos Ø3,3 × 16 hacia +Z; prever rosca M4 × 0,7 |
| Placa | 84 × 8 × 50 | x = ±30, z = 130 y 156 | Cuatro Ø4,5 pasantes en Y para interfaz de cámara |
| Placa | | x = 0, z = 130 y 156, cara y = −20 | Dos Ø4,5 pasantes; cajeado frontal Ø7,5 × 4,5 |
| Columna | | x = 0, z = 130 y 156, cara y = −12 | Dos taladros previos Ø3,3 × 16 hacia +Y; prever rosca M4 × 0,7 |

**Uniones propuestas.** Cuatro tornillos M4 × 14 de cabeza cilíndrica con hexágono interior, dos por interfaz. Tras el asiento de la cabeza quedan 3,5 mm de material atravesado y 10,5 mm de penetración nominal. Con una cabeza de 4 mm de alto, la cara superior queda 0,5 mm por debajo de la superficie. Comprobar dimensiones reales del tornillo, profundidad útil de rosca y espacio para la punta del macho antes de mecanizar. Las roscas se representan por sus diámetros previos.

**Secuencia.** Atornillar primero la columna desde la cara inferior de la base. Asentar la placa contra la cara frontal de la columna y fijarla desde delante. Comprobar apoyo plano, perpendicularidad de la placa y accesibilidad de los cuatro puntos de anclaje exteriores. La interfaz del sensor se debe contrastar con su plano de fabricante.

**Inspección digital.** El generador comprueba por intersección booleana los cuatro pasos, cajeados y taladros alineados, y ausencia de interpenetración volumétrica entre cada par de piezas. Reabre el STEP, comprueba los tres sólidos y contrasta el volumen agregado con la fuente. El volumen nominal de la revisión 2 es 186 591,013 mm³. La escena Blender importa los STL de esta revisión.

**Alcance de ingeniería.** Propuesta geométrica para el banco simulado. Antes de liberar para fabricación faltan material definitivo, cargas del sensor y cable, tolerancias, verificación de rigidez y vibración, par de apriete e inspección de la pieza construida. La línea base óptica virtual del estudio se define en estereo.py y es independiente de este soporte.
