import psycopg2
from psycopg2 import pool
import os
import time
from dotenv import load_dotenv

load_dotenv()

# Configuración de argumentos de conexión para Nube
# Estos parámetros evitan el error "server closed the connection"
connect_args = {
    "sslmode": os.getenv("DB_SSL_MODE", "require"), # Cambiado a 'require' por seguridad
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 5,
    "connect_timeout": 10
}

try:
    # Se usa ThreadedConnectionPool porque FastAPI despacha peticiones
    # síncronas usando un ThreadPoolExecutor (multi-threading).
    connection_pool = psycopg2.pool.ThreadedConnectionPool(
        5, 
        150, # Aumentado a 150 para soportar estreses masivos de concurrencia
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        **connect_args # Pasamos los argumentos de persistencia
    )
    if connection_pool:
        print("✅ Conexión exitosa y persistente al Pool de la nube.")
except Exception as e:
    print(f"❌ Error al conectar a la base de datos: {e}")
    connection_pool = None

def get_db_connection():
    if not connection_pool:
        return None
        
    # Reintentar hasta 3 veces si la conexión del pool está "sucia" o cerrada
    for intento in range(3):
        try:
            conn = connection_pool.getconn()
            # Validamos que la conexión siga viva antes de entregarla
            with conn.cursor() as cur:
                cur.execute('SELECT 1')
            return conn
        except Exception as e:
            print(f"⚠️ Intento {intento+1} fallido al obtener conexión: {e}")
            # Si logramos obtener la conexión pero falló el SELECT 1, hay que devolverla al pool como sucia
            try:
                if 'conn' in locals():
                    connection_pool.putconn(conn, close=True)
            except:
                pass
            time.sleep(0.1) # Breve espera antes de reintentar
            
    return None

def release_db_connection(conn):
    if connection_pool and conn:
        try:
            # Es vital asegurar que cualquier transacción pendiente se cierre
            # antes de devolver la conexión al pool
            if not conn.closed:
                conn.rollback() 
            connection_pool.putconn(conn)
        except Exception as e:
            print(f"⚠️ Error al liberar conexión: {e}")