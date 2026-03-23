from fastapi import FastAPI, HTTPException, Form, UploadFile, File
from app.core.database import get_db_connection, release_db_connection
from app.core.face_logic import obtener_vector_de_bytes
from app.core.s3_config import obtener_bytes_s3, subir_bytes_s3
from app.models.schemas import RegistroResponse, VerificacionResponse
import numpy as np
from typing import Optional
import os
import time
import uuid
from anyio.to_thread import current_default_thread_limiter

app = FastAPI(title="Core Biométrico Facial - S3 Cloud (Enterprise Ready)")

@app.on_event("startup")
async def startup_event():
    # Aumentar el límite de hilos para permitir procesar más de 40 peticiones
    # síncronas bloqueantes (CPU-bound) de manera concurrente.
    current_default_thread_limiter().total_tokens = 200

def manejar_errores_facial(resultado: dict):
    error_msg = resultado.get("error")
    mensajes = {
        "NO_FACE_DETECTED": "No se detectó rostro en la imagen cruda.",
        "ENCODING_ERROR": "No se pudo extraer el vector del rostro detectado.",
        "S3_ERROR": "Imagen no accesible en la nube.",
        "PROCESSING_ERROR": "Error crítico en el motor de IA o al cargar la imagen."
    }
    return mensajes.get(error_msg, f"Error: {error_msg}")

# --- 0. UPLOAD ORGANIZADO ---
@app.post("/upload")
def upload_foto(
    file: UploadFile = File(...), 
    proposito: str = Form(...), # 'registro', 'verificacion'
    empleado_id: Optional[str] = Form(None)
):
    """
    Sube una foto a S3.
    - Registro: registro/empleado_id/foto.jpg (permanente, obligatorio el ID)
    - Verificación: verificacion/foto.jpg (temporal, todos juntos)
    """
    if proposito not in ["registro", "verificacion"]:
        raise HTTPException(400, "El propósito debe ser 'registro' o 'verificacion'.")
        
    if proposito == "registro":
        if not empleado_id:
            raise HTTPException(400, "El registro exige obligatoriamente un empleado_id.")
        prefijo = f"registro/{empleado_id}"
    else:
        # Verificacion (todos juntos)
        prefijo = "verificacion"
        
    file_key = f"{prefijo}/{file.filename}"
    
    file_bytes = file.file.read()
    exito = subir_bytes_s3(file_bytes, file_key, file.content_type)
    
    if not exito:
        raise HTTPException(500, "Falló la subida a S3.")
        
    return {"status": "success", "key_s3": file_key}

# --- 1. REGISTRO ---
@app.post("/registro", response_model=RegistroResponse)
def registrar(empleado_id: str = Form(...), keys_fotos: str = Form(...), modelo_override: Optional[str] = Form(None)):
    lista_keys = [k.strip() for k in keys_fotos.split(",")]
    if not lista_keys:
        raise HTTPException(status_code=400, detail="Debe proporcionar al menos un path de S3.")

    modelo_usado = modelo_override if modelo_override else os.getenv("DEFAULT_AI_MODEL", "hog")
    vectores = []
    
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        for key in lista_keys:
            foto_bytes = obtener_bytes_s3(key)
            if not foto_bytes:
                 continue # Omitimos fotos caidas

            resultado = obtener_vector_de_bytes(foto_bytes, modelo_ia=modelo_usado, es_registro=True)
            
            # --- GUARDAR LA TELEMETRÍA INMEDIATAMENTE (EXISTA O NO EL ROSTRO) ---
            tiempo_ms = resultado.get("tiempo_ms", 0)
            brillo = resultado.get("brightness", 0.0)
            resolucion = resultado.get("resolucion", "desconocida")
            ha_encontrado_rostro = not ("error" in resultado)

            cur.execute("""
                INSERT INTO log_experimentos (foto_s3_key, person_id, modelo_ia, tiempo_procesamiento_ms, nivel_iluminacion, resolucion_foto, ha_encontrado_rostro)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """, (key, empleado_id, modelo_usado, tiempo_ms, brillo, resolucion, ha_encontrado_rostro))

            if ha_encontrado_rostro:
                vectores.append(resultado["vector"])

        if not vectores:
            conn.commit() # Guardamos los fracasos en la bitacora de todas formas
            raise HTTPException(status_code=400, detail="Ninguna de las fotos proporcionadas contenía un rostro válido.")

        # --- GUARDAR EL CORE (Producción) ---
        vector_promedio = np.mean(np.array(vectores), axis=0).tolist()
        
        cur.execute("""
            INSERT INTO biometria_rostros (person_id, modelo, vector_facial, foto_url)
            VALUES (%s, %s, %s, %s);
        """, (empleado_id, modelo_usado, vector_promedio, lista_keys[0]))
        
        conn.commit()
        return {"status": "success", "mensaje": f"Registro completado [{modelo_usado}]", "empleado_id": empleado_id}
    finally:
        release_db_connection(conn)

# --- 2. ACTUALIZACIÓN (Misma lógica de alta calidad que Registro) ---
@app.put("/actualizar-biometria", response_model=RegistroResponse)
def actualizar_biometria(empleado_id: str = Form(...), keys_fotos: str = Form(...), modelo_override: Optional[str] = Form(None)):
    lista_keys = [k.strip() for k in keys_fotos.split(",")]
    if not lista_keys:
        raise HTTPException(status_code=400, detail="Debe proporcionar al menos un path de S3.")

    modelo_usado = modelo_override if modelo_override else os.getenv("DEFAULT_AI_MODEL", "hog")
    vectores = []
    
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        for key in lista_keys:
            foto_bytes = obtener_bytes_s3(key)
            if not foto_bytes:
                 continue

            resultado = obtener_vector_de_bytes(foto_bytes, modelo_ia=modelo_usado, es_registro=True)
            
            tiempo_ms = resultado.get("tiempo_ms", 0)
            brillo = resultado.get("brightness", 0.0)
            resolucion = resultado.get("resolucion", "desconocida")
            ha_encontrado_rostro = not ("error" in resultado)

            cur.execute("""
                INSERT INTO log_experimentos (foto_s3_key, person_id, modelo_ia, tiempo_procesamiento_ms, nivel_iluminacion, resolucion_foto, ha_encontrado_rostro)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
            """, (key, empleado_id, modelo_usado, tiempo_ms, brillo, resolucion, ha_encontrado_rostro))

            if ha_encontrado_rostro:
                vectores.append(resultado["vector"])

        if not vectores:
            conn.commit()
            raise HTTPException(status_code=400, detail="Ninguna foto contenía un rostro válido.")

        vector_promedio = np.mean(np.array(vectores), axis=0).tolist()

        cur.execute("SELECT id_extraccion FROM biometria_rostros WHERE person_id = %s AND modelo = %s", (empleado_id, modelo_usado))
        fila = cur.fetchone()
        if not fila:
            raise HTTPException(status_code=404, detail=f"No hay registro previo para {modelo_usado}.")

        cur.execute("""
            UPDATE biometria_rostros 
            SET vector_facial = %s, foto_url = %s, fecha_registro = NOW()
            WHERE id_extraccion = %s;
        """, (vector_promedio, lista_keys[0], fila[0]))
        
        conn.commit()
        return {"status": "success", "mensaje": f"Patrón biométrico actualizado [{modelo_usado}]", "empleado_id": empleado_id}
    finally:
        release_db_connection(conn)

# --- 3. VERIFICACIÓN MASIVA 1:N (Marcador de pared) ---
@app.post("/verificar", response_model=VerificacionResponse)
def verificar_masivo(key_foto: str = Form(...), modelo_override: Optional[str] = Form(None)):
    foto_bytes = obtener_bytes_s3(key_foto)
    if not foto_bytes:
        raise HTTPException(status_code=400, detail="S3_ERROR")

    modelo_usado = modelo_override if modelo_override else os.getenv("DEFAULT_AI_MODEL", "hog")

    # Inferencia IA experimental (entorno crudo)
    resultado = obtener_vector_de_bytes(foto_bytes, modelo_ia=modelo_usado, es_registro=False)
    tiempo_ia = resultado.get("tiempo_ms", 0)

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        if "error" in resultado:
            # Registrar fracaso IA
            cur.execute("""
                INSERT INTO log_verificaciones (foto_s3_key, modelo_ia, tiempo_extraccion_ia_ms, tiempo_busqueda_db_ms, distancia_euclidiana, match_exitoso, person_id_identificado)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (key_foto, modelo_usado, tiempo_ia, 0, None, False, None))
            conn.commit()
            raise HTTPException(status_code=400, detail=manejar_errores_facial(resultado))

        # Busqueda PostgreSQL
        db_start = time.time()
        cur.execute("""
            SELECT person_id, calcular_distancia_facial(vector_facial, %s) as distancia
            FROM biometria_rostros
            WHERE modelo = %s
            ORDER BY distancia ASC LIMIT 1;
        """, (resultado["vector"], modelo_usado))
        fila = cur.fetchone()
        tiempo_db = int((time.time() - db_start) * 1000)
        
        match_exitoso = bool(fila and fila[1] <= 0.6)
        distancia = fila[1] if fila else None
        
        person_id_detectado = fila[0] if fila else None
        
        # Registrar telemetria DB
        cur.execute("""
            INSERT INTO log_verificaciones (foto_s3_key, modelo_ia, tiempo_extraccion_ia_ms, tiempo_busqueda_db_ms, distancia_euclidiana, match_exitoso, person_id_identificado)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (key_foto, modelo_usado, tiempo_ia, tiempo_db, distancia, match_exitoso, person_id_detectado))
        conn.commit()

        if match_exitoso:
            return {"match": True, "empleado_id": str(fila[0]), "distancia": round(distancia, 4), "mensaje": "OK"}
        return {"match": False, "mensaje": "No reconocido", "distancia": round(distancia, 4) if distancia else None}
    finally:
        release_db_connection(conn)