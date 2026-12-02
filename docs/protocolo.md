# Protocolo experimental

1. Banco analítico: 20 semillas, verdad geométrica cerrada y perturbación conocida. Revisar la sección de protocolo del README para distribución y definiciones.
2. Trayectoria de desarrollo: nueve vistas de una escena. Comparar comparadores sobre las mismas imágenes y coordenadas. Informar IoU de ocupación 3D, precisión, completitud, cambios y observaciones sin mayoría. El conteo de pistas ayuda a detectar fragmentación; una mayoría persistente por sí sola puede ocultar fusiones.
3. Ejecutar por separado odometría, estéreo y refinamiento de máscara. La combinación de estéreo con odometría conserva profundidad RGB-D ideal en el estimador de movimiento.
4. Escenas reservadas: seguir [el protocolo fijado para el lote](protocolo-reservado.md). La unidad estadística es una disposición completa, no cada píxel o vista.
5. Validar el transporte de la salida contra el CSV estimado y conservar imagen, mapa, resultados y vídeo.

Los datos son sintéticos. Las condiciones con oráculo usan etiquetas exactas para medir el límite superior del banco. Todo el estudio se restringe a tres piezas rígidas en una mesa de materiales y dimensiones conocidos.
