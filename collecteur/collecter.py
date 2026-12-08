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
MAX_DETAILS = 45         # pages détail lues au maximum par source et par passage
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
    for domaine, filtre in requetes:
        params = filtre + [("per_page", "50"), ("page", "1")]
        r = get(base + "/jm-ajax/get_listings/", params=params)
        soupe = BeautifulSoup("<ul>" + r.json().get("html", "") + "</ul>", "html.parser")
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
           "&per_page=60&_fields=id,date_gmt,link,title,content,categories")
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
    for mot in ["", "communication", "assistant", "client", "commercial", "marketing"]:
        url = "https://macarrierepro.net/?feed=job_feed&search_location=Senegal"
        if mot:
            url += "&search_keywords=" + mot
        racine = ET.fromstring(get(url, pause=6).content)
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


SOURCES = [
    ("Emploi Dakar", "https://www.emploidakar.com", "emploidakar"),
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
            for champ in ("description", "postuler", "lien_postuler"):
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
            liste = source_emploidakar(deja) if fonction == "emploidakar" else fonction()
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
