"""Sentry opcional — só activa com SENTRY_DSN."""
from __future__ import annotations

import logging
import os

logger = logging.getLogger("diomika-sentry")


def init_sentry() -> bool:
    dsn = (os.getenv("SENTRY_DSN") or "").strip()
    if not dsn:
        return False
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.logging import LoggingIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        logger.warning("SENTRY_DSN definido mas sentry-sdk não instalado")
        return False

    env = (os.getenv("DIOMIKA_ENV") or "development").strip().lower()
    sample = float(os.getenv("SENTRY_TRACES_SAMPLE_RATE") or ("0.05" if env == "production" else "0.0"))
    # Só ERROR+; WARNING IMAP/health não devem criar issues
    logging_integration = LoggingIntegration(level=logging.INFO, event_level=logging.ERROR)
    sentry_sdk.init(
        dsn=dsn,
        environment=env,
        traces_sample_rate=max(0.0, min(1.0, sample)),
        ignore_errors=[
            KeyboardInterrupt,
            SystemExit,
        ],
        before_send=_before_send,
        integrations=[
            StarletteIntegration(**_integration_kwargs()),
            FastApiIntegration(**_integration_kwargs()),
            logging_integration,
        ],
        **_privacy_options(),
    )
    logger.info("Sentry activo (env=%s, traces=%.2f)", env, sample)
    return True


def _sdk_major() -> int:
    import sentry_sdk

    try:
        return int(str(sentry_sdk.VERSION).split(".")[0])
    except ValueError:
        return 0


def _integration_kwargs() -> dict:
    # No sentry-sdk 3 o nome da transacção já é o do endpoint e o argumento deixou de existir.
    return {"transaction_style": "endpoint"} if _sdk_major() < 3 else {}


def _privacy_options() -> dict:
    """Sem dados pessoais nem tokens no Sentry (RGPD).

    sentry-sdk 2: send_default_pii=False. O 3 trocou-o por data_collection, que por omissão recolhe a identidade do
    utilizador, cookies, corpos HTTP e query strings: aqui nada disso (os formulários levam emails e nomes).
    Nas duas: sem variáveis locais nos stack traces. Levavam o pedido ASGI inteiro, com o
    `Authorization: Bearer` do backoffice, o IP e os emails do formulário (teste_sentry_privacidade).
    """
    if _sdk_major() < 3:
        return {"send_default_pii": False, "include_local_variables": False}
    return {
        "data_collection": {
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
            # O denylist por omissão já filtra authorization e cookie; o IP do visitante e o gate do backoffice
            # (x-diomika-desktop, que não tem nenhuma das palavras do denylist) também não vão.
            "http_headers": {"request": {"mode": "denylist", "terms": [*_IP_HEADERS, "x-diomika-desktop"]}},
        }
    }


_IP_HEADERS = ("x-forwarded-for", "x-real-ip", "cf-connecting-ip", "true-client-ip", "forwarded")


def _transaction_name(event: dict) -> str:
    tx = event.get("transaction") or ""
    req = (event.get("request") or {}).get("url") or ""
    return f"{tx} {req}".lower()


_IGNORE_ERRORS = {
    "health_check_keywords": ("/health", "health_ready", "health_check"),
    "db_conflict_keywords": ("duplicate key", "23505", "já existe"),
    "postgrest_keywords": ("pgrst200", "could not find a relationship"),
    "email_transient_keywords": ("socket error", "eof", "imap", "socket", "fetch", "broken pipe", "imap ligação perdida"),
    "bootstrap_keywords": ("redis_url", "obrigat", "required"),
}


def _matches_any(text: str, keywords: tuple) -> bool:
    """Check if any keyword appears in text."""
    return any(kw in text for kw in keywords)


def _before_send(event, hint):
    """Filtra ruído operacional que não é bug de código."""
    tx = _transaction_name(event)
    log_entry = event.get("logentry") or {}
    message = (log_entry.get("message") or event.get("message") or "").lower()
    exc_info = hint.get("exc_info") if hint else None
    exc_name = ""
    msg = ""
    status = None
    if exc_info and len(exc_info) >= 2:
        exc = exc_info[1]
        exc_name = type(exc).__name__
        msg = str(exc).lower()
        status = getattr(exc, "status_code", None)

    # Health checks — não é bug
    if _matches_any(tx, _IGNORE_ERRORS["health_check_keywords"]):
        return None
    if status == 503 and _matches_any(msg, ("degraded", "database")):
        return None

    # HTTP 4xx esperados
    if exc_name == "HTTPException" and status and 400 <= int(status) < 500:
        return None

    # Conflitos DB
    if _matches_any(msg, _IGNORE_ERRORS["db_conflict_keywords"]):
        return None
    if _matches_any(message, _IGNORE_ERRORS["db_conflict_keywords"]):
        return None
    if _matches_any(msg, _IGNORE_ERRORS["postgrest_keywords"]):
        return None
    if _matches_any(message, _IGNORE_ERRORS["postgrest_keywords"]):
        return None

    # Email transitório
    if "socket error" in msg or ("eof" in msg and _matches_any(msg, ("imap", "socket", "fetch"))):
        return None
    if _matches_any(message, ("imap ligação perdida",)):
        return None
    if "erro ao processar email" in message and _matches_any(message, ("socket", "eof", "fetch", "broken pipe")):
        return None

    # Bootstrap config
    if "redis_url" in msg and _matches_any(msg, ("obrigat", "required")):
        return None

    return event
