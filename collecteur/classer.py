"""Règles de tri des offres : onglet, score de compatibilité avec le profil, badges, contacts, date limite.

Tout est fait avec des mots-clés simples, pour rester lisible et facile à modifier.
Pour ajouter un mot, il suffit de l'ajouter dans la bonne liste ci-dessous.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

# ---------------------------------------------------------------- outils


def sans_accents(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", (texte or "").replace("’", "'"))
    return "".join(c for c in texte if not unicodedata.combining(c)).lower()


def contient(texte: str, mots: list[str]) -> list[str]:
    """Renvoie les mots de la liste trouvés dans le texte (sans tenir compte des accents)."""
    t = " " + sans_accents(texte) + " "
    return [m for m in mots if sans_accents(m) in t]


# ---------------------------------------------------------------- domaines (les onglets de la page)
# marketing = Marketing, communication & digital ; commercial = Commercial & relation client ;
# admin = Assistanat & administration ; petits = petits jobs à côté.

DOMAINES = {
    "marketing": [
        "communication", "communicant", "community manager", "community management",
        "social media", "reseaux sociaux", "relations publiques", "relation presse",
        "attache de presse", "contenu", "content", "redacteur", "redactrice",
        "evenementiel", "marketing", "brand", "marque", "digital", "numerique", "seo",
        "influence", "editorial", "copywriter", "publicite", "visibilite", "acquisition",
        "infograph", "graphiste", "graphic", "designer", "directeur artistique",
        "directrice artistique", "motion", "video", "monteur", "monteuse", "montage",
        "photograph", "canva", "photoshop", "illustrat", "createur de contenu",
        "creatrice de contenu", "createur(trice) de contenu", "web design", "webdesign", " pao",
        "multimedia", "chef de produit", "cheffe de produit", "trade marketing",
    ],
    "commercial": [
        "commercial", "commerciale", "commerciaux", "vente", "ventes", "sales", "business develop",
        "developpement commercial", "portefeuille client", "relation client", "relations client",
        "service client", "conseiller client", "conseillere client", "conseiller(e) client",
        "conseiller clientele", "conseillere clientele", "clientele", "televendeu", "teleprospect",
        "centre d'appel", "teleconseil", "tele-conseil", "teleoperat", "tele-operat", "call center",
        "call centre", "centre de contact", "centre de relation", "hotline", "support client",
        "experience client", "satisfaction client", "service apres-vente", " sav ", "customer service",
        "customer care", "customer support", "back office client", "administration des ventes", " adv ",
        "fidelisation", "account executive",
    ],
    "admin": [
        "assistant", "assistante", "assistant(e)", "administratif", "administrative", "administration",
        "secretaire", "secretariat", "office manager", "gestion", "gestionnaire", "coordinat",
        "coordonnat", "chef de projet", "cheffe de projet", "chef(fe) de projet", "charge de projet",
        "chargee de projet", "charge(e) de projet", "charge.e de projet", "chargé.e de projet",
        "polyvalent", "polyvalente", "agent administratif", "back office",
    ],
    "petits": [
        "accueil", "hotesse", "hote d", "receptionniste", "standardiste", "caissier", "caissiere",
        "serveur", "serveuse", "baby", "garde d'enfant", "nounou", "saisie", "enqueteur",
        "enquetrice", "enqueteurs", "animateur", "animatrice", "job etudiant", "journalier",
        "temps partiel", "week-end", "vacataire", "technicien de surface", "techniciens de surface",
        "menage", "nettoyage", "aide-menagere", "pompiste", "rayonniste",
        "operateur de saisie", "hotesse de caisse", "repasseuse", "cuisinier", "cuisiniere",
        "commis", "plongeur", "gardien", "gouvernant", "barman",
    ],
}

# Anciens noms d'onglets (données enregistrées avant la version 2.0) -> nouveaux noms
ANCIENS_DOMAINES = {"com": "marketing", "design": "marketing", "client": "commercial",
                    "gestion": "admin", "petits": "petits"}

# Catégories du site Emploi Dakar (identifiants lus sur le site le 2026-12-08).
# « autres » est lu pour trouver des postes d'assistant, mais ne range pas l'offre dans un onglet.
CATEGORIES_EMPLOIDAKAR = {
    "marketing": ["13238", "13242", "13220", "13252", "13225"],  # Marketing-Com, Journalisme, Infographie, Internet & Multimédia, Mode-Design
    "commercial": ["13331"],                                      # Centre d'Appels
    "admin": ["13223", "13333"],                                  # Secrétariat-Assistanat, Administration
    "autres": ["13221", "13237", "14503", "13249"],               # Management, RH, Économie, ONG
    "petits": ["14502", "13353", "89383", "89380", "13229", "13226"],  # Accueil, Job d'étudiant, Journalier, Sans diplôme, Nettoyage, Restauration
}
# Recherches par mots-clés en plus (la catégorie « Commercial - Force de Vente » n'a pas d'identifiant public)
MOTS_EMPLOIDAKAR = ["commercial", "assistant", "assistante", "clientele", "client", "marketing", "communication",
                    "community manager", "digital", "secretaire", "stage", "conseiller"]

# ---------------------------------------------------------------- profil de recherche (brief du 2026-12-08)

# Intitulés visés : un titre qui en contient un est une correspondance forte.
CIBLES = [
    # A. Administration, commerce et développement commercial
    "assistant commercial", "assistante commerciale", "assistant(e) commercial", "assistant.e commercial",
    "assistant de direction commerciale", "assistante de direction commerciale",
    "assistant developpement commercial", "assistante developpement commercial",
    "business developer junior", "business developer", "charge de developpement commercial",
    "chargee de developpement commercial", "charge(e) de developpement commercial",
    "charge de clientele", "chargee de clientele", "charge(e) de clientele",
    "conseiller clientele", "conseillere clientele", "conseiller(e) clientele", "conseiller client",
    "conseillere client", "gestionnaire de portefeuille", "assistant de gestion", "assistante de gestion",
    "assistant(e) de gestion", "assistant administratif et commercial", "assistante administrative et commerciale",
    "support commercial", "commercial sedentaire", "commerciale sedentaire", "prospection et fidelisation",
    "assistant relation client", "assistante relation client", "charge de relation client",
    "chargee de relation client", "charge(e) de relation client", "administration des ventes",
    # B. Marketing, communication et digital
    "assistant marketing", "assistante marketing", "assistant(e) marketing", "marketing digital",
    "charge de marketing", "chargee de marketing", "charge(e) de marketing", "charge marketing",
    "assistant communication", "assistante communication", "assistant(e) communication",
    "assistant de communication", "assistante de communication", "charge de communication",
    "chargee de communication", "charge(e) de communication", "communication digitale",
    "community manager", "community management", "gestionnaire de reseaux sociaux", "reseaux sociaux",
    "social media", "chef de projet digital", "cheffe de projet digital", "chef de projet marketing",
    "assistant chef de projet", "charge de contenu", "chargee de contenu", "charge(e) de contenu",
    "content manager", "createur de contenu", "creatrice de contenu", "createur(trice) de contenu",
    "publicite digitale", "acquisition digitale", "infographiste", "graphiste", "monteur video",
    "monteuse video",
    # C. Autres postes compatibles
    "assistant polyvalent", "assistante polyvalente", "assistant(e) polyvalent", "assistant administratif",
    "assistante administrative", "assistant(e) administratif", "assistant de coordination",
    "assistante de coordination", "assistant de projet", "assistante de projet", "assistant(e) de projet",
    "charge de support client", "chargee de support client", "support client",
    "assistant de direction", "assistante de direction", "assistant(e) de direction",
    "secretaire", "office manager",
]

# Compétences et outils du profil : chacun trouvé dans l'offre rapporte des points.
COMPETENCES = {
    "Canva": ["canva"], "CapCut": ["capcut"], "Meta Business Suite": ["meta business", "business suite", "facebook ads", "meta ads"],
    "WordPress": ["wordpress", "elementor"], "Pack Office": ["excel", "powerpoint", "pack office", "microsoft office", "suite office", " word "],
    "Photoshop / Illustrator": ["photoshop", "illustrator", "suite adobe"],
    "réseaux sociaux": ["reseaux sociaux", "social media", "community management", "community manager"],
    "création de contenus": ["creation de contenu", "contenus", "redaction", "visuels", "supports de communication"],
    "montage vidéo": ["montage video", "video"],
    "prospection": ["prospection", "prospects"], "relation client": ["relation client", "relation clientele", "fidelisation", "satisfaction client"],
    "gestion administrative": ["gestion administrative", "administratif", "classement", "archivage", "courrier"],
    "gestion de projet": ["gestion de projet", "coordination", "planification", "suivi de projet"],
    "stratégie digitale": ["strategie digitale", "strategie de communication", "plan de communication", "marketing digital"],
}

# Métiers qui demandent une formation technique qu'elle n'a pas.
HORS_PROFIL = [
    "developpeur", "developpeuse", "developer", "ingenieur", "engineer", "comptable", "comptabilite",
    "auditeur", "auditrice", "juriste", "avocat", "medecin", "infirmier", "infirmiere", "sage-femme",
    "pharmacien", "chauffeur", "electricien", "mecanicien", "technicien", "data analyst", "data scientist",
    "statisticien", "economiste", "architecte", "logisticien", "magasinier", "soudeur", "plombier",
    "agronome", "enseignant", "professeur", "informaticien", "administrateur systeme", "devops",
    "controleur de gestion", "actuaire", "geometre", "topographe", "laborantin", "biologiste",
    "nutritionniste", "epidemiolog", "full stack", "fullstack", "backend", "frontend", "analyste financier",
    "credit", "tresorier", "fiscaliste", "hse", "qhse", "btp", "genie civil", "conducteur de travaux",
]

# Vente sur le terrain uniquement : écartée.
TERRAIN = [
    "porte-a-porte", "porte a porte", "flyer", "brochure", "commercial terrain", "commerciale terrain",
    "commerciaux terrain", "agent commercial terrain", "commercial itinerant", "vendeur ambulant",
    "merchandis", "promoteur des ventes", "promotrice des ventes", "delegue medical", "deleguee medicale",
    "force de vente terrain", "prospection terrain", "prospection sur le terrain", "recouvrement",
]
COMMISSION_SEULE = [
    "commission seulement", "uniquement a la commission", "remunere a la commission", "remuneration a la commission",
    "100% commission", "100 % commission", "sans salaire fixe", "pas de salaire fixe", "uniquement sur commission",
    "remuneration sur commission",
]
NON_REMUNERE = ["non remunere", "non-remunere", "sans remuneration", "benevole", "benevolat", "pas de gratification"]
REMUNERE = ["remunere", "gratification", "indemnite", "allocation de stage", "bourse de stage", "prime de stage"]
ARNAQUE = ["frais de dossier", "frais d'inscription", "frais de formation obligatoire", "payer pour postuler",
           "versement de", "frais de traitement"]

ANGLAIS = [
    "anglais courant", "anglais parfait", "parfaitement bilingue", "bilingue anglais", "bilingue francais",
    "bilingue (francais", "anglais exige", "anglais obligatoire", "anglais indispensable",
    "maitrise parfaite de l'anglais", "excellente maitrise de l'anglais", "tres bonne maitrise de l'anglais",
    "excellent anglais", "anglais professionnel", "anglais fluide", "fluent in english", "fluent english",
    "excellent english", "english is required", "proficiency in english", "anglais (courant",
    "anglais lu, ecrit et parle", "anglais ecrit et parle",
]
ANGLAIS_TEXTE = [" the ", " and ", " with ", " you ", " we ", " our ", " will ", " skills ", " experience in "]
WOLOF_EXIGE = [
    "wolof obligatoire", "wolof exige", "wolof indispensable", "wolof imperatif", "maitrise du wolof",
    "maitriser le wolof", "parler couramment le wolof", "wolof courant", "parler wolof", "parle le wolof",
    "maitrise obligatoire du wolof", "langues locales obligatoires", "langue locale exigee",
]
JUNIOR = ["junior", "debutant", "debutante", "jeune diplome", "jeune diplomee", "premiere experience",
          "sans experience", "aucune experience", "0 a 2 ans", "0-2 ans", "moins de 2 ans", "stagiaire"]
INCONNU = ["confidentiel", "anonyme", "entreprise", "societe", "cabinet de recrutement", "client"]

SENIOR = [
    "directeur", "directrice", "director", "head of", "senior", "principal", "principale",
    "chef de departement", "chef de service", "representant pays", "country manager",
    "expert", "experte", " p4", " p5", " d1", "manager pays", "coordonnateur national",
    "coordonnateur(trice) national", "coordinateur national",
]

NATIONALITE = [
    "ressortissant", "nationalite senegalaise", "de nationalite", "uemoa", "umoa", "cedeao",
    "ecowas", "etre senegalais", "etre de nationalite", "citoyen senegalais",
    "citoyenne senegalaise", "consultant national", "consultante nationale",
    "national(e)", "nationale)", "administrateur national", "national officer",
    "fonctionnaire national", "pays membres",
]

OUVERT = ["toutes nationalites", "ouvert a tous", "ouverte a tous", "cemac", "afrique centrale"]

GRANDES_ORGAS = [
    "unicef", "pnud", "undp", "unesco", "unops", "ocha", "nations unies", "united nations",
    "programme alimentaire mondial", " pam", "wfp", " fao", " oms", "world bank", "banque mondiale",
    " ifc", "bceao", "banque islamique", "(bid)", " bad ", "afdb", "usaid", " giz", "enabel",
    " afd", "sonatel", "orange", "free senegal", "expresso", "totalenergies", "ecobank",
    "societe generale", "sgbs", "cbao", "msf", "medecins sans frontieres", "croix-rouge",
    "croix rouge", "plan international", "save the children", "oxfam", "world vision",
    "british council", "nestle", "mondi ", "helios towers", "alten", "eiffage", "union europeenne",
    "ambassade", "ministere", "agence senegalaise", "anacim", " oim", " iom", "unhcr", " hcr",
    "unfpa", "onu femmes", "un women", " path ", "idinsight", "mercy ships", "sos villages",
    "unicef", "fhi 360", "jhpiego", "catholic relief", "crs ", "care international",
]

MOIS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
    "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}

_RE_LIMITE = re.compile(
    r"(date limite|cloture|avant le|au plus tard le|jusqu'au|deadline)[^0-9]{0,45}"
    r"(\d{1,2})(?:er)?\s+(" + "|".join(MOIS) + r")\s+(\d{4})"
)
_RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Numéros sénégalais : 7x xxx xx xx (mobile) ou 33 xxx xx xx (fixe), avec ou sans +221
_RE_TEL = re.compile(r"(?:\+?221[\s.\-]?)?\b((?:7[05678]|33)(?:[\s.\-]?\d){7})\b")


# ---------------------------------------------------------------- analyse


def domaines(titre: str, description: str = "", categories: list[str] | None = None) -> list[str]:
    """Onglets de l'offre. Le titre compte d'abord ; la catégorie du site puis la description
    servent seulement si le titre ne dit rien."""
    trouves = set()
    t = titre
    for nom, mots in DOMAINES.items():
        if contient(t, mots):
            trouves.add(nom)
    # « assistant commercial » : commercial, pas besoin de l'onglet admin en plus ; idem marketing
    if "admin" in trouves and ({"commercial", "marketing"} & trouves) and not contient(t, ["administratif", "administrative", "gestion", "direction", "polyvalent"]):
        trouves.discard("admin")
    if not trouves:
        for c in categories or []:
            c = ANCIENS_DOMAINES.get(c, c)
            if c in DOMAINES:
                trouves.add(c)
    if not trouves and description:
        debut = description[:600]
        for nom, mots in DOMAINES.items():
            if nom != "admin" and len(contient(debut, mots)) >= 2:
                trouves.add(nom)
    return sorted(trouves)


def est_stage(titre: str, type_contrat: str = "") -> bool:
    return bool(contient(titre + " " + type_contrat, ["stage", "stagiaire", "internship", "intern "]))


def est_senior(titre: str, description: str = "") -> bool:
    if contient(titre, SENIOR):
        return True
    ans = annees_experience(description)
    return ans is not None and ans >= 5


_CHIFFRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
             "huit": 8, "neuf": 9, "dix": 10}
_RE_EXP = re.compile(
    r"(?:(\d{1,2})|(un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix))\s*(?:\(\s*0?(\d{1,2})\s*\)\s*)?"
    r"(?:(?:a|-|ou)\s*(?:\d{1,2}|deux|trois|quatre|cinq|six|sept|huit|dix)\s*(?:\(\s*\d{1,2}\s*\)\s*)?)?"
    r"\s*(?:\+\s*)?ans?\s+(?:minimum\s+)?(?:d['’]\s?|en\s+|de\s+)?(?:experience|exp\b)"
)


def annees_experience(description: str) -> int | None:
    """Années d'expérience demandées. Pour « 2 à 3 ans », on retient 2 (le minimum demandé)."""
    valeurs = []
    for m in _RE_EXP.finditer(sans_accents(description)):
        n = int(m.group(3) or m.group(1) or 0) if (m.group(3) or m.group(1)) else _CHIFFRES.get(m.group(2), 0)
        if 0 < n <= 25:
            valeurs.append(n)
    return max(valeurs) if valeurs else None


def nationalite(titre: str, description: str) -> dict:
    """Signale une condition de nationalité (à vérifier) ou une ouverture explicite."""
    texte = titre + " \n " + description
    alerte = contient(texte, NATIONALITE)
    ouvert = contient(texte, OUVERT)
    extrait = ""
    if alerte:
        t = sans_accents(texte)
        i = t.find(sans_accents(alerte[0]))
        extrait = texte[max(0, i - 60): i + 110].replace("\n", " ").strip()
    return {"alerte": bool(alerte), "ouvert": bool(ouvert), "extrait": extrait}


def grande_orga(entreprise: str, titre: str = "") -> bool:
    return bool(contient(" " + entreprise + " " + titre + " ", GRANDES_ORGAS))


def date_limite(description: str) -> str | None:
    m = _RE_LIMITE.search(sans_accents(description))
    if not m:
        return None
    jour, mois, annee = int(m.group(2)), MOIS[m.group(3)], int(m.group(4))
    try:
        return date(annee, mois, jour).isoformat()
    except ValueError:
        return None


def contacts(texte: str) -> dict:
    emails = []
    for e in _RE_EMAIL.findall(texte or ""):
        e = e.strip(".").lower()
        if e not in emails and not e.endswith((".png", ".jpg", ".jpeg", ".webp")):
            emails.append(e)
    tels = []
    for t in _RE_TEL.findall(texte or ""):
        chiffres = re.sub(r"\D", "", t)
        if len(chiffres) == 9 and chiffres not in tels:
            tels.append(chiffres)
    return {"emails": emails[:3], "telephones": tels[:3]}


ENVIRONS_DAKAR = ["dakar", "pikine", "guediawaye", "rufisque", "keur massar", "diamniadio", "thiaroye",
                  "almadies", "plateau", "medina", "sacre-coeur", "sacre coeur", "mermoz", "ouakam", "yoff",
                  "point e", "liberte", "parcelles", "vdn", "ngor", "grand yoff", "hlm", "fann", "bel air",
                  "colobane", "bargny", "sebikotane", "mbao", "malika", "yeumbeul"]
TELETRAVAIL = ["teletravail", "a distance", "remote", "full remote", "100% en ligne"]


def dakar(lieu: str) -> bool:
    return bool(contient(lieu, ENVIRONS_DAKAR + ["teletravail"]))


def mode_travail(lieu: str, texte: str) -> str:
    t = lieu + " " + texte[:2500]
    if contient(t, ["hybride", "hybrid"]):
        return "Hybride"
    if contient(lieu, TELETRAVAIL) or contient(texte[:2500], ["100% teletravail", "full remote", "poste en teletravail", "travail a distance", "poste a distance", "en teletravail"]):
        return "Télétravail"
    return ""


def type_contrat(contrat: str, titre: str, texte: str) -> str:
    t = contrat + " " + titre
    if contient(t, ["stage", "stagiaire", "internship"]):
        return "Stage"
    for zone in (t, texte[:2500]):
        if contient(zone, [" cdi", "duree indeterminee", "duree indetermine", "cdi "]):
            return "CDI"
        if contient(zone, [" cdd", "duree determinee", "cdd "]):
            return "CDD"
        if contient(zone, ["prestation", "prestataire", "consultant", "consultance", "freelance", "free-lance", "mission de", "independant"]):
            return "Prestation / mission"
        if contient(zone, ["interim", "temporaire"]):
            return "Intérim"
    return ""


_RE_MONTANT = re.compile(r"(\d{1,3}(?:[ .  ]\d{3})+|\d{5,7})\s*(?:f\s?cfa|fcfa|xof|francs?\s*cfa|f\b)")
_RE_CONTEXTE_SALAIRE = re.compile(r"salaire|remuneration|gratification|indemnite|traitement|paie|par mois|/mois|mensuel|net|brut")


def salaire(texte: str) -> tuple[str, int | None]:
    """Salaire indiqué dans l'offre (montant mensuel en FCFA) ou mention « à négocier »."""
    t = sans_accents(texte)
    trouves = []
    for m in _RE_MONTANT.finditer(t):
        autour = t[max(0, m.start() - 70): m.end() + 30]
        if not _RE_CONTEXTE_SALAIRE.search(autour) or "frais" in autour:
            continue
        n = int(re.sub(r"\D", "", m.group(1)))
        if 30_000 <= n <= 5_000_000:
            trouves.append(n)
    if trouves:
        bas, haut = min(trouves), max(trouves)
        fmt = lambda n: f"{n:,}".replace(",", " ")
        return (fmt(bas) + " FCFA" if bas == haut else fmt(bas) + " à " + fmt(haut) + " FCFA"), bas
    if contient(t, ["a negocier", "negociable", "selon profil", "selon experience", "attractif", "attrayant", "selon la grille"]):
        return "À négocier", None
    return "", None


_TITRES_MISSIONS = re.compile(r"^\W*(vos |les |principales |vos principales )?(missions?|responsabilites|taches|activites|attributions|role|description du poste|ce que vous ferez)\b")
_TITRES_PROFIL = re.compile(r"^\W*(votre |le )?(profil|competences|qualifications|qualites|exigences|criteres|connaissances|savoir|aptitudes|requis)")
_TITRES_FIN = re.compile(r"^\W*(dossier|candidature|comment postuler|conditions|avantages|date limite|lieu|type de contrat|remuneration|salaire|nous offrons|pourquoi nous|a propos|qui sommes|composition)")


def sections(description: str) -> dict:
    """Extrait les principales missions et les compétences demandées (listes courtes)."""
    res = {"missions": [], "competences": []}
    zone = None
    for ligne in (description or "").split("\n"):
        brut = ligne.strip()
        if not brut:
            continue
        t = sans_accents(brut)
        if _TITRES_MISSIONS.match(t) and len(brut) < 80:
            zone = "missions"
            reste = brut.split(":", 1)[1].strip() if ":" in brut else ""
            if len(reste) > 12:
                res[zone].append(reste[:180])
            continue
        if _TITRES_PROFIL.match(t) and len(brut) < 80:
            zone = "competences"
            reste = brut.split(":", 1)[1].strip() if ":" in brut else ""
            if len(reste) > 12:
                res[zone].append(reste[:180])
            continue
        if _TITRES_FIN.match(t) and len(brut) < 80:
            zone = None
            continue
        if zone and len(res[zone]) < 6:
            item = re.sub(r"^[\-•*·–—✓✔➢►▪o]\s*", "", brut).strip()
            if len(item) >= 8:
                res[zone].append(item if len(item) <= 180 else item[:177].rstrip() + "…")
    return res


# ---------------------------------------------------------------- score de compatibilité


def evaluer(o: dict, aujourd_hui: date | None = None) -> dict:
    """Note sur 100 la compatibilité de l'offre avec le profil, avec les raisons en clair.
    Points : métier 45, compétences 15, expérience 15, contrat 6, salaire 4, lieu 10, fraîcheur 5.
    Retire ensuite des points pour ce qui bloque (anglais avancé, wolof exigé...).
    « exclu » = critère éliminatoire du brief : l'offre est cachée par défaut."""
    aujourd_hui = aujourd_hui or date.today()
    titre = o.get("titre", "")
    desc = o.get("description", "")
    texte = titre + "\n" + desc + "\n" + o.get("postuler", "")
    pour, contre, exclu = [], [], None
    doms = o.get("domaines") or []

    # 1. Métier (45)
    cibles = contient(titre, CIBLES)
    hors = [] if contient(titre, ["technicien de surface", "techniciens de surface"]) else contient(titre, HORS_PROFIL)
    if cibles:
        metier = 45
        pour.append("Intitulé dans tes recherches (" + cibles[0].strip() + ")")
    elif {"marketing", "commercial", "admin"} & set(doms) and contient(titre, sum((DOMAINES[d] for d in ("marketing", "commercial", "admin")), [])):
        metier = 35
        pour.append("Poste dans tes domaines")
    elif "petits" in doms:
        metier = 15
        pour.append("Petit job sans expérience particulière")
    elif {"marketing", "commercial", "admin"} & set(doms):
        metier = 22
        pour.append("Missions proches de tes domaines")
    else:
        metier = 8
    if hors and metier <= 8:
        exclu = "Métier technique hors de ton profil (" + hors[0].strip() + ")"
    elif hors:
        metier -= 15
        contre.append("Demande aussi des compétences en " + hors[0].strip())

    # 2. Compétences du profil citées dans l'offre (15)
    vues = [nom for nom, mots in COMPETENCES.items() if contient(texte, mots)]
    competences = min(15, 3 * len(vues))
    if vues:
        pour.append("Demande " + ", ".join(vues[:4]))

    # 3. Expérience (15)
    ans = o.get("experience_ans")
    junior = contient(titre + " " + desc[:1500], JUNIOR)
    if contient(titre, SENIOR) or (ans is not None and ans >= 5):
        experience = 0
        exclu = exclu or ("Poste de direction ou très expérimenté" + (f" ({ans} ans demandés)" if ans else ""))
    elif ans is None or ans <= 2:
        experience = 15
        if ans is not None:
            pour.append(f"{ans} an{'s' if ans > 1 else ''} d'expérience demandé{'s' if ans > 1 else ''}")
        elif junior or o.get("stage"):
            pour.append("Ouvert aux débutants")
    elif ans == 3:
        experience = 9
        contre.append("3 ans d'expérience demandés")
    else:
        experience = 3
        contre.append(f"{ans} ans d'expérience demandés")
    if contient(titre, ["responsable", "manager", "superviseur", "superviseuse", "formateur", "formatrice", "cadre "]) and not contient(titre, ["community manager", "office manager", "content manager", "social media manager", "junior"]):
        experience = max(0, experience - 8)
        contre.append("Poste de responsable : expérience souvent attendue")

    # 4. Contrat (6) et 5. salaire (4)
    c = o.get("type_contrat") or ""
    if o.get("stage"):
        if contient(texte, NON_REMUNERE):
            exclu = exclu or "Stage non rémunéré"
            contrat = 0
        elif contient(texte, REMUNERE):
            contrat = 4
            pour.append("Stage rémunéré")
        else:
            contrat = 1
            contre.append("Stage : rémunération non précisée")
    else:
        contrat = {"CDI": 6, "CDD": 5, "Prestation / mission": 4, "Intérim": 3}.get(c, 3)
        if c:
            pour.append(c)
    if contient(texte, COMMISSION_SEULE):
        exclu = exclu or "Rémunéré seulement à la commission"
    montant = o.get("salaire_min")
    if montant and montant >= 150_000:
        paie = 4
        pour.append("Salaire indiqué : " + o.get("salaire", ""))
    elif montant:
        paie = 0
        contre.append("Salaire sous 150 000 FCFA (" + o.get("salaire", "") + ")")
    else:
        paie = 2

    # 6. Lieu (10)
    lieu = o.get("lieu", "")
    if o.get("mode") == "Télétravail":
        place = 8
        pour.append("En télétravail")
    elif contient(lieu, ENVIRONS_DAKAR):
        place = 10
        pour.append("À Dakar ou à côté")
    elif not lieu or sans_accents(lieu).strip() in ("senegal", "sénégal"):
        place = 7
    else:
        place = 6
        contre.append("Hors de Dakar (" + lieu + ")")

    # 7. Fraîcheur (5)
    try:
        jours = (aujourd_hui - date.fromisoformat((o.get("date") or "")[:10])).days
    except ValueError:
        jours = 0
    fraicheur = 5 if jours <= 7 else 3 if jours <= 21 else 0
    if jours > 21:
        contre.append(f"Publiée il y a {jours} jours")

    score = metier + competences + experience + contrat + paie + place + fraicheur

    # Points qui bloquent ou demandent de la prudence
    if contient(titre, TERRAIN) or (contient(desc, TERRAIN) and "commercial" in doms and "admin" not in doms):
        exclu = exclu or "Prospection sur le terrain"
    elif contient(desc, TERRAIN):
        score -= 5
        contre.append("Comporte un peu de terrain (" + contient(desc, TERRAIN)[0].strip() + ")")
    if contient(texte, ARNAQUE):
        exclu = exclu or "Demande de payer des frais : prudence, arnaque possible"
    anglais_txt = sum(1 for m in ANGLAIS_TEXTE if m in " " + desc[:1500].lower() + " ") >= 5
    if contient(texte, ANGLAIS) or anglais_txt:
        score -= 18
        contre.append("Offre en anglais" if anglais_txt else "Anglais avancé demandé")
    if contient(texte, WOLOF_EXIGE):
        score -= 18
        contre.append("Wolof exigé")
    elif contient(texte, ["wolof"]):
        contre.append("Le wolof est mentionné : vérifier s'il est obligatoire")
    if o.get("nationalite", {}).get("alerte"):
        score -= 10
        contre.append("Condition de nationalité à vérifier")
    ent = sans_accents(o.get("entreprise", "")).strip()
    if not ent or ent in INCONNU or contient(ent, ["confidentiel", "anonyme"]):
        score -= 6
        contre.append("Recruteur non précisé")

    score = max(0, min(100, score))
    niveau = "tres-bonne" if score >= 80 else "interessante" if score >= 65 else "a-examiner" if score >= 50 else "faible"
    return {"score": score, "niveau": niveau, "pourquoi": pour[:6], "attention": contre[:5], "exclu": exclu}


def cle_doublon(o: dict) -> str:
    """Même annonce publiée sur deux sites (ou deux fois) : même clé."""
    t = sans_accents(o.get("titre", ""))
    t = re.sub(r"^recrutements?\s+[^:]{2,60}:\s*", "", t)
    t = re.sub(r"\((h/f|f/h|e|h-f)\)|\bh/f\b|\bf/h\b|recrutements?|recrute\b|\bdakar\b|\bsenegal\b|session \d{4}|\b0?\d+\b", " ", t)
    t = re.sub(r"[^a-z]+", " ", t).strip()
    e = re.sub(r"[^a-z]+", " ", sans_accents(o.get("entreprise", ""))).strip()[:25]
    return t + "|" + e


def analyser(offre: dict, aujourd_hui: date | None = None) -> dict:
    """Ajoute à une offre brute toutes les étiquettes utilisées par la page."""
    titre = offre.get("titre", "")
    desc = offre.get("description", "")
    tout = desc + "\n" + offre.get("postuler", "")
    offre["domaines"] = domaines(titre, desc, offre.get("cat_site") or offre.pop("categories_domaine", None))
    offre.pop("commercial", None)
    offre["stage"] = est_stage(titre, offre.get("contrat", ""))
    offre["experience_ans"] = annees_experience(desc)
    offre["senior"] = est_senior(titre, desc)
    offre["nationalite"] = nationalite(titre, desc)
    offre["grande_orga"] = grande_orga(offre.get("entreprise", ""), titre)
    offre["dakar"] = dakar(offre.get("lieu", "")) or not offre.get("lieu")
    offre["mode"] = mode_travail(offre.get("lieu", ""), tout)
    offre["type_contrat"] = type_contrat(offre.get("contrat", ""), titre, tout)
    offre["salaire"], offre["salaire_min"] = salaire(tout)
    s = sections(desc)
    offre["missions"], offre["competences"] = s["missions"], s["competences"]
    if not offre.get("date_limite"):
        offre["date_limite"] = date_limite(desc)
    c = contacts(tout)
    offre["emails"] = c["emails"]
    offre["telephones"] = c["telephones"]
    offre.update(evaluer(offre, aujourd_hui))
    return offre
