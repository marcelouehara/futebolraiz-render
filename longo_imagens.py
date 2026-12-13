"""Video longo do Futebol Raiz Filmes (16:9, ~10 min), 2x por semana (gera dom e qua, publica seg e qui 11h), disparado pelo n8n.
Copia adaptada do longo.py do dustlight-render (09/12/2026): estilo 2D de revista esportiva anos 80, aviso em portugues.

JOB (env, JSON = client_payload.job; o payload do dispatch aceita no maximo 10 chaves): {"id", "title", "youtube_description", "thumb_text", "hashtags": [], "chapters": [{"title", "first_scene"}],
                  "scenes": [{"narration", "image_prompt"}], "source_url", "source_title", "pagina",
                  "publicar_em": "2026-12-12T14:00:00Z"?, "teste": bool?}
Imagens: Cloudflare Workers AI (FLUX.2 Klein 4B, cota gratis de 10 mil neurons/dia: no maximo 50 imagens);
se uma imagem falhar no Cloudflare, cai na WaveSpeed (z-image turbo, US$ 0,005).
Voz: Fish Audio, voz do canal (652044da...) no modelo gratis s2.1-pro-free (os Shorts usam o s1 pago). Nao cai para o s1 pago (decisao do Marcelo): se o Fish
falhar, o job falha e avisa no Slack.
Upload: API do YouTube (canal Dustlight Films), agendado em publicar_em, marcado como conteudo sintetico, com capa.
Teste ("teste": true): nao sobe no YouTube; o mp4 fica como artefato do Actions.
Saida: out/longo.json (resultado), out/thumb.jpg, out/longo.mp4.
"""
import base64
import json
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

W, H, FPS, PAD = 1920, 1080, 30, 0.45
MAX_IMAGENS = 50
ESTILO = ("Vintage 1980s sports magazine illustration, clean inked outlines, flat muted colours, light halftone paper texture, "
          "natural human proportions and anatomy, realistic body poses, believable football action, simple uncluttered background, "
          "one single scene, full-bleed image filling the whole frame, no border, no frame, no panels, "
          "no text, no letters, no numbers, no logos, no crests")
AVISO = "Imagens meramente ilustrativas"
AVISO_DESC = ("Imagens meramente ilustrativas, geradas por IA; não são fotos reais. "
              "Narração baseada em fatos documentados.")
FONTE = os.environ.get("FONTES", "/usr/share/fonts/truetype/dejavu/")
AMARELO = (245, 185, 66, 255)

job = json.loads(os.environ["JOB"])
teste = bool(job.get("teste"))
os.makedirs("work", exist_ok=True)
os.makedirs("out", exist_ok=True)
resultado = {"id": job["id"], "title": job["title"], "teste": teste}


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                check=True, capture_output=True, text=True).stdout)


def fonte(nome, tam):
    return ImageFont.truetype(FONTE + nome, tam)


# ---------- roteiro: no maximo 50 cenas (junta as falas que sobrarem na ultima) ----------
cenas = job["scenes"]
if len(cenas) > MAX_IMAGENS:
    extra = cenas[MAX_IMAGENS - 1:]
    cenas = cenas[:MAX_IMAGENS - 1] + [{"narration": " ".join(c["narration"] for c in extra),
                                        "image_prompt": extra[-1]["image_prompt"]}]
capitulos = {max(0, int(c["first_scene"]) - 1): (k + 1, c["title"]) for k, c in enumerate(job.get("chapters") or [])}


# ---------- imagens ----------
def cloudflare(prompt, dest):
    url = (f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CLOUDFLARE_ACCOUNT_ID']}"
           "/ai/run/@cf/black-forest-labs/flux-2-klein-4b")
    out = subprocess.run(["curl", "-s", "--max-time", "120", "-X", "POST", url,
                          "-H", "Authorization: Bearer " + os.environ["CLOUDFLARE_API_TOKEN"],
                          "--form-string", "prompt=" + prompt, "-F", "width=1344", "-F", "height=768"],
                         capture_output=True, text=True).stdout
    j = json.loads(out)
    if not j.get("success"):
        raise RuntimeError(str(j.get("errors"))[:300])
    with open(dest, "wb") as f:
        f.write(base64.b64decode(j["result"]["image"]))


def wavespeed(prompt, dest):
    h = {"Authorization": "Bearer " + os.environ["WAVESPEED_API_KEY"], "Content-Type": "application/json"}
    body = json.dumps({"prompt": prompt, "size": "1344*768", "output_format": "jpeg"}).encode()
    req = urllib.request.Request("https://api.wavespeed.ai/api/v3/wavespeed-ai/z-image/turbo", body, h)
    pid = json.load(urllib.request.urlopen(req, timeout=60))["data"]["id"]
    for _ in range(60):
        time.sleep(3)
        req = urllib.request.Request(f"https://api.wavespeed.ai/api/v3/predictions/{pid}/result", headers=h)
        d = json.load(urllib.request.urlopen(req, timeout=60))["data"]
        if d["status"] == "completed":
            urllib.request.urlretrieve(d["outputs"][0], dest)
            return
        if d["status"] == "failed":
            raise RuntimeError("wavespeed: " + str(d.get("error"))[:200])
    raise RuntimeError("wavespeed: tempo esgotado")


reserva = 0
for i, c in enumerate(cenas):
    dest, prompt = f"work/{i:02d}.jpg", c["image_prompt"] + ". " + ESTILO
    for t in range(3):
        try:
            cloudflare(prompt, dest)
            break
        except Exception as e:  # noqa: BLE001
            print(f"cloudflare falhou cena {i} (tentativa {t + 1}): {e}", flush=True)
            time.sleep(5 + 5 * t)
    else:
        wavespeed(prompt, dest)
        reserva += 1
    print("imagem", i, flush=True)
resultado["imagens"] = len(cenas)
resultado["imagens_wavespeed"] = reserva


# ---------- voz (Fish, so o modelo gratis) ----------
def fish(texto, dest):
    body = json.dumps({"text": texto, "reference_id": "652044da707645c29bc048a60776b0fd", "format": "mp3"}).encode()
    for t in range(4):
        try:
            req = urllib.request.Request("https://api.fish.audio/v1/tts", body, {
                "Authorization": "Bearer " + os.environ["FISH_API_KEY"], "Content-Type": "application/json",
                "model": "s2.1-pro-free"})
            with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
                f.write(r.read())
            return
        except Exception as e:  # noqa: BLE001
            print(f"fish falhou (tentativa {t + 1}): {e}", flush=True)
            time.sleep(5 + 10 * t)
    raise SystemExit("Fish (s2.1-pro-free) falhou; nao troco para o s1 pago sem o Marcelo")


# ---------- camadas de texto ----------
def png_aviso():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = fonte("DejaVuSans.ttf", 22)
    larg = d.textlength(AVISO, font=f)
    d.text((W - 36 - larg + 1, H - 52 + 1), AVISO, font=f, fill=(0, 0, 0, 140))
    d.text((W - 36 - larg, H - 52), AVISO, font=f, fill=(255, 255, 255, 170))
    im.save("work/aviso.png")


def png_capitulo(n, titulo, dest):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 300, W, H - 100], fill=(0, 0, 0, 120))
    d.text((120, H - 275), f"CAPÍTULO {n}", font=fonte("DejaVuSerif.ttf", 34), fill=AMARELO)
    d.text((120, H - 225), titulo.upper(), font=fonte("DejaVuSerif-Bold.ttf", 72), fill=(255, 255, 255, 255))
    im.save(dest)


def thumb(img, texto, dest):
    """Capa: imagem da cena 1 + 2 a 5 palavras grandes a esquerda sobre um degrade escuro."""
    im = Image.open(img).convert("RGB")
    esc = max(1280 / im.width, 720 / im.height)
    im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    x0, y0 = (im.width - 1280) // 2, (im.height - 720) // 2
    im = im.crop((x0, y0, x0 + 1280, y0 + 720)).convert("RGBA")
    grad = Image.new("RGBA", (1280, 720))
    gd = ImageDraw.Draw(grad)
    for x in range(1280):
        gd.line([(x, 0), (x, 720)], fill=(0, 0, 0, int(200 * max(0, 1 - x / 820))))
    im = Image.alpha_composite(im, grad)
    d = ImageDraw.Draw(im)
    def quebra(f):
        linhas, atual = [], ""
        for p in texto.upper().split():  # linhas de ate 660 px
            prova = (atual + " " + p).strip()
            if d.textlength(prova, font=f) > 660 and atual:
                linhas.append(atual)
                atual = p
            else:
                atual = prova
        return linhas + [atual]
    tam = 104
    while True:
        f = fonte("DejaVuSans-Bold.ttf", tam)
        linhas = quebra(f)
        if (len(linhas) <= 3 and max(d.textlength(x, font=f) for x in linhas) <= 700) or tam <= 60:
            break
        tam -= 8
    y = (720 - len(linhas) * (f.size + 10)) // 2
    for k, l in enumerate(linhas):
        cor = AMARELO if k == len(linhas) - 1 else (255, 255, 255, 255)
        d.text((60, y), l, font=f, fill=cor, stroke_width=4, stroke_fill=(0, 0, 0, 255))
        y += f.size + 10
    im.convert("RGB").save(dest, quality=90)


# ---------- montagem ----------
png_aviso()
clips, t, marcas = [], 0.0, []
for i, c in enumerate(cenas):
    mp3, clip = f"work/{i:02d}.mp3", f"work/{i:02d}.mp4"
    fish(c["narration"], mp3)
    d = round(dur(mp3) + PAD, 2)
    fr = int(d * FPS)
    z = f"1+0.10*on/{fr}" if i % 2 == 0 else f"1.10-0.10*on/{fr}"
    ins = ["-i", f"work/{i:02d}.jpg", "-i", mp3, "-loop", "1", "-i", "work/aviso.png"]
    vf = (f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={fr}:s={W}x{H}:fps={FPS},"
          f"fade=t=in:st=0:d=0.4[b];[b][2:v]overlay=0:0:shortest=1")
    if i in capitulos and i > 0:
        n, titulo = capitulos[i]
        png_capitulo(n, titulo, f"work/cap{i}.png")
        ins += ["-loop", "1", "-i", f"work/cap{i}.png"]
        vf += (f"[b2];[3:v]format=rgba,fade=t=in:st=0.3:d=0.5:alpha=1,fade=t=out:st=3.8:d=0.6:alpha=1[c];"
               f"[b2][c]overlay=0:0:shortest=1")
    vf += ",format=yuv420p[v];[1:a]apad[a]"
    run("ffmpeg", "-y", *ins, "-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-t", str(d), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
        "-ac", "2", clip)
    if i in capitulos:
        m, s = divmod(int(t), 60)
        marcas.append(f"{m}:{s:02d} {capitulos[i][1]}")
    t += dur(clip)
    clips.append(clip)
    print("cena", i, round(t), flush=True)

with open("work/list.txt", "w") as f:
    f.writelines(f"file '{os.path.basename(c)}'\n" for c in clips)
run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "work/list.txt", "-c", "copy", "work/all.mp4")
run("ffmpeg", "-y", "-i", "work/all.mp4", "-f", "lavfi", "-i", "anoisesrc=color=brown:amplitude=0.8:sample_rate=44100",
    "-filter_complex", "[1:a]lowpass=f=320,highpass=f=40,volume=-24dB[n];[0:a][n]amix=inputs=2:duration=first:normalize=0[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "out/longo.mp4")
thumb("work/00.jpg", job.get("thumb_text") or job["title"], "out/thumb.jpg")
resultado["duracao"] = round(dur("out/longo.mp4"))
resultado["capitulos"] = marcas

tags = [h.replace("#", "").strip() for h in job.get("hashtags") or [] if h.strip()]
descricao = (job["youtube_description"] + "\n\n" + "\n".join(marcas) + "\n\n" + AVISO_DESC + "\n\nFontes: " + job.get("source_url", "") + "\n\n"
             + " ".join("#" + x.replace(" ", "") for x in tags[:5]))
resultado["descricao"] = descricao


# ---------- YouTube ----------
def token():
    d = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", d, timeout=60))["access_token"]


def upload():
    tk = token()
    pub = job.get("publicar_em")
    status = {"privacyStatus": "private", "publishAt": pub} if pub else {"privacyStatus": "public"}
    status.update({"selfDeclaredMadeForKids": False, "containsSyntheticMedia": True})
    meta = {"snippet": {"title": job["title"][:100], "description": descricao[:4900], "tags": tags,
                        "categoryId": "17", "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"}, "status": status}
    size = os.path.getsize("out/longo.mp4")
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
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
else:
    upload()
with open("out/longo.json", "w") as f:
    json.dump(resultado, f, ensure_ascii=False, indent=1)
print(json.dumps(resultado, ensure_ascii=False))
