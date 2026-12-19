"""Publication Instagram via l'API GraphQL de Buffer (offre gratuite).

- Endpoint GraphQL : https://api.buffer.com · envois de médias : https://uploads.buffer.com
- Authentification : clé API personnelle (Bearer), secret GitHub BUFFER_API_KEY.
  Portées nécessaires à la création de la clé : posts (écriture), assets:write, assets:read.
- Les médias sont d'abord importés chez Buffer depuis leur URL publique (GitHub Pages),
  puis attachés au post par identifiant.
- Offre gratuite : 3 chaînes, 10 publications programmées par chaîne, quota de requêtes limité :
  le moteur compte ses requêtes et s'arrête bien avant la limite.
- Seule la mutation createPost est autorisée : aucun like, abonnement, commentaire ni message.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta, timezone

API = "https://api.buffer.com"
UPLOADS = "https://uploads.buffer.com/uploads/url"
ALLOWED_MUTATIONS = {"createPost", "deletePost"}   # deletePost : uniquement via cancel_scheduled (arrêt d'urgence)


class BufferError(RuntimeError):
    pass


class Buffer:
    def __init__(self, http, api_key: str, organization_id: str | None = None, channel_id: str | None = None,
                 budget: dict | None = None):
        self.h, self.key = http, api_key
        self.org, self.channel = organization_id, channel_id
        self.budget = budget if budget is not None else {}

    # --- bas niveau -------------------------------------------------------------------------------
    def _count(self, n=1):
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        b = self.budget
        if b.get("month") != month:
            b.clear()
            b.update({"month": month, "requests": 0})
        if b["requests"] + n > b.get("monthly_cap", 2400):
            raise BufferError(f"Quota mensuel Buffer réservé atteint ({b['requests']} requêtes) : publication reportée.")
        b["requests"] += n

    def _headers(self):
        return {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}

    def gql(self, query: str, variables: dict | None = None, mutate: bool = False) -> dict:
        if mutate:
            name = query.split("{", 1)[1].split("(", 1)[0].strip()
            if name not in ALLOWED_MUTATIONS or (name == "deletePost" and not getattr(self, "_cancelling", False)):
                raise BufferError(f"Mutation interdite par le moteur : {name}")
        self._count()
        r = self.h.request("POST", API, mutate=mutate, headers=self._headers(),
                           data=json.dumps({"query": query, "variables": variables or {}}))
        if r.get("dry_run"):
            return {"dry_run": True, "id": r["id"]}
        if r.get("errors"):
            raise BufferError("; ".join(e.get("message", "?") for e in r["errors"])[:400])
        return r.get("data") or {}

    # --- découverte ------------------------------------------------------------------------------
    def discover(self) -> dict:
        """Retrouve l'organisation et la chaîne Instagram connectée (aucune donnée secrète)."""
        if self.org and self.channel:
            return {"organizationId": self.org, "channelId": self.channel}
        if self.org:
            orgs = [{"id": self.org}]
        else:
            d = self.gql("query { account { organizations { id name } } }")
            orgs = (d.get("account") or {}).get("organizations") or []
            if not orgs:
                raise BufferError("Aucune organisation Buffer trouvée pour cette clé.")
        seen = []
        for o in orgs:
            d = self.gql("query($o: OrganizationId!) { channels(input: {organizationId: $o}) "
                         "{ id name displayName service isQueuePaused } }", {"o": o["id"]})
            chans = d.get("channels") or []
            seen += [f"{c.get('service')}:{c.get('displayName') or c.get('name')}" for c in chans]
            ig = [c for c in chans if "instagram" in str(c.get("service", "")).lower()]
            if self.channel:
                ig = [c for c in chans if c.get("id") == self.channel] or ig
            if ig:
                self.org, self.channel, self.channel_info = o["id"], ig[0]["id"], ig[0]
                return {"organizationId": self.org, "channelId": self.channel}
        raise BufferError(f"Aucune chaîne Instagram connectée dans Buffer "
                          f"({len(orgs)} organisation(s), chaînes vues : {', '.join(seen) or 'aucune'}).")

    # --- médias ----------------------------------------------------------------------------------
    def upload(self, url: str, name: str) -> str:
        if self.h.dry_run:
            self.h.log.append({"method": "POST", "url": UPLOADS, "params": {"url": url, "name": name}, "dry_run": True})
            return f"DRYRUN-ASSET-{name}"
        self._throttle()
        for attempt in range(4):
            self._count()
            try:
                r = self.h.request("POST", UPLOADS, headers={**self._headers(), "Prefer": "wait=30"},
                                   data=json.dumps({"url": url, "metadata": {"name": name, "organizationId": self.org}}))
                break
            except RuntimeError as e:          # 429 : « limit of 30 uploads per minute … continue in N seconds »
                if "429" not in str(e) or attempt == 3:
                    raise
                m = re.search(r"in (\d+) seconds", str(e))
                time.sleep(int(m.group(1)) + 2 if m else 30)
        aid = r.get("id") or (r.get("asset") or {}).get("id")
        if not aid:
            raise BufferError(f"Import du média refusé : {str(r)[:200]}")
        if r.get("status") not in (None, "ready"):
            self._wait_ready(aid)
        return aid

    def _throttle(self, per_min: int = 24):
        """Offre gratuite : 30 imports par minute maximum. On reste à 24 pour garder de la marge."""
        now = time.time()
        q = [t for t in getattr(self, "_ups", []) if now - t < 60]
        if len(q) >= per_min:
            time.sleep(60 - (now - q[0]) + 1)
            now = time.time()
            q = [t for t in q if now - t < 60]
        q.append(now)
        self._ups = q

    def list_posts(self, statuses: tuple[str, ...] = ("scheduled", "sending", "sent", "error"), first: int = 50) -> list[dict]:
        """Publications récentes de la chaîne avec leur statut réel (contrôle anti-doublon avant relance)."""
        self.discover()
        st = ", ".join(s for s in statuses if s.isalpha() or s.replace("_", "").isalpha())
        d = self.gql("query($o: OrganizationId!, $c: [ChannelId!]) { posts(first: %d, input: {organizationId: $o, "
                     "filter: {channelIds: $c, status: [%s]}}) { edges { node { id text dueAt status externalLink } } } }"
                     % (int(first), st), {"o": self.org, "c": [self.channel]})
        return [e["node"] for e in ((d.get("posts") or {}).get("edges") or []) if e.get("node")]

    def list_scheduled(self) -> list[dict]:
        """Publications encore programmées sur la chaîne (pour reprendre un lancement interrompu sans doublon)."""
        self.discover()
        d = self.gql("query($o: OrganizationId!, $c: [ChannelId!]) { posts(first: 50, input: {organizationId: $o, "
                     "filter: {channelIds: $c, status: [scheduled]}}) { edges { node { id text dueAt status } } } }",
                     {"o": self.org, "c": [self.channel]})
        return [e["node"] for e in ((d.get("posts") or {}).get("edges") or []) if e.get("node")]

    def _wait_ready(self, aid: str, timeout=300):
        wait, end = 5, time.time() + timeout
        while time.time() < end:
            time.sleep(wait)
            d = self.gql("query($i: [AssetId!]!, $o: OrganizationId!) { assets(input: {ids: $i, organizationId: $o}) "
                         "{ id status } }", {"i": [aid], "o": self.org})
            st = ((d.get("assets") or [{}])[0] or {}).get("status")
            if st == "ready":
                return
            if st == "failed":
                raise BufferError(f"Traitement du média {aid} en échec chez Buffer.")
            wait = min(wait * 2, 60)
        raise BufferError(f"Média {aid} toujours en traitement après {timeout} s.")

    # --- publication -----------------------------------------------------------------------------
    CREATE = """mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id status dueAt } }
    ... on MutationError { message }
  }
}"""

    def _create(self, text: str, assets: list[dict], post_type: str, due_in: float = 2.0) -> dict:
        from engine.guard import PriceBlocked, commercial_amounts
        bad = commercial_amounts(text)
        if bad:   # directive permanente : aucun prix sur Instagram
            raise PriceBlocked(f"publication bloquée, prix détecté : {', '.join(bad)}")
        if post_type != "story" and getattr(self, "strict_captions", True):
            from engine.preflight import caption_problems
            probs = caption_problems(text)
            if probs:   # dernier verrou : hashtags, appel à l'action, maquette offerte, agencenoctra.com
                raise BufferError(f"publication bloquée par le contrôle qualité : {'; '.join(probs)}")
        due = (datetime.now(timezone.utc) + timedelta(minutes=due_in)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        inp = {"text": text, "channelId": self.channel, "schedulingType": "automatic", "mode": "customScheduled",
               "dueAt": due, "assets": assets, "needsApproval": False,
               "metadata": {"instagram": {"type": post_type, "shouldShareToFeed": True}}}
        d = self.gql(self.CREATE, {"input": inp}, mutate=True)
        if d.get("dry_run"):
            return {"id": d["id"], "dry_run": True, "type": post_type}
        res = d.get("createPost") or {}
        if res.get("message"):
            raise BufferError(res["message"][:300])
        post = res.get("post") or {}
        return {"id": post.get("id"), "status": post.get("status"), "dueAt": post.get("dueAt"), "type": post_type}

    def publish(self, fmt: str, caption: str, image_urls: list[str], video_url: str | None = None,
                cover_url: str | None = None, due_in: float = 2.0) -> dict:
        from ..studio import gate      # Studio V6 : aucun média sans approbation humaine (règle du 19/12/2026)
        gate.require([video_url] if fmt == "reel" else list(image_urls))
        self.discover()
        if fmt == "reel":
            aid = self.upload(video_url, "reel.mp4")
            return self._create(caption, [{"video": {"id": aid}}], "reel", due_in)
        ids = [self.upload(u, f"slide-{i + 1:02d}.jpg") for i, u in enumerate(image_urls[:10])]
        assets = [{"image": {"id": i}} for i in ids]
        if len(ids) > 1:          # carrousel : type « carousel », sinon « post » avec plusieurs images
            try:
                return self._create(caption, assets, "carousel", due_in)
            except BufferError as e:
                if "type" not in str(e).lower():
                    raise
        return self._create(caption, assets, "post", due_in)

    def story(self, image_url: str | None = None, video_url: str | None = None, due_in: float = 2.0) -> dict:
        from ..studio import gate
        gate.require([video_url or image_url])
        self.discover()
        aid = self.upload(video_url or image_url, "story.mp4" if video_url else "story.jpg")
        return self._create("", [{"video" if video_url else "image": {"id": aid}}], "story", due_in)

    def post_status(self, post_id: str) -> dict:
        """Statut réel d'un post Buffer (scheduled, sending, sent, error) + lien Instagram une fois publié."""
        d = self.gql('query($i: PostId!) { post(input: {id: $i}) { id status dueAt sentAt externalLink } }', {"i": post_id})
        return d.get("post") or {}

    def cancel_scheduled(self) -> list[str]:
        """Arrêt d'urgence : supprime de Buffer les publications encore programmées sur la chaîne Instagram.
        Ne touche jamais aux posts déjà publiés (status sent)."""
        self.discover()
        d = self.gql("query($o: OrganizationId!, $c: [ChannelId!]) { posts(first: 50, input: {organizationId: $o, "
                     "filter: {channelIds: $c, status: [scheduled, needs_approval, draft]}}) { edges { node { id status } } } }",
                     {"o": self.org, "c": [self.channel]})
        if d.get("dry_run"):
            return []
        ids = [e["node"]["id"] for e in ((d.get("posts") or {}).get("edges") or [])
               if (e.get("node") or {}).get("status") in ("scheduled", "needs_approval", "draft")]
        done = []
        self._cancelling = True
        try:
            done = self._delete(ids)
        finally:
            self._cancelling = False
        return done

    def cancel_one(self, post_id: str) -> bool:
        """Garde de publication : retire UN post bloqué, seulement s'il est encore « scheduled » (jamais un post publié)."""
        if (self.post_status(post_id) or {}).get("status") != "scheduled":
            return False
        self._cancelling = True
        try:
            return bool(self._delete([post_id]))
        finally:
            self._cancelling = False

    def _delete(self, ids: list[str]) -> list[str]:
        done = []
        for pid in ids:
            r = self.gql("mutation { deletePost(input: {id: \"%s\"}) { ... on DeletePostSuccess { id } ... on MutationError { message } } }" % pid,
                         mutate=True)
            if (r.get("deletePost") or {}).get("id"):
                done.append(pid)
        return done

    # --- statistiques ----------------------------------------------------------------------------
    MAP = {"reactions": "likes", "likes": "likes", "comments": "comments", "shares": "shares", "saves": "saved",
           "impressions": "views", "views": "views", "plays": "views", "reach": "reach",
           "profile_visits": "profile_visits", "profileVisits": "profile_visits", "follows": "follows",
           "averageTimeWatched": "avg_watch", "totalTimeWatched": "total_watch"}

    def metrics_many(self, post_ids: list[str]) -> dict:
        """Une seule requête pour jusqu'à 25 publications (alias GraphQL) : économise le quota."""
        out = {}
        for i in range(0, len(post_ids), 25):
            chunk = post_ids[i:i + 25]
            q = "query {\n" + "\n".join(
                f'  p{j}: post(input: {{id: "{pid}"}}) {{ id status metrics {{ type name value unit }} metricsUpdatedAt }}'
                for j, pid in enumerate(chunk)) + "\n}"
            try:
                d = self.gql(q)
            except BufferError:
                continue
            for j, pid in enumerate(chunk):
                p = d.get(f"p{j}") or {}
                m = {}
                for x in p.get("metrics") or []:
                    key = self.MAP.get(x.get("type")) or self.MAP.get(x.get("name")) or x.get("type")
                    if isinstance(x.get("value"), (int, float)) and key:
                        m[key] = x["value"]
                m["buffer_status"] = p.get("status")
                out[pid] = m
        return out
