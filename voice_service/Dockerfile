# Motor de voz de Numverse. No lleva el modelo ni la voz: se leen de una carpeta privada montada en /datos.
FROM ubuntu:24.04 AS compilar
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends build-essential libopenblas-dev git ca-certificates
RUN git clone -q https://github.com/gabriele-mastrapasqua/qwen3-tts.git /src \
 && cd /src && git checkout -q ef339be && git submodule -q update --init --recursive
# portable: por defecto se adapta a la máquina que compila y podría fallar en otra
RUN cd /src && make blas SIMD=portable

FROM ubuntu:24.04
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends libopenblas0-pthread libgomp1
COPY --from=compilar /src/qwen_tts /motor/qwen_tts
COPY arranque.sh /motor/arranque.sh
# Si falta una librería, falla aquí y no al publicar
RUN ! ldd /motor/qwen_tts | grep "not found"
CMD ["/bin/bash", "/motor/arranque.sh"]
