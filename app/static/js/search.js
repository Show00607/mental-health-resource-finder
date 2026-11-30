"use strict";

const filterDefinitions = [
  { key: "station_id", label: "捷運站", endpoint: "/api/stations" },
  { key: "language_id", label: "語言", endpoint: "/api/languages" },
  { key: "service_type_id", label: "服務類型", endpoint: "/api/service-types" },
  { key: "specialty_id", label: "專長", endpoint: "/api/specialties" },
  { key: "target_audience_id", label: "服務對象", endpoint: "/api/target-audiences" },
];
const filters = new Map();
let currentRequest;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function icon(path) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  const line = document.createElementNS(svg.namespaceURI, "path");
  line.setAttribute("d", path);
  svg.append(line);
  return svg;
}

async function fetchJSON(url, signal) {
  const response = await fetch(url, { signal, headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const data = await response.json();
  if (!Array.isArray(data)) throw new Error("Invalid API response");
  return data;
}

function closeDropdowns(except) {
  for (const filter of filters.values()) {
    if (filter === except) continue;
    filter.panel.hidden = true;
    filter.toggle.setAttribute("aria-expanded", "false");
  }
}

function createFilter(definition) {
  const root = element("div", "filter");
  const label = element("span", "filter-label", definition.label);
  label.id = `${definition.key}-label`;
  const toggle = element("button", "dropdown-toggle");
  toggle.type = "button";
  toggle.disabled = true;
  const caption = element("span", "", "載入中...");
  caption.id = `${definition.key}-caption`;
  toggle.setAttribute("aria-labelledby", `${label.id} ${caption.id}`);
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-controls", `${definition.key}-options`);
  toggle.append(caption, icon("m6 9 6 6 6-6"));
  const panel = element("div", "dropdown");
  panel.id = `${definition.key}-options`;
  panel.hidden = true;
  panel.setAttribute("role", "group");
  panel.setAttribute("aria-labelledby", label.id);
  const options = element("div", "options");
  const clear = element("button", "dropdown-clear", "清除此欄選項");
  clear.type = "button";
  const feedback = element("div");
  feedback.setAttribute("aria-live", "polite");
  panel.append(options, clear);
  root.append(label, toggle, panel, feedback);
  document.querySelector("#filters").append(root);
  const filter = { ...definition, root, toggle, caption, panel, options, feedback, selected: new Map() };
  filters.set(definition.key, filter);
  toggle.addEventListener("click", () => {
    const opening = panel.hidden;
    closeDropdowns();
    panel.hidden = !opening;
    toggle.setAttribute("aria-expanded", String(opening));
  });
  root.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      closeDropdowns();
      toggle.focus();
    }
    if (event.key === "ArrowDown" && event.target === toggle) {
      event.preventDefault();
      closeDropdowns(filter);
      panel.hidden = false;
      toggle.setAttribute("aria-expanded", "true");
      options.querySelector("input")?.focus();
    }
  });
  root.addEventListener("focusout", event => {
    if (!root.contains(event.relatedTarget)) {
      panel.hidden = true;
      toggle.setAttribute("aria-expanded", "false");
    }
  });
  clear.addEventListener("click", () => {
    filter.selected.clear();
    updateSelections();
  });
  return filter;
}

async function loadOptions(filter) {
  filter.toggle.disabled = true;
  filter.caption.textContent = "載入中...";
  filter.feedback.replaceChildren();
  try {
    const options = await fetchJSON(filter.endpoint);
    filter.options.replaceChildren();
    for (const option of options) {
      const label = element("label", "option");
      const checkbox = element("input");
      checkbox.type = "checkbox";
      checkbox.value = String(option.id);
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) filter.selected.set(checkbox.value, option.name);
        else filter.selected.delete(checkbox.value);
        updateSelections();
      });
      label.append(checkbox, element("span", "", option.name));
      filter.options.append(label);
    }
    filter.toggle.disabled = options.length === 0;
    filter.caption.textContent = options.length ? "請選擇（可多選）" : "目前沒有選項";
  } catch {
    filter.caption.textContent = "選項載入失敗";
    const message = element("p", "filter-error", `${filter.label}選項載入失敗，請重試。`);
    const retry = element("button", "retry", "重新載入");
    retry.type = "button";
    retry.addEventListener("click", () => loadOptions(filter));
    filter.feedback.append(message, retry);
  }
}

function updateSelections() {
  const chips = document.querySelector("#selected-items");
  chips.replaceChildren();
  for (const filter of filters.values()) {
    if (!filter.toggle.disabled) {
      filter.caption.textContent = filter.selected.size ? `已選 ${filter.selected.size} 項` : "請選擇（可多選）";
    }
    for (const checkbox of filter.options.querySelectorAll("input")) {
      checkbox.checked = filter.selected.has(checkbox.value);
    }
    for (const [id, name] of filter.selected) {
      const chip = element("button", "chip", name);
      chip.type = "button";
      chip.setAttribute("aria-label", `移除${filter.label}：${name}`);
      chip.append(icon("m6 6 12 12M18 6 6 18"));
      chip.addEventListener("click", () => {
        filter.selected.delete(id);
        updateSelections();
        filter.toggle.focus();
      });
      chips.append(chip);
    }
  }
}

function buildSearchParams() {
  const params = new URLSearchParams();
  for (const filter of filters.values()) {
    for (const id of filter.selected.keys()) params.append(filter.key, id);
  }
  return params;
}

function renderMessage(text, retry = false) {
  const message = element("div", "message", text);
  if (retry) {
    const button = element("button", "retry", "重新搜尋");
    button.type = "button";
    button.addEventListener("click", search);
    message.append(button);
  }
  document.querySelector("#result-message").replaceChildren(message);
}

function renderLoading() {
  document.querySelector("#result-heading").textContent = "搜尋中...";
  document.querySelector("#result-grid").replaceChildren();
  document.querySelector("#result-message").replaceChildren();
}

function renderResults(results) {
  document.querySelector("#result-heading").textContent = `找到 ${results.length} 筆結果`;
  const grid = document.querySelector("#result-grid");
  grid.replaceChildren();
  document.querySelector("#result-message").replaceChildren();
  if (!results.length) {
    renderMessage("目前沒有找到符合條件的結果，試著減少一些篩選條件。");
    return;
  }
  for (const { counselor, clinic } of results) {
    const card = element("article", "result-card");
    card.append(element("h3", "", counselor.name), element("p", "", clinic.name));
    const credentials = [counselor.gender, counselor.license_type].filter(Boolean).join(" · ");
    if (credentials) card.append(element("p", "detail", credentials));
    for (const value of [clinic.district, clinic.address, clinic.phone]) {
      if (value) card.append(element("p", "detail", value));
    }
    if (clinic.website) {
      try {
        const url = new URL(clinic.website);
        if (["https:", "http:"].includes(url.protocol)) {
          const link = element("a", "detail", "諮商所網站");
          link.href = url.href;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          card.append(link);
        }
      } catch { /* Invalid optional website is omitted. */ }
    }
    grid.append(card);
  }
}

async function search() {
  closeDropdowns();
  currentRequest?.abort();
  const request = new AbortController();
  currentRequest = request;
  const button = document.querySelector("#search-button");
  const section = document.querySelector(".results");
  button.disabled = true;
  section.setAttribute("aria-busy", "true");
  renderLoading();
  try {
    const params = buildSearchParams();
    const results = await fetchJSON(`/api/searchbar${params.size ? `?${params}` : ""}`, request.signal);
    if (currentRequest === request) renderResults(results);
  } catch (error) {
    if (error.name !== "AbortError" && currentRequest === request) {
      document.querySelector("#result-heading").textContent = "無法取得搜尋結果";
      document.querySelector("#result-grid").replaceChildren();
      renderMessage("搜尋時發生錯誤，請稍後再試。", true);
    }
  } finally {
    if (currentRequest === request) {
      section.setAttribute("aria-busy", "false");
      button.disabled = false;
    }
  }
}

async function initialize() {
  document.querySelector("#search-panel").addEventListener("submit", event => {
    event.preventDefault();
    search();
  });
  document.querySelector("#clear").addEventListener("click", () => {
    for (const filter of filters.values()) filter.selected.clear();
    updateSelections();
    search();
  });
  document.addEventListener("click", event => {
    if (!event.target.closest(".filter")) closeDropdowns();
  });
  await Promise.all(filterDefinitions.map(definition => loadOptions(createFilter(definition))));
  await search();
}

initialize();
