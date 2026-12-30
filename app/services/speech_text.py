"""
Convierte el texto de un paso en la frase que debe decir la voz: "36 + 27" -> "treinta y seis más veintisiete".
No llama a ningún servicio. Se prueba con:  python -m unittest discover tests
"""
import re

_ORDINAL = {2: "medio", 3: "tercio", 4: "cuarto", 5: "quinto", 6: "sexto",
            7: "séptimo", 8: "octavo", 9: "noveno", 10: "décimo"}
_UNICODE_FRACTION = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅕": "1/5", "⅛": "1/8"}
_UNITS = {"mm": "milímetro", "cm": "centímetro", "km": "kilómetro", "m": "metro",
          "kg": "kilogramo", "g": "gramo", "ml": "mililitro", "l": "litro", "min": "minuto", "h": "hora"}
_SIGN_NAME = {"+": "más", "-": "menos", "×": "por", "x": "por", "÷": "entre", "/": "entre",
              "=": "igual", "<": "menor que", ">": "mayor que"}
_NAMED = "|".join([*_UNITS.values(), *_ORDINAL.values()])      # palabras que cierran una cantidad
_L = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
_BLANK = r"(?:_+|[□▢⬜☐])"


def _fraction(m):
    whole, a, b = m.group(1), int(m.group(2)), int(m.group(3))
    if not whole and b and a > b and a % b == 0:      # 12/3 es una división escrita con barra
        return f"{a} entre {b}"
    if b in _ORDINAL:
        name = f"un {_ORDINAL[b]}" if a == 1 else f"{a} {_ORDINAL[b]}s"
    else:
        name = f"{a} sobre {b}"
    return f"{whole} y {name}" if whole else name


def _decimal(m):
    sep = "punto" if m.group(2) == "." else "coma"
    dec = m.group(3)
    zeros = len(dec) - len(dec.lstrip("0")) if dec.strip("0") else len(dec) - 1
    return f"{m.group(1)} {sep} " + "cero " * zeros + dec[zeros:]


def _soles(m):
    n, cents = int(m.group(1)), m.group(2)
    text = f"{n} sol" if n == 1 else f"{n} soles"
    return f"{text} con {int(cents.ljust(2, '0'))} céntimos" if cents and int(cents) else text


def to_speech(text: str) -> str:
    t = re.sub(r"[\u00a0\u2007\u2009\u202f]", " ", text).replace("−", "-").replace("**", "")
    t = re.sub(r"[·∙⋅✕✖]", "×", t)
    t = re.sub(r"(?<=[\dxX)])(\s*)–(\s*)(?=[\dxX(?_□])", r"\1-\2", t)               # guion largo usado como menos
    for k, v in _UNICODE_FRACTION.items():
        t = re.sub(rf"(?<=\d){k}", " " + v, t).replace(k, v)
    t = re.sub(r"^\s*[-•*]\s+(?=\D)", "", t)                                   # viñetas

    # Nombres de signos: "usa el signo <"
    t = re.sub(r"\b(signos?|símbolos?)( de)?\s+[\"'«“(]?([+\-×x÷/=<>])[\"'»”)]?(?=[\s.,;:]|$)",
               lambda m: f"{m[1]}{m[2] or ''} {_SIGN_NAME[m[3]]}", t)

    # Dinero, miles, unidades
    t = re.sub(r"S/\.?\s*(\d+)(?:\.(\d{1,2}))?(?!\d)", _soles, t)
    t = re.sub(r"(?<![\d.,])\d{1,3}(?:[ ,]\d{3})+(?![\d.,]\d|\d)", lambda m: re.sub(r"[ ,]", "", m[0]), t)
    t = re.sub(r"(\d)\s?°\s?C?\b|(\d)\s?°", lambda m: (m[1] or m[2]) + " grados", t)
    t = re.sub(r"(\d{2})º", r"\1 grados", t)
    t = re.sub(r"(\d)\s?%", r"\1 por ciento", t)
    t = re.sub(rf"(?<![\d.,/])(\d+(?:[.,]\d+)?)\s?(mm|cm|km|kg|ml|mL|min|m|g|l|L|h)(?![{_L}\d])",
               lambda m: f"{m[1]} {_UNITS[m[2].lower()]}" + ("" if m[1] == "1" else "s"), t)
    t = re.sub(r"(metro)(s?)²", r"\1\2 cuadrado\2", t)
    t = re.sub(r"(\d)²", r"\1 al cuadrado", t)

    # Espacios por completar
    t = re.sub(r"¿\s*\?", "_", t)
    t = re.sub(rf"(?<=[=+\-×÷*<>])(\s*)(?:{_BLANK}|\?)|(?<=\d [xX] )(?:{_BLANK}|\?)",
               lambda m: (m[1] or "") + "cuánto", t)
    t = re.sub(rf"(?:{_BLANK}|(?<![{_L}\d)])\?)(?=\s*(?:[=+\-×÷*<>]|[xX]\s*[\d(]))", "cuánto", t)
    t = re.sub(_BLANK, "espacio vacío", t)

    # Fracciones y divisiones
    t = re.sub(r"(?<![\d/.,])(?:(\d+) )?(\d+)/(\d+)(?![\d/])", _fraction, t)
    t = re.sub(r"(?<=[\d)])\s*÷\s*|(?<=[\d)])\s+[/:]\s+(?=[\d(])", " entre ", t)
    t = t.replace("÷", " entre ")
    t = re.sub(rf"(?<![{_L}])([xX])/(?=\d)", r"\1 sobre ", t)

    # Multiplicación o letra equis
    num = r"\d|\(|cuánto"
    t = re.sub(rf"\b((?:{_NAMED})s?) [xX×] (?=\d|un )", r"\1 por ", t)
    t = re.sub(rf"(?<![{_L}])[xX] [xX×] (?=\d)", "equis por ", t)
    t = re.sub(rf"(?<=\d) [xX×] [xX](?![{_L}])", " por equis", t)
    t = re.sub(rf"(?:(?<=[\d)])|(?<=cuánto))\s*[xX×*]\s*(?={num})", " por ", t)
    t = re.sub(rf"(?<![{_L}])[xX](?![{_L}])", " equis ", t)
    t = t.replace("×", " por ")
    t = re.sub(rf"(?<![{_L}])y(?=\s*[+=<>≤≥]|\s-\s)|(?<=[+=<>≤≥] )y(?![{_L}])", "i griega", t)

    # Decimales y listas pegadas
    t = re.sub(r"(?<![\d.,])\d+(?:,\d+){2,}(?![\d,])", lambda m: m[0].replace(",", ", "), t)
    t = re.sub(r"(?<![\d.,])(\d+)([.,])(\d+)(?![\d]|[.,]\d)", _decimal, t)

    # Paréntesis con cuentas: una pausa
    t = re.sub(r"\(([^()]*(?:[+\-<>=]|\bpor\b|\bentre\b)[^()]*)\)", r", \1,", t)

    # Signos
    op = r"(?:\d|equis|griega|cuánto|[,)])"
    t = re.sub(rf"\b((?:{_NAMED})s?) - (?=\d|un )", r"\1 menos ", t)
    t = re.sub(rf"(?<=\d)\s*-\s*(?=\d)|(?<=\d)\s*-\s*(?=equis)|(?<=equis)\s*-\s*|(?<=[\d,)o])\s+-\s+(?={op}|equis)", " menos ", t)
    t = re.sub(rf"(?<![{_L}\d])-(?=\d)", "menos ", t)
    t = re.sub(r"\s+[-–—]\s+", ", ", t)
    for sign, word in (("≤", "es menor o igual que"), ("≥", "es mayor o igual que"), ("≠", "no es igual a"),
                       ("<", "es menor que"), (">", "es mayor que"), ("=", "es igual a"), ("+", "más")):
        t = t.replace(sign, f" {word} ")

    # Emojis y símbolos sueltos, espacios y comas repetidas
    t = re.sub(r"[\u2190-\u2bff\ufe0f\u200d\U0001F000-\U0001FAFF*_#|~^]", " ", t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s+([,.;:!?)])", r"\1", t)
    t = re.sub(r"([¿¡(])\s+", r"\1", t)
    t = re.sub(r",(\s*,)+", ",", t)
    t = re.sub(r"([:;]),|,([.;:])", r"\1\2", t)
    return t.strip(" ,")


_UNITS_1_29 = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis "
               "diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco "
               "veintiséis veintisiete veintiocho veintinueve").split()
_TENS = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
_HUNDREDS = {1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos",
             6: "seiscientos", 7: "setecientos", 8: "ochocientos", 9: "novecientos"}
# Palabras que pueden ir después de un número sin ser lo que se cuenta
_NOT_A_THING = set("más menos por entre es y o u a en con de del al el la los las sobre punto coma equis cuánto igual mayor menor "
                   "arriba abajo afuera ahora hasta para cada otra como que si no ya luego después también".split())


def _number(n: int) -> str:
    if n < 30:
        return _UNITS_1_29[n]
    if n < 100:
        return _TENS[n // 10] + (f" y {_UNITS_1_29[n % 10]}" if n % 10 else "")
    if n == 100:
        return "cien"
    if n < 1000:
        return _HUNDREDS[n // 100] + (f" {_number(n % 100)}" if n % 100 else "")
    thousands = "mil" if n < 2000 else re.sub(r"uno$", "ún" if n // 1000 % 100 == 21 else "un", _number(n // 1000)) + " mil"
    return thousands + (f" {_number(n % 1000)}" if n % 1000 else "")


def spell_numbers(text: str) -> str:
    """
    Pasa los números a letras: así la voz los pronuncia mejor que en cifras.
    Se usa después de to_speech.
    """
    def one(m):
        n, after = int(m[1]), (m[2] or "").strip().lower()
        if n > 999_999:
            return m[1]
        w = _number(n)
        before = m.string[:m.start()].lower()
        if n == 1 and re.search(r"\bla\s+$", before):
            return "una"    # la hora: "a la 1"
        if re.search(r"\b(el|del|al)\s+$", before):
            return w        # aquí se nombra el número: "el 1 vale 11"
        if after and after not in _NOT_A_THING:
            feminine = after.endswith(("a", "as")) and after not in ("día", "días")
            if feminine:
                w = w.replace("cientos", "cientas").replace("quinientos", "quinientas")
            if n % 10 == 1 and n % 100 != 11:
                w = w[:-1] + "a" if feminine else w[:-3] + ("ún" if n % 100 == 21 else "un")
        return w

    text = re.sub(r"(\d{1,2}):(\d{2})(?!\d)", lambda m: m[1] if m[2] == "00" else f"{m[1]} y {int(m[2])}", text)
    return re.sub(rf"(\d+)(?=(\s+[{_L}]+)?)", one, text)


def for_voice(text: str) -> str:
    """«Copia» sonaba corrido y sin fuerza: con tilde y una pausa se entiende mejor. Se usa al final."""
    text = re.sub(r"\b([Cc])opia\b", r"\1ópia", text)
    return re.sub(r"([Cc]ópia\b[^.,;:]*?) en (tu|la) pizarra", r"\1, en \2 pizarra", text)


def step_to_speech(step: str) -> str:
    """El camino completo: del paso que se ve en la pizarra a la frase que se le pide a la voz."""
    return for_voice(spell_numbers(to_speech(step)))
