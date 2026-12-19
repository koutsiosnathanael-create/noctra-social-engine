"""Instagram API avec Instagram Login (graph.instagram.com) — aucune Page Facebook requise.

Permissions utilisées : instagram_business_basic, instagram_business_content_publish,
instagram_business_manage_insights. (instagram_business_manage_messages : seulement côté site, pour
répondre aux messages REÇUS — jamais d'envoi de prospection.)
"""
from __future__ import annotations

import os
import time

BASE = "https://graph.instagram.com"
PUBLISHED_STATUSES = ("FINISHED", "PUBLISHED")


def _v() -> str:
    v = os.environ.get("IG_API_VERSION", "").strip("/")
    return f"{BASE}/{v}" if v else BASE


class Instagram:
    def __init__(self, http, ig_user_id: str, token: str):
        self.h, self.ig, self.tok = http, ig_user_id, token

    def _p(self, **kw):
        kw["access_token"] = self.tok
        return kw

    # --- publication ---------------------------------------------------------------------------
    def _container(self, **params) -> str:
        r = self.h.request("POST", f"{_v()}/{self.ig}/media", params=self._p(**params))
        return r["id"]

    def _wait(self, cid: str, timeout=600):
        if self.h.dry_run:
            return
        end = time.time() + timeout
        while time.time() < end:
            st = self.h.request("GET", f"{_v()}/{cid}", mutate=False, params=self._p(fields="status_code,status"))
            code = st.get("status_code")
            if code in PUBLISHED_STATUSES:
                return
            if code in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Conteneur {cid} : {st.get('status')}")
            time.sleep(8)
        raise RuntimeError(f"Conteneur {cid} : délai de traitement dépassé")

    def _publish(self, cid: str) -> dict:
        self._wait(cid)
        r = self.h.request("POST", f"{_v()}/{self.ig}/media_publish", params=self._p(creation_id=cid))
        return {"id": r["id"], "container": cid}

    def publish(self, fmt: str, caption: str, image_urls: list[str], video_url: str | None = None,
                cover_url: str | None = None) -> dict:
        from ..studio import gate      # Studio V6 : aucun média sans approbation humaine
        gate.require([video_url] if fmt == "reel" else list(image_urls))
        if fmt == "reel":
            p = dict(media_type="REELS", video_url=video_url, caption=caption, share_to_feed="true")
            if cover_url:
                p["cover_url"] = cover_url
            return self._publish(self._container(**p))
        if fmt == "carousel" and len(image_urls) > 1:
            kids = [self._container(image_url=u, is_carousel_item="true") for u in image_urls[:10]]
            for k in kids:
                self._wait(k)
            return self._publish(self._container(media_type="CAROUSEL", children=",".join(kids), caption=caption))
        return self._publish(self._container(image_url=image_urls[0], caption=caption))

    def story(self, image_url: str | None = None, video_url: str | None = None) -> dict:
        """Story (comptes Business uniquement). L'API ne permet pas d'autocollant lien."""
        from ..studio import gate
        gate.require([video_url or image_url])
        p = dict(media_type="STORIES")
        p["video_url" if video_url else "image_url"] = video_url or image_url
        return self._publish(self._container(**p))

    def publishing_limit(self) -> dict:
        r = self.h.request("GET", f"{_v()}/{self.ig}/content_publishing_limit", mutate=False,
                           params=self._p(fields="quota_usage,config"))
        return (r.get("data") or [{}])[0]

    # --- compte & jeton ------------------------------------------------------------------------
    def me(self) -> dict:
        return self.h.request("GET", f"{_v()}/me", mutate=False,
                              params=self._p(fields="user_id,username,account_type,followers_count,media_count"))

    def refresh_token(self) -> dict:
        """Prolonge le jeton longue durée de 60 jours (jeton d'au moins 24 h, encore valide)."""
        return self.h.request("GET", f"{BASE}/refresh_access_token", mutate=False,
                              params={"grant_type": "ig_refresh_token", "access_token": self.tok})

    # --- statistiques ---------------------------------------------------------------------------
    MEDIA_METRICS = {
        "reel": ["views", "reach", "saved", "shares", "likes", "comments", "total_interactions", "ig_reels_avg_watch_time"],
        "carousel": ["views", "reach", "saved", "shares", "likes", "comments", "total_interactions", "profile_visits"],
        "single": ["views", "reach", "saved", "shares", "likes", "comments", "total_interactions", "profile_visits"],
        "story": ["views", "reach", "shares", "replies", "profile_visits", "navigation"],
    }

    def _insights(self, path: str, metrics: list[str], **extra) -> dict:
        """Demande toutes les métriques ; si l'API en refuse une, on réessaie une par une."""
        out = {}
        try:
            r = self.h.request("GET", path, mutate=False, params=self._p(metric=",".join(metrics), **extra))
            for m in r.get("data", []):
                out[m["name"]] = _value(m)
            return out
        except Exception:  # noqa: BLE001
            pass
        for m in metrics:
            try:
                r = self.h.request("GET", path, mutate=False, params=self._p(metric=m, **extra))
                for x in r.get("data", []):
                    out[x["name"]] = _value(x)
            except Exception:  # noqa: BLE001
                continue
        return out

    def metrics(self, media_id: str, fmt: str = "carousel") -> dict:
        kind = "carousel" if fmt == "demo" else fmt
        out = self._insights(f"{_v()}/{media_id}/insights", self.MEDIA_METRICS.get(kind, self.MEDIA_METRICS["carousel"]))
        try:
            r = self.h.request("GET", f"{_v()}/{media_id}", mutate=False, params=self._p(fields="permalink,timestamp"))
            out["permalink"], out["timestamp"] = r.get("permalink"), r.get("timestamp")
        except Exception:  # noqa: BLE001
            pass
        return out

    def account_insights(self) -> dict:
        out = self._insights(f"{_v()}/{self.ig}/insights",
                             ["profile_views", "website_clicks", "profile_links_taps", "reach", "follows_and_unfollows",
                              "views", "total_interactions"], period="day", metric_type="total_value")
        try:  # abonnés en ligne par heure (sert à choisir l'heure de publication)
            r = self.h.request("GET", f"{_v()}/{self.ig}/insights", mutate=False,
                               params=self._p(metric="online_followers", period="lifetime"))
            vals = (r.get("data") or [{}])[0].get("values") or [{}]
            out["online_followers"] = vals[-1].get("value") or {}
        except Exception:  # noqa: BLE001
            pass
        return out


def _value(m: dict):
    if "total_value" in m:
        return (m["total_value"] or {}).get("value", 0)
    vals = m.get("values") or [{}]
    return vals[-1].get("value", 0)
