#!/bin/bash
# Deja que numverse-backend llame a numverse-voz y muestra la dirección que va en el activador de Cloud Build.
source "$(dirname "$0")/comun.sh"
BACKEND=$(gcloud run services describe numverse-backend --region="$REGION" --format="value(spec.template.spec.serviceAccountName)")
[ -n "$BACKEND" ] || { echo "No pude leer con qué identidad corre numverse-backend. No se hizo nada."; exit 1; }
gcloud run services add-iam-policy-binding "$SERVICIO" --region="$REGION" --member="serviceAccount:$BACKEND" --role=roles/run.invoker > /dev/null
echo "LISTO. El backend ya puede usar la voz. En el activador de Cloud Build, variable _VOICE_URL:"
gcloud run services describe "$SERVICIO" --region="$REGION" --format="value(status.url)"
