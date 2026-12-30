#!/bin/bash
# Publica numverse-voz con el modelo y la voz dentro de la imagen, para no bajarlos en cada arranque (Cloud Run limita eso a 600 Mbps).
# Con BORRAR quita después esa imagen: pesa más de lo gratis y Cloud Run guarda su propia copia de la versión publicada.
source "$(dirname "$0")/comun.sh"
COMPLETA="$REGION-docker.pkg.dev/$PROYECTO/voz/completo:ef339be"

if [ "${1:-}" = BORRAR ]; then
  gcloud artifacts docker images delete "$REGION-docker.pkg.dev/$PROYECTO/voz/completo" --delete-tags --quiet
  echo "LISTO. Quedan estas imágenes de la voz:"
  gcloud artifacts docker images list "$REGION-docker.pkg.dev/$PROYECTO/voz"
  exit
fi

carpeta=$(mktemp -d)
cat > "$carpeta/Dockerfile" <<FIN
FROM $IMAGEN
COPY voz.qvoice /datos/voz.qvoice
COPY modelo /datos/modelo
FIN
cat > "$carpeta/cloudbuild.yaml" <<FIN
steps:
  - name: gcr.io/google.com/cloudsdktool/google-cloud-cli:slim
    entrypoint: bash
    args: ["-c", "gcloud storage cp -r 'gs://$CARPETA/*' . --quiet && du -sh modelo voz.qvoice"]
  - name: gcr.io/cloud-builders/docker
    args: [build, -t, "$COMPLETA", .]
images: ["$COMPLETA"]
timeout: 3600s
FIN
gcloud builds submit "$carpeta" --config="$carpeta/cloudbuild.yaml"
gcloud run deploy "$SERVICIO" --image="$COMPLETA" --region="$REGION" --clear-volume-mounts --clear-volumes --quiet
echo; echo "LISTO. numverse-voz ya lleva el modelo dentro. Falta quitar la imagen: bash 3_modelo_dentro.sh BORRAR"
