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
    assert "marketing" in cm["domaines"]
    assert cm["type_contrat"] == "CDD" and cm["niveau"] in ("tres-bonne", "interessante")
    assert cm["emails"] == ["recrutement@orca.sn"]
    assert cm["telephones"] == ["771234567"]
    assert cm["date_limite"] == "2026-12-14"
    assert cm["lien_postuler"] == "https://orca.sn/jobs"
    sup = offres["Superviseur commercial expérimenté FMCG"]
    assert "commercial" in sup["domaines"] and sup["score"] < cm["score"]


def test_concoursn(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get)
    o = classer.analyser(collecter.source_concoursn()[0])
    assert o["entreprise"] == "ABC SARL"
    assert o["titre"].startswith("Assistant(e) de Direction")
    assert o["lieu"] == "Dakar, Sénégal"
    assert o["telephones"] == ["338210000"]
    assert "admin" in o["domaines"]


def test_macarrierepro_garde_seulement_le_senegal(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get)
    offres = collecter.source_macarrierepro()
    assert [o["titre"] for o in offres] == ["Stagiaire en Communication & Marketing Digital"]
    o = classer.analyser(offres[0])
    assert o["stage"] and "marketing" in o["domaines"] and o["type_contrat"] == "Stage"


def test_fusion_retire_les_offres_closes_et_garde_vu_le():
    vieille = {"id": "a", "titre": "x", "date": "2026-12-01", "vu_le": "2026-12-01", "date_limite": "2026-12-02"}
    garde = {"id": "b", "titre": "y", "date": "2026-12-01", "vu_le": "2026-12-01"}
    nouvelle = collecter.offre("T", "https://t/b", "Assistant administratif", date_pub="2026-12-07")
    nouvelle["id"] = "b"
    res = collecter.fusionner([vieille, garde], [nouvelle], date(2026, 12, 8))
    assert [o["id"] for o in res] == ["b"]
    assert res[0]["vu_le"] == "2026-12-01"


def test_classement_titres_reels():
    # Titres relevés sur Emploi Dakar le 2026-12-08 -> onglet attendu
    cas = {
        "Chargé de communication digitale – ABCA": "marketing",
        "Stagiaire en Communication & Marketing Digital": "marketing",
        "Community manager / créateur(trice) de contenu": "marketing",
        "Assistante de gestion": "admin",
        "Chargé de projets junior": "admin",
        "Stage Pré-embauche Assistant(e) Commercial(e) / Chargé(e) de Clientèle": "commercial",
        "Conseiller/Conseillère en service client": "commercial",
        "Téléconseiller(e) H/F": "commercial",
        "Business Developer Junior": "commercial",
        "Techniciens de surface": "petits",
    }
    for titre, domaine in cas.items():
        o = classer.analyser({"titre": titre, "description": "", "entreprise": "X", "lieu": "Dakar"})
        assert domaine in o["domaines"], (titre, o["domaines"])
        assert not o["exclu"], (titre, o["exclu"])


def test_score_et_exclusions():
    jour = date(2026, 12, 8)
    bon = classer.analyser({"titre": "Assistant(e) marketing digital", "entreprise": "Kamlin", "lieu": "Dakar",
                            "date": "2026-12-07", "contrat": "CDI",
                            "description": "Missions :\n- Animer les réseaux sociaux\n- Créer des visuels sur Canva\n"
                                           "Profil :\n- 1 an d'expérience\nSalaire : 200 000 FCFA par mois"}, jour)
    assert bon["score"] >= 80 and bon["niveau"] == "tres-bonne" and not bon["exclu"]
    assert bon["salaire"] == "200 000 FCFA" and bon["missions"][0] == "Animer les réseaux sociaux"
    assert bon["competences"] == ["1 an d'expérience"]
    terrain = classer.analyser({"titre": "Commercial terrain porte-à-porte", "entreprise": "X", "lieu": "Dakar",
                                "description": ""}, jour)
    assert terrain["exclu"] == "Prospection sur le terrain"
    commission = classer.analyser({"titre": "Conseiller commercial", "entreprise": "X", "lieu": "Dakar",
                                   "description": "Rémunération uniquement à la commission."}, jour)
    assert commission["exclu"].startswith("Rémunéré seulement")
    stage = classer.analyser({"titre": "Stage assistant communication", "entreprise": "X", "lieu": "Dakar",
                              "description": "Stage non rémunéré de 3 mois."}, jour)
    assert stage["exclu"] == "Stage non rémunéré"
    langues = classer.analyser({"titre": "Assistant commercial", "entreprise": "X", "lieu": "Dakar", "date": "2026-12-07",
                                "description": "Anglais courant exigé. Maîtrise du wolof obligatoire."}, jour)
    assert "Anglais avancé demandé" in langues["attention"] and "Wolof exigé" in langues["attention"]
    assert langues["score"] <= bon["score"] - 36
    dev = classer.analyser({"titre": "Développeur web full stack", "entreprise": "X", "lieu": "Dakar", "description": ""}, jour)
    assert dev["exclu"].startswith("Métier technique")
    deux_trois = classer.analyser({"titre": "Chargé de clientèle", "entreprise": "X", "lieu": "Dakar",
                                   "description": "Vous avez 2 à 3 ans d'expérience."}, jour)
    assert deux_trois["experience_ans"] == 2 and not deux_trois["exclu"]


def test_doublons_entre_sites():
    a = collecter.offre("Emploi Dakar", "https://a/1", "Assistant(e) comptable et commercial(e)", "ATTRANS SUARL", date_pub="2026-12-07")
    b = collecter.offre("Concours Sénégal", "https://b/2", "Recrutement Attrans SUARL : Assistant(e) Comptable et Commercial(e)", date_pub="2026-12-07")
    res = collecter.fusionner([], [a, b], date(2026, 12, 8))
    assert len(res) == 1 and res[0]["entreprise"] == "ATTRANS SUARL"


def test_nationalite_et_senior():
    o = classer.analyser({"titre": "Chargé de communication", "entreprise": "BCEAO", "lieu": "Dakar",
                          "description": "Critères : Etre ressortissant d'un Etat membre de l'UMOA ; 7 ans d'expérience."})
    assert o["nationalite"]["alerte"] and "ressortissant" in o["nationalite"]["extrait"]
    assert o["senior"] and o["experience_ans"] == 7 and o["grande_orga"] and o["exclu"]
    p = classer.analyser({"titre": "Assistant de direction", "entreprise": "Kamlin lab", "lieu": "Dakar",
                          "description": "Ouvert à toutes nationalités. 2 ans d'expérience."})
    assert not p["nationalite"]["alerte"] and p["nationalite"]["ouvert"] and not p["senior"]
    assert not p["grande_orga"]


# ---------------------------------------------------------------- sources ajoutées en 2.3 (structure relevée le 2026-12-14)

GOAFRICA = """<html><body>
<div class="relative flex flex-col gap-[24px]"><div class="flex flex-col gap-[16px]">
<div class="grid grid-header gap-2"><a class="font-bold text-20/[26.02px] stretched-link" href="https://www.goafricaonline.com/sn/emploi/job-23700-assistante-de-direction">Assistant(e) de Direction</a>
<div class="flex gap-[8px] items-center text-gray-650"><i class="tnp tnp-clock"></i> Posté le 14 déc. 2026 </div></div>
<div class="flex gap-[24px]"><div class="flex flex-col gap-[4px]"><div class="flex"><div class="font-bold text-16/[20.82px] text-gray-800">RMO</div></div>
<div class="text-gray-800 font-normal font-italic text-12/[16px]">Emploi, Agences de recrutement</div>
<div class="flex items-center"><div class="font-bold text-12/[18px] text-gray-800">Dakar</div></div></div></div></div>
<div><p class="text-14/[20px] line-clamp-[9]">Description du poste : Missions :<br>- Gérer l'agenda<br>- Rédiger les courriers sur Word et Excel<br>Profil : 1 an d'expérience</p></div></div>
</body></html>"""

SENJOB_LISTE = """<html><body><table><tr><td><table>
<tr><td>2026-12-14</td><td></td><td><a href="https://senjob.com/sn/jobseekers/superviseure-call-center_e_165300.html">Superviseure Call Center</a></td>
<td>Thies</td><td>Publié: 09 Déc.</td><td>Expire: 08 Jan.</td></tr>
<tr><td>2026-11-24duopharm</td><td></td><td><a href="https://senjob.com/sn/jobseekers/stagiaire-rh_e_165040.html">STAGIAIRE RH</a></td>
<td>Dakar</td><td>Publié:  2026-11-2424 Nov.</td><td>2026-12-24  Expire: 24 Déc.</td></tr>
<tr><td>2026-12-13senjobgc</td><td></td><td><a href="https://senjob.com/sn/jobseekers/assistant-marketing_e_165400.html">Assistant marketing</a></td>
<td>Dakar</td><td>Publié:  2026-12-1313 Déc.</td><td>2026-12-26  Expire: 26 Déc.</td></tr>
</table></td></tr></table></body></html>"""

SENJOB_DETAIL = """<html><body><h1>STAGIAIRE RH</h1><div>Référence 165040</div><div><b>Salaire</b> 100000/ mois</div>
<div><b>Type contrat</b> Stage</div><h3>Description de l'offre</h3><p>Gestion des pointages</p><p>Gestion du personnel</p>
<div>Connectez-vous pour continuer</div></body></html>"""

AFRICARRIERES_LISTE = """<html><body><nav><a href="/senegal/fr/emplois/categories">Catégories</a></nav>
<div class="relative overflow-hidden rounded-lg"><a class="block" href="/senegal/fr/emplois/insight-sales-customer-service">
<div><div class="min-w-0"><h3 class="mt-1 truncate">Insight Sales-Customer Service</h3><p class="mt-1 flex"><span>AGL</span></p>
<div class="mt-2 flex"><span class="flex"> Dakar</span><span>CDI</span></div></div><div><p class="text-xs text-gray-400">il y a 2 jours</p></div></div></a></div>
</body></html>"""

JOBPOSTING = """<html><head><script type="application/ld+json">{"@context":"https://schema.org","@type":"JobPosting",
"title":"Insight Sales-Customer Service","description":"<p>Missions :</p><ul><li>Suivre la relation client</li></ul>",
"datePosted":"2026-12-11T17:16:51+00:00","validThrough":"2027-02-10T05:41:40+00:00","employmentType":"FULL_TIME",
"hiringOrganization":{"@type":"Organization","name":"AGL — Africa Global Logistics"},
"jobLocation":{"@type":"Place","address":{"@type":"PostalAddress","addressLocality":"Dakar","addressCountry":"SN"}}}</script></head><body></body></html>"""

EMPLOIAFRICA_LISTE = """<html><body><article class="public-blocks_jobRow__Z8ciy"><div><h3 class="public-blocks_jobRow__title__z7ld5">
<a href="/fr/jobs/chargee-de-communication-t9m3">Chargé(e) de communication</a></h3>
<div class="public-blocks_jobRow__company___LTJ7"><span>Sunda International</span></div></div>
<div><div class="public-blocks_jobRow__metaStrongAlt__tok0n">CDD · Présentiel</div><div class="public-blocks_jobRow__metaMuted__H5zYy">12 décembre 2026</div></div>
<div><div class="public-blocks_jobRow__metaPlace__VvMZo">Dakar, Sénégal</div></div></article></body></html>"""


def faux_get_23(url, **kw):
    if "page=" in url:
        return Reponse("<html><body></body></html>")
    if "goafricaonline" in url:
        return Reponse(GOAFRICA)
    if "offres-d-emploi.php" in url:
        return Reponse(SENJOB_LISTE)
    if "senjob.com" in url:
        return Reponse(SENJOB_DETAIL)
    if url.endswith("/senegal/fr/emplois"):
        return Reponse(AFRICARRIERES_LISTE)
    if url.endswith("/sn/fr/jobs"):
        return Reponse(EMPLOIAFRICA_LISTE)
    if "africarrieres.com" in url or "emploi.africa" in url:
        return Reponse(JOBPOSTING)
    raise AssertionError(url)


def test_goafrica(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get_23)
    (o,) = collecter.source_goafrica()
    assert o["titre"] == "Assistant(e) de Direction" and o["entreprise"] == "RMO"
    assert o["lieu"] == "Dakar, Sénégal" and o["date"] == "2026-12-14"
    assert "Gérer l'agenda" in o["description"] and not o["description"].startswith("Description")
    a = classer.analyser(o, date(2026, 12, 14))
    assert "admin" in a["domaines"] and a["missions"][0] == "Gérer l'agenda" and a["niveau"] in ("tres-bonne", "interessante")


def test_senjob(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get_23)
    monkeypatch.setattr(collecter, "date", type("D", (date,), {"today": classmethod(lambda c: date(2026, 12, 14))}))
    offres = {o["titre"]: o for o in collecter.source_senjob(set())}
    rh = offres["Stagiaire rh"]
    assert rh["entreprise"] == "duopharm" and rh["date"] == "2026-11-24" and rh["date_limite"] == "2026-12-24"
    assert rh["contrat"] == "Stage" and "Gestion des pointages" in rh["description"]
    assert "Connectez-vous" not in rh["description"]
    assert classer.analyser(rh)["salaire"] == "100 000 FCFA"
    assert offres["Assistant marketing"]["entreprise"] == ""  # compte « senjobgc » = Senjob, pas l'employeur
    sup = offres["Superviseure Call Center"]  # offre mise en avant : dates sans année
    assert sup["date"] == "2026-12-09" and sup["date_limite"] == "2027-01-08" and sup["entreprise"] == ""
    assert len(offres) == 3


def test_africarrieres_et_emploiafrica(monkeypatch):
    monkeypatch.setattr(collecter, "get", faux_get_23)
    (o,) = collecter.source_africarrieres(set())
    assert o["titre"] == "Insight Sales-Customer Service" and o["entreprise"] == "AGL"
    assert o["date"] == "2026-12-11" and o["date_limite"] == "2027-02-10" and o["contrat"] == "CDI"
    assert "Suivre la relation client" in o["description"]
    (e,) = collecter.source_emploiafrica(set())
    assert e["titre"] == "Chargé(e) de communication" and e["entreprise"] == "Sunda International"
    assert e["contrat"] == "CDD" and e["lieu"] == "Dakar, Sénégal" and e["date"] == "2026-12-11"
    # déjà lue : pas de nouvelle lecture de la page détail
    assert collecter.source_emploiafrica({e["id"]})[0]["description"] == ""
