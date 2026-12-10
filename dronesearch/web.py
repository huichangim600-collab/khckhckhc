"""표준 라이브러리만 쓰는 로컬 웹 화면. http://127.0.0.1:8765"""
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .models import CATEGORIES
from .search import search_all

PAGE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>드론 자료 검색</title>
<style>
 body{font-family:'Malgun Gothic',system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1d2430;background:#f6f7f9}
 h1{font-size:1.4rem;margin-bottom:.2rem} .sub{color:#667;margin-top:0}
 form{display:flex;gap:.5rem;margin:1rem 0} input{flex:1;padding:.6rem;font-size:1rem;border:1px solid #bbc;border-radius:6px}
 select,button{padding:.6rem;font-size:1rem;border-radius:6px;border:1px solid #bbc;background:#fff}
 button{background:#1f4e8c;color:#fff;border:none;cursor:pointer}
 .card{background:#fff;border:1px solid #e1e4ea;border-radius:8px;padding:.8rem 1rem;margin:.6rem 0}
 .card h3{margin:0 0 .3rem;font-size:1.05rem} .meta{font-size:.85rem;color:#667}
 .tag{display:inline-block;font-size:.75rem;padding:.1rem .45rem;border-radius:4px;margin-right:.4rem;color:#fff}
 .법령{background:#1f4e8c}.이론{background:#2e7d4f}.기출{background:#a65d00}
 .warn{background:#fff6e0;border:1px solid #f0d48a;padding:.5rem .8rem;border-radius:6px;font-size:.9rem}
 a{color:#1f4e8c;word-break:break-all}
 .info{background:#eef4fb;border:1px solid #c9dbf0;border-radius:8px;padding:.8rem 1rem;margin:.6rem 0}
 .info h3{margin:0 0 .4rem;font-size:1.05rem} .info ul{margin:.4rem 0;padding-left:1.2rem}
 .info .meta{margin-top:.3rem} .chip{display:inline-block;margin:.2rem .3rem 0 0;padding:.15rem .6rem;border:1px solid #9bb8dd;border-radius:999px;background:#fff;cursor:pointer;font-size:.85rem}
 .chip:hover{background:#dbe8f7}
 h2.sec{font-size:1.1rem;margin:1.6rem 0 .4rem;padding-bottom:.3rem;border-bottom:2px solid #1f4e8c;color:#1f4e8c}
 .summary{background:#fff;border:2px solid #1f4e8c;border-radius:10px;padding:1rem 1.2rem}
 .summary h3{margin:0 0 .4rem;font-size:1.15rem} .summary .count{margin-top:.5rem;font-weight:bold;color:#1d2430}
</style></head><body>
<h1>초경량비행장치 무인멀티콥터 자료 검색</h1>
<p class="sub">자격시험 이론 · 법령 · 시험(기출) 자료를 공공 출처와 법령 원문에서 찾습니다.</p>
<form id="f"><input id="q" placeholder="예: 비행승인, 야간비행, 4종 자격, 준수사항" autofocus>
<select id="cat"><option value="">전체</option>__OPTIONS__</select><button>검색</button></form>
<div id="out"></div>
<script>
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function card(r){return `<div class="card"><h3><span class="tag ${esc(r.category)}">${esc(r.category)}</span>${esc(r.title)}</h3>
 <div class="meta">출처: ${esc(r.source)}${r.url?` · <a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a>`:''}</div>
 <p>${esc(r.summary)}</p></div>`}
function info(t){return `<div class="info"><h3>■ ${esc(t.topic)}</h3><div>${esc(t.explanation)}</div>
 <ul>${(t.points||[]).map(p=>`<li>${esc(p)}</li>`).join('')}</ul>
 ${t.refs&&t.refs.length?`<div class="meta">근거: ${t.refs.map(esc).join(', ')}</div>`:''}
 ${t.check?`<div class="meta">확인 필요: ${esc(t.check)}</div>`:''}
 ${chips(t.related)}</div>`}
const chips=list=>list&&list.length?`<div class="meta">관련 검색어: ${list.map(r=>`<span class="chip" data-q="${esc(r)}">${esc(r)}</span>`).join('')}</div>`:'';
function summary(s){if(!s)return '';return `<div class="summary">${s.topic?`<h3>■ ${esc(s.topic)}</h3>`:''}<div>${esc(s.text)}</div>
 ${s.points.length?`<ul>${s.points.map(p=>`<li>${esc(p)}</li>`).join('')}</ul>`:''}
 ${s.refs.length?`<div class="meta">근거: ${s.refs.map(esc).join(', ')}</div>`:''}
 ${s.check?`<div class="meta">확인 필요: ${esc(s.check)}</div>`:''}
 <div class="count">${esc(s.count_text)}${s.top?` · 가장 관련 높은 자료: ${esc(s.top)}`:''}</div>${chips(s.related)}</div>`}
async function run(){
 const q=document.getElementById('q').value, cat=document.getElementById('cat').value, out=document.getElementById('out');
 out.textContent='검색 중…';
 const d=await (await fetch('/api/search?'+new URLSearchParams({q,cat}))).json();
 out.innerHTML=d.warnings.map(w=>`<p class="warn">${esc(w)}</p>`).join('')
  +`<h2 class="sec">① 검색 내용 요약 — '${esc(d.query)}'</h2>`+summary(d.summary)
  +`<h2 class="sec">② 검색 대상 (${d.results.length}건)</h2>`+(d.results.length?d.results.map(card).join(''):'<p>내장 목록에서 찾지 못했습니다.</p>')
  +'<h2 class="sec">③ 검색 대상 관련</h2>'+(d.related.length?d.related.map(info).join(''):'<p>더 이어지는 관련 주제가 없습니다. 요약의 관련 검색어로 검색해 보세요.</p>')
  +'<h3>더 찾아보기</h3>'+d.links.map(card).join('');}
document.getElementById('f').onsubmit=e=>{e.preventDefault();run();};
document.getElementById('out').onclick=e=>{const c=e.target.closest('.chip'); if(!c)return;
 document.getElementById('q').value=c.dataset.q; window.scrollTo(0,0); run();};
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            opts = "".join(f'<option value="{c}">{c}</option>' for c in CATEGORIES)
            return self._send(200, PAGE.replace("__OPTIONS__", opts), "text/html")
        if u.path == "/api/search":
            qs = parse_qs(u.query)
            cat = qs.get("cat", [""])[0] or None
            if cat not in (None, *CATEGORIES):
                cat = None
            out = search_all(qs.get("q", [""])[0], cat)
            body = json.dumps({**out,
                               "results": [r.to_dict() for r in out["results"]],
                               "links": [r.to_dict() for r in out["links"]]}, ensure_ascii=False)
            return self._send(200, body, "application/json")
        self._send(404, "not found", "text/plain")

    def log_message(self, *args):
        pass


def serve(port=8765, open_browser=True):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"드론 자료 검색 웹 화면: {url}  (끝내려면 Ctrl+C)")
    if open_browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n종료합니다.")
    finally:
        srv.server_close()
