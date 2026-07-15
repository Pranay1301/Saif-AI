from __future__ import annotations

import argparse
import json
import mimetypes
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Blinded Voice Evaluation</title>
<style>
body{font-family:system-ui,sans-serif;max-width:820px;margin:2rem auto;padding:0 1rem;color:#17202a}
.sample{border:1px solid #ccd1d1;border-radius:10px;padding:1rem;margin:1rem 0}.row{display:flex;gap:1rem;flex-wrap:wrap}
button{padding:.6rem 1rem}label{display:block;margin:.5rem 0}.done{opacity:.55}small{color:#566573}
</style></head><body>
<h1>Blinded voice evaluation</h1>
<p>Use headphones. Rate naturalness, not whether you agree with the words. Only rate languages you understand.</p>
<label>Listener ID (nickname is fine) <input id="listener" required></label>
<label>Language to rate <select id="language"><option value="en">English</option><option value="ar">Arabic</option><option value="hi">Hindi</option></select></label>
<button onclick="loadSamples()">Load randomized samples</button><div id="samples"></div>
<script>
let all=[]; const shuffle=a=>a.sort(()=>Math.random()-.5);
async function loadSamples(){all=(await (await fetch('/manifest')).json()).samples;
 const lang=document.getElementById('language').value; const box=document.getElementById('samples'); box.innerHTML='';
 shuffle(all.filter(x=>x.language===lang)).forEach((s,i)=>{const clone=s.reference_audio?`<p><small>Reference voice for same-speaker judgment:</small><br><audio controls preload="none" src="/file/${s.reference_audio}"></audio></p>`:'';
 box.insertAdjacentHTML('beforeend',`<section class="sample" id="card-${s.sample_id}"><h3>Sample ${i+1}</h3><audio controls preload="none" src="/file/${s.audio_path}"></audio>${clone}
 <p>Naturalness MOS</p><div class="row">${[1,2,3,4,5].map(n=>`<label><input type="radio" name="mos-${s.sample_id}" value="${n}"> ${n}</label>`).join('')}</div>
 ${s.reference_audio?`<p>Same speaker as reference?</p><label><input type="radio" name="same-${s.sample_id}" value="true"> Yes</label><label><input type="radio" name="same-${s.sample_id}" value="false"> No</label>`:''}
 <label>Optional note <input id="note-${s.sample_id}"></label><button onclick="submitRating('${s.sample_id}')">Submit rating</button></section>`);});}
async function submitRating(id){const listener=document.getElementById('listener').value.trim(); if(!listener){alert('Enter a listener ID');return;}
 const mos=document.querySelector(`input[name="mos-${id}"]:checked`); if(!mos){alert('Choose a MOS score');return;}
 const same=document.querySelector(`input[name="same-${id}"]:checked`); const body={listener_id:listener,sample_id:id,mos:Number(mos.value),note:document.getElementById(`note-${id}`).value};
 if(same)body.same_speaker=same.value==='true'; const response=await fetch('/rating',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 if(response.ok){document.getElementById(`card-${id}`).classList.add('done');alert('Saved');}else alert(await response.text());}
</script></body></html>"""


class EvaluationHandler(BaseHTTPRequestHandler):
    root: Path
    manifest: dict
    samples_by_id: dict

    def _send(self, status: int, content: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:  # noqa: N802
        route = urlparse(self.path).path
        if route == "/":
            self._send(200, HTML.encode(), "text/html; charset=utf-8")
            return
        if route == "/manifest":
            public = {
                "samples": [
                    {key: value for key, value in sample.items() if key != "model"}
                    for sample in self.manifest["samples"]
                ]
            }
            self._send(200, json.dumps(public, ensure_ascii=False).encode(), "application/json")
            return
        if route.startswith("/file/"):
            relative = unquote(route[len("/file/") :])
            target = (self.root / relative).resolve()
            if self.root not in target.parents or not target.is_file():
                self._send(404, b"Not found", "text/plain")
                return
            self._send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or "application/octet-stream")
            return
        self._send(404, b"Not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/rating":
            self._send(404, b"Not found", "text/plain")
            return
        try:
            payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            sample = self.samples_by_id[payload["sample_id"]]
            mos = int(payload["mos"])
            if not payload.get("listener_id") or mos not in {1, 2, 3, 4, 5}:
                raise ValueError("listener_id and MOS 1-5 are required")
            rating = {
                **payload,
                "mos": mos,
                "audio_path": sample["audio_path"],
                "audio_sha256": sample["audio_sha256"],
                "model": sample["model"],
                "language": sample["language"],
                "case_id": sample["case_id"],
                "submitted_at": datetime.now(timezone.utc).isoformat(),
            }
            output = self.root / "results" / "human" / "ratings.jsonl"
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(rating, ensure_ascii=False, sort_keys=True) + "\n")
            self._send(201, b"Saved", "text/plain")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            self._send(400, str(error).encode(), "text/plain")


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the blinded human evaluation locally")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = json.loads((root / "human_eval" / "manifest.json").read_text(encoding="utf-8"))
    EvaluationHandler.root = root
    EvaluationHandler.manifest = manifest
    EvaluationHandler.samples_by_id = {item["sample_id"]: item for item in manifest["samples"]}
    server = ThreadingHTTPServer(("127.0.0.1", args.port), EvaluationHandler)
    print(f"Human evaluation: http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

