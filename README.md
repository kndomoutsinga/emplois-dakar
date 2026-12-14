# Radar Emploi Dakar

Une page web gratuite qui rassemble les offres d'emploi du Sénégal en **communication, marketing, design/infographie, gestion/management, relation client/call center** et **petits jobs**, mise à jour toute seule toutes les 2 heures environ.

- La page : `https://kndomoutsinga.github.io/emplois-dakar/` (une fois les étapes ci-dessous faites)
- Hébergement : GitHub Pages (gratuit)
- Mise à jour : GitHub Actions (gratuit pour un dépôt public)

## Ce que fait la page

- **Une note de correspondance sur 100** pour chaque offre, calculée d'après le profil de recherche (voir plus bas), avec en clair « Pourquoi elle te correspond » et « Points d'attention ».
- Trois niveaux : **Très bonne correspondance** (80 à 100 %), **Correspondance intéressante** (65 à 79 %), **Correspondance à examiner** (50 à 64 %). En dessous de 50 %, l'offre est cachée par défaut.
- Onglets : **Pour toi** (toutes les offres notées, meilleures d'abord), **Marketing & com**, **Commercial & clients**, **Assistanat & admin**, **Petits jobs** (pas de note minimum), **Toutes**, **Mes candidatures**, **Où chercher aussi**. Tri par date (les plus récentes d'abord, par défaut) ou par correspondance.
- Sur ordinateur et tablette : la liste à gauche, la fiche à droite. Sur téléphone : la fiche s'ouvre en plein écran.
- La fiche reprend les 13 informations du brief : intitulé, entreprise, lieu (et télétravail/hybride), contrat, salaire, expérience demandée, principales missions, compétences demandées, date de publication, date limite, lien vers l'offre, note et explication.
- **Comment postuler** : email, téléphone (avec bouton WhatsApp pour les mobiles) ou lien de candidature quand l'offre les donne.
- Filtres : nouveautés, Dakar et environs, CDI ou CDD, stages, salaire indiqué, contact direct, petites structures, nationalité à vérifier, offres déjà postulées, et « Montrer les offres écartées ». Sous les filtres, une phrase dit combien d'offres sont cachées et pourquoi.
- **J'ai postulé** : la liste des candidatures, la date, le statut et un rappel « à relancer » après 7 jours (onglet « Mes candidatures »). Ces données restent sur l'appareil ; le bouton « Sauvegarder » en fait une copie.
- Une même annonce publiée sur deux sites n'apparaît qu'une fois.
- **Déjà vue** : chaque offre ouverte est marquée « Déjà vue » (en gris dans la liste, avec un œil) ; le filtre « Cacher les offres déjà vues » ne garde que les offres pas encore regardées.

## Profil de recherche et calcul de la note

Brief du 2026-12-08 (Sénégal, Dakar en priorité ; postes junior ou assistant en administration, commerce, marketing et communication digitale).

| Critère | Points |
|---|---|
| Métier : intitulé dans la liste visée (45), dans les domaines (35), missions proches (22), petit job (15) | 45 |
| Compétences et outils du profil cités dans l'offre (Canva, CapCut, Meta Business Suite, WordPress, Pack Office, réseaux sociaux, prospection, relation client...) : 3 points chacun | 15 |
| Expérience : 0 à 2 ans ou non précisée (15), 3 ans (9), 4 ans (3) | 15 |
| Contrat : CDI 6, CDD 5, prestation 4, stage rémunéré 4, stage sans précision 1 | 6 |
| Salaire : 150 000 FCFA ou plus (4), non précisé ou à négocier (2), moins de 150 000 FCFA (0) | 4 |
| Lieu : Dakar et environs 10, télétravail 8, Sénégal sans précision 7, autre région 6 | 10 |
| Publiée depuis 7 jours au plus (5), 21 jours au plus (3) | 5 |

Points retirés : anglais avancé ou offre en anglais (-18), wolof exigé (-18), condition de nationalité (-10), poste de responsable ou superviseur (-8), un peu de terrain dans les missions (-5), recruteur non précisé (-6), compétence technique en plus (-15).

**Écartées** (cachées par défaut, quelle que soit la note) : poste de direction ou 5 ans d'expérience et plus, prospection sur le terrain, rémunération uniquement à la commission, stage non rémunéré, métier technique hors du profil (comptable, développeur, chauffeur...), annonce qui demande de payer des frais. Les offres de plus de 30 jours ou dont la date limite est passée disparaissent.

Limites à connaître : la note est calculée avec des mots-clés, pas par une personne. Elle ne voit pas toujours qu'une compétence est indispensable, ni qu'une offre en apparence « junior » attend en fait beaucoup d'expérience. C'est un tri pour gagner du temps : il faut toujours lire l'offre avant de postuler.

## Sources lues automatiquement

| Source | Comment | Remarque |
|---|---|---|
| Emploi Dakar (emploidakar.com) | liste publique, par catégorie et par mots-clés (3 pages de 50) | peut refuser les robots certains jours |
| GoAfrica (goafricaonline.com) | liste publique, 5 pages de 30 ; la description complète est dans la liste | robots.txt : tout autorisé sauf /api et /ajax |
| Senjob (senjob.com) | liste publique (3 pages) + page de chaque nouvelle offre | la fin de la description demande un compte : on ne lit que la partie publique |
| Africarrières (africarrieres.com) | liste publique + fiche « JobPosting » de chaque nouvelle offre | |
| Emploi.Africa (emploi.africa) | liste publique du Sénégal (5 pages) + fiche « JobPosting » | |
| Concours Sénégal (concoursn.com) | API WordPress publique | catégories Recrutements / Stages au Sénégal |
| Ma Carrière Pro (macarrierepro.net) | flux RSS public filtré sur le Sénégal | refuse souvent (« trop de requêtes ») |
| Opportunités du Monde (lesopportunites.com) | flux RSS public | seulement les liens « /senegal/ » |
| ReliefWeb (ONG, humanitaire) | API officielle | **optionnel** : voir plus bas |

Vérifié le 2026-12-14 : les règles robots.txt de ces sites autorisent la lecture des pages d'offres. Le robot ne se connecte à aucun compte et ne contourne aucune protection.

Non lus automatiquement : **Expat-Dakar** (vérification anti-robots), **LinkedIn** (connexion obligatoire, lecture automatique interdite par ses conditions), **Emploi Sénégal** (ne répond pas aux robots). Ils sont dans l'onglet « Où chercher aussi », avec des recherches LinkedIn toutes prêtes (7 derniers jours).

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
- `CIBLES` : les intitulés visés (correspondance forte).
- `COMPETENCES` : les outils et compétences du profil.
- `HORS_PROFIL`, `TERRAIN`, `COMMISSION_SEULE`, `NON_REMUNERE`, `ARNAQUE` : ce qui écarte une offre.
- `ANGLAIS`, `WOLOF_EXIGE`, `NATIONALITE`, `SENIOR` : ce qui retire des points ou signale un problème.
- `evaluer()` : le barème des points.

Les liens de l'onglet « Où chercher aussi » sont dans `data/annuaire.json`.

Tester sans internet : `pip install -r requirements.txt pytest` puis `python -m pytest collecteur -q`.

## Bon à savoir

- **Horaires du robot** (heure de Dakar ; heure de Paris = Dakar + 1 h) : toutes les 2 heures à h17 (0h17, 2h17, 4h17, 6h17, 8h17... 22h17), plus 5h37 et 15h37 en renfort. La page affiche l'heure de la dernière mise à jour et celle de la prochaine.
- GitHub lance ces tâches « au mieux » : un passage peut être retardé (souvent 10 à 60 minutes) ou sauté quand ses serveurs sont chargés. Avec un passage toutes les 2 heures, un raté ne laisse jamais la page longtemps sans mise à jour. Pour forcer une mise à jour : **Actions > Mise à jour des offres > Run workflow**.
- Si le robot enregistre pendant que tu envoies une modification du code, il récupère d'abord ta modification puis réessaie (3 essais) : la mise à jour n'est plus perdue.
- GitHub met en pause les tâches planifiées d'un dépôt public après 60 jours sans activité. Ici, chaque mise à jour des offres compte comme une activité. Si la page affiche une vieille date, aller dans **Actions** et cliquer sur **Enable workflow**.
- Le robot attend 1 seconde entre deux pages d'un même site et ne lit que les pages publiques.
- Le bouton « Comment ça marche ? » en haut de la page explique l'outil à la personne qui l'utilise.

## Historique des versions

| Version | Date | Changements |
|---|---|---|
| 1.0 | 2026-12-08 | Première version : 4 sources automatiques + ReliefWeb optionnel, onglets par domaine, filtres, contacts, badges nationalité/senior/date limite, suivi des candidatures, annuaire et conseils. |
| 1.1 | 2026-12-08 | Nouvel onglet « Relation client & call center » visible par défaut (catégorie Centre d'Appels d'Emploi Dakar + mots-clés). Seule la vente pure (prospection, porte-à-porte, flyers, commission seulement) reste cachée. |
| 1.2 | 2026-12-08 | Après la 1re collecte réelle (142 offres) : titres Concours Sénégal nettoyés (« Recrutement X : Poste » → entreprise + poste), récapitulatifs/résultats/formations retirés, « recrutement » ne range plus tout en Gestion, mots-clés relation client élargis (clientèle, télévendeurs, centre d'appels), Ma Carrière Pro moins sollicité et nouvel essai automatique après un refus « trop de requêtes » (429), descriptions manquantes relues aux passages suivants, toutes les offres re-triées à chaque mise à jour. |
| 1.3 | 2026-12-08 | Nouveau design inspiré des cars rapides de Dakar : en-tête jaune avec lettrage peint et bandes rouge, bleu, vert ; une couleur par rubrique ; liste d'offres à gauche et fiche détaillée à droite (plein écran sur téléphone) au lieu de cartes identiques ; polices Big Shoulders Display et Instrument Sans. |
| 1.4 | 2026-12-08 | Les chiffres des onglets appliquent maintenant les mêmes filtres que la liste (avant, ils comptaient aussi les offres cachées, d'où des écarts comme 20 annoncées pour 17 affichées). Sous les filtres, une phrase dit combien d'offres sont affichées, combien sont cachées et pourquoi (vente, hors Dakar, seniors...), avec « Enlever tous les filtres » et « Remettre les offres retirées ». Vérifié sur iPhone XR, petit iPhone, iPad et ordinateur. |
| 2.0 | 2026-12-08 | Profil de recherche de la sœur (brief du 2026-12-08) : note de correspondance sur 100 avec explications, trois niveaux (80/65/50 %), offres sous 50 % et offres écartées (direction, terrain, commission seule, stage non rémunéré, métier technique, frais à payer) cachées par défaut. Nouveaux onglets Pour toi, Marketing & com, Commercial & clients, Assistanat & admin (le commercial sédentaire n'est plus caché). Détection du contrat, du salaire en FCFA, du télétravail/hybride, de l'anglais avancé et du wolof exigé ; extraction des missions et compétences demandées ; « 2 à 3 ans » compte comme 2 ans. Recherches Emploi Dakar par mots-clés (commercial, assistant, clientèle, marketing, community manager) et Ma Carrière Pro (commercial, marketing). Doublons entre sites mieux repérés. Offres gardées 30 jours au lieu de 45. |
| 2.1 | 2026-12-08 | Robot toutes les 2 heures (à h17) plus 5h37 et 15h37 heure de Dakar, au lieu de 4 fois par jour (le passage de 12h47 Paris avait été sauté par GitHub). Le robot récupère les modifications envoyées pendant sa collecte avant d'enregistrer (3 essais). La page affiche l'heure de la dernière mise à jour et de la prochaine (heure de Dakar), et un mode d'emploi « Comment ça marche ? » dans l'en-tête. |
| 2.2 | 2026-12-14 | Les offres sont classées de la plus récente à la plus ancienne par défaut (le tri par correspondance reste disponible). Plus d'offres lues : Emploi Dakar jusqu'à 3 pages de 50 par recherche et nouveaux mots-clés (assistante, client, communication, digital, secrétaire, stage, conseiller), Concours Sénégal 100 offres au lieu de 60, 90 pages détail par passage au lieu de 45. Ma Carrière Pro lu une seule fois par passage pour ne plus être refusé (trop de requêtes). |
| 2.3 | 2026-12-14 | 4 nouvelles sources lues automatiquement : GoAfrica (5 pages, description complète), Senjob (3 pages, partie publique des offres), Africarrières et Emploi.Africa (fiches standard « JobPosting »). Lecteur commun des fiches JobPosting et des dates en français. Les champs date limite, contrat et entreprise déjà lus sont conservés d'un passage à l'autre. « Où chercher aussi » : 7 recherches LinkedIn prêtes (7 derniers jours, plus récentes d'abord) et lien direct Expat-Dakar. |
| 2.4 | 2026-12-14 | Repère « Déjà vue » (œil, ligne grisée) sur chaque offre ouverte, enregistré sur l'appareil et inclus dans la sauvegarde ; nouveau filtre « Cacher les offres déjà vues » ; explication ajoutée dans « Comment ça marche ? ». |
