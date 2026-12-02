# Procedencia de datos y componentes

Las imágenes, máscaras exactas, profundidades, nubes, geometrías, medios y métricas se generan con los scripts de este proyecto. La licencia MIT de este repositorio cubre sus aportaciones originales. No se distribuye el checkpoint de SAM ni se incluyen grabaciones personales.

El comparador opcional usa el proyecto [SAM 2 de Meta](https://github.com/facebookresearch/sam2), checkpoint sam2.1_hiera_tiny.pt, con suma comprobada en comparar_sam2.py. Se reutiliza el entorno de G10. La inferencia no actualiza parámetros. Las clases proceden del detector cromático; el checkpoint produce máscaras condicionadas a cajas. No se ha medido desempeño fuera de la escena industrial sintética.

Las herramientas de ejecución conservan sus licencias propias: [MuJoCo](https://github.com/google-deepmind/mujoco), [OpenCV](https://github.com/opencv/opencv), [NumPy](https://github.com/numpy/numpy), [FreeCAD](https://github.com/FreeCAD/FreeCAD), [Blender](https://www.blender.org/about/license/), [FFmpeg](https://ffmpeg.org/legal.html) y [ROS 2](https://github.com/ros2). Este repositorio contiene resultados y fuentes de regeneración. Los ejecutables de terceros se obtienen por separado.
