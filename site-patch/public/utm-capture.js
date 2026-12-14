/* NOCTRA — garde l'origine d'une visite (utm_*) pendant la session, pour l'attribuer à la demande de maquette.
   À inclure sur toutes les pages : <script src="/utm-capture.js" defer></script>
   Dans l'envoi du formulaire, ajouter : d.utm = window.noctraUtm(); */
(function () {
  try {
    var p = new URLSearchParams(location.search), u = {};
    ["utm_source", "utm_medium", "utm_campaign", "utm_content"].forEach(function (k) { if (p.get(k)) u[k] = p.get(k).slice(0, 80); });
    if (Object.keys(u).length) sessionStorage.setItem("noctraUtm", JSON.stringify(u));
  } catch (e) {}
  window.noctraUtm = function () { try { return JSON.parse(sessionStorage.getItem("noctraUtm") || "{}"); } catch (e) { return {}; } };
})();
