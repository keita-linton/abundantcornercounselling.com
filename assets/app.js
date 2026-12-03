(function(){
  // Per-route metadata (titles/descriptions trimmed Nov 27, 2026).
  var PAGES = {
  "home": {
    "path": "/",
    "title": "Online Therapy Canada | Abundant Corner Counselling",
    "canonical": "https://abundantcornercounselling.com/",
    "desc": "Online therapy across Canada for anxiety, depression, grief and trauma. EMDR and teen & family therapy. Free 15-min consultation."
  },
  "about": {
    "path": "/about",
    "title": "About Yeukai Tsikira, RP (Qualifying), CCC",
    "canonical": "https://abundantcornercounselling.com/about",
    "desc": "Meet Yeukai Tsikira, MA, RP (Qualifying) CRPO 18718 and CCC 11246478, founder of Abundant Corner Counselling. Virtual therapy across Canada."
  },
  "individual": {
    "path": "/individual-therapy",
    "title": "Online Individual Therapy Canada | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/individual-therapy",
    "desc": "Online individual therapy across Canada for anxiety, depression, grief and trauma. $120/50 min. Free 15-min consultation."
  },
  "teen-family": {
    "path": "/teen-and-family-therapy",
    "title": "Teen (12+) & Family Therapy Online | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/teen-and-family-therapy",
    "desc": "Virtual teen therapy for ages 12+ and family therapy across Canada. Family sessions $180/75 min. Free 15-minute consultation."
  },
  "emdr": {
    "path": "/emdr-therapy",
    "title": "EMDR Therapy in Canada | Trauma & PTSD | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/emdr-therapy",
    "desc": "EMDR therapy online across Canada for trauma and PTSD. 90-minute sessions, $260. Free 15-minute consultation."
  },
  "fees": {
    "path": "/fees-and-faq",
    "title": "Therapy Fees: $120 Individual, $260 EMDR | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/fees-and-faq",
    "desc": "Therapy costs: free 15-min consultation, individual $120/50 min, family $180/75 min, EMDR $260/90 min. $50/session promo. Receipts for benefits."
  },
  "resources": {
    "path": "/resources",
    "title": "Therapy Resources & Reflections | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/resources",
    "desc": "Reflections on survival mode, EMDR, and grief through life transitions. Virtual therapy across Canada. Crisis lines: 911 and 988."
  },
  "speaking": {
    "path": "/speaking",
    "title": "Mental Health Speaker in Canada | Yeukai Tsikira",
    "canonical": "https://abundantcornercounselling.com/speaking",
    "desc": "Book Yeukai Tsikira for mental health speaking and workshops in Canada. Past engagements across Alberta and Saskatchewan. Fees per event."
  },
  "book": {
    "path": "/book",
    "title": "Book a Free 15-Minute Consultation | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/book",
    "desc": "Book a free 15-minute consultation for online therapy across Canada. Adults, teens 12+ and families. Same-day bookings."
  },
  "edmonton": {
    "path": "/edmonton-therapy",
    "title": "Therapy in Edmonton | Online Counselling | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/edmonton-therapy",
    "desc": "Online therapy for Edmonton, Alberta — anxiety, trauma, grief and EMDR with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "saskatoon": {
    "path": "/saskatoon-therapy",
    "title": "Therapy in Saskatoon | Online Counselling | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/saskatoon-therapy",
    "desc": "Online therapy for Saskatoon, Saskatchewan — anxiety, trauma, grief and EMDR with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "prince-albert": {
    "path": "/prince-albert-therapy",
    "title": "Online Therapy in Prince Albert | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/prince-albert-therapy",
    "desc": "Online therapy for Prince Albert, Saskatchewan — anxiety, trauma, grief and EMDR with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "toronto": {
    "path": "/toronto-therapy",
    "title": "Therapy in Toronto | Online Counselling | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/toronto-therapy",
    "desc": "Online therapy for Toronto, Ontario — anxiety, trauma, grief and EMDR with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "emdr-edmonton": {
    "path": "/emdr-edmonton",
    "title": "EMDR in Edmonton | Trauma Therapy | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/emdr-edmonton",
    "desc": "EMDR therapy for Edmonton, Alberta — virtual trauma and PTSD treatment with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "emdr-saskatoon": {
    "path": "/emdr-saskatoon",
    "title": "EMDR in Saskatoon | Trauma Therapy | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/emdr-saskatoon",
    "desc": "EMDR therapy for Saskatoon, Saskatchewan — virtual trauma and PTSD treatment with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "emdr-prince-albert": {
    "path": "/emdr-prince-albert",
    "title": "EMDR in Prince Albert | Trauma Therapy | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/emdr-prince-albert",
    "desc": "EMDR therapy for Prince Albert, Saskatchewan — virtual trauma and PTSD treatment with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "emdr-toronto": {
    "path": "/emdr-toronto",
    "title": "EMDR in Toronto | Trauma Therapy | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/emdr-toronto",
    "desc": "EMDR therapy for Toronto, Ontario — virtual trauma and PTSD treatment with Yeukai Tsikira, RP (Qualifying), CCC. Free 15-minute consultation."
  },
  "fr": {
    "path": "/fr",
    "title": "Thérapie en ligne au Canada | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/fr",
    "desc": "Thérapie en français partout au Canada avec Yeukai Tsikira, psychothérapeute autorisée (qualifiante). Guérison à la racine. Consultation gratuite.",
    "lang": "fr"
  },
  "therapie-individuelle": {
    "path": "/therapie-individuelle",
    "title": "Thérapie individuelle en ligne au Canada",
    "canonical": "https://abundantcornercounselling.com/therapie-individuelle",
    "desc": "Thérapie individuelle en ligne au Canada avec Yeukai Tsikira, psychothérapeute autorisée (qualifiante). Guérison à la racine, 120 $/séance.",
    "lang": "fr"
  },
  "therapie-ados-famille": {
    "path": "/therapie-ados-famille",
    "title": "Thérapie pour ados et familles en ligne",
    "canonical": "https://abundantcornercounselling.com/therapie-ados-famille",
    "desc": "Thérapie pour adolescents de 12 ans et plus et thérapie familiale en ligne au Canada, avec Yeukai Tsikira. Guérison à la racine. Consultation gratuite.",
    "lang": "fr"
  },
  "emdr-francais": {
    "path": "/emdr-francais",
    "title": "EMDR en français en ligne au Canada",
    "canonical": "https://abundantcornercounselling.com/emdr-francais",
    "desc": "EMDR en français en ligne au Canada avec Yeukai Tsikira, psychothérapeute formée en EMDR. Approche fondée sur des données probantes. Consultation gratuite.",
    "lang": "fr"
  },
  "tarifs": {
    "path": "/tarifs",
    "title": "Tarifs de thérapie en ligne | Abundant Corner",
    "canonical": "https://abundantcornercounselling.com/tarifs",
    "desc": "Tarifs de thérapie en ligne au Canada : individuelle 120 $, familiale 180 $, EMDR 260 $. Consultation gratuite de 15 minutes. Reçus fournis.",
    "lang": "fr"
  },
  "privacy": {
    "path": "/privacy",
    "title": "Privacy Policy | Abundant Corner Counselling",
    "canonical": "https://abundantcornercounselling.com/privacy",
    "desc": "How Abundant Corner Counselling collects, uses and protects your personal information, including the contact form, JaneApp booking, and your rights."
  },
  "terms": {
    "path": "/terms",
    "title": "Terms of Use | Abundant Corner Counselling",
    "canonical": "https://abundantcornercounselling.com/terms",
    "desc": "Terms for using the Abundant Corner Counselling website and booking virtual therapy: services, fees, payment, cancellations and confidentiality."
  }
};
  var HASHMAP = {"":"home","/":"home","/about":"about","/individual-therapy":"individual","/teen-family":"teen-family","/teen-and-family-therapy":"teen-family","/emdr":"emdr","/emdr-therapy":"emdr","/fees":"fees","/fees-and-faq":"fees","/resources":"resources","/speaking":"speaking","/book":"book","/edmonton-therapy":"edmonton","/edmonton":"edmonton","/saskatoon-therapy":"saskatoon","/saskatoon":"saskatoon","/prince-albert-therapy":"prince-albert","/prince-albert":"prince-albert","/toronto-therapy":"toronto","/toronto":"toronto","/emdr-edmonton":"emdr-edmonton","/emdr-saskatoon":"emdr-saskatoon","/emdr-prince-albert":"emdr-prince-albert","/emdr-toronto":"emdr-toronto","/fr":"fr","/therapie-individuelle":"therapie-individuelle","/therapie-ados-famille":"therapie-ados-famille","/emdr-francais":"emdr-francais","/tarifs":"tarifs","/privacy":"privacy","/terms":"terms"};
  var PATH_TO_KEY = {};
  Object.keys(PAGES).forEach(function(k){ PATH_TO_KEY[PAGES[k].path] = k; });
  var sections = Array.prototype.slice.call(document.querySelectorAll("[data-page]"));
  var singlePage = sections.length === 1;
  var titleEl = document.getElementById("pageTitle");
  var descEl = document.getElementById("metaDesc");
  var canonEl = document.getElementById("canonicalLink");
  var ogT = document.getElementById("ogTitle"), ogD = document.getElementById("ogDesc"), ogU = document.getElementById("ogUrl");
  var twT = document.getElementById("twTitle"), twD = document.getElementById("twDesc");
  var links = Array.prototype.slice.call(document.querySelectorAll("[data-route]"));
  var menuBtn = document.getElementById("menuBtn");
  var siteLinks = document.getElementById("siteLinks");
  var servicesDropdown = document.getElementById("servicesDropdown");
  var servicesBtn = document.getElementById("servicesBtn");
  var SERVICE_ROUTES = { "individual": true, "teen-family": true, "emdr": true };
  function setServicesOpen(open){
    if (!servicesDropdown || !servicesBtn) return;
    servicesDropdown.classList.toggle("open", !!open);
    servicesBtn.setAttribute("aria-expanded", open ? "true" : "false");
  }
  function closeServices(){ setServicesOpen(false); }
  if (servicesBtn && servicesDropdown){
    servicesBtn.addEventListener("click", function(e){
      e.stopPropagation();
      setServicesOpen(!servicesDropdown.classList.contains("open"));
    });
    servicesDropdown.addEventListener("mouseenter", function(){
      if (window.innerWidth > 900) setServicesOpen(true);
    });
    servicesDropdown.addEventListener("mouseleave", function(){
      if (window.innerWidth > 900) setServicesOpen(false);
    });
    document.addEventListener("click", function(e){
      if (!servicesDropdown.contains(e.target)) closeServices();
    });
    document.addEventListener("keydown", function(e){
      if (e.key === "Escape" && servicesDropdown.classList.contains("open")){
        closeServices();
        servicesBtn.focus();
      }
    });
  }
  if (menuBtn) menuBtn.addEventListener("click", function(){
    var open = siteLinks.classList.toggle("open");
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) closeServices();
  });
  function setMeta(key){
    var meta = PAGES[key];
    if (!meta) return;
    document.title = meta.title; if (titleEl) titleEl.textContent = meta.title;
    if (descEl) descEl.setAttribute("content", meta.desc);
    if (canonEl) canonEl.setAttribute("href", meta.canonical);
    if (ogT) ogT.setAttribute("content", meta.title);
    if (ogD) ogD.setAttribute("content", meta.desc);
    if (ogU) ogU.setAttribute("content", meta.canonical);
    if (twT) twT.setAttribute("content", meta.title);
    if (twD) twD.setAttribute("content", meta.desc);
    document.documentElement.lang = meta.lang || "en";
    links.forEach(function(a){ if (a.getAttribute("data-route") === key) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current"); });
    if (servicesBtn){
      if (SERVICE_ROUTES[key]){ servicesBtn.classList.add("has-active"); servicesBtn.setAttribute("aria-current","page"); }
      else { servicesBtn.classList.remove("has-active"); servicesBtn.removeAttribute("aria-current"); }
    }
  }
  function firePageView(path){
    if (typeof gtag === "function") { gtag("event", "page_view", {page_title: document.title, page_path: path}); }
  }
  function showSection(key){
    sections.forEach(function(s){ s.classList.toggle("active", s.getAttribute("data-page") === key); });
  }
  function routeFromHash(){
    var h = (location.hash || "#/").replace(/^#/, "");
    if (h.charAt(0) !== "/") h = "/" + h;
    return HASHMAP[h] || "home";
  }
  // --- initial load ---
  var currentKey;
  if (singlePage){
    // Prerendered sub-page: the server already shows the right section. Do not hide it.
    currentKey = sections[0].getAttribute("data-page");
    setMeta(currentKey);
    firePageView(location.pathname);
    // A hash deep-link to another SPA route navigates to its clean URL.
    window.addEventListener("hashchange", function(){
      var k = routeFromHash();
      if (k !== currentKey && PAGES[k]) { window.location.assign(PAGES[k].path); }
    });
  } else {
    // Root SPA (all 24 sections present): hash routing as before.
    currentKey = routeFromHash();
    showSection(currentKey);
    setMeta(currentKey);
    firePageView(location.pathname + location.hash);
    window.addEventListener("hashchange", function(){
      currentKey = routeFromHash();
      showSection(currentKey);
      setMeta(currentKey);
      closeServices();
      if (siteLinks) siteLinks.classList.remove("open");
      if (menuBtn) menuBtn.setAttribute("aria-expanded","false");
      window.scrollTo(0,0);
      firePageView(location.pathname + location.hash);
    });
    window.addEventListener("popstate", function(){
      var k = PATH_TO_KEY[location.pathname] || routeFromHash();
      if (k && document.querySelector('[data-page="' + k + '"]')){
        currentKey = k;
        showSection(k);
        setMeta(k);
        window.scrollTo(0,0);
        firePageView(location.pathname);
      } else if (k && PAGES[k]) {
        window.location.assign(PAGES[k].path);
      }
    });
    // Intercept in-SPA nav clicks: swap if the section exists here, else navigate normally.
    document.addEventListener("click", function(e){
      var a = e.target.closest ? e.target.closest("a[data-nav]") : null;
      if (!a) return;
      var href = a.getAttribute("href") || "";
      if (href.charAt(0) !== "/") return;
      var k = PATH_TO_KEY[href];
      if (!k || !document.querySelector('[data-page="' + k + '"]')) return; // let the browser navigate
      e.preventDefault();
      if (k === currentKey) { window.scrollTo(0,0); return; }
      currentKey = k;
      showSection(k);
      setMeta(k);
      closeServices();
      if (siteLinks) siteLinks.classList.remove("open");
      if (menuBtn) menuBtn.setAttribute("aria-expanded","false");
      try { history.pushState(null, "", PAGES[k].path); } catch(err){}
      window.scrollTo(0,0);
      firePageView(PAGES[k].path);
    });
  }
  document.addEventListener("click", function(e){
    var t = e.target.closest ? e.target.closest("[data-scroll]") : null;
    if (!t) return;
    var id = t.getAttribute("data-scroll");
    window.setTimeout(function(){
      var el = document.getElementById(id);
      if (el) el.scrollIntoView({ behavior:"smooth", block:"start" });
    }, 60);
  });
  // French-language banner (was a separate inline script; links now use clean URLs).
  try {
    if (!localStorage.getItem("acc-lang")){
      var lang = (navigator.language || navigator.userLanguage || "en").toLowerCase();
      if (lang.indexOf("fr") === 0){
        var p = location.pathname.toLowerCase();
        var onFr = p === "/fr" || p.indexOf("therapie") !== -1 || p.indexOf("emdr-francais") !== -1 || p.indexOf("tarifs") !== -1;
        if (!onFr){
          var bar = document.createElement("div");
          bar.setAttribute("role", "dialog");
          bar.setAttribute("aria-label", "Version française disponible");
          bar.style.cssText = "position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;background:#1f2a33;color:#fff;border-radius:12px;padding:14px 16px;display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;font-family:inherit;box-shadow:0 8px 30px rgba(0,0,0,.25)";
          bar.innerHTML = '<span>Ce site est aussi disponible en français. Yeukai offre ses services en français et en anglais.</span><span style="display:flex;gap:8px"><a href="/fr" id="acc-fr-go" style="background:#e8b64c;color:#1f2a33;font-weight:700;border-radius:8px;padding:9px 14px;text-decoration:none">Voir en français</a><button id="acc-fr-stay" type="button" style="background:transparent;color:#fff;border:1px solid rgba(255,255,255,.5);border-radius:8px;padding:9px 14px;cursor:pointer">Rester en anglais</button></span>';
          document.body.appendChild(bar);
          document.getElementById("acc-fr-go").addEventListener("click", function(){ try { localStorage.setItem("acc-lang", "fr"); } catch(e){} });
          document.getElementById("acc-fr-stay").addEventListener("click", function(){ try { localStorage.setItem("acc-lang", "en"); } catch(e){} bar.remove(); });
        }
      }
    }
  } catch(e) {}
})();

/* --- Abundant Corner live-traffic beacon (Nov 28, 2026) ---
   Reports an anonymous pageview + a heartbeat every 30 s while the tab is
   open, so the traffic dashboard can show who is on the site right now.
   No cookies, no personal data, no IP stored. Endpoint: abundant-traffic. */
(function(){
  var EP = "https://abundant-traffic.fly.dev/hit";
  var KEY = "258kL7yo5KeaBz4N5RHLxwcxFvlaNCY3";
  function utm(name){
    try {
      var m = new RegExp("[?&]" + name + "=([^&#]*)").exec(location.search);
      return m ? decodeURIComponent(m[1].replace(/\+/g, " ")) : "";
    } catch(e){ return ""; }
  }
  function payload(kind){
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch(e){}
    return JSON.stringify({
      key: KEY,
      kind: kind || "visit",
      page: location.pathname,
      referrer: document.referrer || "",
      ua: navigator.userAgent || "",
      screen: (screen.width || 0) + "x" + (screen.height || 0),
      tz: tz,
      webdriver: (function(){ try { return navigator.webdriver ? "1" : ""; } catch(e){ return ""; } })(),
      utm_source: utm("utm_source"),
      utm_medium: utm("utm_medium"),
      utm_campaign: utm("utm_campaign")
    });
  }
  function send(kind){
    var body = payload(kind);
    try {
      if (navigator.sendBeacon) { navigator.sendBeacon(EP, body); return; }
    } catch(e){}
    try {
      fetch(EP, {method:"POST", headers:{"Content-Type":"application/json"}, body: body, keepalive:true}).catch(function(){});
    } catch(e){}
  }
  send();
  setInterval(function(){ if (!document.hidden) send(); }, 30000);
  document.addEventListener("visibilitychange", function(){ if (!document.hidden) send(); });
  /* Book clicks: the booking itself happens in JaneApp (external), so the
     closest the site can measure is the click that sends someone there.
     Any link to /book or to JaneApp counts as one booking click. */
  document.addEventListener("click", function(e){
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!a) return;
    var href = (a.getAttribute("href") || "").toLowerCase();
    if (href.indexOf("/book") !== -1 || href.indexOf("janeapp") !== -1) send("book");
  });
})();

/* --- Live chat with Yeukai (Dec 2, 2026) ---
   Real two-way chat on the existing collector (FastAPI on Fly).
   Polling only — no WebSockets. The visitor's id is a random UUID kept
   in localStorage; no account, no IP stored server-side.
   - If Yeukai's dashboard is open, she is online: live thread.
   - If not, the panel says she is away and offers a leave-a-message
     form (name + email + message) so she can reply by email later.
   The panel always states she replies within one business day, and it
   asks only for name/email/message — no health details.
   Injected here so it appears on every page, since every page loads
   this file. REPLACES the earlier message-form widget. */
(function(){
  if (document.getElementById("acChatBtn")) return;
  var EP = "https://abundant-traffic.fly.dev";
  var KEY = "258kL7yo5KeaBz4N5RHLxwcxFvlaNCY3";
  var visitorId = null;
  try {
    visitorId = localStorage.getItem("ac_visitor_id");
    if (!visitorId) {
      visitorId = (crypto.randomUUID ? crypto.randomUUID() : "v-" + Date.now() + "-" + Math.random().toString(36).slice(2, 10));
      localStorage.setItem("ac_visitor_id", visitorId);
    }
  } catch (e) {
    visitorId = "v-" + Date.now() + "-" + Math.random().toString(36).slice(2, 10);
  }
  var lastTs = 0;
  var pollTimer = null;
  var online = false;
  var awayMode = false;

  var CSS = "#acChatBtn{position:fixed;right:18px;bottom:18px;z-index:60;background:var(--honey-deep,#a96a0b);color:#fff;border:none;border-radius:999px;padding:12px 20px;font:800 1rem 'Nunito Sans',system-ui,sans-serif;cursor:pointer;box-shadow:0 4px 16px rgba(0,0,0,.25)}"
    + "#acChatPanel{position:fixed;right:18px;bottom:76px;z-index:60;width:350px;max-width:calc(100vw - 36px);background:var(--surface,#fffdf7);color:var(--ink,#2e2115);border:1px solid var(--line,#e3d9c6);border-radius:16px;box-shadow:0 8px 32px rgba(0,0,0,.25);display:none;overflow:hidden;font-family:'Nunito Sans',system-ui,sans-serif}"
    + "#acChatPanel.open{display:block}"
    + ".acChatHead{display:flex;justify-content:space-between;align-items:center;background:var(--honey-deep,#a96a0b);color:#fff;padding:12px 14px;font-weight:800}"
    + ".acChatHead button{background:none;border:none;color:#fff;font-size:1.2rem;cursor:pointer;line-height:1;padding:2px 6px}"
    + ".acChatBody{padding:14px}"
    + ".acChatBody p{margin:0 0 10px;font-size:.92rem;line-height:1.5}"
    + ".acChatStatusLine{font-size:.85rem;font-weight:700;margin-bottom:10px}"
    + ".acChatStatusLine .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}"
    + ".acChatStatusLine.on .dot{background:#4c8a3f}"
    + ".acChatStatusLine.off .dot{background:#b2603c}"
    + ".acChatMsgs{max-height:260px;overflow-y:auto;margin:0 0 10px}"
    + ".acChatMsg{max-width:88%;padding:8px 11px;border-radius:12px;margin:0 0 7px;font-size:.93rem;line-height:1.45;white-space:pre-wrap;word-wrap:break-word}"
    + ".acChatMsg.visitor{background:var(--surface-2,#f6efe1);border:1px solid var(--line,#e3d9c6)}"
    + ".acChatMsg.yeukai{background:var(--sage-soft,#e6ead9);margin-left:auto}"
    + ".acChatMsg.auto{background:#fbf7ec;border:1px dashed var(--line,#e3d9c6)}"
    + ".acChatMsg .cwhen{display:block;font-size:11px;color:var(--muted,#7a6750);margin-top:3px}"
    + ".acChatBody label{display:block;font-size:.85rem;font-weight:700;margin:8px 0 3px}"
    + ".acChatBody input,.acChatBody textarea{width:100%;box-sizing:border-box;padding:9px 10px;border:1px solid var(--line,#e3d9c6);border-radius:8px;font:inherit;font-size:.95rem;background:var(--bg,#faf3e3);color:var(--ink,#2e2115)}"
    + ".acChatBody textarea{min-height:70px;resize:vertical}"
    + ".acChatSend{width:100%;margin-top:12px;background:var(--honey-deep,#a96a0b);color:#fff;border:none;border-radius:999px;padding:11px;font:800 1rem inherit;cursor:pointer}"
    + ".acChatSend:disabled{opacity:.6;cursor:default}"
    + ".acChatNote{font-size:.8rem;color:var(--muted,#7a6750)}"
    + ".acChatInfo{font-size:.92rem;font-weight:700;margin-top:10px}";
  var st = document.createElement("style");
  st.textContent = CSS;
  document.head.appendChild(st);

  var btn = document.createElement("button");
  btn.id = "acChatBtn";
  btn.type = "button";
  btn.setAttribute("aria-expanded", "false");
  btn.setAttribute("aria-controls", "acChatPanel");
  btn.textContent = "Chat with Yeukai";
  document.body.appendChild(btn);

  var panel = document.createElement("div");
  panel.id = "acChatPanel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "Chat with Yeukai");
  panel.innerHTML = '<div class="acChatHead"><span>Chat with Yeukai</span><button type="button" id="acChatClose" aria-label="Close">\u00d7</button></div>'
    + '<div class="acChatBody">'
    + '<div class="acChatStatusLine off" id="acChatStatus"><span class="dot"></span><span id="acChatStatusText">Checking\u2026</span></div>'
    + '<div class="acChatMsgs" id="acChatMsgs"></div>'
    + '<form id="acChatForm" novalidate>'
    + '<div id="acChatAwayFields" style="display:none">'
    + '<label for="acChatName">Your name</label><input id="acChatName" name="name" type="text" autocomplete="name" />'
    + '<label for="acChatEmail">Your email</label><input id="acChatEmail" name="email" type="email" autocomplete="email" />'
    + '</div>'
    + '<label for="acChatMsg">Your message</label><textarea id="acChatMsg" name="message" required></textarea>'
    + '<p class="acChatNote">Please don\u2019t share sensitive health details here. Save those for your consultation.</p>'
    + '<button class="acChatSend" type="submit" id="acChatSendBtn">Send message</button>'
    + '<p class="acChatInfo" id="acChatInfo" role="status"></p>'
    + '</form></div>';
  document.body.appendChild(panel);

  function fmtTime(ts) {
    try { return new Date(ts * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }); } catch (e) { return ""; }
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]; });
  }
  function renderMsgs(msgs) {
    var box = document.getElementById("acChatMsgs");
    if (!box) return;
    box.innerHTML = msgs.map(function (m) {
      return "<div class='acChatMsg " + (m.from === "yeukai" ? "yeukai" : m.from === "auto" ? "auto" : "visitor") + "'>" + esc(m.text)
        + "<span class='cwhen'>" + (m.from === "yeukai" ? "Yeukai" : m.from === "auto" ? "Automatic reply" : "You") + " · " + fmtTime(m.ts) + "</span></div>";
    }).join("");
    box.scrollTop = box.scrollHeight;
  }
  function setStatus(isOnline) {
    online = isOnline;
    awayMode = !isOnline;
    var line = document.getElementById("acChatStatus");
    var txt = document.getElementById("acChatStatusText");
    var away = document.getElementById("acChatAwayFields");
    var sendBtn = document.getElementById("acChatSendBtn");
    if (!line) return;
    line.classList.toggle("on", isOnline);
    line.classList.toggle("off", !isOnline);
    if (isOnline) {
      txt.textContent = "Yeukai is online and ready to chat.";
      away.style.display = "none";
      sendBtn.textContent = "Send message";
    } else {
      txt.textContent = "Yeukai is away right now. Leave a message and she will reply by email within one business day.";
      away.style.display = "";
      sendBtn.textContent = "Leave a message";
    }
  }
  function poll() {
    fetch(EP + "/chat/poll?key=" + encodeURIComponent(KEY) + "&visitor_id=" + encodeURIComponent(visitorId) + "&after=" + lastTs)
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j.ok) return;
        setStatus(!!j.online);
        (j.messages || []).forEach(function (m) {
          if (m.ts > lastTs) lastTs = m.ts;
        });
        if ((j.messages || []).length) {
          var box = document.getElementById("acChatMsgs");
          if (box && box.querySelectorAll(".acChatMsg").length === 0) { pollFull(); return; }
          (j.messages || []).forEach(function (m) {
            var d = document.createElement("div");
            d.className = "acChatMsg " + (m.from === "yeukai" ? "yeukai" : m.from === "auto" ? "auto" : "visitor");
            d.innerHTML = esc(m.text) + "<span class='cwhen'>" + (m.from === "yeukai" ? "Yeukai" : m.from === "auto" ? "Automatic reply" : "You") + " · " + fmtTime(m.ts) + "</span>";
            box.appendChild(d);
          });
          if (box) box.scrollTop = box.scrollHeight;
        }
      }).catch(function () {});
  }
  function pollFull() {
    fetch(EP + "/chat/poll?key=" + encodeURIComponent(KEY) + "&visitor_id=" + encodeURIComponent(visitorId) + "&after=0")
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j.ok) return;
        setStatus(!!j.online);
        renderMsgs(j.messages || []);
        (j.messages || []).forEach(function (m) { if (m.ts > lastTs) lastTs = m.ts; });
      }).catch(function () {});
  }
  function setOpen(open) {
    panel.classList.toggle("open", open);
    btn.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      pollFull();
      if (pollTimer) clearInterval(pollTimer);
      pollTimer = setInterval(poll, 3000);
      var ta = document.getElementById("acChatMsg");
      if (ta) ta.focus();
    } else if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }
  btn.addEventListener("click", function () { setOpen(!panel.classList.contains("open")); });
  document.getElementById("acChatClose").addEventListener("click", function () { setOpen(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") setOpen(false); });

  document.getElementById("acChatForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var info = document.getElementById("acChatInfo");
    var msgEl = document.getElementById("acChatMsg");
    var text = msgEl.value.trim();
    if (!text) { info.textContent = "Please write a message first."; return; }
    var payload = { key: KEY, visitor_id: visitorId, text: text };
    if (awayMode) {
      var nm = document.getElementById("acChatName").value.trim();
      var em = document.getElementById("acChatEmail").value.trim();
      if (!nm || !em || em.indexOf("@") === -1) { info.textContent = "Please add your name and a valid email so Yeukai can reply."; return; }
      payload.name = nm;
      payload.email = em;
    }
    var sendBtn = document.getElementById("acChatSendBtn");
    sendBtn.disabled = true;
    info.textContent = "Sending\u2026";
    fetch(EP + "/chat/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    }).then(function (r) { return r.json(); }).then(function (j) {
      sendBtn.disabled = false;
      if (!j.ok) { info.textContent = "That didn\u2019t send. Please email info@abundantcornercounselling.com instead."; return; }
      msgEl.value = "";
      info.textContent = awayMode
        ? "Thanks. Your message is with Yeukai. She will reply by email within one business day."
        : "Sent. Yeukai will reply here shortly.";
      pollFull();
    }).catch(function () {
      sendBtn.disabled = false;
      info.textContent = "That didn\u2019t send. Please email info@abundantcornercounselling.com instead.";
    });
  });
})();
