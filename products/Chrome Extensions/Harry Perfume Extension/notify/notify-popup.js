// Báo tin nhắn - popup GIỮA trang đang xem (kiểu popup quảng cáo: nền tối mờ phủ cả trang, hộp ở giữa), chỉ khung chính
// của tab. Nền (notify-background.js) gửi HP_NOTIFY_STATE = toàn bộ danh sách chờ (mỗi nguồn 1 dòng); danh sách rỗng =
// đóng popup. KHÔNG có nút đóng / bấm ra ngoài / Esc: chỉ tắt bằng **Mở** (từng dòng) hoặc **Hẹn 5 / 15 phút**.
// Dựng trong shadow root đóng với CSS riêng (notify-popup.css): CSS của trang không đụng được vào popup và ngược lại.
// CSS (dạng chữ) và icon (dạng data:) do nền gửi kèm tin nhắn - KHÔNG tải địa chỉ chrome-extension:// trong trang
// (YouTube & trang tương tự làm Chrome ghi lỗi "Unsafe attempt to load URL" vào danh sách Lỗi của extension).
// Màu theo theme Harry Perfume (khóa "theme" trong chrome.storage.local).
(function () {
  if (window.top !== window) return;
  if (location.protocol === "chrome-extension:") return;
  // Chỉ 1 bản đang sống mỗi tab (bản từ manifest + bản gắn lại lúc cài extension có thể trùng); bản của extension
  // cũ (đã reload) trả về false nên không chặn bản mới
  if (window.__hpNotifyPopupAlive?.()) return;
  window.__hpNotifyPopupAlive = () => !!chrome.runtime?.id;

  let host = null;
  let overlay = null;
  let list = null;

  // Gửi về nền; extension đã reload (script cũ còn sót trong tab) thì bỏ qua thay vì ném lỗi
  // "Extension context invalidated"
  function send(msg) {
    try {
      if (chrome.runtime?.id) chrome.runtime.sendMessage(msg).catch(() => {});
    } catch { /* extension đã reload */ }
  }

  function close() {
    if (!host) return;
    overlay.classList.add("out");
    const h = host;
    host = null;
    setTimeout(() => h.remove(), 180);
  }

  function button(cls, text, onClick) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = cls;
    b.textContent = text;
    b.addEventListener("click", onClick);
    return b;
  }

  async function ensureHost(cssText) {
    if (host && document.documentElement.contains(host)) return;
    host = document.createElement("hp-notify-host");
    host.style.cssText = "all: initial; position: fixed; inset: 0; z-index: 2147483647;";
    const root = host.attachShadow({ mode: "closed" });
    const css = document.createElement("style");
    css.textContent = cssText || "";

    overlay = document.createElement("div");
    overlay.className = "overlay";

    const box = document.createElement("div");
    box.className = "box";
    box.setAttribute("role", "alertdialog");
    box.setAttribute("aria-label", "Có tin nhắn mới");

    const head = document.createElement("div");
    head.className = "head";
    const bell = document.createElement("span");
    bell.className = "bell";
    bell.textContent = "🔔";
    const title = document.createElement("div");
    title.className = "head-title";
    title.textContent = "Có tin nhắn mới";
    const gear = button("gear", "⚙", () => send({ type: "HP_NOTIFY_OPEN_SETTINGS" }));
    gear.title = "Cài đặt báo tin nhắn";
    gear.setAttribute("aria-label", "Cài đặt báo tin nhắn");
    head.append(bell, title, gear);

    list = document.createElement("div");
    list.className = "list";

    const foot = document.createElement("div");
    foot.className = "foot";
    foot.append(
      button("snooze", "⏰ Hẹn 5 phút", () => { send({ type: "HP_NOTIFY_SNOOZE", minutes: 5 }); close(); }),
      button("snooze", "⏰ Hẹn 15 phút", () => { send({ type: "HP_NOTIFY_SNOOZE", minutes: 15 }); close(); })
    );

    box.append(head, list, foot);
    overlay.appendChild(box);
    root.append(css, overlay);
    document.documentElement.appendChild(host);

    try {
      const { theme } = await chrome.storage.local.get("theme");
      overlay.classList.toggle("light", theme === "light");
    } catch { /* không đọc được storage */ }
  }

  function rowEl(r) {
    const row = document.createElement("div");
    row.className = "row";
    row.dataset.source = r.source;

    const icon = document.createElement("img");
    icon.className = "icon";
    icon.alt = "";
    if (r.iconData) icon.src = r.iconData;

    const body = document.createElement("div");
    body.className = "body";
    const name = document.createElement("div");
    name.className = "title";
    name.textContent = r.label;
    const text = document.createElement("div");
    text.className = "text";
    text.textContent = r.text;
    body.append(name, text);

    row.append(icon, body, button("open", "Mở", () => {
      row.remove();
      if (!list.children.length) close();
      send({ type: "HP_NOTIFY_OPEN", source: r.source });
    }));
    return row;
  }

  async function render(msg) {
    const rows = Array.isArray(msg.rows) ? msg.rows : [];
    if (!rows.length) { close(); return; }
    await ensureHost(msg.css);
    list.replaceChildren(...rows.map(rowEl));
  }

  chrome.runtime.onMessage.addListener(msg => {
    if (msg?.type === "HP_NOTIFY_STATE") render(msg);
  });
})();
