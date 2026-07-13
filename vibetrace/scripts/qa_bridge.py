#!/usr/bin/env python3
"""
VibeTrace QA Bridge — 微型文件桥接服务器
让 qa-panel.html 和 Claude Code CLI 共享同一份 qa-data.json

启动: python qa_bridge.py [--port 8765] [--data ../qa-data.json]
     或从项目根目录: python .claude/skills/vibetrace/scripts/qa_bridge.py

零外部依赖，仅使用 Python 标准库。
"""

import json
import os
import sys
import threading
import time
import random
import string
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from pathlib import Path

VERSION = "1.0.0"

# ── 路径配置 ──
# 脚本目录: .claude/skills/vibetrace/scripts/
SCRIPT_DIR = Path(__file__).resolve().parent
# vibetrace 目录: .claude/skills/vibetrace/
SKILL_DIR = SCRIPT_DIR.parent
# 项目根目录 (4 层上: scripts → vibetrace → skills → .claude → myskilltext)
PROJECT_ROOT = SCRIPT_DIR.parent.parent.parent.parent
# 默认数据文件: 项目根目录/qa-data.json
DEFAULT_DATA_FILE = PROJECT_ROOT / "qa-data.json"
# HTML 面板文件
DEFAULT_HTML_FILE = SKILL_DIR / "qa-panel.html"

# ── 全局配置 ──
DATA_FILE = DEFAULT_DATA_FILE
HTML_FILE = DEFAULT_HTML_FILE
file_lock = threading.Lock()


# ═══════════════════════════════════════════════════════════
# 文件操作
# ═══════════════════════════════════════════════════════════

def empty_template():
    """返回空的 qa-data 模板"""
    return {
        "project": "",
        "version": "",
        "lastModified": "",
        "questions": []
    }


def read_data():
    """读取 qa-data.json，不存在或损坏则返回空模板"""
    with file_lock:
        if not DATA_FILE.exists():
            return empty_template()
        try:
            raw = DATA_FILE.read_text(encoding="utf-8")
            if not raw.strip():
                return empty_template()
            return json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"[WARN] qa-data.json 格式损坏，使用空模板", file=sys.stderr)
            return empty_template()


def write_data(data):
    """原子写入 qa-data.json"""
    data["lastModified"] = datetime.now(timezone.utc).isoformat()
    with file_lock:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = DATA_FILE.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        tmp.replace(DATA_FILE)  # 原子替换


def count_by_status(data):
    """统计各状态问题数"""
    counts = {"pending": 0, "answered": 0, "read": 0, "followup": 0}
    for q in data.get("questions", []):
        s = q.get("status", "pending")
        if s in counts:
            counts[s] += 1
    counts["total"] = len(data.get("questions", []))
    return counts


# ═══════════════════════════════════════════════════════════
# HTTP Handler
# ═══════════════════════════════════════════════════════════

class BridgeHandler(BaseHTTPRequestHandler):
    """QA Bridge HTTP 请求处理器"""

    def log_message(self, fmt, *args):
        """简洁日志输出"""
        print(f"[{self.command}] {self.path}", file=sys.stderr)

    def _send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._send_cors()
        self.end_headers()
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.wfile.write(body)

    def _send_file(self, path, content_type):
        if not path.exists():
            self.send_error(404, "File not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self._send_cors()
        self.end_headers()
        self.wfile.write(path.read_bytes())

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        # 尝试多种编码解码（Windows 下 curl 可能发 GBK）
        text = None
        for enc in ["utf-8", "gbk", "gb2312", "latin-1"]:
            try:
                text = raw.decode(enc)
                break
            except (UnicodeDecodeError, LookupError):
                continue
        if text is None:
            return None
        try:
            return json.loads(text) if text.strip() else {}
        except json.JSONDecodeError:
            return None

    # ── HTTP Methods ──

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            # Serve QA panel HTML
            self._send_file(HTML_FILE, "text/html; charset=utf-8")

        elif path == "/api/health":
            d = read_data()
            counts = count_by_status(d)
            self._send_json({
                "ok": True,
                "mode": "bridge",
                "pending": counts["pending"],
                "answered": counts["answered"],
                "read": counts["read"],
                "total": counts["total"],
                "version": VERSION,
            })

        elif path == "/api/qa":
            self._send_json(read_data())

        elif path == "/api/qa/pending":
            d = read_data()
            pending = [
                {
                    "id": q.get("id", ""),
                    "question": q.get("question", ""),
                    "status": q.get("status", "pending"),
                    "createdAt": q.get("createdAt", 0),
                }
                for q in d.get("questions", [])
                if q.get("status") == "pending"
            ]
            self._send_json({"questions": pending})

        else:
            self.send_error(404, f"Not found: {path}")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_body()

        if body is None:
            self._send_json({"ok": False, "error": "Invalid JSON"}, 400)
            return

        if path == "/api/qa":
            # 全量替换数据
            # 保留 project/version 如果请求中没有
            old = read_data()
            if "project" not in body:
                body["project"] = old.get("project", "")
            if "version" not in body:
                body["version"] = old.get("version", "")
            write_data(body)
            self._send_json({"ok": True, "lastModified": body.get("lastModified", "")})

        elif path == "/api/qa/answer":
            # 按 id 更新单个答案
            qid = body.get("id", "")
            answer = body.get("answer", "")
            if not qid:
                self._send_json({"ok": False, "error": "Missing question id"}, 400)
                return

            d = read_data()
            found = False
            for q in d.get("questions", []):
                if q.get("id") == qid:
                    q["answer"] = answer
                    if q.get("status") == "pending":
                        q["status"] = "answered"
                    found = True
                    break

            if not found:
                self._send_json({"ok": False, "error": f"Question not found: {qid}"}, 404)
                return

            write_data(d)
            self._send_json({"ok": True, "status": "answered"})

        elif path == "/api/qa/question":
            # 新增一个问题
            question = body.get("question", "").strip()
            if not question:
                self._send_json({"ok": False, "error": "Missing question text"}, 400)
                return

            qid = "q_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
            d = read_data()
            d["questions"].append({
                "id": qid,
                "question": question,
                "answer": "",
                "status": "pending",
                "followups": [],
                "expanded": True,
                "followupOpen": False,
                "createdAt": int(time.time() * 1000),
            })
            write_data(d)
            self._send_json({"ok": True, "id": qid})

        elif path == "/api/qa/trigger":
            # 设置触发标记 — 通知 CLI 端有新的待答问题
            d = read_data()
            d["aiRequested"] = True
            d["aiRequestedAt"] = datetime.now(timezone.utc).isoformat()
            # 同时写入一个轻量触发文件（供 cron 快速检测）
            trigger_file = DATA_FILE.parent / ".qa_trigger"
            trigger_file.write_text(d["aiRequestedAt"])
            write_data(d)
            pending = count_by_status(d)["pending"]
            self._send_json({
                "ok": True,
                "triggered": True,
                "pending": pending,
                "message": f"已通知 AI（{pending} 个待答问题），预计 15 秒内开始回答"
            })

        else:
            self.send_error(404, f"Not found: {path}")


# ═══════════════════════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════════════════════

def print_banner(port):
    print(f"""
╔══════════════════════════════════════════════════════╗
║     VibeTrace QA Bridge v{VERSION}                      ║
║     溯 · 知识问答桥接服务器                          ║
╠══════════════════════════════════════════════════════╣
║  面板地址: http://localhost:{port:<5}                   ║
║  数据文件: {str(DATA_FILE):<40} ║
║                                                      ║
║  使用方法:                                           ║
║  1. 浏览器打开面板地址                               ║
║  2. 在面板中写问题                                   ║
║  3. 到 CLI 说 "我写好了"                            ║
║  4. AI 自动读取 qa-data.json 回答问题               ║
║  5. 面板自动刷新显示答案                             ║
║                                                      ║
║  按 Ctrl+C 停止服务器                                ║
╚══════════════════════════════════════════════════════╝
""")


def parse_args():
    global DATA_FILE, HTML_FILE
    args = sys.argv[1:]
    port = 8765
    i = 0
    while i < len(args):
        if args[i] == "--port" and i + 1 < len(args):
            port = int(args[i + 1])
            i += 2
        elif args[i] == "--data" and i + 1 < len(args):
            DATA_FILE = Path(args[i + 1]).resolve()
            i += 2
        elif args[i] == "--html" and i + 1 < len(args):
            HTML_FILE = Path(args[i + 1]).resolve()
            i += 2
        elif args[i] in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        else:
            i += 1

    # 环境变量覆盖
    port = int(os.environ.get("VIBETRACE_PORT", port))
    return port


def main():
    port = parse_args()

    # 确保数据文件存在
    if not DATA_FILE.exists():
        write_data(empty_template())
        print(f"[INIT] 已创建空数据文件: {DATA_FILE}")

    if not HTML_FILE.exists():
        print(f"[ERROR] HTML 面板文件不存在: {HTML_FILE}", file=sys.stderr)
        sys.exit(1)

    print_banner(port)

    server = HTTPServer(("127.0.0.1", port), BridgeHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止。")
        server.server_close()


if __name__ == "__main__":
    main()
