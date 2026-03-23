import os
import psycopg2
import boto3
from botocore.config import Config
from dotenv import load_dotenv
import face_recognition
import sys

load_dotenv()

def diagnostico_sistema():
    print("🔍 Iniciando Diagnóstico de Infraestructura Biométrica...\n")
    
    # 1. Verificar PostgreSQL
    print("--- [1/3] POSTGRESQL (Base de Datos) ---")
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5433"),
            database=os.getenv("DB_NAME", "biometria_db"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASS", "root"),
            connect_timeout=5
        )
        print("✅ Conexión exitosa a PostgreSQL.")
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            print(f"   Versión: {cur.fetchone()[0][:30]}...")
            cur.execute("SELECT count(*) FROM biometria_rostros;")
            print(f"   Registros Biométricos: {cur.fetchone()[0]}")
        conn.close()
    except Exception as e:
        print(f"❌ FALLO en PostgreSQL: {e}")

    # 2. Verificar S3 (MinIO)
    print("\n--- [2/3] S3 / MINIO (Almacenamiento) ---")
    try:
        s3_config = Config(region_name=os.getenv("AWS_REGION", "us-east-1"), connect_timeout=5)
        s3 = boto3.client(
            's3',
            endpoint_url=os.getenv("AWS_ENDPOINT_URL_S3"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            config=s3_config
        )
        bucket = os.getenv("S3_BUCKET_NAME", "control-acceso")
        s3.head_bucket(Bucket=bucket)
        print(f"✅ Conexión exitosa a S3 (Bucket: '{bucket}').")
    except Exception as e:
        print(f"❌ FALLO en S3/MinIO: {e}")

    # 3. Verificar IA (face_recognition / dlib)
    print("\n--- [3/3] MOTOR IA (Biometría) ---")
    try:
        import dlib
        print(f"✅ face_recognition {face_recognition.__version__} cargado.")
        print(f"✅ dlib {dlib.__version__} cargado.")
        print(f"   Soporte CUDA (GPU): {'Sí' if dlib.DLIB_USE_CUDA else 'No (Uso de CPU obligatorio)'}")
    except Exception as e:
        print(f"❌ FALLO en Motor IA: {e}")

    print("\n🏁 Diagnóstico finalizado.")

if __name__ == "__main__":
    diagnostico_sistema()
