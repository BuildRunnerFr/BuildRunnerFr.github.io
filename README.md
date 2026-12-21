# ethanblombou.com

Site personnel d'Ethan Blombou : <https://ethanblombou.com> (français) et <https://ethanblombou.com/en/> (anglais).

Site statique sans framework, publié par Cloudflare Pages à chaque fusion dans la branche `main`. L'adresse du site est réglée par `SITE`, en haut de `build.py`.

## Ce que contient le site

- **L'accueil** (`index.html`, `en/index.html`) : à propos, compétences, parcours, projets, certifications, chiffres, à côté, contact.
- **Une page par projet** (`projets/<nom>/`, `en/projects/<name>/`) : résumé, ma partie, puis le projet raconté en quelques blocs courts et sans jargon (clé `story`), les photos, les technologies et les langages du dépôt.
- **Une version jeu** de l'accueil, retirée du site pour l'instant (`PLAY = False` dans `build.py`) : une discussion à choix avec Ethan, puis une carte de son parcours. Passer `PLAY` à `True` et relancer `python3 build.py` la remet, avec ses boutons « Jouer mon parcours » (haut de page et bas de la section « À côté ») et l'adresse `/#jeu`. Code dans `assets/js/play.js`, répliques dans la clé `play` des contenus.

## Modifier le contenu

Les textes sont dans `content/fr.json` et `content/en.json` (les projets dans `projects.list`). Tout le reste est généré :

```bash
python3 build.py
```

Aucune dépendance : Python 3 standard. Pour prévisualiser : `python3 -m http.server 4173`.

Relancer aussi `python3 build.py` après avoir modifié un script (`assets/js/`), la feuille de style ou l'image d'aperçu de partage (`assets/og.png`) : les pages appellent ces fichiers avec un numéro tiré de leur contenu (`main.js?v=…`), pour que le navigateur d'un visiteur déjà venu, ou le site où le lien est partagé, recharge la nouvelle version tout de suite.

## Mettre à jour les données GitHub

Les chiffres, les dates et les langages des dépôts (`content/github.json`) sont un relevé daté. Pour le refaire (il faut l'outil `gh`, connecté au compte) :

```bash
python3 tools/github_stats.py && python3 build.py
```

## Ajouter une photo à une expérience

1. Déposer la photo en trois largeurs dans `assets/photos/`, recadrée en portrait 4:5 : `nom-320.webp`, `nom-480.webp` et `nom-960.webp` (par exemple `cwebp -q 76 -resize 320 0 photo.jpg -o nom-320.webp`). Le site propose toutes les largeurs trouvées, et chaque écran télécharge la plus petite qui suffit.
2. Dans `content/fr.json` et `content/en.json`, ajouter à l'expérience concernée :
   `"photos": [{"stem": "nom", "w": 960, "h": 1200, "alt": "ce que montre la photo", "caption": "légende courte"}]`
   Les photos d'une expérience apparaissent aussi à son étape sur la carte de la version jeu.
3. Relancer `python3 build.py`.

## Thème

Le site est sombre pour tout le monde (`THEME_CHOICE = False` dans `build.py`). La version claire existe dans la feuille de style ; passer `THEME_CHOICE` à `True` remet le bouton qui laisse le visiteur choisir. Les décors de fond (quadrillage, points, cercles, petits réseaux, halos) sont en fin de bloc « Sections » de `assets/css/style.css`, un par côté et par section.

## Ajouter ou modifier un projet

Dans `projects.list` des deux fichiers de contenu. Champs utiles :

- `start` et `end` (AAAA-MM-JJ) : les dates montrées dans la chronologie. Sans elles, le site prend celles du dépôt GitHub (premier commit, dernier push), qui sous-estiment souvent le temps passé.
- `site` : l'adresse du projet en ligne ; un bouton « Voir le site » apparaît sur sa page.
- `url` sans `repo` : pour un dépôt public qui n'est pas sur mon compte (projet d'équipe). Le bouton « Voir sur GitHub » pointe vers `url` ; les langages ne sont pas relevés, et les dates viennent de `start` et `end`.
- `cover.focus` : le cadrage de la couverture, par exemple `"50% 42%"`. `cover.bleed` : la photo remplit toute la tuile.
- `card` : une autre image pour la carte de l'accueil, quand celle de la page ne convient pas (mêmes champs que `cover`).
- `tile` : `"rank"` montre le classement à la place d'une image (avec `rank.prizes`, les lots gagnés) ; `"logo"` montre le logo de l'organisateur.
- `award` (avec `rank`) : le hackathon du projet. `tag` s'affiche sous l'image sur l'accueil, à la suite du classement ; `event` et `detail` remplissent le bloc « Hackathon » en haut de la page, avec les lots de `rank.prizes`.
- `palm_note` : pour un hackathon sans classement, la mention affichée dans le palmarès des certifications (par exemple « à deux, avec Nicolas ») à la place de « projet solo, sans classement ».
- `story` : le récit de la page du projet, une liste de `[titre, paragraphe]`.
- `shot` : une capture montrée dans la page, avec sa légende ; `photo` : une petite photo souvenir.
- `photos` : une rangée de photos sur la page du projet, même format que les photos d'une expérience (`stem`, `w`, `h`, `alt`, `caption`), fichiers dans `assets/photos/`.
- `video` : une vidéo sur la page du projet, `{"src": "/assets/video/nom.mp4", "poster": "/assets/video/nom.jpg", "w": 1920, "h": 1080, "alt": "…", "caption": "…"}`.

## Mangas, certifications

- Étagère de mangas : la liste est dans `life.shelf.items`. Chaque livre prend sa couverture dans `assets/mangas/<slug>-160.webp` et `<slug>-320.webp` ; sans image, il affiche son titre et son auteur. Les couvertures sont celles des éditions officielles et appartiennent à leurs éditeurs ; elles sont montrées en petit, pour désigner les œuvres, sans but commercial.
- Certifications et distinctions : la liste est dans `certs.items`. `state` vaut `earned` ou `progress` ; `badge` donne l'image dans `assets/badges/`, sinon `icon` choisit une icône en pixels ; `project` ajoute un lien vers la page du projet.

## Organisation

- `build.py` : gabarits HTML et génération de toutes les pages
- `content/` : textes français et anglais
- `assets/css/style.css`, `assets/js/main.js` : styles et interactions (dont le clavier de piano de la section « À côté », synthétisé dans le navigateur, sans fichier son)
- `assets/js/pixel.js` : le nom du haut de page. Le texte est dessiné hors écran puis découpé en petites cases ; une lueur violette suit le curseur, et un plus court chemin (Dijkstra, l'algorithme d'OSPF) le rejoint en contournant les lettres. Sans JavaScript, le titre reste un texte normal
- `assets/og.png` : l'image montrée quand on partage un lien du site (LinkedIn, messageries), 1200 × 630. Elle est dessinée par la page `tools/og.html`, dans le style du haut de l'accueil (nom en pixels, lueur, route). Pour la refaire après avoir modifié cette page, sur un Mac : `swift tools/og_image.swift && python3 build.py`
- `assets/pixel-cloud.svg`, `assets/pixel-horizon.svg` : le fond tramé des couvertures et l'horizon du pied de page (mer, soleil, phare), dessinés par `python3 tools/pixel_art.py`
- `assets/photos/` : photos en WebP, plusieurs largeurs par image (`nom-320.webp`, `nom-480.webp`…). Même principe pour les couvertures de projets : `triad-cockpit.webp` et ses réductions `triad-cockpit-800.webp`, `triad-cockpit-1200.webp`
- `assets/logos/` : logos des organisations, non modifiés. Pour les logos en image, le site sert une copie réduite en WebP sans perte (`.webp`) ; le fichier d'origine reste à côté (`.png`)
- `assets/logos/<nom>-dark.*` : la version du logo pour le thème sombre (texte noir passé en clair), fabriquée par `python3 tools/dark_logos.py` (il faut Pillow). Quand elle existe, le site la montre à la place de l'original en thème sombre ; les logos n'ont plus de plaque blanche. Pour un nouveau logo au texte sombre, ajouter sa règle dans ce script ou déposer à la main un fichier `<nom>-dark.svg`
- `assets/icons/` : icônes des technologies, issues de Simple Icons
- Polices : aucune n'est embarquée. Le site demande Geist si elle est installée chez le visiteur, sinon il prend la police du système

Les logos et marques appartiennent à leurs détenteurs respectifs.
