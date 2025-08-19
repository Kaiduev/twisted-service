from __future__ import annotations
import os, sys
from twisted.internet import reactor
from twisted.python import log
from twisted.web.server import Site
from .api import app
from .db import ensure_schema

PORT = int(os.environ.get("PORT", "8080"))

def _start():
    site = Site(app.resource())
    reactor.listenTCP(PORT, site)

if __name__ == "__main__":
    log.startLogging(sys.stdout)
    def _ok(_): _start()
    def _err(f):
        log.err(f)
        _start()
    reactor.callWhenRunning(lambda: ensure_schema().addCallbacks(_ok, _err))
    reactor.run()
