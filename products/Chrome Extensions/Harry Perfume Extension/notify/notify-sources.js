// Báo tin nhắn - danh sách nguồn chat đang theo dõi (dùng chung cho script trong trang chat, nền và trang cài đặt).
// Số tin chưa đọc chỉ lấy từ chính những gì trang hiển thị (số "(3) ..." trên tiêu đề tab; nguồn có
// countFrom: "favicon" thì đọc số trong chấm đỏ trên icon tab), không gọi API ẩn của các trang.
(function () {
  const SOURCES = [
    {
      id: "messenger",
      label: "Messenger",
      icon: "notify/icons/messenger.svg",
      openUrl: "https://www.messenger.com/",
      sitePatterns: ["https://www.messenger.com/*", "https://www.facebook.com/*"],
      matches: url => url.hostname.endsWith("messenger.com") ||
        (url.hostname.endsWith("facebook.com") && url.hostname !== "business.facebook.com" && url.pathname.startsWith("/messages"))
    },
    {
      id: "meta-page",
      label: "Fanpage (Meta Business Suite)",
      icon: "notify/icons/meta-business.svg",
      openUrl: "https://business.facebook.com/latest/inbox/all",
      sitePatterns: ["https://business.facebook.com/*"],
      matches: url => url.hostname === "business.facebook.com" ||
        (url.hostname.endsWith("facebook.com") && url.pathname.startsWith("/latest/inbox"))
    },
    {
      id: "zalo",
      label: "Zalo",
      icon: "notify/icons/zalo.svg",
      openUrl: "https://chat.zalo.me/",
      sitePatterns: ["https://chat.zalo.me/*"],
      // Tiêu đề Zalo không có số ("Zalo - Tên"); số nằm trong chấm đỏ trên icon tab -> notify-favicon.js
      countFrom: "favicon",
      matches: url => url.hostname === "chat.zalo.me"
    },
    {
      id: "shopee",
      label: "Shopee Người bán",
      icon: "notify/icons/shopee.svg",
      openUrl: "https://banhang.shopee.vn/",
      sitePatterns: ["https://banhang.shopee.vn/*"],
      matches: url => url.hostname === "banhang.shopee.vn" || /^seller\.shopee\./.test(url.hostname)
    },
    {
      id: "tiktok-shop",
      label: "TikTok Shop Người bán",
      icon: "notify/icons/tiktok.svg",
      openUrl: "https://seller-vn.tiktok.com/",
      sitePatterns: ["https://seller-vn.tiktok.com/*"],
      matches: url => /^seller(-[a-z]+)?\.tiktok\.com$/.test(url.hostname) || url.hostname.endsWith("tiktokglobalshop.com")
    }
  ];

  // Nguồn của 1 URL (chuỗi hoặc URL); null nếu không phải trang chat đang theo dõi
  function findSource(href) {
    try {
      const url = href instanceof URL ? href : new URL(href);
      return SOURCES.find(s => s.matches(url)) || null;
    } catch {
      return null;
    }
  }

  // "(3) Messenger", "Messenger (12)", "(99+) Inbox" -> 3 / 12 / 99. Không có số -> 0
  function countFromTitle(title) {
    const m = String(title || "").match(/\((\d{1,4})\+?\)/);
    return m ? parseInt(m[1], 10) : 0;
  }

  // Trang đăng nhập: chưa đọc được số cho tới khi đăng nhập xong
  function looksSignedOut(href) {
    return /\/(login|signin|sign-in|account\/login|checkpoint)\b/i.test(String(href));
  }

  globalThis.HP_NOTIFY = { SOURCES, findSource, countFromTitle, looksSignedOut };
})();
