#!/usr/bin/env python3
"""Quick helper to send a Figma Canvas Bridge command and wait for the result.

Usage:
    python send.py '{"type":"inspectSelection","payload":{"maxDepth":3}}'
    python send.py path/to/command.json
    BRIDGE=http://localhost:3131 python send.py '...'

Prints the result JSON (or error) once available.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BRIDGE = os.environ.get("BRIDGE") or os.environ.get("FIGMA_BRIDGE_URL") or "http://localhost:3131"
SECRET = os.environ.get("FIGMA_BRIDGE_SECRET") or ""


def http(method: str, path: str, body=None):
    url = BRIDGE.rstrip("/") + path
    data = None
    headers = {"content-type": "application/json"}
    if SECRET:
        headers["x-figma-bridge-secret"] = SECRET
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def load_command(arg: str) -> dict:
    if os.path.isfile(arg):
        with open(arg, "r") as f:
            return json.load(f)
    return json.loads(arg)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: send.py <json-string-or-path>", file=sys.stderr)
        return 1

    command = load_command(sys.argv[1])
    enq = http("POST", "/command", command)
    cmd_id = enq["command"]["id"]
    print(f"# enqueued {command['type']} id={cmd_id}", file=sys.stderr)

    # Poll for result up to 30s
    deadline = time.time() + 30
    while time.time() < deadline:
        r = http("GET", f"/results/{cmd_id}")
        result = r.get("result")
        if result is not None:
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 2
        time.sleep(0.4)

    print(json.dumps({"ok": False, "error": "timeout waiting for plugin"}, indent=2))
    return 3


if __name__ == "__main__":
    sys.exit(main())
