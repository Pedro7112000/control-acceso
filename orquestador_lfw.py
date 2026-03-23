import sys
sys.stdout.reconfigure(encoding='utf-8')
import asyncio
import httpx
import time
from sklearn.datasets import fetch_lfw_people
import os
import io
import random
from PIL import Image, ImageEnhance

API_BASE_URL = "http://localhost:8000"
MUESTRAS_MAXIMAS = 500   # Escala para Experimento 1 (Tesis)
CONCURRENCIA_ESTRES = 150 # Usuarios simultáneos en Fase 2
TIMEOUT_GLOBAL = 900.0   # 15 minutos para evitar caídas en CPU lenta

TIMEOUT = httpx.Timeout(TIMEOUT_GLOBAL)

def convertir_numpy_a_bytes(img_numpy, factor_brillo=1.0):
    """Convierte el arreglo numpy de LFW a bytes jpg y permite ajustar el brillo"""
    img_numpy_8bit = (img_numpy * 255).astype('uint8')
    img_pil = Image.fromarray(img_numpy_8bit)
    
    # Aplicar estrés lumínico si el factor es diferente de 1.0
    if factor_brillo != 1.0:
        enhancer = ImageEnhance.Brightness(img_pil)
        img_pil = enhancer.enhance(factor_brillo)
        
    buffer = io.BytesIO()
    img_pil.save(buffer, format="JPEG")
    return buffer.getvalue()

async def disparar_upload(client, foto_bytes, proposito, empleado_id=None):
    """Fase Técnica: Aislar la subida a S3 de la IA"""
    files = {'file': ('lfw_face.jpg', foto_bytes, 'image/jpeg')}
    data = {'proposito': proposito}
    if empleado_id:
        data['empleado_id'] = empleado_id
    response = await client.post(f"{API_BASE_URL}/upload", files=files, data=data)
    response.raise_for_status()
    return response.json()['key_s3']

async def disparar_registro(client, empleado_id, key_s3, modelo_ia):
    """Fase 1: Evaluar Fracaso y Latencia Crudos"""
    data = {'empleado_id': empleado_id, 'keys_fotos': key_s3, 'modelo_override': modelo_ia}
    response = await client.post(f"{API_BASE_URL}/registro", data=data)
    # Permito silenciosamente errores 400 (Falso Rechazo de IA) porque eso es exáctamente 
    # lo que queremos registrar en `log_experimentos` para las gráficas.
    return response.status_code

async def disparar_verificacion_segura(client, key_s3, modelo_ia, semaforo):
    """Fase 2 Controlada: Evaluar Estrés Concurrente IA vs DB con cuello de botella para evitar OOM"""
    async with semaforo:
        data = {'key_foto': key_s3, 'modelo_override': modelo_ia}
        response = await client.post(f"{API_BASE_URL}/verificar", data=data)
        return response.status_code

async def orquestar_fase_1(client, rostros_muestra):
    print("\n=======================================================")
    print(f"🚀 [FASE 1] INICIANDO REGISTRO SECUENCIAL DE {len(rostros_muestra)} ROSTROS")
    print("Evaluando Tolerancia a Luz, Fracaso de Algoritmo y Latencia CPU pura.")
    print("=======================================================")
    
    # Se hace secuencial para poblar la DB organizadamente y no asfixiar el test temprano
    exitos_hog = []
    
    for i, rostro in enumerate(rostros_muestra):
        print(f"Procesando rostro {i+1}/{len(rostros_muestra)}: {rostro['empleado_id']}...")
        try:
            print(f"\n[{i}] Subiendo...", end=" ", flush=True)
            key_s3 = await disparar_upload(client, rostro['bytes'], "registro", rostro['empleado_id'])
            print("Upload OK.", end=" ", flush=True)

            print("HOG...", end=" ", flush=True)
            status_hog = await disparar_registro(client, rostro['empleado_id'], key_s3, "hog")
            if status_hog == 200:
                exitos_hog.append((rostro['empleado_id'], rostro['bytes']))
            print("HOG OK.", end=" ", flush=True)
            
            print("CNN...", end=" ", flush=True)
            await disparar_registro(client, rostro['empleado_id'], key_s3, "cnn")
            print("CNN OK.")
            
        except httpx.HTTPStatusError as e:
            msg = f"❌ Error HTTP {e.response.status_code} en iteración {i}: {e.response.text}\n"
            print(msg)
            with open("HTTP_ERRORS.txt", "a", encoding="utf-8") as f:
                f.write(msg)
        except Exception as e:
            msg = f"❌ Error interno en iteración {i}: {e}\n"
            print(msg)
            with open("HTTP_ERRORS.txt", "a", encoding="utf-8") as f:
                f.write(msg)
            
    return exitos_hog

async def orquestar_fase_2(client, existos_hog):
    print("\n=======================================================")
    print(f"🌪️ [FASE 2] INICIANDO PRUEBA DE ESTRÉS CONCURRENTE ARCHITECTÓNICO")
    print(f"Simulando {len(existos_hog)} empleados fichando al mismo tiempo.")
    print("=======================================================")
    
    # Preparar uploads de "fotos en vivo" comunales
    print(f"\n⏳ Preparando {len(existos_hog)} fotos en S3 para la prueba de estrés...", end="", flush=True)
    keys_verificacion = []
    for i, (emp_id, foto_bytes) in enumerate(existos_hog):
        key_s3 = await disparar_upload(client, foto_bytes, "verificacion")
        keys_verificacion.append(key_s3)
        if (i+1) % 50 == 0:
            print(f" {i+1}...", end="", flush=True)
    print("\n✅ Subida de imágenes completada. ¡Desatando la carga!")
        
    # Controlar el número MÁXIMO de conexiones simultáneas contra Docker (Previene colapso OOM de RAM)
    semaforo = asyncio.Semaphore(CONCURRENCIA_ESTRES) 

    print("\n🔥 Lanzando Concurrencia HOG...")
    tareas_hog = [disparar_verificacion_segura(client, key, "hog", semaforo) for key in keys_verificacion]
    start = time.time()
    resultados_hog = await asyncio.gather(*tareas_hog, return_exceptions=True)
    
    fallos_hog = sum(1 for r in resultados_hog if isinstance(r, Exception) or (isinstance(r, int) and r != 200))
    exitos_hog_count = len(resultados_hog) - fallos_hog
    
    print(f"⏳ Tiempo total HOG ({len(keys_verificacion)} peticiones): {round(time.time() - start, 2)}s")
    print(f"✅ Exitos: {exitos_hog_count} | ❌ Fallos/Timeouts: {fallos_hog}")

    print("\n🔥 Lanzando Concurrencia CNN (Preparate para ver la CPU sufrir)...")
    tareas_cnn = [disparar_verificacion_segura(client, key, "cnn", semaforo) for key in keys_verificacion]
    start = time.time()
    resultados_cnn = await asyncio.gather(*tareas_cnn, return_exceptions=True)
    
    fallos_cnn = sum(1 for r in resultados_cnn if isinstance(r, Exception) or (isinstance(r, int) and r != 200))
    exitos_cnn_count = len(resultados_cnn) - fallos_cnn
    
    print(f"⏳ Tiempo total CNN ({len(keys_verificacion)} peticiones): {round(time.time() - start, 2)}s")
    print(f"✅ Exitos: {exitos_cnn_count} | ❌ Fallos/Timeouts: {fallos_cnn}")


async def main():
    print("Buscando LFW Dataset local o descargando (Esto puede tardar un poco)...")
    lfw = fetch_lfw_people(color=True, min_faces_per_person=20, resize=1.0)
    imagenes, target, target_names = lfw.images, lfw.target, lfw.target_names
    
    # TIMEOUT global expandido a evitar caídas por encolamiento
    global TIMEOUT
    TIMEOUT = httpx.Timeout(TIMEOUT_GLOBAL) 
    indices_random = random.sample(range(len(imagenes)), min(MUESTRAS_MAXIMAS, len(imagenes)))
    
    rostros_muestra = []
    for idx in indices_random:
        empleado_id = target_names[target[idx]].replace(" ", "_").lower()
        id_unico = f"{empleado_id}_{random.randint(1000, 9999)}"
        
        # Simulación de condiciones lumínicas:
        # 20% Oscuro (factor 0.2), 80% Normal (1.0)
        prob = random.random()
        f_brillo = 0.2 if prob < 0.2 else 1.0
        
        rostros_muestra.append({
            "empleado_id": id_unico,
            "bytes": convertir_numpy_a_bytes(imagenes[idx], factor_brillo=f_brillo)
        })
        
    print(f"🎭 LFW Cargado. Entrenando experimento con {len(rostros_muestra)} rostros (20% oscuridad inyectada).")

    # Conexión persistente
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            exitos = await orquestar_fase_1(client, rostros_muestra)
            if exitos:
                await orquestar_fase_2(client, exitos)
            else:
                print("No hubieron suficientes éxitos en el Registro para probar la concurrencia.", flush=True)
        except Exception as top_err:
            print("Error catastrófico:", top_err)
            
    print("\n🏁 ¡FIN DEL EXPERIMENTO! Ejecuta `python analisis_resultados.py` para extraer las gráficas científicas.")

if __name__ == "__main__":
    import traceback
    try:
        asyncio.run(main())
    except Exception as e:
        with open("CRASH.txt", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        print("Fallo critico guardado en CRASH.txt")
