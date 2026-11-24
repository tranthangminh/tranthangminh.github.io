/**
 * PRODUCT-UPDATE-PARSER.JS - Đọc file sản phẩm web + đối chiếu tab Nước Hoa cho "Cập nhật thông tin Sản phẩm"
 * Cần nạp trước: common/formatters.js (cleanString, removeAccents), mini-tools/common/tool-shell.js (parseHeaderTable, toTsv)
 * - Dữ liệu dán: bảng sản phẩm 33 cột (COLUMNS), phải có dòng tiêu đề chứa "Tên sản phẩm"; cột nhận theo tên tiêu đề.
 *   Giữ nguyên giá trị ô (không cắt khoảng trắng) để Copy ra giống hệt file gốc, chỉ khác 4 cột được cập nhật
 * - Dòng có Tên sản phẩm trùng 100% name / tenrutgon của tab Nước Hoa (chỉ bỏ qua khoảng trắng thừa và cách gõ dấu)
 *   -> sửa 4 ô của chính dòng đó theo UPDATES. Dòng không có Tên sản phẩm giữ nguyên
 * - Giá trị thuộc tính 1 tự bỏ đuôi "số số ml" (fixOption), mọi dòng
 * - SKU / Mã vạch thêm hậu tố theo Giá trị thuộc tính 1 đã sửa (skuSuffix); Tags mới không có gì thêm thì giữ Tags cũ (tagsCovered)
 * - Ô bên Nước Hoa trống (hoặc "-") -> giữ giá trị cũ
 */
const ProductUpdateParser = (function () {
  const COLUMNS = [
    "Đường dẫn / Alias", "Tên sản phẩm", "Nội dung", "Nhà cung cấp", "Loại", "Tags", "Hiển thị",
    "Thuộc tính 1(Option1 Name)", "Giá trị thuộc tính 1(Option1 Value)",
    "Thuộc tính 2(Option2 Name)", "Giá trị thuộc tính 2(Option2 Value)",
    "Thuộc tính 3(Option3 Name)", "Giá trị thuộc tính 3(Option3 Value)",
    "Mã (SKU)", "Quản lý kho", "Số lượng", "Cho phép tiếp tục mua khi hết hàng(continue/deny)",
    "Variant Fulfillment Service", "Giá", "Giá so sánh", "Yêu cầu vận chuyển", "VAT", "Mã vạch(Barcode)",
    "Ảnh đại diện", "Chú thích ảnh", "Thẻ tiêu đề(SEO Title)", "Thẻ mô tả(SEO Description)",
    "Cân nặng", "Đơn vị cân nặng", "Ảnh phiên bản", "Mô tả ngắn", "Id sản phẩm", "Id tùy chọn"
  ];
  const NAME_COL = COLUMNS.indexOf("Tên sản phẩm");
  const OPTION1_COL = COLUMNS.indexOf("Giá trị thuộc tính 1(Option1 Value)");

  // Cột được cập nhật -> trường của tab Nước Hoa (cột tag / SKU / ALT của tab Master Data, google-data-sets.js)
  const UPDATES = [
    { column: "Tags", field: "tag" },
    { column: "Mã (SKU)", field: "sku" },
    { column: "Mã vạch(Barcode)", field: "sku" },
    { column: "Chú thích ảnh", field: "alt" }
  ].map(u => ({ ...u, col: COLUMNS.indexOf(u.column) }));

  // Tên để so: trùng 100% từng chữ (phân biệt dấu, hoa thường), chỉ bỏ khoảng trắng thừa và cách gõ dấu dựng sẵn / tổ hợp
  function nameKey(text) {
    return String(text || "").normalize("NFC").replace(/\s+/g, " ").trim();
  }

  // Hậu tố SKU / Mã vạch theo "Giá trị thuộc tính 1": "-" + mã loại + số ml. Không phân biệt hoa thường / dấu, "100 ml" = "100ml".
  //   Full / Fullbox -> F, Tester / Test -> T, thêm Nobox (nobox, no box, không hộp, ko box, k box) -> FN / TN,
  //   Gốc + loại -> G + mã loại (Gốc Full -> GF, Gốc 100ml -> G), Mini -> M, Refill -> R,
  //   chỉ có số ml (5ml, 10ml, 20ml) hoặc Chiết -> không mã loại (-5, -10). Số lẻ giữ dấu chấm (7,5ml -> 7.5)
  // Trả về { suffix } | { keep: true } (Set / Gift Set / Giftset: giữ SKU cũ) | { error: true } (không đọc được: ô trống,
  // Default Title, phân số 35/50ml, loại lạ)
  function skuSuffix(option) {
    const s = removeAccents(option).replace(/\s+/g, " ").trim();
    if (!s || s === "default title") return { error: true };
    if (/\b(gift ?set|set)\b/.test(s)) return { keep: true };
    if (/\d\s*\/\s*\d/.test(s)) return { error: true };
    const m = /(\d+(?:[.,]\d+)?)\s*ml\b/.exec(s);
    if (!m) return { error: true };
    const ml = m[1].replace(",", ".");
    const goc = /\bgoc\b/.test(s);
    const nobox = /\bno ?box\b|\bkhong hop\b|\bko box\b|\bk box\b/.test(s);
    let code;
    if (/\b(tester|test)(box)?\b/.test(s)) code = "T";
    else if (/\bfull(box|seal)?\b/.test(s)) code = "F";
    else if (/\bmini\b/.test(s)) code = "M";
    else if (/\brefill\b/.test(s)) code = "R";
    else if (nobox) code = "F";
    else if (/\bchiet\b/.test(s) || goc || !s.replace(m[0], "").trim()) code = "";
    else return { error: true };
    if (nobox && (code === "F" || code === "T")) code += "N";
    if (goc) code = "G" + code;
    return { suffix: `-${code}${ml}` };
  }

  // Tags tách theo dấu phẩy; so không phân biệt hoa thường. true = mọi tag mới đều đã có trong Tags cũ (giữ Tags cũ)
  function tagsCovered(newTags, oldTags) {
    const list = t => t.split(",").map(x => x.normalize("NFC").trim().toLowerCase()).filter(Boolean);
    const oldSet = new Set(list(oldTags));
    const fresh = list(newTags);
    return fresh.length > 0 && fresh.every(t => oldSet.has(t));
  }

  function parseTable(text) {
    return ToolShell.parseHeaderTable(text, COLUMNS, COLUMNS[NAME_COL], { trim: false });
  }

  // Bảng tra tên -> sản phẩm tab Nước Hoa (name trước, rồi tenrutgon; trùng tên lấy sản phẩm đầu tiên)
  function indexProducts(products) {
    const map = new Map();
    ["name", "tenrutgon"].forEach(field => {
      products.forEach(p => {
        const k = nameKey(p[field]);
        if (k && !map.has(k)) map.set(k, p);
      });
    });
    return map;
  }

  // Có sản phẩm nào đã điền tag / SKU / ALT chưa (chưa deploy lại google-data-sets.js thì không có trường)
  function hasSourceFields(products) {
    return products.some(p => UPDATES.some(u => sourceValue(p, u.field)));
  }

  function sourceValue(product, field) {
    const v = cleanString(product[field]);
    return v === "-" ? "" : v;
  }

  // Tự sửa Giá trị thuộc tính 1: sau cụm dung tích đầu tiên, nếu chỉ còn đúng dạng "số + khoảng trắng + số ml" thì xoá
  // ("Full 100ml 20 5ml" -> "Full 100ml", "20ml 4 5ml" -> "20ml"). Đuôi khác dạng giữ nguyên
  function fixOption(value) {
    const m = /^(.*?\d+(?:[.,]\d+)?\s*ml)\s+\d+\s+\d+(?:[.,]\d+)?\s*ml\s*$/i.exec(value);
    return m ? m[1] : value;
  }

  // Mỗi dòng: { status: "skip" (không có Tên) | "missing" (Tên không có trong Nước Hoa) | "matched", product, option, cells, out }
  //   option: Giá trị thuộc tính 1 sau fixOption, { value, old, state: "same" | "changed" } (mọi dòng, không cần khớp Nước Hoa)
  //   cells: theo UPDATES, { value, old, state, src? }. state:
  //     "keep" (không khớp Nước Hoa) | "nosource" (Nước Hoa trống) | "same" | "changed" |
  //     "covered" (Tags: mọi tag mới đã có trong Tags cũ -> giữ cũ) |
  //     "set" (SKU / Mã vạch, thuộc tính là Set -> giữ cũ) | "badoption" (SKU / Mã vạch, không đọc được thuộc tính -> giữ cũ)
  //   SKU / Mã vạch = SKU Nước Hoa + skuSuffix(Giá trị thuộc tính 1 đã sửa)
  //   out: dòng 33 cột để Copy (giá trị gốc, ô "changed" thay bằng value)
  function buildRows(rows, productIndex) {
    return rows.map(values => {
      const name = values[NAME_COL];
      const product = name.trim() ? productIndex.get(nameKey(name)) || null : null;
      const status = !name.trim() ? "skip" : product ? "matched" : "missing";
      const out = values.slice();
      const oldOption = values[OPTION1_COL];
      const fixed = fixOption(oldOption);
      const option = { value: fixed, old: oldOption, state: fixed === oldOption ? "same" : "changed" };
      out[OPTION1_COL] = fixed;
      const cells = UPDATES.map(u => {
        const old = values[u.col];
        if (!product) return { value: old, old, state: "keep" };
        let src = sourceValue(product, u.field);
        if (!src) return { value: old, old, state: "nosource" };
        if (u.field === "sku") {
          const suffix = skuSuffix(fixed);
          if (suffix.keep) return { value: old, old, state: "set" };
          if (suffix.error) return { value: old, old, state: "badoption" };
          src += suffix.suffix;
        }
        if (u.field === "tag" && tagsCovered(src, old)) return { value: old, old, state: "covered", src };
        if (src === old) return { value: old, old, state: "same" };
        out[u.col] = src;
        return { value: src, old, state: "changed" };
      });
      return { status, product, option, cells, out };
    });
  }

  function toTsv(built) {
    return ToolShell.toTsv(COLUMNS, built.map(b => b.out));
  }

  return { COLUMNS, UPDATES, NAME_COL, OPTION1_COL, nameKey, fixOption, skuSuffix, tagsCovered, parseTable, indexProducts, hasSourceFields, buildRows, toTsv };
})();

if (typeof module !== "undefined" && module.exports) {
  module.exports = ProductUpdateParser;
}
