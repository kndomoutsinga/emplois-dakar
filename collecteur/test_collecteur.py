"""Tests hors ligne : on remplace les requêtes web par des réponses enregistrées.

Lancer :  python -m pytest collecteur -q
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import classer  # noqa: E402
import collecter  # noqa: E402

LISTE_EMPLOIDAKAR = """
<li class="post-1 job_listing job-type-cdd"><a href="https://www.emploidakar.com/offre-demploi/community-manager-4/">
<img class="company_logo" src="x.jpg" alt="ORCA"/><div class="position"><h3>Community manager</h3>
<div class="company"><strong>ORCA Sénégal</strong></div></div><div class="location">Dakar, Sénégal</div>
<ul class="meta"><li class="job-type cdd">CDD</li><li class="date"><time datetime="2026-12-01">Publié le 1 décembre 2026</time></li></ul></a></li>
<li class="post-2 job_listing job-type-cdd"><a href="https://www.emploidakar.com/offre-demploi/sunda-superviseur-commercial/">
<div class="position"><h3>Superviseur commercial expérimenté FMCG</h3><div class="company"><strong>Sunda International</strong></div></div>
<div class="location">Dakar, Sénégal</div><ul class="meta"><li class="job-type cdd">CDD</li><li class="date"><time datetime="2026-12-07">x</time></li></ul></a></li>
"""

DETAIL = """<html><body><div class="job_description"><p>Profil recherché : Bac+3 en communication.</p>
<p>Date limite de candidature : 14 décembre 2026.</p><p>Envoyez votre CV à recrutement@orca.sn ou au 77 123 45 67.</p></div>
<div class="job_application application"><div class="application_details"><p>Pour postuler veuillez visiter
<a href="https://orca.sn/jobs">orca.sn</a>.</p></div></div></body></html>"""

WP_JSON = [{
    "id": 1, "date_gmt": "2026-12-05T10:00:00", "link": "https://concoursn.com/abc-recrute-01-assistant-de-direction/",
    "title": {"rendered": "ABC SARL recrute 01 Assistant(e) de Direction &#8211; Dakar"},
    "content": {"rendered": "<p>Poste basé à Dakar. Contact : 33 821 00 00</p>"}, "categories": [48],
}]

RSS = """<?xml version="1.0"?><rss xmlns:job_listing="https://macarrierepro.net"><channel>
<item><title>Stagiaire en Communication &amp; Marketing Digital</title><link>https://macarrierepro.net/poste/stagiaire-com/</link>
<pubDate>Fri, 04 Dec 2026 10:00:00 +0000</pubDate><description><![CDATA[<p>Stage de 6 mois.</p>]]></description>
<job_listing:location>Dakar, Sénégal</job_listing:location><job_listing:company>Laborex</job_listing:company></item>
<item><title>Agent agricole</title><link>https://macarrierepro.net/poste/agent/</link><pubDate>Fri, 04 Dec 2026 10:00:00 +0000</pubDate>
<description>x</description><job_listing:location>Burkina Faso</job_listing:location><job_listing:company>Entreprise</job_listing:company></item>
</channel></rss>"""


class Reponse:
    def __init__(self, texte="", donnees=None):
        self.text = texte
        self.content = texte.encode()
        self._donnees = donnees

    def json(self):
        return self._donnees

    def raise_for_status(self):
        pass


def faux_get(url, **kw):
    if "get_listings" in url:
        return Reponse(donnees={"html": LISTE_EMPLOIDAKAR})
    if "/offre-demploi/" in url:
        return Reponse(DETAIL)
    if "wp-json" in url:
        return Reponse(donnees=WP_JSON)
    if "macarrierepro" in url:
        return Reponse(RSS)
    raise AssertionError(url)


def test_emploidakar(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get)
    offres = {o["titre"]: classer.analyser(o) for o in collecter.source_emploidakar(set())}
    cm = offres["Community manager"]
    assert cm["entreprise"] == "ORCA Sénégal"
    assert "com" in cm["domaines"]
    assert cm["emails"] == ["recrutement@orca.sn"]
    assert cm["telephones"] == ["771234567"]
    assert cm["date_limite"] == "2026-12-14"
    assert cm["lien_postuler"] == "https://orca.sn/jobs"
    assert offres["Superviseur commercial expérimenté FMCG"]["commercial"] is True


def test_concoursn(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get)
    o = classer.analyser(collecter.source_concoursn()[0])
    assert o["entreprise"] == "ABC SARL"
    assert o["titre"].startswith("Assistant(e) de Direction")
    assert o["lieu"] == "Dakar, Sénégal"
    assert o["telephones"] == ["338210000"]
    assert "gestion" in o["domaines"]


def test_macarrierepro_garde_seulement_le_senegal(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get)
    offres = collecter.source_macarrierepro()
    assert [o["titre"] for o in offres] == ["Stagiaire en Communication & Marketing Digital"]
    o = classer.analyser(offres[0])
    assert o["stage"] and "com" in o["domaines"] and not o["commercial"]


def test_fusion_retire_les_offres_closes_et_garde_vu_le():
    vieille = {"id": "a", "titre": "x", "date": "2026-12-01", "vu_le": "2026-12-01", "date_limite": "2026-12-02"}
    garde = {"id": "b", "titre": "y", "date": "2026-12-01", "vu_le": "2026-12-01"}
    nouvelle = collecter.offre("T", "https://t/b", "Assistant administratif", date_pub="2026-12-07")
    nouvelle["id"] = "b"
    res = collecter.fusionner([vieille, garde], [nouvelle], date(2026, 12, 8))
    assert [o["id"] for o in res] == ["b"]
    assert res[0]["vu_le"] == "2026-12-01"


def test_classement_titres_reels():
    # Titres relevés sur Emploi Dakar le 2026-12-08
    cas = {
        "Chargé de communication digitale – ABCA": ("com", False),
        "Stagiaire en Communication & Marketing Digital": ("com", False),
        "Community manager / créateur(trice) de contenu": ("design", False),
        "Assistante de gestion": ("gestion", False),
        "Assistant RH": ("gestion", False),
        "Chargé de projets junior": ("gestion", False),
        "Responsable Grands Comptes": (None, True),
        "Conseillère de Vente — Parfumerie de Niche": (None, True),
        "Stage Pré-embauche Assistant(e) Commercial(e) / Chargé(e) de Clientèle": ("client", False),
        "Conseiller/Conseillère en service client": ("client", False),
        "02 Prestataires en Contrôle des Données et Relation Client": ("client", False),
        "Téléconseiller(e) H/F": ("client", False),
        "Téléconseiller en prospection téléphonique": ("client", True),
        "Représentant des ventes indépendant, commission seulement": (None, True),
        "Techniciens de surface": ("petits", False),
    }
    for titre, (domaine, commercial) in cas.items():
        o = classer.analyser({"titre": titre, "description": "", "entreprise": "", "lieu": "Dakar"})
        if domaine:
            assert domaine in o["domaines"], (titre, o["domaines"])
        assert o["commercial"] is commercial, titre


def test_nationalite_et_senior():
    o = classer.analyser({"titre": "Chargé de communication", "entreprise": "BCEAO", "lieu": "Dakar",
                          "description": "Critères : Etre ressortissant d'un Etat membre de l'UMOA ; 7 ans d'expérience."})
    assert o["nationalite"]["alerte"] and "ressortissant" in o["nationalite"]["extrait"]
    assert o["senior"] and o["experience_ans"] == 7 and o["grande_orga"]
    p = classer.analyser({"titre": "Assistant de direction", "entreprise": "Kamlin lab", "lieu": "Dakar",
                          "description": "Ouvert à toutes nationalités. 2 ans d'expérience."})
    assert not p["nationalite"]["alerte"] and p["nationalite"]["ouvert"] and not p["senior"]
    assert not p["grande_orga"]
