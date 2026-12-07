// Báo tin nhắn - trang cài đặt: công tắc, kiểm tra khả dụng và trạng thái từng trang chat (làm mới mỗi 3 giây).
// Cài đặt lưu ở chrome.storage.local "hp_notify_settings" (mặc định trong notify-background.js).
(function () {
  const N = globalThis.HP_NOTIFY;
  const KEY = "hp_notify_settings";
  const $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const DEFAULTS = {
    popupEverywhere: true, systemNotify: true, keepTabsAwake: true, sound: true, volume: 50, idleSeconds: 60,
    sources: Object.fromEntries(N.SOURCES.map(s => [s.id, { enabled: true }]))
  };

  let settings = DEFAULTS;

  async function loadSettings() {
    const { [KEY]: saved, theme } = await chrome.storage.local.get([KEY, "theme"]);
    if (theme === "light" || theme === "dark") document.documentElement.setAttribute("data-theme", theme);
    settings = { ...DEFAULTS, ...(saved || {}) };
    settings.sources = { ...DEFAULTS.sources, ...((saved && saved.sources) || {}) };
  }

  async function save() {
    await chrome.storage.local.set({ [KEY]: settings });
    chrome.runtime.sendMessage({ type: "HP_NOTIFY_SETTINGS_CHANGED" }).catch(() => {});
    refresh();
  }

  function bindSwitches() {
    const bind = (id, prop) => {
      $(id).checked = !!settings[prop];
      $(id).addEventListener("change", () => { settings[prop] = $(id).checked; save(); });
    };
    bind("nsPopup", "popupEverywhere");
    bind("nsSystem", "systemNotify");
    bind("nsAwake", "keepTabsAwake");
    bind("nsSound", "sound");
    $("nsVolume").value = String(settings.volume);
    $("nsVolumeVal").textContent = `${settings.volume}%`;
    $("nsVolume").addEventListener("input", () => { $("nsVolumeVal").textContent = `${$("nsVolume").value}%`; });
    $("nsVolume").addEventListener("change", () => {
      settings.volume = Number($("nsVolume").value);
      save();
      chrome.runtime.sendMessage({ type: "HP_NOTIFY_SOUND_TEST", volume: settings.volume }).catch(() => {});
    });
    $("nsIdle").value = String(settings.idleSeconds);
    $("nsIdle").addEventListener("change", () => { settings.idleSeconds = Number($("nsIdle").value); save(); });
    $("nsSoundTest").addEventListener("click", () =>
      chrome.runtime.sendMessage({ type: "HP_NOTIFY_SOUND_TEST", volume: Number($("nsVolume").value) }).catch(() => {}));
    $("nsTest").addEventListener("click", () => chrome.runtime.sendMessage({ type: "HP_NOTIFY_TEST" }).catch(() => {}));
  }

  function ago(ms) {
    const s = Math.round(ms / 1000);
    return s < 60 ? `${s} giây trước` : `${Math.round(s / 60)} phút trước`;
  }

  // 1 dòng kiểm tra: ok (xanh) / warn (cam) / off (đỏ)
  function check(state, label, detail) {
    return `<div class="ns-check ns-${state}"><span class="ns-dot"></span><span class="ns-check-label">${esc(label)}</span><span class="ns-check-detail">${esc(detail)}</span></div>`;
  }

  function renderChecks(st) {
    const rows = [];
    rows.push(st.notifyLevel === "granted"
      ? check("ok", "Thông báo Windows", "Harry Perfume được phép. Nếu vẫn không thấy: Cài đặt Windows > Thông báo > Google Chrome, và tắt Hỗ trợ tập trung (Focus assist).")
      : check("off", "Thông báo Windows", "Chrome đang chặn thông báo của Harry Perfume. Bật lại trong cài đặt Chrome."));
    rows.push(st.allSites
      ? check("ok", "Popup ở mọi trang", "Hiện được trên các trang web thường (trừ trang chrome://, Chrome Web Store và file PDF).")
      : check("off", "Popup ở mọi trang", "Harry Perfume chưa được quyền chạy trên các trang. Bật \"Quyền truy cập trang web\" cho Harry Perfume ở chrome://extensions."));
    const watching = Object.keys(st.sources).length;
    rows.push(watching
      ? check("ok", "Trang chat đang theo dõi", `${watching} / ${N.SOURCES.length}`)
      : check("warn", "Trang chat đang theo dõi", "Chưa có. Mở các trang chat trong 1 tab Chrome."));
    $("nsChecks").innerHTML = rows.join("");
  }

  function sourceStatus(src, a, now) {
    if (settings.sources[src.id]?.enabled === false) return ["off", "Đã tắt báo"];
    if (!a) return ["warn", "Chưa mở - bấm Mở để mở trong tab mới"];
    if (a.signedOut) return ["warn", "Chưa đăng nhập - đăng nhập để nhận báo"];
    const where = src.countWhere || (src.countFrom === "favicon" ? "icon tab" : "tiêu đề tab");
    const count = !a.titleHasCount ? `${where} không có số tin chưa đọc`
      : a.approx ? `có tin chưa đọc (đọc ${where} không ra số)` : `${a.count} chưa đọc`;
    return ["ok", `Đang theo dõi · ${count} · cập nhật ${ago(now - a.at)}`];
  }

  // Quyền thông báo của chính trang chat (cài đặt trang của Chrome)
  async function siteNotifyState(src) {
    if (!chrome.contentSettings) return null;
    try {
      return (await chrome.contentSettings.notifications.get({ primaryUrl: src.openUrl })).setting; // allow / block / ask
    } catch {
      return null;
    }
  }

  async function allowSiteNotify(src) {
    const ok = await chrome.permissions.request({ permissions: ["contentSettings"] });
    if (!ok || !chrome.contentSettings) return;
    for (const pattern of src.sitePatterns) {
      await chrome.contentSettings.notifications.set({ primaryPattern: pattern, setting: "allow" });
    }
    refresh();
  }

  async function renderSources(st) {
    const list = $("nsSources");
    if (!list.children.length) {
      for (const src of N.SOURCES) {
        const row = document.createElement("div");
        row.className = "ns-source";
        row.dataset.source = src.id;
        row.innerHTML = `
          <img class="ns-src-icon" src="../${esc(src.icon)}" alt="">
          <div class="ns-src-body">
            <div class="ns-src-name">${esc(src.label)}</div>
            <div class="ns-src-status"><span class="ns-dot"></span><span class="ns-src-text"></span></div>
          </div>
          <span class="ns-src-count"></span>
          <button type="button" class="ns-btn ns-src-open">Mở</button>
          <button type="button" class="ns-btn ns-src-site" title="Cho phép chính trang ${esc(src.label)} gửi thông báo của nó trong Chrome"></button>
          <label class="ns-switch" title="Báo tin nhắn ${esc(src.label)}"><input type="checkbox" class="ns-src-on"><span></span></label>`;
        row.querySelector(".ns-src-open").addEventListener("click", () => chrome.runtime.sendMessage({ type: "HP_NOTIFY_FOCUS", source: src.id }));
        row.querySelector(".ns-src-site").addEventListener("click", () => allowSiteNotify(src));
        row.querySelector(".ns-src-on").addEventListener("change", e => {
          settings.sources[src.id] = { ...settings.sources[src.id], enabled: e.target.checked };
          save();
        });
        list.appendChild(row);
      }
    }
    for (const src of N.SOURCES) {
      const row = list.querySelector(`[data-source="${src.id}"]`);
      const a = st.sources[src.id];
      const [state, text] = sourceStatus(src, a, st.now);
      row.querySelector(".ns-src-status").className = `ns-src-status ns-${state}`;
      row.querySelector(".ns-src-text").textContent = text;
      row.querySelector(".ns-src-count").textContent = a && a.count ? String(a.count) : "";
      row.querySelector(".ns-src-on").checked = settings.sources[src.id]?.enabled !== false;
      const site = row.querySelector(".ns-src-site");
      const perm = st.siteSettings ? await siteNotifyState(src) : null;
      site.textContent = perm === "allow" ? "Đã bật thông báo trang" : "Bật thông báo trang";
      site.disabled = perm === "allow";
    }
  }

  async function refresh() {
    let st;
    try {
      st = await chrome.runtime.sendMessage({ type: "HP_NOTIFY_STATUS" });
    } catch {
      return;
    }
    if (!st) return;
    renderChecks(st);
    await renderSources(st);
    const info = $("nsSnoozeInfo");
    info.hidden = !st.snoozeUntil;
    if (st.snoozeUntil) {
      const t = new Date(st.snoozeUntil);
      info.textContent = `⏰ Đang hẹn lại tới ${String(t.getHours()).padStart(2, "0")}:${String(t.getMinutes()).padStart(2, "0")} - hết giờ mà còn tin chưa đọc thì popup hiện lại và kêu tiếp.`;
    }
  }

  (async () => {
    await loadSettings();
    bindSwitches();
    await refresh();
    setInterval(refresh, 3000);
  })();
})();
