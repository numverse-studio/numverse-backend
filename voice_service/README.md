# numverse-voz

El servicio privado de Cloud Run que convierte los pasos en audio. Solo lleva el motor [qwen3-tts](https://github.com/gabriele-mastrapasqua/qwen3-tts) (MIT), el modelo Qwen3-TTS 1.7B Base (Apache 2.0) y la grabación de referencia de la voz.

**No se publica solo:** unir a `deploy` publica el backend, no esto. Se lanza a mano desde [Cloud Shell](https://shell.cloud.google.com), en el proyecto que ya tiene `numverse-backend`.

| Paso | Qué hace |
|---|---|
| `bash 1_guardar_modelo.sh` | Guarda el modelo (4.5 GB) y `~/voz.qvoice` en una carpeta privada. Tarda cerca de una hora |
| `bash 2_publicar.sh` | Compila el motor y publica el servicio, privado y con una sola máquina |
| `bash 3_modelo_dentro.sh` | Mete el modelo en la imagen: arranca en unos 20 s en lugar de 80 |
| `bash 3_modelo_dentro.sh BORRAR` | Quita esa imagen para no pagar por guardarla. El servicio sigue funcionando |
| `bash 4_permiso_backend.sh` | Deja que el backend lo use y muestra la dirección para `_VOICE_URL` |

- `voz.qvoice` es la grabación de la voz y **no va en este repositorio**, que es público.
- Cambiar cualquier ajuste del servicio obliga a repetir el paso 3: su imagen ya no está guardada.
