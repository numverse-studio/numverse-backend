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

## Para Ngrok
Si deseas exponer tu API local a Internet, puedes usar Ngrok. Primero, instala Ngrok y luego ejecuta el siguiente comando en otra terminal:
```bash
ngrok http 8000
```
Esto generará una URL pública que redirige a tu servidor local.