const get = id => document.getElementById(id);
const designs = [...document.querySelectorAll(".portfolio-header [data-design]")];
const mode = () => document.querySelector("[name='mode']:checked").value;
const format = get("format");
const quality = get("quality");
const path = get("save-path");
const source = get("source-url");
const videoQuality = new Map([
  ["2160p · 4K", "686 MB"], ["1440p", "329 MB"], ["1080p · Full HD", "142 MB"],
  ["720p · HD", "79 MB"], ["480p", "43 MB"], ["360p", "28 MB"]
]);

function setDesign(name, animate = true) {
  if (!designs.some(button => button.dataset.design === name)) return;
  document.body.dataset.design = name;
  for (const button of designs) button.setAttribute("aria-pressed", String(button.dataset.design === name));
  const app = document.querySelector(".app");
  if (animate) {
    app.classList.remove("enter");
    requestAnimationFrame(() => requestAnimationFrame(() => app.classList.add("enter")));
  }
}

for (const button of designs) button.addEventListener("click", () => setDesign(button.dataset.design));
setDesign(new URLSearchParams(location.search).get("design"), false);

function setChoices(select, values, fallback) {
  const previous = select.value;
  select.replaceChildren(...values.map(value => new Option(value, value)));
  if (values.includes(previous)) select.value = previous;
  else if (values.includes(fallback)) select.value = fallback;
}

function updateFormats() {
  setChoices(format, mode() === "video" ? ["MP4", "MKV", "WebM", "MOV"] : ["MP3", "M4A", "WAV", "FLAC", "Opus"]);
  updateQuality();
}

function updateQuality() {
  const video = mode() === "video";
  const mp3 = format.value === "MP3";
  const label = video ? "Resolution" : mp3 ? "MP3 bitrate" : "Quality";
  const values = video ? [...videoQuality.keys()] : mp3 ? ["128 kbps", "192 kbps", "256 kbps", "320 kbps"] : ["Automatic"];
  get("quality-label").textContent = label;
  setChoices(quality, values, video ? "1080p · Full HD" : "192 kbps");
  quality.disabled = values.length === 1;
  updateOutput();
}

function updateOutput() {
  const audioSizes = { M4A: "9.6 MB", WAV: "88 MB", FLAC: "52 MB", Opus: "7.8 MB" };
  const mp3Size = format.value === "MP3" ? (parseInt(quality.value, 10) * 522 / 8000).toFixed(1) + " MB" : null;
  const size = mode() === "video" ? videoQuality.get(quality.value) : mp3Size || audioSizes[format.value];
  get("size").textContent = size;
  get("ticket-size").textContent = "~" + size;
  get("ticket-format").textContent = format.value;
  get("ticket-quality").textContent = quality.value.split(" · ")[0];
  get("download-text").textContent = "Download " + format.value;
}

for (const radio of document.querySelectorAll("[name='mode']")) radio.addEventListener("change", updateFormats);
format.addEventListener("change", updateQuality);
quality.addEventListener("change", updateOutput);
updateFormats();

function clearError(input, error) {
  input.removeAttribute("aria-invalid");
  error.hidden = true;
}

function warn(input, error, text) {
  input.setAttribute("aria-invalid", "true");
  error.textContent = text;
  error.hidden = false;
  input.focus();
}

function isVideoLink(value) {
  try {
    const raw = value.trim();
    const url = new URL(raw.includes("://") ? raw : "https://" + raw);
    const id = /^[A-Za-z0-9_-]{11}$/;
    if (!["http:", "https:"].includes(url.protocol)) return false;
    if (url.hostname === "youtu.be") return id.test(url.pathname.slice(1));
    if (!["youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"].includes(url.hostname)) return false;
    if (url.pathname === "/watch") return id.test(url.searchParams.get("v") || "");
    return /^\/(shorts|live|embed)\/[A-Za-z0-9_-]{11}\/?$/.test(url.pathname);
  } catch {
    return false;
  }
}

get("source-form").addEventListener("submit", event => {
  event.preventDefault();
  if (!isVideoLink(source.value)) {
    warn(source, get("source-error"), "Enter a link to an individual YouTube video.");
    return;
  }
  clearError(source, get("source-error"));
  format.focus();
});
source.addEventListener("input", () => clearError(source, get("source-error")));
path.addEventListener("input", () => clearError(path, get("path-error")));

const folder = get("folder-dialog");
get("browse").addEventListener("click", () => {
  get("folder-input").value = path.value;
  folder.returnValue = "";
  folder.showModal();
  get("folder-input").select();
});
folder.addEventListener("close", () => {
  if (folder.returnValue !== "choose") return;
  path.value = get("folder-input").value.trim();
  clearError(path, get("path-error"));
});

get("download").addEventListener("click", () => {
  if (!isVideoLink(source.value)) {
    warn(source, get("source-error"), "Enter a link to an individual YouTube video.");
    return;
  }
  if (!/^(?:[A-Za-z]:\\|\\\\)/.test(path.value.trim())) {
    warn(path, get("path-error"), "Enter a full Windows folder path or choose Browse.");
    return;
  }
  get("dialog-file").textContent = "Dolomites at Dusk." + format.value.toLowerCase();
  get("dialog-path").textContent = path.value.trim();
  get("download-dialog").showModal();
});
