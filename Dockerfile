# Usar una imagen base ligera de Python 3.12
FROM python:3.12-slim

# Evitar que Python genere archivos .pyc y permitir logs en tiempo real
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Instalar dependencias de sistema necesarias para face_recognition (dlib) y psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    git \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    libgtk-3-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Establecer directorio de trabajo
WORKDIR /app

# Copiar requirements primero para aprovechar la caché de Docker
COPY requirements.txt .

# Instalar dependencias de Python (incluyendo setuptools requerido por face_recognition en Python 3.12)
RUN pip install --no-cache-dir "setuptools<70.0.0"
RUN pip install --no-cache-dir -r requirements.txt

# Instalar los modelos de reconocimiento facial requeridos desde el repo git
RUN pip install --no-cache-dir git+https://github.com/ageitgey/face_recognition_models

# Copiar el código de la aplicación (el .dockerignore filtrará lo innecesario)
COPY . .

# Exponer el puerto que usa App Runner (por defecto suele ser 8080, pero FastAPI usa 8000 internamente)
# Configuraremos uvicorn para escuchar en el puerto 8080
EXPOSE 8080

# Comando para arrancar la aplicación
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
