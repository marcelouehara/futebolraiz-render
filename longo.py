"""Video longo do Futebol Raiz Filmes (16:9, ~10 min), 2x por semana (gera dom e qua, publica seg e qui 11h), disparado pelo n8n.
Desde 13/12/2026: 100% animado em HyperFrames (HTML -> MP4), sem imagem de IA (aprovado pelo Marcelo no Sarria 82).
A versao antiga com imagens do Cloudflare ficou em longo_imagens.py.

JOB (env, JSON = client_payload.job): {"id", "title", "youtube_description", "thumb_text", "thumb_sub"?, "thumb_placar"?,
  "hashtags": [], "cores": {time: cor}, "chapters": [{"title", "first_scene"}], "scenes": [{"narration", "cena": {"tipo", ...}}],
  "source_url", "source_title", "pagina", "publicar_em"?, "teste"?}
Voz: Fish Audio, voz do canal no modelo gratis s2.1-pro-free. Nao cai para o s1 pago (decisao do Marcelo).
Cenas: cenas_hf.py. Som: torcida de estadio CC0 de fundo + rugido nos gols (audio/CREDITOS.md).
Upload: API do YouTube, agendado em publicar_em, com capa (sem rotulo de IA desde 14/12/2026, pedido do Marcelo).
Teste ("teste": true): nao sobe no YouTube; o mp4 fica como artefato do Actions.
Saida: out/longo.json, out/thumb.jpg, out/longo.mp4.
"""
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cenas_hf as hf

import sys  # noqa: E402
sys.path.append(os.path.abspath("motor"))  # capa_ia.py vem do motor do Dux Mundi
import capa_ia  # noqa: E402

HF = ["npx", "-y", "hyperframes@0.10.41"]
MAX_CENAS = 56
AVISO_DESC = ("Animações com fotos de arquivo de licença livre (créditos na tela) e ilustrações. "
              "Narração baseada em fatos documentados.")  # 31/12/2026: o longo passou a ter foto real
AQUI = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("HYPERFRAMES_NO_TELEMETRY", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
os.environ.setdefault("HYPERFRAMES_NO_UPDATE_CHECK", "1")

job = json.loads(os.environ["JOB"])
teste = bool(job.get("teste"))
for p in ("work", "out"):
    os.makedirs(p, exist_ok=True)
PROJ = os.path.abspath("work/proj")
shutil.rmtree(PROJ, ignore_errors=True)
os.makedirs(f"{PROJ}/assets/audio", exist_ok=True)
resultado = {"id": job["id"], "title": job["title"], "teste": teste}


def run(*a, quiet=True):
    subprocess.run(a, check=True, **({"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL} if quiet else {}))


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                check=True, capture_output=True, text=True).stdout)


# ---------- roteiro ----------
cenas = job["scenes"][:MAX_CENAS]
capitulos = {max(0, int(c["first_scene"]) - 1): (k + 1, c["title"]) for k, c in enumerate(job.get("chapters") or [])}
capitulos = {k: v for k, v in capitulos.items() if k < len(cenas)}
cores = {hf.norm(k): hf.PALETA.get(hf.norm(v), hf.CINZA) for k, v in (job.get("cores") or {}).items()}


# ---------- voz (Fish, so o modelo gratis) ----------
def fish(texto, dest):
    body = json.dumps({"text": texto, "reference_id": "652044da707645c29bc048a60776b0fd", "format": "mp3"}).encode()
    for t in range(5):
        try:
            req = urllib.request.Request("https://api.fish.audio/v1/tts", body, {
                "Authorization": "Bearer " + os.environ["FISH_API_KEY"], "Content-Type": "application/json",
                "model": "s2.1-pro-free"})
            with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
                f.write(r.read())
            if dur(dest) > 0.5:
                return
        except Exception as e:  # noqa: BLE001
            print(f"fish falhou (tentativa {t + 1}): {e}", flush=True)
        time.sleep(5 + 10 * t)
    raise SystemExit("Fish (s2.1-pro-free) falhou; nao troco para o s1 pago sem o Marcelo")


with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda ic: fish(ic[1]["narration"], f"{PROJ}/assets/audio/f{ic[0]:02d}.mp3"), enumerate(cenas)))
duracoes = [round(dur(f"{PROJ}/assets/audio/f{i:02d}.mp3"), 2) for i in range(len(cenas))]
print("voz ok", round(sum(duracoes)), "s", flush=True)

# ---------- cenas animadas ----------
total, marcas, gols, tipos = hf.montar_projeto(PROJ, cenas, duracoes, capitulos, cores)
resultado["tipos"] = {t: tipos.count(t) for t in sorted(set(tipos))}
print("projeto ok", total, "s", resultado["tipos"], flush=True)
run(*HF, "render", PROJ, "-o", os.path.abspath("work/anim.mp4"), "--crf", "20", "--quiet", quiet=False)

# ---------- torcida de fundo + rugido nos gols ----------
ins = ["-i", "work/anim.mp4", "-stream_loop", "-1", "-i", f"{AQUI}/audio/estadio_fundo.mp3"]
fil = [f"[1:a]atrim=0:{total + 1},afade=t=in:d=3,volume=0.2[bed]"]
mix = "[0:a][bed]"
for k, g in enumerate(gols[:12]):
    ins += ["-i", f"{AQUI}/audio/estadio_gol.mp3"]
    ms = max(0, int((g - 0.3) * 1000))
    fil.append(f"[{k + 2}:a]adelay={ms}|{ms},volume=-6dB[g{k}]")
    mix += f"[g{k}]"
fil.append(f"{mix}amix=inputs={2 + len(gols[:12])}:duration=first:normalize=0,alimiter=limit=0.95[a]")
run("ffmpeg", "-y", *ins, "-filter_complex", ";".join(fil), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "out/longo.mp4")
resultado["duracao"] = round(dur("out/longo.mp4"))
resultado["capitulos"] = marcas
resultado["gols"] = len(gols)

# ---------- capa ----------
CAPA = os.path.abspath("work/capa")
os.makedirs(CAPA, exist_ok=True)
# capa com ilustracao do tema (kie); se a IA falhar, a capa antiga
if not capa_ia.gerar("futebolraiz", job, CAPA):
    open(f"{CAPA}/index.html", "w").write(hf.capa_html(job.get("thumb_text") or job["title"], job.get("thumb_sub") or "",
                                                       job.get("thumb_placar") if isinstance(job.get("thumb_placar"), dict) else None))
shutil.copy(f"{PROJ}/hyperframes.json", f"{CAPA}/hyperframes.json")
run(*HF, "snapshot", CAPA, "--at", "0.5", "--no-end", "-o", os.path.abspath("work/capa_snap"), quiet=False)
png = next(os.path.join(dp, f) for dp, _, fs in os.walk("work/capa_snap") for f in fs if f.endswith(".png"))
run("ffmpeg", "-y", "-i", png, "-vf", "scale=1280:720", "-q:v", "2", "out/thumb.jpg")

tags = [h.replace("#", "").strip() for h in job.get("hashtags") or [] if h.strip()]
CTA_EBOOK = "🎬 Quer criar vídeos com IA no automático? Guia completo + robô grátis: https://datadux.com.br/ebook/guia-ia-videos-automaticos"
descricao = (CTA_EBOOK + "\n\n" + job["youtube_description"] + "\n\n" + "\n".join(marcas) + "\n\n" + AVISO_DESC + "\n\nFontes: Wikipedia ("
             + job.get("source_title", "") + ") " + job.get("source_url", "") + "\n\n" + " ".join("#" + x.replace(" ", "") for x in tags[:5]))
resultado["descricao"] = descricao

# outros idiomas (31/12/2026, pedido do Marcelo): titulo/descricao em EN e ES pela API + faixas de audio para o Studio
trad = {}
if not teste and not os.environ.get("SEM_UPLOAD"):
    import traducao  # noqa: E402 (motor do Dux Mundi)
    trad, novas = traducao.tudo(job, "pt", ["en", "es"], PROJ, duracoes, total, marcas,
                                fundo=f"{AQUI}/audio/estadio_fundo.mp3", vol=0.2)
    for lg in novas:
        resultado[f"faixa_{lg}"] = True


# ---------- YouTube ----------
def token():
    d = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", d, timeout=60))["access_token"]


def upload():
    tk = token()
    pub = job.get("publicar_em")
    status = {"privacyStatus": "private", "publishAt": pub} if pub else {"privacyStatus": "public"}
    status.update({"selfDeclaredMadeForKids": False, "containsSyntheticMedia": False})  # 14/12/2026: Marcelo pediu para nao marcar como IA
    meta = {"snippet": {"title": job["title"][:100], "description": descricao[:4900], "tags": tags,
                        "categoryId": "17", "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"}, "status": status}
    partes = "snippet,status"
    if trad:
        meta["localizations"] = {k: {"title": v["title"][:100], "description": v["description"][:4900]} for k, v in trad.items()}
        partes += ",localizations"
    size = os.path.getsize("out/longo.mp4")
    req = urllib.request.Request(
        f"https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part={partes}",
        data=json.dumps(meta).encode(), method="POST",
        headers={"Authorization": "Bearer " + tk, "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    loc = urllib.request.urlopen(req, timeout=60).headers["Location"]
    with open("out/longo.mp4", "rb") as f:
        put = urllib.request.Request(loc, data=f.read(), method="PUT",
                                     headers={"Content-Type": "video/mp4", "Content-Length": str(size)})
        v = json.load(urllib.request.urlopen(put, timeout=1800))
    resultado.update({"video_id": v["id"], "url": "https://youtu.be/" + v["id"], "publicar_em": pub})
    try:
        data = open("out/thumb.jpg", "rb").read()
        req = urllib.request.Request(
            "https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=" + v["id"], data=data, method="POST",
            headers={"Authorization": "Bearer " + tk, "Content-Type": "image/jpeg", "Content-Length": str(len(data))})
        urllib.request.urlopen(req, timeout=120).read()
        resultado["capa"] = "ok"
    except urllib.error.HTTPError as e:
        resultado["capa"] = f"erro HTTP {e.code}: {e.read().decode()[:200]}"


if teste:
    resultado["url"] = "(teste: nao subiu no YouTube; mp4 nos artefatos do Actions)"
elif os.environ.get("SEM_UPLOAD"):
    resultado["url"] = "(local: sem upload)"
else:
    upload()
with open("out/longo.json", "w") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=1)
print(json.dumps(resultado, ensure_ascii=False))
