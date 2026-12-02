# Informe técnico · G19

## Reconstrucción de mapas 3D semánticos y seguimiento de objetos con RGB-D multivista

**Pregunta.** ¿Cómo afectan la segmentación, la estimación de profundidad y el registro de la cámara a la reconstrucción de superficies visibles y a la persistencia de las identidades?

La contribución es un banco reproducible con referencias geométricas e identidades visibles de MuJoCo, comparaciones pareadas y una cadena verificable desde el fotograma hasta los mensajes ROS 2. La unidad experimental del estudio reservado es una escena completa. El banco analítico y la trayectoria nominal son experimentos distintos.

## Resultados y evidencia primaria

| Experimento | Resultado | Fuente |
|---|---|---|
| Banco analítico, 20 semillas | RMSE 3D de 4,33 mm y cobertura de 94,99 % | [Medidas por semilla](../evidencia/resultados.csv) · [RGB, profundidad y clases](../evidencia/rgb-profundidad-clases.png) · [Nube PLY](../evidencia/escena.ply) |
| Seguimiento, 20 escenas reservadas | Ambos métodos conservaron tres pistas sin cambios ni ausencias según mayoría. Wilson 95 % para 20/20: 0,839–1,000 | [Protocolo](protocolo-reservado.md) · [Datos del lote](../evidencia/escenas-reservadas.csv) |
| Segmentación, comparación pareada | IoU geométrica media de 0,836 a 0,912 con refinamiento SAM 2. Diferencia +0,0764, intervalo bootstrap percentil por escena de 0,0726 a 0,0805 | [CSV pareado](../evidencia/sam2-reservadas.csv) · [Gráfica](../evidencia/comparacion-reservada.svg) |
| Sensibilidad a ruido y deriva, trayectoria nominal | IoU de 0,837 en nominal, 0,513 con ruido axial de 4 mm, 0,450 con deriva de 2 mm por transición y 0,357 bajo ambas perturbaciones | [Ocho condiciones](../evidencia/multivista/ablacion.csv) |
| Odometría y registro, trayectoria nominal | PnP: error de posición final 12,50 mm e IoU 0,438. PnP e ICP: 0,70 mm e IoU 0,795 con profundidad ideal | [Errores por vista](../evidencia/multivista/error-icp.csv) · [Mapas comparados](../evidencia/multivista/mapa-icp.csv) |
| Profundidad estéreo, trayectoria nominal | Cobertura por vista entre 96,0 % y 99,6 %, con MAE de 27,0 a 38,2 mm. IoU de 0,189 con poses conocidas y 0,148 con odometría RGB-D | [Profundidad](../evidencia/multivista/estereo.csv) · [Mapas comparados](../evidencia/multivista/mapa-estereo.csv) |
| Rendimiento del estudio clásico | 40,2 vistas/s de evaluación y 384,5 MiB de pico residente del proceso completo | [Mediciones y entorno](../evidencia/resumen-reservado.json) |
| Transporte ROS 2 Humble | 3.761 puntos y tres marcadores cotejados con el archivo fuente | [Mapa predicho](../evidencia/multivista/mapa-predicho.csv) · [Prueba DDS](../verificar_ros.py) |

## Reproducción e inspección

1. Instalar las [dependencias fijadas](../requirements.txt). Ejecutar `python -m g19 --help` y `python -m unittest -v`.
2. Regenerar el banco analítico con `python -m g19 banco`. Ejecutar `adquirir`, `evaluar`, `odometria`, `icp` y `estereo` en ese orden con la misma entrada `python -m g19`.
3. Ejecutar `python -m g19 estudio` para regenerar las 20 escenas reservadas. Con SAM 2 instalado y el checkpoint indicado en la [ficha de procedencia](procedencia.md), ejecutar `python -m g19 estudio-sam2 CHECKPOINT PYTHON_RENDER`. Regenerar la figura con `python figura.py`.
4. Comprobar la consola con `python verificar_consola.py` y el transporte DDS con `python3 verificar_ros.py` en ROS 2 Humble. La [guía principal](../README.md) detalla los entornos y la regeneración de los medios.
5. Contrastar el material distribuido con el [inventario SHA-256](../evidencia/inventario-sha256.csv). Cada fila registra una ruta relativa a la raíz del proyecto, el tamaño en bytes y la huella.

Las [vistas nominales](../evidencia/multivista/) contienen nueve archivos NPZ. Sus matrices son RGB de 8 bits, profundidad axial en metros, ID visible del simulador, rotación óptica a mundo y origen de cámara en metros. Las observaciones de las escenas reservadas se regeneran a partir de las semillas 19000 a 19019. Los CSV conservan las métricas por escena.

## Evidencia visual y mecánica

![Consola ejecutando la trayectoria simulada](../evidencia/consola-escritorio.png)

[Captura móvil](../evidencia/consola-movil.png) · [Vistas anotadas](../evidencia/multivista/) · [Vídeo 1080p](../evidencia/demostracion.mp4) · [Render Cycles](../evidencia/soporte-cycles.png)

[FreeCAD editable](../cad/soporte.FCStd) · [STEP](../cad/soporte.step) · [Hoja de montaje y cotas](../cad/montaje.md) · [Escena Blender](../blender/estacion.blend)

## Alcance de las conclusiones

La IoU mide ocupación geométrica de superficies visibles discretizadas a 8 mm. El criterio de identidad por mayoría puede ocultar errores de borde y fragmentos menores. Las cajas de SAM 2 se originan en el detector cromático, así que el aumento de IoU caracteriza el refinamiento de esas propuestas. El intervalo bootstrap usa pares de una misma escena. Las ablaciones de estéreo, odometría e ICP se ejecutaron sobre la trayectoria nominal.

Todos los datos de percepción proceden de simulación. Quedan por validar la transferencia a un sensor físico, la robustez a nuevos materiales y clases, y la fabricación, calibración y rigidez del soporte. Las capturas muestran la aplicación y el simulador. Cycles muestra el diseño mecánico conceptual. La licencia, las dependencias externas y la procedencia se documentan aparte. [Procedencia](procedencia.md) · [Arquitectura](arquitectura.md) · [Decisiones](decisiones.md)

## Profundidad y pose en escenas reservadas

La replicación ejecutó las mismas configuraciones en 20 escenas y 180 vistas. La tabla muestra medias de IoU geométrica, con cada escena ponderada por igual.

| Profundidad en fusión | Pose | IoU media |
|---|---|---:|
| Exacta | Conocida | 0,84 |
| Exacta | PnP RGB-D | 0,43 |
| Exacta | PnP RGB-D e ICP | 0,80 |
| Estéreo | Conocida | 0,17 |
| Estéreo | PnP RGB-D | 0,15 |

La profundidad ideal alimenta la estimación de pose en las tres condiciones con PnP. Estos datos amplían la validación a cambios de disposición e iluminación con un recorrido compartido. Quedan fuera del alcance las trayectorias independientes y las adquisiciones físicas.

[Protocolo](protocolo-geometria.md) · [Estado del arte](estado-del-arte.md) · [Resumen numérico](../evidencia/reservadas-resumen-geometria.csv) · [Estéreo por vista](../evidencia/reservadas-estereo.csv) · [Odometría por vista](../evidencia/reservadas-odometria.csv) · [ICP por vista](../evidencia/reservadas-error-icp.csv) · [Mapas estéreo](../evidencia/reservadas-mapa-estereo.csv) · [Mapas con odometría](../evidencia/reservadas-mapa-odometria.csv) · [Mapas con ICP](../evidencia/reservadas-mapa-icp.csv)

## Robustez ante el recorrido

[Protocolo, métricas y mapa visual de fallos](robustez-recorridos.md).
