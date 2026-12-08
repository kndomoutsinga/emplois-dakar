"""Règles de tri des offres : domaine, commercial, senior, nationalité, contacts, date limite.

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


# ---------------------------------------------------------------- domaines

DOMAINES = {
    "com": [
        "communication", "communicant", "community manager", "community management",
        "social media", "reseaux sociaux", "relations publiques", "relation presse",
        "attache de presse", "contenu", "content", "redacteur", "redactrice", "journalis",
        "evenementiel", "marketing", "brand", "marque", "digital", "numerique", "seo",
        " media", "influence", "editorial", "copywriter", "publicite", "plaidoyer", "advocacy",
        "chef de produit", "cheffe de produit", "de produit", "product manager", "product owner", "visibilite",
    ],
    "design": [
        "infograph", "graphiste", "graphic", "design", "directeur artistique",
        "directrice artistique", "motion", "video", "monteur", "monteuse", "montage",
        "photograph", " ui ", " ux ", "canva", "photoshop", "illustrat", "createur de contenu",
        "creatrice de contenu", "createur(trice) de contenu", "web design", "webdesign", " pao",
        "multimedia",
    ],
    "gestion": [
        "gestion", "gestionnaire", "management de projet", "office manager", "project manager", "assistant", "assistante",
        "administratif", "administrative", "administration", "office manager", "secretaire",
        "secretariat", "chef de projet", "cheffe de projet", "chef(fe) de projet",
        "charge de projet", "chargee de projet", "charge(e) de projet", "chargé.e de projet",
        "projets", "coordinat", "coordonnat", "ressources humaines", " rh ", "charge de recrutement",
        "chargee de recrutement", "charge(e) de recrutement",
        "talent", "economiste", "analyste", "suivi-evaluation", "suivi evaluation",
        "suivi et evaluation", "programme ", "programmes ", "partenariat", "conformite", "achats",
        "developpement des competences", "cooperation", "planification", "controle de gestion",
        "partenaires", "operations", "comptab", "office",
    ],
    "client": [
        "relation client", "relations client", "service client", "conseiller client", "clientele",
        "televendeu", "teleprospect", "centre d'appels", "centre d'appel",
        "conseillere client", "conseiller(e) client", "conseiller/conseillere en service client",
        "charge de clientele", "chargee de clientele", "charge(e) de clientele",
        "teleconseil", "tele-conseil", "teleoperat", "tele-operat", "call center", "call centre",
        "centre d'appel", "centre de contact", "centre de relation", "hotline", "support client",
        "experience client", "satisfaction client", "service apres-vente", " sav ",
        "agent d'accueil client", "customer service", "customer care", "customer support",
        "gestionnaire clientele", "gestionnaire de clientele", "back office client",
    ],
    "petits": [
        "accueil", "hotesse", "hote d", "receptionniste", "standardiste", "caissier", "caissiere",
        "serveur", "serveuse", "baby", "garde d'enfant", "nounou", "saisie", "enqueteur",
        "enquetrice", "enqueteurs", "animateur", "animatrice", "job etudiant", "journalier",
        "temps partiel", "week-end", "vacataire", "technicien de surface", "techniciens de surface",
        "menage", "nettoyage", "aide-menagere", "agent de terrain", "pompiste", "rayonniste",
        "operateur de saisie", "hotesse de caisse", "repasseuse", "cuisinier", "cuisiniere",
        "commis", "plongeur", "gardien", "prestataire", "gouvernant", "cuisin", "barman",
    ],
}

# Catégories du site Emploi Dakar -> domaine (identifiants lus sur le site le 2026-12-08)
CATEGORIES_EMPLOIDAKAR = {
    "com": ["13238", "13242"],                      # Marketing - Communication, Journalisme - Édition
    "design": ["13220", "13252", "13225"],           # Infographie & Web Design, Internet & Multimédia, Mode - Création - Design
    "gestion": ["13221", "13237", "13223", "13333", "14503", "13249"],  # Management, RH, Secrétariat, Administration, Économie, ONG
    "client": ["13331"],                             # Centre d'Appels
    "petits": ["14502", "13353", "89383", "89380", "13229", "13226"],  # Accueil, Job d'étudiant, Journalier, Sans diplôme, Nettoyage, Restauration
}

COMMERCIAL = [
    "commercial", "commerciale", "commerciaux", "vente", "vendeur", "vendeuse", "sales",
    "business develop", "business developer", "teleconseil", "televente", "tele-vente",
    "prospect", "force de vente", "grands comptes", "grand compte",
    "conseiller de vente", "conseillere de vente", "merchandis", "agent commercial",
    "delegue medical", "promoteur des ventes", "promotrice des ventes", "porte-a-porte",
    "porte a porte", "flyer", "brochure", "recouvrement",
    "superviseur commercial", "account manager", "key account",
]

# Vente « pure » : reste cachée même dans l'onglet Relation client & call center
VENTE_PURE = [
    "prospect", "porte-a-porte", "porte a porte", "flyer", "brochure", "force de vente",
    "business develop", "grands comptes", "grand compte", "commission seulement",
    "uniquement a la commission", "superviseur commercial", "key account", "account manager",
    "delegue medical", "recouvrement",
]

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
_RE_ANS = re.compile(r"(\d{1,2})\s*(?:\+\s*)?ans?\s+(?:d['’]\s?)?(?:experience|d'experience)")


# ---------------------------------------------------------------- analyse


def domaines(titre: str, description: str = "", categories: list[str] | None = None) -> list[str]:
    """Domaines de l'offre. Le titre compte d'abord ; la description sert seulement si le titre ne dit rien."""
    trouves = set(categories or [])
    for nom, mots in DOMAINES.items():
        if contient(titre, mots):
            trouves.add(nom)
    if not trouves and description:
        debut = description[:600]
        for nom, mots in DOMAINES.items():
            if nom != "gestion" and len(contient(debut, mots)) >= 2:
                trouves.add(nom)
    return sorted(trouves)


def est_commercial(titre: str, domaines_offre: list[str] | None = None) -> bool:
    """Commercial = caché par défaut. Une offre de relation client / call center reste visible,
    sauf si c'est de la vente pure (prospection, porte-à-porte, flyers...)."""
    if "client" in (domaines_offre or []):
        return bool(contient(titre, VENTE_PURE))
    return bool(contient(titre, COMMERCIAL))


def est_stage(titre: str, type_contrat: str = "") -> bool:
    return bool(contient(titre + " " + type_contrat, ["stage", "stagiaire", "internship", "intern "]))


def est_senior(titre: str, description: str = "") -> bool:
    if contient(titre, SENIOR):
        return True
    m = [int(x) for x in _RE_ANS.findall(sans_accents(description))]
    return bool(m) and max(m) >= 5


def annees_experience(description: str) -> int | None:
    m = [int(x) for x in _RE_ANS.findall(sans_accents(description)) if int(x) <= 25]
    return max(m) if m else None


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


def dakar(lieu: str) -> bool:
    return bool(contient(lieu, ["dakar", "pikine", "guediawaye", "rufisque", "keur massar",
                                 "diamniadio", "thiaroye", "almadies", "plateau", "medina",
                                 "sacre-coeur", "sacre coeur", "mermoz", "ouakam", "yoff",
                                 "point e", "liberte", "parcelles", "vdn", "ngor", "grand yoff",
                                 "hlm", "fann", "bel air", "colobane", "teletravail"]))


def analyser(offre: dict) -> dict:
    """Ajoute à une offre brute toutes les étiquettes utilisées par la page."""
    titre = offre.get("titre", "")
    desc = offre.get("description", "")
    offre["domaines"] = domaines(titre, desc, offre.get("cat_site") or offre.pop("categories_domaine", None))
    offre["commercial"] = est_commercial(titre, offre["domaines"])
    offre["stage"] = est_stage(titre, offre.get("contrat", ""))
    offre["senior"] = est_senior(titre, desc)
    offre["experience_ans"] = annees_experience(desc)
    offre["nationalite"] = nationalite(titre, desc)
    offre["grande_orga"] = grande_orga(offre.get("entreprise", ""), titre)
    offre["dakar"] = dakar(offre.get("lieu", "")) or not offre.get("lieu")
    if not offre.get("date_limite"):
        offre["date_limite"] = date_limite(desc)
    c = contacts(desc + "\n" + offre.get("postuler", ""))
    offre["emails"] = c["emails"]
    offre["telephones"] = c["telephones"]
    return offre
