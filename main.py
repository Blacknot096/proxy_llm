import time
import re
import requests
from datetime import datetime
from fastapi import FastAPI, HTTPException
from modelos import PeticionEntrada, DatosInferencia, ResultadoInferencia

app = FastAPI()

# ==========================================
# CONFIGURACIÓN Y PROMPTS
# ==========================================
URL_LM_STUDIO = "http://localhost:1234/v1/chat/completions"

SYSTEM_PROMPT = (
    "Actúa como un generador de pruebas unitarias experto. "
    "Tu tarea es recibir una función y devolver exclusivamente el código de la prueba unitaria "
    "usando la librería estándar del lenguaje. "
    "REGLAS ESTRICTAS: "
    "1. Devuelve ÚNICAMENTE código. "
    "2. No incluyas explicaciones, saludos ni comentarios de texto. "
    "3. Si usas bloques de código, asegúrate de que sea lo único en la respuesta."
)

# ==========================================
# FUNCIONES DE APOYO (Lógica de Negocio)
# ==========================================

def limpiar_codigo(texto: str) -> str:
    """Extrae el código puro eliminando marcas de Markdown (```)."""
    patron = r"```(?:\w+)?\n(.*?)\n```"
    match = re.search(patron, texto, re.DOTALL)
    if match:
        return match.group(1).strip()
    return texto.strip()

def es_coherente(codigo: str, lenguaje: str) -> bool:
    """Valida si la respuesta contiene elementos técnicos del lenguaje."""
    indicadores = {
        "python": ["import", "def", "assert", "test"],
        "java": ["import", "public class", "void", "@Test"],
        "javascript": ["require", "expect", "test", "describe"]
    }
    keywords = indicadores.get(lenguaje.lower(), ["test", "assert"])
    coincidencias = sum(1 for word in keywords if word in codigo.lower())
    return coincidencias >= 2

def log_peticion(resultado: ResultadoInferencia, lenguaje: str):
    """Imprime el log con el formato exacto requerido."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "Éxito" if resultado.exitoso else f"Fallo ({resultado.mensaje_error})"
    print(f"{timestamp} | {lenguaje} | {resultado.latencia_ms:.2f} ms | {status}")

# ==========================================
# ENDPOINT PRINCIPAL
# ==========================================

@app.post("/proxy/generar-test")
async def proxy_inference(entrada: PeticionEntrada):
    start_time = time.time()
    
    # DOP: Estructura inmutable para el proceso
    datos_proceso = DatosInferencia(
        lenguaje=entrada.lenguaje,
        codigo_limpio=entrada.codigo.strip(),
        timestamp_llegada=start_time
    )

    try:
        # 1. Llamada al modelo (LM Studio)
        response = requests.post(URL_LM_STUDIO, json={
            "model": "google-gemma-3-4b",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Lenguaje: {datos_proceso.lenguaje}\nCódigo: {datos_proceso.codigo_limpio}"}
            ],
            "temperature": 0.0 # Determinismo
        }, timeout=60)
        
        response.raise_for_status()
        raw_output = response.json()["choices"][0]["message"]["content"]
        
        # 2. Limpieza y Validación de Salida
        codigo_final = limpiar_codigo(raw_output)
        
        if not es_coherente(codigo_final, datos_proceso.lenguaje):
            raise ValueError("Respuesta incoherente: No parece código de prueba válido.")

        # 3. Construcción de resultado exitoso
        latencia = (time.time() - start_time) * 1000
        resultado = ResultadoInferencia(codigo_prueba=codigo_final, latencia_ms=latencia, exitoso=True)

    except Exception as e:
        # Manejo de errores estructurado (Requisito del proyecto)
        latencia = (time.time() - start_time) * 1000
        msg_error = "Modelo no disponible" if "conn" in str(e).lower() else str(e)
        
        resultado = ResultadoInferencia(codigo_prueba="", latencia_ms=latencia, exitoso=False, mensaje_error=msg_error)
        log_peticion(resultado, datos_proceso.lenguaje)
        
        raise HTTPException(status_code=500, detail={
            "error": "Error del Motor de Inferencia",
            "status": 500,
            "detalle": msg_error
        })

    # Log y retorno exitoso
    log_peticion(resultado, datos_proceso.lenguaje)
    return {"unit_test": resultado.codigo_prueba}