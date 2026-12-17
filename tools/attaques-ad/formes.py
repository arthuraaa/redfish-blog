"""Autres formes de schémas « Attaques AD » : organigramme, étapes, hiérarchie, chronologie, matrice, cascade.

Chaque forme lit la spec YAML (clé « diagramme » d'une fiche) et renvoie (svg, hauteur, nb_etapes, erreurs).
Les étapes d'animation sont attribuées automatiquement (un élément animé par rang de la lecture).
"""
from __future__ import annotations

from commun import (ACCENT, DOUX, ENCRE, ETIQUETTE, FLECHES, MONO, PAPIER, REGLE, SANS, SERIF, SOURD,
                    TINT_ACCENT, arrondi4, cadre, echappe, fleche, groupe_motion, largeur_mono, largeur_sans, legende, texte_svg,
                    traverse, verifier_budget)


class Erreurs(list):
    """Liste de messages, appelable : err("…") n'ajoute rien deux fois."""

    def __call__(self, msg):
        if msg not in self:
            self.append(msg)

# traitement de nœud : remplissage, trait, trait de l'étiquette, texte de l'étiquette, attributs en plus
TRAITEMENTS = {
    "depart": ("rgba(139,148,158,0.10)", DOUX, "rgba(163,171,181,0.40)", DOUX, ""),
    "etape": ("rgba(218,218,218,0.03)", "rgba(218,218,218,0.30)", "rgba(218,218,218,0.22)", DOUX, ""),
    "etat": ("rgba(218,218,218,0.03)", "rgba(218,218,218,0.30)", "rgba(218,218,218,0.22)", DOUX, ""),
    "cible": ("rgba(218,218,218,0.05)", SOURD, "rgba(139,148,158,0.40)", DOUX, ""),
    "blocage": ("rgba(218,218,218,0.02)", "rgba(218,218,218,0.22)", "rgba(218,218,218,0.22)", DOUX, ' stroke-dasharray="4,3"'),
    "butin": (TINT_ACCENT, ACCENT, "rgba(66,165,245,0.50)", ACCENT, ""),
}
DECALAGES_LOSANGE = {1: [4], 2: [-4, 11], 3: [-13, 2, 17]}


def liste(v, cle, err, mini, maxi):
    if not isinstance(v, list) or not mini <= len(v) <= maxi:
        err(f"« {cle} » : il faut une liste de {mini} à {maxi} éléments" + (f", il y en a {len(v)}." if isinstance(v, list) else "."))
        return []
    if any(not isinstance(e, dict) for e in v):
        err(f"« {cle} » : chaque élément doit être un tableau de clés.")
        return []
    return v


def texte(v):
    return str(v).strip() if v is not None and str(v).strip() else ""


def lignes_de(v, maxi, cle, err):
    if v is None:
        return []
    lignes = [texte(x) for x in v] if isinstance(v, list) else [texte(v)]
    if len(lignes) > maxi or not lignes or any(not ligne for ligne in lignes):
        err(f"{cle} : {maxi} ligne(s) maximum, et aucune vide.")
        return []
    return lignes


def boite(x, y, l, h, nom, sous="", tag="", traitement="etape", rx=6):
    """Nœud : masque papier, boîte, étiquette de type, nom (Geist 600) et sous-titre (Geist Mono)."""
    remplissage, trait, trait_tag, texte_tag, extra = TRAITEMENTS[traitement]
    cx = x + l // 2
    morceaux = [
        f'<rect x="{x}" y="{y}" width="{l}" height="{h}" rx="{rx}" fill="{PAPIER}"/>',
        f'<rect x="{x}" y="{y}" width="{l}" height="{h}" rx="{rx}" fill="{remplissage}" stroke="{trait}" stroke-width="1"{extra}/>',
    ]
    if tag:
        ltag = int(round(len(tag) * 4.8 + 18))
        morceaux += [
            f'<rect x="{x + 8}" y="{y + 6}" width="{ltag}" height="12" rx="2" fill="transparent" stroke="{trait_tag}" stroke-width="0.8"/>',
            texte_svg(x + 8 + ltag // 2, y + 15, tag, 7, MONO, texte_tag, "middle", espacement="0.08em"),
        ]
    if tag and sous:
        noms_y, sous_y = [y + 33], y + 48
    elif tag:
        noms_y, sous_y = [y + 27], None
    else:
        noms = [nom] if isinstance(nom, str) else list(nom)
        bloc = 15 * len(noms) + (16 if sous else 0)
        premiere = y + int(round((h - bloc) / 2)) + 11
        noms_y = [premiere + 15 * i for i in range(len(noms))]
        sous_y = premiere + 15 * len(noms) + 1 if sous else None
    for ligne, ny in zip(noms, noms_y):
        morceaux.append(texte_svg(cx, ny, ligne, 12, SANS, ENCRE, "middle", gras=600))
    if sous_y:
        morceaux.append(texte_svg(cx, sous_y, sous, 9, MONO, SOURD, "middle"))
    return morceaux


def losange(x, y, l, h, lignes):
    cx, cy = x + l // 2, y + h // 2
    pts = f"{cx},{y} {x + l},{cy} {cx},{y + h} {x},{cy}"
    morceaux = [
        f'<polygon points="{pts}" fill="{PAPIER}"/>',
        f'<polygon points="{pts}" fill="rgba(218,218,218,0.03)" stroke="rgba(218,218,218,0.30)" stroke-width="1"/>',
    ]
    for ligne, dy in zip(lignes, DECALAGES_LOSANGE.get(len(lignes), [4])):
        morceaux.append(texte_svg(cx, cy + dy, ligne, 12, SANS, ENCRE, "middle", gras=600))
    return morceaux


def valider_losange(lignes, l, h, cle, err):
    """Chaque ligne doit tenir dans le losange à sa hauteur (la largeur disponible rétrécit vers les sommets)."""
    if len(lignes) not in DECALAGES_LOSANGE:
        err(f"{cle} : une décision porte 1 à 3 lignes.")
        return
    for ligne, dy in zip(lignes, DECALAGES_LOSANGE[len(lignes)]):
        bord = max(abs(dy - 10), abs(dy + 3))
        if largeur_sans(ligne) > l * (1 - 2 * bord / h) - 8:
            err(f"{cle} : « {ligne} » est trop longue pour le losange ({len(ligne)} caractères, largeur utile {int(l * (1 - 2 * bord / h) - 8)} px).")


def texte_boite(n, cle, largeur, err):
    """Nom et sous-titre d'un nœud, vérifiés contre la largeur de sa boîte."""
    nom, sous = texte(n.get("nom")), texte(n.get("sous"))
    if not nom:
        err(f"{cle} : « nom » manquant.")
    elif largeur_sans(nom) > largeur - 20:
        err(f"{cle} : « {nom} » est trop long pour une boîte de {largeur}px ({len(nom)} caractères, {int((largeur - 20) / 7.2)} maximum).")
    if sous and len(sous) * 5.58 > largeur - 16:
        err(f"{cle} : le sous-titre « {sous} » est trop long ({len(sous)} caractères, {int((largeur - 16) / 5.58)} maximum).")
    return nom, sous


def etiquette(v, cle, err, maxi=14):
    libelle = texte(v)
    if libelle and (not ETIQUETTE.match(libelle) or len(libelle) > maxi):
        err(f"{cle} « {libelle} » : {maxi} caractères maximum, lettres, chiffres, espace et .·:/_+-[]→←%#*='’$.")
    return libelle


# ---------------------------------------------------------------- organigramme


def flux_chaine(slug, spec, err):
    """Chaîne verticale : boîtes larges à gauche, encarts en italique à droite, flèches libellées entre elles."""
    noeuds = liste(spec.get("noeuds"), "noeuds", err, 3, 7)
    XB, WB, XC = 80, 320, 240
    info = []
    for i, n in enumerate(noeuds):
        cle = f"nœud {i + 1}"
        nom, sous = texte_boite(n, cle, WB, err)
        type_n = str(n.get("type") or "etape")
        if type_n not in TRAITEMENTS:
            err(f"{cle} : « type » inconnu ({type_n}). Utiliser depart, etape, etat, cible, blocage ou butin.")
            type_n = "etape"
        tag, encart = texte(n.get("tag")), lignes_de(n.get("encart"), 2, f"{cle} · encart", err)
        for ligne in encart:
            if len(ligne) > 90:
                err(f"{cle} · encart : 90 caractères maximum par ligne ({len(ligne)}).")
        libelle = etiquette(n.get("libelle"), f"{cle} · libellé de la flèche", err, maxi=60)
        if n.get("focal"):
            type_n = "butin"
        info.append({"nom": nom, "sous": sous, "type": type_n, "tag": tag, "encart": encart, "libelle": libelle,
                     "h": 56 if sous else 44, "note": texte(n.get("note"))})
        if type_n == "decision":
            err(f"{cle} : pas de « decision » en chaîne. Utiliser « disposition: grille ».")
    if err or not info:
        return None, 0, 0, err

    tout_etat = bool(info) and all(n["type"] in ("etat", "butin") for n in info)
    if not any(n["encart"] for n in info):  # sans encarts, la colonne prend le centre du canvas
        XB, WB, XC = 280, 400, 480
    statique, groupes, marques = [], [], []
    y = 72 if tout_etat else 48
    precedent = None
    for i, n in enumerate(info):
        cy, bas = y + n["h"] // 2, y + n["h"]
        lignes = []
        gagne = n["type"] == "butin"
        if precedent:
            lignes.append(fleche(slug, [(XC, precedent), (XC, y)], "butin" if gagne else "requete"))
            if n["libelle"]:
                lignes.append(texte_svg(XC + 12, precedent + 34, n["libelle"], 8, MONO, ACCENT if gagne else SOURD, None, espacement="0.06em"))
        lignes += boite(XB, y, WB, n["h"], n["nom"], n["sous"], n["tag"], n["type"], rx=8 if n["type"] == "etat" else (n["h"] // 2 if n["type"] == "depart" else 6))
        if n["encart"]:
            for ligne, ly in zip(n["encart"], [cy + 5] if len(n["encart"]) == 1 else [cy - 2, cy + 14]):
                lignes.append(texte_svg(432, ly, ligne, 14, SERIF, ENCRE, None, italique=True))
            lignes.append(f'<circle cx="{XB + WB + 6}" cy="{cy}" r="2" fill="{ENCRE}"/>')
            lignes.append(f'<path d="M {XB + WB + 12} {cy} Q {(XB + WB + 12 + 424) // 2} {cy - 10} 424 {cy}" fill="none" stroke="rgba(218,218,218,0.40)" stroke-width="1" stroke-dasharray="4,3"/>')
        note = n["note"] or " puis ".join([n["nom"]] + ([n["sous"]] if n["sous"] else []) + n["encart"])
        groupes.append(groupe_motion(i + 1, note, lignes))
        marques.append(i + 1)
        if tout_etat and i == 0:
            statique += [f'<circle cx="{XC}" cy="{y - 28}" r="6" fill="{ENCRE}"/>',
                         f'<line x1="{XC}" y1="{y - 22}" x2="{XC}" y2="{y}" stroke="{SOURD}" stroke-width="1.2"/>']
        if tout_etat and i == len(info) - 1:
            statique += [f'<line x1="{XC}" y1="{bas}" x2="{XC}" y2="{bas + 20}" stroke="{SOURD}" stroke-width="1.2"/>',
                         f'<circle cx="{XC}" cy="{bas + 28}" r="8" fill="none" stroke="{ENCRE}" stroke-width="1"/>',
                         f'<circle cx="{XC}" cy="{bas + 28}" r="5" fill="{ENCRE}"/>']
            bas += 28
        precedent = bas
        y = bas + 56

    libelle_legende = texte((spec.get("legende") or {}).get("butin"))
    if any(n["type"] == "butin" for n in info):
        lignes, x_fin = legende(y - 12, [("ligne", texte((spec.get("legende") or {}).get("etape")) or ("Transition" if tout_etat else "Étape"), FLECHES["requete"]),
                                         ("ligne", libelle_legende or "Résultat", FLECHES["butin"])], slug)
        if x_fin > 912:
            err("Légende trop longue pour une ligne. Raccourcir « legende.butin ».")
        statique += lignes
        y += 32
    hauteur = arrondi4(y + 24)
    nb = verifier_budget(marques, err)
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(statique + groupes)), hauteur, nb, err


def router(liaisons, boites, err):
    """Chemin orthogonal de chaque liaison (liste de points), ports répartis le long des bords partagés.

    liaisons : [{de, a}] ; boites : {id: (x, y, largeur, hauteur)}.
    Même rang → bord à bord. Nœud au-dessous → par le bas, puis par le haut ou un côté. Jamais de diagonale.
    """
    bords = []
    for k, l in enumerate(liaisons):
        A, B = boites[l["de"]], boites[l["a"]]
        vers = "droite" if B[0] + B[2] / 2 > A[0] + A[2] / 2 else "gauche"
        if abs(A[1] + A[3] / 2 - B[1] - B[3] / 2) < 1:
            bords.append((vers, "gauche" if vers == "droite" else "droite"))
        elif A[1] + A[3] <= B[1] + 1:
            bords.append(("bas", "haut" if min(A[0] + A[2], B[0] + B[2]) - max(A[0], B[0]) >= 24 else vers))
        elif B[1] + B[3] <= A[1] + 1:
            bords.append(("haut", "bas" if min(A[0] + A[2], B[0] + B[2]) - max(A[0], B[0]) >= 24 else vers))
        else:
            err(f"Liaison {l['de']} → {l['a']} : les deux nœuds se chevauchent en hauteur sans être l'un sous l'autre. Change les colonnes ou les rangs.")
            bords.append(("bas", "haut"))
    for k, l in enumerate(liaisons):
        cote = l.get("cote")
        if cote == "cote":  # le bord latéral qui fait face au départ
            cote = "gauche" if boites[l["de"]][0] + boites[l["de"]][2] / 2 < boites[l["a"]][0] + boites[l["a"]][2] / 2 else "droite"
        if cote in ("haut", "bas", "gauche", "droite"):
            bords[k] = (bords[k][0], cote)
    if err:
        return []

    groupes = {}
    for k, l in enumerate(liaisons):
        groupes.setdefault((l["de"], bords[k][0]), []).append(k)
        groupes.setdefault((l["a"], bords[k][1]), []).append(k)
    ports = {}

    def autre(k, idn):
        return boites[liaisons[k]["a" if liaisons[k]["de"] == idn else "de"]]

    for (idn, bord), ks in groupes.items():
        x, y, l, h = boites[idn]
        ks.sort(key=lambda k: autre(k, idn)[0] if bord in ("haut", "bas") else autre(k, idn)[1])
        for i, k in enumerate(ks):
            r = (i + 1) / (len(ks) + 1)
            ports[k, idn] = {"haut": (x + l * r, y), "bas": (x + l * r, y + h), "gauche": (x, y + h * r), "droite": (x + l, y + h * r)}[bord]

    routes = []
    for k, l in enumerate(liaisons):
        dep, arr = ports[k, l["de"]], ports[k, l["a"]]
        bd, ba = bords[k]
        A = boites[l["de"]]
        if bd in ("droite", "gauche"):
            if abs(dep[1] - arr[1]) < 1:
                pts = [dep, arr]
            else:
                mx = round((dep[0] + arr[0]) / 2)
                pts = [dep, (mx, dep[1]), (mx, arr[1]), arr]
        elif ba == ("haut" if bd == "bas" else "bas"):
            if abs(dep[0] - arr[0]) < 1:
                pts = [dep, arr]
            else:
                B = boites[l["a"]]
                bord_a, bord_b = (A[1] + A[3], B[1]) if bd == "bas" else (A[1], B[1] + B[3])
                my = round((bord_a + bord_b) / 2)
                pts = [dep, (dep[0], my), (arr[0], my), arr]
        else:
            pts = [dep, (dep[0], arr[1]), arr]
        for idn, boite in boites.items():
            if idn in (l["de"], l["a"]):
                continue
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if traverse(x1, y1, x2, y2, boite):
                    err(f"Liaison {l['de']} → {l['a']} : la flèche traverse le nœud {idn}. Décale {idn} de colonne ou de rang.")
                    break
        routes.append([(round(x), round(y)) for x, y in pts])
    return routes


def libelle_fleche(slug, pts, libelle, boites, type_f, err, cle):
    """Masque + texte du libellé : au-dessus du plus long segment horizontal, sinon à droite d'un segment vertical."""
    if not libelle:
        return []
    masque = largeur_mono(libelle)
    horizontaux = [((x1, y1), (x2, y2)) for (x1, y1), (x2, y2) in zip(pts, pts[1:]) if y1 == y2 and abs(x2 - x1) >= masque + 16]
    if horizontaux:
        (x1, y1), (x2, _) = max(horizontaux, key=lambda s: abs(s[1][0] - s[0][0]))
        ga, dr = min(x1, x2) + masque // 2 + 8, max(x1, x2) - masque // 2 - 8

        def heurte(milieu):
            return any(b[0] - 4 < milieu + masque / 2 and b[0] + b[2] + 4 > milieu - masque / 2
                       and b[1] - 4 < y1 - 8 and b[1] + b[3] + 4 > y1 - 20 for b in boites.values())

        milieu = next((m for m in [round((x1 + x2) / 2)] + list(range(dr, ga - 1, -4)) if ga <= m <= dr and not heurte(m)), None)
        if milieu is None:
            err(f"{cle} : le libellé « {libelle} » chevauche un nœud. Raccourcis-le ou décale la flèche.")
            return []
        return [f'<rect x="{milieu - masque // 2}" y="{y1 - 20}" width="{masque}" height="12" rx="2" fill="{PAPIER}"/>',
                texte_svg(milieu, y1 - 11, libelle, 8, MONO, FLECHES[type_f][3], "middle", espacement="0.06em")]
    verticaux = [((x1, y1), (x2, y2)) for (x1, y1), (x2, y2) in zip(pts, pts[1:]) if x1 == x2 and abs(y2 - y1) >= 12]
    if not verticaux:
        err(f"{cle} : pas de place pour le libellé « {libelle} » sur cette flèche. Raccourcis-le.")
        return []
    (x1, y1), (_, y2) = max(verticaux, key=lambda s: abs(s[1][1] - s[0][1]))
    return [texte_svg(x1 + 10, round((y1 + y2) / 2) + 3, libelle, 8, MONO, FLECHES[type_f][3], None, espacement="0.06em")]


def flux_grille(slug, spec, err):
    """Organigramme en grille : chemin principal de gauche à droite, sorties vers le bas, décisions en losange."""
    noeuds = liste(spec.get("noeuds"), "noeuds", err, 3, 9)
    liaisons = liste(spec.get("liaisons"), "liaisons", err, 2, 12)
    ids, cellules, prov = {}, set(), []
    for i, n in enumerate(noeuds):
        cle, idn = f"nœud {i + 1}", str(n.get("id") or "").strip()
        if not idn:
            err(f"{cle} : « id » manquant.")
            idn = f"n{i}"
        if idn in ids:
            err(f"{cle} : id « {idn} » en double.")
        ids[idn] = n
        try:
            colonne, rang = int(n.get("colonne")), int(n.get("rang"))
            if not (0 <= colonne <= 4 and 0 <= rang <= 2):
                raise ValueError
        except (TypeError, ValueError):
            err(f"{cle} ({idn}) : il faut « colonne » (0 à 4) et « rang » (0 à 2).")
            colonne, rang = i % 5, 0
        if (colonne, rang) in cellules:
            err(f"{cle} ({idn}) : deux nœuds dans la même case (colonne {colonne}, rang {rang}).")
        cellules.add((colonne, rang))
        prov.append((idn, n, colonne, rang))
    ncol = max((c for _, _, c, _ in prov), default=1) + 1
    if ncol < 2:
        err("La grille sert à un parcours avec embranchements (au moins 2 colonnes). Pour une suite simple : « disposition: chaine ».")
    wn = 152 if ncol <= 4 else 136
    infos = []
    for idn, n, colonne, rang in prov:
        cle = f"nœud {idn}"
        type_n = str(n.get("type") or "etape")
        if type_n not in TRAITEMENTS and type_n != "decision":
            err(f"{cle} : « type » inconnu ({type_n}). Utiliser depart, etape, decision, etat, cible, blocage ou butin.")
            type_n = "etape"
        noms = [texte(x) for x in n.get("nom")] if isinstance(n.get("nom"), list) else [texte(n.get("nom"))]
        if not all(noms) or len(noms) > 2:
            err(f"{cle} : « nom » manquant, ou plus de deux lignes.")
        for ligne in noms:
            if ligne and type_n != "decision" and largeur_sans(ligne) > wn - 20:
                err(f"{cle} : « {ligne} » est trop long pour une boîte de {wn}px ({len(ligne)} caractères, {int((wn - 20) / 7.2)} maximum par ligne).")
        sous = texte(n.get("sous"))
        if sous and len(sous) * 5.58 > wn - 16:
            err(f"{cle} : le sous-titre « {sous} » est trop long ({len(sous)} caractères, {int((wn - 16) / 5.58)} maximum).")
        if type_n == "decision":
            valider_losange(noms, wn, 112, cle, err)
        n["_type"] = type_n
        infos.append({"id": idn, "n": n, "colonne": colonne, "rang": rang,
                      "note": texte(n.get("note")) or " — ".join(noms + ([sous] if sous else []))})

    vues, types_l, props = set(), [], []
    for l in liaisons:
        de, a = str(l.get("de") or ""), str(l.get("a") or "")
        if de not in ids or a not in ids:
            err(f"Liaison {de} → {a} : id inconnu.")
            continue
        if de == a or (de, a) in vues:
            err(f"Liaison {de} → {a} : doublon ou nœud vers lui-même.")
        vues.add((de, a))
        type_l = str(l.get("type") or ("blocage" if ids[a].get("type") == "blocage" else "butin" if ids[a].get("type") == "butin" else "requete"))
        if type_l not in ("requete", "blocage", "butin"):
            err(f"Liaison {de} → {a} : « type » inconnu ({type_l}). Utiliser requete, blocage ou butin.")
            type_l = "requete"
        types_l.append("reponse" if type_l == "blocage" else type_l)
        props.append({"de": de, "a": a, "libelle": etiquette(l.get("libelle"), f"libellé de la liaison {de} → {a}", err), "etape": l.get("etape")})
    if err or not props:
        return None, 0, 0, err
    # écarts : 32 px entre deux colonnes, élargis là où une flèche porte un libellé, puis le reste réparti
    colonnes = {i["id"]: i["colonne"] for i in infos}
    ecarts = [32] * (ncol - 1)
    for p in props:
        c1, c2 = colonnes[p["de"]], colonnes[p["a"]]
        if p["libelle"] and abs(c1 - c2) == 1:
            ecarts[min(c1, c2)] = max(ecarts[min(c1, c2)], largeur_mono(p["libelle"]) + 24)
    reste = 880 - ncol * wn - sum(ecarts)
    if reste < 0:
        err(f"Grille trop serrée : {ncol} colonnes avec des libellés de flèche longs. Raccourcis les libellés ou passes par 4 colonnes.")
        return None, 0, 0, err
    ecarts = [e + reste // (ncol - 1) // 4 * 4 for e in ecarts]
    x0 = ((960 - (ncol * wn + sum(ecarts))) // 2) // 4 * 4
    boites, rendus = {}, {}
    for i in infos:
        x, cy = x0 + i["colonne"] * wn + sum(ecarts[: i["colonne"]]), 88 + i["rang"] * 128
        idn, n = i["id"], i["n"]
        noms = [texte(v) for v in n.get("nom")] if isinstance(n.get("nom"), list) else [texte(n.get("nom"))]
        sous = texte(n.get("sous"))
        if n["_type"] == "decision":
            boites[idn] = (x, cy - 56, wn, 112)
            rendus[idn] = lambda x=x, cy=cy, noms=noms: losange(x, cy - 56, wn, 112, noms)
        else:
            boites[idn] = (x, cy - 32, wn, 64)
            rendus[idn] = lambda x=x, cy=cy, noms=noms, sous=sous, n=n: boite(
                x, cy - 32, wn, 64, noms, sous, texte(n.get("tag")), str(n.get("type") or "etape"),
                rx=32 if n.get("type") == "depart" else 8 if n.get("type") == "etat" else 6)

    routes = router(props, boites, err)
    if not routes:
        return None, 0, 0, err
    notes = {i["id"]: i["note"] for i in infos}

    etapes = {idn: int(n["etape"]) for idn, n in ids.items() if isinstance(n.get("etape"), int)}
    entrees = {idn: [p["de"] for p in props if p["a"] == idn] for idn in ids}

    def rang_node(idn, chemin=()):
        if idn in etapes:
            return etapes[idn]
        if idn in chemin:
            err(f"Cycle dans les liaisons : {' → '.join(chemin + (idn,))}.")
            return 1
        etapes[idn] = 1 + max((rang_node(p, chemin + (idn,)) for p in entrees[idn]), default=0)
        return etapes[idn]

    for idn in ids:
        rang_node(idn)
    # les impasses (nœuds « blocage ») se révèlent après tout le chemin principal
    principales = [idn for idn in ids if str(ids[idn].get("type") or "etape") != "blocage"]
    rang_max = max((etapes[i] for i in principales), default=0)
    for k, idn in enumerate(i for i in ids if i not in principales):
        etapes[idn] = rang_max + 1 + k

    groupes, marques = [], []
    for p, pts, type_l in zip(props, routes, types_l):
        lignes = [fleche(slug, pts, type_l)]
        lignes += libelle_fleche(slug, pts, p["libelle"], boites, type_l, err, f"liaison {p['de']} → {p['a']}")
        etape = int(p["etape"]) if isinstance(p["etape"], int) else etapes[p["a"]]
        groupes.append(groupe_motion(etape, f"{p['de']} vers {notes[p['a']]}" + (f" ({p['libelle']})" if p["libelle"] else ""), lignes))
        marques.append(etape)
    for idn, n, _, _ in prov:
        groupes.append(groupe_motion(etapes[idn], notes[idn], rendus[idn]()))
        marques.append(etapes[idn])
    if err:
        return None, 0, 0, err

    bas = max(cy for _, _, _, cy in ((i, n, c, 88 + r * 128 + (56 if n["_type"] == "decision" else 32)) for i, n, c, r in prov)) + 40
    statique = []
    utilisees = set(types_l)
    if utilisees & {"butin", "reponse"}:
        titres = spec.get("legende") or {}
        elements = [("ligne", texte(titres.get("chemin")) or "Chemin suivi", FLECHES["requete"])]
        if "reponse" in utilisees:
            elements.append(("ligne", texte(titres.get("blocage")) or "Impasse", FLECHES["reponse"]))
        if "butin" in utilisees:
            elements.append(("ligne", texte(titres.get("butin")) or "Résultat", FLECHES["butin"]))
        lignes, x_fin = legende(bas, elements, slug)
        if x_fin > 912:
            err("Légende trop longue pour une ligne. Raccourcir les libellés de « legende ».")
        statique += lignes
        bas += 32
    hauteur, nb = arrondi4(bas + 24), verifier_budget(marques, err)
    if err:
        return None, 0, 0, err
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(groupes + statique)), hauteur, nb, err


def construire(slug, spec):
    """Point d'entrée : choisit la forme d'après « kind » et renvoie (svg, hauteur, nb_etapes, erreurs)."""
    err = Erreurs()
    kind = str(spec.get("kind") or "sequence")
    if kind == "flux":
        noeuds = [n for n in spec.get("noeuds") or [] if isinstance(n, dict)]
        grille = str(spec.get("disposition") or "") == "grille" or any(n.get("type") == "decision" or "colonne" in n or "rang" in n for n in noeuds)
        return (flux_grille if grille else flux_chaine)(slug, spec, err)
    if kind == "etapes":
        return etapes(slug, spec, err)
    if kind == "arbre":
        return arbre(slug, spec, err)
    if kind == "chronologie":
        return chronologie(slug, spec, err)
    if kind == "matrice":
        return matrice(slug, spec, err)
    if kind == "couches":
        return couches(slug, spec, err)
    err(f"« kind » inconnu ou non prévu : {spec.get('kind')!r}.")
    return None, 0, 0, err


# ---------------------------------------------------------------- étapes et hiérarchie


def etapes(slug, spec, err):
    """Rail numéroté : étapes ordonnées, un titre et deux lignes d'explication chacune, une étape focale."""
    stages = liste(spec.get("etapes"), "etapes", err, 3, 7)
    n = len(stages)
    stage_w = min(224, 4 * (880 // (4 * n))) if n else 224
    start_x = (960 - n * stage_w) // 2 // 4 * 4
    groupes, marques, focales = [], [], 0
    for i, s in enumerate(stages):
        cle, cx = f"étape {i + 1}", start_x + i * stage_w + stage_w // 2
        titre = texte(s.get("titre"))
        desc = lignes_de(s.get("description") or s.get("texte"), 2, f"{cle} · description", err)
        if not titre:
            err(f"{cle} : « titre » manquant.")
        if not desc:
            err(f"{cle} : il faut une « description » d'une ou deux lignes.")
        if titre and largeur_sans(titre) > stage_w - 12:
            err(f"{cle} : le titre « {titre} » est trop long pour une colonne de {stage_w}px ({int((stage_w - 12) / 7.2)} caractères maximum).")
        for ligne in desc:
            if len(ligne) * 5.58 > stage_w - 12:
                err(f"{cle} : « {ligne} » est trop longue ({len(ligne)} caractères, {int((stage_w - 12) / 5.58)} maximum).")
        focal = bool(s.get("focal"))
        focales += focal
        x = start_x + i * stage_w
        if focal:
            segment = [f'<rect x="{x}" y="72" width="{stage_w}" height="48" fill="{TINT_ACCENT}"/>',
                       f'<line x1="{x}" y1="72" x2="{x + stage_w}" y2="72" stroke="{ACCENT}" stroke-width="1"/>',
                       f'<line x1="{x}" y1="120" x2="{x + stage_w}" y2="120" stroke="{ACCENT}" stroke-width="1"/>']
        else:
            segment = [f'<rect x="{x}" y="72" width="{stage_w}" height="48" fill="rgba(218,218,218,{0.05 if i % 2 == 0 else 0.09})"/>']
        medaille = [f'<circle cx="{cx}" cy="96" r="36" fill="{PAPIER}"/>',
                    f'<circle cx="{cx}" cy="96" r="36" fill="{TINT_ACCENT if focal else "none"}" stroke="{ACCENT if focal else "rgba(218,218,218,0.45)"}" stroke-width="1"/>',
                    texte_svg(cx, 100, f"{i + 1:02d}", 11, MONO, ACCENT if focal else SOURD, "middle", gras=500, espacement="0.1em")]
        textes = [texte_svg(cx, 168, titre, 12, SANS, ACCENT if focal else ENCRE, "middle", gras=600)]
        textes += [texte_svg(cx, ly, ligne, 9, MONO, SOURD, "middle") for ligne, ly in zip(desc, (192, 210))]
        groupes.append(groupe_motion(i + 1, texte(s.get("note")) or " — ".join([titre] + desc), segment + medaille + textes))
        marques.append(i + 1)
    if focales != 1:
        err(f"{focales} étapes focales : il en faut exactement une (« focal: true »).")
    if err or not n:
        return None, 0, 0, err
    hauteur, nb = 240, verifier_budget(marques, err)
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(groupes)), hauteur, nb, err


def arbre(slug, spec, err):
    """Hiérarchie : une racine, 2 à 5 branches, jusqu'à 3 feuilles par branche (5 au total) ; flèches libres en option."""
    noeuds = liste(spec.get("noeuds"), "noeuds", err, 2, 9)
    ids, enfants, racines = {}, {}, []
    for i, n in enumerate(noeuds):
        idn = str(n.get("id") or "").strip()
        if not idn or idn in ids:
            err(f"nœud {i + 1} : « id » manquant ou en double ({idn}).")
            idn = idn or f"n{i}"
        ids[idn] = n
        parent = str(n.get("parent") or "").strip()
        if parent and parent not in ids:
            err(f"nœud {idn} : « parent » inconnu ({parent}). Un parent se déclare avant ses enfants.")
            parent = ""
        (enfants.setdefault(parent, []) if parent else racines).append(idn)
    if len(racines) != 1:
        err(f"Il faut une seule racine (nœud sans « parent »), il y en a {len(racines)}.")
    if err or not racines:
        return None, 0, 0, err
    racine = racines[0]
    branches = enfants.get(racine, [])
    if not 2 <= len(branches) <= 5:
        err(f"La racine doit avoir de 2 à 5 branches, elle en a {len(branches)}.")
    for b in branches:
        if len(enfants.get(b, [])) > 3:
            err(f"La branche {b} porte {len(enfants.get(b, []))} feuilles : 3 maximum.")
        for f in enfants.get(b, []):
            if enfants.get(f):
                err(f"{f} : trois niveaux maximum (racine, branches, feuilles).")
    creneaux = sum(max(1, len(enfants.get(b, []))) for b in branches)
    if creneaux > 5:
        err(f"{creneaux} feuilles au total : 5 maximum. Regrouper, ou scinder en deux schémas.")
    if err:
        return None, 0, 0, err

    wl = min(176, (880 - (creneaux - 1) * 24) // creneaux) // 4 * 4
    pas = wl + 24
    start_x = (960 - (creneaux * pas - 24)) // 2 // 4 * 4
    boites, rendus, focales = {}, {}, 0
    trait = f'fill="none" stroke="{SOURD}" stroke-width="1"'

    def preparer(idn, x, y, l):
        nonlocal focales
        n = ids[idn]
        if isinstance(n.get("nom"), list):
            err(f"nœud {idn} : ici le nom tient sur une seule ligne.")
        nom, sous = texte_boite(n, f"nœud {idn}", l, err)
        focal = bool(n.get("focal"))
        focales += focal
        type_n = "butin" if focal else str(n.get("type") or "etape")
        if type_n not in TRAITEMENTS:
            err(f"nœud {idn} : « type » inconnu ({type_n}).")
            type_n = "etape"
        boites[idn] = (x, y, l, 56)
        rendus[idn] = lambda x=x, y=y, l=l, nom=nom, sous=sous, n=n, type_n=type_n: boite(x, y, l, 56, nom, sous, texte(n.get("tag")), type_n)

    def tiges(parent, petits, y_bus):
        """Tige du parent et bus horizontal d'une part, retombée de chaque enfant d'autre part."""
        cibles = [boites[e][0] + boites[e][2] // 2 for e in petits]
        return ([f'<path d="M {boites[parent][0] + boites[parent][2] // 2} {boites[parent][1] + 56} V {y_bus}" {trait}/>',
                 f'<path d="M {cibles[0]} {y_bus} H {cibles[-1]}" {trait}/>'],
                [f'<path d="M {cx} {y_bus} V {boites[e][1]}" {trait}/>' if not ids[e].get("sans_lien") else ""
                 for cx, e in zip(cibles, petits)])

    preparer(racine, start_x + (creneaux * pas - 24) // 2 - 120, 56, 240)
    k = 0
    for b in branches:
        n_f = len(enfants.get(b, []))
        span = max(1, n_f) * pas - 24
        preparer(b, start_x + k * pas + (span - min(240, span)) // 2, 184, min(240, span))
        for f in enfants.get(b, []):
            preparer(f, start_x + k * pas, 312, wl)
            k += 1
        k += max(0, 1 - n_f)
    if focales > 1:
        err(f"{focales} nœuds focaux : un seul « focal: true » par schéma.")

    props = []
    fleches = spec.get("fleches") or []
    if not isinstance(fleches, list):
        err("« fleches » doit être une liste.")
        return None, 0, 0, err
    for f in liste(fleches, "fleches", err, 0, 12):
        de, a = str(f.get("de") or ""), str(f.get("a") or "")
        if de not in boites or a not in boites or de == a:
            err(f"Flèche {de} → {a} : id inconnu, ou nœud vers lui-même.")
            continue
        type_f = str(f.get("type") or "requete")
        if type_f not in ("requete", "butin", "blocage"):
            err(f"Flèche {de} → {a} : « type » inconnu ({type_f}). Utiliser requete, butin ou blocage.")
            type_f = "requete"
        props.append({"de": de, "a": a, "libelle": etiquette(f.get("libelle"), f"libellé de la flèche {de} → {a}", err),
                      "type": "reponse" if type_f == "blocage" else type_f, "etape": f.get("etape"), "cote": f.get("cote"),
                      "note": texte(f.get("note")) or f"{de} agit sur {texte(ids[a].get('nom'))}"})
    if err:
        return None, 0, 0, err
    routes = router(props, boites, err)
    if not routes and props:
        return None, 0, 0, err

    etape_racine = int(ids[racine].get("etape") or 1)
    etapes_b = {b: int(ids[b].get("etape") or 2 + i) for i, b in enumerate(branches)}
    groupes, marques = [], []
    for p, pts in zip(props, routes):
        etape = int(p["etape"]) if isinstance(p["etape"], int) else etapes_b.get(p["a"], etape_racine)
        groupes.append(groupe_motion(etape, p["note"], [fleche(slug, pts, p["type"])] + libelle_fleche(slug, pts, p["libelle"], boites, p["type"], err, f"flèche {p['de']} → {p['a']}")))
        marques.append(etape)
    haut, retombees = tiges(racine, branches, 136)
    groupes.append(groupe_motion(etape_racine, texte(ids[racine].get("note")) or texte(ids[racine].get("nom")), rendus[racine]() + haut))
    marques.append(etape_racine)
    for i, b in enumerate(branches):
        feuilles = enfants.get(b, [])
        lignes = ([] if ids[b].get("sans_lien") else [retombees[i]]) + rendus[b]()
        if feuilles:
            h2, r2 = tiges(b, feuilles, 264)
            lignes += h2 + r2
        lignes += [ligne for e in feuilles for ligne in rendus[e]() if ligne]
        note = texte(ids[b].get("note")) or texte(ids[b].get("nom")) + (" — " + ", ".join(texte(ids[e].get("nom")) for e in feuilles) if feuilles else "")
        groupes.append(groupe_motion(etapes_b[b], note, [ligne for ligne in lignes if ligne]))
        marques.append(etapes_b[b])
    if err:
        return None, 0, 0, err

    bas = (312 if any(enfants.get(b) for b in branches) else 184) + 56 + 40
    statique = []
    if props:
        utilisees = {p["type"] for p in props}
        titres = spec.get("legende") or {}
        elements = [("ligne", texte(titres.get("action")) or "Action", FLECHES["requete"])]
        if "reponse" in utilisees:
            elements.append(("ligne", texte(titres.get("blocage")) or "Impasse", FLECHES["reponse"]))
        if "butin" in utilisees:
            elements.append(("ligne", texte(titres.get("butin")) or "Résultat", FLECHES["butin"]))
        lignes, x_fin = legende(bas, elements, slug)
        if x_fin > 912:
            err("Légende trop longue pour une ligne. Raccourcis les libellés de « legende ».")
        statique += lignes
        bas += 32
    hauteur, nb = arrondi4(bas + 24), verifier_budget(marques, err)
    if err:
        return None, 0, 0, err
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(groupes + statique)), hauteur, nb, err


# ---------------------------------------------------------------- chronologie, matrice, cascade


def chronologie(slug, spec, err):
    """Axe temporel : la position d'un événement est proportionnelle au temps, les longues attentes sont coupées."""
    evenements = liste(spec.get("evenements"), "evenements", err, 2, 7)
    periodes = spec.get("periodes") or []
    pauses = spec.get("pauses") or []
    if not isinstance(periodes, list) or any(not isinstance(p, dict) for p in periodes) or not isinstance(pauses, list):
        err("« periodes » et « pauses » doivent être des listes.")
        return None, 0, 0, err
    try:
        debut, fin = float(spec.get("debut") or 0), float(spec.get("fin"))
        if fin <= debut:
            raise ValueError
    except (TypeError, ValueError):
        err("« debut » et « fin » doivent délimiter l'axe (fin > debut).")
        return None, 0, 0, err
    x0, x1, pause_px = 80, 920, 56
    coupes = []
    for p in pauses:
        try:
            a, b = float(p.get("de")), float(p.get("a"))
        except (TypeError, ValueError, AttributeError):
            err("Chaque « pause » exige « de » et « a » (temps sur l'axe).")
            continue
        if not debut < a < b < fin:
            err(f"Pause {a} → {b} : elle doit tenir dans l'axe ({debut} à {fin}).")
            continue
        coupes.append((a, b))
    coupes.sort()
    if any(coupes[i][1] > coupes[i + 1][0] for i in range(len(coupes) - 1)):
        err("Les pauses se chevauchent.")
        return None, 0, 0, err

    def heure(v):
        return float(v)

    bornes = [debut] + [v for c in coupes for v in c] + [fin]
    duree_utile = sum(bornes[i + 1] - bornes[i] for i in range(0, len(bornes), 2))
    segments, x = [], x0
    for i in range(0, len(bornes), 2):
        largeur = round((x1 - x0 - len(coupes) * pause_px) * (bornes[i + 1] - bornes[i]) / duree_utile)
        segments.append((bornes[i], bornes[i + 1], x, x + largeur))
        x += largeur + pause_px

    def position(t):
        for t0, t1, sx0, sx1 in segments:
            if t0 - 1e-9 <= t <= t1 + 1e-9:
                return round(sx0 + (sx1 - sx0) * (t - t0) / (t1 - t0))
        return None

    y_base = 144
    n_periodes = len(periodes)
    y_des = y_base + 12 + n_periodes * 20
    infos, vus = [], set()
    for i, e in enumerate(evenements):
        cle = f"événement {i + 1}"
        titre, texte_e = texte(e.get("titre")), texte(e.get("texte"))
        if not titre:
            err(f"{cle} : « titre » manquant.")
        if texte_e and len(texte_e) * 5.58 > 360:
            err(f"{cle} : le texte « {texte_e} » est trop long ({len(texte_e)} caractères, 64 maximum).")
        try:
            t = heure(e.get("t"))
        except (TypeError, ValueError):
            err(f"{cle} : il faut un temps « t » sur l'axe.")
            continue
        x_e = position(t)
        if x_e is None:
            err(f"{cle} : t={t} tombe dans une pause de l'axe. Déplace-le ou retire la pause.")
            continue
        if t in vus:
            err(f"{cle} : deux événements au même instant (t={t}).")
        vus.add(t)
        cote = e.get("cote") or ("dessus" if i % 2 == 0 else "dessous")
        if cote not in ("dessus", "dessous"):
            err(f"{cle} : « cote » vaut dessus ou dessous.")
            cote = "dessus"
        infos.append({"t": t, "x": x_e, "titre": titre, "texte": texte_e, "focal": bool(e.get("focal")), "cote": cote,
                      "note": texte(e.get("note")) or " — ".join([titre] + ([texte_e] if texte_e else []))})
    infos.sort(key=lambda i: i["t"])
    for cote in ("dessus", "dessous"):
        meme_cote = [i for i in infos if i["cote"] == cote]
        for a, b in zip(meme_cote, meme_cote[1:]):
            la = max(largeur_sans(a["titre"]), len(a["texte"]) * 5.58) / 2 + 6
            lb = max(largeur_sans(b["titre"]), len(b["texte"]) * 5.58) / 2 + 6
            if b["x"] - a["x"] < la + lb + 16:
                err(f"Les libellés de « {a['titre']} » et « {b['titre']} » se chevauchent : mets l'un « cote: dessus » et l'autre « cote: dessous », ou éloigne leurs instants.")
    if sum(i["focal"] for i in infos) > 1:
        err("Un seul événement focal (« focal: true »).")
    barres = []
    for p in periodes:
        try:
            a, b, libelle = float(p.get("de")), float(p.get("a")), etiquette(p.get("libelle") or "", "libellé de période", err, maxi=48)
        except (TypeError, ValueError):
            err("Chaque période a besoin de « de », « a » (temps sur l'axe) et « libelle ».")
            continue
        xa, xb = position(a), position(b)
        if xa is None or xb is None or xb <= xa:
            err(f"Période « {libelle} » : ses bornes doivent tenir sur l'axe, dans l'ordre, hors des pauses.")
            continue
        barres.append({"xa": xa, "xb": xb, "libelle": libelle, "focal": bool(p.get("focal")), "etape": p.get("etape"),
                       "note": texte(p.get("note")) or libelle})
    if sum(b["focal"] for b in barres) > 1:
        err("Une seule période focale (« focal: true »).")
    if err or not infos:
        return None, 0, 0, err

    statique = [texte_svg(40, 40, f"TEMPS · {texte(spec.get('unite')) or 'durée'}", 8, MONO, SOURD, None, espacement="0.18em")]
    for t0, t1, sx0, sx1 in segments:
        statique.append(f'<line x1="{sx0}" y1="{y_base}" x2="{sx1}" y2="{y_base}" stroke="rgba(218,218,218,0.30)" stroke-width="1"/>')
    for a, b in coupes:
        c = position(b) - pause_px // 2
        statique += [f'<line x1="{c - 5}" y1="{y_base + 6}" x2="{c + 1}" y2="{y_base - 6}" stroke="{SOURD}" stroke-width="1"/>',
                     f'<line x1="{c + 3}" y1="{y_base + 6}" x2="{c + 9}" y2="{y_base - 6}" stroke="{SOURD}" stroke-width="1"/>']
    marques_temps = [(m.get("t"), texte(m.get("libelle"))) for m in spec.get("marques") or [] if isinstance(m, dict)]
    y_axe = (y_des + 72 if any(i["cote"] == "dessous" for i in infos) else y_des) + 24

    def libelle_temps(t, libelle, couleur=SOURD):
        x_t = position(heure(t))
        if x_t is None or not libelle:
            return []
        ancre, tx = "middle", x_t
        if x_t - len(libelle) * 2.72 < 40:
            ancre, tx = "start", max(40, x_t - 8)
        elif x_t + len(libelle) * 2.72 > 920:
            ancre, tx = "end", min(920, x_t + 8)
        return [texte_svg(tx, y_axe, libelle, 8, MONO, couleur, ancre, espacement="0.04em")]

    for t, libelle in marques_temps:
        statique += libelle_temps(t, libelle)
    groupes, marques_list = [], []
    etapes_periodes = {}
    for k, b in enumerate(barres):
        etape = int(b["etape"]) if isinstance(b["etape"], int) else next((i + 1 for i, e in enumerate(infos) if e["t"] == float(periodes[k].get("de"))), 1)
        etapes_periodes[k] = etape
    for k, b in enumerate(barres):
        y = y_base + 12 + k * 20
        couleur = ACCENT if b["focal"] else "rgba(218,218,218,0.30)"
        lignes = [f'<rect x="{b["xa"]}" y="{y}" width="{b["xb"] - b["xa"]}" height="16" rx="3" fill="{TINT_ACCENT if b["focal"] else "rgba(218,218,218,0.10)"}" stroke="{couleur}" stroke-width="1"/>']
        if b["xb"] - b["xa"] >= largeur_mono(b["libelle"]) + 16:
            lignes.append(texte_svg((b["xa"] + b["xb"]) // 2, y + 11, b["libelle"], 8, MONO, ACCENT if b["focal"] else SOURD, "middle", espacement="0.06em"))
        else:
            lignes.append(texte_svg(b["xb"] + 8, y + 11, b["libelle"], 8, MONO, ACCENT if b["focal"] else SOURD, None, espacement="0.06em"))
        groupes.append(groupe_motion(etapes_periodes[k], b["note"], lignes))
        marques_list.append(etapes_periodes[k])
    for i, e in enumerate(infos):
        couleur = ACCENT if e["focal"] else ENCRE
        lignes = [f'<line x1="{e["x"]}" y1="{y_base - 6}" x2="{e["x"]}" y2="{y_base + 6}" stroke="{SOURD}" stroke-width="1"/>',
                  f'<circle cx="{e["x"]}" cy="{y_base}" r="{6 if e["focal"] else 4}" fill="{couleur}"/>']
        if e["cote"] == "dessus":
            lignes.append(f'<line x1="{e["x"]}" y1="{y_base - 26}" x2="{e["x"]}" y2="{y_base - 8}" stroke="{SOURD}" stroke-width="0.8"/>')
            y_t, y_x = y_base - 52, y_base - 36
        else:
            lignes.append(f'<line x1="{e["x"]}" y1="{y_base + 8}" x2="{e["x"]}" y2="{y_des + 12}" stroke="{SOURD}" stroke-width="0.8"/>')
            y_t, y_x = y_des + 40, y_des + 56
        largeur = max(largeur_sans(e["titre"]), len(e["texte"]) * 5.58) / 2
        ancre, tx = "middle", e["x"]
        if e["x"] - largeur < 40:
            ancre, tx = "start", max(40, e["x"] - 10)
        elif e["x"] + largeur > 920:
            ancre, tx = "end", min(920, e["x"] + 10)
        lignes.append(texte_svg(tx, y_t, e["titre"], 12, SANS, couleur, ancre, gras=600))
        if e["texte"]:
            lignes.append(texte_svg(tx, y_x, e["texte"], 9, MONO, SOURD, ancre))
        lignes += libelle_temps(e["t"], texte(e.get("en")) or _affiche(e["t"], debut), ACCENT if e["focal"] else SOURD)
        groupes.append(groupe_motion(i + 1, e["note"], lignes))
        marques_list.append(i + 1)
    hauteur, nb = arrondi4(y_axe + 32), verifier_budget(marques_list, err)
    if err:
        return None, 0, 0, err
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(statique + groupes)), hauteur, nb, err


def _affiche(t, debut):
    ecart = float(t) - float(debut)
    return f"T0" if abs(ecart) < 1e-9 else f"+{ecart:g}"


NIVEAUX = {
    "oui": ("OUI", "rgba(218,218,218,0.10)", "rgba(218,218,218,0.30)", "", ENCRE),
    "partiel": ("PARFOIS", "rgba(218,218,218,0.02)", "rgba(218,218,218,0.22)", ' stroke-dasharray="4,3"', DOUX),
    "non": ("—", "none", REGLE, ' stroke-dasharray="4,3"', SOURD),
    "focal": ("CLÉ", TINT_ACCENT, ACCENT, "", ACCENT),
}


def matrice(slug, spec, err):
    """Grille croisée : lignes × colonnes, une case focale au plus ; chaque ligne se révèle à son étape."""
    colonnes = liste(spec.get("colonnes"), "colonnes", err, 2, 5)
    lignes = liste(spec.get("lignes"), "lignes", err, 2, 7)
    nc, nl = len(colonnes), len(lignes)
    x0, ecart = 232, 8
    lc = (920 - x0 - (nc - 1) * ecart) // nc
    noms_c, noms_l = [], []
    for j, c in enumerate(colonnes):
        nom, sous = texte(c.get("nom")), texte(c.get("sous"))
        if not nom:
            err(f"Colonne {j + 1} : « nom » manquant.")
        if nom and largeur_sans(nom, 11) > lc - 12:
            err(f"Colonne {j + 1} : « {nom} » est trop long pour une colonne de {lc}px ({int((lc - 12) / 6.6)} caractères maximum).")
        if sous and len(sous) * 4.96 > lc - 12:
            err(f"Colonne {j + 1} : le sous-titre « {sous} » est trop long ({int((lc - 12) / 4.96)} caractères maximum).")
        noms_c.append(nom)
    for i, l in enumerate(lignes):
        nom, sous = texte(l.get("nom")), texte(l.get("sous"))
        if not nom:
            err(f"Ligne {i + 1} : « nom » manquant.")
        if nom and largeur_sans(nom, 11) > x0 - 56:
            err(f"Ligne {i + 1} : « {nom} » est trop long pour la marge des libellés ({int((x0 - 56) / 6.6)} caractères maximum).")
        if sous and len(sous) * 4.96 > x0 - 48:
            err(f"Ligne {i + 1} : le sous-titre « {sous} » est trop long ({int((x0 - 48) / 4.96)} caractères maximum).")
        noms_l.append(nom)
    grille, focales = {}, 0
    for c in spec.get("cellules") or []:
        if not isinstance(c, dict):
            err("« cellules » : chaque élément doit être un tableau de clés.")
            continue
        nom_l, nom_c = str(c.get("ligne") or ""), str(c.get("colonne") or "")
        if nom_l not in noms_l or nom_c not in noms_c:
            err(f"Cellule {nom_l} × {nom_c} : ligne ou colonne inconnue (utiliser leur « nom »).")
            continue
        if (nom_l, nom_c) in grille:
            err(f"Cellule {nom_l} × {nom_c} : déclarée deux fois.")
            continue
        niveau = str(c.get("niveau") or "oui")
        focal = bool(c.get("focal"))
        focales += focal
        if niveau not in NIVEAUX:
            err(f"Cellule {nom_l} × {nom_c} : « niveau » inconnu ({niveau}). Utiliser oui, partiel, non, ou « focal: true ».")
            niveau = "oui"
        valeur = texte(c.get("valeur")) or NIVEAUX[niveau][0]
        if len(valeur) * 5.58 > lc - 12:
            err(f"Cellule {nom_l} × {nom_c} : « {valeur} » est trop long pour une case de {lc}px ({int((lc - 12) / 5.58)} caractères maximum).")
        grille[nom_l, nom_c] = (valeur, "focal" if focal else niveau, texte(c.get("note")))
    if focales > 1:
        err(f"{focales} cases focales : une seule (« focal: true »).")
    if err or not noms_c or not noms_l:
        return None, 0, 0, err

    statique = [f'<line x1="{x0}" y1="100" x2="920" y2="100" stroke="{REGLE}" stroke-width="0.8"/>']
    for j, c in enumerate(colonnes):
        cx = x0 + j * (lc + ecart) + lc // 2
        statique.append(texte_svg(cx, 68, noms_c[j], 11, SANS, ENCRE, "middle", gras=600))
        if c.get("sous"):
            statique.append(texte_svg(cx, 84, texte(c.get("sous")), 8, MONO, SOURD, "middle"))
    groupes, marques = [], []
    for i, l in enumerate(lignes):
        y, contenu = 104 + i * 56, []
        statique.append(texte_svg(x0 - 16, y + 22, noms_l[i], 11, SANS, ENCRE, "end", gras=600))
        if l.get("sous"):
            statique.append(texte_svg(x0 - 16, y + 38, texte(l.get("sous")), 8, MONO, SOURD, "end"))
        note = [noms_l[i]]
        for j in range(nc):
            valeur, niveau, note_c = grille.get((noms_l[i], noms_c[j]), ("—", "non", ""))
            x = x0 + j * (lc + ecart)
            _, remplissage, trait, extra, couleur = NIVEAUX[niveau]
            contenu.append(f'<rect x="{x}" y="{y}" width="{lc}" height="48" rx="6" fill="{remplissage}" stroke="{trait}" stroke-width="1"{extra}/>')
            contenu.append(texte_svg(x + lc // 2, y + 28, valeur, 9, MONO, couleur, "middle", gras=600 if niveau in ("oui", "focal") else None))
            if niveau != "non":
                note.append(f"{noms_c[j]} : {note_c or valeur.lower()}")
        groupes.append(groupe_motion(i + 1, texte(l.get("note")) or " — ".join(note), contenu))
        marques.append(i + 1)
    bas = 104 + nl * 56 + 24
    utilisees = {v[1] for v in grille.values()}
    titres = spec.get("legende") or {}
    elements = [("boite", texte(titres.get(n)) or NIVEAUX[n][0].lower(), NIVEAUX[n][1:4]) for n in ("oui", "partiel", "focal") if n in utilisees]
    if elements:
        lignes, x_fin = legende(bas, elements, slug)
        if x_fin > 912:
            err("Légende trop longue pour une ligne. Raccourcis les libellés de « legende ».")
        statique += lignes
        bas += 32
    hauteur, nb = arrondi4(bas + 24), verifier_budget(marques, err)
    if err:
        return None, 0, 0, err
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(statique + groupes)), hauteur, nb, err


def couches(slug, spec, err):
    """Couches ordonnées : celle du haut d'abord, puis celle du dessous si la première ne répond pas."""
    bandes = liste(spec.get("couches"), "couches", err, 3, 6)
    x, l, h = 56, 864, 60
    groupes, marques, focales = [], [], 0
    for i, c in enumerate(bandes):
        cle = f"couche {i + 1}"
        nom, sous, tag = texte(c.get("nom")), texte(c.get("sous")), texte(c.get("tag"))
        index = texte(c.get("index") or f"{i + 1:02d}")
        if not nom:
            err(f"{cle} : « nom » manquant.")
        if len(index) > 4:
            err(f"{cle} : « index » tient en 4 caractères.")
        if nom and largeur_sans(nom, 14) > 400:
            err(f"{cle} : « {nom} » est trop long ({int(400 / 8.4)} caractères maximum).")
        ltag = int(round(len(tag) * 4.8 + 18)) if tag else 0
        fin_nom = x + 72 + (ltag + 16 if tag else 0) + largeur_sans(nom, 14)
        if sous and fin_nom + 32 + len(sous) * 5.58 > x + l - 16:
            err(f"{cle} : « {nom} » et son sous-titre « {sous} » ne tiennent pas ensemble sur la ligne. Raccourcis le sous-titre ({int((x + l - 16 - fin_nom - 32) / 5.58)} caractères).")
        focal = bool(c.get("focal"))
        focales += focal
        y, cy = 56 + i * h, 56 + i * h + h // 2
        lignes = [f'<rect x="{x}" y="{y}" width="{l}" height="{h}" rx="6" fill="{TINT_ACCENT if focal else "rgba(218,218,218,0.03)" if i % 2 == 0 else "none"}" stroke="{ACCENT if focal else "rgba(218,218,218,0.22)"}" stroke-width="{1 if focal else 0.8}"/>',
                  texte_svg(x + 16, cy + 4, index, 8, MONO, ACCENT if focal else SOURD, None, espacement="0.12em")]
        if tag:
            lignes += [f'<rect x="{x + 56}" y="{cy - 8}" width="{ltag}" height="16" rx="2" fill="none" stroke="rgba(218,218,218,0.22)" stroke-width="0.8"/>',
                       texte_svg(x + 56 + ltag // 2, cy + 3, tag, 7, MONO, DOUX, "middle", espacement="0.08em")]
        lignes.append(texte_svg(x + 72 + (ltag + 16 if tag else 0), cy + 5, nom, 14, SANS, ACCENT if focal else ENCRE, None, gras=600))
        if sous:
            lignes.append(texte_svg(x + l - 16, cy + 4, sous, 9, MONO, SOURD, "end"))
        groupes.append(groupe_motion(i + 1, texte(c.get("note")) or " — ".join([nom] + ([sous] if sous else [])), lignes))
        marques.append(i + 1)
    if focales > 1:
        err(f"{focales} couches focales : une seule (« focal: true »).")
    if err or not bandes:
        return None, 0, 0, err
    sens = texte(spec.get("sens"))
    statique = []
    if sens:
        statique += [texte_svg(40, 36, sens, 8, MONO, SOURD, None, espacement="0.18em"),
                     fleche(slug, [(28, 86), (28, 56 + (len(bandes) - 1) * h + h // 2)])]
    hauteur, nb = 56 + len(bandes) * h + 40, verifier_budget(marques, err)
    if err:
        return None, 0, 0, err
    return cadre(slug, hauteur, spec.get("titre") or slug, spec.get("description") or "", "\n".join(statique + groupes)), hauteur, nb, err


