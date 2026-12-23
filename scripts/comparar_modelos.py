"""
Compara modelos y niveles de razonamiento con las mismas fotos: aciertos, tokens, costo y tiempo.
Usa el prompt y el procesamiento reales del backend.

LLAMA A GEMINI: 3 llamadas por foto. Usa una clave de AI Studio (GOOGLE_API_KEY en .env).
En la capa gratuita Google usa los datos para mejorar sus productos: solo hojas propias,
nunca fotos de niños.

    python scripts/comparar_modelos.py CARPETA

CARPETA tiene las fotos (.jpg o .png) y un respuestas.csv, una línea por foto:
    suma1.jpg,37
    fraccion1.jpg,3/4
"""
import argparse, csv, io, os, sys, time
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app.config  # noqa: F401  (carga .env antes de leer la clave)
from app.services import ai_service as ai

CONFIGS = [
    ("gemini-3.8-flash", "MEDIUM"),
    ("gemini-3.8-flash", "LOW"),
    ("gemini-3.5-flash-lite", "MINIMAL"),
]

# USD por millón de tokens (entrada, salida con razonamiento), leídos el 2026-12-22 en
# https://cloud.google.com/vertex-ai/generative-ai/pricing
PRICE_2026 = {"gemini-3.8-flash": (0.75, 3.75), "gemini-3.5-flash-lite": (0.30, 2.50)}
PRICE_2027 = {"gemini-3.8-flash": (1.50, 7.50), "gemini-3.5-flash-lite": (0.30, 2.50)}


def cost(price, usage):
    tokens_in, tokens_out = usage["prompt_tokens"], usage["thoughts_tokens"] + usage["output_tokens"]
    return (tokens_in * price[0] + tokens_out * price[1]) / 1_000_000


def load_like_headset(path):
    """Deja la foto como la envía el visor: unos 600 px de lado y JPEG 85."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    img.thumbnail((600, 600))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description="Compara modelos de Gemini con las mismas fotos.")
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--pausa", type=float, default=7, help="segundos entre llamadas (límite de la capa gratuita)")
    args = parser.parse_args()

    if os.getenv("GOOGLE_CLOUD_PROJECT"):
        sys.exit("Quita GOOGLE_CLOUD_PROJECT: con esa variable se usaría Vertex AI, que se cobra.")
    if not ai.API_KEY:
        sys.exit("Falta GOOGLE_API_KEY en el archivo .env")

    with open(args.carpeta / "respuestas.csv", encoding="utf-8-sig", newline="") as f:
        photos = [(row[0].strip(), row[1].strip()) for row in csv.reader(f) if len(row) >= 2]
    if not photos:
        sys.exit("respuestas.csv no tiene fotos")

    summary = []
    for model, level in CONFIGS:
        ai.GEN_MODEL, ai.GEN_THINKING_LEVEL = model, level
        print(f"\n== {model} {level}")
        hits, rows = 0, []
        for name, expected in photos:
            try:
                image = load_like_headset(args.carpeta / name)
                t0 = time.perf_counter()
                response = ai.generate(image, "image/jpeg")
                seconds = time.perf_counter() - t0
                usage = ai.usage_numbers(response)
                equation, _, _, choices, correct = ai.build_result(response.text or "")
            except Exception as e:
                print(f"  ERROR {name}: {type(e).__name__} {str(e)[:120]}")
                time.sleep(args.pausa)
                continue
            ok = choices[correct].lower() == expected.lower()
            hits += ok
            rows.append((usage, seconds))
            print(f"  {'OK   ' if ok else 'FALLA'} {name}: {equation} -> {choices[correct]} (esperado {expected}) | "
                  f"entrada {usage['prompt_tokens']}, razonamiento {usage['thoughts_tokens']}, "
                  f"respuesta {usage['output_tokens']}, {seconds:.1f} s")
            time.sleep(args.pausa)
        summary.append((model, level, hits, rows))

    print(f"\n{'modelo':<24}{'nivel':<9}{'aciertos':<10}{'razonam.':>9}{'USD 2026':>11}{'USD 2027':>11}{'segundos':>10}")
    for model, level, hits, rows in summary:
        if not rows:
            print(f"{model:<24}{level:<9}sin respuestas")
            continue
        avg = lambda values: sum(values) / len(rows)
        print(f"{model:<24}{level:<9}{f'{hits}/{len(rows)}':<10}"
              f"{avg([u['thoughts_tokens'] for u, _ in rows]):>9.0f}"
              f"{avg([cost(PRICE_2026[model], u) for u, _ in rows]):>11.5f}"
              f"{avg([cost(PRICE_2027[model], u) for u, _ in rows]):>11.5f}"
              f"{avg([s for _, s in rows]):>10.1f}")
    if any(len(rows) < len(photos) for *_, rows in summary):
        print("Los aciertos no cuentan las fotos con ERROR: repite la prueba o sube --pausa.")
    print("Costo promedio por captura. En la capa gratuita de AI Studio no se cobra.")


if __name__ == "__main__":
    main()
