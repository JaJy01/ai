const conversation = document.querySelector("#conversation");
const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector("#sidebar-toggle");
const sidebarClose = document.querySelector("#sidebar-close");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const sidebarResizer = document.querySelector("#sidebar-resizer");
const sidebarClockTime = document.querySelector("#sidebar-clock-time");
const sidebarClockDate = document.querySelector("#sidebar-clock-date");
const sidebarWeather = document.querySelector("#sidebar-weather");
const sidebarWeatherTemperature = document.querySelector("#sidebar-weather-temperature");
const sidebarWeatherDetail = document.querySelector("#sidebar-weather-detail");
const mobileSidebarQuery = window.matchMedia("(max-width: 820px)");
const tabletWindowQuery = window.matchMedia("(max-width: 1366px) and (any-pointer: coarse)");
const welcome = document.querySelector("#welcome");
const chatForm = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const commandMenu = document.querySelector("#command-menu");
const modeChip = document.querySelector("#mode-chip");
const modeChipLabel = document.querySelector("#mode-chip-label");
const settingsOverlay = document.querySelector("#settings-overlay");
const settingsForm = document.querySelector("#settings-form");
const settingsError = document.querySelector("#settings-error");
const settingsSave = document.querySelector("#settings-save");
const settingsTabs = [...document.querySelectorAll("[data-settings-tab]")];
const settingsPanels = document.querySelector(".settings-panels");
const settingsFilter = document.querySelector("#settings-filter");
const settingsToggleButton = document.querySelector(".settings-button");
const compactionStatus = document.querySelector("#chat-compaction-status");
const autoCompactInput = document.querySelector("#auto-compact");
const autoCompactThresholdInput = document.querySelector("#auto-compact-threshold");
const userList = document.querySelector("#user-list");
const usersStatus = document.querySelector("#users-status");
const userUsernameInput = document.querySelector("#user-username");
const userPasswordInput = document.querySelector("#user-password");
const userRoleSelect = document.querySelector("#user-role");
const userPermissionsBox = document.querySelector("#user-permissions");
const userSaveButton = document.querySelector("#user-save");
const userResetButton = document.querySelector("#user-reset");
const userFormTitle = document.querySelector("#user-form-title");
const userFormHelp = document.querySelector("#user-form-help");
const telegramStatus = document.querySelector("#telegram-status");
const telegramTokenInput = document.querySelector("#telegram-token");
const telegramConnectButton = document.querySelector("#telegram-connect");
const telegramPairButton = document.querySelector("#telegram-pair");
const telegramDisconnectButton = document.querySelector("#telegram-disconnect");
const telegramPairCode = document.querySelector("#telegram-pair-code");
const telegramReminderEnabled = document.querySelector("#telegram-reminder-enabled");
const telegramReminderTime = document.querySelector("#telegram-reminder-time");
const telegramReminderSave = document.querySelector("#telegram-reminder-save");
const googleCalendarStatus = document.querySelector("#google-calendar-status");
const googleClientIdInput = document.querySelector("#google-client-id");
const googleClientSecretInput = document.querySelector("#google-client-secret");
const googleCalendarIdInput = document.querySelector("#google-calendar-id");
const googleCalendarSaveButton = document.querySelector("#google-calendar-save");
const googleCalendarConnectButton = document.querySelector("#google-calendar-connect");
const googleCalendarDisconnectButton = document.querySelector("#google-calendar-disconnect");
const googleCalendarRedirectHelp = document.querySelector("#google-redirect-help");
const apiStatus = document.querySelector("#api-status");
const apiEnabledInput = document.querySelector("#api-enabled");
const apiKeyNameInput = document.querySelector("#api-key-name");
const apiKeyCreateButton = document.querySelector("#api-key-create");
const apiKeySecret = document.querySelector("#api-key-secret");
const apiKeyValue = document.querySelector("#api-key-value");
const apiKeyCopyButton = document.querySelector("#api-key-copy");
const apiKeyList = document.querySelector("#api-key-list");
const providerSelect = document.querySelector("#provider");
const modelInput = document.querySelector("#model");
const modelHelp = document.querySelector("#model-help");
const modelInUse = document.querySelector("#model-in-use");
const nokkModelSelect = document.querySelector("#nokk-model-select");
const modelTip = document.querySelector("#model-tip");
const modelSource = document.querySelector("#model-source");
const modelSaveButton = document.querySelector("#model-save");
const modelRefreshButton = document.querySelector("#model-refresh");
const modelFeedback = document.querySelector("#model-feedback");
const welcomeModelTip = document.querySelector("#welcome-model-tip");
const systemPromptInput = document.querySelector("#system-prompt");
const apiKeyHelp = document.querySelector("#api-key-help");
const apiKeyInput = document.querySelector("#api-key");
const baseUrlInput = document.querySelector("#base-url");
const baseUrlLabel = document.querySelector("#base-url-label");
const baseUrlHelp = document.querySelector("#base-url-help");
const terminalEnabledInput = document.querySelector("#terminal-enabled");
const approvalModeSelect = document.querySelector("#approval-mode");
const approvalTimeoutInput = document.querySelector("#approval-timeout");
const workspaceInput = document.querySelector("#workspace");
const pageTitle = document.querySelector("#page-title");
const CHAT_TITLE_MAX_WORDS = 6;
const CHAT_TITLE_MAX_CHARS = 42;
const CHAT_TITLE_FILLERS = new Set([
  "ciao", "salve", "buongiorno", "buonasera", "buonanotte", "ehi", "hey",
  "hello", "hi", "aiuto", "help", "scusa", "scusami", "grazie", "ok", "okay",
  "test", "prova", "domanda", "aspetta", "senti", "nuova chat",
  "una nuova conversazione", "conversazione",
]);
const CHAT_TITLE_OPENERS = [
  "mi puoi", "mi potresti", "potresti", "puoi", "sapresti", "sai",
  "vorrei", "volevo", "mi servirebbe", "ho bisogno di", "aiutami a",
  "aiutami", "per favore", "gentilmente", "come posso", "come faccio a",
  "come si fa a", "spiegami", "dimmi", "can you", "could you",
  "i want to", "i'd like to", "help me", "how do i", "please",
];
const CHAT_TITLE_CONNECTORS = new Set([
  "e", "o", "ma", "che", "di", "a", "il", "lo", "la", "i", "gli", "le",
  "un", "uno", "una", "con", "per", "su", "in", "da", "al", "allo", "alla",
  "ai", "agli", "alle", "del", "dello", "della", "dei", "degli", "delle",
  "nel", "nello", "nella", "nei", "negli", "nelle", "sul", "sullo", "sulla",
  "sui", "sugli", "sulle", "dal", "dallo", "dalla", "dai", "dagli", "dalle",
  "più", "anche", "come", "quando", "mentre", "perché", "and", "or", "the",
  "a", "an", "of", "to", "for", "with", "about",
]);

function cleanChatTitleText(text) {
  return String(text || "")
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/!?\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/[`*_>#|]/g, " ")
    .replace(/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{FE0F}]/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildChatTitle(text) {
  let cleaned = cleanChatTitleText(text);
  cleaned = cleaned.replace(/^\/[a-z0-9_-]+\s*/i, "");
  if (!cleaned) return "";
  let sentence = cleaned.split(/[.!?;]\s|\n/)[0].trim();
  sentence = sentence.replace(/^[\s"“”'’(¿¡\-–—]+/, "");
  let words = sentence.split(" ").filter(Boolean);
  let trimmed = true;
  while (trimmed && words.length) {
    trimmed = false;
    const head = words.join(" ").toLocaleLowerCase("it");
    for (const opener of CHAT_TITLE_OPENERS) {
      if (head === opener) {
        words = [];
        trimmed = true;
        break;
      }
      if (head.startsWith(`${opener} `)) {
        words = words.slice(opener.split(" ").length);
        trimmed = true;
        break;
      }
    }
  }
  const complete = words.slice(0, CHAT_TITLE_MAX_WORDS);
  let title = complete.join(" ");
  if (title.length > CHAT_TITLE_MAX_CHARS) {
    title = title.slice(0, CHAT_TITLE_MAX_CHARS + 1);
    title = title.slice(0, Math.max(0, title.lastIndexOf(" ")));
  }
  let pieces = title.split(" ").filter(Boolean);
  while (pieces.length > 1) {
    const last = pieces[pieces.length - 1].toLocaleLowerCase("it");
    if (!CHAT_TITLE_CONNECTORS.has(last)) break;
    pieces.pop();
  }
  title = pieces.join(" ")
    .replace(/[\s,;:.!?"'“”()\-–—…]+$/g, "")
    .trim();
  if (title.length < 3) return "";
  const cased = pieces.map((word) => {
    if (word.length > 2 && word === word.toLocaleUpperCase("it")) {
      return word.charAt(0) + word.slice(1).toLocaleLowerCase("it");
    }
    return word;
  }).join(" ");
  const result = cased.replace(/[\s,;:.!?"'“”()\-–—…]+$/g, "").trim();
  return result.charAt(0).toLocaleUpperCase("it") + result.slice(1);
}

function isGenericChatTitle(title) {
  const value = String(title || "")
    .toLocaleLowerCase("it")
    .replace(/[.!?…]+$/g, "")
    .trim();
  if (value.length < 4) return true;
  return CHAT_TITLE_FILLERS.has(value);
}

function summarizeChatTitle(text, topicText = "") {
  const fromMessage = buildChatTitle(text);
  if (fromMessage && !isGenericChatTitle(fromMessage)) return fromMessage;
  const fromTopic = buildChatTitle(topicText);
  if (fromTopic && !isGenericChatTitle(fromTopic)) return fromTopic;
  return "Nuova chat";
}
const connectionLabel = document.querySelector("#connection-label");
const newChatButton = document.querySelector("#new-chat");
const welcomeSetup = document.querySelector("#welcome-setup");
const workflowsToggle = document.querySelector("#workflows-toggle");
const workflowPanel = document.querySelector("#workflow-panel");
const workflowList = document.querySelector("#workflow-list");
const workflowEmpty = document.querySelector("#workflow-empty");
const workflowOverlay = document.querySelector("#workflow-overlay");
const workflowForm = document.querySelector("#workflow-form");
const workflowNameInput = document.querySelector("#workflow-name");
const workflowPromptInput = document.querySelector("#workflow-prompt");
const workflowParametersInput = document.querySelector("#workflow-parameters");
const workflowError = document.querySelector("#workflow-error");
const workflowSave = document.querySelector("#workflow-save");
const workflowTitle = document.querySelector("#workflow-form-title");
const workflowScheduleEnabled = document.querySelector("#workflow-schedule-enabled");
const workflowScheduleTime = document.querySelector("#workflow-schedule-time");
const workflowDayInputs = [...document.querySelectorAll(".workflow-day input")];
const wakePhraseInput = document.querySelector("#wake-phrase");
const transcribeModelInput = document.querySelector("#transcribe-model");
const wakeWindowInput = document.querySelector("#wake-window");
const ttsAutoPlayInput = document.querySelector("#tts-auto-play");
const ttsVoiceSelect = document.querySelector("#tts-voice");
const ttsRateInput = document.querySelector("#tts-rate");
const ttsRateValue = document.querySelector("#tts-rate-value");
const ttsPitchInput = document.querySelector("#tts-pitch");
const ttsPitchValue = document.querySelector("#tts-pitch-value");
const ttsTestButton = document.querySelector("#tts-test");
const ttsTestStatus = document.querySelector("#tts-test-status");
const notificationsInput = document.querySelector("#notifications-enabled");
const alertsEnabledInput = document.querySelector("#alerts-enabled");
const briefingEnabledInput = document.querySelector("#briefing-enabled");
const briefingTimeInput = document.querySelector("#briefing-time");
const homeAssistantUrlInput = document.querySelector("#home-assistant-url");
const homeAssistantTokenInput = document.querySelector("#home-assistant-token");
const cicadaUrlInput = document.querySelector("#cicada-url");
const cicadaTokenInput = document.querySelector("#cicada-token");
const cicadaPlaylistsButton = document.querySelector("#cicada-playlists-load");
const cicadaPlaylistsStatus = document.querySelector("#cicada-playlists-status");
const cicadaPlaylistsList = document.querySelector("#cicada-playlists");
const circolariEnabledInput = document.querySelector("#circolari-enabled");
const circolariUrlInput = document.querySelector("#circolari-url");
const githubReportEnabledInput = document.querySelector("#github-report-enabled");
const githubReportDayInput = document.querySelector("#github-report-day");
const githubReportTimeInput = document.querySelector("#github-report-time");
const publicUrlInput = document.querySelector("#public-url");
const imageProviderSelect = document.querySelector("#image-provider");
const imageModelInput = document.querySelector("#image-model");
const imageModelHelp = document.querySelector("#image-model-help");
const imageBaseUrlInput = document.querySelector("#image-base-url");
const imageApiKeyInput = document.querySelector("#image-api-key");
const imageModelCheckButton = document.querySelector("#image-model-check");
const imageModelCheckStatus = document.querySelector("#image-model-check-status");
const imageModelList = document.querySelector("#image-model-list");
const environmentStatus = document.querySelector("#environment-status");
const environmentList = document.querySelector("#environment-list");
const environmentNameInput = document.querySelector("#environment-name");
const environmentValueInput = document.querySelector("#environment-value");
const environmentSaveButton = document.querySelector("#environment-save");
const alertsDiskInput = document.querySelector("#alerts-disk-percent");
const alertsMemoryInput = document.querySelector("#alerts-memory-percent");
const weatherEnabledInput = document.querySelector("#weather-enabled");
const weatherCityInput = document.querySelector("#weather-city");
const exportDataButton = document.querySelector("#export-data");
const updateStatus = document.querySelector("#update-status");
const updateChangelogList = document.querySelector("#update-changelog-list");
const securityStatus = document.querySelector("#security-status");
const securityUsername = document.querySelector("#security-username");
const securityPassword = document.querySelector("#security-password");
const securityPasswordConfirm = document.querySelector("#security-password-confirm");
const securitySave = document.querySelector("#security-save");
const securityDisable = document.querySelector("#security-disable");
const securityLogout = document.querySelector("#security-logout");
const securityLogoutAll = document.querySelector("#security-logout-all");
const securityLogins = document.querySelector("#security-logins");
const securityHelp = document.querySelector("#security-help");
const updateCheckButton = document.querySelector("#update-check");
const updateApplyButton = document.querySelector("#update-apply");
const updateRestartButton = document.querySelector("#update-restart");
const updateRollbackButton = document.querySelector("#update-rollback");
const updateOpenButton = document.querySelector("#update-open");
const fallbackProviderSelect = document.querySelector("#fallback-provider");
const fallbackModelInput = document.querySelector("#fallback-model");
const providerTestButton = document.querySelector("#provider-test");
const providerTestStatus = document.querySelector("#provider-test-status");
const dailyTokenBudgetInput = document.querySelector("#daily-token-budget");
const contextTokenBudgetInput = document.querySelector("#context-token-budget");
const activitySummary = document.querySelector("#activity-summary");
const activityList = document.querySelector("#activity-list");
const activityRefreshButton = document.querySelector("#activity-refresh");
const themeToggle = document.querySelector("#theme-toggle");
const themeSelect = document.querySelector("#theme-select");
const themeSwatches = document.querySelector("#theme-swatches");
const launcherOverlay = document.querySelector("#launcher-overlay");
const launcherInput = document.querySelector("#launcher-input");
const launcherResults = document.querySelector("#launcher-results");
const desktopWorkspace = document.querySelector("#desktop-workspace");
const appWindows = document.querySelector("#app-windows");
const windowDock = document.querySelector("#window-dock");
const fileInput = document.querySelector("#file-input");
const attachButton = document.querySelector("#attach-button");
const attachmentList = document.querySelector("#attachment-list");
const voiceStatus = document.querySelector("#voice-status");
const micToggle = document.querySelector("#mic-toggle");
const muteToggle = document.querySelector("#mute-toggle");
const wakeToggle = document.querySelector("#wake-toggle");
const SpeechRecognitionAPI = window.SpeechRecognition
  || window.webkitSpeechRecognition
  || null;
const messages = [];
let configured = false;
let sending = false;
let currentPendingRow = null;
let workflows = [];
let editingWorkflowId = null;
let voiceRecognition = null;
let voiceMode = null;
let aiMuted = false;
const AI_MUTED_KEY = "nokk-ai-muted";
const voiceInIframe = (() => {
  try {
    return window.self !== window.top;
  } catch {
    return true;
  }
})();

function normalizeWakeText(value) {
  return String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("it")
    .replace(/[^\p{L}\p{N}\s']/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function wakeTokenKey(value) {
  return normalizeWakeText(value)
    .replace(/[ck]+$/g, "k")
    .replace(/ck/g, "k")
    .replace(/k{2,}/g, "k")
    .replace(/ph/g, "f")
    .replace(/([bcdfghjklmnpqstvwxz])\1+/g, "$1")
    .replace(/^k(?=[bcdfghjklmnpqstvwxz])/, "");
}

function wakePhraseWords(phrase) {
  return normalizeWakeText(phrase).split(" ").filter(Boolean);
}

function editDistanceAtMostOne(left, right) {
  if (Math.abs(left.length - right.length) > 1) return false;
  let index = 0;
  while (index < left.length && index < right.length && left[index] === right[index]) {
    index += 1;
  }
  if (index === left.length && index === right.length) return true;
  if (left.length === right.length) {
    return left.slice(index + 1) === right.slice(index + 1);
  }
  return left.length > right.length
    ? left.slice(index + 1) === right.slice(index)
    : left.slice(index) === right.slice(index + 1);
}

function wakeWordMatches(spoken, phraseWord) {
  const heard = wakeTokenKey(spoken);
  const target = wakeTokenKey(phraseWord);
  if (!heard || !target) return false;
  if (heard === target) return true;
  // A made-up word ending in a hard sound comes back with an extra final vowel
  // or a different c/k spelling ("Nokk" -> "nokke", "nock", "knock").
  if (/k$/.test(target)) {
    if (wakeTokenKey(heard.replace(/[aeiou]$/, "")) === target) return true;
    if (target === "nok" && ["noc", "nock", "noke", "nokke"].includes(heard)) {
      return true;
    }
  }
  // Una parola lunga detta con un suono vicino non deve spegnere la wake word.
  if (target.length >= 4 && heard.length >= 4) {
    return editDistanceAtMostOne(heard, target);
  }
  return false;
}

function wakeMatchedWords(text, phrase) {
  const words = normalizeWakeText(text).split(" ").filter(Boolean);
  const phraseWords = wakePhraseWords(phrase);
  if (!words.length || !phraseWords.length) return -1;
  for (let start = 0; start + phraseWords.length <= words.length; start += 1) {
    let matched = true;
    for (let offset = 0; offset < phraseWords.length; offset += 1) {
      if (!wakeWordMatches(words[start + offset], phraseWords[offset])) {
        matched = false;
        break;
      }
    }
    if (matched) return start + phraseWords.length;
  }
  return -1;
}

function wakeCommandFrom(text, phrase) {
  const matchedWords = wakeMatchedWords(text, phrase);
  if (matchedWords < 0) return null;
  return String(text || "")
    .trim()
    .split(/\s+/)
    .slice(matchedWords)
    .join(" ")
    .replace(/^[\s,.:;!?-]+/, "")
    .trim();
}

const WAKE_CONFIRM_WORDS = new Set([
  "conferma", "conferme", "confermo", "confermate", "confermato",
]);

function wakeConfirmationIndex(text) {
  const words = normalizeWakeText(text).split(" ").filter(Boolean);
  return words.findIndex((word) => WAKE_CONFIRM_WORDS.has(word));
}

function wakeDictationText(text, phrase) {
  const command = wakeCommandFrom(text, phrase);
  if (!wakeDictating) {
    if (command === null) return null;
    wakeDictating = true;
    return command;
  }
  return command === null ? String(text || "").trim() : command;
}

function wakeDictationStep(spoken) {
  const text = String(spoken || "").trim();
  const confirmAt = wakeConfirmationIndex(text);
  const body = confirmAt >= 0
    ? text.split(/\s+/).filter(Boolean).slice(0, confirmAt).join(" ")
    : text;
  if (body) appendTranscript(body);
  if (confirmAt < 0) {
    setVoiceStatus("Ti ascolto: parla e poi di’ «conferma» per inviare.");
    return;
  }
  wakeDictating = false;
  if (!input.value.trim()) {
    setVoiceStatus("Non ho sentito nulla da inviare. Di’ di nuovo la wake word.");
    return;
  }
  setVoiceStatus("Invio il messaggio…");
  chatForm.requestSubmit();
}

function voiceAvailabilityProblem() {
  if (!nativeVoiceSupported && !audioRecordingSupported) {
    return "Questo browser non permette il microfono: usa Chrome o Safari aggiornato, in HTTPS.";
  }
  if (!window.isSecureContext) {
    return "Il microfono richiede una connessione sicura: apri NOKK in HTTPS o su localhost.";
  }
  return "";
}

let wakeListeningRequested = false;
let wakeDictating = false;
let wakeRestartTimer = null;
let wakeRetryCount = 0;
let speechActive = false;
let speechSafetyTimer = null;
let pendingAttachments = [];
let planner = { events: [], tasks: [] };
let taskFilter = "open";
let taskQuery = "";
let telegramAuthorizedChatCount = 0;
let telegramStatusTimer = null;
let launcherSelection = 0;
let visibleLauncherItems = [];
let windowZIndex = 5;
let calendarMonth = new Date(new Date().getFullYear(), new Date().getMonth(), 1);
let selectedCalendarDate = dateKey(new Date());
const openWindows = new Map();

function setSidebarOpen(open) {
  const monoSkin = document.documentElement.dataset.skin === "mono";
  const isOpen = Boolean(open) && (mobileSidebarQuery.matches || monoSkin);
  document.body.classList.toggle("sidebar-open", isOpen);
  sidebarToggle.setAttribute("aria-expanded", String(isOpen));
  sidebarBackdrop.hidden = !isOpen;
}

const SIDEBAR_WIDTH_KEY = "nokk-sidebar-width";
const SIDEBAR_MIN_WIDTH = 220;
const SIDEBAR_MAX_WIDTH = 460;
const SIDEBAR_DEFAULT_WIDTH = 252;

function sidebarWidth(value) {
  const width = Number(value);
  if (!Number.isFinite(width)) return SIDEBAR_DEFAULT_WIDTH;
  return Math.round(Math.min(SIDEBAR_MAX_WIDTH, Math.max(SIDEBAR_MIN_WIDTH, width)));
}

function applySidebarWidth(value, persist = false) {
  const width = sidebarWidth(value);
  sidebar.style.setProperty("--sidebar-width", `${width}px`);
  sidebarResizer.setAttribute("aria-valuenow", String(width));
  if (persist) {
    try {
      localStorage.setItem(SIDEBAR_WIDTH_KEY, String(width));
    } catch (error) {
      console.warn("Preferenza larghezza menu non disponibile:", error);
    }
  }
  return width;
}

try {
  const savedSidebarWidth = localStorage.getItem(SIDEBAR_WIDTH_KEY);
  if (savedSidebarWidth !== null) applySidebarWidth(savedSidebarWidth);
} catch (error) {
  console.warn("Preferenza larghezza menu non disponibile:", error);
}

let sidebarDragging = false;

sidebarResizer.addEventListener("pointerdown", (event) => {
  if (mobileSidebarQuery.matches || event.button !== 0) return;
  event.preventDefault();
  const startX = event.clientX;
  const startWidth = sidebar.getBoundingClientRect().width;
  sidebarDragging = true;
  document.body.classList.add("sidebar-resizing");

  const move = (moveEvent) => {
    if (!sidebarDragging) return;
    applySidebarWidth(startWidth + moveEvent.clientX - startX);
  };
  const stop = () => {
    if (!sidebarDragging) return;
    sidebarDragging = false;
    document.body.classList.remove("sidebar-resizing");
    window.removeEventListener("pointermove", move);
    window.removeEventListener("pointerup", stop);
    window.removeEventListener("pointercancel", stop);
    applySidebarWidth(sidebar.getBoundingClientRect().width, true);
  };

  window.addEventListener("pointermove", move);
  window.addEventListener("pointerup", stop);
  window.addEventListener("pointercancel", stop);
});

sidebarResizer.addEventListener("keydown", (event) => {
  if (mobileSidebarQuery.matches) return;
  const current = sidebar.getBoundingClientRect().width;
  let next = null;
  if (event.key === "ArrowLeft") next = current - 16;
  else if (event.key === "ArrowRight") next = current + 16;
  else if (event.key === "Home") next = SIDEBAR_MIN_WIDTH;
  else if (event.key === "End") next = SIDEBAR_MAX_WIDTH;
  if (next === null) return;
  event.preventDefault();
  applySidebarWidth(next, true);
});

sidebarResizer.addEventListener("dblclick", () => {
  if (!mobileSidebarQuery.matches) {
    applySidebarWidth(SIDEBAR_DEFAULT_WIDTH, true);
  }
});

const sidebarClockFormatter = new Intl.DateTimeFormat("it-IT", {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

function updateSidebarClock() {
  const now = new Date();
  sidebarClockTime.textContent = now.toLocaleTimeString("it-IT", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  sidebarClockTime.dateTime = now.toISOString();
  sidebarClockDate.textContent = sidebarClockFormatter.format(now);
}

updateSidebarClock();
window.setInterval(updateSidebarClock, 1000);

const textFileExtensions = new Set([
  ".txt", ".md", ".csv", ".json", ".log", ".py", ".js", ".ts",
  ".html", ".css", ".xml", ".yaml", ".yml", ".toml", ".ini", ".sql",
  ".sh",
]);
const imageMimeTypes = {
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".gif": "image/gif",
};
const MediaRecorderAPI = window.MediaRecorder || null;
const audioRecordingSupported = Boolean(
  MediaRecorderAPI && navigator.mediaDevices && navigator.mediaDevices.getUserMedia,
);
const nativeVoiceSupported = Boolean(SpeechRecognitionAPI);
const maxUploadBytes = 4 * 1024 * 1024;
const maxAttachmentsPerMessage = 22;
const maxImagesPerMessage = 20;
const maxAttachmentBytes = 40 * 1024 * 1024;

const providerDefaults = {
  openai: "gpt-4o-mini",
  anthropic: "claude-3-5-haiku-latest",
  google: "gemini-2.0-flash",
  mistral: "mistral-small-latest",
  groq: "llama-3.3-70b-versatile",
  deepseek: "deepseek-chat",
  xai: "grok-2-latest",
  openrouter: "openrouter/free",
  custom: "",
  ollama: "llama3.2",
};

const providerLabels = {
  openai: "OpenAI",
  anthropic: "Anthropic",
  google: "Google Gemini",
  mistral: "Mistral AI",
  groq: "Groq",
  deepseek: "DeepSeek",
  xai: "xAI (Grok)",
  openrouter: "OpenRouter gratuito",
  custom: "API compatibile OpenAI",
  ollama: "Ollama",
};

let configuredProviders = new Set();
let savedModels = {};

function apiKeyPlaceholder(provider) {
  if (provider === "ollama") return "Non richiesta: Ollama gira in locale";
  return configuredProviders.has(provider)
    ? "Chiave salvata per questo provider · lascia vuoto per mantenerla"
    : "Incolla la chiave API";
}

function modelForProvider(provider) {
  if (provider === "openrouter") return providerDefaults.openrouter;
  return savedModels[provider] || providerDefaults[provider] || "";
}

const imageProviderDefaults = {
  openai: {
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-image-1",
    help: "Modello OpenAI per le immagini. Lascia vuoto per disattivare la generazione immagini.",
  },
  xkiro: {
    baseUrl: "https://api.xkiro.com/v1",
    model: "sensenova/sensenova-u1.5-lite",
    help: "Modelli Xkiro: sensenova/sensenova-u1.5-lite (gratuito) oppure openai/gpt-image-2.5. La generazione è asincrona: NOKK attende il risultato.",
  },
  custom: {
    help: "Il modello deve accettare POST /images/generations sull'endpoint indicato. Lascia vuoto per disattivare la generazione immagini.",
  },
};

function syncImageProvider() {
  const baseUrl = imageBaseUrlInput.value.trim().toLowerCase();
  if (baseUrl.includes("xkiro.com")) imageProviderSelect.value = "xkiro";
  else if (!baseUrl || baseUrl.includes("api.openai.com")) imageProviderSelect.value = "openai";
  else imageProviderSelect.value = "custom";
  if (imageModelHelp) imageModelHelp.textContent = imageProviderDefaults[imageProviderSelect.value].help;
}

function clearImageModelCheck() {
  imageModelCheckStatus.textContent = "";
  imageModelList.replaceChildren();
}

function applyImageProvider(provider) {
  const defaults = imageProviderDefaults[provider];
  if (defaults?.baseUrl) imageBaseUrlInput.value = defaults.baseUrl;
  if (defaults?.model) imageModelInput.value = defaults.model;
  if (imageModelHelp) imageModelHelp.textContent = defaults?.help || imageProviderDefaults.custom.help;
  clearImageModelCheck();
}

function renderImageModels(result) {
  const models = Array.isArray(result?.models) ? result.models : [];
  imageModelList.replaceChildren();
  if (!models.length) {
    imageModelCheckStatus.textContent = "Il provider non ha restituito modelli immagine.";
    return;
  }
  for (const model of models) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = model.name && model.name !== model.id
      ? `${model.name} · ${model.id}`
      : model.id;
    const use = document.createElement("button");
    use.type = "button";
    use.className = "telegram-action";
    use.textContent = "Usa";
    use.addEventListener("click", () => {
      imageModelInput.value = model.id;
      syncImageProvider();
      imageModelCheckStatus.textContent = `Modello selezionato: ${model.id}. Salva per applicarlo.`;
    });
    item.append(name, use);
    imageModelList.append(item);
  }
  imageModelCheckStatus.textContent = `${models.length} modelli immagine disponibili.`;
}

function updateProviderFields() {
  const provider = providerSelect.value;
  const isOpenRouter = provider === "openrouter";
  const isCustom = provider === "custom";
  const isOllama = provider === "ollama";
  modelInput.value = modelForProvider(provider);
  modelInput.readOnly = isOpenRouter;
  if (isOllama) modelInput.setAttribute("list", "ollama-models");
  else modelInput.removeAttribute("list");
  baseUrlLabel.hidden = !isCustom;
  baseUrlInput.hidden = !isCustom;
  baseUrlHelp.hidden = !isCustom;
  baseUrlInput.required = isCustom;
  if (isOllama) {
    modelHelp.textContent = "Modelli locali suggeriti: llama3.2, llama3.1, qwen2.5, mistral, gemma2, phi3.5. Serve Ollama in esecuzione su localhost:11434.";
  } else if (isOpenRouter) {
    modelHelp.textContent = "OpenRouter sceglie automaticamente un modello gratuito disponibile. Non usa modelli a pagamento.";
  } else if (isCustom) {
    modelHelp.textContent = "Scrivi il nome del modello accettato dall'endpoint personalizzato.";
  } else {
    modelHelp.textContent = "Il nome deve corrispondere a un modello disponibile nel tuo account.";
  }
  if (isOllama) {
    apiKeyHelp.textContent = "Ollama gira in locale: non serve una chiave API. Lascia il campo vuoto.";
  } else if (isOpenRouter) {
    apiKeyHelp.textContent = "Crea una chiave su openrouter.ai/keys. Non inserirla in una chat. La chiave resta salvata per ogni provider.";
  } else if (isCustom) {
    apiKeyHelp.textContent = "La chiave del servizio compatibile OpenAI. Resta salvata per ogni provider e non viene mai mostrata.";
  } else {
    apiKeyHelp.textContent = "Non inserire la chiave in una chat. Le chiamate al provider partono dal backend. La chiave resta salvata per ogni provider.";
  }
  apiKeyInput.placeholder = apiKeyPlaceholder(provider);
  if (isOllama) void loadOllamaModels();
}

async function loadOllamaModels() {
  const list = document.querySelector("#ollama-models");
  if (!list) return;
  try {
    const response = await fetch(`/api/ollama-models?base_url=${encodeURIComponent(baseUrlInput.value.trim())}`);
    const result = await response.json();
    if (!response.ok || !Array.isArray(result.models)) return;
    list.replaceChildren(...result.models.map((name) => {
      const option = document.createElement("option");
      option.value = name;
      return option;
    }));
  } catch {
    // Ollama può essere spento: restano i suggerimenti statici.
  }
}

const SETTINGS_TAB_PERMISSION = {
  connection: "connection",
  model: "connection",
  images: "settings",
  memory: "memory",
  environment: "settings",
  personality: "settings",
  voice: "settings",
  appearance: "settings",
  data: "settings",
  usage: "settings",
  tools: "tools",
  plugins: "plugins",
  services: "tools",
  telegram: "integrations",
  "google-calendar": "integrations",
  api: "integrations",
  updates: "updates",
  activity: "updates",
  security: "security",
  users: "users",
};
const SETTINGS_TAB_FALLBACK = ["chat", "settings"];
// Finché /api/session non risponde si mostra tutto: il server protegge comunque.
let sessionPermissions = new Set(
  ["chat", "settings", "connection", "tools", "plugins", "integrations",
   "updates", "security", "users"],
);
let sessionUser = null;
let permissionCatalog = [];
let contextTokenBudget = 16000;
let autoCompactEnabled = true;
let autoCompactThreshold = 70;
let editingUsername = null;
let compactionStatusTimer = null;

function hasPermission(permission) {
  return sessionPermissions.has(permission);
}

function settingsTabAllowed(tab) {
  const permission = SETTINGS_TAB_PERMISSION[tab.dataset.settingsTab];
  return !permission || hasPermission(permission);
}

function visibleSettingsTabs() {
  return settingsTabs.filter((tab) => !tab.hidden && settingsTabAllowed(tab));
}

function updateSettingsGroupVisibility() {
  const children = [...(settingsTabs[0]?.parentElement?.children || [])];
  let heading = null;
  let groupHasVisibleTab = false;
  for (const child of children) {
    if (child.classList.contains("settings-group")) {
      if (heading) heading.hidden = !groupHasVisibleTab;
      heading = child;
      groupHasVisibleTab = false;
    } else if (child.matches?.("[data-settings-tab]") && !child.hidden) {
      groupHasVisibleTab = true;
    }
  }
  if (heading) heading.hidden = !groupHasVisibleTab;
}

function applyPermissionUi() {
  for (const tab of settingsTabs) {
    const allowed = settingsTabAllowed(tab);
    tab.hidden = !allowed;
    tab.disabled = !allowed;
  }
  updateSettingsGroupVisibility();
  const selected = settingsTabs.find(
    (tab) => tab.getAttribute("aria-selected") === "true"
  );
  if (!selected || selected.hidden) {
    const first = visibleSettingsTabs()[0];
    if (first) activateSettingsTab(first.dataset.settingsTab);
  }
  const settingsAccess = [
    "settings", "connection", "tools", "plugins", "integrations",
    "updates", "security", "users",
  ].some(hasPermission);
  if (settingsToggleButton) settingsToggleButton.hidden = !settingsAccess;
  const formAccess = ["settings", "connection", "tools", "plugins"].some(
    hasPermission,
  );
  if (settingsSave) settingsSave.hidden = !formAccess;
  if (!hasPermission("chat")) {
    input.disabled = true;
    input.placeholder = "Il tuo utente non può scrivere in chat.";
    sendButton.disabled = true;
  }
}

function applySession(session) {
  sessionUser = session?.user || null;
  sessionPermissions = new Set(
    session?.permissions || session?.user?.permissions || SETTINGS_TAB_FALLBACK,
  );
  permissionCatalog = Array.isArray(session?.permission_catalog)
    ? session.permission_catalog
    : [];
  applyPermissionUi();
  renderUserPermissions();
}

async function loadSessionPermissions() {
  try {
    const response = await fetch("/api/session");
    if (!response.ok) return;
    applySession(await response.json());
  } catch {
    // Senza sessione la pagina resta utilizzabile: il server rifiuta comunque.
  }
}

function activateSettingsTab(name = "", { focus = false } = {}) {
  const available = visibleSettingsTabs();
  const target = available.find((tab) => tab.dataset.settingsTab === name)
    || available.find((tab) => tab.textContent.includes(name))
    || available.find((tab) => tab.getAttribute("aria-selected") === "true")
    || available[0];
  if (!target) return;
  for (const tab of settingsTabs) {
    const selected = tab === target;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    const panel = document.getElementById(tab.getAttribute("aria-controls"));
    if (panel) panel.hidden = !selected;
  }
  if (settingsPanels) settingsPanels.scrollTop = 0;
  if (target.dataset.settingsTab === "environment" && !settingsOverlay.hidden) {
    void loadEnvironment();
  }
  if (target.dataset.settingsTab === "memory" && !settingsOverlay.hidden) {
    window.nokkLoadSharedMemories?.();
  }
  // The tab strip can be taller than its column: keep the chosen tab in sight.
  target.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  if (focus) {
    const panel = document.getElementById(target.getAttribute("aria-controls"));
    const firstField = panel?.querySelector("input:not([type=hidden]), select, textarea");
    (firstField || target).focus();
  }
}

function openSettings(sectionName = "") {
  settingsError.hidden = true;
  settingsOverlay.hidden = false;
  activateSettingsTab(sectionName, { focus: true });
  renderUsage();
  loadModels().catch((error) => {
    setModelFeedback(error.message, true);
  });
  void refreshServerUsage();
  if (sectionName === "activity") void loadActivity();
  if (sectionName === "services") void loadServices();
  if (sectionName === "security") void loadSecuritySettings();
  if (sectionName === "users") void loadUsers();
}

function closeSettings() {
  settingsOverlay.hidden = true;
}

// Risparmio: la pagina di NOKK tiene caricati i modelli solo mentre è in primo
// piano (conversazione o impostazioni aperte). Quando si passa ad altro li
// libera; se il server non risponde la pagina funziona come prima.
let powerLeaseActive = false;
function sendPowerLease(active) {
  fetch("/api/power", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source: "web", warm: active, seconds: 45 }),
    keepalive: !active,
  }).catch(() => {});
}
function updatePowerLease() {
  const active = document.hasFocus() && !document.hidden;
  if (active === powerLeaseActive) return;
  powerLeaseActive = active;
  sendPowerLease(active);
}
setInterval(() => {
  if (powerLeaseActive && document.hasFocus() && !document.hidden) {
    sendPowerLease(true);
  }
}, 10000);
window.addEventListener("focus", updatePowerLease);
window.addEventListener("blur", updatePowerLease);
document.addEventListener("visibilitychange", updatePowerLease);
window.addEventListener("pagehide", () => {
  if (!powerLeaseActive) return;
  powerLeaseActive = false;
  sendPowerLease(false);
});
setTimeout(updatePowerLease, 400);

function openWorkflowEditor(workflow = null) {
  editingWorkflowId = workflow?.id || null;
  workflowTitle.textContent = workflow ? "Modifica procedura" : "Nuova procedura";
  workflowNameInput.value = workflow?.name || "";
  workflowPromptInput.value = workflow?.prompt || "";
  workflowParametersInput.value = (workflow?.parameters || [])
    .map((parameter) => `${parameter.name} = ${parameter.description || ""}`)
    .join("\n");
  workflowScheduleEnabled.checked = Boolean(workflow?.schedule_enabled);
  workflowScheduleTime.value = workflow?.schedule_time || "07:00";
  const scheduleDays = new Set(
    workflow ? (workflow.schedule_days || []) : [0, 1, 2, 3, 4]
  );
  workflowDayInputs.forEach((dayInput) => {
    dayInput.checked = scheduleDays.has(Number(dayInput.value));
  });
  workflowError.hidden = true;
  workflowOverlay.hidden = false;
  workflowNameInput.focus();
}

function closeWorkflowEditor() {
  workflowOverlay.hidden = true;
  editingWorkflowId = null;
}

function setWorkflowPanelVisible(visible) {
  if (visible) openApplicationWindow("workflows");
  else closeApplicationWindow("workflows");
  workflowsToggle.setAttribute("aria-expanded", String(visible));
}

function makeElement(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

function iconElement(name, className = "") {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", `icon${className ? ` ${className}` : ""}`);
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `#i-${name}`);
  svg.append(use);
  return svg;
}

function setIcon(element, name) {
  const use = element?.querySelector("use");
  if (use) use.setAttribute("href", `#i-${name}`);
}

function focusApplicationWindow(windowElement) {
  if (tabletWindowQuery.matches) {
    for (const other of openWindows.values()) {
      if (other !== windowElement) other.classList.add("is-minimized");
    }
  }
  windowZIndex += 1;
  windowElement.style.zIndex = String(windowZIndex);
  windowElement.classList.remove("is-minimized");
  renderWindowDock();
}

function renderWindowDock() {
  windowDock.replaceChildren();
  for (const [appId, windowElement] of openWindows) {
    if (!windowElement.classList.contains("is-minimized")) continue;
    const restore = makeElement("button", "window-dock-item", windowElement.dataset.title);
    restore.type = "button";
    restore.setAttribute("aria-label", `Ripristina ${windowElement.dataset.title}`);
    restore.addEventListener("click", () => focusApplicationWindow(windowElement));
    windowDock.append(restore);
  }
}

function closeApplicationWindow(appId) {
  const windowElement = openWindows.get(appId);
  if (!windowElement) return;
  if (appId === "workflows") {
    workflowPanel.hidden = true;
    workflowPanel.classList.remove("inside-window");
    document.querySelector(".main").append(workflowPanel);
    workflowsToggle.setAttribute("aria-expanded", "false");
  }
  windowElement.remove();
  openWindows.delete(appId);
  renderWindowDock();
}

function toggleMaximized(windowElement) {
  windowElement.classList.toggle("is-maximized");
  const maximize = windowElement.querySelector('[data-window-action="maximize"]');
  const isMaximized = windowElement.classList.contains("is-maximized");
  setIcon(maximize, isMaximized ? "restore" : "maximize");
  maximize.setAttribute("aria-label", isMaximized ? "Riduci finestra" : "Ingrandisci finestra");
}

function enableWindowDragging(windowElement, titlebar) {
  if (tabletWindowQuery.matches) return;
  titlebar.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || event.target.closest("button")) return;
    if (windowElement.classList.contains("is-maximized")) return;
    const windowRect = windowElement.getBoundingClientRect();
    const workspaceRect = desktopWorkspace.getBoundingClientRect();
    const startX = event.clientX;
    const startY = event.clientY;
    const startLeft = windowRect.left - workspaceRect.left;
    const startTop = windowRect.top - workspaceRect.top;
    titlebar.setPointerCapture(event.pointerId);
    function move(moveEvent) {
      if (moveEvent.pointerId !== event.pointerId) return;
      const maxLeft = Math.max(0, workspaceRect.width - windowElement.offsetWidth);
      const maxTop = Math.max(0, workspaceRect.height - windowElement.offsetHeight);
      windowElement.style.left = `${Math.max(0, Math.min(maxLeft, startLeft + moveEvent.clientX - startX))}px`;
      windowElement.style.top = `${Math.max(0, Math.min(maxTop, startTop + moveEvent.clientY - startY))}px`;
    }
    function stop(stopEvent) {
      if (stopEvent.pointerId !== event.pointerId) return;
      titlebar.removeEventListener("pointermove", move);
      titlebar.removeEventListener("pointerup", stop);
      titlebar.removeEventListener("pointercancel", stop);
    }
    titlebar.addEventListener("pointermove", move);
    titlebar.addEventListener("pointerup", stop);
    titlebar.addEventListener("pointercancel", stop);
  });
}

function createApplicationWindow(appId, title) {
  const windowElement = makeElement("section", "app-window");
  windowElement.dataset.app = appId;
  windowElement.dataset.title = title;
  windowElement.setAttribute("role", "dialog");
  windowElement.setAttribute("aria-label", title);
  const titlebar = makeElement("header", "app-window-titlebar");
  const heading = makeElement("h2", "", title);
  const controls = makeElement("div", "app-window-controls");
  for (const [action, icon, label] of [
    ["minimize", "minus", "Riduci a icona"],
    ["maximize", "maximize", "Ingrandisci finestra"],
    ["close", "close", "Chiudi finestra"],
  ]) {
    const control = makeElement("button", `window-control window-${action}`);
    control.append(iconElement(icon));
    control.type = "button";
    control.dataset.windowAction = action;
    control.setAttribute("aria-label", label);
    control.addEventListener("click", () => {
      if (action === "close") closeApplicationWindow(appId);
      if (action === "maximize") toggleMaximized(windowElement);
      if (action === "minimize") {
        windowElement.classList.add("is-minimized");
        renderWindowDock();
      }
    });
    controls.append(control);
  }
  titlebar.append(heading, controls);
  const content = makeElement("div", "app-window-content");
  windowElement.append(titlebar, content);
  const workspaceRect = desktopWorkspace.getBoundingClientRect();
  const width = Math.min(850, workspaceRect.width - 32);
  const height = Math.min(650, workspaceRect.height - 32);
  windowElement.style.width = `${Math.max(280, width)}px`;
  windowElement.style.height = `${Math.max(250, height)}px`;
  windowElement.style.left = `${Math.max(16, (workspaceRect.width - width) / 2 + openWindows.size * 24)}px`;
  windowElement.style.top = `${Math.max(16, (workspaceRect.height - height) / 2 + openWindows.size * 22)}px`;
  windowElement.addEventListener("pointerdown", () => focusApplicationWindow(windowElement));
  enableWindowDragging(windowElement, titlebar);
  appWindows.append(windowElement);
  focusApplicationWindow(windowElement);
  openWindows.set(appId, windowElement);
  return content;
}

function openApplicationWindow(appId) {
  launcherOverlay.hidden = true;
  if (appId === "settings") {
    openSettings();
    return;
  }
  if (appId === "chat") {
    for (const windowElement of openWindows.values()) {
      windowElement.classList.add("is-minimized");
    }
    renderWindowDock();
    input.focus();
    return;
  }
  if (openWindows.has(appId)) {
    focusApplicationWindow(openWindows.get(appId));
    return;
  }
  const titles = {
    functions: "Funzioni",
    calendar: "Calendario",
    tasks: "Attività",
    workflows: "Procedure",
    machine: "Stato della macchina",
  };
  const content = createApplicationWindow(appId, titles[appId]);
  if (appId === "workflows") {
    workflowPanel.hidden = false;
    workflowPanel.classList.add("inside-window");
    content.append(workflowPanel);
    workflowsToggle.setAttribute("aria-expanded", "true");
    return;
  }
  if (appId === "functions") {
    renderFunctionsWindow(content);
    return;
  }
  if (appId === "calendar" || appId === "tasks") {
    content.append(makeElement("p", "planner-loading", "Caricamento…"));
    loadPlanner().then(() => renderPlannerWindows()).catch((error) => {
      renderWindowError(content, error.message);
    });
    return;
  }
  if (appId === "machine") loadMachineWindow(content);
}

function renderWindowError(container, message) {
  container.replaceChildren(makeElement("p", "window-error", message));
}

function renderFunctionsWindow(container) {
  const heading = makeElement("div", "planner-app-heading");
  heading.append(
    makeElement("div", "", ""),
  );
  heading.firstChild.append(
    makeElement("p", "eyebrow", "APPLICAZIONI E STRUMENTI"),
    makeElement("h3", "", "Funzioni"),
  );
  const grid = makeElement("div", "function-grid");
  const functions = [
    ["Chat", "Conversazione, voce e allegati", "chat", "chat"],
    ["Calendario", "Appuntamenti e date", "calendar", "calendar"],
    ["Attività", "Elenco cose da fare", "tasks", "tasks"],
    ["Procedure", "Istruzioni riutilizzabili", "workflows", "workflows"],
    ["Stato macchina", "Memoria e risorse locali", "machine", "machine"],
    ["Impostazioni", "Connessione e preferenze", "settings", "settings"],
  ];
  for (const [title, description, appId, icon] of functions) {
    const launch = makeElement("button", "function-card");
    launch.type = "button";
    const cardIcon = makeElement("span", "function-card-icon");
    cardIcon.append(iconElement(icon));
    launch.append(
      cardIcon,
      makeElement("strong", "", title),
      makeElement("small", "", description),
    );
    launch.addEventListener("click", () => openApplicationWindow(appId));
    grid.append(launch);
  }
  const voice = makeElement("button", "function-card");
  voice.type = "button";
  const voiceIcon = makeElement("span", "function-card-icon");
  voiceIcon.append(iconElement("wake"));
  voice.append(
    voiceIcon,
    makeElement("strong", "", "Voce"),
    makeElement("small", "", "Wake word e sintesi vocale"),
  );
  voice.addEventListener("click", () => openSettings("Voce"));
  grid.append(voice);
  const attachments = makeElement("button", "function-card");
  attachments.type = "button";
  const attachIcon = makeElement("span", "function-card-icon");
  attachIcon.append(iconElement("plus"));
  attachments.append(
    attachIcon,
    makeElement("strong", "", "Allega file"),
    makeElement("small", "", "Aggiungi documenti e immagini"),
  );
  attachments.addEventListener("click", () => {
    if (attachButton.disabled) openSettings();
    else attachButton.click();
  });
  grid.append(attachments);
  container.replaceChildren(heading, grid);
}

function dateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

const recurrenceLabels = {
  daily: "Ogni giorno",
  weekly: "Ogni settimana",
  monthly: "Ogni mese",
  yearly: "Ogni anno",
};

function recurrenceLabel(recurrence) {
  if (!recurrence || !recurrence.frequency) return "";
  const base = recurrenceLabels[recurrence.frequency] || "Ricorrente";
  const interval = Number(recurrence.interval) || 1;
  const step = interval > 1 ? ` ogni ${interval}` : "";
  return recurrence.until ? `${base}${step} fino al ${recurrence.until}` : `${base}${step}`;
}

function recurrenceFrom(select) {
  if (!select.value) return null;
  return { frequency: select.value, interval: 1 };
}

function dayNumber(value) {
  const [year, month, day] = value.split("-").map(Number);
  return Date.UTC(year, month - 1, day) / 86400000;
}

function eventOccursOn(event, key) {
  const startKey = String(event.starts_at || "").slice(0, 10);
  if (!startKey || key < startKey) return false;
  const recurrence = event.recurrence;
  if (!recurrence || !recurrence.frequency) return startKey === key;
  if ((recurrence.until && key > recurrence.until)
    || (recurrence.exceptions || []).includes(key)) return false;
  const interval = Math.max(1, Number(recurrence.interval) || 1);
  const diffDays = dayNumber(key) - dayNumber(startKey);
  if (recurrence.frequency === "daily") return diffDays % interval === 0;
  const startDay = new Date(dayNumber(startKey) * 86400000);
  const targetDay = new Date(dayNumber(key) * 86400000);
  if (recurrence.frequency === "weekly") {
    const allowed = Array.isArray(recurrence.weekdays) && recurrence.weekdays.length
      ? recurrence.weekdays
      : [(startDay.getUTCDay() + 6) % 7];
    const target = (targetDay.getUTCDay() + 6) % 7;
    return Math.floor(diffDays / 7) % interval === 0 && allowed.includes(target);
  }
  if (recurrence.frequency === "monthly") {
    const months = (targetDay.getUTCFullYear() - startDay.getUTCFullYear()) * 12
      + targetDay.getUTCMonth() - startDay.getUTCMonth();
    return targetDay.getUTCDate() === startDay.getUTCDate() && months % interval === 0;
  }
  if (recurrence.frequency === "yearly") {
    const years = targetDay.getUTCFullYear() - startDay.getUTCFullYear();
    return targetDay.getUTCMonth() === startDay.getUTCMonth()
      && targetDay.getUTCDate() === startDay.getUTCDate()
      && years % interval === 0;
  }
  return false;
}

let launcherNotes = [];
let launcherNotesTimer = null;
let launcherNotesRequest = 0;

function openLauncher() {
  launcherOverlay.hidden = false;
  launcherInput.value = "";
  launcherSelection = 0;
  launcherNotes = [];
  renderLauncherResults();
  launcherInput.focus();
}

function closeLauncher() {
  launcherOverlay.hidden = true;
  launcherInput.value = "";
}

const appIconNames = {
  chat: "chat",
  calendar: "calendar",
  tasks: "tasks",
  workflows: "workflows",
  machine: "machine",
  settings: "settings",
  functions: "sparkle",
};

async function showBriefing() {
  try {
    const response = await fetch("/api/briefing");
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Briefing non disponibile.");
    addMessage("assistant", result.text || "Nessun impegno in programma.");
    welcome.hidden = true;
  } catch (error) {
    addMessage("assistant", `Briefing non disponibile: ${error.message}`);
  }
  openApplicationWindow("chat");
}

function launcherCatalog() {
  const entries = [
    { title: "Funzioni", hint: "Esplora applicazioni e strumenti", keywords: "applicazioni apps strumenti", app: "functions" },
    { title: "Chat", hint: "Torna alla conversazione", keywords: "messaggi assistente NOKK", app: "chat" },
    { title: "Calendario", hint: "Apri eventi e appuntamenti", keywords: "agenda appuntamento data", app: "calendar" },
    { title: "Nuovo evento", hint: "Aggiungi un appuntamento", keywords: "calendario crea aggiungi", app: "calendar", focus: "#event-title" },
    { title: "Attività", hint: "Apri la lista delle cose da fare", keywords: "todo task tasks checklist", app: "tasks" },
    { title: "Nuova attività", hint: "Aggiungi una cosa da fare", keywords: "todo task crea aggiungi", app: "tasks", focus: "#task-title" },
    { title: "Procedure", hint: "Apri le istruzioni salvate", keywords: "workflow workflows", app: "workflows" },
    { title: "Nuova procedura", hint: "Crea istruzioni riutilizzabili", keywords: "workflow crea", run: () => {
      openApplicationWindow("workflows");
      openWorkflowEditor();
    } },
    { title: "Stato della macchina", hint: "Memoria, spazio disco e sistema", keywords: "computer sistema risorse cpu ram disco hardware", app: "machine" },
    { title: "Impostazioni", hint: "Configura NOKK", keywords: "preferenze configurazione settings settaggi", app: "settings" },
    { title: "Connessione AI", hint: "Provider, modello e chiave", keywords: "impostazioni api provider modello", app: "settings", section: "Connessione AI" },
    { title: "Modello AI", hint: "Modello in uso e modelli disponibili", keywords: "impostazioni modello ollama nokk", app: "settings", section: "Modello AI" },
    { title: "Personalità", hint: "Istruzioni permanenti", keywords: "impostazioni prompt personalità", app: "settings", section: "Personalità" },
    { title: "Voce", hint: "Wake word e sintesi vocale", keywords: "impostazioni microfono wake word voce", app: "settings", section: "Voce" },
    { title: "Strumenti", hint: "Terminale e cartella di lavoro", keywords: "impostazioni terminale workspace", app: "settings", section: "Strumenti" },
    { title: "Telegram", hint: "Bot, promemoria e comandi", keywords: "telegram bot promemoria orario chat notifiche collegamento", app: "settings", section: "Telegram", icon: "chat" },
    { title: "Dati e notifiche", hint: "Meteo, avvisi macchina e notifiche", keywords: "dati notifiche meteo città avvisi disco memoria soglie", app: "settings", section: "Dati e notifiche", icon: "weather" },
    { title: "Google Calendar", hint: "Collega gli appuntamenti", keywords: "google calendar agenda sincronizza appuntamenti", app: "settings", section: "Google Calendar", icon: "calendar" },
    { title: "Promemoria", hint: "Orario di materie e scadenze su Telegram", keywords: "promemoria orario materie scadenze anticipo telegram", app: "settings", section: "Telegram", icon: "calendar" },
    { title: "Meteo in sidebar", hint: "Attiva il meteo e scegli la città", keywords: "meteo temperatura città previsioni sidebar orologio", app: "settings", section: "Dati e notifiche", icon: "weather" },
    { title: "Avvisi macchina", hint: "Soglie di disco e memoria su Telegram", keywords: "avvisi macchina disco memoria soglie telegram notifiche", app: "settings", section: "Dati e notifiche", icon: "machine" },
    { title: "Profilo e memoria", hint: "Le informazioni che NOKK ricorda", keywords: "memoria profilo per nokk ricordi informazioni personali contesto", icon: "memory", run: () => window.nokkOpenMemory?.() },
    { title: "Tema", hint: "Alterna tema chiaro e scuro", keywords: "aspetto colori scuro chiaro", run: () => themeToggle.click() },
    { title: "Briefing di oggi", hint: "Materie, attività, eventi e meteo in un messaggio", keywords: "briefing riepilogo oggi agenda meteo", icon: "weather", run: () => showBriefing() },
    { title: "Nuova chat", hint: "Azzera la conversazione corrente", keywords: "nuova chat azzera pulisci reset", run: () => newChatButton.click() },
    { title: "Esporta backup", hint: "Scarica tutti i dati in JSON", keywords: "backup esporta dati salva json", run: () => exportData().catch((error) => window.alert(error.message)) },
    { title: "Esporta calendario", hint: "Scarica il file .ics", keywords: "calendario ics esporta agenda", run: () => { window.location.href = "/api/calendar.ics"; } },
    { title: "Aggiorna meteo", hint: "Ricarica la temperatura in sidebar", keywords: "meteo temperatura aggiorna", run: () => refreshWeather() },
  ];
  for (const workflow of workflows) {
    entries.push({
      title: `Procedura: ${workflow.name}`,
      hint: "Inserisci le istruzioni nella chat",
      keywords: workflow.prompt,
      run: () => {
        input.value = workflow.prompt;
        resizeComposer();
        welcome.hidden = true;
        openApplicationWindow("chat");
      },
    });
  }
  return entries;
}

function launcherMatches(item, terms) {
  const words = `${item.title} ${item.hint} ${item.keywords}`
    .toLocaleLowerCase("it")
    .split(/[^a-zà-ÿ0-9]+/)
    .filter(Boolean);
  return terms.every((term) => words.some((word) => word.startsWith(term)));
}

function launcherScore(item, terms) {
  const title = item.title.toLocaleLowerCase("it");
  return terms.filter((term) => !title.includes(term)).length;
}

const launcherNoteKinds = {
  task: "Attività",
  event: "Evento",
  workflow: "Procedura",
  nota: "Nota",
  chat: "Conversazione",
};

function launcherNoteItem(note) {
  const label = launcherNoteKinds[note.kind] || "Appunto";
  const hint = note.snippet || note.text || "";
  const query = launcherInput.value.trim();
  return {
    title: note.title,
    hint: `${label} · ${hint}`,
    icon: note.kind === "chat" ? "chat" : "memory",
    run: () => {
      if (note.kind === "chat" && window.nokkOpenChatFromSearch) {
        openApplicationWindow("chat");
        window.nokkOpenChatFromSearch(note.id, query);
        return;
      }
      insertNoteInComposer(note);
    },
  };
}

function insertNoteInComposer(note) {
  const body = (note.text || note.snippet || "").trim();
  const previous = input.value.trim();
  const detail = body && body !== note.title ? `\n${body}` : "";
  input.value = `${previous ? `${previous}\n\n` : ""}${note.title}${detail}`;
  resizeComposer();
  welcome.hidden = true;
  openApplicationWindow("chat");
  input.focus();
}

async function refreshLauncherNotes() {
  const query = launcherInput.value.trim();
  if (query.length < 2) {
    launcherNotes = [];
    renderLauncherResults();
    return;
  }
  const request = ++launcherNotesRequest;
  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
    const result = await response.json();
    if (request !== launcherNotesRequest) return;
    launcherNotes = response.ok && Array.isArray(result.results) ? result.results : [];
  } catch {
    if (request !== launcherNotesRequest) return;
    launcherNotes = [];
  }
  renderLauncherResults();
}

function renderLauncherResults() {
  const query = launcherInput.value.trim().toLocaleLowerCase("it");
  const terms = query.split(/\s+/).filter(Boolean);
  const commandItems = launcherCatalog()
    .filter((item) => launcherMatches(item, terms))
    .sort((left, right) => launcherScore(left, terms) - launcherScore(right, terms))
    .slice(0, 12);
  visibleLauncherItems = [
    ...commandItems,
    ...launcherNotes.map(launcherNoteItem),
  ].slice(0, 16);
  launcherSelection = Math.min(launcherSelection, Math.max(0, visibleLauncherItems.length - 1));
  launcherResults.replaceChildren();
  visibleLauncherItems.forEach((item, index) => {
    const result = makeElement("button", "launcher-result");
    result.type = "button";
    result.setAttribute("role", "option");
    result.setAttribute("aria-selected", String(index === launcherSelection));
    const text = makeElement("span", "launcher-result-copy");
    text.append(makeElement("strong", "", item.title), makeElement("small", "", item.hint));
    const entryIcon = makeElement("span", "launcher-result-icon");
    entryIcon.append(iconElement(item.icon || appIconNames[item.app] || (item.run ? "sparkle" : "arrow-right")));
    result.append(entryIcon, text);
    result.addEventListener("click", () => runLauncherItem(item));
    result.addEventListener("pointermove", () => {
      launcherSelection = index;
      updateLauncherSelection();
    });
    launcherResults.append(result);
  });
  if (visibleLauncherItems.length === 0) {
    launcherResults.append(makeElement("p", "launcher-empty", "Nessun risultato."));
  }
}

function updateLauncherSelection() {
  for (const [index, result] of [...launcherResults.querySelectorAll(".launcher-result")].entries()) {
    result.setAttribute("aria-selected", String(index === launcherSelection));
  }
}

function runLauncherItem(item) {
  closeLauncher();
  if (item.run) {
    item.run();
    return;
  }
  if (item.app === "settings") {
    openSettings(item.section);
    return;
  }
  openApplicationWindow(item.app);
  if (item.focus) {
    window.setTimeout(() => document.querySelector(item.focus)?.focus(), 0);
  }
}

function handleLauncherKeys(event) {
  if (event.key === "Escape") {
    closeLauncher();
    return;
  }
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    if (visibleLauncherItems.length === 0) return;
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    launcherSelection = (launcherSelection + step + visibleLauncherItems.length) % visibleLauncherItems.length;
    updateLauncherSelection();
  } else if (event.key === "Enter" && visibleLauncherItems[launcherSelection]) {
    event.preventDefault();
    runLauncherItem(visibleLauncherItems[launcherSelection]);
  }
}

async function loadPlanner() {
  const response = await fetch("/api/planner");
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Calendario e attività non disponibili.");
  planner = result;
  checkPlannerNotifications();
}

async function refreshNokkData() {
  await loadPlanner();
  renderPlannerWindows();
  const response = await fetch("/api/config");
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Sezioni NOKK non aggiornate.");
  workflows = result.workflows || [];
  renderWorkflows();
  if (openWindows.has("machine")) {
    await loadMachineWindow(openWindows.get("machine").lastElementChild);
  }
}

async function savePlannerItem(kind, item) {
  const response = await fetch("/api/planner", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "save", kind, ...item }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Salvataggio non riuscito.");
  planner = result;
  renderPlannerWindows();
}

async function deletePlannerItem(kind, id) {
  const response = await fetch("/api/planner", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "delete", kind, id }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Eliminazione non riuscita.");
  planner = result;
  renderPlannerWindows();
}

function renderPlannerWindows() {
  for (const appId of ["calendar", "tasks"]) {
    const windowElement = openWindows.get(appId);
    if (!windowElement) continue;
    const content = windowElement.querySelector(".app-window-content");
    if (appId === "calendar") renderCalendarApp(content);
    else renderTasksApp(content);
  }
}

function renderCalendarApp(container) {
  container.replaceChildren();
  const toolbar = makeElement("div", "calendar-toolbar");
  const previous = makeElement("button", "calendar-nav", "‹");
  previous.type = "button";
  previous.setAttribute("aria-label", "Mese precedente");
  previous.addEventListener("click", () => {
    calendarMonth = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() - 1, 1);
    selectedCalendarDate = dateKey(calendarMonth);
    renderCalendarWindows();
  });
  const monthTitle = makeElement(
    "h3",
    "",
    calendarMonth.toLocaleDateString("it-IT", { month: "long", year: "numeric" }),
  );
  const next = makeElement("button", "calendar-nav", "›");
  next.type = "button";
  next.setAttribute("aria-label", "Mese successivo");
  next.addEventListener("click", () => {
    calendarMonth = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth() + 1, 1);
    selectedCalendarDate = dateKey(calendarMonth);
    renderCalendarWindows();
  });
  const today = makeElement("button", "calendar-today", "Oggi");
  today.type = "button";
  today.addEventListener("click", () => {
    calendarMonth = new Date(new Date().getFullYear(), new Date().getMonth(), 1);
    selectedCalendarDate = dateKey(new Date());
    renderCalendarWindows();
  });
  const exportIcs = makeElement("a", "calendar-export", "Esporta .ics");
  exportIcs.href = "/api/calendar.ics";
  exportIcs.download = "nokk-calendario.ics";
  const importIcs = makeElement("button", "calendar-export", "Importa .ics");
  importIcs.type = "button";
  const importInput = document.createElement("input");
  importInput.type = "file";
  importInput.accept = ".ics,text/calendar";
  importInput.hidden = true;
  importIcs.addEventListener("click", () => importInput.click());
  importInput.addEventListener("change", async () => {
    const file = importInput.files?.[0];
    if (!file) return;
    try {
      const content = await file.text();
      const response = await fetch("/api/planner/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Importazione non riuscita.");
      await loadPlanner();
      renderPlannerWindows();
      window.alert(`Importati ${result.imported} eventi${result.skipped ? `, ${result.skipped} già presenti` : ""}.`);
    } catch (error) {
      window.alert(error.message);
    } finally {
      importInput.value = "";
    }
  });
  toolbar.append(previous, monthTitle, next, today, exportIcs, importIcs, importInput);

  const calendar = makeElement("div", "calendar-grid");
  calendar.setAttribute("role", "grid");
  for (const day of ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"]) {
    calendar.append(makeElement("span", "calendar-weekday", day));
  }
  const firstDay = new Date(calendarMonth.getFullYear(), calendarMonth.getMonth(), 1);
  const start = new Date(firstDay.getFullYear(), firstDay.getMonth(), 1 - ((firstDay.getDay() + 6) % 7));
  const eventDates = new Set();
  for (let offset = 0; offset < 42; offset += 1) {
    const date = new Date(start.getFullYear(), start.getMonth(), start.getDate() + offset);
    const key = dateKey(date);
    if (planner.events.some((item) => eventOccursOn(item, key))) eventDates.add(key);
    const dayButton = makeElement("button", "calendar-day", String(date.getDate()));
    dayButton.type = "button";
    dayButton.setAttribute("role", "gridcell");
    dayButton.setAttribute("aria-label", date.toLocaleDateString("it-IT", {
      weekday: "long", day: "numeric", month: "long", year: "numeric",
    }));
    if (date.getMonth() !== calendarMonth.getMonth()) dayButton.classList.add("outside-month");
    if (key === selectedCalendarDate) dayButton.classList.add("selected");
    if (key === dateKey(new Date())) dayButton.classList.add("today");
    if (eventDates.has(key)) dayButton.classList.add("has-event");
    dayButton.addEventListener("click", () => {
      selectedCalendarDate = key;
      renderCalendarWindows();
    });
    calendar.append(dayButton);
  }

  const selectedDate = makeElement(
    "h4",
    "planner-section-title",
    new Date(
      Number(selectedCalendarDate.slice(0, 4)),
      Number(selectedCalendarDate.slice(5, 7)) - 1,
      Number(selectedCalendarDate.slice(8, 10)),
    ).toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" }),
  );
  const eventList = makeElement("div", "planner-list");
  const dayEvents = planner.events
    .filter((event) => eventOccursOn(event, selectedCalendarDate))
    .sort((left, right) => left.starts_at.localeCompare(right.starts_at));
  if (dayEvents.length === 0) eventList.append(makeElement("p", "planner-empty", "Nessun appuntamento in questa data."));
  for (const event of dayEvents) {
    const row = makeElement("article", "planner-item");
    const eventTime = makeElement("time", "planner-item-time", event.starts_at.slice(11, 16));
    const details = makeElement("div", "planner-item-details");
    details.append(makeElement("strong", "", event.title));
    if (event.description) details.append(makeElement("p", "", event.description));
    if (event.recurrence) details.append(makeElement("small", "", recurrenceLabel(event.recurrence)));
    const remove = makeElement("button", "planner-delete", "Elimina");
    remove.type = "button";
    remove.addEventListener("click", async () => {
      try {
        await deletePlannerItem("event", event.id);
      } catch (error) {
        window.alert(error.message);
      }
    });
    row.append(eventTime, details, remove);
    eventList.append(row);
  }

  const form = makeElement("form", "planner-form calendar-event-form");
  form.append(makeElement("h4", "planner-section-title", "Nuovo appuntamento"));
  const titleLabel = makeElement("label", "", "Titolo");
  const title = makeElement("input");
  title.id = "event-title";
  title.name = "title";
  title.maxLength = 160;
  title.required = true;
  title.placeholder = "Es. Riunione";
  titleLabel.append(title);
  const datetimeLabel = makeElement("label", "", "Data e ora");
  const startsAt = makeElement("input");
  startsAt.type = "datetime-local";
  startsAt.name = "starts_at";
  startsAt.value = `${selectedCalendarDate}T09:00`;
  startsAt.required = true;
  datetimeLabel.append(startsAt);
  const descriptionLabel = makeElement("label", "", "Note");
  const description = makeElement("textarea");
  description.name = "description";
  description.maxLength = 2000;
  description.rows = 2;
  description.placeholder = "Dettagli facoltativi";
  descriptionLabel.append(description);
  const repeat = makeElement("select");
  repeat.name = "recurrence";
  repeat.setAttribute("aria-label", "Ripetizione");
  [["", "Non si ripete"], ["daily", "Ogni giorno"], ["weekly", "Ogni settimana"], ["monthly", "Ogni mese"], ["yearly", "Ogni anno"]]
    .forEach(([value, label]) => repeat.append(new Option(label, value)));
  const repeatLabel = makeElement("label", "", "Ripeti");
  repeatLabel.append(repeat);
  const error = makeElement("p", "planner-error");
  error.hidden = true;
  const submit = makeElement("button", "planner-submit", "Aggiungi al calendario");
  submit.type = "submit";
  form.append(titleLabel, datetimeLabel, descriptionLabel, repeatLabel, error, submit);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    error.hidden = true;
    try {
      selectedCalendarDate = startsAt.value.slice(0, 10);
      calendarMonth = new Date(
        Number(selectedCalendarDate.slice(0, 4)),
        Number(selectedCalendarDate.slice(5, 7)) - 1,
        1,
      );
      await savePlannerItem("event", {
        title: title.value,
        starts_at: startsAt.value,
        description: description.value,
        recurrence: recurrenceFrom(repeat),
      });
    } catch (saveError) {
      error.textContent = saveError.message;
      error.hidden = false;
      submit.disabled = false;
    }
  });
  container.append(toolbar, calendar, selectedDate, eventList, form);
}

function renderCalendarWindows() {
  const windowElement = openWindows.get("calendar");
  if (windowElement) renderCalendarApp(windowElement.querySelector(".app-window-content"));
}

function renderTasksApp(container) {
  container.replaceChildren();
  const openCount = planner.tasks.filter((task) => !task.completed).length;
  const completedCount = planner.tasks.length - openCount;
  const overdueCount = planner.tasks.filter((task) => (
    !task.completed && task.due_date && task.due_date < dateKey(new Date())
  )).length;
  const heading = makeElement("div", "task-app-heading");
  const titleGroup = makeElement("div", "task-app-title");
  titleGroup.append(
    makeElement("p", "eyebrow", "ELENCO PERSONALE"),
    makeElement("h3", "", "Attività"),
    makeElement("p", "task-count", `${openCount} da fare · ${completedCount} completate`),
  );
  heading.append(titleGroup);

  const addButton = makeElement("button", "task-add-trigger", "＋ Nuova attività");
  addButton.type = "button";
  heading.append(addButton);

  const form = makeElement("form", "task-quick-add");
  const title = makeElement("input");
  title.id = "task-title";
  title.name = "title";
  title.maxLength = 160;
  title.required = true;
  title.placeholder = "Aggiungi un’attività…";
  const dueDate = makeElement("input");
  dueDate.type = "date";
  dueDate.name = "due_date";
  dueDate.setAttribute("aria-label", "Scadenza facoltativa");
  const repeat = makeElement("select");
  repeat.name = "recurrence";
  repeat.setAttribute("aria-label", "Ripetizione");
  [["", "Non si ripete"], ["daily", "Ogni giorno"], ["weekly", "Ogni settimana"], ["monthly", "Ogni mese"], ["yearly", "Ogni anno"]]
    .forEach(([value, label]) => repeat.append(new Option(label, value)));
  const error = makeElement("p", "planner-error");
  error.hidden = true;
  const submit = makeElement("button", "planner-submit", "Aggiungi");
  submit.type = "submit";
  const cancel = makeElement("button", "task-add-cancel", "Annulla");
  cancel.type = "button";
  form.append(title, dueDate, repeat, submit, cancel, error);
  form.hidden = true;
  addButton.addEventListener("click", () => {
    form.hidden = false;
    title.focus();
  });
  cancel.addEventListener("click", () => {
    form.reset();
    form.hidden = true;
    error.hidden = true;
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    error.hidden = true;
    try {
      await savePlannerItem("task", {
        title: title.value,
        due_date: dueDate.value || null,
        completed: false,
        recurrence: recurrenceFrom(repeat),
      });
    } catch (saveError) {
      error.textContent = saveError.message;
      error.hidden = false;
      submit.disabled = false;
    }
  });

  const search = makeElement("input", "task-search");
  search.type = "search";
  search.placeholder = "Filtra per nome…";
  search.value = taskQuery;
  search.setAttribute("aria-label", "Cerca attività");
  search.addEventListener("input", () => {
    taskQuery = search.value;
    renderTasksApp(container);
    const updatedSearch = container.querySelector(".task-search");
    updatedSearch.focus();
    updatedSearch.setSelectionRange(taskQuery.length, taskQuery.length);
  });

  const filters = makeElement("nav", "task-filters");
  filters.setAttribute("aria-label", "Filtra attività");
  const filterOptions = [
    ["open", "Da fare", openCount],
    ["overdue", "Scadute", overdueCount],
    ["completed", "Completate", completedCount],
    ["all", "Tutte", planner.tasks.length],
  ];
  for (const [filter, label, count] of filterOptions) {
    const button = makeElement("button", "task-filter", label);
    button.type = "button";
    button.classList.toggle("active", taskFilter === filter);
    button.setAttribute("aria-pressed", String(taskFilter === filter));
    const badge = makeElement("span", "task-filter-count", String(count));
    button.append(badge);
    button.addEventListener("click", () => {
      taskFilter = filter;
      renderTasksApp(container);
    });
    filters.append(button);
  }

  const taskList = makeElement("div", "task-list");
  const query = taskQuery.trim().toLocaleLowerCase("it");
  const tasks = [...planner.tasks]
    .filter((task) => {
      if (taskFilter === "open" && task.completed) return false;
      if (taskFilter === "completed" && !task.completed) return false;
      if (taskFilter === "overdue" && (
        task.completed || !task.due_date || task.due_date >= dateKey(new Date())
      )) return false;
      return !query || task.title.toLocaleLowerCase("it").includes(query);
    })
    .sort((left, right) => {
    if (left.completed !== right.completed) return Number(left.completed) - Number(right.completed);
    return (left.due_date || "9999-12-31").localeCompare(right.due_date || "9999-12-31");
  });
  if (tasks.length === 0) {
    const empty = taskFilter === "completed"
      ? "Non ci sono ancora attività completate."
      : taskFilter === "overdue"
        ? "Nessuna attività scaduta. Ottimo!"
        : taskQuery
          ? "Nessuna attività corrisponde alla ricerca."
          : "La lista è vuota. Aggiungi un’attività per iniziare.";
    taskList.append(makeElement("p", "planner-empty task-empty", empty));
  }
  for (const task of tasks) {
    const row = makeElement("article", `planner-item task-item${task.completed ? " completed" : ""}`);
    const checkbox = makeElement("input");
    checkbox.className = "task-checkbox";
    checkbox.type = "checkbox";
    checkbox.checked = task.completed;
    checkbox.setAttribute("aria-label", `Segna ${task.title} come completata`);
    checkbox.addEventListener("change", async () => {
      checkbox.disabled = true;
      try {
        await savePlannerItem("task", { ...task, completed: checkbox.checked });
      } catch (saveError) {
        checkbox.checked = task.completed;
        checkbox.disabled = false;
        window.alert(saveError.message);
      }
    });
    const details = makeElement("div", "planner-item-details");
    details.append(makeElement("strong", "", task.title));
    if (task.recurrence) details.append(makeElement("small", "", recurrenceLabel(task.recurrence)));
    if (task.due_date) {
      const dueDateValue = new Date(
        Number(task.due_date.slice(0, 4)),
        Number(task.due_date.slice(5, 7)) - 1,
        Number(task.due_date.slice(8, 10)),
      );
      const dueLabel = dueDateValue.toLocaleDateString("it-IT", {
        day: "numeric", month: "short", year: "numeric",
      });
      const due = makeElement("time", "task-due", dueLabel);
      due.dateTime = task.due_date;
      if (!task.completed && task.due_date < dateKey(new Date())) due.classList.add("overdue");
      details.append(due);
    }
    const remove = makeElement("button", "planner-delete", "Elimina");
    remove.type = "button";
    remove.addEventListener("click", async () => {
      try {
        await deletePlannerItem("task", task.id);
      } catch (deleteError) {
        window.alert(deleteError.message);
      }
    });
    row.append(checkbox, details, remove);
    taskList.append(row);
  }
  container.append(heading, form, search, filters, taskList);
}

function formatBytes(bytes) {
  if (bytes === null || bytes === undefined) return "Non disponibile";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${new Intl.NumberFormat("it-IT", { maximumFractionDigits: 1 }).format(value)} ${units[unitIndex]}`;
}

function formatUptime(seconds) {
  if (seconds === null || seconds === undefined) return "Non disponibile";
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return [days && `${days} g`, hours && `${hours} h`, `${minutes} min`]
    .filter(Boolean)
    .join(" ");
}

async function loadMachineWindow(container) {
  container.replaceChildren(makeElement("p", "planner-loading", "Lettura delle informazioni…"));
  try {
    const response = await fetch("/api/system");
    const status = await response.json();
    if (!response.ok) throw new Error(status.error || "Stato della macchina non disponibile.");
    const heading = makeElement("div", "planner-app-heading");
    heading.append(
      makeElement("div", "", ""),
    );
    heading.firstChild.append(
      makeElement("p", "eyebrow", "INFORMAZIONI LOCALI"),
      makeElement("h3", "", "Stato della macchina"),
    );
    const refresh = makeElement("button", "calendar-today", "Aggiorna");
    refresh.type = "button";
    refresh.addEventListener("click", () => loadMachineWindow(container));
    heading.append(refresh);
    const details = makeElement("dl", "system-details");
    const load = Array.isArray(status.load_average)
      ? status.load_average.join(" · ")
      : "Non disponibile";
    const battery = status.battery
      ? `${status.battery.percent}% (${status.battery.status})`
      : "Nessuna batteria";
    const rows = [
      ["Sistema operativo", status.operating_system],
      ["Versione Python", status.python_version],
      ["Processori disponibili", status.processor_count ?? "Non disponibile"],
      ["Carico medio", load],
      ["Memoria", `${formatBytes(status.memory_available)} disponibili / ${formatBytes(status.memory_total)}`],
      ["Spazio disco", `${formatBytes(status.disk_free)} liberi / ${formatBytes(status.disk_total)}`],
      ["Temperatura CPU", status.cpu_temperature_c != null ? `${status.cpu_temperature_c} °C` : "Non disponibile"],
      ["Batteria", battery],
      ["Tempo dall'avvio", formatUptime(status.uptime_seconds)],
    ];
    for (const [label, value] of rows) {
      details.append(makeElement("dt", "", label), makeElement("dd", "", String(value)));
    }
    const controls = makeElement("div", "machine-controls");
    const actionStatus = makeElement("p", "field-help", "");
    actionStatus.setAttribute("role", "status");
    const sendAction = async (payload, label) => {
      actionStatus.textContent = `${label}…`;
      try {
        const actionResponse = await fetch("/api/machine", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const result = await readJsonResponse(actionResponse, "Azione non riuscita.");
        if (!actionResponse.ok) throw new Error(result.error || "Azione non riuscita.");
        actionStatus.textContent = result.message || "Fatto.";
      } catch (error) {
        actionStatus.textContent = error.message;
      }
    };
    const actionButtons = [
      ["Volume −", { action: "volume_down" }],
      ["Silenzia", { action: "mute" }],
      ["Volume +", { action: "volume_up" }],
      ["Notifica", null],
      ["Precedente", { action: "media", operation: "previous" }],
      ["Play/Pausa", { action: "media", operation: "play-pause" }],
      ["Successivo", { action: "media", operation: "next" }],
      ["Blocca schermo", { action: "lock" }],
    ];
    for (const [label, payload] of actionButtons) {
      const button = makeElement("button", "calendar-today", label);
      button.type = "button";
      button.addEventListener("click", () => {
        let actionPayload = payload;
        if (!actionPayload) {
          const text = window.prompt("Testo della notifica", "Promemoria da NOKK");
          if (text === null) return;
          actionPayload = { action: "notify", text: text.trim() || "Promemoria da NOKK" };
        }
        button.disabled = true;
        void sendAction(actionPayload, label).finally(() => { button.disabled = false; });
      });
      controls.append(button);
    }
    container.replaceChildren(heading, details, controls, actionStatus);
  } catch (error) {
    renderWindowError(container, error.message);
  }
}

function setVoiceStatus(text) {
  voiceStatus.textContent = text;
}

function setAiMuted(muted, announce = true) {
  aiMuted = muted;
  muteToggle.setAttribute("aria-pressed", String(muted));
  muteToggle.classList.toggle("voice-muted", muted);
  const label = muted ? "Riattiva la voce AI" : "Zittisci l'AI";
  muteToggle.setAttribute("aria-label", label);
  muteToggle.title = label;
  setIcon(muteToggle, muted ? "volume-off" : "volume");
  if (muted && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    speechActive = false;
  }
  try {
    localStorage.setItem(AI_MUTED_KEY, muted ? "1" : "0");
  } catch (error) {
    console.warn("Preferenza voce non salvata:", error);
  }
  if (announce) {
    setVoiceStatus(muted
      ? "Voce AI silenziata: le risposte restano solo in chat."
      : "Voce AI riattivata.");
  }
}

function setTheme(theme) {
  const chosen = window.nokkTheme ? window.nokkTheme.apply(theme) : null;
  const isDark = chosen ? chosen.mode === "dark" : theme !== "light";
  const id = chosen ? chosen.id : (isDark ? "dark" : "light");
  document.documentElement.dataset.theme = isDark ? "dark" : "light";
  const label = chosen ? chosen.label : (isDark ? "Notturno" : "Chiaro");
  themeToggle.querySelector("span:last-child").textContent = label;
  setIcon(themeToggle.querySelector("span:first-child"), isDark ? "moon" : "sun");
  themeToggle.setAttribute("aria-label", "Cambia tema");
  themeToggle.title = `Tema: ${label}`;
  if (!chosen) {
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = isDark ? "#191817" : "#f4f8fa";
  }
  if (themeSelect) themeSelect.value = id;
  if (themeSwatches) {
    for (const button of themeSwatches.querySelectorAll("[data-theme-id]")) {
      button.setAttribute("aria-pressed", String(button.dataset.themeId === id));
    }
  }
  try {
    localStorage.setItem("nokk-theme", id);
  } catch (error) {
    console.warn("Preferenza tema non salvata:", error);
  }
}

function renderThemeSwatches() {
  if (!themeSwatches || !window.nokkTheme) return;
  themeSwatches.replaceChildren();
  const active = window.nokkTheme.current().id;
  for (const theme of window.nokkTheme.THEMES) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "theme-swatch";
    button.dataset.themeId = theme.id;
    button.setAttribute("aria-pressed", String(theme.id === active));
    button.setAttribute(
      "aria-label",
      theme.note ? `Tema ${theme.label}: ${theme.note}` : `Tema ${theme.label}`,
    );
    button.title = theme.note ? `${theme.label} · ${theme.note}` : theme.label;
    const dot = document.createElement("span");
    dot.className = "theme-swatch-dot";
    dot.dataset.themeSwatch = theme.id;
    const text = document.createElement("span");
    text.className = "theme-swatch-text";
    const name = document.createElement("strong");
    name.textContent = theme.label;
    text.append(name);
    if (theme.note) {
      const note = document.createElement("small");
      note.textContent = theme.note;
      text.append(note);
    }
    button.append(dot, text);
    button.addEventListener("click", () => setTheme(theme.id));
    themeSwatches.append(button);
  }
}

function base64FromBuffer(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (let offset = 0; offset < bytes.length; offset += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
  }
  return window.btoa(binary);
}

function fileExtension(name) {
  return name.slice(name.lastIndexOf(".")).toLowerCase();
}

function renderPendingAttachments() {
  attachmentList.replaceChildren();
  attachmentList.hidden = pendingAttachments.length === 0;
  for (const [index, attachment] of pendingAttachments.entries()) {
    const chip = document.createElement("div");
    chip.className = "attachment-chip";
    const icon = document.createElement("span");
    icon.className = "attachment-icon";
    icon.append(iconElement(attachment.kind === "image" ? "image" : "file"));
    const name = document.createElement("span");
    name.className = "attachment-name";
    name.textContent = attachment.name;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-attachment";
    remove.append(iconElement("close"));
    remove.setAttribute("aria-label", `Rimuovi ${attachment.name}`);
    remove.addEventListener("click", () => {
      pendingAttachments.splice(index, 1);
      renderPendingAttachments();
    });
    chip.append(icon, name, remove);
    attachmentList.append(chip);
  }
}

async function loadAttachment(file) {
  if (file.size > maxUploadBytes) {
    throw new Error("Ogni file deve essere più piccolo di 4 MB.");
  }
  const extension = fileExtension(file.name);
  if (textFileExtensions.has(extension)) {
    const content = (await file.text()).replace(/^\uFEFF/, "");
    if (!content.trim() || content.length > 150000) {
      throw new Error("Il file è vuoto o contiene troppo testo (limite 150.000 caratteri).");
    }
    return { kind: "text", name: file.name, content, size: file.size };
  }
  if (extension === ".pdf" || extension === ".docx") {
    const data = base64FromBuffer(await file.arrayBuffer());
    const response = await fetch("/api/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: file.name, data }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Estrazione del documento non riuscita.");
    return { kind: "text", name: file.name, content: result.text, size: file.size };
  }
  const mimeType = imageMimeTypes[extension];
  if (mimeType) {
    const data = base64FromBuffer(await file.arrayBuffer());
    return { kind: "image", name: file.name, mime_type: mimeType, data, size: file.size };
  }
  throw new Error("Formato non supportato. Usa testo, PDF, DOCX o immagini PNG/JPG/WEBP/GIF.");
}

async function addFiles(fileList) {
  const files = [...fileList];
  for (const file of files) {
    if (pendingAttachments.length >= maxAttachmentsPerMessage) {
      setVoiceStatus(`Puoi allegare al massimo ${maxAttachmentsPerMessage} file per messaggio.`);
      break;
    }
    if (pendingAttachments.some((item) => item.name === file.name)) continue;
    try {
      const attachment = await loadAttachment(file);
      if (attachment.kind === "image") {
        const images = pendingAttachments.filter((item) => item.kind === "image").length;
        if (images >= maxImagesPerMessage) {
          throw new Error(`Puoi allegare al massimo ${maxImagesPerMessage} immagini per messaggio.`);
        }
      }
      const existingBytes = pendingAttachments.reduce((total, item) => total + item.size, 0);
      if (existingBytes + attachment.size > maxAttachmentBytes) {
        throw new Error(
          `Gli allegati del messaggio superano il limite di ${Math.round(maxAttachmentBytes / (1024 * 1024))} MB.`,
        );
      }
      pendingAttachments.push(attachment);
      renderPendingAttachments();
      setVoiceStatus(`${pendingAttachments.length} file pronti · verranno inviati al provider al tuo invio`);
    } catch (error) {
      setVoiceStatus(`${file.name}: ${error.message}`);
    }
  }
  fileInput.value = "";
}

function updateVoiceButtons() {
  const problem = voiceAvailabilityProblem();
  micToggle.disabled = !configured || Boolean(problem);
  attachButton.disabled = !configured;
  micToggle.classList.toggle("voice-active", voiceMode === "dictation");
  wakeToggle.classList.toggle("voice-active", wakeListeningRequested);
  wakeToggle.setAttribute("aria-pressed", String(wakeListeningRequested));
  wakeToggle.setAttribute(
    "aria-label",
    wakeListeningRequested
      ? "Disattiva wake word"
      : `Attiva wake word ${wakePhraseInput.value.trim() || "Nok"}`,
  );
  wakeToggle.title = wakeListeningRequested
    ? "Disattiva wake word"
    : `Attiva wake word ${wakePhraseInput.value.trim() || "Nok"}`;
  if (problem) {
    micToggle.title = problem;
    wakeToggle.title = problem;
    micToggle.disabled = true;
    wakeToggle.disabled = true;
  } else {
    wakeToggle.disabled = !configured;
    micToggle.title = voiceMode === "dictation"
      ? "Interrompi dettatura"
      : "Detta un messaggio";
  }
}

function wakeWindowSeconds() {
  const value = Number(wakeWindowInput ? wakeWindowInput.value : 5);
  if (!Number.isFinite(value)) return 5;
  return Math.min(15, Math.max(2, Math.round(value)));
}

function preferredAudioMimeType() {
  if (!MediaRecorderAPI || typeof MediaRecorderAPI.isTypeSupported !== "function") {
    return "";
  }
  return ["audio/mp4", "audio/webm;codecs=opus", "audio/webm"].find((type) =>
    MediaRecorderAPI.isTypeSupported(type)
  ) || "";
}

async function transcribeRecording(blob) {
  const data = base64FromBuffer(await blob.arrayBuffer());
  const response = await fetch("/api/transcribe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      audio: data,
      mime_type: blob.type || "audio/webm",
    }),
  });
  const result = await readJsonResponse(response, "Trascrizione non riuscita.");
  if (!response.ok) throw new Error(result.error || "Trascrizione non riuscita.");
  return (result.text || "").trim();
}

async function handleRecording(blob, mode) {
  if (mode === "wake" && !wakeListeningRequested) return;
  setVoiceStatus("Trascrivo…");
  let text = "";
  try {
    text = await transcribeRecording(blob);
  } catch (error) {
    setVoiceStatus(error.message);
    if (mode === "wake") {
      wakeListeningRequested = false;
      wakeDictating = false;
    }
    updateVoiceButtons();
    return;
  }
  if (mode === "wake") {
    const phrase = wakePhraseInput.value.trim() || "Nok";
    const heard = wakeDictationText(text, phrase);
    if (heard === null) {
      setVoiceStatus(`In ascolto di “${phrase}”…`);
    } else {
      wakeDictationStep(heard);
    }
    if (wakeListeningRequested) recordWakeChunk();
    return;
  }
  if (text) appendTranscript(text);
  else setVoiceStatus("Non ho sentito nulla. Riprova.");
  voiceMode = null;
  updateVoiceButtons();
}

async function startAudioRecording(mode) {
  if (!audioRecordingSupported) {
    setVoiceStatus(voiceAvailabilityProblem());
    return;
  }
  try {
    if (!audioStream) {
      audioStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    }
  } catch (error) {
    setVoiceStatus(`Microfono non disponibile: ${error.message || "permesso negato"}.`);
    return;
  }
  const mimeType = preferredAudioMimeType();
  audioChunks = [];
  voiceMode = mode;
  const recorder = new MediaRecorderAPI(audioStream, mimeType ? { mimeType } : undefined);
  audioRecorder = recorder;
  updateVoiceButtons();
  recorder.ondataavailable = (event) => {
    if (event.data && event.data.size) audioChunks.push(event.data);
  };
  recorder.onstop = () => {
    if (audioRecorder === recorder) {
      audioRecorder = null;
      voiceMode = null;
    }
    updateVoiceButtons();
    const blob = new Blob(audioChunks, {
      type: recorder.mimeType || mimeType || "audio/webm",
    });
    audioChunks = [];
    void handleRecording(blob, mode);
  };
  recorder.start();
  setVoiceStatus(
    mode === "wake"
      ? `In ascolto di “${wakePhraseInput.value.trim() || "Nok"}” ogni ${wakeWindowSeconds()} s…`
      : "Sto registrando: tocca il microfono per fermarmi.",
  );
  if (mode === "wake") {
    window.setTimeout(() => {
      if (audioRecorder === recorder && recorder.state === "recording") recorder.stop();
    }, wakeWindowSeconds() * 1000);
  }
}

function recordWakeChunk() {
  if (!wakeListeningRequested || audioRecorder) return;
  void startAudioRecording("wake");
}

function appendTranscript(text) {
  const transcript = text.trim();
  if (!transcript) return;
  const separator = input.value && !/\s$/.test(input.value) ? " " : "";
  input.value += `${separator}${transcript}`;
  resizeComposer();
  input.focus();
}

function scheduleWakeRestart() {
  if (
    !wakeListeningRequested
    || voiceRecognition
    || speechActive
  ) return;
  window.clearTimeout(wakeRestartTimer);
  const delay = Math.min(300 * (2 ** wakeRetryCount), 2000);
  wakeRetryCount = Math.min(wakeRetryCount + 1, 5);
  setVoiceStatus(`Riattivo l’ascolto tra ${delay / 1000} s…`);
  wakeRestartTimer = window.setTimeout(() => {
    wakeRestartTimer = null;
    if (wakeListeningRequested && !voiceRecognition) startRecognition("wake");
  }, delay);
}

function startRecognition(mode) {
  if (mode === "wake" && speechActive) {
    setVoiceStatus("Ascolto sospeso mentre NOKK parla…");
    return;
  }
  const problem = voiceAvailabilityProblem();
  if (problem) {
    setVoiceStatus(problem);
    updateVoiceButtons();
    return;
  }
  const recognition = new SpeechRecognitionAPI();
  recognition.lang = "it-IT";
  recognition.continuous = mode === "wake";
  recognition.interimResults = mode === "wake";
  recognition.maxAlternatives = 1;
  const dictationBase = mode === "dictation" ? input.value : "";
  voiceRecognition = recognition;
  voiceMode = mode;
  updateVoiceButtons();

  recognition.onstart = () => {
    if (voiceRecognition !== recognition) return;
    if (mode === "wake") {
      wakeRetryCount = 0;
      setVoiceStatus(`In ascolto di “${wakePhraseInput.value.trim()}”…`);
    } else {
      setVoiceStatus("Sto ascoltando…");
    }
  };
  recognition.onresult = (event) => {
    if (voiceRecognition !== recognition) return;
    // Non ascoltare la voce sintetica di NOKK: eviterebbe di riconoscersi.
    if (speechActive) return;
    if (mode === "dictation") {
      const base = dictationBase;
      let finalText = "";
      let interimText = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        const result = event.results[index];
        const transcript = (result[0]?.transcript || "").trim();
        if (!transcript) continue;
        if (result.isFinal) finalText += `${finalText ? " " : ""}${transcript}`;
        else interimText += `${interimText ? " " : ""}${transcript}`;
      }
      const spoken = [finalText, interimText].filter(Boolean).join(" ");
      if (spoken) {
        const separator = base && !/\s$/.test(base) ? " " : "";
        input.value = `${base}${separator}${spoken}`;
        resizeComposer();
      }
      if (finalText) {
        wakeListeningRequested = false;
        recognition.stop();
      }
      return;
    }

    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const result = event.results[index];
      if (!result.isFinal) continue;
      const transcript = result[0].transcript.trim();
      const phrase = wakePhraseInput.value.trim() || "Nok";
      const heard = wakeDictationText(transcript, phrase);
      if (heard === null) continue;
      wakeDictationStep(heard);
    }
  };
  recognition.onerror = (event) => {
    if (voiceRecognition !== recognition) return;
    const messagesByError = {
      "not-allowed": voiceInIframe
        ? "Accesso al microfono negato. Se NOKK è dentro un riquadro, aprilo in una scheda del browser e riprova."
        : "Accesso al microfono negato. Controlla i permessi del browser.",
      "service-not-allowed": "Il browser non consente il servizio di riconoscimento vocale.",
      "audio-capture": "Microfono non disponibile. Controlla il dispositivo audio.",
      "language-not-supported": "Il riconoscimento vocale non supporta la lingua italiana.",
      network: "Servizio vocale non raggiungibile. Controlla la connessione.",
    };
    setVoiceStatus(
      messagesByError[event.error]
      || (event.error === "no-speech" ? "Non ho sentito la voce." : `Errore vocale: ${event.error}.`),
    );
    if ([
      "not-allowed",
      "service-not-allowed",
      "audio-capture",
      "language-not-supported",
    ].includes(event.error)) {
      wakeListeningRequested = false;
      wakeDictating = false;
      window.clearTimeout(wakeRestartTimer);
    } else if (wakeListeningRequested && !voiceRecognition) {
      scheduleWakeRestart();
    }
    updateVoiceButtons();
  };
  recognition.onend = () => {
    if (voiceRecognition !== recognition) return;
    const endedMode = voiceMode;
    voiceRecognition = null;
    voiceMode = null;
    updateVoiceButtons();
    if (wakeListeningRequested) {
      scheduleWakeRestart();
    } else if (!wakeListeningRequested && endedMode === "dictation") {
      setVoiceStatus("Dettatura terminata. Rivedi il testo prima di inviarlo.");
    } else if (!wakeListeningRequested && endedMode === "wake") {
      setVoiceStatus("Wake word disattivata.");
    }
  };
  try {
    recognition.start();
  } catch (error) {
    voiceRecognition = null;
    voiceMode = null;
    updateVoiceButtons();
    if (mode === "wake" && wakeListeningRequested) {
      setVoiceStatus(`Microfono non disponibile: ${error.message}`);
      scheduleWakeRestart();
    } else {
      setVoiceStatus(`Impossibile avviare il microfono: ${error.message}`);
    }
  }
}

function stopRecognition({ keepWakeRequested = false } = {}) {
  if (!keepWakeRequested) {
    wakeListeningRequested = false;
    wakeDictating = false;
  }
  window.clearTimeout(wakeRestartTimer);
  if (voiceRecognition) voiceRecognition.stop();
  if (audioRecorder && audioRecorder.state === "recording") audioRecorder.stop();
  if (audioStream) {
    for (const track of audioStream.getTracks()) track.stop();
    audioStream = null;
  }
  updateVoiceButtons();
}

function startDictation() {
  if (!configured) return;
  if (voiceMode === "dictation") {
    stopRecognition();
    return;
  }
  if (!nativeVoiceSupported) {
    void startAudioRecording("dictation");
    return;
  }
  if (voiceRecognition) {
    stopRecognition();
    window.setTimeout(() => startRecognition("dictation"), 250);
    return;
  }
  startRecognition("dictation");
}
function toggleWakeWord() {
  const problem = voiceAvailabilityProblem();
  if (problem) {
    setVoiceStatus(problem);
    return;
  }
  if (wakeListeningRequested) {
    stopRecognition();
    wakeDictating = false;
    wakeRetryCount = 0;
    setVoiceStatus("Wake word disattivata.");
    return;
  }
  wakeListeningRequested = true;
  wakeRetryCount = 0;
  if (voiceRecognition) {
    voiceRecognition.stop();
    window.setTimeout(() => {
      if (wakeListeningRequested && !voiceRecognition) startRecognition("wake");
    }, 250);
  } else if (nativeVoiceSupported) {
    startRecognition("wake");
  } else {
    recordWakeChunk();
  }
}

const VOICE_PREFS_KEY = "nokk-voice-prefs";

function loadVoicePrefs() {
  try {
    const saved = JSON.parse(window.localStorage.getItem(VOICE_PREFS_KEY) || "{}");
    return {
      uri: typeof saved.uri === "string" ? saved.uri : "",
      rate: Number.isFinite(saved.rate) ? Math.min(2, Math.max(0.5, saved.rate)) : 1,
      pitch: Number.isFinite(saved.pitch) ? Math.min(2, Math.max(0.5, saved.pitch)) : 1,
    };
  } catch {
    return { uri: "", rate: 1, pitch: 1 };
  }
}

function saveVoicePrefs() {
  try {
    window.localStorage.setItem(VOICE_PREFS_KEY, JSON.stringify({
      uri: ttsVoiceSelect.value,
      rate: Number(ttsRateInput.value),
      pitch: Number(ttsPitchInput.value),
    }));
  } catch {
    // La sintesi funziona anche senza preferenze salvate.
  }
}

function updateVoiceOutputs() {
  ttsRateValue.textContent = `${Number(ttsRateInput.value).toFixed(2)}×`;
  ttsPitchValue.textContent = Number(ttsPitchInput.value).toFixed(2);
}

function populateVoiceOptions() {
  if (!("speechSynthesis" in window) || !ttsVoiceSelect) return;
  const voices = window.speechSynthesis.getVoices();
  if (!voices.length) return;
  const saved = loadVoicePrefs();
  const current = ttsVoiceSelect.value || saved.uri;
  ttsVoiceSelect.replaceChildren();
  const fallback = document.createElement("option");
  fallback.value = "";
  fallback.textContent = "Voce predefinita del browser";
  ttsVoiceSelect.append(fallback);
  for (const voice of voices) {
    const option = document.createElement("option");
    option.value = voice.voiceURI;
    option.textContent = `${voice.name} · ${voice.lang}`;
    ttsVoiceSelect.append(option);
  }
  ttsVoiceSelect.value = voices.some((voice) => voice.voiceURI === current)
    ? current
    : "";
}

function initVoiceSettings() {
  if (!ttsVoiceSelect) return;
  const saved = loadVoicePrefs();
  ttsRateInput.value = String(saved.rate);
  ttsPitchInput.value = String(saved.pitch);
  updateVoiceOutputs();
  populateVoiceOptions();
  if ("speechSynthesis" in window) {
    window.speechSynthesis.addEventListener?.("voiceschanged", populateVoiceOptions);
  }
  ttsRateInput.addEventListener("input", () => {
    updateVoiceOutputs();
    saveVoicePrefs();
  });
  ttsPitchInput.addEventListener("input", () => {
    updateVoiceOutputs();
    saveVoicePrefs();
  });
  ttsVoiceSelect.addEventListener("change", saveVoicePrefs);
  ttsTestButton.addEventListener("click", () => {
    if (!("speechSynthesis" in window)) {
      ttsTestStatus.textContent = "Questo browser non supporta la sintesi vocale.";
      return;
    }
    ttsTestStatus.textContent = "Prova della voce…";
    speakText(
      "Ciao, sono NOKK. Questa è la voce che userò per leggere le risposte.",
      { force: true },
    );
    window.setTimeout(() => {
      ttsTestStatus.textContent = "Se non senti nulla, controlla il volume del sistema o scegli un'altra voce.";
    }, 1200);
  });
}

function speakText(text, { force = false } = {}) {
  if (aiMuted && !force) return;
  if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
    setVoiceStatus("Sintesi vocale non supportata da questo browser.");
    return;
  }
  const rendered = document.createElement("div");
  renderMarkdown(rendered, text);
  const blockTags = new Set([
    "BLOCKQUOTE", "DIV", "H1", "H2", "H3", "H4", "H5", "H6",
    "LI", "P", "PRE", "TR",
  ]);
  function collectSpeechText(node) {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent;
    if (node.nodeName === "BR") return "\n";
    const content = [...node.childNodes].map(collectSpeechText).join("");
    return blockTags.has(node.nodeName) ? `${content}\n` : content;
  }
  const speechText = collectSpeechText(rendered)
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  const utterance = new SpeechSynthesisUtterance(speechText || text);
  const prefs = loadVoicePrefs();
  const voices = window.speechSynthesis.getVoices();
  const voice = prefs.uri
    ? voices.find((item) => item.voiceURI === prefs.uri)
    : voices.find((item) => item.lang?.startsWith("it")) || null;
  utterance.lang = voice?.lang || "it-IT";
  if (voice) utterance.voice = voice;
  utterance.rate = prefs.rate;
  utterance.pitch = prefs.pitch;
  window.speechSynthesis.cancel();
  window.clearTimeout(speechSafetyTimer);
  speechActive = true;
  const finish = () => {
    window.clearTimeout(speechSafetyTimer);
    speechActive = false;
    if (wakeListeningRequested && !voiceRecognition) scheduleWakeRestart();
  };
  // Alcuni browser non emettono onend dopo un annullamento.
  speechSafetyTimer = window.setTimeout(finish, 20000);
  utterance.onstart = () => setVoiceStatus("Lettura vocale in corso…");
  utterance.onend = () => {
    finish();
    setVoiceStatus("Lettura vocale terminata.");
  };
  utterance.onerror = (event) => {
    finish();
    if (event.error === "canceled" || event.error === "interrupted") return;
    setVoiceStatus(`Lettura vocale non riuscita: ${event.error}.`);
  };
  window.speechSynthesis.speak(utterance);
}

function renderWorkflows() {
  workflowList.replaceChildren();
  workflowEmpty.hidden = workflows.length > 0;
  for (const workflow of workflows) {
    const card = document.createElement("article");
    card.className = "workflow-card-item";
    const title = document.createElement("h3");
    title.textContent = workflow.name;
    const description = document.createElement("p");
    description.textContent = workflow.prompt;
    const actions = document.createElement("div");
    actions.className = "workflow-card-actions";
    const useButton = document.createElement("button");
    useButton.type = "button";
    useButton.className = "workflow-use";
    useButton.textContent = "Rivedi nella chat";
    useButton.disabled = !configured;
    useButton.addEventListener("click", () => {
      let text = workflow.prompt;
      for (const parameter of workflow.parameters || []) {
        text = text.split(`{{${parameter.name}}}`).join(parameter.default || "");
      }
      input.value = text;
      resizeComposer();
      welcome.hidden = true;
      setWorkflowPanelVisible(false);
      input.focus();
    });
    const runButton = document.createElement("button");
    runButton.type = "button";
    runButton.className = "workflow-use";
    runButton.textContent = "Esegui";
    runButton.disabled = !configured;
    runButton.addEventListener("click", async () => {
      const values = {};
      for (const parameter of workflow.parameters || []) {
        const value = window.prompt(
          parameter.description || `Valore per ${parameter.name}`,
          parameter.default || "",
        );
        if (value === null) return;
        values[parameter.name] = value;
      }
      try {
        const response = await fetch("/api/workflows/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: workflow.id, values }),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Avvio non riuscito.");
        window.alert("Procedura avviata: il risultato comparirà qui tra poco.");
        window.setTimeout(async () => {
          const refreshed = await fetch("/api/config").then((item) => item.json());
          workflows = refreshed.workflows || workflows;
          renderWorkflows();
        }, 6000);
      } catch (error) {
        window.alert(error.message);
      }
    });
    const editButton = document.createElement("button");
    editButton.type = "button";
    editButton.className = "workflow-edit";
    editButton.textContent = "Modifica";
    editButton.addEventListener("click", () => openWorkflowEditor(workflow));
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "workflow-delete";
    deleteButton.textContent = "Elimina";
    deleteButton.addEventListener("click", () => deleteWorkflow(workflow));
    actions.append(runButton, useButton, editButton, deleteButton);
    card.append(title, description);
    if (workflow.schedule_enabled) {
      const dayNames = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab", "Dom"];
      const days = (workflow.schedule_days || [])
        .map((day) => dayNames[day])
        .filter(Boolean);
      const schedule = document.createElement("p");
      schedule.className = "workflow-schedule";
      schedule.textContent = `Programmata: ${days.join(", ") || "nessun giorno"} alle ${workflow.schedule_time || "07:00"}`;
      card.append(schedule);
    }
    if (workflow.last_run) {
      let when = workflow.last_run;
      try { when = new Date(workflow.last_run).toLocaleString("it-IT"); } catch {}
      const lastRun = document.createElement("p");
      lastRun.className = "workflow-last-run";
      lastRun.textContent = `Ultima esecuzione: ${when} · ${workflow.last_status === "ok" ? "completata" : "errore"}`;
      card.append(lastRun);
      if (workflow.last_result) {
        const details = document.createElement("details");
        details.className = "workflow-last-result";
        const summary = document.createElement("summary");
        summary.textContent = "Risultato";
        const body = document.createElement("p");
        body.textContent = workflow.last_result;
        details.append(summary, body);
        card.append(details);
      }
    }
    card.append(actions);
    workflowList.append(card);
  }
}

async function loadTelegramStatus() {
  const response = await fetch("/api/telegram");
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Stato Telegram non disponibile.");
  if (result.configured) {
    const username = result.bot_username ? ` @${result.bot_username}` : "";
    telegramStatus.textContent = `Bot collegato${username} · ${result.authorized_chats} chat autorizzate`;
  } else {
    telegramStatus.textContent = "Bot non collegato";
  }
  telegramAuthorizedChatCount = result.authorized_chats;
  telegramPairButton.disabled = !result.configured;
  telegramDisconnectButton.hidden = !result.configured;
  telegramReminderEnabled.checked = result.reminder_enabled !== false;
  telegramReminderTime.value = result.reminder_time || "07:00";
  return result;
}

async function sendTelegramAction(payload) {
  const response = await fetch("/api/telegram", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Operazione Telegram non riuscita.");
  return result;
}

async function loadApiKeys() {
  const response = await fetch("/api/api-keys");
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Stato API non disponibile.");
  apiEnabledInput.checked = Boolean(result.enabled);
  renderApiStatus(result);
  renderApiKeys(result.keys || []);
  return result;
}

function renderApiStatus(state) {
  if (!state.enabled) {
    apiStatus.textContent = "API disattivata";
    return;
  }
  const count = state.keys.length;
  apiStatus.textContent = count
    ? `API attiva · ${count} ${count === 1 ? "chiave" : "chiavi"}`
    : "API attiva · nessuna chiave";
}

function renderApiKeys(keys) {
  apiKeyList.innerHTML = "";
  if (!keys.length) {
    const empty = document.createElement("li");
    empty.className = "api-key-empty";
    empty.textContent = "Nessuna chiave: creane una per collegare uno script o l’estensione.";
    apiKeyList.append(empty);
    return;
  }
  keys.forEach((key) => {
    const item = document.createElement("li");
    item.className = "api-key-item";
    const label = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = key.name;
    const meta = document.createElement("small");
    const created = (key.created_at || "").slice(0, 10);
    meta.textContent = `…${key.hint}${created ? ` · creata il ${created}` : ""}`;
    label.append(name, meta);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "telegram-action telegram-disconnect";
    remove.textContent = "Revoca";
    remove.addEventListener("click", async () => {
      remove.disabled = true;
      try {
        await sendApiAction({ action: "revoke", id: key.id });
        await loadApiKeys();
      } catch (error) {
        apiStatus.textContent = error.message;
      } finally {
        remove.disabled = false;
      }
    });
    item.append(label, remove);
    apiKeyList.append(item);
  });
}

async function sendApiAction(payload) {
  const response = await fetch("/api/api-keys", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Operazione API non riuscita.");
  return result;
}

async function loadGoogleCalendarStatus() {
  const response = await fetch("/api/google-calendar");
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "Stato Google Calendar non disponibile.");
  }
  if (result.connected) {
    googleCalendarStatus.textContent = result.account
      ? `Google Calendar collegato · ${result.account}`
      : `Google Calendar collegato · calendario ${result.calendar_id}`;
  } else if (result.configured) {
    googleCalendarStatus.textContent = "Credenziali salvate · calendario non collegato";
  } else {
    googleCalendarStatus.textContent = "Google Calendar non collegato";
  }
  if (result.client_id && !googleClientIdInput.value) {
    googleClientIdInput.value = result.client_id;
  }
  if (result.calendar_id) googleCalendarIdInput.value = result.calendar_id;
  if (result.redirect_uri) {
    googleCalendarRedirectHelp.textContent =
      `Registra questo URI di reindirizzamento nel client OAuth Google: ${result.redirect_uri}`;
  }
  googleCalendarConnectButton.disabled = !result.configured;
  googleCalendarDisconnectButton.hidden = !result.connected;
  return result;
}

async function sendGoogleCalendarAction(payload) {
  const response = await fetch("/api/google-calendar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.error || "Operazione Google Calendar non riuscita.");
  }
  return result;
}

async function handleGoogleCalendarReturn() {
  const params = new URLSearchParams(window.location.search);
  const outcome = params.get("google_calendar");
  if (!outcome) return;
  window.history.replaceState(null, "", window.location.pathname);
  openSettings("Google Calendar");
  try {
    await loadGoogleCalendarStatus();
  } catch (error) {
    googleCalendarStatus.textContent = error.message;
    return;
  }
  if (outcome === "connected") {
    googleCalendarStatus.textContent = "Google Calendar collegato.";
  } else if (outcome === "denied") {
    googleCalendarStatus.textContent =
      "Collegamento annullato: nessun permesso concesso.";
  } else {
    googleCalendarStatus.textContent =
      "Collegamento non riuscito. Controlla client ID, client secret e URI di reindirizzamento.";
  }
}

async function deleteWorkflow(workflow) {
  if (!window.confirm(`Eliminare la procedura "${workflow.name}"?`)) return;
  try {
    const response = await fetch("/api/workflows", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "delete", id: workflow.id }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Eliminazione non riuscita.");
    workflows = result.workflows;
    renderWorkflows();
  } catch (error) {
    window.alert(error.message);
  }
}

let modelCatalog = null;
let modelSaving = false;

const modelSourceLabels = {
  nokk: "Elenco letto dal server NOKK (nokk.dpdns.org).",
  ollama: "Sito NOKK non raggiungibile: elenco letto dai modelli di Ollama locale.",
  none: "Nessun modello trovato: il sito NOKK e Ollama locale non rispondono.",
};

function setModelFeedback(message, isError = false) {
  modelFeedback.hidden = !message;
  modelFeedback.textContent = message || "";
  modelFeedback.classList.toggle("model-feedback-error", Boolean(message && isError));
  modelFeedback.classList.toggle("model-feedback-ok", Boolean(message && !isError));
}

function showWelcomeModelTip(suggested, firstStart) {
  if (firstStart && suggested) {
    welcomeModelTip.hidden = false;
    welcomeModelTip.textContent = `Modello suggerito per questo PC: ${suggested}. Puoi cambiarlo quando vuoi in Impostazioni → Modello AI.`;
  } else {
    welcomeModelTip.hidden = true;
    welcomeModelTip.textContent = "";
  }
}

function renderModelCatalog(catalog) {
  if (!catalog) return;
  modelCatalog = catalog;
  modelInUse.textContent = `Modello in uso: ${catalog.current || "—"}`;
  if (catalog.forced && catalog.forced_model) {
    modelTip.textContent = `NOKK_LIGHT_MODE è attivo: il modello è forzato a ${catalog.forced_model}. Togli la variabile d'ambiente per scegliere liberamente.`;
  } else if (catalog.tip) {
    modelTip.textContent = `${catalog.tip} La scelta vale subito per NOKK e per questa pagina.`;
  }
  const models = Array.isArray(catalog.models) ? catalog.models : [];
  nokkModelSelect.replaceChildren();
  if (!models.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "Nessun modello disponibile";
    nokkModelSelect.append(option);
    nokkModelSelect.disabled = true;
  } else {
    nokkModelSelect.disabled = false;
    if (catalog.current && !models.includes(catalog.current)) {
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "Scegli un modello…";
      nokkModelSelect.append(placeholder);
    }
    models.forEach((name) => {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      nokkModelSelect.append(option);
    });
    nokkModelSelect.value = models.includes(catalog.current) ? catalog.current : "";
  }
  modelSource.textContent = modelSourceLabels[catalog.source] || modelSourceLabels.none;
  modelSaveButton.disabled = !models.length;
  showWelcomeModelTip(catalog.suggested, catalog.first_start);
}

async function loadModels() {
  const response = await fetch("/api/models");
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(result.error || "Non riesco a leggere l'elenco dei modelli.");
  }
  renderModelCatalog(result);
  return result;
}

async function saveModelChoice() {
  if (modelSaving) return;
  const chosen = nokkModelSelect.value;
  setModelFeedback("");
  if (!chosen) {
    setModelFeedback("Scegli un modello dall'elenco.", true);
    return;
  }
  modelSaving = true;
  modelSaveButton.disabled = true;
  modelSaveButton.textContent = "Salvataggio...";
  try {
    const response = await fetch("/api/models", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: chosen }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(result.error || "Salvataggio del modello non riuscito.");
    }
    await loadConfig();
    renderModelCatalog(result);
    setModelFeedback(`Modello aggiornato: ${result.model || chosen}.`, false);
  } catch (error) {
    setModelFeedback(error.message, true);
  } finally {
    modelSaving = false;
    modelSaveButton.disabled = !(modelCatalog && modelCatalog.models && modelCatalog.models.length);
    modelSaveButton.textContent = "Salva modello";
  }
}

modelSaveButton.addEventListener("click", () => {
  void saveModelChoice();
});
modelRefreshButton.addEventListener("click", async () => {
  modelRefreshButton.disabled = true;
  setModelFeedback("");
  try {
    await loadModels();
  } catch (error) {
    setModelFeedback(error.message, true);
  } finally {
    modelRefreshButton.disabled = false;
  }
});

function setConfigured(isConfigured, provider, model) {
  configured = isConfigured;
  input.disabled = !configured;
  sendButton.disabled = !configured || sending;
  input.placeholder = configured ? "Scrivi un messaggio..." : "Configura un provider per iniziare...";
  const providerName = providerLabels[provider] || provider;
  connectionLabel.textContent = configured ? `${providerName} · ${model}` : "Configura un provider";
  welcomeSetup.hidden = configured || configuredProviders.size > 0;
  document.querySelector(".status-dot").classList.toggle("connected", configured);
  updateVoiceButtons();
}

function appendInlineMarkdown(parent, text, depth = 0) {
  if (depth > 8) {
    parent.append(document.createTextNode(text));
    return;
  }

  let cursor = 0;
  while (cursor < text.length) {
    let match = null;
    let element = null;
    let content = "";
    let nextCursor = cursor;

    if (text[cursor] === "`") {
      const end = text.indexOf("`", cursor + 1);
      if (end > cursor + 1) {
        element = document.createElement("code");
        content = text.slice(cursor + 1, end);
        nextCursor = end + 1;
      }
    } else if (text[cursor] === "[") {
      match = text.slice(cursor).match(/^\[([^\]]+)\]\(([^)\s]+)(?:\s+["']([^"']*)["'])?\)/);
      if (match) {
        try {
          const url = new URL(match[2], window.location.href);
          if (["http:", "https:", "mailto:"].includes(url.protocol)) {
            element = document.createElement("a");
            element.href = url.href;
            element.rel = "noopener noreferrer";
            if (url.protocol !== "mailto:") element.target = "_blank";
            content = match[1];
            nextCursor = cursor + match[0].length;
          }
        } catch {
          // Leave malformed or unsafe links as plain text.
        }
      }
    } else {
      const delimiter = text.startsWith("**", cursor) ? "**"
        : text.startsWith("__", cursor) ? "__"
          : text.startsWith("~~", cursor) ? "~~"
            : text[cursor] === "*" || text[cursor] === "_" ? text[cursor] : "";
      if (delimiter) {
        const end = text.indexOf(delimiter, cursor + delimiter.length);
        const contentStart = cursor + delimiter.length;
        const before = text[cursor - 1] || "";
        const after = end === -1 ? "" : text[end + delimiter.length] || "";
        const underscoreBoundaries = delimiter !== "_"
          || (!before || /[\s([{>]/.test(before))
            && (!after || /[\s.,!?;:)\]}>]/.test(after));
        if (
          end > contentStart
          && !/\s/.test(text[contentStart])
          && underscoreBoundaries
        ) {
          element = document.createElement(
            delimiter.length === 2 && delimiter !== "~~" ? "strong"
              : delimiter === "~~" ? "del" : "em",
          );
          content = text.slice(cursor + delimiter.length, end);
          nextCursor = end + delimiter.length;
        }
      }
    }

    if (element) {
      if (element.tagName === "CODE") element.textContent = content;
      else appendInlineMarkdown(element, content, depth + 1);
      parent.append(element);
      cursor = nextCursor;
      continue;
    }

    const nextSpecial = text.slice(cursor + 1).search(/[`[*_~]/);
    const textEnd = nextSpecial === -1 ? text.length : cursor + 1 + nextSpecial;
    parent.append(document.createTextNode(text.slice(cursor, textEnd)));
    cursor = textEnd;
  }
}

function renderMarkdown(parent, source) {
  const lines = source.replace(/\r\n?/g, "\n").split("\n");
  let index = 0;

  function isTableSeparator(line) {
    return /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(line) && line.includes("-");
  }

  function isListItem(line) {
    return /^\s{0,3}(?:[-+*]|\d+[.)])\s+/.test(line);
  }

  function isBlockStart(line, nextLine = "") {
    return /^\s{0,3}(?:#{1,6}\s|```|~~~|>|(?:[-*_]\s*){3,}$)/.test(line)
      || isListItem(line)
      || (line.includes("|") && isTableSeparator(nextLine));
  }

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    const fence = line.match(/^\s{0,3}(`{3,}|~{3,})\s*([A-Za-z0-9_+-]*)?.*$/);
    if (fence) {
      const marker = fence[1][0];
      const codeLines = [];
      index += 1;
      while (index < lines.length && !new RegExp(`^\\s{0,3}${marker}{${fence[1].length},}\\s*$`).test(lines[index])) {
        codeLines.push(lines[index]);
        index += 1;
      }
      if (index < lines.length) index += 1;
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      if (fence[2]) code.className = `language-${fence[2]}`;
      code.textContent = codeLines.join("\n");
      pre.append(code);
      parent.append(pre);
      continue;
    }

    const heading = line.match(/^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$/);
    if (heading) {
      const element = document.createElement(`h${heading[1].length}`);
      appendInlineMarkdown(element, heading[2]);
      parent.append(element);
      index += 1;
      continue;
    }

    if (/^\s{0,3}(?:(\*\s*){3,}|(-\s*){3,}|(_\s*){3,})$/.test(line)) {
      parent.append(document.createElement("hr"));
      index += 1;
      continue;
    }

    if (line.includes("|") && isTableSeparator(lines[index + 1] || "")) {
      const table = document.createElement("table");
      const header = document.createElement("thead");
      const headerRow = document.createElement("tr");
      const cells = (value) => value.trim().replace(/^\||\|$/g, "").split("|");
      for (const cellText of cells(line)) {
        const cell = document.createElement("th");
        appendInlineMarkdown(cell, cellText.trim());
        headerRow.append(cell);
      }
      header.append(headerRow);
      table.append(header);
      index += 2;
      const rows = document.createElement("tbody");
      while (index < lines.length && lines[index].includes("|") && lines[index].trim()) {
        const row = document.createElement("tr");
        for (const cellText of cells(lines[index])) {
          const cell = document.createElement("td");
          appendInlineMarkdown(cell, cellText.trim());
          row.append(cell);
        }
        rows.append(row);
        index += 1;
      }
      table.append(rows);
      parent.append(table);
      continue;
    }

    if (/^\s{0,3}>/.test(line)) {
      const quoteLines = [];
      while (index < lines.length && /^\s{0,3}>/.test(lines[index])) {
        quoteLines.push(lines[index].replace(/^\s{0,3}>\s?/, ""));
        index += 1;
      }
      const quote = document.createElement("blockquote");
      renderMarkdown(quote, quoteLines.join("\n"));
      parent.append(quote);
      continue;
    }

    if (isListItem(line)) {
      const ordered = /^\s{0,3}\d+[.)]\s+/.test(line);
      const list = document.createElement(ordered ? "ol" : "ul");
      while (index < lines.length && isListItem(lines[index])) {
        const itemText = lines[index].replace(/^\s{0,3}(?:[-+*]|\d+[.)])\s+/, "");
        const item = document.createElement("li");
        appendInlineMarkdown(item, itemText);
        list.append(item);
        index += 1;
      }
      parent.append(list);
      continue;
    }

    const paragraphLines = [line.trim()];
    index += 1;
    while (
      index < lines.length
      && lines[index].trim()
      && !isBlockStart(lines[index], lines[index + 1] || "")
    ) {
      paragraphLines.push(lines[index].trim());
      index += 1;
    }
    const paragraph = document.createElement("p");
    appendInlineMarkdown(paragraph, paragraphLines.join(" "));
    parent.append(paragraph);
  }
}

function appendAttachmentPreviews(parent, attachments) {
  if (!attachments?.length) return;
  const group = document.createElement("div");
  group.className = "message-attachments";
  for (const attachment of attachments) {
    const item = document.createElement("div");
    item.className = "message-attachment";
    if (attachment.kind === "image") {
      const image = document.createElement("img");
      image.src = `data:${attachment.mime_type};base64,${attachment.data}`;
      image.alt = attachment.name;
      item.append(image);
    } else {
      const icon = document.createElement("span");
      icon.append(iconElement("file"));
      item.append(icon);
    }
    const name = document.createElement("span");
    name.textContent = attachment.name;
    item.append(name);
    group.append(item);
  }
  parent.append(group);
}

function appendExportLinks(parent, artifacts) {
  if (!artifacts?.length) return;
  const group = document.createElement("div");
  group.className = "message-attachments";
  for (const artifact of artifacts) {
    const link = document.createElement("a");
    link.className = "message-attachment";
    link.href = artifact.url;
    link.download = artifact.filename || "";
    link.title = `Scarica ${artifact.filename || "il file esportato"}`;
    const icon = document.createElement("span");
    icon.append(iconElement("file"));
    const name = document.createElement("span");
    name.textContent = artifact.filename || "File esportato";
    link.append(icon, name);
    group.append(link);
  }
  parent.append(group);
}

async function copyTextToClipboard(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    // Plain http and older browsers need the selection based fallback.
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.top = "-1000px";
  area.style.opacity = "0";
  document.body.append(area);
  area.select();
  let copied = false;
  try {
    copied = document.execCommand("copy");
  } catch {
    copied = false;
  }
  area.remove();
  return copied;
}

function addCopyButton(body, text) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy-message";
  button.setAttribute("aria-label", "Copia questo messaggio");
  button.title = "Copia questo messaggio";
  button.append(iconElement("copy"));
  button.addEventListener("click", async () => {
    const copied = await copyTextToClipboard(text);
    setIcon(button, copied ? "check" : "close");
    button.title = copied ? "Copiato" : "Copia non riuscita";
    button.classList.toggle("copied", copied);
    clearTimeout(button.copyTimer);
    button.copyTimer = window.setTimeout(() => {
      setIcon(button, "copy");
      button.title = "Copia questo messaggio";
      button.classList.remove("copied");
    }, 1600);
  });
  messageActionsHost(body).append(button);
}

function messageActionsHost(body) {
  const host = body.parentElement?.classList.contains("message") ? body.parentElement : body;
  let actions = host.querySelector(":scope > .message-actions");
  if (!actions) {
    actions = document.createElement("div");
    actions.className = "message-actions";
    host.append(actions);
  }
  return actions;
}

function addMessageAction(body, label, title, onClick, className = "") {
  const actions = messageActionsHost(body);
  const button = document.createElement("button");
  button.type = "button";
  button.className = `message-action ${className}`.trim();
  button.textContent = label;
  button.title = title;
  button.setAttribute("aria-label", title);
  button.addEventListener("click", onClick);
  actions.append(button);
  return button;
}

function downloadTextFile(filename, content, mimeType = "text/markdown;charset=utf-8") {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const usageStorageKey = "nokk-usage-v1";
const draftStorageKey = "nokk-draft-v1";
// Indicative prices in USD per million tokens; only used for a local estimate.
const modelPrices = {
  "gpt-4o-mini": { input: 0.15, output: 0.6 },
  "gpt-4o": { input: 2.5, output: 10 },
  "gpt-4.1-mini": { input: 0.4, output: 1.6 },
  "claude-3-5-haiku-latest": { input: 0.8, output: 4 },
  "claude-3-5-sonnet-latest": { input: 3, output: 15 },
  "gemini-2.0-flash": { input: 0.1, output: 0.4 },
  "gemini-1.5-flash": { input: 0.075, output: 0.3 },
  "mistral-small-latest": { input: 0.1, output: 0.3 },
  "llama-3.3-70b-versatile": { input: 0.59, output: 0.79 },
  "deepseek-chat": { input: 0.27, output: 1.1 },
  "grok-2-latest": { input: 2, output: 10 },
};

async function rememberFact(text, button) {
  const suggestion = String(text || "").slice(0, 500);
  const fact = window.prompt("Cosa vuoi che NOKK ricordi?", suggestion);
  if (fact === null) return;
  const clean = fact.trim().slice(0, 500);
  if (!clean) return;
  button.disabled = true;
  try {
    const currentResponse = await fetch("/api/memory");
    const current = await readJsonResponse(currentResponse, "Memoria non disponibile.");
    if (!currentResponse.ok) throw new Error(current.error || "Memoria non disponibile.");
    const memories = Array.isArray(current.memories) ? current.memories : [];
    if (memories.includes(clean)) {
      button.textContent = "Già in memoria";
      return;
    }
    memories.push(clean);
    const response = await fetch("/api/memory", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "save", memories: memories.slice(-60) }),
    });
    const result = await readJsonResponse(response, "Impossibile salvare la memoria.");
    if (!response.ok) throw new Error(result.error || "Impossibile salvare la memoria.");
    button.textContent = "Salvato ✓";
  } catch (error) {
    window.alert(error.message);
  } finally {
    button.disabled = false;
  }
}

function estimateTokens(text) {
  return Math.max(0, Math.ceil(String(text || "").length / 4));
}

function estimateConversationTokens(list) {
  return (Array.isArray(list) ? list : []).reduce((total, message) => {
    let cost = estimateTokens(message?.content) + 8;
    for (const attachment of message?.attachments || []) {
      cost += attachment?.kind === "image" ? 900 : estimateTokens(attachment?.content);
    }
    return total + cost;
  }, 0);
}

function showCompactionStatus(text, timeout = 9000) {
  if (!compactionStatus) return;
  window.clearTimeout(compactionStatusTimer);
  compactionStatus.textContent = text;
  compactionStatus.hidden = !text;
  if (text && timeout > 0) {
    compactionStatusTimer = window.setTimeout(() => {
      compactionStatus.hidden = true;
    }, timeout);
  }
}

async function compactConversation({ force = false } = {}) {
  if (!messages.length) {
    showCompactionStatus("Non c'è ancora niente da compattare.");
    return false;
  }
  if (!force) showCompactionStatus("La chat è lunga: compattazione automatica...", 0);
  try {
    const response = await fetch("/api/chat/compact", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages,
        budget: contextTokenBudget,
        threshold: autoCompactThreshold,
        force,
      }),
    });
    const result = await readJsonResponse(response, "Compattazione non riuscita.");
    if (!response.ok) throw new Error(result.error || "Compattazione non riuscita.");
    if (!result.compacted) {
      showCompactionStatus("La chat è già abbastanza compatta.");
      return false;
    }
    messages.length = 0;
    messages.push(...result.messages);
    loadConversation(messages);
    showCompactionStatus(
      `Chat compattata: ${result.removed} messaggi riassunti `
      + `(da circa ${result.tokens_before} a ${result.tokens_after} token).`,
    );
    return true;
  } catch (error) {
    showCompactionStatus(error.message);
    return false;
  }
}

async function maybeAutoCompactChat() {
  if (!autoCompactEnabled) return false;
  const used = estimateConversationTokens(messages);
  if (used <= contextTokenBudget * (autoCompactThreshold / 100)) return false;
  return compactConversation();
}

function loadUsage() {
  try {
    const parsed = JSON.parse(window.localStorage.getItem(usageStorageKey) || "[]");
    return Array.isArray(parsed) ? parsed.filter((entry) => entry && typeof entry === "object") : [];
  } catch {
    return [];
  }
}

function saveUsage(entries) {
  try {
    window.localStorage.setItem(usageStorageKey, JSON.stringify(entries));
  } catch {
    // Private browsing can refuse storage: the chat keeps working without it.
  }
}

function recordUsage(provider, model, inputTokens, outputTokens) {
  const price = modelPrices[String(model || "").trim().toLowerCase()] || null;
  const cost = price
    ? (inputTokens * price.input + outputTokens * price.output) / 1000000
    : null;
  const entries = loadUsage();
  entries.push({
    at: Date.now(), provider, model,
    input: inputTokens, output: outputTokens, cost,
  });
  saveUsage(entries.slice(-200));
  renderUsage();
}

function formatCost(value) {
  if (value === null || !Number.isFinite(value)) return "—";
  if (value === 0) return "$0";
  if (value < 0.0001) return "< $0.0001";
  if (value < 0.01) return `$${value.toFixed(4)}`;
  return `$${value.toFixed(2)}`;
}

function urlBase64ToUint8Array(value) {
  const padding = "=".repeat((4 - (value.length % 4)) % 4);
  const raw = window.atob((value + padding).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (char) => char.charCodeAt(0));
}

async function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) return null;
  try {
    return await navigator.serviceWorker.register("/sw.js");
  } catch {
    return null;
  }
}

async function enablePushNotifications() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return false;
  const permission = await Notification.requestPermission();
  if (permission !== "granted") return false;
  const registration = await navigator.serviceWorker.ready;
  const keyResponse = await fetch("/api/push/public-key");
  const keyData = await keyResponse.json();
  if (!keyResponse.ok || !keyData.public_key) return false;
  let subscription = await registration.pushManager.getSubscription();
  if (!subscription) {
    subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(keyData.public_key),
    });
  }
  await fetch("/api/push/subscribe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ subscription }),
  });
  return true;
}

async function disablePushNotifications() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
  const registration = await navigator.serviceWorker.ready;
  const subscription = await registration.pushManager.getSubscription();
  if (!subscription) return;
  await fetch("/api/push/unsubscribe", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ endpoint: subscription.endpoint }),
  });
  await subscription.unsubscribe();
}

async function syncPushPreference() {
  if (!notificationsInput?.checked) {
    await disablePushNotifications().catch(() => {});
    return;
  }
  await enablePushNotifications().catch(() => {});
}

async function refreshServerUsage() {
  try {
    const response = await fetch("/api/usage");
    const result = await response.json();
    if (!response.ok) return;
    // Il riepilogo locale resta se il server non ha ancora registrato nulla:
    // altrimenti una risposta vuota cancellerebbe le stime della sessione.
    if (!result.requests && loadUsage().length) return;
    const summary = document.getElementById("usage-summary");
    if (!summary) return;
    const total = new Intl.NumberFormat("it-IT").format(result.total || 0);
    const budget = result.budget > 0
      ? ` · limite ${new Intl.NumberFormat("it-IT").format(result.budget)}`
      : "";
    summary.textContent = `Oggi sul server: ${total} token · ${result.requests || 0} richieste${budget}`;
  } catch {}
}

function renderUsage() {
  const summary = document.getElementById("usage-summary");
  if (!summary) return;
  const tableBody = document.getElementById("usage-table-body");
  const tableWrap = document.getElementById("usage-table-wrap");
  const entries = loadUsage();
  if (!entries.length) {
    summary.textContent = "Nessuna risposta registrata su questo dispositivo.";
    if (tableBody) tableBody.replaceChildren();
    if (tableWrap) tableWrap.hidden = true;
    return;
  }
  const groups = new Map();
  let totalTokens = 0;
  let totalCost = 0;
  let partialCost = false;
  for (const entry of entries) {
    const key = `${entry.provider || "custom"}|${entry.model || "modello"}`;
    const group = groups.get(key) || {
      provider: entry.provider, model: entry.model,
      replies: 0, tokens: 0, cost: 0, unknown: false,
    };
    const tokens = (entry.input || 0) + (entry.output || 0);
    group.replies += 1;
    group.tokens += tokens;
    totalTokens += tokens;
    if (Number.isFinite(entry.cost)) {
      group.cost += entry.cost;
      totalCost += entry.cost;
    } else {
      group.unknown = true;
      partialCost = true;
    }
    groups.set(key, group);
  }
  summary.textContent = `${entries.length} ${entries.length === 1 ? "risposta" : "risposte"} · ${new Intl.NumberFormat("it-IT").format(totalTokens)} token stimati · ${partialCost ? "costo parziale" : `≈ ${formatCost(totalCost)}`}`;
  if (tableBody) {
    tableBody.replaceChildren(...[...groups.values()].map((group) => {
      const row = document.createElement("tr");
      for (const value of [
        group.model || "—",
        providerLabels[group.provider] || group.provider || "—",
        String(group.replies),
        new Intl.NumberFormat("it-IT").format(group.tokens),
        group.unknown ? "—" : formatCost(group.cost),
      ]) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.append(cell);
      }
      return row;
    }));
  }
  if (tableWrap) tableWrap.hidden = false;
}

function addMessage(role, text, extraClass = "", attachments = []) {
  const row = document.createElement("article");
  row.className = `message ${role} ${extraClass}`.trim();
  const roleIcon = document.createElement("span");
  roleIcon.className = "message-role";
  if (role === "user") roleIcon.textContent = "Tu";
  else roleIcon.append(iconElement("sparkle"));
  const body = document.createElement("div");
  body.className = "message-body";
  if (role === "user") appendAttachmentPreviews(body, attachments);
  if (role === "assistant") {
    renderMarkdown(body, text);
    if (!extraClass) {
    const speakButton = document.createElement("button");
    speakButton.type = "button";
    speakButton.className = "speak-message";
    speakButton.setAttribute("aria-label", "Leggi questa risposta");
    speakButton.title = "Leggi questa risposta";
    speakButton.append(iconElement("volume"));
    speakButton.addEventListener("click", () => {
      if (aiMuted) setAiMuted(false);
      speakText(text);
    });
    messageActionsHost(body).append(speakButton);
    addCopyButton(body, text);
      addMessageAction(body, "Semplifica", "Riscrivi questa risposta in modo più semplice", () => {
        if (sending) return;
        void sendChatMessage(
          "Spiega la tua ultima risposta in modo più semplice, con parole comuni e un esempio concreto.",
          [], activeMode,
        );
      });
      addMessageAction(body, "Approfondisci", "Aggiungi dettagli ed esempi a questa risposta", () => {
        if (sending) return;
        void sendChatMessage(
          "Approfondisci la tua ultima risposta con dettagli, esempi e casi limite.",
          [], activeMode,
        );
      });
      addMessageAction(body, "Critica", "Metti alla prova questa risposta", () => {
        if (sending) return;
        void sendChatMessage(
          "Fai da avvocato del diavolo: individua errori, assunzioni fragili e rischi nella tua ultima risposta. Poi fornisci una versione corretta e più solida.",
          [], activeMode,
        );
      });
      addMessageAction(body, "Continua", "Continua questa risposta da dove si interrompe", () => {
        if (sending) return;
        void sendChatMessage(
          "Continua la tua ultima risposta esattamente da dove si interrompe, senza ripetere quanto già detto.",
          [], activeMode,
        );
      });
    }
    appendExportLinks(body, attachments);
  } else {
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    body.append(paragraph);
    addCopyButton(body, text);
    const remember = addMessageAction(
      body, "Ricorda", "Salva un fatto di questo messaggio nella memoria",
      () => { void rememberFact(text, remember); },
    );
  }
  row.append(roleIcon, body);
  const inlineActions = body.querySelector(":scope > .message-actions");
  if (inlineActions) row.append(inlineActions);
  conversation.append(row);
  conversation.scrollTo({ top: conversation.scrollHeight, behavior: "smooth" });
  return row;
}

function addToolEvent(event) {
  const row = document.createElement("article");
  row.className = "message tool-event";
  const roleIcon = document.createElement("span");
  roleIcon.className = "message-role";
  roleIcon.append(iconElement("terminal"));
  const body = document.createElement("div");
  body.className = "message-body";
  const label = document.createElement("p");
  label.textContent = event.tool
    ? `${event.executed ? "Strumento NOKK eseguito" : "Strumento NOKK non riuscito"}:`
    : !event.executed
      ? "Comando non eseguito:"
      : `${event.automatic ? "Eseguito in automatico" : "Comando approvato"}:`;
  const command = document.createElement("pre");
  const commandCode = document.createElement("code");
  commandCode.textContent = event.command;
  command.append(commandCode);
  const output = document.createElement("pre");
  const outputCode = document.createElement("code");
  outputCode.textContent = `${event.output}\n\nCodice di uscita: ${event.exit_code}`;
  output.append(outputCode);
  body.append(label, command, output);
  row.append(roleIcon, body);
  if (currentPendingRow && currentPendingRow.parentNode === conversation) {
    conversation.insertBefore(row, currentPendingRow);
  } else {
    conversation.append(row);
  }
  conversation.scrollTo({ top: conversation.scrollHeight, behavior: "smooth" });
}

function showApproval(jobId, action) {
  let card = document.querySelector(`[data-action-id="${action.id}"]`);
  if (card) return;

  card = document.createElement("article");
  card.className = "approval-card";
  card.dataset.actionId = action.id;
  card.dataset.jobId = jobId;
  const heading = document.createElement("h3");
  heading.textContent = "L’assistente chiede di eseguire un comando";
  const directory = document.createElement("p");
  directory.textContent = `Cartella di lavoro: ${action.workspace}`;
  const command = document.createElement("pre");
  const code = document.createElement("code");
  code.textContent = action.command;
  command.append(code);
  const warning = document.createElement("p");
  warning.className = "approval-warning";
  warning.textContent = "Controlla il comando. Verrà eseguito sul tuo computer con i tuoi permessi.";
  const controls = document.createElement("div");
  controls.className = "approval-actions";
  const deny = document.createElement("button");
  deny.type = "button";
  deny.className = "cancel-button";
  deny.textContent = "Rifiuta";
  const approve = document.createElement("button");
  approve.type = "button";
  approve.className = "approve-command";
  approve.textContent = "Approva ed esegui";
  controls.append(deny, approve);
  card.append(heading, directory, command, warning, controls);
  if (currentPendingRow && currentPendingRow.parentNode === conversation) {
    conversation.insertBefore(card, currentPendingRow);
  } else {
    conversation.append(card);
  }
  conversation.scrollTo({ top: conversation.scrollHeight, behavior: "smooth" });

  async function respond(approved) {
    approve.disabled = true;
    deny.disabled = true;
    try {
      const response = await fetch(`/api/jobs/${jobId}/approval`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action_id: action.id, approved, source: "web" }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Risposta di approvazione non riuscita.");
      card.dataset.approved = String(approved);
      warning.textContent = approved
        ? "Approvato. Il comando è in esecuzione…"
        : "Rifiutato. Il comando non è stato eseguito.";
    } catch (error) {
      warning.textContent = error.message;
      approve.disabled = false;
      deny.disabled = false;
    }
  }

  approve.addEventListener("click", () => respond(true));
  deny.addEventListener("click", () => respond(false));
}

const delay = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));

function resizeComposer() {
  input.rows = 1;
  const lineHeight = Number.parseFloat(getComputedStyle(input).lineHeight) || 22;
  input.rows = Math.min(7, Math.max(1, Math.ceil(input.scrollHeight / lineHeight)));
}

// Safari reports a body that is not JSON as "The string did not match the
// expected pattern.", so keep the real HTTP status and body in the message.
async function readJsonResponse(response, fallbackMessage) {
  const text = await response.text();
  let parsed = null;
  try {
    parsed = text.trim() ? JSON.parse(text) : null;
  } catch (error) {
    parsed = null;
  }
  if (parsed !== null) return parsed;
  if ([502, 503, 504].includes(response.status)) {
    throw new Error(
      `Il server non ha risposto (HTTP ${response.status}). Riprova tra poco.`,
    );
  }
  if (!text.trim()) {
    throw new Error(`${fallbackMessage} (risposta vuota, HTTP ${response.status})`);
  }
  const body = text.replace(/\s+/g, " ").trim();
  // A proxy page tells the reader nothing useful.
  const detail = body.startsWith("<") ? "" : body.slice(0, 120);
  throw new Error(`${fallbackMessage} (HTTP ${response.status}${detail ? `: ${detail}` : ""})`);
}

function renderStreamingText(pending, text) {
  const body = pending.querySelector(".message-body");
  if (!body) return;
  let node = body.querySelector(".message-streaming");
  if (!node) {
    node = document.createElement("p");
    node.className = "message-streaming";
    body.replaceChildren(node);
    pending.classList.remove("pending");
    pending.classList.add("streaming");
  }
  node.textContent = text;
  if (conversation.scrollHeight - conversation.scrollTop - conversation.clientHeight < 160) {
    conversation.scrollTop = conversation.scrollHeight;
  }
}

function notifyReplyInBackground(job) {
  if (
    !document.hidden
    || !notificationsInput.checked
    || !("Notification" in window)
    || Notification.permission !== "granted"
  ) return;
  const reply = String(job.reply || "")
    .replace(/[#*_>`]/g, "")
    .replace(/\s+/g, " ")
    .trim();
  const notification = new Notification("NOKK ha risposto", {
    body: reply.slice(0, 160) || "La risposta è pronta nella conversazione.",
    tag: "nokk-reply",
  });
  notification.onclick = () => {
    window.focus();
    notification.close();
  };
}

async function waitForChatJob(jobId, pending = null) {
  let renderedEvents = 0;
  let streamingText = "";
  const deadline = Date.now() + 5 * 60 * 1000;
  while (true) {
    const response = await fetch(`/api/jobs/${jobId}`);
    const job = await readJsonResponse(response, "Attività non disponibile.");
    if (!response.ok) throw new Error(job.error || "Attività non disponibile.");
    if (pending) {
      const partial = typeof job.partial_reply === "string" ? job.partial_reply : "";
      if (partial && partial !== streamingText && job.status !== "complete") {
        streamingText = partial;
        renderStreamingText(pending, partial);
      }
    }
    if (job.action && job.status === "awaiting_approval") {
      showApproval(jobId, job.action);
    }
    const toolEvents = job.tool_events || [];
    for (const event of toolEvents.slice(renderedEvents)) {
      addToolEvent(event);
    }
    renderedEvents = toolEvents.length;
    if (job.status === "failed") {
      finishApprovalCards(jobId);
      const details = job.details ? `\n\n${job.details}` : "";
      const hint = job.hint ? `\n\n${job.hint}` : "";
      throw new Error(`${job.error || "La richiesta non è riuscita."}${hint}${details}`);
    }
    if (job.status === "complete") {
      finishApprovalCards(jobId);
      if (toolEvents.length > 0) await refreshNokkData();
      notifyReplyInBackground(job);
      job.streamed = Boolean(streamingText);
      return job;
    }
    if (Date.now() > deadline) {
      finishApprovalCards(jobId);
      throw new Error(
        "Nessuna risposta dal provider dopo 5 minuti. Controlla il modello scelto e riprova.",
      );
    }
    // Con il testo parziale già visibile si aggiorna spesso: le parole
    // compaiono una dopo l'altra invece che tutte insieme alla fine.
    await delay(streamingText && job.status === "running" ? 120 : 400);
  }
}

async function revealReply(pending, text, maxDuration = 1600) {
  if (!text) return;
  const words = text.split(/(\s+)/).filter(Boolean);
  if (words.length < 2) return;
  const steps = Math.min(words.length, 90);
  const chunk = Math.max(1, Math.ceil(words.length / steps));
  const pause = Math.max(12, Math.round(maxDuration / steps));
  let index = 0;
  while (index < words.length) {
    index += chunk;
    renderStreamingText(pending, words.slice(0, index).join(""));
    await delay(pause);
  }
  renderStreamingText(pending, text);
}

function finishApprovalCards(jobId) {
  for (const card of conversation.querySelectorAll(
    `.approval-card[data-job-id="${jobId}"][data-approved="true"]`,
  )) {
    const warning = card.querySelector(".approval-warning");
    warning.textContent = "Comando completato. Verifica l’output qui sotto.";
  }
}

function checkPlannerNotifications() {
  if (
    !notificationsInput?.checked
    || !("Notification" in window)
    || Notification.permission !== "granted"
  ) return;
  const now = Date.now();
  const today = dateKey(new Date());
  let sent = {};
  try {
    sent = JSON.parse(localStorage.getItem("nokk-notified") || "{}") || {};
  } catch (error) {
    sent = {};
  }
  const items = [];
  for (const event of planner.events) {
    const starts = new Date(event.starts_at).getTime();
    if (starts >= now && starts <= now + 24 * 60 * 60 * 1000) {
      items.push({
        key: `event:${event.id}:${today}`,
        title: "Appuntamento",
        body: `${event.starts_at.slice(11, 16)} · ${event.title}`,
      });
    }
  }
  for (const task of planner.tasks) {
    if (!task.completed && task.due_date && task.due_date <= today) {
      items.push({
        key: `task:${task.id}:${today}`,
        title: "Attività",
        body: `${task.title}${task.due_date === today ? " · scade oggi" : " · scaduta"}`,
      });
    }
  }
  for (const item of items.filter((entry) => !sent[entry.key]).slice(0, 3)) {
    try {
      new Notification(`NOKK · ${item.title}`, { body: item.body, tag: item.key });
      sent[item.key] = true;
    } catch (error) {
      console.warn("Notifica non mostrata:", error);
    }
  }
  try {
    localStorage.setItem("nokk-notified", JSON.stringify(sent));
  } catch (error) {
    console.warn("Stato notifiche non salvato:", error);
  }
}

async function exportData() {
  const response = await fetch("/api/export");
  if (!response.ok) throw new Error("Esportazione non riuscita.");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "nokk-backup.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function refreshWeather() {
  try {
    const response = await fetch("/api/weather");
    const result = await response.json();
    if (result.configured && result.error) {
      sidebarWeatherTemperature.textContent = "--°";
      sidebarWeatherDetail.textContent = result.error || "Meteo non disponibile";
      sidebarWeather.hidden = false;
      return;
    }
    if (!response.ok || !result.configured) {
      sidebarWeather.hidden = true;
      return;
    }
    const temperature = Number.isFinite(result.temperature)
      ? `${Math.round(result.temperature)}°`
      : "--°";
    const range = [];
    if (Number.isFinite(result.maximum)) range.push(`max ${Math.round(result.maximum)}°`);
    if (Number.isFinite(result.minimum)) range.push(`min ${Math.round(result.minimum)}°`);
    sidebarWeatherTemperature.textContent = temperature;
    sidebarWeatherDetail.textContent = [result.description, range.join(" · "), result.city]
      .filter(Boolean)
      .join(" · ");
    sidebarWeather.hidden = false;
  } catch {
    sidebarWeather.hidden = true;
  }
}

window.setInterval(() => {
  if (!document.hidden) refreshWeather();
}, 15 * 60 * 1000);

function renderEnvironment(snapshot) {
  const variables = Array.isArray(snapshot?.variables) ? snapshot.variables : [];
  environmentList.replaceChildren();
  if (!variables.length) {
    const empty = document.createElement("li");
    empty.className = "activity-empty";
    empty.textContent = "Nessuna variabile gestita dall'interfaccia.";
    environmentList.append(empty);
  }
  for (const variable of variables) {
    const item = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = variable.name;
    const state = document.createElement("small");
    state.textContent = variable.configured ? "impostata" : "vuota";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "telegram-action";
    remove.textContent = "Rimuovi";
    remove.addEventListener("click", () => {
      saveEnvironmentVariable(variable.name, "").catch((error) => {
        environmentStatus.textContent = error.message;
      });
    });
    item.append(label, state, remove);
    environmentList.append(item);
  }
  environmentStatus.textContent = variables.length
    ? `${variables.length} variabili gestite · i valori restano sul server`
    : "Nessuna variabile gestita dall'interfaccia.";
}

async function loadEnvironment() {
  environmentStatus.textContent = "Caricamento delle variabili…";
  try {
    const response = await fetch("/api/env");
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Lettura non riuscita.");
    renderEnvironment(result);
  } catch (error) {
    environmentStatus.textContent = error.message;
  }
}

async function saveEnvironmentVariable(name, value) {
  const response = await fetch("/api/env", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, value }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Salvataggio non riuscito.");
  environmentValueInput.value = "";
  renderEnvironment(result);
}

function selectedCicadaPlaylists() {
  return Array.from(
    cicadaPlaylistsList.querySelectorAll("input.cicada-pick:checked"),
  ).map((box) => box.value);
}

function currentCicadaModes() {
  const modes = {};
  for (const row of cicadaPlaylistsList.querySelectorAll("[data-playlist]")) {
    const name = row.dataset.playlist;
    const shuffle = row.querySelector("input.cicada-shuffle")?.checked === true;
    const repeat = row.querySelector("select.cicada-repeat")?.value || "off";
    if (shuffle || repeat !== "off") modes[name] = { shuffle, repeat };
  }
  return modes;
}

function currentCicadaAliases() {
  const aliases = {};
  for (const row of cicadaPlaylistsList.querySelectorAll("[data-playlist]")) {
    const name = row.dataset.playlist;
    const alias = row.querySelector("input.cicada-alias")?.value.trim();
    if (alias) aliases[alias] = name;
  }
  return aliases;
}

function renderCicadaPlaylists(names, selected, modes, aliases) {
  const picked = new Set(selected || []);
  const savedModes = modes || {};
  const savedAliases = aliases || {};
  const all = [...new Set([...(names || []), ...picked])].filter(Boolean);
  cicadaPlaylistsList.replaceChildren();
  if (!all.length) return;
  for (const name of all) {
    const row = document.createElement("div");
    row.dataset.playlist = name;
    const label = document.createElement("label");
    label.className = "toggle-label";
    const box = document.createElement("input");
    box.type = "checkbox";
    box.className = "cicada-pick";
    box.value = name;
    box.checked = picked.has(name);
    const text = document.createElement("span");
    text.textContent = name;
    label.append(box, text);
    const shuffleLabel = document.createElement("label");
    const shuffleBox = document.createElement("input");
    shuffleBox.type = "checkbox";
    shuffleBox.className = "cicada-shuffle";
    shuffleBox.checked = savedModes[name]?.shuffle === true;
    const shuffleText = document.createElement("span");
    shuffleText.textContent = "Shuffle";
    shuffleLabel.append(shuffleBox, shuffleText);
    const repeatSelect = document.createElement("select");
    repeatSelect.className = "cicada-repeat";
    for (const [value, caption] of [
      ["off", "Ripetizione: no"],
      ["all", "Ripetizione: playlist"],
      ["one", "Ripetizione: brano"],
    ]) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = caption;
      repeatSelect.append(option);
    }
    repeatSelect.value = savedModes[name]?.repeat || "off";
    const aliasInput = document.createElement("input");
    aliasInput.className = "cicada-alias";
    aliasInput.placeholder = "Parola chiave (es. gym)";
    aliasInput.value = Object.keys(savedAliases).find((key) => savedAliases[key] === name) || "";
    row.append(label, shuffleLabel, repeatSelect, aliasInput);
    cicadaPlaylistsList.append(row);
  }
}

async function loadConfig() {
  const response = await fetch("/api/config");
  if (!response.ok) throw new Error("Non riesco a leggere la configurazione.");
  const saved = await response.json();
  workflows = saved.workflows || [];
  configuredProviders = new Set(saved.configured_providers || []);
  if (saved.configured && saved.provider) configuredProviders.add(saved.provider);
  wakePhraseInput.value = saved.wake_phrase || "Nok";
  transcribeModelInput.value = saved.transcribe_model || "";
  wakeWindowInput.value = saved.wake_window_seconds || 5;
  ttsAutoPlayInput.checked = saved.tts_auto_play === true;
  notificationsInput.checked = saved.notifications_enabled === true;
  alertsEnabledInput.checked = saved.alerts_enabled === true;
  briefingEnabledInput.checked = saved.briefing_enabled === true;
  briefingTimeInput.value = saved.briefing_time || "07:00";
  homeAssistantUrlInput.value = saved.home_assistant_url || "";
  homeAssistantTokenInput.value = "";
  homeAssistantTokenInput.placeholder = saved.home_assistant_configured
    ? "Token salvato · lascia vuoto per mantenerlo"
    : "Token di accesso a lunga durata";
  cicadaUrlInput.value = saved.cicada_url || "";
  cicadaTokenInput.value = "";
  cicadaTokenInput.placeholder = saved.cicada_configured
    ? "Token salvato · lascia vuoto per mantenerlo"
    : "Token mostrato nell'app";
  circolariEnabledInput.checked = saved.circolari_enabled !== false;
  circolariUrlInput.value =
    saved.circolari_url || "https://www.pacinotti.edu.it/circolare/";
  githubReportEnabledInput.checked = saved.github_report_enabled !== false;
  githubReportDayInput.value = String(saved.github_report_day ?? 6);
  githubReportTimeInput.value = saved.github_report_time || "09:00";
  if (publicUrlInput) publicUrlInput.value = saved.public_url || "https://nokk.dpdns.org";
  renderCicadaPlaylists(
    saved.cicada_playlists || [],
    saved.cicada_playlists || [],
    saved.cicada_playlist_modes || {},
    saved.cicada_aliases || {},
  );
  imageModelInput.value = saved.image_model || "";
  imageBaseUrlInput.value = saved.image_base_url || "";
  syncImageProvider();
  imageApiKeyInput.value = "";
  imageApiKeyInput.placeholder = saved.image_configured
    ? "Chiave salvata · lascia vuoto per mantenerla"
    : "Incolla la chiave API";
  alertsDiskInput.value = String(saved.alerts_disk_percent ?? 90);
  alertsMemoryInput.value = String(saved.alerts_memory_percent ?? 92);
  weatherEnabledInput.checked = saved.weather_enabled === true;
  weatherCityInput.value = saved.weather_city || "";
  fallbackProviderSelect.value = saved.fallback_provider || "";
  fallbackModelInput.value = saved.fallback_model || "";
  dailyTokenBudgetInput.value = String(saved.daily_token_budget ?? 0);
  contextTokenBudgetInput.value = String(saved.context_token_budget ?? 16000);
  contextTokenBudget = Number.parseInt(saved.context_token_budget, 10) || 16000;
  autoCompactEnabled = saved.auto_compact !== false;
  autoCompactThreshold = Number.parseInt(saved.auto_compact_threshold, 10) || 70;
  if (autoCompactInput) autoCompactInput.checked = autoCompactEnabled;
  if (autoCompactThresholdInput) {
    autoCompactThresholdInput.value = String(autoCompactThreshold);
  }
  refreshWeather();
  ttsAutoPlayInput.disabled = !(
    "speechSynthesis" in window
    && "SpeechSynthesisUtterance" in window
  );
  baseUrlInput.value = saved.base_url || "";
  savedModels = { ...(saved.models || {}) };
  if (saved.provider && saved.model) savedModels[saved.provider] = saved.model;
  if (saved.provider) {
    providerSelect.value = saved.provider;
    updateProviderFields();
    if (saved.provider !== "openrouter" && saved.model) modelInput.value = saved.model;
  }
  if (saved.workspace) workspaceInput.value = saved.workspace;
  systemPromptInput.value = saved.system_prompt || "";
  terminalEnabledInput.checked = saved.terminal_enabled === true;
  approvalModeSelect.value = saved.approval_mode || "manual";
  approvalTimeoutInput.value = String(saved.approval_timeout_seconds ?? 600);
  apiKeyInput.placeholder = apiKeyPlaceholder(providerSelect.value);
  setConfigured(saved.configured, saved.provider, saved.model);
  showWelcomeModelTip(saved.suggested_model, saved.first_start);
  renderWorkflows();
  updateVoiceButtons();
}

document.querySelectorAll("[data-open-app]").forEach((button) => {
  button.addEventListener("click", () => openApplicationWindow(button.dataset.openApp));
});

sidebarToggle.addEventListener("click", () => {
  setSidebarOpen(!document.body.classList.contains("sidebar-open"));
});
sidebarClose.addEventListener("click", () => setSidebarOpen(false));
sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
sidebar.addEventListener("click", (event) => {
  if (
    mobileSidebarQuery.matches
    && event.target.closest("button, a")
    && !event.target.closest("#sidebar-close")
  ) {
    window.setTimeout(() => setSidebarOpen(false), 0);
  }
});
const closeSidebarOnResize = () => {
  if (!mobileSidebarQuery.matches) setSidebarOpen(false);
};
if (mobileSidebarQuery.addEventListener) {
  mobileSidebarQuery.addEventListener("change", closeSidebarOnResize);
} else {
  mobileSidebarQuery.addListener(closeSidebarOnResize);
}
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && document.body.classList.contains("sidebar-open")) {
    setSidebarOpen(false);
    sidebarToggle.focus();
  }
});
welcomeSetup.addEventListener("click", () => openSettings());
document.querySelector("#settings-close").addEventListener("click", closeSettings);
document.querySelector("#settings-cancel").addEventListener("click", closeSettings);
settingsTabs.forEach((tab) => {
  tab.addEventListener("click", () => activateSettingsTab(tab.dataset.settingsTab));
  tab.addEventListener("keydown", (event) => {
    const keys = ["ArrowDown", "ArrowRight", "ArrowUp", "ArrowLeft", "Home", "End"];
    if (!keys.includes(event.key)) return;
    event.preventDefault();
    const available = visibleSettingsTabs();
    const index = available.indexOf(tab);
    if (index < 0 || !available.length) return;
    let nextIndex = index;
    if (event.key === "ArrowDown" || event.key === "ArrowRight") nextIndex = (index + 1) % available.length;
    if (event.key === "ArrowUp" || event.key === "ArrowLeft") nextIndex = (index - 1 + available.length) % available.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = available.length - 1;
    const nextTab = available[nextIndex];
    activateSettingsTab(nextTab.dataset.settingsTab);
    nextTab.focus();
  });
});
settingsFilter?.addEventListener("input", () => {
  const query = settingsFilter.value.trim().toLocaleLowerCase("it");
  for (const tab of settingsTabs) {
    const matches = !query || tab.textContent.toLocaleLowerCase("it").includes(query);
    tab.hidden = !settingsTabAllowed(tab) || !matches;
  }
  updateSettingsGroupVisibility();
});
void loadSessionPermissions();
document.querySelector("#launcher-open").addEventListener("click", openLauncher);
launcherInput.addEventListener("input", () => {
  launcherSelection = 0;
  renderLauncherResults();
  window.clearTimeout(launcherNotesTimer);
  launcherNotesTimer = window.setTimeout(() => {
    void refreshLauncherNotes();
  }, 220);
});
launcherInput.addEventListener("keydown", handleLauncherKeys);
launcherOverlay.addEventListener("click", (event) => {
  if (event.target === launcherOverlay) closeLauncher();
});
document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    openLauncher();
  } else if (event.key === "Escape" && !launcherOverlay.hidden) {
    closeLauncher();
  }
});
themeToggle.addEventListener("click", () => {
  const current = window.nokkTheme ? window.nokkTheme.current() : null;
  setTheme(current && current.mode === "light" ? "dark" : "light");
});
if (themeSelect) {
  themeSelect.addEventListener("change", () => setTheme(themeSelect.value));
}
try {
  setTheme(window.nokkTheme ? window.nokkTheme.stored() : (localStorage.getItem("nokk-theme") || "dark"));
  renderThemeSwatches();
} catch (error) {
  console.warn("Preferenza tema non disponibile:", error);
  setTheme("dark");
}
muteToggle.addEventListener("click", () => setAiMuted(!aiMuted));
try {
  setAiMuted(localStorage.getItem(AI_MUTED_KEY) === "1", false);
} catch (error) {
  console.warn("Preferenza voce non disponibile:", error);
  setAiMuted(false, false);
}
attachButton.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => addFiles(fileInput.files));
chatForm.addEventListener("dragover", (event) => {
  if (!event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  chatForm.classList.add("drag-over");
});
chatForm.addEventListener("dragleave", (event) => {
  if (!chatForm.contains(event.relatedTarget)) chatForm.classList.remove("drag-over");
});
chatForm.addEventListener("drop", (event) => {
  if (!event.dataTransfer?.files.length) return;
  event.preventDefault();
  chatForm.classList.remove("drag-over");
  addFiles(event.dataTransfer.files);
});
document.querySelector("#workflow-create").addEventListener("click", () => {
  openWorkflowEditor();
});
document.querySelector("#workflow-close").addEventListener("click", closeWorkflowEditor);
document.querySelector("#workflow-cancel").addEventListener("click", closeWorkflowEditor);
micToggle.addEventListener("click", startDictation);
wakeToggle.addEventListener("click", toggleWakeWord);
wakePhraseInput.addEventListener("input", updateVoiceButtons);
document.addEventListener("visibilitychange", () => {
  if (
    document.visibilityState === "visible"
    && wakeListeningRequested
    && !voiceRecognition
  ) {
    window.clearTimeout(wakeRestartTimer);
    wakeRestartTimer = null;
    startRecognition("wake");
  }
});
document.querySelectorAll(".welcome-suggestions [data-prompt]").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt;
    resizeComposer();
    input.focus();
  });
});

newChatButton.addEventListener("click", () => {
  for (const windowElement of openWindows.values()) {
    windowElement.classList.add("is-minimized");
  }
  renderWindowDock();
  messages.length = 0;
  pendingAttachments = [];
  renderPendingAttachments();
  input.value = "";
  resizeComposer();
  conversation.replaceChildren(welcome);
  welcome.hidden = false;
  pageTitle.textContent = "Una nuova conversazione";
});

providerSelect.addEventListener("change", updateProviderFields);
imageProviderSelect.addEventListener("change", () => applyImageProvider(imageProviderSelect.value));
imageModelCheckButton?.addEventListener("click", async () => {
  imageModelCheckButton.disabled = true;
  imageModelCheckStatus.textContent = "Lettura del catalogo immagini…";
  imageModelList.replaceChildren();
  try {
    const response = await fetch("/api/image-provider-test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        base_url: imageBaseUrlInput.value.trim(),
        api_key: imageApiKeyInput.value.trim(),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Verifica non riuscita.");
    renderImageModels(result);
  } catch (error) {
    imageModelCheckStatus.textContent = error.message;
  } finally {
    imageModelCheckButton.disabled = false;
  }
});
cicadaPlaylistsButton?.addEventListener("click", async () => {
  cicadaPlaylistsButton.disabled = true;
  cicadaPlaylistsStatus.textContent = "Lettura delle playlist da Cicada…";
  try {
    const response = await fetch("/api/cicada/playlists");
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Lettura non riuscita.");
    const names = (result.playlists || []).map((item) => item.name);
    const modes = currentCicadaModes();
    renderCicadaPlaylists(names, selectedCicadaPlaylists(), modes, currentCicadaAliases());
    cicadaPlaylistsStatus.textContent = names.length
      ? `${names.length} playlist trovate. Spunta quelle da riconoscere e salva.`
      : "Nessuna playlist trovata in Cicada.";
  } catch (error) {
    cicadaPlaylistsStatus.textContent = error.message;
  } finally {
    cicadaPlaylistsButton.disabled = false;
  }
});
imageBaseUrlInput.addEventListener("change", syncImageProvider);
notificationsInput.addEventListener("change", async () => {
  await syncPushPreference();
});
exportDataButton.addEventListener("click", () => {
  exportData().catch((error) => window.alert(error.message));
});

async function waitForRestart() {
  updateStatus.textContent = "Riavvio in corso… la pagina si ricarica da sola.";
  for (let attempt = 0; attempt < 40; attempt += 1) {
    await new Promise((resolve) => window.setTimeout(resolve, 1500));
    try {
      const response = await fetch("/api/config", { cache: "no-store" });
      if (response.ok) {
        window.location.reload();
        return;
      }
    } catch (error) {
      // Il server è ancora spento: riprova.
    }
  }
  updateStatus.textContent = "NOKK non ha risposto in tempo. Ricarica la pagina manualmente.";
}

async function sendMaintenance(action) {
  const response = await fetch("/api/maintenance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Operazione non riuscita.");
  return result;
}

updateOpenButton.addEventListener("click", () => {
  openSettings("updates");
});

function syncUpdateButton(result) {
  updateOpenButton.hidden = !(result && result.available && !result.dirty);
}

function splitCommit(entry) {
  const text = String(entry || "");
  const [sha, ...rest] = text.split("\t");
  const subject = rest.join(" ").trim();
  return { sha: sha.trim(), subject: subject || text.trim() };
}

// Il changelog segue i commit reali: prima quelli da installare, poi quelli già
// presenti in HEAD. Senza dati Git resta l'elenco statico scritto nella pagina.
function renderUpdateChangelog(result) {
  if (!updateChangelogList || !result) return;
  const recent = Array.isArray(result.recent) ? result.recent : [];
  const pending = result.available && Array.isArray(result.commits) ? result.commits : [];
  if (!recent.length && !pending.length) return;
  const entries = pending.map((entry) => ({ entry, pending: true }));
  recent.forEach((entry) => entries.push({ entry, pending: false }));
  const rows = entries.slice(0, 12).map(({ entry, pending: isPending }) => {
    const { sha, subject } = splitCommit(entry);
    const item = document.createElement("li");
    const code = document.createElement("strong");
    code.textContent = sha;
    item.append(code, document.createTextNode(` — ${subject}`));
    if (isPending) {
      const badge = document.createElement("span");
      badge.className = "update-pending";
      badge.textContent = "da installare";
      item.append(document.createTextNode(" "), badge);
    }
    return item;
  });
  updateChangelogList.replaceChildren(...rows);
}

async function refreshUpdateButton() {
  try {
    const result = await sendMaintenance("check");
    syncUpdateButton(result);
    renderUpdateChangelog(result);
    const version = result.head ? ` ${result.head}` : "";
    if (result.available) {
      updateStatus.textContent = `Aggiornamento disponibile: ${result.behind} commit su ${result.branch}.`;
    } else if (!result.dirty) {
      updateStatus.textContent = `NOKK è aggiornato (${result.branch}${version}).`;
    }
  } catch {
    updateOpenButton.hidden = true;
  }
}

updateCheckButton.addEventListener("click", async () => {
  updateCheckButton.disabled = true;
  updateStatus.textContent = "Controllo degli aggiornamenti…";
  try {
    const result = await sendMaintenance("check");
    syncUpdateButton(result);
    renderUpdateChangelog(result);
    const version = result.head ? ` ${result.head}` : "";
    if (result.dirty) {
      updateStatus.textContent = `Ci sono modifiche locali: l'aggiornamento automatico è disattivato finché non le metti da parte. Versione installata:${version} (${result.branch}).`;
    } else if (result.available) {
      const commits = (result.commits || []).slice(0, 5).join(" · ");
      updateStatus.textContent = `Aggiornamento disponibile: ${result.behind} commit su ${result.branch}. ${commits}`;
    } else {
      updateStatus.textContent = `NOKK è aggiornato (${result.branch}${version}).`;
    }
  } catch (error) {
    updateStatus.textContent = error.message;
  } finally {
    updateCheckButton.disabled = false;
  }
});

updateApplyButton.addEventListener("click", async () => {
  updateApplyButton.disabled = true;
  updateStatus.textContent = "Aggiornamento e riavvio…";
  try {
    const result = await sendMaintenance("update");
    const note = result.requirements_changed
      ? " Dipendenze cambiate: reinstalla i requirements al prossimo avvio."
      : "";
    updateStatus.textContent = `Aggiornato a ${result.new_sha.slice(0, 8)}.${note}`;
    await waitForRestart();
  } catch (error) {
    updateStatus.textContent = error.message;
    updateApplyButton.disabled = false;
  }
});

updateRollbackButton.addEventListener("click", async () => {
  if (!window.confirm("Ripristinare la versione precedente di NOKK e riavviare?")) return;
  updateRollbackButton.disabled = true;
  updateStatus.textContent = "Ripristino della versione precedente…";
  try {
    const result = await sendMaintenance("rollback");
    updateStatus.textContent = `Ripristinato ${String(result.previous_sha || "").slice(0, 8)}.`;
    await waitForRestart();
  } catch (error) {
    updateStatus.textContent = error.message;
    updateRollbackButton.disabled = false;
  }
});

function renderSecuritySettings(session) {
  const enabled = Boolean(session.enabled);
  const editable = Boolean(session.editable);
  securityUsername.value = session.username || "nokk";
  securityPassword.disabled = !editable;
  securityPasswordConfirm.disabled = !editable;
  securitySave.disabled = !editable;
  securitySave.textContent = enabled ? "Cambia la password" : "Attiva la password";
  securityDisable.hidden = !(enabled && editable);
  securityLogout.hidden = !enabled;
  securityLogoutAll.hidden = !enabled;
  renderLoginHistory(session.logins);
  if (session.source === "env") {
    securityStatus.textContent = "Protezione attiva: la password arriva da NOKK_PASSWORD.";
    securityHelp.textContent = "La password è gestita dalla variabile d'ambiente NOKK_PASSWORD: per cambiarla modifica quella e riavvia NOKK.";
  } else if (enabled) {
    securityStatus.textContent = "Protezione attiva: per entrare serve la password.";
  } else {
    securityStatus.textContent = "Protezione non attiva: chiunque raggiunga questo indirizzo può entrare.";
  }
}

function renderLoginHistory(logins) {
  securityLogins.replaceChildren();
  const entries = Array.isArray(logins) ? logins : [];
  if (!entries.length) {
    const empty = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = "Nessun accesso registrato";
    const detail = document.createElement("small");
    detail.textContent = "Il registro parte dal primo accesso con la password.";
    empty.append(title, detail);
    securityLogins.append(empty);
    return;
  }
  for (const entry of entries) {
    const item = document.createElement("li");
    const address = document.createElement("strong");
    address.textContent = entry?.ip || "Indirizzo sconosciuto";
    const detail = document.createElement("small");
    const when = Number(entry?.at);
    const moment = Number.isFinite(when) && when > 0
      ? new Date(when * 1000).toLocaleString("it-IT", { dateStyle: "short", timeStyle: "short" })
      : "data sconosciuta";
    detail.textContent = `${entry?.platform || "Dispositivo sconosciuto"} · ${moment}`;
    item.append(address, detail);
    securityLogins.append(item);
  }
}

async function loadSecuritySettings() {
  try {
    const response = await fetch("/api/session");
    const session = await response.json();
    if (!response.ok) throw new Error(session.error || "Stato della protezione non disponibile.");
    renderSecuritySettings(session);
    applySession(session);
  } catch (error) {
    securityStatus.textContent = error.message;
  }
}

const roleLabels = {
  admin: "Amministratore",
  user: "Utente",
  visitor: "Ospite",
};
const roleDefaults = {
  admin: null,
  user: ["chat", "settings"],
  visitor: ["chat"],
};

function renderUserPermissions(selected = null) {
  if (!userPermissionsBox) return;
  const role = userRoleSelect?.value || "user";
  const chosen = selected ?? roleDefaults[role] ?? ["chat"];
  const isAdmin = role === "admin";
  if (!permissionCatalog.length) {
    userPermissionsBox.textContent = "Caricamento dei permessi...";
    return;
  }
  userPermissionsBox.replaceChildren(...permissionCatalog.map((item) => {
    const label = document.createElement("label");
    label.className = "user-permission";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.value = item.key;
    checkbox.checked = isAdmin || chosen.includes(item.key);
    checkbox.disabled = isAdmin;
    const text = document.createElement("span");
    const name = document.createElement("strong");
    name.textContent = item.label || item.key;
    const detail = document.createElement("small");
    detail.textContent = item.description || "";
    text.append(name, detail);
    label.append(checkbox, text);
    return label;
  }));
}

function renderUserList(users) {
  if (!userList) return;
  if (!users.length) {
    userList.textContent = "Nessun utente configurato.";
    return;
  }
  userList.replaceChildren(...users.map((user) => {
    const item = document.createElement("li");
    item.className = "user-row";
    const info = document.createElement("div");
    const name = document.createElement("strong");
    name.textContent = user.username;
    if (sessionUser?.username === user.username) {
      const badge = document.createElement("small");
      badge.textContent = " · tu";
      name.append(badge);
    }
    const detail = document.createElement("small");
    const count = (user.permissions || []).length;
    detail.textContent = `${roleLabels[user.role] || user.role}`
      + ` · ${count} permess${count === 1 ? "o" : "i"}`
      + (user.env ? " · password dall'ambiente" : "");
    info.append(name, detail);
    const actions = document.createElement("div");
    actions.className = "user-row-actions";
    if (!user.env) {
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "telegram-action";
      edit.textContent = "Modifica";
      edit.addEventListener("click", () => startEditUser(user));
      actions.append(edit);
      if (sessionUser?.username !== user.username) {
        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "telegram-action telegram-disconnect";
        remove.textContent = "Elimina";
        remove.addEventListener("click", () => deleteUser(user.username));
        actions.append(remove);
      }
    }
    item.append(info, actions);
    return item;
  }));
}

function applyUserPayload(payload) {
  if (Array.isArray(payload.permission_catalog) && payload.permission_catalog.length) {
    permissionCatalog = payload.permission_catalog;
  }
  const users = Array.isArray(payload.users) ? payload.users : [];
  renderUserList(users);
  if (!editingUsername) renderUserPermissions();
  const adminCount = users.filter((user) => user.role === "admin").length;
  usersStatus.textContent = `${users.length} utent${users.length === 1 ? "e" : "i"}`
    + ` · ${adminCount} amministrator${adminCount === 1 ? "e" : "i"}.`;
}

async function loadUsers() {
  if (!userList) return;
  usersStatus.textContent = "Caricamento utenti...";
  try {
    const response = await fetch("/api/users");
    const result = await readJsonResponse(response, "Utenti non disponibili.");
    if (!response.ok) throw new Error(result.error || "Utenti non disponibili.");
    applyUserPayload(result);
  } catch (error) {
    usersStatus.textContent = error.message;
  }
}

function resetUserForm() {
  editingUsername = null;
  if (userUsernameInput) {
    userUsernameInput.value = "";
    userUsernameInput.disabled = false;
  }
  if (userPasswordInput) {
    userPasswordInput.value = "";
    userPasswordInput.disabled = false;
  }
  if (userRoleSelect) userRoleSelect.value = "user";
  if (userFormTitle) userFormTitle.textContent = "Nuovo utente";
  if (userSaveButton) userSaveButton.textContent = "Crea utente";
  if (userResetButton) userResetButton.hidden = true;
  if (userFormHelp) {
    userFormHelp.textContent = "Scegli ruolo e permessi. L'amministratore ha sempre tutti i permessi.";
  }
  renderUserPermissions();
}

function startEditUser(user) {
  editingUsername = user.username;
  if (userUsernameInput) {
    userUsernameInput.value = user.username;
    userUsernameInput.disabled = true;
  }
  if (userPasswordInput) userPasswordInput.value = "";
  if (userRoleSelect) userRoleSelect.value = user.role;
  renderUserPermissions(user.permissions || []);
  if (userFormTitle) userFormTitle.textContent = `Modifica ${user.username}`;
  if (userSaveButton) userSaveButton.textContent = "Salva modifiche";
  if (userResetButton) userResetButton.hidden = false;
  if (userFormHelp) {
    userFormHelp.textContent = "Lascia la password vuota per non cambiarla. Cambiarla chiude le sessioni di questo utente.";
  }
  userUsernameInput?.focus();
}

async function saveUser() {
  if (!userSaveButton) return;
  const username = editingUsername || (userUsernameInput?.value || "").trim();
  const password = userPasswordInput?.value || "";
  const role = userRoleSelect?.value || "user";
  const permissions = [...(userPermissionsBox?.querySelectorAll("input:checked") || [])]
    .map((box) => box.value);
  if (!username) {
    usersStatus.textContent = "Inserisci un nome utente.";
    return;
  }
  if (!editingUsername && password.length < 8) {
    usersStatus.textContent = "La password deve avere almeno 8 caratteri.";
    return;
  }
  userSaveButton.disabled = true;
  try {
    const body = {
      action: editingUsername ? "update" : "create",
      username,
      role,
      permissions,
    };
    if (password) body.password = password;
    const response = await fetch("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const result = await readJsonResponse(response, "Impossibile salvare l'utente.");
    if (!response.ok) throw new Error(result.error || "Impossibile salvare l'utente.");
    const message = editingUsername ? "Utente aggiornato." : "Utente creato.";
    applyUserPayload(result);
    resetUserForm();
    usersStatus.textContent = message;
  } catch (error) {
    usersStatus.textContent = error.message;
  } finally {
    userSaveButton.disabled = false;
  }
}

async function deleteUser(username) {
  if (!window.confirm(`Eliminare l'utente “${username}”?`)) return;
  try {
    const response = await fetch("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "delete", username }),
    });
    const result = await readJsonResponse(response, "Impossibile eliminare l'utente.");
    if (!response.ok) throw new Error(result.error || "Impossibile eliminare l'utente.");
    applyUserPayload(result);
    usersStatus.textContent = "Utente eliminato.";
  } catch (error) {
    usersStatus.textContent = error.message;
  }
}

userRoleSelect?.addEventListener("change", () => renderUserPermissions());
userSaveButton?.addEventListener("click", () => void saveUser());
userResetButton?.addEventListener("click", resetUserForm);

environmentSaveButton?.addEventListener("click", () => {
  const name = environmentNameInput.value.trim();
  if (!name) {
    environmentStatus.textContent = "Scrivi il nome della variabile.";
    return;
  }
  saveEnvironmentVariable(name, environmentValueInput.value).catch((error) => {
    environmentStatus.textContent = error.message;
  });
});
document.querySelector("#settings-tab-users")?.addEventListener("click", () => {
  void loadUsers();
});

async function sendSecurityPassword(body) {
  const response = await fetch("/api/password", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || "Operazione non riuscita.");
  return result;
}

document.querySelector("#settings-tab-security")?.addEventListener("click", () => {
  void loadSecuritySettings();
});
loadSecuritySettings();

securitySave.addEventListener("click", async () => {
  const password = securityPassword.value;
  if (password.length < 8) {
    securityStatus.textContent = "La password deve avere almeno 8 caratteri.";
    return;
  }
  if (password !== securityPasswordConfirm.value) {
    securityStatus.textContent = "Le due password non coincidono.";
    return;
  }
  securitySave.disabled = true;
  try {
    const result = await sendSecurityPassword({ action: "set", password });
    securityStatus.textContent = result.message || "Password attiva.";
    securityPassword.value = "";
    securityPasswordConfirm.value = "";
    await loadSecuritySettings();
  } catch (error) {
    securityStatus.textContent = error.message;
  } finally {
    securitySave.disabled = false;
  }
});

securityDisable.addEventListener("click", async () => {
  const current = window.prompt("Password attuale, per rimuovere la protezione:");
  if (current === null) return;
  try {
    const result = await sendSecurityPassword({ action: "clear", current_password: current });
    securityStatus.textContent = result.message || "Protezione disattivata.";
    await loadSecuritySettings();
  } catch (error) {
    securityStatus.textContent = error.message;
  }
});

securityLogout.addEventListener("click", async () => {
  securityLogout.disabled = true;
  try {
    await fetch("/api/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  } catch {
    // Anche senza rete il cookie locale sparisce alla prossima visita.
  }
  window.location.href = "/login";
});

securityLogoutAll.addEventListener("click", async () => {
  if (!window.confirm("Chiudere la sessione su tutti i dispositivi? Dovrai accedere di nuovo anche qui.")) return;
  securityLogoutAll.disabled = true;
  try {
    await fetch("/api/logout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ all: true }),
    });
  } catch {
    // Anche senza rete il cookie locale sparisce alla prossima visita.
  }
  window.location.href = "/login";
});

providerTestButton.addEventListener("click", async () => {
  providerTestButton.disabled = true;
  providerTestStatus.textContent = "Verifica in corso…";
  try {
    const response = await fetch("/api/provider-test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        provider: providerSelect.value,
        model: modelInput.value.trim(),
        base_url: baseUrlInput.value.trim(),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Verifica non riuscita.");
    providerTestStatus.textContent = result.message || "Connessione verificata.";
  } catch (error) {
    providerTestStatus.textContent = error.message;
  } finally {
    providerTestButton.disabled = false;
  }
});

function todayTokenTotal() {
  const day = new Date().toDateString();
  return loadUsage()
    .filter((entry) => new Date(entry.at || 0).toDateString() === day)
    .reduce((total, entry) => total + (entry.input || 0) + (entry.output || 0), 0);
}

function confirmTokenBudget(extraTokens) {
  const limit = Number.parseInt(dailyTokenBudgetInput.value, 10) || 0;
  if (!limit || todayTokenTotal() + extraTokens <= limit) return true;
  return window.confirm(
    `Hai quasi raggiunto il limite di ${new Intl.NumberFormat("it-IT").format(limit)} token al giorno. Vuoi inviare comunque?`,
  );
}

async function loadActivity() {
  activitySummary.textContent = "Caricamento attività…";
  try {
    const response = await fetch("/api/jobs");
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Elenco non disponibile.");
    const jobs = Array.isArray(result.jobs) ? result.jobs : [];
    activityList.replaceChildren();
    activitySummary.textContent = jobs.length
      ? `${jobs.length} attività recenti (job della chat e richieste API).`
      : "Nessuna attività recente.";
    for (const job of jobs) {
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = `${job.provider || "provider"} · ${job.model || "modello"}`;
      const detail = document.createElement("small");
      const when = job.created_at ? new Date(job.created_at * 1000).toLocaleString("it-IT") : "";
      detail.textContent = [
        job.status,
        when,
        job.duration_seconds != null ? `${job.duration_seconds}s` : "",
        job.error || job.last_error || "",
      ].filter(Boolean).join(" · ");
      item.append(title, detail);
      activityList.append(item);
    }
  } catch (error) {
    activitySummary.textContent = error.message;
  }
}

activityRefreshButton.addEventListener("click", () => void loadActivity());

updateRestartButton.addEventListener("click", async () => {
  updateRestartButton.disabled = true;
  try {
    await sendMaintenance("restart");
    await waitForRestart();
  } catch (error) {
    updateStatus.textContent = error.message;
    updateRestartButton.disabled = false;
  }
});

settingsOverlay.addEventListener("click", (event) => {
  if (event.target === settingsOverlay) closeSettings();
});

telegramConnectButton.addEventListener("click", async () => {
  const token = telegramTokenInput.value.trim();
  if (!token) {
    telegramStatus.textContent = "Inserisci il token fornito da BotFather.";
    return;
  }
  telegramConnectButton.disabled = true;
  telegramStatus.textContent = "Verifica e collegamento del bot…";
  try {
    await sendTelegramAction({ action: "connect", token });
    telegramTokenInput.value = "";
    telegramPairCode.hidden = true;
    window.clearInterval(telegramStatusTimer);
    telegramStatusTimer = null;
    await loadTelegramStatus();
  } catch (error) {
    telegramStatus.textContent = error.message;
  } finally {
    telegramConnectButton.disabled = false;
  }
});

telegramReminderSave.addEventListener("click", async () => {
  telegramReminderSave.disabled = true;
  try {
    const time = telegramReminderTime.value;
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) {
      throw new Error("Scegli un orario valido per il promemoria.");
    }
    await sendTelegramAction({
      action: "reminder",
      enabled: telegramReminderEnabled.checked,
      time,
    });
    telegramStatus.textContent = telegramReminderEnabled.checked
      ? `Promemoria materie attivo alle ${time}, ora italiana.`
      : "Promemoria materie disattivato.";
  } catch (error) {
    telegramStatus.textContent = error.message;
  } finally {
    telegramReminderSave.disabled = false;
  }
});

apiEnabledInput.addEventListener("change", async () => {
  try {
    await sendApiAction({ action: "set_enabled", enabled: apiEnabledInput.checked });
    await loadApiKeys();
  } catch (error) {
    apiStatus.textContent = error.message;
    apiEnabledInput.checked = !apiEnabledInput.checked;
  }
});

apiKeyCreateButton.addEventListener("click", async () => {
  apiKeyCreateButton.disabled = true;
  try {
    const result = await sendApiAction({
      action: "create",
      name: apiKeyNameInput.value.trim() || "Chiave API",
    });
    apiKeyValue.textContent = result.key;
    apiKeySecret.hidden = false;
    apiKeyNameInput.value = "";
    await loadApiKeys();
  } catch (error) {
    apiStatus.textContent = error.message;
  } finally {
    apiKeyCreateButton.disabled = false;
  }
});

apiKeyCopyButton.addEventListener("click", async () => {
  try {
    await copyTextToClipboard(apiKeyValue.textContent);
    apiKeyCopyButton.textContent = "Copiata";
    window.setTimeout(() => {
      apiKeyCopyButton.textContent = "Copia chiave";
    }, 2000);
  } catch (error) {
    apiStatus.textContent = error.message;
  }
});

telegramPairButton.addEventListener("click", async () => {
  telegramPairButton.disabled = true;
  telegramStatus.textContent = "Generazione del codice…";
  try {
    const previousCount = telegramAuthorizedChatCount;
    const result = await sendTelegramAction({ action: "pair_code" });
    telegramPairCode.textContent = `/pair ${result.code} · valido 10 minuti`;
    telegramPairCode.hidden = false;
    await loadTelegramStatus();
    window.clearInterval(telegramStatusTimer);
    const expiresAt = Date.now() + result.expires_in * 1000;
    telegramStatusTimer = window.setInterval(async () => {
      try {
        const status = await loadTelegramStatus();
        if (
          status.authorized_chats > previousCount
          || Date.now() >= expiresAt
        ) {
          window.clearInterval(telegramStatusTimer);
          telegramStatusTimer = null;
          telegramPairCode.hidden = true;
        }
      } catch (error) {
        telegramStatus.textContent = error.message;
      }
    }, 3000);
  } catch (error) {
    telegramStatus.textContent = error.message;
  } finally {
    telegramPairButton.disabled = false;
  }
});

googleCalendarSaveButton.addEventListener("click", async () => {
  googleCalendarSaveButton.disabled = true;
  googleCalendarStatus.textContent = "Salvataggio delle credenziali…";
  try {
    await sendGoogleCalendarAction({
      action: "save",
      client_id: googleClientIdInput.value.trim(),
      client_secret: googleClientSecretInput.value,
      calendar_id: googleCalendarIdInput.value.trim() || "primary",
    });
    googleClientSecretInput.value = "";
    await loadGoogleCalendarStatus();
  } catch (error) {
    googleCalendarStatus.textContent = error.message;
  } finally {
    googleCalendarSaveButton.disabled = false;
  }
});

googleCalendarConnectButton.addEventListener("click", async () => {
  googleCalendarConnectButton.disabled = true;
  try {
    await loadGoogleCalendarStatus();
    window.location.href = "/api/google-calendar/start";
  } catch (error) {
    googleCalendarStatus.textContent = error.message;
    googleCalendarConnectButton.disabled = false;
  }
});

googleCalendarDisconnectButton.addEventListener("click", async () => {
  if (!window.confirm("Disconnettere Google Calendar da NOKK?")) return;
  googleCalendarDisconnectButton.disabled = true;
  try {
    await sendGoogleCalendarAction({ action: "disconnect" });
    await loadGoogleCalendarStatus();
  } catch (error) {
    googleCalendarStatus.textContent = error.message;
  } finally {
    googleCalendarDisconnectButton.disabled = false;
  }
});

telegramDisconnectButton.addEventListener("click", async () => {
  if (!window.confirm("Disconnettere il bot Telegram e rimuovere le chat autorizzate?")) return;
  telegramDisconnectButton.disabled = true;
  try {
    await sendTelegramAction({ action: "disconnect" });
    window.clearInterval(telegramStatusTimer);
    telegramStatusTimer = null;
    telegramPairCode.hidden = true;
    await loadTelegramStatus();
  } catch (error) {
    telegramStatus.textContent = error.message;
  } finally {
    telegramDisconnectButton.disabled = false;
  }
});

workflowOverlay.addEventListener("click", (event) => {
  if (event.target === workflowOverlay) closeWorkflowEditor();
});

workflowForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  workflowError.hidden = true;
  workflowSave.disabled = true;
  try {
    const scheduleDays = workflowDayInputs
      .filter((dayInput) => dayInput.checked)
      .map((dayInput) => Number(dayInput.value));
    const scheduleEnabled = workflowScheduleEnabled.checked;
    if (scheduleEnabled && scheduleDays.length === 0) {
      throw new Error("Scegli almeno un giorno per la programmazione.");
    }
    if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(workflowScheduleTime.value)) {
      throw new Error("Scegli un orario valido per la programmazione.");
    }
    const response = await fetch("/api/workflows", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "save",
        id: editingWorkflowId,
        name: workflowNameInput.value.trim(),
        prompt: workflowPromptInput.value.trim(),
        schedule_enabled: scheduleEnabled,
        schedule_time: workflowScheduleTime.value,
        schedule_days: scheduleDays,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Salvataggio non riuscito.");
    workflows = result.workflows;
    renderWorkflows();
    closeWorkflowEditor();
    setWorkflowPanelVisible(true);
  } catch (error) {
    workflowError.textContent = error.message;
    workflowError.hidden = false;
  } finally {
    workflowSave.disabled = false;
  }
});

settingsForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  settingsError.hidden = true;
  settingsSave.disabled = true;
  settingsSave.textContent = "Collegamento...";
  try {
    const requiredFields = [
      { input: modelInput, tab: "connection", message: "Inserisci il nome del modello." },
      { input: wakePhraseInput, tab: "voice", message: "Inserisci una wake word." },
      { input: workspaceInput, tab: "tools", message: "Indica la cartella di lavoro." },
    ];
    const missingField = requiredFields.find(({ input: field }) => !field.value.trim());
    if (missingField) {
      activateSettingsTab(missingField.tab);
      missingField.input.focus();
      throw new Error(missingField.message);
    }
    if (providerSelect.value === "custom" && baseUrlInput.value.trim()) {
      try {
        new URL(baseUrlInput.value.trim());
      } catch {
        activateSettingsTab("connection");
        baseUrlInput.focus();
        throw new Error("Inserisci un indirizzo API valido.");
      }
    }
    const response = await fetch("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        provider: providerSelect.value,
        model: modelInput.value.trim(),
        base_url: baseUrlInput.value.trim(),
        api_key: apiKeyInput.value,
        terminal_enabled: terminalEnabledInput.checked,
        approval_mode: approvalModeSelect.value,
        approval_timeout_seconds: Number.parseInt(approvalTimeoutInput.value, 10) || 600,
        workspace: workspaceInput.value.trim(),
        system_prompt: systemPromptInput.value,
        wake_phrase: wakePhraseInput.value.trim(),
        transcribe_model: transcribeModelInput.value.trim(),
        wake_window_seconds: wakeWindowSeconds(),
        tts_auto_play: ttsAutoPlayInput.checked,
        notifications_enabled: notificationsInput.checked,
        alerts_enabled: alertsEnabledInput.checked,
        briefing_enabled: briefingEnabledInput.checked,
        briefing_time: briefingTimeInput.value || "07:00",
        home_assistant_url: homeAssistantUrlInput.value.trim(),
        home_assistant_token: homeAssistantTokenInput.value.trim(),
        cicada_url: cicadaUrlInput.value.trim(),
        cicada_token: cicadaTokenInput.value.trim(),
        cicada_playlists: selectedCicadaPlaylists(),
        cicada_playlist_modes: currentCicadaModes(),
        cicada_aliases: currentCicadaAliases(),
        circolari_url: circolariUrlInput.value.trim(),
        circolari_enabled: circolariEnabledInput.checked,
        github_report_enabled: githubReportEnabledInput.checked,
        github_report_day: Number.parseInt(githubReportDayInput.value, 10) || 0,
        github_report_time: githubReportTimeInput.value || "09:00",
        public_url: publicUrlInput ? publicUrlInput.value.trim() : "",
        image_model: imageModelInput.value.trim(),
        image_base_url: imageBaseUrlInput.value.trim(),
        image_api_key: imageApiKeyInput.value.trim(),
        alerts_disk_percent: Number.parseInt(alertsDiskInput.value, 10) || 90,
        alerts_memory_percent: Number.parseInt(alertsMemoryInput.value, 10) || 92,
        weather_enabled: weatherEnabledInput.checked,
        weather_city: weatherCityInput.value.trim(),
        fallback_provider: fallbackProviderSelect.value,
        fallback_model: fallbackModelInput.value.trim(),
        daily_token_budget: Number.parseInt(dailyTokenBudgetInput.value, 10) || 0,
        context_token_budget: Number.parseInt(contextTokenBudgetInput.value, 10) || 16000,
        auto_compact: autoCompactInput ? autoCompactInput.checked : true,
        auto_compact_threshold: Number.parseInt(autoCompactThresholdInput?.value, 10) || 70,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Configurazione non riuscita.");
    apiKeyInput.value = "";
    contextTokenBudget = Number.parseInt(contextTokenBudgetInput.value, 10) || 16000;
    autoCompactEnabled = autoCompactInput ? autoCompactInput.checked : true;
    autoCompactThreshold = Number.parseInt(autoCompactThresholdInput?.value, 10) || 70;
    configuredProviders.add(providerSelect.value);
    savedModels[providerSelect.value] = modelInput.value.trim();
    apiKeyInput.placeholder = apiKeyPlaceholder(providerSelect.value);
    setConfigured(
      true,
      providerSelect.value,
      modelInput.value.trim(),
    );
    if (notificationsInput.checked) await syncPushPreference();
    else await disablePushNotifications().catch(() => {});
    closeSettings();
    refreshWeather();
    welcome.hidden = true;
    input.focus();
  } catch (error) {
    settingsError.textContent = error.message;
    settingsError.hidden = false;
  } finally {
    settingsSave.disabled = false;
    settingsSave.textContent = "Salva e collega";
  }
});

const chatCommands = [
  {
    name: "/promemoria",
    hint: "Salva una scadenza — es. /promemoria Riunione domani alle 10",
  },
  { name: "/compiti", hint: "Elenca compiti e verifiche aperte" },
  { name: "/codice", hint: "Rispondi come sviluppatore senior" },
  { name: "/studio", hint: "Spiegazioni passo passo per lo studio" },
  { name: "/analista", hint: "Analizza numeri, tabelle e dati" },
  { name: "/meteo", hint: "Aggiorna il meteo in sidebar" },
  { name: "/copia", hint: "Copia la conversazione negli appunti" },
  { name: "/esporta", hint: "Scarica la conversazione in Markdown" },
  { name: "/riassumi", hint: "Riassumi la conversazione in punti" },
  { name: "/compatta", hint: "Comprimi i messaggi vecchi per liberare contesto" },
  { name: "/azioni", hint: "Estrai azioni e prossimi passi" },
  { name: "/nuova", hint: "Apri una nuova conversazione" },
  { name: "/aiuto", hint: "Elenca i comandi disponibili" },
];
const builtinChatCommands = [...chatCommands];
let pluginCommands = [];

async function loadPluginCommands() {
  try {
    const response = await fetch("/api/plugin-commands");
    const result = await response.json();
    if (!response.ok) return;
    pluginCommands = (result.commands || [])
      .filter((command) => command.name)
      .map((command) => ({
        name: `/${command.name}`,
        hint: command.description
          ? `Plugin ${command.plugin}: ${command.description}`
          : `Comando del plugin ${command.plugin}`,
        id: command.id,
        plugin: command.plugin,
      }));
    chatCommands.splice(
      0, chatCommands.length, ...builtinChatCommands, ...pluginCommands,
    );
  } catch {}
}

void loadPluginCommands();
const chatModes = {
  "/codice": "codice",
  "/studio": "studio",
  "/analista": "analista",
};
const modeLabels = { codice: "Codice", studio: "Studio", analista: "Analista" };
let activeMode = null;
let commandMatches = [];
let commandIndex = 0;

function renderModeChip() {
  modeChip.hidden = !activeMode;
  if (activeMode) modeChipLabel.textContent = `Modalità ${modeLabels[activeMode]}`;
}

function setActiveMode(mode) {
  activeMode = mode;
  renderModeChip();
}

modeChip.addEventListener("click", () => {
  setActiveMode(null);
  input.focus();
});

function updateCommandMenu() {
  const value = input.value;
  const typingCommand = value.startsWith("/") && !/\s/.test(value);
  commandMatches = typingCommand
    ? chatCommands.filter((command) => command.name.startsWith(value.toLowerCase()))
    : [];
  if (!commandMatches.length) {
    commandMenu.hidden = true;
    commandMenu.replaceChildren();
    commandIndex = 0;
    return;
  }
  commandIndex = Math.min(commandIndex, commandMatches.length - 1);
  commandMenu.replaceChildren(
    ...commandMatches.map((command, index) => {
      const item = document.createElement("button");
      item.type = "button";
      item.className = `command-item${index === commandIndex ? " active" : ""}`;
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", index === commandIndex ? "true" : "false");
      const name = document.createElement("strong");
      name.textContent = command.name;
      const hint = document.createElement("span");
      hint.textContent = command.hint;
      item.append(name, hint);
      item.addEventListener("mousedown", (event) => {
        event.preventDefault();
        completeCommand(command);
      });
      return item;
    }),
  );
  commandMenu.hidden = false;
}

function completeCommand(command) {
  input.value = `${command.name} `;
  commandMenu.hidden = true;
  resizeComposer();
  input.focus();
}

function plannerMoment(task) {
  const startsAt = task.starts_at;
  if (startsAt) {
    const moment = new Date(startsAt);
    if (!Number.isNaN(moment.getTime())) {
      const day = new Intl.DateTimeFormat("it-IT", {
        day: "numeric", month: "short",
      }).format(moment);
      const clock = `${String(moment.getHours()).padStart(2, "0")}:${String(moment.getMinutes()).padStart(2, "0")}`;
      return `${day} alle ${clock}`;
    }
    return startsAt;
  }
  if (task.due_date) {
    const moment = new Date(`${task.due_date}T00:00:00`);
    if (!Number.isNaN(moment.getTime())) {
      return new Intl.DateTimeFormat("it-IT", {
        day: "numeric", month: "short",
      }).format(moment);
    }
    return task.due_date;
  }
  return "";
}

async function handleChatCommand(rawText) {
  const [token, ...rest] = rawText.split(/\s+/);
  const name = token.toLowerCase();
  const argument = rest.join(" ").trim();
  if (!chatCommands.some((command) => command.name === name)) return false;
  welcome.hidden = true;
  if (name === "/compatta") {
    await compactConversation({ force: true });
    return true;
  }
  if (name === "/copia" || name === "/esporta") {
    const transcript = messages
      .filter((message) => ["user", "assistant"].includes(message.role) && message.content)
      .map((message) => `**${message.role === "user" ? "Tu" : "NOKK"}:** ${message.content}`)
      .join("\n\n");
    if (!transcript) {
      addMessage("assistant", "Non c'è ancora niente da copiare in questa conversazione.");
      return true;
    }
    if (name === "/esporta") {
      downloadTextFile(
        `nokk-${new Date().toISOString().slice(0, 10)}.md`,
        `# ${pageTitle.textContent}\n\n${transcript}`,
      );
      addMessage("assistant", "Conversazione esportata in Markdown.");
      return true;
    }
    const copied = await copyTextToClipboard(`${pageTitle.textContent}\n\n${transcript}`);
    addMessage("assistant", copied
      ? "Conversazione copiata negli appunti."
      : "Copia non riuscita: il browser ha bloccato gli appunti.");
    return true;
  }
  if (name === "/riassumi" || name === "/azioni") {
    if (!messages.some((message) => message.role === "assistant")) {
      addMessage("assistant", "Prima di procedere serve almeno una risposta in questa conversazione.");
      return true;
    }
    const prompt = name === "/riassumi"
      ? "Riassumi questa conversazione in massimo 6 punti chiari, partendo dalle conclusioni."
      : "Elenca le azioni concrete emerse da questa conversazione, con il prossimo passo per ciascuna.";
    await sendChatMessage(prompt, [], activeMode);
    return true;
  }
  if (name === "/promemoria") {
    addMessage("user", rawText);
    if (!argument) {
      addMessage(
        "assistant",
        "Scrivi la scadenza dopo il comando, per esempio «/promemoria Riunione domani alle 10» o «/promemoria Scade la rata il 20».",
      );
      return true;
    }
    try {
      const response = await fetch("/api/reminders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: argument }),
      });
      const result = await readJsonResponse(response, "Impossibile salvare il promemoria.");
      if (!response.ok) throw new Error(result.error || "Impossibile salvare il promemoria.");
      const title = result.item?.title || argument;
      addMessage(
        "assistant",
        `✅ Promemoria salvato: «${title}» — ${result.label}. Se Telegram è collegato ti avviso 30 minuti prima.`,
      );
    } catch (error) {
      addMessage("assistant", error.message, "error");
    }
    return true;
  }
  if (name === "/compiti") {
    addMessage("user", rawText);
    try {
      const response = await fetch("/api/planner");
      const result = await readJsonResponse(response, "Impossibile leggere i compiti.");
      if (!response.ok) throw new Error(result.error || "Impossibile leggere i compiti.");
      const open = (result.tasks || [])
        .filter((task) => task && !task.completed && task.title)
        .map((task) => {
          const moment = plannerMoment(task);
          return `- **${task.title}**${moment ? ` — ${moment}` : ""}`;
        });
      addMessage(
        "assistant",
        open.length
          ? `📝 Compiti e verifiche aperte:\n\n${open.join("\n")}`
          : "✅ Nessun compito aperto. Scrivi «/promemoria …» per aggiungerne uno.",
      );
    } catch (error) {
      addMessage("assistant", error.message, "error");
    }
    return true;
  }
  if (name === "/meteo") {
    addMessage("user", rawText);
    await refreshWeather();
    addMessage("assistant", "Meteo aggiornato nella sidebar.");
    return true;
  }
  if (name === "/nuova") {
    newChatButton.click();
    addMessage("assistant", "Nuova conversazione pronta.");
    return true;
  }
  if (name === "/aiuto") {
    addMessage("user", rawText);
    addMessage(
      "assistant",
      `Comandi disponibili:\n\n${chatCommands
        .map((command) => `- **${command.name}** — ${command.hint}`)
        .join("\n")}`,
    );
    return true;
  }
  const pluginCommand = pluginCommands.find((command) => (
    name === command.name.toLowerCase()
    || name === `/${command.plugin}:${command.name.slice(1)}`.toLowerCase()
  ));
  if (pluginCommand) {
    try {
      const response = await fetch(
        `/api/plugin-commands?name=${encodeURIComponent(pluginCommand.id)}`,
      );
      const result = await readJsonResponse(response, "Impossibile leggere il comando.");
      if (!response.ok) throw new Error(result.error || "Comando non disponibile.");
      const item = result.command || {};
      const text = [
        `Esegui il comando /${item.name} del plugin «${item.plugin}».`,
        argument ? `Argomenti: ${argument}` : "Nessun argomento.",
        "",
        "Istruzioni del comando:",
        "",
        item.content || "(comando vuoto)",
      ].join("\n");
      await sendChatMessage(text, [], activeMode);
    } catch (error) {
      addMessage("user", rawText);
      addMessage("assistant", error.message, "error");
    }
    return true;
  }
  const mode = chatModes[name];
  if (!mode) return false;
  setActiveMode(mode);
  if (!argument) {
    addMessage("user", rawText);
    addMessage(
      "assistant",
      `Modalità ${modeLabels[mode]} attiva per i prossimi messaggi. Premi la crocetta nel campo di scrittura per uscirne.`,
    );
    return true;
  }
  await sendChatMessage(argument, [], mode);
  return true;
}

let lastTurn = null;
let lastRegenerateRow = null;
const messageRows = new WeakMap();

function attachRegenerate(row) {
  if (!row) return;
  lastRegenerateRow?.querySelector(".message-action.regenerate")?.remove();
  addMessageAction(
    row.querySelector(".message-body"),
    "Rigenera", "Rigenera questa risposta",
    () => { void regenerateReply(); },
    "regenerate",
  );
  lastRegenerateRow = row;
}

function loadConversation(savedMessages = []) {
  // Una conversazione ripresa dalla cronologia deve comportarsi come una
  // appena scritta: righe mappate, "Modifica" e "Rigenera" disponibili.
  messages.length = 0;
  pendingAttachments = [];
  renderPendingAttachments();
  setActiveMode(null);
  lastRegenerateRow = null;
  conversation.replaceChildren(welcome);
  for (const saved of Array.isArray(savedMessages) ? savedMessages : []) {
    if (!saved || !["user", "assistant"].includes(saved.role)) continue;
    const content = typeof saved.content === "string" ? saved.content : "";
    const artifacts = Array.isArray(saved.artifacts) ? saved.artifacts : [];
    const attachments = Array.isArray(saved.attachments) ? saved.attachments : [];
    const message = { role: saved.role, content, artifacts, attachments };
    messages.push(message);
    const row = message.role === "user"
      ? addMessage("user", content, "", attachments)
      : addMessage("assistant", content, "", artifacts);
    messageRows.set(message, row);
    if (message.role === "user") {
      addMessageAction(
        row.querySelector(".message-body"),
        "Modifica", "Modifica questo messaggio e riparti da qui",
        () => editMessage(message),
      );
    }
  }
  welcome.hidden = messages.length > 0;
  const last = messages[messages.length - 1];
  if (last && last.role === "assistant") {
    lastTurn = { messages: messages.slice(0, -1), mode: null };
    attachRegenerate(messageRows.get(last));
  } else {
    lastTurn = null;
  }
  input.value = "";
  resizeComposer();
  conversation.scrollTop = conversation.scrollHeight;
}

function highlightSearchResult(query) {
  const terms = String(query || "")
    .toLocaleLowerCase("it")
    .split(/\s+/)
    .filter((term) => term.length > 1);
  if (!terms.length) return false;
  let best = null;
  let bestScore = 0;
  for (const row of conversation.querySelectorAll(".message")) {
    const text = (row.querySelector(".message-body")?.textContent || "").toLocaleLowerCase("it");
    const score = terms.filter((term) => text.includes(term)).length;
    if (score > bestScore) {
      best = row;
      bestScore = score;
    }
  }
  if (!best) return false;
  best.classList.add("search-highlight");
  best.scrollIntoView({ block: "center", behavior: "smooth" });
  window.setTimeout(() => best.classList.remove("search-highlight"), 2600);
  return true;
}

window.nokkConversation = { load: loadConversation, highlight: highlightSearchResult };

async function requestReply(payloadMessages, mode) {
  sending = true;
  sendButton.disabled = true;
  newChatButton.disabled = true;
  const pending = addMessage("assistant", "Sto pensando...", "pending");
  currentPendingRow = pending;
  // Le chat ricaricate conservano solo nome e tipo degli allegati: senza il
  // contenuto non vanno rimandati al provider, che li rifiuterebbe.
  const outgoingMessages = payloadMessages.map((message) => {
    if (!Array.isArray(message.attachments) || !message.attachments.length) return message;
    const attachments = message.attachments.filter(
      (attachment) => attachment && (attachment.content || attachment.data),
    );
    if (attachments.length) return { ...message, attachments };
    const { attachments: _ignored, ...rest } = message;
    return rest;
  });
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages: outgoingMessages,
        ...(mode ? { mode } : {}),
        ...(window.NOKKBots?.payload?.() || {}),
      }),
    });
    const result = await readJsonResponse(response, "La richiesta non è riuscita.");
    if (!response.ok) throw new Error(result.error || "La richiesta non è riuscita.");
    const job = await waitForChatJob(result.job_id, pending);
    const reply = job.reply || "";
    const artifacts = Array.isArray(job.artifacts) ? job.artifacts : [];
    if (!job.streamed && reply) {
      await revealReply(pending, reply);
    }
    pending.remove();
    currentPendingRow = null;
    const assistantMessage = { role: "assistant", content: reply, artifacts };
    messages.push(assistantMessage);
    const assistantRow = addMessage("assistant", reply, "", artifacts);
    messageRows.set(assistantMessage, assistantRow);
    attachRegenerate(assistantRow);
    lastTurn = { messages: messages.slice(0, -1), mode };
    const requestText = payloadMessages
      .map((message) => message.content || "")
      .join("\n");
    recordUsage(
      providerSelect.value, modelInput.value,
      estimateTokens(requestText), estimateTokens(reply),
    );
    const firstUserMessage = messages.find((message) => message.role === "user");
    if (firstUserMessage && isGenericChatTitle(pageTitle.textContent)) {
      pageTitle.textContent = summarizeChatTitle(firstUserMessage.content, reply);
    }
    if (ttsAutoPlayInput.checked) speakText(reply);
  } catch (error) {
    currentPendingRow = null;
    pending.classList.remove("pending");
    pending.classList.add("error");
    pending.querySelector(":scope > .message-actions")?.replaceChildren();
    const errorParagraph = document.createElement("p");
    errorParagraph.textContent = error.message;
    pending.querySelector(".message-body").replaceChildren(errorParagraph);
    addMessageAction(
      pending.querySelector(".message-body"),
      "Riprova", "Riprova la richiesta",
      () => {
        if (sending || messages[messages.length - 1]?.role !== "user") return;
        pending.remove();
        void requestReply(messages, mode);
      },
    );
  } finally {
    currentPendingRow = null;
    sending = false;
    sendButton.disabled = !configured;
    newChatButton.disabled = false;
    input.focus();
  }
}

async function sendChatMessage(messageText, attachments = [], mode = null) {
  if (!confirmTokenBudget(estimateTokens(messageText))) return;
  welcome.hidden = true;
  if (messages.length === 0) pageTitle.textContent = summarizeChatTitle(messageText);
  const userMessage = { role: "user", content: messageText, attachments };
  messages.push(userMessage);
  const userRow = addMessage("user", messageText, "", attachments);
  messageRows.set(userMessage, userRow);
  addMessageAction(
    userRow.querySelector(".message-body"),
    "Modifica", "Modifica questo messaggio e riparti da qui",
    () => editMessage(userMessage),
  );
  await maybeAutoCompactChat();
  await requestReply(messages, mode);
}

function prefillComposer(text) {
  if (!input || !text) return;
  input.value = String(text).slice(0, 4000);
  resizeComposer();
  input.focus();
  input.setSelectionRange(input.value.length, input.value.length);
  welcome.hidden = true;
}

// Un testo può arrivare da ?ask=, dalle scorciatoie dell'app o dalla
// condivisione di un'altra app del telefono (titolo, testo e URL).
function applyIncomingLink() {
  const params = new URLSearchParams(window.location.search);
  const ask = (params.get("ask") || "").trim();
  const shared = [params.get("title"), params.get("text"), params.get("url")]
    .map((value) => (value || "").trim())
    .filter((value, index, list) => value && list.indexOf(value) === index);
  const draft = ask || shared.join("\n\n");
  const view = params.get("view") || "";
  const fresh = params.get("new") === "1";
  let changed = false;
  for (const key of ["ask", "share", "title", "text", "url", "new", "view"]) {
    if (params.has(key)) {
      params.delete(key);
      changed = true;
    }
  }
  if (changed) {
    const query = params.toString();
    history.replaceState(
      null,
      "",
      `${window.location.pathname}${query ? `?${query}` : ""}${window.location.hash}`,
    );
  }
  if (draft) prefillComposer(draft);
  if (fresh) newChatButton.click();
  if (view === "bots") {
    const openBots = () => window.NOKKBots?.open?.();
    if (window.NOKKBots) openBots();
    else window.addEventListener("DOMContentLoaded", openBots, { once: true });
  }
}

function editMessage(message) {
  if (sending) return;
  const index = messages.indexOf(message);
  if (index < 0) return;
  for (const removed of messages.slice(index)) messageRows.get(removed)?.remove();
  messages.splice(index);
  input.value = message.content;
  pendingAttachments = (message.attachments || []).slice();
  renderPendingAttachments();
  setActiveMode(null);
  lastTurn = null;
  lastRegenerateRow = null;
  resizeComposer();
  input.focus();
}

async function regenerateReply() {
  if (sending || !lastTurn) return;
  const last = messages[messages.length - 1];
  if (!last || last.role !== "assistant") return;
  messages.pop();
  messageRows.get(last)?.remove();
  lastRegenerateRow = null;
  await requestReply(lastTurn.messages, lastTurn.mode);
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if ((!text && pendingAttachments.length === 0) || sending || !configured) return;
  const attachments = pendingAttachments;
  if (text.startsWith("/")) {
    input.value = "";
    resizeComposer();
    commandMenu.hidden = true;
    if (await handleChatCommand(text)) return;
    input.value = text;
  }
  const messageText = text || "Analizza i file allegati.";
  pendingAttachments = [];
  renderPendingAttachments();
  input.value = "";
  try { window.localStorage.removeItem(draftStorageKey); } catch {}
  resizeComposer();
  await sendChatMessage(messageText, attachments, activeMode);
});

let draftSaveTimer = null;
input.addEventListener("input", () => {
  resizeComposer();
  updateCommandMenu();
  window.clearTimeout(draftSaveTimer);
  draftSaveTimer = window.setTimeout(() => {
    try {
      if (input.value.trim()) window.localStorage.setItem(draftStorageKey, input.value);
      else window.localStorage.removeItem(draftStorageKey);
    } catch {}
  }, 300);
});

input.addEventListener("keydown", (event) => {
  if (!commandMenu.hidden && commandMatches.length) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      commandIndex =
        (commandIndex + step + commandMatches.length) % commandMatches.length;
      updateCommandMenu();
      return;
    }
    if (event.key === "Tab" || (event.key === "Enter" && !event.shiftKey)) {
      event.preventDefault();
      completeCommand(commandMatches[commandIndex]);
      return;
    }
    if (event.key === "Escape") {
      commandMenu.hidden = true;
      return;
    }
  }
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

async function refreshWorkflows() {
  const response = await fetch("/api/workflows");
  const result = await response.json();
  if (!response.ok) return;
  workflows = result.workflows || [];
  renderWorkflows();
}

window.setInterval(() => {
  if (!workflowPanel.hidden) void refreshWorkflows();
}, 30000);

try {
  const savedDraft = window.localStorage.getItem(draftStorageKey);
  if (savedDraft && !input.value) {
    input.value = savedDraft;
    resizeComposer();
    updateCommandMenu();
  }
} catch {}

document.querySelector("#usage-reset")?.addEventListener("click", () => {
  try { window.localStorage.removeItem(usageStorageKey); } catch {}
  renderUsage();
});

initVoiceSettings();

loadConfig().then(() => {
  loadModels().catch((error) => {
    modelSource.textContent = error.message;
  });
}).catch((error) => {
  connectionLabel.textContent = error.message;
});
refreshUpdateButton();
loadTelegramStatus().catch((error) => {
  telegramStatus.textContent = `Errore: ${error.message}`;
});
loadApiKeys().catch((error) => {
  apiStatus.textContent = `Errore: ${error.message}`;
});
loadGoogleCalendarStatus().catch((error) => {
  googleCalendarStatus.textContent = `Errore: ${error.message}`;
});
handleGoogleCalendarReturn();

/* Last, so a prompt handed over by the globe survives the first render. */
applyIncomingLink();

/* Store dei plugin di Claude Code */
const pluginStoreStatus = document.querySelector("#plugin-store-status");
const pluginSourceInput = document.querySelector("#plugin-source-url");
const pluginSourceAdd = document.querySelector("#plugin-source-add");
const pluginSourceRefresh = document.querySelector("#plugin-source-refresh");
const pluginUpdateAll = document.querySelector("#plugin-update-all");
const pluginSourcesList = document.querySelector("#plugin-sources");
const pluginAvailableList = document.querySelector("#plugin-available");
const pluginInstalledList = document.querySelector("#plugin-installed");
const pluginStorePath = document.querySelector("#plugin-store-path");

async function requestPluginStore(body) {
  const options = body
    ? {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }
    : {};
  const response = await fetch("/api/plugins", options);
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || "Store dei plugin non disponibile.");
  return result;
}

function emptyPluginList(list, title, detail) {
  const item = document.createElement("li");
  const strong = document.createElement("strong");
  strong.textContent = title;
  const small = document.createElement("small");
  small.textContent = detail;
  item.append(strong, small);
  list.append(item);
}

function pluginActionButton(label, onClick, disabled = false) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "telegram-action";
  button.textContent = label;
  button.disabled = disabled;
  if (!disabled) button.addEventListener("click", onClick);
  return button;
}

function renderPluginStore(snapshot) {
  pluginSourcesList.replaceChildren();
  pluginAvailableList.replaceChildren();
  pluginInstalledList.replaceChildren();
  const sources = Array.isArray(snapshot?.sources) ? snapshot.sources : [];
  const installed = Array.isArray(snapshot?.installed) ? snapshot.installed : [];
  for (const source of sources) {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = source;
    const detail = document.createElement("small");
    detail.textContent = "Marketplace configurato";
    const actions = document.createElement("div");
    actions.className = "plugin-actions";
    actions.append(pluginActionButton("Rimuovi sorgente", () => {
      void runPluginAction({ action: "remove_source", source });
    }));
    item.append(title, detail, actions);
    pluginSourcesList.append(item);
  }
  if (!sources.length) {
    emptyPluginList(
      pluginSourcesList,
      "Nessuna sorgente",
      "Aggiungi un marketplace per vedere i plugin disponibili.",
    );
  }

  let available = 0;
  const marketplaces = Array.isArray(snapshot?.marketplaces) ? snapshot.marketplaces : [];
  for (const marketplace of marketplaces) {
    const label = marketplace.name || marketplace.source;
    if (marketplace.error) {
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = label;
      const detail = document.createElement("small");
      detail.textContent = marketplace.error;
      item.append(title, detail);
      pluginAvailableList.append(item);
      continue;
    }
    for (const plugin of Array.isArray(marketplace.plugins) ? marketplace.plugins : []) {
      available += 1;
      const item = document.createElement("li");
      const title = document.createElement("strong");
      title.textContent = plugin.version ? `${plugin.name} · ${plugin.version}` : plugin.name;
      const detail = document.createElement("small");
      detail.textContent = [plugin.description, label].filter(Boolean).join(" — ");
      const actions = document.createElement("div");
      actions.className = "plugin-actions";
      actions.append(pluginActionButton(
        plugin.installed ? "Installato" : "Installa",
        () => {
          void runPluginAction({
            action: "install",
            source: plugin.source,
            name: plugin.name,
          });
        },
        Boolean(plugin.installed),
      ));
      item.append(title, detail, actions);
      pluginAvailableList.append(item);
    }
  }
  if (!available && !pluginAvailableList.childElementCount) {
    emptyPluginList(
      pluginAvailableList,
      "Nessun plugin disponibile",
      sources.length
        ? "Aggiorna l'elenco: il marketplace potrebbe non essere raggiungibile."
        : "Aggiungi prima una sorgente.",
    );
  }

  for (const plugin of installed) {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = plugin.version ? `${plugin.name} · ${plugin.version}` : plugin.name;
    const detail = document.createElement("small");
    detail.textContent = plugin.update_available
      ? `Aggiornamento disponibile: ${plugin.latest_version} (${plugin.description || plugin.path})`
      : plugin.description || plugin.path;
    const actions = document.createElement("div");
    actions.className = "plugin-actions";
    if (plugin.update_available) {
      actions.append(pluginActionButton("Aggiorna", () => {
        void runPluginAction({ action: "update", name: plugin.name });
      }));
    }
    actions.append(pluginActionButton("Rimuovi", () => {
      void runPluginAction({ action: "uninstall", name: plugin.name });
    }));
    item.append(title, detail, actions);
    pluginInstalledList.append(item);
  }
  if (!installed.length) {
    emptyPluginList(
      pluginInstalledList,
      "Nessun plugin installato",
      "I plugin installati compaiono qui e restano attivi nelle chat successive.",
    );
  }

  const updateCount = Number(snapshot?.update_count) || 0;
  if (pluginUpdateAll) {
    pluginUpdateAll.disabled = updateCount === 0;
    pluginUpdateAll.textContent = updateCount
      ? `Aggiorna ${updateCount} plugin`
      : "Nessun aggiornamento";
  }
  pluginStorePath.textContent = snapshot?.store_dir
    ? `Cartella dei plugin: ${snapshot.store_dir}`
    : "";
  const summary = `${available} disponibili · ${installed.length} installati`;
  pluginStoreStatus.textContent = snapshot?.error || summary;
  return summary;
}

async function runPluginAction(body) {
  const messages = {
    add_source: "Sorgente aggiunta.",
    remove_source: "Sorgente rimossa.",
    refresh: "Elenco aggiornato.",
    install: `Plugin ${body.name} installato.`,
    uninstall: `Plugin ${body.name} rimosso.`,
    update: `Plugin ${body.name} aggiornato.`,
    update_all: "Plugin aggiornati.",
  };
  pluginStoreStatus.textContent = "Operazione in corso…";
  try {
    const snapshot = await requestPluginStore(body);
    const summary = renderPluginStore(snapshot);
    if (body.action === "add_source") pluginSourceInput.value = "";
    pluginStoreStatus.textContent = [messages[body.action], summary].filter(Boolean).join(" ");
  } catch (error) {
    pluginStoreStatus.textContent = error.message;
  }
}

async function loadPluginStore({ refresh = false } = {}) {
  pluginStoreStatus.textContent = "Caricamento dello store…";
  try {
    renderPluginStore(await requestPluginStore(refresh ? { action: "refresh" } : null));
    void loadPluginCommands();
  } catch (error) {
    pluginStoreStatus.textContent = error.message;
  }
}

pluginSourceAdd?.addEventListener("click", () => {
  const source = pluginSourceInput.value.trim();
  if (!source) {
    pluginStoreStatus.textContent = "Indica l'indirizzo o la cartella del marketplace.";
    pluginSourceInput.focus();
    return;
  }
  void runPluginAction({ action: "add_source", source });
});
pluginSourceInput?.addEventListener("keydown", (event) => {
  if (event.key !== "Enter") return;
  event.preventDefault();
  pluginSourceAdd.click();
});
pluginSourceRefresh?.addEventListener("click", () => {
  void loadPluginStore({ refresh: true });
});
pluginUpdateAll?.addEventListener("click", () => {
  void runPluginAction({ action: "update_all" });
});
document.querySelector("#settings-tab-plugins")?.addEventListener("click", () => {
  void loadPluginStore();
});

/* Server MCP */
const mcpStatus = document.querySelector("#mcp-status");
const mcpServersList = document.querySelector("#mcp-servers");
const mcpNameInput = document.querySelector("#mcp-name");
const mcpCommandInput = document.querySelector("#mcp-command");
const mcpArgsInput = document.querySelector("#mcp-args");
const mcpEnvInput = document.querySelector("#mcp-env");
const mcpAddButton = document.querySelector("#mcp-add");

async function requestMcp(body) {
  const options = body
    ? {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }
    : {};
  const response = await fetch("/api/mcp", options);
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || "Server MCP non disponibile.");
  return result;
}

function renderMcpServers(servers) {
  mcpServersList.replaceChildren();
  if (!servers.length) {
    emptyPluginList(
      mcpServersList,
      "Nessun server MCP",
      "Aggiungi un server per esporre i suoi tool all'assistente.",
    );
  }
  for (const server of servers) {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = server.enabled ? server.name : `${server.name} (disattivato)`;
    const detail = document.createElement("small");
    const args = Array.isArray(server.args) ? server.args.join(" ") : "";
    const env = server.env_keys?.length ? ` · env: ${server.env_keys.join(", ")}` : "";
    detail.textContent = `${server.command}${args ? ` ${args}` : ""}${env}`;
    const actions = document.createElement("div");
    actions.className = "plugin-actions";
    actions.append(pluginActionButton("Prova", () => {
      void testMcpServer(server.name);
    }));
    actions.append(pluginActionButton("Rimuovi", () => {
      void removeMcpServer(server.name);
    }));
    item.append(title, detail, actions);
    mcpServersList.append(item);
  }
  mcpStatus.textContent = servers.length
    ? `${servers.length} server configurati · i tool sono disponibili dalla chat successiva`
    : "Nessun server MCP configurato.";
}

async function loadMcpServers() {
  mcpStatus.textContent = "Caricamento dei server MCP…";
  try {
    renderMcpServers((await requestMcp(null)).servers || []);
  } catch (error) {
    mcpStatus.textContent = error.message;
  }
}

async function testMcpServer(name) {
  mcpStatus.textContent = `Avvio di ${name}…`;
  try {
    const result = await requestMcp({ action: "test", name });
    if (!result.ok) {
      mcpStatus.textContent = `${name}: ${result.error}`;
      return;
    }
    const tools = Array.isArray(result.tools) ? result.tools : [];
    mcpStatus.textContent = tools.length
      ? `${name}: ${tools.length} tool — ${tools.join(", ")}`
      : `${name}: nessun tool restituito`;
  } catch (error) {
    mcpStatus.textContent = error.message;
  }
}

async function removeMcpServer(name) {
  if (!window.confirm(`Rimuovere il server MCP “${name}”?`)) return;
  try {
    renderMcpServers((await requestMcp({ action: "remove", name })).servers || []);
  } catch (error) {
    mcpStatus.textContent = error.message;
  }
}

mcpAddButton?.addEventListener("click", async () => {
  const name = mcpNameInput.value.trim();
  const command = mcpCommandInput.value.trim();
  if (!name || !command) {
    mcpStatus.textContent = "Indica nome e comando del server MCP.";
    return;
  }
  mcpStatus.textContent = "Aggiunta del server…";
  try {
    const result = await requestMcp({
      action: "add",
      name,
      command,
      args: mcpArgsInput.value.trim(),
      env: mcpEnvInput.value,
    });
    renderMcpServers(result.servers || []);
    mcpNameInput.value = "";
    mcpCommandInput.value = "";
    mcpArgsInput.value = "";
    mcpEnvInput.value = "";
  } catch (error) {
    mcpStatus.textContent = error.message;
  }
});
document.querySelector("#settings-tab-tools")?.addEventListener("click", () => {
  void loadMcpServers();
});
loadMcpServers().catch(() => {});

/* Servizi locali */
const servicesStatus = document.querySelector("#services-status");
const servicesList = document.querySelector("#services-list");
const servicesRefresh = document.querySelector("#services-refresh");

function renderServices(apps) {
  if (!servicesList || !servicesStatus) return;
  servicesList.replaceChildren();
  if (!Array.isArray(apps) || !apps.length) {
    servicesStatus.textContent = "Nessun servizio installato. Chiedi a NOKK in chat di installarne uno.";
    return;
  }
  servicesStatus.textContent = `${apps.length} servizi installati`;
  for (const app of apps) {
    const item = document.createElement("li");
    item.className = "service-item";
    const title = document.createElement("strong");
    title.textContent = app.readme_title || app.name || "Servizio";
    const detail = document.createElement("small");
    const stateLabel = app.status === "running" ? "in esecuzione" : "fermo";
    detail.textContent = `${app.name} · porta ${app.port} · ${stateLabel}`;
    const actions = document.createElement("span");
    actions.className = "service-actions";
    const link = document.createElement("a");
    link.href = app.path_url || `/proxy/${app.port}/`;
    link.textContent = "Apri";
    link.target = "_blank";
    link.rel = "noopener";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "telegram-action";
    toggle.textContent = app.status === "running" ? "Ferma" : "Avvia";
    toggle.addEventListener("click", () => {
      void serviceAction(app.name, app.status === "running" ? "stop" : "start");
    });
    actions.append(link, toggle);
    item.append(title, detail, actions);
    servicesList.append(item);
  }
}

async function loadServices() {
  if (!servicesStatus) return;
  servicesStatus.textContent = "Caricamento dei servizi…";
  try {
    const response = await fetch("/api/local-apps");
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Servizi non disponibili.");
    renderServices(result.apps || []);
  } catch (error) {
    servicesStatus.textContent = error.message;
  }
}

async function serviceAction(name, action) {
  if (!servicesStatus) return;
  servicesStatus.textContent = action === "start" ? "Avvio del servizio…" : "Arresto del servizio…";
  try {
    const response = await fetch("/api/local-apps", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, name }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Operazione non riuscita.");
    renderServices(result.apps || []);
  } catch (error) {
    servicesStatus.textContent = error.message;
  }
}

servicesRefresh?.addEventListener("click", () => void loadServices());
document.querySelector("#settings-tab-services")?.addEventListener("click", () => {
  void loadServices();
});

/* Diagnostica */
const doctorStatus = document.querySelector("#doctor-status");
const doctorChecks = document.querySelector("#doctor-checks");
const doctorRun = document.querySelector("#doctor-run");

function renderDoctor(report) {
  doctorChecks.replaceChildren();
  const checks = Array.isArray(report?.checks) ? report.checks : [];
  for (const check of checks) {
    const item = document.createElement("li");
    item.className = `doctor-check doctor-${check.status || "ok"}`;
    const title = document.createElement("strong");
    title.textContent = check.name || "Controllo";
    const detail = document.createElement("small");
    detail.textContent = check.detail || "";
    item.append(title, detail);
    doctorChecks.append(item);
  }
  const errors = Number(report?.errors) || 0;
  const warnings = Number(report?.warnings) || 0;
  doctorStatus.textContent = errors || warnings
    ? `${errors} errori · ${warnings} avvisi · ${checks.length} controlli`
    : `Tutto a posto · ${checks.length} controlli`;
}

async function loadDoctor() {
  doctorStatus.textContent = "Diagnostica in corso…";
  try {
    const response = await fetch("/api/doctor");
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Diagnostica non disponibile.");
    renderDoctor(result);
  } catch (error) {
    doctorStatus.textContent = error.message;
  }
}

doctorRun?.addEventListener("click", () => {
  void loadDoctor();
});
document.querySelector("#settings-tab-updates")?.addEventListener("click", () => {
  void loadDoctor();
});

void registerServiceWorker().then(() => {
  if (notificationsInput?.checked) void syncPushPreference();
});
