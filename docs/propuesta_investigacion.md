# Investigación: Impacto Arquitectónico y Estrés Computacional de Modelos Biométricos (HOG vs CNN) en Microservicios Escalables

## 1. El Planteamiento del Problema
Elegir un algoritmo de Inteligencia Artificial ("A vs B") no es solo una cuestión de medir empíricamente quién es más "preciso"; es una decisión troncal que redefine el 100% de la arquitectura de servidores de una empresa.

Esta investigación tiene como propósito evaluar el **"Trade-off" (Compromiso) entre Precisión Biométrica y Estrés Computacional**, demostrando mediante pruebas sistemáticas cómo la elección entre `HOG` (Histogram of Oriented Gradients) y `CNN` (Convolutional Neural Network) dicta las reglas del hardware, la concurrencia y los costos operativos astronómicos en un entorno productivo real.

## 1.1. Objetivos de la Investigación

### Objetivo General
Evaluar el compromiso técnico y operativo entre la precisión algorítmica y la eficiencia computacional de los modelos de reconocimiento facial (HOG vs. CNN) en entornos de alta concurrencia, con el fin de determinar el equilibrio óptimo para el despliegue de sistemas de control de acceso sostenibles en infraestructuras de TI convencionales.

### Objetivos Específicos (OE)
*   **OE1. Validar una arquitectura de referencia distribuida:** Proponer y someter a prueba una estructura de solución distribuida (S3, FastAPI, PostgreSQL) que permita la telemetría y el análisis independiente de cada etapa del flujo biométrico.
*   **OE2. Cuantificar y aislar el cuello de botella sistémico:** Medir y comparar los tiempos de procesamiento de HOG y CNN bajo condiciones de estrés (N=150), contrastando el "costo de inferencia" frente al "costo de búsqueda" para identificar la saturación crítica de recursos.
*   **OE3. Determinar la robustez algorítmica y eficacia biométrica:** Analizar la tasa de éxito de ambos modelos frente a diferentes niveles de iluminación y resoluciones, identificando los límites de Falso Rechazo y Precisión de cada enfoque (HOG vs. CNN).
*   **OE4. Evaluar la viabilidad de la infraestructura (Relación Precisión/TCO):** Correlacionar la eficacia biométrica con los requerimientos de hardware (CPU vs. GPU) para proporcionar una base empírica en la toma de decisiones basada en el costo total de propiedad (TCO).
*   **OE5. Formular una estrategia de decisión híbrida como propuesta de escalabilidad:** Proponer un modelo de optimización que combine la agilidad de los algoritmos clásicos con la resiliencia de los modelos profundos para maximizar la fluidez del usuario en condiciones de alta demanda.

## 2. La Arquitectura Base Constante (El Laboratorio)
Para asilar a los modelos de IA como única variable empírica, someteremos a prueba un ecosistema Cloud-Native moderno, desacoplado y de altísima disponibilidad técnica:
*   **Almacenamiento Objeto (MinIO / AWS S3):** Para evitar la saturación del disco del servidor físico, mitigando ruido en las métricas.
*   **API Asíncrona (FastAPI + Python):** Para gestionar decenas de flujos HTTP simultáneos.
*   **Base de Datos Vectorial Nativa (PostgreSQL):** Almacenará los vectores (arrays de 128 dimensiones) y ejecutará la búsqueda matemática integral de la Distancia Euclidiana directamente en su motor, sin devolver toda la data a la API.

## 3. Metodología Experimental (Las 2 Fases Analíticas)

### Fase 1: El Registro (Tolerancia Extrema y Falso Rechazo Crudo)
*   **Objetivo:** Determinar el índice de fracaso crudo (Falso Rechazo de Detección) y la latencia de inferencia pura de la Inteligencia Artificial frente a fotografías intencionalmente degradadas.
*   **Metodología:** Se inyectará un dataset mundial estándar (ej. *Labeled Faces in the Wild - LFW*) a través del endpoint `/registro`, primero forzando el procesamiento con `HOG` y luego con `CNN`, con los filtros empresariales de calidad (luz/tamaño) deliberadamente desactivados.
*   **Variables de Tracking Constante:** `ha_encontrado_rostro` (Falsos Negativos / Pura Precisión de Deteccion) y `tiempo_procesamiento_ms` (Latencia Inercial algorítmica).
*   **Hipótesis:** CNN logrará decodificar rostros casi en la oscuridad o de perfil parcial (superando colosalmente el umbral de Falsos Rechazos intrínsecos de HOG). Sin embargo, su curva de `tiempo_ms` será inmensamente mayor en procesadores convencionales.

### Fase 2: La Verificación (Estrés de Búsqueda 1:N y Cuellos de Botella)
*   **Objetivo:** Identificar empíricamente el verdadero "cuello de botella sistémico" de la autenticación concurrente masiva (Ej. Simulación de 150 empleados marcando asistencia biométrica a las 8:00 AM exactamente al mismo tiempo).
*   **Metodología:** Teniendo un volumen grueso de Vectores ya almacenados en PostgreSQL, una macro bombardeará el endpoint `/verificar` con peticiones simulando la llegada de "Selfies en vivo" de forma concurrente (N=150).
*   **Medición Estratégica (Milisegundos divididos):** Se cruzará la métrica del `tiempo_extraccion_ia_ms` (Lo que la CPU tarda en convertir píxeles a array matemático) versus el `tiempo_busqueda_db_ms` (Lo que las memorias de disco y RAM de PostgreSQL invierten en leer miles de filas y ejecutar en SQL la Distancia Euclidiana).
*   **Hipótesis:** La investigación expondrá gráficamente que el motor SQL (PostgreSQL) resolverá cálculos vectoriales dimensionales contra miles de campos en muy pocos milisegundos, probando que *la base de datos jamás es el riesgo latente concurrencial*. El verdadero asesino de la escalabilidad sistémica proviene íntegramente de la inferencia de la IA bajo carga de CPU.

## 4. Conclusión Final Esperada: Una Guía de Decisión Arquitectónica
Al finalizar, el cruce de datos permitirá proveer una contundente regla de diseño de infraestructura:

1.  **La Arquitectura Barata y Rápida (HOG):** Si la empresa despliega el modelo HOG, la arquitectura cloud se mantendrá sumamente ligera, apoyada en entornos 100% horizontales usando instancias Serverless y Contenedores estandarizados (pura CPU) despachando fluidez por menos dinero. El déficit de Falsos Rechazos de HOG obligará, a nivel físico, a mejorar la calidad del hardware capturador externo: Obliga a comprar cámaras IP brillantes HD con ángulos de recepción estrictamente de frente.
2.  **La Arquitectura Premium de Alto Riesgo (CNN):** La altísima precisión y tolerancia a clientes capturando peores fotos móviles y en malas luces *obligará forzosamente* a que la arquitectura de servidores se someta a una mutación violenta adquiriendo **Nodos de Hardware con GPU Dedicada y Arquitectura CUDA (ej. instancias AWS EC2 tipo G)** para aliviar a la CPU del peso inmenso de los tensores convolucionales. Elegir CNN obligará a la organización a multiplicar casi exponencialmente el TCO (Total Cost of Ownership - Costos de la nube) para no colapsar en las horas pico.

---

## 5. Esquema Relacional de Inteligencia Operativa Empírica (Auditoría)
Para no saturar ni contaminar el modelo de la empresa bajo pruebas (El Core), la investigación emplea un diseño de Tablas Satélite de recolección métrica:

```sql
-- TABLA 1: CORE (Base central - Autentica a los usuarios reales)
CREATE TABLE biometria_rostros (
    id_extraccion SERIAL PRIMARY KEY,
    person_id VARCHAR NOT NULL,
    modelo VARCHAR NOT NULL,
    vector_facial DOUBLE PRECISION[] NOT NULL,
    foto_url VARCHAR,
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- TABLA 2: BITÁCORA FASE 1 (La investigación del fracaso vs el éxito crudos de la captura)
CREATE TABLE log_experimentos (
    id_log SERIAL PRIMARY KEY,
    foto_s3_key VARCHAR NOT NULL,
    person_id VARCHAR NOT NULL,
    modelo_ia VARCHAR NOT NULL,
    tiempo_procesamiento_ms INTEGER,
    nivel_iluminacion DOUBLE PRECISION,
    resolucion_foto VARCHAR,
    ha_encontrado_rostro BOOLEAN,
    fecha_prueba TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- TABLA 3: BITÁCORA FASE 2 (La investigación del peso de inferencia vs tiempos de servidor de Base de Datos)
CREATE TABLE log_verificaciones (
    id_verificacion SERIAL PRIMARY KEY,
    foto_s3_key VARCHAR NOT NULL,
    modelo_ia VARCHAR NOT NULL,
    tiempo_extraccion_ia_ms INTEGER,
    tiempo_busqueda_db_ms INTEGER,
    distancia_euclidiana DOUBLE PRECISION,
    match_exitoso BOOLEAN,
    person_id_identificado VARCHAR,
    fecha_verificacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```
