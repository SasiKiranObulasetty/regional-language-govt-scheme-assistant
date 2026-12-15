(() => {
  "use strict";

  const state = {
    language: "bilingual",
    schemes: [],
    lastCitations: [],
  };

  const UI_STRINGS = {
    en: {
      title: "PrajaSahaya — Govt Welfare Scheme Assistant",
      subtitle: "Verified English & Telugu policy RAG with strict zero-hallucination citations & eligibility checks",
      tabQa: "RAG Q&A Assistant",
      tabElig: "Eligibility Wizard",
      tabSchemes: "Verified Schemes (10)",
      qaHeading: "Ask About Welfare Schemes (English, Telugu, or Romanized Telugu)",
      qaDesc: "Answers are strictly synthesized from verified scheme sections. Out-of-scope questions trigger safe abstention.",
      askBtn: "Ask Assistant",
      eligHeading: "Interactive Eligibility Wizard",
      eligBtn: "Check Eligibility",
      schemesHeading: "Verified Offline Policy Corpus",
    },
    te: {
      title: "ప్రజాసహాయ — ప్రభుత్వ సంక్షేమ పథకాల సహాయకుడు",
      subtitle: "ధృవీకరించబడిన తెలుగు మరియు ఇంగ్లీష్ పథకాల RAG సమాధానాలు మరియు అర్హత తనిఖీ",
      tabQa: "ప్రశ్నలు & సమాధానాలు (RAG)",
      tabElig: "అర్హత తనిఖీ (Wizard)",
      tabSchemes: "ధృవీకరించబడిన పథకాలు (10)",
      qaHeading: "సంక్షేమ పథకాల గురించి అడగండి (తెలుగు, English లేదా Transliteration)",
      qaDesc: "సమాధానాలు ధృవీకరించబడిన అధికారిక పత్రాల ఆధారంగా మాత్రమే వస్తాయి.",
      askBtn: "సమాధానం పొందండి",
      eligHeading: "అర్హత తనిఖీ విజార్డ్",
      eligBtn: "అర్హత తనిఖీ చేయండి",
      schemesHeading: "ధృవీకరించబడిన 10 ప్రభుత్వ పథకాలు",
    },
    bilingual: {
      title: "PrajaSahaya — Govt Welfare Scheme Assistant (ప్రజాసహాయ)",
      subtitle: "Verified English & Telugu (తెలుగు) policy RAG with strict zero-hallucination citations & eligibility checks",
      tabQa: "RAG Q&A Assistant / ప్రశ్నలు",
      tabElig: "Eligibility Wizard / అర్హత తనిఖీ",
      tabSchemes: "Verified Schemes (10) / పథకాలు",
      qaHeading: "Ask About Welfare Schemes (English, తెలుగు, or Romanized Telugu)",
      qaDesc: "Answers are strictly synthesized from verified scheme sections. Out-of-scope questions trigger safe abstention.",
      askBtn: "Ask Assistant",
      eligBtn: "Check Eligibility",
      eligHeading: "Interactive Eligibility Wizard / అర్హత తనిఖీ",
      schemesHeading: "Verified Offline Policy Corpus / పథకాల నిధి",
    },
  };

  const PERSONAS = {
    farmer: { age: 42, income: 160000, occupation: "farmer", state: "Andhra Pradesh", gender: "male", land: 2.5 },
    student: { age: 20, income: 180000, occupation: "student", state: "Andhra Pradesh", gender: "female", land: 0.5 },
    senior: { age: 66, income: 95000, occupation: "senior_citizen", state: "Telangana", gender: "female", land: 0.0 },
    msme: { age: 31, income: 420000, occupation: "entrepreneur", state: "Telangana", gender: "male", land: 0.0 },
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function showToast(message) {
    const toast = $("#toast");
    toast.textContent = message;
    toast.classList.remove("hidden");
    setTimeout(() => toast.classList.add("hidden"), 2800);
  }

  function applyLanguageUI() {
    const t = UI_STRINGS[state.language] || UI_STRINGS.bilingual;
    $("#app-title").textContent = t.title;
    $("#app-subtitle").textContent = t.subtitle;
    $("#tab-btn-qa").textContent = t.tabQa;
    $("#tab-btn-eligibility").textContent = t.tabElig;
    $("#tab-btn-schemes").textContent = t.tabSchemes;
    $("#qa-heading").textContent = t.qaHeading;
    $("#qa-desc").textContent = t.qaDesc;
    $("#ask-submit").textContent = t.askBtn;
    $("#elig-heading").textContent = t.eligHeading;
    $("#elig-submit").textContent = t.eligBtn;
    $("#schemes-heading").textContent = t.schemesHeading;
  }

  async function apiFetch(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    if (!resp.ok) {
      let detail = `HTTP ${resp.status}`;
      try {
        const err = await resp.json();
        detail = err.detail || detail;
      } catch (_) {}
      throw new Error(detail);
    }
    return resp.json();
  }

  async function loadHealth() {
    try {
      const data = await apiFetch("/api/health");
      $("#health-pill").textContent = `${data.schemes_loaded} Verified Schemes • Corpus v${data.corpus_version}`;
    } catch (err) {
      $("#health-pill").textContent = "Backend unavailable";
    }
  }

  async function loadSchemes() {
    const q = $("#scheme-search").value.trim();
    const category = $("#scheme-category").value;
    const params = new URLSearchParams();
    if (category && category !== "all") params.set("category", category);
    if (q) params.set("q", q);

    const data = await apiFetch(`/api/schemes?${params.toString()}`);
    if (!q && category === "all") {
      state.schemes = data.schemes;
      populateSchemeSelect(data.schemes);
    }
    renderSchemesGrid(data.schemes);
  }

  function populateSchemeSelect(schemes) {
    const sel = $("#elig-scheme");
    sel.innerHTML = '<option value="">Check All 10 Verified Schemes</option>';
    schemes.forEach((s) => {
      const opt = document.createElement("option");
      opt.value = s.scheme_id;
      opt.textContent = `${s.name_en} (${s.jurisdiction})`;
      sel.appendChild(opt);
    });
  }

  function renderSchemesGrid(schemes) {
    const grid = $("#schemes-grid");
    grid.innerHTML = "";
    if (!schemes.length) {
      grid.innerHTML = '<p class="muted">No schemes matched your search filter.</p>';
      return;
    }

    schemes.forEach((s) => {
      const card = document.createElement("article");
      card.className = "scheme-card";
      card.innerHTML = `
        <div>
          <span class="badge badge-info">${escapeHtml(s.category.replace("_", " ").toUpperCase())} • ${escapeHtml(s.jurisdiction)}</span>
          <h3>${escapeHtml(s.name_en)}</h3>
          <div class="scheme-te-name">${escapeHtml(s.name_te)}</div>
          <p class="muted">${escapeHtml(state.language === "te" ? s.summary_te : s.summary_en)}</p>
        </div>
        <div class="scheme-card-footer">
          <span class="muted">Helpline: ${escapeHtml(s.helpline)}</span>
          <button type="button" class="btn-secondary view-scheme-btn" data-id="${escapeHtml(s.scheme_id)}">
            View Sections (${s.sections.length})
          </button>
        </div>
      `;
      grid.appendChild(card);
    });

    $$(".view-scheme-btn").forEach((btn) => {
      btn.addEventListener("click", () => openSchemeModal(btn.dataset.id));
    });
  }

  async function openSchemeModal(schemeId) {
    try {
      const s = await apiFetch(`/api/schemes/${encodeURIComponent(schemeId)}`);
      $("#modal-tag").textContent = `${s.category.toUpperCase()} • ${s.jurisdiction}`;
      $("#modal-title").textContent = `${s.name_en} / ${s.name_te}`;
      const sectionsHtml = s.sections
        .map(
          (sec) => `
          <div class="section-box">
            <strong>[${escapeHtml(sec.section_id)}] ${escapeHtml(sec.section_title_en)}</strong>
            <div class="muted" style="margin-bottom:6px">${escapeHtml(sec.section_title_te)}</div>
            <p style="margin:6px 0">${escapeHtml(sec.content_en)}</p>
            <p style="margin:6px 0; color:#1e3a8a">${escapeHtml(sec.content_te)}</p>
          </div>
        `
        )
        .join("");

      $("#modal-body").innerHTML = `
        <p><strong>Benefits:</strong> ${escapeHtml(s.benefits_en)}</p>
        <p><strong>ప్రయోజనాలు:</strong> ${escapeHtml(s.benefits_te)}</p>
        <p><strong>Official Portal:</strong> ${escapeHtml(s.official_portal)} | <strong>Helpline:</strong> ${escapeHtml(s.helpline)}</p>
        <hr style="border:none;border-top:1px solid var(--border);margin:14px 0" />
        ${sectionsHtml}
      `;
      $("#citation-modal").classList.remove("hidden");
    } catch (err) {
      showToast(`Failed to load scheme details: ${err.message}`);
    }
  }

  function openCitationModal(citation) {
    $("#modal-tag").textContent = `Citation ${citation.section_id} • Score ${(citation.score * 100).toFixed(0)}%`;
    $("#modal-title").textContent = `${citation.scheme_name_en}`;
    $("#modal-body").innerHTML = `
      <div class="scheme-te-name">${escapeHtml(citation.scheme_name_te)}</div>
      <div class="section-box">
        <strong>${escapeHtml(citation.section_title_en)}</strong>
        <div class="muted" style="margin-bottom:8px">${escapeHtml(citation.section_title_te)}</div>
        <p>${escapeHtml(citation.quote_en)}</p>
        <p style="color:#1e3a8a">${escapeHtml(citation.quote_te)}</p>
      </div>
      <p><strong>Official Portal:</strong> ${escapeHtml(citation.official_portal)}</p>
      <p><strong>Helpline:</strong> ${escapeHtml(citation.helpline)}</p>
    `;
    $("#citation-modal").classList.remove("hidden");
  }

  async function submitQuestion(queryText) {
    const chat = $("#chat-messages");
    const userMsg = document.createElement("div");
    userMsg.className = "msg msg-user";
    userMsg.textContent = queryText;
    chat.appendChild(userMsg);
    chat.scrollTop = chat.scrollHeight;

    $("#ask-submit").disabled = true;
    try {
      const res = await apiFetch("/api/ask", {
        method: "POST",
        body: JSON.stringify({
          query: queryText,
          language: state.language,
          top_k: 3,
        }),
      });

      const botMsg = document.createElement("div");
      botMsg.className = `msg msg-bot ${res.abstained ? "abstained" : ""}`;

      const langBadge = `<span class="badge badge-info">Detected: ${escapeHtml(res.detected_language)}</span>`;
      const confBadge = `<span class="badge ${res.abstained ? "badge-danger" : "badge-success"}">${
        res.abstained ? "Abstained (Out-of-Scope)" : "Grounded"
      } • Confidence ${(res.confidence * 100).toFixed(0)}%</span>`;

      let answerHtml = "";
      if (state.language === "te") {
        answerHtml = `<div class="answer-block">${escapeHtml(res.answer_te)}</div>`;
      } else if (state.language === "en") {
        answerHtml = `<div class="answer-block">${escapeHtml(res.answer_en)}</div>`;
      } else {
        answerHtml = `
          <div class="answer-block">${escapeHtml(res.answer_en)}</div>
          <div class="answer-block answer-te">${escapeHtml(res.answer_te)}</div>
        `;
      }

      const citationsWrap = document.createElement("div");
      citationsWrap.className = "citations-row";
      res.citations.forEach((cit) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "citation-btn";
        btn.textContent = `[${cit.section_id}] ${cit.scheme_name_en} (${(cit.score * 100).toFixed(0)}%)`;
        btn.addEventListener("click", () => openCitationModal(cit));
        citationsWrap.appendChild(btn);
      });

      botMsg.innerHTML = `
        <div class="msg-meta">${langBadge}${confBadge}</div>
        ${answerHtml}
      `;
      if (res.citations.length) {
        botMsg.appendChild(citationsWrap);
      }

      const fbBar = document.createElement("div");
      fbBar.className = "feedback-bar";
      fbBar.innerHTML = `
        <span>Was this answer helpful?</span>
        <button type="button" class="fb-btn" data-helpful="true">Yes (5★)</button>
        <button type="button" class="fb-btn" data-helpful="false">No (2★)</button>
      `;
      fbBar.querySelectorAll(".fb-btn").forEach((fbBtn) => {
        fbBtn.addEventListener("click", async () => {
          const helpful = fbBtn.dataset.helpful === "true";
          try {
            await apiFetch("/api/feedback", {
              method: "POST",
              body: JSON.stringify({
                query: queryText,
                scheme_id: res.matched_scheme_ids[0] || null,
                rating: helpful ? 5 : 2,
                helpful,
                language: state.language === "te" ? "te" : "en",
              }),
            });
            fbBar.innerHTML = "<span>Thank you! Feedback saved to SQLite.</span>";
            showToast("Feedback recorded");
          } catch (err) {
            showToast(`Feedback error: ${err.message}`);
          }
        });
      });

      botMsg.appendChild(fbBar);
      chat.appendChild(botMsg);
      chat.scrollTop = chat.scrollHeight;
    } catch (err) {
      showToast(`Query error: ${err.message}`);
    } finally {
      $("#ask-submit").disabled = false;
    }
  }

  async function runEligibilityCheck(event) {
    if (event) event.preventDefault();
    const payload = {
      age: Number($("#elig-age").value),
      annual_income_inr: Number($("#elig-income").value),
      occupation: $("#elig-occupation").value,
      state: $("#elig-state").value,
      gender: $("#elig-gender").value,
      landholding_acres: Number($("#elig-land").value),
      scheme_id: $("#elig-scheme").value || null,
      language: state.language,
    };

    $("#elig-submit").disabled = true;
    try {
      const res = await apiFetch("/api/check-eligibility", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      renderEligibilityResults(res);
    } catch (err) {
      showToast(`Eligibility check failed: ${err.message}`);
    } finally {
      $("#elig-submit").disabled = false;
    }
  }

  function renderEligibilityResults(data) {
    const badge = $("#elig-summary-badge");
    badge.className = `badge ${data.eligible_count > 0 ? "badge-success" : "badge-danger"}`;
    badge.textContent = `Eligible for ${data.eligible_count} of ${data.evaluated_count} schemes`;

    const container = $("#elig-results");
    container.innerHTML = "";

    data.results.forEach((r) => {
      const card = document.createElement("div");
      card.className = `elig-card ${r.eligible ? "is-eligible" : "is-ineligible"}`;

      const unmetItems = r.unmet_criteria
        .map(
          (c) =>
            `<li class="criteria-fail">&#10007; ${escapeHtml(
              state.language === "te" ? c.message_te : c.message_en
            )}</li>`
        )
        .join("");

      const matchedItems = r.matched_criteria
        .map(
          (c) =>
            `<li class="criteria-pass">&#10003; ${escapeHtml(
              state.language === "te" ? c.message_te : c.message_en
            )}</li>`
        )
        .join("");

      card.innerHTML = `
        <div class="elig-card-head">
          <div>
            <div class="elig-card-title">${escapeHtml(r.scheme_name_en)}</div>
            <div class="elig-card-te">${escapeHtml(r.scheme_name_te)}</div>
          </div>
          <span class="badge ${r.eligible ? "badge-success" : "badge-danger"}">
            ${r.eligible ? "ELIGIBLE" : "NOT ELIGIBLE"}
          </span>
        </div>
        <p class="muted" style="margin:8px 0 4px">
          <strong>${state.language === "te" ? "ప్రయోజనం:" : "Benefit:"}</strong>
          ${escapeHtml(state.language === "te" ? r.benefits_te : r.benefits_en)}
        </p>
        <div class="muted" style="font-size:0.8rem">Rule Ref: ${escapeHtml(r.rule_section_ref)} • Portal: ${escapeHtml(r.official_portal)}</div>
        <ul class="criteria-list">${unmetItems}${matchedItems}</ul>
      `;
      container.appendChild(card);
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function bindEvents() {
    $$(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$(".lang-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.language = btn.dataset.lang;
        applyLanguageUI();
        renderSchemesGrid(state.schemes);
      });
    });

    $$(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        $$(".tab-btn").forEach((b) => b.classList.remove("active"));
        $$(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(`#tab-${btn.dataset.tab}`).classList.add("active");
      });
    });

    $("#ask-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#ask-input");
      const q = input.value.trim();
      if (!q) return;
      input.value = "";
      submitQuestion(q);
    });

    $$("#sample-chips .chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        submitQuestion(chip.dataset.query);
      });
    });

    $$(".persona-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = PERSONAS[btn.dataset.persona];
        if (!p) return;
        $("#elig-age").value = p.age;
        $("#elig-income").value = p.income;
        $("#elig-occupation").value = p.occupation;
        $("#elig-state").value = p.state;
        $("#elig-gender").value = p.gender;
        $("#elig-land").value = p.land;
        $("#elig-scheme").value = "";
        runEligibilityCheck();
      });
    });

    $("#eligibility-form").addEventListener("submit", runEligibilityCheck);
    $("#scheme-search").addEventListener("input", loadSchemes);
    $("#scheme-category").addEventListener("change", loadSchemes);

    $("#modal-close").addEventListener("click", () => $("#citation-modal").classList.add("hidden"));
    $("#modal-backdrop").addEventListener("click", () => $("#citation-modal").classList.add("hidden"));
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    applyLanguageUI();
    loadHealth();
    loadSchemes();
  });
})();
