// Chuyển sang tab Sapo đang mở sẵn (đúng URL, cho phép thêm ?query / #hash / /... phía sau), chưa có thì mở tab mới.
// Dùng chung cho dòng ghi chú giá (price-notice.js) và nút Sapo trên chai (sapo-pos-search.js). Panel giữ nguyên.
(function () {
  const SAPO_POS_URL = "https://harryperfume.mysapogo.com/admin/pos_v2/744521";
  // Sau khi mở, Sapo có thể tự đổi địa chỉ trang bán hàng -> tab nào còn ở khu bán hàng (/admin/pos...) cũng nhận
  const SAPO_POS_PREFIX = "https://harryperfume.mysapogo.com/admin/pos";

  // url: trang mở khi chưa có tab; prefix: tab có địa chỉ bắt đầu bằng prefix thì dùng lại. -> { tab, created }
  async function focusOrOpen(url, prefix) {
    prefix = prefix || url;
    let tab = null;
    try {
      const host = new URL(url).origin + "/*";
      const same = u => typeof u === "string" && u.startsWith(prefix) && !/^\d/.test(u.slice(prefix.length));
      const tabs = (await chrome.tabs.query({ url: host })).filter(t => same(t.url) || same(t.pendingUrl));
      tab = tabs.find(t => t.active) || tabs[0] || null;
    } catch { /* không đọc được danh sách tab: mở tab mới */ }
    if (tab) {
      tab = await chrome.tabs.update(tab.id, { active: true });
      await chrome.windows.update(tab.windowId, { focused: true });
      return { tab, created: false };
    }
    return { tab: await chrome.tabs.create({ url }), created: true };
  }

  // Trang bán hàng Sapo: dùng lại tab đang ở khu bán hàng, chưa có thì mở pos_v2/744521
  const focusOrOpenPos = () => focusOrOpen(SAPO_POS_URL, SAPO_POS_PREFIX);

  window.SapoTabs = { SAPO_POS_URL, focusOrOpen, focusOrOpenPos };
})();
