// Báo tin nhắn - phần chạy nền (background.js nạp bằng importScripts, sau notify-sources.js).
// - Gom số tin chưa đọc do notify-watch.js báo (mỗi tab 1 mục); cùng 1 nguồn mở nhiều tab thì lấy số lớn nhất.
// - Số của 1 nguồn tăng lên -> nguồn vào DANH SÁCH CHỜ: popup giữa trang ở tab đang xem của mọi cửa sổ (chuyển tab thì
//   popup theo sang) + chuông kêu lặp (trang ẩn notify-sound.html) + thông báo Windows + số đỏ trên icon.
// - Chỉ dừng khi: bấm Mở (bỏ nguồn đó khỏi danh sách chờ), bấm Hẹn 5 / 15 phút (ẩn + im tới hết giờ; tin mới trong
//   lúc hẹn vẫn đợi hết giờ), hoặc số tin của nguồn về 0 (đã đọc ở chỗ khác). Popup không có nút đóng.
// - "Đang xem" 1 nguồn = cửa sổ Chrome đang được chọn (không thu nhỏ, không đang ở phần mềm khác) + tab đang xem là
//   trang chat đó + chuột / bàn phím có động đậy trong idleSeconds (mặc định 1 phút, chrome.idle - tính cả máy).
//   * Tin tới lúc đang xem nguồn đó -> chờ IM (quiet): không popup, không kêu, không thông báo Windows.
//   * Ngồi yên đủ idleSeconds (hoặc khóa máy) mà còn tin chờ im -> báo đầy đủ, popup hiện ngay trên trang chat đó.
//   * Đang chờ im mà chuyển sang tab / cửa sổ / phần mềm khác (vẫn đang động đậy) -> coi như đã thấy, bỏ khỏi danh
//     sách chờ; chỉ báo lại khi có tin mới hơn.
//   * Đang báo mà tự chuyển sang tab chat đó (bấm tab, không qua nút Mở) -> coi như đã mở.
// - Giữ đúng các tab chat đang theo dõi không bị Chrome tự dỡ (ngủ đông); tab rời trang chat thì trả lại như cũ.
// - Trả lời trang cài đặt và nút chuông trong panel (trạng thái, thông báo thử, nghe thử, mở nguồn).
(function () {
  const N = globalThis.HP_NOTIFY;
  const SETTINGS_KEY = "hp_notify_settings";
  const STATE_KEY = "hp_notify_state";     // session: { "<tabId>|<sourceId>": mục } - số mỗi tab chat báo về
                                           // (1 tab có thể báo 2 nguồn: Hộp thư Business Suite = tin nhắn + bình luận)
  const LAST_KEY = "hp_notify_last";       // session: { sourceId: số lần trước } - để biết số tăng
  const PENDING_KEY = "hp_notify_pending"; // session: { sourceId: { count, test } } - đang chờ bấm Mở
  const SNOOZE_KEY = "hp_notify_snooze";   // session: hẹn tới lúc (ms), 0 = không hẹn
  const POPUP_TABS_KEY = "hp_notify_popup_tabs"; // session: các tab đang có popup (để đóng đồng loạt)
  const KEPT_KEY = "hp_notify_kept_tabs";  // session: các tabId đã đặt không cho ngủ đông
  const SNOOZE_ALARM = "hp-notify-snooze";
  const STALE_MS = 120000;                 // 2 phút không có nhịp = trang không còn mở
  const SOUND_PAGE = "notify/notify-sound.html";

  const DEFAULT_SETTINGS = {
    popupEverywhere: true,
    systemNotify: true,
    keepTabsAwake: true,
    sound: true,
    volume: 50, // 0 - 100
    idleSeconds: 60, // đang xem tab chat mà không động đậy bao lâu thì báo (30 / 60 / 120 / 300)
    sources: Object.fromEntries(N.SOURCES.map(s => [s.id, { enabled: true }]))
  };

  async function getSettings() {
    const { [SETTINGS_KEY]: saved } = await chrome.storage.local.get(SETTINGS_KEY);
    const s = { ...DEFAULT_SETTINGS, ...(saved || {}) };
    s.sources = { ...DEFAULT_SETTINGS.sources, ...((saved && saved.sources) || {}) };
    return s;
  }

  async function getSession(key, fallback) {
    const r = await chrome.storage.session.get(key);
    return r[key] ?? fallback;
  }
  const setSession = (key, value) => chrome.storage.session.set({ [key]: value });

  // Theo nguồn: số lớn nhất trong các mục còn "tươi" + các tab đang mở nguồn đó
  function aggregate(state) {
    const now = Date.now();
    const out = {};
    for (const e of Object.values(state)) {
      if (now - e.at > STALE_MS) continue;
      const a = out[e.source] || (out[e.source] = { count: 0, approx: false, tabs: [], signedOut: false, titleHasCount: false, at: 0 });
      if (e.count > a.count || (e.count === a.count && !e.approx)) { a.count = e.count; a.approx = !!e.approx; }
      a.tabs.push(e.tabId);
      a.signedOut = a.signedOut || e.signedOut;
      a.titleHasCount = a.titleHasCount || e.titleHasCount;
      a.at = Math.max(a.at, e.at);
    }
    return out;
  }

  function totalUnread(agg, settings) {
    return Object.entries(agg)
      .filter(([id]) => settings.sources[id]?.enabled !== false)
      .reduce((n, [, a]) => n + a.count, 0);
  }

  async function updateBadge(agg, settings) {
    const total = totalUnread(agg, settings);
    await chrome.action.setBadgeBackgroundColor({ color: "#ef4444" });
    await chrome.action.setBadgeText({ text: total ? (total > 99 ? "99+" : String(total)) : "" });
    // Nút chuông trong panel cập nhật số ngay
    chrome.runtime.sendMessage({ type: "HP_NOTIFY_TOTAL", total }).catch(() => {});
  }

  // ---------- Giữ tab không ngủ đông ----------
  async function keepAwake(tabId, settings) {
    if (!settings.keepTabsAwake) return;
    const kept = await getSession(KEPT_KEY, []);
    if (kept.includes(tabId)) return;
    try {
      await chrome.tabs.update(tabId, { autoDiscardable: false });
      kept.push(tabId);
      await setSession(KEPT_KEY, kept);
    } catch { /* tab đã đóng */ }
  }

  async function releaseTab(tabId) {
    const kept = await getSession(KEPT_KEY, []);
    if (!kept.includes(tabId)) return;
    try { await chrome.tabs.update(tabId, { autoDiscardable: true }); } catch { /* tab đã đóng */ }
    await setSession(KEPT_KEY, kept.filter(id => id !== tabId));
  }

  // ---------- File gửi kèm popup ----------
  // CSS popup + icon nguồn đọc sẵn ở nền rồi gửi kèm tin nhắn (CSS dạng chữ, icon dạng data:). Popup trong trang
  // không tự tải địa chỉ chrome-extension:// nào: trên YouTube (và trang chặn tương tự) mỗi lần tải như vậy Chrome
  // ghi lỗi "Unsafe attempt to load URL" vào danh sách Lỗi của extension.
  const assetCache = {};
  async function asset(path, asDataUrl) {
    if (assetCache[path]) return assetCache[path];
    const text = await (await fetch(chrome.runtime.getURL(path))).text();
    assetCache[path] = asDataUrl ? "data:image/svg+xml;charset=utf-8," + encodeURIComponent(text) : text;
    return assetCache[path];
  }

  // ---------- Âm thanh (trang ẩn offscreen: trang web thường bị Chrome chặn tự phát tiếng khi chưa bấm vào) ----------
  let creatingSound = null;
  async function ensureSoundPage() {
    if (!chrome.offscreen) return false;
    const url = chrome.runtime.getURL(SOUND_PAGE);
    const found = await chrome.runtime.getContexts?.({ contextTypes: ["OFFSCREEN_DOCUMENT"], documentUrls: [url] });
    if (found && found.length) return true;
    if (!creatingSound) {
      creatingSound = chrome.offscreen.createDocument({
        url: SOUND_PAGE,
        reasons: ["AUDIO_PLAYBACK"],
        justification: "Chuông báo tin nhắn mới (kêu lặp tới khi bấm Mở / Hẹn)"
      }).catch(() => {}).finally(() => { creatingSound = null; });
    }
    await creatingSound;
    return true;
  }

  async function sound(action, volume) {
    if (action === "stop") {
      const url = chrome.runtime.getURL(SOUND_PAGE);
      const found = await chrome.runtime.getContexts?.({ contextTypes: ["OFFSCREEN_DOCUMENT"], documentUrls: [url] });
      if (!found || !found.length) return;
    } else if (!(await ensureSoundPage())) {
      return;
    }
    chrome.runtime.sendMessage({ type: "HP_NOTIFY_SOUND", action, volume }).catch(() => {});
  }

  // ---------- Danh sách chờ -> popup + chuông ----------
  async function popupRows(pending) {
    const rows = [];
    for (const [id, p] of Object.entries(pending)) {
      const src = N.SOURCES.find(s => s.id === id);
      if (!src || p.quiet) continue;
      let iconData = "";
      try { iconData = await asset(src.icon, true); } catch { /* thiếu icon */ }
      // approx: không đọc được số trên icon tab (Zalo font lạ) -> không ghi số
      const unit = src.unit || "tin nhắn";
      const text = p.approx ? `Có ${unit} mới` : `${p.count} ${unit} chưa đọc`;
      rows.push({ source: id, label: src.label + (p.test ? " (thử)" : ""), text, iconData, at: p.at || 0 });
    }
    // Tin mới nhất lên đầu
    return rows.sort((a, b) => b.at - a.at);
  }

  // Tin của trang chat đang xem đã thành chờ im (quiet) nên không có trong rows; dòng còn lại (kể cả của chính trang
  // chat đó sau khi ngồi yên) hiện ở mọi tab đang xem
  async function sendState(tab, mine, css) {
    const popupTabs = await getSession(POPUP_TABS_KEY, []);
    if (!mine.length && !popupTabs.includes(tab.id)) return;
    try {
      await chrome.tabs.sendMessage(tab.id, { type: "HP_NOTIFY_STATE", rows: mine, css }, { frameId: 0 });
      const next = mine.length ? [...new Set([...popupTabs, tab.id])] : popupTabs.filter(id => id !== tab.id);
      await setSession(POPUP_TABS_KEY, next);
    } catch { /* trang không có script (chrome://, Web Store, PDF) */ }
  }

  // Vẽ lại popup ở mọi tab cần thiết + bật / tắt chuông theo danh sách chờ
  async function syncAlerts() {
    const settings = await getSettings();
    const pending = await getSession(PENDING_KEY, {});
    const snoozed = (await getSession(SNOOZE_KEY, 0)) > Date.now();
    const show = !snoozed && Object.values(pending).some(p => !p.quiet);
    const rows = show && settings.popupEverywhere ? await popupRows(pending) : [];
    let css = "";
    try { css = await asset("notify/notify-popup.css", false); } catch { /* thiếu file */ }

    const targets = new Map();
    for (const t of await chrome.tabs.query({ active: true })) targets.set(t.id, t);
    for (const id of await getSession(POPUP_TABS_KEY, [])) {
      if (!targets.has(id)) {
        try { targets.set(id, await chrome.tabs.get(id)); } catch { /* tab đã đóng */ }
      }
    }
    for (const t of targets.values()) {
      // Tab không còn được xem: đóng popup ở đó (chuyển tab thì popup theo sang tab mới)
      await sendState(t, t.active ? rows : [], css);
    }
    await sound(show && settings.sound ? "loop" : "stop", settings.volume);
  }

  // ---------- Đang xem trang chat nào ----------
  async function idleState(settings) {
    try { return await chrome.idle.queryState(Math.max(15, settings.idleSeconds || 60)); } catch { return "active"; }
  }

  // Các nguồn đang được xem thật sự (xem đầu file), [] nếu không. Tab Hộp thư Business Suite = 2 nguồn cùng lúc.
  async function viewingSources(settings) {
    if ((await idleState(settings)) !== "active") return [];
    let win = null;
    try { win = await chrome.windows.getLastFocused({ populate: true }); } catch { /* không có cửa sổ */ }
    if (!win || !win.focused) return [];
    const tab = (win.tabs || []).find(t => t.active);
    return tab && tab.url ? N.findSources(tab.url).map(s => s.id) : [];
  }

  // Chuyển tab / cửa sổ / phần mềm: tự sang tab chat đang báo = đã mở; rời tab chat có tin chờ im = đã thấy
  async function onViewChange() {
    const settings = await getSettings();
    const pending = await getSession(PENDING_KEY, {});
    if (Object.keys(pending).length) {
      const viewing = await viewingSources(settings);
      const active = (await idleState(settings)) === "active";
      let changed = false;
      for (const [id, p] of Object.entries(pending)) {
        if (p.test) continue;
        if (viewing.includes(id) && !p.quiet) { delete pending[id]; changed = true; }
        else if (p.quiet && !viewing.includes(id) && active) { delete pending[id]; changed = true; }
      }
      if (changed) await setSession(PENDING_KEY, pending);
    }
    await syncAlerts();
  }

  // Ngồi yên đủ lâu / khóa máy: tin chờ im -> báo đầy đủ (popup hiện cả trên trang chat đang mở)
  async function onIdle() {
    const settings = await getSettings();
    const pending = await getSession(PENDING_KEY, {});
    const woke = Object.entries(pending).filter(([, p]) => p.quiet);
    if (!woke.length) return;
    for (const [id, p] of woke) pending[id] = { ...p, quiet: false, at: Date.now() };
    await setSession(PENDING_KEY, pending);
    const snoozed = (await getSession(SNOOZE_KEY, 0)) > Date.now();
    if (!snoozed) await systemNotify(woke[0][0], woke[0][1].count, settings, false, woke[0][1].approx);
    await syncAlerts();
  }

  async function systemNotify(sourceId, count, settings, test, approx) {
    if (!settings.systemNotify) return;
    const src = N.SOURCES.find(s => s.id === sourceId);
    const unit = src.unit || "tin nhắn";
    try {
      await chrome.notifications.create(`hp-notify:${sourceId}`, {
        type: "basic",
        iconUrl: chrome.runtime.getURL("img/icon128.png"),
        title: approx ? `${src.label}: có ${unit} mới` : `${src.label}: ${count} ${unit} chưa đọc`,
        message: test ? "Thông báo thử từ Harry Perfume" : `Có ${unit} mới - bấm để mở`,
        priority: 2,
        silent: true // đã có chuông riêng
      });
    } catch { /* thiếu quyền notifications */ }
  }

  // ---------- Báo cáo từ tab chat ----------
  async function onReport(msg, sender) {
    if (!sender.tab || sender.frameId !== 0 || !N.SOURCES.some(s => s.id === msg.source)) return;
    const settings = await getSettings();
    const state = await getSession(STATE_KEY, {});
    // Khóa cũ chỉ có tabId (bản trước) -> bỏ, tránh đếm trùng
    delete state[sender.tab.id];
    state[`${sender.tab.id}|${msg.source}`] = {
      source: msg.source,
      count: Math.max(0, Number(msg.count) || 0),
      approx: !!msg.approx,
      titleHasCount: !!msg.titleHasCount,
      signedOut: !!msg.signedOut,
      tabId: sender.tab.id,
      at: Date.now()
    };
    await setSession(STATE_KEY, state);
    keepAwake(sender.tab.id, settings);
    await applyCounts(aggregate(state), settings);
  }

  // So số mới với số cũ: tăng -> vào danh sách chờ (+ thông báo Windows); về 0 -> rời danh sách chờ
  async function applyCounts(agg, settings) {
    const last = await getSession(LAST_KEY, {});
    const pending = await getSession(PENDING_KEY, {});
    const snoozed = (await getSession(SNOOZE_KEY, 0)) > Date.now();
    let changed = false;
    let viewing; // chỉ hỏi khi cần (có số tăng)
    for (const src of N.SOURCES) {
      const now = agg[src.id]?.count || 0;
      const approx = !!agg[src.id]?.approx;
      const before = last[src.id] || 0;
      if (now === before && !(pending[src.id] && pending[src.id].count !== now && now > 0)) continue;
      last[src.id] = now;
      const on = settings.sources[src.id]?.enabled !== false;
      if (now === 0 || !on) {
        if (pending[src.id] && !pending[src.id].test) { delete pending[src.id]; changed = true; }
      } else if (now > before) {
        if (viewing === undefined) viewing = await viewingSources(settings);
        const prev = pending[src.id];
        // Đang xem đúng trang chat đó -> chờ im (đang báo rồi thì giữ báo)
        const quiet = viewing.includes(src.id) && (!prev || prev.quiet || prev.test);
        pending[src.id] = { count: now, approx, at: Date.now(), quiet };
        changed = true;
        // Đang hẹn: tin mới vẫn đợi hết giờ (không thông báo Windows lúc này)
        if (!snoozed && !quiet) await systemNotify(src.id, now, settings, false, approx);
      } else if (pending[src.id]) {
        pending[src.id] = { ...pending[src.id], count: now, approx };
        changed = true;
      }
    }
    await setSession(LAST_KEY, last);
    if (changed) {
      await setSession(PENDING_KEY, pending);
      await syncAlerts();
    }
    await updateBadge(agg, settings);
  }

  async function dropTab(tabId) {
    const state = await getSession(STATE_KEY, {});
    const keys = Object.keys(state).filter(k => state[k].tabId === tabId);
    if (!keys.length) return;
    for (const k of keys) delete state[k];
    await setSession(STATE_KEY, state);
    await applyCounts(aggregate(state), await getSettings());
  }

  // ---------- Thao tác từ popup ----------
  // Bấm Mở 1 dòng: bỏ nguồn đó khỏi danh sách chờ (hết dòng thì popup đóng + chuông im), rồi đưa trang chat lên trước
  async function openSource(sourceId) {
    const pending = await getSession(PENDING_KEY, {});
    const wasTest = pending[sourceId]?.test;
    delete pending[sourceId];
    await setSession(PENDING_KEY, pending);
    await syncAlerts();
    if (!wasTest) await focusSource(sourceId);
  }

  async function snooze(minutes) {
    await setSession(SNOOZE_KEY, Date.now() + minutes * 60000);
    await chrome.alarms.create(SNOOZE_ALARM, { delayInMinutes: minutes });
    await syncAlerts();
  }

  // Hết giờ hẹn: còn tin chưa đọc thì hiện lại + kêu tiếp
  async function endSnooze() {
    await setSession(SNOOZE_KEY, 0);
    const settings = await getSettings();
    const agg = aggregate(await getSession(STATE_KEY, {}));
    const pending = await getSession(PENDING_KEY, {});
    for (const id of Object.keys(pending)) {
      if (pending[id].test) continue;
      const now = agg[id]?.count || 0;
      if (!now || settings.sources[id]?.enabled === false) delete pending[id];
      else { pending[id].count = now; pending[id].approx = !!agg[id]?.approx; }
    }
    await setSession(PENDING_KEY, pending);
    const first = Object.entries(pending).find(([, p]) => !p.quiet);
    if (first) await systemNotify(first[0], first[1].count, settings, first[1].test, first[1].approx);
    await syncAlerts();
  }

  // Đưa trang chat lên trước: tab đang mở nguồn đó, chưa có thì mở tab mới
  async function focusSource(sourceId) {
    const tabId = aggregate(await getSession(STATE_KEY, {}))[sourceId]?.tabs[0];
    if (tabId) {
      try {
        const tab = await chrome.tabs.update(tabId, { active: true });
        await chrome.windows.update(tab.windowId, { focused: true });
        return;
      } catch { /* tab vừa đóng */ }
    }
    const src = N.SOURCES.find(s => s.id === sourceId);
    if (src) await chrome.tabs.create({ url: src.openUrl });
  }

  async function openSettings() {
    const url = chrome.runtime.getURL("notify/notify-settings.html");
    const [tab] = await chrome.tabs.query({ url });
    if (tab) {
      await chrome.tabs.update(tab.id, { active: true });
      await chrome.windows.update(tab.windowId, { focused: true });
    } else {
      await chrome.tabs.create({ url });
    }
  }

  async function testAlert() {
    const settings = await getSettings();
    const id = N.SOURCES[0].id;
    const pending = await getSession(PENDING_KEY, {});
    pending[id] = { count: 3, at: Date.now(), test: true };
    await setSession(PENDING_KEY, pending);
    await setSession(SNOOZE_KEY, 0);
    await systemNotify(id, 3, settings, true);
    await syncAlerts();
  }

  async function status() {
    const settings = await getSettings();
    const agg = aggregate(await getSession(STATE_KEY, {}));
    let notifyLevel = "unknown";
    try { notifyLevel = await chrome.notifications.getPermissionLevel(); } catch { /* Chrome cũ */ }
    const allSites = await chrome.permissions.contains({ origins: ["<all_urls>"] });
    const siteSettings = await chrome.permissions.contains({ permissions: ["contentSettings"] });
    const snoozeUntil = await getSession(SNOOZE_KEY, 0);
    const pending = await getSession(PENDING_KEY, {});
    return {
      settings, sources: agg, total: totalUnread(agg, settings), now: Date.now(), notifyLevel, allSites, siteSettings,
      snoozeUntil: snoozeUntil > Date.now() ? snoozeUntil : 0, pending: Object.keys(pending), sound: !!chrome.offscreen,
      quiet: Object.keys(pending).filter(id => pending[id].quiet), viewing: await viewingSources(settings)
    };
  }

  // Cài / reload / cập nhật extension: script cũ trong các tab đang mở đã ngừng (xem notify-watch.js), Chrome không tự
  // gắn script mới vào tab cũ -> gắn lại: theo dõi số vào các tab chat, popup vào mọi tab web đang mở.
  chrome.runtime.onInstalled.addListener(async () => {
    const tabs = await chrome.tabs.query({ url: ["http://*/*", "https://*/*"] });
    for (const t of tabs) {
      const target = { tabId: t.id };
      if (N.findSource(t.url)) {
        chrome.scripting.executeScript({ target, files: ["notify/notify-sources.js", "notify/notify-favicon.js", "notify/notify-page-count.js", "notify/notify-watch.js"] }).catch(() => {});
      }
      chrome.scripting.executeScript({ target, files: ["notify/notify-popup.js"] }).catch(() => { /* trang không cho chạy script */ });
    }
  });

  // Mọi việc đọc - sửa - ghi trạng thái chạy lần lượt (báo cáo dồn dập từ nhiều tab cùng lúc)
  let queue = Promise.resolve();
  const serial = fn => (queue = queue.then(fn).catch(() => {}));

  chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    switch (msg?.type) {
      case "HP_NOTIFY_REPORT":
        serial(() => onReport(msg, sender));
        return;
      case "HP_NOTIFY_OPEN":
        serial(() => openSource(msg.source)).finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_SNOOZE":
        serial(() => snooze(Number(msg.minutes) || 5)).finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_FOCUS":
        focusSource(msg.source).finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_OPEN_SETTINGS":
        openSettings().finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_STATUS":
        status().then(sendResponse);
        return true;
      case "HP_NOTIFY_TEST":
        serial(testAlert).finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_SOUND_TEST":
        getSettings().then(s => sound("once", msg.volume ?? s.volume)).finally(() => sendResponse());
        return true;
      case "HP_NOTIFY_SETTINGS_CHANGED":
        serial(async () => {
          const settings = await getSettings();
          applyIdleInterval(settings);
          const state = await getSession(STATE_KEY, {});
          if (!settings.keepTabsAwake) {
            for (const id of await getSession(KEPT_KEY, [])) await releaseTab(id);
          } else {
            for (const e of Object.values(state)) await keepAwake(e.tabId, settings);
          }
          // Nguồn vừa tắt: rời danh sách chờ
          const pending = await getSession(PENDING_KEY, {});
          for (const id of Object.keys(pending)) if (settings.sources[id]?.enabled === false) delete pending[id];
          await setSession(PENDING_KEY, pending);
          await updateBadge(aggregate(state), settings);
          await syncAlerts();
        }).finally(() => sendResponse());
        return true;
    }
  });

  chrome.alarms?.onAlarm.addListener(alarm => {
    if (alarm.name === SNOOZE_ALARM) serial(endSnooze);
  });

  chrome.notifications?.onClicked.addListener(id => {
    if (!id.startsWith("hp-notify:")) return;
    serial(() => openSource(id.slice("hp-notify:".length)));
    chrome.notifications.clear(id);
  });

  // Chuyển tab / cửa sổ / phần mềm: popup theo sang tab đang xem + luật "đang xem" (đầu file)
  const viewChanged = () => serial(async () => {
    if (Object.keys(await getSession(PENDING_KEY, {})).length) await onViewChange();
  });
  chrome.tabs.onActivated.addListener(viewChanged);
  chrome.windows.onFocusChanged.addListener(viewChanged);

  // Không động đậy đủ lâu / khóa máy
  const applyIdleInterval = s => { try { chrome.idle?.setDetectionInterval(Math.max(15, s.idleSeconds || 60)); } catch { /* Chrome cũ */ } };
  getSettings().then(applyIdleInterval);
  chrome.idle?.onStateChanged.addListener(state => {
    if (state === "idle" || state === "locked") serial(onIdle);
  });

  chrome.tabs.onRemoved.addListener(tabId => serial(async () => {
    await dropTab(tabId);
    const kept = await getSession(KEPT_KEY, []);
    if (kept.includes(tabId)) await setSession(KEPT_KEY, kept.filter(id => id !== tabId));
    const popupTabs = await getSession(POPUP_TABS_KEY, []);
    if (popupTabs.includes(tabId)) await setSession(POPUP_TABS_KEY, popupTabs.filter(id => id !== tabId));
  }));

  // Tab chuyển trang: trang mới chưa có popup; tab chat đi chỗ khác thì bỏ theo dõi + trả lại chế độ ngủ đông.
  // Trang vừa tải xong mà đang có tin chờ -> vẽ popup lên trang mới.
  chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => serial(async () => {
    if (changeInfo.url && !N.findSource(changeInfo.url)) {
      await dropTab(tabId);
      await releaseTab(tabId);
    }
    if (changeInfo.status === "complete" && tab.active) {
      const popupTabs = await getSession(POPUP_TABS_KEY, []);
      if (popupTabs.includes(tabId)) await setSession(POPUP_TABS_KEY, popupTabs.filter(id => id !== tabId));
    }
    // Tab đang xem đổi trang (vào / rời trang chat) hoặc tải xong: luật "đang xem" + vẽ lại popup
    if (tab.active && (changeInfo.url || changeInfo.status === "complete")) {
      if (Object.keys(await getSession(PENDING_KEY, {})).length) await onViewChange();
    }
  }));
})();
