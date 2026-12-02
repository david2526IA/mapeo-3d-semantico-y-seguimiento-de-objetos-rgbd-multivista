# Robustez ante cambios del recorrido y fallos estéreo

El mismo conjunto de 20 disposiciones se recorre de cuatro maneras. El arco cerrado cubre ±0,45 rad en nueve vistas, el nominal ±0,85 rad en nueve vistas, el amplio ±1,35 rad en nueve vistas y el disperso ±0,85 rad en cinco vistas. Las cuatro condiciones conservan los intrínsecos, la distancia y altura de la cámara y las semillas. El paso angular sirve como control del muestreo entre vistas. Oclusiones y solapamiento efectivo dependen de la geometría.

Se registra cuándo la odometría no alcanza consenso, cuántas pistas aparecen y cuántos cambios y ausencias se observan. El mapa estéreo con pose conocida sigue siendo evaluable cuando falla PnP. Las medias de IoU de los estimadores exitosos se interpretan junto a su tasa de fallo.

El diagnóstico por pieza usa la máscara y pose exactas para aislar el error de profundidad. Compara vóxeles de 4, 8 y 16 mm con el mismo origen mundial. Se informa el error axial medio solo sobre píxeles válidos junto al recuento de válidos y visibles. El panel elige la combinación pieza, vista y disposición de mayor MAE entre las evaluadas. Los huecos aparecen negros y la escala de error se satura en 100 mm.

Reproducción desde la raíz con `python recorridos.py`. [Métricas por recorrido](../evidencia/recorridos.csv) · [Error y ocupación por pieza](../evidencia/fallos-por-pieza.csv)

![Caso de mayor error axial medio por pieza](../evidencia/fallo-estereo.png)

## Resultados en 80 recorridos

| Recorrido | Paso angular | IoU PnP | IoU PnP + ICP | Escenas con tres identidades estables tras ICP |
|---|---:|---:|---:|---:|
| Cerrado | 6,45° | 0,584 | 0,817 | 20/20 |
| Nominal | 12,18° | 0,426 | 0,795 | 18/20 |
| Amplio | 19,34° | 0,120 | 0,141 | 0/20 |
| Disperso | 24,35° | 0,191 | 0,228 | 2/20 |

Las 80 ejecuciones devolvieron una pose. El arco amplio muestra que el consenso del estimador puede coexistir con un mapa degradado y con identidades fragmentadas. El arco amplio y el disperso también difieren en cobertura angular, por lo que estos cuatro recorridos no aíslan el paso angular de todos los demás cambios.

Con poses y máscaras exactas, la IoU estéreo media por combinación visible de pieza y vista fue 0,043 a 4 mm, 0,126 a 8 mm y 0,265 a 16 mm. La rejilla más gruesa da más tolerancia espacial. En el caso del panel, el bloque 2 de la segunda vista del arco amplio, semilla 19002, registró 108,0 mm de MAE sobre 1103 de 1199 píxeles visibles. La métrica excluye los 96 huecos.

[Resumen por recorrido](../evidencia/resumen-recorridos.csv) · [Metadatos del panel](../evidencia/resumen-fallos.json). Regenerar ambos resúmenes con `python resumir_recorridos.py`.
