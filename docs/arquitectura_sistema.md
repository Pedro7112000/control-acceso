# 📘 Documentación Técnica: Arquitectura del framework Biométrico

Este documento consolida el "Códice" del proyecto. Funciona como la brújula técnica para entender cómo un sistema estándar de autenticación empresarial fue mutado en un **Laboratorio Cloud-Native** capaz de rastrear telemetría matemática (HOG vs CNN) para fines de investigación académica.

## 1. Topología del Sistema (Visión End-to-End)
El proyecto usa Arquitectura Desacoplada (Microservicios):
1.  **Frontend/Script (Cliente):** Envía bytes y decide qué IA usar (`modelo_override`). Para la investigación se utiliza `orquestador_lfw.py`.
2.  **FastAPI (Backend):** Recibe las órdenes asíncronas, procesa las matrices y cuenta los milisegundos.
3.  **MinIO / S3 (Storage):** Libera al servidor físico del peso de almacenar fotos.
4.  **PostgreSQL Vectorial (BD):** Calcula la geometría de 128 dimensiones (`Distancia Euclidiana`) y almacena los metadatos de la investigación.

---

## 2. Mapa Funcional del Código Fuente

A continuación, la anatomía del código y el *por qué* de la existencia de cada archivo que hemos desarrollado.

### 📁 Raíz del Proyecto (Infraestructura y Orquestación)
Define los "Fierros" donde corre el software.

*   📄 `.env`
    *   **Propósito:** Almacena todos los secretos y el comportamiento por defecto (`DEFAULT_AI_MODEL=hog`). Centraliza la configuración sin quemar credenciales en el código.
*   📄 `docker-compose.yml`
    *   **Propósito:** Despliega mágicamente la Infraestructura satélite (PostgreSQL y MinIO). Permite mover el proyecto a cualquier PC del mundo con 1 solo comando.
*   📄 `Dockerfile`
    *   **Propósito:** La receta que empaca nuestra API de Python (`fastapi`, `dlib`, `face_recognition`) en una caja de Linux que correrá idéntica en AWS o en una laptop.
*   📄 `init_db.py`
    *   **Propósito:** Script de inicialización destructivo. Borra las bases existentes y construye nuestro Esquema de 3 Tablas (Core, Log_Experimento, Log_Verificaciones). Contiene también el Stored Procedure `calcular_distancia_facial`.
*   📄 `orquestador_lfw.py`
    *   **Propósito:** El "Orquestador de Tesis". Un bot asíncrono que simula el flujo entero utilizando el dataset LFW: Sube imágenes nativas, provoca falsos rechazos en la IA y rastrea cómo reacciona Postgres bajo estrés concurrente (N=150).
*   📄 `analisis_resultados.py`
    *   **Propósito:** El cerebro estadístico. Extrae la telemetría de PostgreSQL y genera las 5 gráficas científicas HD y tablas de datos para la tesis (boxplot de latencia, tasa de éxito por iluminación, etc.).
*   📄 `diagnostico.py`
    *   **Propósito:** Herramienta de validación de infraestructura. Comprueba la conectividad con PostgreSQL, MinIO (S3) y la carga del motor de IA (DLib/face_recognition) para asegurar que el entorno esté listo.
*   📄 `deep_clean.py`
    *   **Propósito:** La herramienta de "Limpieza Total". Vacía las tablas de PostgreSQL (reset de identidad), elimina todos los archivos de MinIO (S3) y limpia la carpeta local de resultados. Es el comando mandatorio antes de iniciar un nuevo ciclo de experimentación (Trial).

---

### 📁 El Microservicio (Directorio `/app`)
Aquí late el corazón lógico del servidor.

*   📄 `app/main.py`
    *   **El Controlador de Tráfico (El Switchboard).** Expone los conectores HTTP (`/upload`, `/registro`, `/verificar`, `/actualizar-biometria`).
    *   *Aporte a la Tesis:* Posee cronómetros inyectados que inician al momento de despachar una foto hacia el motor de IA, y luego miden el tiempo en que Postgres logra buscar ese vector en su memoria. Toda la recolección de métricas de investigación (Telemetría) se envía al disco duro desde este archivo al finalizar un endpoint. **Incluye la optimización de `AnyIO ThreadPool` (200 tokens) para permitir estreses reales de 150 usuarios.**

#### 📂 Sub-paquete: `app/core/` (Lógica de Negocio y Conectores)
*   📄 `app/core/face_logic.py`
    *   **El Cerebro Biométrico.** El archivo más pesado e importante. Contiene la función envolvente `obtener_vector_de_bytes()`.
    *   *Aporte a la Tesis:* Capta la imagen desde S3, determina bajo qué orden procesarla (`HOG` o `CNN`) y aplica **Pre-procesamiento Especializado** (`autocontrast` para CNN y `SMOOTH` para HOG) para evaluar la robustez algorítmica. Rastrea los milisegundos dedicados exclusivamente al Tensor Matemático.
*   📄 `app/core/database.py`
    *   **El Puente SQL.** Mantiene pools de conexiones persistentes usando la librería `psycopg2`. Asegura que cuando 500 personas se quieran loguear, FastAPI no "tumbe" la Base de Datos. **Incluye lógica de reintento forzado ante fallos de socket en entornos de alta carga.**
*   📄 `app/core/s3_config.py`
    *   **El Puente Cloud.** Usando `boto3`, administra la lógica de cómo convertir imágenes binarias y enviarlas a los anillos de MinIO/AWS S3, garantizando la organización a través de prefijos (`registro/` y `verificacion/`).

#### 📂 Sub-paquete: `app/models/` (Data Typing)
*   📄 `app/models/schemas.py`
    *   **El Policía de Seguridad (Pydantic).** Se asegura de que todas las respuestas que devuelve el servidor tengan formas estandarizadas y JSON predecibles, protegiendo a la API de mandar datos corruptos al FrontEnd o al script.

---

## 3. Resumen del Flujo de la Información (Life Cycle)

Cuando inicies tu experimento simulando a un usuario verificándose:
1.  **Ingreso:** `orquestador_lfw.py` envía la foto recuperada del dataset LFW a `POST /upload`.
2.  **Storage:** `main.py` usa `s3_config.py` para aislar esa foto en MinIO (`verificacion/obama.jpg`) y devuelve el string.
3.  **Procesamiento Inteligente:** El script toma el string y pide `POST /verificar?modelo_override=cnn`.
4.  **Extracción IA:** `main.py` envía la orden a `face_logic.py`. El servidor "suda" sacando el vector en RAM. `main.py` anota cuántos milisegundos demoró esta fase de sofocación.
5.  **Confirmación SQL:** `main.py` envía el vector extraído a PostgreSQL mediante `database.py`. La BD hace la búsqueda entre miles. Y `main.py` anota los pocos milisegundos que consumió esta fase.
6.  **Persistencia y Final:** Se inserta toda esta telemetría histórica en la tabla `log_verificaciones` y se le devuelve el `"Match Exitoso"` final a tu Bot.

---

## 4. Propuesta de Evolución: Arquitectura de Modelo Híbrido (HOG + CNN)

Como resultado de esta investigación, se propone para implementaciones futuras una **Arquitectura en Cascada**:
1. **Fase de Agilidad (HOG):** Resuelve el ~90% de los casos en condiciones óptimas.
2. **Fase de Resiliencia (CNN):** Se activa únicamente si la certeza es baja o la iluminación es < 40 lux.

*Nota: Esta funcionalidad es una recomendación arquitectónica derivada de los experimentos y no forma parte del despliegue base actual.*
