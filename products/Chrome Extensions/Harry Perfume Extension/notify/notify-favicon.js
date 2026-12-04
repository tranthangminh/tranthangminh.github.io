// Báo tin nhắn - đọc số tin chưa đọc trên ICON TAB (favicon) cho trang không ghi số lên tiêu đề (Zalo: tiêu đề
// "Zalo - Tên", số nằm trong chấm đỏ trên icon, icon do trang tự vẽ thành ảnh data:image/png).
// Chỉ xem ảnh icon của chính tab (không đọc tin nhắn, không gọi API):
//   1. Tìm chấm đỏ lớn nhất trên icon. Không có -> không có tin chưa đọc.
//   2. Lấy phần chữ trắng nằm trong chấm đỏ, so khuôn NGUYÊN CHUỖI với "1".."99", "1+".."9+", "99+" vẽ bằng vài font
//      thường gặp (Arial, Roboto, Segoe UI...) -> ra số. "9+" / "99+" -> 9 / 99. (Thử 03/12/2026: icon 96 / 64px đọc đúng
//      mọi số với font không chân; icon 32px thường không khớp -> không đọc, không đọc sai.)
//   3. So không khớp (font lạ, hình quá nhỏ) -> count = null: notify-watch.js tự đoán theo việc icon đổi hình.
(function () {
  if (globalThis.HP_NOTIFY_FAVICON) return;

  // So nguyên cả chuỗi (không tách từng ký tự: icon nhỏ thì các số dính nhau)
  const GW = 20, GH = 12;         // lưới so khuôn (ngang x dọc), kéo giãn theo khung chữ
  const MAX_SCORE = 0.09;         // sai khác tối đa còn coi là khớp
  const LABELS = [
    ...Array.from({ length: 99 }, (_, i) => String(i + 1)),
    ...Array.from({ length: 9 }, (_, i) => `${i + 1}+`), "99+"
  ];
  const FONTS = [
    "bold 48px Arial", "48px Arial", "bold 48px Roboto", "500 48px Roboto", "bold 48px 'Segoe UI'",
    "600 48px 'Segoe UI'", "bold 48px Helvetica", "bold 48px Tahoma", "bold 48px Verdana", "bold 48px sans-serif"
  ];

  // ---------- Lưới so khuôn ----------
  // ink: Float32Array w*h (0..1 độ đậm nét chữ). Cắt sát chữ rồi chia lưới GW x GH (lấy mẫu 4x4 mỗi ô).
  function toGrid(ink, w, h) {
    let x0 = w, y0 = h, x1 = -1, y1 = -1;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        if (ink[y * w + x] > 0.35) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
    }
    if (x1 < 0) return null;
    const cw = x1 - x0 + 1, ch = y1 - y0 + 1;
    const g = new Float32Array(GW * GH);
    const S = 4;
    for (let gy = 0; gy < GH; gy++) {
      for (let gx = 0; gx < GW; gx++) {
        let sum = 0;
        for (let sy = 0; sy < S; sy++) {
          for (let sx = 0; sx < S; sx++) {
            const x = x0 + Math.min(cw - 1, Math.floor(((gx + (sx + 0.5) / S) / GW) * cw));
            const y = y0 + Math.min(ch - 1, Math.floor(((gy + (sy + 0.5) / S) / GH) * ch));
            sum += ink[y * w + x];
          }
        }
        g[gy * GW + gx] = sum / (S * S);
      }
    }
    return { grid: g, aspect: cw / ch };
  }

  let templates = null;
  function getTemplates() {
    if (templates) return templates;
    templates = [];
    const W = 160, H = 72;
    const cv = new OffscreenCanvas(W, H);
    const ctx = cv.getContext("2d", { willReadFrequently: true });
    for (const font of FONTS) {
      for (const label of LABELS) {
        ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H);
        ctx.fillStyle = "#fff"; ctx.font = font; ctx.textBaseline = "middle"; ctx.textAlign = "center";
        ctx.fillText(label, W / 2, H / 2);
        const px = ctx.getImageData(0, 0, W, H).data;
        const ink = new Float32Array(W * H);
        for (let i = 0; i < W * H; i++) ink[i] = px[i * 4] / 255;
        const t = toGrid(ink, W, H);
        if (t) templates.push({ label, ...t });
      }
    }
    return templates;
  }

  function classify(obs) {
    let best = null;
    for (const t of getTemplates()) {
      const ar = Math.abs(Math.log(obs.aspect / t.aspect));
      if (ar > 0.45) continue;
      let d = 0;
      for (let i = 0; i < obs.grid.length; i++) d += (obs.grid[i] - t.grid[i]) ** 2;
      d = d / obs.grid.length + 0.1 * ar;
      if (!best || d < best.score) best = { label: t.label, score: d };
    }
    return best;
  }

  // ---------- Đọc ảnh icon ----------
  const isRed = (d, i) => d[i + 3] > 100 && d[i] >= 150 && d[i] - d[i + 1] >= 70 && d[i] - d[i + 2] >= 70;
  // Độ đậm nét chữ trắng trên nền đỏ (viền chữ hồng nhạt = nửa đậm)
  const inkOf = (d, i) => Math.max(0, Math.min(1, (Math.min(d[i + 1], d[i + 2]) - 70) / 160));

  // ImageData -> { badge, count, text }
  function readPixels(img) {
    const { width: w, height: h, data: d } = img;
    // Chấm đỏ lớn nhất (nối 4 hướng)
    const seen = new Uint8Array(w * h);
    let best = null;
    for (let p = 0; p < w * h; p++) {
      if (seen[p] || !isRed(d, p * 4)) continue;
      const comp = [];
      const stack = [p];
      seen[p] = 1;
      while (stack.length) {
        const q = stack.pop();
        comp.push(q);
        const x = q % w, y = (q - x) / w;
        for (const [nx, ny] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) {
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          const n = ny * w + nx;
          if (!seen[n] && isRed(d, n * 4)) { seen[n] = 1; stack.push(n); }
        }
      }
      if (!best || comp.length > best.length) best = comp;
    }
    if (!best || best.length < w * h * 0.01) return { badge: false, count: 0, text: "" };

    // Mỗi hàng: khoảng giữa điểm đỏ trái nhất và phải nhất của chấm -> nét chữ trắng bên trong
    const left = new Int32Array(h).fill(w), right = new Int32Array(h).fill(-1);
    for (const q of best) {
      const x = q % w, y = (q - x) / w;
      if (x < left[y]) left[y] = x;
      if (x > right[y]) right[y] = x;
    }
    const ink = new Float32Array(w * h);
    for (let y = 0; y < h; y++) {
      for (let x = left[y] + 1; x < right[y]; x++) {
        const i = (y * w + x) * 4;
        if (d[i + 3] > 100 && !isRed(d, i)) ink[y * w + x] = inkOf(d, i);
      }
    }
    const obs = toGrid(ink, w, h);
    if (!obs) return { badge: true, count: null, text: "" };
    const r = classify(obs);
    if (!r || r.score > MAX_SCORE) return { badge: true, count: null, text: "?", score: r ? r.score : null };
    return { badge: true, count: parseInt(r.label, 10), text: r.label, score: r.score };
  }

  // ---------- Icon của tab ----------
  function iconLink() {
    const links = [...document.querySelectorAll("link[rel]")].filter(l => /(^|\s)icon(\s|$)/i.test(l.rel) && l.href);
    // Ưu tiên icon do trang tự vẽ (data:), sau đó icon khai báo sau cùng
    return links.find(l => l.href.startsWith("data:")) || links[links.length - 1] || null;
  }

  function hash(s) {
    let x = 2166136261;
    for (let i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); }
    return (x >>> 0).toString(36) + ":" + s.length;
  }

  async function toBlob(href) {
    const m = href.match(/^data:([^;,]*)(;base64)?,(.*)$/s);
    if (m) {
      // Giải mã tại chỗ (không tải gì): tránh CSP của trang
      const raw = m[2] ? atob(m[3]) : decodeURIComponent(m[3]);
      const bytes = new Uint8Array(raw.length);
      for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
      return new Blob([bytes], { type: m[1] || "image/png" });
    }
    const r = await fetch(href, { credentials: "omit" });
    return r.blob();
  }

  let cache = { href: null, result: null };
  // -> { badge, count (số / null nếu không đọc được), text, sig (dấu vân tay của icon) }
  async function read() {
    const link = iconLink();
    if (!link) return { badge: false, count: 0, text: "", sig: "" };
    const href = link.href;
    if (cache.href === href) return cache.result;
    let result;
    try {
      const bmp = await createImageBitmap(await toBlob(href));
      const S = Math.min(128, Math.max(bmp.width, 16));
      const cv = new OffscreenCanvas(S, Math.round((S * bmp.height) / bmp.width) || S);
      const ctx = cv.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(bmp, 0, 0, cv.width, cv.height);
      result = { ...readPixels(ctx.getImageData(0, 0, cv.width, cv.height)), sig: hash(href) };
    } catch {
      result = { badge: false, count: 0, text: "", sig: hash(href), error: true };
    }
    cache = { href, result };
    return result;
  }

  globalThis.HP_NOTIFY_FAVICON = { read, readPixels, iconLink };
})();
