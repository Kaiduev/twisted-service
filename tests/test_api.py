import json
import os
import uuid

import pytest
from twisted.internet import reactor
from twisted.internet.defer import inlineCallbacks
from twisted.web.server import Site
import treq

from src.api import app
from src.db import ensure_schema

TEST_PORT = int(os.environ.get("TEST_PORT", "18080"))
SERVICE = os.environ.get("SERVICE", f"my_service_{uuid.uuid4().hex[:8]}")

@pytest.fixture(scope="session", autouse=True)
def _site():
    reactor.listenTCP(TEST_PORT, Site(app.resource()))
    return

@inlineCallbacks
def test_flow():
    yield ensure_schema()

    yaml_body = (
        "version: 1\n"
        "database:\n  host: db.local\n  port: 5432\n"
        "features:\n  enable_auth: true\n  enable_cache: false\n"
    )
    r = yield treq.post(
        f"http://localhost:{TEST_PORT}/config/{SERVICE}",
        data=yaml_body.encode("utf-8"),
        headers={"Content-Type": ["text/plain"]},
    )
    assert r.code == 200
    data = yield treq.json_content(r)
    assert data["service"] == SERVICE
    assert data["version"] == 1

    r2 = yield treq.get(f"http://localhost:{TEST_PORT}/config/{SERVICE}")
    assert r2.code == 200
    conf = yield treq.json_content(r2)
    assert conf["version"] == 1
    assert conf["database"]["port"] == 5432

    yaml_body2 = (
        "version: 2\nwelcome_message: 'Hello {{ user }}!'\n"
        "database:\n  host: db.local\n  port: 5432\n"
    )
    r3 = yield treq.post(
        f"http://localhost:{TEST_PORT}/config/{SERVICE}",
        data=yaml_body2.encode("utf-8"),
        headers={"Content-Type": ["text/plain"]},
    )
    assert r3.code == 200

    r4 = yield treq.get(
        f"http://localhost:{TEST_PORT}/config/{SERVICE}?template=1",
        data=json.dumps({"user": "Alice"}).encode("utf-8"),
        headers={"Content-Type": ["application/json"]},
    )
    conf2 = yield treq.json_content(r4)
    assert conf2["version"] == 2
    assert conf2["welcome_message"] == "Hello Alice!"

    r5 = yield treq.get(f"http://localhost:{TEST_PORT}/config/{SERVICE}/history")
    hist = yield treq.json_content(r5)
    assert hist[0]["version"] == 2
