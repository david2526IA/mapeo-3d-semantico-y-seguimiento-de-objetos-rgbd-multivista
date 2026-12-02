# Decisiones técnicas

- Mantener dos bancos. El trazador analítico proporciona geometría verificable y permite variar ruido y cobertura; MuJoCo aporta oclusiones, cámaras móviles y objetos de la misma clase.
- Fijar la primera pose en odometría permite comparar trayectorias en un marco común. Las poses posteriores se reservan para puntuar.
- Separar cobertura de error en estéreo evita que el descarte de píxeles difíciles mejore artificialmente la interpretación.
- Aplicar SAM sobre las mismas propuestas cromáticas permite atribuir la diferencia al refinamiento de máscara. Una propuesta omitida queda fuera del alcance de este modelo.
- El soporte de presentación a escala y la línea base virtual del experimento cumplen funciones diferentes. La construcción de un prototipo exige validar fijaciones, óptica y calibración.
