/**
 * FRAGRANTICA-ID.JS - Cửa sổ ".Tìm ID Fragrantica"
 * - Dữ liệu lấy thẳng từ Data Sets (Apps Script google-data-sets.js, tab Master Data): tên (brand_n_name), giới tính (sex),
 *   năm (namramat / year_XXXX trong tag), ID có sẵn (fragrantica_id) + 33 cột dữ liệu Fragrantica (cuối bảng: 4 cột ID note
 *   top_notes_id / middle_notes_id / base_notes_id / main_note_id, 3 cột ID nước hoa perfume_similar_id /
 *   perfume_also_like_id / perfume_collection_id). Không dán.
 *   Kết quả lưu khóa riêng fragranticaId*
 * - Get ID (quyền scripting + fragrantica.com có sẵn trong manifest, không hỏi): mở 1 cửa sổ Fragrantica riêng,
 *   gõ từng tên vào ô tìm kiếm của trang (searchInPage), chọn kết quả khớp nhất (fragrantica-id-matcher.js).
 *   3 lựa chọn: tất cả / chưa có ID / cần xem xét + cần sửa
 * - Get Data: theo ID (ưu tiên ID sheet, rồi ID từ Get ID) mở thẳng trang nước hoa trong cửa sổ đó, đọc dữ liệu giống
 *   bookmarklet fragrantica-get-data.html (scrapePerfumePage) rồi điền hàng dưới các cột. 3 lựa chọn: tất cả / chưa có
 *   Data / cần xem xét + cần sửa
 * - Get Data thu nhỏ tab của tool còn 25% (chrome.tabs.setZoom per-tab, chỉ tab đó) để trang tải sẵn các khu phía dưới, ít
 *   phải cuộn; xong lượt trả về 100%
 * - Nghỉ ngẫu nhiên giữa các lần: Get ID 1-2 giây, Get Data 1,5-3 giây (Get Data đọc khi trang vừa có nội dung, không chờ tải xong hẳn). Gặp captcha / trang lạ / hết thời gian chờ 2 lần liền: dừng và báo, không cố vượt
 * - Sắp xếp hiển thị: Thứ tự sheet (mặc định, dòng cuối = mới nhất) / A-Z; Get chạy theo thứ tự đang hiển thị
 * - Copy ID (ưu tiên ID sheet) hoặc Copy Data (ưu tiên data Get về, từ cột ID tới hết), luôn theo thứ tự dòng sheet
 */
(function () {
  const { showToast } = ToolShell;
  const M = FragranticaIdMatcher;
  const ROWS_KEY = "fragranticaIdRows";
  const COLUMNS_KEY = "fragranticaIdColumns";
  const FILTER_KEY = "fragranticaIdFilter";
  const SORT_KEY = "fragranticaIdSort";
  const LARGE_IMAGE_KEY = "fragranticaIdShowLargeImage";
  const FREEZE_KEY = "fragranticaIdFreeze";
  const SEARCH_URL = "https://www.fragrantica.com/search/";
  // Nghỉ giữa 2 lần (đo thật 25/11/2026). Get ID: ô tìm kiếm chạy qua dịch vụ tìm kiếm riêng (Algolia), không tải trang
  // Fragrantica -> 1-2 giây. Get Data: mỗi trang nước hoa kéo theo ~195 file và từng bị 429 lúc nghỉ 2-4 giây -> 1,5-3 giây
  const ID_DELAY = [1000, 2000];
  const DATA_DELAY = [1500, 3000];
  const SAVE_EVERY = 10;      // lưu bảng vào máy sau mỗi 10 dòng (và lúc dừng / xong), không lưu sau từng dòng
  const DATA_ATTEMPTS = 2;   // Get Data: số lần mở trang tối đa, chỉ mở lại khi không thấy khu Longevity / Sillage

  const tbody = document.getElementById("rows");
  const table = document.getElementById("fiTable");
  const filterSelect = document.getElementById("filterSelect");
  const sortSelect = document.getElementById("sortSelect");
  const rowSummary = document.getElementById("rowSummary");
  const progressNote = document.getElementById("progressNote");
  const statusBadge = document.getElementById("statusBadge");
  const statusText = document.getElementById("statusText");
  const btnGetId = document.getElementById("btnGetId");
  const btnGetData = document.getElementById("btnGetData");
  const btnClearAll = document.getElementById("btnClearAll");
  const spreadsheetContainer = document.getElementById("spreadsheetContainer");

  // Cột dữ liệu Fragrantica lấy từ Data Sets (google-data-sets.js): ô 2 hàng, trên = dữ liệu có sẵn trên sheet,
  // dưới = dữ liệu Get Data. label = tên tiêu đề hiển thị
  const NUM_FIELDS = [["love", "Love"], ["like", "Like"], ["ok", "Ok"], ["dislike", "Dislike"], ["hate", "Hate"],
    ["winter", "Winter"], ["spring", "Spring"], ["summer", "Summer"], ["fall", "Fall"], ["day", "Day"], ["night", "Night"],
    ["very_weak", "Very Weak"], ["weak", "Weak"], ["moderate_longevity", "Moderate (Longevity)"], ["long_lasting", "Long Lasting"], ["eternal", "Eternal"],
    ["intimate", "Intimate"], ["moderate_sillage", "Moderate (Sillage)"], ["strong", "Strong"], ["enormous", "Enormous"]]
    .map(([key, label]) => ({ key, label, width: 56, num: true }));  // vừa 5 chữ số, tiêu đề dài bị cắt (rê chuột xem đủ)
  const ACCORDS_FIELD = { key: "main_accords", label: "Main Accords", width: 220 };  // 5 cột hương cùng 220px
  const REST_FIELDS = [
    { key: "collections", label: "Collections", width: 135 },
    ...NUM_FIELDS,
    { key: "top_notes_en", label: "Top Notes - EN", width: 220 },
    { key: "middle_notes_en", label: "Middle Notes - EN", width: 220 },
    { key: "base_notes_en", label: "Base Notes - EN", width: 220 },
    { key: "main_note_en", label: "MainNote_EN", width: 220 },
    // ID note (đọc từ link /notes/<Tên>-<ID>.html của từng note), cùng thứ tự với cột tên; Main = mọi note trong khu
    // "Main notes according to your votes" (không giới hạn 6 như cột tên). Tên biến = tên tiêu đề cột sheet
    { key: "top_notes_id", label: "top_notes_id", width: 90 },
    { key: "middle_notes_id", label: "middle_notes_id", width: 90 },
    { key: "base_notes_id", label: "base_notes_id", width: 90 },
    { key: "main_note_id", label: "main_note_id", width: 165 },
    // ID nước hoa ở 3 mục trang Fragrantica (đợt này chỉ lấy về, chưa dùng): This perfume reminds me of / People who like
    // this also like / Collections. Không bắt buộc (chai ít vote có thể không có)
    { key: "perfume_similar_id", label: "perfume_similar_id", width: 165 },
    { key: "perfume_also_like_id", label: "perfume_also_like_id", width: 165 },
    { key: "perfume_collection_id", label: "perfume_collection_id", width: 165 }
  ];
  // Cột thêm sau: Data lấy trước khi có các cột này -> "Get sản phẩm chưa có Data" lấy lại
  const NOTE_ID_KEYS = ["top_notes_id", "middle_notes_id", "base_notes_id", "main_note_id",
    "perfume_similar_id", "perfume_also_like_id", "perfume_collection_id"];
  const EXTRA_FIELDS = [ACCORDS_FIELD, ...REST_FIELDS];
  // Thứ tự giá trị Get Data trả về = thứ tự cột sheet từ cột ID (giống bookmarklet): ID, Main Accords, năm, Collections,
  // 5 Rating, 6 mùa / giờ, 5 Longevity, 4 Sillage, Top / Middle / Base / Main notes, 4 cột ID note
  const DATA_KEYS = ["main_accords", "year", ...REST_FIELDS.map(f => f.key)];

  // Bề ngang cố định từng cột (px); bảng rộng = tổng các cột đang hiện, cửa sổ hẹp hơn thì cuộn ngang
  const COLUMNS = [
    { key: "num", label: "#", locked: true, width: 44 },
    { key: "note", label: "Ghi chú", width: 190 },
    { key: "pick", label: "Chọn kết quả khác", width: 250 },
    { key: "thumb", label: "Hình", width: 52 },
    { key: "name", label: "Tên / Tên trên Fragrantica", locked: true, width: 260 },
    { key: "sex", label: "Giới tính", width: 96 },
    { key: "id", label: "ID", width: 124 },
    { key: ACCORDS_FIELD.key, label: ACCORDS_FIELD.label, width: ACCORDS_FIELD.width },
    { key: "year", label: "Năm (namramat)", width: 96 },
    ...REST_FIELDS.map(f => ({ key: f.key, label: f.label, width: f.width }))
  ];

  // Thêm tiêu đề các cột Fragrantica vào bảng (Main Accords trước cột Năm, còn lại sau) + đặt bề ngang mọi cột
  function buildExtraHeaders() {
    const tr = table.querySelector("thead tr");
    const yearTh = tr.querySelector("th.th-year");
    const makeTh = f => {
      const th = document.createElement("th");
      th.className = `th-extra${f.num ? " th-extra-num" : ""}`;
      th.title = `Trên: ${f.label} trên sheet · Dưới: Get Data`;
      th.innerHTML = `<div class="th-stack"><div class="th-line th-line-input">${escHtml(f.label)}</div><div class="th-line th-line-output">Fragrantica</div></div>`;
      return th;
    };
    tr.insertBefore(makeTh(ACCORDS_FIELD), yearTh);
    REST_FIELDS.forEach(f => tr.appendChild(makeTh(f)));
    Array.from(tr.children).forEach((th, i) => { th.style.width = `${COLUMNS[i].width}px`; });
  }

  let colVisible = () => true;   // cột đang hiện (từ nút Cột), dùng cho Cố định
  let freeze = null;             // ToolShell.initFreeze: cố định N cột đầu khi cuộn ngang
  function applyColumns(p) {
    colVisible = p.isVisible;
    ToolShell.applyHiddenColumns(table, COLUMNS, p.isVisible);
    table.style.width = `${COLUMNS.filter(c => p.isVisible(c.key)).reduce((s, c) => s + c.width, 0)}px`;
    if (freeze) freeze.apply();
  }
  const EMPTY_HTML = `<tr><td class="fi-empty" colspan="${COLUMNS.length}"><div class="fi-empty-box">Chưa có dữ liệu Data Sets. ` +
    `Bấm <b>Tải lại</b> (cần mạng, hoặc mở tab Nước Hoa cho có dữ liệu trước).</div></td></tr>`;

  // row: { name, existing, sex, year, state, options, chosenId, note, query, sheet, data }
  // state (Get ID): "skip" | "kept" (có ID sheet) | "pending" | "ok" | "manual" | "review" | "none" | "error"
  // data (Get Data): { id, values: { main_accords, year, collections, love..., main_note_en } | null, error, at }
  let rows = [];
  let running = false;
  let stopRequested = false;
  let queue = [];          // [{ i, kind: "id" | "data" }]
  let jobKind = "";        // nút đang chạy: "id" | "data"
  let searchTabId = null;
  let picker = null;
  const applyFilter = ToolShell.initRowFilter(filterSelect, tbody);

  document.addEventListener("DOMContentLoaded", init);

  async function init() {
    const saved = await StorageHelper.get(ROWS_KEY, []);
    rows = Array.isArray(saved) ? saved : [];
    const savedFilter = await StorageHelper.get(FILTER_KEY, "all");
    if (["all", "ok", "review", "fix"].includes(savedFilter)) filterSelect.value = savedFilter;
    const savedSort = await StorageHelper.get(SORT_KEY, "sheet");
    sortSelect.value = savedSort === "az" ? "az" : "sheet";
    buildExtraHeaders();
    picker = await ToolShell.initColumnPicker(document.getElementById("btnColumns"),
      { storageKey: COLUMNS_KEY, columns: COLUMNS, defaults: null }, applyColumns);
    // Cố định cột đầu (giống tool Đồng bộ DSKH / Google Sheet), mặc định cố định cột #
    freeze = await ToolShell.initFreeze({
      button: document.getElementById("btnFreeze"), menu: document.getElementById("freezeMenu"), table,
      container: spreadsheetContainer, columns: COLUMNS, storageKey: FREEZE_KEY, defaultCount: 1, isVisible: k => colVisible(k)
    });
    ToolShell.initThemeToggle(document.getElementById("btnToggleTheme"), document.getElementById("themeIcon"));
    ToolShell.initImagePreview(spreadsheetContainer, document.getElementById("btnTogglePreview"), LARGE_IMAGE_KEY);
    bindEvents();
    render();
    await loadFromDataSets(false);
  }

  // ---------- Dữ liệu: lấy thẳng từ Data Sets (tab Master Data, qua Apps Script google-data-sets.js) ----------
  // Tên = brand_n_name (trường name), Giới tính = sex, Năm = namramat (không có thì year_XXXX trong tag),
  // ID có sẵn = fragrantica_id. Tải mới mỗi lần mở / bấm Tải lại, giữ đúng thứ tự dòng sheet
  // (dòng trống tên Apps Script đã bỏ). Kết quả Get ID / Get Data lưu theo tên, mở lại / tải lại vẫn còn
  function makeRow(name, existing, sex, year) {
    const base = { name, existing, sex, year, options: [], chosenId: "" };
    if (!name || !/[\p{L}]/u.test(name)) return { ...base, state: "skip", note: "Bỏ qua" };
    if (existing) return { ...base, state: "kept", chosenId: existing, note: "Có sẵn ID trên sheet" };
    const skip = M.skipReason(name);
    if (skip) return { ...base, state: "skip", note: `Bỏ qua: có chữ "${skip}" (không phải chai nước hoa)` };
    return { ...base, state: "pending", note: "" };
  }

  const yearOf = p => {
    const y = String(p.namramat || "").match(/\b(?:19|20)\d\d\b/);
    if (y) return y[0];
    const t = String(p.tag || "").match(/year_((?:19|20)\d\d)/);
    return t ? t[1] : "";
  };
  const idOf = p => {
    const s = String(p.fragrantica_id || "").trim();
    return /^\d+$/.test(s) ? s : "";
  };
  const sexOf = p => {
    const s = String(p.sex || "").trim();
    return /\p{L}/u.test(s) ? s : "";
  };

  // Danh sách sản phẩm theo thứ tự dòng sheet: tải thẳng Apps Script; lỗi mạng thì dùng cache tab Nước Hoa (đã sắp A-Z)
  async function fetchProducts() {
    try {
      const res = await fetch(`${PRODUCTS_API_URL}?t=${Date.now()}`);
      const data = await res.json();
      if (Array.isArray(data) && data.length) return { list: data, fromCache: false };
    } catch (e) {}
    return { list: await ToolShell.loadProducts(), fromCache: true };
  }

  const SEARCHED = ["ok", "manual", "review", "none", "error"];

  // Dựng bảng từ Data Sets, ghép kết quả Get ID / Get Data đã có (theo tên). Dữ liệu sheet luôn lấy bản mới nhất
  async function loadFromDataSets(showDone) {
    setStatus(false, "Đang tải Data Sets...");
    let got;
    try {
      got = await fetchProducts();
    } catch (e) {
      setStatus(false, "Lỗi tải Data Sets");
      showToast("⚠️ Không tải được dữ liệu Data Sets.");
      return;
    }
    const prev = new Map(rows.map(r => [r.name, r]));
    rows = got.list.filter(p => p && String(p.name || "").trim()).map(p => {
      const name = String(p.name).trim();
      const fresh = makeRow(name, idOf(p), sexOf(p), yearOf(p));
      fresh.sheet = Object.fromEntries(EXTRA_FIELDS.map(f => [f.key, String(p[f.key] ?? "").trim()]));
      fresh.sheet.namramat = String(p.namramat ?? "").trim();
      const old = prev.get(name);
      if (fresh.state === "skip" || !old) return fresh;
      if (old.data) fresh.data = old.data;
      // Dòng đã Get ID (kể cả dòng có sẵn ID mà bấm Tìm): giữ kết quả, cập nhật ID có sẵn / năm / giới tính theo sheet
      if (!SEARCHED.includes(old.state)) return fresh;
      const r = { ...old, existing: fresh.existing, sex: fresh.sex, year: fresh.year, sheet: fresh.sheet };
      repick(r);
      return r;
    });
    await save();
    render();
    setStatus(true, got.fromCache ? "Dữ liệu cache tab Nước Hoa" : "Đã tải Data Sets");
    if (showDone) {
      const n = c => rows.filter(r => r.state === c).length.toLocaleString("vi-VN");
      showToast(`🔄 ${rows.length.toLocaleString("vi-VN")} sản phẩm: ${n("kept")} có sẵn ID, ${n("pending")} chưa tìm, ${n("skip")} bỏ qua.`, 4000);
    }
  }

  // Năm / giới tính trên sheet đổi: chọn lại từ các kết quả đã có (không tìm lại). Dòng chọn tay giữ lựa chọn
  function repick(r) {
    if (!r.options || !r.options.length || !["ok", "review", "none", "manual"].includes(r.state)) return;
    const p = M.pick(r.name, r.options, { sex: r.sex, year: r.year });
    if (r.state === "manual") {
      r.options = p.options;
      return;
    }
    Object.assign(r, { state: p.status, options: p.options, chosenId: p.chosenId, note: p.note });
  }

  // ID xuất ra (Copy ID): ưu tiên ID có sẵn trên sheet; sheet trống thì lấy ID tìm được (đang chọn)
  function outputId(r) {
    if (r.existing) return r.existing;
    if (r.state === "skip") return "";
    return ["ok", "manual", "review"].includes(r.state) ? (r.chosenId || "") : "";
  }

  // ID dùng cho Get Data: ưu tiên ID có sẵn trên sheet, rồi mới tới ID từ Get ID (đang chọn)
  function dataIdOf(r) {
    if (!r || r.state === "skip") return "";
    if (r.existing) return r.existing;
    return ["ok", "manual", "review"].includes(r.state) ? (r.chosenId || "") : "";
  }

  function save() {
    return StorageHelper.set(ROWS_KEY, rows);
  }

  function chosenOption(r) {
    return (r.options || []).find(o => o.id === r.chosenId) || null;
  }

  // Link trang nước hoa chỉ cần đúng ID (phần chữ trong link tùy ý): /perfume/x/x-9828.html mở đúng Aventus
  const idUrl = id => `https://www.fragrantica.com/perfume/x/x-${id}.html`;

  function pageUrl(r) {
    const o = chosenOption(r);
    if (o && o.href) return o.href;
    // Link hàng dưới (kết quả tìm): ID đang chọn trước, chưa có thì ID sheet
    const id = (SEARCHED.includes(r.state) && r.chosenId) || r.existing || "";
    if (/^\d+$/.test(id)) return idUrl(id);
    return r.name ? `${SEARCH_URL}?query=${encodeURIComponent(M.parseName(r.name).query)}` : "";
  }

  // ---------- So dữ liệu Get Data với sheet ----------
  // "-" (Fragrantica không có) coi như trống. Chữ: không phân biệt hoa thường / khoảng trắng; số: bỏ dấu phẩy, chấm
  const normVal = (key, v) => {
    const s = String(v ?? "").trim();
    if (!s || s === "-") return "";
    if (NUM_FIELDS.some(f => f.key === key)) return s.replace(/[,.\s]/g, "");
    return s.toLowerCase().replace(/\s*,\s*/g, ",").replace(/\s+/g, " ");
  };
  const sheetValOf = (r, key) => key === "year" ? ((r.sheet && r.sheet.namramat) || r.year || "") : ((r.sheet || {})[key] || "");

  // Trạng thái Data: "fix" = lỗi / thiếu Longevity + Sillage; "review" = có cột khác sheet; "ok" = khớp sheet
  // (ô sheet trống mà lấy được dữ liệu cũng tính là khớp)
  function dataStatus(r) {
    const d = r.data;
    if (!d) return "";
    if (d.error || !d.values) return "fix";
    // Thiếu nguyên 1 nhóm số vote (Rating / mùa + giờ / Longevity / Sillage) hoặc Top Notes / Main Notes: trang không tải
    // đủ -> Cần sửa; đã thấy khu Longevity mà vẫn trống (Fragrantica không có) -> Cần xem xét
    if (votesMissing(d)) return d.loaded ? "review" : "fix";
    return dataDiffs(r).length ? "review" : "ok";
  }

  // Các cột thuộc nhóm trống nguyên nhóm (Rating / mùa + giờ / Longevity / Sillage), cộng Top Notes, Main Notes nếu trống
  // Luôn phải có: Main Accords, Top Notes, Main Notes (thiếu = đọc lại; vẫn thiếu thì Cần xem xét / Cần sửa như nhóm vote)
  const NOTE_REQUIRED = ["main_accords", "top_notes_en", "main_note_en"];
  const VOTE_GROUPS = [NUM_FIELDS.slice(0, 5), NUM_FIELDS.slice(5, 11), NUM_FIELDS.slice(11, 16), NUM_FIELDS.slice(16, 20)];
  function missingVoteKeys(d) {
    if (!d || !d.values) return [];
    const votes = VOTE_GROUPS.filter(g => g.every(f => !normVal(f.key, d.values[f.key]))).flat().map(f => f.key);
    return votes.concat(NOTE_REQUIRED.filter(k => !normVal(k, d.values[k])));
  }
  const votesMissing = d => missingVoteKeys(d).length > 0;
  const notesMissing = d => missingVoteKeys(d).some(k => NOTE_REQUIRED.includes(k));
  const onlyNotesMissing = d => missingVoteKeys(d).every(k => NOTE_REQUIRED.includes(k));

  function dataDiffs(r) {
    const d = r.data;
    if (!d || !d.values) return [];
    return DATA_KEYS.filter(k => {
      const s = normVal(k, sheetValOf(r, k));
      const v = normVal(k, d.values[k]);
      return s && v && s !== v;
    });
  }

  // ---------- Vẽ bảng ----------
  function resultClass(r) {
    if (r.state === "ok" || r.state === "manual" || r.state === "kept") return "is-same";
    if (r.state === "none" || r.state === "error") return "is-alert";
    return "";
  }

  const GENDER_LABEL = { male: "Nam", female: "Nữ", unisex: "Unisex" };

  function optionLabel(o) {
    const parts = [o.id, `${o.brand} - ${o.name}`];
    if (o.year) parts.push(o.year);
    if (GENDER_LABEL[o.gender]) parts.push(GENDER_LABEL[o.gender]);
    if (o.votes) parts.push(`${Number(o.votes).toLocaleString("vi-VN")} vote`);
    const mark = o.level === 3 ? "★ " : (o.level === 2 ? "☆ " : "");
    return mark + parts.join(" · ");
  }

  // Hàng dưới 1 ô dữ liệu Get Data: khớp sheet / sheet trống -> xanh; khác sheet -> vàng (rê chuột xem giá trị sheet)
  function dataBottom(r, key) {
    const d = r.data;
    if (!d) return `<div class="cell-result"></div>`;
    if (d.error || !d.values) return key === "main_accords" ? `<div class="cell-result is-alert" title="${escAttr(d.error || "")}">Lỗi</div>` : `<div class="cell-result"></div>`;
    const v = String(d.values[key] ?? "");
    // Ô vote thuộc nhóm trống nguyên nhóm: vàng (đã thấy khu Longevity, Fragrantica không có vote) / đỏ (trang chưa tải đủ)
    if (missingVoteKeys(d).includes(key)) {
      const what = key === "main_accords" ? "Main Accords" : (NOTE_REQUIRED.includes(key) ? "note này" : "số vote nhóm này");
      const tip = d.loaded ? `Fragrantica không có ${what} (trang đã tải)` : `Trang chưa tải ${what}`;
      return `<div class="cell-result${d.loaded ? "" : " is-alert"}" title="${escAttr(tip)}">${escHtml(v || "-")}</div>`;
    }
    if (!v) return `<div class="cell-result"></div>`;
    const s = normVal(key, sheetValOf(r, key));
    const differ = s && normVal(key, v) && s !== normVal(key, v);
    const title = differ ? `Khác sheet (${sheetValOf(r, key)})` : v;
    return `<div class="cell-result${differ ? "" : " is-same"}" title="${escAttr(title)}">${escHtml(v)}</div>`;
  }

  function extraCell(r, f) {
    const v = (r.sheet || {})[f.key] || "";
    return `<td class="fi-cell fi-extra${f.num ? " fi-extra-num" : ""}"><div class="fi-top"${v ? ` title="${escAttr(v)}"` : ""}>${escHtml(v)}</div>${dataBottom(r, f.key)}</td>`;
  }

  const DATA_NOTE = {
    ok: "Data: khớp sheet",
    review: "Data: có cột khác sheet (ô vàng)",
    fix: "Data: lỗi / trang chưa tải đủ số vote / note"
  };

  function rowHtml(r, i) {
    const cls = resultClass(r);
    const o = chosenOption(r);
    const url = pageUrl(r);
    const linkAttrs = url ? ` href="${escAttr(url)}" target="_blank" rel="noopener noreferrer" title="Mở trang trên Fragrantica để kiểm tra"` : "";
    const showResult = r.state !== "pending" && r.state !== "skip";

    let fragName = "";
    if (o) fragName = `${escHtml(o.brand)} - ${escHtml(o.name)}${o.year ? ` <span class="fi-meta">(${escHtml(o.year)})</span>` : ""}`;
    else if (r.state === "kept") fragName = "Có sẵn ID (bấm để mở trang)";
    else if (r.chosenId) fragName = "ID nhập tay (bấm để mở trang)";
    else if (r.state === "none") fragName = "Không thấy (bấm để tìm trên Fragrantica)";
    else if (r.state === "error") fragName = "Lỗi";
    const nameCell = `<td class="fi-cell"><div class="fi-top">${escHtml(r.name)}</div>` +
      (showResult ? `<a class="cell-result fi-link ${cls}"${linkAttrs}>${fragName}</a>` : `<div class="cell-result"></div>`) + `</td>`;

    // ID: trên = có sẵn trên sheet (chữ xám, bấm mở trang), dưới = kết quả Get ID: ID đang chọn (+ trùng / khác ID sheet),
    // "Không thấy" hoặc "Lỗi". Dòng chưa tìm (kể cả dòng chỉ có ID sheet) thì hàng dưới trống
    const searched = SEARCHED.includes(r.state);
    const found = searched && r.state !== "error" ? (r.chosenId || "") : "";
    // "✓ trùng sheet" / "≠ sheet" xuống dòng riêng dưới ID tìm được
    const cmp = found && r.existing ? (found === r.existing ? `<span class="fi-meta fi-meta-line" title="Trùng ID trên sheet">✓ trùng sheet</span>` : `<span class="fi-meta fi-meta-line" title="Khác ID trên sheet">≠ sheet</span>`) : "";
    const idBottom = found
      ? `<a class="cell-result fi-link ${cls}"${linkAttrs}>${escHtml(found)}${cmp}</a>`
      : (searched ? `<div class="cell-result is-alert">${r.state === "error" ? "Lỗi" : "Không thấy"}</div>` : `<div class="cell-result"></div>`);
    const existingTop = r.existing
      ? `<a class="fi-top fi-link" href="${escAttr(idUrl(r.existing))}" target="_blank" rel="noopener noreferrer" title="ID có sẵn trên sheet - bấm mở trang">${escHtml(r.existing)}</a>`
      : `<div class="fi-top"></div>`;
    const idCell = `<td class="fi-cell fi-id">${existingTop}${idBottom}</td>`;

    // Chọn trong các kết quả tìm được, hoặc gõ ID tự tìm trên Fragrantica (dòng đã tìm / không thấy / lỗi)
    let pickCell = "";
    if (r.options && r.options.length) {
      const inOptions = r.options.some(op => op.id === r.chosenId);
      const opts = [`<option value="">— Không chọn (để trống ID) —</option>`]
        .concat(r.chosenId && !inOptions ? [`<option value="${escAttr(r.chosenId)}" selected>ID nhập tay: ${escHtml(r.chosenId)}</option>`] : [])
        .concat(r.options.map(op => `<option value="${escAttr(op.id)}"${op.id === r.chosenId ? " selected" : ""}>${escHtml(optionLabel(op))}</option>`));
      pickCell = `<select class="fi-pick" data-row="${i}" title="★ trùng tên + nồng độ · ☆ trùng tên, Fragrantica không ghi nồng độ">${opts.join("")}</select>`;
    }
    if (showResult && r.state !== "kept") {
      pickCell += `<input type="text" class="fi-manual" data-row="${i}" inputmode="numeric" placeholder="Hoặc gõ ID rồi Enter" title="Gõ ID tự tìm trên Fragrantica (số cuối link trang nước hoa) rồi Enter">`;
    }

    // Năm / Giới tính: trên = sheet, dưới = Fragrantica. Xanh trùng, đỏ lệch hẳn; không rõ (Unisex với Nam / Nữ,
    // lệch 1 năm, thiếu dữ liệu) để chữ thường - không tính vào bộ lọc
    const pairCell = (ours, theirs, score, extraCls) => {
      const bottom = !theirs ? "" : (score > 0 ? `<div class="cell-result is-same">${escHtml(theirs)}</div>` :
        (score < 0 ? `<div class="cell-result is-alert">${escHtml(theirs)}</div>` : `<div class="fi-plain">${escHtml(theirs)}</div>`));
      return `<td class="fi-cell fi-pair${extraCls || ""}"><div class="fi-top">${escHtml(ours || "")}</div>${bottom}</td>`;
    };
    // Năm: có Get Data thì lấy năm trên trang nước hoa (khớp sheet xanh, khác vàng), không thì năm từ kết quả Get ID
    let yearCell;
    if (r.data && r.data.values && r.data.values.year && r.data.values.year !== "-") {
      yearCell = `<td class="fi-cell fi-pair"><div class="fi-top">${escHtml(r.year || "")}</div>${dataBottom(r, "year")}</td>`;
    } else {
      yearCell = pairCell(r.year, o ? o.year : "", o ? o.yScore : 0);
    }
    // Giới tính: khác sheet là đỏ (kể cả Unisex với Nam / Nữ), trùng xanh, thiếu 1 bên chữ thường. Chỉ đổi màu hiển thị,
    // điểm gScore dùng để tự chọn kết quả giữ nguyên (Unisex với Nam / Nữ = 0)
    const fSex = o ? (GENDER_LABEL[o.gender] || "") : "";
    const ourSex = M.normGender(r.sex);
    const sexScore = !fSex || !ourSex ? 0 : (ourSex === o.gender ? 1 : -1);
    const sexCell = pairCell(r.sex, fSex, sexScore);

    // Nút từng dòng (cột Ghi chú): Tìm / Tìm lại (Get ID), Lấy data (khi có ID), Xóa (khi đã có kết quả).
    // Đang chạy tới dòng này: ẩn nút; đang chờ trong hàng: "Đang chờ..."
    let actions = "";
    if (r.state !== "skip") {
      if (r._searching) actions = "";
      else if (running && r._queued) actions = `<div class="fi-rerun-wait">Đang chờ...</div>`;
      else {
        const fresh = r.state === "pending" || r.state === "kept";
        const btns = [`<button type="button" class="btn-th-action fi-rerun" data-rerun="${i}" title="${r.state === "kept" ? "Get ID dòng này để đối chiếu với ID có sẵn" : (fresh ? "Get ID riêng dòng này" : "Get ID lại riêng dòng này (kết quả mới thay kết quả cũ)")}">${fresh ? "Tìm" : "Tìm lại"}</button>`];
        if (dataIdOf(r)) btns.push(`<button type="button" class="btn-th-action fi-getdata" data-getdata="${i}" title="Get Data dòng này: mở trang ID ${escAttr(dataIdOf(r))} trên Fragrantica, lấy dữ liệu về các cột">${r.data ? "Lấy lại data" : "Lấy data"}</button>`);
        if (SEARCHED.includes(r.state) || r.data) btns.push(`<button type="button" class="btn-th-action btn-th-clear fi-clear-row" data-clear-row="${i}" title="Xóa hết kết quả Get ID + Get Data của dòng này (về như lúc mới tải Data Sets)">Xóa</button>`);
        actions = `<div class="fi-row-actions">${btns.join("")}</div>`;
      }
    }
    const ds = dataStatus(r);
    let dataText = DATA_NOTE[ds] || "";
    if (ds === "review") {
      const nDiff = dataDiffs(r).length;
      const what = !notesMissing(r.data) ? "số vote" : (onlyNotesMissing(r.data) ? "accord / note" : "số vote + accord / note");
      dataText = votesMissing(r.data)
        ? `Data: thiếu ${what} (Fragrantica không có?)${nDiff ? `, ${nDiff} cột khác sheet` : ""}`
        : `${dataText} (${nDiff})`;
    }
    const dataNote = ds ? `<div class="fi-data-note is-${ds}"${r.data && r.data.error ? ` title="${escAttr(r.data.error)}"` : ""}>${dataText}</div>` : "";

    return `<tr class="excel-row${cls === "is-alert" ? " row-alert" : ""}${r._searching ? " fi-searching" : ""}" data-row="${i}" data-img="${escAttr(o ? o.img : "")}">` +
      `<td class="td-num">${i + 1}</td>` +
      `<td class="fi-note" title="${escAttr(r.query ? `Đã tìm: ${r.query}` : "")}">${escHtml(r.note || "")}${dataNote}${actions}</td>` +
      `<td>${pickCell}</td><td class="td-thumb">${ToolShell.thumbHtml(o ? o.img : "")}</td>${nameCell}${sexCell}${idCell}` +
      `${extraCell(r, ACCORDS_FIELD)}${yearCell}${REST_FIELDS.map(f => extraCell(r, f)).join("")}</tr>`;
  }

  // Thứ tự hiển thị: "sheet" = đúng thứ tự dòng sheet (dòng cuối = sản phẩm mới nhất), "az" = tên A-Z.
  // Chỉ đổi thứ tự vẽ + thứ tự chạy Get ID / Get Data; rows, số # và Copy ID / Copy Data luôn theo thứ tự sheet
  const NAME_COLLATOR = new Intl.Collator("vi", { sensitivity: "base", numeric: true });
  function displayOrder() {
    const idx = rows.map((r, i) => i);
    if (sortSelect.value === "az") idx.sort((a, b) => NAME_COLLATOR.compare(rows[a].name || "", rows[b].name || "") || a - b);
    return idx;
  }

  function render() {
    tbody.innerHTML = rows.length ? displayOrder().map(i => rowHtml(rows[i], i)).join("") : EMPTY_HTML;
    if (rows.length) Array.from(tbody.rows).forEach(applyFilter);
    if (freeze) freeze.apply();
    updateSummary();
  }

  function renderRow(i) {
    const old = tbody.querySelector(`tr[data-row="${i}"]`);
    if (!old) return render();
    const tmp = document.createElement("tbody");
    tmp.innerHTML = rowHtml(rows[i], i);
    const tr = tmp.firstElementChild;
    old.replaceWith(tr);
    if (freeze) freeze.applyRow(tr);
    applyFilter(tr);
    updateSummary();
  }

  function updateSummary() {
    const counts = { all: 0, ok: 0, review: 0, fix: 0 };
    let pending = 0;
    let noData = 0;
    rows.forEach(r => {
      if (r.state === "skip") return;
      counts.all++;
      // Đếm giống bộ lọc: tính cả trạng thái Get ID lẫn Get Data (dòng vừa vàng vừa đỏ đếm ở cả 2)
      const ds = dataStatus(r);
      const isFix = ["none", "error"].includes(r.state) || ds === "fix";
      const isReview = r.state === "review" || ds === "review";
      if (r.state === "pending" && !ds) pending++;
      else {
        if (isFix) counts.fix++;
        if (isReview) counts.review++;
        if (!isFix && !isReview) counts.ok++;
      }
      if (dataIdOf(r) && !r.data) noData++;
    });
    const item = (key, label) => `<span class="row-summary-item is-${key}">${counts[key].toLocaleString("vi-VN")} ${label}</span>`;
    rowSummary.innerHTML = item("all", "Tất Cả") + item("ok", "Đã Đúng") + item("review", "Cần Xem Xét") + item("fix", "Cần Sửa");
    if (!running) {
      const parts = [];
      if (pending) parts.push(`${pending.toLocaleString("vi-VN")} dòng chưa có ID`);
      if (noData) parts.push(`${noData.toLocaleString("vi-VN")} dòng có ID chưa lấy data`);
      progressNote.innerText = parts.join(" · ");
    }
  }

  function setStatus(ready, text) {
    statusBadge.querySelector(".status-dot").classList.toggle("ready", ready);
    statusText.innerText = text;
  }

  // Nút đang chạy thành "Dừng", nút còn lại khóa (2 việc dùng chung 1 cửa sổ Fragrantica)
  function paintRunButtons() {
    [[btnGetId, "id", "Get ID"], [btnGetData, "data", "Get Data"]].forEach(([btn, kind, label]) => {
      const active = running && jobKind === kind;
      btn.innerText = active ? (stopRequested ? "Đang dừng..." : "Dừng") : `${label} ▾`;
      btn.classList.toggle("is-running", active);
      btn.disabled = running && !active;
    });
  }

  // ---------- Get ID: tìm trên trang tìm kiếm Fragrantica ----------
  // Chạy TRONG trang tìm kiếm Fragrantica (chrome.scripting.executeScript, phải tự chứa đủ, không dùng biến ngoài).
  // Gõ query vào ô tìm kiếm chính của trang, đợi kết quả ổn định (URL đã đổi theo query + danh sách 800ms không đổi).
  // Đợi bằng MutationObserver + setTimeout 1 lần (không lặp timer) để tab chạy nền không bị trình duyệt làm chậm.
  // Trả về { hits: [{ id, href, name, brand, year, votes, img }], reason } hoặc { error: "blocked" | "no-search", detail }
  async function searchInPage(query, timeoutMs) {
    const BLOCK_RE = /just a moment|attention required|access denied|too many requests|verify you are human|captcha/i;
    const shown = el => { const b = el.getBoundingClientRect(); return b.width > 40 && b.height > 40; };
    const blocked = () => BLOCK_RE.test(document.title) || Boolean(document.querySelector("#challenge-form, .cf-turnstile")) ||
      Array.from(document.querySelectorAll('iframe[src*="challenges.cloudflare.com"], iframe[src*="captcha"]')).some(shown);
    const findInput = () => Array.from(document.querySelectorAll('input[type="search"]')).find(i => /start typing/i.test(i.placeholder || ""));
    // Trang vừa tải: đợi ô tìm kiếm + khung kết quả hiện (tối đa 10 giây)
    if (!findInput() || !document.querySelector(".ais-InfiniteHits")) {
      await new Promise(resolve => {
        const obs = new MutationObserver(() => { if (findInput() && document.querySelector(".ais-InfiniteHits")) { obs.disconnect(); clearTimeout(t); resolve(); } });
        obs.observe(document.documentElement, { childList: true, subtree: true });
        const t = setTimeout(() => { obs.disconnect(); resolve(); }, 10000);
      });
    }
    if (blocked()) return { error: "blocked", detail: document.title };
    const input = findInput();
    const list = document.querySelector(".ais-InfiniteHits");
    if (!input || !list) return { error: "no-search", detail: `${document.title} | ${location.href}` };

    const read = () => Array.from(list.querySelectorAll("a.prefumeHbox")).map(a => {
      const href = a.getAttribute("href") || "";
      const m = href.match(/-(\d+)\.html/);
      const txt = sel => ((a.querySelector(sel) || {}).textContent || "").trim();
      const footEl = a.lastElementChild && a.lastElementChild.lastElementChild;
      const foot = (footEl ? footEl.textContent : "").replace(/\s+/g, " ").trim();
      const fm = foot.match(/^((?:19|20)\d\d)?\s*([\d,.]*)$/) || [];
      // title dạng "Dolce&Gabbana The One for Men Eau de Parfum male 2015": giới tính ở cuối (trước năm)
      const gm = (a.getAttribute("title") || "").match(/\b(male|female|unisex)\b(?:\s+(?:19|20)\d\d)?\s*$/i);
      return {
        id: m ? m[1] : "", href: new URL(href, location.origin).href, name: txt("h3"), brand: txt("p"),
        year: fm[1] || "", votes: (fm[2] || "").replace(/[,.]/g, ""), img: (a.querySelector("img") || {}).src || "",
        gender: gm ? gm[1].toLowerCase() : ""
      };
    }).filter(h => h.id);
    const urlQuery = () => (new URLSearchParams(location.search).get("query") || "").trim();
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;

    // Chỉ đọc khi danh sách ĐÃ ĐỔI sau khi gõ (đọc sớm sẽ lấy nhầm kết quả của tên trước khi Fragrantica trả chậm):
    // đổi xong 800ms không đổi thêm + URL đã theo query -> đọc. 5 giây không đổi gì mà URL đã theo query -> kết quả giống hệt lần trước
    return new Promise(resolve => {
      let settle = null;
      let done = false;
      let mutated = false;
      let emptyChecked = false;
      const finish = reason => {
        if (done) return;
        done = true;
        obs.disconnect();
        clearTimeout(settle);
        clearTimeout(unchanged);
        clearTimeout(hard);
        resolve(blocked() ? { error: "blocked", detail: document.title } : { hits: read(), reason });
      };
      // Danh sách trống có thể chỉ là lúc trang đang tải (xóa kết quả cũ trước khi vẽ kết quả mới): đợi thêm 2,5 giây
      // 1 lần, vẫn trống mới coi là không có kết quả
      const onQuiet = () => {
        if (urlQuery() !== query.trim()) return;
        if (!read().length && !emptyChecked) {
          emptyChecked = true;
          settle = setTimeout(onQuiet, 2500);
          return;
        }
        finish("settled");
      };
      const obs = new MutationObserver(() => {
        mutated = true;
        clearTimeout(settle);
        settle = setTimeout(onQuiet, 800);
      });
      obs.observe(list, { childList: true, subtree: true, characterData: true });
      const unchanged = setTimeout(() => { if (!mutated && urlQuery() === query.trim()) finish("unchanged"); }, 5000);
      const hard = setTimeout(() => finish("timeout"), timeoutMs || 15000);
      setter.call(input, query);
      input.dispatchEvent(new Event("input", { bubbles: true }));
    });
  }

  // ---------- Get Data: đọc trang nước hoa (giống bookmarklet fragrantica-get-data.html) ----------
  // Chạy TRONG trang /perfume/x/x-<ID>.html (tự chứa đủ). Cuộn trang cho Longevity / Sillage tải, bấm "Show votes" lấy
  // Main notes, đọc chữ trên trang. Trả về { values: [35 giá trị: ID, accords, năm, collections, 5 rating, 6 mùa / giờ,
  // 5 longevity, 4 sillage, top, middle, base, main, ID top, ID middle, ID base, ID main, ID nước hoa similar / also like /
  // collection], incomplete, loaded }
  // hoặc { error: "blocked" | "wrong-page", detail }
  async function scrapePerfumePage(expectId) {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const BLOCK_RE = /just a moment|attention required|access denied|too many requests|verify you are human|captcha/i;
    const shown = el => { const b = el.getBoundingClientRect(); return b.width > 40 && b.height > 40; };
    const blocked = () => BLOCK_RE.test(document.title) || Boolean(document.querySelector("#challenge-form, .cf-turnstile")) ||
      Array.from(document.querySelectorAll('iframe[src*="challenges.cloudflare.com"], iframe[src*="captcha"]')).some(shown);
    if (blocked()) return { error: "blocked", detail: document.title };
    const pid = (location.pathname.match(/-(\d+)\.html/) || [])[1] || "";
    if (!/\/perfume\//.test(location.pathname) || pid !== String(expectId)) return { error: "wrong-page", detail: location.href };
    if (!document.querySelector("h1")) return { error: "wrong-page", detail: `${document.title} | ${location.href}` };

    // Khu Longevity / Sillage chỉ tải khi nằm trên màn hình đủ lâu. Cuộn xuống từng bước 80% màn hình, dừng 0,3 giây
    // (thử thật 25/11/2026 trên Dior Sauvage: dừng 0,1 giây thì trang không kịp tải, cuộn tới đáy vẫn không có; 0,3 giây
    // thì tải ở ~5.600px), tối đa tới SCROLL_MAX px (khu đó thường ở ~6.000px); thấy chữ LONGEVITY là dừng
    const SCROLL_MAX = 16000;
    const hasPerf = () => /(^|\n)\s*LONGEVITY\s*(\n|$)/i.test(document.body.innerText);
    const seek = async () => {
      const step = Math.max(400, Math.round(innerHeight * 0.8));
      for (let k = 0, y = 0; k < Math.ceil(SCROLL_MAX / step) && !hasPerf(); k++) {
        y += step;
        scrollTo({ top: y, left: 0, behavior: "instant" });
        await sleep(300);
      }
      for (let i = 0; i < 10 && !hasPerf(); i++) await sleep(100);
      return hasPerf();
    };
    // Sau Longevity cuộn tiếp (cùng bước / cùng nhịp) tới khu review để 3 mục ID nước hoa tải: "This perfume reminds me of"
    // chỉ tải khi cuộn tới (Collections / People who like this also like có sẵn). Dừng khi 1 trong các mốc ĐÃ HIỆN TRÊN MÀN
    // HÌNH (chữ "Add Your Review" có sẵn trong trang ngay từ đầu, chỉ xét có trong trang là sai) - nhiều mốc để lỡ cuộn lố
    // vẫn dừng được. Tới mốc mà chưa thấy mục "reminds me of" thì chờ thêm tối đa 1,5 giây (chai ít vote có thể không có).
    // Thử thật 26/11/2026: Aventus mục đó ở ~7.570px, mốc Add Your Review ngay dưới mục "also like"
    const REVIEW_MARK = /^(add your review|all reviews by date|most helpful reviews|newest reviews)$/i;
    const leafText = e => (e.textContent || "").trim().replace(/\s+/g, " ");
    const reviewSeen = () => Array.from(document.body.querySelectorAll("h1, h2, h3, h4, h5, div, span, b, p, a"))
      .some(e => !e.children.length && REVIEW_MARK.test(leafText(e)) && e.getBoundingClientRect().top < innerHeight);
    const hasSimilar = () => /(^|\n)\s*this perfume reminds me of\s*(\n|$)/i.test(document.body.innerText);
    const seekReviews = async () => {
      const step = Math.max(400, Math.round(innerHeight * 0.8));
      for (let y = scrollY; y < SCROLL_MAX && !reviewSeen(); ) {
        y += step;
        scrollTo({ top: y, left: 0, behavior: "instant" });
        await sleep(300);
      }
      for (let i = 0; i < 15 && !hasSimilar(); i++) await sleep(100);
    };
    // Chữ "Longevity" của khu Performance (ưu tiên cái nằm sau chữ "Performance") để cuộn về giữa màn hình lúc chờ số vote
    const perfAnchor = () => {
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let first = null, afterPerf = false;
      for (let n = w.nextNode(); n; n = w.nextNode()) {
        const t = n.nodeValue.trim();
        if (/^performance$/i.test(t)) afterPerf = true;
        else if (/^longevity$/i.test(t)) {
          if (afterPerf) return n.parentElement;
          if (!first) first = n.parentElement;
        }
      }
      return first;
    };

    // Đọc chữ trên trang (không cuộn). Thiếu khu nào thì ô đó "-"
    const run = async () => {
      const L = document.body.innerText.split("\n").map(s => s.trim()).filter(Boolean);
      const idx = (re, from = 0, to = L.length) => { for (let i = Math.max(0, from); i < to; i++) if (re.test(L[i])) return i; return -1; };
      const num = v => {
        if (v == null) return null;
        v = String(v).trim().toLowerCase().replace(/,/g, "");
        const k = v.match(/^(\d+(?:\.\d+)?)\s*k$/);
        if (k) return String(Math.round(parseFloat(k[1]) * 1000));
        return /^\d+$/.test(v) ? v : null;
      };
      const between = (startRe, endRe, from = 0, to = L.length) => {
        const s = idx(startRe, from, to);
        if (s < 0) return null;
        const e = idx(endRe, s + 1, to);
        return L.slice(s + 1, e < 0 ? Math.min(s + 40, to) : e);
      };
      const pairs = (b, labels) => labels.map(lb => {
        if (!b) return "-";
        const i = b.findIndex((x, j) => x.toLowerCase() === lb && num(b[j + 1]) !== null);
        return i < 0 ? "-" : num(b[i + 1]);
      });
      // Danh sách note / accord: bỏ số vote, chữ nút Show / Hide votes, trùng lặp. Trang đang bật "Show votes" (Fragrantica
      // nhớ lựa chọn này) thì khối "MAIN NOTES ACCORDING TO YOUR VOTES" + note kèm số vote nằm trước danh sách thật:
      // bỏ tiêu đề đó, chỉ lấy phần sau số vote cuối cùng (không có số thì chỉ bỏ tiêu đề)
      const list = b => {
        let s = (b || []).filter(x => !/^(show|hide) (votes|labels)$/i.test(x));
        const h = s.findIndex(x => /^main notes according to your votes$/i.test(x));
        if (h >= 0) {
          let ln = -1;
          s.forEach((x, k) => { if (k > h && num(x) !== null) ln = k; });
          s = ln >= 0 ? s.slice(ln + 1) : s.filter((x, k) => k !== h);
        }
        const a = [...new Set(s.filter(x => num(x) === null))];
        return a.length ? a.join(", ") : "-";
      };
      const accords = list(between(/^main accords$/i, /^search by accords$/i));
      const txt = document.body.innerText;
      const ym = txt.match(/was launched in (\d{4})/i) || document.title.match(/(\d{4})\s*$/);
      const year = ym ? ym[1] : "-";
      let coll = "-";
      const ci = idx(/^collections(\s+.+)?$/i);
      if (ci >= 0) coll = L[ci].replace(/^collections\s*/i, "").trim() || L[ci + 1] || "-";
      const RL = ['love', 'like', 'ok', 'dislike', 'hate'], WL = ['winter', 'spring', 'summer', 'fall', 'day', 'night'];
      const rb = between(/^rating$/i, /^when to wear$/i), wb = between(/^when to wear$/i, /^perfume rating/i);
      let rating = pairs(rb, RL), wear = pairs(wb, WL);
      // Số vote chính xác từ độ dài thanh vote (chữ trên trang chỉ ghi gọn "13.5k"). Rating: % (6 chữ số) x tổng vote ghi
      // trên trang ("... out of 5 with 35,165 votes"). When to wear: % so với thanh dài nhất (100%) -> thử từng tổng trong
      // khoảng chữ "k" của thanh đó, chỉ nhận khi đúng 1 tổng khớp mọi thanh. Mỗi số phải khớp chữ trên trang (dưới 1000
      // đúng y, có "k" lệch tối đa 50). Không khớp / không chắc -> giữ số đọc từ chữ. Longevity / Sillage: thanh chỉ ghi %
      // nguyên (1% ~ vài trăm vote), thô hơn chữ "k" -> không dùng
      try {
        const raw = (b, labels) => labels.map(lb => { if (!b) return null; const i = b.findIndex((x, j) => x.toLowerCase() === lb && num(b[j + 1]) !== null); return i < 0 ? null : b[i + 1]; });
        const bars = (first, last, n) => {
          const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let el = null;
          for (let t = tw.nextNode(); t && !el; t = tw.nextNode()) if (t.nodeValue.trim().toLowerCase() === first) el = t.parentElement;
          while (el && !(el.innerText || '').split('\n').some(s => s.trim().toLowerCase() === last)) el = el.parentElement;
          if (!el) return null;
          const ws = [...el.querySelectorAll('div')].map(d => d.style.width).filter(x => /^[\d.]+%$/.test(x)).map(parseFloat);
          return ws.length === n ? ws : null;
        };
        const fits = (c, S, p) => p === 0 ? c === 0 : Math.abs(c / S * 100 - p) <= 0.5 * Math.pow(10, Math.floor(Math.log10(p)) - 5) + 1e-9;
        const exact = (ws, raws, total) => {
          if (!ws || raws.some(r => r == null)) return null;
          const sh = raws.map(r => ({ v: Number(num(r)), tol: /k$/i.test(String(r).trim()) ? 50 : 0 }));
          const at = S => { const c = ws.map(p => Math.round(p * S / 100)); return c.every((x, i) => Math.abs(x - sh[i].v) <= sh[i].tol && fits(x, S, ws[i])) ? c : null; };
          let c = total ? at(total) : null;
          if (!c) {
            const top = ws.indexOf(Math.max(...ws));
            if (ws[top] !== 100) return null;
            const hits = [];
            for (let S = sh[top].v - sh[top].tol; S <= sh[top].v + sh[top].tol && hits.length < 2; S++) { const h = at(S); if (h) hits.push(h); }
            if (hits.length !== 1) return null;
            c = hits[0];
          }
          return c.map(String);
        };
        // Tổng vote Rating: thẻ itemprop="ratingCount"; không có thì dòng "out of 5 with N votes" (dòng này bị ẩn ở một số
        // bề ngang cửa sổ nên đọc textContent, không đọc innerText)
        const rcEl = document.querySelector('[itemprop="ratingCount"]');
        const tm = document.body.textContent.match(/out of 5 with\s+([\d.,]+)\s+votes/i);
        const total = Number(String((rcEl && (rcEl.getAttribute('content') || rcEl.textContent)) || (tm && tm[1]) || '').replace(/[^\d]/g, ''));
        rating = exact(bars('love', 'hate', 5), raw(rb, RL), total) || rating;
        wear = exact(bars('winter', 'night', 6), raw(wb, WL), 0) || wear;
      } catch (e) {}
      const pf = Math.max(0, idx(/^performance$/i));
      const lon = pairs(between(/^longevity$/i, /^sillage$/i, pf), ["very weak", "weak", "moderate", "long lasting", "eternal"]);
      const sil = pairs(between(/^sillage$/i, /^(collections|demographics|gender|price value)/i, pf), ["intimate", "moderate", "strong", "enormous"]);
      let top = "-", mid = "-", base = "-";
      const p = idx(/^perfume pyramid$/i);
      if (p >= 0) {
        let pe = idx(/^(vote for ingredients|sponsored:|designer )/i, p + 1);
        if (pe < 0) pe = Math.min(p + 80, L.length);
        top = list(between(/^top notes$/i, /^(middle notes|base notes)$/i, p, pe));
        mid = list(between(/^middle notes$/i, /^base notes$/i, p, pe));
        base = list(between(/^base notes$/i, /^$a/, p, pe));
      } else {
        const f = idx(/^fragrance notes$/i);
        if (f >= 0) {
          let fe = idx(/^(vote for ingredients|sponsored:|designer )/i, f + 1);
          if (fe < 0) fe = Math.min(f + 80, L.length);
          top = list(L.slice(f + 1, fe).filter(x => !/^(show|hide) (votes|labels)$/i.test(x)));
        }
      }
      let main = "";
      try {
        const btn = [...document.querySelectorAll("button")].find(b => /^show votes$/i.test((b.innerText || "").trim()));
        if (btn) {
          btn.click();
          for (let i = 0; i < 20 && !/MAIN NOTES ACCORDING TO YOUR VOTES/i.test(document.body.innerText); i++) await sleep(50);
        }
        const L2 = document.body.innerText.split("\n").map(s => s.trim()).filter(Boolean);
        const s2 = L2.findIndex(x => /^main notes according to your votes$/i.test(x));
        if (s2 >= 0) {
          let e2 = L2.findIndex((x, i) => i > s2 && /^(top notes|middle notes|base notes|fragrance notes|vote for ingredients)$/i.test(x));
          if (e2 < 0) e2 = Math.min(s2 + 41, L2.length);
          main = L2.slice(s2 + 1, e2).filter(x => num(x) === null).slice(0, 6).join(", ");
        }
      } catch (e) {}
      return [pid, accords, year, coll, ...rating, ...wear, ...lon, ...sil, top, mid, base, main, ...noteIds(), ...perfumeIds()];
    };

    // ID note (link /notes/<Tên>-<ID>.html). Main = mọi link trong khung của tiêu đề "Main notes according to your votes"
    // (thẻ cha gần nhất có link, sau khi đã bấm Show votes). Link ngoài khung đó: đi theo thứ tự trang, tiêu đề Top / Middle /
    // Base notes (hoặc "Fragrance notes" khi không chia tầng -> cột Top) chọn khu; gặp "Vote for ingredients" / "Sponsored:" /
    // "Designer ..." thì hết khu. Bỏ ID trùng, giữ thứ tự. Thử thật 26/11/2026: Aventus Top 75, 132, 146, 77, 91 · Middle
    // 170, 34, 14 · Base 31, 4, 39, 41, 563; Santal 33 (chỉ "Fragrance notes"): khu Main nằm ngay sau tiêu đề Fragrance notes,
    // trước danh sách note -> phải tách theo khung, không theo thứ tự
    const noteIds = () => {
      const out = { top: [], mid: [], base: [], main: [] };
      const SEC = [[/^top notes$/i, "top"], [/^middle notes$/i, "mid"], [/^base notes$/i, "base"], [/^fragrance notes$/i, "top"]];
      const END = /^(vote for ingredients|sponsored:|designer )/i;
      const LINKS = 'a[href*="/notes/"]';
      const mainHead = Array.from(document.body.querySelectorAll("h1, h2, h3, h4, h5, div, span, b, p"))
        .find(e => e.children.length === 0 && /^main notes according to your votes$/i.test((e.textContent || "").trim()));
      let mainBox = mainHead ? mainHead.parentElement : null;
      for (let up = 0; up < 4 && mainBox && !mainBox.querySelector(LINKS); up++) mainBox = mainBox.parentElement;
      // Khung tìm được mà chứa luôn tiêu đề tầng hương = đã leo quá khung Main -> bỏ (cột Main ghi "-")
      if (mainBox && (!mainBox.querySelector(LINKS) || /(^|\n)\s*(top|middle|base|fragrance) notes\s*(\n|$)/i.test(mainBox.innerText))) mainBox = null;
      let sec = null;
      for (const el of document.body.querySelectorAll("*")) {
        if (el.tagName === "A") {
          const key = mainBox && mainBox.contains(el) ? "main" : sec;
          const m = key && (el.getAttribute("href") || "").match(/\/notes\/[^?#]*-(\d+)\.html/);
          if (m && !out[key].includes(m[1])) out[key].push(m[1]);
          continue;
        }
        if (el.children.length) continue;
        const t = (el.textContent || "").trim();
        if (!t || t.length > 60) continue;
        const hit = SEC.find(([re]) => re.test(t));
        if (hit) sec = hit[1];
        else if (END.test(t)) sec = null;
      }
      const j = a => (a.length ? a.join(", ") : "-");
      return [j(out.top), j(out.mid), j(out.base), j(out.main)];
    };

    // ID nước hoa ở 3 mục: This perfume reminds me of (perfume_similar_id), People who like this also like
    // (perfume_also_like_id), Collections (perfume_collection_id). Mỗi mục = khung của tiêu đề (thẻ cha gần nhất có link
    // /perfume/...-<ID>.html); khung chứa luôn tiêu đề mục khác / mốc review hoặc > 80 link = leo quá -> bỏ. Bỏ ID chính chai
    // này, bỏ trùng, giữ thứ tự trang. Thử thật 26/11/2026: Aventus 20 / 20 / 6 ID; Burberry Weekend (ID 1000) 20 / 20 / "-"
    const perfumeIds = () => {
      const LINK = 'a[href*="/perfume/"]';
      const SECS = [/^this perfume reminds me of$/i, /^people who like this also like$/i, /^collections$/i];
      const OTHER = /^(collections|this perfume reminds me of|people who like this also like|add your review|all reviews by date|most helpful reviews|newest reviews)$/i;
      const leafs = Array.from(document.body.querySelectorAll("*")).filter(e => !e.children.length);
      return SECS.map(re => {
        const ids = [];
        for (const h of leafs.filter(e => re.test(leafText(e)))) {
          let box = h.parentElement;
          for (let up = 0; up < 5 && box && !box.querySelector(LINK); up++) box = box.parentElement;
          if (!box || !box.querySelector(LINK)) continue;
          if (Array.from(box.querySelectorAll("*")).some(e => e !== h && !e.children.length && OTHER.test(leafText(e)))) continue;
          const links = Array.from(box.querySelectorAll(LINK));
          if (links.length > 80) continue;
          for (const a of links) {
            const m = (a.getAttribute("href") || "").match(/\/perfume\/[^?#]*-(\d+)\.html/);
            if (m && m[1] !== pid && !ids.includes(m[1])) ids.push(m[1]);
          }
          if (ids.length) break;
        }
        return ids.length ? ids.join(", ") : "-";
      });
    };

    // 4 nhóm số vote: Rating (4-8), When to wear (9-14), Longevity (15-19), Sillage (20-23). Thiếu nguyên 1 nhóm = chưa tải kịp.
    // Main Accords (1), Top Notes (24) và Main Notes (27) luôn phải có (trống = "-" hoặc "")
    const groups = v => [v.slice(4, 9), v.slice(9, 15), v.slice(15, 20), v.slice(20, 24), [v[1]], [v[24]], [v[27]]];
    const missing = v => !v || groups(v).some(g => g.every(x => !x || x === "-"));
    // Cuộn tới khu Longevity rồi đọc (không thấy khu đó vẫn đọc thử). Thiếu nhóm vote / note nào: đưa chữ Longevity ra giữa
    // màn hình, chờ 2 giây, đọc lại, tối đa 5 lần (không thấy chữ thì đứng yên chờ, không cuộn tiếp). Vẫn thiếu thì trả về
    // phần đọc được: loaded = đã thấy khu Longevity (thiếu = trang không có), không thấy thì tool mở lại trang
    let loaded = await seek();
    // Tool bắt đầu đọc khi trang vừa có nội dung (chưa tải xong hẳn). Cuộn hết mà chưa thấy khu Longevity: đợi trang tải
    // xong (tối đa 5 giây), về đầu trang, cuộn lại 1 lần (thử thật 25/11/2026: Sauvage cuộn sớm vẫn tải kịp ở ~4.500px)
    if (!loaded && !blocked()) {
      for (let i = 0; i < 50 && document.readyState !== "complete"; i++) await sleep(100);
      scrollTo({ top: 0, left: 0, behavior: "instant" });
      await sleep(300);
      loaded = await seek();
    }
    if (!blocked()) await seekReviews();
    let values = await run();
    for (let k = 0; k < 5 && missing(values); k++) {
      const anchor = perfAnchor();
      if (anchor) anchor.scrollIntoView({ block: "center" });
      await sleep(2000);
      values = await run();
    }
    if (blocked()) return { error: "blocked", detail: document.title };
    scrollTo({ top: 0, left: 0, behavior: "instant" });
    return { values, incomplete: missing(values), loaded: loaded || hasPerf() };
  }

  const sleep = ms => new Promise(r => setTimeout(r, ms));

  async function waitTabComplete(tabId) {
    for (let i = 0; i < 100; i++) {
      const tab = await chrome.tabs.get(tabId);
      if (tab.status === "complete") return tab;
      await sleep(300);
    }
    throw new Error("Trang Fragrantica tải quá lâu");
  }

  // Tab Fragrantica của tool: dùng lại tab đã mở (của tool hoặc tab /search/ có sẵn), không có thì mở cửa sổ mới (không giành focus).
  // waitComplete = false (Get Data): không chờ trang cũ tải xong ảnh / quảng cáo, vì sắp chuyển sang trang khác
  async function ensureSearchTab(waitComplete = true) {
    if (searchTabId !== null) {
      try {
        const tab = await chrome.tabs.get(searchTabId);
        if (/^https:\/\/www\.fragrantica\.com\//.test(tab.url || "")) {
          if (waitComplete) await waitTabComplete(tab.id);
          return tab.id;
        }
      } catch (e) {}
      searchTabId = null;
    }
    const tabs = await chrome.tabs.query({ url: "https://www.fragrantica.com/search/*" });
    if (tabs.length) {
      searchTabId = tabs[0].id;
    } else {
      const win = await chrome.windows.create({ url: SEARCH_URL, focused: false, width: 1100, height: 800, type: "normal" });
      searchTabId = win.tabs[0].id;
    }
    await waitTabComplete(searchTabId);
    return searchTabId;
  }

  async function searchInTab(query) {
    for (let attempt = 0; attempt < 2; attempt++) {
      const tabId = await ensureSearchTab();
      let res;
      try {
        const [inj] = await chrome.scripting.executeScript({ target: { tabId }, func: searchInPage, args: [query, 15000] });
        res = inj && inj.result;
      } catch (e) {
        res = { error: "inject", detail: e.message || String(e) };
      }
      if (!res) res = { error: "inject", detail: "Không nhận được kết quả" };
      // Tab đang ở trang khác của Fragrantica (vd trang nước hoa sau Get Data): đưa về trang tìm kiếm rồi thử lại 1 lần
      if (res.error === "no-search" && attempt === 0) {
        await chrome.tabs.update(tabId, { url: SEARCH_URL });
        await sleep(1000);
        continue;
      }
      return res;
    }
    return { error: "no-search", detail: "Không thấy ô tìm kiếm" };
  }

  // Chạy trong trang: trang nước hoa đúng ID đã dựng xong nội dung (DOM xong + có h1) chưa. Trang cũ đã đánh dấu
  // __fiLeaving (sắp rời) thì không tính, để mở lại đúng trang đó không đọc nhầm trang cũ
  function pageReadyInPage(pid) {
    if (window.__fiLeaving) return "old";
    const m = location.pathname.match(/-(\d+)\.html/);
    return document.readyState !== "loading" && Boolean(document.querySelector("h1")) && Boolean(m) && m[1] === pid ? "ready" : "wait";
  }

  // Đợi trang mới có nội dung là đọc luôn, không chờ ảnh / quảng cáo / review tải xong (đo thật Aventus 25/11/2026: có nội
  // dung ở ~1,2 giây, tải xong hẳn ~3,2 giây với ~195 file). Trang lạ / captcha không có h1: đợi tải xong rồi để
  // scrapePerfumePage báo lỗi. Tối đa ~30 giây
  async function waitPageReady(tabId, id) {
    for (let i = 0; i < 120; i++) {
      try {
        const t = await chrome.tabs.get(tabId);
        if ((t.url || "").includes(`-${id}.html`) || t.status === "complete") {
          const [inj] = await chrome.scripting.executeScript({ target: { tabId }, func: pageReadyInPage, args: [String(id)] });
          const state = inj && inj.result;
          if (state === "ready") return;
          if (state === "wait" && t.status === "complete") return;   // trang mới tải xong mà vẫn chưa "ready": để scrape báo lỗi
        }
      } catch (e) {}   // trang đang chuyển: thử lại
      await sleep(250);
    }
    throw new Error("Trang Fragrantica tải quá lâu");
  }

  // Thu nhỏ tab của tool lúc Get Data (mẹo của Minh): ở 25% một màn hình chứa gấp ~4 lần chiều ngang và chiều dọc, các khu
  // chỉ tải khi hiện trên màn hình (Longevity / Sillage, This perfume reminds me of) tải ngay hoặc sau 1-2 lần cuộn.
  // Chrome chỉ cho tối thiểu 25%. scope "per-tab": chỉ tab của tool, không đụng các tab Fragrantica khác (mặc định Chrome
  // nhớ zoom theo trang web -> mọi tab fragrantica.com đều nhỏ theo). Zoom per-tab tự về mặc định mỗi lần tab chuyển trang
  // nên đặt lại sau khi mỗi trang nước hoa có nội dung; xong lượt Get Data trả về mặc định. Lỗi (Chrome chặn) thì bỏ qua,
  // phần cuộn trang vẫn làm như cũ
  const DATA_ZOOM = 0.25;
  async function setTabZoom(tabId, factor) {
    try {
      await chrome.tabs.setZoomSettings(tabId, { scope: "per-tab" });
      await chrome.tabs.setZoom(tabId, factor);
    } catch (e) {}
  }

  // Mở trang nước hoa theo ID trong tab của tool rồi đọc dữ liệu
  async function scrapeInTab(id) {
    const tabId = await ensureSearchTab(false);
    try {
      await chrome.scripting.executeScript({ target: { tabId }, func: () => { window.__fiLeaving = true; } });
    } catch (e) {}
    await chrome.tabs.update(tabId, { url: idUrl(id) });
    // Đợi tab bắt đầu tải trang mới (status về loading), không đọc nhầm trang cũ (kể cả khi mở lại đúng trang đó)
    for (let i = 0; i < 20; i++) {
      const t = await chrome.tabs.get(tabId);
      if (t.status !== "complete") break;
      await sleep(150);
    }
    await waitPageReady(tabId, id);
    await setTabZoom(tabId, DATA_ZOOM);
    try {
      const [inj] = await chrome.scripting.executeScript({ target: { tabId }, func: scrapePerfumePage, args: [id] });
      return (inj && inj.result) || { error: "inject", detail: "Không nhận được kết quả" };
    } catch (e) {
      return { error: "inject", detail: e.message || String(e) };
    }
  }

  const ERROR_TEXT = {
    blocked: "Fragrantica hiện captcha / chặn truy cập",
    "no-search": "Không thấy ô tìm kiếm trên trang Fragrantica",
    inject: "Không chạy được trên tab Fragrantica",
    "wrong-page": "Không mở được trang nước hoa (ID sai / trang lạ)",
    "not-loaded": "Trang chưa tải Longevity / Sillage"
  };

  // ---------- Chọn dòng cho 2 nút ----------
  const ID_REVIEW_FIX = ["review", "none", "error"];
  const JOB_ROWS = {
    "id:all": () => rows.map((r, i) => i).filter(i => rows[i].state !== "skip"),
    "id:missing": () => rows.map((r, i) => i).filter(i => !rows[i].existing && ["pending", "none", "error"].includes(rows[i].state)),
    "id:reviewfix": () => rows.map((r, i) => i).filter(i => ID_REVIEW_FIX.includes(rows[i].state)),
    "data:all": () => rows.map((r, i) => i).filter(i => dataIdOf(rows[i])),
    // Chưa có Data: chưa Get / lỗi, hoặc Data lấy trước khi có 4 cột ID note
    "data:missing": () => rows.map((r, i) => i).filter(i => dataIdOf(rows[i]) && (!rows[i].data || dataStatus(rows[i]) === "fix" ||
      (rows[i].data.values && !NOTE_ID_KEYS.every(k => k in rows[i].data.values)))),
    "data:reviewfix": () => rows.map((r, i) => i).filter(i => dataIdOf(rows[i]) && ["review", "fix"].includes(dataStatus(rows[i])))
  };
  const JOB_LABEL = {
    "id:all": "Get ID tất cả", "id:missing": "Get ID sản phẩm chưa có ID", "id:reviewfix": "Get ID cần xem xét + cần sửa",
    "data:all": "Get Data tất cả", "data:missing": "Get Data sản phẩm chưa có Data", "data:reviewfix": "Get Data cần xem xét + cần sửa"
  };

  function startJobFromMenu(job) {
    if (running) return;
    if (!rows.length) {
      showToast("📋 Chưa có dữ liệu Data Sets, bấm Tải lại.");
      return;
    }
    // Chạy theo thứ tự đang hiển thị (Thứ tự sheet / A-Z)
    const pos = new Map(displayOrder().map((i, k) => [i, k]));
    const list = JOB_ROWS[job]().sort((a, b) => pos.get(a) - pos.get(b));
    if (!list.length) {
      showToast(`✅ ${JOB_LABEL[job]}: không có dòng nào.`, 3500);
      return;
    }
    const kind = job.split(":")[0];
    showToast(`▶️ ${JOB_LABEL[job]}: ${list.length.toLocaleString("vi-VN")} dòng.`, 3000);
    startRun(list.map(i => ({ i, kind })), kind);
  }

  // Nút từng dòng: chưa chạy -> chạy riêng dòng đó; đang chạy -> xếp vào cuối hàng chờ
  function queueRow(i, kind) {
    const r = rows[i];
    if (!r || r.state === "skip") return;
    if (kind === "data" && !dataIdOf(r)) return;
    if (running) {
      if (r._searching || queue.some(q => q.i === i && q.kind === kind)) return;
      queue.push({ i, kind });
      r._queued = true;
      renderRow(i);
      showToast(`⏳ Dòng ${i + 1} xếp vào cuối hàng chờ.`);
      return;
    }
    startRun([{ i, kind }], kind);
  }

  // Get ID 1 dòng. Trả về { stop: lý do } khi phải dừng cả lượt, { timeout: true } khi hết giờ
  async function searchRow(r) {
    // Tìm lại dòng đã có kết quả mà lần này lỗi: giữ kết quả cũ, chỉ ghi chú lỗi
    const prev = r.options && r.options.length ? { state: r.state, note: r.note } : null;
    const failKeep = msg => prev ? Object.assign(r, { state: prev.state, note: `Tìm lại bị lỗi (${msg}), giữ kết quả cũ` }) : null;
    const parsed = M.parseName(r.name);
    let res = await searchInTab(parsed.query);
    // Không có kết quả khi kèm hãng: thử lại chỉ với tên
    if (!res.error && !res.hits.length && parsed.brandNames.length && !stopRequested) {
      await rest("id");
      res = await searchInTab(parsed.core);
    }
    // Vẫn trống: có thể trang chưa sẵn sàng / trả chậm (gặp ở lần tìm đầu sau khi mở trang) -> nghỉ 5 giây, tìm lại 1 lần
    if (!res.error && !res.hits.length && !stopRequested) {
      await sleep(5000);
      const again = await searchInTab(parsed.query);
      if (!again.error && again.hits.length) res = again;
    }
    if (res.error) {
      if (!failKeep(ERROR_TEXT[res.error] || "Lỗi")) Object.assign(r, { state: "error", note: `${ERROR_TEXT[res.error] || "Lỗi"}: ${res.detail || ""}`.trim(), query: parsed.query });
      return { stop: ERROR_TEXT[res.error] || "Lỗi" };
    }
    if (res.reason === "timeout" && !res.hits.length) {
      if (!failKeep("hết thời gian chờ")) Object.assign(r, { state: "error", note: "Hết thời gian chờ kết quả", query: parsed.query });
      return { timeout: true };
    }
    let hits = res.hits;
    let picked = M.pick(r.name, hits, { sex: r.sex, year: r.year });
    // Chưa khớp chắc: tìm thêm 1 lần với câu đã bỏ chữ phụ (Pour Homme, Limited Edition...), gộp kết quả 2 lần
    if (picked.status !== "ok" && parsed.looseQuery && !stopRequested) {
      await rest("id");
      const res2 = await searchInTab(parsed.looseQuery);
      if (!res2.error && res2.hits.length) {
        const seen = new Set(hits.map(h => h.id));
        hits = hits.concat(res2.hits.filter(h => !seen.has(h.id)));
        picked = M.pick(r.name, hits, { sex: r.sex, year: r.year });
      }
    }
    Object.assign(r, { state: picked.status, options: picked.options, chosenId: picked.chosenId, note: picked.note, query: parsed.query });
    return {};
  }

  // Get Data 1 dòng. Lỗi chặn / captcha -> dừng cả lượt; lỗi khác ghi vào dòng, chạy tiếp
  async function dataRow(r) {
    const id = dataIdOf(r);
    if (!id) return {};
    // Trang đã tự chờ số vote + Top / Main Notes (5 lần x 2 giây). Chỉ mở lại trang (tối đa DATA_ATTEMPTS lần) khi không thấy khu Longevity /
    // Sillage và còn thiếu số. Thấy khu đó mà vẫn thiếu = Fragrantica không có vote: giữ "-", dòng thành "Cần xem xét"
    let res = await scrapeInTab(id);
    for (let attempt = 1; attempt < DATA_ATTEMPTS && res.values && res.incomplete && !res.loaded && !stopRequested; attempt++) {
      progressNote.innerText = `Get Data: chưa thấy khu Longevity / Sillage, mở lại trang lần ${attempt + 1}/${DATA_ATTEMPTS}: ${r.name}`;
      await rest("data");
      const again = await scrapeInTab(id);
      if (again.error === "blocked" || again.error === "inject") { res = again; break; }
      if (again.values && (again.loaded || !again.incomplete || voteCount(again.values) > voteCount(res.values))) res = again;
    }
    if (res.error) {
      // Lấy lại data mà lần này lỗi: giữ data cũ (nếu có), chỉ ghi lỗi khi chưa có gì
      const msg = `${ERROR_TEXT[res.error] || "Lỗi"}${res.detail ? `: ${res.detail}` : ""}`;
      if (!(r.data && r.data.values)) r.data = { id, values: null, error: msg, at: Date.now() };
      if (res.error === "blocked" || res.error === "inject") return { stop: ERROR_TEXT[res.error] };
      return { failed: true };
    }
    const v = res.values;
    // Không thấy khu Longevity / Sillage = trang không tải đủ: tính là lỗi (3 dòng liền -> dừng, có thể Fragrantica đang
    // chậm / giới hạn). Thấy khu đó mà thiếu số (không có vote) thì không tính lỗi, chạy tiếp
    const out = res.incomplete && !res.loaded ? { failed: true } : {};
    // Lấy lại mà lần này vẫn thiếu số vote / note, ít hơn data cũ: giữ data cũ
    const oldVals = r.data && r.data.values;
    if (res.incomplete && oldVals && [...NUM_FIELDS.map(f => f.key), ...NOTE_REQUIRED].filter(k => normVal(k, oldVals[k])).length >= voteCount(v)) return out;
    const values = { main_accords: v[1], year: v[2] };
    REST_FIELDS.forEach((f, k) => { values[f.key] = v[3 + k]; });
    r.data = { id, values, error: "", at: Date.now(), loaded: Boolean(res.loaded) };
    return out;
  }

  // Số ô vote + Top / Main Notes đọc được (để chọn lần lấy tốt hơn khi lấy lại)
  const voteCount = v => [...v.slice(4, 24), v[1], v[24], v[27]].filter(x => x && x !== "-").length;

  async function startRun(items, kind) {
    if (typeof chrome === "undefined" || !chrome.scripting) {
      showToast("⚠️ Chưa có quyền chạy trên Fragrantica: tải lại extension (chrome://extensions → nút tải lại) rồi mở lại tool.", 5000);
      return;
    }
    queue = items.slice();
    jobKind = kind;
    running = true;
    stopRequested = false;
    paintRunButtons();
    setStatus(true, kind === "data" ? "Đang Get Data trên Fragrantica" : "Đang Get ID trên Fragrantica");
    let timeouts = 0;
    let fails = 0;
    let done = 0;
    let stopReason = "";
    try {
      // for...of trên mảng queue: dòng bấm nút trong lúc chạy (push vào cuối) cũng được chạy tới
      for (const item of queue) {
        if (stopRequested) { stopReason = "Đã dừng"; break; }
        const r = rows[item.i];
        if (!r) continue;
        const verb = item.kind === "data" ? "Get Data" : "Get ID";
        progressNote.innerText = `${verb} ${(done + 1).toLocaleString("vi-VN")}/${queue.length.toLocaleString("vi-VN")}: ${r.name}`;
        delete r._queued;
        r._searching = true;
        renderRow(item.i);
        scrollRowIntoView(item.i);
        const out = item.kind === "data" ? await dataRow(r) : await searchRow(r);
        delete r._searching;
        if ((done + 1) % SAVE_EVERY === 0) await save();
        renderRow(item.i);
        if (out.stop) { stopReason = out.stop; break; }
        if (out.timeout) {
          if (++timeouts >= 2) { stopReason = "Fragrantica không trả kết quả 2 lần liền (có thể đang bị giới hạn)"; break; }
        } else timeouts = 0;
        if (out.failed) {
          if (++fails >= 3) { stopReason = "Get Data lỗi 3 trang liền (trang không tải đủ / bị giới hạn)"; break; }
        } else fails = 0;
        done++;
        if (done < queue.length && !stopRequested) await rest(item.kind);
      }
    } catch (e) {
      stopReason = `Lỗi: ${e.message || e}`;
    } finally {
      // Trả zoom tab của tool về mặc định (100%) sau lượt có Get Data (xong / dừng / lỗi)
      if (searchTabId !== null && (kind === "data" || queue.some(q => q.kind === "data"))) await setTabZoom(searchTabId, 0);
      rows.forEach(r => { delete r._searching; delete r._queued; });
      try { await save(); } catch (e) {}
      queue = [];
      running = false;
      jobKind = "";
      stopRequested = false;
      paintRunButtons();
      render();
      if (stopReason && stopReason !== "Đã dừng") {
        setStatus(false, "Đã dừng vì lỗi");
        showToast(`⛔ ${stopReason}. Mở cửa sổ Fragrantica kiểm tra rồi chạy lại.`, 6000);
      } else {
        setStatus(true, stopReason ? "Đã dừng" : "Xong");
        showToast(stopReason ? `⏸️ Đã dừng sau ${done.toLocaleString("vi-VN")} dòng.` : `✅ Xong ${done.toLocaleString("vi-VN")} dòng!`, 3500);
      }
    }
  }

  function rand(a, b) {
    return Math.round(a + Math.random() * (b - a));
  }

  // Nghỉ giữa 2 lần theo loại việc: "id" (Get ID) / "data" (Get Data)
  const rest = kind => sleep(rand(...(kind === "data" ? DATA_DELAY : ID_DELAY)));

  function scrollRowIntoView(i) {
    const tr = tbody.querySelector(`tr[data-row="${i}"]`);
    if (tr && tr.style.display !== "none") tr.scrollIntoView({ block: "nearest" });
  }

  // ---------- Copy ----------
  async function copyRows(makeLine, label) {
    if (!rows.length) {
      showToast("⚠️ Chưa có dữ liệu để copy!");
      return;
    }
    const lines = rows.map(makeLine);
    const result = await ToolShell.copyLines(lines, label);
    if (!result) return;
    showToast(`✨ Đã copy ${label} ${ToolShell.copiedRangeText(result, rows.length)}!`, 3000);
  }

  // Copy Data: từ cột ID tới hết, đúng thứ tự cột sheet (ID, Main Accords, namramat, Collections, 20 cột vote, 4 cột notes,
  // 4 cột ID note, 3 cột ID nước hoa) = 35 cột.
  // Ưu tiên data Get về; ô chưa có hoặc Get về "-" (Fragrantica không có) thì giữ giá trị sheet (dán vào không xóa mất
  // dữ liệu cũ), sheet cũng trống mới ghi "-". Cột ID = ID đã dùng để Get Data. Dòng bỏ qua: giữ sheet
  function dataLine(r) {
    const hasData = r.data && r.data.values;
    const val = k => {
      const v = hasData ? String(r.data.values[k] ?? "").trim() : "";
      if (v && v !== "-") return v;
      return sheetValOf(r, k) || v;
    };
    const id = (hasData && r.data.id) || dataIdOf(r) || r.existing || "";
    return [id, ...DATA_KEYS.map(val)].map(x => String(x).replace(/[\t\r\n]+/g, " ")).join("\t");
  }

  // Xóa kết quả Get ID + Get Data của 1 dòng: về như lúc mới tải Data Sets (chưa tìm / có sẵn ID), giữ dữ liệu sheet
  async function clearRow(i) {
    const r = rows[i];
    if (!r || r._searching || (running && queue.some(q => q.i === i))) return;
    rows[i] = { ...makeRow(r.name, r.existing, r.sex, r.year), sheet: r.sheet };
    await save();
    renderRow(i);
    showToast(`🗑️ Đã xóa kết quả dòng ${i + 1}.`);
  }

  // Menu 3 lựa chọn dưới nút Get ID / Get Data. Đang chạy: bấm nút = Dừng
  function initRunMenu(btn, menu) {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      if (running) {
        stopRequested = true;
        paintRunButtons();
        return;
      }
      const open = menu.hidden;
      document.querySelectorAll(".fi-menu").forEach(m => { m.hidden = true; });
      menu.hidden = !open;
    });
    menu.addEventListener("click", (e) => {
      const it = e.target.closest("[data-job]");
      if (!it) return;
      menu.hidden = true;
      startJobFromMenu(it.dataset.job);
    });
  }

  function bindEvents() {
    initRunMenu(btnGetId, document.getElementById("menuGetId"));
    initRunMenu(btnGetData, document.getElementById("menuGetData"));
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".fi-menu-wrap")) document.querySelectorAll(".fi-menu").forEach(m => { m.hidden = true; });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") document.querySelectorAll(".fi-menu").forEach(m => { m.hidden = true; });
    });
    // Nút từng dòng ở cột Ghi chú: Tìm / Tìm lại, Lấy data, Xóa
    tbody.addEventListener("click", (e) => {
      const btn = e.target.closest(".fi-rerun");
      if (btn) queueRow(Number(btn.dataset.rerun), "id");
      const gd = e.target.closest(".fi-getdata");
      if (gd) queueRow(Number(gd.dataset.getdata), "data");
      const clr = e.target.closest(".fi-clear-row");
      if (clr) clearRow(Number(clr.dataset.clearRow));
    });
    document.getElementById("btnCopyIdHead").addEventListener("click", () => copyRows(outputId, "cột ID"));
    // Tải lại dữ liệu Data Sets (giữ kết quả Get ID / Get Data)
    document.getElementById("btnReload").addEventListener("click", () => {
      if (running) {
        showToast("⚠️ Đang chạy, bấm Dừng trước.");
        return;
      }
      loadFromDataSets(true);
    });
    document.getElementById("btnCopyId").addEventListener("click", () => copyRows(outputId, "cột ID"));
    document.getElementById("btnCopyData").addEventListener("click", () => copyRows(dataLine, "Data (từ cột ID)"));
    // Xóa toàn bộ kết quả (bấm 2 lần): dựng lại bảng từ Data Sets
    btnClearAll.addEventListener("click", async () => {
      if (running) {
        showToast("⚠️ Đang chạy, bấm Dừng trước.");
        return;
      }
      if (!ToolShell.confirmByDoubleClick(btnClearAll, "Bấm lần nữa để xóa toàn bộ kết quả Get ID + Get Data!")) return;
      rows = [];
      await loadFromDataSets(false);
      showToast("🗑️ Đã xóa toàn bộ kết quả!");
    });
    filterSelect.addEventListener("change", () => StorageHelper.set(FILTER_KEY, filterSelect.value));
    sortSelect.addEventListener("change", () => {
      StorageHelper.set(SORT_KEY, sortSelect.value);
      render();
    });

    // Chọn kết quả khác: đổi ID, ghi "Đã chọn tay" (xanh). Chọn "Không chọn" -> để trống ID (đỏ)
    tbody.addEventListener("change", async (e) => {
      const sel = e.target.closest(".fi-pick");
      if (!sel) return;
      const i = Number(sel.dataset.row);
      const r = rows[i];
      if (!r) return;
      r.chosenId = sel.value;
      r.state = sel.value ? "manual" : "none";
      r.note = sel.value ? "Đã chọn tay" : "Đã bỏ chọn, để trống ID";
      await save();
      renderRow(i);
    });
    // Gõ ID tay rồi Enter (chỉ nhận số; dán cả link trang nước hoa cũng lấy được ID)
    tbody.addEventListener("keydown", async (e) => {
      const inp = e.target.closest(".fi-manual");
      if (!inp || e.key !== "Enter") return;
      e.preventDefault();
      const raw = inp.value.trim();
      const id = M.idFromHref(raw) || (/^\d+$/.test(raw) ? raw : "");
      if (!id) {
        showToast("⚠️ ID phải là số (hoặc dán link trang nước hoa Fragrantica).");
        return;
      }
      const i = Number(inp.dataset.row);
      const r = rows[i];
      if (!r) return;
      r.chosenId = id;
      r.state = "manual";
      r.note = "Nhập ID tay";
      await save();
      renderRow(i);
      showToast(`✏️ Dòng ${i + 1}: ID ${id}`);
    });
  }
})();
