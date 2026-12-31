"""Primitives de séquence qui racontent autre chose que des flèches.

Chaque primitive porte du texte ou un symbole : jamais la couleur seule (animation.md).
Toutes respectent les contrats du skill diagram-design : masques de 20 à 200 px de large
et 8 à 14 de haut, textes sur la grille, connecteurs orthogonaux, accents rares.
"""
from commun import ACCENT, DOUX, ENCRE, MONO, PAPIER, SANS, SOURD, texte_svg


def cadre_mono(x, y, texte, couleur=SOURD, taille=7, ancre="middle", h=14, marge=7):
    """Étiquette-cadre mono, centrée verticalement sur y (hauteur 12 à 14 : un « masque » pour le vérificateur).

    Renvoie (lignes_svg, largeur). Le fond est opaque : le texte ne laisse jamais passer un trait.
    """
    l = int(round(len(texte) * 4.96 + 2 * marge))
    gx = {"middle": x - l // 2, "end": x - l}.get(ancre, x)
    return [
        f'<rect x="{gx}" y="{y - h // 2}" width="{l}" height="{h}" rx="2" fill="{PAPIER}" stroke="{couleur}" stroke-width="0.8"/>',
        texte_svg(gx + l // 2, y + 2.5, texte, taille, MONO, couleur, "middle", espacement="0.04em"),
    ], l


def charge(x, y, texte):
    """Ce que porte la flèche : un cadre discret posé sur le trait, sous l'étiquette du message."""
    return cadre_mono(x, y, texte, couleur=DOUX, taille=8, h=12, marge=6)[0]


def etat(x, y, texte, focal=False, cote="droite"):
    """Changement d'état accroché à une ligne de vie (x), à la hauteur y.

    Un cadre nommé, plus lisible qu'une barre d'activation abstraite : « admin du poste », « RBCD posée ».
    Renvoie (lignes, largeur, (x0, x1)).
    """
    couleur = ACCENT if focal else ENCRE
    l = int(round(len(texte) * 6.0 + 16))
    if cote == "centre":
        gx = x - l // 2
    else:
        gx = x + 14 if cote == "droite" else x - 14 - l
    fond = "rgba(66,165,245,0.12)" if focal else "rgba(218,218,218,0.07)"
    return [
        f'<rect x="{gx}" y="{y}" width="{l}" height="22" rx="4" fill="{fond}" stroke="{couleur}" stroke-width="1"/>',
        texte_svg(gx + l // 2, y + 14, texte, 9, SANS, couleur, "middle", gras=600),
    ], l, (gx, gx + l)


def croix(cx, cy, couleur=ACCENT, t=4):
    """« ✕ » : le message est refusé, intercepté, ou échoue. Symbole, pas seulement une couleur."""
    return [
        f'<line x1="{cx - t}" y1="{cy - t}" x2="{cx + t}" y2="{cy + t}" stroke="{couleur}" stroke-width="1.4"/>',
        f'<line x1="{cx - t}" y1="{cy + t}" x2="{cx + t}" y2="{cy - t}" stroke="{couleur}" stroke-width="1.4"/>',
    ]


def coche(cx, cy, couleur=ACCENT, t=4):
    """« ✓ » : l'étape aboutit."""
    return [f'<path d="M {cx - t} {cy} L {cx - 1} {cy + t} L {cx + t} {cy - t}" fill="none" stroke="{couleur}" stroke-width="1.4"/>']


def delai(x, y, texte, ancre="start"):
    """Marque de temps entre deux messages (« +10 h », « ×256 ») : deux barres et l'étiquette, en marge gauche.

    Renvoie (lignes, largeur).
    """
    l = int(round(len(texte) * 4.96 + 14))
    gx = x if ancre == "start" else x - l
    return [
        f'<line x1="{gx - 8}" y1="{y - 5}" x2="{gx - 8}" y2="{y + 5}" stroke="{SOURD}" stroke-width="1.2"/>',
        f'<line x1="{gx + l + 8}" y1="{y - 5}" x2="{gx + l + 8}" y2="{y + 5}" stroke="{SOURD}" stroke-width="1.2"/>',
        f'<line x1="{gx - 8}" y1="{y}" x2="{gx + l + 8}" y2="{y}" stroke="{SOURD}" stroke-width="0.8" stroke-dasharray="2,3"/>',
        f'<rect x="{gx}" y="{y - 6}" width="{l}" height="12" rx="2" fill="{PAPIER}"/>',
        texte_svg(gx + l // 2, y + 2.5, texte, 7, MONO, SOURD, "middle", espacement="0.04em"),
    ], l


def cle(x, y, texte, sous="", focal=True):
    """Le butin récolté : une clé (« ce qu'on emporte ») avec son nom, à droite du dernier message.

    Renvoie (lignes, largeur). Elle sert d'aboutissement au récit, à côté de l'acteur qui ramasse.
    """
    couleur = ACCENT if focal else ENCRE
    l = int(round(max(len(texte) * 6.0, len(sous) * 4.96) + 36))
    return [
        f'<rect x="{x}" y="{y - 14}" width="{l}" height="28" rx="5" fill="{"rgba(66,165,245,0.12)" if focal else "rgba(218,218,218,0.07)"}" stroke="{couleur}" stroke-width="1"/>',
        f'<circle cx="{x + 14}" cy="{y}" r="5" fill="none" stroke="{couleur}" stroke-width="1.2"/>',
        f'<line x1="{x + 18}" y1="{y}" x2="{x + 26}" y2="{y}" stroke="{couleur}" stroke-width="1.2"/>',
        f'<line x1="{x + 23}" y1="{y}" x2="{x + 23}" y2="{y + 3}" stroke="{couleur}" stroke-width="1.2"/>',
        texte_svg(x + 32, (y + 3 if not sous else y - 1), texte, 9, SANS, couleur, None, gras=600),
    ] + ([texte_svg(x + 32, y + 10, sous, 7, MONO, SOURD, None, espacement="0.04em")] if sous else []), l
