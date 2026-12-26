#!/usr/bin/env python3
"""Tiny stdlib stdio MCP client for the Envdream-cli server (router or method-bound).

Library:  c = MCPClient(server_py, root, run=None, export_path=None, method=None); c.call("get_knowledge")
CLI:      python3 mcp_client.py --root <root> [--method <id>] [--run <dir>] call <tool> '<json args>'
"""
import argparse
import json
import os
import subprocess
import sys


class MCPClient:
    def __init__(self, server_py, root, run=None, export_path=None, method=None):
        env = dict(os.environ)
        if export_path:
            env["ENVDREAM_EXPORT"] = export_path
        cmd = [sys.executable, server_py, "--root", root]
        if method:
            cmd += ["--method", method]
        if run:
            cmd += ["--run", run]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, bufsize=1, env=env)
        self._id = 0
        self.server_info = self.request("initialize", {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "envdream-client", "version": "0.2.0"}}).get("serverInfo", {})
        self._notify("notifications/initialized", {})

    def _send(self, obj):
        self.p.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        self.p.stdin.flush()

    def _notify(self, method, params):
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def request(self, method, params):
        self._id += 1
        self._send({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})
        while True:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("MCP server closed stdout: " +
                                   (self.p.stderr.read()[-1500:] if self.p.stderr else ""))
            line = line.strip()
            if not line:
                continue
            msg = json.loads(line)
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError("MCP error: %s" % (msg["error"],))
                return msg.get("result", {})

    def call(self, name, arguments=None):
        res = self.request("tools/call", {"name": name, "arguments": arguments or {}})
        text = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        try:
            return json.loads(text)
        except Exception:  # noqa: BLE001
            return {"ok": False, "raw": text, "isError": res.get("isError")}

    def close(self):
        try:
            self.p.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        self.p.terminate()
        try:
            self.p.wait(timeout=5)
        except Exception:  # noqa: BLE001
            self.p.kill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--method", default=None)
    ap.add_argument("--run", default=None)
    ap.add_argument("--export", default=None)
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("call")
    c.add_argument("tool")
    c.add_argument("args", nargs="?", default="{}")
    c2 = sub.add_parser("list-tools")
    a = ap.parse_args()
    cli = MCPClient(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server", "server.py"),
                    os.path.abspath(a.root), a.run, a.export, a.method)
    try:
        if a.cmd == "call":
            print(json.dumps(cli.call(a.tool, json.loads(a.args)), ensure_ascii=False, indent=2))
        else:
            print(json.dumps({"server": cli.server_info,
                              "tools": [t["name"] for t in cli.request("tools/list", {})["tools"]]},
                             ensure_ascii=False, indent=2))
    finally:
        cli.close()


if __name__ == "__main__":
    main()
