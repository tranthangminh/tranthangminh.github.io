// Báo tin nhắn - nút chuông ở header panel (bên trái nút Làm mới): số đỏ = tổng tin chưa đọc của các trang chat
// đang theo dõi; bấm mở trang cài đặt (notify-settings.html).
(function () {
  const btn = document.getElementById("btnNotify");
  const count = document.getElementById("notifyCount");
  if (!btn || !count) return;

  function paint(total) {
    count.textContent = total ? (total > 99 ? "99+" : String(total)) : "";
    btn.title = total ? `Báo tin nhắn - ${total} tin chưa đọc` : "Báo tin nhắn";
  }

  btn.addEventListener("click", () => chrome.runtime.sendMessage({ type: "HP_NOTIFY_OPEN_SETTINGS" }).catch(() => {}));

  // Nền báo ngay khi tổng đổi; lúc mở panel thì hỏi 1 lần
  chrome.runtime.onMessage.addListener(msg => {
    if (msg?.type === "HP_NOTIFY_TOTAL") paint(msg.total);
  });
  chrome.runtime.sendMessage({ type: "HP_NOTIFY_STATUS" }).then(st => paint(st?.total || 0)).catch(() => {});
})();
