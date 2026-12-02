# Arquitectura

~~~mermaid
flowchart LR
  A[Escena MuJoCo con tres piezas] --> B[RGB, Z axial, poses y máscaras de referencia]
  B --> C[Propuestas cromáticas]
  C --> D[Refinamiento opcional con SAM 2.1]
  B --> E[Profundidad exacta o estéreo SGBM]
  B --> F[Pose conocida u odometría RGB-D]
  C --> G[Retroproyección y asociación por solapamiento]
  D --> G
  E --> G
  F --> G
  G --> H[Mapa de vóxeles e identidades]
  H --> I[PointCloud2 y MarkerArray]
  H --> J[Precisión, completitud e IoU]
  B --> J
~~~

El marco óptico usa X a la derecha, Y hacia abajo y Z hacia delante. El banco usa el marco mundial de MuJoCo. La rotación almacenada lleva coordenadas ópticas a mundo; el origen es el centro óptico en metros. Las marcas de clase describen el material y las de instancia distinguen componentes físicos del mismo material. La identidad de simulación solo interviene en la evaluación y los comparadores perfectos. El mapa no modela superficies ocultas.

Los entornos separan render MuJoCo, inferencia PyTorch, diseño FreeCAD/Blender y transporte ROS 2. El intercambio usa NPZ numéricos, CSV con cabecera, STEP y STL. El publicador lee el mapa estimado de centros de vóxel. La referencia de superficie usa otro archivo.
