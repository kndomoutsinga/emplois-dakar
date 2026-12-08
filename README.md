# Radar Emploi Dakar

Une page web gratuite qui rassemble les offres d'emploi du Sénégal en **communication, marketing, design/infographie, gestion/management, relation client/call center** et **petits jobs**, mise à jour toute seule 4 fois par jour.

- La page : `https://kndomoutsinga.github.io/emplois-dakar/` (une fois les étapes ci-dessous faites)
- Hébergement : GitHub Pages (gratuit)
- Mise à jour : GitHub Actions (gratuit pour un dépôt public)

## Ce que fait la page

- Onglets par domaine, avec le nombre d'offres. Sur ordinateur et tablette : la liste à gauche, le détail de l'offre à droite. Sur téléphone : on touche une offre et le détail s'ouvre en plein écran (bouton « Retour aux offres »).
- Badge **Nouveau** sur les offres apparues depuis la dernière visite.
- **Comment postuler** : email, téléphone (avec bouton WhatsApp pour les numéros mobiles) ou lien de candidature quand l'offre les donne.
- Badges utiles : date limite, stage, années d'expérience demandées, grande organisation, **Nationalité à vérifier** (l'offre parle de nationalité, UEMOA, CEDEAO, ressortissants...).
- Filtres : nouveautés, Dakar seulement, stages, avec contact direct, petites structures, cacher les postes seniors. La vente (prospection, porte-à-porte, flyers...) est cachée par défaut ; la relation client et les call centers restent visibles dans leur onglet.
- **J'ai postulé** : la liste des candidatures, la date, le statut et un rappel « à relancer » après 7 jours (onglet « Mes candidatures »). Ces données restent sur le téléphone de la personne qui utilise la page ; le bouton « Sauvegarder » en fait une copie.
- Onglet **Où chercher aussi** : sites à consulter à la main, annuaires d'agences de com, startups, incubateurs et conseils.

## Sources lues automatiquement

| Source | Comment | Remarque |
|---|---|---|
| Emploi Dakar (emploidakar.com) | liste publique du site, par catégorie | site protégé par Cloudflare : peut refuser les robots certains jours |
| Concours Sénégal (concoursn.com) | API WordPress publique | catégories Recrutements / Stages au Sénégal |
| Ma Carrière Pro (macarrierepro.net) | flux RSS public filtré sur le Sénégal | |
| Opportunités du Monde (lesopportunites.com) | flux RSS public | seulement les liens « /senegal/ » |
| ReliefWeb (ONG, humanitaire) | API officielle | **optionnel** : voir plus bas |

Emploi Sénégal, Senjob, Expat-Dakar, GoAfrica et LinkedIn bloquent la lecture automatique : ils sont dans l'onglet « Où chercher aussi ».

L'état de chaque source (nombre d'offres ou erreur) est visible en bas de la page, dans « D'où viennent les offres ? ».

## Mise en ligne (une seule fois)

1. Sur GitHub, créer un dépôt **public** nommé `emplois-dakar` (sans README).
2. Envoyer ce dossier dans le dépôt :
   ```
   git init
   git add .
   git commit -m "Radar Emploi Dakar"
   git branch -M main
   git remote add origin https://github.com/kndomoutsinga/emplois-dakar.git
   git push -u origin main
   ```
3. Dans le dépôt : **Settings > Actions > General > Workflow permissions** : cocher **Read and write permissions**, puis **Save**.
4. **Settings > Pages** : Source **Deploy from a branch**, branche **main**, dossier **/ (root)**, puis **Save**.
5. **Actions > Mise à jour des offres > Run workflow** pour lancer la première collecte tout de suite (sinon elle se fait toute seule à la prochaine heure prévue).
6. Attendre 1 à 2 minutes, ouvrir `https://kndomoutsinga.github.io/emplois-dakar/` et envoyer ce lien.

Astuce téléphone : ouvrir le lien, puis « Ajouter à l'écran d'accueil » pour l'avoir comme une appli.

## ReliefWeb (optionnel, gratuit)

ReliefWeb publie les offres des ONG et agences humanitaires. Leur API demande un nom d'application approuvé :

1. Faire la demande sur https://apidoc.reliefweb.int/ (section « Appname »).
2. Une fois le nom reçu par email : **Settings > Secrets and variables > Actions > Variables > New repository variable**, nom `RELIEFWEB_APPNAME`, valeur = le nom reçu.

## Modifier les règles de tri

Tout est dans `collecteur/classer.py` :

- `DOMAINES` : les mots qui rangent une offre dans un onglet.
- `COMMERCIAL` : les mots qui marquent une offre comme commerciale (cachée par défaut).
- `VENTE_PURE` : la vente qui reste cachée même dans l'onglet Relation client & call center.
- `SENIOR`, `NATIONALITE`, `GRANDES_ORGAS` : les badges.

Les liens de l'onglet « Où chercher aussi » sont dans `data/annuaire.json`.

Tester sans internet : `pip install -r requirements.txt pytest` puis `python -m pytest collecteur -q`.

## Bon à savoir

- GitHub met en pause les tâches planifiées d'un dépôt public après 60 jours sans activité. Ici, chaque mise à jour des offres compte comme une activité, donc ça tourne tant qu'il y a des offres nouvelles. Si la page affiche une vieille date, aller dans **Actions** et cliquer sur **Enable workflow**.
- Le robot attend 1 seconde entre deux pages d'un même site et ne lit que les pages publiques.

## Historique des versions

| Version | Date | Changements |
|---|---|---|
| 1.0 | 2026-12-08 | Première version : 4 sources automatiques + ReliefWeb optionnel, onglets par domaine, filtres, contacts, badges nationalité/senior/date limite, suivi des candidatures, annuaire et conseils. |
| 1.1 | 2026-12-08 | Nouvel onglet « Relation client & call center » visible par défaut (catégorie Centre d'Appels d'Emploi Dakar + mots-clés). Seule la vente pure (prospection, porte-à-porte, flyers, commission seulement) reste cachée. |
| 1.2 | 2026-12-08 | Après la 1re collecte réelle (142 offres) : titres Concours Sénégal nettoyés (« Recrutement X : Poste » → entreprise + poste), récapitulatifs/résultats/formations retirés, « recrutement » ne range plus tout en Gestion, mots-clés relation client élargis (clientèle, télévendeurs, centre d'appels), Ma Carrière Pro moins sollicité et nouvel essai automatique après un refus « trop de requêtes » (429), descriptions manquantes relues aux passages suivants, toutes les offres re-triées à chaque mise à jour. |
| 1.3 | 2026-12-08 | Nouveau design inspiré des cars rapides de Dakar : en-tête jaune avec lettrage peint et bandes rouge, bleu, vert ; une couleur par rubrique ; liste d'offres à gauche et fiche détaillée à droite (plein écran sur téléphone) au lieu de cartes identiques ; polices Big Shoulders Display et Instrument Sans. |
| 1.4 | 2026-12-08 | Les chiffres des onglets appliquent maintenant les mêmes filtres que la liste (avant, ils comptaient aussi les offres cachées, d'où des écarts comme 20 annoncées pour 17 affichées). Sous les filtres, une phrase dit combien d'offres sont affichées, combien sont cachées et pourquoi (vente, hors Dakar, seniors...), avec « Enlever tous les filtres » et « Remettre les offres retirées ». Vérifié sur iPhone XR, petit iPhone, iPad et ordinateur. |
