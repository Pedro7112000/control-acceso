import boto3
import os
import io
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

# Configuración de optimización para S3
# 'max_pool_connections' permite manejar múltiples descargas en paralelo sin esperar
s3_config = Config(
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    max_pool_connections=150, # Subimos a 150 para evitar esperas en la descarga de imágenes
    retries={'max_attempts': 2},
    connect_timeout=5, # 5 segundos para conectar
    read_timeout=10    # 10 segundos para leer la foto
)

# Inicializamos el cliente una sola vez para que sea persistente
endpoint_url = os.getenv("AWS_ENDPOINT_URL_S3")
s3_client = boto3.client(
    's3',
    endpoint_url=endpoint_url if endpoint_url else None,
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    config=s3_config
)

BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

def obtener_bytes_s3(file_key: str):
    """
    Descarga la imagen directamente a la memoria RAM (BytesIO).
    Esto es mucho más rápido que usar URLs externas o guardar en disco.
    """
    try:
        response = s3_client.get_object(Bucket=BUCKET_NAME, Key=file_key)
        # Leemos el cuerpo de la respuesta (los bytes de la imagen)
        return response['Body'].read()
    except Exception as e:
        print(f"❌ Error al descargar de S3 ({file_key}): {e}")
        return None

def subir_bytes_s3(file_bytes: bytes, file_key: str, content_type: str = "image/jpeg"):
    """
    Sube un archivo a S3 organizándolo con prefijos.
    Crea el bucket si no existe (útil en entornos locales de MinIO).
    """
    try:
        try:
            s3_client.head_bucket(Bucket=BUCKET_NAME)
        except:
            s3_client.create_bucket(Bucket=BUCKET_NAME)
            
        s3_client.put_object(
            Bucket=BUCKET_NAME, 
            Key=file_key, 
            Body=file_bytes,
            ContentType=content_type
        )
        return True
    except Exception as e:
        print(f"❌ Error al subir a S3 ({file_key}): {e}")
        return False