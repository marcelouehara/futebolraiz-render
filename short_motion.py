"""Short do Futebol Raiz em MOTION (30/12/2026, pedido do Marcelo): mesmo formato dos longos, sem gerar imagem uma a uma.
Usa o motor de cenas do Dux Mundi (repo publico duxmundi-render, baixado em ./motor) com MARCA=futebol:
revista esportiva anos 80, placar, linha do tempo, numero, citacao, foto REAL (Wikipedia/Commons, so licenca livre)
e jornal. Desenho de IA so quando falta foto, cartoon e sem rosto. Legenda palavra por palavra no topo.

JOB (env, JSON = client_payload): {"id", "title", "motion": true, "fonte" (url da Wikipedia), "scenes": [{"narration", "cena"}], "teste"?}
Saida: out/<id>.mp4 e out/<id>.json ({"id", "title", "duration", "tipos"}), igual ao render.py: o resto do fluxo nao muda.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ["MARCA"] = "futebol"
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MOTOR") or os.path.join(AQUI, "motor"))
import comum as cm  # noqa: E402
import geo_hf as g  # noqa: E402

job = json.loads(os.environ["JOB"])
for p in ("work", "out"):
    os.makedirs(p, exist_ok=True)
PROJ = os.path.abspath("work/short")
shutil.rmtree(PROJ, ignore_errors=True)
os.makedirs(f"{PROJ}/assets/audio", exist_ok=True)

cenas = job["scenes"][:12]
with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda ic: cm.fish(ic[1]["narration"], f"{PROJ}/assets/audio/f{ic[0]:02d}.mp3"), enumerate(cenas)))
duracoes = [round(cm.dur(f"{PROJ}/assets/audio/f{i:02d}.mp3"), 2) for i in range(len(cenas))]
total, _, tipos = g.montar_projeto(PROJ, cenas, duracoes, None, 1080, 1920, legenda=True)
res = {"id": job["id"], "title": job.get("title"), "tipos": {t: tipos.count(t) for t in sorted(set(tipos))}}
print("projeto ok", total, "s", res["tipos"], flush=True)
cm.run(*cm.HF, "render", PROJ, "-o", os.path.abspath("work/anim.mp4"), "--crf", "20", "--quiet", quiet=False)
final = f"out/{job['id']}.mp4"
# torcida de estadio baixinha no fundo (CC0, audio/CREDITOS.md), a mesma do longo
cm.mixar("work/anim.mp4", final, total, os.path.join(AQUI, "audio", "estadio_fundo.mp3"), vol=0.14)
res["duration"] = round(cm.dur(final), 2)
with open(f"out/{job['id']}.json", "w") as f:
    json.dump(res, f, ensure_ascii=False)
print(json.dumps(res, ensure_ascii=False))
