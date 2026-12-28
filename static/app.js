(() => {
  "use strict";

  const THEME_KEY = "bvs-color-scheme";
  const PREFS_KEY = "bvs-studio-prefs-v2";

  const state = {
    info: null,
    history: [],
    currentFilename: null,
    activeJobId: null,
    pollTimer: null,
    piperPollTimer: null,
    confirmDeleteFile: null,
    confirmDeleteTimer: null,
    confirmClearAll: false,
    confirmClearTimer: null,
    adminFormInitialized: false,
    activePreset: "narration",
  };

  const $ = (id) => document.getElementById(id);

  const els = {
    metaScheme: document.querySelector('meta[name="color-scheme"]'),
    themeToggle: $("theme-toggle"),
    globalStatus: $("global-status"),
    globalStatusText: $("global-status-text"),
    openOutputsBtn: $("open-outputs-btn"),

    tabs: [
      { btn: $("tab-studio"), panel: $("panel-studio"), id: "studio" },
      { btn: $("tab-history"), panel: $("panel-history"), id: "history" },
      { btn: $("tab-admin"), panel: $("panel-admin"), id: "admin" },
    ],
    tabHistoryCount: $("tab-history-count"),

    suggestionTitle: $("suggestion-title"),
    suggestionText: $("suggestion-text"),
    presetChips: $("preset-chips"),

    textInput: $("text-input"),
    txtUpload: $("txt-upload"),
    clearBtn: $("clear-btn"),
    sampleChips: $("sample-chips"),
    charCount: $("char-count"),
    wordCount: $("word-count"),
    estDuration: $("est-duration"),
    estChunks: $("est-chunks"),

    previewBtn: $("preview-btn"),
    generateBtn: $("generate-btn"),
    generateSpinner: $("generate-spinner"),
    generateIcon: $("generate-icon"),
    generateLabel: $("generate-label"),

    progressCard: $("progress-card"),
    progressTitle: $("progress-title"),
    progressBar: $("progress-bar"),
    progressStats: $("progress-stats"),
    progressEta: $("progress-eta"),
    progressSnippet: $("progress-snippet"),
    cancelJobBtn: $("cancel-job-btn"),

    feedbackBox: $("feedback-box"),
    previewPanel: $("preview-panel"),
    previewHeading: $("preview-heading"),
    previewNote: $("preview-note"),
    previewText: $("preview-text"),
    previewWarnings: $("preview-warnings"),
    closePreviewBtn: $("close-preview-btn"),

    outputCard: $("output-card"),
    outputFilename: $("output-filename"),
    outputStats: $("output-stats"),
    downloadLink: $("download-link"),
    audioPlayer: $("audio-player"),
    waveBadge: $("wave-badge"),
    outputBadges: $("output-badges"),
    outputWarningNote: $("output-warning-note"),

    settingsForm: $("settings-form"),
    engineSelect: $("engine-select"),
    engineModeTag: $("engine-mode-tag"),
    engineImpact: $("engine-impact"),
    gotoAdminEngineBtn: $("goto-admin-engine-btn"),
    voiceSelect: $("voice-select"),
    voiceImpact: $("voice-impact"),
    formatImpact: $("format-impact"),
    speedGroup: $("speed-group"),
    speedSlider: $("speed-slider"),
    speedOutput: $("speed-output"),
    speedImpact: $("speed-impact"),
    pauseSlider: $("pause-slider"),
    pauseOutput: $("pause-output"),
    pauseImpact: $("pause-impact"),
    paraPauseSlider: $("para-pause-slider"),
    paraPauseOutput: $("para-pause-output"),
    paraPauseImpact: $("para-pause-impact"),
    romanisedGroup: $("romanised-group"),
    romanisedSelect: $("romanised-select"),
    romanisedImpact: $("romanised-impact"),
    normalizeVolCheckbox: $("normalize-vol-checkbox"),
    normImpact: $("norm-impact"),
    dialogueCheckbox: $("dialogue-checkbox"),
    dialogueImpact: $("dialogue-impact"),
    filenameInput: $("filename-input"),
    stepsGroup: $("steps-group"),
    stepsSlider: $("steps-slider"),
    stepsOutput: $("steps-output"),
    stepsImpact: $("steps-impact"),
    tempGroup: $("temp-group"),
    tempSlider: $("temp-slider"),
    tempOutput: $("temp-output"),
    tempImpact: $("temp-impact"),
    seedGroup: $("seed-group"),
    seedInput: $("seed-input"),
    seedImpact: $("seed-impact"),
    resetBtn: $("reset-btn"),

    historyCount: $("history-count"),
    historySearch: $("history-search"),
    historyEmpty: $("history-empty"),
    historyList: $("history-list"),
    refreshHistoryBtn: $("refresh-history-btn"),

    adminFeedback: $("admin-feedback"),
    systemStats: $("system-stats"),
    adminIndicBadge: $("admin-indic-badge"),
    downloadPiperBtn: $("download-piper-btn"),
    piperDlStatus: $("piper-dl-status"),
    clearOutputsBtn: $("clear-outputs-btn"),

    adminOfflineLock: $("admin-offline-lock"),
    adminDefaultEngine: $("admin-default-engine"),
    adminDefaultEngineImpact: $("admin-default-engine-impact"),
    adminThreadsSlider: $("admin-threads-slider"),
    adminThreadsOutput: $("admin-threads-output"),
    adminThreadsImpact: $("admin-threads-impact"),
    adminMaxChars: $("admin-max-chars"),
    adminMaxCharsImpact: $("admin-max-chars-impact"),
    adminChunkChars: $("admin-chunk-chars"),
    saveGeneralBtn: $("save-general-btn"),

    elKeyStatus: $("el-key-status"),
    elApiKey: $("el-api-key"),
    elClearKey: $("el-clear-key"),
    elModelId: $("el-model-id"),
    elVoiceId: $("el-voice-id"),
    elStability: $("el-stability"),
    elSimilarity: $("el-similarity"),
    saveElBtn: $("save-el-btn"),
    testElBtn: $("test-el-btn"),
    elVoicesResult: $("el-voices-result"),

    gemKeyStatus: $("gem-key-status"),
    gemApiKey: $("gem-api-key"),
    gemClearKey: $("gem-clear-key"),
    gemModelId: $("gem-model-id"),
    gemVoiceName: $("gem-voice-name"),
    gemStylePrompt: $("gem-style-prompt"),
    saveGemBtn: $("save-gem-btn"),
    testGemBtn: $("test-gem-btn"),
    gemTestOut: $("gem-test-out"),

    custStatus: $("cust-status"),
    custLabel: $("cust-label"),
    custVoice: $("cust-voice"),
    custUrl: $("cust-url"),
    custKey: $("cust-key"),
    custClearKey: $("cust-clear-key"),
    hfToken: $("hf-token"),
    hfClearKey: $("hf-clear-key"),
    saveCustBtn: $("save-cust-btn"),
    testCustBtn: $("test-cust-btn"),
    testEdgeBtn: $("test-edge-btn"),
    custTestOut: $("cust-test-out"),

    srAnnouncer: $("sr-announcer"),
  };

  function announce(msg) {
    els.srAnnouncer.textContent = "";
    requestAnimationFrame(() => { els.srAnnouncer.textContent = msg; });
  }

  function showBox(el, msg, kind = "info") {
    if (!msg) { el.hidden = true; el.textContent = ""; return; }
    el.className = `feedback-box ${kind}`;
    el.textContent = msg;
    el.hidden = false;
  }

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes < 1024) return `${bytes || 0} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function formatDuration(sec) {
    if (!Number.isFinite(sec)) return "0.0s";
    if (sec < 60) return `${sec.toFixed(1)}s`;
    const m = Math.floor(sec / 60);
    const s = Math.round(sec % 60);
    return `${m}m ${String(s).padStart(2, "0")}s`;
  }

  /* ---- Theme ---- */
  function isSysDark() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function currentScheme() {
    const c = els.metaScheme.content;
    return (c === "light" || c === "dark") ? c : (isSysDark() ? "dark" : "light");
  }
  function toggleTheme() {
    const target = currentScheme() === "dark" ? "light" : "dark";
    const sys = isSysDark() ? "dark" : "light";
    if (target === sys) {
      try { localStorage.removeItem(THEME_KEY); } catch (_) {}
      els.metaScheme.content = "light dark";
    } else {
      try { localStorage.setItem(THEME_KEY, target); } catch (_) {}
      els.metaScheme.content = target;
    }
  }

  /* ---- Tabs ---- */
  function switchTab(id) {
    for (const t of els.tabs) {
      const active = t.id === id;
      t.btn.classList.toggle("is-active", active);
      t.btn.setAttribute("aria-selected", String(active));
      t.panel.hidden = !active;
    }
    if (id === "history") fetchHistory();
    if (id === "admin") refreshAdminStatusOnly();
  }
  for (const t of els.tabs) {
    t.btn.addEventListener("click", () => switchTab(t.id));
  }

  /* ---- Helpers ---- */
  function getEngineObj(engineId) {
    return (state.info?.engines || []).find((e) => e.id === engineId) || state.info?.engines?.[0] || null;
  }
  function getFormat() {
    const el = els.settingsForm.querySelector('input[name="format"]:checked');
    return el ? el.value : "wav";
  }
  function setFormat(val) {
    const el = els.settingsForm.querySelector(`input[name="format"][value="${CSS.escape(val)}"]`);
    if (el && !el.disabled) el.checked = true;
  }

  function syncSlider(slider, outputEl, fmt) {
    slider.style.setProperty("--attr-min", slider.min || "0");
    slider.style.setProperty("--attr-max", slider.max || "100");
    slider.style.setProperty("--control-value", slider.value);
    outputEl.textContent = fmt(Number(slider.value));
  }

  /* ---- Live "What happens when you change this" text ---- */
  function updateAllImpacts() {
    const eng = getEngineObj(els.engineSelect.value);
    const speed = Number(els.speedSlider.value);
    const pause = Math.round(Number(els.pauseSlider.value));
    const paraPause = Math.round(Number(els.paraPauseSlider.value));
    const steps = Math.round(Number(els.stepsSlider.value));
    const temp = Number(els.tempSlider.value);
    const fmt = getFormat();
    const rom = els.romanisedSelect.value;
    const normOn = els.normalizeVolCheckbox.checked;
    const dlgOn = els.dialogueCheckbox.checked;
    const seedVal = els.seedInput.value.trim();

    if (eng) {
      els.engineModeTag.textContent = eng.mode === "online" ? "Online" : "Offline";
      els.engineModeTag.classList.toggle("is-online", eng.mode === "online");
      els.engineImpact.textContent = `${eng.tagline} ${eng.ready ? "" : "⚠ " + eng.badge + "."}`;
      els.gotoAdminEngineBtn.hidden = eng.ready;
      if (!eng.ready) {
        els.gotoAdminEngineBtn.textContent = eng.id === "piper_bn_bd"
          ? "Download Piper bn_BD in Admin & Keys"
          : "Configure key / URL in Admin & Keys";
      }

      const sup = eng.supports || {};
      els.speedGroup.hidden = !sup.speed;
      els.stepsGroup.hidden = !sup.steps;
      els.tempGroup.hidden = !sup.temperature;
      els.seedGroup.hidden = !sup.seed;
      els.romanisedGroup.hidden = !sup.romanised;

      els.voiceImpact.textContent = eng.id === "piper_bn_bd"
        ? "Each ID (0–15) is a different Bangladeshi speaker. Test a short sentence to pick your favorite tone."
        : eng.id === "edge_neural"
        ? "Nabanita & Pradeep use authentic Bangladeshi (bn-BD) neural voices; Tanishaa & Bashkar use West Bengal (bn-IN)."
        : eng.id === "indic_tiny"
        ? "Switches between Female (ন, ~253 Hz) and Male (প, ~141 Hz) local Kolkata speakers."
        : "Change default voice ID or load all account voices inside Admin & Keys.";
    }

    // Format impact
    els.formatImpact.textContent = fmt === "mp3"
      ? "MP3 (192 kbps): small file (~1.4 MB/min), plays everywhere — best for YouTube & sharing."
      : fmt === "wav"
      ? "WAV (24 kHz lossless): largest file (~2.8 MB/min), zero compression — best for studio editing."
      : "OGG (Opus 96 kbps): smallest file (~0.7 MB/min) with crisp speech — great for web & messaging.";

    // Speed impact
    const durDelta = Math.round(((1 / speed) - 1) * 100);
    const durWord = durDelta > 0 ? `~${durDelta}% longer` : durDelta < 0 ? `~${Math.abs(durDelta)}% shorter` : "normal length";
    let speedDesc = "Natural everyday speaking pace";
    if (speed <= 0.8) speedDesc = "Slow, deliberate narration (good for learning or dramatic lines)";
    else if (speed <= 0.95) speedDesc = "Slightly relaxed & clearer — great for long stories and YouTube";
    else if (speed >= 1.35) speedDesc = "Fast brisk pace — short reels/summaries; tricky Bangla words may sound rushed";
    else if (speed >= 1.05) speedDesc = "Crisp, energetic pace — ideal for news or tutorials";
    els.speedImpact.textContent = `${speedDesc}. Audio becomes ${durWord}.`;

    // Pause impacts
    els.pauseImpact.textContent = pause === 0
      ? "No extra silence after '।' / '?' / '!' — sentences run tightly together."
      : pause < 200
      ? `Short ${pause} ms breath after each sentence — snappy news pacing.`
      : pause <= 400
      ? `Natural ${pause} ms pause after each sentence — comfortable for narration.`
      : `Long ${pause} ms dramatic pause after each sentence — slower storytelling feel.`;

    els.paraPauseImpact.textContent = paraPause === 0
      ? "Blank lines won't add extra pause between paragraphs."
      : `Adds ${paraPause} ms silence at blank-line breaks — helps long scripts breathe between sections.`;

    // Romanised mode
    els.romanisedImpact.textContent = rom === "off"
      ? "Best for native বাংলা script. English words (like 'meeting') are read automatically in Bengali phonetics."
      : rom === "auto"
      ? "Converts Banglish words (like 'ami bhalo achi') into বাংলা script while keeping English words."
      : "Converts entire romanised Bengali lines into বাংলা script word by word before speaking.";

    // Toggles
    els.normImpact.textContent = normOn
      ? "Boosts quiet voices smoothly to −1 dBFS so male, female & cloud voices play at consistent loudness."
      : "Keeps raw engine output volume (may sound noticeably quieter or uneven across engines).";

    els.dialogueImpact.textContent = dlgOn
      ? "ON: Lines starting with [female]:, [male]:, [speaker 3]:, [nabanita]:, or [pradeep]: switch voices automatically."
      : "OFF: Whole script is read using the single selected Voice above.";

    // Advanced
    if (steps <= 4) {
      els.stepsImpact.textContent = `${steps} steps: ultra-fast draft (~25× realtime). Best for quick checks before final render.`;
    } else if (steps <= 10) {
      els.stepsImpact.textContent = `${steps} steps: recommended sweet spot — noticeably smoother tone, still ~15× realtime on CPU.`;
    } else {
      els.stepsImpact.textContent = `${steps} steps: maximum ODE precision — slightly slower generation, diminishing gains above 12.`;
    }

    if (temp < 0.45) {
      els.tempImpact.textContent = "Very steady & uniform — almost zero pitch surprise (great for formal news), slightly flatter.";
    } else if (temp <= 0.72) {
      els.tempImpact.textContent = "Balanced naturalness — recommended range for long scripts without random tone shifts.";
    } else {
      els.tempImpact.textContent = "More lively & varied inflection, though very high values can occasionally sound uneven.";
    }

    els.seedImpact.textContent = seedVal === ""
      ? "Random seed: each generation has fresh natural phrasing variation."
      : `Fixed seed (${seedVal}): repeating the exact same text & settings reproduces identical audio.`;

    // Suggestion text
    const preset = (state.info?.presets || []).find((p) => p.id === state.activePreset);
    els.suggestionTitle.textContent = preset ? `${preset.label} · ${eng ? eng.name : ""}` : (eng?.name || "Recommended");
    els.suggestionText.textContent = `${eng?.best_tip || ""} ${preset ? "— " + preset.tip : ""}`.trim();

    updateEditorStats();
    updateGlobalStatus();
  }

  function updateGlobalStatus() {
    const locked = Boolean(state.info?.offline_mode_lock);
    const eng = getEngineObj(els.engineSelect.value);
    els.globalStatus.classList.remove("is-online", "is-warn", "is-error");
    if (locked) {
      els.globalStatusText.textContent = "Offline Lock ON";
    } else if (!eng) {
      els.globalStatus.classList.add("is-error");
      els.globalStatusText.textContent = "No engine";
    } else if (!eng.ready) {
      els.globalStatus.classList.add("is-warn");
      els.globalStatusText.textContent = eng.badge;
    } else if (eng.mode === "online") {
      els.globalStatus.classList.add("is-online");
      els.globalStatusText.textContent = "Online · Ready";
    } else {
      els.globalStatusText.textContent = `Offline · Ready`;
    }
  }

  function syncAllSliders() {
    syncSlider(els.speedSlider, els.speedOutput, (v) => `${v.toFixed(2)}×`);
    syncSlider(els.pauseSlider, els.pauseOutput, (v) => `${Math.round(v)} ms`);
    syncSlider(els.paraPauseSlider, els.paraPauseOutput, (v) => `${Math.round(v)} ms`);
    syncSlider(els.stepsSlider, els.stepsOutput, (v) => `${Math.round(v)}`);
    syncSlider(els.tempSlider, els.tempOutput, (v) => v.toFixed(2));
    updateAllImpacts();
  }

  function updateEditorStats() {
    const text = els.textInput.value;
    const maxChars = state.info?.limits?.max_chars || 60000;
    const chunkMax = state.info?.limits?.chunk_max_chars || 360;
    const chars = text.length;
    const trimmed = text.trim();
    const words = trimmed ? trimmed.split(/\s+/).length : 0;
    const speed = Math.max(0.5, Number(els.speedSlider.value) || 1.0);
    const estSec = trimmed ? Math.max(0.5, (trimmed.length / 13.5) / speed) : 0;
    const estChunks = trimmed ? Math.max(1, Math.ceil(trimmed.length / chunkMax)) : 0;

    els.charCount.textContent = `${chars.toLocaleString()} / ${maxChars.toLocaleString()} chars`;
    els.wordCount.textContent = `${words.toLocaleString()} ${words === 1 ? "word" : "words"}`;
    els.estDuration.textContent = `~${formatDuration(estSec)} audio`;
    els.estChunks.textContent = `~${estChunks} ${estChunks === 1 ? "chunk" : "chunks"}`;
  }

  /* ---- Prefs ---- */
  function savePrefs() {
    const p = {
      engine: els.engineSelect.value,
      voice: els.voiceSelect.value,
      format: getFormat(),
      speed: els.speedSlider.value,
      pause_ms: els.pauseSlider.value,
      paragraph_pause_ms: els.paraPauseSlider.value,
      romanised: els.romanisedSelect.value,
      normalize_volume: els.normalizeVolCheckbox.checked,
      dialogue_mode: els.dialogueCheckbox.checked,
      steps: els.stepsSlider.value,
      temperature: els.tempSlider.value,
      activePreset: state.activePreset,
    };
    try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch (_) {}
  }

  function loadPrefs() {
    try {
      const raw = localStorage.getItem(PREFS_KEY);
      if (!raw) return null;
      return JSON.parse(raw);
    } catch (_) {
      return null;
    }
  }

  function populateEngineSelect(selectedId) {
    els.engineSelect.innerHTML = "";
    const offlineGroup = document.createElement("optgroup");
    offlineGroup.label = "Offline (100% Free · Local CPU)";
    const onlineGroup = document.createElement("optgroup");
    onlineGroup.label = "Online (Internet Required)";

    for (const e of state.info?.engines || []) {
      const opt = document.createElement("option");
      opt.value = e.id;
      opt.textContent = `${e.name} — ${e.badge}`;
      (e.mode === "online" ? onlineGroup : offlineGroup).appendChild(opt);
    }
    els.engineSelect.append(offlineGroup, onlineGroup);
    if (selectedId && getEngineObj(selectedId)) {
      els.engineSelect.value = selectedId;
    }
    populateVoicesForEngine(els.engineSelect.value);
  }

  function populateVoicesForEngine(engineId, preferredVoice) {
    const eng = getEngineObj(engineId);
    els.voiceSelect.innerHTML = "";
    for (const v of eng?.voices || []) {
      const opt = document.createElement("option");
      opt.value = v.id;
      opt.textContent = v.label;
      els.voiceSelect.appendChild(opt);
    }
    if (preferredVoice && [...els.voiceSelect.options].some((o) => o.value === preferredVoice)) {
      els.voiceSelect.value = preferredVoice;
    }
  }

  function renderPresets() {
    els.presetChips.innerHTML = "";
    for (const p of state.info?.presets || []) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "preset-btn" + (state.activePreset === p.id ? " is-active" : "");
      btn.textContent = p.label;
      btn.title = p.summary;
      btn.addEventListener("click", () => applyPreset(p));
      els.presetChips.appendChild(btn);
    }
  }

  function applyPreset(preset) {
    state.activePreset = preset.id;
    const s = preset.settings || {};
    if (s.speed !== undefined) els.speedSlider.value = String(s.speed);
    if (s.pause_ms !== undefined) els.pauseSlider.value = String(s.pause_ms);
    if (s.paragraph_pause_ms !== undefined) els.paraPauseSlider.value = String(s.paragraph_pause_ms);
    if (s.steps !== undefined) els.stepsSlider.value = String(s.steps);
    if (s.temperature !== undefined) els.tempSlider.value = String(s.temperature);
    if (typeof s.normalize_volume === "boolean") els.normalizeVolCheckbox.checked = s.normalize_volume;
    renderPresets();
    syncAllSliders();
    savePrefs();
    showBox(els.feedbackBox, `Applied "${preset.label}" preset: ${preset.summary}`, "info");
  }

  function renderSamples() {
    els.sampleChips.innerHTML = "";
    for (const s of state.info?.samples || []) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.textContent = s.label;
      btn.addEventListener("click", () => {
        els.textInput.value = s.text;
        els.romanisedSelect.value = s.romanised || "off";
        els.dialogueCheckbox.checked = Boolean(s.dialogue);
        updateAllImpacts();
        savePrefs();
        els.textInput.focus();
      });
      els.sampleChips.appendChild(btn);
    }
  }

  /* ---- Output & History ---- */
  function displayOutput(entry, autoPlay = false) {
    state.currentFilename = entry.filename;
    els.outputCard.hidden = false;
    els.outputFilename.textContent = entry.filename;
    const rt = entry.rtf > 0 ? ` (${(1 / entry.rtf).toFixed(1)}× realtime)` : "";
    els.outputStats.textContent = `${formatDuration(entry.duration_s)} audio · Generated in ${Number(entry.gen_s).toFixed(2)}s${rt} · ${formatBytes(entry.size_bytes)}`;
    els.downloadLink.href = entry.download_url;
    els.downloadLink.setAttribute("download", entry.filename);

    els.outputBadges.innerHTML = "";
    const tags = [
      entry.engine || "indic_tiny",
      (entry.mode || "offline").toUpperCase(),
      entry.voice || "default",
      (entry.format || "wav").toUpperCase(),
      `${entry.chunks || 1} ${(entry.chunks || 1) === 1 ? "chunk" : "chunks"}`,
      `${Number(entry.speed || 1).toFixed(2)}× speed`,
    ];
    for (const t of tags) {
      const span = document.createElement("span");
      span.className = "meta-tag";
      span.textContent = t;
      els.outputBadges.appendChild(span);
    }

    if (entry.warnings && entry.warnings.length > 0) {
      els.outputWarningNote.textContent = entry.warnings.join(" • ");
      els.outputWarningNote.hidden = false;
    } else {
      els.outputWarningNote.hidden = true;
    }

    const src = `${entry.url}?t=${encodeURIComponent(entry.created_at || Date.now())}`;
    if (els.audioPlayer.getAttribute("src") !== src) {
      els.audioPlayer.src = src;
      els.audioPlayer.load();
    }
    if (autoPlay) els.audioPlayer.play().catch(() => {});
  }

  function renderHistory() {
    const q = els.historySearch.value.trim().toLowerCase();
    const filtered = q
      ? state.history.filter((i) =>
          (i.text || "").toLowerCase().includes(q) ||
          (i.engine || "").toLowerCase().includes(q) ||
          (i.voice || "").toLowerCase().includes(q) ||
          (i.filename || "").toLowerCase().includes(q)
        )
      : state.history;

    els.tabHistoryCount.textContent = String(state.history.length);
    els.historyCount.textContent = String(filtered.length);
    els.historyEmpty.hidden = filtered.length > 0;
    els.historyList.innerHTML = "";

    for (const item of filtered) {
      const li = document.createElement("li");
      li.className = "history-item" + (item.filename === state.currentFilename ? " is-active" : "");

      const copy = document.createElement("div");
      copy.className = "history-copy";
      const pT = document.createElement("p");
      pT.className = "history-text";
      pT.setAttribute("lang", "bn");
      pT.textContent = item.text_preview || item.text || item.filename;
      const pM = document.createElement("p");
      pM.className = "history-meta";
      const dt = item.created_at ? new Date(item.created_at).toLocaleString() : "";
      pM.textContent = `${item.engine || "indic_tiny"} · ${item.voice} · ${(item.format || "wav").toUpperCase()} · ${formatDuration(item.duration_s)} · ${formatBytes(item.size_bytes)}${dt ? " · " + dt : ""}`;
      copy.append(pT, pM);

      const acts = document.createElement("div");
      acts.className = "history-actions";

      const play = document.createElement("button");
      play.type = "button"; play.className = "btn btn-secondary btn-sm"; play.textContent = "Play";
      play.addEventListener("click", () => {
        switchTab("studio");
        displayOutput(item, true);
        els.outputCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });

      const useBtn = document.createElement("button");
      useBtn.type = "button"; useBtn.className = "btn btn-ghost btn-sm"; useBtn.textContent = "Use text";
      useBtn.addEventListener("click", () => {
        els.textInput.value = item.text || "";
        if (item.engine && getEngineObj(item.engine)) {
          els.engineSelect.value = item.engine;
          populateVoicesForEngine(item.engine, item.voice);
        }
        els.dialogueCheckbox.checked = Boolean(item.dialogue_mode);
        updateAllImpacts();
        switchTab("studio");
        els.textInput.focus();
      });

      const dl = document.createElement("a");
      dl.className = "btn btn-ghost btn-sm"; dl.href = item.download_url;
      dl.setAttribute("download", item.filename); dl.textContent = "Download";

      const del = document.createElement("button");
      del.type = "button"; del.className = "btn btn-danger-ghost btn-sm";
      del.textContent = state.confirmDeleteFile === item.filename ? "Confirm delete" : "Delete";
      del.addEventListener("click", () => handleDelete(item.filename));

      acts.append(play, useBtn, dl, del);
      li.append(copy, acts);
      els.historyList.appendChild(li);
    }
  }

  async function fetchHistory() {
    try {
      const res = await fetch("/api/history");
      if (!res.ok) return;
      const data = await res.json();
      state.history = Array.isArray(data.items) ? data.items : [];
      renderHistory();
      if (!state.currentFilename && state.history.length > 0) {
        displayOutput(state.history[0], false);
      }
    } catch (_) {}
  }

  async function handleDelete(filename) {
    if (state.confirmDeleteFile !== filename) {
      state.confirmDeleteFile = filename;
      clearTimeout(state.confirmDeleteTimer);
      state.confirmDeleteTimer = setTimeout(() => { state.confirmDeleteFile = null; renderHistory(); }, 4000);
      renderHistory();
      return;
    }
    state.confirmDeleteFile = null;
    clearTimeout(state.confirmDeleteTimer);
    const res = await fetch(`/api/history/${encodeURIComponent(filename)}`, { method: "DELETE" });
    if (res.ok) {
      if (state.currentFilename === filename) {
        state.currentFilename = null;
        els.audioPlayer.pause();
        els.audioPlayer.removeAttribute("src");
        els.audioPlayer.load();
        els.waveBadge.classList.remove("is-playing");
        els.outputCard.hidden = true;
      }
      await fetchHistory();
      announce(`Deleted ${filename}`);
    }
  }

  /* ---- Preview & Background Synthesis Jobs ---- */
  async function handlePreview() {
    const text = els.textInput.value.trim();
    if (!text) {
      showBox(els.feedbackBox, "Enter some Bengali text first to preview reading.", "warn");
      els.textInput.focus();
      return;
    }
    showBox(els.feedbackBox, "");
    const res = await fetch("/api/preview-text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        engine: els.engineSelect.value,
        voice: els.voiceSelect.value,
        romanised: els.romanisedSelect.value,
        dialogue_mode: els.dialogueCheckbox.checked,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBox(els.feedbackBox, data.error || "Preview failed.", "error");
      return;
    }
    els.previewHeading.textContent = els.engineSelect.value === "indic_tiny"
      ? `How it will be spoken (${data.chunks} chunks)`
      : `Chunk plan (${data.chunks} chunks)`;
    els.previewNote.textContent = els.engineSelect.value === "indic_tiny"
      ? "Exact Bengali text after number, date, English, and Banglish conversion:"
      : "How your script is split across chunks for seamless long generation:";
    els.previewText.textContent = data.normalized || "(empty)";
    if (data.warnings?.length) {
      els.previewWarnings.textContent = data.warnings.join(" • ");
      els.previewWarnings.hidden = false;
    } else {
      els.previewWarnings.hidden = true;
    }
    els.previewPanel.hidden = false;
  }

  function setBusy(busy) {
    els.generateBtn.disabled = busy;
    els.previewBtn.disabled = busy;
    els.generateSpinner.hidden = !busy;
    els.generateIcon.hidden = busy;
    els.generateLabel.textContent = busy ? "Generating…" : "Generate speech";
  }

  async function pollJob(jobId) {
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      if (!res.ok) {
        clearInterval(state.pollTimer); state.pollTimer = null; state.activeJobId = null;
        els.progressCard.hidden = true;
        setBusy(false);
        const errData = await res.json().catch(() => ({}));
        showBox(els.feedbackBox, errData.error || `Generation job interrupted (HTTP ${res.status}).`, "error");
        return;
      }
      const j = await res.json();
      els.progressCard.hidden = false;
      els.progressBar.value = j.percent || 0;
      els.progressBar.textContent = `${j.percent || 0}%`;
      els.progressTitle.textContent = `Generating (${j.engine}) · ${j.percent || 0}%`;
      els.progressStats.textContent = `Chunk ${j.done_chunks} / ${j.total_chunks || "?"} · Elapsed ${j.elapsed_s}s`;
      els.progressEta.textContent = j.eta_s != null ? `ETA ~${formatDuration(j.eta_s)}` : "";
      els.progressSnippet.textContent = j.current_preview || "";

      if (j.status === "done" && j.result) {
        clearInterval(state.pollTimer); state.pollTimer = null; state.activeJobId = null;
        els.progressCard.hidden = true;
        setBusy(false);
        displayOutput(j.result, true);
        state.history = [j.result, ...state.history.filter((i) => i.filename !== j.result.filename)];
        renderHistory();
        showBox(
          els.feedbackBox,
          `Generated ${j.result.filename} (${formatDuration(j.result.duration_s)} audio in ${j.result.gen_s.toFixed(2)}s across ${j.result.chunks} chunks).`,
          j.result.warnings?.length ? "warn" : "info"
        );
        announce(`Audio ready: ${formatDuration(j.result.duration_s)}`);
      } else if (j.status === "error" || j.status === "cancelled") {
        clearInterval(state.pollTimer); state.pollTimer = null; state.activeJobId = null;
        els.progressCard.hidden = true;
        setBusy(false);
        showBox(els.feedbackBox, j.error || "Generation stopped.", j.status === "cancelled" ? "warn" : "error");
      }
    } catch (err) {
      clearInterval(state.pollTimer); state.pollTimer = null; state.activeJobId = null;
      els.progressCard.hidden = true;
      setBusy(false);
      showBox(els.feedbackBox, `Lost connection to server: ${err.message}`, "error");
    }
  }

  async function handleGenerate() {
    if (state.activeJobId) return;
    const text = els.textInput.value.trim();
    if (!text) {
      showBox(els.feedbackBox, "Please enter or import Bengali text first.", "warn");
      els.textInput.focus();
      return;
    }
    const rawSeed = els.seedInput.value.trim();
    const payload = {
      engine: els.engineSelect.value,
      text,
      voice: els.voiceSelect.value,
      format: getFormat(),
      speed: Number(els.speedSlider.value),
      pause_ms: Number(els.pauseSlider.value),
      paragraph_pause_ms: Number(els.paraPauseSlider.value),
      romanised: els.romanisedSelect.value,
      normalize_volume: els.normalizeVolCheckbox.checked,
      dialogue_mode: els.dialogueCheckbox.checked,
      steps: Number(els.stepsSlider.value),
      temperature: Number(els.tempSlider.value),
      seed: rawSeed === "" ? null : Number(rawSeed),
      filename: els.filenameInput.value.trim(),
    };

    showBox(els.feedbackBox, "");
    setBusy(true);

    try {
      const res = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        els.progressCard.hidden = true;
        setBusy(false);
        showBox(els.feedbackBox, data.error || "Could not start generation.", "error");
        return;
      }
      els.progressCard.hidden = false;
      els.progressBar.value = 0;
      els.progressTitle.textContent = `Starting (${payload.engine})…`;
      els.progressStats.textContent = "Preparing script chunks…";
      els.progressEta.textContent = "";
      els.progressSnippet.textContent = "";
      state.activeJobId = data.job_id;
      pollJob(data.job_id);
      state.pollTimer = setInterval(() => pollJob(data.job_id), 450);
    } catch (err) {
      els.progressCard.hidden = true;
      setBusy(false);
      showBox(els.feedbackBox, `Network error: ${err.message}`, "error");
    }
  }

  /* ---- Admin & Keys Panel ---- */
  function updateAdminDynamicHints() {
    const t = Math.round(Number(els.adminThreadsSlider.value));
    syncSlider(els.adminThreadsSlider, els.adminThreadsOutput, (v) => String(Math.round(v)));
    els.adminThreadsImpact.textContent = t <= 2
      ? `Light CPU usage (${t} threads) — leaves your PC responsive for multitasking while generating.`
      : t <= 4
      ? `Sweet spot (${t} threads) — fastest speed measured on Ryzen 5 5600G (~25–30× realtime).`
      : `High thread count (${t}) — minimal extra gain above 4–6 for this small ONNX model.`;

    const mc = Number(els.adminMaxChars.value) || 60000;
    const estMin = Math.round((mc / 13.5) / 60);
    els.adminMaxCharsImpact.textContent = `Allows scripts up to ~${estMin} minutes of Bengali narration per generation.`;

    const defEng = getEngineObj(els.adminDefaultEngine.value);
    els.adminDefaultEngineImpact.textContent = defEng ? defEng.tagline : "";
  }

  function renderSystemTiles(info) {
    const sys = info.system || {};
    els.systemStats.innerHTML = "";
    const tiles = [
      ["CPU Cores", `${sys.cpu_count} (using ${sys.cpu_threads})`],
      ["Python / FFmpeg", `${sys.python_version} · ${info.ffmpeg_available ? "FFmpeg OK" : "No FFmpeg"}`],
      ["Saved Outputs", `${sys.outputs_count} files (${sys.outputs_size_mb} MB)`],
    ];
    for (const [label, val] of tiles) {
      const div = document.createElement("div");
      div.className = "stat-tile";
      const s = document.createElement("small"); s.textContent = label;
      const st = document.createElement("strong"); st.textContent = val;
      div.append(s, st);
      els.systemStats.appendChild(div);
    }
    els.adminIndicBadge.textContent = sys.indic_ready ? `Ready (${sys.indic_size_mb} MB)` : "Missing";
    els.downloadPiperBtn.textContent = sys.piper_ready ? `Ready (${sys.piper_size_mb} MB)` : "Download (77 MB)";
    els.downloadPiperBtn.disabled = sys.piper_ready || Boolean(info.piper_download?.running);
    const pd = info.piper_download || {};
    els.piperDlStatus.textContent = pd.error || pd.message || "";
  }

  async function refreshAdminStatusOnly() {
    try {
      const res = await fetch("/api/info");
      if (!res.ok) return;
      const info = await res.json();
      state.info = info;
      renderSystemTiles(info);
      if (!state.adminFormInitialized) {
        populateAdminUI(info);
      }
      updateGlobalStatus();
    } catch (_) {}
  }

  function populateAdminUI(info) {
    state.adminFormInitialized = true;
    const sys = info.system || {};
    const cfg = info.config || {};
    const p = cfg.providers || {};

    renderSystemTiles(info);

    els.adminOfflineLock.checked = Boolean(cfg.offline_mode_lock);
    els.adminDefaultEngine.innerHTML = "";
    for (const e of info.engines || []) {
      const opt = document.createElement("option");
      opt.value = e.id;
      opt.textContent = `${e.name} (${e.mode})`;
      els.adminDefaultEngine.appendChild(opt);
    }
    els.adminDefaultEngine.value = cfg.default_engine || "indic_tiny";
    els.adminThreadsSlider.max = String(sys.cpu_count || 12);
    els.adminThreadsSlider.value = String(cfg.cpu_threads || 4);
    els.adminMaxChars.value = String(cfg.max_chars || 60000);
    els.adminChunkChars.value = String(cfg.chunk_max_chars || 360);

    // Keys (never prefill raw secrets — show masked status pill!)
    const el = p.elevenlabs || {};
    els.elKeyStatus.textContent = el.has_key ? `Saved: ${el.masked_key}` : "Not set";
    els.elKeyStatus.classList.toggle("is-warn", !el.has_key);
    els.elModelId.value = el.model_id || "eleven_v4";
    els.elVoiceId.value = el.voice_id || "21m00Tcm4TlvDq8ikWAM";
    els.elStability.value = String(el.stability ?? 0.5);
    els.elSimilarity.value = String(el.similarity_boost ?? 0.75);

    const gem = p.gemini || {};
    els.gemKeyStatus.textContent = gem.has_key ? `Saved: ${gem.masked_key}` : "Not set";
    els.gemKeyStatus.classList.toggle("is-warn", !gem.has_key);
    els.gemModelId.value = gem.model_id || "gemini-3.8-flash-tts";
    els.gemVoiceName.value = gem.voice_name || "Kore";
    els.gemStylePrompt.value = gem.style_prompt || "";

    const cust = p.custom_http || {};
    const hf = p.huggingface || {};
    els.custStatus.textContent = cust.endpoint_url ? "URL Saved" : "Not set";
    els.custStatus.classList.toggle("is-warn", !cust.endpoint_url);
    els.custLabel.value = cust.label || "Colab GPU / Custom Server";
    els.custVoice.value = cust.voice_id || "default";
    els.custUrl.value = cust.endpoint_url || "";
    els.custKey.placeholder = cust.has_key ? `Saved (${cust.masked_key}) — leave blank to keep` : "Optional Bearer token";
    els.hfToken.placeholder = hf.has_key ? `Saved (${hf.masked_key}) — leave blank to keep` : "Optional Hugging Face token";

    updateAdminDynamicHints();
  }

  async function saveAdminSettings(payload, okMsg) {
    showBox(els.adminFeedback, "");
    try {
      const res = await fetch("/api/admin/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showBox(els.adminFeedback, data.error || "Could not save settings.", "error");
        return false;
      }
      state.info = data.info;
      const curEng = els.engineSelect.value;
      const curVoice = els.voiceSelect.value;
      populateEngineSelect(curEng);
      populateVoicesForEngine(els.engineSelect.value, curVoice);
      els.textInput.maxLength = state.info.limits?.max_chars || 60000;
      populateAdminUI(state.info);
      updateAllImpacts();
      showBox(els.adminFeedback, okMsg, "info");
      announce(okMsg);
      return true;
    } catch (err) {
      showBox(els.adminFeedback, `Save failed: ${err.message}`, "error");
      return false;
    }
  }

  async function testProvider(provider, outEl) {
    if (provider === "elevenlabs" && els.elApiKey.value.trim()) {
      outEl.hidden = false;
      outEl.textContent = "You pasted a new ElevenLabs key — click 'Save ElevenLabs' first, then click Test.";
      return;
    }
    if (provider === "gemini" && els.gemApiKey.value.trim()) {
      outEl.hidden = false;
      outEl.textContent = "You pasted a new Gemini key — click 'Save Gemini' first, then click Test.";
      return;
    }
    if (provider === "custom_http" && (els.custKey.value.trim() || els.custUrl.value.trim() !== (state.info?.config?.providers?.custom_http?.endpoint_url || ""))) {
      outEl.hidden = false;
      outEl.textContent = "You have unsaved endpoint changes — click 'Save Endpoint & HF Token' first, then click Test.";
      return;
    }
    outEl.hidden = false;
    outEl.textContent = "Testing connection…";
    try {
      const res = await fetch("/api/admin/test-provider", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider }),
      });
      const data = await res.json();
      if (!res.ok) {
        outEl.textContent = `Error: ${data.error || "Test failed"}`;
        return;
      }
      outEl.textContent = data.message || "Connected!";
      if (provider === "elevenlabs" && Array.isArray(data.voices) && data.voices.length) {
        const list = document.createElement("div");
        list.className = "voice-pick-list";
        for (const v of data.voices) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "chip";
          btn.textContent = `${v.name}`;
          btn.title = `Click to use Voice ID: ${v.id}`;
          btn.addEventListener("click", () => {
            els.elVoiceId.value = v.id;
            saveAdminSettings({ providers: { elevenlabs: { voice_id: v.id } } }, `Selected ElevenLabs voice: ${v.name}`);
          });
          list.appendChild(btn);
        }
        outEl.appendChild(list);
      }
    } catch (err) {
      outEl.textContent = `Error: ${err.message}`;
    }
  }

  async function startPiperDownload() {
    const res = await fetch("/api/admin/download-piper", { method: "POST" });
    const data = await res.json();
    if (!res.ok) {
      showBox(els.adminFeedback, data.error || "Could not start download.", "error");
      return;
    }
    els.piperDlStatus.textContent = data.message || "Downloading…";
    els.downloadPiperBtn.disabled = true;
    clearInterval(state.piperPollTimer);
    state.piperPollTimer = setInterval(async () => {
      const r = await fetch("/api/admin/download-piper/status");
      const st = await r.json();
      els.piperDlStatus.textContent = st.error || st.message || "";
      if (!st.running) {
        clearInterval(state.piperPollTimer);
        await loadInfo();
      }
    }, 1000);
  }

  /* ---- Initial Load ---- */
  async function loadInfo() {
    try {
      const res = await fetch("/api/info");
      const info = await res.json();
      const firstLoad = !state.info;
      state.info = info;

      const available = new Set(info.formats || ["wav"]);
      for (const radio of els.settingsForm.querySelectorAll('input[name="format"]')) {
        radio.disabled = !available.has(radio.value);
      }

      if (firstLoad) {
        const prefs = loadPrefs() || {};
        state.activePreset = prefs.activePreset || "narration";
        populateEngineSelect(prefs.engine || info.default_engine || "indic_tiny");
        populateVoicesForEngine(els.engineSelect.value, prefs.voice);
        if (prefs.format && available.has(prefs.format)) setFormat(prefs.format);
        else setFormat(available.has("mp3") ? "mp3" : "wav");
        if (prefs.speed) els.speedSlider.value = prefs.speed;
        if (prefs.pause_ms) els.pauseSlider.value = prefs.pause_ms;
        if (prefs.paragraph_pause_ms) els.paraPauseSlider.value = prefs.paragraph_pause_ms;
        if (prefs.romanised) els.romanisedSelect.value = prefs.romanised;
        if (typeof prefs.normalize_volume === "boolean") els.normalizeVolCheckbox.checked = prefs.normalize_volume;
        if (typeof prefs.dialogue_mode === "boolean") els.dialogueCheckbox.checked = prefs.dialogue_mode;
        if (prefs.steps) els.stepsSlider.value = prefs.steps;
        if (prefs.temperature) els.tempSlider.value = prefs.temperature;
      } else {
        const curEng = els.engineSelect.value;
        const curVoice = els.voiceSelect.value;
        populateEngineSelect(curEng);
        populateVoicesForEngine(els.engineSelect.value, curVoice);
      }

      els.textInput.maxLength = info.limits?.max_chars || 60000;
      renderPresets();
      renderSamples();
      populateAdminUI(info);
      syncAllSliders();
    } catch (err) {
      els.globalStatus.classList.add("is-error");
      els.globalStatusText.textContent = "Server offline";
      showBox(els.feedbackBox, `Could not connect to server: ${err.message}`, "error");
    }
  }

  /* ---- Wire Events ---- */
  els.themeToggle.addEventListener("click", toggleTheme);
  els.openOutputsBtn.addEventListener("click", () => fetch("/api/open-outputs", { method: "POST" }));
  els.gotoAdminEngineBtn.addEventListener("click", () => switchTab("admin"));
  els.clearBtn.addEventListener("click", () => {
    els.textInput.value = "";
    els.previewPanel.hidden = true;
    showBox(els.feedbackBox, "");
    updateEditorStats();
    els.textInput.focus();
  });
  els.txtUpload.addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    const res = await fetch("/api/upload-txt", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) showBox(els.feedbackBox, data.error || "Import failed.", "error");
    else {
      els.textInput.value = data.text || "";
      updateEditorStats();
      showBox(els.feedbackBox, `Imported ${data.filename} (${data.chars.toLocaleString()} characters).`, "info");
    }
    e.target.value = "";
  });
  els.textInput.addEventListener("input", updateEditorStats);
  els.textInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); handleGenerate(); }
  });
  els.previewBtn.addEventListener("click", handlePreview);
  els.closePreviewBtn.addEventListener("click", () => { els.previewPanel.hidden = true; });
  els.generateBtn.addEventListener("click", handleGenerate);
  els.cancelJobBtn.addEventListener("click", () => {
    if (state.activeJobId) fetch(`/api/jobs/${encodeURIComponent(state.activeJobId)}/cancel`, { method: "POST" });
  });

  els.engineSelect.addEventListener("change", () => {
    populateVoicesForEngine(els.engineSelect.value);
    updateAllImpacts();
    savePrefs();
  });
  els.settingsForm.addEventListener("change", () => { updateAllImpacts(); savePrefs(); });
  els.seedInput.addEventListener("input", updateAllImpacts);
  for (const s of [els.speedSlider, els.pauseSlider, els.paraPauseSlider, els.stepsSlider, els.tempSlider]) {
    s.addEventListener("input", () => { syncAllSliders(); savePrefs(); });
  }
  els.resetBtn.addEventListener("click", () => {
    const narration = (state.info?.presets || []).find((p) => p.id === "narration");
    if (narration) applyPreset(narration);
    els.seedInput.value = "";
    els.filenameInput.value = "";
    updateAllImpacts();
  });

  els.historySearch.addEventListener("input", renderHistory);
  els.refreshHistoryBtn.addEventListener("click", fetchHistory);
  els.audioPlayer.addEventListener("play", () => els.waveBadge.classList.add("is-playing"));
  els.audioPlayer.addEventListener("pause", () => els.waveBadge.classList.remove("is-playing"));
  els.audioPlayer.addEventListener("ended", () => els.waveBadge.classList.remove("is-playing"));

  // Admin events
  for (const btn of document.querySelectorAll(".toggle-vis")) {
    btn.addEventListener("click", () => {
      const inp = $(btn.dataset.target);
      const show = inp.type === "password";
      inp.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
    });
  }
  els.adminThreadsSlider.addEventListener("input", updateAdminDynamicHints);
  els.adminMaxChars.addEventListener("input", updateAdminDynamicHints);
  els.adminDefaultEngine.addEventListener("change", updateAdminDynamicHints);

  els.saveGeneralBtn.addEventListener("click", () => saveAdminSettings({
    offline_mode_lock: els.adminOfflineLock.checked,
    default_engine: els.adminDefaultEngine.value,
    cpu_threads: Number(els.adminThreadsSlider.value),
    max_chars: Number(els.adminMaxChars.value),
    chunk_max_chars: Number(els.adminChunkChars.value),
  }, "Saved general engine & performance settings."));

  els.saveElBtn.addEventListener("click", async () => {
    const ok = await saveAdminSettings({
      providers: {
        elevenlabs: {
          api_key: els.elApiKey.value,
          model_id: els.elModelId.value,
          voice_id: els.elVoiceId.value,
          stability: Number(els.elStability.value),
          similarity_boost: Number(els.elSimilarity.value),
        },
      },
    }, "Saved ElevenLabs settings.");
    if (ok) els.elApiKey.value = "";
  });
  els.elClearKey.addEventListener("click", () => saveAdminSettings({ providers: { elevenlabs: { clear_key: true } } }, "Cleared ElevenLabs API key."));
  els.testElBtn.addEventListener("click", () => testProvider("elevenlabs", els.elVoicesResult));

  els.saveGemBtn.addEventListener("click", async () => {
    const ok = await saveAdminSettings({
      providers: {
        gemini: {
          api_key: els.gemApiKey.value,
          model_id: els.gemModelId.value,
          voice_name: els.gemVoiceName.value,
          style_prompt: els.gemStylePrompt.value,
        },
      },
    }, "Saved Google Gemini TTS settings.");
    if (ok) els.gemApiKey.value = "";
  });
  els.gemClearKey.addEventListener("click", () => saveAdminSettings({ providers: { gemini: { clear_key: true } } }, "Cleared Gemini API key."));
  els.testGemBtn.addEventListener("click", () => testProvider("gemini", els.gemTestOut));

  els.saveCustBtn.addEventListener("click", async () => {
    const ok = await saveAdminSettings({
      providers: {
        custom_http: {
          label: els.custLabel.value,
          voice_id: els.custVoice.value,
          endpoint_url: els.custUrl.value,
          api_key: els.custKey.value,
        },
        huggingface: {
          token: els.hfToken.value,
        },
      },
    }, "Saved custom endpoint & Hugging Face token.");
    if (ok) { els.custKey.value = ""; els.hfToken.value = ""; }
  });
  els.custClearKey.addEventListener("click", () => saveAdminSettings({ providers: { custom_http: { clear_key: true } } }, "Cleared custom endpoint token."));
  els.hfClearKey.addEventListener("click", () => saveAdminSettings({ providers: { huggingface: { clear_key: true } } }, "Cleared Hugging Face token."));
  els.testCustBtn.addEventListener("click", () => testProvider("custom_http", els.custTestOut));
  els.testEdgeBtn.addEventListener("click", () => testProvider("edge_neural", els.custTestOut));

  // Open official API key pages in the OS default browser (single tab, hardcoded server allowlist)
  for (const link of document.querySelectorAll(".open-key-link")) {
    link.addEventListener("click", async (e) => {
      e.preventDefault();
      const provider = link.dataset.provider;
      const fallbackUrl = link.getAttribute("href");
      try {
        const res = await fetch("/api/open-key-page", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ provider }),
        });
        if (!res.ok) throw new Error("Server declined");
        showBox(els.adminFeedback, `Opened ${fallbackUrl} in your default browser.`, "info");
      } catch (_) {
        window.open(fallbackUrl, "_blank", "noopener,noreferrer");
      }
    });
  }

  els.downloadPiperBtn.addEventListener("click", startPiperDownload);
  els.clearOutputsBtn.addEventListener("click", async () => {
    if (!state.confirmClearAll) {
      state.confirmClearAll = true;
      els.clearOutputsBtn.textContent = "Click again to confirm";
      clearTimeout(state.confirmClearTimer);
      state.confirmClearTimer = setTimeout(() => { state.confirmClearAll = false; els.clearOutputsBtn.textContent = "Clear outputs"; }, 4000);
      return;
    }
    state.confirmClearAll = false;
    clearTimeout(state.confirmClearTimer);
    els.clearOutputsBtn.textContent = "Clear outputs";
    const res = await fetch("/api/admin/clear-outputs", { method: "POST" });
    const data = await res.json();
    if (!res.ok) {
      showBox(els.adminFeedback, data.error || "Could not clear outputs.", "error");
      return;
    }
    state.currentFilename = null;
    els.audioPlayer.pause();
    els.audioPlayer.removeAttribute("src");
    els.audioPlayer.load();
    els.waveBadge.classList.remove("is-playing");
    els.outputCard.hidden = true;
    await fetchHistory();
    await refreshAdminStatusOnly();
    showBox(els.adminFeedback, `Deleted ${data.removed} saved files.`, "info");
  });

  loadInfo().then(fetchHistory);
})();
