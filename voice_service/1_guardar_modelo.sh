#!/bin/bash
# Crea la carpeta privada y guarda el modelo (4.54 GB, de Hugging Face) y la voz (25 MB). Se puede repetir si se corta.
source "$(dirname "$0")/comun.sh"
VOZ="${1:-$HOME/voz.qvoice}"
[ -f "$VOZ" ] || { echo "No encuentro $VOZ. Súbelo a Cloud Shell y vuelve a correr este paso."; exit 1; }
ORIGEN=https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base/resolve/main

if ! gcloud storage buckets describe "gs://$CARPETA" > /dev/null 2>&1; then
  gcloud storage buckets create "gs://$CARPETA" --location="$REGION" --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=0
fi
if ! gcloud iam service-accounts describe "$IDENTIDAD" > /dev/null 2>&1; then
  gcloud iam service-accounts create "$SERVICIO" --display-name="Voz de Numverse"
  sleep 10
fi
# El servicio solo puede leer esta carpeta
gcloud storage buckets add-iam-policy-binding "gs://$CARPETA" --member="serviceAccount:$IDENTIDAD" --role=roles/storage.objectViewer > /dev/null

# Pasa por el disco temporal, no por la carpeta personal, que solo tiene 5 GB
TEMPORAL=/tmp/voz-modelo; mkdir -p "$TEMPORAL"
libre=$(df -Pk "$TEMPORAL" | awk 'NR == 2 {print $4}')
[ "$libre" -gt 4500000 ] || { echo "Al disco temporal solo le quedan $((libre / 1000000)) GB y hacen falta 4.5."; exit 1; }

guardar() {   # archivo, tamaño en bytes, huella sha256 (o "-")
  local destino="gs://$CARPETA/modelo/$1" tiene copia="$TEMPORAL/${1//\//_}"
  tiene=$(gcloud storage objects describe "$destino" --format="value(size)" 2>/dev/null || true)
  if [ "$tiene" = "$2" ]; then echo "ya estaba  $1"; return; fi
  echo "bajando    $1"
  # Si se corta, reanuda desde donde quedó
  for intento in 1 2 3 4 5 6; do
    [ "$(stat -c %s "$copia" 2>/dev/null || echo 0)" = "$2" ] && break
    curl -fsSL --http1.1 -C - -o "$copia" "$ORIGEN/$1" || sleep 3
  done
  if [ "$(stat -c %s "$copia" 2>/dev/null || echo 0)" != "$2" ] || { [ "$3" != "-" ] && [ "$(sha256sum "$copia" | cut -d' ' -f1)" != "$3" ]; }; then
    rm -f "$copia"; echo "FALLÓ $1: llegó incompleto o distinto. Vuelve a correr este paso."; exit 1
  fi
  echo "subiendo   $1"
  gcloud storage cp "$copia" "$destino" --quiet 2> "$TEMPORAL/error.txt" || true
  tiene=$(gcloud storage objects describe "$destino" --format="value(size)" 2>/dev/null || true)
  [ "$tiene" = "$2" ] || { tail -3 "$TEMPORAL/error.txt"; echo "FALLÓ al subir $1. Vuelve a correr este paso."; exit 1; }
  rm -f "$copia"
}
guardar config.json 4494 -
guardar generation_config.json 245 -
guardar tokenizer_config.json 7344 -
guardar preprocessor_config.json 127 -
guardar vocab.json 2776833 -
guardar merges.txt 1671839 -
guardar speech_tokenizer/config.json 2336 -
guardar speech_tokenizer/configuration.json 76 -
guardar speech_tokenizer/preprocessor_config.json 234 -
guardar speech_tokenizer/model.safetensors 682293092 836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258
guardar model.safetensors 3857413744 38fc7fc51c5e776e840414b6fd443962e9411b9654888fd7913e4da643cb857c
gcloud storage cp "$VOZ" "gs://$CARPETA/voz.qvoice" --quiet 2> /dev/null
echo; echo "LISTO. Guardado en gs://$CARPETA:"; gcloud storage du -s -r "gs://$CARPETA"
