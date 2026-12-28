"""O Sentry não recebe tokens, emails, IPs nem corpos de pedidos (RGPD).

Com variáveis locais nos stack traces, o pedido ASGI inteiro ia para o Sentry: o `Authorization: Bearer` do
backoffice, o IP e os emails dos formulários. E o sentry-sdk 3 trocou o send_default_pii por data_collection, que
por omissão recolhe tudo isso; com o código antigo o init nem arrancava (transaction_style deixou de existir).
"""
from __future__ import annotations

import json

import pytest
import sentry_sdk
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sentry_sdk.transport import Transport

import core.sentry_init as sentry_init

EMAIL = "pessoa@exemplo.pt"
TOKEN = "segredo-do-backoffice-xyz"
IP = "203.0.113.9"
GATE = "gate-do-instalador-123"


class _Captura(Transport):
    def __init__(self, options=None):
        super().__init__(options)
        self.eventos: list[dict] = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            evento = item.get_event()
            if evento:
                self.eventos.append(evento)

    def flush(self, timeout, callback=None):
        return None


@pytest.fixture
def captura(monkeypatch):
    transporte = _Captura()
    original = sentry_sdk.init

    def init_com_captura(*args, **kwargs):
        kwargs["transport"] = transporte
        return original(*args, **kwargs)

    monkeypatch.setattr(sentry_sdk, "init", init_com_captura)
    monkeypatch.setenv("SENTRY_DSN", "https://chave@exemplo.invalid/1")
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "0")
    yield transporte
    sentry_sdk.get_client().close()
    # dsn=None leria o SENTRY_DSN, que o monkeypatch só repõe depois: o cliente seguinte ficava a enviar.
    monkeypatch.delenv("SENTRY_DSN")
    original(dsn="")


def test_erro_num_pedido_chega_ao_sentry_sem_token_email_nem_ip(captura):
    assert sentry_init.init_sentry() is True

    app = FastAPI()

    @app.post("/orcamento")
    async def orcamento(request: Request):
        dados = await request.json()
        email_do_cliente = dados["email"]  # variável local com dados pessoais, de propósito
        raise RuntimeError(f"falhou {len(email_do_cliente)}")

    resposta = TestClient(app, raise_server_exceptions=False).post(
        f"/orcamento?email={EMAIL}",
        json={"email": EMAIL, "nome": "Ana"},
        headers={"Authorization": f"Bearer {TOKEN}", "Cookie": "sessao=abc", "X-Forwarded-For": IP, "X-Diomika-Desktop": GATE},
    )
    assert resposta.status_code == 500
    sentry_sdk.flush(2)

    assert len(captura.eventos) == 1
    evento = captura.eventos[0]
    assert evento["exception"]["values"][0]["type"] == "RuntimeError"
    # O código-fonte à volta das linhas (pre/post_context) é deste ficheiro, não dados do pedido.
    for valor in evento["exception"]["values"]:
        for frame in (valor.get("stacktrace") or {}).get("frames") or []:
            assert "vars" not in frame, "variáveis locais no stack trace"
            frame.pop("pre_context", None), frame.pop("context_line", None), frame.pop("post_context", None)
    texto = json.dumps(evento, default=str)
    assert TOKEN not in texto
    assert EMAIL not in texto and EMAIL.replace("@", "%40") not in texto
    assert IP not in texto
    assert GATE not in texto
    assert not (evento.get("request") or {}).get("data")


def test_erros_http_4xx_nao_vao_para_o_sentry(captura):
    from fastapi import HTTPException

    assert sentry_init.init_sentry() is True
    app = FastAPI()

    @app.get("/nada")
    def nada():
        raise HTTPException(404, "não existe")

    assert TestClient(app, raise_server_exceptions=False).get("/nada").status_code == 404
    sentry_sdk.flush(2)
    assert captura.eventos == []
