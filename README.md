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
