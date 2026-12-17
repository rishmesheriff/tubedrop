const byId = id => document.getElementById(id);
const sampleLink = "https://www.youtube.com/watch?v=aqz-KE-bpKQ";
const defaultFolder = "D:\\Downloads\\Video";
const videoSizes = new Map([
  ["2160p · 4K", "685 MB"], ["1440p", "329 MB"], ["1080p · Full HD", "142 MB"],
  ["720p · HD", "79 MB"], ["480p", "43 MB"], ["360p", "28 MB"],
  ["240p", "19 MB"], ["144p", "14 MB"]
]);
const screenNames = ["link", "options", "saved"];
const format = byId("format");
const quality = byId("quality");
const destination = byId("destination");
const videoUrl = byId("video-url");
const mode = () => document.querySelector("[name='mode']:checked").value;
let downloadTimer = null;
let downloadRunning = false;

function goTo(screen, focus = true) {
  if (screen !== "saved" && downloadRunning) stopDownload();
  for (const name of screenNames) byId(name).hidden = name !== screen;
  for (const button of document.querySelectorAll("nav [data-screen]")) {
    if (button.dataset.screen === screen) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  }
  if (screen === "options" && !videoUrl.value) videoUrl.value = sampleLink;
  if (screen === "saved" && !downloadRunning) showResult();
  if (focus) byId(screen).querySelector("h1").focus();
}

function assignChoices(select, items, preferred) {
  select.replaceChildren(...items.map(value => new Option(value, value)));
  if (items.includes(preferred)) select.value = preferred;
}

function refreshFields() {
  const audio = mode() === "audio";
  const previous = format.value;
  assignChoices(format, audio ? ["MP3", "M4A", "WAV", "FLAC", "Opus"] : ["MP4", "MKV", "WebM", "MOV"],
    previous || (audio ? "MP3" : "MP4"));
  refreshQuality();
}

function refreshQuality() {
  const audio = mode() === "audio";
  const mp3 = format.value === "MP3";
  const preferred = quality.value;
  const choices = audio ? (mp3 ? ["128 kbps", "192 kbps", "256 kbps", "320 kbps"] : ["Automatic"]) : [...videoSizes.keys()];
  assignChoices(quality, choices, choices.includes(preferred) ? preferred : audio ? "192 kbps" : "1080p · Full HD");
  quality.disabled = audio && !mp3;
  byId("quality-label").textContent = audio ? (mp3 ? "MP3 bitrate" : "Quality") : "Resolution";
  updateSummary();
}

function estimate() {
  if (mode() === "video") return videoSizes.get(quality.value);
  if (format.value === "MP3") return (parseInt(quality.value, 10) * 635 / 8000).toFixed(1) + " MB";
  return { M4A: "10.1 MB", WAV: "112 MB", FLAC: "58 MB", Opus: "10.4 MB" }[format.value];
}

function updateSummary() {
  byId("estimate").textContent = estimate();
  byId("estimate-label").textContent = mode() === "audio" ? "Estimated file size" : "Estimated download";
  byId("download-text").textContent = "Download " + format.value;
}

function folderPath() {
  return destination.value.trim() || defaultFolder;
}

function updateFolder() {
  byId("sidebar-path").textContent = folderPath();
  byId("saved-path").textContent = folderPath();
}

function showResult() {
  const output = format.value;
  byId("file-extension").textContent = output.toUpperCase();
  byId("file-name").textContent = "Big Buck Bunny." + output.toLowerCase();
  const detail = mode() === "video" ? quality.value.split(" · ")[0] : quality.disabled ? "Audio" : quality.value;
  byId("file-info").textContent = [detail, estimate()].join("  ·  ");
  byId("file-status").textContent = downloadRunning ? "In progress" : "Saved";
  byId("result-icon").textContent = downloadRunning ? "↓" : "✓";
  byId("result-title").textContent = downloadRunning ? "Downloading" : "Download complete";
  byId("result-description").textContent = downloadRunning ? "Saving your file to the selected folder." : "Your file is ready to open.";
  byId("progress-view").hidden = !downloadRunning;
  byId("result-location").hidden = downloadRunning;
  byId("another").hidden = downloadRunning;
  byId("open-actions").hidden = downloadRunning;
  byId("cancel").hidden = !downloadRunning;
  updateFolder();
}

function isMediaLink(value) {
  try {
    const raw = value.trim();
    const url = new URL(raw.includes("://") ? raw : "https://" + raw);
    const id = /^[A-Za-z0-9_-]{11}$/;
    if (!["http:", "https:"].includes(url.protocol)) return false;
    if (url.hostname === "youtu.be") return id.test(url.pathname.slice(1));
    if (!["www.youtube.com", "youtube.com", "m.youtube.com", "music.youtube.com"].includes(url.hostname)) return false;
    if (url.pathname === "/watch") return id.test(url.searchParams.get("v") || "");
    return /^\/(shorts|live|embed)\/[A-Za-z0-9_-]{11}\/?$/.test(url.pathname);
  } catch {
    return false;
  }
}

function clearError(field, message) {
  field.removeAttribute("aria-invalid");
  message.hidden = true;
}

function reportInvalid(field, message, description) {
  field.setAttribute("aria-invalid", "true");
  message.textContent = description;
  message.hidden = false;
  field.focus();
}

function stopDownload() {
  window.clearInterval(downloadTimer);
  downloadRunning = false;
}

for (const button of document.querySelectorAll("[data-screen]")) {
  button.addEventListener("click", () => {
    if (button.id === "another") videoUrl.value = "";
    goTo(button.dataset.screen);
    if (button.id === "another") videoUrl.focus();
  });
}

byId("link-form").addEventListener("submit", event => {
  event.preventDefault();
  if (!isMediaLink(videoUrl.value)) {
    reportInvalid(videoUrl, byId("link-error"), "Enter a link to an individual YouTube video or Short.");
    return;
  }
  clearError(videoUrl, byId("link-error"));
  goTo("options");
});
videoUrl.addEventListener("input", () => clearError(videoUrl, byId("link-error")));
byId("use-sample").addEventListener("click", () => {
  videoUrl.value = sampleLink;
  clearError(videoUrl, byId("link-error"));
  goTo("options");
});

for (const choice of document.querySelectorAll("[name='mode']")) choice.addEventListener("change", refreshFields);
format.addEventListener("change", refreshQuality);
quality.addEventListener("change", updateSummary);
destination.addEventListener("input", () => {
  clearError(destination, byId("folder-error"));
  updateFolder();
});

const folderDialog = byId("folder-dialog");
const folderChoice = byId("folder-choice");
byId("browse").addEventListener("click", () => {
  folderChoice.value = folderPath();
  folderDialog.returnValue = "";
  folderDialog.showModal();
  folderChoice.select();
});
for (const button of document.querySelectorAll("[data-folder]")) {
  button.addEventListener("click", () => {
    folderChoice.value = button.dataset.folder;
    folderChoice.focus();
  });
}
folderDialog.addEventListener("close", () => {
  if (folderDialog.returnValue === "select" && folderChoice.value.trim()) {
    destination.value = folderChoice.value.trim();
    clearError(destination, byId("folder-error"));
    updateFolder();
  }
});

byId("download-form").addEventListener("submit", event => {
  event.preventDefault();
  if (!/^(?:[A-Za-z]:\\|\\\\)/.test(destination.value.trim())) {
    reportInvalid(destination, byId("folder-error"), "Enter a full Windows folder path or choose Browse.");
    return;
  }
  downloadRunning = true;
  byId("download-progress").value = 0;
  byId("progress-number").textContent = "0%";
  showResult();
  goTo("saved");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const increment = reducedMotion ? 100 : 13;
  downloadTimer = window.setInterval(() => {
    const progress = byId("download-progress");
    progress.value = Math.min(100, progress.value + increment);
    byId("progress-number").textContent = progress.value + "%";
    if (progress.value === 100) {
      stopDownload();
      showResult();
    }
  }, reducedMotion ? 30 : 210);
});
byId("cancel").addEventListener("click", () => {
  stopDownload();
  goTo("options");
});

for (const item of ["file", "folder"]) {
  byId("open-" + item).addEventListener("click", () => {
    byId("file-dialog-title").textContent = item === "file" ? "Open file" : "Open folder";
    byId("file-dialog-path").textContent = item === "file"
      ? folderPath().replace(/\\+$/, "") + "\\" + byId("file-name").textContent : folderPath();
    byId("file-dialog").showModal();
  });
}

destination.value = defaultFolder;
refreshFields();
updateFolder();
const initial = new URLSearchParams(location.search).get("screen");
goTo(screenNames.includes(initial) ? initial : "link", false);
