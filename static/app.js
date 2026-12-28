(() => {
  "use strict";

  const THEME_STORAGE_KEY = "bvs-color-scheme";
  const PREFS_STORAGE_KEY = "bvs-prefs-v1";

  const state = {
    info: null,
    history: [],
    currentFilename: null,
    generating: false,
    confirmDeleteFile: null,
    confirmTimer: null,
  };

  const els = {
    metaColorScheme: document.querySelector('meta[name="color-scheme"]'),
    themeToggle: document.getElementById("theme-toggle"),
    engineStatus: document.getElementById("engine-status"),
    engineStatusText: document.getElementById("engine-status-text"),
    openOutputsBtn: document.getElementById("open-outputs-btn"),

    textInput: document.getElementById("text-input"),
    txtUpload: document.getElementById("txt-upload"),
    clearBtn: document.getElementById("clear-btn"),
    sampleChips: document.getElementById("sample-chips"),
    charCount: document.getElementById("char-count"),
    wordCount: document.getElementById("word-count"),
    estDuration: document.getElementById("est-duration"),

    previewBtn: document.getElementById("preview-btn"),
    generateBtn: document.getElementById("generate-btn"),
    generateSpinner: document.getElementById("generate-spinner"),
    generateIcon: document.getElementById("generate-icon"),
    generateLabel: document.getElementById("generate-label"),

    feedbackBox: document.getElementById("feedback-box"),
    previewPanel: document.getElementById("preview-panel"),
    previewText: document.getElementById("preview-text"),
    previewWarnings: document.getElementById("preview-warnings"),
    closePreviewBtn: document.getElementById("close-preview-btn"),

    outputCard: document.getElementById("output-card"),
    outputFilename: document.getElementById("output-filename"),
    outputStats: document.getElementById("output-stats"),
    downloadLink: document.getElementById("download-link"),
    audioPlayer: document.getElementById("audio-player"),
    waveBadge: document.getElementById("wave-badge"),
    outputBadges: document.getElementById("output-badges"),
    outputNormalized: document.getElementById("output-normalized"),

    settingsForm: document.getElementById("settings-form"),
    formatHint: document.getElementById("format-hint"),
    romanisedSelect: document.getElementById("romanised-select"),
    speedSlider: document.getElementById("speed-slider"),
    speedOutput: document.getElementById("speed-output"),
    pauseSlider: document.getElementById("pause-slider"),
    pauseOutput: document.getElementById("pause-output"),
    stepsSlider: document.getElementById("steps-slider"),
    stepsOutput: document.getElementById("steps-output"),
    tempSlider: document.getElementById("temp-slider"),
    tempOutput: document.getElementById("temp-output"),
    seedInput: document.getElementById("seed-input"),
    filenameInput: document.getElementById("filename-input"),
    normalizeVolCheckbox: document.getElementById("normalize-vol-checkbox"),
    resetBtn: document.getElementById("reset-btn"),

    historyCount: document.getElementById("history-count"),
    historyEmpty: document.getElementById("history-empty"),
    historyList: document.getElementById("history-list"),
    refreshHistoryBtn: document.getElementById("refresh-history-btn"),

    srAnnouncer: document.getElementById("sr-announcer"),
  };

  function announce(msg) {
    if (!els.srAnnouncer) return;
    els.srAnnouncer.textContent = "";
    requestAnimationFrame(() => {
      els.srAnnouncer.textContent = msg;
    });
  }

  function showFeedback(message, kind = "info") {
    if (!message) {
      els.feedbackBox.hidden = true;
      els.feedbackBox.textContent = "";
      return;
    }
    els.feedbackBox.className = `feedback-box ${kind}`;
    els.feedbackBox.textContent = message;
    els.feedbackBox.hidden = false;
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

  function voiceLabel(voice) {
    return voice === "male" ? "Male (পুরুষ)" : "Female (নারী)";
  }

  /* ---- Theme Toggle (follows modern color-scheme meta pattern) ---- */
  function getSystemDark() {
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function getRenderedScheme() {
    const content = els.metaColorScheme.content;
    if (content === "light" || content === "dark") return content;
    return getSystemDark() ? "dark" : "light";
  }

  function toggleTheme() {
    const target = getRenderedScheme() === "dark" ? "light" : "dark";
    const sysScheme = getSystemDark() ? "dark" : "light";
    if (target === sysScheme) {
      try { localStorage.removeItem(THEME_STORAGE_KEY); } catch (_) {}
      els.metaColorScheme.content = "light dark";
    } else {
      try { localStorage.setItem(THEME_STORAGE_KEY, target); } catch (_) {}
      els.metaColorScheme.content = target;
    }
  }

  window.addEventListener("storage", (e) => {
    if (e.key === THEME_STORAGE_KEY) {
      els.metaColorScheme.content = (e.newValue === "light" || e.newValue === "dark") ? e.newValue : "light dark";
    }
  });

  /* ---- Sliders & Form Persistence ---- */
  function syncSlider(slider, outputEl, formatFn, ariaFn) {
    slider.style.setProperty("--attr-min", slider.min || "0");
    slider.style.setProperty("--attr-max", slider.max || "100");
    slider.style.setProperty("--control-value", slider.value);
    const val = Number(slider.value);
    outputEl.textContent = formatFn(val);
    slider.setAttribute("aria-valuetext", ariaFn(val));
  }

  function syncAllSliders() {
    syncSlider(els.speedSlider, els.speedOutput, (v) => `${v.toFixed(2)}×`, (v) => `${v.toFixed(2)} times speed`);
    syncSlider(els.pauseSlider, els.pauseOutput, (v) => `${Math.round(v)} ms`, (v) => `${Math.round(v)} milliseconds`);
    syncSlider(els.stepsSlider, els.stepsOutput, (v) => `${Math.round(v)}`, (v) => `${Math.round(v)} Euler steps`);
    syncSlider(els.tempSlider, els.tempOutput, (v) => v.toFixed(2), (v) => v.toFixed(2));
    updateEditorStats();
  }

  function getSelectedRadio(name, fallback) {
    const el = els.settingsForm.querySelector(`input[name="${name}"]:checked`);
    return el ? el.value : fallback;
  }

  function setSelectedRadio(name, value) {
    const el = els.settingsForm.querySelector(`input[name="${name}"][value="${CSS.escape(value)}"]`);
    if (el && !el.disabled) el.checked = true;
  }

  function savePrefs() {
    const prefs = {
      voice: getSelectedRadio("voice", "female"),
      format: getSelectedRadio("format", "wav"),
      romanised: els.romanisedSelect.value,
      speed: els.speedSlider.value,
      pause_ms: els.pauseSlider.value,
      steps: els.stepsSlider.value,
      temperature: els.tempSlider.value,
      normalize_volume: els.normalizeVolCheckbox.checked,
    };
    try { localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(prefs)); } catch (_) {}
  }

  function loadPrefs() {
    try {
      const raw = localStorage.getItem(PREFS_STORAGE_KEY);
      if (!raw) return;
      const p = JSON.parse(raw);
      if (p.voice) setSelectedRadio("voice", p.voice);
      if (p.format) setSelectedRadio("format", p.format);
      if (p.romanised) els.romanisedSelect.value = p.romanised;
      if (p.speed) els.speedSlider.value = p.speed;
      if (p.pause_ms) els.pauseSlider.value = p.pause_ms;
      if (p.steps) els.stepsSlider.value = p.steps;
      if (p.temperature) els.tempSlider.value = p.temperature;
      if (typeof p.normalize_volume === "boolean") els.normalizeVolCheckbox.checked = p.normalize_volume;
    } catch (_) {}
  }

  function resetDefaults() {
    const d = (state.info && state.info.defaults) || {};
    setSelectedRadio("voice", d.voice || "female");
    setSelectedRadio("format", d.format || "wav");
    els.romanisedSelect.value = d.romanised || "off";
    els.speedSlider.value = String(d.speed ?? 1.0);
    els.pauseSlider.value = String(d.pause_ms ?? 150);
    els.stepsSlider.value = String(d.steps ?? 4);
    els.tempSlider.value = String(d.temperature ?? 0.667);
    els.normalizeVolCheckbox.checked = d.normalize_volume !== false;
    els.seedInput.value = "";
    els.filenameInput.value = "";
    syncAllSliders();
    savePrefs();
    showFeedback("Voice settings reset to defaults.", "info");
  }

  /* ---- Editor Stats ---- */
  function updateEditorStats() {
    const text = els.textInput.value;
    const maxChars = (state.info && state.info.limits && state.info.limits.max_chars) || 15000;
    const chars = text.length;
    const words = text.trim() ? text.trim().split(/\s+/).length : 0;
    const speed = Math.max(0.5, Number(els.speedSlider.value) || 1.0);
    // Rough Bengali speaking estimate (~13.5 chars/sec at 1.0x speed).
    const estSec = chars ? Math.max(0.5, (text.trim().length / 13.5) / speed) : 0;

    els.charCount.textContent = `${chars.toLocaleString()} / ${maxChars.toLocaleString()} chars`;
    els.wordCount.textContent = `${words.toLocaleString()} ${words === 1 ? "word" : "words"}`;
    els.estDuration.textContent = `~${formatDuration(estSec)} audio`;
  }

  /* ---- Player & Output Card ---- */
  function displayOutput(entry, autoPlay = false) {
    state.currentFilename = entry.filename;
    els.outputCard.hidden = false;
    els.outputFilename.textContent = entry.filename;

    const speedFactor = entry.rtf > 0 ? `${(1 / entry.rtf).toFixed(1)}× realtime` : "";
    const parts = [
      `${formatDuration(entry.duration_s)} audio`,
      `Generated in ${entry.gen_s.toFixed(2)}s${speedFactor ? ` (${speedFactor})` : ""}`,
      formatBytes(entry.size_bytes),
    ];
    els.outputStats.textContent = parts.join(" · ");

    els.downloadLink.href = entry.download_url;
    els.downloadLink.setAttribute("download", entry.filename);

    els.outputBadges.innerHTML = "";
    const tags = [
      voiceLabel(entry.voice),
      entry.format.toUpperCase(),
      `${entry.sample_rate / 1000} kHz`,
      `${Number(entry.speed).toFixed(2)}× speed`,
      `${entry.steps} steps`,
    ];
    if (entry.romanised && entry.romanised !== "off") {
      tags.push(`Banglish: ${entry.romanised}`);
    }
    if (entry.seed !== null && entry.seed !== undefined) {
      tags.push(`Seed: ${entry.seed}`);
    }
    for (const t of tags) {
      const span = document.createElement("span");
      span.className = "meta-tag";
      span.textContent = t;
      els.outputBadges.appendChild(span);
    }

    els.outputNormalized.textContent = entry.normalized || entry.text || "";

    const url = `${entry.url}?t=${encodeURIComponent(entry.created_at || Date.now())}`;
    if (els.audioPlayer.getAttribute("src") !== url) {
      els.audioPlayer.src = url;
      els.audioPlayer.load();
    }
    if (autoPlay) {
      els.audioPlayer.play().catch(() => {});
    }

    highlightActiveHistoryItem();
  }

  /* ---- History ---- */
  function highlightActiveHistoryItem() {
    for (const li of els.historyList.querySelectorAll(".history-item")) {
      li.classList.toggle("is-active", li.dataset.filename === state.currentFilename);
    }
  }

  function renderHistory() {
    els.historyCount.textContent = String(state.history.length);
    els.historyEmpty.hidden = state.history.length > 0;
    els.historyList.innerHTML = "";

    for (const item of state.history) {
      const li = document.createElement("li");
      li.className = "history-item";
      li.dataset.filename = item.filename;
      if (item.filename === state.currentFilename) li.classList.add("is-active");

      const copy = document.createElement("div");
      copy.className = "history-copy";

      const pText = document.createElement("p");
      pText.className = "history-text";
      pText.setAttribute("lang", "bn");
      pText.textContent = item.text_preview || item.text || item.filename;

      const pMeta = document.createElement("p");
      pMeta.className = "history-meta";
      const created = item.created_at ? new Date(item.created_at).toLocaleString() : "";
      pMeta.textContent = `${voiceLabel(item.voice)} · ${item.format.toUpperCase()} · ${formatDuration(item.duration_s)} · ${formatBytes(item.size_bytes)}${created ? ` · ${created}` : ""}`;

      copy.append(pText, pMeta);

      const actions = document.createElement("div");
      actions.className = "history-actions";

      const playBtn = document.createElement("button");
      playBtn.type = "button";
      playBtn.className = "btn btn-secondary btn-sm";
      playBtn.textContent = "Play";
      playBtn.addEventListener("click", () => {
        displayOutput(item, true);
        els.outputCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });

      const loadBtn = document.createElement("button");
      loadBtn.type = "button";
      loadBtn.className = "btn btn-ghost btn-sm";
      loadBtn.textContent = "Use text";
      loadBtn.addEventListener("click", () => {
        els.textInput.value = item.text || "";
        if (item.romanised) els.romanisedSelect.value = item.romanised;
        updateEditorStats();
        els.textInput.focus();
        showFeedback("Loaded text back into editor.", "info");
      });

      const dl = document.createElement("a");
      dl.className = "btn btn-ghost btn-sm";
      dl.href = item.download_url;
      dl.setAttribute("download", item.filename);
      dl.textContent = "Download";

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-danger-ghost btn-sm";
      const isConfirming = state.confirmDeleteFile === item.filename;
      delBtn.textContent = isConfirming ? "Confirm delete" : "Delete";
      delBtn.addEventListener("click", () => handleDelete(item.filename));

      actions.append(playBtn, loadBtn, dl, delBtn);
      li.append(copy, actions);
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
      clearTimeout(state.confirmTimer);
      state.confirmTimer = setTimeout(() => {
        state.confirmDeleteFile = null;
        renderHistory();
      }, 4000);
      renderHistory();
      return;
    }

    state.confirmDeleteFile = null;
    clearTimeout(state.confirmTimer);
    try {
      const res = await fetch(`/api/history/${encodeURIComponent(filename)}`, { method: "DELETE" });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        showFeedback(err.error || "Could not delete file.", "error");
        return;
      }
      if (state.currentFilename === filename) {
        state.currentFilename = null;
        els.audioPlayer.pause();
        els.audioPlayer.removeAttribute("src");
        els.audioPlayer.load();
        els.outputCard.hidden = true;
      }
      await fetchHistory();
      showFeedback(`Deleted ${filename}.`, "info");
      announce(`Deleted ${filename}`);
    } catch (err) {
      showFeedback(`Delete failed: ${err.message}`, "error");
    }
  }

  /* ---- API Actions ---- */
  function setGenerating(active) {
    state.generating = active;
    els.generateBtn.disabled = active;
    els.previewBtn.disabled = active;
    els.generateSpinner.hidden = !active;
    els.generateIcon.hidden = active;
    els.generateLabel.textContent = active ? "Generating…" : "Generate speech";
  }

  async function handlePreview() {
    const text = els.textInput.value.trim();
    if (!text) {
      showFeedback("Enter some text first to preview how it will be spoken.", "warn");
      els.textInput.focus();
      return;
    }
    showFeedback("");
    els.previewBtn.disabled = true;
    try {
      const res = await fetch("/api/preview-text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, romanised: els.romanisedSelect.value }),
      });
      const data = await res.json();
      if (!res.ok) {
        showFeedback(data.error || "Preview failed.", "error");
        return;
      }
      els.previewText.textContent = data.normalized || "(no speakable Bengali text)";
      if (data.warnings && data.warnings.length > 0) {
        els.previewWarnings.textContent = data.warnings.join(" • ");
        els.previewWarnings.hidden = false;
      } else {
        els.previewWarnings.hidden = true;
      }
      els.previewPanel.hidden = false;
    } catch (err) {
      showFeedback(`Could not preview text: ${err.message}`, "error");
    } finally {
      els.previewBtn.disabled = false;
    }
  }

  async function handleGenerate() {
    if (state.generating) return;
    const text = els.textInput.value.trim();
    if (!text) {
      showFeedback("Please enter or import some Bengali text first.", "warn");
      els.textInput.focus();
      return;
    }

    const rawSeed = els.seedInput.value.trim();
    const payload = {
      text,
      voice: getSelectedRadio("voice", "female"),
      format: getSelectedRadio("format", "wav"),
      romanised: els.romanisedSelect.value,
      speed: Number(els.speedSlider.value),
      pause_ms: Number(els.pauseSlider.value),
      steps: Number(els.stepsSlider.value),
      temperature: Number(els.tempSlider.value),
      normalize_volume: els.normalizeVolCheckbox.checked,
      seed: rawSeed === "" ? null : Number(rawSeed),
      filename: els.filenameInput.value.trim(),
    };

    showFeedback("");
    setGenerating(true);
    announce("Generating Bengali speech…");

    try {
      const res = await fetch("/api/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showFeedback(data.error || "Generation failed.", "error");
        announce(data.error || "Generation failed");
        return;
      }

      displayOutput(data, true);
      state.history = [data, ...state.history.filter((i) => i.filename !== data.filename)];
      renderHistory();

      if (data.warnings && data.warnings.length > 0) {
        showFeedback(`Audio saved (${data.filename}). Note: ${data.warnings.join(" • ")}`, "warn");
      } else {
        showFeedback(`Generated ${data.filename} (${formatDuration(data.duration_s)} audio in ${data.gen_s.toFixed(2)}s).`, "info");
      }
      announce(`Generated ${data.filename}, ${formatDuration(data.duration_s)} audio ready.`);
    } catch (err) {
      showFeedback(`Network error reaching local server: ${err.message}`, "error");
      announce("Error reaching local server");
    } finally {
      setGenerating(false);
    }
  }

  async function handleFileUpload(event) {
    const file = event.target.files && event.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch("/api/upload-txt", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        showFeedback(data.error || "Could not import file.", "error");
        return;
      }
      els.textInput.value = data.text || "";
      updateEditorStats();
      showFeedback(`Imported ${data.filename} (${data.chars.toLocaleString()} characters).`, "info");
      els.textInput.focus();
    } catch (err) {
      showFeedback(`Import failed: ${err.message}`, "error");
    } finally {
      event.target.value = "";
    }
  }

  async function handleOpenOutputs() {
    try {
      const res = await fetch("/api/open-outputs", { method: "POST" });
      const data = await res.json();
      if (!res.ok) {
        showFeedback(data.error || "Could not open outputs folder.", "error");
      } else {
        showFeedback(`Opened outputs folder: ${data.path}`, "info");
      }
    } catch (err) {
      showFeedback(`Could not open folder: ${err.message}`, "error");
    }
  }

  /* ---- Initialization ---- */
  function renderSamples(samples) {
    els.sampleChips.innerHTML = "";
    for (const s of samples || []) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.textContent = s.label;
      btn.addEventListener("click", () => {
        els.textInput.value = s.text;
        els.romanisedSelect.value = s.romanised || "off";
        updateEditorStats();
        savePrefs();
        els.textInput.focus();
      });
      els.sampleChips.appendChild(btn);
    }
  }

  async function loadInfo() {
    try {
      const res = await fetch("/api/info");
      const info = await res.json();
      state.info = info;

      if (info.ready) {
        els.engineStatus.classList.remove("is-error");
        els.engineStatusText.textContent = `Offline · ONNX (${info.threads} threads)`;
      } else {
        els.engineStatus.classList.add("is-error");
        els.engineStatusText.textContent = "Model missing";
        showFeedback("Local model files are missing. Run download_model.py once.", "error");
      }

      const available = new Set(info.formats || ["wav"]);
      for (const radio of els.settingsForm.querySelectorAll('input[name="format"]')) {
        radio.disabled = !available.has(radio.value);
      }
      if (!info.ffmpeg_available) {
        setSelectedRadio("format", "wav");
        els.formatHint.textContent = "WAV output ready. Install FFmpeg to enable MP3/OGG.";
      }

      if (info.limits && info.limits.max_chars) {
        els.textInput.maxLength = info.limits.max_chars;
      }

      renderSamples(info.samples);
      loadPrefs();
      // Ensure selected format is actually available.
      const chosenFmt = getSelectedRadio("format", info.defaults.format || "wav");
      if (!available.has(chosenFmt)) {
        setSelectedRadio("format", info.defaults.format || "wav");
      }
      syncAllSliders();
    } catch (err) {
      els.engineStatus.classList.add("is-error");
      els.engineStatusText.textContent = "Server offline";
      showFeedback(`Could not connect to local server: ${err.message}`, "error");
    }
  }

  /* ---- Wire Events ---- */
  els.themeToggle.addEventListener("click", toggleTheme);
  els.openOutputsBtn.addEventListener("click", handleOpenOutputs);
  els.clearBtn.addEventListener("click", () => {
    els.textInput.value = "";
    els.previewPanel.hidden = true;
    showFeedback("");
    updateEditorStats();
    els.textInput.focus();
  });
  els.txtUpload.addEventListener("change", handleFileUpload);
  els.textInput.addEventListener("input", updateEditorStats);
  els.textInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      handleGenerate();
    }
  });

  els.previewBtn.addEventListener("click", handlePreview);
  els.closePreviewBtn.addEventListener("click", () => { els.previewPanel.hidden = true; });
  els.generateBtn.addEventListener("click", handleGenerate);
  els.resetBtn.addEventListener("click", resetDefaults);
  els.refreshHistoryBtn.addEventListener("click", fetchHistory);

  for (const slider of [els.speedSlider, els.pauseSlider, els.stepsSlider, els.tempSlider]) {
    slider.addEventListener("input", () => {
      syncAllSliders();
      savePrefs();
    });
  }
  els.settingsForm.addEventListener("change", savePrefs);

  els.audioPlayer.addEventListener("play", () => els.waveBadge.classList.add("is-playing"));
  els.audioPlayer.addEventListener("pause", () => els.waveBadge.classList.remove("is-playing"));
  els.audioPlayer.addEventListener("ended", () => els.waveBadge.classList.remove("is-playing"));

  loadInfo().then(fetchHistory);
})();
