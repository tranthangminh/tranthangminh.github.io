/**
 * NOTES-TAB.JS - Tab "Note Hương" của panel: danh sách note (trang preview 1 note ở notes/notes-preview.js)
 * - Dữ liệu: tab Metadata của file Data Sets, qua Apps Script google-data-sets.js PHẦN 2
 *   (`PRODUCTS_API_URL?sheet=notes`). Tên trường = đúng tên tiêu đề cột: note_id, note_categories, note_name_EN,
 *   note_name_EN_other, note_name_VN, note_img, note_count, note_perfume_id, note_perfume_id_available,
 *   note_perfume_id_available_where (vị trí note trong từng chai: 1 top, 2 middle, 3 base, 4 main)
 * - Tải cùng lúc với tab Nước Hoa (panel.js fetchSheetData gọi NotesTab.fetch: mở panel, Làm mới, 10 phút / lần).
 *   Lưu bản trong máy (cachedNotes) để mở panel là hiện ngay; tải lỗi thì giữ bản cũ
 * - 1 dòng = 1 note (thẻ .search-item như tab Nước Hoa), 3 cột tên: Tiếng Việt / Tiếng Anh / Tên khác. Ô tìm tìm trong
 *   cả 3 cột (không dấu), mỗi note 1 dòng. Bấm dòng -> trang preview note (NotesPreview.open)
 * - Sắp xếp: Phổ biến (note_count cao nhất lên đầu, hiện số, ẩn note count trống / 0 trừ lúc tìm) hoặc A-Z (tên Việt,
 *   chưa có thì tên Anh). Lọc theo nhóm (note_categories). Nhớ lựa chọn (notesTabSort, notesTabCategory)
 * - Hiện 200 dòng đầu, nút "Xem thêm" để panel không chậm (gần 2.000 note)
 */
(function () {
  const CACHE_KEY = "cachedNotes";
  const SORT_KEY = "notesTabSort";
  const CATEGORY_KEY = "notesTabCategory";
  const PAGE_SIZE = 200;
  const COLLATOR = new Intl.Collator("vi", { sensitivity: "base", numeric: true });

  let notes = [];          // đã chuẩn hóa, có thêm _search / _sortName / _count / _img / _imgs / _available / _where
  let loading = false;
  let fetched = false;     // đã tải xong từ sheet thì không lấy cache đè lên
  let loadError = "";
  let shownLimit = PAGE_SIZE;
  let shownList = [];      // các note đang vẽ (theo thứ tự dòng) để bấm dòng mở preview
  let els = null;

  const str = v => (v === undefined || v === null ? "" : String(v).replace(/\s+/g, " ").trim());
  const fold = s => (typeof removeAccents === "function" ? removeAccents(s) : String(s || "").toLowerCase());
  // Ghép note_perfume_id_available với note_perfume_id_available_where theo thứ tự (tách bằng dấu phẩy):
  // "18767, 102879" + "2-4, 1-4" -> ids ["18767", "102879"], where { "18767": [2, 4], "102879": [1, 4] }
  // Vị trí: 1 top, 2 middle, 3 base, 4 main. Ghép cặp trước rồi mới bỏ ID trùng (giữ lần đầu). Lệch số mục / mục lạ
  // -> chai vẫn có, chỉ không có vị trí
  function pairAvailable(idsRaw, whereRaw) {
    const idParts = str(idsRaw).split(/[,;\n]/);
    const whereParts = str(whereRaw).split(/[,;\n]/);
    const ids = [];
    const where = {};
    idParts.forEach((part, i) => {
      const id = part.replace(/[^\d]/g, "");
      if (!id || id === "0" || where[id]) return;
      ids.push(id);
      const codes = String(whereParts[i] || "").split(/[^\d]+/).map(Number).filter(c => c >= 1 && c <= 4);
      where[id] = Array.from(new Set(codes)).sort();
    });
    return { ids, where };
  }

  // Ảnh (tối đa 3): link đầy đủ -> link đó; "t, t2, t3" -> https://fimgs.net/mdimg/sastojci/<t>.<ID>.jpg từng ảnh;
  // trống -> m.<ID>.jpg. Ảnh đầu dùng cho dòng danh sách, cả 3 ảnh cho trang preview
  function noteImgUrls(id, img) {
    const v = str(img);
    if (/^https?:\/\//i.test(v)) return [v];
    const names = Array.from(new Set(v.toLowerCase().split(/[,\s]+/).filter(x => /^(t\d*|m|splash)$/.test(x)))).slice(0, 3);
    return (names.length ? names : ["m"]).map(nm => `https://fimgs.net/mdimg/sastojci/${nm}.${id}.jpg`);
  }

  function prepare(list) {
    return (Array.isArray(list) ? list : []).map(n => {
      const note = {};
      ["note_id", "note_categories", "note_name_EN", "note_name_EN_other", "note_name_VN", "note_img",
        "note_count", "note_perfume_id", "note_perfume_id_available", "note_perfume_id_available_where"]
        .forEach(k => { note[k] = str(n && n[k]); });
      note._count = Number(note.note_count.replace(/[^\d]/g, "")) || 0;
      note._imgs = noteImgUrls(note.note_id, note.note_img);
      note._img = note._imgs[0];
      const pairs = pairAvailable(note.note_perfume_id_available, note.note_perfume_id_available_where);
      note._available = pairs.ids;
      note._where = pairs.where;
      note._search = fold(`${note.note_name_VN} | ${note.note_name_EN} | ${note.note_name_EN_other}`);
      note._sortName = note.note_name_VN || note.note_name_EN;
      return note;
    }).filter(n => /^\d+$/.test(n.note_id) && n.note_id !== "0" && (n.note_name_VN || n.note_name_EN));
  }

  // ---------- Tải dữ liệu ----------
  async function loadCache() {
    try {
      const cached = await StorageHelper.get(CACHE_KEY, null);
      if (Array.isArray(cached) && !fetched) notes = prepare(cached);
    } catch (e) { /* chưa có cache */ }
  }

  async function fetchNotes() {
    if (loading || typeof PRODUCTS_API_URL === "undefined") return;
    loading = true;
    loadError = "";
    render();
    try {
      const res = await fetch(`${PRODUCTS_API_URL}?sheet=notes&t=${Date.now()}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data && data.error) throw new Error(data.error);
      if (!Array.isArray(data)) throw new Error("Dữ liệu không hợp lệ");
      // Apps Script cũ: bỏ qua ?sheet=notes (trả về danh sách Nước Hoa) hoặc tên trường kiểu cũ (name_en...)
      if (data.length && !("note_id" in data[0])) {
        throw new Error("Apps Script chưa có phần Metadata mới - dán google-data-sets.js mới rồi deploy lại");
      }
      notes = prepare(data);
      fetched = true;
      await StorageHelper.set(CACHE_KEY, data);
    } catch (e) {
      loadError = e && e.message ? e.message : String(e);
    } finally {
      loading = false;
      fillCategories();
      render();
      if (window.NotesPreview) window.NotesPreview.refresh();
    }
  }

  // ---------- Lọc / sắp xếp ----------
  function currentList() {
    const sort = els.sort.value;
    const cat = els.category.value;
    const q = fold(str(els.search.value));
    let list = notes;
    // Phổ biến: ẩn note count trống / 0, trừ khi đang tìm (tìm thì vẫn ra note đó, nằm cuối)
    if (sort === "popular" && !q) list = list.filter(n => n._count > 0);
    if (cat) list = list.filter(n => n.note_categories === cat);
    if (q) list = list.filter(n => n._search.includes(q));
    list = list.slice();
    if (sort === "popular") list.sort((a, b) => (b._count - a._count) || COLLATOR.compare(a._sortName, b._sortName));
    else list.sort((a, b) => COLLATOR.compare(a._sortName, b._sortName) || (Number(a.note_id) - Number(b.note_id)));
    return list;
  }

  function fillCategories() {
    if (!els) return;
    const cur = els.category.value || els.category.dataset.saved || "";
    const counts = new Map();
    notes.forEach(n => { if (n.note_categories) counts.set(n.note_categories, (counts.get(n.note_categories) || 0) + 1); });
    const cats = Array.from(counts.keys()).sort(COLLATOR.compare);
    els.category.innerHTML = `<option value="">Mọi nhóm</option>` +
      cats.map(c => `<option value="${escAttr(c)}" data-label="${escAttr(c)}">${escHtml(c)} (${counts.get(c).toLocaleString("vi-VN")})</option>`).join("");
    els.category.value = cats.includes(cur) ? cur : "";
    updateSelectLabels();
  }

  // Nhãn của 2 ô chọn (sắp xếp / nhóm): chữ của lựa chọn đang chọn (nhóm thì bỏ số đếm cho đỡ chật, danh sách thả xuống
  // vẫn có số), tối đa 2 dòng. Vừa 1 dòng thì chữ 12px, không vừa thì chữ nhỏ xuống 2 dòng; dài quá 2 dòng thì "..."
  // (rê chuột xem đủ). Đo bằng canvas nên đo được cả lúc tab đang ẩn
  let measureCtx = null;
  function updateSelectLabels() {
    if (!els) return;
    [els.sort, els.category].forEach(sel => {
      const box = sel.closest(".nh-select-box");
      const label = box && box.querySelector(".nh-select-label");
      if (!label) return;
      const opt = sel.options[sel.selectedIndex];
      const text = opt ? (opt.dataset.label || opt.textContent) : "";
      label.textContent = text;
      box.title = opt ? opt.textContent : "";
      if (!measureCtx) measureCtx = document.createElement("canvas").getContext("2d");
      const cs = getComputedStyle(label);
      measureCtx.font = `${cs.fontWeight} 12px ${cs.fontFamily}`;
      const boxCs = getComputedStyle(box);
      const avail = (box.offsetWidth || parseFloat(boxCs.width) || 0) - parseFloat(boxCs.paddingLeft) - parseFloat(boxCs.paddingRight) - 2;
      label.classList.toggle("nh-two-line", measureCtx.measureText(text).width > avail);
    });
  }

  // ---------- Vẽ ----------
  function rowHtml(n, i, popular) {
    const cell = (v, cls) => `<div class="nh-cell ${cls}" title="${escAttr(v || "-")}">${v ? escHtml(v) : '<span class="nh-dash">-</span>'}</div>`;
    const tip = `ID ${n.note_id}${n.note_categories ? ` · ${n.note_categories}` : ""} · bấm để xem nước hoa có note này`;
    return `<div class="search-item nh-row" data-i="${i}" title="${escAttr(tip)}">` +
      `<div class="nh-thumb"><img src="${escAttr(n._img)}" class="item-thumb" alt="" loading="lazy"></div>` +
      cell(n.note_name_VN, "nh-vn") + cell(n.note_name_EN, "nh-en") + cell(n.note_name_EN_other, "nh-other") +
      (popular ? `<div class="nh-count" title="note_count">${n._count.toLocaleString("vi-VN")}</div>` : "") +
      `</div>`;
  }

  function render() {
    if (!els) return;
    const popular = els.sort.value === "popular";
    els.pane.classList.toggle("nh-popular", popular);
    if (!notes.length) {
      shownList = [];
      els.count.textContent = "";
      els.more.style.display = "none";
      els.list.innerHTML = `<div class="nh-empty">${loading ? "Đang tải danh sách note..." :
        loadError ? `⚠️ Chưa tải được note hương: ${escHtml(loadError)}` : "Chưa có note hương (tab Metadata trống)."}</div>`;
      return;
    }
    const list = currentList();
    shownList = list.slice(0, shownLimit);
    els.count.innerHTML = `<span class="nh-count-cur">${list.length.toLocaleString("vi-VN")}</span> / ${notes.length.toLocaleString("vi-VN")} note` +
      (loadError ? ` <span class="nh-warn" title="${escAttr(loadError)}">· ⚠️ dùng dữ liệu cũ</span>` : "");
    els.list.innerHTML = shownList.length ? shownList.map((n, i) => rowHtml(n, i, popular)).join("") :
      `<div class="nh-empty">Không có note nào khớp.</div>`;
    const left = list.length - shownList.length;
    els.more.style.display = left > 0 ? "" : "none";
    els.more.textContent = `Xem thêm ${Math.min(PAGE_SIZE, left).toLocaleString("vi-VN")} (còn ${left.toLocaleString("vi-VN")})`;
  }

  // Đổi bộ lọc / tìm: về 200 dòng đầu, cuộn lên trên. Đang xem preview note thì đóng preview, ra danh sách đã lọc
  // (giống tab Nước Hoa: gõ tìm lúc đang xem chi tiết thì về danh sách kết quả)
  function refresh() {
    if (window.NotesPreview && window.NotesPreview.isOpen()) window.NotesPreview.close();
    shownLimit = PAGE_SIZE;
    render();
    if (els) els.scroll.scrollTop = 0;
  }

  async function init() {
    const $ = id => document.getElementById(id);
    if (!$("paneNotes")) return;
    els = {
      pane: $("paneNotes"), search: $("notesSearchBox"), clear: $("notesSearchClear"), sort: $("notesSort"),
      category: $("notesCategory"), count: $("notesCount"), list: $("notesList"), more: $("btnNotesMore"),
      scroll: $("paneNotes").querySelector(".nh-scroll")
    };
    try {
      const s = await StorageHelper.get(SORT_KEY, "popular");
      els.sort.value = s === "az" ? "az" : "popular";
      els.category.dataset.saved = await StorageHelper.get(CATEGORY_KEY, "");
    } catch (e) { /* dùng mặc định */ }
    await loadCache();
    fillCategories();
    render();

    const onSearch = debounce(refresh, 150);
    els.search.addEventListener("input", () => {
      els.clear.style.display = els.search.value ? "flex" : "none";
      onSearch();
    });
    els.clear.addEventListener("click", () => {
      els.search.value = "";
      els.clear.style.display = "none";
      refresh();
      els.search.focus();
    });
    els.sort.addEventListener("change", () => { StorageHelper.set(SORT_KEY, els.sort.value); updateSelectLabels(); refresh(); });
    els.category.addEventListener("change", () => {
      updateSelectLabels();
      els.category.dataset.saved = els.category.value;
      StorageHelper.set(CATEGORY_KEY, els.category.value);
      refresh();
    });
    els.more.addEventListener("click", () => { shownLimit += PAGE_SIZE; render(); });
    els.list.addEventListener("click", (e) => {
      const row = e.target.closest(".nh-row");
      const note = row && shownList[Number(row.dataset.i)];
      if (note && window.NotesPreview) window.NotesPreview.open(note);
    });
    // Ảnh lỗi (Fragrantica không có ảnh) -> ẩn ảnh, giữ ô trống
    els.list.addEventListener("error", (e) => {
      if (e.target.tagName === "IMG") e.target.classList.add("nh-img-missing");
    }, true);
  }

  window.NotesTab = {
    fetch: fetchNotes,
    // Bấm tab: đang mở preview thì giữ nguyên preview, không thì vẽ lại danh sách
    show: () => {
      if (window.NotesPreview && window.NotesPreview.isOpen()) { window.NotesPreview.refresh(); return; }
      render();
      if (els) els.scroll.scrollTop = 0;
    },
    findNote: id => notes.find(n => n.note_id === String(id)) || null,
    // Tìm note theo tên (tên Việt / Anh / từng tên khác, không dấu, không phân biệt hoa thường); ids = chỉ tìm trong các ID này
    findByName: (name, ids) => {
      const q = fold(str(name));
      if (!q) return null;
      const allow = ids && ids.length ? new Set(ids.map(String)) : null;
      return notes.find(n => (!allow || allow.has(n.note_id)) &&
        [n.note_name_VN, n.note_name_EN, ...n.note_name_EN_other.split(/[,;]/)].some(x => fold(str(x)) === q)) || null;
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
