from pydantic import BaseModel, Field
from dataclasses import dataclass

# ==========================================
# FRONTERA EXTERNA (Validación de entrada)
# ==========================================

# Pydantic se encarga de recibir el JSON y rechazarlo automáticamente
# si viene vacío o le faltan campos.
class PeticionEntrada(BaseModel):
    # Field(...) asegura que el campo es obligatorio y min_length evita strings vacíos ""
    lenguaje: str = Field(..., min_length=1, description="Nombre del lenguaje")
    codigo: str = Field(..., min_length=5, description="Cuerpo de la función")


# ==========================================
# COMUNICACIÓN INTERNA (Paradigma DOP)
# ==========================================

# El decorador @dataclass(frozen=True) hace que la clase sea INMUTABLE.
# Una vez creada, nadie puede hacer `datos.lenguaje = "otro"` accidentalmente.
@dataclass(frozen=True)
class DatosInferencia:
    lenguaje: str
    codigo_limpio: str
    timestamp_llegada: float

@dataclass(frozen=True)
class ResultadoInferencia:
    codigo_prueba: str
    latencia_ms: float
    exitoso: bool
    mensaje_error: str = ""
    