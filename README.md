# 🛡️ Control de Acceso Biométrico - Framework de Investigación

Este proyecto es un **Laboratorio Cloud-Native** diseñado para investigar y comparar el desempeño de algoritmos de reconocimiento facial (**HOG vs CNN**) en condiciones de recursos limitados y variaciones de iluminación.

## 🚀 Inicio Rápido

1.  **Desplegar Infraestructura:**
    ```bash
    docker-compose up -d
    ```
2.  **Inicializar Base de Datos:**
    ```bash
    python init_db.py
    ```
3.  **Ejecutar Experimento (Dataset LFW):**
    ```bash
    python orquestador_lfw.py
    ```
4.  **Generar Reportes Científicos:**
    ```bash
    python analisis_resultados.py
    ```

## 📂 Estructura del Proyecto

*   `app/`: Microservicio FastAPI (Corazón del backend).
*   `docs/`: Documentación técnica detallada y anexos de la tesis.
    *   [Arquitectura del Sistema](docs/arquitectura_sistema.md)
    *   [Resultados 500 Muestras](docs/anexos/analisis_estres_500_muestras.md)
*   `resultados_tesis/`: Gráficas HD y tablas generadas automáticamente.

## 🧹 Limpieza del Entorno

Si deseas iniciar una nueva prueba desde cero (borrar BD, S3 y resultados previos), ejecuta:
```bash
python deep_clean.py
```

---
*Este proyecto forma parte de una investigación académica sobre biometría y escalabilidad en la nube.*
