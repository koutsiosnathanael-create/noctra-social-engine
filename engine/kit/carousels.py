"""Les 5 carrousels de lancement (1080×1350). Contenus repris mot pour mot des faits du site agencenoctra.com."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .. import brand as B
from . import art
from .film import Laptop, Phone

W, H, M = 1080, 1350, 90
FICTIF = "Concept · entreprise fictive"
BLUE_ACC = (54, 133, 255)
NAVY = (2, 12, 48)


class Slide:
    def __init__(self, kind: str, idx: int, total: int):
        self.kind = kind
        self.im = {"dark": art.deep_bg(W, H, 0.78, 0.18, 0.5), "blue": art.blue_bg(W, H), "light": art.light_bg(W, H)}[kind]
        if kind == "light":
            art.glow(self.im, (W * 0.5, -H * 0.2, W * 1.3, H * 0.5), color=(170, 205, 255), strength=110, blur=160)
        self.d = ImageDraw.Draw(self.im)
        self.fg = B.INK if kind == "light" else B.WHITE
        self.mut = B.SLATE if kind == "light" else ((215, 228, 255) if kind == "blue" else B.MUTED)
        self.acc = BLUE_ACC if kind != "blue" else NAVY
        self.idx, self.total = idx, total
        self._chrome()

    def _chrome(self):
        logo = art.flat_logo(40, B.INK if self.kind == "light" else B.WHITE, dot=(170, 205, 255) if self.kind == "blue" else None)
        self.im.alpha_composite(logo, (M, 70))
        if self.total > 1:
            f = B.font(24, 600)
            s = f"{self.idx:02d} / {self.total:02d}"
            B.draw_tracked(self.d, (W - M - B.tracked_len(f, s, .06), 80), s, f, self.mut, .06)
        f = B.font(24, 600)
        B.draw_tracked(self.d, (M, H - 92), "agencenoctra.com", f, self.mut, 0)
        if self.idx < self.total:
            lab = "Glissez"
            x = W - M - B.tracked_len(f, lab, 0) - 46
            B.draw_tracked(self.d, (x, H - 92), lab, f, self.mut, 0)
            B.arrow(self.d, W - M - 34, H - 78, 34, self.mut)

    # --- éléments -----------------------------------------------------------------------------------------
    def chip(self, x, y, label, filled=False):
        f = B.font(24, 700)
        tw = B.tracked_len(f, label.upper(), .1)
        w, h = tw + 74, 50
        if filled:
            self.d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=B.BLUE)
        else:
            col = (200, 210, 228) if self.kind == "light" else ((255, 255, 255) if self.kind == "blue" else (64, 80, 112))
            self.d.rounded_rectangle((x, y, x + w, y + h), h / 2, outline=col, width=2)
        self.d.ellipse((x + 22, y + h / 2 - 6, x + 34, y + h / 2 + 6), fill=B.WHITE if filled or self.kind == "blue" else B.BLUE)
        B.draw_tracked(self.d, (x + 48, y + h / 2 - 15), label.upper(), f, B.WHITE if filled else self.fg, .1)
        return w

    def title(self, text, y, size=92, accent=None, max_w=W - 2 * M, color=None, minimum=56, max_h=520):
        f, lines, _ = B.fit(B.french(text), max_w, max_h, size, minimum, 800, 1.04, -0.04)
        acc = {w.strip(".,!?:;'’").lower() for w in (accent or "").split()}
        lh = int(f.size * 1.04)
        for i, ln in enumerate(lines):
            x = M
            for word in ln.split(" "):
                c = self.acc if word.strip(".,!?:;'’").lower() in acc else (color or self.fg)
                B.draw_tracked(self.d, (x, y + i * lh), word, f, c, -0.04)
                x += B.tracked_len(f, word + " ", -0.04)
        return y + lh * len(lines)

    def text(self, text, y, size=38, color=None, max_w=W - 2 * M, weight=500, lh=1.42):
        f = B.font(size, weight)
        lines = B.wrap(B.french(text), f, max_w, 0)
        for i, ln in enumerate(lines):
            B.draw_tracked(self.d, (M, y + i * int(size * lh)), ln, f, color or self.mut, 0)
        return y + int(size * lh) * len(lines)

    def big_num(self, n, y):
        f = B.font(220, 800)
        B.draw_tracked(self.d, (M - 10, y), n, f, self.acc, -0.06)

    def card(self, box, dark=None):
        dark = (self.kind != "light") if dark is None else dark
        B.glass_card(self.im, box, 34, dark=dark)

    def bullet_rows(self, rows, y, gap=118, size=40, sub_size=30):
        yy = y
        for i, row in enumerate(rows):
            t, s = (row if isinstance(row, tuple) else (row, None))
            self.d.ellipse((M, yy + 10, M + 34, yy + 44), fill=B.BLUE)
            self.d.line((M + 9, yy + 27, M + 15, yy + 33, M + 26, yy + 21), fill=B.WHITE, width=4)
            B.draw_tracked(self.d, (M + 58, yy), B.french(t), B.font(size, 700), self.fg, -0.02)
            nxt = yy + size + 14
            if s:
                fs = B.font(sub_size, 500)
                for j, ln in enumerate(B.wrap(B.french(s), fs, W - 2 * M - 58, 0)):
                    B.draw_tracked(self.d, (M + 58, nxt + j * int(sub_size * 1.4)), ln, fs, self.mut, 0)
                nxt += int(sub_size * 1.4) * len(B.wrap(B.french(s), fs, W - 2 * M - 58, 0))
            yy = max(yy + gap, nxt + 50)
        return yy

    def pill(self, x, y, label, size=38):
        if self.kind == "blue":
            return B.pill(self.d, x, y, label, size=size, color=B.WHITE, text_color=B.BLUE)
        return B.pill(self.d, x, y, label, size=size)

    def paste_np(self, arr, x, y, scale=1.0):
        im = Image.fromarray(arr, "RGBA")
        if scale != 1.0:
            im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        self.im.alpha_composite(im, (int(x), int(y)))

    def save(self, p: Path):
        self.im.convert("RGB").save(p, "JPEG", quality=94, subsampling=0)
        return p


def _phone(cap, name, width, scroll=0.0):
    ph = Phone(str(cap / f"{name}-mob.png"), width)
    return ph.sprite(scroll)


def _laptop(cap, name, width, scroll=0.0, tilt=0.0):
    return Laptop(str(cap / f"{name}-desk.png"), width).sprite(scroll, tilt)


def _shadow_under(s: Slide, x, y, w, h):
    lay = Image.new("RGBA", s.im.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((x, y, x + w, y + h), 40, fill=(0, 6, 30, 110))
    from PIL import ImageFilter
    s.im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(30)))


def cta(kind, idx, total, title, accent, note=None):
    s = Slide(kind, idx, total)
    orb = B.orb(250)
    s.im.alpha_composite(orb, (W // 2 - orb.width // 2, 260 - orb.height // 2 + 40))
    y = s.title(title, 470, 88, accent)
    y = s.text("Maquette personnalisée, gratuite et sans engagement.", y + 30, 36)
    s.pill(M, y + 50, "Lien dans la bio", 40)
    if note:
        s.text(note, H - 190, 26)
    return s


# =========================================================================================================
def p2_maquette(cap: Path, out: Path) -> list[Path]:
    N = 6
    sl = []
    s = Slide("light", 1, N)
    s.chip(M, 210, "Maquette offerte", filled=True)
    s.title("Voyez votre futur site avant de payer.", 300, 104, "avant de payer.", max_w=W - 2 * M, max_h=460)
    ph = _phone(cap, "orvane", 330)
    _shadow_under(s, 560, 760, 380, 520)
    s.paste_np(_laptop(cap, "orvane", 640), 70, 820)
    s.paste_np(ph, 690, 700)
    sl.append(s)
    steps = [("01", "Vous décrivez votre activité.", "Un formulaire de deux minutes : votre métier, votre site actuel s’il existe, vos préférences."),
             ("02", "Nous concevons un premier concept.", "Un concept visuel initial de votre site, pensé pour votre activité et votre clientèle."),
             ("03", "Vous découvrez votre futur site.", "Vous voyez le résultat avant de vous engager. Aucune surprise."),
             ("04", "Vous décidez, librement.", "La demande est sans engagement : vous choisissez une offre, ou vous en restez là.")]
    for i, (n, t, b) in enumerate(steps, 2):
        s = Slide("light", i, N)
        if n == "03":
            s.big_num(n, 170)
            y = s.title(t, 450, 84, None, max_h=300, max_w=600)
            s.text(b, y + 30, 38, max_w=560)
            _shadow_under(s, 700, 420, 300, 700)
            s.paste_np(_phone(cap, "lys", 300, 0.0), 690, 340, 1.0)
        else:
            s.big_num(n, 330)
            y = s.title(t, 640, 88, None, max_h=300)
            s.text(b, y + 34, 40)
        sl.append(s)
    sl.append(cta("light", 6, N, "Demandez votre maquette offerte.", "maquette offerte.",
                  "Offre limitée à un premier concept visuel. Formulaire sur agencenoctra.com/maquette"))
    return [x.save(out / f"p2-maquette-{i:02d}.jpg") for i, x in enumerate(sl, 1)]


def p3_services(cap: Path, out: Path) -> list[Path]:
    N = 7
    sl = []
    s = Slide("blue", 1, N)
    s.chip(M, 210, "Nos services")
    s.title("Tout pour votre présence en ligne.", 300, 108, "présence", max_h=480)
    s.text("De la simple vitrine à la boutique en ligne, avec un accompagnement humain.", 820, 40, (225, 236, 255))
    for i, ic in enumerate(("screen", "windows", "shield")):
        g = art.icon(ic, 150)
        s.im.alpha_composite(g, (M - 20 + i * 170, 1000))
    sl.append(s)
    svc = [("Sites vitrines", "Présentez votre activité avec élégance et clarté.", "screen",
            ["Design professionnel et responsive", "Formulaire de contact", "SEO de base"]),
           ("Sites professionnels", "Un site complet, à la hauteur de votre entreprise.", "windows",
            ["Plusieurs pages, design personnalisé", "Animations raffinées", "Pensé pour convertir vos visiteurs"]),
           ("Refonte de sites existants", "Redonnez de l’éclat à un site qui ne vous ressemble plus.", "refresh",
            ["Design modernisé, à votre image", "Parfait sur smartphone", "Contenus clarifiés"]),
           ("Boutiques e-commerce", "Vendez en ligne avec une boutique belle et simple à gérer.", "price",
            ["Produits, paiements et livraison définis ensemble", "Sur devis, selon votre projet"]),
           ("Maintenance et évolution", "Un site à jour, sauvegardé et qui évolue avec vous.", "shield",
            ["Formules CARE dès 29 € HTVA / mois", "Facultatif, résiliable à tout moment"])]
    for i, (t, sub, ic, pts) in enumerate(svc, 2):
        s = Slide("blue", i, N)
        s.card((M, 190, M + 230, 420), dark=True)
        s.im.alpha_composite(art.icon(ic, 210), (M + 10, 200))
        f = B.font(30, 700)
        B.draw_tracked(s.d, (M + 270, 210), f"0{i - 1}", f, (225, 236, 255), .06)
        y = s.title(t, 480, 88, None, max_h=260)
        y = s.text(sub, y + 24, 40, (225, 236, 255))
        s.bullet_rows(pts, y + 60, 92, 36)
        sl.append(s)
    sl.append(cta("blue", 7, N, "Parlons de votre projet.", "projet.", "Devis gratuit et sans engagement."))
    return [x.save(out / f"p3-services-{i:02d}.jpg") for i, x in enumerate(sl, 1)]


def p6_tarifs(cap: Path, out: Path) -> list[Path]:
    N = 6
    sl = []
    s = Slide("dark", 1, N)
    s.chip(M, 210, "Tarifs")
    s.title("Des offres claires, dès 490 € HTVA.", 300, 112, "490 € HTVA.", max_h=520)
    s.text("Prix affichés, commande en ligne, paiement sécurisé.", 880, 40)
    for i, (n, p) in enumerate((("Essentiel", "490 €"), ("Business", "790 €"), ("Premium", "1 290 €"))):
        x = M + i * 305
        s.card((x, 1010, x + 285, 1180))
        B.draw_tracked(s.d, (x + 26, 1036), n.upper(), B.font(22, 700), B.MUTED, .1)
        B.draw_tracked(s.d, (x + 26, 1080), p, B.font(56, 800), B.WHITE, -0.04)
    sl.append(s)
    packs = [("ESSENTIEL", "490 €", "592,90 € TVAC", "Pour présenter votre activité avec élégance.",
              ["Site vitrine de 1 à 3 pages", "Design professionnel et responsive", "Formulaire de contact", "SEO de base"], False),
             ("BUSINESS", "790 €", "955,90 € TVAC", "Pour un site plus complet et plus vivant.",
              ["Jusqu’à 5 pages", "Design personnalisé", "Animations raffinées", "SEO de base", "Intégration WhatsApp si souhaitée"], True),
             ("PREMIUM", "1 290 €", "1 560,90 € TVAC", "Pour une présence haut de gamme.",
              ["Tout le pack Business", "Design sur mesure avec direction artistique", "Animations avancées",
               "SEO renforcé, adapté à votre marché", "Accompagnement renforcé au lancement"], False)]
    for i, (n, p, ttc, sub, pts, reco) in enumerate(packs, 2):
        s = Slide("dark", i, N)
        s.card((M - 20, 170, W - M + 20, H - 140))
        if reco:
            s.chip(W - M - 290, 200, "Recommandée", filled=True)
        B.draw_tracked(s.d, (M + 20, 210), n, B.font(30, 700), (120, 170, 255), .14)
        B.draw_tracked(s.d, (M + 18, 270), p, B.font(150, 800), B.WHITE, -0.05)
        fw = B.tracked_len(B.font(150, 800), p, -0.05)
        B.draw_tracked(s.d, (M + 34 + fw, 362), "HTVA", B.font(34, 700), B.MUTED, .04)
        B.draw_tracked(s.d, (M + 20, 450), "soit " + ttc, B.font(30, 500), B.MUTED, 0)
        s.d.line((M + 20, 520, W - M - 20, 520), fill=(40, 50, 72), width=2)
        B.draw_tracked(s.d, (M + 20, 552), B.french(sub), B.font(36, 600), B.WHITE, -0.01)
        old = B.M if hasattr(B, "M") else None
        for k, ptxt in enumerate(pts):
            yy = 650 + k * 82
            s.d.ellipse((M + 20, yy + 6, M + 50, yy + 36), fill=B.BLUE)
            s.d.line((M + 28, yy + 21, M + 33, yy + 27, M + 43, yy + 15), fill=B.WHITE, width=4)
            B.draw_tracked(s.d, (M + 72, yy), B.french(ptxt), B.font(34, 500), (226, 232, 244), 0)
        sl.append(s)
    s = Slide("dark", 5, N)
    s.chip(M, 190, "Maintenance facultative")
    y = s.title("Votre site, toujours à jour.", 270, 84, "toujours", max_h=220)
    care = [("CARE", "29 €", "Hébergement standard, certificat SSL, sauvegardes automatiques, mises à jour, surveillance."),
            ("CARE PRO", "59 €", "Tout CARE + assistance par e-mail et petites modifications de contenu (temps défini au contrat)."),
            ("CARE PREMIUM", "129 €", "Tout CARE PRO + assistance prioritaire, améliorations mensuelles, suivi et rapport mensuels.")]
    for k, (n, p, d) in enumerate(care):
        yy = y + 36 + k * 232
        s.card((M - 20, yy, W - M + 20, yy + 210))
        B.draw_tracked(s.d, (M + 10, yy + 28), n, B.font(26, 700), (120, 170, 255), .12)
        B.draw_tracked(s.d, (W - M - 260, yy + 18), p, B.font(54, 800), B.WHITE, -0.04)
        B.draw_tracked(s.d, (W - M - 260 + B.tracked_len(B.font(54, 800), p, -0.04) + 10, yy + 44), "HTVA/mois", B.font(22, 600), B.MUTED, 0)
        f = B.font(28, 500)
        for j, ln in enumerate(B.wrap(B.french(d), f, W - 2 * M - 40, 0)[:3]):
            B.draw_tracked(s.d, (M + 10, yy + 92 + j * 38), ln, f, (210, 218, 232), 0)
    s.text("Facultatif et résiliable à tout moment. Interventions définies au contrat.", H - 150, 24)
    sl.append(s)
    sl.append(cta("dark", 6, N, "Votre site dès 490 € HTVA.", "490 € HTVA.",
                  "Prix hors TVA. Domaine et hébergement non inclus. Boutique en ligne sur devis."))
    return [x.save(out / f"p6-tarifs-{i:02d}.jpg") for i, x in enumerate(sl, 1)]


def p7_restaurant(cap: Path, out: Path) -> list[Path]:
    N = 6
    sl = []
    s = Slide("blue", 1, N)
    s.chip(M, 210, FICTIF)
    s.title("Concept : le site d’un restaurant gastronomique.", 300, 92, "restaurant", max_h=420)
    _shadow_under(s, 150, 900, 800, 300)
    s.paste_np(_laptop(cap, "alba", 820), 130, 760)
    s.paste_np(_phone(cap, "alba", 230), 760, 820)
    sl.append(s)
    shots = [("L’ambiance, dès la première seconde.", "Une page d’accueil qui donne envie de réserver, avant même de lire le menu.", 0.0),
             ("Une carte toujours à jour.", "Plats, saisons et prix modifiables facilement : la carte suit le marché.", 0.66),
             ("Réserver en quelques secondes.", "Un bouton de réservation visible partout, sur ordinateur comme sur mobile.", 1.0)]
    for i, (t, b, sc) in enumerate(shots, 2):
        s = Slide("blue", i, N)
        y = s.title(t, 190, 80, None, max_h=260)
        s.text(b, y + 20, 36, (225, 236, 255))
        _shadow_under(s, 120, 900, 840, 260)
        s.paste_np(_laptop(cap, "alba", 960, sc), 60, 640)
        sl.append(s)
    s = Slide("blue", 5, N)
    y = s.title("Parfait sur smartphone.", 190, 88, "smartphone.", max_h=220)
    for k, sc in enumerate((0.0, 0.55, 1.0)):
        s.paste_np(_phone(cap, "alba", 270, sc), M - 10 + k * 315, 470 + (40 if k == 1 else 0))
    sl.append(s)
    sl.append(cta("blue", 6, N, "Et pour votre établissement ?", "établissement ?",
                  "Concept réalisé par NOCTRA pour une entreprise fictive, à titre de démonstration."))
    return [x.save(out / f"p7-concept-restaurant-{i:02d}.jpg") for i, x in enumerate(sl, 1)]


def p9_pourquoi(cap: Path, out: Path) -> list[Path]:
    N = 6
    sl = []
    s = Slide("light", 1, N)
    s.chip(M, 210, "Pourquoi NOCTRA")
    s.title("Une vision sans frontières. Une exigence sans compromis.", 300, 98, "exigence", max_h=560)
    dot = art.glass_dot(260)
    s.im.alpha_composite(dot, (W - M - 260, 960))
    s.text("Studio web indépendant, basé à Liège, actif dans le monde entier.", 1000, 34, max_w=640)
    sl.append(s)
    groups = [("Un interlocuteur dédié.", [("De l’idée à la mise en ligne", "Une seule personne de contact, à distance, où que vous soyez."),
                                          ("Échanges simples", "Par e-mail, paiement en ligne sécurisé, facture par e-mail.")]),
              ("Des prix clairs.", [("Tarifs affichés", "Offres de lancement dès 490 € HTVA."),
                                    ("Aucun abonnement obligatoire", "La maintenance CARE reste facultative.")]),
              ("Vous voyez avant de payer.", [("Maquette offerte", "Un premier concept visuel, sur demande."),
                                              ("Votre site vous appartient", "Après paiement intégral, selon le contrat.")])]
    for i, (t, rows) in enumerate(groups, 2):
        s = Slide("light", i, N)
        y = s.title(t, 300, 104, None, max_h=300)
        s.bullet_rows(rows, y + 110, 230, 46, 34)
        ic = {2: "mail", 3: "price", 4: "gift"}[i]
        g = art.icon(ic, 220).convert("RGBA")
        tint = Image.new("RGBA", g.size, (8, 102, 255, 0)); tint.putalpha(g.getchannel("A").point(lambda v: int(v * .16)))
        s.im.alpha_composite(tint, (W - M - 220, H - 330))
        sl.append(s)
    s = Slide("light", 5, N)
    y = s.title("Quatre étapes, un projet serein.", 200, 84, "serein.", max_h=220)
    steps = [("Écoute", "Votre activité, vos objectifs, votre budget."), ("Maquette", "Vous voyez le concept avant de valider."),
             ("Création", "Réalisation, suivi et corrections prévues au devis."), ("Mise en ligne", "Livraison, prise en main, accompagnement.")]
    for k, (a, b) in enumerate(steps):
        yy = y + 50 + k * 200
        s.card((M - 20, yy, W - M + 20, yy + 175), dark=False)
        B.draw_tracked(s.d, (M + 10, yy + 34), f"0{k + 1}", B.font(64, 800), B.BLUE, -0.04)
        B.draw_tracked(s.d, (M + 150, yy + 36), a, B.font(42, 700), B.INK, -0.02)
        B.draw_tracked(s.d, (M + 150, yy + 96), B.french(b), B.font(30, 500), B.SLATE, 0)
    sl.append(s)
    sl.append(cta("light", 6, N, "Commencez par votre maquette offerte.", "maquette offerte."))
    return [x.save(out / f"p9-pourquoi-noctra-{i:02d}.jpg") for i, x in enumerate(sl, 1)]


CAROUSELS = {"p2-maquette": p2_maquette, "p3-services": p3_services, "p6-tarifs": p6_tarifs,
             "p7-concept-restaurant": p7_restaurant, "p9-pourquoi-noctra": p9_pourquoi}


def render_all(cap: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    return {k: fn(cap, out) for k, fn in CAROUSELS.items()}
