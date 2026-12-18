#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""配置驱动的本地服务总控台，零第三方依赖。"""
import argparse
import html
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

STATE = {"busy": False, "action": "", "lines": [], "lock": threading.Lock()}
CONFIG = {"services": []}


def load_config(path):
    p = Path(path)
    if not p.exists():
        raise SystemExit("缺少配置文件：%s" % path)
    data = json.loads(p.read_text(encoding="utf-8"))
    if "services" not in data or not isinstance(data["services"], list):
        raise SystemExit("配置格式错误：需要 services 数组")
    return data


def run_cmd(cmd, timeout=120):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "").strip()
        err = (r.stderr or "").strip()
        return out or err or ("OK" if r.returncode == 0 else "FAIL rc=%s" % r.returncode)
    except subprocess.TimeoutExpired:
        return "FAIL 命令超时"
    except Exception as exc:
        return "FAIL %s" % exc


def service_by_id(sid):
    for item in CONFIG["services"]:
        if item.get("id") == sid:
            return item
    return None


def do_action(sid, act):
    with STATE["lock"]:
        if STATE["busy"]:
            return
        STATE.update(busy=True, action="%s %s" % (sid, act), lines=[])
    svc = service_by_id(sid)
    if not svc:
        lines = ["FAIL 未找到服务：%s" % sid]
    else:
        cmd = svc.get(act if act in ("start", "stop", "status") else "status", "")
        lines = ["▶ %s %s" % (svc.get("name", sid), act), run_cmd(cmd)]
    with STATE["lock"]:
        STATE["lines"] = lines
        STATE["busy"] = False
        STATE["action"] = ""


def status_map():
    result = {}
    for svc in CONFIG["services"]:
        raw = run_cmd(svc.get("status", ""), timeout=20)
        result[svc.get("id", "")] = {
            "running": ("正常" in raw or "RUNNING" in raw or "OK" in raw),
            "raw": raw.replace("\n", " | "),
        }
    return result


def esc(value):
    return html.escape(str(value or ""))


def card_html(svc, running, idx):
    sid = esc(svc.get("id", ""))
    color = esc(svc.get("color", "#4f8cff"))
    kind = svc.get("kind", "persist")
    start_label = "✓ 当前运行" if running else "▶ 一键启动"
    stop_label = "■ 全部停止" if kind == "bundle" else "■ 一键关闭"
    url = svc.get("url", "")
    go = '<a class="go" style="--c:%s" href="%s" target="_blank" rel="noopener noreferrer">打开网页 ↗</a>' % (color, esc(url)) if url else '<button class="btn-stop" disabled>打开网页</button>'
    return """
    <div class="card {active}">
      <div class="stripe" style="background:{color}"></div>
      <div class="idx">0{idx}</div>
      <div class="body">
        <h2>{name} <span class="badge {on}">{state}</span></h2>
        <div class="tag" style="--c:{color}">{tag}</div>
        <div class="desc">{desc}</div>
        <div class="row"><span>入口 <b>{port}</b></span><span>局域网 <b>{url}</b></span></div>
        <div class="proj">📦 配套项目：{project}</div>
      </div>
      <div class="act row1">
        <button style="background:{color};color:#fff" {disabled} onclick="act('{sid}','start')">{start_label}</button>
        <button class="btn-stop" onclick="act('{sid}','stop')">{stop_label}</button>
        {go}
      </div>
    </div>""".format(
        active="active" if running else "",
        color=color,
        idx=idx,
        name=esc(svc.get("name", sid)),
        on="on" if running else "",
        state="● 运行中" if running else "○ 未运行",
        tag=esc(svc.get("tag", "独立启停 · 一键开关")),
        desc=esc(svc.get("desc", "")),
        port=esc(svc.get("port", "—")),
        url=esc(url or "—"),
        project=esc(svc.get("project", "—")),
        disabled="disabled" if running else "",
        sid=sid,
        start_label=start_label,
        stop_label=stop_label,
        go=go,
    )


def page_html():
    services = sorted(CONFIG["services"], key=lambda x: x.get("order", 99))
    statuses = status_map()
    cards = []
    for i, svc in enumerate(services, start=1):
        sid = svc.get("id", "")
        cards.append(card_html(svc, bool(statuses.get(sid, {}).get("running")), i))
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>Local Model Switchboard</title>
<style>
:root{--bg:#0d1117;--card:#151b24;--line:#2a3441;--txt:#e6edf3;--sub:#9aa7b5;--ok:#22b07d;--accent:#4f8cff}
body[data-theme="white"]{--bg:#f6f8fb;--card:#fff;--line:#dbe3ee;--txt:#1f2937;--sub:#5f6c7e;background:#f6f8fb}
body[data-theme="grass"]{--bg:#eaf2e2;--card:#fff;--line:#bcd0b4;--txt:#1c3321;--sub:#4d6b52;background:#eaf2e2}
body{background:var(--bg);color:var(--txt);font-family:system-ui,"Microsoft YaHei",sans-serif;padding:24px;margin:0}
.wrap{max-width:1240px;margin:auto}.banner{display:flex;align-items:center;gap:16px;margin-bottom:16px}
h1{font-size:22px;margin:0}.theme{margin-left:auto;display:flex;gap:7px}.theme button{width:22px;height:22px;border-radius:50%;border:2px solid #888;cursor:pointer}
.black{background:#12161f}.white{background:#fff}.grass{background:linear-gradient(135deg,#a7cf7d,#4e8b57)}
.toolbar{margin-bottom:14px}.toolbar button{background:#b91c1c;color:#fff;border:0;border-radius:9px;padding:9px 16px;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(352px,1fr));gap:15px}
.card{background:var(--card);border:1px solid var(--line);border-radius:15px;padding:18px;height:306px;display:flex;flex-direction:column;position:relative;overflow:hidden}
.card.active{border-color:var(--ok)}.stripe{position:absolute;left:0;top:0;bottom:0;width:4px}.idx{position:absolute;right:14px;top:13px;color:var(--sub);font-size:12px}
.body{flex:1;overflow:auto}.card h2{font-size:15px;margin:0 0 5px}.badge{font-size:10px;padding:2px 8px;border-radius:20px;background:var(--card)}
.badge.on{color:var(--ok)}.tag{color:#4f8cff;font-size:11px;margin-top:5px}.desc,.proj{color:var(--sub);font-size:11.5px;margin-top:7px}
.row{display:flex;gap:14px;flex-wrap:wrap;color:var(--sub);font-size:12px;margin-top:10px}.row b{color:var(--txt)}
.act{display:grid;gap:8px;margin-top:12px}.row1{grid-template-columns:repeat(3,minmax(0,1fr))}
button,.go{height:34px;border-radius:9px;font-size:12px;font-weight:650;border:1px solid var(--line);background:var(--card);color:var(--txt);cursor:pointer;text-decoration:none;display:flex;align-items:center;justify-content:center}
.btn-stop{background:#2a3140}.card button:disabled{opacity:.4;cursor:not-allowed}
pre{background:#0a0d13;color:#b9c4d4;border-radius:9px;padding:11px;max-height:180px;overflow:auto}
</style></head><body data-theme="black"><div class="wrap">
<div class="banner"><h1>本地服务总控台</h1><div class="theme"><button class="black" onclick="theme('black')"></button><button class="white" onclick="theme('white')"></button><button class="grass" onclick="theme('grass')"></button></div></div>
<div class="toolbar"><button onclick="stopall()">■ 全部停止：用哪个再单独启动</button></div>
<div class="grid">{cards}</div>
<h3>操作日志</h3><pre id="log">等待操作...</pre>
</div><script>
function theme(t){{document.body.dataset.theme=t}}
function act(id,a){{fetch('/api/action?id='+encodeURIComponent(id)+'&act='+a).then(()=>refresh())}}
function stopall(){{fetch('/api/stopall').then(()=>refresh())}}
function refresh(){{fetch('/api/state').then(r=>r.json()).then(s=>{{document.getElementById('log').textContent=s.lines.join('\n')||'等待操作...';location.reload()}})}}
setInterval(()=>{{fetch('/api/state').then(r=>r.json()).then(s=>{{document.getElementById('log').textContent=s.lines.join('\n')||'等待操作...'}})}},6000)
</script></body></html>""".format(cards="".join(cards))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_html(self, text):
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.send_html(page_html())
        elif path == "/api/state":
            with STATE["lock"]:
                self.send_json({"busy": STATE["busy"], "action": STATE["action"], "lines": STATE["lines"][-100:]})
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        q = parse_qs(urlparse(self.path).query)
        if path == "/api/action":
            sid = q.get("id", [""])[0]
            act = q.get("act", [""])[0]
            threading.Thread(target=do_action, args=(sid, act), daemon=True).start()
            self.send_json({"ok": True})
        elif path == "/api/stopall":
            def stop_all():
                with STATE["lock"]:
                    if STATE["busy"]:
                        return
                    STATE.update(busy=True, action="全部停止", lines=[])
                lines = ["▶ 全部停止"]
                for svc in reversed(CONFIG["services"]):
                    lines.append("▶ 停止 %s" % svc.get("name", svc.get("id", "")))
                    lines.append(run_cmd(svc.get("stop", "")))
                with STATE["lock"]:
                    STATE["lines"] = lines
                    STATE["busy"] = False
                    STATE["action"] = ""
            threading.Thread(target=stop_all, daemon=True).start()
            self.send_json({"ok": True})
        else:
            self.send_json({"error": "not found"}, 404)


def main():
    global CONFIG
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.getenv("SWITCHBOARD_CONFIG", "config.json"))
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    CONFIG = load_config(args.config)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("Switchboard listening on http://%s:%s" % (args.host, args.port))
    server.serve_forever()


if __name__ == "__main__":
    main()
