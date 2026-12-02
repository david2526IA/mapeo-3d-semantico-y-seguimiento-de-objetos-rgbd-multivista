# Replicación de profundidad y pose

Se conservan las 20 disposiciones e iluminaciones fijadas en el protocolo reservado y la trayectoria de nueve vistas. En estéreo, ambos ojos comparten la misma geometría e iluminación por semilla. La cámara derecha se desplaza 70 mm en X óptico manteniendo orientación e intrínsecos. Se aplican los estimadores de la trayectoria nominal con la misma configuración.

Se comparan IoU de ocupación, precisión, completitud y persistencia de identificadores. Se archivan error de posición y rotación de PnP por vista, error de posición tras ICP y cobertura, MAE y RMSE de profundidad estéreo. La agregación pondera cada escena por igual. Las 180 vistas forman 20 grupos independientes de disposición e iluminación y comparten el recorrido de cámara.

La odometría e ICP usan profundidad ideal. En el mapa que combina estéreo y odometría RGB-D, la profundidad estimada alimenta la fusión y la ideal alimenta el estimador de movimiento. No se dispone de una adquisición física. El alcance se limita a estas piezas, trayectoria, materiales y variaciones simuladas.

Reproducción desde la raíz con `python estudio_geometria.py`.
