import random
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml

from engine import generator
from engine.http import Http, SpendGuardError
import json
import os
import shutil
import tempfile

from engine import leads, optimizer, pause, qc, topic_factory, trends
from engine.http import ForbiddenActionError
from tests.fixtures_veille import fake_get
from engine.publishers.instagram import Instagram

ROOT = Path(__file__).resolve().parent.parent
CFG = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
W = {"formats": CFG["formats"], "themes": {}}


def test_spending_cap_is_zero():
    assert CFG["spending_cap_eur"] == 0


def test_no_ai_mention_no_fake_proof():
    banned = [r"\bIA\b", r"intelligence artificielle", r"\bAI\b", r"ChatGPT", r"témoignage", r"nos clients disent",
              r"\d+ ?% de", r"\d+ clients satisfaits", r"★"]
    for post in generator.all_candidates():
        caps = generator.captions(post, CFG)
        blob = post.text() + " ".join(caps.values())
        for b in banned:
            assert not re.search(b, blob, re.I), (post.key, b)


def test_one_year_without_duplicate():
    hist = {"published": []}
    rng = random.Random(1)
    d0 = date(2027, 1, 1)
    skipped = []
    for i in range(730):
        d = d0 + timedelta(days=i)
        try:
            p = generator.choose(hist, CFG, d, rng, W)
        except generator.StockExhausted:
            skipped.append(i)
            continue
        for h in hist["published"]:
            if (d - date.fromisoformat(h["date"])).days < CFG["anti_repetition"]["identical_repost_after_days"]:
                assert p.fingerprint() != h["fingerprint"]
            if (d - date.fromisoformat(h["date"])).days < CFG["anti_repetition"]["recycle_after_days"]:
                assert p.key.split("#")[0] != h["base_key"]
            if (d - date.fromisoformat(h["date"])).days < 14:
                assert generator._similarity(p.text(), h["text"]) <= CFG["anti_repetition"]["max_text_similarity"]
        last = hist["published"][-2:]
        if len(last) == 2:
            assert not all(h["format"] == p.format for h in last)
        same = [h for h in hist["published"] if h["base_key"] == p.key.split("#")[0]]
        if same:
            assert same[-1]["format"] != p.format
        hist["published"].append({"date": d.isoformat(), "key": p.key, "base_key": p.key.split("#")[0],
                                   "fingerprint": p.fingerprint(), "theme": p.theme, "sector": p.sector,
                                   "format": p.format, "text": p.text()})


    assert len(skipped) <= 15, skipped  # au plus ~2 % de jours sans publication sur 2 ans


def test_spend_guard_blocks_unknown_hosts():
    h = Http(dry_run=True, log=[])
    for url in ("https://api.openai.com/v1/x", "https://graph.facebook.com/v21.0/1/feed", "https://evil.example/x",
                "https://graph.instagram.com.evil.io/x", "https://api.linkedin.com/rest/posts"):
        with pytest.raises(SpendGuardError):
            h.request("POST", url)


def test_ads_endpoints_blocked():
    h = Http(dry_run=True, log=[])
    with pytest.raises(SpendGuardError):
        h.request("POST", "https://graph.instagram.com/act_123/campaigns")


def test_optimizer_values_mockups_over_likes():
    many_likes = {"metrics": {"likes": 40}, "leads": 0}
    one_lead = {"metrics": {"likes": 2}, "leads": 1}
    visits = {"metrics": {"profile_visits": 8}, "leads": 0}
    assert optimizer.score(one_lead) > optimizer.score(visits) > optimizer.score(many_likes)


def test_topic_factory_quality_gate():
    bad = {"title": "Le meilleur site garanti à 100 %", "format": "carousel",
           "slides": [["a", "Nos clients satisfaits adorent"]] * 3}
    assert topic_factory.quality_check(bad, [])
    good = {"title": "Coiffeurs : 3 réglages pour être contacté", "format": "carousel",
            "slides": [list(x) for x in topic_factory.TIPS["conversion"][:3]]}
    assert topic_factory.quality_check(good, []) == []
    assert topic_factory.quality_check({**good, "format": "demo", "body": "x"}, [])  # démo sans « fictive » refusée


def test_trends_skip_sensitive_news(tmp_path, monkeypatch):
    monkeypatch.setattr(trends, "OUT", tmp_path / "trends.json")
    d = trends.fetch({"watch": {"competitors": [{"name": "X", "feeds": ["https://agence-x.be/sitemap.xml"]}]}}, fake_get)
    words = [k for k, _ in d["keywords"]]
    assert "e40" not in " ".join(words) and "soldes" in words
    assert any(h["keyword"] == "soldes" for h in d["hooks"])
    assert d["competitor_keywords"]


def test_leads_feed_strips_personal_data(tmp_path, monkeypatch):
    monkeypatch.setattr(leads, "STORE", tmp_path / "leads.json")
    monkeypatch.setenv("LEADS_FEED_URL", "https://agencenoctra.com/api/marketing/feed")
    monkeypatch.setenv("LEADS_FEED_TOKEN", "x")
    feed = [{"at": "2027-01-05T10:00:00Z", "type": "maquette", "utm_source": "facebook",
             "utm_content": "sx-garage-devis-c", "email": "jean@test.be", "phone": "0470"}]
    store = leads.sync(get=lambda u, **kw: feed)
    assert "jean@test.be" not in json.dumps(store) and "0470" not in json.dumps(store)
    st = {"published": [{"platform": "facebook", "key": "sx-garage-devis#c", "date": "2027-01-05"}]}
    leads.attribute(st, store)
    assert st["published"][0]["leads"] == 1


def test_emergency_stop(monkeypatch, tmp_path):
    monkeypatch.setattr(pause, "FLAG", tmp_path / "PAUSE")
    monkeypatch.delenv("PUBLISHING_PAUSED", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert pause.is_paused() is None
    monkeypatch.setenv("PUBLISHING_PAUSED", "true")
    assert pause.is_paused()
    monkeypatch.delenv("PUBLISHING_PAUSED")
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")

    def fake(url, **kw):
        if url.endswith("/issues"):
            return [{"number": 1, "title": pause.ISSUE_TITLE}]
        return [{"body": "STOP", "author_association": "OWNER"}, {"body": "REPRENDRE", "author_association": "NONE"}]
    assert pause.is_paused(get=fake)  # un inconnu ne peut pas relancer


def test_visual_qc_detects_problems(tmp_path):
    from PIL import Image
    Image.new("RGB", (1080, 1350), (10, 10, 12)).save(tmp_path / "blank.jpg")
    assert any("vide" in p for p in qc.check_image(tmp_path / "blank.jpg"))
    from PIL import ImageDraw
    from engine import brand
    im = Image.new("RGB", (1080, 1350), (10, 10, 12))
    dd = ImageDraw.Draw(im)
    for y in range(0, 1350, 70):                                              # texte collé au bord gauche
        dd.text((-6, y), "Texte trop près du bord", font=brand.font(48, 700), fill=(245, 245, 242))
    im.save(tmp_path / "edge.jpg")
    assert any("bord" in p for p in qc.check_image(tmp_path / "edge.jpg"))
    assert qc.check_brand(CFG) == []


def test_state_checksum_and_backup(tmp_path, monkeypatch):
    from engine import main as m
    monkeypatch.setattr(m, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(m, "BACKUP", tmp_path / "state.backup.json")
    monkeypatch.setattr(m, "DATA", tmp_path)
    m.save_state({"published": [{"k": 1}], "runs": []})
    m.save_state({"published": [{"k": 1}, {"k": 2}], "runs": []})
    (tmp_path / "state.json").write_text('{"published": [', encoding="utf-8")   # corruption
    st = m.load_state()
    assert st["published"] == [{"k": 1}] and "restauré" in st["alerts"][-1]["msg"]


def test_rendered_post_passes_qc(tmp_path):
    from engine import brand, demo, slides
    brand.OVERFLOWS.clear()
    post = [c for c in generator.all_candidates() if c.slides][0]
    for img in slides.render_post(post, CFG, tmp_path / "a"):
        assert qc.check_image(img) == [], img
    p = topic_factory.demo_topic("garage", "garages", random.Random(2))
    dp = generator.Post(key=p["key"], theme="demo", sector="garage", format="demo", title=p["title"], body=p["body"], demo=p["demo"])
    for img in demo.render_demo(dp, CFG, tmp_path / "d"):
        assert qc.check_image(img) == [], img
    assert brand.OVERFLOWS == []


# ---------------------------------------------------------------- v3 : Instagram uniquement
def test_instagram_captions():
    for post in generator.all_candidates():
        c = generator.captions(post, CFG)
        assert set(c) == {"instagram"}
        cap = c["instagram"]
        assert len(cap) <= 2200 and "Lien dans la bio" in cap and "://" not in cap
        assert len(cap.split("\n")[0]) <= 125                       # accroche visible avant « plus »
        assert 1 <= len(re.findall(r"#\w+", cap)) <= 5
        assert "🔎" in cap
        assert qc.check_captions(c, post.format == "demo") == []


def test_forbidden_automations():
    h = Http(dry_run=True, log=[])
    for path in ("/123/messages", "/123/comments", "/123/likes", "/123/follow", "/123/replies"):
        with pytest.raises(ForbiddenActionError):
            h.request("POST", "https://graph.instagram.com" + path)


def test_instagram_publisher_flows(open_gate):
    log = []
    api = Instagram(Http(dry_run=True, log=log), "17841", "tok")
    assert api.publish("reel", "c", ["https://x.github.io/c.jpg"], "https://x.github.io/v.mp4", "https://x.github.io/c.jpg")["id"]
    assert api.publish("carousel", "c", [f"https://x.github.io/{i}.jpg" for i in range(4)])["id"]
    assert api.story(image_url="https://x.github.io/s.jpg")["id"]
    assert all(e["url"].startswith("https://graph.instagram.com") for e in log)
    assert any(e["params"].get("media_type") == "STORIES" for e in log)
    assert any(e["params"].get("media_type") == "REELS" for e in log)
    assert all(e["params"].get("access_token") in (None, "***") for e in log)


def test_insights_fallback_drops_unsupported_metrics():
    class FakeHttp:
        dry_run = False

        def request(self, m, url, mutate=True, params=None, **kw):
            if "," in params.get("metric", "") or params.get("metric") == "ig_reels_avg_watch_time":
                raise RuntimeError("metric not supported")
            if "insights" in url:
                return {"data": [{"name": params["metric"], "values": [{"value": 7}]}]}
            return {"permalink": "https://www.instagram.com/p/x"}
    m = Instagram(FakeHttp(), "1", "t").metrics("99", "reel")
    assert m["views"] == 7 and m["shares"] == 7 and "ig_reels_avg_watch_time" not in m


def test_token_refresh_stores_new_token(monkeypatch):
    from engine import ig_token
    monkeypatch.setenv("IG_ACCESS_TOKEN", "old")
    monkeypatch.delenv("GH_ADMIN_TOKEN", raising=False)
    monkeypatch.delenv("TOKEN_VAULT_URL", raising=False)

    class FakeHttp:
        dry_run = False

        def request(self, m, url, mutate=True, params=None, **kw):
            assert "refresh_access_token" in url and params["grant_type"] == "ig_refresh_token"
            return {"access_token": "new", "expires_in": 5184000}
    st = {}
    msg = ig_token.maybe_refresh(st, FakeHttp(), date(2027, 1, 10))
    assert "60 jours" in msg and st["token"]["refreshed_at"] == "2027-01-10" and st["token"]["warning"]
    assert "renouvelé" in ig_token.maybe_refresh(st, FakeHttp(), date(2027, 1, 12))   # pas avant 7 jours


def test_slot_choice_and_window():
    from engine import schedule
    st = {"published": [], "account": {"online_followers": {"8": 10, "12": 40, "18": 400}}}
    picks = [schedule.choose_slot(st, CFG, date(2027, 1, 1) + timedelta(days=i)) for i in range(50)]
    assert picks.count("18:40") > 30                      # le créneau où les abonnés sont en ligne domine
    assert schedule.current_slot(CFG, "19:20") == "18:40" and schedule.current_slot(CFG, "03:00") is None


def test_old_audio_generator_is_disabled(tmp_path):
    """19/12/2026 : l'ancienne nappe synthétique (souffle aux transitions) ne doit plus jamais produire de son."""
    from engine import reel
    with pytest.raises(RuntimeError):
        reel._audio(tmp_path / "x.wav", 5.0, [1.0])


# ---------------------------------------------------------------- Buffer (intermédiaire gratuit)
OK_CAPTION = ("Site internet professionnel pour votre entreprise : clair, rapide, premium.\n\n"
              "👉 Votre maquette offerte et sans engagement : lien en bio · agencenoctra.com\n\n"
              "#CreationSiteWeb #AgenceWeb #PMEBelgique")


def test_buffer_dry_run_flows(open_gate):
    from engine.publishers.buffer import Buffer
    log = []
    b = Buffer(Http(dry_run=True, log=log), "k", "ORG", "CH", {})
    assert b.publish("reel", OK_CAPTION, [], "https://x.github.io/v.mp4")["type"] == "reel"
    assert b.publish("carousel", OK_CAPTION, [f"https://x.github.io/{i}.jpg" for i in range(4)])["type"] == "carousel"
    assert b.publish("single", OK_CAPTION, ["https://x.github.io/1.jpg"])["type"] == "post"
    assert b.story(image_url="https://x.github.io/s.jpg")["type"] == "story"
    assert all(e["url"].startswith(("https://api.buffer.com", "https://uploads.buffer.com")) for e in log)


def test_buffer_blocks_other_mutations_and_respects_quota(open_gate):
    from engine.publishers.buffer import Buffer, BufferError
    b = Buffer(Http(dry_run=True, log=[]), "k", "ORG", "CH", {})
    with pytest.raises(BufferError):
        b.gql("mutation { deletePost(input: {id: \"1\"}) { __typename } }", mutate=True)
    from datetime import datetime, timezone
    full = {"month": datetime.now(timezone.utc).strftime("%Y-%m"), "requests": 2400, "monthly_cap": 2400}
    b2 = Buffer(Http(dry_run=True, log=[]), "k", "ORG", "CH", full)
    with pytest.raises(BufferError):
        b2.publish("single", OK_CAPTION, ["https://x.github.io/1.jpg"])


def test_buffer_real_payloads_and_metrics(open_gate):
    import json as _j
    from engine.publishers.buffer import Buffer
    calls = []

    class FakeHttp:
        dry_run = False
        log = []

        def request(self, method, url, mutate=True, headers=None, data=None, **kw):
            body = _j.loads(data)
            calls.append((url, body))
            if "uploads" in url:
                return {"id": "A" + str(len(calls)), "status": "ready"}
            q = body["query"]
            if "account" in q:
                return {"data": {"account": {"organizations": [{"id": "O1"}]}}}
            if "channels" in q:
                return {"data": {"channels": [{"id": "C9", "service": "instagram", "name": "noctra"}]}}
            if "createPost" in q:
                inp = body["variables"]["input"]
                assert inp["metadata"]["instagram"]["type"] in ("reel", "carousel", "post", "story")
                assert inp["schedulingType"] == "automatic" and inp["channelId"] == "C9"
                return {"data": {"createPost": {"post": {"id": "P1", "status": "scheduled"}}}}
            return {"data": {"p0": {"id": "P1", "status": "sent", "metrics": [
                {"type": "reactions", "value": 12}, {"type": "saves", "value": 3}, {"type": "shares", "value": 2}]}}}
    b = Buffer(FakeHttp(), "k", None, None, {})
    r = b.publish("carousel", OK_CAPTION, ["https://x.github.io/1.jpg", "https://x.github.io/2.jpg"])
    assert r["id"] == "P1" and b.channel == "C9"
    uploads = [c for c in calls if "uploads" in c[0]]
    assert len(uploads) == 2 and uploads[0][1]["metadata"]["organizationId"] == "O1"
    m = b.metrics_many(["P1"])["P1"]
    assert m["likes"] == 12 and m["saved"] == 3 and m["shares"] == 2


def test_buffer_emergency_stop_cancels_only_scheduled_posts():
    """L'arrêt d'urgence supprime les posts programmés, jamais les posts déjà publiés."""
    import json as _j
    from engine.publishers.buffer import Buffer
    calls = []

    class Fake:
        dry_run = False
        log = []

        def request(self, method, url, mutate=False, headers=None, data=None, **kw):
            q = _j.loads(data)["query"]
            calls.append(q)
            if "posts(" in q:
                return {"data": {"posts": {"edges": [{"node": {"id": "A", "status": "scheduled"}},
                                                      {"node": {"id": "B", "status": "sent"}}]}}}
            if "deletePost" in q:
                pid = q.split('id: "')[1].split('"')[0]
                return {"data": {"deletePost": {"id": pid}}}
            return {"data": {}}

    b = Buffer(Fake(), "k", "ORG", "CH", {})
    assert b.cancel_scheduled() == ["A"]
    assert sum("deletePost" in q for q in calls) == 1
    assert b._cancelling is False


def test_launch_price_guard_and_order():
    """Directive du 15/12/2026 : aucun prix sur Instagram, dans aucune langue ; la maquette gratuite reste permise."""
    from engine.kit import launch, content
    from engine.guard import commercial_amounts as c
    for bad in ("Essentiel 490 € HTVA", "CARE 29 € / mois", "Promo à 399 €", "€1,290", "Preis ab 490 EUR", "-20 % ce mois-ci",
                "Nos tarifs", "Starting at 990 USD", "Site à 59€/mois", "precio 300 dólares", "korting op uw website"):
        assert c(bad), bad
    for ok in ("Maquette gratuite, sans engagement.", "Free mockup, no commitment", "Ouvert dès 7 h", "Une fois par mois",
               "Demandez votre maquette offerte sur agencenoctra.com ou en message privé"):
        assert c(ok) == [], ok
    assert launch.price_check("Votre site dès 490 € HTVA.")
    assert content.PUBLISH_ORDER[0] == "p9-pourquoi-noctra" and content.PUBLISH_ORDER[-1] == "p1-presentation"
    assert len(content.PROFILE["bio"]) <= 150 and c(content.PROFILE["bio"]) == []


def test_buffer_refuses_any_price(monkeypatch):
    """Dernier verrou : même si un contenu passait les contrôles, Buffer ne recevrait jamais un prix."""
    import pytest
    from engine.publishers import buffer as bf
    from engine.guard import PriceBlocked
    b = bf.Buffer.__new__(bf.Buffer)
    b.channel = "C"
    b.gql = lambda *a, **k: (_ for _ in ()).throw(AssertionError("ne doit jamais être appelé"))
    with pytest.raises(PriceBlocked):
        b._create("Votre site dès 490 € HTVA", [], "post")


def test_launch_schedules_nine_posts_in_grid_order(tmp_path, monkeypatch):
    """Les 9 posts sont programmés à 45 min d'intervalle, du dernier de la grille au premier, et le moteur
    quotidien reste en attente tant que le lancement n'est pas terminé."""
    import json as _j
    from datetime import datetime, timezone
    from engine.kit import launch, content
    kit = tmp_path / "launch"; kit.mkdir()
    man = {"posts": [{"id": i, "titre": i, "format": "carousel", "caption": "x", "images": ["docs/a.jpg"]} for i in content.PUBLISH_ORDER],
           "stories": [{"id": "bulle-faq-01", "bulle": "faq", "image": "docs/s.jpg"}]}
    (kit / "manifest.json").write_text(_j.dumps(man))
    monkeypatch.setattr(launch, "KIT", kit)
    calls = []

    class Api:
        def list_scheduled(self):
            return []
        def publish(self, fmt, cap, imgs, vid=None, due_in=2):
            calls.append(due_in); return {"id": f"B{len(calls)}", "type": "carousel"}
        def post_status(self, pid):
            return {"status": "sent", "externalLink": "https://instagram.com/p/x", "sentAt": "2026-12-15T07:30:00"}
    st = {"published": []}
    now = datetime(2026, 12, 14, 23, 0, tzinfo=timezone.utc)      # 00:00 à Bruxelles
    plan = launch.schedule_posts(Api(), st, lambda r: r, now=now)
    assert [p for p, _ in plan] == content.PUBLISH_ORDER
    assert plan[0][1].strftime("%H:%M") == "07:30" and plan[-1][1].strftime("%H:%M") == "13:30"
    assert launch.in_progress(st)
    launch.refresh(Api(), st, log=lambda *a: None)
    assert launch.posts_done(st) and len(st["published"]) == 9
    assert launch.in_progress(st)            # les Stories restent à publier


def test_launch_resumes_without_duplicate(tmp_path, monkeypatch):
    """Un post déjà programmé dans Buffer (lancement interrompu) est repris, jamais reprogrammé."""
    import json as _j
    from datetime import datetime, timezone
    from engine.kit import launch, content
    kit = tmp_path / "launch"; kit.mkdir()
    man = {"posts": [{"id": i, "titre": i, "format": "carousel", "caption": f"Légende numéro {n} " + "x" * 80, "images": ["docs/a.jpg"]}
                     for n, i in enumerate(content.PUBLISH_ORDER)], "stories": []}
    (kit / "manifest.json").write_text(_j.dumps(man))
    monkeypatch.setattr(launch, "KIT", kit)
    created = []

    class Api:
        def list_scheduled(self):
            return [{"id": "OLD", "text": man["posts"][0]["caption"], "dueAt": "2026-12-15T06:30:00Z"}]
        def publish(self, fmt, cap, imgs, vid=None, due_in=2):
            created.append(cap); return {"id": f"N{len(created)}", "type": "post"}
    st = {}
    launch.schedule_posts(Api(), st, lambda r: r, now=datetime(2026, 12, 15, 0, 30, tzinfo=timezone.utc), log=lambda *a: None)
    assert st["launch"]["done"][content.PUBLISH_ORDER[0]]["buffer_id"] == "OLD"
    assert len(created) == 8 and man["posts"][0]["caption"] not in created


def test_buffer_upload_retries_after_rate_limit(monkeypatch):
    from engine.publishers import buffer as bf
    calls = []

    class H:
        dry_run = False; log = []
        def request(self, *a, **k):
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("POST https://uploads.buffer.com/uploads/url → 429 : limit of 30 uploads per minute. Uploads continue in 1 seconds.")
            return {"id": "A1", "status": "ready"}
    monkeypatch.setattr(bf.time, "sleep", lambda s: None)
    b = bf.Buffer(H(), "k", "ORG", "CH", {})
    assert b.upload("https://x/a.jpg", "a.jpg") == "A1" and len(calls) == 2


def test_watchdog_confirms_retries_without_duplicates():
    """Règle du 15/12/2026 : aucune publication réussie sans confirmation Instagram ; échec → relance sans doublon."""
    from datetime import datetime, timezone
    from engine import watchdog
    from engine.kit import launch
    man = launch.manifest()["posts"]
    a, b, c = man[0], man[1], man[2]
    now = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)
    past = "2026-12-15T13:00+00:00"
    st = {"launch": {"done": {
        a["id"]: {"buffer_id": "A", "status": "scheduled", "due": past},
        b["id"]: {"buffer_id": "B", "status": "scheduled", "due": past},
        c["id"]: {"buffer_id": "C", "status": "scheduled", "due": past}}}}

    class Api:
        def __init__(self):
            self.created, self.cancelled = [], []
            self.s = {"A": {"status": "sent", "externalLink": "https://www.instagram.com/reel/AAA/"},
                      "B": {"status": "error"}, "C": {"status": "scheduled"}}
        def post_status(self, i): return self.s.get(i, {})
        def list_scheduled(self): return []
        def cancel_one(self, i): self.cancelled.append(i); return True
        def publish(self, fmt, cap, imgs, video=None, due_in=0):
            self.created.append(cap[:20]); return {"id": f"N{len(self.created)}"}

    api = Api()
    page = lambda link: (200, f'<meta property="og:description" content="0 likes - x: &quot;{a["caption"][:80]}">')
    watchdog.run(api, st, lambda u: u, now=now, get=page, log=lambda *_: None)
    d = st["launch"]["done"]
    assert d[a["id"]]["confirmed"] == "instagram"
    assert d[b["id"]]["buffer_id"] == "N1" and d[b["id"]]["attempts"] == 2      # erreur → relancé une fois
    assert api.cancelled == ["C"] and d[c["id"]]["buffer_id"] == "N2"           # bloqué → retiré puis relancé
    # second passage : rien de neuf à créer (pas de doublon), les relances sont encore à venir
    watchdog.run(api, st, lambda u: u, now=now, get=page, log=lambda *_: None)
    assert len(api.created) == 2
    # une copie déjà dans la file Buffer est reprise au lieu d'en créer une autre
    d[b["id"]].update(status="scheduled", due=past)
    api.s["N1"] = {"status": "error"}
    api.list_scheduled = lambda: [{"id": "Q", "text": b["caption"], "dueAt": "x"}]
    watchdog.run(api, st, lambda u: u, now=now, get=page, log=lambda *_: None)
    assert d[b["id"]]["buffer_id"] == "Q" and len(api.created) == 2
    # une page sans la légende n'est jamais « visible »
    assert watchdog.public_check(lambda l: (200, "<html></html>"), "https://www.instagram.com/p/X/", "abc") == "inconnu"
    assert watchdog.public_check(lambda l: (404, ""), "https://www.instagram.com/p/X/", "abc") == "absent"


def test_preflight_rules_and_manifest_conform():
    """Contrôle automatique : légendes, hashtags, maquette offerte, agencenoctra.com, zéro prix, visuels."""
    import json
    from engine import preflight
    man = json.loads((ROOT / "docs" / "v5" / "manifest.json").read_text(encoding="utf-8"))["posts"]
    for p in man:                               # toutes les publications programmées sont conformes
        assert preflight.post_problems(p, man) == [], p["id"]
    assert preflight.caption_problems(OK_CAPTION) == []
    assert any("prix" in x for x in preflight.caption_problems(OK_CAPTION + " Site dès 490 €"))
    assert any("hashtags" in x for x in preflight.caption_problems(OK_CAPTION + " #a #b #c"))
    assert any("agencenoctra" in x for x in preflight.caption_problems(OK_CAPTION.replace("agencenoctra.com", "")))
    assert any("maquette" in x for x in preflight.caption_problems(OK_CAPTION.replace("maquette offerte", "démo")))
    dup = dict(man[1], id="copie")
    assert any("identique" in x for x in preflight.post_problems(dup, man))
    bad = dict(man[1], images=["docs/v5/posts/absent.jpg"])
    assert any("manquant" in x for x in preflight.post_problems(bad))


def test_relay_never_loops():
    """Relais de la garde : jamais plus d'un relais par 4 h, jamais deux gardes en parallèle, plafond 24 h."""
    from datetime import datetime, timedelta, timezone
    from engine import relay
    now = datetime(2026, 12, 15, 20, 0, tzinfo=timezone.utc)
    iso = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    me = {"id": 1, "status": "in_progress", "created_at": iso(now - timedelta(minutes=2))}
    act, wait = relay.handoff_decision([me], 1, now)          # échec rapide : il attend, il ne relance pas
    assert act == "wait" and wait > 3.9 * 3600
    me["created_at"] = iso(now - timedelta(hours=5, minutes=20))
    assert relay.handoff_decision([me], 1, now)[0] == "dispatch"
    other = {"id": 2, "status": "queued", "created_at": iso(now - timedelta(minutes=1))}
    assert relay.handoff_decision([me, other], 1, now)[0] == "skip"
    flood = [{"id": 10 + i, "status": "completed", "created_at": iso(now - timedelta(hours=2))} for i in range(9)]
    assert relay.handoff_decision([me] + flood, 1, now)[0] == "refuse"
    assert relay.is_duplicate([me, {"id": 0, "status": "in_progress", "created_at": iso(now - timedelta(hours=6))}], 1)
    assert not relay.is_duplicate([me, {"id": 3, "status": "completed", "created_at": iso(now - timedelta(hours=9))}], 1)
    # simulation sur 3 jours d'échecs immédiats en série : au plus 6 relais par jour
    t, n, runs = now, 0, []
    while t < now + timedelta(days=3):
        runs.append({"id": len(runs) + 100, "status": "in_progress", "created_at": iso(t)})
        act, wait = relay.handoff_decision(runs[-30:], runs[-1]["id"], t + timedelta(seconds=40))
        runs[-1]["status"] = "completed"
        t = t + timedelta(seconds=40 + (wait if act == "wait" else 0)) + timedelta(minutes=1)
        n += 1
    assert n <= 3 * 6 + 1


def test_secretscan_blocks_keys(tmp_path):
    """Dépôt public : aucune clé ne peut être enregistrée (motifs connus + valeur exacte des secrets)."""
    import subprocess
    from engine import secretscan
    f = tmp_path / "state.json"
    f.write_text('{"x": "ghp_' + "a" * 36 + '"}')
    assert secretscan.scan([f], env={})
    f.write_text('{"note": "clé-buffer-très-secrète-123"}')
    assert secretscan.scan([f], env={"BUFFER_API_KEY": "clé-buffer-très-secrète-123"}) == {str(f): ["BUFFER_API_KEY"]}
    f.write_text('{"ok": "rien"}')
    assert secretscan.scan([f], env={"BUFFER_API_KEY": "clé-buffer-très-secrète-123"}) == {}
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert secretscan.scan([ROOT / t for t in tracked], env={}) == {}


def test_watchdog_never_retries_without_real_status():
    """Avant toute relance : contrôle qualité + statut réel ; un post non conforme ou déjà parti n'est jamais relancé."""
    from datetime import datetime, timezone
    from engine import watchdog
    from engine.kit import launch
    man = launch.manifest()["posts"]
    now = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)
    past = "2026-12-15T13:00+00:00"

    class Api:
        def __init__(self, first, second, cancel=True):
            self.n, self.first, self.second, self.cancel, self.created = 0, first, second, cancel, []
        def post_status(self, i):
            self.n += 1
            return self.first if self.n == 1 else self.second
        def list_posts(self): return []
        def list_scheduled(self): return []
        def cancel_one(self, i): return self.cancel
        def publish(self, *a, **k): self.created.append(1); return {"id": "N"}
    quiet = dict(get=lambda l: None, log=lambda *_: None, now=now)
    # erreur annoncée puis « sent » au second contrôle → aucune relance
    st = {"launch": {"done": {man[1]["id"]: {"buffer_id": "B", "status": "scheduled", "due": past}}}, "audit_day": "x"}
    api = Api({"status": "error"}, {"status": "sent", "externalLink": "https://www.instagram.com/p/Z/"})
    watchdog.run(api, st, lambda u: u, **quiet)
    assert api.created == [] and st["launch"]["done"][man[1]["id"]]["status"] == "sent"
    # post bloqué qui part pendant qu'on veut le retirer → aucune relance
    st = {"launch": {"done": {man[1]["id"]: {"buffer_id": "B", "status": "scheduled", "due": past}}}, "audit_day": "x"}
    api = Api({"status": "scheduled"}, {"status": "scheduled"}, cancel=False)
    watchdog.run(api, st, lambda u: u, **quiet)
    assert api.created == []
    # page intégrable publique : confirmation effective
    cap = man[0]["caption"]
    get = lambda url: (200, f"<div class='Caption'>{cap[:120]}</div>") if url.endswith("/embed/captioned/") else (200, "")
    assert watchdog.public_check(get, "https://www.instagram.com/reel/X/", cap) == "visible"


def test_daily_report_lists_links_and_metrics(tmp_path, monkeypatch):
    from datetime import date
    from engine import main as m, report
    monkeypatch.setattr(report, "ROOT", tmp_path)            # aucun fichier ni commentaire d'issue pendant les tests
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    st = {"watchdog": {"date": "2026-12-15", "confirmed": [{"id": "v5-orvane-reel", "link": "https://www.instagram.com/reel/A/",
                                                          "how": "permalink"}], "pending": [], "failed": []},
          "published": [{"key": "launch-v5-orvane-reel", "title": "Orvane", "format": "reel", "date": "2026-12-15",
                         "metrics": {"views": 321, "likes": 12}}], "alerts": []}
    md = report.daily(m.load_cfg(), st, date(2026, 12, 15))
    assert "https://www.instagram.com/reel/A/" in md and "vues 321" in md and "1** confirmée" in md


# ---------------------------------------------------------------- Studio V6 : verrou de publication
@pytest.fixture
def open_gate(monkeypatch):
    """Les tests de transport (faux serveurs) court-circuitent le verrou ; le verrou a ses propres tests."""
    from engine.studio import gate
    monkeypatch.setattr(gate, "require", lambda urls: None)


def test_gate_blocks_unapproved_and_old_media():
    from engine.studio import gate
    old = "https://koutsiosnathanael-create.github.io/noctra-social-engine/v5/posts/v5-alba-reel.mp4"
    assert gate.check(old)[0] is False
    with pytest.raises(gate.PublicationBlocked):
        gate.require([old])
    with pytest.raises(gate.PublicationBlocked):
        gate.require(["https://exemple.com/autre.jpg"])


def test_buffer_publish_is_locked_without_approval():
    from engine.publishers.buffer import Buffer
    from engine.studio import gate
    b = Buffer(Http(dry_run=True), "cle", "org", "chan")
    with pytest.raises(gate.PublicationBlocked):
        b.publish("reel", "x", [], "https://koutsiosnathanael-create.github.io/noctra-social-engine/v5/posts/v5-alba-reel.mp4")


def test_music_library_complete_and_pending_human_validation():
    from engine.studio import audio
    lib = audio.library()["morceaux"]
    assert lib, "bibliothèque vide"
    for key, t in lib.items():
        audio.track(key)                                   # fiche complète, licence, pas de Content ID
        assert (Path(__file__).resolve().parents[1] / t["fichier"]).exists()
        if t["statut"] != "valide":
            assert audio.publishable(key)[0] is False      # jamais publiable sans écoute humaine


def test_studio_price_and_fake_review_detectors():
    from engine.studio.qc import PRICE, FAKE
    for bad in ["Dès 490 €", "1 290 euros", "Promo -20 %", "29 €/mois", "Nos tarifs", "★★★★★", "4,9/5", "Avis clients"]:
        assert PRICE.search(bad) or FAKE.search(bad), bad
    assert not PRICE.search("Votre maquette offerte, sans engagement.")


def test_queue_guard_removes_unapproved_scheduled_posts():
    from engine.studio import queue

    class FakeApi:
        def __init__(self): self.cancelled = []
        def list_scheduled(self): return [{"id": "old1", "text": "Ancien Reel", "dueAt": "2026-12-20T10:00"}, {"id": "ok1", "text": "V6"}]
        def cancel_one(self, pid): self.cancelled.append(pid); return True
    api = FakeApi()
    st = {"studio": {"programmes": {"verane": {"buffer_id": "ok1", "approuve": True}}}}
    assert queue.guard(api, st, log=lambda *a: None) == ["old1"] and api.cancelled == ["old1"]


# --- Studio V7 : publication quotidienne (Reel + Story), anti-doublon, répartition, suivi -------------------
class _FakeBuffer:
    def __init__(self, existing=None):
        self.posts = list(existing or [])
        self.created = []
        self.status = {}

    def list_posts(self):
        return self.posts

    def list_scheduled(self):
        return [p for p in self.posts if p.get("status") == "scheduled"]

    def publish(self, fmt, caption, imgs, video=None, cover=None, due_in=2):
        from engine.studio import gate
        gate.require([video])
        pid = f"p{len(self.created) + 1}"
        self.created.append(("reel", pid, caption))
        self.posts.append({"id": pid, "text": caption, "status": "scheduled"})
        return {"id": pid, "status": "scheduled"}

    def story(self, image_url=None, video_url=None, due_in=2):
        from engine.studio import gate
        gate.require([image_url])
        pid = f"s{len(self.created) + 1}"
        self.created.append(("story", pid, ""))
        return {"id": pid, "status": "scheduled"}

    def post_status(self, pid):
        return self.status.get(pid, {"status": "scheduled"})

    def cancel_one(self, pid):
        return True


def _studio_cfg():
    return {"studio_v6": {"publication_auto": True, "creneau": "12:20",
                          "repartition": {"demonstration": .5, "avant-apres": .2, "conseils": .2, "offre": .1}}}


def test_studio_daily_one_reel_and_story_per_day(monkeypatch):
    from datetime import datetime, timezone
    from engine import pause
    from engine.studio import daily
    monkeypatch.setattr(pause, "is_paused", lambda: None)
    st, api = {}, _FakeBuffer()
    noon = datetime(2026, 12, 20, 11, 30, tzinfo=timezone.utc)       # 12:30 à Bruxelles
    assert daily.run(api, st, _studio_cfg(), lambda r: r, now=noon, log=lambda *a: None)
    assert [c[0] for c in api.created] == ["reel", "story"]
    assert daily.run(api, st, _studio_cfg(), lambda r: r, now=noon, log=lambda *a: None) is None   # anti-doublon
    assert len(api.created) == 2
    early = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)
    assert daily.run(api, st, _studio_cfg(), lambda r: r, now=early, log=lambda *a: None) is None  # avant le créneau


def test_studio_daily_respects_switches(monkeypatch):
    from datetime import datetime, timezone
    from engine import pause
    from engine.studio import daily
    noon = datetime(2026, 12, 20, 11, 30, tzinfo=timezone.utc)
    cfg = _studio_cfg(); cfg["studio_v6"]["publication_auto"] = False
    monkeypatch.setattr(pause, "is_paused", lambda: None)
    assert daily.run(_FakeBuffer(), {}, cfg, lambda r: r, now=noon, log=lambda *a: None) is None
    monkeypatch.setattr(pause, "is_paused", lambda: "arrêt d'urgence")
    api = _FakeBuffer()
    assert daily.run(api, {}, _studio_cfg(), lambda r: r, now=noon, log=lambda *a: None) is None and not api.created


def test_studio_daily_reuses_existing_buffer_copy(monkeypatch):
    from datetime import datetime, timezone
    from engine import pause
    from engine.studio import daily, render
    monkeypatch.setattr(pause, "is_paused", lambda: None)
    st = {}
    fid = daily.choose(st, _studio_cfg())
    cap = render.catalog()[fid]["legende"].strip()
    api = _FakeBuffer(existing=[{"id": "deja", "text": cap, "status": "scheduled"}])
    daily.run(api, st, _studio_cfg(), lambda r: r, now=datetime(2026, 12, 20, 11, 30, tzinfo=timezone.utc), log=lambda *a: None)
    assert [c[0] for c in api.created] == ["story"] and st["studio"]["programmes"][fid]["buffer_id"] == "deja"


def test_studio_rotation_is_diverse_and_never_repeats():
    from engine.studio import daily, render
    films, st, seq = render.catalog(), {"studio": {"historique": []}}, []
    while True:
        fid = daily.choose(st, _studio_cfg(), films)
        if not fid:
            break
        seq.append(fid)
        st["studio"]["historique"].append({"film": fid, "format": films[fid]["format"], "famille": films[fid].get("famille")})
    assert sorted(seq) == sorted(daily.stock({}, films)) and len(set(seq)) == len(seq)
    fmts = [films[f]["format"] for f in seq]
    assert sum(a == b for a, b in zip(fmts, fmts[1:])) <= 1         # au plus une fois deux formats identiques d'affilée


def test_studio_unapproved_film_never_in_stock():
    from engine.studio import daily, gate
    assert not gate.check("studio/films/catalog.yaml")[0]                 # fichier non approuvé → jamais publiable
    assert all(gate.check(daily.video(f))[0] for f in daily.stock({}))


def test_studio_follow_retries_without_duplicate():
    from datetime import datetime, timezone
    from engine.studio import daily
    api = _FakeBuffer()
    st = {"studio": {"programmes": {"verane": {"buffer_id": "x1", "approuve": True, "type": "reel", "film": "verane",
                                                "jour": "2026-12-20", "due": "2026-12-20T11:23:00+00:00", "status": "scheduled", "attempts": 1}}}}
    api.status["x1"] = {"status": "error"}
    daily.follow(api, st, lambda r: r, now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc), log=lambda *a: None)
    rec = st["studio"]["programmes"]["verane"]
    assert rec["attempts"] == 2 and rec["buffer_id"] != "x1" and len(api.created) == 1
    api.status[rec["buffer_id"]] = {"status": "sent", "externalLink": "https://www.instagram.com/reel/abc/"}
    daily.follow(api, st, lambda r: r, now=datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc), log=lambda *a: None)
    assert rec["link"].endswith("/abc/") and any(p["key"] == "studio-verane" for p in st["published"])


# --- NOCTRA SOCIAL PROSPECTOR + flux Control Center ---------------------------------------------------------
def _osm(i, **tags):
    return {"type": "node", "id": i, "tags": tags}


def test_prospector_qualifies_without_sending_and_dedupes():
    from datetime import date
    from engine import prospector as P
    els = [_osm(1, name="Atelier Lune", shop="clothes", **{"contact:instagram": "https://instagram.com/atelier.lune"}),
           _osm(2, name="Chaîne X", shop="clothes", brand="X"),
           _osm(3, name="Boulangerie Récente", shop="bakery", website="https://recente.be"),
           _osm(4, name="Garage Vieux", shop="car_repair", website="http://vieux.be", email="info@vieux.be"),
           _osm(5, name="Salon Plateforme", shop="hairdresser", website="https://salonkee.be/salon/x", instagram="salonx")]

    class R:
        def __init__(self, url, html):
            self.url, self.text, self.status_code = url, html, 200

    pages = {"https://recente.be": R("https://recente.be/", '<meta name="viewport" content="width=device-width"><footer>© 2026</footer>'),
             "http://vieux.be": R("http://vieux.be/", "<table width=800><tr><td>© 2012</td></tr></table>")}
    aud = lambda u: P.audit_site(u, get=lambda x: pages[x])
    db = {"prospects": {}, "jours": {}}
    res = P.run(day=date(2026, 12, 20), fetcher=lambda z: els, auditor=aud, db=db, log=lambda *a: None)
    names = {db["prospects"][i]["nom"] for i in res["retenus"]}
    assert names == {"Atelier Lune", "Garage Vieux", "Salon Plateforme"}           # chaîne et site récent exclus
    vieux = next(p for p in db["prospects"].values() if p["nom"] == "Garage Vieux")
    assert any("HTTPS" in c for c in vieux["audit"]["constats"]) and any("2012" in c for c in vieux["audit"]["constats"])
    for p in db["prospects"].values():
        txt = p["dm_instagram"] + p["email"]["corps"]
        assert "sans engagement" in txt and "avant même de vous engager" in txt and "€" not in txt
        assert p["statut"].startswith("brouillon")
        assert not re.search(r"obsolète|mauvais|nul|dépassé|catastroph", txt, re.I)   # jamais de critique
    assert len(res["top3"]) == 3
    again = P.run(day=date(2026, 12, 21), fetcher=lambda z: els, auditor=aud, db=db, log=lambda *a: None)
    assert again["retenus"] == []                                                   # jamais deux fois la même entreprise


def test_prospector_never_contacts_anyone():
    import inspect
    from engine import prospector
    src = inspect.getsource(prospector)
    assert not re.search(r"send_message|smtp|sendmail|/messages|graph\.instagram|instagram\.com/api", src, re.I)


def test_crm_feed_encrypted_and_role_filtered(monkeypatch):
    import base64, os as _os
    from engine import crm
    monkeypatch.setenv("NOCTRA_CRM_KEY", base64.b64encode(_os.urandom(32)).decode())
    db = {"prospects": {"a": {"id": "a", "nom": "Atelier Lune", "statut_crm": "nouveau"}},
          "jours": {"2026-12-20": {"top3": [{"id": "a", "nom": "Atelier Lune", "score": 90}]}}}
    feed = crm.build({"alerts": [{"msg": "x"}]}, db, {"studio_v6": {"publication_auto": True}})
    blob = crm.encrypt(feed, crm.key())
    assert b"Atelier" not in blob and crm.decrypt(blob, crm.key())["top3"][0]["nom"] == "Atelier Lune"
    kev = crm.for_role(feed, "kevin")
    assert "alertes" not in kev and "systeme" not in kev and kev["prospects"] and kev["taches"]
    assert crm.for_role(feed, "inconnu") == {"genere_le": feed["genere_le"]}


def test_studio_empty_stock_falls_back_to_story_rerun(monkeypatch):
    from datetime import datetime, timezone
    from engine import pause
    from engine.studio import daily
    monkeypatch.setattr(pause, "is_paused", lambda: None)
    st, api = {}, _FakeBuffer()
    n = len(daily.stock({}))
    for d in range(1, n + 3):                                       # n jours de Reels, puis stock vide
        daily.run(api, st, _studio_cfg(), lambda r: r, now=datetime(2027, 1, d, 11, 30, tzinfo=timezone.utc), log=lambda *a: None)
    kinds = [c[0] for c in api.created]
    assert kinds.count("reel") == n and kinds.count("story") == n + 2  # 2 derniers jours : Story de rediffusion, aucun Reel
    j = st["studio"]["jours"]
    assert j[f"2027-01-{n + 1:02d}"]["story_rediffusion"] != j[f"2027-01-{n + 2:02d}"]["story_rediffusion"]
