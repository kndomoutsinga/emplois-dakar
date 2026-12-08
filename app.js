/* Radar Emploi Dakar : affiche data/offres.json et garde le suivi des candidatures sur l'appareil. */
(function () {
  "use strict";

  const CLE = "radarDakar.v1";
  const NOMS = { com: "Com & marketing", design: "Design & digital", gestion: "Gestion", client: "Relation client", petits: "Petit job" };
  const STATUTS = ["Envoyée", "Relancée", "Entretien", "Refus", "Acceptée"];
  const FILTRES_DEFAUT = { cacherSenior: true, cacherPostulees: true };

  // ---------------------------------------------------------------- état local
  function lire() {
    try { return JSON.parse(localStorage.getItem(CLE)) || {}; } catch (e) { return {}; }
  }
  const etat = Object.assign({ postulees: {}, masquees: {}, vus: [], filtres: null, onglet: "com" }, lire());
  if (!etat.filtres) etat.filtres = Object.assign({}, FILTRES_DEFAUT);
  function sauver() {
    try { localStorage.setItem(CLE, JSON.stringify(etat)); } catch (e) { /* navigation privée : pas grave */ }
  }

  let offres = [];
  let derniereMaj = null;
  let nouveaux = new Set();
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  // ---------------------------------------------------------------- outils
  const norm = (s) => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const lienSur = (u) => (/^https?:\/\//i.test(u || "") ? u : null);
  const fmtDate = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" });
  const fmtDateLong = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric" });
  function jour(iso) { const d = new Date(iso + "T12:00:00"); return isNaN(d) ? null : d; }
  function ilYa(iso) {
    const d = jour(iso); if (!d) return "";
    const n = Math.round((Date.now() - d) / 864e5);
    if (n <= 0) return "aujourd'hui";
    if (n === 1) return "hier";
    if (n < 7) return "il y a " + n + " jours";
    return fmtDate.format(d);
  }
  function el(tag, cls, texte) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (texte != null) e.textContent = texte;
    return e;
  }
  function telAffiche(t) { return t.replace(/(\d{2})(\d{3})(\d{2})(\d{2})/, "$1 $2 $3 $4"); }

  // ---------------------------------------------------------------- chargement
  async function charger() {
    try {
      const r = await fetch("data/offres.json?t=" + Date.now(), { cache: "no-store" });
      const d = await r.json();
      offres = (d.offres || []).filter((o) => o && o.id && o.titre);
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
      p.textContent = "Mis à jour " + (h < 1 ? "il y a moins d'une heure" : h < 48 ? "il y a " + h + " h" : "le " + fmtDateLong.format(quand)) +
        " · " + offres.length + " offres au Sénégal";
    }
    const c = $("#compteurs");
    c.replaceChildren();
    const bloc = (n, label) => { const b = el("div", "compteur"); b.append(el("strong", null, String(n)), document.createTextNode(label)); c.append(b); };
    bloc(nouveaux.size, "nouvelles");
    bloc(Object.keys(etat.postulees).length, "postulées");
  }

  function afficherSources(sources) {
    const ul = $("#etat-sources");
    ul.replaceChildren();
    sources.forEach((s) => {
      const li = el("li", s.ok ? "" : "ko");
      const a = el("a", null, s.nom); a.href = lienSur(s.site) || "#"; a.target = "_blank"; a.rel = "noopener";
      li.append(a, document.createTextNode(s.ok ? " : " + s.nombre + " offres lues" : " : indisponible pour le moment (" + (s.erreur || "erreur") + ")"));
      ul.append(li);
    });
  }

  // ---------------------------------------------------------------- filtres
  function passe(o, onglet, q) {
    const f = etat.filtres;
    if (etat.masquees[o.id]) return false;
    if (o.commercial && !f.commercial) return false;
    if (onglet !== "tout" && !(o.domaines || []).includes(onglet)) return false;
    if (f.nouveau && !nouveaux.has(o.id)) return false;
    if (f.dakar && !o.dakar) return false;
    if (f.stage && !o.stage) return false;
    if (f.contact && !((o.emails || []).length || (o.telephones || []).length)) return false;
    if (f.petites && o.grande_orga) return false;
    if (f.cacherSenior && o.senior) return false;
    if (f.cacherNat && o.nationalite && o.nationalite.alerte) return false;
    if (f.cacherPostulees && etat.postulees[o.id]) return false;
    if (q) {
      const tout = norm([o.titre, o.entreprise, o.lieu, o.contrat, o.description].join(" "));
      if (!q.split(/\s+/).every((m) => tout.includes(m))) return false;
    }
    return true;
  }

  function compter() {
    const base = (o) => !etat.masquees[o.id] && (!o.commercial || etat.filtres.commercial);
    ["com", "design", "gestion", "client", "petits"].forEach((d) => {
      const n = offres.filter((o) => base(o) && (o.domaines || []).includes(d)).length;
      $('[data-onglet="' + d + '"] b').textContent = n || "";
    });
    $('[data-onglet="tout"] b').textContent = offres.filter(base).length || "";
    $('[data-onglet="suivi"] b').textContent = Object.keys(etat.postulees).length || "";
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

    const q = norm($("#q").value.trim());
    const liste = offres.filter((o) => passe(o, onglet, q));
    const grille = $("#grille");
    grille.replaceChildren(...liste.slice(0, 300).map(carte));
    if (!liste.length) {
      const v = el("div", "vide");
      v.textContent = offres.length
        ? "Aucune offre avec ces filtres. Essaie d'en enlever un ou de changer d'onglet."
        : "Pas encore d'offres : elles arriveront à la prochaine mise à jour automatique.";
      grille.append(v);
    }
    const nbNouv = liste.filter((o) => nouveaux.has(o.id)).length;
    $("#resume").textContent = liste.length + " offre" + (liste.length > 1 ? "s" : "") +
      (nbNouv ? " dont " + nbNouv + " nouvelle" + (nbNouv > 1 ? "s" : "") + " depuis ta dernière visite" : "");
  }

  function carte(o) {
    const c = $("#modele-carte").content.firstElementChild.cloneNode(true);
    const etiq = $(".etiquettes", c);
    const doms = (o.domaines || []).length ? o.domaines : ["autre"];
    doms.forEach((d) => etiq.append(el("span", "etiq " + d, NOMS[d] || "Autre")));
    const t = $(".quand", c); t.textContent = ilYa(o.date); t.dateTime = o.date || "";
    $(".titre", c).textContent = o.titre;
    const qui = $(".qui", c);
    if (o.entreprise) qui.append(el("strong", null, o.entreprise), document.createTextNode(" · "));
    qui.append(document.createTextNode([o.lieu, o.contrat].filter(Boolean).join(" · ")));

    const b = $(".badges", c);
    const ajout = (txt, cls) => b.append(el("span", "badge " + (cls || ""), txt));
    if (nouveaux.has(o.id)) ajout("Nouveau", "nouveau");
    if (etat.postulees[o.id]) ajout("Postulé le " + fmtDate.format(new Date(etat.postulees[o.id].date)), "fait");
    if (o.date_limite) ajout("Jusqu'au " + fmtDate.format(jour(o.date_limite)), "limite");
    if (o.stage) ajout("Stage");
    if (o.experience_ans) ajout(o.experience_ans + " ans d'exp.");
    if (o.nationalite && o.nationalite.alerte) ajout("Nationalité à vérifier", "alerte");
    else if (o.nationalite && o.nationalite.ouvert) ajout("Ouvert à toutes nationalités", "ok");
    if (o.grande_orga) ajout("Grande organisation");
    if (o.commercial) ajout("Commercial");
    ajout(o.source);

    // Comment postuler
    const corps = $(".postuler-corps", c);
    const ligne = el("div", "ligne");
    (o.emails || []).forEach((m) => {
      const a = el("a", "contact", "✉ " + m);
      a.href = "mailto:" + m + "?subject=" + encodeURIComponent("Candidature : " + o.titre);
      ligne.append(a);
    });
    (o.telephones || []).forEach((tel) => {
      const a = el("a", "contact", "☎ " + telAffiche(tel)); a.href = "tel:+221" + tel; ligne.append(a);
      if (/^7/.test(tel)) { const w = el("a", "contact", "WhatsApp"); w.href = "https://wa.me/221" + tel; w.target = "_blank"; w.rel = "noopener"; ligne.append(w); }
    });
    const lienP = lienSur(o.lien_postuler);
    if (lienP) { const a = el("a", "contact", "Site de candidature"); a.href = lienP; a.target = "_blank"; a.rel = "noopener"; ligne.append(a); }
    if (ligne.children.length) corps.append(ligne);
    if (o.nationalite && o.nationalite.alerte && o.nationalite.extrait) corps.append(el("p", "nat", "« …" + o.nationalite.extrait + "… »"));
    if (o.postuler) corps.append(el("p", null, o.postuler));
    if (o.description) corps.append(el("p", "extrait", o.description));
    if (!corps.children.length) corps.append(el("p", null, "Les détails sont sur la page de l'offre."));

    const voir = $(".voir", c); voir.href = lienSur(o.url) || "#";
    const bp = $(".postule", c);
    const fait = !!etat.postulees[o.id];
    bp.setAttribute("aria-pressed", String(fait));
    bp.textContent = fait ? "✓ Postulé" : "J'ai postulé";
    if (fait) c.classList.add("postulee");
    bp.addEventListener("click", () => {
      if (etat.postulees[o.id]) delete etat.postulees[o.id];
      else etat.postulees[o.id] = { date: new Date().toISOString(), statut: "Envoyée", titre: o.titre, entreprise: o.entreprise, url: o.url, note: "" };
      sauver(); rafraichirEntete(); rendre();
    });
    $(".masquer", c).addEventListener("click", () => { etat.masquees[o.id] = 1; sauver(); rendre(); });
    return c;
  }

  function rafraichirEntete() { if (derniereMaj) afficherMaj(derniereMaj); }

  function rendreSuivi() {
    const zone = $("#liste-suivi");
    const items = Object.entries(etat.postulees).sort((a, b) => b[1].date.localeCompare(a[1].date));
    zone.replaceChildren();
    if (!items.length) { zone.append(el("div", "vide", "Aucune candidature notée pour l'instant. Clique sur « J'ai postulé » sous une offre.")); return; }
    items.forEach(([id, p]) => {
      const box = el("article", "suivi");
      box.append(el("h3", null, p.titre || "Offre"));
      const l1 = el("div", "ligne");
      if (p.entreprise) l1.append(el("strong", null, p.entreprise));
      const d = new Date(p.date);
      l1.append(document.createTextNode("Postulé le " + fmtDateLong.format(d)));
      const jours = Math.floor((Date.now() - d) / 864e5);
      if (jours >= 7 && (p.statut === "Envoyée")) l1.append(el("span", "relance", "· à relancer"));
      box.append(l1);
      const l2 = el("div", "ligne");
      const sel = el("select"); sel.setAttribute("aria-label", "Statut"); sel.id = "statut-" + id;
      STATUTS.forEach((s) => { const op = el("option", null, s); op.value = s; if (s === p.statut) op.selected = true; sel.append(op); });
      sel.addEventListener("change", () => { p.statut = sel.value; sauver(); rendreSuivi(); });
      l2.append(sel);
      const a = el("a", null, "Voir l'offre"); a.href = lienSur(p.url) || "#"; a.target = "_blank"; a.rel = "noopener";
      l2.append(a);
      const sup = el("button", "btn-icone", "✕"); sup.setAttribute("aria-label", "Retirer de mes candidatures"); sup.title = "Retirer";
      sup.addEventListener("click", () => { delete etat.postulees[id]; sauver(); rendre(); });
      l2.append(sup);
      box.append(l2);
      zone.append(box);
    });
  }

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
          const li = el("li"); const a = el("a", null, l.nom); a.href = lienSur(l.url) || "#"; a.target = "_blank"; a.rel = "noopener";
          li.append(a); if (l.note) li.append(el("span", null, l.note)); liste.append(li);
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
    const blob = new Blob([JSON.stringify({ postulees: etat.postulees, masquees: etat.masquees }, null, 1)], { type: "application/json" });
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
      sauver(); rendre();
    } catch (e) { $("#liste-suivi").prepend(el("p", "nat", "Ce fichier n'est pas une sauvegarde valide.")); }
    ev.target.value = "";
  });

  // ---------------------------------------------------------------- événements
  $("#onglets").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-onglet]"); if (!b) return;
    etat.onglet = b.dataset.onglet; sauver(); rendre();
  });
  $("#filtres").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-f]"); if (!b) return;
    etat.filtres[b.dataset.f] = !etat.filtres[b.dataset.f]; sauver(); rendre();
  });
  let minuterie;
  $("#q").addEventListener("input", () => { clearTimeout(minuterie); minuterie = setTimeout(rendre, 150); });

  charger();
})();
