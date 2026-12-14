"""Collecte les offres d'emploi du Sénégal et écrit data/offres.json.

Lancé automatiquement par GitHub Actions (voir .github/workflows/mise-a-jour.yml).
Chaque source est indépendante : si un site bloque ou change, les autres continuent,
et l'état de chaque source est écrit dans le fichier pour être affiché sur la page.

Lancer à la main :  python collecteur/collecter.py
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).parent))
import classer  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "data" / "offres.json"

ENTETES = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36 RadarEmploiDakar/1.0"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}
PAUSE = 1.0              # secondes entre deux requêtes vers un même site (politesse)
MAX_DETAILS = 90         # pages détail lues au maximum par source et par passage
PAGES_EMPLOIDAKAR = 3    # pages de 50 offres lues par recherche sur Emploi Dakar
GARDER_JOURS = 30        # une offre plus vieille que ça disparaît de la page (annonces anciennes)
TAILLE_DESC = 1800       # caractères de description gardés par offre

session = requests.Session()
session.headers.update(ENTETES)


# ---------------------------------------------------------------- outils


def get(url: str, pause: float = PAUSE, **kw) -> requests.Response:
    """GET poli : pause avant chaque requête, et si le site dit « trop de requêtes » (429)
    ou « indisponible » (503), on attend de plus en plus longtemps avant de réessayer."""
    for essai in range(3):
        time.sleep(pause if essai == 0 else 20 * essai)
        r = session.get(url, timeout=30, **kw)
        if r.status_code in (429, 503) and essai < 2:
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()
    return r


# Annonces qui ne sont pas des offres d'emploi (récapitulatifs, résultats de concours, formations payantes...)
_PAS_UNE_OFFRE = re.compile(
    r"r[ée]capitulatif|r[ée]sultats?\b|liste des (candidats|admis)|admissibles|"
    r"^formations?\b|^recrutements\s|appel [àa] projets|^bourses?\b|concours d'entr[ée]e",
    re.I,
)


def pas_une_offre(titre: str) -> bool:
    return bool(_PAS_UNE_OFFRE.search(titre or ""))


def texte_html(fragment: str) -> str:
    soupe = BeautifulSoup(fragment or "", "html.parser")
    for br in soupe.find_all(["br", "p", "li", "h1", "h2", "h3", "h4", "div"]):
        br.insert_after("\n")
    t = soupe.get_text(" ")
    t = re.sub(r"[ \t\xa0]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n", t)
    return t.strip()


def ident(url: str) -> str:
    return hashlib.sha1(url.split("?")[0].rstrip("/").encode()).hexdigest()[:12]


def date_rss(valeur: str) -> str:
    try:
        return parsedate_to_datetime(valeur).date().isoformat()
    except Exception:
        return date.today().isoformat()


def enfant(item: ET.Element, nom: str) -> str:
    """Valeur d'une balise RSS, quel que soit son namespace (ex. job_listing:location)."""
    for e in item:
        if e.tag.split("}")[-1] == nom:
            return (e.text or "").strip()
    return ""


def offre(source, url, titre, entreprise="", lieu="", date_pub="", contrat="",
          description="", postuler="", categories_domaine=None, date_limite=None) -> dict:
    return {
        "id": ident(url),
        "source": source,
        "url": url,
        "titre": html.unescape(titre).strip(),
        "entreprise": html.unescape(entreprise or "").strip(),
        "lieu": (lieu or "").strip(),
        "date": date_pub or date.today().isoformat(),
        "contrat": (contrat or "").strip(),
        "description": (description or "")[:TAILLE_DESC],
        "postuler": (postuler or "")[:400],
        "cat_site": categories_domaine or [],
        "date_limite": date_limite,
    }


# ---------------------------------------------------------------- sources


def source_emploidakar(deja: set[str]) -> list[dict]:
    """deja = identifiants des offres dont on a DÉJÀ la description (inutile de les relire)."""
    """Emploi Dakar (emploidakar.com), site WordPress Job Manager : une requête par domaine."""
    base = "https://www.emploidakar.com"
    vues: dict[str, dict] = {}
    requetes = [(d, [("search_categories[]", c) for c in cats]) for d, cats in classer.CATEGORIES_EMPLOIDAKAR.items()]
    requetes += [("", [("search_keywords", mot)]) for mot in classer.MOTS_EMPLOIDAKAR]
    pages = []
    for domaine, filtre in requetes:
        for num in range(1, PAGES_EMPLOIDAKAR + 1):
            params = filtre + [("per_page", "50"), ("page", str(num))]
            donnees = get(base + "/jm-ajax/get_listings/", params=params).json()
            pages.append((domaine, donnees.get("html", "")))
            if num >= int(donnees.get("max_num_pages") or 1):
                break
    for domaine, morceau in pages:
        soupe = BeautifulSoup("<ul>" + morceau + "</ul>", "html.parser")
        for li in soupe.select("li.job_listing"):
            a = li.find("a", href=True)
            if not a:
                continue
            url = a["href"]
            if url in vues:
                if domaine and domaine not in vues[url]["cat_site"]:
                    vues[url]["cat_site"].append(domaine)
                continue
            h3 = li.find("h3")
            if h3 and pas_une_offre(h3.get_text(strip=True)):
                continue
            societe = li.select_one(".company strong")
            lieu = li.select_one(".location")
            temps = li.find("time")
            contrat = li.select_one("li.job-type")
            vues[url] = offre(
                "Emploi Dakar", url,
                h3.get_text(strip=True) if h3 else "",
                societe.get_text(strip=True) if societe else "",
                lieu.get_text(" ", strip=True) if lieu else "",
                temps.get("datetime", "") if temps else "",
                contrat.get_text(strip=True) if contrat else "",
                categories_domaine=[domaine] if domaine else [],
            )
    # Détails (description + comment postuler) seulement pour les nouvelles offres
    lus = 0
    for o in vues.values():
        if o["id"] in deja or lus >= MAX_DETAILS:
            continue
        try:
            page = BeautifulSoup(get(o["url"]).text, "html.parser")
            d = page.select_one(".job_description")
            p = page.select_one(".job_application .application_details")
            o["description"] = texte_html(str(d))[:TAILLE_DESC] if d else ""
            if p and "Télécharger votre CV" not in p.get_text():
                o["postuler"] = texte_html(str(p))[:400]
                lien = p.find("a", href=True)
                if lien and lien["href"].startswith("http"):
                    o["lien_postuler"] = lien["href"]
            elif p:
                o["postuler"] = "Formulaire de candidature directement sur la page de l'offre."
            lus += 1
        except Exception as e:  # une page détail en échec ne bloque pas le reste
            o["postuler"] = ""
            print("  détail impossible :", o["url"], e)
    return list(vues.values())


def decouper_titre(titre: str) -> tuple[str, str]:
    """« Recrutement ABC : Assistant(e) » ou « ABC recrute 01 Assistant(e) » -> ("ABC", "Assistant(e)")."""
    titre = re.sub(r"\s*\((?:[^()]*\s)?session[^()]*\)\s*$", "", titre, flags=re.I)  # « (Dakar – Session 2026) »
    m = re.match(r"recrutements?\s+(?:au s[ée]n[ée]gal\s*:\s*)?(.+?)\s*:\s*(.+)", titre, re.I)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"(.+?)\s+recrute(?:nt)?\s+(?:\d+\s+)?(.+)", titre, re.I)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    if " | " in titre:
        poste, entreprise = titre.split(" | ", 1)
        return entreprise.strip(), poste.strip()
    return "", titre


def source_concoursn() -> list[dict]:
    """Concours Sénégal (concoursn.com) : API WordPress, catégories Recrutements/Stages/Emploi au Sénégal."""
    url = ("https://concoursn.com/wp-json/wp/v2/posts?categories=48,62,205108,11460"
           "&per_page=100&_fields=id,date_gmt,link,title,content,categories")
    resultats = []
    for p in get(url).json():
        titre = html.unescape(p["title"]["rendered"]).strip()
        if pas_une_offre(titre):
            continue
        entreprise, poste = decouper_titre(titre)
        desc = texte_html(p.get("content", {}).get("rendered", ""))
        lieu = "Sénégal"
        m2 = re.search(r"\b(Dakar|Thi[eè]s|Saint[- ]Louis|Ziguinchor|Kaolack|Touba|Mbour|Kolda|Louga|Diourbel|Tambacounda|Matam|Fatick|K[ée]dougou|S[ée]dhiou|Kaffrine)\b", titre + " " + desc[:400])
        if m2:
            lieu = m2.group(1) + ", Sénégal"
        contrat = "Stage" if 62 in p.get("categories", []) else ""
        resultats.append(offre("Concours Sénégal", p["link"], poste, entreprise, lieu,
                               (p.get("date_gmt") or "")[:10], contrat, desc))
    return resultats


def source_macarrierepro() -> list[dict]:
    """Ma Carrière Pro (macarrierepro.net) : flux RSS WordPress Job Manager filtré sur le Sénégal."""
    resultats: dict[str, dict] = {}
    # Le site refuse vite les robots (« trop de requêtes ») : une seule lecture par passage.
    for mot in [""]:
        url = "https://macarrierepro.net/?feed=job_feed&search_location=Senegal"
        if mot:
            url += "&search_keywords=" + mot
        racine = ET.fromstring(get(url, pause=2).content)
        for item in racine.iter("item"):
            lien = enfant(item, "link")
            lieu = enfant(item, "location")
            if pas_une_offre(enfant(item, "title")):
                continue
            if not lien or lien in resultats:
                continue
            if not re.search(r"s[ée]n[ée]gal|dakar", lieu, re.I):
                continue
            entreprise = enfant(item, "company")
            if entreprise.lower() == "entreprise":
                entreprise = ""
            resultats[lien] = offre("Ma Carrière Pro", lien, enfant(item, "title"), entreprise, lieu,
                                    date_rss(enfant(item, "pubDate")), "",
                                    texte_html(enfant(item, "description")))
    return list(resultats.values())


def source_lesopportunites() -> list[dict]:
    """Opportunités du Monde (lesopportunites.com) : flux RSS, on garde les offres du Sénégal."""
    resultats: dict[str, dict] = {}
    for url in ["https://www.lesopportunites.com/feed/",
                "https://www.lesopportunites.com/opportunite/senegal/feed/"]:
        try:
            racine = ET.fromstring(get(url).content)
        except Exception as e:
            print("  flux ignoré :", url, e)
            continue
        for item in racine.iter("item"):
            lien = enfant(item, "link").split("?")[0]
            if "/senegal/" not in lien or lien in resultats:
                continue
            if not re.search(r"/(avis-de-recrutement|stages?|emploi|volontaires)/", lien):
                continue
            titre = enfant(item, "title")
            entreprise = ""
            m = re.match(r"(.+?)\s+(?:recrute|recherche)\s+(?:un\(e\)|une?|des|\d+)?\s*(.+)", titre, re.I)
            if m:
                entreprise, titre = m.group(1), m.group(2)
            resultats[lien] = offre("Opportunités du Monde", lien, titre, entreprise, "Sénégal",
                                    date_rss(enfant(item, "pubDate")), "",
                                    texte_html(enfant(item, "description")))
    return list(resultats.values())


def source_reliefweb() -> list[dict]:
    """ReliefWeb (ONG et agences humanitaires). Optionnel : il faut un « appname » gratuit,
    demandé sur https://apidoc.reliefweb.int/ et enregistré dans la variable RELIEFWEB_APPNAME."""
    appname = os.environ.get("RELIEFWEB_APPNAME", "").strip()
    if not appname:
        raise RuntimeError("désactivé (pas d'appname ReliefWeb configuré)")
    corps = {
        "filter": {"field": "country.name", "value": "Senegal"},
        "fields": {"include": ["title", "url_alias", "date.created", "date.closing",
                               "source.name", "city.name", "body", "how_to_apply"]},
        "sort": ["date.created:desc"],
        "limit": 60,
    }
    time.sleep(PAUSE)
    r = session.post("https://api.reliefweb.int/v2/jobs?appname=" + appname, json=corps, timeout=30)
    r.raise_for_status()
    resultats = []
    for d in r.json().get("data", []):
        f = d.get("fields", {})
        url = f.get("url_alias") or f"https://reliefweb.int/job/{d.get('id')}"
        villes = ", ".join(c.get("name", "") for c in f.get("city", []) or [])
        sources = ", ".join(s.get("name", "") for s in f.get("source", []) or [])
        cloture = (f.get("date", {}).get("closing") or "")[:10] or None
        resultats.append(offre("ReliefWeb", url, f.get("title", ""), sources,
                               (villes + ", Sénégal") if villes else "Sénégal",
                               (f.get("date", {}).get("created") or "")[:10], "",
                               f.get("body", ""), f.get("how_to_apply", ""), date_limite=cloture))
    return resultats


# ---------------------------------------------------------------- outils pour les sources ajoutées en 2.3

_MOIS_COURTS = {"janv": 1, "jan": 1, "fevr": 2, "fev": 2, "mars": 3, "mar": 3, "avr": 4, "mai": 5, "juin": 6,
                "juil": 7, "aout": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}


def date_fr(texte: str, aujourd_hui: date | None = None, futur: bool = False) -> str:
    """« 14 déc. 2026 », « 12 décembre 2026 », « 09 Déc. », « 2026-12-02 », « il y a 3 jours », « hier » -> AAAA-MM-JJ
    ('' si inconnu). Sans année : l'année la plus proche, dans le passé (publication) ou le futur (futur=True, expiration)."""
    aujourd_hui = aujourd_hui or date.today()
    t = classer.sans_accents(texte or "")
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return m.group(0)
    m = re.search(r"(\d{1,2})(?:er)?\s+([a-z]+)\.?\s+(\d{4})", t)
    if m:
        mois = classer.MOIS.get(m.group(2)) or _MOIS_COURTS.get(m.group(2)[:4]) or _MOIS_COURTS.get(m.group(2)[:3])
        if mois:
            try:
                return date(int(m.group(3)), mois, int(m.group(1))).isoformat()
            except ValueError:
                return ""
    m = re.search(r"(\d{1,2})(?:er)?\s+([a-z]{3,9})\.?(?!\s*\d)", t)
    if m:
        mois = classer.MOIS.get(m.group(2)) or _MOIS_COURTS.get(m.group(2)[:4]) or _MOIS_COURTS.get(m.group(2)[:3])
        if mois:
            try:
                d = date(aujourd_hui.year, mois, int(m.group(1)))
            except ValueError:
                return ""
            if futur and d < aujourd_hui - timedelta(days=7):
                d = d.replace(year=d.year + 1)
            elif not futur and d > aujourd_hui + timedelta(days=7):
                d = d.replace(year=d.year - 1)
            return d.isoformat()
    if "aujourd" in t or re.search(r"il y a \d+\s*(h|heure|min)", t):
        return aujourd_hui.isoformat()
    if "hier" in t:
        return (aujourd_hui - timedelta(days=1)).isoformat()
    m = re.search(r"il y a (\d+|un|une)\s*(jour|semaine|mois)", t)
    if m:
        n = 1 if m.group(1) in ("un", "une") else int(m.group(1))
        jours = n * {"jour": 1, "semaine": 7, "mois": 30}[m.group(2)]
        return (aujourd_hui - timedelta(days=jours)).isoformat()
    return ""


_CONTRATS_LD = {"FULL_TIME": "", "PART_TIME": "Temps partiel", "TEMPORARY": "CDD", "INTERN": "Stage",
                "CONTRACTOR": "Prestation", "VOLUNTEER": "Volontariat", "PER_DIEM": "Journalier", "OTHER": ""}


def jobposting(page_html: str) -> dict | None:
    """Lit la fiche standard « JobPosting » (schema.org) que beaucoup de sites d'emploi mettent dans leurs pages."""
    soupe = BeautifulSoup(page_html, "html.parser")
    for script in soupe.find_all("script", type="application/ld+json"):
        try:
            donnees = json.loads(script.string or script.get_text() or "")
        except (json.JSONDecodeError, TypeError):
            continue
        candidats = donnees if isinstance(donnees, list) else donnees.get("@graph", [donnees])
        for j in candidats:
            if not isinstance(j, dict) or j.get("@type") != "JobPosting":
                continue
            org = j.get("hiringOrganization") or {}
            lieu = j.get("jobLocation") or {}
            if isinstance(lieu, list):
                lieu = lieu[0] if lieu else {}
            adresse = lieu.get("address") or {} if isinstance(lieu, dict) else {}
            types = j.get("employmentType") or ""
            if isinstance(types, list):
                types = types[0] if types else ""
            return {
                "titre": html.unescape(j.get("title") or ""),
                "description": texte_html(html.unescape(j.get("description") or "")),
                "date": (j.get("datePosted") or "")[:10],
                "date_limite": (j.get("validThrough") or "")[:10] or None,
                "contrat": _CONTRATS_LD.get(str(types).upper(), ""),
                "entreprise": html.unescape(org.get("name") or "") if isinstance(org, dict) else "",
                "lieu": (adresse.get("addressLocality") or "") if isinstance(adresse, dict) else "",
            }
    return None


def completer_details(offres: list[dict], deja: set[str], lire) -> None:
    """Lit la page détail des nouvelles offres seulement (MAX_DETAILS au plus par passage)."""
    lus = 0
    for o in offres:
        if o["id"] in deja or lus >= MAX_DETAILS:
            continue
        try:
            lire(o)
            lus += 1
        except Exception as e:  # une page en échec ne bloque pas le reste
            print("  détail impossible :", o["url"], e)


def detail_ld(o: dict) -> None:
    fiche = jobposting(get(o["url"]).text)
    if not fiche:
        return
    o["description"] = fiche["description"][:TAILLE_DESC]
    for champ in ("entreprise", "contrat", "date_limite"):
        if fiche.get(champ) and not o.get(champ):
            o[champ] = fiche[champ]
    if fiche.get("date"):
        o["date"] = fiche["date"]
    if fiche.get("lieu") and o.get("lieu") in ("", "Sénégal"):
        o["lieu"] = fiche["lieu"] + ", Sénégal"
    o["postuler"] = o.get("postuler") or "Bouton « Postuler » sur la page de l'offre."


def classe_commence(el, debut: str) -> bool:
    return any(c.startswith(debut) for c in (el.get("class") or []))


# ---------------------------------------------------------------- sources ajoutées en 2.3


def source_goafrica() -> list[dict]:
    """GoAfrica (goafricaonline.com) : la liste publique donne déjà la description complète."""
    base = "https://www.goafricaonline.com"
    vues: dict[str, dict] = {}
    for num in range(1, 6):
        url = base + "/sn/emploi" + (f"?page={num}" if num > 1 else "")
        soupe = BeautifulSoup(get(url).text, "html.parser")
        liens = soupe.select('a[href*="/emploi/job-"]')
        if not liens:
            break
        for a in liens:
            lien = a["href"] if a["href"].startswith("http") else base + a["href"]
            lien = lien.split("?")[0]
            titre = a.get_text(" ", strip=True)
            if lien in vues or not titre or pas_une_offre(titre):
                continue
            carte = a
            for _ in range(4):
                if carte.parent is None:
                    break
                carte = carte.parent
                if carte.find("p"):
                    break
            ent = carte.find(lambda t: t.name == "div" and classe_commence(t, "text-16"))
            ville = carte.find(lambda t: t.name == "div" and classe_commence(t, "text-12/[18px]"))
            p = carte.find("p")
            desc = re.sub(r"^\s*Description du poste\s*:?\s*", "", texte_html(str(p)) if p else "")
            texte_carte = carte.get_text(" ", strip=True)
            m = re.search(r"Post[ée] le ([^|]{6,25}?\d{4})", texte_carte)
            vues[lien] = offre("GoAfrica", lien, titre, ent.get_text(" ", strip=True) if ent else "",
                               (ville.get_text(" ", strip=True) + ", Sénégal") if ville else "Sénégal",
                               date_fr(m.group(1)) if m else "", "", desc,
                               "Bouton « Postuler » sur la page de l'offre (compte GoAfrica gratuit).")
    return list(vues.values())


def source_senjob(deja: set[str]) -> list[dict]:
    """Senjob (senjob.com) : liste publique des offres en cours ; la page de chaque offre donne salaire,
    contrat et le début de la description (la suite demande un compte, on ne la lit pas)."""
    base = "https://senjob.com/sn/offres-d-emploi.php"
    vues: dict[str, dict] = {}
    for num in range(1, 4):
        soupe = BeautifulSoup(get(base + (f"?page={num}" if num > 1 else "")).text, "html.parser")
        lignes = [tr for tr in soupe.find_all("tr") if not tr.find("tr")]  # lignes les plus internes (tableaux imbriqués)
        trouve = False
        for tr in lignes:
            a = tr.find("a", href=re.compile(r"_e_\d+\.html"))
            cases = tr.find_all("td")
            if not a or len(cases) < 4:
                continue
            trouve = True
            lien = a["href"] if a["href"].startswith("http") else "https://senjob.com" + a["href"]
            titre = a.get_text(" ", strip=True) or cases[2].get_text(" ", strip=True)
            if titre.isupper():
                titre = titre.capitalize()
            if lien in vues or pas_une_offre(titre):
                continue
            compte = re.sub(r"\d{4}-\d{2}-\d{2}", "", cases[0].get_text(" ", strip=True)).strip()
            entreprise = "" if not compte or compte.lower().startswith("senjob") else compte
            lieu = cases[3].get_text(" ", strip=True).title()
            pub = date_fr(cases[4].get_text(" ", strip=True)) if len(cases) > 4 else ""
            expire = date_fr(cases[5].get_text(" ", strip=True), futur=True) if len(cases) > 5 else ""
            vues[lien] = offre("Senjob", lien, titre, entreprise, (lieu + ", Sénégal") if lieu else "Sénégal",
                               pub, "", "", "Pour postuler : compte Senjob gratuit, bouton « Postuler » sur la page de l'offre.",
                               date_limite=expire or None)
        if not trouve:
            break

    def lire(o: dict) -> None:
        texte = BeautifulSoup(get(o["url"]).text, "html.parser").get_text("\n")
        texte = re.sub(r"[ \t\xa0]+", " ", texte)
        texte = re.sub(r"\n\s*\n+", "\n", texte)

        def champ(nom: str) -> str:
            m = re.search(nom + r"\s*:?\s*\n?\s*([^\n]+)", texte)
            return m.group(1).strip() if m else ""

        contrat = champ("Type contrat")
        salaire = champ("Salaire")
        m = re.search(r"Description de l'offre\s*\n(.*?)(Connectez-vous|Partagez cette offre|ces offres aussi)", texte, re.S | re.I)
        desc = m.group(1).strip() if m else ""
        if salaire and re.search(r"\d", salaire):
            montant = re.sub(r"[^\d]", "", salaire.split("/")[0])
            desc = f"Salaire : {montant} FCFA par mois\n" + desc
        o["description"] = desc[:TAILLE_DESC]
        if contrat:
            o["contrat"] = contrat

    offres = list(vues.values())
    completer_details(offres, deja, lire)
    return offres


def source_africarrieres(deja: set[str]) -> list[dict]:
    """Africarrières (africarrieres.com) : liste publique, puis la fiche « JobPosting » de chaque nouvelle offre."""
    base = "https://africarrieres.com"
    vues: dict[str, dict] = {}
    for num in range(1, 6):
        soupe = BeautifulSoup(get(base + "/senegal/fr/emplois" + (f"?page={num}" if num > 1 else "")).text, "html.parser")
        cartes = [a for a in soupe.find_all("a", href=re.compile(r"/senegal/fr/emplois/[^/?#]+$")) if a.find("h3")]
        if not cartes:
            break
        for a in cartes:
            lien = a["href"] if a["href"].startswith("http") else base + a["href"]
            titre = a.find("h3").get_text(" ", strip=True)
            if lien in vues or pas_une_offre(titre):
                continue
            ent = a.find("p")
            ent = ent.get_text(" ", strip=True) if ent else ""
            infos = [s.get_text(" ", strip=True) for s in a.select("div.mt-2 > span")]
            lieu = infos[0] if infos else ""
            contrat = infos[1] if len(infos) > 1 else ""
            quand = a.find("p", class_=re.compile("text-xs"))
            vues[lien] = offre("Africarrières", lien, titre, "" if ent.lower() == "confidentiel" else ent,
                               (lieu + ", Sénégal") if lieu else "Sénégal",
                               date_fr(quand.get_text(" ", strip=True)) if quand else "", contrat)
    offres = list(vues.values())
    completer_details(offres, deja, detail_ld)
    return offres


def source_emploiafrica(deja: set[str]) -> list[dict]:
    """Emploi.Africa (emploi.africa) : liste publique du Sénégal, puis la fiche « JobPosting » de chaque nouvelle offre."""
    base = "https://emploi.africa"
    vues: dict[str, dict] = {}
    for num in range(1, 6):
        soupe = BeautifulSoup(get(base + "/sn/fr/jobs" + (f"?page={num}" if num > 1 else "")).text, "html.parser")
        lignes = soupe.find_all("article", class_=re.compile("jobRow"))
        if not lignes:
            break
        for art in lignes:
            a = art.select_one("h3 a")
            if not a:
                continue
            lien = a["href"] if a["href"].startswith("http") else base + a["href"]
            titre = a.get_text(" ", strip=True)
            if lien in vues or pas_une_offre(titre):
                continue
            def texte_classe(motif):
                el = art.find(class_=re.compile(motif))
                return el.get_text(" ", strip=True) if el else ""
            contrat = texte_classe("metaStrong").split("·")[0].strip()
            vues[lien] = offre("Emploi.Africa", lien, titre, texte_classe("jobRow__company"),
                               texte_classe("metaPlace") or "Sénégal", date_fr(texte_classe("metaMuted")), contrat)
    offres = list(vues.values())
    completer_details(offres, deja, detail_ld)
    return offres


SOURCES = [
    ("Emploi Dakar", "https://www.emploidakar.com", "emploidakar"),
    ("GoAfrica", "https://www.goafricaonline.com/sn/emploi", source_goafrica),
    ("Senjob", "https://senjob.com/sn/offres-d-emploi.php", source_senjob),
    ("Africarrières", "https://africarrieres.com/senegal/fr/emplois", source_africarrieres),
    ("Emploi.Africa", "https://emploi.africa/sn/fr/jobs", source_emploiafrica),
    ("Concours Sénégal", "https://concoursn.com", source_concoursn),
    ("Ma Carrière Pro", "https://macarrierepro.net", source_macarrierepro),
    ("Opportunités du Monde", "https://www.lesopportunites.com", source_lesopportunites),
    ("ReliefWeb", "https://reliefweb.int/jobs", source_reliefweb),
]


# ---------------------------------------------------------------- fusion


def charger() -> dict:
    if FICHIER.exists():
        try:
            return json.loads(FICHIER.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"offres": [], "sources": []}


def fusionner(anciennes: list[dict], nouvelles: list[dict], aujourd_hui: date) -> list[dict]:
    par_id = {o["id"]: o for o in anciennes}
    for o in nouvelles:
        avant = par_id.get(o["id"])
        if avant:
            o["vu_le"] = avant.get("vu_le", aujourd_hui.isoformat())
            # garder la description et les contacts déjà lus si la nouvelle lecture n'en a pas
            for champ in ("description", "postuler", "lien_postuler", "date_limite", "contrat", "entreprise"):
                if not o.get(champ) and avant.get(champ):
                    o[champ] = avant[champ]
        else:
            o["vu_le"] = aujourd_hui.isoformat()
        par_id[o["id"]] = o
    for o in par_id.values():
        if pas_une_offre(o.get("titre", "")):
            o["_retirer"] = True
        if not o.get("entreprise") and re.match(r"\s*recrut", o.get("titre", ""), re.I):
            o["entreprise"], o["titre"] = decouper_titre(o["titre"])  # anciens titres « Recrutement X : Poste »
        classer.analyser(o, aujourd_hui)

    limite = (aujourd_hui - timedelta(days=GARDER_JOURS)).isoformat()
    gardees = []
    for o in par_id.values():
        if o.pop("_retirer", False):
            continue
        if o.get("date_limite") and o["date_limite"] < aujourd_hui.isoformat():
            continue  # date limite passée
        if max(o.get("date", ""), o.get("vu_le", "")) < limite:
            continue  # trop vieille
        gardees.append(o)
    # Même annonce vue deux fois (deux sites, ou republiée) : on garde la plus complète
    gardees.sort(key=lambda o: (bool(o.get("entreprise")), bool(o.get("description")), o.get("vu_le", "")), reverse=True)
    uniques, cles, titres = [], set(), set()
    for o in gardees:
        cle = classer.cle_doublon(o)
        titre_seul = cle.split("|")[0]
        if cle in cles or (not o.get("entreprise") and titre_seul in titres):
            continue
        cles.add(cle)
        titres.add(titre_seul)
        uniques.append(o)
    uniques.sort(key=lambda o: (o.get("score", 0), o.get("date", "")), reverse=True)
    return uniques


def main() -> int:
    aujourd_hui = datetime.now(timezone.utc).date()
    donnees = charger()
    deja = {o["id"] for o in donnees.get("offres", []) if o.get("description")}
    toutes, etats = [], []
    for nom, site, fonction in SOURCES:
        print("Source :", nom)
        try:
            if fonction == "emploidakar":
                liste = source_emploidakar(deja)
            elif fonction in (source_senjob, source_africarrieres, source_emploiafrica):
                liste = fonction(deja)
            else:
                liste = fonction()
            etats.append({"nom": nom, "site": site, "ok": True, "nombre": len(liste)})
            toutes.extend(liste)
            print("  ", len(liste), "offres")
        except Exception as e:
            message = str(e)[:160]
            etats.append({"nom": nom, "site": site, "ok": False, "nombre": 0, "erreur": message})
            print("   échec :", message)

    # Même offre publiée sur deux sites : on garde la première vue
    uniques, vus = [], set()
    for o in toutes:
        cle = classer.cle_doublon(o)
        if cle in vus:
            continue
        vus.add(cle)
        uniques.append(o)

    offres = fusionner(donnees.get("offres", []), uniques, aujourd_hui)
    resultat = {
        "mis_a_jour": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": etats,
        "offres": offres,
    }
    FICHIER.parent.mkdir(parents=True, exist_ok=True)
    FICHIER.write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Total gardé :", len(offres), "offres")
    # Échec seulement si AUCUNE source n'a répondu (le workflow le signalera en rouge)
    return 0 if any(e["ok"] for e in etats) else 1


if __name__ == "__main__":
    sys.exit(main())
