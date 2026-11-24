/**
 * VOLUME-CHECKER-PARSER.JS - Bóc tách + đối chiếu cho ".Kiểm tra Tên & Dung Tích"
 * Tab "Data Sets & Nhập": buildRows (phần mô tả dưới). Tab "Data Sets & Sapo Web": buildSapoRows (cuối file)
 * - Mỗi dòng dán vào: "Thương hiệu - Tên - Dung tích" (vd "LONGTIEN - Kẹo Bông Gòn EDP - Full 50ml")
 *   -> Tên "LONGTIEN - Kẹo Bông Gòn EDP", Dung tích "50" (bỏ chữ loại, chỉ lấy số). Tách ở dấu " - " thứ 2;
 *   dòng chỉ có 1 dấu " - " thì cả dòng là tên
 *   Dán từ Excel nhiều cột (Tên <Tab> 75 <Tab> 125) cũng nhận: ô đầu là Tên, các ô sau là dung tích
 * - Chỉ lấy 1 dung tích mỗi dòng (ưu tiên số có ml); phần trong ngoặc là mô tả phụ (vd "(Mẫu 2024)"): bỏ,
 *   không lấy số và không đưa vào tên
 * - Dòng có Set / Gift Set / Giftset: giữ tên thuần, không lấy dung tích
 * - Bỏ qua dòng Chiết (chữ Chiết, hoặc 5 / 10 / 20ml không ghi loại) và dòng Gốc (chữ Gốc hoặc phân số 35/50)
 * - Gộp các dòng cùng tên, so với tên chuẩn tab Nước Hoa phải trùng 100% (chỉ bỏ qua khoảng trắng thừa
 *   và cách gõ dấu dựng sẵn / tổ hợp). Trùng khi bỏ qua dấu + hoa thường -> "gần giống" (đề xuất tên chuẩn)
 * - Xếp dung tích nhập vào đúng cột có cùng số bên gốc (dungtich1..10); số gốc không có -> lần lượt vào cột gốc
 *   còn trống; hết cột trống -> dư ra (overflow)
 */
const VolumeCheckerParser = (function () {
  const SLOT_COUNT = 10;
  const CHIET_VOLUMES = new Set([5, 10, 20]);
  // Chữ loại đứng trước số dung tích (bị bỏ, chỉ lấy số)
  const TYPE_WORDS_REGEX = /\b(full\s*box|fullbox|fullseal|full|no\s*box|nobox|tester\s*box|testerbox|tester|test|refill|re-fill|mini|seal|nguyên\s*seal|không\s*hộp|ko\s*box|k\s*box|gift\s*set|giftset|set)\b/gi;
  const SET_REGEX = /\b(?:gift)?set\b/i;
  const CHIET_REGEX = /\b(chiết|chiet|decant)\b/i;
  const REFILL_REGEX = /\bre-?fill\b/i;
  const GOC_REGEX = /\b(gốc|goc)\b|\d\s*\/\s*\d/i;
  const PAREN_REGEX = /[([][^)\]]*[)\]]/g;
  const TRAILING_PARENS_REGEX = /(?:\s*[([][^)\]]*[)\]])+\s*$/;
  const SEPARATOR_REGEX = /\s+[-–—]\s+/g;

  // Tên so khớp: NFC, gộp khoảng trắng
  function exactKey(text) {
    return String(text || "").normalize("NFC").replace(/\s+/g, " ").trim();
  }

  // Tên so "gần giống": bỏ dấu, chữ thường, bỏ hết khoảng trắng
  function looseKey(text) {
    return exactKey(text).normalize("NFD").replace(/[̀-ͯ]/g, "")
      .replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().replace(/\s+/g, "");
  }

  function formatNumber(raw) {
    const n = parseFloat(String(raw).replace(",", "."));
    return Number.isFinite(n) ? String(n) : "";
  }

  // Phần trong ngoặc (...) / [...] là mô tả hoặc tên phụ (vd "(Mẫu 2024)"), không liên quan dung tích
  function stripParens(text) {
    return String(text || "").replace(PAREN_REGEX, " ").replace(/\s+/g, " ").trim();
  }

  // 1 dung tích trong 1 đoạn chữ: ưu tiên số có "ml", không có thì lấy số đầu tiên ("Full 50ml" -> "50")
  function firstVolume(text) {
    const t = stripParens(text);
    const withMl = t.match(/(\d+(?:[.,]\d+)?)\s*ml\b/i);
    const bare = withMl ? null : t.match(/(\d+(?:[.,]\d+)?)/);
    const v = formatNumber((withMl || bare || [])[1] || "");
    return v && parseFloat(v) > 0 ? v : "";
  }

  // Đoạn cuối có phải phần dung tích không: có "ml", hoặc chỉ gồm chữ loại (+ số). Bỏ phần trong ngoặc trước khi xét
  function looksLikeVolume(text) {
    const t = stripParens(text);
    if (!t) return false;
    if (/\d\s*ml\b/i.test(t) || /\d\s*\/\s*\d/.test(t)) return true;
    if (CHIET_REGEX.test(t) || /\b(gốc|goc)\b/i.test(t)) return true;
    return t.replace(TYPE_WORDS_REGEX, " ").replace(/\d+(?:[.,]\d+)?|[x×]/gi, " ").trim() === "";
  }

  // 1 dòng dán vào -> { name, volumes, refills, skip } (skip: "chiet" / "goc" / "");
  // refills[i] = dung tích volumes[i] lấy từ ô có chữ Refill / Re-fill
  function parseLine(line) {
    let raw = String(line || "").replace(/\r/g, "");
    // Dòng trống và dòng phân loại (chứa "___") bỏ qua luôn, không đếm
    if (!raw.trim() || raw.includes("___")) return null;
    const isSet = SET_REGEX.test(raw);
    // Ngoặc ở cuối dòng (sau dung tích hoặc sau tên) là mô tả phụ: bỏ, không đưa vào tên
    raw = raw.replace(TRAILING_PARENS_REGEX, "");

    let name = raw;
    let volumeCells = [];
    if (raw.includes("\t")) {
      const cells = raw.split("\t");
      name = cells[0];
      volumeCells = cells.slice(1).filter(c => c.trim());
    } else {
      // Tên chuẩn luôn có đúng 1 dấu " - " (Thương hiệu - Tên) nên tách ở dấu " - " THỨ 2: trước là tên, sau là dung tích.
      // Chỉ 1 dấu (vd "Armaf - Sữa tắm Club de Nuit Maleka Shower Gel 100ml") -> giữ cả dòng làm tên
      SEPARATOR_REGEX.lastIndex = 0;
      SEPARATOR_REGEX.exec(raw);
      const secondSep = SEPARATOR_REGEX.exec(raw);
      if (secondSep && looksLikeVolume(raw.slice(secondSep.index + secondSep[0].length))) {
        name = raw.slice(0, secondSep.index);
        volumeCells = [raw.slice(secondSep.index + secondSep[0].length)];
      }
    }

    name = exactKey(name);
    if (!name) return null;
    // Set / Gift Set / Giftset: không lấy dung tích, chỉ giữ tên thuần
    if (isSet) return { name, volumes: [], refills: [], skip: "" };

    const volumeText = stripParens(volumeCells.join(" | "));
    if (GOC_REGEX.test(volumeText)) return { name, volumes: [], refills: [], skip: "goc" };
    if (CHIET_REGEX.test(volumeText)) return { name, volumes: [], refills: [], skip: "chiet" };

    // Mỗi ô dung tích (mỗi dòng " - ", hoặc mỗi cột Excel) chỉ lấy 1 số; ô có chữ Refill thì đánh dấu Refill
    const found = volumeCells.map(cell => ({ v: firstVolume(cell), refill: REFILL_REGEX.test(stripParens(cell)) })).filter(x => x.v);
    const volumes = found.map(x => x.v);
    const refills = found.map(x => x.refill);
    // 5 / 10 / 20ml không ghi loại = Chiết (Nhập Chi phí Vốn xuất Chiết đúng dạng này)
    const hasTypeWord = new RegExp(TYPE_WORDS_REGEX.source, "i").test(volumeText);
    if (!hasTypeWord && volumes.length === 1 && CHIET_VOLUMES.has(parseFloat(volumes[0]))) {
      return { name, volumes: [], refills: [], skip: "chiet" };
    }
    return { name, volumes, refills, skip: "" };
  }

  // Danh mục tên chuẩn tab Nước Hoa -> tra cứu trùng 100% và gần giống
  function prepareMaster(products) {
    const exact = new Map();
    const loose = new Map();
    (products || []).forEach(p => {
      const name = exactKey(p && p.name);
      if (!name || name === "-") return;
      const vols = [];
      for (let i = 1; i <= SLOT_COUNT; i++) {
        vols.push(firstVolume(p["dungtich" + i]));
      }
      const img = String((p && p.img) || "").trim();
      const item = { name, vols, img: img.startsWith("http") ? img : "" };
      if (!exact.has(name)) exact.set(name, item);
      const lk = looseKey(name);
      if (!loose.has(lk)) loose.set(lk, item);
    });
    return { exact, loose };
  }

  // Xếp dung tích nhập vào SLOT_COUNT (10) cột theo hàng gốc (so theo số ml, Refill hay không không ảnh hưởng).
  // importVols: chuỗi số ("100") hoặc { value, refill }. bottom[i] / overflow[i]: { value, refill, inMaster }
  function alignVolumes(masterVols, importVols) {
    const top = masterVols ? masterVols.slice(0, SLOT_COUNT) : Array(SLOT_COUNT).fill("");
    while (top.length < SLOT_COUNT) top.push("");
    const bottom = Array(SLOT_COUNT).fill(null);
    const pending = [];
    importVols.forEach(item => {
      const vol = typeof item === "object" ? { value: item.value, refill: Boolean(item.refill) } : { value: item, refill: false };
      const idx = top.findIndex((t, i) => t && !bottom[i] && parseFloat(t) === parseFloat(vol.value));
      if (idx >= 0) bottom[idx] = { ...vol, inMaster: true };
      else pending.push(vol);
    });
    const overflow = [];
    pending.forEach(vol => {
      const idx = top.findIndex((t, i) => !t && !bottom[i]);
      if (idx >= 0) bottom[idx] = { ...vol, inMaster: false };
      else overflow.push({ ...vol, inMaster: false });
    });
    return { top, bottom, overflow };
  }

  // Cả khối dán vào -> { rows, skipped: { chiet, goc } }
  // row: { importName, masterName, match: "exact" | "near" | "none", img, top, bottom, overflow }
  function buildRows(text, master) {
    const groups = new Map();
    const skipped = { chiet: 0, goc: 0 };
    String(text || "").split(/\n/).forEach(line => {
      const parsed = parseLine(line);
      if (!parsed) return;
      if (parsed.skip) {
        skipped[parsed.skip]++;
        return;
      }
      if (!groups.has(parsed.name)) groups.set(parsed.name, []);
      const vols = groups.get(parsed.name);
      // Gộp số trùng. Ghi Refill chỉ khi số đó CHỈ có ở dòng Refill: cùng tên có Full 100 + Refill 100 -> 100 (không ghi Refill)
      parsed.volumes.forEach((v, k) => {
        const refill = Boolean(parsed.refills[k]);
        const same = vols.find(x => parseFloat(x.value) === parseFloat(v));
        if (same) same.refill = same.refill && refill;
        else vols.push({ value: v, refill });
      });
    });

    const rows = [];
    groups.forEach((vols, importName) => {
      const { item, match } = matchName(importName, master);
      const { top, bottom, overflow } = alignVolumes(item ? item.vols : null, vols);
      rows.push({ importName, masterName: item ? item.name : "", match, img: item ? item.img : "", top, bottom, overflow });
    });
    return { rows, skipped };
  }

  // So 1 tên với tên chuẩn: trùng 100% -> "exact"; chỉ khác dấu / hoa thường / khoảng trắng -> "near"; không có -> "none"
  function matchName(name, master) {
    const exact = master.exact.get(name);
    if (exact) return { item: exact, match: "exact" };
    const near = master.loose.get(looseKey(name));
    return near ? { item: near, match: "near" } : { item: null, match: "none" };
  }

  // ---------- Tab "Data Sets & Sapo Web" ----------
  // Dán cột Tên sản phẩm của Sapo Web (mỗi dòng 1 tên; nhiều cột thì lấy ô đầu). Bỏ dòng trống và dòng tiêu đề "Tên sản phẩm".
  // Gộp tên trùng (so như exactKey) -> mỗi tên 1 dòng theo thứ tự xuất hiện đầu tiên, count = số lần lặp.
  // Tên có chữ Gốc / goc (1 từ riêng, không phân biệt hoa thường) bỏ qua, chỉ đếm (gocCount)
  // -> { rows: [{ webName, count, masterName, match, img }], lineCount (số dòng tên kể cả dòng Gốc, không tính tiêu đề), gocCount }
  const SAPO_HEADER = "tên sản phẩm";
  const GOC_WORD_REGEX = /\b(gốc|goc)\b/i;

  function buildSapoRows(text, master) {
    const counts = new Map();
    let lineCount = 0;
    let gocCount = 0;
    String(text || "").split(/\n/).forEach(line => {
      const name = exactKey(String(line).replace(/\r/g, "").split("\t")[0]);
      if (!name || name.toLowerCase() === SAPO_HEADER) return;
      lineCount++;
      if (GOC_WORD_REGEX.test(name)) {
        gocCount++;
        return;
      }
      counts.set(name, (counts.get(name) || 0) + 1);
    });
    const rows = [];
    counts.forEach((count, webName) => {
      const { item, match } = matchName(webName, master);
      rows.push({ webName, count, masterName: item ? item.name : "", match, img: item ? item.img : "" });
    });
    return { rows, lineCount, gocCount };
  }

  return { SLOT_COUNT, exactKey, looseKey, parseLine, prepareMaster, alignVolumes, buildRows, matchName, buildSapoRows };
})();

if (typeof module !== "undefined" && module.exports) {
  module.exports = VolumeCheckerParser;
}
