# Lo que comparten los demás pasos. No se corre solo.
set -euo pipefail
REGION=us-central1
SERVICIO=numverse-voz
PROYECTO=$(gcloud config get-value project 2>/dev/null || true)
CUENTA=$(gcloud config get-value account 2>/dev/null || true)
if [ -z "$PROYECTO" ] || [ "$PROYECTO" = "(unset)" ]; then
  echo "Falta elegir el proyecto. Escribe: gcloud config set project ID-DE-TU-PROYECTO"; exit 1
fi
# El proyecto correcto es el que ya tiene el backend
if ! gcloud run services describe numverse-backend --region "$REGION" --format="value(metadata.name)" > /dev/null 2>&1; then
  echo "En el proyecto $PROYECTO no está numverse-backend. Revisa el proyecto y la cuenta ($CUENTA). No se hizo nada."; exit 1
fi
CARPETA="$PROYECTO-voz"
IDENTIDAD="$SERVICIO@$PROYECTO.iam.gserviceaccount.com"
IMAGEN="$REGION-docker.pkg.dev/$PROYECTO/voz/motor:ef339be"
echo "Proyecto: $PROYECTO · Cuenta: $CUENTA"; echo
