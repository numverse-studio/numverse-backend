# 🚀 Proyecto Numverse 

Este proyecto de una API construida con **FastAPI** y un **Swagger UI**.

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
 uvicorn main:app --reload
 ```

 Por defecto, la API se ejecutará en: http://127.0.0.1:8000

 ## 📄 Documentación automática
 FastAPI genera automáticamente documentación interactiva de los endpoints.

 - Swagger UI: http://127.0.0.1:8000/docs
 - ReDoc: http://127.0.0.1:8000/redoc