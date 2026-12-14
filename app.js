/* Radar Emploi Dakar : affiche data/offres.json et garde le suivi des candidatures sur l'appareil. */
(function () {
  "use strict";

  const CLE = "radarDakar.v1";
  const NOMS = { marketing: "Marketing & com", commercial: "Commercial & clients", admin: "Assistanat & admin", petits: "Petit job" };
  const DOMAINES = ["marketing", "commercial", "admin", "petits"];
  const ONGLETS = ["pourtoi", "marketing", "commercial", "admin", "petits", "tout", "suivi", "ailleurs"];
  const NIVEAUX = {
    "tres-bonne": "Très bonne correspondance",
    "interessante": "Correspondance intéressante",
    "a-examiner": "Correspondance à examiner",
    "faible": "Correspondance faible"
  };
  const STATUTS = ["Envoyée", "Relancée", "Entretien", "Refus", "Acceptée"];
  const FILTRES_DEFAUT = { cacherPostulees: true };

  // ---------------------------------------------------------------- état local
  function lire() {
    try { return JSON.parse(localStorage.getItem(CLE)) || {}; } catch (e) { return {}; }
  }
  const etat = Object.assign({ postulees: {}, masquees: {}, consultees: {}, vus: [], filtres: null, onglet: "pourtoi", tri: "date" }, lire());
  if (!etat.filtres || !etat.version || etat.version < 2) {
    // version 2.0 : nouveaux onglets et nouveaux filtres, on repart des réglages par défaut
    etat.filtres = Object.assign({}, FILTRES_DEFAUT);
    etat.onglet = "pourtoi";
    etat.version = 2;
  }
  if (etat.version < 3) {
    // version 2.2 : les offres sont classées de la plus récente à la plus ancienne par défaut
    etat.tri = "date";
    etat.version = 3;
  }
  if (!ONGLETS.includes(etat.onglet)) etat.onglet = "pourtoi";
  function sauver() {
    try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch (e) { /* navigation privée : pas grave */ }
  }

  let offres = [];
  let derniereMaj = null;
  let nouveaux = new Set();
  let selection = null;
  let sansScore = false;
  const grand = window.matchMedia("(min-width: 760px)");
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  // ---------------------------------------------------------------- outils
  const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const lienSur = (u) => (/^https?:\/\//i.test(u || "") ? u : null);
  const fmtDate = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" });
  const fmtDateLong = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric" });
  const fmtHeure = new Intl.DateTimeFormat("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Dakar" });
  // Passages programmés du robot (heure de Dakar = UTC), voir .github/workflows/mise-a-jour.yml
  function prochainPassage() {
    const maintenant = new Date();
    const creneaux = [];
    for (let h = 0; h < 24; h += 2) creneaux.push([h, 17]);
    creneaux.push([5, 37], [15, 37]);
    let meilleur = null;
    for (let j = 0; j < 2; j++) {
      creneaux.forEach(([h, m]) => {
        const t = new Date(Date.UTC(maintenant.getUTCFullYear(), maintenant.getUTCMonth(), maintenant.getUTCDate() + j, h, m));
        if (t > maintenant && (!meilleur || t < meilleur)) meilleur = t;
      });
    }
    return meilleur;
  }
  function jour(iso) { if (!iso) return null; const d = new Date(iso + "T12:00:00"); return isNaN(d) ? null : d; }
  function ilYa(iso) {
    const d = jour(iso); if (!d) return "";
    const n = Math.round((Date.now() - d) / 864e5);
    if (n <= 0) return "aujourd'hui";
    if (n === 1) return "hier";
    if (n < 7) return "il y a " + n + " j";
    return fmtDate.format(d);
  }
  function el(tag, cls, texte) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texte != null) e.textContent = texte;
    return e;
  }
  function lienExterne(cls, texte, url) {
    const a = el("a", cls, texte); a.href = url; a.target = "_blank"; a.rel = "noopener"; return a;
  }
  const domaine = (o) => ((o.domaines || [])[0]) || "autre";
  const couleur = (d) => "var(--" + (DOMAINES.includes(d) ? d : "autre") + ")";
  function telAffiche(t) { return t.replace(/(\d{2})(\d{3})(\d{2})(\d{2})/, "$1 $2 $3 $4"); }
  const pluriel = (n, mot) => n + " " + mot + (n > 1 ? "s" : "");

  // ---------------------------------------------------------------- chargement
  async function charger() {
    try {
      const r = await fetch("data/offres.json?t=" + Date.now(), { cache: "no-store" });
      const d = await r.json();
      offres = (d.offres || []).filter((o) => o && o.id && o.titre);
      // Données d'avant la version 2.0 (pas encore de score) : on n'écarte rien en attendant la mise à jour
      sansScore = offres.length > 0 && !offres.some((o) => typeof o.score === "number");
      const vus = new Set(etat.vus || []);
      const premiereVisite = !(etat.vus && etat.vus.length);
      nouveaux = new Set(premiereVisite ? [] : offres.filter((o) => !vus.has(o.id)).map((o) => o.id));
      etat.vus = offres.map((o) => o.id);
      sauver();
      derniereMaj = d;
      afficherMaj(d);
      afficherSources(d.sources || []);
    } catch (e) {
      $("#maj").textContent = "Impossible de charger les offres. Vérifie ta connexion puis recharge la page.";
    }
    rendre();
  }

  function afficherMaj(d) {
    const p = $("#maj");
    if (!d.mis_a_jour) {
      p.textContent = "Les offres arriveront à la première mise à jour automatique.";
    } else {
      const quand = new Date(d.mis_a_jour);
      const h = Math.round((Date.now() - quand) / 36e5);
      p.textContent = pluriel(offres.length, "offre") + " trouvées au Sénégal. Dernière mise à jour " +
        (h < 1 ? "il y a moins d'une heure" : h < 48 ? "il y a " + h + " h" : "le " + fmtDateLong.format(quand)) +
        " (" + fmtHeure.format(quand) + " à Dakar), prochaine vers " + fmtHeure.format(prochainPassage()) + ".";
    }
    const morceaux = [];
    if (nouveaux.size) morceaux.push(pluriel(nouveaux.size, "nouvelle") + " depuis ta dernière visite.");
    const nb = Object.keys(etat.postulees).length;
    if (nb) morceaux.push(pluriel(nb, "candidature") + " en suivi.");
    $("#compteurs").textContent = morceaux.join(" ");
  }

  function afficherSources(sources) {
    const ul = $("#etat-sources");
    ul.replaceChildren();
    sources.forEach((s) => {
      const li = el("li", s.ok ? "" : "ko");
      li.append(lienExterne(null, s.nom, lienSur(s.site) || "#"),
        document.createTextNode(s.ok ? " : " + pluriel(s.nombre, "offre") + " lues" : " : indisponible pour le moment (" + (s.erreur || "erreur") + ")"));
      ul.append(li);
    });
  }

  // ---------------------------------------------------------------- filtres
  // Première raison pour laquelle l'offre est cachée (null = visible).
  function raison(o, onglet) {
    const f = etat.filtres;
    if (o.exclu && !f.montrerEcartees) return "ecartee";
    if (!sansScore && (o.score || 0) < 50 && !f.montrerEcartees && onglet !== "petits") return "faible";
    if (f.nouveau && !nouveaux.has(o.id)) return "nouveau";
    if (f.dakar && !o.dakar) return "dakar";
    if (f.cdicdd && !["CDI", "CDD"].includes(o.type_contrat)) return "cdicdd";
    if (f.stage && !o.stage) return "stage";
    if (f.salaire && !o.salaire_min) return "salaire";
    if (f.contact && !((o.emails || []).length || (o.telephones || []).length)) return "contact";
    if (f.petites && o.grande_orga) return "petites";
    if (f.cacherNat && o.nationalite && o.nationalite.alerte) return "cacherNat";
    if (f.cacherPostulees && etat.postulees[o.id]) return "cacherPostulees";
    if (f.cacherVues && etat.consultees[o.id] && !etat.postulees[o.id]) return "cacherVues";
    return null;
  }
  const RAISONS = {
    ecartee: "écartées par tes critères (direction, terrain, commission, stage non payé…)",
    faible: "sous 50 % de correspondance", nouveau: "qui ne sont pas nouvelles", dakar: "hors Dakar",
    cdicdd: "ni CDI ni CDD", stage: "qui ne sont pas des stages", salaire: "sans salaire indiqué",
    contact: "sans email ni téléphone", petites: "de grandes organisations",
    cacherNat: "avec nationalité à vérifier", cacherPostulees: "où tu as déjà postulé",
    cacherVues: "que tu as déjà ouvertes"
  };
  function dansOnglet(o, onglet, q) {
    if (onglet === "pourtoi") { if ((o.domaines || []).length === 1 && o.domaines[0] === "petits") return false; }
    else if (onglet !== "tout" && !(o.domaines || []).includes(onglet)) return false;
    if (q) {
      const tout = norm([o.titre, o.entreprise, o.lieu, o.contrat, o.description].join(" "));
      if (!q.split(/\s+/).every((m) => tout.includes(m))) return false;
    }
    return true;
  }
  function passe(o, onglet, q) {
    return !etat.masquees[o.id] && dansOnglet(o, onglet, q) && !raison(o, onglet);
  }

  // Les chiffres des onglets appliquent les mêmes filtres que la liste.
  function compter() {
    const q = norm($("#q").value.trim());
    ["pourtoi"].concat(DOMAINES, "tout").forEach((d) => {
      const n = offres.filter((o) => passe(o, d, q)).length;
      $('[data-onglet="' + d + '"] b').textContent = String(n);
    });
    $('[data-onglet="suivi"] b').textContent = Object.keys(etat.postulees).length || "";
  }

  // Phrase sous les filtres : combien d'offres sont affichées, combien sont cachées et pourquoi.
  function resumer(onglet, q, liste) {
    const zone = $("#resume");
    zone.replaceChildren();
    const rubrique = offres.filter((o) => dansOnglet(o, onglet, q));
    const retirees = rubrique.filter((o) => etat.masquees[o.id]).length;
    const parRaison = {};
    rubrique.forEach((o) => { if (etat.masquees[o.id]) return; const r = raison(o, onglet); if (r) parRaison[r] = (parRaison[r] || 0) + 1; });
    const cachees = Object.values(parRaison).reduce((a, b) => a + b, 0);
    const nbNouv = liste.filter((o) => nouveaux.has(o.id)).length;

    let phrase = liste.length + (liste.length > 1 ? " offres affichées" : " offre affichée") +
      (cachees || retirees ? " sur " + rubrique.length : "") +
      (nbNouv ? ", dont " + pluriel(nbNouv, "nouvelle") : "") + ".";
    if (cachees) {
      phrase += " Cachées par les filtres : " + Object.keys(RAISONS).filter((k) => parRaison[k])
        .map((k) => parRaison[k] + " " + RAISONS[k]).join(", ") + ".";
    }
    if (retirees) phrase += " " + (retirees > 1 ? retirees + " retirées par toi." : "1 retirée par toi.");
    zone.append(el("span", null, phrase));
    if (cachees) {
      const b = el("button", "resume-btn", "Enlever tous les filtres");
      b.type = "button";
      b.addEventListener("click", () => {
        Object.keys(etat.filtres).forEach((k) => { etat.filtres[k] = false; });
        etat.filtres.montrerEcartees = true;
        sauver(); rendre();
      });
      zone.append(b);
    }
    if (retirees) {
      const b = el("button", "resume-btn", "Remettre les offres retirées");
      b.type = "button";
      b.addEventListener("click", () => { etat.masquees = {}; sauver(); rendre(); });
      zone.append(b);
    }
  }

  // ---------------------------------------------------------------- rendu
  function rendre() {
    const onglet = etat.onglet;
    $$("#onglets button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.onglet === onglet)));
    $$("#filtres button").forEach((b) => b.setAttribute("aria-pressed", String(!!etat.filtres[b.dataset.f])));
    $("#vue-offres").hidden = onglet === "suivi" || onglet === "ailleurs";
    $("#vue-suivi").hidden = onglet !== "suivi";
    $("#vue-ailleurs").hidden = onglet !== "ailleurs";
    compter();
    if (onglet === "suivi") return rendreSuivi();
    if (onglet === "ailleurs") return rendreAilleurs();

    $$("#tri button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tri === etat.tri)));
    const q = norm($("#q").value.trim());
    const liste = offres.filter((o) => passe(o, onglet, q));
    const parDate = (a, b) => (b.date || "").localeCompare(a.date || "") || (b.score || 0) - (a.score || 0);
    liste.sort(etat.tri === "date" ? parDate : (a, b) => (b.score || 0) - (a.score || 0) || parDate(a, b));
    const ul = $("#liste");
    const items = [];
    let groupe = null;
    liste.slice(0, 300).forEach((o) => {
      const g = o.exclu ? "ecartee" : o.niveau;
      if (etat.tri === "score" && g !== groupe) {
        groupe = g;
        const n = liste.filter((x) => (x.exclu ? "ecartee" : x.niveau) === g).length;
        const titre = g === "ecartee" ? "Écartées par tes critères" : (NIVEAUX[g] || "Sans note") +
          ({ "tres-bonne": " (80 à 100 %)", "interessante": " (65 à 79 %)", "a-examiner": " (50 à 64 %)", "faible": " (moins de 50 %)" }[g] || "");
        const li = el("li", "groupe groupe-" + g);
        li.append(el("span", null, titre), el("span", "groupe-n", String(n)));
        items.push(li);
      }
      items.push(ligne(o));
    });
    ul.replaceChildren(...items);
    if (!liste.length) {
      ul.append(el("li", "vide", offres.length
        ? "Aucune offre avec ces filtres. Enlève un filtre ou change de rubrique."
        : "Pas encore d'offres : elles arriveront à la prochaine mise à jour automatique."));
    }
    resumer(onglet, q, liste);

    if (!liste.some((o) => o.id === selection)) {
      selection = grand.matches && liste.length ? liste[0].id : null;
      if (!selection) fermerFiche();
    }
    marquerSelection();
    rendreFiche();
  }

  function ligne(o) {
    const li = el("li");
    if (etat.postulees[o.id]) li.classList.add("postulee");
    else if (etat.consultees[o.id]) li.classList.add("vue");
    const b = el("button", "ligne-offre");
    b.type = "button";
    b.dataset.id = o.id;
    b.style.setProperty("--c", couleur(domaine(o)));
    const txt = el("span", "ligne-texte");
    txt.append(el("span", "ligne-titre", o.titre));
    const sous = el("span", "ligne-sous");
    if (o.entreprise) sous.append(el("span", "ligne-ent", o.entreprise));
    if (o.lieu) sous.append(el("span", null, o.lieu));
    if (sous.children.length) txt.append(sous);
    const m = el("span", "ligne-marques");
    if (nouveaux.has(o.id)) m.append(el("span", "m-nouveau", "Nouveau"));
    if (etat.postulees[o.id]) m.append(el("span", "m-fait", "Postulé"));
    else if (etat.consultees[o.id]) {
      const v = el("span", "m-vue", "Déjà vue");
      v.title = "Ouverte le " + fmtDate.format(new Date(etat.consultees[o.id]));
      m.append(v);
    }
    const contratCourt = o.type_contrat || (o.stage ? "Stage" : "");
    if (contratCourt) m.append(el("span", "m-limite", contratCourt));
    if (o.salaire_min) m.append(el("span", "m-salaire", o.salaire));
    if (o.date_limite && jour(o.date_limite)) m.append(el("span", "m-limite", "Jusqu'au " + fmtDate.format(jour(o.date_limite))));
    if (o.nationalite && o.nationalite.alerte) m.append(el("span", "m-alerte", "Nationalité à vérifier"));
    if (m.children.length) txt.append(m);
    const droite = el("span", "ligne-droite");
    const sc = el("span", "pastille " + (o.exclu ? "ecartee" : o.niveau || "faible"), (o.score != null ? o.score : "?") + " %");
    sc.title = o.exclu ? "Écartée : " + o.exclu : (NIVEAUX[o.niveau] || "");
    const t = el("time", "ligne-date", ilYa(o.date));
    t.dateTime = o.date || "";
    droite.append(sc, t);
    b.append(el("span", "barre"), txt, droite);
    li.append(b);
    return li;
  }

  function marquerSelection() {
    $$("#liste .ligne-offre").forEach((b) => b.setAttribute("aria-current", String(b.dataset.id === selection)));
  }

  function rendreFiche() {
    const fiche = $("#fiche");
    const corps = $("#fiche-corps");
    const actions = $("#fiche-actions");
    corps.replaceChildren();
    actions.replaceChildren();
    const o = offres.find((x) => x.id === selection);
    if (!o) {
      fiche.style.removeProperty("--c");
      corps.append(el("p", "fiche-vide", offres.length
        ? "Choisis une offre dans la liste pour voir le détail et les contacts."
        : "Les offres s'afficheront ici."));
      return;
    }
    fiche.style.setProperty("--c", couleur(domaine(o)));

    const tags = el("div", "tags");
    ((o.domaines || []).length ? o.domaines : ["autre"]).forEach((d) => tags.append(el("span", "tag " + d, NOMS[d] || "Autre")));
    corps.append(tags, el("h2", "fiche-titre", o.titre));

    // Score de correspondance et explications
    const note = el("section", "note " + (o.exclu ? "ecartee" : o.niveau || "faible"));
    const chiffre = el("p", "note-chiffre");
    chiffre.append(el("strong", null, (o.score != null ? o.score : "?") + " %"), el("span", null, o.exclu ? "Écartée par tes critères" : (NIVEAUX[o.niveau] || "")));
    note.append(chiffre);
    if (o.exclu) note.append(el("p", "note-exclu", o.exclu));
    const listePuces = (titre, items, cls) => {
      if (!items || !items.length) return;
      const bloc = el("div", cls);
      bloc.append(el("p", "note-titre", titre));
      const ul = el("ul"); items.forEach((x) => ul.append(el("li", null, x))); bloc.append(ul);
      note.append(bloc);
    };
    listePuces("Pourquoi elle te correspond", o.pourquoi, "note-pour");
    listePuces("Points d'attention", o.attention, "note-contre");
    corps.append(note);

    const dl = el("dl", "infos");
    const info = (k, v) => { if (!v) return; const d = el("div"); d.append(el("dt", null, k), el("dd", null, v)); dl.append(d); };
    info("Entreprise", o.entreprise || "Non précisée");
    info("Lieu", [o.lieu, o.mode].filter(Boolean).join(", "));
    info("Contrat", o.type_contrat || o.contrat || "Non précisé");
    info("Salaire", o.salaire || "Non précisé");
    info("Expérience demandée", o.experience_ans ? o.experience_ans + " an" + (o.experience_ans > 1 ? "s" : "") : "Non précisée");
    info("Publiée le", jour(o.date) ? fmtDateLong.format(jour(o.date)) : "");
    info("Date limite", jour(o.date_limite) ? fmtDateLong.format(jour(o.date_limite)) : "Non précisée");
    info("Trouvée sur", o.source);
    corps.append(dl);

    const badges = el("div", "badges");
    const badge = (txt, cls) => badges.append(el("span", "badge " + (cls || ""), txt));
    if (nouveaux.has(o.id)) badge("Nouvelle offre", "nouveau");
    if (etat.postulees[o.id]) badge("Postulé le " + fmtDate.format(new Date(etat.postulees[o.id].date)), "fait");
    if (o.nationalite && o.nationalite.alerte) badge("Nationalité à vérifier", "alerte");
    else if (o.nationalite && o.nationalite.ouvert) badge("Ouvert à toutes nationalités", "ok");
    if (o.grande_orga) badge("Grande organisation");
    if (badges.children.length) corps.append(badges);

    const section = (titre, items) => {
      if (!items || !items.length) return;
      corps.append(el("h3", null, titre));
      const ul = el("ul", "puces"); items.forEach((x) => ul.append(el("li", null, x))); corps.append(ul);
    };
    section("Principales missions", o.missions);
    section("Compétences demandées", o.competences);

    // Comment postuler
    corps.append(el("h3", null, "Comment postuler"));
    const contacts = el("div", "contacts");
    (o.emails || []).forEach((mail) => {
      const a = el("a", "contact", mail);
      a.href = "mailto:" + mail + "?subject=" + encodeURIComponent("Candidature : " + o.titre);
      contacts.append(a);
    });
    (o.telephones || []).forEach((tel) => {
      const a = el("a", "contact", "Appeler le " + telAffiche(tel)); a.href = "tel:+221" + tel; contacts.append(a);
      if (/^7/.test(tel)) contacts.append(lienExterne("contact wa", "WhatsApp", "https://wa.me/221" + tel));
    });
    const lienP = lienSur(o.lien_postuler);
    if (lienP) contacts.append(lienExterne("contact", "Formulaire de candidature", lienP));
    if (contacts.children.length) corps.append(contacts);
    if (o.nationalite && o.nationalite.alerte && o.nationalite.extrait) corps.append(el("p", "nat", "L'offre dit : « …" + o.nationalite.extrait + "… »"));
    if (o.postuler) corps.append(el("p", "texte-offre", o.postuler));
    if (!contacts.children.length && !o.postuler) corps.append(el("p", "texte-offre", "Les contacts sont sur la page de l'offre."));

    if (o.description) {
      const det = el("details", "texte-complet");
      det.append(el("summary", null, "Lire le texte de l'offre"), el("p", "texte-offre", o.description));
      if (!(o.missions || []).length) det.open = true;
      corps.append(det);
    }

    // Actions
    const url = lienSur(o.url);
    if (url) actions.append(lienExterne("btn", "Voir l'offre", url));
    const fait = !!etat.postulees[o.id];
    const bp = el("button", "btn btn-clair", fait ? "Postulé" : "J'ai postulé");
    bp.type = "button";
    bp.setAttribute("aria-pressed", String(fait));
    bp.addEventListener("click", () => {
      if (etat.postulees[o.id]) delete etat.postulees[o.id];
      else etat.postulees[o.id] = { date: new Date().toISOString(), statut: "Envoyée", titre: o.titre, entreprise: o.entreprise, url: o.url, note: "" };
      sauver();
      rafraichirEntete();
      compter();
      const ancien = $('#liste .ligne-offre[data-id="' + CSS.escape(o.id) + '"]');
      if (ancien) { ancien.parentElement.replaceWith(ligne(o)); marquerSelection(); }
      rendreFiche();
    });
    const bm = el("button", "lien-discret", "Ne plus voir cette offre");
    bm.type = "button";
    bm.addEventListener("click", () => { etat.masquees[o.id] = 1; sauver(); fermerFiche(); selection = null; rendre(); });
    actions.append(bp, bm);
  }

  // ---------------------------------------------------------------- fiche plein écran (téléphone)
  function ouvrirFiche() {
    if (grand.matches) return;
    const f = $("#fiche");
    if (f.classList.contains("ouverte")) return;
    f.classList.add("ouverte");
    document.body.classList.add("fige");
    $("#fiche-corps").scrollTop = 0;
    try { history.pushState({ fiche: 1 }, ""); } catch (e) { /* rien */ }
    $("#retour").focus();
  }
  function fermerFiche(depuisHistorique) {
    const f = $("#fiche");
    if (!f.classList.contains("ouverte")) return;
    f.classList.remove("ouverte");
    document.body.classList.remove("fige");
    if (!depuisHistorique && history.state && history.state.fiche) history.back();
    const b = selection && $('#liste .ligne-offre[data-id="' + CSS.escape(selection) + '"]');
    if (b) b.focus();
  }

  function rafraichirEntete() { if (derniereMaj) afficherMaj(derniereMaj); }

  // ---------------------------------------------------------------- mes candidatures
  function rendreSuivi() {
    const zone = $("#liste-suivi");
    const items = Object.entries(etat.postulees).sort((a, b) => b[1].date.localeCompare(a[1].date));
    zone.replaceChildren();
    if (!items.length) { zone.append(el("div", "vide", "Aucune candidature notée pour l'instant. Ouvre une offre et appuie sur « J'ai postulé ».")); return; }
    items.forEach(([id, p]) => {
      const box = el("article", "suivi");
      box.dataset.statut = p.statut;
      box.append(el("h3", null, p.titre || "Offre"));
      const l1 = el("div", "ligne");
      if (p.entreprise) l1.append(el("strong", null, p.entreprise));
      const d = new Date(p.date);
      l1.append(el("span", null, "Postulé le " + fmtDateLong.format(d)));
      const jours = Math.floor((Date.now() - d) / 864e5);
      if (jours >= 7 && p.statut === "Envoyée") l1.append(el("span", "relance", "À relancer"));
      box.append(l1);
      const l2 = el("div", "ligne");
      const sel = el("select"); sel.setAttribute("aria-label", "Statut de la candidature");
      STATUTS.forEach((s) => { const op = el("option", null, s); op.value = s; if (s === p.statut) op.selected = true; sel.append(op); });
      sel.addEventListener("change", () => { p.statut = sel.value; sauver(); rendreSuivi(); });
      l2.append(sel);
      const url = lienSur(p.url);
      if (url) l2.append(lienExterne(null, "Voir l'offre", url));
      const sup = el("button", "lien-discret", "Retirer");
      sup.type = "button";
      sup.addEventListener("click", () => { delete etat.postulees[id]; sauver(); rafraichirEntete(); rendre(); });
      l2.append(sup);
      box.append(l2);
      zone.append(box);
    });
  }

  // ---------------------------------------------------------------- où chercher aussi
  let annuaireCharge = false;
  async function rendreAilleurs() {
    if (annuaireCharge) return;
    try {
      const d = await (await fetch("data/annuaire.json", { cache: "no-store" })).json();
      const cons = $("#conseils");
      cons.replaceChildren(el("h2", null, "Conseils rapides"));
      const ul = el("ul"); (d.conseils || []).forEach((c) => ul.append(el("li", null, c))); cons.append(ul);
      const an = $("#annuaire"); an.replaceChildren();
      (d.sections || []).forEach((s) => {
        const sec = el("section", "section-annuaire");
        sec.append(el("h2", null, s.titre));
        if (s.intro) sec.append(el("p", "intro", s.intro));
        const liste = el("ul");
        (s.liens || []).forEach((l) => {
          const li = el("li");
          li.append(lienExterne(null, l.nom, lienSur(l.url) || "#"));
          if (l.note) li.append(el("span", null, l.note));
          liste.append(li);
        });
        sec.append(liste); an.append(sec);
      });
      annuaireCharge = true;
    } catch (e) {
      $("#annuaire").replaceChildren(el("div", "vide", "Impossible de charger la liste. Recharge la page."));
    }
  }

  // ---------------------------------------------------------------- sauvegarde
  $("#exporter").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify({ postulees: etat.postulees, masquees: etat.masquees, consultees: etat.consultees }, null, 1)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "mes-candidatures-" + new Date().toISOString().slice(0, 10) + ".json";
    document.body.append(a); a.click(); a.remove();
  });
  $("#importer").addEventListener("change", async (ev) => {
    const f = ev.target.files[0]; if (!f) return;
    try {
      const d = JSON.parse(await f.text());
      Object.assign(etat.postulees, d.postulees || {});
      Object.assign(etat.masquees, d.masquees || {});
      Object.assign(etat.consultees, d.consultees || {});
      sauver(); rafraichirEntete(); rendre();
    } catch (e) { $("#liste-suivi").prepend(el("p", "nat", "Ce fichier n'est pas une sauvegarde de Radar Emploi Dakar.")); }
    ev.target.value = "";
  });

  // ---------------------------------------------------------------- événements
  $("#onglets").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-onglet]"); if (!b) return;
    etat.onglet = b.dataset.onglet; sauver(); rendre();
    b.scrollIntoView({ inline: "nearest", block: "nearest" });
  });
  $("#tri").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-tri]"); if (!b) return;
    etat.tri = b.dataset.tri; sauver(); rendre();
  });
  $("#filtres").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-f]"); if (!b) return;
    etat.filtres[b.dataset.f] = !etat.filtres[b.dataset.f]; sauver(); rendre();
  });
  $("#liste").addEventListener("click", (e) => {
    const b = e.target.closest(".ligne-offre"); if (!b) return;
    selection = b.dataset.id;
    if (!etat.consultees[selection]) {
      // repère « Déjà vue » : l'offre a été ouverte (pas seulement affichée dans la liste)
      etat.consultees[selection] = new Date().toISOString();
      sauver();
      const o = offres.find((x) => x.id === selection);
      if (o) b.parentElement.replaceWith(ligne(o));
    }
    marquerSelection();
    rendreFiche();
    $("#fiche-corps").scrollTop = 0;
    ouvrirFiche();
  });
  $("#retour").addEventListener("click", () => fermerFiche());
  window.addEventListener("popstate", () => fermerFiche(true));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") fermerFiche(); });
  const auChangement = () => { if (grand.matches) fermerFiche(); rendre(); };
  if (grand.addEventListener) grand.addEventListener("change", auChangement); else grand.addListener(auChangement);
  let minuterie;
  $("#q").addEventListener("input", () => { clearTimeout(minuterie); minuterie = setTimeout(rendre, 150); });

  charger();
})();
