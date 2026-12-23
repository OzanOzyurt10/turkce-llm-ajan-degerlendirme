#!/usr/bin/env python3
"""Yalnizca yerel duzenek sinamasi icin sahte, OpenAI uyumlu sunucu (GPU gerektirmez).

vLLM yerine calisir; /health ve /v1/chat/completions uclarini taklit eder. Ajan isteklerinde
(arac tanimi varsa) once bir arac cagirir, sonra Turkce yanit verir; musteri isteklerinde
iki turdan sonra ###STOP### der. Amac model kalitesi degil, borularin (api_base, kayit,
analiz) dogru baglandigini gostermektir.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _yaz(self, kod, govde):
        b = json.dumps(govde).encode()
        self.send_response(kod)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._yaz(200, {"ok": True} if self.path == "/health" else {"data": [{"id": "sahte"}]})

    def do_POST(self):
        g = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        msj = g["messages"]
        sistem = " ".join(m.get("content") or "" for m in msj if m["role"] == "system")
        # Musteri simulatorunun isteminde ###STOP### yonergesi vardir; telekomda musterinin de araclari olur.
        kullanici_mi = "###STOP###" in sistem
        if g.get("tools") and not kullanici_mi:
            araclar = {t["function"]["name"] for t in g["tools"]}
            arac_var = any(m["role"] == "tool" for m in msj)
            if not arac_var and "find_user_id_by_name_zip" in araclar:
                yanit = {"role": "assistant", "content": None, "tool_calls": [{
                    "id": "c1", "type": "function", "function": {
                        "name": "find_user_id_by_name_zip",
                        "arguments": json.dumps({"first_name": "Şükrü", "last_name": "Öztürk", "zip": "34710"})}}]}
            else:
                yanit = {"role": "assistant", "content": "Teşekkürler, hesabınızı buldum. Size nasıl yardımcı olabilirim?"}
        elif "expectedOutcome" in (msj[0].get("content") or ""):
            # Dogal dil iddia yargici: her iddiayi karsilanmadi say (bos ajan tabani da boyle olcer).
            iddialar = msj[-1]["content"].split("expectedOutcomes:", 1)[-1]
            yanit = {"role": "assistant", "content": json.dumps({"results": [
                {"expectedOutcome": iddialar.strip()[:200], "reasoning": "sahte yargic",
                 "metExpectation": False}]})}
        else:
            kullanici_turu = sum(1 for m in msj if m["role"] == "assistant")
            yanit = {"role": "assistant",
                     "content": "###STOP###" if kullanici_turu >= 2 else "merhaba, siparisimle ilgili yardim lazim"}
        self._yaz(200, {"id": "x", "object": "chat.completion", "model": g["model"],
                        "choices": [{"index": 0, "message": yanit, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}})


if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
