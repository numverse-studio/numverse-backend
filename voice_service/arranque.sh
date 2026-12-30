#!/bin/bash
# Arranca el motor, avisa cuánto tardó y cuánta memoria usa. Nunca deja en los registros el texto de los pasos.
DATOS="${DATOS:-/datos}"
PORT="${PORT:-8080}"
cd "$(dirname "$0")" || exit 1
SECONDS=0
echo "[voz] procesadores: $(nproc), $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"

# El motor lee el modelo a saltos y desde la carpeta de Google eso tarda minutos: antes se lee de corrido, en varias partes a la vez
leer() {
  local parte=$(( $(stat -c %s "$1") / $2 + 1 )) i
  for ((i = 0; i < $2; i++)); do
    dd if="$1" of=/dev/null bs=4M iflag=skip_bytes,count_bytes skip=$((i * parte)) count=$parte status=none &
  done
}
if [ "${PRECARGA:-si}" = si ]; then
  leer "$DATOS/modelo/model.safetensors" "${PARTES:-8}"
  leer "$DATOS/modelo/speech_tokenizer/model.safetensors" 2
  wait
  echo "[voz] modelo leído en $SECONDS s"
fi

# El motor escribe cada frase en una línea que empieza con "[HTTP] TTS": se descarta
./qwen_tts -d "$DATOS/modelo" --load-voice "$DATOS/voz.qvoice" -l Spanish --int8 -j 4 \
  --serve "$PORT" --max-request-seconds 150 > >(grep -a --line-buffered -v '^\[HTTP\] TTS') 2>&1 &
motor=$!
trap 'kill -TERM $motor 2>/dev/null' TERM INT

responde() {
  (exec 3<> "/dev/tcp/127.0.0.1/$PORT" && printf 'GET /v1/health HTTP/1.0\r\n\r\n' >&3 && read -r -t 30 linea <&3 && [[ $linea == *" 200"* ]]) 2>/dev/null
}
(
  until responde; do kill -0 $motor 2>/dev/null || exit; sleep 0.5; done
  echo "[voz] lista en $SECONDS s"
  antes=""
  while kill -0 $motor 2>/dev/null; do
    ahora=$(awk '/VmHWM/ {printf "%.1f", $2 / 1048576}' /proc/$motor/status 2>/dev/null)
    [ "$ahora" != "$antes" ] && echo "[voz] memoria máxima: $ahora GB"
    antes=$ahora
    sleep 15
  done
) &

wait $motor
codigo=$?
kill -0 $motor 2>/dev/null && { wait $motor; codigo=$?; }
echo "[voz] el motor terminó con código $codigo"
exit $codigo
