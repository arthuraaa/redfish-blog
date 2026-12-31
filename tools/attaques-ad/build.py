#!/usr/bin/env python3
"""Génère les schémas de séquence « Attaques AD » et data/attaquesAd.json.

Une attaque = un fichier src/<slug>.yaml (textes + spec du diagramme).
L'arborescence des onglets est dans arborescence.yaml. Méthode, format et prompts
de rédaction (un par attaque) : PROMPTS.md.

Usage :
  python3 tools/attaques-ad/build.py                  tout générer, vérifier, faire les aperçus
  python3 tools/attaques-ad/build.py <slug> [slug…]   seulement ces attaques
  python3 tools/attaques-ad/build.py --sans-apercu    sans captures d'écran
  python3 tools/attaques-ad/build.py --liste          liste des attaques (slug · niveau · prêt)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from commun import ACCENT, DOUX, ENCRE, ETIQUETTE, FLECHES, FOND_VIE, LARGEUR, LIEN, MONO, PAPIER, SANS, SERIF, SOURD, arrondi4, echappe, largeur_mono, texte_svg, verifier_budget
import formes
import primitives as prim

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE / "src"
GABARIT = HERE / "gabarit.html"
ARBRE = HERE / "arborescence.yaml"
BADGES = HERE / "badges.yaml"
CHEMINS = HERE / "chemins.yaml"
PROTOCOLES = ("kerberos", "ntlm", "ldap", "smb", "http", "dns", "mssql", "rpc", "winrm", "graph")
SORTIE_JSON = ROOT / "data" / "attaquesAd.json"
SORTIE_HTML = ROOT / "static" / "diagrams"
APERÇUS = HERE / "apercus"
SKILL = Path(os.environ.get("DIAGRAM_SKILL", Path.home() / ".claude/skills/diagram-design")) / "scripts"

# Palette, polices et primitives SVG : commun.py (partagé avec formes.py)
# Formes de schémas : la séquence (build.py) et les autres kinds (formes.py), avec leur surtitre.
FORMES = {"sequence": "Séquence", "flux": "Organigramme", "etapes": "Étapes", "arbre": "Hiérarchie",
          "chronologie": "Chronologie", "matrice": "Matrice", "couches": "Cascade"}
HAUTEUR_MIN = 480
PREMIER_Y = 168
SLUG = re.compile(r"^[a-z0-9-]+$")

TYPES_ACTEUR = {
    "input": ("rgba(139,148,158,0.10)", DOUX, "rgba(163,171,181,0.40)", DOUX, ""),
    "backend": ("rgba(218,218,218,0.03)", "rgba(218,218,218,0.30)", "rgba(218,218,218,0.22)", DOUX, ""),
    "cible": ("rgba(218,218,218,0.05)", SOURD, "rgba(139,148,158,0.40)", DOUX, ""),
    "focal": ("rgba(66,165,245,0.10)", ACCENT, "rgba(66,165,245,0.50)", ACCENT, ""),
    "option": ("rgba(218,218,218,0.02)", "rgba(218,218,218,0.22)", "rgba(218,218,218,0.22)", DOUX, ' stroke-dasharray="4,3"'),
}
# type de message : couleur, épaisseur, attribut de pointillé, couleur du texte, marqueur
TYPES_MESSAGE = {
    "requete": (SOURD, 1.2, "", SOURD, "arrow"),
    "reponse": (SOURD, 1.2, ' stroke-dasharray="5,4"', SOURD, "arrow"),
    "http": (LIEN, 1.2, "", LIEN, "arrow-link"),
    "butin": (ACCENT, 1.4, "", ACCENT, "arrow-accent"),
    # refus : le trait s'arrête court et une croix marque l'échec (rendu sans flèche, voir rendu_message)
    "refus": (SOURD, 1.2, ' stroke-dasharray="3,3"', SOURD, None),
}


def positions_x(n):
    if n <= 1:
        return [480]
    if n == 2:
        return [240, 720]
    return [round(120 + i * 720 / (n - 1)) for i in range(n)]


def largeur_encart(txt):
    return len(txt) * 5.0


def lignes_de(v):
    return list(v) if isinstance(v, list) else [v]


# ---------------------------------------------------------------- séquence


def construire(slug, spec):
    """Valide la spec d'un diagramme et renvoie (svg, hauteur, nb_etapes, erreurs)."""
    erreurs = []

    def err(msg):
        if msg not in erreurs:
            erreurs.append(msg)

    acteurs = list(spec.get("acteurs") or [])
    n = len(acteurs)
    if not 2 <= n <= 5:
        err(f"« acteurs » : il faut entre 2 et 5 lignes de vie (budget d'une séquence), il y en a {n}.")
        return None, 0, 0, erreurs
    ids = []
    for a in acteurs:
        aid = str(a.get("id") or "").strip()
        if not aid:
            err("Un acteur n'a pas d'« id ».")
        elif aid in ids:
            err(f"Id d'acteur en double : {aid}.")
        ids.append(aid)
        if a.get("type", "backend") not in TYPES_ACTEUR:
            err(f"Acteur {aid} : « type » inconnu ({a.get('type')}). Utiliser input, backend, cible, focal ou option.")
        if len(str(a.get("nom") or "")) > 22:
            err(f"Acteur {aid} : « nom » trop long pour la boîte (22 caractères max).")
    if erreurs:
        return None, 0, 0, erreurs

    xs = dict(zip(ids, positions_x(n)))
    ordre = sorted(ids, key=lambda k: xs[k])
    limite = {v: (xs[ordre[i + 1]] if i + 1 < n else 912) for i, v in enumerate(ordre)}
    precedent = {v: (xs[ordre[i - 1]] if i else 48) for i, v in enumerate(ordre)}

    # ---- 1. lecture des étapes
    ops = spec.get("etapes")
    if not isinstance(ops, list) or not ops:
        return None, 0, 0, ["« etapes » est vide : il faut la liste des messages, dans l'ordre du récit."]

    elts, fleches, butins = [], 0, 0
    utilises, cadre_op = set(), [None]

    def lire_message(op):
        libelle = str(op.get("message") or "").strip()
        de, a = str(op.get("de") or ""), str(op.get("a") or "")
        type_m = op.get("type", "requete")
        if not libelle:
            err("Un message n'a pas d'« message » (étiquette).")
        elif not ETIQUETTE.match(libelle):
            err(f"Étiquette « {libelle} » : caractères non autorisés (lettres, chiffres, espace et .·:/_+-[]→←%#*).")
        for v in (de, a):
            if v not in xs:
                err(f"Message « {libelle} » : acteur {v!r} inconnu (pas dans « acteurs »).")
        if de == a:
            err(f"Message « {libelle} » : même acteur aux deux bouts — utiliser « local » pour un traitement local.")
        if type_m not in TYPES_MESSAGE:
            err(f"Message « {libelle} » : « type » inconnu ({type_m}). Utiliser requete, reponse, http ou butin.")
        if op.get("encart") and op.get("note_lifeline"):
            err(f"Message « {libelle} » : « encart » et « note_lifeline » en même temps — choisir l'un des deux.")
        if op.get("encart") and op.get("rapproche"):
            err(f"Message « {libelle} » : « rapproche: true » est incompatible avec un « encart » (il faut de la place au-dessus).")
        lire_annotations(op, libelle, xs)
        op.update(de=de, a=a, libelle=libelle)
        return libelle

    def lire_annotations(op, libelle, emplacements):
        """Champs optionnels qui personnalisent une étape : charge (ce qui voyage), etats (qui change), refus, delai."""
        charge = op.get("charge")
        if charge is not None:
            charge = str(charge).strip()
            if not ETIQUETTE.match(charge) or len(charge) > 40:
                err(f"Message « {libelle} » : « charge » invalide ({charge!r}) : 40 caractères max, lettres, chiffres et .·:/_+-[]→←%#*.")
            if op.get("refus"):
                err(f"Message « {libelle} » : un message refusé ne porte pas de « charge ».")
            op["charge"] = charge
        if "refus" in op and not isinstance(op["refus"], bool):
            err(f"Message « {libelle} » : « refus » vaut true ou false.")
        if op.get("refus") and op.get("type", "requete") not in ("requete", "reponse"):
            err(f"Message « {libelle} » : « refus: true » s'applique à un message « requete » ou « reponse ».")
        etats = op.get("etats") or []
        if not isinstance(etats, list) or len(etats) > 2:
            err(f"Message « {libelle} » : « etats » est une liste de 2 maximum (un par acteur concerné).")
            etats = []
        lus = []
        for e in etats:
            if not isinstance(e, dict) or not e.get("acteur") or not str(e.get("texte") or "").strip():
                err(f"Message « {libelle} » : chaque état a besoin d'un « acteur » et d'un « texte ».")
                continue
            if str(e["acteur"]) not in emplacements:
                err(f"Message « {libelle} » : état sur l'acteur inconnu {e['acteur']!r}.")
                continue
            texte = str(e["texte"]).strip()
            if len(texte) > 30:
                err(f"Message « {libelle} » : état « {texte} » trop long (30 caractères maximum).")
            lus.append({"acteur": str(e["acteur"]), "texte": texte, "focal": bool(e.get("focal"))})
        if len({e["acteur"] for e in lus}) != len(lus):
            err(f"Message « {libelle} » : deux états portent sur le même acteur.")
        op["etats"] = lus
        delai = op.get("delai")
        if delai is not None:
            delai = str(delai).strip()
            if not re.match(r"^[A-Za-zÀ-ÖØ-öø-ÿ0-9 .·:/_+\-×≈~]+$", delai) or len(delai) > 12:
                err(f"Message « {libelle} » : « delai » invalide ({delai!r}) : 12 caractères max, chiffres, +, ×, ≈, unités.")
            op["delai"] = delai

    def lire_boucle(op):
        libelle = str(op.get("message") or "").strip()
        qui = str(op.get("local") or "")
        if not libelle or not ETIQUETTE.match(libelle):
            err(f"Boucle « {libelle} » : « message » manquant ou caractères non autorisés.")
        if qui not in xs:
            err(f"Boucle « {libelle} » : « local » inconnu ({qui!r}).")
        if op.get("charge"):
            err(f"Boucle « {libelle} » : pas de « charge » sur une boucle (utiliser « etats » ou « encart »).")
        lire_annotations(op, libelle, xs)
        op.update(local=qui, libelle=libelle)
        return libelle

    for op in ops:
        if not isinstance(op, dict):
            err("Chaque entrée de « etapes » doit être un tableau de clés.")
            continue
        if not op.get("note"):
            err("Chaque élément de « etapes » a besoin d'une « note » (description pour les lecteurs d'écran).")
        if "fragment" in op:
            if cadre_op[0] is not None:
                err("Un seul fragment (ALT / OPT / LOOP) par diagramme.")
            cadre_op[0] = op
            frag = op.get("fragment") or {}
            operateur = str(frag.get("operateur") or "ALT").upper()
            gardes = [str(g) for g in (frag.get("gardes") or [])]
            regions = frag.get("regions") or []
            attendu = 2 if operateur == "ALT" else 1
            if operateur not in ("ALT", "OPT", "LOOP"):
                err(f"Fragment : « operateur » inconnu ({operateur}). Utiliser ALT, OPT ou LOOP.")
            if len(gardes) != attendu or len(regions) != attendu:
                err(f"Fragment {operateur} : il faut {attendu} garde(s) et {attendu} région(s) — reçu {len(gardes)} et {len(regions)}.")
            if not regions:
                continue
            participants = [str(p) for p in (frag.get("acteurs") or [])]
            for region in regions:
                for o in region:
                    participants += [str(o.get(c)) for c in ("de", "a", "local") if o.get(c)]
            if any(p not in xs for p in participants):
                err("Fragment : un « acteurs » du fragment est inconnu.")
                continue
            px = sorted(xs[p] for p in participants)
            # marge à droite : 64 px, portée à 176 px quand une boucle (traitement local) y accroche son étiquette
            boucle_a_droite = any(
                "local" in o and str(o.get("local")) in xs and xs[str(o["local"])] == px[-1]
                for region in regions for o in region if isinstance(o, dict)
            )
            marge = 176 if len(participants) == 1 or boucle_a_droite else 64
            x0, x1 = max(48, px[0] - 64), min(912, px[-1] + marge, limite[[k for k in ids if xs[k] == px[-1]][0]] - 16 if marge == 176 else 912)
            for v in ids:
                if v not in participants and x0 - 8 < xs[v] < x1 + 8:
                    err(f"Fragment : il englobe la ligne de vie de {v} qui n'y participe pas. Réordonner les acteurs, ou lister les participants dans « fragment.acteurs ».")
            cadre = {"kind": "frame", "op": op, "x0": x0, "x1": x1, "operateur": operateur, "gardes": gardes, "regions": []}
            elts.append(cadre)
            for region in regions:
                groupe = []
                for o in region:
                    if not isinstance(o, dict) or not ("local" in o or "de" in o):
                        err("À l'intérieur d'un fragment : uniquement des messages (de / a) ou des boucles (local).")
                        continue
                    if not o.get("note"):
                        err("Chaque élément d'une région a besoin d'une « note ».")
                    if "local" in o:
                        if o.get("encart"):
                            err("Pas d'« encart » sur une boucle à l'intérieur d'un fragment (la garde occupe l'espace au-dessus).")
                        lire_boucle(o)
                        el = {"kind": "loop", "op": o}
                    else:
                        lire_message(o)
                        el = {"kind": "msg", "op": o}
                    el["frag"] = cadre
                    elts.append(el)
                    groupe.append(el)
                if not groupe:
                    err("Fragment : une région est vide.")
                cadre["regions"].append(groupe)
            utilises.add("fragment")
            continue
        if "local" in op:
            if len(lignes_de(op.get("encart") or "")) > 1:
                err(f"Boucle « {op.get('message')} » : l'« encart » tient sur une seule ligne.")
            el = {"kind": "loop", "op": op, "frag": None}
            lire_boucle(op)
        elif "de" in op:
            el = {"kind": "msg", "op": op, "frag": None}
            lire_message(op)
        else:
            err("Entrée de « etapes » incomprise : il faut « fragment », « local » (boucle) ou « de » / « a » (message).")
            continue
        fleches += 1
        if el["kind"] == "msg":
            if op.get("refus"):
                utilises.add("refus")
            else:
                utilises.add(op.get("type", "requete"))
            if op.get("type") == "butin":
                butins += 1
        else:
            utilises.add("boucle")
        elts.append(el)

    if fleches > 12:
        err(f"Trop de flèches ({fleches}) : le budget d'une séquence est de 12. Simplifier ou scinder.")
    if butins > 2:
        err(f"{butins} messages « butin » : 2 maximum (l'accent est un signal rare).")
    if erreurs:
        return None, 0, 0, erreurs

    # ---- 2. disposition verticale (grille de 4 px)
    y, premier = PREMIER_Y, True
    for el in elts:
        op = el["op"]
        if el["kind"] == "frame":
            el["haut"] = PREMIER_Y if premier else y - 4
            el["baseline_gardes"] = [el["haut"] + 28]
            el["diviseurs"] = []
            y = el["haut"] + 52
            continue
        encart = op.get("encart")
        if el["kind"] == "msg":
            if op.get("rapproche"):
                precedent_a_charge = elts.index(el) > 0 and elts[elts.index(el) - 1]["kind"] == "msg" and elts[elts.index(el) - 1]["op"].get("charge")
                y -= 0 if (precedent_a_charge or op.get("charge") or op.get("etats")) else 12
            if encart:
                y += (44 if premier else 12) + 14 * (len(lignes_de(encart)) - 1)
                if not premier and elts.index(el) > 0 and elts[elts.index(el) - 1]["kind"] == "msg" and elts[elts.index(el) - 1]["op"].get("refus"):
                    y += 8
        elif encart and not premier:
            y += 12
        # une marque de temps occupe sa propre ligne au-dessus du message
        if op.get("delai"):
            y += 20
        el["reserve"] = (48 if op.get("etats") else 0) + (24 if op.get("charge") and not op.get("etats") else 0)
        el["y"], el["bas"] = y, (y + el["reserve"] if el["kind"] == "msg" else y + 28 + el["reserve"])
        premier = False
        cadre = el["frag"]
        index = next((i for i, g in enumerate(cadre["regions"]) if el in g), 0) if cadre else 0
        if cadre and el is cadre["regions"][index][-1]:
            if index < len(cadre["regions"]) - 1:
                diviseur = el["bas"] + 24
                el["frag"]["diviseurs"].append(diviseur)
                el["frag"]["baseline_gardes"].append(diviseur + 24)
                y = diviseur + 48
                continue
            cadre["bas"] = el["bas"] + 12
            y = cadre["bas"] + 28
            continue
        y = el["bas"] + 40

    bas_total = max(el["bas"] for el in elts)
    fin = bas_total + 8
    hauteur = max(HAUTEUR_MIN, arrondi4(fin + 60))

    # ---- 3. barres d'activation
    implications = {v: [] for v in ids}
    for el in elts:
        op = el["op"]
        if el["kind"] == "msg":
            implications[op["de"]].append(el["y"])
            implications[op["a"]].append(el["y"])
        elif el["kind"] == "loop":
            implications[op["local"]] += [el["y"], el["bas"]]
    barres = {v: (min(l) - 4, max(l) + 4) for v, l in implications.items() if len(l) >= 2}

    # ---- 4. rendu
    p = slug
    marques, groupes = [], []

    def groupe(etape, note, lignes):
        try:
                etape = int(etape)
        except (TypeError, ValueError):
            err(f"« etape » manquante ou non entière pour : {note or lignes[0][:60]!r}.")
            return
        marques.append(etape)
        if not note:
            err(f"Étape {etape} : « note » manquante (description pour les lecteurs d'écran).")
        groupes.append(
            f'        <g data-motion-item data-step="{etape}" aria-label="Étape {etape} : {echappe(note)}">\n'
            + "\n".join("  " + l for l in lignes)
            + "\n        </g>"
        )

    def rendu_encart(op, ym):
        lignes = lignes_de(op["encart"])
        if len(lignes) > 2:
            err(f"Encart de « {op['libelle']} » : 2 lignes maximum.")
            lignes = lignes[:2]
        de, a = op["de"], op["a"]
        sens = 1 if xs[a] > xs[de] else -1
        largeur = max(largeur_encart(str(l)) for l in lignes)
        if sens > 0:
            bord, ancre = xs[a] - 16, "end"
            gauche = bord - largeur
        else:
            gauche, bord, ancre = xs[a] + 16, xs[a] + 16 + largeur, "start"
        for v in ids:
            if v not in (de, a) and gauche - 6 < xs[v] < gauche + largeur + 6:
                err(f"Encart de « {op['libelle']} » : le texte traverse la ligne de vie de {v}. Le raccourcir ou le passer en liste de 2 lignes.")
        if (sens > 0 and gauche < xs[de] + 12) or (sens < 0 and gauche + largeur > xs[de] - 12):
            err(f"Encart de « {op['libelle']} » : texte trop long pour la flèche. Le raccourcir ou le passer en liste de 2 lignes.")
        sorties = [
            texte_svg(bord if sens > 0 else gauche, ym - 34 - 14 * (len(lignes) - 1 - i), l, 14, SERIF, ENCRE, ancre, italique=True)
            for i, l in enumerate(lignes)
        ]
        point = xs[a] - 30 * sens
        depart = (bord if sens > 0 else gauche) - 104 * sens
        sorties.append(
            f'<path d="M {depart} {ym - 28} Q {(depart + point) // 2} {ym - 14} {point} {ym - 2}" fill="none" '
            'stroke="rgba(218,218,218,0.40)" stroke-width="1" stroke-dasharray="4,3"/>'
        )
        sorties.append(f'<circle cx="{point}" cy="{ym}" r="2" fill="{ENCRE}"/>')
        return sorties

    def rendu_note_lifeline(op, ym):
        note = op.get("note_lifeline") or {}
        v, texte = str(note.get("acteur") or ""), str(note.get("texte") or "")
        if v not in xs:
            err(f"« note_lifeline.acteur » inconnu : {v!r}.")
            return []
        if not texte:
            err("« note_lifeline » : il faut un « texte ».")
            return []
        if not min(xs[op["de"]], xs[op["a"]]) < xs[v] < max(xs[op["de"]], xs[op["a"]]):
            err(f"« note_lifeline » : la flèche « {op['libelle']} » ne passe pas devant la ligne de vie de {v}.")
        droite = xs[v] - 16
        largeur = largeur_encart(texte)
        if droite - largeur < precedent[v] + 12:
            err(f"« note_lifeline » de {v} : texte trop long ({len(texte)} caractères), le raccourcir (≈ 55).")
        depart = droite - largeur * 0.85
        return [
            texte_svg(droite, ym - 34, texte, 14, SERIF, ENCRE, "end", italique=True),
            f'<path d="M {depart:.0f} {ym - 30} Q {(depart + xs[v]) / 2:.0f} {ym - 24} {xs[v] - 2} {ym - 10}" fill="none" '
            'stroke="rgba(218,218,218,0.40)" stroke-width="1" stroke-dasharray="4,3"/>',
            f'<circle cx="{xs[v]}" cy="{ym - 8}" r="2" fill="{ENCRE}"/>',
        ]

    def rendu_etat(e, ye):
        """Un cadre d'état à côté de sa ligne de vie, dans l'espace libre sous le message."""
        v, texte = e["acteur"], e["texte"]
        l = int(round(len(texte) * 6.0 + 16))
        voisins = sorted(xs[w] for w in ids if w != v)
        gauche_ok = xs[v] - 14 - l >= 48 and all(not (xs[v] - 14 - l - 4 < xv < xs[v] - 10) for xv in voisins)
        droite_ok = xs[v] + 14 + l <= 912 and all(not (xs[v] + 10 < xv < xs[v] + 14 + l + 4) for xv in voisins)
        if v == max(xs, key=xs.get) and not droite_ok:
            cote = "gauche" if gauche_ok else "droite"
        elif not droite_ok and not gauche_ok:
            cote = "centre"
        else:
            cote = "droite" if droite_ok else "gauche"
        if not (gauche_ok or droite_ok):
            err(f"État « {texte} » : pas de place à côté de la ligne de vie de {v}. Le raccourcir.")
        lignes, _, (ex0, ex1) = prim.etat(xs[v], ye, texte, focal=e.get("focal"), cote=cote)
        return lignes

    def rendu_message(el):
        op, ym = el["op"], el["y"]
        de, a, libelle = op["de"], op["a"], op["libelle"]
        couleur, epaisseur, pointille, couleur_texte, marqueur = TYPES_MESSAGE[op.get("type", "requete")]
        sens = 1 if xs[a] > xs[de] else -1
        x1 = xs[de] + sens * (4 if de in barres else 0)
        x2 = xs[a] - sens * (8 if a in barres else 2)
        refus = bool(op.get("refus"))
        sorties = []
        if refus:
            # le trait s'arrête 28 px avant l'arrivée : la croix dit l'échec, sans tête de flèche
            xr = x2 - sens * 28
            sorties.append(f'<line x1="{x1}" y1="{ym}" x2="{xr}" y2="{ym}" stroke="{couleur}" stroke-width="{epaisseur}"{pointille}/>')
            sorties.append(f'<circle cx="{xr - sens * 14}" cy="{ym}" r="7" fill="{PAPIER}"/>')
            sorties += prim.croix(xr - sens * 14, ym, t=3)
        else:
            sorties.append(
                f'<line x1="{x1}" y1="{ym}" x2="{x2}" y2="{ym}" stroke="{couleur}" stroke-width="{epaisseur}"'
                f'{pointille} marker-end="url(#{p}-{marqueur})"/>'
            )
        masque = largeur_mono(libelle)
        bornes = sorted({xs[de], xs[a]} | {xs[v] for v in ids if min(xs[de], xs[a]) < xs[v] < max(xs[de], xs[a])})
        candidats = [(bornes[i], bornes[i + 1]) for i in range(len(bornes) - 1) if bornes[i + 1] - bornes[i] >= masque + 24]
        if not candidats:
            err(f"Étiquette « {libelle} » : trop longue pour la flèche ({len(libelle)} caractères) — une ligne de vie passe au milieu. La raccourcir.")
            milieu = (xs[de] + xs[a]) // 2
        else:
            b0, b1 = min(candidats, key=lambda c: abs((c[0] + c[1]) / 2 - (xs[de] + xs[a]) / 2))
            milieu = round((b0 + b1) / 2)
        sorties.append(f'<rect x="{milieu - masque // 2}" y="{ym - 16}" width="{masque}" height="12" rx="2" fill="{PAPIER}"/>')
        sorties.append(texte_svg(milieu, ym - 6, libelle, 8, MONO, couleur_texte, "middle", espacement="0.08em"))
        # la charge voyage sous la flèche, centrée comme l'étiquette
        if op.get("charge"):
            largeur_c = int(round(len(op["charge"]) * 4.96 + 12))
            if largeur_c > (b1 - b0 if candidats else abs(xs[a] - xs[de])) - 8 or largeur_c > 200:
                err(f"Charge « {op['charge']} » : trop longue pour la flèche. La raccourcir.")

            sorties += prim.charge(milieu, ym + 12, op["charge"])
        if op.get("delai"):
            xd = xs[de] + sens * 16
            sorties += prim.delai(xd, ym - 22, op["delai"], ancre="start" if sens > 0 else "end")[0]
        for e in op.get("etats") or []:
            sorties += rendu_etat(e, ym + 22)
        if op.get("encart"):
            sorties += rendu_encart(op, ym)
        if op.get("note_lifeline"):
            sorties += rendu_note_lifeline(op, ym)
        groupe(op.get("etape"), op.get("note"), sorties)

    def rendu_boucle(el):
        op, yt = el["op"], el["y"]
        cx, libelle = xs[op["local"]], op["libelle"]
        borne = el["frag"]["x1"] - 8 if el["frag"] else limite[op["local"]]
        masque = largeur_mono(libelle)
        if cx + 80 + masque > borne - 4:
            err(f"Boucle « {libelle} » : étiquette trop longue ({len(libelle)} caractères), la raccourcir.")
        sorties = [
            f'<path d="M {cx + 4} {yt} L {cx + 72} {yt} L {cx + 72} {yt + 28} L {cx + 4} {yt + 28}" fill="none" '
            f'stroke="{SOURD}" stroke-width="1.2" marker-end="url(#{p}-arrow)"/>',
            f'<rect x="{cx + 80}" y="{yt + 6}" width="{masque}" height="12" rx="2" fill="{PAPIER}"/>',
            texte_svg(cx + 84, yt + 15, libelle, 8, MONO, SOURD, None, espacement="0.08em"),
        ]
        encart = op.get("encart")
        if encart:
            texte = str(lignes_de(encart)[0])
            if cx + 4 + largeur_encart(texte) > borne - 12:
                err(f"Encart de la boucle « {libelle} » : texte trop long ({len(texte)} caractères), le raccourcir.")
            depart = cx + 4 + min(largeur_encart(texte) * 0.6, 110)
            sorties += [
                texte_svg(cx + 4, yt - 14, texte, 14, SERIF, ENCRE, None, italique=True),
                f'<path d="M {depart:.0f} {yt - 10} Q {(depart + cx + 36) / 2:.0f} {yt - 4} {cx + 36} {yt - 2}" fill="none" '
                'stroke="rgba(218,218,218,0.40)" stroke-width="1" stroke-dasharray="4,3"/>',
                f'<circle cx="{cx + 36}" cy="{yt}" r="2" fill="{ENCRE}"/>',
            ]
        if op.get("delai"):
            sorties += prim.delai(48, yt - 22, op["delai"])[0]
        for e in op.get("etats") or []:
            sorties += rendu_etat(e, yt + 48)
        groupe(op.get("etape"), op.get("note"), sorties)

    def rendu_cadre(el):
        op = el["op"]
        x0, x1, haut, bas = el["x0"], el["x1"], el["haut"], el["bas"]
        trait = 'stroke="rgba(218,218,218,0.22)" stroke-width="1"'
        sorties = [
            f'<rect x="{x0}" y="{haut}" width="{x1 - x0}" height="{bas - haut}" rx="4" fill="rgba(218,218,218,0.04)" {trait}/>',
            f'<rect x="{x0}" y="{haut}" width="40" height="16" rx="2" fill="{PAPIER}" {trait}/>',
            texte_svg(x0 + 20, haut + 11, el["operateur"], 8, MONO, SOURD, "middle", espacement="0.12em"),
        ]
        for texte, yb in zip(el["gardes"], el["baseline_gardes"]):
            if len(texte) * 5.44 + 24 > x1 - x0:
                err(f"Garde « {texte} » : trop longue pour le fragment, la raccourcir.")
            sorties.append(texte_svg(x0 + 12, yb, texte, 8, MONO, SOURD, None, espacement="0.04em"))
        for d in el["diviseurs"]:
            sorties.append(
                f'<line x1="{x0 + 8}" y1="{d}" x2="{x1 - 8}" y2="{d}" stroke="rgba(218,218,218,0.20)" stroke-width="1" stroke-dasharray="4,3"/>'
            )
        groupe(op.get("etape"), op.get("note"), sorties)

    for el in elts:
        {"msg": rendu_message, "loop": rendu_boucle, "frame": rendu_cadre}[el["kind"]](el)

    nb = verifier_budget(marques, err)
    if erreurs:
        return None, 0, 0, erreurs

    vies = [
        f'<line x1="{xs[v]}" y1="128" x2="{xs[v]}" y2="{fin}" stroke="{FOND_VIE}" stroke-width="1" stroke-dasharray="3,3"/>'
        for v in ids
    ]
    vies += [
        f'<rect x="{xs[v] - 4}" y="{h0}" width="8" height="{h1 - h0}" fill="rgba(218,218,218,0.06)" stroke="{SOURD}" stroke-width="0.8"/>'
        for v, (h0, h1) in barres.items()
    ]

    boites = []
    for a in acteurs:
        cx = xs[str(a["id"])]
        remplissage, trait, trait_tag, texte_tag, trait_plus = TYPES_ACTEUR[a.get("type", "backend")]
        tag = str(a.get("tag") or "")
        ltag = int(round(len(tag) * 4.8 + 18))
        morceaux = [
            f'<rect x="{cx - 72}" y="72" width="144" height="56" rx="6" fill="{PAPIER}"/>',
            f'<rect x="{cx - 72}" y="72" width="144" height="56" rx="6" fill="{remplissage}" stroke="{trait}" stroke-width="1"{trait_plus}/>',
        ]
        if tag:
            morceaux += [
                f'<rect x="{cx - 64}" y="80" width="{ltag}" height="12" rx="2" fill="transparent" stroke="{trait_tag}" stroke-width="0.8"/>',
                texte_svg(cx - 64 + ltag // 2, 89, tag, 7, MONO, texte_tag, "middle", espacement="0.08em"),
            ]
        morceaux.append(texte_svg(cx, 104, a.get("nom") or a["id"], 12, SANS, ENCRE, "middle", gras=600))
        if a.get("sous"):
            morceaux.append(texte_svg(cx, 119, a["sous"], 9, MONO, SOURD, "middle"))
        boites.append("\n".join(morceaux))

    legendes = spec.get("légende") or {}
    operateur = elts[0]["operateur"] if elts and elts[0]["kind"] == "frame" else next(
        (el["operateur"] for el in elts if el["kind"] == "frame"), "ALT"
    )
    elements = []
    for cle, libelle in (("requete", "Requête"), ("reponse", "Réponse"), ("http", "Appel HTTP")):
        if cle in utilises:
            elements.append(("ligne", libelle, TYPES_MESSAGE[cle]))
    if "refus" in utilises:
        elements.append(("refus", str(legendes.get("refus") or "Refusé"), TYPES_MESSAGE["refus"]))
    if "butin" in utilises:
        elements.append(("ligne", str(legendes.get("butin") or "Message clé"), TYPES_MESSAGE["butin"]))
    if "boucle" in utilises:
        elements.append(("boucle", str(legendes.get("locale") or "Traitement local"), None))
    if "fragment" in utilises:
        elements.append(("fragment", f"Fragment {operateur}", None))
    if barres:
        elements.append(("activation", "Activation", None))
    x, yl = 48, fin + 36
    legende = [
        f'<line x1="48" y1="{fin}" x2="912" y2="{fin}" stroke="rgba(218,218,218,0.10)" stroke-width="0.8"/>',
        texte_svg(48, fin + 16, "LÉGENDE", 8, MONO, SOURD, None, espacement="0.18em"),
    ]
    for kind, libelle, style in elements:
        couleur, epaisseur, pointille, _, marqueur = style or (SOURD, 1.2, "", SOURD, "arrow")
        if kind == "ligne":
            legende.append(
                f'<line x1="{x}" y1="{yl}" x2="{x + 28}" y2="{yl}" stroke="{couleur}" stroke-width="{epaisseur}"{pointille} marker-end="url(#{p}-{marqueur})"/>'
            )
            debut = x + 36
        elif kind == "refus":
            legende.append(f'<line x1="{x}" y1="{yl}" x2="{x + 18}" y2="{yl}" stroke="{couleur}" stroke-width="{epaisseur}"{pointille}/>')
            legende += prim.croix(x + 24, yl, t=3)
            debut = x + 36
        elif kind == "boucle":
            legende.append(
                f'<path d="M {x} {yl - 4} L {x + 12} {yl - 4} L {x + 12} {yl + 4} L {x} {yl + 4}" fill="none" stroke="{SOURD}" stroke-width="1.2" marker-end="url(#{p}-arrow)"/>'
            )
            debut = x + 20
        elif kind == "fragment":
            legende += [
                f'<rect x="{x}" y="{yl - 10}" width="24" height="18" rx="3" fill="rgba(218,218,218,0.04)" stroke="rgba(218,218,218,0.22)" stroke-width="1"/>',
                texte_svg(x + 12, yl + 2, operateur, 7, MONO, SOURD, "middle", espacement="0.08em"),
            ]
            debut = x + 34
        else:
            legende.append(f'<rect x="{x}" y="{yl - 10}" width="4" height="18" fill="rgba(218,218,218,0.06)" stroke="{SOURD}" stroke-width="0.8"/>')
            debut = x + 12
        legende.append(texte_svg(debut, yl + 3, libelle, 8.5, SANS, SOURD))
        x = debut + int(len(libelle) * 4.9) + 40
    if x > 912:
        err("Légende trop longue pour une ligne. Raccourcir les libellés de « légende ».")
    if erreurs:
        return None, 0, 0, erreurs

    marqueurs = "".join(
        f'\n          <marker id="{p}-{nom}" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">'
        f'<polygon points="0 0, 8 3, 0 6" fill="{couleur}"/></marker>'
        for nom, couleur in (("arrow", SOURD), ("arrow-accent", ACCENT), ("arrow-link", LIEN))
    )
    svg = f'''<svg viewBox="0 0 {LARGEUR} {hauteur}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{p}-title {p}-desc">
        <title id="{p}-title">{echappe(spec.get("titre") or slug)}</title>
        <desc id="{p}-desc">{echappe(spec.get("description") or "")}</desc>
        <defs>
          <pattern id="{p}-dots" width="22" height="22" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="0.9" fill="rgba(218,218,218,0.10)"/>
          </pattern>{marqueurs}
        </defs>

        <rect width="{LARGEUR}" height="{hauteur}" fill="{PAPIER}"/>
        <rect width="{LARGEUR}" height="{hauteur}" fill="url(#{p}-dots)" opacity="0.55"/>

{chr(10).join(vies)}
{chr(10).join(groupes)}

{chr(10).join(boites)}

{chr(10).join(legende)}
      </svg>'''
    return svg, hauteur, nb, erreurs


# ---------------------------------------------------------------- vérifications et aperçus


def verifier_skill(fichier):
    resultats = []
    for script in ("self_check.py", "verify_geometry.py"):
        chemin = SKILL / script
        if not chemin.exists():
            resultats.append((script, False, f"introuvable : {chemin} (variable DIAGRAM_SKILL)"))
            continue
        try:
            proc = subprocess.run([sys.executable, str(chemin), str(fichier)], capture_output=True, text=True, timeout=180)
            sortie = (proc.stdout + proc.stderr).strip()
            trouve = re.search(r"(\d+) finding", sortie)
            ok = proc.returncode == 0 and not (trouve and int(trouve.group(1)) > 0)
        except subprocess.TimeoutExpired:
            ok, sortie = False, "délai dépassé"
        resultats.append((script, ok, sortie))
    return resultats


def navigateur():
    for nom in ("chromium-browser", "chromium", "google-chrome", "google-chrome-stable"):
        if shutil.which(nom):
            return nom
    return None


def capture(fichier, sortie, largeur, hauteur):
    nav = navigateur()
    if not nav:
        return False, "aucun navigateur headless (chromium) trouvé"
    statique = APERÇUS / (fichier.stem + "-statique.html")
    statique.write_text(fichier.read_text().replace('<html lang="fr">', '<html lang="fr" data-motion="static">', 1))
    cmd = [
        nav, "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--virtual-time-budget=9000",
        f"--window-size={largeur},{hauteur}", f"--screenshot={sortie}", statique.resolve().as_uri(),
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return False, "délai dépassé"
    if not sortie.exists():
        return False, "capture non produite"
    rogner(sortie)
    return True, ""


def rogner(image):
    """Retire les marges vides de la capture pour n'avoir que le contenu."""
    try:
        from PIL import Image, ImageChops

        with Image.open(image) as im:
            im = im.convert("RGB")
            fond = Image.new("RGB", im.size, (33, 33, 33))
            boite = ImageChops.difference(im, fond).getbbox()
            if boite:
                marge = 14
                im.crop((max(0, boite[0] - marge), max(0, boite[1] - marge), min(im.width, boite[2] + marge), min(im.height, boite[3] + marge))).save(image)
    except Exception as exc:  # la capture reste utilisable sans rognage
        print(f"    (rognage impossible : {exc})")


# ---------------------------------------------------------------- arborescence et fiches


def charger_arbre():
    erreurs, vues = [], set()

    def parcourir(noeuds, chemin, cle):
        resultat = []
        for noeud in noeuds or []:
            slug = str(noeud.get("slug") or "")
            if not SLUG.match(slug):
                erreurs.append(f"Slug invalide ou absent dans « {cle} » : {slug!r} (lettres minuscules, chiffres, tirets).")
            feuille = bool(noeud.get("niveau"))
            cle = slug if feuille else "/".join(chemin + [slug])
            if cle in vues:
                erreurs.append(f"Slug en double dans l'arborescence : {slug}." + ("" if feuille else " (les slugs de familles et sous-familles doivent être uniques)"))
            vues.add(cle)
            element = {"slug": slug, "nom": str(noeud.get("nom") or slug), "chemin": chemin + [slug]}
            if noeud.get("niveau") and noeud["niveau"] not in ("fort", "moyen"):
                erreurs.append(f"{slug} : « niveau » inconnu ({noeud['niveau']}). Utiliser fort ou moyen.")
            element["niveau"] = noeud.get("niveau")
            element["sous"] = parcourir(noeud.get("sous"), element["chemin"], cle)
            element["attaques"] = parcourir(noeud.get("attaques"), element["chemin"], cle)
            if not feuille:
                if not element["sous"] and not element["attaques"]:
                    erreurs.append(f"« {slug} » n'a ni « sous » ni « attaques ».")
                if element["sous"] and element["attaques"]:
                    erreurs.append(f"« {slug} » : choisir entre « sous » (sous-familles) et « attaques » directement, pas les deux.")
            resultat.append(element)
        return resultat

    arbre = yaml.safe_load(ARBRE.read_text()) or {}
    return parcourir(arbre.get("familles"), [], "familles"), erreurs


def charger_badges(slugs):
    """badges.yaml : slug → {prerequis, bruit, protocoles, outils}. Une entrée par attaque."""
    erreurs = []
    brut = yaml.safe_load(BADGES.read_text()) or {}
    badges = {}
    for slug, b in brut.items():
        b = b or {}
        if slug not in slugs:
            erreurs.append(f"badges.yaml : {slug} n'est pas dans l'arborescence.")
        if b.get("prerequis") not in ("aucun", "compte", "prive"):
            erreurs.append(f"badges.yaml {slug} : « prerequis » inconnu ({b.get('prerequis')}). Utiliser aucun, compte ou prive.")
        if b.get("bruit") not in ("discret", "moyen", "bruyant"):
            erreurs.append(f"badges.yaml {slug} : « bruit » inconnu ({b.get('bruit')}). Utiliser discret, moyen ou bruyant.")
        for p in b.get("protocoles") or []:
            if p not in PROTOCOLES:
                erreurs.append(f"badges.yaml {slug} : protocole inconnu ({p}). Utiliser : {', '.join(PROTOCOLES)}.")
        if not isinstance(b.get("outils") or [], list):
            erreurs.append(f"badges.yaml {slug} : « outils » doit être une liste.")
        badges[slug] = {
            "prerequis": b.get("prerequis"),
            "bruit": b.get("bruit"),
            "protocoles": list(b.get("protocoles") or []),
            "outils": list(b.get("outils") or []),
        }
    manquants = sorted(slugs - set(badges))
    if manquants:
        erreurs.append("badges.yaml : entrées manquantes pour " + ", ".join(manquants))
    return badges, erreurs


def charger_chemins(slugs):
    """chemins.yaml : scénarios qui enchaînent des fiches existantes."""
    erreurs = []
    donnees = yaml.safe_load(CHEMINS.read_text()) or {}
    chemins, vus = [], set()
    for c in donnees.get("chemins") or []:
        slug = str(c.get("slug") or "")
        if not SLUG.match(slug):
            erreurs.append(f"chemins.yaml : slug invalide ({slug!r}).")
        if slug in vus:
            erreurs.append(f"chemins.yaml : slug en double ({slug}).")
        vus.add(slug)
        etapes = c.get("etapes") or []
        if len(etapes) < 2:
            erreurs.append(f"chemins {slug} : au moins 2 étapes.")
        for e in etapes:
            if e.get("slug") not in slugs:
                erreurs.append(f"chemins {slug} : étape {e.get('slug')!r} inconnue dans l'arborescence.")
            if not e.get("note"):
                erreurs.append(f"chemins {slug} : étape {e.get('slug')!r} sans « note ».")
        chemins.append({
            "slug": slug,
            "nom": str(c.get("nom") or slug),
            "texte": str(c.get("texte") or "").strip(),
            "etapes": [{"slug": e["slug"], "note": str(e.get("note") or "")} for e in etapes],
        })
    return chemins, erreurs


def main():
    args = sys.argv[1:]
    familles, erreurs_arbre = charger_arbre()
    if "--liste" in args:
        for f in familles:
            for s in f["sous"] or [{"nom": "", "attaques": f["attaques"]}]:
                for a in s["attaques"]:
                    fiche = SRC / f"{a['slug']}.yaml"
                    print(f"{a['slug']:<34} {a['niveau'] or '?':<6} {'fiche' if fiche.exists() else '—':<6} {f['nom']}" + (f" / {s['nom']}" if s["nom"] else ""))
        return 0

    slugs = set()

    def collecter(noeuds):
        for n in noeuds:
            if n["sous"] or n["attaques"]:
                collecter(n["sous"])
                collecter(n["attaques"])
            else:
                slugs.add(n["slug"])

    collecter(familles)
    badges, erreurs_badges = charger_badges(slugs)
    chemins, erreurs_chemins = charger_chemins(slugs)
    erreurs_arbre += erreurs_badges + erreurs_chemins

    cibles = [a for a in args if not a.startswith("--")]
    avec_apercus = "--sans-apercu" not in args
    SORTIE_HTML.mkdir(parents=True, exist_ok=True)
    if avec_apercus:
        APERÇUS.mkdir(parents=True, exist_ok=True)

    toutes, echecs = [], list(erreurs_arbre)
    for f in familles:
        groupes = f["sous"] or [{"slug": "", "nom": "", "attaques": f["attaques"]}]
        for groupe in groupes:
            for a in groupe["attaques"]:
                slug = a["slug"]
                source = SRC / f"{slug}.yaml"
                fichier = SORTIE_HTML / f"{slug}.html"
                entree = {
                    "slug": slug, "nom": a["nom"], "niveau": a["niveau"], "chemin": "/".join(a["chemin"]),
                    "pret": False, "accroche": "", "diagramme": None, "titreDiagramme": "", "sections": [],
                }
                donnees = {}
                if source.exists():
                    try:
                        donnees = yaml.safe_load(source.read_text()) or {}
                    except yaml.YAMLError as exc:
                        echecs.append(slug)
                        print(f"[ERREUR] {slug} : YAML invalide — {str(exc).splitlines()[0]}")
                entree.update(
                    nom=donnees.get("nom") or a["nom"],
                    accroche=donnees.get("accroche") or "",
                    sections=donnees.get("sections") or [],
                )
                entree.update(badges.get(slug) or {})
                spec = donnees.get("diagramme")
                pret = lambda: entree.update(pret=True, diagramme=f"/diagrams/{slug}.html", titreDiagramme=spec.get("titre") or a["nom"])
                if not spec:
                    toutes.append(entree)
                    continue
                if cibles and slug not in cibles:
                    if fichier.exists():
                        pret()
                    toutes.append(entree)
                    continue
                kind = str(spec.get("kind") or "sequence")
                if kind not in FORMES:
                    echecs.append(slug)
                    print(f"[ERREUR] {slug} — « kind » inconnu ({kind}). Utiliser : {', '.join(FORMES)}.")
                    toutes.append(entree)
                    continue
                svg, hauteur, nb_etapes, erreurs = construire(slug, spec) if kind == "sequence" else formes.construire(slug, spec)
                if erreurs:
                    echecs.append(slug)
                    print(f"[ERREUR] {slug} — spec du diagramme invalide :")
                    for e in erreurs:
                        print(f"    - {e}")
                    toutes.append(entree)
                    continue
                forme = FORMES[kind]
                page = GABARIT.read_text()
                for cle, valeur in {
                    "{{TITLE}}": f"{slug} · {forme}",
                    "{{TITRE}}": echappe(spec.get("titre") or a["nom"]),
                    "{{SURTITRE}}": echappe(spec.get("surtitre") or f"{forme} · Attaques Active Directory"),
                    "{{RACINE}}": ' data-motion-align="center"' if kind == "arbre" else "",
                    "{{SVG}}": svg,
                    "{{ETAPES}}": str(nb_etapes),
                    "{{DUREE}}": str(nb_etapes * 720),
                }.items():
                    page = page.replace(cle, valeur)
                fichier.write_text(page)
                verifications = verifier_skill(fichier)
                if avec_apercus:
                    capture(fichier, APERÇUS / f"{slug}-statique.png", 1060, int(96 + 90 + hauteur * 1.0417 + 110 + 40))
                    capture(fichier, APERÇUS / f"{slug}-mobile.png", 390, int(96 + 90 + hauteur + 21 + 170 + 40))
                bon = all(v[1] for v in verifications)
                print(f"[{'OK' if bon else 'ÉCHEC'}] {slug} — {hauteur}px, {nb_etapes} étapes · tools/attaques-ad/apercus/{slug}-statique.png")
                if bon:
                    pret()
                else:
                    echecs.append(slug)
                    for script, _, sortie in verifications:
                        print(f"    - {script} :\n{sortie.strip()[-700:]}")
                toutes.append(entree)

    par_slug = {t["slug"]: t for t in toutes}

    def arbre_sortie(noeuds):
        sortie = []
        for n in noeuds:
            element = {"slug": n["slug"], "nom": n["nom"], "sous": arbre_sortie(n["sous"]), "attaques": [par_slug[a["slug"]] for a in n["attaques"]]}
            sortie.append(element)
        return sortie

    SORTIE_JSON.parent.mkdir(parents=True, exist_ok=True)
    SORTIE_JSON.write_text(json.dumps({"familles": arbre_sortie(familles), "attaques": toutes, "chemins": chemins}, ensure_ascii=False, indent=1) + "\n")
    if echecs:
        print(f"\n{len(echecs)} problème(s) : {', '.join(dict.fromkeys(echecs))}")
        return 1
    print(f"\n{len(toutes)} attaques · {sum(1 for t in toutes if t['pret'])} avec schéma · {SORTIE_JSON.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
