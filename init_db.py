import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def inicializar_base_datos():
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5433"),
            database=os.getenv("DB_NAME", "biometria_db"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASS", "root")
        )
        conn.autocommit = True
        cur = conn.cursor()
        
        # 0. Limpiar tablas viejas (para recrearlas)
        cur.execute("DROP TABLE IF EXISTS log_verificaciones CASCADE;")
        cur.execute("DROP TABLE IF EXISTS log_experimentos CASCADE;")
        cur.execute("DROP TABLE IF EXISTS biometria_rostros CASCADE;")

        # 1. Crear tabla biométrica (Core Multi-Modelo)
        cur.execute("""
            CREATE TABLE biometria_rostros (
                id_extraccion SERIAL PRIMARY KEY,
                person_id VARCHAR NOT NULL,
                modelo VARCHAR NOT NULL,
                vector_facial DOUBLE PRECISION[] NOT NULL,
                foto_url VARCHAR,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # 2. Crear tabla de telemetría (Log Independiente Fase 1)
        cur.execute("""
            CREATE TABLE log_experimentos (
                id_log SERIAL PRIMARY KEY,
                foto_s3_key VARCHAR NOT NULL,
                person_id VARCHAR NOT NULL,
                modelo_ia VARCHAR NOT NULL,
                tiempo_procesamiento_ms INTEGER,
                nivel_iluminacion DOUBLE PRECISION,
                resolucion_foto VARCHAR,
                ha_encontrado_rostro BOOLEAN,
                fecha_prueba TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 3. Crear tabla de telemetría (Estrés Fase 2)
        cur.execute("""
            CREATE TABLE log_verificaciones (
                id_verificacion SERIAL PRIMARY KEY,
                foto_s3_key VARCHAR NOT NULL,
                modelo_ia VARCHAR NOT NULL,
                tiempo_extraccion_ia_ms INTEGER,
                tiempo_busqueda_db_ms INTEGER,
                distancia_euclidiana DOUBLE PRECISION,
                match_exitoso BOOLEAN,
                person_id_identificado VARCHAR,
                fecha_verificacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # 2. Crear función de distancia matemática
        cur.execute("""
            CREATE OR REPLACE FUNCTION calcular_distancia_facial(v1 DOUBLE PRECISION[], v2 DOUBLE PRECISION[])
            RETURNS DOUBLE PRECISION AS $$
            DECLARE
                sumatoria DOUBLE PRECISION := 0;
                i INTEGER;
            BEGIN
                FOR i IN 1..array_length(v1, 1) LOOP
                    sumatoria := sumatoria + power(v1[i] - v2[i], 2);
                END LOOP;
                RETURN sqrt(sumatoria);
            END;
            $$ LANGUAGE plpgsql;
        """)
        
        print("EXITO: Base de datos inicializada correctamente.")
        cur.close()
        conn.close()
    except Exception as e:
        print("FALLO: Error al inicializar DB:")
        print(repr(e))

if __name__ == "__main__":
    inicializar_base_datos()