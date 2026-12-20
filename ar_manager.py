#!/usr/bin/env python3
"""
AR Manager - small local interface to manage the models of the
AR-Structural-Biology repository (Android/*.glb, IOS/*.usdz, QR-Code/*.png,
models.json).

Usage:
    python3 ar_manager.py                      # finds the repository by itself
    python3 ar_manager.py /path/to/repository  # or tell it where to look

Nothing to install (Python >= 3.9 and git). The interface opens in your browser;
the server only listens on this computer (127.0.0.1).
Nothing is sent to GitHub until you click "Publish".
"""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

REPO_NAME = "AR-Structural-Biology"   # looked up next to this script
PLATFORMS = {                       # models.json key: (folder, extension, signature)
    "android": ("Android", ".glb", b"glTF"),
    "ios": ("IOS", ".usdz", b"PK\x03\x04"),
}
QR_DIR = "QR-Code"
# Only these paths are committed and published by this tool
MANAGED = ["models.json", "Android", "IOS", QR_DIR]
MAX_SIZE = 100 * 1024 * 1024        # GitHub rejects files > 100 MB
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
ID_RE = re.compile(r"model[1-9][0-9]*")

REPO = None                         # set in main()
TOKEN = secrets.token_urlsafe(24)
LOCK = threading.Lock()


class UserError(Exception):
    """Error shown as is in the interface."""


# ------------------------------------------------------------------- models --
def load_models():
    try:
        models = json.loads((REPO / "models.json").read_text(encoding="utf-8"))
    except ValueError as e:
        raise UserError("models.json is invalid: %s" % e)
    if not isinstance(models, dict):
        raise UserError("models.json is invalid: JSON object expected")
    return models


def save_models(models):
    """Same layout as the original file: one line per model."""
    rows = []
    for key, entry in models.items():
        body = ", ".join("%s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False))
                         for k, v in entry.items())
        rows.append("    %s: { %s }" % (json.dumps(key), body))
    tmp = REPO / ".models.json.tmp"
    tmp.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
    os.replace(tmp, REPO / "models.json")


def list_files(folder, ext):
    """{exact name: size}. macOS ignores case, GitHub Pages does not,
    so always compare with the names actually present on disk."""
    path = REPO / folder
    if not path.is_dir():
        return {}
    return {f.name: f.stat().st_size for f in path.iterdir()
            if f.is_file() and f.suffix.lower() == ext and not f.name.startswith(".")}


def check_name(name, ext):
    if not NAME_RE.fullmatch(name) or not name.endswith(ext):
        raise UserError("File name not allowed: \"%s\" (letters, digits, . _ - "
                        "only, extension %s)" % (name, ext))
    return name


def get_state():
    files = {k: list_files(folder, ext) for k, (folder, ext, _) in PLATFORMS.items()}
    return {"repo": str(REPO), "base_url": base_url(), "models": load_models(),
            "files": files, "qr": sorted(list_files(QR_DIR, ".png"))}


def save_model(data):
    key = str(data.get("id", ""))
    if not ID_RE.fullmatch(key):
        raise UserError("Invalid model number")
    models = load_models()
    if data.get("new") and key in models:
        raise UserError("%s already exists" % key)
    if not data.get("new") and key not in models:
        raise UserError("%s no longer exists" % key)
    entry = dict(models.get(key, {}))
    for platform, (folder, ext, _) in PLATFORMS.items():
        name = check_name(str(data.get(platform, "")), ext)
        if name not in list_files(folder, ext):
            raise UserError("File not found: %s/%s" % (folder, name))
        entry[platform] = name
    title = str(data.get("name", "")).strip()
    entry.pop("name", None)
    ordered = {"ios": entry.pop("ios"), "android": entry.pop("android")}
    if title:
        ordered["name"] = title
    ordered.update(entry)
    models[key] = ordered
    save_models(models)


def delete_model(data):
    models = load_models()
    entry = models.pop(str(data.get("id", "")), None)
    if entry is None:
        raise UserError("This model no longer exists")
    save_models(models)
    if data.get("files"):
        for platform, (folder, ext, _) in PLATFORMS.items():
            name = entry.get(platform)
            shared = any(m.get(platform) == name for m in models.values())
            if name in list_files(folder, ext) and not shared:
                (REPO / folder / name).unlink()


def receive_file(kind, name, overwrite, stream, length):
    if kind == "qr":
        folder, ext, magic = QR_DIR, ".png", b"\x89PNG"
    elif kind in PLATFORMS:
        folder, ext, magic = PLATFORMS[kind]
    else:
        raise UserError("Unknown file type")
    check_name(name, ext)
    if length > MAX_SIZE:
        raise UserError("%s is over 100 MB: GitHub would reject it" % name)
    target = REPO / folder
    target.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".upload-", dir=target)
    try:
        with os.fdopen(fd, "wb") as out:
            left, head = length, b""
            while left:
                chunk = stream.read(min(left, 1 << 20))
                if not chunk:
                    raise UserError("Transfer interrupted")
                if len(head) < 4:
                    head += chunk[:4]
                out.write(chunk)
                left -= len(chunk)
        if not head.startswith(magic):
            raise UserError("%s is not a valid %s file" % (name, ext))
        with LOCK:
            twins = [f for f in list_files(folder, ext) if f.lower() == name.lower()]
            if twins and twins != [name]:
                raise UserError("\"%s\" already exists, with different upper/lower case" % twins[0])
            if twins and not overwrite:
                raise UserError("%s/%s already exists" % (folder, name))
            os.chmod(tmp, 0o644)
            os.replace(tmp, target / name)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# ---------------------------------------------------------------------- git --
def git(*args, check=True, timeout=600):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    try:
        p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=REPO, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise UserError("git %s: timed out" % args[0])
    if check and p.returncode:
        raise UserError("git %s failed:\n%s" % (args[0], (p.stderr or p.stdout).strip()))
    return p


def base_url():
    remote = git("remote", "get-url", "origin", check=False).stdout.strip()
    m = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?/?$", remote)
    if not m:
        return "https://jmb-scripts.github.io/AR-Structural-Biology/index.html"
    return "https://%s.github.io/%s/index.html" % (m.group(1).lower(), m.group(2))


def managed_paths():
    paths = [p for p in MANAGED
             if (REPO / p).exists() or git("ls-files", "--", p).stdout]
    return paths + [":(exclude,glob)**/.DS_Store", ":(exclude,glob)**/.upload-*"]


def changes():
    out = git("status", "--porcelain", "-uall", "--", *managed_paths()).stdout
    return out.splitlines()


def ahead_behind():
    p = git("rev-list", "--left-right", "--count", "HEAD...@{upstream}", check=False)
    if p.returncode:
        raise UserError("The local branch is not linked to any GitHub branch")
    ahead, behind = p.stdout.split()
    return int(ahead), int(behind)


def git_state(fetch):
    warning = ""
    if fetch:
        p = git("fetch", "--quiet", check=False, timeout=120)
        if p.returncode:
            warning = "Cannot reach GitHub: " + p.stderr.strip()
    ahead, behind = ahead_behind()
    return {"changes": changes(), "ahead": ahead, "behind": behind, "warning": warning}


def pull():
    git("pull", "--ff-only")


def publish(message):
    paths = managed_paths()
    if changes():
        git("add", "-A", "--", *paths)
        git("commit", "-m", message.strip() or "Update AR models", "--", *paths)
    git("fetch", "--quiet")
    ahead, behind = ahead_behind()
    if behind:
        p = git("rebase", "--autostash", "@{upstream}", check=False)
        if p.returncode:
            git("rebase", "--abort", check=False)
            raise UserError(
                "The site changed on GitHub at the same time and the two versions "
                "conflict. Nothing was sent; your changes are saved in a local "
                "commit. Resolve the conflict with git or GitHub Desktop.\n"
                + (p.stderr or p.stdout).strip())
    if ahead:
        git("push")


# ------------------------------------------------------------------- server --
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, ctype="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        # Block websites that would try to reach this local server
        port = self.server.server_address[1]
        return self.headers.get("Host") in ("127.0.0.1:%d" % port, "localhost:%d" % port)

    def handle_api(self, action):
        try:
            self.reply(200, action() or {"ok": True})
        except UserError as e:
            self.close_connection = True
            self.reply(400, {"error": str(e)})
        except (OSError, ValueError, AttributeError) as e:
            self.close_connection = True
            self.reply(500, {"error": "%s: %s" % (type(e).__name__, e)})

    def do_GET(self):
        if not self.host_ok():
            return self.reply(403, {"error": "Host refused"})
        url = urlsplit(self.path)
        if url.path == "/":
            return self.reply(200, PAGE.replace("__TOKEN__", TOKEN).encode(),
                              "text/html; charset=utf-8")
        parts = unquote(url.path).strip("/").split("/")
        if len(parts) == 3 and parts[0] == "files" and parts[1] == "Android" \
                and parts[2] in list_files("Android", ".glb"):
            path = REPO / "Android" / parts[2]
            with open(path, "rb") as f:
                self.send_response(200)
                self.send_header("Content-Type", "model/gltf-binary")
                self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    shutil.copyfileobj(f, self.wfile)
                except (BrokenPipeError, ConnectionResetError):
                    pass
            return
        self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if not self.host_ok() or not secrets.compare_digest(
                self.headers.get("X-Token", "").encode(), TOKEN.encode()):
            self.close_connection = True
            return self.reply(403, {"error": "This page is out of date: reload it"})
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        length = int(self.headers.get("Content-Length") or 0)
        if url.path == "/api/file":
            return self.handle_api(lambda: receive_file(
                query.get("kind"), query.get("name", ""),
                query.get("overwrite") == "1", self.rfile, length))

        def action():
            data = json.loads(self.rfile.read(length) or b"{}")
            routes = {
                "/api/state": get_state,
                "/api/git": lambda: git_state(data.get("fetch")),
                "/api/save": lambda: save_model(data),
                "/api/delete": lambda: delete_model(data),
                "/api/pull": pull,
                "/api/publish": lambda: publish(str(data.get("message", ""))),
            }
            if url.path not in routes:
                raise UserError("Unknown action")
            with LOCK:
                return routes[url.path]()
        self.handle_api(action)


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>AR Manager</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<script type="module" src="https://cdn.jsdelivr.net/npm/@google/model-viewer@4.1.0/dist/model-viewer.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.js"></script>
<style>
:root{color-scheme:light dark;--bg:light-dark(#f5f6f7,#17191c);--card:light-dark(#fff,#212428);
--line:light-dark(#d9dde1,#3a3f45);--txt:light-dark(#1d2125,#e8eaed);--dim:light-dark(#5c656e,#a0a8b0);
--acc:light-dark(#0b6b5d,#5cc9b5);--on:light-dark(#fff,#10201d);--warn:light-dark(#8a4b00,#f0b35e);--bad:light-dark(#b3261e,#ff9d94)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.45 system-ui,sans-serif}
header{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:14px 20px;background:var(--card);border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0}h2{font-size:16px;margin:0 0 8px}
#repo{color:var(--dim);font-size:13px;flex:1;min-width:200px;overflow-wrap:anywhere}
main{display:grid;grid-template-columns:minmax(0,1fr) 380px;gap:20px;padding:20px;max-width:1300px;margin:auto}
@media(max-width:950px){main{grid-template-columns:minmax(0,1fr)}aside{order:-1}}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px}
button,input,select{font:inherit;color:inherit;border:1px solid var(--line);border-radius:6px;background:var(--card);padding:6px 12px}
button{cursor:pointer}button:hover:not(:disabled){border-color:var(--acc)}button:disabled{opacity:.45;cursor:default}
button.main{background:var(--acc);color:var(--on);border-color:var(--acc)}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.bar input{flex:1;min-width:160px}
table{width:100%;border-collapse:collapse;margin-top:12px}
th{text-align:left;font-size:13px;color:var(--dim);font-weight:500}
th,td{padding:7px 8px;border-bottom:1px solid var(--line)}
td:first-child,.num{font-variant-numeric:tabular-nums}td.name{overflow-wrap:anywhere}
.num{text-align:right;white-space:nowrap}
tbody tr{cursor:pointer}tbody tr:hover,tr.sel{background:color-mix(in srgb,var(--acc) 12%,transparent)}
td button{background:none;border:0;padding:0;text-align:left}
.dim{color:var(--dim);font-size:13px}.warn{color:var(--warn)}.bad{color:var(--bad)}
aside .card{position:sticky;top:20px}
model-viewer{width:100%;height:280px;background:var(--bg);border-radius:6px}
#qr{width:150px;height:150px;image-rendering:pixelated;background:#fff;border-radius:4px;display:block}
.qrrow{display:flex;gap:12px;margin:12px 0}.qrrow .bar{flex-direction:column;align-items:stretch;flex:1}
#banner,#orphans{margin-bottom:12px}#banner:empty,#orphans:empty{display:none}
dialog{border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--txt);width:min(520px,94vw);padding:20px}
dialog::backdrop{background:#0008}dialog label{display:block;margin:12px 0 4px;font-weight:500}
dialog input:not([type=checkbox]){width:100%}dialog .bar{justify-content:flex-end;margin-top:18px}
.err{color:var(--bad);white-space:pre-wrap;overflow-wrap:anywhere}
pre{background:var(--bg);padding:10px;border-radius:6px;max-height:220px;overflow:auto;font-size:13px}
#drop{border:2px dashed var(--line);border-radius:8px;padding:16px;text-align:center;margin-top:12px}
#drop.over{border-color:var(--acc)}
</style></head><body>
<header><h1>AR Manager</h1><span id="repo"></span><span id="sync" role="status"></span>
<button id="refresh">Refresh</button><button id="pub" class="main" disabled>Publish…</button></header>
<main><section>
<div id="banner" class="card warn"></div><div id="orphans" class="card"></div>
<div class="card"><div class="bar"><input id="q" type="search" placeholder="Search models" aria-label="Search models">
<button id="add" class="main">Add a model</button></div>
<table><thead><tr><th>No.</th><th>Name</th><th class="num">Android</th><th class="num">iOS</th></tr></thead><tbody id="rows"></tbody></table></div>
</section><aside><div class="card" id="detail"><p class="dim">Pick a model in the list to see its preview and QR code.</p></div></aside></main>

<dialog id="dlg"><form id="form"><h2 id="dtitle"></h2>
<label for="fnum">Number</label><input id="fnum" type="number" min="1" step="1" required>
<label for="fname">Display name (optional)</label><input id="fname" placeholder="e.g. Caffeine">
<div id="drop">Drop the .glb and .usdz files here<br><span class="dim">or choose them below</span></div>
<label for="fandroid">Android file (.glb)</label><input id="fandroid" type="file" accept=".glb"><div class="dim" id="iandroid"></div>
<label for="fios">iOS file (.usdz)</label><input id="fios" type="file" accept=".usdz"><div class="dim" id="iios"></div>
<p class="err" id="ferr" role="alert"></p>
<div class="bar"><button type="button" data-close>Cancel</button><button class="main" id="fok">Save</button></div></form></dialog>

<dialog id="del"><form id="delform"><h2 id="deltitle"></h2>
<p>QR codes already printed for this model will stop working once you publish.</p>
<label style="font-weight:400"><input type="checkbox" id="delfiles"> Also delete the .glb and .usdz files</label>
<p class="err" id="delerr" role="alert"></p>
<div class="bar"><button type="button" data-close>Cancel</button><button class="main">Delete</button></div></form></dialog>

<dialog id="pubdlg"><form id="pubform"><h2>Publish to GitHub</h2>
<p id="pubinfo"></p><pre id="publist"></pre>
<label for="msg">Description</label><input id="msg" required>
<p class="err" id="puberr" role="alert"></p>
<div class="bar"><button type="button" data-close>Cancel</button><button class="main" id="pubok">Publish</button></div></form></dialog>

<script>
const $=id=>document.getElementById(id), TOKEN='__TOKEN__';
let S=null,G=null,sel=null,editing=null,picked={};
const el=(tag,props={},...kids)=>{const e=Object.assign(document.createElement(tag),props);e.append(...kids);return e};
const num=id=>+id.replace('model',''), stem=f=>f.replace(/\.(glb|usdz)$/i,'');
const label=id=>{const m=S.models[id];return m.name||stem(m.android||m.ios||id).replace(/\.PDB$/,'')};
const count=(n,w)=>n+' '+w+(n===1?'':'s');
const mb=n=>(n/1048576).toFixed(1)+' MB';
const link=id=>S.base_url+'?model='+id;
const locked=()=>!!(G&&G.behind&&!G.changes.length&&!G.ahead);

async function call(path,body={},raw){
  const r=await fetch(path,{method:'POST',headers:{'X-Token':TOKEN},body:raw||JSON.stringify(body)})
    .catch(()=>{throw Error("ar_manager.py is not responding: start it again.")});
  const j=await r.json(); if(!r.ok) throw Error(j.error); return j;
}
async function load(fetch=false){
  try{
    S=await call('/api/state'); $('repo').textContent=S.repo; if(sel&&!S.models[sel])sel=null;
    render(); if(fetch)$('sync').textContent='Checking GitHub…';
    G=await call('/api/git',{fetch}); renderGit();
  }catch(e){G=G||null;$('sync').textContent='';banner(e.message)}
}
function banner(text,btn){$('banner').replaceChildren(...(text?[el('div',{textContent:text}),...(btn?[btn]:[])]:[]))}
function renderGit(){
  const n=G.changes.length;
  $('sync').textContent=n?count(n,'file')+' to publish':G.ahead?count(G.ahead,'commit')+' to send':G.behind?'':G.warning?'GitHub not checked':'Up to date with GitHub';
  $('pub').disabled=!(n||G.ahead); $('add').disabled=locked();
  if(G.behind){
    const b=el('button',{textContent:'Get the GitHub version'});
    b.onclick=async()=>{b.disabled=true;b.textContent='Downloading…';try{await call('/api/pull');await load()}catch(e){banner(e.message)}};
    banner(`Your local copy is ${count(G.behind,'commit')} behind GitHub. `+(locked()?'Get the latest version before editing models.':'The missing changes will be merged when you publish.'),locked()?b:null);
  }else banner(G.warning);
  renderOrphans(); if(sel)$('detail').querySelectorAll('[data-edit]').forEach(b=>b.disabled=locked());
}
function render(){
  const q=$('q').value.trim().toLowerCase();
  const ids=Object.keys(S.models).sort((a,b)=>num(a)-num(b))
    .filter(id=>!q||(id+' '+label(id)+' '+S.models[id].android+' '+S.models[id].ios).toLowerCase().includes(q));
  $('rows').replaceChildren(...ids.map(id=>{
    const cell=p=>{const n=S.files[p][S.models[id][p]];return el('td',{className:'num'+(n===undefined?' bad':n>2e7?' warn':''),
      title:n>2e7?'Large file: slow to load on a phone':'',textContent:n===undefined?'missing':mb(n)})};
    const tr=el('tr',{className:id===sel?'sel':''},el('td',{textContent:num(id)}),
      el('td',{className:'name'},el('button',{type:'button',textContent:label(id)})),cell('android'),cell('ios'));
    tr.onclick=()=>{sel=id;render();detail()};return tr}));
  if(!ids.length)$('rows').append(el('tr',{},el('td',{colSpan:4,className:'dim',textContent:'No models found.'})));
  renderOrphans();
}
function renderOrphans(){
  const used=p=>new Set(Object.values(S.models).map(m=>m[p]));
  const ua=used('android'),ui=used('ios');
  const a=Object.keys(S.files.android).filter(f=>!ua.has(f)),i=Object.keys(S.files.ios).filter(f=>!ui.has(f));
  const names=[...new Set([...a,...i].map(stem))].sort();
  $('orphans').replaceChildren(...(names.length?[el('h2',{textContent:'Files not yet listed in models.json'}),...names.map(n=>{
    const fa=a.find(f=>stem(f)===n),fi=i.find(f=>stem(f)===n),both=fa&&fi;
    const b=el('button',{textContent:'Add to list',disabled:!both||locked()});
    b.onclick=()=>openForm(null,{android:fa,ios:fi});
    return el('div',{className:'bar',style:'margin-top:6px'},el('span',{textContent:n+(both?'':fa?' (.usdz missing)':' (.glb missing)')}),b)})]:[]));
}
function qrCanvas(text,scale=10){
  if(!window.qrcode)throw Error('QR code unavailable: internet connection required.');
  const q=qrcode(0,'M');q.addData(text);q.make();const n=q.getModuleCount(),c=el('canvas');
  c.width=c.height=(n+8)*scale;const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.fillStyle='#000';
  for(let r=0;r<n;r++)for(let k=0;k<n;k++)if(q.isDark(r,k))x.fillRect((k+4)*scale,(r+4)*scale,scale,scale);
  return c;
}
async function saveQR(id,overwrite){
  const blob=await new Promise(r=>qrCanvas(link(id)).toBlob(r,'image/png'));
  const name=stem(S.models[id].android)+'.png';
  await call(`/api/file?kind=qr&name=${encodeURIComponent(name)}&overwrite=${overwrite?1:0}`,null,blob);return name;
}
function detail(){
  const id=sel,m=S.models[id],box=$('detail'),info=el('p',{className:'dim'}),msg=el('p',{className:'dim',role:'status'});
  box.replaceChildren(el('h2',{textContent:num(id)+'. '+label(id)}));
  if(S.files.android[m.android]!==undefined){
    const v=el('model-viewer');v.setAttribute('camera-controls','');v.setAttribute('auto-rotate','');v.setAttribute('environment-image','neutral');
    v.setAttribute('alt',label(id));v.setAttribute('src','/files/Android/'+encodeURIComponent(m.android));info.textContent='Loading preview…';
    v.addEventListener('load',()=>{const d=v.getDimensions(),c=Math.max(d.x,d.y,d.z)*100;
      info.textContent='Largest dimension in AR: '+(c>=100?(c/100).toFixed(2)+' m':c.toFixed(1)+' cm');info.className=c>200||c<2?'warn':'dim'});
    v.addEventListener('error',()=>{info.textContent='This .glb file does not load.';info.className='bad'});box.append(v);
  }else info.textContent='.glb file missing.';
  box.append(info);
  let c;try{c=qrCanvas(link(id));c.id='qr'}catch(e){c=el('p',{className:'bad',textContent:e.message})}
  const btn=(t,f)=>{const b=el('button',{type:'button',textContent:t});b.onclick=async()=>{try{await f(b)}catch(e){msg.textContent=e.message}};return b};
  const qname=stem(m.android||'')+'.png';
  const save=btn('Save to QR-Code/',async()=>{
    if(S.qr.includes(qname)&&!confirm(`Replace QR-Code/${qname}?`))return;
    await saveQR(id,true);await load();msg.textContent=`QR-Code/${qname} saved.`});save.dataset.edit='';
  box.append(el('div',{className:'qrrow'},c,el('div',{className:'bar'},
    btn('Copy link',async()=>{await navigator.clipboard.writeText(link(id));msg.textContent='Link copied.'}),
    btn('Download QR',()=>{el('a',{href:c.toDataURL('image/png'),download:qname}).click()}),save)),
    el('a',{href:link(id),target:'_blank',rel:'noopener',textContent:'Open the published page'}),
    el('p',{className:'dim',textContent:`Android/${m.android} · IOS/${m.ios}`}));
  const e=btn('Edit…',()=>openForm(id)),d=btn('Delete…',()=>{$('deltitle').textContent=`Delete ${label(id)} (${id})?`;$('delfiles').checked=false;$('delerr').textContent='';$('del').showModal()});
  for(const b of[e,d,save]){b.dataset.edit='';b.disabled=locked()}
  box.append(el('div',{className:'bar'},e,d),msg);
}
/* ----- add / edit ----- */
function openForm(id,existing={}){
  editing=id;picked={};const m=id?S.models[id]:existing;
  $('form').reset();$('ferr').textContent='';$('dtitle').textContent=id?'Edit '+label(id):'Add a model';
  $('fnum').value=id?num(id):Math.max(0,...Object.keys(S.models).map(num))+1;$('fnum').disabled=!!id;$('fname').value=m.name||'';
  for(const p of['android','ios']){picked[p]={name:m[p]||''};showPick(p)}
  $('dlg').showModal();
}
const cleanName=f=>{const i=f.lastIndexOf('.');return (f.slice(0,i).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^A-Za-z0-9._-]+/g,'-').replace(/^[^A-Za-z0-9]+/,'')||'model')+f.slice(i).toLowerCase()};
function showPick(p){const k=picked[p];$('i'+p).textContent=k.file?`→ ${k.name} (${mb(k.file.size)})`+(k.file.size>2e7?': large file, slow to load on a phone':''):k.name?'Current file: '+k.name:''}
function pick(p,file){picked[p]={file,name:cleanName(file.name)};showPick(p)}
for(const p of['android','ios'])$('f'+p).onchange=e=>{if(e.target.files[0])pick(p,e.target.files[0])};
const drop=$('drop');
for(const t of['dragover','drop'])window.addEventListener(t,e=>e.preventDefault());
drop.ondragover=()=>drop.classList.add('over');drop.ondragleave=()=>drop.classList.remove('over');
drop.ondrop=e=>{drop.classList.remove('over');$('ferr').textContent='';for(const f of e.dataTransfer.files){
  if(/\.glb$/i.test(f.name))pick('android',f);else if(/\.usdz$/i.test(f.name))pick('ios',f);else $('ferr').textContent=f.name+': only .glb and .usdz files are accepted.'}};
$('form').onsubmit=async e=>{e.preventDefault();const ok=$('fok');ok.disabled=true;$('ferr').textContent='';
  try{
    const id='model'+Number($('fnum').value);
    if(!editing&&S.models[id])throw Error(id+' already exists: choose another number.');
    const over={};
    for(const p of['android','ios']){const k=picked[p];if(!k.name)throw Error(`The ${p==='ios'?'.usdz (iOS)':'.glb (Android)'} file is missing.`);
      if(k.file&&S.files[p][k.name]!==undefined){
        const others=Object.keys(S.models).filter(x=>x!==editing&&S.models[x][p]===k.name);
        if(!confirm(`${k.name} already exists`+(others.length?` and is used by ${others.join(', ')}`:'')+`. Replace it?`))return;over[p]=1}}
    ok.textContent='Copying…';
    for(const p of['android','ios']){const k=picked[p];if(k.file){await call(`/api/file?kind=${p}&name=${encodeURIComponent(k.name)}&overwrite=${over[p]||0}`,null,k.file);delete k.file;S.files[p][k.name]=0}}
    await call('/api/save',{id,new:!editing,name:$('fname').value,android:picked.android.name,ios:picked.ios.name});
    const isNew=!editing;sel=id;S=await call('/api/state');let note='';
    if(isNew&&!S.qr.includes(stem(S.models[id].android)+'.png'))try{await saveQR(id,false)}catch(x){note='Model added, but the QR code was not saved: '+x.message}
    $('dlg').close();await load();detail();if(note)banner(note);
  }catch(x){$('ferr').textContent=x.message}finally{ok.disabled=false;ok.textContent='Save'}};
$('delform').onsubmit=async e=>{e.preventDefault();try{await call('/api/delete',{id:sel,files:$('delfiles').checked});$('del').close();sel=null;
  $('detail').replaceChildren(el('p',{className:'dim',textContent:'Model deleted.'}));await load()}catch(x){$('delerr').textContent=x.message}};
/* ----- publish ----- */
$('pub').onclick=async()=>{await load();if(!G)return;$('puberr').textContent='';
  $('pubinfo').textContent=G.changes.length?`${count(G.changes.length,'file')} will be sent to the public site:`:`${count(G.ahead,'saved commit')} will be sent.`;
  const word={'??':'added   ',A:'added   ',M:'modified',D:'deleted '};
  $('publist').textContent=G.changes.map(l=>(word[l.slice(0,2).trim()]||l.slice(0,2))+'  '+l.slice(3)).join('\n');$('publist').hidden=!G.changes.length;
  $('msg').value='Update AR models';$('pubdlg').showModal()};
$('pubform').onsubmit=async e=>{e.preventDefault();const b=$('pubok');b.disabled=true;b.textContent='Sending…';$('puberr').textContent='';
  try{await call('/api/publish',{message:$('msg').value});$('pubdlg').close();await load();$('sync').textContent='Published: the site updates in 1 to 2 minutes'}
  catch(x){$('puberr').textContent=x.message}finally{b.disabled=false;b.textContent='Publish'}};
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
$('add').onclick=()=>openForm(null);$('refresh').onclick=()=>load(true);$('q').oninput=()=>S&&render();
load(true);
</script></body></html>
"""


def find_repo(arg):
    here = Path(__file__).resolve().parent
    for path in ([Path(arg).expanduser()] if arg else [Path.cwd(), here, here.parent, here / REPO_NAME]):
        if (path / "models.json").is_file() and (path / ".git").exists():
            return path.resolve()
    sys.exit("Repository not found. Give the path of your clone:\n"
             "  python3 ar_manager.py /path/to/AR-Structural-Biology")


def main():
    global REPO
    ap = argparse.ArgumentParser(description="Manage the AR-Structural-Biology models")
    ap.add_argument("repo", nargs="?", help="folder of the cloned repository")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if not shutil.which("git"):
        sys.exit("git was not found.")
    REPO = find_repo(args.repo)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError:                                     # port already in use
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    print("Repository: %s\nInterface : %s\nPress Ctrl+C to stop." % (REPO, url), flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
