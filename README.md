# 🚀 Proyecto Numverse 

Este proyecto de una API construida con **FastAPI**
---

## 📋 Requisitos previos

Antes de comenzar, asegúrate de tener instalado:

- Python 3.10 o superior  
- pip (gestor de paquetes de Python)



## 🧱 Crear un entorno virtual

### 🔹 En Windows
Abre la terminal (cmd o PowerShell) dentro del directorio del proyecto y ejecuta:
```bash
 1. python -m venv venv
 2. venv\Scripts\activate
 ```
 Para desactivar el entorno virtual escribir:
 ```bash
 1. deactivate
 ```

 ## 🧩 Instalar dependencias del proyecto
 Con el entorno activado, instala las dependencias necesarias desde el archivo requirements.txt:
 ```bash
 pip install -r requirements.txt
 ```
 Si agregas nuevos paquetes más adelante, puedes actualizar el archivo con:
 ```bash
 pip freeze > requirements.txt
 ```

 ## ▶️ Ejecutar la aplicación FastAPI
 Para iniciar el servidor local, usa el siguiente comando:
 ```bash
 python -m uvicorn app.main:app --reload
 ```

 Por defecto, la API se ejecutará en: http://127.0.0.1:8000

 ## 📄 Documentación automática
 FastAPI genera automáticamente documentación interactiva de los endpoints.

 - ReDoc: http://127.0.0.1:8000/redoc

 ## 🤖 Consumo de Gemini

 | Variable | Para qué sirve | Por defecto |
 |---|---|---|
 | `GEN_MODEL` | Modelo que analiza la foto | `gemini-3.8-flash` |
 | `GEN_THINKING_LEVEL` | Nivel de razonamiento: `LOW`, `MEDIUM` o `HIGH` | vacío (el del modelo) |
 | `AI_TEST_UIDS` | Cuentas que reciben respuestas de ejemplo, sin llamar a Gemini. Separadas con `;` | vacío (apagado) |

 - En local, `AI_TEST_UIDS=*` activa el modo de prueba para todas las cuentas. En Cloud Run el `*` se ignora.
 - En producción, `GEN_THINKING_LEVEL` y `AI_TEST_UIDS` se cambian en las variables de sustitución del activador de Cloud Build (`_GEN_THINKING_LEVEL` y `_AI_TEST_UIDS`).
 - Cada llamada deja una línea `ai_usage` en los registros, solo con números.
 - Para comparar modelos con tus propias fotos: `python scripts/comparar_modelos.py CARPETA`
- La IA adapta la explicación al grado del perfil (1.º a 3.º). Para ver la diferencia con tus propias fotos: `python scripts/comparar_grados.py CARPETA`

 ## 🔊 Voz de los pasos

 | Variable | Para qué sirve | Por defecto |
 |---|---|---|
 | `VOICE_URL` | Dirección de `numverse-voz`, el servicio que genera el audio ([voice_service](voice_service/README.md)) | vacío (voz apagada) |
 | `VOICE_MONTHLY_SECONDS` | Segundos de voz al mes. Al llegar, la voz se apaga hasta el mes siguiente para no pasar lo gratis | `23000` |

 - `POST /voice/wake` enciende la voz y responde 204 cuando está lista. `POST /voice/speak` recibe `{"text": "..."}` y devuelve un WAV.
 - Las dos piden sesión. Si la voz está apagada, falla o llegó al tope responden 503 y la app sigue sin sonido.
 - En producción se cambian en el activador de Cloud Build (`_VOICE_URL` y `_VOICE_MONTHLY_SECONDS`).
 - La cuenta del mes está en Firestore, en `voice_usage`. Cada llamada deja una línea `voice_usage` en los registros, solo con números.

 ## 🧪 Pruebas
 No llaman a Google ni usan claves:
 ```bash
 python -m unittest discover tests
 ```
