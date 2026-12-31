# Prompts — fiches et schémas « Attaques AD »

Mode d'emploi : ouvrir une session à la racine du dépôt (`redfish-blog`), coller le **prompt de contexte (§0)** une fois,
puis coller un prompt d'attaque à la fois (§1). Un prompt = une fiche = un fichier `tools/attaques-ad/src/<slug>.yaml`.

L'ordre conseillé des lots est en fin de fichier (§2).

---

## 0. Prompt de contexte — à coller en premier

Tu rédiges des fiches pour l'onglet « Attaques AD » du blog RedFish (Hugo, page `/attaques-ad/`). Chaque fiche est un
fichier `tools/attaques-ad/src/<slug>.yaml` qui contient le texte de la fiche **et** la spécification d'un schéma animé
(dont la forme est choisie selon l'attaque : voir « Les autres formes »). Le schéma et la page sont générés à partir de ce
fichier : tu ne les écris jamais à la main.

### La chaîne

- `tools/attaques-ad/arborescence.yaml` — onglets et attaques. Déjà écrit, **ne pas le modifier**.
- `tools/attaques-ad/src/<slug>.yaml` — la fiche. **Le seul fichier que tu crées ou modifies.**
- `python3 tools/attaques-ad/build.py <slug>` — valide la spécification, génère `static/diagrams/<slug>.html`, lance les
  vérifications du skill `diagram-design` et produit deux captures : `tools/attaques-ad/apercus/<slug>-statique.png`
  (bureau) et `<slug>-mobile.png` (téléphone).
- Ne modifie jamais `build.py`, `gabarit.html`, le layout `layouts/shortcodes/ad-attaques.html` ni `static/diagrams/*`.

### Format du fichier

```yaml
nom: Nom affiché
accroche: >
  Deux ou trois phrases : ce que fait l'attaque et ce qu'on en tire.
diagramme:
  titre: Titre du schéma — son déclic
  description: >
    Une phrase longue qui décrit toute la séquence (lecteurs d'écran).
  acteurs:
    - {id: A, nom: Attaquant, sous: "poste offensif", tag: OPS, type: input}
    - {id: DC, nom: "Contrôleur AD", sous: "LDAP · KDC", tag: KDC, type: backend}
    - {id: SRV, nom: SRV01, sous: "cible · cifs", tag: CIBLE, type: cible}
  légende:                      # facultatif
    butin: "Texte de la légende pour l'accent"
    locale: "Texte de la légende pour les boucles"
  etapes:
    - {etape: 1, de: A, a: DC, message: "LDAP · REQUÊTE", type: requete, note: "description de l'étape 1"}
    - {etape: 1, de: DC, a: A, message: "RÉPONSE", type: reponse, rapproche: true, note: "…"}
    - {etape: 2, de: A, a: DC, message: "ÉCRITURE", encart: "une remarque en italique au-dessus de la flèche", note: "…"}
    - {etape: 3, local: A, message: "TRAITEMENT LOCAL", note: "…"}
    - etape: 4
      note: "description du fragment"
      fragment:
        operateur: ALT              # ALT (2 régions), OPT ou LOOP (1 région)
        gardes: ["[cas A]", "[cas B]"]
        regions:
          - [{etape: 5, local: A, message: "BRANCHE A", note: "…"}]
          - [{etape: 6, local: A, message: "BRANCHE B", note: "…"}]
sections:
  - titre: Pourquoi ça marche
    texte: >
      Un paragraphe. Markdown autorisé : **gras**, `code`.
    points:
      - "Une idée par puce. **Gras** pour le mot-clé en tête."
  - titre: Comment le détecter
    points:
      - "**4769** : …"
  - titre: Outils
    points:
      - "`commande`"
```

Clés d'une étape : `etape` (1 à N, sans trou) et `note` (toujours) ; puis **soit** un message (`de`, `a`, `message`,
`type` parmi `requete`, `reponse`, `http`, `butin`), **soit** une boucle (`local`, `message`), **soit** un `fragment`.
Facultatif : `encart` (texte en italique au-dessus, ou liste de 2 lignes), `rapproche: true` (colle la réponse à sa
demande), `note_lifeline: {acteur: DC, texte: "…"}` (remarque pointant une ligne de vie muette).

**Personnaliser une étape** (quatre primitives qui racontent autre chose que des flèches — à utiliser dès que le
mécanisme le justifie, c'est ce qui rend un schéma unique) :

| Clé | Ce qu'elle montre | Exemple | Limite |
|---|---|---|---|
| `charge` | **ce qui voyage** sur la flèche, un cadre sous l'étiquette | `charge: "scellé : clé du service"` | 40 caractères, doit tenir sous sa flèche |
| `etats` | **qui devient quoi** à cette étape, un cadre nommé sur la ligne de vie | `etats: [{acteur: DC, texte: "croit parler à un DC", focal: true}]` | 2 max par étape, 30 caractères, un seul `focal` |
| `refus: true` | le message est **rejeté** : trait interrompu, croix ✕, pas de flèche | le relais naïf avant la ruse | `requete` ou `reponse` seulement, pas de `charge` |
| `delai` | une **marque de temps** au-dessus du message | `delai: "×256"`, `"+10 ans"` | 12 caractères, chiffres et `+ × ≈ ~` |

`refus` s'accompagne de `légende.refus` (libellé de la croix, ex. `"Rejeté : signature SMB"`). Pour montrer *pourquoi*
une ruse est nécessaire, poser d'abord l'étape refusée (« RELAIS · MIC INTACT » ✕) puis la ruse qui passe.
Exemples complets : `kerberoasting` (charge + états), `dcsync`, `cve-2025-33073` (refus), `zerologon` (délai).

Types d'acteur : `input` (attaquant), `backend` (DC, CA, service), `cible`, `focal` (encadré accent), `option` (pointillé :
présent mais muet).

### Les autres formes

Toutes les fiches n'ont pas à être des séquences. Dans `diagramme:`, la clé `kind` choisit la forme la plus lisible pour
l'attaque ; absente, c'est la séquence. Dans ces formes, les étapes d'animation sont **attribuées automatiquement** (un
élément par rang) et les `note` sont facultatives ; un `type: butin` (ou `focal: true`) pose l'accent, une seule fois.

| `kind` | Pour quoi | Exemple à recopier |
|---|---|---|
| `flux` + `disposition: chaine` | des conditions à réunir, une recette d'étapes (les encarts expliquent chaque étape) | `esc1`, `esc4`, `sid-history` |
| `flux` + `disposition: grille` | un parcours avec une décision (losange, sorties OUI / NON) | `uac-bypass`, `badsuccessor` |
| `etapes` | une méthode ordonnée, hors dialogue réseau (3 à 7 étapes, une focale) | `ntdsdit`, `prt-theft` |
| `arbre` | un droit qui ouvre plusieurs portes, une portée (racine, 2 à 5 branches, feuilles facultatives, 9 nœuds maximum) | `genericall-utilisateur`, `gpo-abuse` |
| `chronologie` | le temps est l'argument (positions proportionnelles, `pauses` pour les attentes) | `krbtgt-double-reset` |
| `matrice` | croiser deux dimensions (2 à 5 colonnes, 2 à 7 lignes) | `kerberos-cles`, `password-spraying` |
| `couches` | un ordre de passage ou de secours (3 à 6 bandes) | `empoisonnement-llmnr` |

```yaml
diagramme:
  kind: flux                     # etapes, arbre, chronologie, matrice, couches
  disposition: chaine            # ou grille, pour flux
  titre: Titre du schéma — son déclic
  description: >
    Une phrase longue qui décrit tout le schéma (lecteurs d'écran).
  noeuds:                        # flux
    - {nom: "Une condition", sous: "détail technique", type: depart, encart: "une remarque en italique, à droite"}
    - {nom: "L'étape suivante", sous: "commande ou attribut", libelle: "PUIS", encart: "…"}
    - {nom: "Le résultat", type: butin, libelle: "DONNE", encart: "…"}
  liaisons: []                   # facultatif en chaîne (chaque nœud reçoit `libelle`, l'étiquette de sa flèche)
```

- `flux` chaîne : 3 à 7 nœuds, du haut en bas. `type` parmi `depart` (ovale), `etape`, `etat` (arrondi : une chaîne
  d'états devient une machine à états), `cible`, `blocage` (pointillé), `butin`. Nom ≤ 41 caractères, `sous` ≤ 53,
  `encart` ≤ 90 par ligne (1 ou 2 lignes), `libelle` ≤ 60.
- `flux` grille : chaque nœud a un `id`, une `colonne` (0 à 4, chemin principal de gauche à droite) et un `rang` (0 à 2,
  les sorties vers le bas) ; `liaisons: [{de, a, libelle, type}]`. Décision : `type: decision`, `nom` en liste de 1 à 2
  lignes courtes. Un nœud `blocage` se révèle après le chemin principal.
- `etapes` : `etapes: [{titre, description: [ligne 1, ligne 2], focal: true}]`. Titre ≤ 26 caractères, chaque ligne ≤ 26
  (19 avec 7 étapes). Exactement une `focal`.
- `arbre` : `noeuds: [{id, parent, nom, sous, focal: true}]`, le nœud sans `parent` est la racine (déclaré avant ses
  enfants) ; `fleches: [{de, a, libelle, type: butin, cote: cote}]` pour une action extérieure (`cote: cote` fait arriver
  la flèche par le bord qui lui fait face), `sans_lien: true` pour un nœud hors de l'arbre.
- `chronologie` : `debut`, `fin`, `unite`, `pauses: [{de, a}]`, `evenements: [{t, titre, texte, en: "+10 h", cote: dessus}]`,
  `periodes: [{de, a, libelle}]` (barres), `marques: [{t, libelle}]`.
- `matrice` : `colonnes` et `lignes` (`nom`, `sous`), `cellules: [{ligne, colonne, valeur, niveau: oui|partiel|non, focal: true}]`.
- `couches` : `sens` (texte au-dessus), `couches: [{index, nom, sous, tag, focal: true}]`.

### Règles de rédaction

- Français, ton factuel, phrases courtes. Le « on » narratif, pas de tutoiement.
- **`nom@domaine` : autorisé dans les commandes d'une fiche** (UPN Certipy `administrateur@domaine.lab`, cible
  Impacket `utilisateur@10.0.0.10`), car le rendu du shortcode est encadré par `<!--email_off-->` /
  `<!--/email_off-->` (Cloudflare ne réécrit rien entre ces marqueurs). Rester interdit dans le contenu markdown
  Hugo (articles) : là, Cloudflare le réécrit en lien d'obfuscation d'e-mail et casse l'affichage.
- **Commandes** : vérifier chaque drapeau dans la source officielle (wiki Certipy, README de l'outil, argparse
  Impacket) avant d'écrire ; ne jamais inventer une option. Placeholders : `domaine.lab`, `10.0.0.10` (DC),
  `utilisateur`/`motdepasse`, `administrateur`, `<hash>` ; CrackMapExec s'écrit `nxc` (NetExec).
- YAML : indentation en espaces uniquement ; dans un bloc `>` ou `|` toutes les lignes ont la même indentation (2 de plus
  que la clé) ; guillemets autour de toute valeur contenant `: ` ; pas de tabulation.
- Exactitude : si le prompt marque un point « à vérifier », consulte la référence avant d'écrire. N'invente aucun numéro
  de CVE, d'événement ni d'option d'outil. En cas de doute, reste général.

### Concevoir le schéma

- Choisis la forme d'abord : une **séquence** quand l'attaque est un dialogue (qui parle à qui, dans quel ordre : relais,
  coercition, tickets) ; sinon l'une des autres formes du tableau ci-dessus.
- Pour une séquence : 2 à 5 acteurs. Au plus **12 flèches, 8 étapes, 12 éléments animés, 2 éléments par étape, 1 fragment,
  2 messages `butin`** (vise 1 : l'accent bleu marque le butin, rien d'autre).
- Récit : prérequis → action clé → butin → usage. Chaque étape apporte une idée nouvelle ; sinon, fusionner.
- Une étiquette `message` est courte et en capitales (`AS-REQ`, `LDAP · ÉCRITURE`). Un `encart` fait ≤ 55 caractères.
- Chaque `note` décrit l'étape pour un lecteur d'écran (répète l'étiquette et l'encart en clair).
- Une boucle s'étend **à droite** de sa ligne de vie : avec trois acteurs ou plus, ne pas mettre de boucle sur le
  dernier. La cible muette d'un fragment, ou un acteur qui ne participe pas, doit être en dehors du fragment.
- Exemples à recopier : `kerberoasting` (fragment ALT), `relais-ldap-rbcd` (trois lignes de vie, relais),
  `rbcd` (encart sur deux lignes), `silver-ticket` (acteur `option` + `note_lifeline`), `mitm6` (messages `http`).

### Boucle de travail

1. Lis l'exemple le plus proche, puis écris le YAML.
2. Lance `python3 tools/attaques-ad/build.py <slug>`.
3. Sur `[ERREUR]` ou `[ÉCHEC]` : lis chaque message, corrige **le YAML**, relance. Jamais le générateur.
4. Ouvre les deux captures et vérifie : rien ne chevauche (étiquettes, encarts, lignes de vie) ; l'étiquette d'un message
   qui traverse une ligne de vie ne la recouvre pas ; l'accent est sur le butin ; l'ordre de lecture est évident ; sur
   mobile la carte défile horizontalement. Nomme au moins un défaut et corrige-le en **changeant la structure**
   (raccourcir un texte, déplacer un encart, scinder), pas en tâtant.
5. Après 6 essais infructueux : retire la clé `diagramme`, garde le texte, et signale le blocage dans ton compte rendu.
6. Compte rendu final : chemin du fichier, nombre d'étapes, points vérifiés, points restant « à vérifier ».

### Erreurs fréquentes

| Message | Cause | Correction |
|---|---|---|
| YAML invalide — could not find expected `:` | Ligne d'un bloc `>` mal indentée | Indenter toutes les lignes du bloc pareil |
| caractères non autorisés (étiquette) | Esperluette, guillemet, accolade, barre oblique inverse | Garder lettres, chiffres, espace et `.·:/_+-=→←$` |
| Étiquette trop longue pour la flèche | Une ligne de vie passe au milieu | Raccourcir l'étiquette |
| Encart trop long / traverse la ligne de vie | Plus de ~55 caractères | Raccourcir, ou `encart:` en liste de 2 lignes |
| incompatible avec un encart | `rapproche: true` sur un message à encart | Retirer `rapproche` |
| Étapes non contiguës | Il manque une étape | Renuméroter de 1 à N |
| 2 éléments maximum par étape | Trop de flèches pour une étape | Répartir sur une autre étape |
| Pas d'encart sur une boucle à l'intérieur d'un fragment | La garde occupe l'espace | Mettre l'idée dans la garde ou la `note` |
| le fragment englobe la ligne de vie de X | Acteur muet entre les participants | Réordonner les acteurs |
| `<svg>` opens… ou autre échec du skill | Générateur, pas la fiche | Signaler, ne pas toucher à la sortie |
| … est trop long pour une boîte de N px | Nom ou sous-titre trop long (autre forme) | Raccourcir, ou passer le `nom` en liste de 2 lignes (grille) |
| la flèche traverse le nœud X (grille, arbre) | Un nœud sur le trajet | Changer sa `colonne` ou son `rang`, ou viser un autre bord avec `cote` |
| Les libellés de « A » et « B » se chevauchent (chronologie) | Deux événements proches, même côté | Mettre l'un `cote: dessus`, l'autre `cote: dessous`, ou écarter leurs instants |
| … éléments animés (2 maximum par étape) (grille) | Une fourche arrive en même temps que le chemin | Donner un `etape` explicite au nœud ou à la liaison de l'embranchement |

---

## 1. Prompts par attaque

> Ces prompts ont servi à écrire les 83 premières fiches et demandaient tous une **séquence**. Depuis, la forme est
> choisie par attaque (voir « Les autres formes ») et les 34 fiches ajoutées le 2026-12-17 (dont Azure & Entra ID)
> utilisent directement le bon `kind` : pour reprendre une fiche existante, lis son YAML avant de suivre le prompt.

Chaque bloc se colle tel quel. « Fort » = schéma complet (5 à 7 étapes) ; « moyen » = schéma plus simple (3 à 4 étapes).

### Kerberos

#### `diamond-ticket` — Diamond Ticket · moyen · Kerberos › Forges de tickets

- **Le fait.** On demande au KDC un TGT tout à fait légitime (pour notre propre compte), on le déchiffre avec la clé AES
  de `krbtgt`, on réécrit le PAC (nom, groupes, durées) et on le scelle de nouveau.
- **Pourquoi ça marche.** Comme le Golden Ticket, sauf que la plupart des champs restent ceux d'un vrai ticket émis par
  le KDC : la demande initiale (4768) existe, les durées sont cohérentes.
- **Prérequis / butin / portée.** Clé **AES** de `krbtgt` (le RC4 ne suffit pas : le PAC est signé avec les clés du KDC).
  Butin : un TGT pour n'importe qui. Portée : tout le domaine.
- **Détection / parade.** Échappe à la règle « 4769 sans 4768 » ; se voit en comparant le PAC des tickets aux données
  réelles de l'annuaire (groupes ou durées incohérents). Parade : réinitialiser `krbtgt` deux fois.
- **Outils.** Rubeus `diamond` (clé AES de `krbtgt`).
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `AS-REQ` puis `AS-REP` (A→DC, DC→A,
  rapproche) ; 2 boucle `RÉÉCRIRE LE PAC` (encart « le PAC est corrigé, puis scellé de nouveau ») ; 3 `TGS-REQ` /
  `TGS-REP` ; 4 `CIFS · ADMIN` (A→SRV, butin).
- **Vigilance.** Bien distinguer du Golden Ticket (TGT fabriqué de toutes pièces) : le Diamond part d'un TGT réel.

#### `overpass-the-hash` — Overpass-the-Hash (Pass-the-Key) · fort · Kerberos › Hash vers ticket

- **Le fait.** Avec le hash NTLM d'un compte, on fabrique soi-même la pré-authentification Kerberos (horodatage scellé
  avec ce hash) et on obtient un vrai TGT. Plus besoin du mot de passe.
- **Pourquoi ça marche.** Le hash NTLM **est** la clé Kerberos RC4 du compte. Le KDC ne voit pas la différence entre un
  client qui connaît son mot de passe et un client qui connaît son hash.
- **Prérequis / butin / portée.** Hash NTLM (ou clé AES : Pass-the-Key) d'un compte. Butin : un TGT, donc tout ce que
  le compte a le droit de faire, avec les avantages de Kerberos (délégations, pas de restrictions NTLM).
- **Détection / parade.** **4768** avec `etype` 0x17 (RC4) pour un compte qui possède une clé AES : signature d'un outil
  qui ne connaît que le hash. Parade : Credential Guard, désactivation de RC4, comptes « Protected Users ».
- **Outils.** Rubeus `asktgt /rc4:` ou `/aes256:`, Kekeo `tgt::ask`, Impacket `getTGT domaine/user -hashes`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `AS-REQ` (A→DC, encart « l'horodatage
  est scellé avec le hash : pas besoin du mot de passe ») ; 2 `AS-REP · TGT` (DC→A, butin, rapproche) ; 3 `TGS-REQ` /
  `TGS-REP` ; 4 `CIFS` (A→SRV).
- **Vigilance.** Dans le texte : la différence avec Pass-the-Hash (NTLM, pas de TGT) et avec Pass-the-Ticket
  (ticket volé, ici ticket fabriqué depuis un hash).

### Délégations

#### `delegation-contrainte` — Délégation contrainte classique · fort · Délégations › Délégation contrainte (S4U)

- **Le fait.** Un compte de service est autorisé par l'administrateur à agir au nom des utilisateurs vers une liste de
  services (`msDS-AllowedToDelegateTo`). En compromettant ce compte, on obtient un ticket d'administrateur pour les
  services listés.
- **Pourquoi ça marche.** C'est l'admin qui a coché la case `TrustedForDelegation`. Avec `TrustedToAuthForDelegation`
  (transition de protocole), le service peut demander lui-même un ticket pour n'importe quel utilisateur sans connaître
  son mot de passe.
- **Prérequis / butin / portée.** Clé ou mot de passe d'un compte `TrustedForDelegation`. Butin : ticket pour les
  services autorisés seulement (souvent un serveur de fichier, un serveur web, ou `ldap`/`cifs` sur un serveur d'admin).
- **Détection / parade.** **4769** avec options S4U (`0x40810000`), 4771 ; énumération régulière des comptes avec
  `findDelegation`. Parade : comptes gMSA, retirer les délégations inutiles, comptes « sensibles » (`NOT_DELEGATED`).
- **Outils.** Impacket `findDelegation`, `getST -impersonate administrateur -spn cibles/srv01 -hashes` ; Rubeus `s4u`.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « compte svc-web compromis »), `Contrôleur AD`, `SRV01` (cible du SPN
  autorisé). Déroulé : 1 boucle `COMPROMETTRE SVC-WEB` (encart « mot de passe ou clé du compte délégataire ») ;
  2 `S4U2SELF` / `TICKET ADMIN → MOI` ; 3 `S4U2PROXY` (encart « le KDC vérifie msDS-AllowedToDelegateTo : le SPN y
  est ») / `TICKET ADMIN → SRV01` (butin) ; 4 `CIFS · ADMIN`.
- **Vigilance.** Différence avec le RBCD : ici la liste est portée par le **compte qui délègue**, là-bas par la **cible**.

#### `s4u2self` — S4U2Self · fort · Délégations › Délégation contrainte (S4U)

- **Le fait.** Tout compte qui porte un SPN peut demander au KDC un ticket « pour n'importe quel utilisateur, vers
  lui-même ». Avec le compte machine d'un serveur, on obtient un ticket d'administrateur **pour ce serveur**.
- **Pourquoi ça marche.** Un compte machine est un service. Sans transition de protocole, le ticket n'est pas
  transmissible, mais il suffit pour accéder à la machine elle-même.
- **Prérequis / butin / portée.** Clé d'un compte à SPN (compte machine le plus souvent). Butin : accès au serveur en
  tant que n'importe quel utilisateur, administrateur compris. Portée : ce serveur seulement.
- **Détection / parade.** **4769** S4U2Self : étiquette d'utilisateur demandé différente du compte demandeur, etype 0x12.
  Parade : depuis novembre 2022, le KDC refuse S4U2Self pour les comptes marqués « sensibles » : bien les marquer.
- **Outils.** Rubeus `s4u /self /impersonateuser:administrateur /altservice:cifs/srv01`, Impacket `getST -self`.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « clé de SRV01$ »), `Contrôleur AD`, `SRV01`. Déroulé : 1 `S4U2SELF`
  (A→DC, encart « un compte machine est un service ») ; 2 `TICKET ADMIN → SRV01` (DC→A, butin) ; 3 `CIFS · ADMIN`
  (A→SRV). Trois étapes.
- **Vigilance.** Bien dire que ça ne donne pas le domaine, seulement la machine du compte utilisé.

#### `delegation-non-contrainte` — Délégation non contrainte · moyen · Délégations › Délégation non contrainte

- **Le fait.** Un serveur en délégation non contrainte (`TrustedForDelegation`, sans liste) conserve en clair, dans
  LSASS, le TGT de quiconque s'authentifie chez lui en Kerberos. On y récupère les TGT de tous, y compris des admins.
- **Pourquoi ça marche.** Pour pouvoir redéléguer plus tard, le protocole joint le TGT du client à la demande.
- **Prérequis / butin / portée.** Administration du serveur en délégation. Butin : TGT des utilisateurs qui passent,
  donc le domaine si un admin passe. Classique : PrinterBug pour faire passer le **contrôleur de domaine** lui-même
  (son TGT permet DCSync).
- **Détection / parade.** Connexions Kerberos inhabituelles vers le serveur en délégation, et 4769 pour un compte
  qui n'a aucune raison de s'y connecter. Parade : retirer la case, traiter ces serveurs comme Tier 0, marquer les
  comptes privilégiés « sensibles ».
- **Outils.** Impacket `findDelegation`, `MonitorSocket`/`Rubeus monitor /interval:1` pour capturer les TGT.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « sur SRV-DELEG »), `Contrôleur AD`, `SRV-DELEG` (`cible`).
  Déroulé : 1 `PRINTERBUG` (A→DC) ; 2 `AP-REQ · TGT JOINT` (DC→SRV-DELEG, encart « le TGT du DC voyage, en clair ») ;
  3 boucle `SURVEILLER LSASS` ; 4 `TGS-REQ · TGT DU DC` (A→DC, butin).
- **Vigilance.** À vérifier : le numéro d'événement de détection (ne pas en inventer). L'ordre des acteurs doit éviter
  qu'une ligne de vie muette soit prise dans un fragment.

### Certificats (ADCS)

#### `esc2-esc3` — ESC2 & ESC3 · moyen · Certificats › Modèles de certificat

- **Le fait.** ESC2 : un modèle à l'EKU « Any Purpose » ou sans EKU sert à tout, dont l'authentification client.
  ESC3 : un modèle à l'EKU « Certificate Request Agent » (agent d'inscription) permet de demander des certificats **au
  nom d'autres personnes**.
- **Pourquoi ça marche.** L'EKU d'un certificat est le seul garde-fou du KDC sur l'usage. Trop large, il n'interdit rien.
- **Prérequis / butin / portée.** Droit d'inscription sur le modèle, pour un compte ordinaire. Butin : certificat de
  l'administrateur, donc son TGT.
- **Détection / parade.** Audit des modèles (`certipy find -vulnerable`, Locksmith). Parade : un EKU précis par modèle,
  approbation obligatoire, droits d'inscription resserrés.
- **Outils.** Certipy `req`, `auth`.
- **Diagramme (ESC3, scénario 1).** Acteurs : A `Attaquant`, `CA d'entreprise`, `Contrôleur AD`. Déroulé :
  1 `CSR · CERTIFICAT D'AGENT` / `CERTIFICAT AGENT` (A→CA, CA→A, rapproche) ; 2 `CSR AU NOM DE L'ADMIN`
  (A→CA, type `http`, encart « la demande est signée par l'agent, pas par l'admin ») ; 3 `CERTIFICAT ADMIN` (CA→A) ;
  4 `AS-REQ · PKINIT` / `AS-REP · TGT ADMIN` (butin).
- **Vigilance.** Bien séparer ESC2 (EKU trop large) et ESC3 (agent d'inscription) dans le texte.

#### `esc4` — ESC4 · fort · Certificats › Modèles de certificat

- **Le fait.** On n'a aucun droit d'inscription spécial, mais un droit d'écriture sur **l'objet « modèle »** dans
  l'annuaire. On rend le modèle vulnérable (ESC1), on demande le certificat, puis on restaure le modèle.
- **Pourquoi ça marche.** Un modèle de certificat est un objet Active Directory comme un autre : `GenericWrite`,
  `GenericAll`, `WriteOwner`, `WriteDACL` dessus s'obtiennent par les mêmes chemins que partout ailleurs.
- **Prérequis / butin / portée.** Droit d'écriture sur un modèle. Butin : certificat de l'administrateur.
- **Détection / parade.** **5136** sur un objet de classe `pKICertificateTemplate` (changement de `msPKI-Certificate-
  Name-Flag`), suivi d'un 4887. Parade : droits d'administration des modèles réservés au PKI Tier 0.
- **Outils.** Certipy `template` (modifie puis restaure), puis `req` et `auth`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `CA d'entreprise`. Déroulé : 1 `LDAP · MODIFIER LE MODÈLE`
  (A→DC, encart « activer « le nom est fourni par l'inscrit » ») ; 2 `CSR · SAN = UPN ADMIN` (A→CA, `http`, butin) ;
  3 `CERTIFICAT ADMIN` (CA→A) ; 4 `LDAP · RESTAURER` (A→DC).
- **Vigilance.** Les étapes 1 et 4 vont vers le DC, la demande de certificat vers la CA : garder cet ordre d'acteurs
  (A, DC, CA) pour que chaque flèche reste lisible.

#### `esc6` — ESC6 · moyen · Certificats › Modèles de certificat

- **Le fait.** Si la CA a le drapeau `EDITF_ATTRIBUTESUBJECTALTNAME2`, elle accepte un SAN fourni par l'inscrit dans
  **n'importe quelle** demande, quel que soit le modèle. Effet d'ESC1 sur tous les modèles.
- **Pourquoi ça marche.** C'est un réglage global de la CA, hérité de Windows 2000, qu'aucun modèle ne peut compenser.
- **Prérequis / butin / portée.** Droit d'inscription sur un modèle quelconque (souvent `User`). Butin : certificat de
  l'administrateur.
- **Détection / parade.** `certipy find` signale le drapeau. Parade : retirer le drapeau, redémarrer le service CA.
- **Outils.** Certipy `req -ca … -template User -upn …`.
- **Diagramme.** Acteurs : A `Attaquant`, `CA d'entreprise`, `Contrôleur AD`. Déroulé : 1 boucle `DRAPEAU CA : SAN
  LIBRE` (encart « un réglage global, aucun modèle ne compense ») ; 2 `CSR · SAN = UPN ADMIN` (A→CA, butin, encart
  « n'importe quel modèle ») ; 3 `CERTIFICAT ADMIN` (CA→A, rapproche) ; 4 `AS-REQ · PKINIT` / `AS-REP · TGT ADMIN`.
- **Vigilance.** À vérifier : le comportement après les mises à jour de mai 2022 (le SAN reste accepté sur certaines
  demandes, notamment de renouvellement). Rester prudent dans la formulation.

#### `esc15` — ESC15 · moyen · Certificats › Modèles de certificat

- **Le fait.** Les modèles « Schema Version 1 », hérités de Windows 2000, ignorent plusieurs protections ajoutées aux
  versions 2 et 3 (notamment la gestion des stratégies d'application). Combinés à des conditions d'ESC1, ils redonnent
  un certificat au nom de l'admin.
- **Pourquoi ça marche.** Les restrictions qui s'appuient sur les champs des versions 2 et 3 ne s'appliquent pas.
- **Prérequis / butin / portée.** Droit d'inscription sur un modèle Schema V1. Butin : certificat de l'administrateur.
- **Détection / parade.** Lister les modèles avec `msPKI-Template-Schema-Version` à 1 et leurs droits. Parade :
  supprimer les modèles V1 inutilisés, resserrer les droits.
- **Outils.** Certipy (`find` signale les modèles V1).
- **Diagramme.** Acteurs : A `Attaquant`, `CA d'entreprise`, `Contrôleur AD`. Déroulé : 1 `GET /CERTSRV` /
  `MODÈLE SCHÉMA V1` (encart « les protections des versions 2 et 3 manquent ») ; 2 `CSR · SAN = UPN ADMIN` (A→CA,
  butin) ; 3 `CERTIFICAT ADMIN` ; 4 `AS-REP · TGT ADMIN`.
- **Vigilance.** À vérifier avant d'écrire : mécanisme exact (article « ESC15 », 2025). Ne pas inventer de drapeau.

#### `esc8` — ESC8 · fort · Certificats › Relais vers la CA

- **Le fait.** L'interface web d'inscription de la CA accepte l'authentification NTLM. On force une machine à
  s'authentifier chez nous et on relaie sa négociation vers cette interface : elle délivre un certificat **au nom de
  la victime**.
- **Pourquoi ça marche.** Côté CA, HTTP d'inscription sans TLS obligatoire ni protection étendue (EPA) : le relais NTLM
  fonctionne comme vers n'importe quel service HTTP.
- **Prérequis / butin / portée.** Une victime qu'on peut forcer à s'authentifier, un endpoint d'inscription HTTP
  accessible. Butin : certificat de la machine ou de l'utilisateur relayé, donc son identité.
- **Détection / parade.** **4886** avec un compte issu d'un hôte inattendu ; 4776 sur la CA. Parade : désactiver
  l'inscription HTTP ou imposer TLS + EPA, signer SMB et LDAP.
- **Outils.** `ntlmrelayx.py -t http://ca/certsrv/certfnsh.asp --adcs` ; Certipy `relay -target http://ca`.
- **Diagramme.** Reprendre la structure de `relais-ldap-rbcd`. Acteurs : `SRV02` `cible`, A `Attaquant` (sous : « relais
  NTLM »), `CA d'entreprise` (sous : « HTTP · enrollment »). Déroulé : 1 `COERCE` ; 2 `NEGOTIATE` / `NEGOTIATE · RELAYÉ` ;
  3 `CHALLENGE` ×2 ; 4 `AUTHENTICATE` / `AUTHENTICATE · RELAYÉ` ; 5 `CERTIFICAT SRV02` (CA→A, butin).
- **Vigilance.** Pas d'écriture LDAP ici : le butin est le certificat lui-même.

#### `esc11` — ESC11 · moyen · Certificats › Relais vers la CA

- **Le fait.** Même relais NTLM, mais vers l'interface RPC d'inscription de la CA (`ICPR`), lorsque la signature RPC
  n'est pas exigée. Résultat identique à ESC8 : un certificat au nom de la machine relayée.
- **Pourquoi ça marche.** Le endpoint RPC n'impose pas d'intégrité : l'authentification relaisée est acceptée telle quelle.
- **Prérequis / butin / portée.** Coercition d'une machine, CA avec RPC d'inscription non protégé. Butin : certificat de
  la victime.
- **Détection / parade.** Mêmes signaux qu'ESC8, avec du trafic RPC d'inscription vers la CA. Parade : imposer la
  signature RPC sur la CA (nom du réglage : à vérifier).
- **Outils.** `ntlmrelayx.py -t rpc://ca -rpc-mode ICPR -icpr-ca-name NOM-CA` ; Certipy `relay -target rpc://ca`.
- **Diagramme.** Acteurs : A `Attaquant`, `CA d'entreprise` (sous : « RPC · ICPR »), `SRV02` `cible`. Déroulé :
  1 `COERCE` (A→SRV02) ; 2 `NEGOTIATE` ×2 ; 3 `AUTHENTICATE` ×2 ; 4 `CERTIFICAT SRV02` (CA→A, butin). Quatre étapes.
- **Vigilance.** ESC11 et ESC8 aboutissent au même certificat : le texte doit dire ce qui les distingue (le
  protocole d'inscription visé, HTTP ou RPC).

#### `esc9` — ESC9 · fort · Certificats › Correspondance de certificats

- **Le fait.** Un modèle sans extension de sécurité (pas de SID dans le certificat) + une correspondance faible sur le
  DC : le KDC reconnaît le certificat par l'**UPN** qu'il porte. Avec un droit d'écriture sur un compte, on change son
  UPN en celui de l'admin, on demande un certificat, on s'authentifie, puis on remet l'UPN.
- **Pourquoi ça marche.** Sans SID dans le certificat, le KDC doit bien s'appuyer sur quelque chose : il prend l'UPN,
  et l'UPN se modifie par LDAP.
- **Prérequis / butin / portée.** `GenericWrite` (ou propriété) sur un compte, modèle avec `CT_FLAG_NO_SECURITY_EXTENSION`
  et `StrongCertificateBindingEnforcement` non strict. Butin : TGT de l'administrateur.
- **Détection / parade.** **5136** sur `userPrincipalName` (changement puis retour), 4768 PKINIT. Parade :
  `StrongCertificateBindingEnforcement = 2`, extension de sécurité activée partout.
- **Outils.** Certipy `req` puis `auth` ; modification de l'UPN par LDAP (BloodyAD, PowerView).
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `CA d'entreprise`. Déroulé : 1 `LDAP · UPN ← CELUI DE
  L'ADMIN` (A→DC, encart « on écrit sur un compte qu'on contrôle déjà ») ; 2 `CSR` / `CERTIFICAT SANS SID` (A→CA, CA→A) ;
  3 `AS-REQ · PKINIT` (A→DC, encart « sans SID, le KDC se fie à l'UPN ») ; 4 `AS-REP · TGT ADMIN` (DC→A, butin).
- **Vigilance.** À vérifier sur The Hacker Recipes (AD CS › correspondance de certificats) : conditions exactes des
  deux scénarios ESC9. Les conditions ESC9, ESC10 et ESC16 se recoupent : les décrire sans les confondre.

#### `esc10` — ESC10 · fort · Certificats › Correspondance de certificats

- **Le fait.** Même scenario qu'ESC9, mais la faiblesse est dans **les réglages du contrôleur de domaine**
  (`StrongCertificateBindingEnforcement`, `CertificateMappingMethods`), indépendamment du modèle.
- **Pourquoi ça marche.** Un DC qui n'applique pas la correspondance forte se fie à l'UPN du certificat, ou au nom
  du sujet, plutôt qu'au SID.
- **Prérequis / butin / portée.** Droit d'écriture sur un compte, DC mal réglé. Butin : TGT de l'administrateur.
- **Détection / parade.** Inventorier les valeurs des deux réglages sur tous les DC. Parade : `StrongCertificate-
  BindingEnforcement = 2` et retrait du mapping par UPN dans `CertificateMappingMethods`.
- **Outils.** Certipy (`find -stdout` montre les réglages), BloodyAD.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `CA d'entreprise`. Déroulé : 1 boucle `DC : CORRESPONDANCE
  FAIBLE` (encart « le DC se fie au nom, pas au SID ») ; 2 `LDAP · UPN ← CELUI DE L'ADMIN` (A→DC) ; 3 `CSR` /
  `CERTIFICAT` ; 4 `AS-REP · TGT ADMIN` (butin).
- **Vigilance.** À vérifier : les deux scénarios d'ESC10 et les valeurs de réglage exactes. Ne pas citer de valeur
  hexadécimale sans source.

#### `esc16` — ESC16 · fort · Certificats › Correspondance de certificats

- **Le fait.** L'extension de sécurité est désactivée **au niveau de la CA** : tous les certificats qu'elle émet
  sortent sans SID. Combiné à une correspondance faible, même chemin qu'ESC9 : changer un UPN, demander, s'authentifier.
- **Pourquoi ça marche.** Le réglage est global à la CA : aucun modèle ne peut ajouter le SID à la place.
- **Prérequis / butin / portée.** Droit d'écriture sur un compte, CA sans extension de sécurité, correspondance faible.
  Butin : TGT de l'administrateur.
- **Détection / parade.** `certipy find` signale l'absence d'extension de sécurité sur la CA. Parade : activer
  l'extension de sécurité sur la CA, appliquer la correspondance forte sur les DC.
- **Outils.** Certipy `req`, `auth`.
- **Diagramme.** Acteurs : A `Attaquant`, `CA d'entreprise`, `Contrôleur AD`. Déroulé : 1 boucle `CA SANS EXTENSION
  DE SÉCURITÉ` (encart « aucun certificat ne porte de SID ») ; 2 `LDAP · UPN ← CELUI DE L'ADMIN` (A→DC) ; 3 `CSR` /
  `CERTIFICAT` (A→CA, CA→A) ; 4 `AS-REP · TGT ADMIN` (DC→A, butin).
- **Vigilance.** Distinguer clairement : ESC9 (le **modèle** omet le SID), ESC16 (la **CA** l'omet pour tout le monde).

#### `certifried` — Certifried · fort · Certificats › Comptes et objets

- **Le fait.** Un compte machine peut modifier son propre `dNSHostName`. On le remplace par le nom d'hôte de la CA,
  on demande un certificat du modèle « Machine » : le SAN sort de l'attribut, et l'on reçoit un certificat **au nom de
  la CA**.
- **Pourquoi ça marche.** Le SAN d'un certificat machine est copié de `dNSHostName`, et rien n'empêche deux comptes
  d'avoir le même nom d'hôte.
- **Prérequis / butin / portée.** Créer ou contrôler un compte machine (`MachineAccountQuota`). Butin : certificat de
  la CA, donc pouvoir signer des certificats pour n'importe qui.
- **Détection / parade.** **5136** sur `dNSHostName` d'un compte machine ; 4887 pour un modèle Machine. Parade : mises à
  jour de mai 2022 (KB50017780) sur les DC et la CA, `MachineAccountQuota` à 0.
- **Outils.** `certipy req` après modification de l'attribut, puis `auth`.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « compte machine »), `Contrôleur AD`, `CA d'entreprise`. Déroulé :
  1 `LDAP · dNSHostName ← NOM DE LA CA` (A→DC, encart « le nom d'hôte n'est pas unique ») ; 2 `CSR · MODÈLE MACHINE`
  (A→CA) ; 3 `CERTIFICAT SAN = CA` (CA→A, butin) ; 4 boucle `SIGNER N'IMPORTE QUI`.
- **Vigilance.** Préciser que c'est corrigé depuis mai 2022 : l'intérêt est pédagogique et pour les parcs non patchés.

#### `shadow-credentials` — Shadow Credentials · fort · Certificats › Comptes et objets

- **Le fait.** On écrit dans `msDS-KeyCredentialLink` d'un compte notre propre clé publique. Le KDC accepte alors
  d'authentifier ce compte par PKINIT avec notre clé privée : on obtient son TGT sans jamais toucher à son mot de passe.
- **Pourquoi ça marche.** C'est le mécanisme normal de « Windows Hello Entreprise » : l'attribut liste les clés
  autorisées à se connecter, et il se modifie par LDAP.
- **Prérequis / butin / portée.** `GenericWrite`, `GenericAll` ou propriété du compte ; DC en 2016 ou plus. Butin : TGT
  du compte, et souvent son hash NTLM (récupéré du PAC). Portée : tout ce que le compte peut faire.
- **Détection / parade.** **5136** sur `msDS-KeyCredentialLink` ; **4768** avec `Pre-AuthType` 15 (PKINIT) pour un
  compte sans carte à puce. Parade : auditer les droits d'écriture, Credential Guard.
- **Outils.** PyWhisker, Whisker (GhostPack), Certipy `shadow` puis `auth`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · msDS-KeyCredentialLink ← MA
  CLÉ` (A→DC, encart « on ajoute une clé, on ne change pas le mot de passe ») ; 2 `AS-REQ · PKINIT` (A→DC) ;
  3 `AS-REP · TGT DU COMPTE` (DC→A, butin, rapproche) ; 4 `CIFS` (A→SRV).
- **Vigilance.** Mentionner la limite : ne marche pas pour les comptes « Protected Users » ni sans schéma 2016.

#### `esc17` — ESC17 · fort · Certificats › Comptes et objets

- **Le fait.** ESC17 est la plus récente de la famille (rendue publique en 2025-2026). Elle mène à l'exécution de code
  sur des clients **WSUS en HTTPS** : un certificat indûment obtenu sert à se faire passer pour le serveur de mise à jour.
- **Démarche imposée.** Avant d'écrire, documente-tois et cite tes sources en fin de fiche (section « Sources ») :
  la conférence Troopers 2026 (« Using ADCS to Attack HTTPS-Enabled WSUS Clients ») et l'article Fenrisk
  (« Reviving GLPI Agent Abuse with ESC17 »). Recherche web conseillée : `ESC17 ADCS WSUS`.
- **À établir.** Le défaut exact du modèle (drapeau, EKU, droits d'inscription), la chaîne d'exploitation, les outils,
  les événements de détection, la parade.
- **Diagramme.** À proposer une fois les faits établis. Piste : A `Attaquant`, `CA d'entreprise`, `Clients WSUS` —
  1 `CSR` / `CERTIFICAT SERVEUR` (butin) ; 2 `SE FAIRE PASSER POUR WSUS` ; 3 boucle côté clients `INSTALLER · EXÉCUTER`.
- **Vigilance.** Si les sources ne suffisent pas à établir un fait, écris-le comme non confirmé plutôt que de le deviner.

### Relais NTLM & coercition

#### `petitpotam` — PetitPotam · fort · Relais NTLM & coercition › Coercition

- **Le fait.** Un appel EFSRPC — avant le correctif, sans même s'identifier — fait ouvrir à la cible un chemin UNC
  de notre choix. Pour l'ouvrir, elle s'authentifique chez nous : son NTLM part dans notre filet.
- **Pourquoi ça marche.** La fonction ouvre le chemin au nom du service, pas de l'appelant : l'authentification vient
  de la machine elle-même, avec son compte machine.
- **Prérequis / butin / portée.** Avant le correctif d'août 2021 : aucun compte. Après : n'importe quel compte
  authentifié. Butin : une négociation NTLM de la cible, à casser ou à relayer.
- **Détection / parade.** **5145** sur `\\hôte\IPC$` et les canaux `efsrpc`/`lsarpc`, suivis d'une authentification
  sortante vers un hôte inattendu. Parade : correctif CVE-2021-36942, désactiver EFSRPC si inutile, signature SMB et LDAP.
- **Outils.** `PetitPotam.py`, `coercer`/CoercPlus (regroupe toutes les variantes).
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « partage UNC piégé »), `SRV02` `cible`. Déroulé :
  1 `EFSRPC · CHEMIN DE L'ATTAQUANT` (A→SRV02, encart « la cible ouvre le chemin toute seule ») ;
  2 `AUTHENTIFICATION NTLM` (SRV02→A, butin) ; 3 fragment ALT `[casser hors ligne]` / `[relayer]` avec les boucles
  `CRACK · NETNTLMV2` (étape 4) et `RELAIS · LDAP` (étape 5).
- **Vigilance.** C'est un **prérequis** d'attaque, pas une escalade : le dire explicitement.

#### `printerbug` — PrinterBug · fort · Relais NTLM & coercition › Coercition

- **Le fait.** Le service Spooler d'un serveur — en pratique surtout les contrôleurs de domaine — accepte qu'on lui
  demande de prévenir un hôte à chaque changement de file d'impression. Pour prévenir, il s'authentifie chez cet hôte.
- **Pourquoi ça marche.** L'appel `RpcRemoteFindFirstPrinterChangeNotification` (MS-RPRN) est ouvert à tout utilisateur
  authentifié, et la notification part avec le compte machine.
- **Prérequis / butin / portée.** N'importe quel compte du domaine, spooler actif sur la cible. Butin : l'authentification
  NTLM du **contrôleur de domaine** — de quoi enchaîner sur un relais LDAP puis DCSync.
- **Détection / parade.** **5145** (`spoolss`) puis 4776 pour un compte machine. Parade : arrêter et désactiver le
  Spooler sur les contrôleurs de domaine.
- **Outils.** `printerbug.py`, `SpoolSample.exe`, Rubeus.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Contrôleur AD` (sous : « spooler actif »). Déroulé :
  1 `MS-RPRN · NOTIFICATION` (A→DC, encart « le spooler prévient qui on lui dit ») ; 2 `AUTHENTIFICATION NTLM`
  (DC→A, butin) ; 3 `RELAIS · LDAP` (A→DC) ; 4 boucle `PUIS DCSYNC`.
- **Vigilance.** Ne pas promettre DCSync à partir du seul relais : c'est la suite classique, à formuler comme telle.

#### `dfscoerce-shadowcoerce` — DFSCoerce & ShadowCoerce · moyen · Relais NTLM & coercition › Coercition

- **Le fait.** Deux autres façons d'obtenir le même résultat : un appel MS-DFSNM (Coerce via DFS) ou FSSRPC (clichés
  instantanés) dont un paramètre est un chemin UNC contrôlé par l'attaquant.
- **Pourquoi ça marche.** Même schéma que PetitPotam : le service ouvre le chemin avec le compte machine.
- **Prérequis / butin / portée.** Un compte authentifié ; le rôle ou service concerné présent sur la cible. Butin :
  authentification NTLM de la cible.
- **Détection / parade.** **5145**, puis authentification sortante anormale. Parade : services inutiles arrêtés,
  signature SMB et LDAP.
- **Outils.** `dfscoerce.py`, `ShadowCoerce.py`, `coercer`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `SRV02` `cible`. Déroulé : 1 fragment ALT `[DFSCoerce · MS-DFSNM]` /
  `[ShadowCoerce · FSSRPC]` contenant les messages `NETRDFSREMOVESTDROOT` (A→SRV02, étape 2) et `ISSHADOWCOPIED`
  (A→SRV02, étape 3) ; 4 `AUTHENTIFICATION NTLM` (SRV02→A, butin).
- **Vigilance.** À vérifier : disponibilité réelle de chaque service (DFS, agent VSS de fichier) selon les rôles.

#### `privexchange` — PrivExchange · moyen · Relais NTLM & coercition › Coercition

- **Le fait.** Exchange permet à un utilisateur de s'abonner à des notifications « push » vers une URL de son choix.
  Le serveur Exchange va alors frapper cette URL **et s'y authentifier**, régulièrement, avec son compte machine.
- **Pourquoi ça marche.** Le serveur fait la demande à la place de l'utilisateur, avec son propre compte.
- **Prérequis / butin / portée.** Une boîte aux lettres. Butin : authentification NTLM du serveur Exchange — qui a
  les droits de réplication de l'annuaire, d'où DCSync par relais LDAP.
- **Détection / parade.** **4776** pour le compte machine d'Exchange depuis un hôte inhabituel ; abonnements EWS
  inhabituels. Parade : correctif de 2019 (validation de l'URL), signature LDAP, retrait des droits de réplication
  aux serveurs Exchange.
- **Outils.** `PrivExchange.py` puis `ntlmrelayx.py -t ldap://dc --escalate-user`.
- **Diagramme.** Acteurs : A `Attaquant`, `Exchange` (`backend`), `Contrôleur AD`. Déroulé : 1 `EWS · ABONNEMENT PUSH`
  (A→EXCH, type `http`, encart « l'URL de rappel pointe chez l'attaquant ») ; 2 `AUTHENTIFICATION NTLM` (EXCH→A,
  butin, encart « répété, tout seul, tant que l'abonnement existe ») ; 3 `RELAIS · LDAP` (A→DC).
- **Vigilance.** Deux encarts, sur deux acteurs différents : vérifier sur la capture qu'ils ne se superposent pas.

#### `webdav-webclient` — WebDAV & WebClient · fort · Relais NTLM & coercition › Relais

- **Le fait.** Plutôt que de faire s'authentifier la victime en SMB (souvent signé), on lui fait ouvrir un chemin
  HTTP : son service WebClient parle alors WebDAV avec notre serveur. Même relais, mais en HTTP — et possible depuis
  l'extérieur du segment.
- **Pourquoi ça marche.** Le service WebClient (bureaux Windows avec expérience utilisateur) est démarré à la demande
  et négocie NTLM sur HTTP.
- **Prérequis / butin / portée.** Une coercition (PetitPotam, PrinterBug…), WebClient présent sur la victime. Butin :
  authentification NTLM, à relayer vers LDAP ou une CA.
- **Détection / parade.** Service `WebClient` démarré sur un serveur ; requêtes `OPTIONS`/`PROPFIND` sortantes.
  Parade : désactiver WebClient partout où il ne sert pas.
- **Outils.** `ntlmrelayx.py` (sert le WebDAV et relaie), `PetitPotam.py -pipe`.
- **Diagramme.** Acteurs : `SRV02` `cible`, A `Attaquant` (sous : « WebDAV · relais »), `Contrôleur AD`. Déroulé :
  1 `COERCE · CHEMIN HTTP` (A→SRV02, encart « un chemin UNC en HTTP réveille WebClient ») ; 2 `PROPFIND` /
  `401 · NTLM` (SRV02→A, A→SRV02) ; 3 `AUTHENTIFICATION NTLM` (SRV02→A, butin) ; 4 `RELAIS · LDAP` (A→DC).
- **Vigilance.** Dire aussi la limite : WebClient n'existe pas sur Server Core, et le relais reste bloqué par
  LDAP signing.

#### `cve-2025-33073` — CVE-2025-33073 · fort · Relais NTLM & coercition › Relais

- **Le fait.** Une faille de la négociation NTLM sur SMB permet à un homme du milieu de faire tomber l'exigence de
  signature entre un client et un serveur — puis de relayer l'authentification vers ce serveur, qui croyait signer.
- **Pourquoi ça marche.** SPNEGO/NEGOEX négocie les protections en clair : positionné au milieu, on réécrit la
  négociation. Publiée en mai 2025.
- **Prérequis / butin / portée.** Position d'homme du milieu. Butin : session SMB sur un serveur qui exige la
  signature. Portée : ce que le compte relayé a le droit de faire.
- **Détection / parade.** À vérifier sur l'avis Microsoft : événements, versions touchées, et atténuations (mise à
  jour étendue de juillet 2025 sur la protection étendue de l'authentification).
- **Outils.** À établir par la recherche ; ne rien inventer.
- **Diagramme.** Acteurs : `SRV02` `cible`, A `Attaquant` (sous : « homme du milieu »), `SERVEUR` (`backend`, sous :
  « SMB · signature exigée »). Déroulé : 1 `NEGOTIATE` (SRV02→A) et `NEGOTIATE · SIGNATURE RETIRÉE` (A→SERVEUR) ;
  2 `CHALLENGE` ×2 ; 3 `AUTHENTICATE` ×2 ; 4 `SESSION SMB OUVERTE` (SERVEUR→A, butin).
- **Vigilance.** Fiche très visible : chaque affirmation doit venir de l'avis Microsoft ou d'un write-up cité.

#### `drop-the-mic` — Drop the MIC · moyen · Relais NTLM & coercition › Relais

- **Le fait.** Le message `AUTHENTICATE` de NTLM porte un code d'intégrité (MIC). En le retirant et en rétrogradant
  les drapeaux de la négociation, on relaye une session vers un serveur qui croit traiter un client sans MIC.
- **Pourquoi ça marche.** Les serveurs non corrigés acceptaient une session sans MIC (CVE-2019-1040), puis une
  rétrogradation silencieuse (CVE-2019-1166).
- **Prérequis / butin / portée.** Position de relais, serveurs d'époque non corrigés. Butin : session relayée vers
  LDAP, même signé.
- **Détection / parade.** Sessions NTLM sans MIC ; corrigés depuis 2019. Parade : mises à jour, LDAP signing.
- **Outils.** `ntlmrelayx.py --remove-mic`.
- **Diagramme.** Acteurs : `SRV02` `cible`, A `Attaquant` (sous : « relais »), `Contrôleur AD`. Déroulé :
  1 `AUTHENTICATE · AVEC MIC` (SRV02→A) ; 2 `AUTHENTICATE · SANS MIC` (A→DC, encart « le code d'intégrité et les
  drapeaux sont réécrits ») ; 3 `LDAP BIND OK` (DC→A, butin). Trois étapes.
- **Vigilance.** Corrigé depuis 2019 : le présenter comme historique et pédagogique.

#### `relais-exchange` — Relais NTLM vers Exchange · moyen · Relais NTLM & coercition › Relais

- **Le fait.** Exchange accepte NTLM sur ses services web (EWS, autodiscover, PowerShell). Une authentification
  relayée donne un accès à la boîte de la victime, ou à la console d'administration si l'on relaie un admin.
- **Pourquoi ça marche.** Même mécanique de relais, vers un service HTTP sans protection étendue.
- **Outils.** `ntlmrelayx.py -t https://exchange/autodiscover` (ou `/EWS/Exchange.asmx`).
- **Diagramme.** Acteurs : `SRV02` `cible`, A `Attaquant` (sous : « relais »), `Exchange` (`backend`, sous :
  « EWS · HTTP »). Déroulé : 1 `COERCE` ; 2 `NEGOTIATE` ×2 ; 3 `CHALLENGE` ×2 ; 4 `AUTHENTICATE` ×2 ;
  5 `ACCÈS À LA BOÎTE` (EXCH→A, butin).
- **Vigilance.** Conditions et détection : même liste qu'ESC8, appliquée à Exchange ; ne pas dupliquer inutilement.

### Empoisonnement réseau

#### `empoisonnement-llmnr` — LLMNR, NBT-NS & mDNS · fort · Empoisonnement réseau › Résolution de noms

- **Le fait.** Quand un nom ne se résout pas par DNS, Windows demande au voisinage : LLMNR, NBT-NS, mDNS. On répond
  « c'est moi » à la place du vrai serveur, et le poste s'authentifie chez nous.
- **Pourquoi ça marche.** Ces protocoles de secours n'ont aucune authentification : la première réponse l'emporte.
- **Prérequis / butin / portée.** Être sur le même segment réseau. Butin : un NetNTLMv2 à casser, ou une négociation
  à relayer.
- **Détection / parade.** Outils de détection d'empoisonnement ; **4776** depuis un hôte inattendu. Parade :
  désactiver LLMNR et NBT-NetBIOS par GPO, bloquer mDNS à la frontière, mots de passe solides.
- **Outils.** Responder, Inveigh.
- **Diagramme.** Deux acteurs : `Poste` `cible` (premier acteur), A `Attaquant` (sous : « Responder »). Déroulé :
  1 `LLMNR · QUI EST PARTAGE01` (Poste→A) ; 2 `MOI · PARTAGE01` (A→Poste, `reponse`, rapproche) ;
  3 `AUTHENTIFICATION NTLM` (Poste→A, butin) ; 4 fragment ALT `[casser hors ligne]` / `[relayer]` avec les boucles
  `CRACK · NETNTLMV2` (étape 5) et `RELAIS` (étape 6).
- **Vigilance.** Le hash NetNTLMv2 n'est **pas** le hash NTLM : c'est un défi scellé, à casser. Le dire.


#### `mitm6` — mitm6 · fort · Empoisonnement réseau › Résolution de noms

- **Le fait.** Windows préfère IPv6 pour le DNS dès qu'un routeur l'annonce. On annonce le nôtre en DHCPv6 : le poste
  nous prend pour serveur DNS. On ne répond qu'au nom `wpad`, le poste demande donc sa configuration proxy à
  l'attaquant, et s'authentifie chez lui.
- **Pourquoi ça marche.** DHCPv6 n'est pas signé, et Windows lui donne la priorité sur la configuration IPv4.
- **Prérequis / butin / portée.** Être sur le même segment réseau. Butin : une négociation NTLM, à relayer vers le
  LDAP du domaine (d'où RBCD).
- **Détection / parade.** Annonces DHCPv6 inattendues, requêtes WPAD vers un hôte inconnu. Parade : « DHCPv6 Guard »
  sur les commutateurs, IPv6 désactivé s'il n'est pas utilisé, WPAD désactivé.
- **Outils.** `mitm6.py`, puis `ntlmrelayx.py -t ldaps://dc -wh wpad.domaine.lab --add-computer`.
- **Diagramme.** Acteurs : `Poste` `cible`, A `Attaquant` (sous : « DHCPv6 · DNS »), `Contrôleur AD`. Déroulé :
  1 `DHCPv6 · DNS = ATTAQUANT` (A→Poste) ; 2 `DNS · WPAD ?` (Poste→A) ; 3 `WPAD = ATTAQUANT` (A→Poste,
  rapproche) ; 4 `HTTP GET /WPAD.DAT` (Poste→A, type `http`) ; 5 `AUTHENTIFICATION NTLM` (Poste→A, butin) ;
  6 `RELAIS · LDAP` (A→DC).
- **Vigilance.** Le relais vers LDAPS ne passe que si la liaison de canal LDAP n'est pas exigée : le préciser.

#### `adidns` — ADIDNS · moyen · Empoisonnement réseau › DHCP, DNS & proxy

- **Le fait.** Le DNS d'un domaine Active Directory est… Active Directory. Tout utilisateur authentifié peut y créer
  des enregistrements. On y inscrit le nôtre pour un nom que les postes cherchent, et ils viennent s'authentifier
  chez nous sans aucun empoisonnement sur le réseau.
- **Pourquoi ça marche.** Les enregistrements DNS sont des objets de l'annuaire (`dNSNode`), créables par LDAP.
- **Prérequis / butin / portée.** Un compte du domaine. Butin : une négociation NTLM pour chaque nom détourné.
- **Détection / parade.** **5136** sur des objets `dNSNode` (notamment le joker `*`). Parade : durcir les droits sur
  la zone, conserver la liste de blocage globale (elle bloque `wpad` et `isatap` par défaut).
- **Outils.** `dnstool.py` (krbtgt), PowerMad.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD` (sous : « DNS »), `Poste` `cible`. Déroulé :
  1 `LDAP · ENREGISTREMENT` (A→DC, encart « tout utilisateur peut écrire dans la zone ») ; 2 `DNS · WPAD ?`
  (Poste→DC) ; 3 `WPAD = ATTAQUANT` (DC→Poste, rapproche) ; 4 `AUTHENTIFICATION NTLM` (Poste→A, butin).
- **Vigilance.** À vérifier : le nom `wpad` est bloqué par défaut par la liste de blocage globale du DNS Windows.
  Le dire, et prendre un autre nom ou le joker `*` en exemple.

#### `wpad` — WPAD · moyen · Empoisonnement réseau › DHCP, DNS & proxy

- **Le fait.** Un poste cherche automatiquement un fichier `wpad.dat` pour configurer son proxy. Si l'on répond à sa
  place, tout son trafic HTTP passe par nous — et la première réponse `401` lui fait envoyer son NTLM.
- **Pourquoi ça marche.** La découverte automatique de proxy est active par défaut sur les postes.
- **Prérequis / butin / portée.** Répondre au nom `wpad` (empoisonnement LLMNR, mitm6, ADIDNS). Butin : le trafic
  web du poste et son NTLM.
- **Détection / parade.** Requêtes `wpad` vers un hôte inconnu. Parade : désactiver WPAD par GPO, bloquer le nom.
- **Outils.** Responder (serveur WPAD), mitm6.
- **Diagramme.** Deux acteurs : `Poste` `cible`, A `Attaquant` (sous : « proxy pirate »). Déroulé :
  1 `GET /WPAD.DAT` (Poste→A, type `http`) ; 2 `PAC · PROXY = ATTAQUANT` (A→Poste, `reponse`, rapproche) ;
  3 `TOUT LE TRAFIC HTTP` (Poste→A, butin) ; 4 `401 · NTLM` (A→Poste) puis `AUTHENTIFICATION` (Poste→A).
- **Vigilance.** WPAD n'est pas une attaque isolée : c'est la cible des trois techniques précédentes.

### Credentials

#### `dcsync` — DCSync · fort · Credentials › Réplication et base

- **Le fait.** On se fait passer pour un contrôleur de domaine auprès d'un vrai : on lui demande de nous répliquer les
  mots de passe. Il envoie les hashes de tous les comptes, `krbtgt` compris. Rien n'est écrit dans l'annuaire.
- **Pourquoi ça marche.** Le protocole de réplication (DRSUAPI) ne distingue pas un DC d'un compte qui possède
  simplement les droits `Replicating Directory Changes` et `Replicating Directory Changes All`.
- **Prérequis / butin / portée.** Ces deux droits (Domain Admins, mais aussi Exchange, certains comptes de
  sauvegarde). Butin : tous les hashes du domaine.
- **Détection / parade.** **4662** sur `ntds.dit` avec les droits de réplication, depuis un hôte qui n'est pas un DC ;
  alerte « DCSync » de Defender for Identity. Parade : retirer les droits en trop, les auditer, comptes « Protected
  Users », Credential Guard.
- **Outils.** `secretsdump.py -just-dc domaine/user`, mimikatz `lsadump::dcsync`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `DRSBIND` (A→DC, encart « un droit de
  réplication suffit : pas besoin d'être Domain Admin ») ; 2 `DRSGETNCCHANGES` (A→DC) ; 3 `TOUS LES HASHES`
  (DC→A, butin, rapproche) ; 4 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** Bien dire qu'aucune écriture n'a lieu dans l'annuaire : c'est ce qui rend l'attaque discrète.

#### `ntdsdit` — Extraction de ntds.dit · moyen · Credentials › Réplication et base

- **Le fait.** Avec un accès administrateur à un contrôleur de domaine (ou à sa sauvegarde), on copie la base
  `ntds.dit` et la ruche `SYSTEM`, puis on extrait tous les hashes hors ligne.
- **Pourquoi ça marche.** Les mots de passe de la base sont chiffrés avec une clé stockée dans `SYSTEM` : les deux
  ensemble suffisent.
- **Prérequis / butin / portée.** Administrateur ou sauvegarde d'un DC. Butin : tous les hashes, offline.
- **Détection / parade.** Accès en lecture à `ntds.dit`, création d'un cliché instantané (`VSS`), **4662**. Parade :
  restreindre l'accès aux DC et aux sauvegardes, Credential Guard.
- **Outils.** `ntdsutil "ac i ntds" "ifm" "create full"`, `esentutl /y /vss`, puis `secretsdump -system SYSTEM -ntds ntds.dit LOCAL`.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « admin du DC »), `Contrôleur AD` `cible`. Déroulé :
  1 `VSS · CLICHÉ INSTANTANÉ` (A→DC) ; 2 `COPIE · NTDS.DIT + SYSTEM` (DC→A, butin, rapproche) ; 3 boucle
  `SECRETDUMP HORS LIGNE` (encart « la clé de chiffrement est dans la ruche SYSTEM »).
- **Vigilance.** S'opposer à DCSync dans le texte : ici on lit un fichier, là-bas on demande poliment au DC.

#### `gpp-cpassword` — GPP cpassword · fort · Credentials › Secrets du domaine

- **Le fait.** Avant 2014, les préférences de stratégie-groupes permettaient de définir un mot de passe (compte local,
  tâche planifiée). Il était stocké dans SYSVOL, chiffré avec une clé AES publiée par Microsoft. Tout le domaine
  peut le lire — et le déchiffrer.
- **Pourquoi ça marche.** SYSVOL est lisible par tous les utilisateurs authentifiés, et la clé de chiffrement est
  publique (MS14-025).
- **Prérequis / butin / portée.** N'importe quel compte du domaine. Butin : le mot de passe en clair, souvent admin
  local de toutes les machines.
- **Détection / parade.** Lire les fichiers `Groups.xml` et autres `*.xml` de SYSVOL ; **5145** sur `SYSVOL`. Parade :
  supprimer les fichiers et changer les mots de passe (MS14-025 empêche d'en créer, n'efface rien).
- **Outils.** Get-GPPPassword (PowerSploit), `gpp-decrypt` (Impacket).
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD` (sous : « SYSVOL »), `SRV01`. Déroulé : 1 `SMB · SYSVOL ·
  GROUPS.XML` (A→DC) ; 2 `CPASSWORD` (DC→A, butin, rapproche) ; 3 boucle `DÉCHIFFRER · CLÉ PUBLIQUE` ; 4 `CIFS ·
  ADMIN` (A→SRV).
- **Vigilance.** La faille est corrigée depuis 2014 : le risque vient des fichiers oubliés. Le dire.

#### `laps` — LAPS · fort · Credentials › Secrets du domaine

- **Le fait.** LAPS stocke le mot de passe de l'administrateur local de chaque machine… dans un attribut de l'annuaire.
  Quiconque peut le lire devient administrateur local sur tous les postes concernés.
- **Pourquoi ça marche.** LAPS résout un vrai problème (un mot de passe local différent par machine) mais repose sur
  les droits LDAP : une délégation trop large rend tout le monde admin local.
- **Prérequis / butin / portée.** Droit de lecture sur `ms-Mcs-AdmPwdPassword` (LAPS hérité) ou `msLAPS-Password`
  (Windows LAPS). Butin : les mots de passe admin locaux ; avec `Password Rotation` désactivé, ils durent.
- **Détection / parade.** **4662** sur l'attribut LAPS ; journal Microsoft-Windows-LAPS/Operational. Parade :
  Windows LAPS avec droits précis, rotation activée, mot de passe complexe.
- **Outils.** LAPSToolkit, PowerView `Get-DomainObject`, `lsassy`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · ATTRIBUT LAPS` (A→DC,
  encart « qui a le droit de lire cet attribut ? ») ; 2 `MOT DE PASSE ADMIN LOCAL` (DC→A, butin, rapproche) ;
  3 `SMB · ADMIN$` (A→SRV).
- **Vigilance.** À vérifier : les droits par défaut exacts de LAPS hérité après extension de schéma (tout le domaine
  pouvait lire tant qu'on ne les retirait pas).

#### `gmsa` — gMSA · fort · Credentials › Secrets du domaine

- **Le fait.** Un compte de service géré (gMSA) a un mot de passe géré par le contrôleur de domaine. Les comptes
  autorisés peuvent le lire. Avec un droit d'écriture sur le gMSA, on s'ajoute à la liste, puis on le lit.
- **Pourquoi ça marche.** Le mot de passe est stocké dans un attribut (`msDS-ManagedPassword`), protégé par la liste
  `msDS-GroupMSAMembership` — qui se modifie par LDAP.
- **Prérequis / butin / portée.** Droit de lecture direct, ou `GenericWrite` sur le compte gMSA. Butin : le mot de
  passe du compte de service (hash NTLM calculé à partir du blob), sa clé et ses droits.
- **Détection / parade.** **4662** sur `msDS-ManagedPassword`, puis 4768/4769 pour le gMSA depuis un hôte inattendu.
  Parade : restreindre qui peut lire, auditer les droits sur les gMSA.
- **Outils.** `gMSADumper.py`, PowerView `Get-DomainGMSUser -Properties msDS-ManagedPassword`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SQL01` (sous : « svc-sql »). Déroulé : 1 `LDAP ·
  MEMBRES AUTORISÉS ← A` (A→DC, encart « GenericWrite sur le gMSA : on s'ajoute à la liste ») ; 2 `LDAP ·
  MSDS-MANAGEDPASSWORD` (A→DC) ; 3 `BLOB → HASH NTLM` (DC→A, butin, rapproche) ; 4 `MSSQL · SVC-SQL` (A→SQL).
- **Vigilance.** Ne pas confondre gMSA (mot de passe lu par des comptes autorisés) et dMSA (voir BadSuccessor).

#### `lsass` — Dump de LSASS · moyen · Credentials › Poste de travail

- **Le fait.** Le processus LSASS détient les secrets des sessions de la machine : mots de passe en clair quand un
  fournisseur les garde, hashes NTLM, tickets Kerberos. Administrateur du poste, on les lui extirpe.
- **Pourquoi ça marche.** LSASS a besoin de ces secrets en clair pour faire son travail ; `SeDebugPrivilege` suffit
  pour lire sa mémoire.
- **Prérequis / butin / portée.** Administrateur local (ou SYSTEM). Butin : tout ce qui est connecté ou a connecté.
- **Détection / parade.** Accès au processus `lsass.exe` par un processus inattendu (Sysmon, événement 10
  `ProcessAccess`). Parade : LSASS en PPL, Credential Guard, WDigest désactivé.
- **Outils.** mimikatz `sekurlsa::logonpasswords`, `procdump`, `comsvcs.dll` ; sur Linux `pypykatz`.
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « admin local »), `Poste` `cible`. Déroulé : 1 `MINIDUMP LSASS`
  (A→Poste) ; 2 `HASHES · MOTS DE PASSE · TICKETS` (Poste→A, butin) ; 3 boucle `RÉUTILISER`.
- **Vigilance.** La méthode change les traces (binaire signé, dump copié, pilote) : rester général sur la
  détection, précis sur le mécanisme.

#### `token-impersonation` — Impersonation de token · moyen · Credentials › Poste de travail

- **Le fait.** Sur une machine, chaque session a un jeton d'accès. Avec `SeImpersonatePrivilege` (ou
  `SeAssignPrimaryTokenPrivilege`), un service peut emprunter le jeton d'un autre — celui d'un administrateur
  connecté, par exemple.
- **Pourquoi ça marche.** Les privilèges d'emprunt sont prévus pour les services ; ils ne distinguent pas l'usage
  légitime de l'abus.
- **Prérequis / butin / portée.** Un compte de service avec le privilège, sur une machine où un admin a une session.
  Butin : agir en tant que l'admin, sans posséder son mot de passe ni son hash.
- **Détection / parade.** **4624** avec `Impersonation Level` à « Impersonation » ou « Delegation » pour un
  processus inattendu. Parade : retirer les privilèges inutiles, séparer les serveurs, Protected Users.
- **Outils.** Incognito (Metasploit), `token::elevate` (mimikatz), SharpImpersonation.
- **Diagramme.** Acteurs : A `Attaquant`, `Poste` `cible`, `SRV01`. Déroulé : 1 `ÉNUMÉRER LES TOKENS` (A→Poste) ;
  2 `TOKEN · ADMIN CONNECTÉ` (Poste→A, butin, rapproche) ; 3 `CIFS · EN TANT QU'ADMIN` (A→SRV).
- **Vigilance.** L'emprunt laisse peu de traces : c'est ce qui le rend discret, le dire.

#### `ticket-export` — Export de tickets Kerberos · moyen · Credentials › Poste de travail

- **Le fait.** Les tickets Kerberos des sessions d'une machine sont en mémoire. On les exporte (`.kirbi`, `.ccache`)
  et on les injecte ailleurs : plus besoin du mot de passe jusqu'à leur expiration.
- **Pourquoi ça marche.** Un ticket se présente tel quel au service : il ne lie pas la session à la machine.
- **Prérequis / butin / portée.** Administrateur local ou SYSTEM sur la machine. Butin : tickets de service et,
  quand il y est, TGT (10 heures par défaut).
- **Détection / parade.** **4769** depuis un hôte différent de celui qui a demandé le ticket. Parade : TGT non
  conservés (comportement par défaut depuis Windows 8.1), Credential Guard.
- **Outils.** Rubeus `triage`, mimikatz `kerberos::list /export`, `impacket-ticket_converter`.
- **Diagramme.** Acteurs : A `Attaquant`, `Poste` `cible`, `SRV01`. Déroulé : 1 `RUBEUS TRIAGE` (A→Poste) ;
  2 `TICKETS .KIRBI` (Poste→A, butin, rapproche) ; 3 boucle `INJECTER` ; 4 `AP-REQ · TICKET DE L'ADMIN` (A→SRV).
- **Vigilance.** Dire que le TGT n'est plus en mémoire par défaut : on récupère surtout des tickets de service.

#### `password-spraying` — Password spraying · moyen · Credentials › Poste de travail

- **Le fait.** Un seul mot de passe, essayé sur des centaines de comptes. On reste sous le seuil de verrouillage de
  chacun : au bout du compte, quelques comptes ouvrent.
- **Pourquoi ça marche.** Les politiques de verrouillage comptent les échecs **par compte**, pas par mot de passe.
- **Prérequis / butin / portée.** Une liste de comptes (énumération LDAP, Kerberos, LinkedIn). Butin : un ou
  plusieurs comptes valides.
- **Détection / parade.** **4768** ou 4625 en rafale, un même mot de passe implicite, depuis peu de sources.
  Parade : MFA, mots de passe filtrés par liste de mots interdits, verrouillage + surveillance, Azure AD Password
  Protection.
- **Outils.** `kerbrute`, DomainPasswordSpray, `spray`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Contrôleur AD`. Déroulé : 1 `UN MOT DE PASSE · N COMPTES` (A→DC,
  encart « sous le seuil de verrouillage ») ; 2 fragment OPT `[un compte ouvre]` avec la boucle `COMPTE VALIDE`
  (étape 2, butin) ; 3 `PIED DANS LA PORTE` (A→DC).
- **Vigilance.** Rappeler la règle d'or : un seul essai par compte et par fenêtre, sinon on verrouille tout le monde.

### ACL & GPO

#### `genericall-groupe` — GenericAll sur un groupe · fort · ACL & GPO › Droits sur les objets

- **Le fait.** `GenericAll` sur un groupe, c'est le contrôle total de son objet. Le plus simple : on s'y ajoute.
  S'il s'agit de `Domain Admins`, c'est fini.
- **Pourquoi ça marche.** L'appartenance à un groupe est un attribut (`member`) de l'objet, qui s'écrit par LDAP.
- **Prérequis / butin / portée.** `GenericAll` (ou `GenericWrite`, `Self-Membership`, `WriteProperty` sur `member`)
  sur un groupe. Butin : les droits du groupe.
- **Détection / parade.** **4728** / **4756** (ajout à un groupe) ; **5136** sur `member`. Parade : auditer qui peut
  écrire sur les groupes sensibles, « Protected Users », AdminSDHolder surveillé.
- **Outils.** `net group "Domain Admins" user /add /domain`, PowerView `Add-DomainGroupMember`, Impacket `net group`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · MEMBER ← A` (A→DC, encart
  « GenericAll sur le groupe : on s'y ajoute soi-même ») ; 2 `AJOUT OK` (DC→A, `reponse`, rapproche) ; 3 `TGS-REQ`
  (A→DC) / `TGS-REP` (rapproche) ; 4 `CIFS · ADMIN` (A→SRV, butin).
- **Vigilance.** Le nouveau groupe n'apparaît dans les tickets qu'au TGT suivant : le dire (d'où l'étape 3).

#### `droits-ordinateur` — Droits d'écriture sur un ordinateur · fort · ACL & GPO › Droits sur les objets

- **Le fait.** Un droit d'écriture sur un compte machine ouvre plusieurs portes : écrire un RBCD, ajouter une clé
  (Shadow Credentials), lire le mot de passe LAPS si le droit le permet. Toutes mènent à la machine.
- **Pourquoi ça marche.** Un compte d'ordinateur est un objet de l'annuaire ; ses attributs de délégation et de clé
  se modifient par LDAP comme ceux d'un utilisateur.
- **Prérequis / butin / portée.** `GenericWrite`, `GenericAll`, `WriteProperty`, ou propriété du compte machine.
  Butin : un ticket d'administrateur **pour cette machine**.
- **Détection / parade.** **5136** sur `msDS-AllowedToActOnBehalfOfOtherIdentity` ou `msDS-KeyCredentialLink`.
  Parade : restreindre les droits sur les objets ordinateurs, `MachineAccountQuota` à 0.
- **Outils.** Impacket `rbcd`, PyWhisker, Certipy `shadow` ; énumération BloodHound.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01` `cible`. Déroulé : 1 fragment ALT
  `[RBCD]` / `[Shadow Credentials]` contenant `LDAP · RBCD ← SID DE A` (A→DC, étape 2) et `LDAP · KEYCREDENTIALLINK`
  (A→DC, étape 3) ; 4 `TICKET · CLÉ POUR SRV01` (DC→A, butin) ; 5 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** LAPS reste dans le texte seulement : sa lecture demande un droit spécifique, pas un simple droit
  d'écriture.

#### `writeowner-writedacl` — WriteOwner puis WriteDACL · fort · ACL & GPO › Droits sur les objets

- **Le fait.** Pouvoir changer le propriétaire d'un objet suffit à tout : le propriétaire peut réécrire la liste de
  droits (`WriteDACL`), et une fois `GenericAll` accordé, on fait ce qu'on veut de l'objet.
- **Pourquoi ça marche.** Les droits `WriteOwner` et `WriteDACL` sont deux attributs de sécurité qui se modifient par
  LDAP ; ils ne valent pas grand-chose seuls, mais s'enchaînent.
- **Prérequis / butin / portée.** `WriteOwner` (ou `WriteDACL`) sur n'importe quel objet. Butin : le contrôle total
  de cet objet — compte, groupe, GPO.
- **Détection / parade.** **5136** sur `nTSecurityDescriptor`, **4670** (changement de propriétaire). Parade : auditer
  les droits de type « WriteDACL / WriteOwner » dans BloodHound, les retirer.
- **Outils.** PowerView `Set-DomainObjectOwner` puis `Add-DomainObjectAcl`, Impacket `owner.py`, `dacledit.py`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · PROPRIÉTAIRE ← A` (A→DC,
  encart « WriteOwner : on devient propriétaire ») ; 2 `LDAP · DACL ← GENERICALL` (A→DC, encart « le propriétaire
  réécrit les droits ») ; 3 `LDAP · N'IMPORTE QUOI` (A→DC, butin) ; 4 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** Deux encarts qui se suivent : vérifier sur la capture qu'ils ne se chevauchent pas.

#### `genericall-utilisateur` — GenericAll sur un utilisateur · moyen · ACL & GPO › Droits sur les objets

- **Le fait.** `GenericAll` sur un compte utilisateur permet de réinitialiser son mot de passe, de lui ajouter une clé
  (Shadow Credentials), de lui poser un SPN pour le « roaster », ou de lui imposer un script d'ouverture de session.
- **Pourquoi ça marche.** Contrôle total de l'objet : tous ses attributs sont ouverts.
- **Prérequis / butin / portée.** `GenericAll` sur le compte (souvent obtenu par un droit délégué mal cadré). Butin :
  le compte, et tout ce qu'il peut faire.
- **Détection / parade.** **5136** sur `unicodePwd`, `msDS-KeyCredentialLink`, `servicePrincipalName` ou `scriptPath`.
  Parade : revoir les délégations, surveiller ces attributs.
- **Outils.** PowerView `Set-DomainUserPassword` (LDAPS), `Set-DomainObject`, PyWhisker, `targetedKerberoast`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Contrôleur AD`. Déroulé : 1 fragment ALT `[mot de passe]` /
  `[Shadow Credentials]` contenant `LDAP · MOT DE PASSE` (A→DC, étape 2) et `LDAP · KEYCREDENTIALLINK` (A→DC,
  étape 3) ; 4 `COMPTE PRIS` (DC→A, butin).
- **Vigilance.** La réinitialisation du mot de passe bloque l'utilisateur légitime et se voit : à réserver aux cas
  où le bruit est acceptable.

#### `exchange-windows-permissions` — Exchange Windows Permissions · fort · ACL & GPO › Groupes et délégations d'OU

- **Le fait.** Installer Exchange crée des groupes avec des droits énormes sur le domaine. `Exchange Windows
  Permissions` peut réécrire la liste de droits du domaine : on s'y ajoute, on s'accorde DCSync, on s'en va.
- **Pourquoi ça marche.** Exchange a besoin de ces droits pour gérer ses objets ; ils ne sont jamais revus après
  l'installation.
- **Prérequis / butin / portée.** Appartenance au groupe (ou relais d'un compte qui en est membre). Butin : tous les
  hashes du domaine.
- **Détection / parade.** **4728** / **4756** sur ces groupes ; **5136** sur la DACL du domaine. Parade : les traiter
  comme Tier 0, surveiller leurs membres, `Exchange Trusted Subsystem` inclus.
- **Outils.** PowerView `Add-DomainObjectAcl -Rights DCSync`, `ntlmrelayx.py --escalate-user`, Impacket `dacledit.py`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · DACL DOMAINE ← DCSYNC`
  (A→DC, encart « Exchange Windows Permissions : WriteDACL sur le domaine ») ; 2 `DRSGETNCCHANGES` (A→DC) ;
  3 `TOUS LES HASHES` (DC→A, butin, rapproche) ; 4 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** `DCSYNC` dans l'étiquette reste lisible : le sens exact (droit « Replicating Directory Changes »)
  va dans le texte.

#### `badsuccessor` — BadSuccessor · fort · ACL & GPO › Groupes et délégations d'OU

- **Le fait.** Windows Server 2025 introduit les comptes de service managés délégués (dMSA) et un attribut
  `msDS-ManagedAccountPrecededByLink` qui désigne le compte « précédent » lors d'une migration. On crée un dMSA
  précédé par l'administrateur du domaine : le KDC rend les droits (et les clés) de l'admin.
- **Pourquoi ça marche.** La migration suppose qu'on contrôlait le compte précédent ; le KDC fait confiance au lien
  écrit dans l'annuaire.
- **Prérequis / butin / portée.** Droit de création d'objets dMSA sur une OU (ou contrôle de l'OU) ; domaine avec
  des contrôleurs Server 2025. Butin : ticket et clés de n'importe quel compte, administrateur compris.
- **Détection / parade.** **4662** sur `msDS-ManagedAccountPrecededByLink`, **2946** (récupération de clé), 4768/4769.
  Parade : restreindre la création de dMSA, auditer les droits sur les OU, surveiller l'attribut.
- **Outils.** PoC BadSuccessor (Akamai, SpecterOps), `Tools/BadSuccessor` ; à vérifier avant de citer une commande.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · CRÉER UN dMSA` (A→DC,
  encart en deux lignes : « un droit sur une OU suffit » / « précédé par le compte administrateur ») ; 2 `AS-REQ ·
  PKINIT` (A→DC) ; 3 `TICKET · DROITS DE L'ADMIN` (DC→A, butin, rapproche) ; 4 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** Attaque de 2025 : s'appuyer sur les publications Akamai et SpecterOps ; vérifier les événements.

#### `gpo-abuse` — GPO détournée · fort · ACL & GPO › GPO

- **Le fait.** Un droit d'écriture sur une GPO (sur son objet dans l'annuaire ou sur ses fichiers dans SYSVOL) permet
  d'y ajouter une tâche planifiée immédiate ou un script. À la prochaine actualisation, toutes les machines ou tous
  les utilisateurs liés l'exécutent.
- **Pourquoi ça marche.** Les clients appliquent les GPO telles qu'elles sont stockées : aucune signature n'atteste
  que le contenu vient d'un administrateur.
- **Prérequis / butin / portée.** Droit d'écriture sur une GPO liée à une cible intéressante. Butin : exécution de
  code sur toutes les machines liées, en SYSTEM.
- **Détection / parade.** **5136** sur `gPCFileSysPath` ou la DACL d'une GPO ; **5145** sur `SYSVOL` en écriture ;
  **4698** (tâche planifiée créée). Parade : restreindre les droits sur les GPO, auditer SYSVOL.
- **Outils.** SharpGPOAbuse, pyGPOAbuse, GPOwned.
- **Diagramme.** Acteurs : `Poste` `cible` (premier acteur, sous : « GPO liée »), `Contrôleur AD` (sous : « SYSVOL »),
  A `Attaquant`. Déroulé : 1 `SMB · GPT.INI · TÂCHE` (A→DC, butin, encart « droit d'écriture sur la GPO ») ;
  2 `ACTUALISATION · ≤ 90 MIN` (DC→Poste) ; 3 boucle `EXÉCUTION · SYSTEM` (sur Poste).
- **Vigilance.** La boucle est sur le **premier** acteur (elle s'étend toujours à droite de sa ligne de vie).

### Confiances

#### `extrasid` — ExtraSID (enfant vers parent) · fort · Confiances

- **Le fait.** Compromettre un domaine enfant ne suffit pas… sauf si le filtre de SID est désactivé entre enfant et
  parent. On forge alors un TGT d'enfant portant dans son SID History le SID d'un groupe du parent.
- **Pourquoi ça marche.** Par défaut, les confiances parent-enfant ne filtrent pas les SID : le domaine parent fait
  confiance aux SID que le TGT présente.
- **Prérequis / butin / portée.** Hash `krbtgt` du domaine enfant. Butin : droits d'administrateur du domaine parent.
- **Détection / parade.** **4769** avec un SID History inhabituel dans le PAC ; fonctionnalités de sécurité des
  confiances (SID filtering). Parade : activer le filtre de SID, traiter chaque domaine de la forêt comme Tier 0.
- **Outils.** mimikatz `kerberos::golden /sids:`, Impacket `raisechild.py`.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « domaine enfant »), `DC ENFANT` (`backend`), `DC PARENT` (`backend`).
  Déroulé : 1 `DCSYNC` (A→DC ENFANT) / `HASH KRBTGT ENFANT` (DC ENFANT→A, butin, rapproche) ; 2 boucle `FORGE ·
  EXTRA SID` (encart « SID History : un groupe du parent ») ; 3 `TGS-REQ` (A→DC PARENT) / `TGS-REP` (rapproche).
- **Vigilance.** Id d'acteur sans espace : `DCE` et `DCP`, avec `nom: DC ENFANT` et `nom: DC PARENT`.

#### `trust-ticket` — Trust Ticket · fort · Confiances

- **Le fait.** Une confiance entre deux domaines repose sur un compte de confiance (comme `ENFANT$`) dont le mot de
  passe est connu des deux côtés. Avec son hash, on forge un TGT « inter-domaine » et on demande des tickets dans
  l'autre domaine pour n'importe qui.
- **Pourquoi ça marche.** Le TGT inter-domaine est scellé avec la clé du compte de confiance ; les deux KDC le
  reconnaissent comme légitime.
- **Prérequis / butin / portée.** Hash du compte de confiance (DCSync sur un domaine, dump d'un DC). Butin : tickets
  pour le domaine partenaire — sans compromettre son `krbtgt`.
- **Détection / parade.** **4769** dans le domaine cible pour un compte sans 4768 local ; de même, le filtre de SID.
  Parade : réinitialiser les clés de confiance (deux fois, comme `krbtgt`), filtre de SID, confiances sélectives.
- **Outils.** mimikatz `kerberos::golden /target:`, Rubeus, Impacket `ticketer` (à vérifier).
- **Diagramme.** Acteurs : A `Attaquant`, `DC ENFANT` (`backend`), `DC PARENT` (`backend`). Déroulé : 1 `DCSYNC ·
  COMPTE DE CONFIANCE` (A→DCE) / `HASH ENFANT$` (DCE→A, butin, rapproche) ; 2 boucle `FORGE TGT INTER-DOMAINE` ;
  3 `TGS-REQ` (A→DCP) / `TGS-REP` (rapproche).
- **Vigilance.** Distinguer d'ExtraSID : ici on forge un ticket inter-domaine, là-bas on exploite le SID History.

### Exchange

#### `proxylogon` — ProxyLogon · fort · Exchange

- **Le fait.** Une faille SSRF dans Exchange (CVE-2021-26855) permet au serveur de faire des requêtes HTTP vers
  lui-même, en tant que serveur. On lit la boîte de l'administrateur, puis on pose un shell web (CVE-2021-27065).
- **Pourquoi ça marche.** Exchange écoute plusieurs URLs ; une confusion de chemin fait passer une requête externe
  pour une requête interne authentifiée.
- **Prérequis / butin / portée.** Un Exchange 2013/2016/2019 non patché (correctifs de mars 2021). Butin : toutes les
  boîtes, puis exécution de code sur le serveur.
- **Détection / parade.** Fichiers `.aspx` inattendus dans les répertoires web d'Exchange ; requêtes avec `X-BEResource`.
  Parade : patcher, Exchange hors exposition directe, proxy filtrant.
- **Outils.** PoC publics (à ne citer que vérifiés). Cette fiche est une fiche de compréhension, pas un tutoriel.
- **Diagramme.** Acteurs : A `Attaquant`, `Exchange` (`backend`), `Contrôleur AD` (`option`). Déroulé : 1 `HTTP ·
  SSRF` (A→EXCH, type `http`, encart « CVE-2021-26855 : le serveur fait la requête pour nous ») ; 2 boucle `EWS ·
  COMME LE SERVEUR` (sur Exchange) ;
  3 `BOÎTE DE L'ADMIN` (EXCH→A, butin) ; 4 `EXPORT · WEBSHELL` (A→EXCH).
- **Vigilance.** « Le serveur Exchange est Tier 0 par défaut » : le dire, et renvoyer vers Exchange Windows Permissions.

#### `proxyshell` — ProxyShell · fort · Exchange

- **Le fait.** Trois failles enchaînées (CVE-2021-34473, CVE-2021-34523, CVE-2021-31207) : contournement de la liste
  de droits, puis exécution de code via PowerShell et export de message vers le répertoire web.
- **Pourquoi ça marche.** La normalisation d'URL d'Exchange diverge de celle du serveur web : la requête change de
  sens entre les deux.
- **Prérequis / butin / portée.** Exchange non patché (correctifs de juillet 2021). Butin : exécution de code en tant
  que `SYSTEM`, puis toutes les boîtes.
- **Détection / parade.** Requêtes avec `Autodiscover.json` dans l'URL ; exports de messages inattendus. Parade :
  patcher, surveillance des répertoires web.
- **Outils.** PoC ProxyShell (tests uniquement).
- **Diagramme.** Acteurs : A `Attaquant`, `Exchange` (`backend`), `Contrôleur AD` (`option`). Déroulé : 1 `HTTP ·
  URL CONFUSE` (A→EXCH, type `http`, encart « CVE-2021-34473 : la requête change de sens ») ; 2 `POWERSHELL ·
  SYSTÈME` (EXCH→A, butin) ; 3 `EXPORT · WEBSHELL` (A→EXCH) ; 4 boucle `EXÉCUTION SUR LE SERVEUR` (sur A).
- **Vigilance.** Ne détailler l'exploitation que de façon factuelle : c'est une fiche de compréhension, pas un tutoriel.

### Écosystème

#### `sccm-pxe` — PXE : secrets dans les images · fort · Écosystème › SCCM / MECM

- **Le fait.** Un serveur SCCM avec rôle PXE distribue ses images de démarrage par TFTP, sans authentifier le client.
  Dans les variables de séquence de tâches se trouvent des secrets : compte NAA, clés de stratégie, parfois mots de
  passe de domaine.
- **Pourquoi ça marche.** PXE est conçu pour démarrer une machine vierge : pas de compte, pas d'authentification.
- **Prérequis / butin / portée.** Accès réseau au PXE service point (sans compte). Butin : credentials de domaine
  (le compte NAA est souvent admin local partout).
- **Détection / parade.** Téléchargements TFTP depuis des hôtes inconnus. Parade : mot de passe PXE, supprimer le
  compte NAA, variables sans secret, chiffrer le média.
- **Outils.** PXEThief.
- **Diagramme.** Deux acteurs : A `Attaquant`, `SCCM` (`backend`, sous : « PXE · TFTP »). Déroulé : 1 `TFTP · IMAGE +
  VARIABLES` (A→SCCM, encart « PXE n'authentifie pas les clients ») ; 2 `VARIABLES.DAT` (SCCM→A, butin, rapproche) ;
  3 boucle `DÉCHIFFRER` (encart « compte NAA, clés de stratégie »).
- **Vigilance.** À vérifier : les fichiers exacts (`variables.dat`, `variables.zip`) et le contenu chiffré.

#### `sccm-client-push` — Client push install · fort · Écosystème › SCCM / MECM

- **Le fait.** Quand SCCM installe son agent par « push » sur une machine, le serveur de site s'authentifie chez
  elle. On crée un compte machine et on déclenche l'installation : le serveur vient frapper à notre porte.
- **Pourquoi ça marche.** L'installation à distance est conçue pour fonctionner sans intervention ; le serveur
  utilise son compte machine, puis le compte « client push », souvent très privilégié.
- **Prérequis / butin / portée.** Pouvoir créer un compte machine (`MachineAccountQuota`), push activé sur le site.
  Butin : authentification NTLM du serveur de site ou du compte push — à relayer vers LDAP.
- **Détection / parade.** **4776** pour le compte du serveur de site ou le compte push depuis un hôte inconnu.
  Parade : désactiver le push, fallback du compte push désactivé, compte push à droits minimaux.
- **Outils.** `ntlmrelayx.py -t ldap://dc`, scripts SCCM (à vérifier).
- **Diagramme.** Acteurs : A `Attaquant` (sous : « nouveau compte machine »), `SCCM` (`backend`, sous : « serveur de
  site »), `Contrôleur AD`. Déroulé : 1 `DÉCLENCHER · CLIENT PUSH` (A→SCCM) ; 2 `AUTHENTIFICATION NTLM` (SCCM→A,
  butin, encart « le serveur de site vient installer l'agent ») ; 3 `RELAIS · LDAP` (A→DC) ; 4 boucle `RBCD → ADMIN
  DU SITE` (sur A).
- **Vigilance.** À vérifier auprès de la série « Hacking SCCM » de SpecterOps (2022-2023).

#### `sccm-naa` — NAA et secrets de stratégie · moyen · Écosystème › SCCM / MECM

- **Le fait.** Les clients SCCM conservent leur stratégie en local (WMI), avec des secrets chiffrés par DPAPI au nom
  de la machine. Administrateur du poste, on les déchiffre : le compte NAA (Network Access Account) en sort.
- **Pourquoi ça marche.** Le client doit lire ses secrets pour fonctionner ; la clé est celle de la machine.
- **Prérequis / butin / portée.** Administrateur local sur un client SCCM. Butin : compte NAA et variables
  sensibles — souvent admin local sur tous les clients.
- **Détection / parade.** Lecture de la namespace `root\ccm\policy` ; audit WMI. Parade : supprimer le NAA (utiliser
  le certificat client ou HTTP(S) avec PKI), pas de secret dans les variables.
- **Outils.** `PolicySecrets.ps1`, `sccm-secrets` (à vérifier).
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « admin local »), `Poste` `cible` (sous : « client SCCM »).
  Déroulé : 1 `WMI · ROOT/CCM` (A→Poste) ; 2 `POLICYSECRETS · CHIFFRÉ` (Poste→A, butin, rapproche) ; 3 boucle
  `DPAPI · DÉCHIFFRER` (encart « le compte NAA, admin local ailleurs »).
- **Vigilance.** Le NAA n'a pas vocation à être admin : c'est sa sur-dotation, fréquente, qui fait le danger.

#### `sauvegardes-ntds` — Restaurer la base AD · fort · Écosystème › Sauvegardes

- **Le fait.** Les sauvegardes d'un contrôleur de domaine contiennent `ntds.dit` et la ruche `SYSTEM`. Depuis un
  serveur de sauvegarde, ou via une faille de la console de sauvegarde, on les récupère : tous les hashes, sans
  jamais toucher au DC.
- **Pourquoi ça marche.** Une sauvegarde est une copie fidèle ; le DC qui l'a produite ne voit rien.
- **Prérequis / butin / portée.** Accès aux sauvegardes (compte du serveur de backup, opérateurs de sauvegarde,
  faille d'un produit). Butin : tous les hashes du domaine.
- **Détection / parade.** Lecture ou restauration hors politique ; **4662** n'apparaît pas sur le DC. Parade :
  chiffrer les sauvegardes, séparer les serveurs de backup, les traiter comme Tier 0.
- **Outils.** Console du produit (Veeam, Commvault…), `secretsdump -system SYSTEM -ntds ntds.dit LOCAL`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Sauvegardes` (`backend`, sous : « serveur de backup »). Déroulé :
  1 `CONSOLE · EXTRAIRE` (A→BK, type `http`) ; 2 `NTDS.DIT + SYSTEM` (BK→A, butin, rapproche) ; 3 boucle
  `SECRETDUMP HORS LIGNE`.
- **Vigilance.** Id d'acteur `BK` (sans accent). Les sauvegardes sont le plus souvent oubliées : le dire.

#### `mssql-liens` — MSSQL : liens de confiance · fort · Écosystème › Bases de données

- **Le fait.** Un simple droit d'exécuter `xp_dirtree` sur un serveur SQL suffit à le faire s'authentifier chez nous.
  Et si ce serveur a des liens vers d'autres instances, on rebondit jusqu'à `xp_cmdshell`.
- **Pourquoi ça marche.** La procédure ouvre un chemin UNC avec le compte de service SQL ; les liens de confiance
  relaient l'authentification entre instances.
- **Prérequis / butin / portée.** Un compte SQL avec `EXECUTE` (rôle `public` parfois). Butin : authentification du
  service SQL, puis exécution de commandes sur le serveur via liens et impersonation.
- **Détection / parade.** **5145** depuis le serveur SQL vers un hôte inattendu ; activation de `xp_cmdshell`
  (**15457**). Parade : droits SQL minimaux, liens avec compte dédié, `xp_cmdshell` désactivé.
- **Outils.** Impacket `mssqlclient.py`, SQLRecon.
- **Diagramme.** Acteurs : A `Attaquant`, `SQL01` (`backend`, sous : « MSSQL »), `Contrôleur AD`. Déroulé :
  1 `XP_DIRTREE · CHEMIN UNC` (A→SQL, encart « un simple droit d'exécuter suffit ») ; 2 `AUTHENTIFICATION NTLM`
  (SQL→A, butin) ; 3 `RELAIS · LDAP` (A→DC) ; 4 boucle `LIENS · XP_CMDSHELL` (sur A).
- **Vigilance.** L'escalade jusqu'à `xp_cmdshell` suppose des droits élevés sur une instance ou un lien de confiance
  mal configuré : le dire, ne pas le promettre.

#### `wsus` — WSUS · moyen · Écosystème › Mises à jour

- **Le fait.** Par défaut, WSUS parle HTTP à ses clients, sans TLS. Un homme du milieu sert un faux correctif : les
  clients l'installent et l'exécutent en `SYSTEM`.
- **Pourquoi ça marche.** Les clients font confiance à ce que WSUS approuve ; sans TLS, rien ne prouve que la réponse
  vient de WSUS.
- **Prérequis / butin / portée.** Position d'homme du milieu entre les clients et WSUS. Butin : exécution de code sur
  tous les clients qui synchronisent.
- **Détection / parade.** Trafic WSUS hors port 8530/8531 attendue, correctifs inconnus installés. Parade : TLS sur
  WSUS (son application est possible depuis 2025), HTTP désactivé.
- **Outils.** WSUSpect Proxy, PyWSUS (à vérifier).
- **Diagramme.** Acteurs : `Poste` `cible` (premier acteur), A `Attaquant` (sous : « homme du milieu »), `WSUS`
  (`backend`, sous : « HTTP · 8530 »). Déroulé : 1 `SYNC · HTTP` (Poste→A, type `http`) / `SYNC · HTTP` (A→WSUS,
  `http`) ; 2 `CORRECTIF FORGÉ` (A→Poste, butin) ; 3 boucle `INSTALLER · SYSTEM` (sur Poste).
- **Vigilance.** La boucle est sur le premier acteur. Ne pas donner de commande d'exploitation : fiche de compréhension.

### Mouvement latéral

#### `pass-the-hash` — Pass-the-Hash · fort · Mouvement latéral

- **Le fait.** Avec le hash NTLM d'un compte — et sans son mot de passe — on ouvre une session sur une machine.
  NTLM n'utilise jamais le mot de passe : il utilise son hash comme clé.
- **Pourquoi ça marche.** La réponse au défi est calculée à partir du hash. Le serveur ne peut pas distinguer un client
  qui tape son mot de passe d'un client qui présente le hash.
- **Prérequis / butin / portée.** Hash NTLM d'un compte ayant des droits sur la cible (admin local, le plus souvent).
  Butin : session SMB, WMI ou WinRM sur la cible.
- **Détection / parade.** **4624** avec `LogonType 3` et `NTLM` pour un compte qui n'utilise jamais NTLM ;
  **4776**. Parade : Credential Guard, Restricted Admin pour RDP, désactivation de NTLM, admin locaux uniques (LAPS).
- **Outils.** Impacket `psexec.py`/`wmiexec.py` avec `-hashes`, mimikatz `sekurlsa::pth`, CrackMapExec.
- **Diagramme.** Deux acteurs : A `Attaquant`, `SRV01` `cible`. Déroulé : 1 `NEGOTIATE` (A→SRV) ; 2 `CHALLENGE`
  (SRV→A, `reponse`, rapproche) ; 3 `AUTHENTICATE · SCELLÉ AVEC LE HASH` (A→SRV, butin, encart « jamais besoin du
  mot de passe ») ; 4 `SESSION OUVERTE` (SRV→A, `reponse`, rapproche).
- **Vigilance.** Étiquette de l'étape 3 : 33 caractères, ça passe sur deux acteurs. Sinon raccourcir en `AUTHENTICATE`.

#### `pass-the-ticket` — Pass-the-Ticket · fort · Mouvement latéral

- **Le fait.** Un ticket Kerberos exporté d'une machine s'injecte dans la mémoire d'une autre. On l'utilise tel quel,
  jusqu'à son expiration.
- **Pourquoi ça marche.** Le ticket n'est lié ni à la machine ni à une session : seul le fait de le présenter compte.
- **Prérequis / butin / portée.** Ticket exporté (ticket de service ou TGT). Butin : accès au(x) service(s) du ticket.
  Portée : limitée par le ticket et par sa durée (10 heures pour un TGT).
- **Détection / parade.** **4769** depuis une machine autre que celle qui a demandé le ticket. Parade : Credential
  Guard, ne pas stocker les TGT, sessions sensibles séparées.
- **Outils.** mimikatz `kerberos::ptt`, Rubeus `ptt`, `export KRB5CCNAME` côté Linux.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD` (`option`), `SRV01` `cible`. Déroulé : 1 boucle `INJECTER LE
  TICKET` (encart « ticket exporté d'ailleurs ») ; 2 `AP-REQ · TICKET DE L'ADMIN` (A→SRV, butin, `note_lifeline` sur
  le DC : « pas sollicité pour un ticket de service ») ; 3 `ACCÈS ACCORDÉ` (SRV→A, `reponse`, rapproche).
- **Vigilance.** S'il s'agit d'un TGT, le KDC est sollicité : la nuance va dans le texte.

#### `pass-the-certificate` — Pass-the-Certificate · fort · Mouvement latéral

- **Le fait.** Un certificat utilisateur au format `.pfx` (volé, ou obtenu par une attaque ADCS) s'utilise comme
  identifiant : PKINIT en tire un TGT, et le PAC rend souvent le hash NTLM du compte par la même occasion.
- **Pourquoi ça marche.** PKINIT est un mode officiel d'authentification Kerberos par certificat (cartes à puce,
  Windows Hello) : le KDC lui fait la même confiance qu'à un mot de passe.
- **Prérequis / butin / portée.** Un `.pfx` avec sa clé privée, émis par une CA du domaine. Butin : TGT du compte, et
  son hash NTLM si le compte autorise RC4.
- **Détection / parade.** **4768** avec `Pre-AuthType` 15 (PKINIT) pour un compte sans carte à puce. Parade :
  veiller aux modèles ADCS, surveiller les PKINIT, désactiver RC4.
- **Outils.** Certipy `auth`, PKINITtools (`getnthash.py`), Rubeus `asktgt /certificate`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 boucle `OBTENIR UN .PFX` (encart
  « volé, ou émis par une attaque ADCS ») ; 2 `AS-REQ · PKINIT` (A→DC) ; 3 `AS-REP · TGT + HASH` (DC→A, butin,
  rapproche) ; 4 `CIFS` (A→SRV).
- **Vigilance.** Dire la variante Schannel (LDAPS, RDP) quand PKINIT n'est pas disponible.

#### `execution-distante` — Exécution distante · fort · Mouvement latéral

- **Le fait.** Administrateur d'une machine, on peut y exécuter du code de dix façons : service (PsExec), WMI, WinRM,
  tâche planifiée, DCOM. Elles laissent des traces très différentes.
- **Pourquoi ça marche.** Ce sont des fonctions d'administration légitimes : elles demandent des droits, pas une faille.
- **Prérequis / butin / portée.** Droits administratifs sur la cible (mot de passe, hash, ticket). Butin : exécution
  de code, en `SYSTEM` pour la plupart.
- **Détection / parade.** PsExec : **7045** et **4697** (service), **5140/5145** (`ADMIN$`). WMI : journal
  `WMI-Activity/Operational`. Tâches : **4698**. Processus : **4688**. Parade : restreindre les droits admin locaux,
  surveillance de ces journaux, LAPS.
- **Outils.** Impacket (`psexec`, `wmiexec`, `atexec`, `dcomexec`), CrackMapExec, `winrm`.
- **Diagramme (PsExec).** Acteurs : `SRV01` `cible` (premier acteur), A `Attaquant`. Déroulé : 1 `SMB · ADMIN$ ·
  COPIE` (A→SRV) ; 2 `SCM · CRÉER LE SERVICE` (A→SRV, encart « un service, créé puis supprimé ») ; 3 boucle
  `EXÉCUTION · SYSTEM` (sur SRV) ; 4 `SUPPRIMER LE SERVICE` (A→SRV, `reponse`).
- **Vigilance.** Le texte donne le tableau comparatif des méthodes (disque, journaux) ; le schéma ne montre que PsExec.

### Escalade locale Windows

#### `potato` — Potato · fort · Escalade locale Windows

- **Le fait.** Avec `SeImpersonatePrivilege` (typique d'un compte de service IIS, SQL, WinRM), on force un compte
  plus privilégié — `SYSTEM` — à s'authentifier chez soi, puis on relaie cette authentification vers un service
  local : on ressort avec un jeton `SYSTEM`.
- **Pourquoi ça marche.** Le privilège d'emprunt permet d'utiliser le jeton d'un client qui s'authentifie chez nous ;
  il suffit de trouver un service qui authentifie `SYSTEM` à la demande.
- **Prérequis / butin / portée.** `SeImpersonate` ou `SeAssignPrimaryToken`. Butin : `SYSTEM` sur la machine.
- **Détection / parade.** **4624** de type 3 pour `SYSTEM` depuis `localhost` ; authentifications locales inhabituelles.
  Parade : retirer le privilège aux services qui n'en ont pas besoin.
- **Outils.** JuicyPotato (jusqu'à 2016/2019), GodPotato (2019 et après), GenericPotato, RemotePotato0.
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « compte de service »), `SYSTÈME` (`backend`, sous : « service
  local »). Déroulé : 1 `COERCITION · OXID/SPOOLER` (A→SYSTÈME, encart « on force SYSTEM à s'authentifier ») ;
  2 `AUTHENTIFICATION · SYSTEM` (SYSTÈME→A, butin) ; 3 `RELAIS LOCAL · RPCSS` (A→SYSTÈME) ; 4 `JETON SYSTEM`
  (SYSTÈME→A, `reponse`, rapproche).
- **Vigilance.** Dire que chaque variante dépend de la version de Windows : ne pas promettre « Potato » partout.

#### `privileges` — Privilèges abusables · fort · Escalade locale Windows

- **Le fait.** Certains privilèges Windows valent une escalade : `SeBackupPrivilege` lit tout (`ntds.dit` compris),
  `SeDebugPrivilege` lit la mémoire de LSASS, `SeLoadDriverPrivilege` charge un pilote vulnérable,
  `SeImpersonatePrivilege` mène aux Potato, `SeTakeOwnershipPrivilege` prend n'importe quel fichier.
- **Pourquoi ça marche.** Ces privilèges existent pour les sauvegardes et l'administration ; ils ne vérifient pas
  l'intention de celui qui les détient.
- **Prérequis / butin / portée.** Un compte (souvent de service) doté de l'un de ces privilèges. Butin : administrateur
  ou `SYSTEM`.
- **Détection / parade.** **4703** (changement de privilèges d'un jeton), **4672** (ouverture avec privilèges élevés).
  Parade : `whoami /priv` sur chaque compte de service, retirer ce qui n'est pas nécessaire.
- **Outils.** Référence « Priv2Admin » (hatRiot/token-priv), Juicy-Potato, GodPotato, pilotes vulnérables connus.
- **Diagramme.** Acteurs : A `Attaquant` (premier acteur, sous : « sur le DC »), `Contrôleur AD` `cible`. Déroulé :
  1 boucle `SEBACKUP · ROBOCOPY /B` (encart « lire ntds.dit sans être Domain Admin ») ; 2 `NTDS.DIT` (DC→A, butin,
  `reponse`) ; 3 boucle `SEDEBUG · DUMP LSASS` ; 4 boucle `SEIMPERSONATE · POTATO`.
- **Vigilance.** Sur un contrôleur de domaine, `SeBackupPrivilege` suffit : c'est le cas le plus parlant, le dire.

#### `groupes-integres` — Groupes intégrés · fort · Escalade locale Windows

- **Le fait.** Certains groupes intégrés semblent anodins et ouvrent la porte du domaine : `Backup Operators` (droits
  de sauvegarde sur les DC), `Server Operators` (services des DC), `Print Operators` (chargement de pilotes),
  `DNSAdmins` (DLL chargée par le service DNS), `Hyper-V Administrators` (mémoire des VM de DC).
- **Pourquoi ça marche.** Ils héritent de privilèges et de droits d'ouverture de session sur les contrôleurs de
  domaine.
- **Prérequis / butin / portée.** Appartenance à l'un de ces groupes. Butin : administrateur du domaine.
- **Détection / parade.** **4728** / **4756** sur ces groupes ; **4624** sur un DC pour un compte de ces groupes.
  Parade : les vider, les surveiller comme `Domain Admins`.
- **Outils.** PowerView `Get-DomainGroupMember`, Impacket `net group`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD` `cible`, `SRV01`. Déroulé : 1 fragment ALT `[Backup
  Operators]` / `[Server Operators]` contenant `WBADMIN · NTDS.DIT` (A→DC, étape 2) et `SC CONFIG · BINPATH`
  (A→DC, étape 3) ; 4 boucle `EXTRAIRE LES HASHES` ; 5 `CIFS · ADMIN` (A→SRV, butin).
- **Vigilance.** `Account Operators` ne permet pas de toucher aux groupes protégés (AdminSDHolder) : le préciser pour
  éviter une affirmation fausse.

#### `printnightmare` — PrintNightmare · fort · Escalade locale Windows

- **Le fait.** Le service Spooler accepte qu'un utilisateur authentifié lui fasse charger un pilote d'impression —
  donc une DLL de notre choix, prise sur un partage. Il la charge en `SYSTEM`.
- **Pourquoi ça marche.** CVE-2021-34527 : la validation du chemin du pilote peut être contournée, selon la
  configuration du serveur.
- **Prérequis / butin / portée.** Un compte authentifié (même un simple compte machine), spooler actif. Butin :
  exécution de code en `SYSTEM`, à distance — sur un contrôleur de domaine s'il a le spooler actif.
- **Détection / parade.** **5145** sur `spoolss` ; journaux `Microsoft-Windows-PrintService` (pilotes
  chargés) ; pilotes inattendus dans `w32x86`. Parade : correctifs de
  2021, `RestrictDriverInstallationToAdministrators`, arrêter le spooler partout où il est inutile.
- **Outils.** PoC publics (ne citer que vérifié ; fiche de compréhension).
- **Diagramme.** Acteurs : `Spooler` (`backend`, premier acteur, sous : « serveur d'impression »), A `Attaquant`.
  Déroulé : 1 `ADDPRINTERDRIVER · DLL` (A→SP, encart « CVE-2021-34527 : pilote depuis un chemin contrôlé ») ;
  2 boucle `CHARGER LA DLL · SYSTEM` (sur Spooler) ; 3 `EXÉCUTION` (SP→A, butin).
- **Vigilance.** Id d'acteur `SP` (sans accent). Rappeler le lien avec PrinterBug : même service, deux usages.

#### `uac-bypass` — Contournement d'UAC · moyen · Escalade locale Windows

- **Le fait.** Sur un poste où notre compte est administrateur local (mode « approbation d'admin »), certains
  outils Windows signés s'exécutent élevés sans prompt (`fodhelper`, `computerdefaults`, `eventvwr`). On les déclenche
  après avoir posé une clé de registre qui désigne notre programme.
- **Pourquoi ça marche.** UAC est une barrière de confort, pas une frontière de sécurité : Microsoft le dit. Ces
  outils auto-élevés lisent des paramètres que l'utilisateur peut écrire.
- **Prérequis / butin / portée.** Administrateur local non élevé. Butin : processus élevé. Portée : la machine.
- **Détection / parade.** **4688** avec `fodhelper.exe` en parent, clés `HKCU\Software\Classes\ms-settings\Shell\Open\
  command`. Parade : UAC au niveau maximum ne bloque pas tout ; traiter les admins locaux comme des admins.
- **Outils.** UACME (référence des méthodes), PowerUp.
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « admin local, non élevé »), `Poste` `cible`. Déroulé :
  1 `HKCU · REGISTRE` (A→Poste) ; 2 `FODHELPER · AUTO-ÉLEVÉ` (A→Poste, butin) ; 3 boucle `PROCESSUS ÉLEVÉ`
  (encart « aucun prompt »).
- **Vigilance.** Ne marche **pas** pour un utilisateur standard : le dire en premier.

### Persistance domaine

#### `skeleton-key` — Skeleton Key · fort · Persistance domaine

- **Le fait.** Une fois Domain Admin, on injecte dans la mémoire de LSASS sur un contrôleur de domaine : tous les
  comptes du domaine acceptent désormais un mot de passe « passe-partout », en plus du leur.
- **Pourquoi ça marche.** Le patch ajoute une clé dans le processus d'authentification ; rien n'est écrit sur le disque.
- **Prérequis / butin / portée.** Domain Admin et exécution sur un DC. Butin : un mot de passe universel, tant que le
  DC n'a pas redémarré.
- **Détection / parade.** **4769** avec `etype` 0x17 (RC4) pour un compte qui a une clé AES : le patch ne fournit que
  du RC4. Parade : Credential Guard sur les DC, redémarrage des DC après incident, détection de l'injection.
- **Outils.** mimikatz `misc::skeleton`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Contrôleur AD`. Déroulé : 1 `INJECTION · LSASS DU DC` (A→DC, encart
  « il faut être Domain Admin une fois ») ; 2 `AS-REQ · MOT DE PASSE MASTER` (A→DC) ; 3 `AS-REP · N'IMPORTE QUI`
  (DC→A, butin, `reponse`, rapproche).
- **Vigilance.** Disparaît au redémarrage du DC, et ne couvre pas AES : les deux limites vont dans le texte.

#### `dcshadow` — DCShadow · fort · Persistance domaine

- **Le fait.** On fait temporairement passer une machine contrôlée pour un contrôleur de domaine, et on lui fait
  « répliquer » vers un vrai DC la modification de notre choix : SID History, SPN, mot de passe.
- **Pourquoi ça marche.** La réplication est poussée par les DC entre eux ; un faux DC avec les bons droits est
  accepté comme source.
- **Prérequis / butin / portée.** Domain Admin, et administrateur local sur la machine qui jouera le faux DC. Butin :
  n'importe quel attribut de n'importe quel objet, avec un journal qui désigne un DC.
- **Détection / parade.** **5136** dont l'auteur est un compte machine inconnu comme DC ; **4742** ; détection
  « DCShadow » de Defender for Identity. Parade : network segmentation, surveiller les objets ordinateurs, NTLM
  désactivé de préférence.
- **Outils.** mimikatz `lsadump::dcshadow` (deux instances).
- **Diagramme.** Deux acteurs : A `Attaquant` (sous : « faux DC »), `Contrôleur AD`. Déroulé : 1 `ENREGISTRER · FAUX
  DC` (A→DC) ; 2 `RÉPLIQUER · SID HISTORY` (A→DC, encart « la modification porte la signature d'un DC ») ;
  3 `OBJET MODIFIÉ` (DC→A, butin, `reponse`, rapproche).
- **Vigilance.** À vérifier : à quel point la modification persiste (réplication vers les autres DC). Rester prudent.

#### `adminsdholder` — AdminSDHolder · fort · Persistance domaine

- **Le fait.** Toutes les heures, un processus du DC réapplique aux comptes et groupes protégés les droits de l'objet
  `AdminSDHolder`. Un droit ajouté sur cet objet se retrouve donc sur **tous** les comptes administrateurs — et revient
  sans cesse, même après nettoyage.
- **Pourquoi ça marche.** Le mécanisme protège les admins contre la perte de droits ; il ne filtre pas les droits
  ajoutés.
- **Prérequis / butin / portée.** Droit d'écriture sur `AdminSDHolder`. Butin : contrôle durable de tous les comptes
  protégés.
- **Détection / parade.** **5136** sur la DACL de `AdminSDHolder` ; ACL des comptes protégés qui changent toutes les
  heures. Parade : auditer cet objet, alerte sur toute modification.
- **Outils.** PowerView `Add-DomainObjectAcl -TargetIdentity AdminSDHolder`.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · DACL ADMINSDHOLDER ← A`
  (A→DC, encart « un droit ajouté une seule fois ») ; 2 boucle `SDPROP · TOUTES LES HEURES` (encart « le modèle est
  réappliqué à tous les comptes protégés ») ; 3 `DROITS SUR TOUS LES ADMINS` (DC→A, butin) ; 4 `CIFS · ADMIN` (A→SRV).
- **Vigilance.** C'est aussi une cause classique de « droits qui disparaissent » pour les équipes : le mentionner.

#### `sid-history` — SID History · fort · Persistance domaine

- **Le fait.** Le `SID History` d'un compte liste des SID d'un autre domaine, ajoutés à chaque ticket. Avec les droits
  suffisants, on y inscrit le SID d'un groupe privilégié : le compte accède à tout, sans être membre de rien.
- **Pourquoi ça marche.** L'attribut est prévu pour les migrations ; il est ajouté au PAC comme un groupe de plus.
- **Prérequis / butin / portée.** Domain Admin (ou `WriteProperty` sur `sIDHistory`), et LDAPS. Butin : droits du
  groupe dont on copie le SID, de façon discrète.
- **Détection / parade.** **4768**/**4769** avec SID History non vide pour un compte sans migration ; **5136** sur
  `sIDHistory`. Parade : vider les SID History inutiles, alerte sur l'attribut, filtre de SID.
- **Outils.** Impacket `addsid.py` (LDAPS), mimikatz `sid::modify`, PowerView.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `SRV01`. Déroulé : 1 `LDAP · SIDHISTORY ← SID DA`
  (A→DC, encart « LDAPS obligatoire ») ; 2 `TGS-REQ` (A→DC) / `TGS-REP` (rapproche) ; 3 `CIFS · ADMIN` (A→SRV,
  butin).
- **Vigilance.** Ne pas confondre avec ExtraSID, qui l'exploite entre domaines sans écrire l'attribut.

#### `krbtgt-double-reset` — krbtgt : réinitialiser deux fois · fort · Persistance domaine

- **Le fait.** Le compte `krbtgt` a toujours deux mots de passe valides : l'actuel et le précédent. Après un vol de
  sa clé, une seule réinitialisation laisse les tickets forgés valides. Il en faut **deux**, espacées de la réplication.
- **Pourquoi ça marche.** Le KDC accepte les tickets scellés avec l'une ou l'autre clé, pour ne pas casser les
  sessions en cours.
- **Prérequis / butin / portée.** Fiche défensive : comprendre l'opération de purge. « Butin » : les Golden Tickets
  meurent.
- **Détection / parade.** Procédure : réinitialiser, attendre plus que la durée de vie maximale d'un ticket (10 heures)
  et la réplication sur tous les DC, réinitialiser encore. Script `Reset-KrbtgtKey.ps1`.
- **Outils.** `Reset-KrbtgtKey.ps1` (Microsoft), `Get-ADReplicationPartnerMetadata`.
- **Diagramme.** Deux acteurs : A `Attaquant`, `Contrôleur AD`. Déroulé : 1 boucle `FORGER UN TGT` (encart « scellé
  avec une clé krbtgt volée ») ; 2 `TGS-REQ` (A→DC) / `TGS-REP · ACCEPTÉ` (DC→A, `reponse`, rapproche) ;
  3 `RESET 1 · ATTENDRE` (A→DC, encart « l'ancienne clé reste acceptée ») ; 4 `RESET 2` (A→DC, encart « les deux
  clés sont nouvelles ») ; 5 `TGS-REQ` (A→DC) / `REFUSÉ` (DC→A, butin, `reponse`, rapproche).
- **Vigilance.** Les « reset » sont des actions des défenseurs : le dire dans le texte, l'étiquette reste neutre.

### Hybride Entra ID & ADFS

Les six fiches ci-dessous touchent un sujet qui bouge beaucoup : **vérifier chaque fait** (cmdlet, droit, événement)
avant de l'écrire, citer les sources dans une section « Sources », et rester général quand une source manque.

#### `adsync` — Compte de synchronisation · fort · Hybride › Entra Connect

- **Le fait.** Entra Connect synchronise l'annuaire avec Entra ID grâce à un compte de service (`MSOL_…`) qui a des
  droits des deux côtés. Administrateur du serveur de synchronisation, on extrait ses secrets et on fait synchroniser
  ce qu'on veut — le mot de passe d'un Global Administrator, par exemple.
- **Pourquoi ça marche.** Le serveur Entra Connect détient les clés du royaume ; il est rarement traité comme Tier 0.
- **Prérequis / butin / portée.** Administrateur du serveur Entra Connect (et accès à sa base SQL locale). Butin :
  contrôle du tenant.
- **Détection / parade.** Synchronisations inattendues, modification d'attributs critiques (`immutableId`). Parade :
  serveur Entra Connect en Tier 0, authentification par application (plus de compte de service), Azure AD Connect
  Health et alertes.
- **Outils.** AADInternals (cmdlets de synchronisation — à vérifier).
- **Diagramme.** Acteurs : A `Attaquant`, `Entra Connect` (`backend`, sous : « serveur de synchro »), `Entra ID`
  (`backend`). Déroulé : 1 `ADMIN · SERVEUR` (A→SYNC, encart « le serveur de synchro est Tier 0 ») ; 2 boucle
  `EXTRAIRE LES SECRETS` (encart « identifiants du compte de synchro ») ; 3 `SYNCHRO · MOT DE PASSE DU GA` (A→SYNC,
  butin) ; 4 `CONNEXION · ADMIN GLOBALE` (A→CLOUD).
- **Vigilance.** Id d'acteur `SYNC` et `CLOUD` (sans accent). À vérifier : le nom exact des cmdlets AADInternals.

#### `syncvalence` — Syncvalence · fort · Hybride › Entra Connect

- **Le fait.** Présenté à Black Hat Europe 2025 (Ehizojie Oyiboroya, Nestori Syynimaa) : le compte de synchronisation
  peut réécrire l'identité et le mot de passe de n'importe quel utilisateur synchronisé, Global Administrator compris.
  Contrôler l'annuaire local, c'est contrôler le tenant.
- **Pourquoi ça marche.** La synchronisation a des droits étendus sur les identités hybrides, par conception.
- **Prérequis / butin / portée.** Compromission du compte de synchronisation (depuis l'Active Directory ou le serveur
  Entra Connect). Butin : Global Administrator.
- **Détection / parade.** À établir par la recherche. Piste : alertes sur les identités synchronisées à privilèges.
- **Outils / sources.** À établir ; chercher « Syncvalence » et le dépôt de l'auteur.
- **Diagramme.** Acteurs : A `Attaquant`, `Entra Connect` (`backend`), `Entra ID` (`backend`). Déroulé : 1 boucle
  `COMPROMETTRE LE COMPTE ADSYNC` ; 2 `RÉÉCRIRE L'IDENTITÉ` (A→SYNC, encart « attributs et mot de passe de
  n'importe quel utilisateur synchronisé ») ; 3 `GLOBAL ADMINISTRATOR` (CLOUD→A, butin).
- **Vigilance.** La flèche `CLOUD→A` traverse la ligne de vie `SYNC` : son étiquette est placée automatiquement hors
  de la ligne de vie, à contrôler sur la capture.

#### `seamless-sso` — Seamless SSO · fort · Hybride › Entra Connect

- **Le fait.** La connexion unique Entra Connect repose sur un ticket Kerberos demandé au KDC de l'Active Directory
  pour le compte `AZUREADSSOACC`. Avec la clé de ce compte, on forge ce ticket pour n'importe quel utilisateur.
- **Pourquoi ça marche.** Entra ID valide le ticket avec la clé du compte `AZUREADSSOACC`, stockée… dans l'annuaire.
- **Prérequis / butin / portée.** Clé ou mot de passe de `AZUREADSSOACC` (DCSync, dump d'un DC). Butin : Primary
  Refresh Token et jetons pour tout utilisateur du tenant.
- **Détection / parade.** **4769** pour le SPN du SSO depuis un hôte inattendu ; connexions Entra « sans MFA » pour
  des utilisateurs qui en ont. Parade : désactiver Seamless SSO, clés de `AZUREADSSOACC` à rotation (mot de passe
  renouvelé), MFA conditionnelle.
- **Outils.** AADInternals, ROADtx (à vérifier).
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `Entra ID` (`backend`). Déroulé : 1 `TGS-REQ · SPN DU SSO`
  (A→DC, encart « le SPN du SSO vit dans l'annuaire ») ; 2 `TICKET KERBEROS` (DC→A, `reponse`) ; 3 `TICKET → PRT`
  (A→CLOUD, type `http`, butin) ; 4 boucle `N'IMPORTE QUEL UTILISATEUR` (encart « avec la clé de AZUREADSSOACC »).
- **Vigilance.** Ne pas écrire le nom réel du SPN s'il contient un arobase ; ici il n'en contient pas : le vérifier.

#### `cloud-kerberos-trust` — Cloud Kerberos trust · fort · Hybride › AD vers le cloud

- **Le fait.** Avec la « confiance Kerberos cloud », un utilisateur d'Entra ID obtient des tickets Kerberos pour
  accéder aux ressources locales. Le KDC s'appuie pour cela sur un objet de l'annuaire (`AZUREADKERBEROS`) dont les
  clés sont utilisées pour ces tickets.
- **Pourquoi ça marche.** Pour que les deux mondes se fassent confiance, les clés de l'objet sont accessibles depuis
  l'Active Directory.
- **Prérequis / butin / portée.** Un compte du domaine ; à vérifier : le droit exact de lecture des clés. Butin : à
  établir par la recherche (tickets vers les ressources locales et cloud pour d'autres utilisateurs).
- **Détection / parade.** À établir par la recherche.
- **Outils / sources.** À établir ; chercher « Cloud Kerberos trust » sur The Hacker Recipes et les publications
  SpecterOps.
- **Diagramme.** Acteurs : A `Attaquant`, `Contrôleur AD`, `Entra ID` (`backend`). Déroulé : 1 `TGS-REQ · RESSOURCE
  CLOUD` (A→DC) ; 2 `TICKET · OBJET AZUREADKERBEROS` (DC→A, encart « l'objet et ses clés sont dans l'annuaire ») ;
  3 `TICKET → JETON` (A→CLOUD, butin).
- **Vigilance.** Fiche à produire **seulement** une fois les faits établis. Sinon : texte court et schéma limité aux
  trois étapes ci-dessus, avec les incertitudes signalées.

#### `prt-theft` — Vol de PRT · fort · Hybride › AD vers le cloud

- **Le fait.** Le Primary Refresh Token (PRT) est le sésame d'un appareil inscrit dans Entra ID. Volé avec sa clé de
  session, il sert depuis n'importe où : les jetons obtenus valent une authentification multifacteur.
- **Pourquoi ça marche.** Le PRT prouve que l'appareil est conforme et l'utilisateur connecté ; Entra ID n'exige pas
  que la demande vienne de l'appareil lui-même.
- **Prérequis / butin / portée.** Administrateur local sur un appareil inscrit (ou un dump de LSASS). Butin : jetons
  pour l'utilisateur de l'appareil, MFA comprise.
- **Détection / parade.** Connexions depuis un appareil inconnu pour un PRT connu ; alertes « PRT » dans Entra ID
  Protection. Parade : TPM (clé non exportable), accès conditionnel exigeant la conformité, Credential Guard.
- **Outils.** ROADtx, mimikatz `lsadump::cloudap`, AADInternals.
- **Diagramme.** Acteurs : A `Attaquant` (sous : « admin local »), `Poste` `cible`, `Entra ID` (`backend`). Déroulé :
  1 `DUMP · PRT + CLÉ` (A→Poste) ; 2 `PRT · CLÉ DE SESSION` (Poste→A, butin, `reponse`, rapproche) ;
  3 `JETON · MFA SATISFAITE` (A→CLOUD).
- **Vigilance.** À vérifier : le nom des cmdlets ROADtx et les composants exacts (PRT, clé de session, contexte).

#### `adfs-golden` — Golden Federation · fort · Hybride › ADFS

- **Le fait.** Un serveur ADFS signe les jetons SAML avec son certificat de signature. Avec ce certificat (et la clé
  qui protège sa clé privée), on forge des jetons pour n'importe quel utilisateur — pour toujours.
- **Pourquoi ça marche.** Les applications de confiance (Office 365, applications métiers) croient tout jeton signé
  par la fédération.
- **Prérequis / butin / portée.** Administrateur du serveur ADFS. Butin : accès à toutes les applications fédérées,
  pour n'importe quel utilisateur, même après réinitialisation des mots de passe.
- **Détection / parade.** Jetons pour des utilisateurs hors horaires, depuis des lieux inhabituels ; audit ADFS.
  Parade : migrer hors ADFS (Entra ID natif), rotation des certificats, serveur ADFS en Tier 0.
- **Outils.** ADFSDump, ADFSPoison (à vérifier).
- **Diagramme.** Acteurs : A `Attaquant`, `ADFS` (`backend`, sous : « serveur de fédération »), `Cloud` (`backend`,
  sous : « applications fédérées »). Déroulé : 1 `ADMIN · SERVEUR ADFS` (A→ADFS) ; 2 `CERT · SIGNATURE + DKM`
  (ADFS→A, butin, `reponse`, rapproche) ; 3 boucle `FORGER UN JETON SAML` ; 4 `CONNEXION · N'IMPORTE QUI` (A→CLOUD).
- **Vigilance.** La clé privée du certificat est protégée par DPAPI avec une clé de groupe stockée dans l'annuaire
  (DKM) : le dire, c'est le cœur de la persistance.

---

## 2. Ordre conseillé des lots

Un lot = 6 à 8 fiches, à faire dans cet ordre. Après chaque lot : `python3 tools/attaques-ad/build.py` (sans argument)
pour tout régénérer, puis `hugo` et copie de `public/` à la racine du dépôt.

1. **Cœur du domaine** — `dcsync`, `pass-the-hash`, `pass-the-ticket`, `pass-the-certificate`, `petitpotam`,
   `printerbug`, `empoisonnement-llmnr`, `mitm6`.
2. **Certificats (suite)** — `esc8`, `esc4`, `shadow-credentials` (déjà faite : passer), `esc9`, `esc10`, `esc16`,
   `certifried`, puis `esc2-esc3`, `esc6`, `esc11`, `esc15`.
3. **Délégations et ACL** — `delegation-contrainte`, `s4u2self`, `overpass-the-hash`, `genericall-groupe`,
   `droits-ordinateur`, `writeowner-writedacl`, `gpo-abuse`, `exchange-windows-permissions`, `badsuccessor`.
4. **Persistance et confiances** — `skeleton-key`, `dcshadow`, `adminsdholder`, `sid-history`, `krbtgt-double-reset`,
   `extrasid`, `trust-ticket`, `diamond-ticket`.
5. **Secrets du domaine** — `gpp-cpassword`, `laps`, `gmsa`, `ntdsdit`, `lsass`, `token-impersonation`,
   `ticket-export`, `password-spraying`.
6. **Local et écosystème** — `potato`, `privileges`, `groupes-integres`, `printnightmare`, `uac-bypass`,
   `execution-distante`, `mssql-liens`, `sauvegardes-ntds`.
7. **Périphériques** — `proxylogon`, `proxyshell`, `wsus`, `sccm-pxe`, `sccm-client-push`, `sccm-naa`,
   `relais-exchange`, `privexchange`.
8. **Relais et réseau (suite)** — `webdav-webclient`, `cve-2025-33073`, `drop-the-mic`, `dfscoerce-shadowcoerce`,
   `adidns`, `wpad`, `delegation-non-contrainte`.
9. **Hybride** — `adsync`, `seamless-sso`, `prt-theft`, `adfs-golden`, `syncvalence`, `cloud-kerberos-trust`, `esc17`.
