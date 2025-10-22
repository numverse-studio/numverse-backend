from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="Numverse API",
    description="API para la gestión de recursos en Numverse.",
    version="1.0.0",
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
)

@app.get("/", tags=["Inicio"])
def read_root():
    """Mensaje de bienvenida"""
    return {"message": "¡Bienvenido a la API con Swagger!"}


# --- Personalización del esquema OpenAPI ---
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        license_info=app.license_info,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
