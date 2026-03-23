import face_recognition
import io
import time
from PIL import Image, ImageOps, ImageStat, ImageFilter
import numpy as np

def obtener_vector_de_bytes(imagen_bytes: bytes, modelo_ia: str, es_registro: bool = False):
    tiempo_inicio = time.time()
    try:
        # 1. Carga cruda desde memoria
        img_pil = Image.open(io.BytesIO(imagen_bytes)).convert("RGB")
        alto_img, ancho_img = img_pil.size[1], img_pil.size[0]
        resolucion = f"{ancho_img}x{alto_img}"
        
        # --- CÁLCULO DE BRILLO ---
        stat = ImageStat.Stat(img_pil.convert('L'))
        brillo_promedio = stat.mean[0]

        # 2. NORMALIZACIÓN (Pre-procesamiento Especializado):
        # Para CNN estiramos el histograma para resaltar texturas profundas.
        # Para HOG suavizamos para eliminar ruido que genera bordes falsos.
        if modelo_ia == "cnn":
            img_pil = ImageOps.autocontrast(img_pil)
        else:
            img_pil = img_pil.filter(ImageFilter.SMOOTH)
            
        imagen = np.array(img_pil)
        
        # 3. LOCALIZACIÓN
        veces_upsample = 0
        face_locations = face_recognition.face_locations(imagen, number_of_times_to_upsample=veces_upsample, model=modelo_ia)
        
        if not face_locations:
            tiempo_procesamiento_ms = int((time.time() - tiempo_inicio) * 1000)
            alto_img, ancho_img, _ = imagen.shape
            # 6. GENERAR VECTOR= face_recognition.face_encodings(imagen, [rostro_principal_loc], num_jitters=1)
            return {
                "error": "NO_FACE_DETECTED",
                "tiempo_ms": tiempo_procesamiento_ms,
                "brightness": round(brillo_promedio, 2),
                "resolucion": resolucion,
                "modelo_ia": modelo_ia
            }
        
        # Enfoque siempre al rostro principal (más grande)
        rostro_principal_loc = max(face_locations, key=lambda loc: (loc[2] - loc[0]) * (loc[1] - loc[3]))
        
        # 4. GENERAR VECTOR (Inferencia Pura)
        # num_jitters fijado a 1 para medir tiempo base estricto sin multiplicadores artificiales
        encodings = face_recognition.face_encodings(imagen, [rostro_principal_loc], num_jitters=1)
        
        tiempo_procesamiento_ms = int((time.time() - tiempo_inicio) * 1000)
        
        if encodings:
            return {
                "vector": encodings[0].tolist(), 
                "brightness": round(brillo_promedio, 2),
                "tiempo_ms": tiempo_procesamiento_ms,
                "resolucion": resolucion,
                "modelo_ia": modelo_ia
            }
        
        return {
            "error": "ENCODING_ERROR", 
            "tiempo_ms": tiempo_procesamiento_ms, 
            "brightness": round(brillo_promedio, 2), 
            "resolucion": resolucion, 
            "modelo_ia": modelo_ia
        }
        
    except Exception as e:
        print(f"❌ Error crítico en face_logic: {e}")
        return {"error": "PROCESSING_ERROR"}