"""Stories quotidiennes 1080×1920 (image). L'API n'accepte pas les autocollants (lien, sondage) :
la story renvoie donc vers le post du jour ou vers le lien de la bio."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from . import brand as B
from . import slides as S

W, H = 1080, 1920


def _frame():
    img = B.night_bg(W, H, 0.8, 0.2, 0.6).copy().convert("RGBA")
    d = ImageDraw.Draw(img)
    B.wordmark(d, 90, 270, 44, B.WHITE)     # sous la zone masquée par l'interface des stories
    return img, d


def teaser(post, cover_path: Path) -> Image.Image:
    """« Nouveau post » : la couverture du jour en carte inclinée façon objet."""
    img, d = _frame()
    B.chip(d, 90, 400, "Nouveau post", size=26)
    B.block(d, (90, 500), post.title, W - 180, 300, 76, 50, B.WHITE, 700, 1.05, -0.025)
    cov = Image.open(cover_path).convert("RGB")
    cw = 560
    cov = cov.resize((cw, int(cov.height * cw / cov.width)), Image.LANCZOS)
    mask = Image.new("L", cov.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *cov.size), 36, fill=255)
    card = Image.new("RGBA", cov.size, (0, 0, 0, 0))
    card.paste(cov, (0, 0), mask)
    card = card.rotate(-4, resample=Image.BICUBIC, expand=True)
    B.place_orb(img, W - 170, 1500, 220)
    img.alpha_composite(card, (int((W - card.width) / 2), 840))
    d = ImageDraw.Draw(img)
    f = B.font(32, 600)
    msg = "À découvrir sur notre profil"
    d.text(((W - f.getlength(msg)) / 2, H - 290), msg, font=f, fill=(190, 200, 218))
    return img.convert("RGB")


def offer() -> Image.Image:
    """Rappel de l'offre : la maquette gratuite."""
    return S.cta(None, None, size=(W, H), label="Lien dans la bio")


def render_story(post, kind: str, cover_path: Path | None, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    im = teaser(post, cover_path) if kind == "teaser" and cover_path and cover_path.exists() else offer()
    p = out_dir / "story.jpg"
    im.save(p, "JPEG", quality=93, subsampling=0)
    return p
