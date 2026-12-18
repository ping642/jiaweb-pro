#!/usr/bin/env python3
"""
内测资格查询页 —— 本地静态服务（零依赖，仅 Python 标准库）。

作用：
  1. 同源提供查询页（内测资格查询.html），页面与数据同源，浏览器端不再受 CORS 拦截。
  2. 提供 /neice.json 接口：服务端自己去 gitee 拉取资格名单（服务端不存在 CORS 问题），
     再以 Access-Control-Allow-Origin: * 吐给页面；gitee 拉取失败时回落本地缓存 web/neice.json。
  3. 所有响应均带 CORS 头，页面即使部署到其它域名也能正常跨域拉取。

运行：python3 web/serve.py   （默认端口 8765，可用 --port 指定）
部署：把本文件与内测资格查询.html、neice.json 放同一目录，用任意 HTTP 服务托管即可；
     若需跨域被其它站点引用，确保响应带 Access-Control-Allow-Origin: *（本服务已内置）。
"""
import argparse
import json
import os
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(HERE, "内测资格查询.html")
CACHE_FILE = os.path.join(HERE, "neice.json")
GITEE_URL = "https://gitee.com/ping642/shanhai/raw/master/neice.json"
FETCH_TIMEOUT = 3.0


def fetch_gitee():
    """服务端拉取 gitee 资格名单；失败返回 None。"""
    try:
        req = urllib.request.Request(GITEE_URL, headers={"User-Agent": "wy-beta-query/1.0"})
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            body = resp.read().decode("utf-8")
            data = json.loads(body)
            if isinstance(data, dict):
                return data
    except Exception as exc:
        print(f"[neice] 拉取 gitee 失败：{exc}，回落本地缓存")
    return None


def load_cache():
    """读取本地缓存名单。"""
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception as exc:
        print(f"[neice] 读取本地缓存失败：{exc}")
    return {}


class Handler(BaseHTTPRequestHandler):
    server_version = "WyBetaQuery/1.0"

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_html(self):
        try:
            with open(HTML_FILE, "rb") as f:
                body = f.read()
            self._send(200, body, "text/html; charset=utf-8")
        except FileNotFoundError:
            self._send(404, "页面文件缺失：内测资格查询.html".encode("utf-8"), "text/plain; charset=utf-8")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        if path in ("/", "/index.html", "/内测资格查询.html"):
            self._serve_html()
            return

        if path == "/neice.json":
            data = fetch_gitee()
            if data is None:
                data = load_cache()
            body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
            return

        # 其余路径尝试作为本地静态文件提供（便于页面引用其它资源）
        safe = path.lstrip("/")
        candidate = os.path.normpath(os.path.join(HERE, safe))
        if candidate.startswith(HERE) and os.path.isfile(candidate):
            with open(candidate, "rb") as f:
                body = f.read()
            ctype = "application/octet-stream"
            if candidate.endswith(".html"):
                ctype = "text/html; charset=utf-8"
            elif candidate.endswith(".json"):
                ctype = "application/json; charset=utf-8"
            elif candidate.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            self._send(200, body, ctype)
            return

        self._send(404, b"404 Not Found", "text/plain; charset=utf-8")

    def log_message(self, fmt, *args):
        # 精简日志，避免噪音
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description="内测资格查询页本地服务")
    parser.add_argument("--port", type=int, default=8765, help="监听端口（默认 8765）")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址（默认 0.0.0.0）")
    args = parser.parse_args()

    if not os.path.isfile(HTML_FILE):
        print(f"错误：未找到页面文件 {HTML_FILE}")
        sys.exit(1)

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"内测资格查询服务已启动：")
    print(f"  页面： http://127.0.0.1:{args.port}/")
    print(f"  数据： http://127.0.0.1:{args.port}/neice.json  （带 CORS，同源/跨域均可）")
    print(f"按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
        server.shutdown()


if __name__ == "__main__":
    main()
