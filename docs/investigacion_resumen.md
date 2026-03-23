# Resumen de Investigación: Impacto Arquitectónico y Estrés Computacional de Modelos Biométricos (HOG vs CNN)

## RESUMEN
Como problema, en la actualidad, la implementación de sistemas de autenticación biométrica facial en entornos corporativos de alta concurrencia enfrenta un conflicto crítico de diseño: el desequilibrio entre la precisión algorítmica y la viabilidad de la infraestructura tecnológica. A pesar de que el reconocimiento facial es una tecnología madura, existe una tendencia en las organizaciones a seleccionar modelos de Inteligencia Artificial basándose únicamente en su tasa de acierto (precisión teórica), ignorando el estrés computacional, la latencia sistémica y los costos operativos (TCO) que estos imponen.

Este enfoque fragmentado genera **tres nodos problemáticos fundamentales** que afectan la escalabilidad y sostenibilidad de los sistemas de control de acceso:

1.  **El Cuello de Botella de la Inferencia:** Mientras que los motores de bases de datos modernos, como PostgreSQL con extensiones vectoriales, pueden procesar miles de registros en pocos milisegundos mediante la distancia euclidiana, el proceso de extracción de características (inferencia) actúa como un "embudo" tecnológico. Modelos de alta precisión como las Redes Neuronales Convolucionales (CNN) imponen una carga masiva sobre la CPU, lo que en picos de tráfico —como el ingreso simultáneo de empleados en horas punta— puede degradar la experiencia del usuario o colapsar el servicio si no se cuenta con hardware costoso de aceleración (GPU).
2.  **La Fragilidad ante Condiciones No Controladas:** Por el contrario, modelos ligeros como HOG (Histogram of Oriented Gradients) ofrecen una velocidad superior en infraestructuras convencionales, pero presentan una alta sensibilidad ante variaciones mínimas de iluminación o ángulos de captura. Esta limitación traslada el costo del software al hardware físico, obligando a las organizaciones a invertir en dispositivos de captura de alta gama y entornos controlados para compensar la debilidad intrínseca del algoritmo.
3.  **La Carencia de Métricas Empíricas Comparativas:** Existe una brecha de conocimiento significativa sobre cómo escalan estos algoritmos bajo condiciones de estrés real y cómo interactúan con la latencia total del sistema (desde el almacenamiento en S3 hasta la búsqueda SQL). Sin un estudio sistemático que contraste empíricamente el compromiso (trade-off) entre eficiencia computacional y eficacia biométrica, la selección de la arquitectura IA se convierte en una decisión basada en suposiciones teóricas y no en el rendimiento técnico real.

En consecuencia, el problema central radica en la falta de datos técnicos que permitan determinar el equilibrio óptimo para desplegar sistemas de reconocimiento facial que sean, simultáneamente, precisos para la seguridad empresarial y eficientes para la infraestructura de TI disponible.

### Objetivo de la investigación
Contrastar empíricamente el desempeño de los modelos de reconocimiento facial (HOG vs. CNN) utilizando una **arquitectura funcional distribuida** —basada en AWS S3, FastAPI y PostgreSQL— como plataforma operativa de experimentación. A través de este entorno base, se busca determinar el equilibrio óptimo entre la precisión de la detección biométrica y la eficiencia en el uso de recursos computacionales, permitiendo identificar y mitigar los cuellos de botella sistémicos mediante pruebas de estrés concurrente que simulan picos reales de tráfico en entornos corporativos.

### Metodología
Esta investigación sigue un enfoque cuantitativo y experimental que utiliza el dataset estándar **Labeled Faces in the Wild (LFW)** para garantizar la validez científica de las pruebas. El proceso se divide en dos fases críticas: 
- **Evaluación Secuencial:** Para determinar la latencia base y la tasa de detección de los algoritmos HOG y CNN bajo condiciones de aislamiento.
- **Prueba de Estrés Concurrente:** Simulación del acceso simultáneo de **hasta 150 usuarios** en una infraestructura corporativa de recursos acotados (2 vCPU / 8GB RAM), sobre una base de **500 registros previos**. 

Durante el experimento, se emplea un sistema de telemetría integrado en PostgreSQL que captura métricas precisas de tiempos de ejecución de cada sub-proceso, niveles de iluminación y eficiencia en la búsqueda vectorial, permitiendo un análisis estadístico riguroso de cada componente de la arquitectura.

### Resultados y Discusión
Los resultados revelarán un contraste significativo en el desempeño de los modelos, confirmando que, si bien el algoritmo CNN ofrece una mayor precisión ante variaciones ambientales (reduciendo drásticamente los **Falsos Rechazos de Detección** en baja luz), su latencia de inferencia es **aproximadamente 3.4 veces superior** a la de HOG bajo estrés masivo, actuando como el principal limitante para la escalabilidad en ausencia de aceleración por hardware. 

Asimismo, las métricas demuestran que la carga computacional se concentra masivamente en la transformación de píxeles a vectores (inferencia), mientras que la búsqueda y persistencia en la base de datos PostgreSQL presentan tiempos de respuesta despreciables. Estos hallazgos validan que el cuello de botella arquitectónico reside en la capa de IA y no en la gestión de datos, fundamentando la **propuesta tecnológica de una arquitectura de decisión híbrida** (Cascada Biométrica) como solución técnica para escalar el sistema sin comprometer la seguridad ni incurrir en costos de hardware prohibitivos.

---

## OBJETIVO GENERAL
Evaluar el compromiso técnico y operativo entre la precisión algorítmica y la eficiencia computacional de los modelos de reconocimiento facial (HOG vs. CNN) en entornos de alta concurrencia, con el fin de determinar el equilibrio óptimo para el despliegue de sistemas de control de acceso sostenibles en infraestructuras de TI convencionales.

### Objetivos Específicos (OE)
*   **OE1. Validar una arquitectura de referencia distribuida:** Proponer y someter a prueba una estructura de solución distribuida (S3, FastAPI, PostgreSQL) que permita la telemetría y el análisis independiente de cada etapa del flujo biométrico.
*   **OE2. Cuantificar y aislar el cuello de botella sistémico:** Medir y comparar los tiempos de procesamiento de HOG y CNN bajo condiciones de estrés (N=150), contrastando el "costo de inferencia" frente al "costo de búsqueda" para identificar la saturación crítica de recursos.
*   **OE3. Determinar la robustez algorítmica y eficacia biométrica:** Analizar la tasa de éxito de ambos modelos frente a diferentes niveles de iluminación y resoluciones, identificando los límites de **Falso Rechazo y Precisión** de cada enfoque (HOG vs. CNN).
*   **OE4. Evaluar la viabilidad de la infraestructura (Relación Precisión/TCO):** Correlacionar la eficacia biométrica con los requerimientos de hardware (CPU vs. GPU) para proporcionar una base empírica en la toma de decisiones basada en el costo total de propiedad (TCO).
*   **OE5. Formular una estrategia de decisión híbrida como propuesta de escalabilidad:** Proponer un modelo de optimización que combine la agilidad de los algoritmos clásicos con la resiliencia de los modelos profundos para maximizar la fluidez del usuario en condiciones de alta demanda.
