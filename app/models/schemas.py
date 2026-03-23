from pydantic import BaseModel
from typing import Optional

class RegistroResponse(BaseModel):
    status: str
    mensaje: str
    empleado_id: str  # Aseguramos que acepte el UUID como string

class VerificacionResponse(BaseModel):
    match: bool
    empleado_id: Optional[str] = None
    distancia: Optional[float] = None
    mensaje: str

# Si usas un esquema para el cuerpo de las peticiones (opcional, pero recomendado)
class RegistroRequest(BaseModel):
    empleado_id: str
    keys_fotos: str # Para que en la documentación sepa que son rutas de S3