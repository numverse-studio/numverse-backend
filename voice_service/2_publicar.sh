#!/bin/bash
# Compila el motor con Cloud Build y publica numverse-voz, privado y con una sola máquina como máximo.
source "$(dirname "$0")/comun.sh"
cd "$(dirname "$0")"
gcloud services enable artifactregistry.googleapis.com run.googleapis.com
if ! gcloud artifacts repositories describe voz --location="$REGION" > /dev/null 2>&1; then
  gcloud artifacts repositories create voz --location="$REGION" --repository-format=docker --description="Motor de voz de Numverse"
fi
gcloud builds submit . --timeout=1800 --tag "$IMAGEN"
gcloud run deploy "$SERVICIO" --image="$IMAGEN" --region="$REGION" \
  --no-allow-unauthenticated --service-account="$IDENTIDAD" --execution-environment=gen2 \
  --cpu=4 --memory="${MEMORIA:-12Gi}" --cpu-throttling --no-cpu-boost \
  --min-instances=0 --max-instances=1 --concurrency=4 --timeout=180 --port=8080 \
  --add-volume=mount-path=/datos,type=cloud-storage,bucket="$CARPETA",readonly=true \
  --startup-probe=httpGet.path=/v1/health,httpGet.port=8080,periodSeconds=5,timeoutSeconds=4,failureThreshold=60
# Para poder probarlo desde tu cuenta; el permiso del backend va en 4_permiso_backend.sh
gcloud run services add-iam-policy-binding "$SERVICIO" --region="$REGION" --member="user:$CUENTA" --role=roles/run.invoker > /dev/null
echo; echo "LISTO. numverse-voz está publicado y es privado."
