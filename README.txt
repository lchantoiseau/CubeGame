Prototype de jeu de tir 2D minimaliste (Pygame)
📌 Description générale

Cube Game est un jeu de tir 2D en vue du dessus, développé en Python avec Pygame.
Le concept repose sur une esthétique minimaliste : tout est composé de cubes (joueur, ennemis, projectiles).

Le joueur évolue librement dans une arène 2D, se déplace avec ZQSD, vise et tire à la souris, et doit survivre à des vagues d’ennemis qui le poursuivent.

Le projet est conçu comme un prototype évolutif, versionné pas à pas, en mettant l’accent sur :

la clarté du code

le ressenti de jeu (feedback visuel & sonore)

une base solide pour évoluer vers un vrai jeu arcade

🎯 Objectifs du projet

Créer un shooter 2D simple mais satisfaisant

Apprendre / pratiquer :

Pygame

logique de jeu (boucle, collisions, états)

UI (menus, boutons)

effets visuels et audio

Construire un projet progressif et proprement versionné

🧩 Historique des versions & ajouts
🟢 v0.0.1 — Prototype de base

🎯 Objectif : faire bouger quelque chose à l’écran

Fonctionnalités

Joueur représenté par un cube

Carte 2D vide

Déplacement avec ZQSD

Fenêtre simple (pas plein écran)

Aucun ennemi, aucun tir

👉 Version purement technique, pour valider les bases.

🟡 v0.0.2 — Premier gameplay

🎯 Objectif : interagir

Ajouts

🔫 Tir à la souris

🟥 Ennemis cubes

💥 Collisions balle → ennemi

🎯 Correction de la trajectoire des projectiles

🎯 Curseur personnalisé type jeu de tir

📺 Passage en plein écran

📏 Taille du joueur et des ennemis réduite

👉 Le jeu devient jouable.

🟠 v0.0.3 — Danger réel

🎯 Objectif : introduire la menace

Ajouts

👹 Les ennemis se déplacent vers le joueur

💀 Collision ennemi → joueur = mort

🔁 Retour automatique au menu après la mort

🔄 Reset propre de la partie

👉 Boucle de gameplay complète.

🔵 v0.0.4 — Survie & progression

🎯 Objectif : donner de la profondeur

Ajouts

❤️ Points de vie (3 PV) au lieu de mort instantanée

📈 Score

🌊 Vagues d’ennemis

⛔ Limite à 3 vagues max

⏱️ Cooldown de dégâts pour éviter le “one-frame kill”

👉 Le joueur peut survivre et progresser.

🟣 v0.0.5 — Stabilisation & polish

🎯 Objectif : solidifier la base

Ajouts / Corrections

🚫 Correction des collisions entre ennemis

📍 Ennemis ne spawnent plus trop près du joueur

🧱 Tentative d’ajout de murs (finalement supprimés)

🔊 Sons (tir, impact, mort)

🏆 Scoreboard

🎨 Menu refait (moins “moche” 😄)

👉 Jeu plus stable et plus propre.

🔴 v0.0.6 — Juice & Feel

🎯 Objectif : ressenti et immersion

Ajouts visuels

✨ Flash de tir

💥 Effets d’impact (particules)

☄️ Traînées de balles

🌌 Fond animé (particules en mouvement)

Ajouts audio

🔫 Son de tir

💥 Son d’impact

💀 Son de mort

🎵 Musique de fond (optionnelle)

Menu amélioré

🖱️ Menu avec boutons cliquables

Nouvelle partie

Options (placeholder)

Quitter

📈 Affichage du meilleur score

🎮 UI claire et extensible

👉 Le jeu commence à ressembler à un vrai jeu.

🧱 État actuel du projet — v0.0.7
Fonctionnalités existantes

- Shooter 2D top-down
- Plein écran
- Déplacement fluide
- Tir précis à la souris
- Ennemis poursuivant le joueur
- Points de vie
- Score + vagues
- Menu UI complet (Nouvelle partie / Options / Quitter)
- Effets visuels & audio (particules, flashes, sons)
- Options et contrôles réassignables (voir ci‑dessous)
- Code structuré et lisible

Architecture

- 1 fichier principal (`main.py`)
- Dossier `assets/` pour les sons et musiques
- Système d’états : Menu, Jeu, Options

🟣 v0.0.7 — Pause, Options, Contrôles & Polish

Ajouts et corrections majeures :

- Menu de Pause : ajout d'un état `paused` et d'un menu Pause (Reprendre, Menu principal, Options, Quitter). Le menu Options est accessible depuis le Menu principal et depuis la Pause.
- Feedback dégâts amélioré : clignotement du joueur (invincibilité temporaire), petit effet "hit" (cercle qui s'étend et s'estompe), flash rouge d'impact et contours lumineux pour mieux visualiser les collisions.
- Séparation ennemis-ennemis : simple poussée pour éviter que les ennemis se chevauchent et s'empilent.
- Options : page pour régler le volume de la musique et des SFX, bascule plein écran; ces réglages sont persistés.
- Contrôles réassignables : page "Touches" permettant d'assigner des touches et des boutons souris aux actions (`up`, `down`, `left`, `right`, `shoot`, `pause`). Les boutons souris sont supportés et codés comme valeurs négatives (ex. `-1` = clic gauche).
- Confirmation visuelle : overlay indiquant que le jeu attend une touche lors d'une réassignation, et un petit message (toast) confirmant la nouvelle assignation.
- Persistance : les réglages (volumes, fullscreen, keybindings) sont sauvegardés dans `settings.json` et appliqués au lancement.
- Corrections diverses : restauration du comportement des vagues et de l'invincibilité, correction d'un bug d'ajout de particules (acceptation de tuples ou `Vector2`), amélioration de la mise en page des éléments d'Options.

Notes pour développeurs :

- Les réassignations de boutons souris sont encodées négativement (ex. `-1` pour Left, `-3` pour Right) afin de différencier des constantes clavier POSITIVES utilisées par Pygame.
- Le fichier `settings.json` est créé automatiquement lors de la première sauvegarde des options.

Améliorations potentielles : sliders pour les volumes (au lieu des boutons +/-), animations de fade pour les toasts, détection de conflit d'assignation (optionnelle).
 
🟢 v0.0.8 — Spawns en groupes & délai entre manches

Ajouts :

- Délai entre chaque manche : une courte pause est introduite avant le début d'une nouvelle vague pour laisser respirer le joueur.
- Spawns en groupes : les ennemis apparaissent par petits groupes espacés (plutôt que tous d'un coup), améliorant le rythme et la lisibilité.
- Message central : affichage temporaire "Vague X" lors du début d'une vague, avec compteur de spawn restant si la vague est en train d'être générée.

Ces ajouts améliorent le rythme du jeu et offrent des fenêtres courtes pour le joueur entre les vagues.

Détails techniques et UI :

- Les vagues sont désormais planifiées et générées par petits groupes (taille de groupe configurable par une constante), avec un intervalle entre chaque groupe pour lisibilité.
- Un délai (configurable) est ajouté entre la fin d'une vague et le début de la suivante.
- HUD étendu : affichage permanent en haut à gauche de l'écran : PV, Score, Vague (X/Y) et Ennemis restants (actifs + à spawn).
- Message bref en haut-centre indiquant la nouvelle vague (format réduit) et, si la vague est en cours de génération, un petit texte indiquant le compte à rebours du prochain groupe et le nombre d'ennemis restants.
- Correction : meilleure résolution des collisions ennemis-ennemis (séparation robuste pour éviter l'empilement/jitter).

Notes pour développeurs :

- Les paramètres de spawn (taille de groupe, intervalle entre groupes, délai entre vagues) sont définis par des constantes dans `main.py` et peuvent être exposés dans Options si désiré.
- Le système affiche une notification visuelle si des fichiers audio sont manquants ou non pris en charge (utile pour le debug de `assets/`).

🟩 v0.0.9 — Ennemis tireurs & grenades

Ajouts :

- Ennemis tireurs (rares) : une petite proportion d'ennemis peut désormais tirer des projectiles lents vers le joueur. Leur cadence de tir est basse (tunable via `SHOOTER_ROF`) et ils sont rendus en orange pour les distinguer.
- Projectiles ennemis : les tirs ennemis sont des projectiles visibles (ligne orange) qui infligent des dégâts au joueur et respectent la logique d'invincibilité; ils sont nettoyés quand hors-écran.
- Grenades joueur : le joueur peut lancer une grenade (clic droit ou touche `E`) qui parcourt une distance limitée, explose après un fuseur ou au contact, et inflige des dégâts en zone (aux ennemis **et** au joueur). Cooldown par défaut : 10s.
- Collisions grenade : les grenades détectent les collisions sur leur trajectoire et explosent au contact (utilise la même logique AOE que l'explosion par fuseur).
- HUD : affichage du statut de la grenade (prête / cooldown) dans le coin HUD.

Détails techniques et notes pour développeurs :

- Constantes importantes : `SHOOTER_CHANCE`, `SHOOTER_ROF`, `SHOOTER_BULLET_SPEED`, `GRENADE_COOLDOWN`, `GRENADE_FUSE`, `GRENADE_SPEED`, `GRENADE_MAX_DIST`, `GRENADE_RADIUS`, `GRENADE_DAMAGE` (toutes définies dans `main.py`).
- Les grenades sont représentées par une liste `grenades` et les explosions par `explosions` (effet visuel + TTL). `reset_game()` vide ces listes et réinitialise le cooldown.
- Les shooters sont stockés dans `shooter_enemies` (méta) et leurs tirs dans `enemy_bullets`.
- Comportement suggéré pour l'avenir : trajectoire en arc (gravité) pour la grenade, son d'explosion et limitation du nombre de shooters par vague selon le tuning voulu.

Corrections & améliorations récentes :

- Correction : crash lors de la détection de collision grenade → ennemi (utilisation de la propriété `rect` pour les tests de collision).
- Amélioration : les ennemis de type *exploder* provoquent une explosion qui endommage désormais aussi le joueur et peut déclencher des explosions en chaîne si tuées par une grenade.
- Correction visuelle : suppression du contour orange autour des ennemis « shooters ».
- Correction visuelle : suppression de l'affichage des PV au-dessus des tanks (plus propre).
- Correction : les tanks ne se bloquent plus — les ennemis utilisent maintenant une position flottante (`pos`) pour le mouvement afin d'éviter les arrêts liés à la troncature entière.
- Amélioration : collision joueur ↔ ennemi — les ennemis sont repoussés lorsqu'ils se retrouvent superposés au joueur (évite qu'ils restent collés dessus).

---

🟩 v0.0.10 — Arme Laser

Ajouts :

- Nouvelle arme : Laser (touche 3 pour sélectionner, puis . pour activer)
- Rayon laser continu : un puissant faisceau qui traverse l'écran et endommage tous les ennemis sur sa trajectoire
- Durée d'activation : 5 secondes de tir continu sans interruption
- Système de refroidissement : 2 secondes d'attente obligatoire entre deux utilisations
- Visuel dynamique : rayon cyan lumineux avec effet de glow, particules d'orange au contact, pointe d'impact
- Mécanique de dégâts : damage continu (0.5 par frame au premier contact, puis 0.3 par frame), parfait pour éliminer plusieurs ennemis rapidement
- HUD amélioré : affichage du statut laser (actif / refroidissement) avec countdown, arme actuellement sélectionnée

Détails techniques :

- Paramètres configurables : durée (5s), cooldown (2s), damage par frame (0.5 initial, 0.3 continu)
- Le laser suit la position de la souris en temps réel et inflige des dégâts à tous les ennemis dans son rayon (width: 8px + rayon ennemi)
- Gestion correcte des exploders : les ennemis exploseurs tués par le laser déclenchent leurs explosions en chaîne
- Système de refroidissement robuste : tracking de la dernière désactivation pour empêcher la réutilisation avant cooldown
- Effets visuels : glow particles le long du rayon, effets d'impact orange, aura luminescente à la pointe

Contrôles du laser :
- Touche 3 : sélectionner l'arme Laser
- Touche . (point) : activer le laser (si prêt)
- Mouvez la souris pour diriger le rayon

Notes pour développeurs :

- Variables de stato : `laser_active`, `laser_start_time`, `laser_targets`, `laser_last_deactivate`
- Constantes : définies dans la table `weapons[3]` avec `duration` (5.0s) et `cooldown` (15.0s)
- Fonction clé : `laser_activate()` gère la vérification du cooldown et l'activation
- Logique de dégâts : boucle sur tous les ennemis avec test de proximité ray-circle (distance from point to line segment)
- Collision laser-ennemi : gestion robuste du damage avec tracking des cibles déjà touchées pour éviter les pics de dégâts

Possibilités d'évolution :
- Augmentation du dégâts par upgrades
- Variation de couleur selon la charge/énergie restante
- Son d'activation/désactivation spécifique
- Surcharge de l'arme (accumulation de chaleur, temps d'utilisation limité)
- Amélioration visuelle : onde de choc ou distorsion d'écran lors de l'activation

---