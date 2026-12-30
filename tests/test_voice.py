"""
Las rutas de voz con un motor falso y una cuenta en memoria: no llama a Google ni usa claves.
Se prueba con:  python -m unittest discover tests
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import perf_counter, sleep
from unittest.mock import patch
import io, json, socket, threading, unittest

import _sin_env  # noqa: F401  (va antes de importar la app)
import httpx, uvicorn
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.core.security import make_jwt
from app.routers import voice_router
from app.services import voice_service

WAV = b"RIFF" + b"\0" * 40 + b"\1\2" * 1000
STEP = "Copia 63 + 28 en tu pizarra."


class FakeEngine(BaseHTTPRequestHandler):
    status, answer, delay, received = 200, WAV, 0, []

    def _reply(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        FakeEngine.received.append((self.command, self.path, json.loads(body) if body else None))
        sleep(self.delay)
        self.send_response(self.status)
        self.send_header("Content-Length", str(len(self.answer)))
        self.end_headers()
        self.wfile.write(self.answer)

    do_GET = do_POST = _reply

    def log_message(self, *args):
        pass


class FakeFirestore:
    """Lo mínimo que usa voice_service: leer y sumar segundos en el documento del mes."""
    def __init__(self, seconds=None):
        self.seconds, self.history, self.names, self.broken = seconds, [], [], ()

    def collection(self, name):
        self.names.append(name)
        return self

    document = collection

    def get(self, fields, retry=None, timeout=None):
        if "get" in self.broken:
            raise TimeoutError
        return self

    def to_dict(self):
        return None if self.seconds is None else {"seconds": self.seconds}

    def set(self, data, merge=False, retry=None, timeout=None):
        if "set" in self.broken:
            raise TimeoutError
        assert merge
        self.seconds = (self.seconds or 0) + data["seconds"].value
        self.history.append(data["seconds"].value)


class VoiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = ThreadingHTTPServer(("127.0.0.1", 0), FakeEngine)
        threading.Thread(target=cls.engine.serve_forever, daemon=True).start()
        cls.app = FastAPI()
        cls.app.include_router(voice_router.router)
        cls.app.get("/otra")(lambda: "ok")
        cls.client = TestClient(cls.app)

    @classmethod
    def tearDownClass(cls):
        cls.engine.shutdown()
        cls.engine.server_close()

    def setUp(self):
        FakeEngine.status, FakeEngine.answer, FakeEngine.delay, FakeEngine.received = 200, WAV, 0, []
        self.db, self.log = FakeFirestore(), io.StringIO()
        for change in (
            patch.object(settings, "JWT_SECRET", "x" * 32),
            patch.object(settings, "VOICE_URL", f"http://127.0.0.1:{self.engine.server_port}"),
            patch.object(settings, "VOICE_MONTHLY_SECONDS", 1000),
            patch.object(voice_service, "get_firestore", lambda: self.db),
            redirect_stdout(self.log),
        ):
            change.__enter__()
            self.addCleanup(change.__exit__, None, None, None)
        self.headers = {"Authorization": f"Bearer {make_jwt('nino')[0]}"}

    def speak(self, text=STEP):
        return self.client.post("/voice/speak", json={"text": text}, headers=self.headers)

    def assertFails(self, response, status, detail):
        self.assertEqual((response.status_code, response.json()["detail"]), (status, detail))

    def test_devuelve_el_audio_y_pide_el_texto_en_palabras(self):
        r = self.speak()
        self.assertEqual((r.status_code, r.headers["content-type"], r.content), (200, "audio/wav", WAV))
        method, path, body = FakeEngine.received[0]
        self.assertEqual((method, path), ("POST", "/v1/tts"))
        self.assertEqual(body["text"], "Cópia sesenta y tres más veintiocho, en tu pizarra.")

    def test_despertar(self):
        r = self.client.post("/voice/wake", headers=self.headers)
        self.assertEqual((r.status_code, r.content), (204, b""))
        self.assertEqual(FakeEngine.received, [("GET", "/v1/health", None)])

    def test_sin_sesion_no_llama_a_la_voz(self):
        for path in ("/voice/speak", "/voice/wake"):
            self.assertEqual(self.client.post(path, json={"text": STEP}).status_code, 401)
        self.assertEqual((FakeEngine.received, self.db.history), ([], []))

    def test_textos_que_no_se_pueden_leer(self):
        for text in ("", "a" * 301, "🎉", "777777 " * 40):
            with self.subTest(text[:10]):
                self.assertEqual(self.speak(text).status_code, 422)
        self.assertEqual((FakeEngine.received, self.db.history), ([], []))

    def test_apagada_sin_direccion(self):
        with patch.object(settings, "VOICE_URL", ""):
            self.assertFails(self.speak(), 503, "VOICE_OFF")
        self.assertEqual(self.db.history, [])

    def test_cuenta_lo_real_en_el_documento_del_mes(self):
        FakeEngine.delay = 0.5
        self.speak()
        self.assertEqual(self.db.names[0], "voice_usage")
        self.assertRegex(self.db.names[1], r"^20\d\d-\d\d$")
        self.assertGreater(self.db.history[0], 20)                    # primero aparta lo calculado
        self.assertAlmostEqual(self.db.seconds, 0.5, delta=0.3)       # al final queda lo real

    def test_al_llegar_al_tope_se_apaga(self):
        self.db.seconds = 990
        self.assertFails(self.speak(), 503, "VOICE_LIMIT_REACHED")
        self.assertFails(self.client.post("/voice/wake", headers=self.headers), 503, "VOICE_LIMIT_REACHED")
        self.assertEqual((FakeEngine.received, self.db.seconds), ([], 990))

    def test_si_no_se_puede_contar_no_se_gasta(self):
        for broken in ("get", "set"):
            with self.subTest(broken):
                self.db.broken = (broken,)
                self.assertFails(self.speak(), 503, "VOICE_FAILED")
        self.assertEqual(FakeEngine.received, [])

    def test_si_falla_la_correccion_el_audio_llega_igual(self):
        original = voice_service._add_seconds
        def only_first(month, seconds):
            if seconds < 0:
                raise TimeoutError
            original(month, seconds)
        with patch.object(voice_service, "_add_seconds", only_first):
            self.assertEqual(self.speak().status_code, 200)
        self.assertGreater(self.db.seconds, 20)                       # queda lo calculado

    def test_si_el_motor_falla(self):
        for status, answer in ((500, b"error"), (403, b""), (200, b""), (200, WAV[:44]), (200, b"{}" * 50)):
            with self.subTest(status=status, answer=answer[:4]):
                FakeEngine.status, FakeEngine.answer = status, answer
                self.assertFails(self.speak(), 503, "VOICE_FAILED")
        self.assertLess(self.db.seconds, 2)                           # lo apartado se devuelve

    def test_motor_caido_o_muy_lento(self):
        with patch.object(settings, "VOICE_URL", "http://127.0.0.1:1"):
            self.assertFails(self.speak(), 503, "VOICE_FAILED")
        FakeEngine.delay = 1
        with patch.object(voice_service, "VOICE_TIMEOUT_S", 0.2):
            self.assertFails(self.speak(), 503, "VOICE_FAILED")

    def test_registros_solo_con_numeros(self):
        self.speak()
        line = json.loads(self.log.getvalue())
        self.assertEqual((line["message"], line["kind"]), ("voice_usage", "speak"))
        for private in ("pizarra", "sesenta", "63", "nino"):
            self.assertNotIn(private, self.log.getvalue())

    def test_pide_permiso_solo_fuera_de_la_computadora(self):
        self.assertEqual(voice_service._auth_header(), {})
        reply = httpx.Response(200, text="permiso", request=httpx.Request("GET", voice_service.TOKEN_URL))
        with patch.object(settings, "VOICE_URL", "https://voz.example"), patch.object(httpx, "get", return_value=reply) as get:
            self.assertEqual(voice_service._auth_header(), {"Authorization": "Bearer permiso"})
        self.assertEqual(get.call_args.kwargs["params"], {"audience": "https://voz.example"})

    def test_un_audio_en_camino_no_detiene_a_los_demas(self):
        FakeEngine.delay = 1.5
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.app, host="127.0.0.1", port=port, log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            sleep(0.02)
        url = f"http://127.0.0.1:{port}"
        with ThreadPoolExecutor(1) as pool:
            audio = pool.submit(httpx.post, url + "/voice/speak", json={"text": STEP}, headers=self.headers, timeout=10)
            sleep(0.4)
            start = perf_counter()
            self.assertEqual(httpx.get(url + "/otra").status_code, 200)
            self.assertLess(perf_counter() - start, 0.5)
            self.assertEqual(audio.result().status_code, 200)
        server.should_exit = True
        thread.join(5)


if __name__ == "__main__":
    unittest.main()
