// Báo tin nhắn - đọc số tin chưa đọc hiện NGAY TRÊN TRANG (nguồn countFrom: "page").
// Meta Business Suite: tiêu đề tab luôn là "Meta Business Suite", icon tab không có chấm số. Số chưa đọc nằm ở danh sách
// bên trái của Hộp thư, mỗi dòng 1 chấm số "2" / "9+" kèm chữ ẩn cho trình đọc màn hình "10 new ..." (số đầy đủ).
// Nguồn "meta-page" (Fanpage) = dòng "Tất cả tin nhắn" (/latest/inbox/all); nguồn "meta-comments" (Bình luận Fanpage)
// = "Bình luận trên Facebook" (/latest/inbox/facebook) + "Bình luận trên Instagram" (/latest/inbox/instagram). Chỉ đọc chữ trang đang hiện, không bấm, không gọi API.
(function () {
  if (window.top !== window) return;

  const isBadge = el => el.children.length === 0 && /^\d{1,3}\+?$/.test(el.textContent.trim());

  // Các dòng được đếm cho từng nguồn (so đúng đường dẫn, không so chữ -> đổi ngôn ngữ vẫn chạy). "instagram_direct"
  // (tin nhắn Instagram) đã nằm trong "Tất cả tin nhắn" nên không đếm riêng.
  const META_ROWS = {
    "meta-page": ["/latest/inbox/all"],
    "meta-comments": ["/latest/inbox/facebook", "/latest/inbox/instagram"]
  };

  // Số trên 1 dòng: không có link -> null; có link mà không có chấm -> 0; "9+" kèm "10 new" -> 10
  function rowCount(path) {
    const links = [...document.querySelectorAll(`a[href*="${path}"]`)]
      .filter(a => { try { return new URL(a.href, location.href).pathname.replace(/\/$/, "") === path; } catch { return false; } });
    if (!links.length) return null;
    for (const a of links) {
      if (![...a.querySelectorAll("span, div")].some(isBadge)) continue;
      // Đọc riêng từng đoạn chữ (ghép cả link thì "2" + "2 new" dính thành "22"), lấy số đứng đầu mỗi đoạn
      const nums = [];
      const walk = document.createTreeWalker(a, NodeFilter.SHOW_TEXT);
      for (let t = walk.nextNode(); t; t = walk.nextNode()) {
        const m = t.nodeValue.match(/^\s*(\d{1,4})\+?(\s|$)/);
        if (m) nums.push(Number(m[1]));
      }
      const n = Math.max(0, ...nums);
      if (n > 0) return n;
    }
    return 0;
  }

  // Meta Business Suite -> { found, count, parts }. found = false: trang đang mở không có danh sách Hộp thư
  // (đang ở trang khác của Business Suite) nên không biết số.
  function metaInbox(rows) {
    const parts = rows.map(rowCount);
    if (parts.every(n => n == null)) return { found: false, count: 0, parts };
    return { found: true, count: parts.reduce((s, n) => s + (n || 0), 0), parts };
  }

  globalThis.HP_NOTIFY_PAGE = {
    read: sourceId => (META_ROWS[sourceId] ? metaInbox(META_ROWS[sourceId]) : { found: false, count: 0 })
  };
})();
