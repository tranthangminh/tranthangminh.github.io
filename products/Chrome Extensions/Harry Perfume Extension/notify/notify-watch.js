// Báo tin nhắn - chạy trong tab Messenger / Fanpage / Zalo / Shopee Người bán / TikTok Shop Người bán (chỉ khung chính
// của tab). Đọc số tin chưa đọc mà trang hiện trên tiêu đề tab (hoặc trên icon tab: Zalo, xem notify-favicon.js) rồi
// báo về nền (notify-background.js). Meta Business Suite: đọc chấm số trên trang, xem notify-page-count.js.
// Không bấm, không gửi gì trên trang.
(function () {
  const N = globalThis.HP_NOTIFY;
  if (!N || window.top !== window) return;
  // Chỉ 1 bản đang sống mỗi tab (xem notify-popup.js)
  if (window.__hpNotifyWatchAlive?.()) return;
  window.__hpNotifyWatchAlive = () => !!chrome.runtime?.id;

  const lastSent = {}; // sourceId -> lần báo trước
  let heartbeat = null;
  const onNav = () => report(false);

  // Extension vừa reload / gỡ / tắt: script cũ còn sót trong tab không gửi được nữa (chrome.runtime ném lỗi
  // "Extension context invalidated" ngay lúc gọi) -> tự dừng hẳn. Bản mới chỉ chạy khi tải lại trang chat.
  function stop() {
    headObserver.disconnect();
    bodyObserver.disconnect();
    clearTimeout(bodyTimer);
    clearInterval(heartbeat);
    for (const h of Object.values(holds)) clearTimeout(h.zeroTimer);
    window.navigation?.removeEventListener("currententrychange", onNav);
  }

  // ---------- Đọc số ----------
  // Icon tab (Zalo): đọc được số thì dùng số; có chấm đỏ mà không đọc được số -> đoán: mỗi lần icon đổi hình là
  // thêm 1 tin (approx = true, popup ghi "Có tin nhắn mới" thay cho số).
  let guess = 0;
  let badgeSig = null;
  async function readCount(source) {
    if (source.countFrom === "favicon" && globalThis.HP_NOTIFY_FAVICON) {
      const r = await globalThis.HP_NOTIFY_FAVICON.read();
      if (!r.badge) { guess = 0; badgeSig = null; return { has: false, count: 0, approx: false }; }
      if (r.count != null) { guess = r.count; badgeSig = r.sig; return { has: true, count: r.count, approx: false }; }
      if (r.sig !== badgeSig) guess += 1;
      badgeSig = r.sig;
      return { has: true, count: Math.max(1, guess), approx: true };
    }
    // Số nằm trên trang (Meta Business Suite: dòng "Tất cả tin nhắn" của Hộp thư, xem notify-page-count.js)
    if (source.countFrom === "page" && globalThis.HP_NOTIFY_PAGE) {
      const r = globalThis.HP_NOTIFY_PAGE.read(source.id);
      return { has: r.count > 0, count: r.count, approx: false };
    }
    const title = document.title || "";
    const has = /\(\d{1,4}\+?\)/.test(title);
    return { has, count: has ? N.countFromTitle(title) : 0, approx: false };
  }

  // Messenger / Facebook có tin mới thì tiêu đề nhấp nháy: "(1) Messenger" <-> "Tên đã nhắn tin cho bạn". Lúc không
  // thấy số KHÔNG có nghĩa là đã đọc hết -> giữ số cũ; chỉ báo 0 khi không thấy số liên tục ZERO_HOLD_MS
  // (nếu không popup sẽ hiện - tắt liên tục theo nhịp nhấp nháy).
  // Giữ số riêng cho từng nguồn (1 tab có thể là 2 nguồn: Hộp thư Business Suite = tin nhắn + bình luận)
  const ZERO_HOLD_MS = 10000;
  const holds = {}; // sourceId -> { lastCount, lastApprox, noCountSince, zeroTimer }

  function holdZero(r, id) {
    const h = holds[id] || (holds[id] = { lastCount: 0, lastApprox: false, noCountSince: 0, zeroTimer: null });
    if (r.has) {
      h.noCountSince = 0;
      clearTimeout(h.zeroTimer); h.zeroTimer = null;
      h.lastCount = r.count; h.lastApprox = r.approx;
      return r;
    }
    if (!h.lastCount) return { has: false, count: 0, approx: false };
    if (!h.noCountSince) h.noCountSince = Date.now();
    if (Date.now() - h.noCountSince >= ZERO_HOLD_MS) { h.lastCount = 0; return { has: false, count: 0, approx: false }; }
    // Hết thời gian chờ mà vẫn không thấy số -> báo lại (lúc đó mới ra 0)
    if (!h.zeroTimer) h.zeroTimer = setTimeout(() => { h.zeroTimer = null; report(false); }, ZERO_HOLD_MS - (Date.now() - h.noCountSince) + 50);
    return { has: true, count: h.lastCount, approx: h.lastApprox };
  }

  // Đọc icon là việc bất đồng bộ: báo lần lượt, đang đọc mà có thay đổi thì đọc lại 1 lần nữa sau đó
  let busy = false, again = false, againForce = false;
  async function report(force) {
    if (!chrome.runtime?.id) { stop(); return; }
    if (busy) { again = true; againForce = againForce || force; return; }
    busy = true;
    try {
      for (const source of N.findSources(location.href)) {
        if (source.countFrom === "page") watchBody();
        const r = holdZero(await readCount(source), source.id);
        const payload = {
          type: "HP_NOTIFY_REPORT",
          source: source.id,
          count: r.count,
          approx: r.approx,
          titleHasCount: r.count > 0,
          signedOut: N.looksSignedOut(location.href)
        };
        const key = JSON.stringify(payload);
        if (!force && key === lastSent[source.id]) continue;
        lastSent[source.id] = key;
        try {
          chrome.runtime.sendMessage(payload).catch(() => {
            // Nền đang khởi động lại: nhịp kế tiếp gửi lại
            lastSent[source.id] = null;
          });
        } catch {
          stop();
          return;
        }
      }
    } catch { /* đọc icon lỗi: nhịp sau đọc lại */ } finally {
      busy = false;
      if (again) { const f = againForce; again = againForce = false; report(f); }
    }
  }

  // Tiêu đề / icon đổi: theo dõi <head> (trang thay cả thẻ, chỉ chữ bên trong, hoặc đổi href của icon)
  const headObserver = new MutationObserver(() => report(false));
  function watchHead() {
    const head = document.head || document.documentElement;
    if (head) headObserver.observe(head, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["href"] });
  }

  // Nguồn đọc số trên trang (countFrom: "page"): trang đổi liên tục -> gom lại, tối đa 2 lần/giây mới đọc số.
  // Dùng MutationObserver (không dùng hẹn giờ lặp) vì Chrome làm chậm hẹn giờ của tab nền xuống 1 phút/lần.
  let bodyTimer = null;
  let bodyWatched = false;
  const bodyObserver = new MutationObserver(() => {
    if (!bodyTimer) bodyTimer = setTimeout(() => { bodyTimer = null; report(false); }, 500);
  });
  function watchBody() {
    if (bodyWatched || !document.body) return;
    bodyWatched = true;
    bodyObserver.observe(document.body, { subtree: true, childList: true, characterData: true });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { watchHead(); report(true); }, { once: true });
  } else {
    watchHead();
    report(true);
  }

  // Chuyển trang kiểu SPA (ví dụ Facebook đi vào /messages) + nhịp 30 giây để nền biết trang vẫn đang mở
  // (trạng thái "Đang theo dõi" ở trang cài đặt)
  window.navigation?.addEventListener("currententrychange", onNav);
  heartbeat = setInterval(() => report(true), 30000);
})();
