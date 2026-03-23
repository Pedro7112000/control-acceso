import boto3
import psycopg2
import os
import shutil
from dotenv import load_dotenv
from botocore.config import Config

load_dotenv()

def deep_clean():
    print("🧹 Iniciando limpieza profunda del entorno de experimentación...")

    # 1. Limpiar Base de Datos (Tablas de Telemetría y Biometría)
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5433"),
            database=os.getenv("DB_NAME", "biometria_db"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASS", "root")
        )
        cur = conn.cursor()
        print("📁 Vaciando tablas en PostgreSQL...")
        cur.execute("TRUNCATE TABLE log_experimentos, log_verificaciones, biometria_rostros RESTART IDENTITY;")
        conn.commit()
        cur.close()
        conn.close()
        print("✅ Base de datos limpia (Tablas log_experimentos, log_verificaciones, biometria_rostros).")
    except Exception as e:
        print(f"❌ Error al limpiar base de datos: {e}")

    # 2. Limpiar S3 (MinIO)
    try:
        s3_config = Config(region_name=os.getenv("AWS_REGION", "us-east-1"))
        s3_client = boto3.client(
            's3',
            endpoint_url=os.getenv("AWS_ENDPOINT_URL_S3"),
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            config=s3_config
        )
        bucket_name = os.getenv("S3_BUCKET_NAME", "control-acceso")
        
        print(f"☁️ Vaciando bucket S3: {bucket_name}...")
        objects = s3_client.list_objects_v2(Bucket=bucket_name)
        if 'Contents' in objects:
            delete_keys = {'Objects': [{'Key': obj['Key']} for obj in objects['Contents']]}
            s3_client.delete_objects(Bucket=bucket_name, Delete=delete_keys)
            print(f"✅ S3 Bucket '{bucket_name}' vaciado ({len(objects['Contents'])} archivos eliminados).")
        else:
            print(f"ℹ️ El bucket '{bucket_name}' ya está vacío.")
    except Exception as e:
        print(f"❌ Error al limpiar S3: {e}")

    # 3. Limpiar Resultados Locales
    try:
        output_dir = "resultados_tesis"
        if os.path.exists(output_dir):
            print(f"📂 Limpiando carpeta local: {output_dir}...")
            for filename in os.listdir(output_dir):
                file_path = os.path.join(output_dir, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception as e:
                    print(f'Error al borrar {file_path}. Razón: {e}')
            print(f"✅ Carpeta '{output_dir}' limpia.")
    except Exception as e:
        print(f"❌ Error al limpiar resultados locales: {e}")

    print("\n✨ ¡Entorno 100% limpio! Ya puedes correr el nuevo experimento.")

if __name__ == "__main__":
    deep_clean()
