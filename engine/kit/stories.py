"""Stories des 8 bulles à la une (1080×1920). Zones de sécurité Instagram : rien d'important au-dessus de
y = 250 ni sous y = 1600. Contenus issus des pages du site agencenoctra.com (14/12/2026)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .. import brand as B
from . import art
from .film import Laptop, Phone

W, H, M = 1080, 1920, 96
TOP, BOTTOM = 270, 1600
ACC = (54, 133, 255)


class Story:
    def __init__(self, kind="dark", bubble="", idx=1, total=1):
        self.kind = kind
        self.im = art.deep_bg(W, H, 0.75, 0.22, 0.52) if kind == "dark" else art.blue_bg(W, H)
        self.d = ImageDraw.Draw(self.im)
        self.fg, self.mut = B.WHITE, (B.MUTED if kind == "dark" else (220, 232, 255))
        self.acc = ACC if kind == "dark" else (2, 12, 48)
        logo = art.flat_logo(42, B.WHITE, dot=(170, 205, 255) if kind == "blue" else None)
        self.im.alpha_composite(logo, (M, TOP - 10))
        if bubble:
            f = B.font(24, 700)
            lab = bubble.upper()
            B.draw_tracked(self.d, (W - M - B.tracked_len(f, lab, .14), TOP + 2), lab, f, self.mut, .14)
        f = B.font(26, 600)
        B.draw_tracked(self.d, (M, BOTTOM - 10), "agencenoctra.com", f, self.mut, 0)
        if total > 1:
            for i in range(total):
                x = W - M - (total - i) * 34
                self.d.rounded_rectangle((x, BOTTOM, x + 22, BOTTOM + 8), 4, fill=B.WHITE if i + 1 == idx else (70, 84, 110))

    def title(self, text, y, size=96, accent=None, max_w=W - 2 * M, max_h=600):
        f, lines, _ = B.fit(B.french(text), max_w, max_h, size, 54, 800, 1.04, -0.04)
        acc = {w.strip(".,!?:;'’").lower() for w in (accent or "").split()}
        lh = int(f.size * 1.04)
        for i, ln in enumerate(lines):
            x = M
            for word in ln.split(" "):
                c = self.acc if word.strip(".,!?:;'’").lower() in acc else self.fg
                B.draw_tracked(self.d, (x, y + i * lh), word, f, c, -0.04)
                x += B.tracked_len(f, word + " ", -0.04)
        return y + lh * len(lines)

    def text(self, text, y, size=42, color=None, weight=500, max_w=W - 2 * M, lh=1.42):
        f = B.font(size, weight)
        lines = B.wrap(B.french(text), f, max_w, 0)
        for i, ln in enumerate(lines):
            B.draw_tracked(self.d, (M, y + i * int(size * lh)), ln, f, color or self.mut, 0)
        return y + int(size * lh) * len(lines)

    def kicker(self, label, y):
        f = B.font(26, 700)
        lab = label.upper()
        w = B.tracked_len(f, lab, .12) + 80
        self.d.rounded_rectangle((M, y, M + w, y + 56), 28, outline=(70, 90, 130) if self.kind == "dark" else (255, 255, 255), width=2)
        self.d.ellipse((M + 24, y + 22, M + 36, y + 34), fill=B.BLUE if self.kind == "dark" else B.WHITE)
        B.draw_tracked(self.d, (M + 52, y + 12), lab, f, self.fg, .12)
        return y + 56

    def rows(self, items, y, size=44, sub=32, gap=40):
        for it in items:
            t, s = it if isinstance(it, tuple) else (it, None)
            self.d.ellipse((M, y + 8, M + 40, y + 48), fill=B.BLUE if self.kind == "dark" else B.WHITE)
            self.d.line((M + 11, y + 28, M + 18, y + 35, M + 30, y + 22), fill=B.WHITE if self.kind == "dark" else B.BLUE, width=4)
            B.draw_tracked(self.d, (M + 66, y), B.french(t), B.font(size, 700), self.fg, -0.02)
            y += int(size * 1.25)
            if s:
                fs = B.font(sub, 500)
                for ln in B.wrap(B.french(s), fs, W - 2 * M - 66, 0):
                    B.draw_tracked(self.d, (M + 66, y), ln, fs, self.mut, 0)
                    y += int(sub * 1.38)
            y += gap
        return y

    def card(self, box):
        B.glass_card(self.im, box, 36, dark=True)

    def price(self, name, price, ttc, y, reco=False):
        self.card((M - 20, y, W - M + 20, y + 300))
        B.draw_tracked(self.d, (M + 16, y + 34), name, B.font(30, 700), (120, 170, 255), .14)
        if reco:
            f = B.font(22, 700)
            lab = "RECOMMANDÉE"
            w = B.tracked_len(f, lab, .1) + 44
            self.d.rounded_rectangle((W - M - w - 10, y + 28, W - M - 10, y + 76), 24, fill=B.BLUE)
            B.draw_tracked(self.d, (W - M - w + 12, y + 40), lab, f, B.WHITE, .1)
        B.draw_tracked(self.d, (M + 12, y + 90), price, B.font(132, 800), B.WHITE, -0.05)
        fw = B.tracked_len(B.font(132, 800), price, -0.05)
        B.draw_tracked(self.d, (M + 28 + fw, y + 168), "HTVA", B.font(32, 700), B.MUTED, .04)
        B.draw_tracked(self.d, (M + 16, y + 240), "soit " + ttc, B.font(30, 500), B.MUTED, 0)
        return y + 330

    def paste(self, arr_or_im, x, y):
        im = arr_or_im if isinstance(arr_or_im, Image.Image) else Image.fromarray(arr_or_im, "RGBA")
        sh = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x + 30, y + 50, x + im.width - 10, y + im.height + 10), 50, fill=(0, 4, 20, 140))
        self.im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(34)))
        self.im.alpha_composite(im, (int(x), int(y)))

    def cta(self, label="Lien dans la bio", y=1380):
        if self.kind == "blue":
            B.pill(self.d, M, y, label, size=42, color=B.WHITE, text_color=B.BLUE)
        else:
            B.pill(self.d, M, y, label, size=42)

    def save(self, p: Path):
        self.im.convert("RGB").save(p, "JPEG", quality=93, subsampling=0)
        return p


def _ph(cap, n, w, sc=0.0):
    return Phone(str(cap / f"{n}-mob.png"), w).sprite(sc)


def _lap(cap, n, w, sc=0.0):
    return Laptop(str(cap / f"{n}-desk.png"), w).sprite(sc)


# =========================================================================================================
def bubble_noctra(cap):
    N, out = 4, []
    s = Story("dark", "NOCTRA", 1, N)
    logo = art.logo_titanium(800)
    art.glow(s.im, (W * 0.55, 560, W * 0.95, 900), strength=110, blur=90)
    s.im.alpha_composite(logo, ((W - 800) // 2, 600))
    s.text("Votre vision. Notre innovation.", 900, 46, B.WHITE, 600)
    s.text("Création de sites web premium pour les entreprises ambitieuses.", 990, 40)
    out.append(s)
    s = Story("dark", "NOCTRA", 2, N)
    s.kicker("Qui sommes-nous", 600)
    y = s.title("Un studio web indépendant, à taille humaine.", 700, 96, "indépendant,")
    s.text("Basé à Liège, actif dans le monde entier. Nous créons des sites sur mesure pour des particuliers, des indépendants et des entreprises, entièrement à distance.", y + 40, 42)
    out.append(s)
    s = Story("dark", "NOCTRA", 3, N)
    s.kicker("Notre approche", 600)
    y = s.title("La créativité au service de votre activité.", 700, 96, "votre activité.")
    s.text("Chaque projet commence par une conversation. Nous cherchons ce qui rend votre activité unique, puis nous en faisons un site qui vous ressemble.", y + 40, 42)
    out.append(s)
    s = Story("dark", "NOCTRA", 4, N)
    y = s.title("Pourquoi travailler avec nous ?", 500, 92, "avec nous ?")
    s.rows([("Un interlocuteur dédié", "De l’idée à la mise en ligne."), ("Des prix clairs", "Offres affichées dès 490 € HTVA."),
            ("Une maquette offerte", "Vous voyez avant de vous engager."), ("Votre site vous appartient", "Après paiement intégral, selon le contrat.")],
           y + 70, 44, 32, 30)
    out.append(s)
    return out


def bubble_services(cap):
    N, out = 4, []
    s = Story("dark", "Services", 1, N)
    y = s.title("Tout pour votre présence en ligne.", 520, 104, "présence")
    s.rows(["Sites vitrines", "Sites professionnels", "Refonte de sites existants", "Boutiques e-commerce, sur devis",
            "Maintenance et évolution"], y + 80, 44, gap=26)
    out.append(s)
    s = Story("dark", "Services", 2, N)
    y = s.title("Sites vitrines et professionnels.", 400, 90, "professionnels.")
    y = s.text("Présentez votre activité avec élégance et clarté, ou offrez-vous un site complet, à la hauteur de votre entreprise.", y + 30, 40)
    s.paste(_lap(cap, "orvane", 900), 90, y + 70)
    out.append(s)
    s = Story("dark", "Services", 3, N)
    y = s.title("Refonte et boutique en ligne.", 600, 92, "Refonte")
    y = s.rows([("Refonte de sites existants", "Redonnez de l’éclat à un site qui ne vous ressemble plus."),
                ("Boutiques e-commerce", "Belles et simples à gérer. Produits, paiements et livraison définis ensemble, sur devis.")], y + 70)
    out.append(s)
    s = Story("dark", "Services", 4, N)
    y = s.title("Maintenance et évolution.", 640, 96, "évolution.")
    y = s.text("Un site à jour, sauvegardé et qui évolue avec vous. Formules CARE dès 29 € HTVA par mois, facultatives et résiliables à tout moment.", y + 30, 42)
    s.cta("Voir les tarifs", y + 80)
    out.append(s)
    return out


def bubble_concepts(cap):
    N, out = 5, []
    s = Story("dark", "Concepts", 1, N)
    y = s.title("Des concepts de sites, métier par métier.", 640, 96, "métier par métier.")
    s.text("Ces démonstrations sont réalisées par NOCTRA pour des entreprises fictives. Elles ne présentent pas de réalisations clients.", y + 40, 38)
    out.append(s)
    for i, (n, t, sub) in enumerate((("alba", "Restaurant", "Maison Alba — table de saison"), ("lys", "Institut de beauté", "Studio Lys — soins et rituels"),
                                     ("orvane", "Bâtiment", "Orvane — rénovation intérieure")), 2):
        s = Story("dark", "Concepts", i, N)
        s.kicker("Concept · entreprise fictive", 380)
        y = s.title(t, 470, 100)
        s.text(sub, y + 10, 38)
        s.paste(_ph(cap, n, 380, 0.0), 120, 760)
        s.paste(_ph(cap, n, 320, 0.45), 580, 860)
        out.append(s)
    s = Story("dark", "Concepts", 5, N)
    s.kicker("Concept · entreprise fictive", 380)
    y = s.title("Indépendant · Avant / après", 470, 84)
    s.paste(_ph(cap, "hugo", 330, 0.0), 110, 760)
    av = Phone(str(cap / "lys-avant-mob.png"), 250).sprite(0.0)
    ap = _ph(cap, "lys", 250, 0.0)
    s.paste(av, 520, 780)
    s.paste(ap, 760, 860)
    f = B.font(24, 700)
    B.draw_tracked(s.d, (580, 1330), "AVANT", f, B.MUTED, .12)
    B.draw_tracked(s.d, (820, 1410), "APRÈS", f, ACC, .12)
    out.append(s)
    return out


def bubble_tarifs(cap):
    N, out = 5, []
    s = Story("dark", "Tarifs", 1, N)
    y = s.title("Des offres claires, à commander en ligne.", 640, 100, "claires,")
    s.text("Choisissez votre pack et payez en toute sécurité, ou demandez un devis pour un besoin particulier.", y + 40, 42)
    out.append(s)
    data = [("ESSENTIEL", "490 €", "592,90 € TVAC", False, ["Site vitrine de 1 à 3 pages", "Design professionnel et responsive", "Formulaire de contact", "SEO de base"]),
            ("BUSINESS", "790 €", "955,90 € TVAC", True, ["Jusqu’à 5 pages", "Design personnalisé", "Animations raffinées", "SEO de base", "Intégration WhatsApp si souhaitée"]),
            ("PREMIUM", "1 290 €", "1 560,90 € TVAC", False, ["Tout le pack Business", "Design sur mesure avec direction artistique", "Animations avancées", "SEO renforcé, adapté à votre marché", "Accompagnement renforcé au lancement"])]
    for i, (n, p, ttc, reco, pts) in enumerate(data, 2):
        s = Story("dark", "Tarifs", i, N)
        y = s.price(n, p, ttc, 400, reco)
        s.rows(pts, y + 40, 38, gap=18)
        out.append(s)
    s = Story("dark", "Tarifs", 5, N)
    y = s.title("Options et maintenance.", 460, 92, "maintenance.")
    y = s.rows([("CARE · 29 € HTVA / mois", "Hébergement standard, SSL, sauvegardes, mises à jour, surveillance."),
                ("CARE PRO · 59 € HTVA / mois", "Tout CARE + assistance e-mail et petites modifications (temps défini au contrat)."),
                ("CARE PREMIUM · 129 € HTVA / mois", "Tout CARE PRO + assistance prioritaire, améliorations et rapport mensuels.")], y + 60, 38, 30, 26)
    s.text("Options (pages, logo, SEO avancé…) au moment de l’achat. Boutique en ligne sur devis. Domaine et hébergement non inclus.", y + 10, 30)
    out.append(s)
    return out


def bubble_maquette(cap):
    N, out = 5, []
    s = Story("blue", "Maquette", 1, N)
    orb = B.orb(320)
    s.im.alpha_composite(orb, (W // 2 - orb.width // 2, 560 - orb.height // 2))
    y = s.title("Voyez votre site avant de vous engager.", 820, 104, "avant")
    s.text("Un premier concept visuel de votre site, offert et sans engagement.", y + 30, 42)
    out.append(s)
    s = Story("blue", "Maquette", 2, N)
    y = s.title("Comment ça marche ?", 520, 100)
    s.rows([("Vous envoyez votre demande", "En deux minutes : vos coordonnées et votre activité."),
            ("Nous revenons vers vous", "Avec une réponse personnalisée."),
            ("Vous voyez avant de vous engager", "Maquette ou devis : vous décidez ensuite.")], y + 80, 44, 34, 40)
    out.append(s)
    s = Story("blue", "Maquette", 3, N)
    y = s.title("Vous découvrez votre futur site.", 400, 96, "futur site.")
    s.paste(_ph(cap, "orvane", 400, 0.0), 110, y + 80)
    s.paste(_ph(cap, "alba", 330, 0.2), 600, y + 180)
    out.append(s)
    s = Story("blue", "Maquette", 4, N)
    y = s.title("Aucun engagement pour la demande.", 640, 100, "Aucun engagement")
    s.text("L’offre est limitée à un concept visuel initial. Vous restez libre de choisir une offre… ou d’en rester là.", y + 40, 42)
    out.append(s)
    s = Story("blue", "Maquette", 5, N)
    y = s.title("Demandez votre maquette offerte.", 620, 108, "maquette offerte.")
    y = s.text("Le formulaire est accessible via le lien dans la bio.", y + 30, 42)
    s.cta("Lien dans la bio", y + 60)
    out.append(s)
    return out


def bubble_processus(cap):
    N, out = 4, []
    s = Story("dark", "Processus", 1, N)
    y = s.title("Quatre étapes, un projet serein.", 660, 104, "serein.")
    s.text("De la première conversation à la mise en ligne, vous savez toujours où en est votre projet.", y + 40, 42)
    out.append(s)
    steps = [("01", "Écoute", "Nous découvrons votre activité, vos objectifs et votre budget."),
             ("02", "Maquette", "Vous voyez le concept avant de valider."),
             ("03", "Création", "Réalisation, suivi d’avancement et corrections prévues au devis."),
             ("04", "Mise en ligne", "Livraison, prise en main et accompagnement.")]
    for i, pair in enumerate((steps[:2], steps[2:]), 2):
        s = Story("dark", "Processus", i, N)
        y = 420
        for n, t, b in pair:
            s.card((M - 20, y, W - M + 20, y + 400))
            B.draw_tracked(s.d, (M + 16, y + 30), n, B.font(120, 800), ACC, -0.05)
            B.draw_tracked(s.d, (M + 16, y + 180), t, B.font(64, 800), B.WHITE, -0.04)
            f = B.font(36, 500)
            for j, ln in enumerate(B.wrap(B.french(b), f, W - 2 * M - 40, 0)):
                B.draw_tracked(s.d, (M + 16, y + 270 + j * 50), ln, f, B.MUTED, 0)
            y += 450
        out.append(s)
    s = Story("dark", "Processus", 4, N)
    y = s.title("Tout commence par votre maquette offerte.", 700, 100, "maquette offerte.")
    s.cta("Lien dans la bio", y + 80)
    out.append(s)
    return out


def bubble_faq(cap):
    N, out = 4, []
    s = Story("dark", "FAQ", 1, N)
    y = s.title("Vos questions, nos réponses.", 680, 108, "réponses.")
    s.text("Les réponses viennent de notre site, sans petites lignes.", y + 40, 42)
    out.append(s)
    qa = [[("Combien coûte un site ?", "Dès 490 € HTVA (Essentiel), 790 € (Business), 1 290 € (Premium). Boutique en ligne sur devis."),
           ("Quels sont les délais ?", "Chaque projet est planifié avec vous : les étapes et les corrections sont prévues au devis.")],
          [("Comment fonctionne la maquette ?", "Vous décrivez votre activité en deux minutes, nous vous présentons un premier concept visuel, sans engagement."),
           ("Adapté aux smartphones ?", "Oui. Tous nos sites s’affichent parfaitement sur smartphone, tablette et ordinateur.")],
          [("Puis-je modifier mon site ?", "Oui. Votre site vous appartient après paiement intégral, et CARE PRO inclut de petites modifications de contenu."),
           ("La maintenance est-elle obligatoire ?", "Non. Les formules CARE sont facultatives et résiliables à tout moment, en un clic.")]]
    for i, pair in enumerate(qa, 2):
        s = Story("dark", "FAQ", i, N)
        y = 520
        for q, a in pair:
            f = B.font(64, 800)
            for ln in B.wrap(B.french(q), f, W - 2 * M, -0.03):
                B.draw_tracked(s.d, (M, y), ln, f, B.WHITE, -0.03)
                y += 74
            y = s.text(a, y + 24, 40) + 110
        out.append(s)
    return out


def bubble_contact(cap, email="noctra.websolutions@gmail.com"):
    N, out = 3, []
    s = Story("dark", "Contact", 1, N)
    y = s.title("Parlons de votre projet.", 680, 112, "projet.")
    s.text("Devis gratuit et sans engagement. Maquette initiale offerte sur demande.", y + 40, 42)
    out.append(s)
    s = Story("dark", "Contact", 2, N)
    y = s.title("Où nous écrire ?", 520, 100)
    s.rows([("agencenoctra.com", "Formulaires de contact, de devis et de maquette."),
            ("Message privé Instagram", "Écrivez-nous directement ici."),
            (email, "Nous répondons par e-mail."),
            ("Liège, Belgique", "Nous travaillons à distance avec des clients du monde entier.")], y + 70, 40, 32, 34)
    out.append(s)
    s = Story("dark", "Contact", 3, N)
    y = s.title("Demandez votre maquette gratuite.", 700, 104, "maquette gratuite.")
    s.cta("Lien dans la bio", y + 80)
    out.append(s)
    return out


BUBBLES = {"noctra": bubble_noctra, "services": bubble_services, "concepts": bubble_concepts, "tarifs": bubble_tarifs,
           "maquette": bubble_maquette, "processus": bubble_processus, "faq": bubble_faq, "contact": bubble_contact}


def render_all(cap: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for k, fn in BUBBLES.items():
        res[k] = [s.save(out / f"bulle-{k}-{i:02d}.jpg") for i, s in enumerate(fn(cap), 1)]
    return res
