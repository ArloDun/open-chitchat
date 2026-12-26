#!/usr/bin/env python3
"""chat_window.py: talk to the chitchat in a window. Needs what chitchat.py needs.

Usage: python chat_window.py [my_personality.csv] [name]      opens a page in your browser; Ctrl+C in the Terminal ends it

The page is served by this program on your own computer only (127.0.0.1). Nothing is stored and nothing is sent out.
It works without pictures. If you want a face that follows the mood, put your own pictures into a folder faces/, named
neutral.jpg, happy.jpg, playful.jpg, curious.jpg, thinking.jpg, caring.jpg, serious.jpg and asleep.jpg. Without all eight, no face.
"""
import html, json, secrets, sys, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from chitchat import Chitchat

HERE = Path(__file__).resolve().parent
FACES = ("neutral", "happy", "playful", "curious", "thinking", "caring", "serious", "asleep")
KEY = secrets.token_urlsafe(12)         # only the page opened here knows it
PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__NAME__</title><style>
*{box-sizing:border-box}body{margin:0;background:#ece8e1;color:#23211f;font:17px/1.5 Georgia,serif;height:100vh;display:flex;justify-content:center}
main{display:flex;gap:28px;width:100%;max-width:1040px;padding:24px;height:100%}
#left{flex:0 0 min(420px,42vw)}#face{position:relative;width:100%;aspect-ratio:1;border-radius:14px;overflow:hidden;box-shadow:0 2px 14px #0003}
#face img{position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity .45s}#face img.on{opacity:1}#face.blink img{transition:none}
#mood{margin:12px 2px;color:#6b655d;font-size:15px}
#right{flex:1;min-width:0;min-height:0;display:flex;flex-direction:column}#talk{flex:1;overflow-y:auto;padding:4px 6px 12px}
.me,.bot,.no{max-width:85%;padding:9px 14px;border-radius:14px;margin:8px 0;width:fit-content;overflow-wrap:anywhere}.me{background:#23211f;color:#f5f2ec;margin-left:auto}.bot{background:#fff}.no{color:#6b655d;font-style:italic;padding-left:2px}
form{display:flex;gap:8px}input{flex:1;min-width:0;font:inherit;padding:11px 14px;border:1px solid #b9b2a7;border-radius:10px;background:#fff;color:inherit}button{font:inherit;padding:0 18px;border:0;border-radius:10px;background:#23211f;color:#fff;cursor:pointer}
@media(max-width:700px){main{flex-direction:column;gap:8px;padding:12px}#left{flex:none;align-self:center;width:min(52vw,300px)}#mood{margin:6px 2px;text-align:center}}
@media(prefers-reduced-motion:reduce){#face img{transition:none}}
</style></head><body><main><div id="left"><div id="face"></div><div id="mood" aria-live="polite"></div></div>
<div id="right"><div id="talk" aria-live="polite"></div><form><input aria-label="Say something" placeholder="Say something" autocomplete="off" autofocus><button>Send</button></form></div></main><script>
const names=__FACES__,key="__KEY__",box=document.getElementById("face"),talk=document.getElementById("talk"),img={};let now="neutral";
if(!names.length)document.getElementById("face").style.display="none",document.getElementById("left").style.flexBasis="170px";for(const n of names){const i=new Image();i.src=`/${key}/faces/${n}.jpg`;i.alt="";i.onerror=()=>i.remove();img[n]=i;box.append(i)}
function show(n){now=n;for(const k in img)img[k].classList.toggle("on",k===n);box.setAttribute("role","img");box.setAttribute("aria-label","face: "+n)}
function blink(){if(!["asleep","playful"].includes(now)&&!matchMedia("(prefers-reduced-motion:reduce)").matches&&img.asleep){box.classList.add("blink");img.asleep.classList.add("on");setTimeout(()=>{if(now!=="asleep")img.asleep.classList.remove("on");setTimeout(()=>box.classList.remove("blink"),30)},130)}setTimeout(blink,3000+Math.random()*4000)}
function line(c,t){const d=document.createElement("div");d.className=c;d.textContent=t;talk.append(d);talk.scrollTop=talk.scrollHeight}
show("neutral");setTimeout(blink,2500);
document.querySelector("form").onsubmit=async e=>{e.preventDefault();const f=document.querySelector("input"),t=f.value.trim();if(!t)return;f.value="";line("me",t);
try{const r=await(await fetch(`/${key}/say`,{method:"POST",body:JSON.stringify({text:t})})).json();show(r.face);line(r.answer?"bot":"no",r.answer||"Not small talk: this one goes to the knowledge.");document.getElementById("mood").textContent=`mood: ${r.mood}`+(names.length?`  ·  face: ${r.face}`:"")}catch{line("no","The program in the Terminal has stopped.")}};
</script></body></html>"""


def serve(chat, port=0):
    talk = chat.conversation()
    faces = FACES if all((HERE / "faces" / f"{n}.jpg").exists() for n in FACES) else ()

    class Page(BaseHTTPRequestHandler):
        def send(self, body, kind, code=200):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            picture = {f"/{KEY}/faces/{n}.jpg": HERE / "faces" / f"{n}.jpg" for n in FACES}.get(self.path)
            if self.path == f"/{KEY}/":
                self.send(PAGE.replace("__NAME__", html.escape(chat.name)).replace("__FACES__", json.dumps(faces)).replace("__KEY__", KEY).encode(), "text/html; charset=utf-8")
            elif picture and picture.exists():
                self.send(picture.read_bytes(), "image/jpeg")
            else:
                self.send(b"not here", "text/plain", 404)

        def do_POST(self):
            if self.path != f"/{KEY}/say":
                return self.send(b"not here", "text/plain", 404)
            text = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)))["text"]
            self.send(json.dumps(talk.say(str(text)[:2000])._asdict()).encode(), "application/json")

        def log_message(self, *a):
            pass

    return HTTPServer(("127.0.0.1", port), Page)


if __name__ == "__main__":
    print("Loading …")
    server = serve(Chitchat(*sys.argv[1:3]))
    address = f"http://127.0.0.1:{server.server_port}/{KEY}/"
    print(f"Ready: {address}\nCtrl+C here ends it.", flush=True)
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")
