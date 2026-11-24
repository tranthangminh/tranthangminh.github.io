// =========================================================================
// CẤU HÌNH
// API Key / Secret KHÔNG để trong code nữa. Vào Apps Script → ⚙️ Project Settings
// → Script Properties → thêm 2 dòng:
//    SAPO_API_KEY    = <api key>
//    SAPO_API_SECRET = <api secret>
// =========================================================================
const SHOP_NAME = "harryperfume";
const MAX_ROWS_PER_PUSH = 400;          // Chặn lỡ tay chọn cả cột rồi đẩy hàng loạt. Muốn đẩy nhiều hơn thì tăng số này.
const LOG_SHEET_NAME = "LichSuDayLen"; // Tab lưu giá trị CŨ trên Sapo trước mỗi lần đẩy → dùng để khôi phục tay nếu cần.

let AUTH_HEADER_CACHE_ = null;

function getAuthHeader_() {
  if (AUTH_HEADER_CACHE_) return AUTH_HEADER_CACHE_;
  const props = PropertiesService.getScriptProperties();
  const key = props.getProperty("SAPO_API_KEY");
  const secret = props.getProperty("SAPO_API_SECRET");
  if (!key || !secret) {
    throw new Error("Chưa cài SAPO_API_KEY / SAPO_API_SECRET trong Project Settings → Script Properties.");
  }
  AUTH_HEADER_CACHE_ = "Basic " + Utilities.base64Encode(key + ":" + secret);
  return AUTH_HEADER_CACHE_;
}

// Gọi API Sapo, tự thử lại khi bị giới hạn tốc độ (429) hoặc lỗi server (5xx).
// PUT ở đây là gán giá trị tuyệt đối nên thử lại không bị cộng dồn.
function sapoRequest_(method, path, payloadObj) {
  const url = `https://${SHOP_NAME}.mysapo.net/admin/${path}`;
  const options = {
    method: method,
    headers: { "Authorization": getAuthHeader_() },
    contentType: "application/json",
    muteHttpExceptions: true
  };
  if (payloadObj) options.payload = JSON.stringify(payloadObj);

  let res = null;
  for (let attempt = 1; attempt <= 4; attempt++) {
    res = UrlFetchApp.fetch(url, options);
    const code = res.getResponseCode();
    if ((code === 429 || code >= 500) && attempt < 4) {
      Utilities.sleep(2000 * attempt);
      continue;
    }
    break;
  }
  return { code: res.getResponseCode(), body: res.getContentText() };
}

// Tải HẾT các trang trước, lỗi giữa chừng thì báo lỗi luôn (không ghi dữ liệu dở dang ra sheet).
function sapoFetchAll_(resource, listKey, extraQuery) {
  const all = [];
  let page = 1;
  while (true) {
    const res = sapoRequest_("get", `${resource}.json?limit=250&page=${page}${extraQuery || ""}`);
    if (res.code !== 200) {
      throw new Error(`Tải ${resource} trang ${page} thất bại: HTTP ${res.code} - ${res.body.substring(0, 300)}`);
    }
    const list = JSON.parse(res.body)[listKey] || [];
    if (!Array.isArray(list) || list.length === 0) break;
    list.forEach(x => all.push(x));
    page++;
    Utilities.sleep(300);
  }
  return all;
}

// =========================================================================
// 0. MENU
// ⬇️ Lấy về = xoá dữ liệu trong tab rồi ghi lại y như trên web (ghi đè).
// ⬆️ Đẩy lên = chỉ các dòng đang chọn, có xem trước + xác nhận.
// =========================================================================
function onOpen() {
  SpreadsheetApp.getUi().createMenu("⚡ Sapo")
    .addItem("⬇️ Lấy về TẤT CẢ (ghi đè sheet)", "layVeTatCa")
    .addSeparator()
    .addItem("⬇️ Lấy về Sản phẩm (ghi đè)", "menuLayVeSanPham")
    .addItem("⬇️ Lấy về Đơn hàng (ghi đè)", "menuLayVeDonHang")
    .addItem("⬇️ Lấy về Khách hàng (ghi đè)", "menuLayVeKhachHang")
    .addSeparator()
    .addItem("⬆️ Đẩy các dòng đang chọn lên Sapo", "dayThayDoiLenSapo")
    .addToUi();
}

// Lấy về: không hỏi xác nhận. Xong thì báo nhỏ ở góc (toast), lỗi thì hiện popup.
function runLayVe_(ten, fn) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  ss.toast(`Đang lấy ${ten} từ Sapo...`, "Sapo", 30);
  try {
    ss.toast(fn(), "✅ Xong", 10);
  } catch (e) {
    SpreadsheetApp.getUi().alert("Lỗi lấy " + ten, e.message + "\n\nSheet vẫn giữ nguyên dữ liệu cũ.", SpreadsheetApp.getUi().ButtonSet.OK);
  }
}

function menuLayVeSanPham()   { runLayVe_("Sản phẩm", layVeSanPham); }
function menuLayVeDonHang()   { runLayVe_("Đơn hàng", layVeDonHang); }
function menuLayVeKhachHang() { runLayVe_("Khách hàng", layVeKhachHang); }

// Xoá hết từ dòng 2 trở xuống (giữ dòng tiêu đề) rồi ghi dữ liệu mới. Chỉ gọi SAU KHI đã tải xong.
function ghiDeSheet_(sheet, rows, width) {
  const lastRow = sheet.getLastRow();
  if (lastRow > 1) sheet.getRange(2, 1, lastRow - 1, sheet.getLastColumn()).clearContent();
  if (rows.length > 0) sheet.getRange(2, 1, rows.length, width).setValues(rows);
}

// =========================================================================
// 1. LẤY VỀ SẢN PHẨM — ghi đè toàn bộ tab SanPham theo dữ liệu trên web
// Thứ tự dòng = thứ tự Sapo trả về. Cột không có trong danh sách sẽ bị để trống.
// =========================================================================
function layVeSanPham() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName("SanPham");
  if (!sheet) sheet = ss.insertSheet("SanPham");

  const defaultHeaders = [
    "Đường dẫn / Alias", "Tên sản phẩm", "Nội dung", "Nhà cung cấp", "Loại", "Tags", "Hiển thị",
    "Thuộc tính 1(Option1 Name)", "Giá trị thuộc tính 1(Option1 Value)",
    "Thuộc tính 2(Option2 Name)", "Giá trị thuộc tính 2(Option2 Value)",
    "Thuộc tính 3(Option3 Name)", "Giá trị thuộc tính 3(Option3 Value)",
    "Mã (SKU)", "Quản lý kho", "Số lượng", "Cho phép tiếp tục mua khi hết hàng(continue/deny)",
    "Variant Fulfillment Service", "Giá", "Giá so sánh", "Yêu cầu vận chuyển", "VAT",
    "Mã vạch(Barcode)", "Ảnh đại diện", "Chú thích ảnh", "Thẻ tiêu đề(SEO Title)",
    "Thẻ mô tả(SEO Description)", "Cân nặng", "Đơn vị cân nặng", "Ảnh phiên bản", "Mô tả ngắn",
    "Id sản phẩm", "Id tùy chọn"
  ];

  if (sheet.getLastRow() === 0) sheet.appendRow(defaultHeaders);

  const currentHeaders = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
  const headerMap = new Map();
  currentHeaders.forEach((h, idx) => headerMap.set(String(h).trim().toLowerCase(), idx));

  if (!headerMap.has("id tùy chọn")) throw new Error("Không tìm thấy cột 'Id tùy chọn' trên dòng tiêu đề tab SanPham!");

  // Tải hết từ Sapo trước. Lỗi thì dừng, sheet giữ nguyên.
  const products = sapoFetchAll_("products", "products", "");

  const newRows = [];

  products.forEach(p => {
    const alias = p.alias || "";
    const tenSP = p.name || p.title || "";
    const noiDung = (p.content || p.body_html || "").substring(0, 45000);
    const nhaCungCap = p.vendor || "";
    const loai = p.product_type || "";
    const tags = p.tags || "";
    const hienThi = (p.published_on || p.status === "active" || p.published) ? "TRUE" : "FALSE";

    const opt1Name = (p.options && p.options[0]) ? p.options[0].name : "";
    const opt2Name = (p.options && p.options[1]) ? p.options[1].name : "";
    const opt3Name = (p.options && p.options[2]) ? p.options[2].name : "";

    const mainImage = (p.images && p.images.length > 0) ? p.images[0] : (p.image || {});
    const anhDaiDien = mainImage.src || "";
    const chuThichAnh = mainImage.alt || "";

    const seoTitle = p.meta_title || p.page_title || "";
    const seoDesc = p.meta_description || "";
    const moTaNgan = p.summary || "";
    const idSanPham = p.id;

    (p.variants || []).forEach(v => {
      const tonKho = v.inventory_quantity !== undefined ? v.inventory_quantity : 0;

      let anhPhienBan = "";
      if (v.image_id && p.images) {
        const vImg = p.images.find(img => img.id === v.image_id);
        if (vImg) anhPhienBan = vImg.src;
      }

      const fieldMap = {
        "đường dẫn / alias": alias,
        "tên sản phẩm": tenSP,
        "nội dung": noiDung,
        "nhà cung cấp": nhaCungCap,
        "loại": loai,
        "tags": tags,
        "hiển thị": hienThi,
        "thuộc tính 1(option1 name)": opt1Name,
        "giá trị thuộc tính 1(option1 value)": v.option1 || "",
        "thuộc tính 2(option2 name)": opt2Name,
        "giá trị thuộc tính 2(option2 value)": v.option2 || "",
        "thuộc tính 3(option3 name)": opt3Name,
        "giá trị thuộc tính 3(option3 value)": v.option3 || "",
        "mã (sku)": v.sku ? `'${v.sku}` : "",
        "quản lý kho": v.inventory_management || "",
        "số lượng": tonKho,
        "cho phép tiếp tục mua khi hết hàng(continue/deny)": v.inventory_policy || "deny",
        "variant fulfillment service": v.fulfillment_service || "manual",
        "giá": v.price || 0,
        "giá so sánh": v.compare_at_price || 0,
        "yêu cầu vận chuyển": v.requires_shipping !== undefined ? (v.requires_shipping ? "TRUE" : "FALSE") : "TRUE",
        "vat": v.taxable !== undefined ? (v.taxable ? "TRUE" : "FALSE") : "FALSE",
        "mã vạch(barcode)": v.barcode ? `'${v.barcode}` : "",
        "ảnh đại diện": anhDaiDien,
        "chú thích ảnh": chuThichAnh,
        "thẻ tiêu đề(seo title)": seoTitle,
        "thẻ mô tả(seo description)": seoDesc,
        "cân nặng": v.grams !== undefined ? v.grams : (v.weight || 0),
        "đơn vị cân nặng": v.weight_unit || "g",
        "ảnh phiên bản": anhPhienBan,
        "mô tả ngắn": moTaNgan,
        "id sản phẩm": idSanPham,
        "id tùy chọn": v.id
      };

      newRows.push(currentHeaders.map(colHeader => {
        const k = String(colHeader).trim().toLowerCase();
        return fieldMap.hasOwnProperty(k) ? fieldMap[k] : "";
      }));
    });
  });

  ghiDeSheet_(sheet, newRows, currentHeaders.length);
  return `Sản phẩm: ${products.length} sản phẩm, ${newRows.length} dòng (biến thể).`;
}

// =========================================================================
// 2. ĐẨY THAY ĐỔI LÊN SAPO — CHỈ CÁC DÒNG ĐANG CHỌN, CHỈ TRƯỜNG ĐÃ KHÁC
// Quy trình: đọc sản phẩm hiện tại trên Sapo → so với sheet → hiện bảng xem trước
// (cũ → mới) → bấm YES → đọc lại Sapo lần nữa (Sapo vừa đổi thì bỏ qua) → đẩy →
// kiểm tra Sapo trả về đúng chưa → ghi log giá trị cũ vào tab LichSuDayLen.
// - Ô trống = KHÔNG đụng trường đó (không xoá được trường bằng cách để trống).
// - Chỉ đẩy vào trường mà Sapo thực sự trả về khi đọc (không đoán tên trường).
// - Sửa sản phẩm: KHÔNG BAO GIỜ gửi kèm danh sách biến thể / ảnh.
// =========================================================================
// enabled: true = cho đẩy, false = khoá. level: product (chung cả SP), image (ảnh đại diện), variant (từng dòng).
const PUSH_FIELDS = [
  { header: "tên sản phẩm",  ten: "Tên",           level: "product", keys: ["name", "title"], type: "text",  enabled: true },
  { header: "nhà cung cấp",  ten: "Nhà cung cấp",  level: "product", keys: ["vendor"],        type: "text",  enabled: true },
  { header: "loại",          ten: "Loại",          level: "product", keys: ["product_type"],  type: "text",  enabled: true },
  { header: "tags",          ten: "Tags",          level: "product", keys: ["tags"],          type: "tags",  enabled: true },
  { header: "chú thích ảnh", ten: "Chú thích ảnh", level: "image",   keys: ["alt"],           type: "text",  enabled: true },
  { header: "giá trị thuộc tính 1(option1 value)", ten: "Thuộc tính 1", level: "variant", keys: ["option1"], type: "text", enabled: true },
  { header: "mã (sku)",          ten: "SKU",     level: "variant", keys: ["sku"],     type: "code",  enabled: true },
  { header: "mã vạch(barcode)",  ten: "Mã vạch", level: "variant", keys: ["barcode"], type: "code",  enabled: true },
  { header: "giá",               ten: "Giá",     level: "variant", keys: ["price"],   type: "price", enabled: true },
  // Đang khoá:
  { header: "giá so sánh", ten: "Giá so sánh", level: "variant", keys: ["compare_at_price"],   type: "number0", enabled: false },
  { header: "số lượng",    ten: "Tồn kho",     level: "variant", keys: ["inventory_quantity"], type: "int",     enabled: false }
];

// "" → null. Số → số. Chuỗi chỉ gồm chữ số (vd "1200000") → số. "1.200.000" → NaN (không đoán).
function parseNum_(v) {
  if (v === "" || v === null || v === undefined) return null;
  if (typeof v === "number") return isFinite(v) ? v : NaN;
  const s = String(v).trim();
  if (s === "") return null;
  return /^-?\d+(\.\d+)?$/.test(s) ? Number(s) : NaN;
}

function same_(a, b) { return Math.abs(Number(a || 0) - Number(b || 0)) < 0.001; }
function isNumType_(f) { return f.type === "price" || f.type === "number0" || f.type === "int"; }
function normTags_(s) { return String(s || "").split(",").map(t => t.trim()).filter(Boolean).sort().join(","); }
function rawStr_(x) { return (x === null || x === undefined) ? "" : String(x); }
function showVal_(x) { const s = rawStr_(x); return s === "" ? "(trống)" : `"${s}"`; }

// Đọc 1 ô theo kiểu trường. null = ô trống (không đụng). {invalid:true} = sai định dạng.
// Giá = 0 → {zeroPrice:true}: chỉ hợp lệ khi giá trên Sapo cũng là 0 (kiểm tra ở bước so với Sapo).
function parseCell_(f, cell) {
  if (isNumType_(f)) {
    const n = parseNum_(cell);
    if (n === null) return null;
    const ok = !isNaN(n) && (f.type === "price" || f.type === "number0" ? n >= 0 : Number.isInteger(n));
    if (!ok) return { invalid: true, raw: cell };
    return (f.type === "price" && n === 0) ? { send: 0, num: 0, zeroPrice: true } : { send: n, num: n };
  }
  if (cell === "" || cell === null || cell === undefined) return null;
  const s = String(cell).trim();
  if (s === "") return null;
  return { send: s, num: typeof cell === "number" ? cell : null };
}

// Giá trị trong sheet có giống giá trị trên Sapo không
function sameVal_(f, p, sapoVal) {
  if (isNumType_(f)) return same_(p.send, sapoVal);
  const s = rawStr_(sapoVal).trim();
  if (f.type === "tags") return normTags_(s) === normTags_(p.send);
  if (s === p.send) return true;
  // SKU/mã vạch bị Sheets đổi thành số (mất số 0 đầu) → coi là giống, tránh đẩy nhầm
  if (f.type === "code" && p.num !== null && /^\d+$/.test(s) && Number(s) === p.num) return true;
  return false;
}

function resolveKey_(obj, keys) {
  for (let i = 0; i < keys.length; i++) {
    if (obj && Object.prototype.hasOwnProperty.call(obj, keys[i])) return keys[i];
  }
  return null;
}

function getLogSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let log = ss.getSheetByName(LOG_SHEET_NAME);
  if (!log) {
    log = ss.insertSheet(LOG_SHEET_NAME);
    log.appendRow(["Thời gian", "Dòng", "Id sản phẩm", "Id tùy chọn", "Sản phẩm", "Trường", "Giá trị CŨ trên Sapo", "Giá trị mới", "Kết quả", "Chi tiết"]);
    log.setFrozenRows(1);
  }
  return log;
}

function dayThayDoiLenSapo() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const ui = SpreadsheetApp.getUi();
  const sheet = ss.getSheetByName("SanPham");

  if (!sheet) { ui.alert("Lỗi", "Không tìm thấy tab SanPham!", ui.ButtonSet.OK); return; }
  if (ss.getActiveSheet().getName() !== "SanPham") {
    ui.alert("Sai tab", "Qua tab SanPham, bôi đen các dòng muốn đẩy rồi bấm lại.", ui.ButtonSet.OK);
    return;
  }
  try { getAuthHeader_(); } catch (e) { ui.alert("Lỗi", e.message, ui.ButtonSet.OK); return; }

  const lastCol = sheet.getLastColumn();
  const lastRow = sheet.getLastRow();
  const headers = sheet.getRange(1, 1, 1, lastCol).getValues()[0].map(h => String(h).trim().toLowerCase());
  const col = name => headers.indexOf(name);

  const iVid = col("id tùy chọn");
  const iPid = col("id sản phẩm");
  if (iVid < 0 || iPid < 0) {
    ui.alert("Lỗi", "Tab SanPham cần có cả cột 'Id sản phẩm' và 'Id tùy chọn'.", ui.ButtonSet.OK);
    return;
  }
  const fields = PUSH_FIELDS.filter(f => f.enabled)
    .map(f => Object.assign({ idx: col(f.header) }, f))
    .filter(f => f.idx >= 0);
  const prodFields = fields.filter(f => f.level !== "variant");
  const varFields = fields.filter(f => f.level === "variant");

  // --- Các dòng đang chọn (hỗ trợ Ctrl+click nhiều vùng, bỏ dòng tiêu đề) ---
  const rangeList = sheet.getActiveRangeList();
  if (!rangeList) { ui.alert("Chưa chọn", "Bôi đen các dòng muốn đẩy trước đã.", ui.ButtonSet.OK); return; }
  const rowSet = new Set();
  rangeList.getRanges().forEach(rg => {
    const from = Math.max(2, rg.getRow());
    const to = Math.min(lastRow, rg.getLastRow());
    for (let r = from; r <= to; r++) rowSet.add(r);
  });
  const rows = Array.from(rowSet).sort((a, b) => a - b);
  if (rows.length === 0) { ui.alert("Chưa chọn", "Không có dòng dữ liệu nào trong vùng đang chọn.", ui.ButtonSet.OK); return; }
  if (rows.length > MAX_ROWS_PER_PUSH) {
    ui.alert("Chọn quá nhiều",
      `Đang chọn ${rows.length} dòng, giới hạn mỗi lần là ${MAX_ROWS_PER_PUSH}.\nMuốn đẩy nhiều hơn thì sửa MAX_ROWS_PER_PUSH ở đầu code.`,
      ui.ButtonSet.OK);
    return;
  }

  // --- Gom dòng theo sản phẩm ---
  const problems = [];
  const byProduct = new Map();
  rows.forEach(r => {
    if (sheet.isRowHiddenByFilter(r) || sheet.isRowHiddenByUser(r)) { problems.push(`Dòng ${r}: đang bị ẩn/lọc → bỏ qua`); return; }
    const v = sheet.getRange(r, 1, 1, lastCol).getValues()[0];
    const vid = String(v[iVid]).trim();
    const pid = String(v[iPid]).trim();
    if (!vid || !pid) return;
    if (!byProduct.has(pid)) byProduct.set(pid, []);
    byProduct.get(pid).push({ r: r, vid: vid, values: v });
  });

  ss.toast("Đang đọc dữ liệu hiện tại trên Sapo để so sánh...", "Sapo Sync", 15);

  // --- Bước 1: so sánh với Sapo ---
  const plans = [];
  byProduct.forEach((items, pid) => {
    const res = sapoRequest_("get", `products/${pid}.json`);
    Utilities.sleep(300);
    if (res.code !== 200) { problems.push(`SP ${pid}: không đọc được trên Sapo (HTTP ${res.code}) → bỏ qua`); return; }
    const prod = JSON.parse(res.body).product || {};
    const label = rawStr_(prod.name || prod.title || pid);
    const plan = { pid: pid, label: label, product: [], image: [], imageId: null, variants: [] };

    // Cấp sản phẩm / ảnh: các dòng cùng SP phải ghi giống nhau
    prodFields.forEach(f => {
      const vals = items.map(x => parseCell_(f, x.values[f.idx])).filter(p => p !== null);
      if (vals.length === 0) return;
      const distinct = new Set(vals.map(p => f.type === "tags" ? normTags_(p.send) : p.send));
      if (distinct.size > 1) {
        problems.push(`SP "${label}": cột ${f.ten} ghi khác nhau giữa các dòng → không đẩy ${f.ten}`);
        return;
      }
      const want = vals[0];
      let target = prod;
      if (f.level === "image") {
        target = (prod.images || [])[0];
        if (!target) { problems.push(`SP "${label}": không có ảnh → không đẩy ${f.ten}`); return; }
        plan.imageId = target.id;
      }
      const key = resolveKey_(target, f.keys);
      if (!key) { problems.push(`SP "${label}": Sapo không trả trường ${f.ten} → không đẩy`); return; }
      if (!sameVal_(f, want, target[key])) plan[f.level].push({ f: f, key: key, oldV: target[key], p: want });
    });

    // Cấp biến thể
    items.forEach(x => {
      const cur = (prod.variants || []).find(vv => String(vv.id) === x.vid);
      if (!cur) { problems.push(`Dòng ${x.r}: biến thể ${x.vid} không thuộc SP ${pid} trên Sapo → bỏ qua`); return; }
      const changes = [];
      const errs = [];
      varFields.forEach(f => {
        const p = parseCell_(f, x.values[f.idx]);
        if (p === null) return;
        if (p.invalid) { errs.push(`${f.ten} = "${p.raw}" không hợp lệ`); return; }
        const key = resolveKey_(cur, f.keys);
        if (!key) { errs.push(`Sapo không trả trường ${f.ten}`); return; }
        // Giá 0: Sapo cũng 0 thì coi như không đổi (các cột khác vẫn đẩy); Sapo khác 0 thì chặn, tránh lỡ tay đưa giá về 0
        if (p.zeroPrice) {
          if (!sameVal_(f, p, cur[key])) errs.push(`${f.ten} = 0 nhưng Sapo đang là ${showVal_(cur[key])}`);
          return;
        }
        if (!sameVal_(f, p, cur[key])) changes.push({ f: f, key: key, oldV: cur[key], p: p });
      });
      if (errs.length) { problems.push(`Dòng ${x.r}: ${errs.join("; ")} → bỏ qua cả dòng`); return; }

      // Thuộc tính 1 không được trùng với biến thể khác cùng SP
      const o1 = changes.find(c => c.key === "option1");
      if (o1) {
        const dup = (prod.variants || []).some(vv =>
          String(vv.id) !== x.vid &&
          rawStr_(vv.option1).trim() === o1.p.send &&
          rawStr_(vv.option2) === rawStr_(cur.option2) &&
          rawStr_(vv.option3) === rawStr_(cur.option3));
        if (dup) {
          problems.push(`Dòng ${x.r}: Thuộc tính 1 "${o1.p.send}" trùng với biến thể khác → không đẩy Thuộc tính 1`);
          changes.splice(changes.indexOf(o1), 1);
        }
      }
      const opt = rawStr_(cur.option1);
      if (changes.length) plan.variants.push({ row: x.r, vid: x.vid, opt: opt, changes: changes });
    });

    if (plan.product.length || plan.image.length || plan.variants.length) plans.push(plan);
  });

  // --- Bước 2: xem trước ---
  if (plans.length === 0) {
    ui.alert("Không có gì để đẩy",
      "Không có trường nào khác với Sapo để đẩy." + (problems.length ? "\n\n" + problems.join("\n") : ""),
      ui.ButtonSet.OK);
    return;
  }

  const lines = [];
  let total = 0;
  plans.forEach(pl => {
    lines.push(`■ ${pl.label}`);
    pl.product.concat(pl.image).forEach(c => { lines.push(`   ${c.f.ten}: ${showVal_(c.oldV)} → ${showVal_(c.p.send)}`); total++; });
    pl.variants.forEach(vp => vp.changes.forEach(c => {
      lines.push(`   Dòng ${vp.row}${vp.opt ? " (" + vp.opt + ")" : ""} – ${c.f.ten}: ${showVal_(c.oldV)} → ${showVal_(c.p.send)}`);
      total++;
    }));
  });
  const MAX_LINES = 40;
  let preview = lines.slice(0, MAX_LINES).join("\n");
  if (lines.length > MAX_LINES) preview += `\n... và ${lines.length - MAX_LINES} dòng nữa`;
  if (problems.length) preview += "\n\nBỎ QUA:\n" + problems.join("\n");

  const confirm = ui.alert(`⚠️ Sẽ sửa ${total} trường trên Sapo (cũ → mới)`, preview + "\n\nĐẩy lên không?", ui.ButtonSet.YES_NO);
  if (confirm !== ui.Button.YES) return;

  // --- Bước 3: đẩy ---
  const log = getLogSheet_();
  const now = new Date();
  let ok = 0, warn = 0, fail = 0;
  const pidCol = sheet.getRange(2, iPid + 1, lastRow - 1, 1).getValues();

  const logChanges = (row, pid, vid, label, changes, status, detail) => {
    changes.forEach(c => log.appendRow([now, row, `'${pid}`, vid ? `'${vid}` : "", label, c.f.ten, rawStr_(c.oldV), rawStr_(c.p.send), status, detail]));
    if (status === "OK") ok++; else if (status === "CẢNH BÁO") warn++; else fail++;
  };

  // Gửi PUT rồi kiểm tra Sapo trả về đúng giá trị mới chưa
  const putAndVerify = (path, wrapKey, id, changes) => {
    const payload = { id: Number(id) };
    changes.forEach(c => { payload[c.key] = c.p.send; });
    const body = {};
    body[wrapKey] = payload;
    const res = sapoRequest_("put", path, body);
    if (res.code !== 200) return { status: "LỖI", detail: `HTTP ${res.code}: ${res.body.substring(0, 500)}` };
    let after = {};
    try { after = JSON.parse(res.body)[wrapKey] || {}; } catch (e) {}
    const notApplied = changes.filter(c => !sameVal_(c.f, c.p, after[c.key]));
    if (notApplied.length) {
      return { status: "CẢNH BÁO", detail: "Sapo trả 200 nhưng dữ liệu trả về chưa đúng ở: " + notApplied.map(c => c.f.ten).join(", ") + ". Kiểm tra trên web." };
    }
    return { status: "OK", detail: "" };
  };

  // Ghi giá trị mới vào mọi dòng cùng SP trong sheet (để các dòng khác không còn giá trị cũ)
  const writeProductCol = (pid, f, val) => {
    const out = (typeof val === "string" && /^[0-9+\-=]/.test(val)) ? "'" + val : val;
    pidCol.forEach((r, i) => { if (String(r[0]).trim() === pid) sheet.getRange(i + 2, f.idx + 1).setValue(out); });
  };

  plans.forEach(pl => {
    // Đọc lại ngay trước khi ghi: Sapo vừa đổi thì không ghi đè
    const res1 = sapoRequest_("get", `products/${pl.pid}.json`);
    const allChanges = pl.product.concat(pl.image);
    pl.variants.forEach(vp => vp.changes.forEach(c => allChanges.push(c)));
    if (res1.code !== 200) {
      logChanges("", pl.pid, "", pl.label, allChanges, "LỖI", `Đọc lại thất bại HTTP ${res1.code}`);
      return;
    }
    const prod = JSON.parse(res1.body).product || {};
    const img = (prod.images || []).find(i => i.id === pl.imageId) || {};
    const moved = [];
    pl.product.forEach(c => { if (rawStr_(c.oldV) !== rawStr_(prod[c.key])) moved.push(c.f.ten); });
    pl.image.forEach(c => { if (rawStr_(c.oldV) !== rawStr_(img[c.key])) moved.push(c.f.ten); });
    pl.variants.forEach(vp => {
      const cur = (prod.variants || []).find(vv => String(vv.id) === vp.vid) || {};
      vp.changes.forEach(c => { if (rawStr_(c.oldV) !== rawStr_(cur[c.key])) moved.push(c.f.ten); });
    });
    if (moved.length) {
      logChanges("", pl.pid, "", pl.label, allChanges, "BỎ QUA",
        "Trên Sapo vừa có thay đổi sau lúc xem trước (" + moved.join(", ") + "). Đồng bộ lại rồi thử lại.");
      return;
    }

    if (pl.product.length) {
      const r = putAndVerify(`products/${pl.pid}.json`, "product", pl.pid, pl.product);
      logChanges("", pl.pid, "", pl.label, pl.product, r.status, r.detail);
      if (r.status === "OK") pl.product.forEach(c => writeProductCol(pl.pid, c.f, c.p.send));
      Utilities.sleep(300);
    }
    if (pl.image.length) {
      const r = putAndVerify(`products/${pl.pid}/images/${pl.imageId}.json`, "image", pl.imageId, pl.image);
      logChanges("", pl.pid, "", pl.label, pl.image, r.status, r.detail);
      if (r.status === "OK") pl.image.forEach(c => writeProductCol(pl.pid, c.f, c.p.send));
      Utilities.sleep(300);
    }
    pl.variants.forEach(vp => {
      const r = putAndVerify(`variants/${vp.vid}.json`, "variant", vp.vid, vp.changes);
      logChanges(vp.row, pl.pid, vp.vid, pl.label, vp.changes, r.status, r.detail);
      Utilities.sleep(300);
    });
  });

  ui.alert("Kết quả",
    `Số lần gửi lên Sapo:\n- Thành công: ${ok}\n- Cảnh báo: ${warn}\n- Lỗi / bỏ qua: ${fail}\n\n` +
    `Chi tiết + giá trị cũ (để khôi phục nếu cần) ở tab "${LOG_SHEET_NAME}".`,
    ui.ButtonSet.OK);
}

// =========================================================================
// 3. LẤY VỀ ĐƠN HÀNG — ghi đè toàn bộ tab (lỗi giữa chừng thì sheet giữ nguyên)
// =========================================================================
function layVeDonHang() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName("DonHang") || ss.getSheetByName("Danh sách đơn hàng");
  if (!sheet) sheet = ss.insertSheet("DonHang");

  const defaultHeaders = [
    "Id đơn hàng", "Mã đơn hàng", "Email", "Trạng thái thanh toán(Finacial Status)",
    "Thanh toán lúc(Paid at)", "Trạng thái giao hàng(Fulfillment Status)", "Giao hàng lúc(Fulfilled at)",
    "Nhận quảng cáo(Accepts Marketing)", "Tiền tệ(Currency)", "Tạm tính(Subtotal)", "Phí ship(Shipping)",
    "Thuế(Taxes)", "Tổng tiền(Total)", "Mã khuyến mãi(Discount Code)", "Tiền khuyến mãi(Discount Amount)",
    "Phương thức vận chuyển(Shipping Method)", "Tạo lúc(Created at)", "Số lượng sản phẩm(Lineitem quantity)",
    "Tên sản phẩm(Lineitem name)", "Thuộc tính(Properties)", "Giá sản phẩm(Lineitem price)",
    "Giá so sánh(Lineitem compare at price)", "Mã SKU(Lineitem sku)", "SP yêu cầu vận chuyển(Lineitem requires shipping)",
    "Có thuế(Lineitem taxable)", "Trạng thái giao hàng của sản phẩm(Lineitem fulfillment status)",
    "Tên người thanh toán(Billing Name)", "Địa chỉ thanh toán(Billing Street)", "Billing Address1",
    "Billing Address2", "Đơn vị thanh toán(Billing Company)", "Thành phố(Billing City)", "Billing Zip",
    "Tỉnh(Billing Province)", "Quận huyện(Billing District)", "Phường xã (Billing Ward)", "Quốc gia(Billing Country)",
    "Billing Phone", "Tên người nhận hàng(Shipping Name)", "Shipping Street", "Shipping Address1",
    "Shipping Address2", "Shipping Company", "Shipping City", "Shipping Zip", "Shipping Province",
    "Quận huyện(Shipping District)", "Phường xã (Shipping Ward)", "Shipping Country", "Shipping Phone",
    "Ghi chú(Notes)", "Chú thích(Note Attributes)", "Hủy đơn hàng lúc(Cancelled at)",
    "Phương thức thanh toán(Payment Method)", "Tiền hoàn trả(Refunded Amount)", "Nhà sản xuất(Vendor)",
    "Nguồn(Source)", "Giảm giá trên sản phẩm(Lineitem discount)", "Giá sản phẩm sau khuyến mại(discounted_unit_price)",
    "Tags", "Trạng thái đơn hàng", "Landing Site", "Referring Site"
  ];

  // Tải hết trước
  const orders = sapoFetchAll_("orders", "orders", "&status=any");

  if (sheet.getLastRow() === 0 || sheet.getLastColumn() < 35) {
    sheet.clear();
    sheet.appendRow(defaultHeaders);
  }
  const currentHeaders = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
  const allRows = [];

  orders.forEach(order => {
    let customerEmail = order.email || "";
    let acceptsMarketing = order.buyer_accepts_marketing ? "TRUE" : "FALSE";
    if (order.customer) {
      if (!customerEmail) customerEmail = order.customer.email || "";
      if (order.customer.accepts_marketing !== undefined) {
        acceptsMarketing = order.customer.accepts_marketing ? "TRUE" : "FALSE";
      }
    }

    const b = order.billing_address || {};
    const billingName = b.name || `${b.last_name || ''} ${b.first_name || ''}`.trim();
    const billingPhone = b.phone ? `'${b.phone}` : "";

    const s = order.shipping_address || {};
    const shippingName = s.name || `${s.last_name || ''} ${s.first_name || ''}`.trim() || billingName;
    const shippingPhone = s.phone ? `'${s.phone}` : (billingPhone || "");

    const discountCodes = Array.isArray(order.discount_codes)
      ? order.discount_codes.map(d => (d && d.code) ? d.code : "").filter(Boolean).join(", ")
      : "";
    const shippingFee = Array.isArray(order.shipping_lines)
      ? order.shipping_lines.reduce((sum, sl) => sum + Number(sl.price || 0), 0)
      : 0;
    const shippingMethod = (Array.isArray(order.shipping_lines) && order.shipping_lines[0])
      ? (order.shipping_lines[0].title || "")
      : "";
    const paymentGateway = order.gateway || (order.payment_details ? order.payment_details.payment_method_name : "");

    const refundedAmount = Array.isArray(order.refunds)
      ? order.refunds.reduce((sum, rf) => {
          const rliSum = Array.isArray(rf.refund_line_items)
            ? rf.refund_line_items.reduce((sub, rli) => sub + Number(rli.subtotal || 0), 0)
            : 0;
          return sum + rliSum;
        }, 0)
      : 0;

    const noteAttrs = Array.isArray(order.note_attributes)
      ? order.note_attributes.map(na => `${na.name}: ${na.value}`).join(", ")
      : "";

    const fmt = d => d ? new Date(d).toLocaleString("vi-VN") : "";
    const createdDate = fmt(order.created_on);
    const paidDate = fmt(order.paid_on || order.paid_at);
    const fulfilledDate = fmt(order.fulfilled_on || order.fulfilled_at);
    const cancelledDate = fmt(order.cancelled_on || order.cancelled_at);

    const items = Array.isArray(order.line_items) ? order.line_items : [];

    const buildRow = (item) => {
      const itemQty = item ? Number(item.quantity || 0) : 0;
      const itemPrice = item ? Number(item.price || 0) : 0;
      const itemComparePrice = item ? Number(item.compare_at_price || 0) : 0;
      const itemDiscount = item ? Number(item.total_discount || item.discount || 0) : 0;
      const discountedUnitPrice = itemQty > 0 ? (itemPrice - (itemDiscount / itemQty)) : itemPrice;

      let itemProps = "";
      if (item && Array.isArray(item.properties)) {
        itemProps = item.properties.map(p => `${p.name}: ${p.value}`).join(", ");
      }

      const fieldMap = {
        "id đơn hàng": order.id || "",
        "mã đơn hàng": order.name || order.order_number || order.id || "",
        "email": customerEmail || "",
        "trạng thái thanh toán(finacial status)": order.financial_status || "",
        "trạng thái thanh toán(financial status)": order.financial_status || "",
        "thanh toán lúc(paid at)": paidDate,
        "trạng thái giao hàng(fulfillment status)": order.fulfillment_status || "Chưa giao",
        "giao hàng lúc(fulfilled at)": fulfilledDate,
        "nhận quảng cáo(accepts marketing)": acceptsMarketing,
        "tiền tệ(currency)": order.currency || "VND",
        "tạm tính(subtotal)": order.subtotal_price || 0,
        "phí ship(shipping)": shippingFee,
        "thuế(taxes)": order.total_tax || 0,
        "tổng tiền(total)": order.total_price || 0,
        "mã khuyến mãi(discount code)": discountCodes,
        "tiền khuyến mãi(discount amount)": Number(order.total_discounts || 0),
        "phương thức vận chuyển(shipping method)": shippingMethod,
        "tạo lúc(created at)": createdDate,
        "số lượng sản phẩm(lineitem quantity)": itemQty,
        "tên sản phẩm(lineitem name)": item ? (item.title || item.name || "") : "",
        "thuộc tính(properties)": itemProps,
        "giá sản phẩm(lineitem price)": itemPrice,
        "giá so sánh(lineitem compare at price)": itemComparePrice,
        "mã sku(lineitem sku)": (item && item.sku) ? `'${item.sku}` : "",
        "sp yêu cầu vận chuyển(lineitem requires shipping)": item ? (item.requires_shipping !== undefined ? (item.requires_shipping ? "TRUE" : "FALSE") : "TRUE") : "TRUE",
        "có thuế(lineitem taxable)": item ? (item.taxable !== undefined ? (item.taxable ? "TRUE" : "FALSE") : "FALSE") : "FALSE",
        "trạng thái giao hàng của sản phẩm(lineitem fulfillment status)": item ? (item.fulfillment_status || order.fulfillment_status || "") : "",
        "tên người thanh toán(billing name)": billingName,
        "địa chỉ thanh toán(billing street)": b.address1 || b.street || "",
        "billing address1": b.address1 || "",
        "billing address2": b.address2 || "",
        "đơn vị thanh toán(billing company)": b.company || "",
        "thành phố(billing city)": b.city || "",
        "billing zip": b.zip || "",
        "tỉnh(billing province)": b.province || b.city || "",
        "quận huyện(billing district)": b.district || "",
        "phường xã (billing ward)": b.ward || "",
        "quốc gia(billing country)": b.country || "",
        "billing phone": billingPhone,
        "tên người nhận hàng(shipping name)": shippingName,
        "shipping street": s.address1 || s.street || "",
        "shipping address1": s.address1 || "",
        "shipping address2": s.address2 || "",
        "shipping company": s.company || "",
        "shipping city": s.city || "",
        "shipping zip": s.zip || "",
        "shipping province": s.province || s.city || "",
        "quận huyện(shipping district)": s.district || "",
        "phường xã (shipping ward)": s.ward || "",
        "shipping country": s.country || "",
        "shipping phone": shippingPhone,
        "ghi chú(notes)": order.note || "",
        "chú thích(note attributes)": noteAttrs,
        "hủy đơn hàng lúc(cancelled at)": cancelledDate,
        "phương thức thanh toán(payment method)": paymentGateway,
        "tiền hoàn trả(refunded amount)": refundedAmount,
        "nhà sản xuất(vendor)": item ? (item.vendor || "") : "",
        "nguồn(source)": order.source_name || "Website",
        "giảm giá trên sản phẩm(lineitem discount)": itemDiscount,
        "giá sản phẩm sau khuyến mại(discounted_unit_price)": discountedUnitPrice,
        "tags": order.tags || "",
        "trạng thái đơn hàng": order.status || "",
        "landing site": order.landing_site || "",
        "referring site": order.referring_site || ""
      };

      return currentHeaders.map(colHeader => {
        const k = String(colHeader).trim().toLowerCase();
        return (fieldMap.hasOwnProperty(k) && fieldMap[k] !== undefined) ? fieldMap[k] : "";
      });
    };

    if (items.length > 0) items.forEach(item => allRows.push(buildRow(item)));
    else allRows.push(buildRow(null));
  });

  ghiDeSheet_(sheet, allRows, currentHeaders.length);

  return `Đơn hàng: ${orders.length} đơn, ${allRows.length} dòng.`;
}

// =========================================================================
// 4. LẤY VỀ KHÁCH HÀNG — ghi đè toàn bộ tab KhachHang
// =========================================================================
function layVeKhachHang() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName("KhachHang");
  if (!sheet) sheet = ss.insertSheet("KhachHang");

  const defaultHeaders = [
    "Id khách hàng", "First Name(Tên)", "Last Name(Họ)", "Email", "Phone(Liên hệ)", "Company(Đơn vị)",
    "Address1(Địa chỉ mặc định 1)", "Address2(Địa chỉ mặc định 2)", "City(Thành phố)", "Province(Tỉnh)",
    "Province Code(Mã vùng)", "District(Quận Huyện)", "District Code(Mã Quận Huyện)", "Ward(Phường Xã)",
    "Ward Code(Mã Phường Xã)", "Country(Quốc gia)", "Country Code(Mã quốc gia)", "Zip",
    "Phone(Địa chỉ điện thoại)", "Accepts Marketing(Nhận quảng cáo)", "Tags", "Note(Ghi chú)",
    "Giới tính", "Ngày sinh", "Total Spent(Tổng chi tiêu)", "Total Orders(Tổng đơn hàng)", "Created On(Ngày tạo)"
  ];

  if (sheet.getLastRow() === 0) sheet.appendRow(defaultHeaders);

  const currentHeaders = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
  const headerMap = new Map();
  currentHeaders.forEach((h, idx) => headerMap.set(String(h).trim().toLowerCase(), idx));

  if (!headerMap.has("id khách hàng")) throw new Error("Không tìm thấy cột 'Id khách hàng' trên tab KhachHang!");

  // Tải hết trước
  const customers = sapoFetchAll_("customers", "customers", "");

  const newRows = [];

  customers.forEach(c => {
    const defAddr = c.default_address || (c.addresses && c.addresses[0]) || {};

    let genderStr = "";
    if (c.gender === "male") genderStr = "Nam";
    else if (c.gender === "female") genderStr = "Nữ";
    else genderStr = c.gender || "";

    const contactPhone = c.phone_number || c.phone || "";
    const addressPhone = defAddr.phone || "";

    const fieldMap = {
      "id khách hàng": c.id,
      "first name(tên)": c.first_name || "",
      "last name(họ)": c.last_name || "",
      "email": c.email || "",
      "phone(liên hệ)": contactPhone ? `'${contactPhone}` : "",
      "company(đơn vị)": defAddr.company || "",
      "address1(địa chỉ mặc định 1)": defAddr.address1 || "",
      "address2(địa chỉ mặc định 2)": defAddr.address2 || "",
      "city(thành phố)": defAddr.city || "",
      "province(tỉnh)": defAddr.province || "",
      "province code(mã vùng)": defAddr.province_code || "",
      "district(quận huyện)": defAddr.district || "",
      "district code(mã quận huyện)": defAddr.district_code || "",
      "ward(phường xã)": defAddr.ward || "",
      "ward code(mã phường xã)": defAddr.ward_code || "",
      "country(quốc gia)": defAddr.country || "",
      "country code(mã quốc gia)": defAddr.country_code || "",
      "zip": defAddr.zip || "",
      "phone(địa chỉ điện thoại)": addressPhone ? `'${addressPhone}` : "",
      "accepts marketing(nhận quảng cáo)": c.accepts_marketing ? "TRUE" : "FALSE",
      "tags": c.tags || "",
      "note(ghi chú)": c.note || "",
      "giới tính": genderStr,
      "ngày sinh": c.dob || c.birthday || "",
      "total spent(tổng chi tiêu)": c.total_spent || 0,
      "total orders(tổng đơn hàng)": c.orders_count || 0,
      "created on(ngày tạo)": c.created_on ? new Date(c.created_on).toLocaleString("vi-VN") : ""
    };

    newRows.push(currentHeaders.map(colHeader => {
      const k = String(colHeader).trim().toLowerCase();
      return fieldMap.hasOwnProperty(k) ? fieldMap[k] : "";
    }));
  });

  ghiDeSheet_(sheet, newRows, currentHeaders.length);
  return `Khách hàng: ${newRows.length} khách.`;
}

// =========================================================================
// 5. LẤY VỀ TẤT CẢ — tab nào lỗi thì tab đó giữ nguyên, các tab khác vẫn chạy
// =========================================================================
function layVeTatCa() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  ss.toast("Đang lấy Sản phẩm, Đơn hàng, Khách hàng từ Sapo...", "Sapo", 60);

  const msgs = [];
  let hasError = false;
  [["Sản phẩm", layVeSanPham], ["Đơn hàng", layVeDonHang], ["Khách hàng", layVeKhachHang]]
    .forEach(([ten, fn]) => {
      try { msgs.push("✅ " + fn()); }
      catch (e) { hasError = true; msgs.push(`❌ ${ten}: ${e.message} (tab này giữ nguyên dữ liệu cũ)`); }
    });

  if (hasError) {
    SpreadsheetApp.getUi().alert("Có lỗi khi lấy về", msgs.join("\n"), SpreadsheetApp.getUi().ButtonSet.OK);
  } else {
    ss.toast(msgs.join("\n"), "✅ Xong", 15);
  }
}

// =========================================================================
// 6. KIỂM TRA: in dữ liệu gốc của 1 sản phẩm ra Execution log (mô tả dài được ẩn)
// =========================================================================
function xemJsonMotSanPham() {
  const res = sapoRequest_("get", "products.json?limit=1");
  const p = (JSON.parse(res.body).products || [])[0];
  if (!p) { Logger.log("HTTP " + res.code + ": " + res.body); return; }
  ["content", "body_html"].forEach(k => { if (p[k]) p[k] = `(đã ẩn, ${p[k].length} ký tự)`; });
  Logger.log(JSON.stringify(p, null, 2));
}