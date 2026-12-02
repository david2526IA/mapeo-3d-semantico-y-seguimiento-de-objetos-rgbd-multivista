# Protocolo de escenas reservadas

Fijado antes de ejecutar el lote. Pregunta: ¿se mantienen las tres pistas al variar posición e iluminación dentro del mismo banco? Usar semillas 19000 a 19019 inclusive, nueve vistas por escena, un único intento por semilla. Muestrear desplazamientos XY uniformes independientes de ±45 mm para cada pieza y ganancia de luz difusa uniforme de 0,65 a 1,15. Mantener cámaras, intrínsecos, geometrías, umbrales y materiales nominales. No ajustar el detector tras observar resultados.

Variable principal: proporción de escenas con tres pistas, cero cambios y cero ausencias por mayoría. Informar intervalo de Wilson del 95 % por escena. Variables secundarias: precisión, completitud e IoU geométricas y tiempos. Contrastar las máscaras cromáticas con el oráculo sobre las mismas observaciones, a profundidad y pose exactas. El control de integridad exige IoU geométrica unitaria con oráculo en las veinte escenas. El estudio caracteriza esta distribución simulada de cambios; no estima generalización a clases ni sensores nuevos.

Cronometrar por separado adquisición y evaluación del detector (lectura de nueve NPZ, referencia, fusión, puntuación y anotación incluidas). Medir el máximo de memoria residente del proceso completo al terminar. Mantener los resultados desfavorables.
