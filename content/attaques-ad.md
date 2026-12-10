---
title: "Attaques Active Directory"
date: 2026-12-10
draft: false
---

Des séquences animées pour comprendre la mécanique des attaques Active Directory : qui parle au contrôleur de domaine, ce qu'il obtient en retour, et où la faille se trouve exactement. Chaque diagramme se lit comme une conversation entre l'attaquant, le DC et la cible — avance étape par étape avec les boutons, ou lance la lecture.

## Kerberoasting

Un compte du domaine, sans privilège particulier, suffit pour demander un ticket de service (TGS). Le contrôleur de domaine le chiffre avec le hash NTLM du compte de service : l'attaquant n'a plus qu'à le craquer hors ligne — vite si RC4, lentement si AES-256.

<div class="ad-diagrams">
<iframe src="/diagrams/kerberoasting.html" title="Séquence animée d'une attaque Kerberoasting" class="ad-diagram-frame" loading="lazy"></iframe>
</div>

*AS-REP Roasting et RBCD (Resource-Based Constrained Delegation) rejoindront bientôt cet onglet.*

<style>
.ad-diagrams { margin: 1.5rem 0 2.5rem; }
.ad-diagram-frame {
  display: block;
  width: 100%;
  height: 930px;
  border: 1px solid rgba(134, 142, 150, 0.45);
  border-radius: 8px;
  background: #212121;
}
@media (max-width: 767px) {
  .ad-diagram-frame { height: 1030px; border-radius: 6px; }
}
</style>
