# G19 · Reconstrucción de mapas 3D semánticos y seguimiento de objetos con RGB-D multivista

[Informe técnico y evidencias reproducibles](docs/informe-tecnico.md)

**English summary.** G19 reconstructs labeled 3D surfaces from simulated RGB-D views and publishes instance maps to ROS 2. Across 20 independently sampled layouts, refining color proposals with SAM 2 increased mean geometric voxel IoU from 0.836 to 0.912. All physical dimensions and optical assumptions are documented; hardware validation remains open.

[Vídeo de demostración](evidencia/demostracion.mp4) · [Arquitectura](docs/arquitectura.md) · [Protocolo](docs/protocolo.md) · [Datos y atribuciones](docs/procedencia.md)

## Consola local

Instalar las dependencias de operación y ejecutar **python -m g19 servir**. Abrir **http://127.0.0.1:8019/**, elegir escenario y método y pulsar **Iniciar trayectoria**. La consola renderiza nueve observaciones nuevas, etiqueta las piezas y permite girar el mapa acumulado. Detener interrumpe la adquisición. El historial persiste en salidas/historial.jsonl. El modo oráculo permite comprobar el límite de referencia. La comparación con SAM se ejecuta por separado con el entorno de inferencia.

![Consola real tras completar la trayectoria nominal simulada](evidencia/consola-escritorio.png)

[Captura móvil](evidencia/consola-movil.png). La prueba HTTP se ejecuta con `python verificar_consola.py`. El argumento opcional `--browser RUTA_A_CHROME` regenera ambas capturas con un historial temporal. Se verificaron instalación limpia en Python 3.11.15, suite base y trayectorias completas desde la API local. La prueba HTTP compara la IoU de la consola con una trayectoria evaluada por lotes bajo el mismo renderizador. En el caso nominal exige tres pistas y una IoU mínima de 0,80. El oráculo debe alcanzar 1,00.

## Banco analítico
 ¿Qué precisión conserva una nube semántica cuando la cámara RGB-D pierde muestras de profundidad y observa cambios de iluminación? El banco genera dos esferas de color y un plano con oclusión por distancia. Produce una nube etiquetada en metros que puede abrirse en un visor PLY.

![Escena sintética, profundidad y predicción](evidencia/rgb-profundidad-clases.png)

De izquierda a derecha se muestran el RGB sintético, la profundidad axial con escala fija de 0 a 2 m (los huecos toman el color mínimo) y las clases predichas. La imagen corresponde a la semilla 0.

## Reproducción

Con Python y las dependencias de requirements.txt, ejecutar desde esta carpeta:

~~~sh
python -m pip install -r requirements.txt
python banco.py
python -m unittest -v
~~~

El generador produce evidencia/escena.ply, la figura y resultados.csv con una fila por escena. El PLY contiene XYZ, RGB de clase e identificador (0 fondo, 1 esfera roja, 2 esfera verde). El eje X apunta a la derecha, Y hacia abajo y Z hacia delante.

## Protocolo y alcance

Veinte escenas, semillas enteras 0–19. Modelo pinhole de 320 × 240, focal de 280 píxeles, centro en (159,5; 119,5). Se sortea la posición de las esferas y una ganancia global entre 0,72 y 1,15. Se añade ruido gaussiano por canal (σ = 16 niveles), ruido axial independiente (σ = 4 mm) y se descarta cada profundidad con probabilidad 0,05. La referencia se obtiene por intersección analítica antes de perturbar las observaciones.

La referencia de segmentación por color usa el prototipo más cercano, con acceso a la paleta nominal. La IoU se mide sobre todos los píxeles de cada clase, incluidos los que pierden profundidad. El RMSE calcula la distancia euclídea al punto ideal del mismo píxel y solo incluye retornos válidos. La cobertura informa la fracción conservada. Las medias ponderan por igual las escenas.

| Media en 20 escenas | Resultado |
| --- | ---: |
| IoU roja | 0,9811 |
| IoU verde | 0,9509 |
| Cobertura | 94,99 % |
| RMSE tridimensional | 4,33 mm |

El RMSE supera los 4 mm del ruido axial porque una perturbación de Z también desplaza X e Y fuera del eje óptico. La menor IoU verde motiva estudiar sensibilidad a iluminación por clase. El generador y el reconstructor comparten intrínsecos ideales. Este ensayo caracteriza la cadena bajo sus propios supuestos. La generalización a objetos nuevos, y el registro RGB-D real requieren evaluación independiente. La comparación con SAM 2 se recoge en el estudio multivista.
## Banco multivista y diseño mecánico

Ejecutar `python multivista.py` para adquirir nueve vistas RGB-D del mismo banco en MuJoCo. Cada NPZ conserva RGB, profundidad axial en metros, identificadores del simulador, origen y rotación óptica a mundo. Dos bloques comparten forma y color y tienen identidades distintas. El mapa de referencia fusiona las observaciones visibles por instancia en vóxeles de 8 mm. La primera corrida produjo 51 543 observaciones y 3196 celdas ocupadas por instancia. Las identidades y poses de esta referencia proceden del simulador.

El [CAD editable](cad/soporte.FCStd) y el [STEP](cad/soporte.step) describen un soporte conceptual de sobremesa. Base de 100 × 80 × 8 mm con cuatro taladros de diámetro 6,6 mm a 76 × 56 mm entre centros. Columna maciza de 24 × 24 × 160 mm. Placa frontal de 84 × 8 × 50 mm con cuatro taladros de diámetro 4,5 mm a 60 × 26 mm entre centros. El patrón frontal es propio del estudio. Las uniones de la columna emplean cuatro posiciones M4 con cajeados alineados. La [hoja de montaje](cad/montaje.md) especifica sus cotas, profundidades, secuencia y verificaciones pendientes antes de fabricación. El generador reabre el STEP y comprueba validez, número de sólidos y volumen.

Para reconstruir el CAD, ejecutar `cad/generar.py` con el Python incluido en FreeCAD 1.1. Para reconstruir la [escena Blender](blender/estacion.blend), ejecutar `blender -b --python-exit-code 1 --python blender/generar.py`. El render importa las tres piezas a escala 1:1000 desde los STL en milímetros. La carcasa y las ópticas son ilustrativas. La captura del simulador y el render del soporte documentan dos artefactos independientes.
## Seguimiento y ablación multivista

Ejecutar `python evaluar.py` después de adquirir las vistas. El detector separa dos categorías por cromaticidad y extrae componentes conexos. El asociador compara los vóxeles visibles con las superficies acumuladas de pistas de la misma categoría. Exige solapamiento del 8 % y asigna como máximo una detección por pista y vista. Las identidades de MuJoCo se usan al puntuar y en el comparador de máscaras perfectas.

El [factorial](evidencia/multivista/ablacion.csv) cruza segmentación, ruido axial gaussiano de 4 mm y deriva lateral acumulada de 2 mm por transición. La IoU geométrica corresponde a conjuntos de vóxeles ocupados por objetos, agregados sin clase. La completitud mide qué fracción de la superficie de referencia reaparece. La precisión mide qué fracción de las celdas reconstruidas pertenece a esa superficie. Una identidad se considera observada si recibe una mayoría estricta de los píxeles de la pieza. Se cuenta un cambio si esa mayoría cambia respecto de la última observación válida.

En las nueve vistas nominales se crearon tres pistas, con cero cambios y cero ausencias por mayoría. La IoU geométrica fue 0,837 con máscaras automáticas, 0,513 al añadir ruido de profundidad, 0,450 con deriva sola y 0,357 bajo ambas perturbaciones. Son comparaciones pareadas de una trayectoria fija. La deriva se inyecta de forma controlada y la dispersión geométrica depende del tamaño de vóxel. Las condiciones con oráculo acotan el coste de sustituir la segmentación de referencia.

La [demostración](evidencia/demostracion.mp4) dura 40,5 s en 1080p a 30 fps. Muestra el soporte conceptual, las nueve vistas etiquetadas, el banco de profundidad y el caso de mayor error estéreo del estudio de recorridos. Véase el [análisis del fallo](docs/robustez-recorridos.md). Regeneración: `python demostracion.py` con FFmpeg en PATH.
## Estimadores y transferencia a ROS 2

**Odometría.** Ejecutar `python odometria.py` tras generar las vistas. La primera pose fija el marco mundial. Las demás se estiman con esquinas Shi–Tomasi, flujo Lucas–Kanade con comprobación de ida y vuelta, profundidad de la vista anterior y PnP con RANSAC y refinamiento. Se excluyen discontinuidades de profundidad. En las ocho transiciones hubo entre 81 y 98 correspondencias aceptadas por RANSAC. El error final fue de 12,5 mm y 1,18°. Con profundidad exacta y segmentación cromática la IoU geométrica bajó de 0,837 a 0,438 al usar la trayectoria estimada. [Errores por vista](evidencia/multivista/odometria.csv).

**Profundidad estimada.** Ejecutar `python estereo.py` después de la odometría. Una segunda cámara virtual rectificada se desplaza 70 mm en X óptico. StereoSGBM calcula disparidad sobre las imágenes grises. La estimación axial usa focal por línea base dividida por disparidad. Los píxeles inválidos se excluyen y su cobertura se informa. En objetos visibles la cobertura por vista estuvo entre 96,0 % y 99,6 %, con MAE entre 27,0 y 38,2 mm. Con poses conocidas la IoU cayó a 0,189 y con las poses de odometría RGB-D a 0,148. Esta última combinación usa profundidad exacta para estimar la trayectoria y profundidad estéreo para el mapa. [Errores de profundidad](evidencia/multivista/estereo.csv) y [resultado del mapa](evidencia/multivista/mapa-estereo.csv).

**SAM 2.1 tiny.** Ejecutar `python comparar_sam2.py RUTA_AL_CHECKPOINT` en el entorno de inferencia de G10. La versión de SAM 2 usada corresponde al commit 2b90b9f5ceec907a1c18123530e92e794ad901a4. El programa comprueba la huella SHA-256 del checkpoint. Se ejecutó inferencia CUDA sin entrenamiento. En cada vista las cajas y las clases proceden del detector cromático; SAM refina las máscaras. En la misma trayectoria y con poses y profundidad exactas, la IoU geométrica pasó de 0,837 a 0,919. La comparación mide refinamiento condicionado a las propuestas disponibles. [Comparación pareada](evidencia/multivista/sam2.csv).

**ROS 2 Humble.** `python evaluar.py` genera el mapa nominal predicho. En una terminal con ROS 2 Humble y sus mensajes estándares, activar `source /opt/ros/humble/setup.bash` y ejecutar `python3 publicar_ros.py`. En RViz elegir el marco fijo `map`, añadir PointCloud2 en `/g19/mapa` y MarkerArray en `/g19/instancias` con durabilidad transient local. La nube empaqueta XYZ en metros y clase e instancia en enteros de 32 bits. Para verificar la recepción de ambos tópicos en procesos independientes, ejecutar `python3 verificar_ros.py`. En Ubuntu 22.04 bajo WSL se cotejaron 3761 puntos y tres marcadores con el CSV.

## Veinte escenas reservadas

Se evaluaron 180 vistas generadas con las semillas 19000–19019. Ambos métodos mantuvieron tres pistas, cero cambios de identidad y cero ausencias por mayoría en las 20 escenas. El intervalo de Wilson al 95 % para la fracción de escenas con seguimiento correcto fue [0,839; 1,000]. Los controles con máscaras perfectas recuperaron la ocupación de referencia en las 20 escenas.

La IoU geométrica media fue 0,836 con el detector cromático y 0,912 con refinamiento SAM 2. La mejora fue positiva en 20 de 20 pares. La diferencia media fue +0,0764, con intervalo bootstrap percentil por escena [0,0726; 0,0805] (10 000 remuestreos pareados, semilla 19021). Este contraste usa el mismo renderizador para ambos métodos y el mismo checkpoint del experimento nominal.

En este equipo, la evaluación cromática procesó 40,2 vistas/s, incluida lectura NPZ, referencia, fusión, puntuación y anotación. El pico residente del proceso del estudio cromático completo fue 384,5 MiB. La adquisición y el guardado se cronometran aparte. Las cifras excluyen inferencia SAM y control ROS.

Ejecutar `python -m g19 --help` para ver las etapas. Para repetir el lote clásico, usar `python -m g19 estudio`. En el entorno SAM de G10, ejecutar `python -m g19 estudio-sam2 CHECKPOINT PYTHON_RENDER`, indicando el intérprete del entorno MuJoCo de G19. [Resultados por escena](evidencia/escenas-reservadas.csv), [comparación pareada](evidencia/sam2-reservadas.csv) y [mediciones del proceso](evidencia/resumen-reservado.json).


![Comparación de IoU por escena simulada](evidencia/comparacion-reservada.svg)



**Registro ICP.** Después de la odometría, ejecutar `python -m g19 icp`. El refinamiento punto a plano alinea la profundidad actual con la vista anterior a partir del movimiento PnP. Filtra discontinuidades, limita correspondencias a 25 mm y pondera residuos grandes; un sistema sin rango suficiente conserva la última transformación aceptada. En la trayectoria nominal con profundidad ideal, el error de posición final cayó de 12,50 a 0,70 mm y la IoU geométrica subió de 0,438 a 0,795. Las poses verdaderas se usan para puntuar y fijar el marco inicial. [Errores por vista](evidencia/multivista/error-icp.csv) · [Comparación del mapa](evidencia/multivista/mapa-icp.csv).

## Validación multiescena de profundidad y pose

[Protocolo de replicación](docs/protocolo-geometria.md) · [Resultados agregados y datos por escena](docs/informe-tecnico.md#profundidad-y-pose-en-escenas-reservadas) · [Estado del arte](docs/estado-del-arte.md).
