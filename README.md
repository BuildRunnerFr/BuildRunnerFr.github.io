# ethanblombou.com

Site personnel d'Ethan Blombou : <https://ethanblombou.com> (français) et <https://ethanblombou.com/en/> (anglais).

Site statique sans framework, publié par Cloudflare Pages à chaque fusion dans la branche `main`. L'adresse du site est réglée par `SITE`, en haut de `build.py`.

## Ce que contient le site

- **L'accueil** (`index.html`, `en/index.html`) : ce que je fais en ce moment, les projets, à propos, parcours, compétences et certifications, GitHub, à côté, contact. L'ordre des sections et du menu vient de `SECTIONS`, en haut de `build.py`.
- **Une page par projet** (`projets/<nom>/`, `en/projects/<name>/`) : un résumé, le classement s'il y en a un, comment ça marche en quatre étapes (clé `flow`), ma partie, puis le projet raconté en quelques blocs courts et sans jargon (clé `story`), les photos, les technologies et les langages du dépôt.

## Modifier le contenu

Les textes sont dans `content/fr.json` et `content/en.json` (les projets dans `projects.list`). Tout le reste est généré :

```bash
python3 build.py
```

Aucune dépendance : Python 3 standard. Pour prévisualiser : `python3 -m http.server 4173`.

Relancer aussi `python3 build.py` après avoir modifié un script (`assets/js/`), la feuille de style ou l'image d'aperçu de partage (`assets/og.png`) : les pages appellent ces fichiers avec un numéro tiré de leur contenu (`main.js?v=…`), pour que le navigateur d'un visiteur déjà venu, ou le site où le lien est partagé, recharge la nouvelle version tout de suite.

## Mettre à jour les données GitHub

Les chiffres, les dates et les langages des dépôts (`content/github.json`) sont un relevé daté. Le calendrier compte aussi les dépôts privés (un nombre par jour, jamais un nom), tant que le réglage « Private contributions » du profil GitHub est activé. Pour le refaire (il faut l'outil `gh`, connecté au compte) :

```bash
python3 tools/github_stats.py && python3 build.py
```

## Ajouter une photo à une expérience

1. Déposer la photo en trois largeurs dans `assets/photos/`, recadrée en portrait 4:5 : `nom-320.webp`, `nom-480.webp` et `nom-960.webp` (par exemple `cwebp -q 76 -resize 320 0 photo.jpg -o nom-320.webp`). Le site propose toutes les largeurs trouvées, et chaque écran télécharge la plus petite qui suffit.
2. Dans `content/fr.json` et `content/en.json`, ajouter à l'expérience concernée :
   `"photos": [{"stem": "nom", "w": 960, "h": 1200, "alt": "ce que montre la photo", "caption": "légende courte"}]`
3. Relancer `python3 build.py`.

## Apparence

Une seule feuille, `assets/css/style.css`, dans l'ordre de la page. Les couleurs et les tailles communes sont en haut (`:root`) : fond blanc, lavande pour les surfaces, bleu nuit pour les classements et le contact, un violet vif, et un jaune réservé aux coupes et à l'adresse e-mail.

Les dessins en pixels viennent de deux endroits : les petites icônes sont dans `PIX`, dans `build.py` ; les scènes (NodeHop, SlideBank, Amnesia), le fond tramé et l'horizon sont dans `tools/pixel_art.py`.

## Ajouter ou modifier un projet

Dans `projects.list` des deux fichiers de contenu. Champs utiles :

- `site` : l'adresse du projet en ligne ; un bouton « Voir le site » apparaît sur sa page. `site_label` change le texte du bouton.
- `url` sans `repo` : pour un dépôt public qui n'est pas sur mon compte (projet d'équipe). Le bouton « Voir sur GitHub » pointe vers `url` ; les langages ne sont pas relevés.
- `cover.focus` : le cadrage de la couverture, par exemple `"50% 42%"`. `cover.bleed` : la photo remplit toute la tuile. `cover.art` : un dessin en pixels, posé sur le fond tramé sans cadre.
- `card` : une autre image pour la carte de l'accueil, quand celle de la page ne convient pas (mêmes champs que `cover`).
- `tile` : `"rank"` montre le classement à la place d'une image (avec `rank.prizes`, les lots gagnés) ; `"logo"` montre le logo de l'organisateur.
- `award` (avec `rank`) : le hackathon du projet. `tag` s'affiche sous l'image sur l'accueil, à la suite du classement ; `event` et `detail` remplissent le bloc « Hackathon » en haut de la page, avec les lots de `rank.prizes`.
- `tag` : pour un projet sans classement, la ligne au-dessus de son nom sur l'accueil (« Hackathon Kaoly, en duo », « Open source »).
- `palm` : pour un hackathon sans classement, le mot affiché dans la frise « Mes hackathons », en tête des projets (« Solo », « Duo »). La frise elle-même est dans `projects.palmares`.
- `flow` : quatre étapes `[nom, technologie, phrase]`, reliées par une ligne en pointillé (« Comment ça marche »).
- `story` : le récit de la page du projet, une liste de `[titre, paragraphe]`.
- `shot` : une capture montrée dans la page, avec sa légende ; `photo` : une petite photo souvenir.
- `photos` : une rangée de photos sur la page du projet, même format que les photos d'une expérience (`stem`, `w`, `h`, `alt`, `caption`), fichiers dans `assets/photos/`.
- `video` : une vidéo sur la page du projet, `{"src": "/assets/video/nom.mp4", "poster": "/assets/video/nom.jpg", "w": 1920, "h": 1080, "alt": "…", "caption": "…"}`.

## En ce moment, mangas, certifications

- « En ce moment », en haut de l'accueil : la liste est dans `hero.now.items`. `icon` choisit une icône en pixels ; dans `what`, `{nodehop}` ou toute autre clé de projet devient le lien vers sa page.
- Étagère de mangas : la liste est dans `life.shelf.items`. Chaque livre prend sa couverture dans `assets/mangas/<slug>-160.webp` et `<slug>-320.webp` ; sans image, il affiche son titre et son auteur. Les couvertures sont celles des éditions officielles et appartiennent à leurs éditeurs ; elles sont montrées en petit, pour désigner les œuvres, sans but commercial.
- Certifications : la liste est dans `certs.items`. `state` vaut `earned` ou `progress` ; `badge` donne l'image dans `assets/badges/`, sinon `icon` choisit une icône en pixels. Les classements des hackathons restent sur les projets.

## Organisation

- `build.py` : gabarits HTML et génération de toutes les pages, de `404.html` et de `sitemap.xml` (la date d'une page n'y change que si son texte a changé)
- `_redirects` : les anciennes adresses, lues par Cloudflare Pages
- `content/` : textes français et anglais
- `assets/css/style.css`, `assets/js/main.js` : styles et interactions
- `assets/js/pixel.js` : le nom du haut de page. Le texte est dessiné hors écran puis découpé en petites cases ; une lueur violette suit le curseur, et un plus court chemin (Dijkstra, l'algorithme d'OSPF) le rejoint en contournant les lettres. Sans JavaScript, le titre reste un texte normal
- `assets/og.png` : l'image montrée quand on partage un lien du site (LinkedIn, messageries), 1200 × 630. Elle est dessinée par la page `tools/og.html`, dans le style du haut de l'accueil (nom en pixels, lueur, route). Pour la refaire après avoir modifié cette page, sur un Mac : `swift tools/og_image.swift && python3 build.py`
- `assets/pixel-*.svg` : le fond tramé des couvertures, les scènes de NodeHop, SlideBank et Amnesia, et l'horizon au-dessus du contact (mer, soleil, phare), dessinés par `python3 tools/pixel_art.py`
- `assets/photos/` : photos en WebP, plusieurs largeurs par image (`nom-320.webp`, `nom-480.webp`…). Même principe pour les couvertures de projets : `triad-cockpit.webp` et ses réductions `triad-cockpit-800.webp`, `triad-cockpit-1200.webp`
- `assets/logos/` : logos des organisations, non modifiés. Pour les logos en image, le site sert une copie réduite en WebP sans perte (`.webp`) ; le fichier d'origine reste à côté (`.png`)
- `assets/logos/<nom>-dark.*` : la version des logos pour un fond sombre (`python3 tools/dark_logos.py`, il faut Pillow). Le site ne s'en sert plus ; elles restent en réserve
- `assets/icons/` : icônes des technologies, issues de Simple Icons
- Polices : aucune n'est embarquée. Le site demande Geist si elle est installée chez le visiteur, sinon il prend la police du système

Les logos et marques appartiennent à leurs détenteurs respectifs.
