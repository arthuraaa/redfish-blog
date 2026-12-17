"""Primitives communes aux schémas « Attaques AD » : peau, SVG, budget d'animation, légende."""
from __future__ import annotations

import html
import math
import re

# Peau « blog dark » (profil diagram-design redfish-blog)
PAPIER = "#212121"
ENCRE = "#dadada"
SOURD = "#8b949e"
DOUX = "#a3abb5"
ACCENT = "#42a5f5"
LIEN = "#79c0ff"
FOND_VIE = "rgba(218,218,218,0.22)"
REGLE = "rgba(218,218,218,0.12)"
TINT_ACCENT = "rgba(66,165,245,0.10)"

LARGEUR = 960
MONO = "'Geist Mono', monospace"
SANS = "'Geist', sans-serif"
SERIF = "'Instrument Serif', serif"

# caractères admis dans les étiquettes techniques (Geist Mono, majuscules)
ETIQUETTE = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9 .·:/_+\-\[\]→←%#*='’$]+$")

# type de flèche : couleur, épaisseur, attribut de pointillé, couleur du texte, marqueur
FLECHES = {
    "requete": (SOURD, 1.2, "", SOURD, "arrow"),
    "reponse": (SOURD, 1.2, ' stroke-dasharray="5,4"', SOURD, "arrow"),
    "butin": (ACCENT, 1.4, "", ACCENT, "arrow-accent"),
    "http": (LIEN, 1.2, "", LIEN, "arrow-link"),
}


def echappe(texte):
    return html.escape(str(texte), quote=True)


def texte_svg(x, y, contenu, taille, famille, couleur, ancre=None, gras=None, italique=False, espacement=None):
    attrs = f'x="{x}" y="{y}" fill="{couleur}" font-size="{taille}"'
    if gras:
        attrs += f' font-weight="{gras}"'
    if italique:
        attrs += ' font-style="italic"'
    attrs += f' font-family="{famille}"'
    if ancre:
        attrs += f' text-anchor="{ancre}"'
    if espacement:
        attrs += f' letter-spacing="{espacement}"'
    return f"<text {attrs}>{echappe(contenu)}</text>"


def arrondi4(v):
    return int(math.ceil(v / 4.0) * 4)


def largeur_mono(txt):
    return int(round(len(txt) * 5.44 + 9))


def largeur_sans(txt, taille=12.0):
    """Largeur budgétée d'un libellé Geist (0,60 em par caractère, style-guide du skill)."""
    return int(round(len(txt) * 0.60 * taille))


def groupe_motion(etape, note, lignes):
    """Groupe animé : un élément `data-motion-item`, révélé à l'étape « etape »."""
    return (
        f'        <g data-motion-item data-step="{etape}" aria-label="Étape {etape} : {echappe(note)}">\n'
        + "\n".join("  " + ligne for ligne in lignes)
        + "\n        </g>"
    )


def verifier_budget(marques, err):
    """Étapes 1..N sans trou, 8 étapes et 12 éléments animés maximum, 2 par étape. Renvoie N."""
    if not marques:
        return 0
    nb = max(marques)
    if nb > 8:
        err(f"{nb} étapes : 8 maximum.")
    if len(marques) > 12:
        err(f"{len(marques)} éléments animés : 12 maximum.")
    manquantes = [s for s in range(1, nb + 1) if s not in marques]
    if manquantes:
        err(f"Étapes non contiguës : il manque {manquantes}. Les étapes vont de 1 à N sans trou.")
    for s in range(1, nb + 1):
        if marques.count(s) > 2:
            err(f"Étape {s} : {marques.count(s)} éléments animés (2 maximum par étape). Regrouper ou répartir sur une autre étape.")
    return nb


def marqueurs(slug):
    return "".join(
        f'\n          <marker id="{slug}-{nom}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">'
        f'<polygon points="0 0, 8 3, 0 6" fill="{couleur}"/></marker>'
        for nom, couleur in (("arrow", SOURD), ("arrow-accent", ACCENT), ("arrow-link", LIEN))
    )


def cadre(slug, hauteur, titre, description, corps):
    """SVG complet (fond pointillé + marqueurs) autour du contenu, déjà indenté de 8 espaces."""
    p = slug
    return f'''<svg viewBox="0 0 {LARGEUR} {hauteur}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{p}-title {p}-desc">
        <title id="{p}-title">{echappe(titre)}</title>
        <desc id="{p}-desc">{echappe(description)}</desc>
        <defs>
          <pattern id="{p}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="0.9" fill="rgba(218,218,218,0.10)"/>
          </pattern>{marqueurs(p)}
        </defs>

        <rect width="{LARGEUR}" height="{hauteur}" fill="{PAPIER}"/>
        <rect width="{LARGEUR}" height="{hauteur}" fill="url(#{p}-dots)" opacity="0.55"/>

{corps}
      </svg>'''


def legende(y, elements, slug):
    """Bandeau de légende sur une ligne, sous un filet.

    elements : liste de (genre, libelle, style)
      genre « ligne » : style = (couleur, épaisseur, pointillé, marqueur)
      genre « point » : style = (couleur, rayon)
      genre « boite » : style = (remplissage, trait, attributs supplémentaires)
    Renvoie (lignes, x_fin) ; l'appelant vérifie que x_fin reste dans le canvas.
    """
    lignes = [
        f'<line x1="40" y1="{y - 24}" x2="920" y2="{y - 24}" stroke="{REGLE}" stroke-width="0.8"/>',
        texte_svg(40, y + 3, "LÉGENDE", 8, MONO, SOURD, None, espacement="0.18em"),
    ]
    x = 148
    for genre, libelle, style in elements:
        if genre == "ligne":
            couleur, epaisseur, pointille, _, marqueur = style
            lignes.append(
                f'<line x1="{x}" y1="{y - 1}" x2="{x + 28}" y2="{y - 1}" stroke="{couleur}" stroke-width="{epaisseur}"{pointille} marker-end="url(#{slug}-{marqueur})"/>'
            )
            debut = x + 36
        elif genre == "point":
            couleur, rayon = style
            lignes.append(f'<circle cx="{x + 6}" cy="{y - 1}" r="{rayon}" fill="{couleur}"/>')
            debut = x + 22
        else:
            remplissage, trait, extra = style
            lignes.append(
                f'<rect x="{x}" y="{y - 11}" width="24" height="18" rx="4" fill="{remplissage}" stroke="{trait}" stroke-width="1"{extra}/>'
            )
            debut = x + 32
        lignes.append(texte_svg(debut, y + 3, libelle, 8.5, SANS, SOURD))
        x = debut + int(len(libelle) * 4.9) + 40
    return lignes, x


def fleche(slug, points, type_f="requete"):
    """Connecteur orthogonal passant par « points » [(x, y), …] (segments droits H et V)."""
    couleur, epaisseur, pointille, _, marqueur = FLECHES[type_f]
    d = f"M {points[0][0]} {points[0][1]}"
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        d += f" H {x1}" if y0 == y1 else f" V {y1}"
    return (
        f'<path d="{d}" fill="none" stroke="{couleur}" stroke-width="{epaisseur}"{pointille}'
        f' marker-end="url(#{slug}-{marqueur})"/>'
    )


def traverse(x1, y1, x2, y2, boite):
    """Vrai si le segment horizontal/vertical traverse l'intérieur de « boite » (x, y, l, h) avec 2 px de retrait."""
    bx, by, bl, bh = boite
    if x1 == x2 and by + 2 < y1 < by + bh - 2:
        return min(y1, y2) < bx + 2 and max(y1, y2) > bx + bl - 2
    if y1 == y2 and bx + 2 < x1 < bx + bl - 2:
        return min(x1, x2) < by + 2 and max(x1, x2) > by + bh - 2
    return False
