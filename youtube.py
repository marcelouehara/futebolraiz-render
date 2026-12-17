"""Sobe o Short no YouTube pela API, agendado (pedido do Marcelo em 17/12/2026: horario exato, como no Dux Mundi).

O Buffer gratis so aceita 1 post de YouTube a cada 24 h corridas, e o horario escorregava todo dia.
O TikTok continua pelo Buffer. Quem chama e o n8n (repository_dispatch "youtube") depois que o video ficou pronto.

JOB (client_payload): id, video_url, title, description, tags, categoryId, lang, publicar_em (ISO UTC ou vazio = publica ja)
Saida: out/<id>.yt.json com video_id, url, publicar_em (ou erro).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

job = json.loads(os.environ["JOB"])
os.makedirs("out", exist_ok=True)
saida = f"out/{job['id']}.yt.json"


def token():
    d = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    return json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", d, timeout=60))["access_token"]


def main():
    video = urllib.request.urlopen(job["video_url"], timeout=300).read()
    pub = job.get("publicar_em") or None
    status = {"privacyStatus": "private", "publishAt": pub} if pub else {"privacyStatus": "public"}
    status.update({"selfDeclaredMadeForKids": False, "containsSyntheticMedia": False})  # 14/12/2026: sem rotulo de IA
    lang = job.get("lang") or "en"
    meta = {"snippet": {"title": job["title"][:100], "description": job["description"][:4900], "tags": job.get("tags") or [],
                        "categoryId": str(job.get("categoryId") or "27"), "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": status}
    tk = token()
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(meta).encode(), method="POST",
        headers={"Authorization": "Bearer " + tk, "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
    loc = urllib.request.urlopen(req, timeout=60).headers["Location"]
    put = urllib.request.Request(loc, data=video, method="PUT", headers={"Content-Type": "video/mp4", "Content-Length": str(len(video))})
    v = json.load(urllib.request.urlopen(put, timeout=900))
    return {"ok": True, "video_id": v["id"], "url": "https://youtu.be/" + v["id"], "publicar_em": pub}


try:
    res = main()
except urllib.error.HTTPError as e:
    res = {"ok": False, "erro": f"HTTP {e.code}: {e.read().decode()[:400]}"}
except Exception as e:
    res = {"ok": False, "erro": repr(e)[:400]}
json.dump(res, open(saida, "w"), ensure_ascii=False)
print(json.dumps(res, ensure_ascii=False))
