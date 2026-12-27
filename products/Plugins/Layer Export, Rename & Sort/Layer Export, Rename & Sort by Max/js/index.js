const AUTO_REFRESH_MS = 500;
const SLIDER_INPUT_RENDER_DEBOUNCE_MS = 120;
const MESSAGE_SELECT_FILE_TYPE = "Please select at least one file type.";
const PANEL_SETTINGS_STORAGE_KEY = "saveAsLayerName.panelSettings.v3";
const DEFAULT_RENAME_START = "1";
const DEFAULT_RENAME_STEP = "1";
const DEFAULT_RENAME_DIGITS = "2";

// Runtime State
let previewTimer = null;
let sliderInputTimer = null;
let lastSignature = "";
const lastRenamePreviewTexts = {};
let isExporting = false;
let isCommandRunning = false;
let runtimeCache = null;

// Slider + Format Helpers
function roundToStep(value, min, max, step) {
  let result = Number(value || 0);
  const floorMin = Number(min || 0);
  const ceilMax = Number(max || 100);
  const unit = Number(step || 1);

  if (unit > 0) {
    result = Math.round(result / unit) * unit;
  }
  if (result < floorMin) {
    result = floorMin;
  }
  if (result > ceilMax) {
    result = ceilMax;
  }

  return result;
}

function setMetricLabel(valueId, labelPrefix, value) {
  const element = getElement(valueId);
  if (element) {
    element.textContent = labelPrefix + ": " + value;
  }
}

function normalizeSlider(id, valueId, labelPrefix) {
  const slider = getElement(id);
  const nextValue = roundToStep(slider.value, slider.min, slider.max, slider.step || 1);
  slider.value = nextValue;
  setMetricLabel(valueId, labelPrefix, nextValue);
  if (typeof syncSharedSliderByInputId === "function") {
    syncSharedSliderByInputId(id);
  }
  return nextValue;
}

function getRoundedSliderValue(id) {
  const slider = getElement(id);
  if (!slider) {
    return 0;
  }

  return roundToStep(slider.value, slider.min, slider.max, slider.step || 1);
}

function sanitizeName(value) {
  return String(value || "").replace(/[\\/:*?"<>|]/g, "_");
}

function getIndexedItems(collection) {
  const result = [];
  if (!collection || typeof collection.length !== "number") {
    return result;
  }

  for (let index = 0; index < collection.length; index += 1) {
    if (collection[index]) {
      result.push(collection[index]);
    }
  }

  return result;
}

function getOrderedLayersTopToBottom(doc) {
  // In this Photoshop panel, activeLayers comes back bottom-to-top,
  // so we reverse it once and reuse the same order everywhere else.
  return getIndexedItems(doc && doc.activeLayers).reverse();
}

function collectAllRenameableLayersTopToBottom(container, result) {
  const layers = getIndexedItems(container && container.layers);
  for (let index = 0; index < layers.length; index += 1) {
    const layer = layers[index];
    const childLayers = getIndexedItems(layer && layer.layers);
    if (childLayers.length) {
      collectAllRenameableLayersTopToBottom(layer, result);
    } else {
      result.push(layer);
    }
  }
}

function getAllRenameableLayersTopToBottom(doc) {
  const result = [];
  collectAllRenameableLayersTopToBottom(doc, result);
  return result.length ? result : getOrderedLayersTopToBottom(doc);
}

function shouldRenameAllLayers() {
  const checkbox = getElement("renameAllLayersCheckbox");
  return !!(checkbox && checkbox.checked);
}

function getRenameTargetLayers(doc) {
  return shouldRenameAllLayers()
    ? getAllRenameableLayersTopToBottom(doc)
    : getOrderedLayersTopToBottom(doc);
}

function getSortScopeValue() {
  if (getElement("sortScopeRecursive").checked) {
    return "recursive";
  }
  if (getElement("sortScopeWithinGroup").checked) {
    return "within-group";
  }
  return "top-level";
}

function getSortOrderValue() {
  return getSelectValue("sortOrder", ["az", "za"], "az");
}

function getRenameModeValue() {
  return getSelectValue("renameMode", ["sequence", "affix", "replace"], "sequence");
}

// Rename shows one mode at a time: its fields, its preview and its action buttons
function syncRenameModePanels() {
  const mode = getRenameModeValue();
  const parts = Array.prototype.slice.call(document.querySelectorAll("[data-rename-mode]") || []);
  for (let index = 0; index < parts.length; index += 1) {
    parts[index].classList.toggle("is-hidden", parts[index].getAttribute("data-rename-mode") !== mode);
  }
}

function isSortDescending() {
  return getSortOrderValue() === "za";
}

function isGroupLayer(layer) {
  return !!(layer && layer.layers && typeof layer.layers.length === "number");
}

function getSortableLayers(collection) {
  const layers = getIndexedItems(collection);
  const result = [];

  for (let index = 0; index < layers.length; index += 1) {
    if (!layers[index].isBackgroundLayer) {
      result.push(layers[index]);
    }
  }

  return result;
}

function getSelectedGroupLayer(doc) {
  const selectedLayers = getIndexedItems(doc && doc.activeLayers);
  if (selectedLayers.length !== 1) {
    return null;
  }

  return isGroupLayer(selectedLayers[0]) ? selectedLayers[0] : null;
}

// Natural sort key: "Layer 10" -> [[Infinity, "layer "], [10, ""]], so 2 sorts before 10
function getNaturalSortKey(name) {
  const parts = [];
  String(name || "").replace(/(\d+)|(\D+)/g, function (_, numericPart, textPart) {
    parts.push([
      numericPart != null ? parseInt(numericPart, 10) : Infinity,
      (textPart || "").toLowerCase()
    ]);
  });
  return parts;
}

function compareNaturalSortKeys(leftKey, rightKey) {
  const maxLength = Math.max(leftKey.length, rightKey.length);
  for (let index = 0; index < maxLength; index += 1) {
    const left = leftKey[index] || [Infinity, ""];
    const right = rightKey[index] || [Infinity, ""];

    if (left[0] !== right[0]) {
      return left[0] - right[0];
    }

    if (left[1] !== right[1]) {
      return left[1] < right[1] ? -1 : 1;
    }
  }

  return 0;
}

// Positions in values that form the longest increasing run (patience sorting, n log n)
function getLongestIncreasingPositions(values) {
  const tails = [];
  const previous = [];
  for (let index = 0; index < values.length; index += 1) {
    let low = 0;
    let high = tails.length;
    while (low < high) {
      const middle = (low + high) >> 1;
      if (values[tails[middle]] < values[index]) {
        low = middle + 1;
      } else {
        high = middle;
      }
    }
    previous[index] = low > 0 ? tails[low - 1] : -1;
    tails[low] = index;
  }

  const positions = {};
  for (let index = tails.length ? tails[tails.length - 1] : -1; index >= 0; index = previous[index]) {
    positions[index] = true;
  }
  return positions;
}

// Every move is a real Photoshop command, so layers in keepInPlace stay put and every other layer
// is moved, bottom to top, directly above the layer that follows it in the sorted order
function moveLayersIntoOrder(sortedEntries, keepInPlace) {
  for (let index = sortedEntries.length - 1; index >= 0; index -= 1) {
    if (keepInPlace[index]) {
      continue;
    }
    if (index === sortedEntries.length - 1) {
      sortedEntries[index].layer.sendToBack();
    } else {
      sortedEntries[index].layer.moveAbove(sortedEntries[index + 1].layer);
    }
  }
}

// container is the document or a group. Names are read from Photoshop once per layer, and the longest run
// already in sorted order stays where it is, so a sorted document needs no moves at all.
function sortLayerCollectionByName(container, descending, recursive) {
  const entries = getSortableLayers(container.layers).map(function (layer, index) {
    return { layer: layer, id: layer.id, key: getNaturalSortKey(layer.name), currentIndex: index };
  });
  if (!entries.length) {
    return;
  }

  if (recursive) {
    for (let index = 0; index < entries.length; index += 1) {
      if (isGroupLayer(entries[index].layer)) {
        sortLayerCollectionByName(entries[index].layer, descending, true);
      }
    }
  }

  const sortedEntries = entries.slice().sort(function (left, right) {
    const comparison = compareNaturalSortKeys(left.key, right.key);
    return descending ? -comparison : comparison;
  });
  const sortedIds = sortedEntries.map(function (entry) {
    return entry.id;
  }).join(",");

  moveLayersIntoOrder(sortedEntries, getLongestIncreasingPositions(sortedEntries.map(function (entry) {
    return entry.currentIndex;
  })));

  // Keeping layers in place relies on layers[0] being the top layer; if the result is off, move every layer
  const resultIds = getSortableLayers(container.layers).map(function (layer) {
    return layer.id;
  }).join(",");
  if (resultIds !== sortedIds) {
    moveLayersIntoOrder(sortedEntries, {});
  }
}

function getTextInputValue(id, fallbackValue) {
  const control = getElement(id);
  const value = control ? String(control.value || "") : "";
  if (value) {
    return value;
  }
  return fallbackValue || "";
}

function parseIntegerInput(id, fallbackValue) {
  const control = getElement(id);
  const parsedValue = parseInt(control ? control.value : "", 10);
  return Number.isFinite(parsedValue) ? parsedValue : fallbackValue;
}

function formatSequenceNumber(value, digits) {
  const numberText = String(value);
  const width = Math.max(1, parseInt(digits, 10) || 1);

  if (value < 0) {
    return "-" + String(Math.abs(value)).padStart(width, "0");
  }

  return numberText.padStart(width, "0");
}

function getSelectValue(id, allowedValues, fallbackValue) {
  const control = getElement(id);
  const currentValue = control ? String(control.getAttribute("data-value") || "") : "";
  return allowedValues.indexOf(currentValue) >= 0 ? currentValue : fallbackValue;
}

function setModeButtonValue(id, nextValue) {
  setSharedSegmentValue(getElement(id), nextValue, false);
}

function getWebPMode() {
  return getSelectValue("webpMode", ["lossless", "lossy"], "lossy");
}

function getPsdMode() {
  return getSelectValue("psdMode", ["flattened", "layers"], "flattened");
}

function getTiffCompression() {
  return getSelectValue("tiffCompression", ["lzw", "none"], "lzw");
}

function getBmpDepth() {
  return getSelectValue("bmpDepth", ["24", "32"], "24");
}

function updateWebPMode() {
  const isLossy = getWebPMode() === "lossy";
  const slider = getElement("webpQuality");
  const valueLabel = getElement("webpQualityValue");

  slider.disabled = !isLossy;
  if (typeof syncSharedSliderByInputId === "function") {
    syncSharedSliderByInputId("webpQuality");
  }
  if (isLossy) {
    normalizeSlider("webpQuality", "webpQualityValue", "Quality");
  } else {
    valueLabel.textContent = "Quality: Lossless";
  }
}

function updateBmpDepth() {
  const alphaCheckbox = getElement("bmpAlphaChannels");
  const depth = getBmpDepth();
  const allowAlpha = depth === "32";

  if (!allowAlpha) {
    alphaCheckbox.checked = false;
  }

  alphaCheckbox.disabled = !allowAlpha;
}

// 6 cards: 2x3 when narrow, 3x2 when there is room, 1x6 when every card fits its minimum width
const FORMAT_CARD_MIN_WIDTH = 103;

function syncFileTypeGridColumns() {
  const grid = document.querySelector(".filetype-grid");
  const width = grid ? grid.clientWidth : 0;
  if (!width) {
    return;
  }

  const columns = width >= FORMAT_CARD_MIN_WIDTH * 6 ? 6 : (width >= FORMAT_CARD_MIN_WIDTH * 3 ? 3 : 2);
  grid.classList.toggle("is-cols-3", columns === 3);
  grid.classList.toggle("is-cols-6", columns === 6);
}

function handleFormatEnabledChange(checkboxId) {
  if (checkboxId === "webpEnabled") {
    updateWebPMode();
  }
  savePanelSettings();
  renderPreview();
}

// Settings Persistence
function getPanelSettingsStorage() {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      return window.localStorage;
    }
  } catch (error) {}

  return null;
}

function collectPersistedPanelSettings() {
  const settings = {
    jpgEnabled: !!getElement("jpgEnabled").checked,
    jpgQuality: getRoundedSliderValue("jpgQuality"),
    pngEnabled: !!getElement("pngEnabled").checked,
    pngCompression: getRoundedSliderValue("pngCompression"),
    webpEnabled: !!getElement("webpEnabled").checked,
    webpMode: getWebPMode(),
    webpQuality: getRoundedSliderValue("webpQuality"),
    psdEnabled: !!getElement("psdEnabled").checked,
    psdMode: getPsdMode(),
    psdMaxCompatibility: !!getElement("psdMaxCompatibility").checked,
    tiffEnabled: !!getElement("tiffEnabled").checked,
    tiffCompression: getTiffCompression(),
    tiffTransparency: !!getElement("tiffTransparency").checked,
    bmpEnabled: !!getElement("bmpEnabled").checked,
    bmpDepth: getBmpDepth(),
    bmpAlphaChannels: !!getElement("bmpAlphaChannels").checked,
    activeMainTab: getActiveSharedTabValue("mainPanelTabs"),
    renameMode: getRenameModeValue(),
    prefix: getElement("prefixInput").value || "",
    suffix: getElement("suffixInput").value || "",
    outputFolderPath: getLocationInputValue(),
    smartObjectOriginal: !!getElement("smartObjectOriginalCheckbox").checked,
    sortScope: getSortScopeValue(),
    sortOrder: getSortOrderValue(),
    renameAllLayers: shouldRenameAllLayers(),
    renameBaseName: getElement("renameBaseNameInput").value || "",
    renameStart: getElement("renameStartInput").value || "",
    renameStep: getElement("renameStepInput").value || "",
    renameDigits: getElement("renameDigitsInput").value || "",
    renameLayerPrefix: getElement("renameLayerPrefixInput").value || "",
    renameLayerSuffix: getElement("renameLayerSuffixInput").value || "",
    removeTarget: getElement("removeTargetInput").value || "",
    replaceWith: getElement("replaceWithInput").value || ""
  };

  if (typeof collectMineTabPersistedSettings === "function") {
    const mineSettings = collectMineTabPersistedSettings();
    if (mineSettings && typeof mineSettings === "object") {
      Object.assign(settings, mineSettings);
    }
  }

  return settings;
}

function savePanelSettings() {
  const storage = getPanelSettingsStorage();
  if (!storage) {
    return;
  }

  try {
    storage.setItem(PANEL_SETTINGS_STORAGE_KEY, JSON.stringify(collectPersistedPanelSettings()));
  } catch (error) {}
}

function loadPanelSettings() {
  const storage = getPanelSettingsStorage();
  if (!storage) {
    return null;
  }

  try {
    const rawValue = storage.getItem(PANEL_SETTINGS_STORAGE_KEY);
    if (!rawValue) {
      return null;
    }

    const parsed = JSON.parse(rawValue);
    if (!parsed || typeof parsed !== "object") {
      return null;
    }

    return parsed;
  } catch (error) {
    return null;
  }
}

function applySavedPanelSettings() {
  const savedSettings = loadPanelSettings();
  if (!savedSettings) {
    return;
  }

  if (typeof savedSettings.jpgEnabled === "boolean") {
    getElement("jpgEnabled").checked = savedSettings.jpgEnabled;
  }
  if (typeof savedSettings.jpgQuality === "number") {
    getElement("jpgQuality").value = savedSettings.jpgQuality;
  }
  if (typeof savedSettings.pngEnabled === "boolean") {
    getElement("pngEnabled").checked = savedSettings.pngEnabled;
  }
  if (typeof savedSettings.pngCompression === "number") {
    getElement("pngCompression").value = savedSettings.pngCompression;
  }
  if (typeof savedSettings.webpEnabled === "boolean") {
    getElement("webpEnabled").checked = savedSettings.webpEnabled;
  }
  if (savedSettings.webpMode === "lossless" || savedSettings.webpMode === "lossy") {
    setModeButtonValue("webpMode", savedSettings.webpMode);
  }
  if (typeof savedSettings.webpQuality === "number") {
    getElement("webpQuality").value = savedSettings.webpQuality;
  }
  if (typeof savedSettings.psdEnabled === "boolean") {
    getElement("psdEnabled").checked = savedSettings.psdEnabled;
  }
  if (savedSettings.psdMode === "flattened" || savedSettings.psdMode === "layers") {
    setModeButtonValue("psdMode", savedSettings.psdMode);
  }
  if (typeof savedSettings.psdMaxCompatibility === "boolean") {
    getElement("psdMaxCompatibility").checked = savedSettings.psdMaxCompatibility;
  }
  if (typeof savedSettings.tiffEnabled === "boolean") {
    getElement("tiffEnabled").checked = savedSettings.tiffEnabled;
  }
  if (savedSettings.tiffCompression === "lzw" || savedSettings.tiffCompression === "none") {
    setModeButtonValue("tiffCompression", savedSettings.tiffCompression);
  }
  if (typeof savedSettings.tiffTransparency === "boolean") {
    getElement("tiffTransparency").checked = savedSettings.tiffTransparency;
  }
  if (typeof savedSettings.bmpEnabled === "boolean") {
    getElement("bmpEnabled").checked = savedSettings.bmpEnabled;
  }
  if (savedSettings.bmpDepth === "24" || savedSettings.bmpDepth === "32") {
    setModeButtonValue("bmpDepth", savedSettings.bmpDepth);
  }
  if (typeof savedSettings.bmpAlphaChannels === "boolean") {
    getElement("bmpAlphaChannels").checked = savedSettings.bmpAlphaChannels;
  }
  if (typeof applyMineTabSavedSettings === "function") {
    applyMineTabSavedSettings(savedSettings);
  }
  // Settings saved before the tab layout use "tools"; syncSharedTabGroup falls back to the first tab
  syncSharedTabGroup("mainPanelTabs", savedSettings.activeMainTab || "export");
  if (savedSettings.renameMode === "sequence" || savedSettings.renameMode === "affix" || savedSettings.renameMode === "replace") {
    setModeButtonValue("renameMode", savedSettings.renameMode);
  }
  if (typeof savedSettings.prefix === "string") {
    getElement("prefixInput").value = savedSettings.prefix;
  }
  if (typeof savedSettings.suffix === "string") {
    getElement("suffixInput").value = savedSettings.suffix;
  }
  if (typeof savedSettings.outputFolderPath === "string") {
    setLocationInputValue(savedSettings.outputFolderPath);
  }
  if (typeof savedSettings.smartObjectOriginal === "boolean") {
    getElement("smartObjectOriginalCheckbox").checked = savedSettings.smartObjectOriginal;
  }
  getElement("sortScopeRecursive").checked = savedSettings.sortScope === "recursive";
  getElement("sortScopeWithinGroup").checked = savedSettings.sortScope === "within-group";
  getElement("sortScopeTopLevel").checked = savedSettings.sortScope !== "recursive" && savedSettings.sortScope !== "within-group";
  setModeButtonValue("sortOrder", savedSettings.sortOrder === "za" ? "za" : "az");
  if (typeof savedSettings.renameAllLayers === "boolean") {
    getElement("renameAllLayersCheckbox").checked = savedSettings.renameAllLayers;
  }
  if (typeof savedSettings.renameBaseName === "string") {
    getElement("renameBaseNameInput").value = savedSettings.renameBaseName;
  }
  if (typeof savedSettings.renameStart === "string") {
    getElement("renameStartInput").value = savedSettings.renameStart || DEFAULT_RENAME_START;
  }
  if (typeof savedSettings.renameStep === "string") {
    getElement("renameStepInput").value = savedSettings.renameStep || DEFAULT_RENAME_STEP;
  }
  if (typeof savedSettings.renameDigits === "string") {
    getElement("renameDigitsInput").value = savedSettings.renameDigits || DEFAULT_RENAME_DIGITS;
  }
  if (typeof savedSettings.renameLayerPrefix === "string") {
    getElement("renameLayerPrefixInput").value = savedSettings.renameLayerPrefix;
  }
  if (typeof savedSettings.renameLayerSuffix === "string") {
    getElement("renameLayerSuffixInput").value = savedSettings.renameLayerSuffix;
  }
  if (typeof savedSettings.removeTarget === "string") {
    getElement("removeTargetInput").value = savedSettings.removeTarget;
  }
  if (typeof savedSettings.replaceWith === "string") {
    getElement("replaceWithInput").value = savedSettings.replaceWith;
  }
}

// Runtime + Preview
function getRuntime() {
  if (runtimeCache) {
    return runtimeCache;
  }

  if (typeof window.require === "function") {
    try {
      const photoshop = window.require("photoshop");
      const uxp = window.require("uxp");
      if (photoshop && photoshop.app && uxp && uxp.storage && uxp.storage.localFileSystem) {
        runtimeCache = {
          mode: "photoshop",
          photoshop: photoshop,
          app: photoshop.app,
          action: photoshop.action,
          core: photoshop.core,
          constants: photoshop.constants || {},
          fs: uxp.storage.localFileSystem,
          shell: uxp.shell || null
        };
        return runtimeCache;
      }
    } catch (error) {}
  }

  runtimeCache = {
    mode: "browser",
    shell: {
      openExternal: async function (url) {
        if (typeof window !== "undefined" && typeof window.open === "function") {
          window.open(url, "_blank");
        }
      }
    },
    fs: {
      getFolder: async function () {
        return { nativePath: "D:\\Preview\\Custom Export", name: "Custom Export", isFolder: true };
      }
    },
    app: {
      documents: [{}],
      activeDocument: {
        title: "BOX.psd",
        path: "D:\\Preview\\BOX.psd",
        activeLayers: [
          { name: "Guerlain - Aqua Allegoria Forte Rosa Rossa EDP_075_Fem", visible: true },
          { name: "Guerlain - Aqua Allegoria Forte Mandarine Basilic EDP_075_Fem", visible: true, kind: "smartObject" },
          { name: "Guerlain - Aqua Allegoria Forte Florabloom EDP_075_Fem", visible: true },
          { name: "Guerlain - Aqua Allegoria Nerolia Vetiver EDT_125_Uni", visible: true }
        ]
      }
    }
  };

  return runtimeCache;
}

function isLocalNativePath(pathValue) {
  if (typeof pathValue !== "string" || !pathValue) {
    return false;
  }

  return /^[A-Za-z]:[\\/]/.test(pathValue) || pathValue.indexOf("/") === 0;
}

function nativePathToFileUrl(nativePath) {
  const normalized = String(nativePath || "").replace(/\\/g, "/").replace(/\/+/g, "/");
  if (!normalized) {
    return "";
  }

  if (/^[A-Za-z]:\//.test(normalized)) {
    return "file:/" + encodeURI(normalized);
  }

  if (normalized.indexOf("/") === 0) {
    return "file:" + encodeURI(normalized);
  }

  return "file:/" + encodeURI(normalized);
}

function joinNativePath(folderPath, fileName) {
  const separator = folderPath.indexOf("\\") >= 0 ? "\\" : "/";
  return String(folderPath || "").replace(/[\\/]+$/, "") + separator + fileName;
}

function getDocumentOutputFolderPath(doc) {
  const sourcePath = String((doc && doc.path) || "");
  if (!isLocalNativePath(sourcePath)) {
    return "";
  }

  const trimmedPath = sourcePath.replace(/[\\/]+$/, "");
  const docTitle = String((doc && doc.title) || "").replace(/[\\/]/g, "");
  const lowerPath = trimmedPath.toLowerCase();
  const lowerTitle = docTitle.toLowerCase();

  if (lowerTitle && (lowerPath.endsWith("\\" + lowerTitle) || lowerPath.endsWith("/" + lowerTitle))) {
    return trimmedPath.slice(0, trimmedPath.length - docTitle.length).replace(/[\\/]+$/, "");
  }

  const lastSeparator = Math.max(trimmedPath.lastIndexOf("\\"), trimmedPath.lastIndexOf("/"));
  const tail = lastSeparator >= 0 ? trimmedPath.slice(lastSeparator + 1) : trimmedPath;

  if (/\.[A-Za-z0-9]{2,5}$/.test(tail)) {
    return lastSeparator >= 0 ? trimmedPath.slice(0, lastSeparator) : "";
  }

  return trimmedPath;
}

function getLocationInputValue() {
  const input = getElement("locationInput");
  return input ? String(input.value || "").trim() : "";
}

function setLocationInputValue(value) {
  getElement("locationInput").value = value || "";
}

function getResolvedOutputFolderPath(doc) {
  const manualValue = getLocationInputValue();
  if (manualValue) {
    return manualValue;
  }
  return getDocumentOutputFolderPath(doc);
}

function getEffectiveOutputFolderPath(doc, settings) {
  const manualValue = settings && typeof settings.outputFolderPath === "string"
    ? settings.outputFolderPath.trim()
    : "";

  if (manualValue) {
    return manualValue;
  }

  const inputValue = getLocationInputValue();
  if (inputValue) {
    return inputValue;
  }

  return getDocumentOutputFolderPath(doc);
}

function getFormatDescriptions(settings) {
  const formats = [];

  if (settings.jpgEnabled) {
    formats.push("JPG q=" + settings.jpgQuality);
  }
  if (settings.pngEnabled) {
    formats.push("PNG c=" + settings.pngCompression);
  }
  if (settings.webpEnabled) {
    formats.push(settings.webpMode === "lossy"
      ? "WebP lossy q=" + settings.webpQuality
      : "WebP lossless");
  }
  if (settings.psdEnabled) {
    formats.push("PSD " + (settings.psdMode === "layers" ? "layers" : "flat"));
  }
  if (settings.tiffEnabled) {
    formats.push("TIFF " + (settings.tiffCompression === "lzw" ? "LZW" : "none"));
  }
  if (settings.bmpEnabled) {
    formats.push("BMP " + settings.bmpDepth + "-bit" + (settings.bmpAlphaChannels ? " alpha" : ""));
  }

  return formats;
}

function collectSettings() {
  const bmpDepth = getBmpDepth();
  const bmpAlphaChannels = bmpDepth === "32" && !!getElement("bmpAlphaChannels").checked;

  return {
    jpgEnabled: !!getElement("jpgEnabled").checked,
    jpgQuality: normalizeSlider("jpgQuality", "jpgQualityValue", "Quality"),
    pngEnabled: !!getElement("pngEnabled").checked,
    pngCompression: normalizeSlider("pngCompression", "pngCompressionValue", "Compression"),
    webpEnabled: !!getElement("webpEnabled").checked,
    webpMode: getWebPMode(),
    webpQuality: getWebPMode() === "lossy" ? normalizeSlider("webpQuality", "webpQualityValue", "Quality") : null,
    psdEnabled: !!getElement("psdEnabled").checked,
    psdMode: getPsdMode(),
    psdMaxCompatibility: !!getElement("psdMaxCompatibility").checked,
    tiffEnabled: !!getElement("tiffEnabled").checked,
    tiffCompression: getTiffCompression(),
    tiffTransparency: !!getElement("tiffTransparency").checked,
    bmpEnabled: !!getElement("bmpEnabled").checked,
    bmpDepth: bmpDepth,
    bmpAlphaChannels: bmpAlphaChannels,
    prefix: getElement("prefixInput").value || "",
    suffix: getElement("suffixInput").value || "",
    outputFolderPath: getLocationInputValue(),
    smartObjectOriginal: !!getElement("smartObjectOriginalCheckbox").checked
  };
}

// Rename Helpers
function collectRenameSettings() {
  return {
    renameAllLayers: shouldRenameAllLayers(),
    baseName: getTextInputValue("renameBaseNameInput", ""),
    start: parseIntegerInput("renameStartInput", 1),
    step: parseIntegerInput("renameStepInput", 1),
    digits: Math.max(1, parseIntegerInput("renameDigitsInput", 1)),
    prefix: getTextInputValue("renameLayerPrefixInput", ""),
    suffix: getTextInputValue("renameLayerSuffixInput", ""),
    target: getTextInputValue("removeTargetInput", ""),
    replaceWith: getTextInputValue("replaceWithInput", "")
  };
}

// One name rule per rename mode, shared by the previews and the rename actions so both always match
function getRenameNameBuilders(settings) {
  return {
    sequence: function (name, index) {
      return (settings.baseName || name) + formatSequenceNumber(settings.start + index * settings.step, settings.digits);
    },
    affix: function (name) {
      return settings.prefix + name + settings.suffix;
    },
    replace: function (name) {
      return settings.target ? name.split(settings.target).join(settings.replaceWith) : name;
    }
  };
}

function renameLayersWith(targetLayers, buildName) {
  for (let index = 0; index < targetLayers.length; index += 1) {
    targetLayers[index].name = buildName(String(targetLayers[index].name || ""), index);
  }
}

// Previews list the same layers the rename buttons will change, including "Rename all layers"
function renderRenamePreviews() {
  const app = getRuntime().app;
  const settings = collectRenameSettings();
  const builders = getRenameNameBuilders(settings);
  const targetLayers = app.documents.length ? getRenameTargetLayers(app.activeDocument) : [];
  let emptyMessage = "No layers selected.";
  if (!app.documents.length) {
    emptyMessage = "No document is open.";
  } else if (settings.renameAllLayers) {
    emptyMessage = "No renamable layers found in the current document.";
  }

  const previews = { sequence: "renameLayersPreview", affix: "prefixSuffixPreview", replace: "removeReplacePreview" };
  Object.keys(previews).forEach(function (mode) {
    const lines = targetLayers.map(function (layer, index) {
      return (index + 1) + ". " + builders[mode](String(layer.name || ""), index);
    });
    const text = lines.length ? lines.join("\n") : emptyMessage;
    lastRenamePreviewTexts[mode] = renderSharedPreview(previews[mode], text, text, lastRenamePreviewTexts[mode]);
  });
}

function collectPreviewData() {
  const runtime = getRuntime();
  const app = runtime.app;
  const settings = collectSettings();

  if (!app.documents.length) {
    return {
      signature: JSON.stringify({ mode: runtime.mode, state: "no-document", settings: settings }),
      preview: "No document is open."
    };
  }

  const doc = app.activeDocument;
  const orderedLayers = getOrderedLayersTopToBottom(doc);
  const outputFolderPath = getResolvedOutputFolderPath(doc);

  if (!orderedLayers.length) {
    return {
      signature: JSON.stringify({ mode: runtime.mode, state: "no-layers", title: doc.title || "", outputFolderPath: outputFolderPath, settings: settings }),
      preview: "No layers selected."
    };
  }

  const lines = [];
  const formats = getFormatDescriptions(settings);
  lines.push("Document: " + (doc.title || "(untitled)"));
  lines.push("Selected layers: " + orderedLayers.length);
  lines.push("Formats: " + (formats.length ? formats.join(", ") : "(none)"));
  if (outputFolderPath) {
    lines.push("Output folder: " + outputFolderPath);
  }
  lines.push("");

  const layerNames = [];
  for (let index = 0; index < orderedLayers.length; index += 1) {
    const layer = orderedLayers[index];
    const exportName = sanitizeName(settings.prefix + layer.name + settings.suffix);
    const isOriginalSize = settings.smartObjectOriginal && layer.kind === "smartObject";
    layerNames.push(layer.name + (isOriginalSize ? "|original" : ""));
    lines.push((index + 1) + ". " + exportName + (isOriginalSize ? "  (smart object, original size)" : ""));
  }

  return {
    signature: JSON.stringify({
      mode: runtime.mode,
      title: doc.title || "",
      path: doc.path || "",
      outputFolderPath: outputFolderPath,
      settings: settings,
      layers: layerNames
    }),
    preview: lines.join("\n")
  };
}

function renderPreview() {
  syncSharedChoiceControls();
  syncSharedFields();
  syncFileTypeGridColumns();
  if (isExporting || isCommandRunning) {
    return;
  }

  try {
    renderRenamePreviews();

    const data = collectPreviewData();
    lastSignature = renderSharedPreview("selectionPreview", data.preview, data.signature, lastSignature);
  } catch (error) {
    const selectionPreview = getElement("selectionPreview");
    if (selectionPreview) {
      selectionPreview.textContent = "Photoshop is busy or no document is open.";
    }
    const renameLayersPreview = getElement("renameLayersPreview");
    if (renameLayersPreview) {
      renameLayersPreview.textContent = "Photoshop is busy or no document is open.";
    }
  }
}

function clearSliderInputTimer() {
  if (sliderInputTimer) {
    clearTimeout(sliderInputTimer);
    sliderInputTimer = null;
  }
}

function scheduleSliderPreviewRefresh() {
  clearSliderInputTimer();
  sliderInputTimer = setTimeout(function () {
    sliderInputTimer = null;
    savePanelSettings();
    renderPreview();
  }, SLIDER_INPUT_RENDER_DEBOUNCE_MS);
}

function startAutoRefresh() {
  if (previewTimer) {
    clearInterval(previewTimer);
  }

  previewTimer = setInterval(renderPreview, AUTO_REFRESH_MS);
}

// The preview refresh reads layers from Photoshop every 500 ms; pause it while a command is changing them
async function runWithPreviewPaused(task) {
  isCommandRunning = true;
  try {
    return await task();
  } finally {
    isCommandRunning = false;
  }
}

// Shared Popup / Info
function updateButtonState() {
  const button = getElement("exportBtn");
  setSharedButtonDisabled(button, isExporting);
  button.textContent = isExporting ? "Exporting..." : "Export";
}

function formatError(error) {
  if (!error) {
    return "Unknown error.";
  }

  if (typeof error === "string") {
    return error;
  }

  if (error.message) {
    return error.message;
  }

  return String(error);
}

// Runs actionFn as one named history step; inside executeAsModal only
async function runWithSuspendedHistory(executionContext, doc, commandName, actionFn) {
  const hostControl = executionContext && executionContext.hostControl;
  if (!hostControl || typeof hostControl.suspendHistory !== "function" || typeof hostControl.resumeHistory !== "function") {
    await actionFn();
    return;
  }

  const suspensionID = await hostControl.suspendHistory({
    documentID: doc.id,
    name: commandName
  });

  try {
    await actionFn();
  } catch (error) {
    await hostControl.resumeHistory(suspensionID, false);
    throw error;
  }

  suspensionID.finalName = commandName;
  await hostControl.resumeHistory(suspensionID);
}

async function showPopupMessage(runtime, message) {
  if (runtime && runtime.mode === "photoshop" && runtime.core && typeof runtime.core.showAlert === "function") {
    await runtime.core.showAlert({ message: message });
    return;
  }

  if (typeof alert === "function") {
    alert(message);
  }
}

async function handleExportMenuInfoClick() {
  const dialogMessage = getElement("exportInfoDialogMessage");
  if (dialogMessage) {
    dialogMessage.textContent = [
    "How it works:",
    "1. Uses the currently selected layers.",
    "2. Hides all selected layers once.",
    "3. Shows one selected layer at a time.",
    "4. Exports the visible result using the enabled file types.",
    "5. Hides that layer again, then continues to the next one.",
    "6. Restores every selected layer's original visibility at the end.",
    "",
    "Notes:",
    "- File names use Prefix + Layer Name + Suffix.",
    "- Export Location uses the current document folder unless you change it.",
    "- Unsaved documents need an Export Location before exporting.",
    "- Layers that are not selected are not hidden automatically, so visible unselected layers can still appear in the export.",
    "- With \"Smart objects at original size\" on, each selected smart object is opened with Edit Contents and saved at its own size, exactly as its contents look. Other layers export as usual. Vector and camera RAW smart objects are skipped."
    ].join("\n");
  }

  await showSharedModalDialog("exportInfoDialog");
}

// Export Helpers
function ensureExportableState(runtime, doc, selectedLayers, settings) {
  if (runtime.mode !== "photoshop") {
    throw new Error("Exporting files only works inside the Photoshop panel.");
  }

  if (!selectedLayers.length) {
    throw new Error("Select at least one layer before exporting.");
  }

  if (!settings.jpgEnabled &&
      !settings.pngEnabled &&
      !settings.webpEnabled &&
      !settings.psdEnabled &&
      !settings.tiffEnabled &&
      !settings.bmpEnabled) {
    throw new Error(MESSAGE_SELECT_FILE_TYPE);
  }

  const outputFolderPath = getEffectiveOutputFolderPath(doc, settings);
  if (!outputFolderPath) {
    throw new Error("Save the PSD locally or choose an export location first.");
  }

  return outputFolderPath;
}

// Photoshop 24.2+ opens any folder by path. Older versions only reach folders the user picked,
// so those are remembered with a persistent token per folder path.
const FOLDER_TOKENS_STORAGE_KEY = "saveAsLayerName.folderTokens.v1";

function getFolderTokenKey(nativePath) {
  return String(nativePath || "").replace(/\//g, "\\").replace(/\\+$/, "").toLowerCase();
}

function readFolderTokens() {
  const storage = getPanelSettingsStorage();
  try {
    const tokens = storage ? JSON.parse(storage.getItem(FOLDER_TOKENS_STORAGE_KEY) || "{}") : {};
    return tokens && typeof tokens === "object" ? tokens : {};
  } catch (error) {
    return {};
  }
}

async function rememberFolderToken(fs, folderEntry) {
  const storage = getPanelSettingsStorage();
  if (!storage || !folderEntry || typeof fs.createPersistentToken !== "function") {
    return;
  }

  try {
    const tokens = readFolderTokens();
    tokens[getFolderTokenKey(folderEntry.nativePath)] = await fs.createPersistentToken(folderEntry);
    storage.setItem(FOLDER_TOKENS_STORAGE_KEY, JSON.stringify(tokens));
  } catch (error) {}
}

async function getRememberedFolderEntry(fs, nativePath) {
  const token = readFolderTokens()[getFolderTokenKey(nativePath)];
  if (!token || typeof fs.getEntryForPersistentToken !== "function") {
    return null;
  }

  try {
    const entry = await fs.getEntryForPersistentToken(token);
    return entry && entry.isFolder ? entry : null;
  } catch (error) {
    return null;
  }
}

// Call outside executeAsModal: on older Photoshop it may show the folder picker
async function getFolderEntryForNativePath(runtime, nativePath) {
  const fs = runtime.fs;
  if (typeof fs.getEntryWithUrl === "function") {
    try {
      return await fs.getEntryWithUrl(nativePath);
    } catch (nativePathError) {
      return fs.getEntryWithUrl(nativePathToFileUrl(nativePath));
    }
  }

  const rememberedEntry = await getRememberedFolderEntry(fs, nativePath);
  if (rememberedEntry) {
    return rememberedEntry;
  }

  await showPopupMessage(runtime, "This Photoshop version needs your permission once for the export folder:\n" + nativePath + "\n\nPick that folder in the next window.");
  const pickedFolder = await fs.getFolder();
  if (!pickedFolder) {
    throw new Error("No folder was picked, so nothing was exported.");
  }

  if (getFolderTokenKey(pickedFolder.nativePath) !== getFolderTokenKey(nativePath)) {
    throw new Error("The picked folder is not the export folder.\nPicked: " + pickedFolder.nativePath + "\nExport folder: " + nativePath + "\n\nPick the same folder, or use Change to set a new location.");
  }

  await rememberFolderToken(fs, pickedFolder);
  return pickedFolder;
}

async function createExportFileEntry(folderEntry, outputFolderPath, fileName) {
  if (!folderEntry || !folderEntry.isFolder) {
    throw new Error("Could not open the export folder: " + outputFolderPath);
  }

  return folderEntry.createFile(fileName, { overwrite: true });
}

async function saveJpg(doc, folderEntry, outputFolderPath, fileName, quality) {
  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  await doc.saveAs.jpg(entry, { quality: quality }, true);
}

async function savePng(doc, runtime, folderEntry, outputFolderPath, fileName, compression) {
  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  const options = {
    compression: compression,
    interlaced: false
  };

  if (runtime.constants && runtime.constants.PNGMethod && runtime.constants.PNGMethod.QUICK) {
    options.method = runtime.constants.PNGMethod.QUICK;
  }

  await doc.saveAs.png(entry, options, true);
}

async function savePsd(doc, folderEntry, outputFolderPath, fileName, mode, maximizeCompatibility) {
  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  await doc.saveAs.psd(entry, {
    embedColorProfile: true,
    layers: mode === "layers",
    maximizeCompatibility: !!maximizeCompatibility
  }, true);
}

async function saveWebp(doc, runtime, folderEntry, outputFolderPath, fileName, mode, quality) {
  if (!runtime.action || typeof runtime.action.batchPlay !== "function") {
    throw new Error("WebP export is not available in this Photoshop runtime.");
  }

  if (!runtime.fs || typeof runtime.fs.createSessionToken !== "function") {
    throw new Error("Could not create a session token for WebP export.");
  }

  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  const token = runtime.fs.createSessionToken(entry);
  const webpOptions = {
    _obj: "WebPFormat",
    compression: {
      _enum: "WebPCompression",
      _value: mode === "lossless" ? "compressionLossless" : "compressionLossy"
    },
    includeXMPData: false,
    includeEXIFData: false,
    includePsExtras: false
  };

  if (mode !== "lossless") {
    webpOptions.quality = quality;
  }

  await runtime.action.batchPlay([
    {
      _obj: "save",
      as: webpOptions,
      in: {
        _path: token,
        _kind: "local"
      },
      documentID: doc.id,
      copy: true,
      lowerCase: true,
      saveStage: {
        _enum: "saveStageType",
        _value: "saveSucceeded"
      },
      _options: {
        dialogOptions: "dontDisplay"
      }
    }
  ], {});
}

async function saveTiff(doc, runtime, folderEntry, outputFolderPath, fileName, compression, saveTransparency) {
  if (!runtime.action || typeof runtime.action.batchPlay !== "function") {
    throw new Error("TIFF export is not available in this Photoshop runtime.");
  }

  if (!runtime.fs || typeof runtime.fs.createSessionToken !== "function") {
    throw new Error("Could not create a session token for TIFF export.");
  }

  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  const token = runtime.fs.createSessionToken(entry);
  const tiffOptions = {
    _obj: "TIFF",
    byteOrder: {
      _enum: "platform",
      _value: "IBMPC"
    },
    saveTransparency: !!saveTransparency,
    layerCompression: {
      _enum: "encoding",
      _value: "RLE"
    }
  };

  if (compression === "lzw") {
    tiffOptions.LZWCompression = true;
  }

  await runtime.action.batchPlay([
    {
      _obj: "save",
      as: tiffOptions,
      in: {
        _path: token,
        _kind: "local"
      },
      documentID: doc.id,
      copy: true,
      lowerCase: true,
      saveStage: {
        _enum: "saveStageType",
        _value: "saveSucceeded"
      },
      _options: {
        dialogOptions: "dontDisplay"
      }
    }
  ], {});
}

async function saveBmp(doc, runtime, folderEntry, outputFolderPath, fileName, depth, alphaChannels) {
  const constants = runtime.constants || {};
  const bmpDepthType = constants.BMPDepthType || {};
  const operatingSystem = constants.OperatingSystem || {};
  const depthValue = depth === "32" ? bmpDepthType.THIRTYTWO : bmpDepthType.TWENTYFOUR;

  if (!depthValue || !operatingSystem.WINDOWS) {
    throw new Error("BMP export is not available in this Photoshop runtime.");
  }

  const entry = await createExportFileEntry(folderEntry, outputFolderPath, fileName);
  await doc.saveAs.bmp(entry, {
    alphaChannels: !!alphaChannels,
    depth: depthValue,
    flipRowOrder: false,
    osType: operatingSystem.WINDOWS,
    rleCompression: false
  }, true);
}

// Saves the document as it looks now in every enabled format
async function saveDocumentInFormats(runtime, doc, folderEntry, outputFolderPath, exportBaseName, settings, exportedFiles) {
  if (settings.jpgEnabled) {
    const jpgFileName = exportBaseName + ".jpg";
    await saveJpg(doc, folderEntry, outputFolderPath, jpgFileName, settings.jpgQuality);
    exportedFiles.push(joinNativePath(outputFolderPath, jpgFileName));
  }

  if (settings.pngEnabled) {
    const pngFileName = exportBaseName + ".png";
    await savePng(doc, runtime, folderEntry, outputFolderPath, pngFileName, settings.pngCompression);
    exportedFiles.push(joinNativePath(outputFolderPath, pngFileName));
  }

  if (settings.webpEnabled) {
    const webpFileName = exportBaseName + ".webp";
    await saveWebp(doc, runtime, folderEntry, outputFolderPath, webpFileName, settings.webpMode, settings.webpQuality);
    exportedFiles.push(joinNativePath(outputFolderPath, webpFileName));
  }

  if (settings.psdEnabled) {
    const psdFileName = exportBaseName + ".psd";
    await savePsd(doc, folderEntry, outputFolderPath, psdFileName, settings.psdMode, settings.psdMaxCompatibility);
    exportedFiles.push(joinNativePath(outputFolderPath, psdFileName));
  }

  if (settings.tiffEnabled) {
    const tiffFileName = exportBaseName + ".tif";
    await saveTiff(doc, runtime, folderEntry, outputFolderPath, tiffFileName, settings.tiffCompression, settings.tiffTransparency);
    exportedFiles.push(joinNativePath(outputFolderPath, tiffFileName));
  }

  if (settings.bmpEnabled) {
    const bmpFileName = exportBaseName + ".bmp";
    await saveBmp(doc, runtime, folderEntry, outputFolderPath, bmpFileName, settings.bmpDepth, settings.bmpAlphaChannels);
    exportedFiles.push(joinNativePath(outputFolderPath, bmpFileName));
  }
}

// Vector (Illustrator, PDF, EPS, SVG) and camera RAW contents open in Illustrator or Camera Raw, not as a Photoshop document
const SMART_OBJECT_OUTSIDE_PHOTOSHOP = /\.(ai|pdf|eps|svg|dng|cr2|cr3|nef|arw|raf|orf|rw2)$/i;

// The embedded or linked file name inside a smart object layer, or null for any other layer
async function getSmartObjectFileName(runtime, layer) {
  const result = await runtime.action.batchPlay([
    {
      _obj: "get",
      _target: [
        { _ref: "property", _property: "smartObject" },
        { _ref: "layer", _id: layer.id }
      ]
    }
  ], {});
  const smartObject = result && result[0] && result[0].smartObject;
  return smartObject ? String(smartObject.fileReference || "") : null;
}

// Edit Contents opens the smart object as its own document at its original size, with everything inside it.
// That document is saved in the enabled formats, then closed unsaved, unless it was already open before.
async function exportSmartObjectContents(runtime, hostDoc, layer, saveFormats) {
  const openDocumentIds = getIndexedItems(runtime.app.documents).map(function (openDoc) {
    return openDoc.id;
  });

  await selectLayerById(runtime, layer.id);
  await runtime.action.batchPlay([buildMineEditContentsCommand(hostDoc.id, layer.id)], {});

  const contentsDoc = runtime.app.activeDocument;
  if (!contentsDoc || contentsDoc.id === hostDoc.id) {
    throw new Error("Could not open the smart object contents.");
  }

  try {
    await saveFormats(contentsDoc);
  } finally {
    if (openDocumentIds.indexOf(contentsDoc.id) < 0) {
      await closeDocumentWithoutSaving(runtime, contentsDoc);
    }
    runtime.app.activeDocument = hostDoc;
  }
}

// Edit Contents needs each smart object selected in turn; put the user's layer selection back afterwards
async function selectLayers(runtime, layers) {
  for (let index = 0; index < layers.length; index += 1) {
    const command = {
      _obj: "select",
      _target: [{ _ref: "layer", _id: layers[index].id }],
      makeVisible: false
    };
    if (index > 0) {
      command.selectionModifier = { _enum: "selectionModifierType", _value: "addToSelection" };
    }
    await runtime.action.batchPlay([command], {});
  }
}

async function exportSelectedLayers(runtime, doc, outputFolderPath, folderEntry, orderedLayers, settings) {
  const exportedFiles = [];
  const failedSmartObjects = [];
  let selectionChanged = false;
  const visibilitySnapshot = captureLayerVisibilityState(orderedLayers);
  try {
    for (let index = 0; index < orderedLayers.length; index += 1) {
      orderedLayers[index].visible = false;
    }

    for (let index = 0; index < orderedLayers.length; index += 1) {
      const layer = orderedLayers[index];
      const exportBaseName = sanitizeName(settings.prefix + layer.name + settings.suffix);
      const saveFormats = function (targetDoc) {
        return saveDocumentInFormats(runtime, targetDoc, folderEntry, outputFolderPath, exportBaseName, settings, exportedFiles);
      };

      const smartObjectFileName = settings.smartObjectOriginal ? await getSmartObjectFileName(runtime, layer) : null;
      if (smartObjectFileName !== null) {
        selectionChanged = true;
        try {
          if (SMART_OBJECT_OUTSIDE_PHOTOSHOP.test(smartObjectFileName)) {
            throw new Error("its contents (" + smartObjectFileName + ") open outside Photoshop.");
          }
          await exportSmartObjectContents(runtime, doc, layer, saveFormats);
        } catch (error) {
          failedSmartObjects.push(layer.name + ": " + formatError(error));
        }
        continue;
      }

      layer.visible = true;
      try {
        await saveFormats(doc);
      } finally {
        layer.visible = false;
      }
    }
  } finally {
    restoreLayerVisibilityState(visibilitySnapshot);
    if (selectionChanged) {
      await selectLayers(runtime, orderedLayers);
    }
  }

  return {
    exportedFiles: exportedFiles,
    failedSmartObjects: failedSmartObjects
  };
}

function captureLayerVisibilityState(layers) {
  const snapshot = [];
  for (let index = 0; index < layers.length; index += 1) {
    const layer = layers[index];
    snapshot.push({
      layer: layer,
      visible: !!layer.visible
    });
  }
  return snapshot;
}

function restoreLayerVisibilityState(snapshot) {
  for (let index = 0; index < snapshot.length; index += 1) {
    snapshot[index].layer.visible = snapshot[index].visible;
  }
}

async function runRenameAction(commandName, actionFn) {
  const runtime = getRuntime();
  const app = runtime.app;

  if (!app.documents.length) {
    await showPopupMessage(runtime, "No document is open.");
    return;
  }

  const doc = app.activeDocument;
  const targetLayers = getRenameTargetLayers(doc);
  if (!targetLayers.length) {
    await showPopupMessage(runtime, shouldRenameAllLayers()
      ? "No renamable layers found in the current document."
      : "Select at least one layer before renaming.");
    return;
  }

  try {
    if (runtime.mode === "photoshop") {
      await runWithPreviewPaused(() => runtime.core.executeAsModal(async function (executionContext) {
        const modalTargetLayers = getRenameTargetLayers(doc);
        if (!modalTargetLayers.length) {
          throw new Error(shouldRenameAllLayers()
            ? "No renamable layers found in the current document."
            : "Select at least one layer before renaming.");
        }

        await runWithSuspendedHistory(executionContext, doc, commandName, async function () {
          const visibilitySnapshot = captureLayerVisibilityState(modalTargetLayers);
          try {
            await actionFn(modalTargetLayers);
          } finally {
            restoreLayerVisibilityState(visibilitySnapshot);
          }
        });
      }, {
        commandName: commandName
      }));
    } else {
      await actionFn(targetLayers);
    }
  } catch (error) {
    await showPopupMessage(runtime, commandName + " failed: " + formatError(error));
    return;
  }

  renderPreview();
}

async function handleRenameLayersClick() {
  const runtime = getRuntime();
  const settings = collectRenameSettings();
  const startValue = parseInt(getElement("renameStartInput").value, 10);
  const stepValue = parseInt(getElement("renameStepInput").value, 10);
  const digitsValue = parseInt(getElement("renameDigitsInput").value, 10);

  if (!Number.isFinite(startValue) || !Number.isFinite(stepValue) || !Number.isFinite(digitsValue) || digitsValue < 1) {
    await showPopupMessage(runtime, "Please enter valid numeric values.");
    return;
  }

  settings.start = startValue;
  settings.step = stepValue;
  settings.digits = digitsValue;

  await runRenameAction("Rename Layers", function (targetLayers) {
    renameLayersWith(targetLayers, getRenameNameBuilders(settings).sequence);
  });
}

async function handleApplyPrefixSuffixClick() {
  const runtime = getRuntime();
  const settings = collectRenameSettings();

  if (!settings.prefix && !settings.suffix) {
    await showPopupMessage(runtime, "Please enter a prefix or suffix.");
    return;
  }

  await runRenameAction("Add Prefix / Suffix", function (targetLayers) {
    renameLayersWith(targetLayers, getRenameNameBuilders(settings).affix);
  });
}

async function handleRemoveTextClick() {
  const runtime = getRuntime();
  const settings = collectRenameSettings();

  if (!settings.target) {
    await showPopupMessage(runtime, "Please enter the text you want to remove.");
    return;
  }

  settings.replaceWith = "";
  await runRenameAction("Remove Text from Layers", function (targetLayers) {
    renameLayersWith(targetLayers, getRenameNameBuilders(settings).replace);
  });
}

async function handleReplaceTextClick() {
  const runtime = getRuntime();
  const settings = collectRenameSettings();

  if (!settings.target) {
    await showPopupMessage(runtime, "Please enter the text to replace.");
    return;
  }

  await runRenameAction("Replace Text in Layers", function (targetLayers) {
    renameLayersWith(targetLayers, getRenameNameBuilders(settings).replace);
  });
}

// Sort Helpers
function sortTopLevelLayersInDocument(doc, descending) {
  sortLayerCollectionByName(doc, descending, false);
}

function sortLayersRecursivelyInDocument(doc, descending) {
  sortLayerCollectionByName(doc, descending, true);
}

function sortWithinSelectedGroupInDocument(doc, descending) {
  const selectedGroup = getSelectedGroupLayer(doc);
  if (!selectedGroup) {
    throw new Error("Please select exactly one group to sort.");
  }

  sortLayerCollectionByName(selectedGroup, descending, false);
}

async function handleSortLayersClick() {
  const runtime = getRuntime();
  const app = runtime.app;

  if (!app.documents.length) {
    await showPopupMessage(runtime, "No document is open.");
    return;
  }

  if (runtime.mode !== "photoshop") {
    await showPopupMessage(runtime, "Layer sorting only works inside the Photoshop panel.");
    return;
  }

  const doc = app.activeDocument;
  const scope = getSortScopeValue();
  const descending = isSortDescending();

  try {
    await runWithPreviewPaused(() => runtime.core.executeAsModal(async function (executionContext) {
      await runWithSuspendedHistory(executionContext, doc, "Sort Layers", function () {
        if (scope === "recursive") {
          sortLayersRecursivelyInDocument(doc, descending);
        } else if (scope === "within-group") {
          sortWithinSelectedGroupInDocument(doc, descending);
        } else {
          sortTopLevelLayersInDocument(doc, descending);
        }
      });
    }, {
      commandName: "Sort Layers"
    }));
  } catch (error) {
    await showPopupMessage(runtime, "Sort Layers failed: " + formatError(error));
    return;
  }

  renderPreview();
}

async function handleExportClick() {
  if (isExporting) {
    return;
  }

  const runtime = getRuntime();
  const settings = collectSettings();

  if (runtime.mode !== "photoshop") {
    await showPopupMessage(runtime, "Exporting files only works inside the Photoshop panel.");
    return;
  }

  if (!runtime.app.documents.length) {
    await showPopupMessage(runtime, "No document is open.");
    return;
  }

  const doc = runtime.app.activeDocument;
  const orderedLayers = getOrderedLayersTopToBottom(doc);

  let outputFolderPath = "";
  try {
    outputFolderPath = ensureExportableState(runtime, doc, orderedLayers, settings);
  } catch (error) {
    const errorMessage = formatError(error);
    await showPopupMessage(runtime, errorMessage);
    return;
  }

  let folderEntry = null;
  try {
    folderEntry = await getFolderEntryForNativePath(runtime, outputFolderPath);
    if (!folderEntry || !folderEntry.isFolder) {
      throw new Error("Could not open the export folder: " + outputFolderPath);
    }
  } catch (error) {
    await showPopupMessage(runtime, "Export failed: " + formatError(error));
    return;
  }

  isExporting = true;
  updateButtonState();

  try {
    let exportResult = null;
    await runtime.core.executeAsModal(async function (executionContext) {
      await runWithSuspendedHistory(executionContext, doc, "Export Selected Layers", async function () {
        exportResult = await exportSelectedLayers(runtime, doc, outputFolderPath, folderEntry, orderedLayers, settings);
      });
    }, {
      commandName: "Export Selected Layers"
    });

    if (exportResult && exportResult.failedSmartObjects.length) {
      await showPopupMessage(runtime, "These smart objects were not exported at original size:\n- " + exportResult.failedSmartObjects.join("\n- "));
    }
  } catch (error) {
    await showPopupMessage(runtime, "Export failed: " + formatError(error));
  } finally {
    isExporting = false;
    updateButtonState();
    renderPreview();
  }
}

async function handleChangeLocationClick() {
  const runtime = getRuntime();
  if (runtime.mode !== "photoshop") {
    setLocationInputValue("D:\\Preview\\Custom Export");
    savePanelSettings();
    renderPreview();
    return;
  }

  try {
    const folder = await runtime.fs.getFolder();
    if (!folder) {
      return;
    }

    // Photoshop before 24.2 cannot reopen a folder by path, so keep the access the picker just gave
    if (typeof runtime.fs.getEntryWithUrl !== "function") {
      await rememberFolderToken(runtime.fs, folder);
    }

    setLocationInputValue(folder.nativePath || folder.name || "");
    savePanelSettings();
    renderPreview();
  } catch (error) {
    await showPopupMessage(runtime, "Location change failed: " + formatError(error));
  }
}

function handleDefaultLocationClick() {
  setLocationInputValue("");
  savePanelSettings();
  renderPreview();
}

async function handleAboutWebsiteClick() {
  const runtime = getRuntime();
  const websiteUrl = "https://tranthangminh.github.io/";

  try {
    if (runtime.shell && typeof runtime.shell.openExternal === "function") {
      const result = await runtime.shell.openExternal(
        websiteUrl,
        "Open Max Chen's website in your default browser."
      );

      if (typeof result === "string" && result) {
        await showPopupMessage(runtime, "Could not open the website: " + result);
      }
      return;
    }
  } catch (error) {
    await showPopupMessage(runtime, "Could not open the website: " + formatError(error));
    return;
  }

  await showPopupMessage(runtime, "Could not open the website.");
}

// App Bootstrap
let hasBootstrappedApp = false;

async function bootstrapApp() {
  if (hasBootstrappedApp) {
    return;
  }
  hasBootstrappedApp = true;

  const bindSlider = function (id, valueId, labelPrefix) {
    const slider = getElement(id);
    if (typeof bindSharedSlider === "function") {
      bindSharedSlider(id + "Slider");
    }
    slider.addEventListener("input", function () {
      normalizeSlider(id, valueId, labelPrefix);
      scheduleSliderPreviewRefresh();
    });
    slider.addEventListener("change", function () {
      clearSliderInputTimer();
      normalizeSlider(id, valueId, labelPrefix);
      savePanelSettings();
      renderPreview();
    });
  };

  bindSlider("jpgQuality", "jpgQualityValue", "Quality");
  bindSlider("pngCompression", "pngCompressionValue", "Compression");
  bindSlider("webpQuality", "webpQualityValue", "Quality");
  bindSharedChoiceControls();
  bindSharedButtons();
  bindSharedSegments();
  bindSharedFields();
  loadSharedIcons();
  window.addEventListener("resize", syncFileTypeGridColumns);

  getElement("jpgEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("jpgEnabled");
  });
  getElement("pngEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("pngEnabled");
  });
  getElement("webpEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("webpEnabled");
  });
  getElement("psdEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("psdEnabled");
  });
  getElement("tiffEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("tiffEnabled");
  });
  getElement("bmpEnabled").addEventListener("change", function () {
    handleFormatEnabledChange("bmpEnabled");
  });
  getElement("webpMode").addEventListener("change", function () {
    updateWebPMode();
    savePanelSettings();
    renderPreview();
  });
  getElement("psdMode").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("psdMaxCompatibility").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("tiffCompression").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("tiffTransparency").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("bmpDepth").addEventListener("change", function () {
    updateBmpDepth();
    savePanelSettings();
    renderPreview();
  });
  getElement("smartObjectOriginalCheckbox").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("bmpAlphaChannels").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("prefixInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("suffixInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameAllLayersCheckbox").addEventListener("change", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameBaseNameInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameStartInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameStepInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameDigitsInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameLayerPrefixInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameLayerSuffixInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("removeTargetInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("replaceWithInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("sortScopeTopLevel").addEventListener("change", savePanelSettings);
  getElement("sortScopeRecursive").addEventListener("change", savePanelSettings);
  getElement("sortScopeWithinGroup").addEventListener("change", savePanelSettings);
  getElement("sortOrder").addEventListener("change", savePanelSettings);
  getElement("renameMode").addEventListener("change", function () {
    syncRenameModePanels();
    savePanelSettings();
  });
  getElement("locationInput").addEventListener("input", function () {
    savePanelSettings();
    renderPreview();
  });
  getElement("renameLayersBtn").addEventListener("click", handleRenameLayersClick);
  getElement("applyPrefixSuffixBtn").addEventListener("click", handleApplyPrefixSuffixClick);
  getElement("removeTextBtn").addEventListener("click", handleRemoveTextClick);
  getElement("replaceTextBtn").addEventListener("click", handleReplaceTextClick);
  getElement("sortLayersBtn").addEventListener("click", handleSortLayersClick);
  getElement("changeLocationBtn").addEventListener("click", handleChangeLocationClick);
  getElement("defaultLocationBtn").addEventListener("click", handleDefaultLocationClick);
  getElement("exportMenuInfoBtn").addEventListener("click", handleExportMenuInfoClick);
  getElement("aboutWebsiteBtn").addEventListener("click", handleAboutWebsiteClick);
  getElement("exportBtn").addEventListener("click", handleExportClick);
  bindSharedTabGroup("mainPanelTabs", function () {
    syncFileTypeGridColumns();
    savePanelSettings();
  });
  bindMineTabHandlers(savePanelSettings);

  applySavedPanelSettings();
  setModeButtonValue("webpMode", getWebPMode());
  setModeButtonValue("psdMode", getPsdMode());
  setModeButtonValue("tiffCompression", getTiffCompression());
  setModeButtonValue("bmpDepth", getBmpDepth());
  setModeButtonValue("sortOrder", getSortOrderValue());
  setModeButtonValue("renameMode", getRenameModeValue());
  syncRenameModePanels();
  syncSharedTabGroup("mainPanelTabs", getActiveSharedTabValue("mainPanelTabs"));
  normalizeSlider("jpgQuality", "jpgQualityValue", "Quality");
  normalizeSlider("pngCompression", "pngCompressionValue", "Compression");
  normalizeSlider("webpQuality", "webpQualityValue", "Quality");
  updateWebPMode();
  updateBmpDepth();
  syncSharedChoiceControls();
  updateButtonState();
  renderPreview();
  startAutoRefresh();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootstrapApp);
} else {
  bootstrapApp();
}
