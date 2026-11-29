/**
 * Shared Formatters & String Helpers for Harry Perfume Extension
 * Single Source of Truth cho: Tab Nước hoa, Tab Đơn hàng, Tab Nhập hàng, Tab Bảng tin
 */

// Hàm chuẩn hóa chuỗi an toàn chống lỗi null / undefined
function cleanString(val) {
  if (val === undefined || val === null) return "";
  return String(val).trim();
}

// Hàm chuẩn hóa tiếng Việt không dấu (diacritics-insensitive)
function removeAccents(str) {
  const cleaned = cleanString(str);
  if (!cleaned) return "";
  return cleaned
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "d")
    .toLowerCase();
}

// Thoát mã HTML chống lỗi XSS khi nhúng vào innerHTML
function escHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// Thoát mã giá trị thuộc tính HTML (data-*, value, title...)
function escAttr(val) {
  if (val === undefined || val === null) return "";
  return String(val)
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// Định dạng tiền tệ VNĐ chuẩn có phân cách dấu chấm (Mặc định không kèm đơn vị 'đ' theo Rule Tab Nhập)
function formatMoneyVND(val) {
  if (val === undefined || val === null || val === "" || val === "-") return "0";
  const num = typeof val === "number" ? val : parseInt(String(val).replace(/\D/g, ""), 10);
  if (isNaN(num)) return "0";
  return num.toLocaleString("vi-VN");
}

// Định dạng tiền tệ cho đơn hàng (hỗ trợ kèm hoặc không kèm đơn vị 'đ')
function formatVND(num, withUnit = true) {
  const n = typeof num === "number" ? num : (parseInt(String(num || "0").replace(/\D/g, ""), 10) || 0);
  const formatted = n.toLocaleString("vi-VN");
  return withUnit ? `${formatted}đ` : formatted;
}

// Chuẩn hóa giá nhập vào: "Nhập nhiêu lấy nhiêu" (không x1000, không chứa chữ đ)
function formatInputPrice(rawVal) {
  if (!rawVal) return 0;
  const cleanDigits = String(rawVal).replace(/\D/g, "");
  const num = parseInt(cleanDigits, 10);
  if (isNaN(num) || num < 0) return 0;
  return num;
}

// Trích xuất số nguyên an toàn
function parseNumber(val, defaultVal = 0) {
  if (val === undefined || val === null) return defaultVal;
  const num = parseInt(String(val).replace(/\D/g, ""), 10);
  return isNaN(num) ? defaultVal : num;
}

// Kiểm tra tính hợp lệ của số điện thoại Việt Nam
function isValidPhoneNumber(phone) {
  const p = String(phone || "").trim();
  if (!p) return true; // Cho phép rỗng khi đang gõ
  if (p.startsWith("+")) {
    return /^\+\d{9,13}$/.test(p);
  }
  return /^0\d{9}$/.test(p);
}

// Chuyển đổi dung lượng byte sang KB/MB/GB
function formatBytes(bytes) {
  if (!bytes || isNaN(bytes) || bytes <= 0) return '0 KB';
  if (bytes >= 1073741824) return `${(bytes / 1073741824).toFixed(2)} GB`;
  if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(1)} MB`;
  return `${(bytes / 1024).toFixed(0)} KB`;
}

// Chuẩn hóa giá trị dung tích (VD: 100 -> 100ml)
function formatDungTichValue(val) {
  let s = cleanString(val);
  if (!s || s === "-") return "";
  s = s.replace(/ml$/i, "").trim();
  return s ? s + "ml" : "";
}

// Trì hoãn xử lý cho input/search/drag (Debounce)
function debounce(fn, delay = 200) {
  let timer = null;
  return function (...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), delay);
  };
}

// Dữ liệu tab Nước Hoa (Apps Script trả theo thứ tự dòng sheet): sắp sản phẩm theo tên (brand_n_name -> trường name)
// A -> Z tiếng Việt, không phân biệt hoa thường, số so theo giá trị (Set 2 trước Set 10); dòng không có tên để cuối.
// Văn mẫu (nhom, tieu_de, anh, noi_dung) + text tư vấn nằm chung dòng với sản phẩm nhưng là danh sách riêng:
// GIỮ NGUYÊN thứ tự dòng sheet (tách ra, sắp phần sản phẩm, ghép lại theo vị trí). Sắp lại nhiều lần vẫn ra như nhau
const SHEET_ORDER_FIELDS = ["nhom", "tieu_de", "anh", "noi_dung", "text_mau_tu_van", "text_freeship", "text_tang5ml"];
const PRODUCT_NAME_COLLATOR = new Intl.Collator("vi", { sensitivity: "base", numeric: true });

function sortProductsByName(list) {
  if (!Array.isArray(list) || list.length < 2) return list;
  const sheetParts = list.map(item => {
    const part = {};
    SHEET_ORDER_FIELDS.forEach(k => { if (item && k in item) part[k] = item[k]; });
    return part;
  });
  const productParts = list.map((item, i) => {
    const part = { ...(item || {}) };
    SHEET_ORDER_FIELDS.forEach(k => { delete part[k]; });
    return { part, name: cleanString(part.name), i };
  });
  productParts.sort((a, b) => {
    if (!a.name || !b.name) return (a.name ? 0 : 1) - (b.name ? 0 : 1) || a.i - b.i;
    return PRODUCT_NAME_COLLATOR.compare(a.name, b.name) || a.i - b.i;
  });
  return productParts.map((p, i) => ({ ...p.part, ...sheetParts[i] }));
}

// Link trang nước hoa trên Fragrantica từ fragrantica_id (cột Frangratica_ID). Chỉ cần đúng ID, phần chữ trong link tùy ý.
// Không có ID / ID không phải số -> ""
function getFragranticaUrl(prod) {
  const id = cleanString(prod && prod.fragrantica_id);
  return /^\d+$/.test(id) ? `https://www.fragrantica.com/perfume/x/x-${id}.html` : "";
}

// Ảnh thẻ nước hoa của Fragrantica (ảnh social card) từ fragrantica_id. Không có ID / ID không phải số -> ""
function getFragranticaImgUrl(prod) {
  const id = cleanString(prod && prod.fragrantica_id);
  return /^\d+$/.test(id) ? `https://fimgs.net/mdimg/perfume-social-cards/en-p_c_${id}.jpeg` : "";
}

// Ảnh chai từ Fragrantica theo fragrantica_id (ảnh 750×1000 nền tối, AVIF):
// https://fimgs.net/mdimg/perfume-thumbs/dark-375x500.<ID>.2x.avif. Thử thật 26/11/2026: Aventus / Burberry Weekend /
// Santal 33 / Sauvage đều có; ID không tồn tại thì ảnh lỗi. Không có ID / ID không phải số -> ""
function getFragranticaThumbUrl(prod) {
  const id = cleanString(prod && prod.fragrantica_id);
  return /^\d+$/.test(id) ? `https://fimgs.net/mdimg/perfume-thumbs/dark-375x500.${id}.2x.avif` : "";
}

// Sản phẩm chưa có ảnh (cột img trống / "-" / không phải link) mà có fragrantica_id -> lấy ảnh chai từ Fragrantica
// (getFragranticaThumbUrl), đánh dấu img_from_fragrantica. Ảnh trên sheet luôn được ưu tiên. Gọi ngay khi nạp danh sách
// Nước Hoa (panel.js: tải từ Apps Script / đọc cache; ToolShell.loadProducts) để mọi chỗ dùng prod.img đều có ảnh.
// Sửa trực tiếp các object trong list, trả về chính list
function fillProductImages(list) {
  if (!Array.isArray(list)) return list;
  list.forEach(p => {
    if (!p || typeof p !== "object") return;
    const img = cleanString(p.img);
    if (img && img !== "-" && img.startsWith("http")) return;
    const url = getFragranticaThumbUrl(p);
    if (url) {
      p.img = url;
      p.img_from_fragrantica = true;
    }
  });
  return list;
}

if (typeof window !== "undefined") {
  window.sortProductsByName = sortProductsByName;
  window.getFragranticaThumbUrl = getFragranticaThumbUrl;
  window.fillProductImages = fillProductImages;
  window.getFragranticaUrl = getFragranticaUrl;
  window.getFragranticaImgUrl = getFragranticaImgUrl;
  window.cleanString = cleanString;
  window.removeAccents = removeAccents;
  window.escHtml = escHtml;
  window.escAttr = escAttr;
  window.formatMoneyVND = formatMoneyVND;
  window.formatVND = formatVND;
  window.formatInputPrice = formatInputPrice;
  window.parseNumber = parseNumber;
  window.isValidPhoneNumber = isValidPhoneNumber;
  window.formatBytes = formatBytes;
  window.formatDungTichValue = formatDungTichValue;
  window.debounce = debounce;

  // Tự động ẩn ảnh bị lỗi trên toàn bộ ứng dụng mà không vi phạm CSP (thay thế inline onerror)
  window.addEventListener("error", (e) => {
    if (e.target && e.target.tagName === "IMG") {
      e.target.style.display = "none";
    }
  }, true);
}
