"""
Muestra cómo explica la IA el mismo ejercicio a un niño de 1.º, 2.º y 3.º.
Usa el prompt, el modelo y el procesamiento reales del backend.

LLAMA A GEMINI: 1 llamada por foto y grado. Usa una clave de AI Studio (GOOGLE_API_KEY en .env).
En la capa gratuita Google usa los datos para mejorar sus productos: solo hojas propias,
nunca fotos de niños.

    python scripts/comparar_grados.py CARPETA

CARPETA tiene las fotos (.jpg o .png) y un respuestas.csv, una línea por foto. Los grados
son opcionales; sin ellos se prueban los tres:
    suma.jpg,13
    ecuacion.jpg,7,3
    angulo.jpg,60 grados,23
"""
import argparse, csv, os, re, sys, time
from pathlib import Path

from google.genai.errors import ServerError

from comparar_modelos import load_like_headset  # también carga .env y la ruta del backend
from app.services import ai_service as ai

MAX_WORDS = {1: 12, 2: 15, 3: 18}  # los mismos límites que _LEVELS
RETRY_WAITS = (20, 40, 60)  # segundos de espera si el modelo está saturado (503)


def ask(photo, grade):
    image = load_like_headset(photo)
    for wait in (*RETRY_WAITS, None):
        try:
            return ai.generate(image, "image/jpeg", grade)
        except ServerError as e:
            if e.code != 503 or wait is None:
                raise
            print(f"  {grade}.º  modelo saturado, reintento en {wait} s", flush=True)
            time.sleep(wait)


def same_answer(a, b):
    clean = lambda s: re.sub(r"\s+", "", s).lower()
    return clean(a) == clean(b)


def warnings_for(grade, equation, steps, answer):
    """Señales para revisar a mano; no siempre son un error."""
    found = []
    longest = max(len(s.split()) for s in steps)
    if longest > MAX_WORDS[grade]:
        found.append(f"un paso tiene {longest} palabras (límite {MAX_WORDS[grade]})")
    if not 3 <= len(steps) <= 6:
        found.append(f"tiene {len(steps)} pasos")
    is_answer = re.compile(rf"(?<![\w/.]){re.escape(answer)}(?![\w/]|\.\d)", re.IGNORECASE)
    if not is_answer.search(equation or "") and any(is_answer.search(s) for s in steps):
        found.append("un paso podría revelar la respuesta")
    if any(re.search(r"\b(grado|1ro|2do|3ro)\b|[123]\.?º", s, re.IGNORECASE) for s in steps):
        found.append("menciona el grado")
    return found


def main():
    parser = argparse.ArgumentParser(description="Compara la explicación de 1.º, 2.º y 3.º con las mismas fotos.")
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--pausa", type=float, default=7, help="segundos entre llamadas (límite de la capa gratuita)")
    args = parser.parse_args()

    if os.getenv("GOOGLE_CLOUD_PROJECT"):
        sys.exit("Quita GOOGLE_CLOUD_PROJECT: con esa variable se usaría Vertex AI, que se cobra.")
    if not ai.API_KEY:
        sys.exit("Falta GOOGLE_API_KEY en el archivo .env")

    photos = []
    with open(args.carpeta / "respuestas.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if len(row) >= 2:
                grades = [g for g in (1, 2, 3) if str(g) in "".join(row[2:])] or [1, 2, 3]
                photos.append((row[0].strip(), row[1].strip(), grades))
    if not photos:
        sys.exit("respuestas.csv no tiene fotos")

    total = sum(len(grades) for *_, grades in photos)
    print(f"{total} llamadas a {ai.GEN_MODEL} ({ai.GEN_THINKING_LEVEL or 'nivel por defecto'})")

    hits = done = answered = 0
    for name, expected, grades in photos:
        print(f"\n===== {name} (respuesta: {expected})")
        for grade in grades:
            if done:
                time.sleep(args.pausa)
            done += 1
            try:
                response = ask(args.carpeta / name, grade)
                equation, steps, _, choices, correct = ai.build_result(response.text or "")
            except Exception as e:
                quota = re.search(r"Quota exceeded[^\\\n]*", str(e))  # qué límite se agotó (429)
                print(f"\n  {grade}.º  ERROR {type(e).__name__} {quota[0] if quota else str(e)[:120]}")
                continue
            ok = same_answer(choices[correct], expected)
            hits += ok
            answered += 1
            print(f"\n  {grade}.º  {'OK' if ok else 'FALLA'}  {equation} -> {choices[correct]}  de {' | '.join(choices)}")
            for number, step in enumerate(steps, 1):
                print(f"      {number}. {step}")
            for warning in warnings_for(grade, equation, steps, choices[correct]):
                print(f"      REVISAR: {warning}")

    print(f"\nRespuestas correctas: {hits} de {answered}. Sin respuesta: {total - answered} de {total}")


if __name__ == "__main__":
    main()
