from __future__ import annotations
import json
from typing import Any, Dict, Optional

from klein import Klein
from twisted.web.http import BAD_REQUEST, NOT_FOUND
from twisted.python import log

from .service import create_config, fetch_config, fetch_history, maybe_template

UNPROCESSABLE_ENTITY = 422

app = Klein()

def _json(request, code: int, data: Any):
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    request.setHeader(b"Content-Type", b"application/json; charset=utf-8")
    request.setResponseCode(code)
    return payload

@app.route("/healthz", methods=["GET"])
def healthz(request):
    return _json(request, 200, {"status": "ok"})

@app.route("/config/<string:service>", methods=["POST"])
def post_config(request, service: str):
    request.content.seek(0)
    body = request.content.read().decode("utf-8")

    def _ok(res):
        svc, ver = res
        return _json(request, 200, {"service": svc, "version": ver, "status": "saved"})

    def _err(failure):
        msg = str(failure.value)
        lower = msg.lower()
        if "yaml" in lower or "scanner" in lower or "mapping" in lower:
            return _json(request, BAD_REQUEST, {"error": msg})
        if failure.check(ValueError):
            return _json(request, UNPROCESSABLE_ENTITY, {"error": msg})
        log.err(failure)
        return _json(request, BAD_REQUEST, {"error": msg})

    d = create_config(service, body)
    return d.addCallbacks(_ok, _err)

@app.route("/config/<string:service>", methods=["GET"])
def get_config(request, service: str):
    args = request.args
    ver: Optional[int] = None
    if b"version" in args:
        try:
            ver = int(args[b"version"][0].decode("utf-8"))
        except Exception:
            ver = None
    template_flag = bool(int(args.get(b"template", [b"0"])[0]))

    ctx: Dict[str, Any] = {}
    try:
        request.content.seek(0)
        raw = request.content.read()
        if raw:
            ctx = json.loads(raw.decode("utf-8"))
    except Exception:
        ctx = {}

    def _ok(res):
        if res is None:
            return _json(request, NOT_FOUND, {"error": "service or version not found"})
        version, payload = res
        rendered = maybe_template(payload, template_flag, ctx)
        rendered = dict(rendered)
        rendered["version"] = version
        return _json(request, 200, rendered)

    def _err(failure):
        log.err(failure)
        return _json(request, BAD_REQUEST, {"error": str(failure.value)})

    d = fetch_config(service, ver)
    return d.addCallbacks(_ok, _err)

@app.route("/config/<string:service>/history", methods=["GET"])
def get_history(request, service: str):
    def _ok(items):
        return _json(request, 200, items)

    def _err(failure):
        log.err(failure)
        return _json(request, BAD_REQUEST, {"error": str(failure.value)})

    d = fetch_history(service)
    return d.addCallbacks(_ok, _err)
