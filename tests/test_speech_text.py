"""Cómo se leen las cuentas. Se prueba con:  python -m unittest discover tests"""
import unittest

import _sin_env  # noqa: F401  (va antes de importar la app)
from app.services.speech_text import for_voice, spell_numbers, step_to_speech, to_speech

SPELLED = [
    ("36 más 27 es igual a 63.", "treinta y seis más veintisiete es igual a sesenta y tres."),
    ("Tienes 21 manzanas y 21 globos.", "Tienes veintiuna manzanas y veintiún globos."),
    ("Guarda 1 arriba.", "Guarda uno arriba."), ("1 sol", "un sol"), ("Dibuja 1 bolita.", "Dibuja una bolita."),
    ("31 más 1 es igual a 32", "treinta y uno más uno es igual a treinta y dos"), ("11 niñas", "once niñas"),
    ("200 fichas", "doscientas fichas"), ("100", "cien"), ("105", "ciento cinco"), ("1000 más 250", "mil más doscientos cincuenta"),
    ("21000", "veintiún mil"), ("31500", "treinta y un mil quinientos"), ("2 punto cero 5", "dos punto cero cinco"),
    ("Son las 3:15 de la tarde.", "Son las tres y quince de la tarde."), ("Son las 4:00.", "Son las cuatro."),
    ("3 equis más 2", "tres equis más dos"), ("1 y un medio", "uno y un medio"), ("Tiene 101 páginas.", "Tiene ciento una páginas."),
    ("Ahora el 1 vale 11.", "Ahora el uno vale once."), ("Suma el 1 que guardaste.", "Suma el uno que guardaste."),
    ("Es a la 1 de la tarde.", "Es a la una de la tarde."),
]

VOICED = [
    ("Copia sesenta y tres más veintiocho en tu pizarra.", "Cópia sesenta y tres más veintiocho, en tu pizarra."),
    ("Copia el número que está después del punto.", "Cópia el número que está después del punto."),
    ("Escribe siete más seis en la pizarra.", "Escribe siete más seis en la pizarra."),
]

CASES = [
    # Los que pidió el encargo
    ("36 + 27", "36 más 27"),
    ("5 x 4", "5 por 4"),
    ("12 ÷ 3", "12 entre 3"),
    ("1/2", "un medio"),
    ("2.5", "2 punto 5"),
    ("x + 3 < 8", "equis más 3 es menor que 8"),
    # "por" o equis
    ("5x4", "5 por 4"), ("5 X 4", "5 por 4"), ("5 × 4", "5 por 4"), ("5 * 4 = 20", "5 por 4 es igual a 20"),
    ("3x + 2 = 8", "3 equis más 2 es igual a 8"), ("3 x x = 12", "3 por equis es igual a 12"),
    ("x x 3 = 12", "equis por 3 es igual a 12"), ("x - 3 = 5", "equis menos 3 es igual a 5"),
    ("8 - x = 5", "8 menos equis es igual a 5"), ("x = 7", "equis es igual a 7"),
    ("Marca con una x la figura exacta.", "Marca con una equis la figura exacta."),
    ("Halla x.", "Halla equis."), ("4 x ? = 12", "4 por cuánto es igual a 12"),
    ("4 x __ = 12", "4 por cuánto es igual a 12"), ("□ + 5 = 9", "cuánto más 5 es igual a 9"),
    ("? x 3 = 9", "cuánto por 3 es igual a 9"), ("(2 + 3) x 4", "2 más 3, por 4"),
    ("2 x (3 + 1)", "2 por, 3 más 1"),
    ("4 cm x 3 cm", "4 centímetros por 3 centímetros"), ("1/2 x 4", "un medio por 4"), ("x+3<8", "equis más 3 es menor que 8"),
    ("¿Cuánto vale x?", "¿Cuánto vale equis?"), ("¿x + 2 = 5?", "¿equis más 2 es igual a 5?"), ("3 + 4 = ¿?", "3 más 4 es igual a cuánto"),
    ("Tienes 4 x 3 bolitas.", "Tienes 4 por 3 bolitas."), ("x/2 = 3", "equis sobre 2 es igual a 3"),
    # Restas, divisiones, fracciones
    ("10-x", "10 menos equis"), ("5 m - 2 m", "5 metros menos 2 metros"), ("3/4 - 1/4", "3 cuartos menos un cuarto"),
    ("7 - ?", "7 menos cuánto"), ("25 cm²", "25 centímetros cuadrados"),
    ("12-5", "12 menos 5"), ("12 – 5", "12 menos 5"), ("15 − 8 = ?", "15 menos 8 es igual a cuánto"),
    ("12 / 3", "12 entre 3"), ("12/3", "12 entre 3"), ("12 : 3", "12 entre 3"),
    ("1/2 + 1/4", "un medio más un cuarto"), ("3/4", "3 cuartos"), ("5/12", "5 sobre 12"),
    ("1 1/2", "1 y un medio"), ("2½", "2 y un medio"), ("2/6", "2 sextos"),
    # Decimales, miles, dinero, medidas
    ("1.5 + 1", "1 punto 5 más 1"), ("2,5", "2 coma 5"), ("0.05", "0 punto cero 5"), ("2.0", "2 punto 0"),
    ("1,000 + 250", "1000 más 250"), ("1 000", "1000"), ("Cuenta 3, 4 y 5.", "Cuenta 3, 4 y 5."),
    ("S/ 5", "5 soles"), ("S/ 1", "1 sol"), ("S/ 2.50", "2 soles con 50 céntimos"),
    ("Mide 5 cm y 1 m.", "Mide 5 centímetros y 1 metro."), ("60°", "60 grados"), ("60º", "60 grados"), ("50%", "50 por ciento"),
    # Comparaciones y signos nombrados
    ("5 > 3", "5 es mayor que 3"), ("x ≤ 4", "equis es menor o igual que 4"),
    ("Usa el signo <.", "Usa el signo menor que."), ("Pon el signo = al final.", "Pon el signo igual al final."),
    ("Escribe el signo + entre 4 y 5.", "Escribe el signo más entre 4 y 5."),
    ("Completa el □ con un número.", "Completa el espacio vacío con un número."),
    # Lo que no debe cambiar
    ("Son las 3:15 de la tarde.", "Son las 3:15 de la tarde."),
    ("¿Cuántas bolitas hay?", "¿Cuántas bolitas hay?"), ("¿Cuánto es 7 + 6?", "¿Cuánto es 7 más 6?"),
    ("Dibuja 5 bolitas y pon 4 más.", "Dibuja 5 bolitas y pon 4 más."),
    ("¡Muy bien! 🎉 Suma 4 + 3.", "¡Muy bien! Suma 4 más 3."), ("**Suma** 4 + 3", "Suma 4 más 3"),
    ("- Dibuja un círculo.", "Dibuja un círculo."),
    # Pasos reales que ya respondió la IA
    ("Escribe 28 arriba y 15 abajo, bien ordenaditos en la pizarra.", None),
    ("Escribe el 3 abajo y guarda 1 arriba.", None),
    ("Escribe 7 + 6 en la pizarra.", "Escribe 7 más 6 en la pizarra."),
    ("Dibuja 7 bolitas y luego 6 más.", None),
    ("Escribe 4 x 3 en tu pizarra.", "Escribe 4 por 3 en tu pizarra."),
    ("Suma los números de la derecha: 4 + 3.", "Suma los números de la derecha: 4 más 3."),
    ("Copia x + 5 = 12 en tu pizarra virtual.", "Copia equis más 5 es igual a 12 en tu pizarra virtual."),
    ("Recuerda que la letra x es nuestro número escondido.", "Recuerda que la letra equis es nuestro número escondido."),
    ("Copia x + 3 < 8 en tu pizarra.", "Copia equis más 3 es menor que 8 en tu pizarra."),
    ("La letra x es nuestro número escondido.", "La letra equis es nuestro número escondido."),
    ("Pasa el 3 al lado derecho restando: 8 - 3.", "Pasa el 3 al lado derecho restando: 8 menos 3."),
    ("Escribe x con el signo menor y tu resultado.", "Escribe equis con el signo menor y tu resultado."),
    ("Escribe 1.5 + 1 en la pizarra.", "Escribe 1 punto 5 más 1 en la pizarra."),
]


class SpeechTextTest(unittest.TestCase):
    def check(self, function, cases):
        for text, want in cases:
            with self.subTest(text):
                self.assertEqual(function(text), text if want is None else want)

    def test_cuentas_a_palabras(self):
        self.check(to_speech, CASES)

    def test_numeros_a_letras(self):
        self.check(spell_numbers, SPELLED)

    def test_copia_con_pausa(self):
        self.check(for_voice, VOICED)

    def test_camino_completo(self):
        self.check(step_to_speech, [
            ("Copia 63 + 28 en tu pizarra.", "Cópia sesenta y tres más veintiocho, en tu pizarra."),
            ("Copia x + 5 = 12 en tu pizarra virtual.", "Cópia equis más cinco es igual a doce, en tu pizarra virtual."),
            ("🎉", ""),
        ])


if __name__ == "__main__":
    unittest.main()
