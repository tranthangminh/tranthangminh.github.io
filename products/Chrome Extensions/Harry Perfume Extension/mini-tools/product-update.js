/**
 * PRODUCT-UPDATE.JS - Cửa sổ "Cập nhật thông tin Sản phẩm" (mọi tài khoản quản trị)
 * - Dữ liệu gốc: tag / SKU / ALT của tab Nước Hoa (tab Master Data)
 * - Dữ liệu nhập: bảng sản phẩm 33 cột (nút Dán hoặc Ctrl + V, kèm dòng tiêu đề), thay toàn bộ dữ liệu cũ, lưu trên máy
 * - Bảng chỉ xem: # + các cột chọn bằng nút "Cột" (Hình + 33 cột; mặc định Hình · Tên sản phẩm · Giá trị thuộc tính 1 ·
 *   Tags · Mã (SKU) · Mã vạch · Chú thích ảnh). Ô đổi: 2 hàng (trên giá trị mới chữ xanh, dưới giá trị cũ; cũ trống thì
 *   để trống). Ô không đổi: 1 hàng. Giá trị thuộc tính 1 tự bỏ đuôi "số số ml" (ô đổi 2 hàng)
 * - Copy: đủ 33 cột kèm dòng tiêu đề, 4 cột đã cập nhật (dán vào file Excel)
 * Đọc + đối chiếu: product-update-parser.js
 */
(function () {
  const { showToast } = ToolShell;
  const P = ProductUpdateParser;
  const STORAGE_KEYS = {
    input: "productUpdateInput",
    largeImage: "productUpdateShowLargeImage",
    columns: "productUpdateColumns"
  };
  const FIELD_LABELS = { tag: "tag", sku: "SKU", alt: "ALT" };
  // Bộ lọc dòng (1 dòng có thể thuộc nhiều nhóm): Tất Cả · Có Thay Đổi (có ô chữ xanh) · Đã Đúng (khớp, không đổi gì,
  // không vàng / đỏ) · Cần Xem Xét (có ô vàng - Nước Hoa chưa có) · Cần Sửa (tên không có trong Nước Hoa / không đọc được thuộc tính)
  const FILTERS = [
    { key: "all", label: "Tất Cả" },
    { key: "changed", label: "Có Thay Đổi" },
    { key: "ok", label: "Đã Đúng" },
    { key: "review", label: "Cần Xem Xét" },
    { key: "fix", label: "Cần Sửa" }
  ];
  const OPTION1_COL = P.OPTION1_COL;

  const dbStatusBadge = document.getElementById("dbStatusBadge");
  const dbCountText = document.getElementById("dbCountText");
  const puSummary = document.getElementById("puSummary");
  const btnPaste = document.getElementById("btnPaste");
  const btnCopy = document.getElementById("btnCopy");
  const btnClearAll = document.getElementById("btnClearAll");
  const rowsTableBody = document.getElementById("rowsTableBody");
  const filterSelect = document.getElementById("filterSelect");
  const spreadsheetContainer = document.getElementById("spreadsheetContainer");

  let products = [];
  let productIndex = new Map();
  let inputText = "";
  let table = P.parseTable("");
  let built = [];

  document.addEventListener("DOMContentLoaded", init);

  async function init() {
    ToolShell.initThemeToggle(document.getElementById("btnToggleTheme"), document.getElementById("themeIcon"));
    ToolShell.initImagePreview(spreadsheetContainer, document.getElementById("btnTogglePreview"), STORAGE_KEYS.largeImage);
    bindEvents();
    let pickerReady = false;
    await ToolShell.initColumnPicker(document.getElementById("btnColumns"),
      { storageKey: STORAGE_KEYS.columns, columns: PICKER_COLUMNS, defaults: DEFAULT_COLUMNS },
      picker => {
        visibleColumns = PICKER_COLUMNS.filter(c => picker.isVisible(c.key)).map(c => c.key);
        if (pickerReady) render();
      });
    pickerReady = true;

    // Vẽ ngay dữ liệu đã lưu (chưa đối chiếu), không chờ tải tab Nước Hoa; tải xong thì vẽ lại
    inputText = await StorageHelper.get(STORAGE_KEYS.input, "");
    table = P.parseTable(inputText);
    render();
    try {
      products = await ToolShell.loadProducts();
    } catch (e) {
      showToast("⚠️ Không tải được tab Nước Hoa. Kiểm tra kết nối rồi mở lại cửa sổ.", 4000);
    }
    productIndex = P.indexProducts(products);
    updateDbStatus();
    render();
  }

  function countText(n) {
    return n.toLocaleString("vi-VN");
  }

  function updateDbStatus() {
    const ready = P.hasSourceFields(products);
    const text = ready
      ? `${countText(products.length)} sản phẩm Nước Hoa`
      : `${countText(products.length)} sản phẩm · Nước Hoa chưa có tag / SKU / ALT`;
    ToolShell.setDbStatus(dbStatusBadge, dbCountText, ready, text);
    dbStatusBadge.title = ready
      ? "tag / SKU / ALT lấy từ tab Nước Hoa (tab Master Data)"
      : "Thêm cột tag / SKU / ALT vào tab Master Data, deploy lại google-data-sets.js rồi bấm Làm mới dữ liệu ở bảng tiện ích";
  }

  // ---------- Cột hiển thị (nút "Cột", ToolShell.initColumnPicker) ----------
  // Hình + 33 cột của file; # luôn hiện, Tên sản phẩm bắt buộc. Tên sản phẩm, Tags và Chú thích ảnh không đặt width (chia đều phần còn lại)
  const THUMB = "Hình";
  const DEFAULT_COLUMNS = [THUMB, "Tên sản phẩm", "Giá trị thuộc tính 1(Option1 Value)", "Tags", "Mã (SKU)", "Mã vạch(Barcode)", "Chú thích ảnh"];
  const FLEX_COLUMNS = ["Tên sản phẩm", "Tags", "Chú thích ảnh"];
  const FLEX_MIN_WIDTH = 200; // bề ngang tối thiểu mỗi cột co giãn khi bảng nhiều cột (bảng cuộn ngang)
  const DEFAULT_COL_WIDTH = 110;
  const COL_WIDTHS = {
    [THUMB]: 52,
    "Đường dẫn / Alias": 160,
    "Nội dung": 220,
    "Giá trị thuộc tính 1(Option1 Value)": 120,
    "Mã (SKU)": 120,
    "Mã vạch(Barcode)": 120,
    "Ảnh đại diện": 180,
    "Thẻ tiêu đề(SEO Title)": 180,
    "Thẻ mô tả(SEO Description)": 220,
    "Ảnh phiên bản": 180,
    "Mô tả ngắn": 200,
    "Cho phép tiếp tục mua khi hết hàng(continue/deny)": 130
  };
  // Thứ tự cột trên bảng / trong menu: các cột mặc định trước (giữ bố cục cũ), rồi các cột còn lại theo thứ tự file
  const PICKER_COLUMNS = [...DEFAULT_COLUMNS, ...P.COLUMNS.filter(n => !DEFAULT_COLUMNS.includes(n))]
    .map(name => ({ key: name, label: shortLabel(name), locked: name === P.COLUMNS[P.NAME_COL] }));
  const UPDATE_INDEX = new Map(P.UPDATES.map((u, k) => [u.col, k])); // vị trí cột -> vị trí trong b.cells
  let visibleColumns = DEFAULT_COLUMNS.slice(); // tên cột đang hiện, theo thứ tự PICKER_COLUMNS

  // Tên cột ngắn trên bảng: bỏ phần tiếng Anh dính liền trong ngoặc ở cuối ("Mã vạch(Barcode)" -> "Mã vạch"); "Mã (SKU)" giữ nguyên
  function shortLabel(name) {
    return name.replace(/(\S)\([^)]*\)$/, "$1");
  }

  function renderHead() {
    const head = document.getElementById("tableHeadRow");
    head.innerHTML = `<th class="th-num">#</th>` + visibleColumns.map(name => {
      const width = FLEX_COLUMNS.includes(name) ? "" : ` style="width:${COL_WIDTHS[name] || DEFAULT_COL_WIDTH}px"`;
      return `<th class="pu-th"${width} title="${escAttr(name)}">${escHtml(shortLabel(name))}</th>`;
    }).join("");
    const fixed = visibleColumns.filter(n => !FLEX_COLUMNS.includes(n)).reduce((sum, n) => sum + (COL_WIDTHS[n] || DEFAULT_COL_WIDTH), 38);
    const flexCount = visibleColumns.filter(n => FLEX_COLUMNS.includes(n)).length;
    head.closest("table").style.minWidth = (fixed + flexCount * FLEX_MIN_WIDTH) + "px";
  }

  // ---------- Render ----------
  function render() {
    built = P.buildRows(table.rows, productIndex);
    renderHead();
    const span = visibleColumns.length + 1;
    if (built.length === 0) {
      rowsTableBody.innerHTML = `<tr><td class="pu-empty" colspan="${span}">Bấm <b>Dán</b> hoặc <b>Ctrl + V</b> để dán bảng sản phẩm (copy kèm dòng tiêu đề có cột Tên sản phẩm)</td></tr>`;
    } else {
      rowsTableBody.innerHTML = built.map(rowHtml).join("") +
        `<tr id="filterEmptyRow" style="display:none"><td class="pu-empty" colspan="${span}">Không có dòng nào khớp bộ lọc</td></tr>`;
    }
    renderSummary();
    renderFilterOptions();
    applyFilter();
  }

  // Dòng có ô đổi (4 cột cập nhật hoặc Giá trị thuộc tính 1 được tự sửa)
  function hasChange(b) {
    return b.option.state === "changed" || b.cells.some(c => c.state === "changed");
  }

  // Nhóm lọc của 1 dòng (FILTERS)
  function rowGroups(b) {
    const states = b.cells.map(c => c.state);
    const groups = [];
    if (hasChange(b)) groups.push("changed");
    if (states.includes("nosource")) groups.push("review");
    if (b.status === "missing" || states.includes("badoption")) groups.push("fix");
    if (b.status === "matched" && !groups.length) groups.push("ok");
    return groups;
  }

  // Mục lọc kèm số dòng; giữ mục đang chọn
  function renderFilterOptions() {
    const current = filterSelect.value || "all";
    const counts = { all: built.length };
    FILTERS.slice(1).forEach(f => { counts[f.key] = built.filter(b => rowGroups(b).includes(f.key)).length; });
    filterSelect.innerHTML = FILTERS.map(f => `<option value="${f.key}">${f.label} (${countText(counts[f.key])})</option>`).join("");
    filterSelect.value = current;
  }

  function applyFilter() {
    const key = filterSelect.value || "all";
    let shown = 0;
    rowsTableBody.querySelectorAll("tr.excel-row").forEach(tr => {
      const visible = key === "all" || tr.dataset.groups.split(" ").includes(key);
      tr.style.display = visible ? "" : "none";
      if (visible) shown++;
    });
    const emptyRow = document.getElementById("filterEmptyRow");
    if (emptyRow) emptyRow.style.display = built.length && !shown ? "" : "none";
  }

  function renderSummary() {
    if (built.length === 0) {
      puSummary.innerHTML = "";
      return;
    }
    const changedRows = built.filter(hasChange).length;
    const missing = built.filter(b => b.status === "missing").length;
    const badOption = built.filter(b => b.cells.some(c => c.state === "badoption")).length;
    const parts = [`${countText(built.length)} dòng`, `<span class="pu-sum-changed">${countText(changedRows)} dòng đổi</span>`];
    if (missing) parts.push(`<span class="pu-sum-missing">${countText(missing)} tên không có trong Nước Hoa</span>`);
    if (badOption) parts.push(`<span class="pu-sum-missing">${countText(badOption)} dòng không đọc được thuộc tính</span>`);
    if (table.missing.length) parts.push(`<span class="pu-sum-missing" title="${escAttr(table.missing.join(", "))}">Thiếu ${table.missing.length} cột</span>`);
    puSummary.innerHTML = parts.join(" · ");
  }

  function rowHtml(b, i) {
    const img = b.product ? cleanString(b.product.img) : "";
    const cells = visibleColumns.map(name => columnCellHtml(b, name, img)).join("");
    return `<tr class="excel-row${b.status === "missing" ? " row-alert" : ""}" data-img="${escAttr(img)}" data-groups="${rowGroups(b).join(" ")}">` +
      `<td class="td-num">${i + 1}</td>${cells}</tr>`;
  }

  // Ô của 1 cột: Hình, Tên sản phẩm, Giá trị thuộc tính 1 (tự sửa), 4 cột cập nhật, còn lại giá trị gốc 1 dòng ("..." nếu dài)
  function columnCellHtml(b, name, img) {
    if (name === THUMB) return `<td class="td-thumb">${ToolShell.thumbHtml(img)}</td>`;
    const col = P.COLUMNS.indexOf(name);
    if (col === P.NAME_COL) {
      const value = b.out[col];
      const nameCls = b.status === "missing" ? " is-missing" : b.status === "skip" ? " is-skip" : "";
      const nameTitle = b.status === "missing" ? "Không có trong tab Nước Hoa (tên phải trùng 100%)" : value;
      return `<td class="td-text pu-name${nameCls}" title="${escAttr(nameTitle)}">${escHtml(value)}</td>`;
    }
    if (col === OPTION1_COL) {
      return b.option.state === "changed" ? changedCellHtml(b.option.value, b.option.old, "Tự bỏ đuôi \"số số ml\"") : plainCellHtml(b.option.value);
    }
    if (UPDATE_INDEX.has(col)) {
      const k = UPDATE_INDEX.get(col);
      return cellHtml(b.cells[k], P.UPDATES[k].field, b.out[OPTION1_COL]);
    }
    return plainCellHtml(b.out[col]);
  }

  function plainCellHtml(value) {
    return `<td class="td-text pu-plain"${value ? ` title="${escAttr(value)}"` : ""}>${escHtml(value)}</td>`;
  }

  // Ô đổi 2 hàng: trên giá trị mới chữ xanh, dưới giá trị cũ (cũ trống thì để trống)
  function changedCellHtml(value, old, note) {
    return `<td class="td-text pu-cell is-changed" title="${escAttr(`${note ? note + "\n" : ""}Mới: ${value}\nCũ: ${old || "(trống)"}`)}">` +
      `<div class="pu-new">${escHtml(value)}</div><div class="pu-old">${escHtml(old)}</div></td>`;
  }
  // Ô đổi: 2 hàng (mới chữ xanh / cũ). Ô Nước Hoa trống: giữ cũ, chữ vàng. Không đọc được thuộc tính: giữ cũ, chữ đỏ.
  // Còn lại 1 hàng chữ thường (Tags đã có đủ / Set: chú thích khi rê chuột)
  function cellHtml(c, field, option) {
    if (c.state === "badoption") {
      return `<td class="td-text pu-cell is-badoption" title="${escAttr(`Không đọc được thuộc tính: ${option || "(trống)"} - giữ SKU cũ`)}">${escHtml(c.value)}</td>`;
    }
    if (c.state === "covered" || c.state === "set") {
      const note = c.state === "covered" ? `Tags cũ đã có đủ: ${c.src}` : "Set: giữ SKU cũ";
      return `<td class="td-text pu-cell" title="${escAttr(note)}">${escHtml(c.value)}</td>`;
    }
    if (c.state === "changed") return changedCellHtml(c.value, c.old, "");
    if (c.state === "nosource") {
      return `<td class="td-text pu-cell is-nosource" title="${escAttr(`Tab Nước Hoa chưa có ${FIELD_LABELS[field]} - giữ giá trị cũ`)}">${escHtml(c.value)}</td>`;
    }
    return `<td class="td-text pu-cell"${c.value ? ` title="${escAttr(c.value)}"` : ""}>${escHtml(c.value)}</td>`;
  }

  // ---------- Dán / Copy / Xóa ----------
  async function pasteText(text) {
    const parsed = P.parseTable(text);
    if (parsed.error === "empty") {
      showToast("⚠️ Clipboard đang trống!");
      return;
    }
    if (parsed.error === "no-header") {
      showToast("⚠️ Không thấy cột \"Tên sản phẩm\". Copy kèm dòng tiêu đề rồi dán lại!", 4000);
      return;
    }
    inputText = String(text);
    table = parsed;
    render();
    if (!(await StorageHelper.set(STORAGE_KEYS.input, inputText))) {
      showToast("⚠️ Không lưu được dữ liệu vừa dán - đóng cửa sổ sẽ mất. Tải lại tiện ích rồi thử lại!", 5000);
      return;
    }
    const missing = parsed.missing.length ? ` (thiếu ${parsed.missing.length} cột)` : "";
    showToast(`📋 Đã dán ${countText(parsed.rows.length)} dòng${missing}!`, 3000);
  }

  function bindEvents() {
    filterSelect.addEventListener("change", applyFilter);

    btnPaste.addEventListener("click", async () => {
      let text = "";
      try {
        text = await navigator.clipboard.readText();
      } catch (e) {
        showToast("⚠️ Không đọc được clipboard, hãy bấm Ctrl + V trong cửa sổ này!");
        return;
      }
      pasteText(text);
    });

    // Ctrl + V ở bất kỳ đâu trong cửa sổ (trừ ô nhập liệu) = Dán
    document.addEventListener("paste", (e) => {
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      e.preventDefault();
      pasteText(e.clipboardData ? e.clipboardData.getData("text") : "");
    });

    btnCopy.addEventListener("click", async () => {
      if (built.length === 0) {
        showToast("⚠️ Chưa có dữ liệu để copy!");
        return;
      }
      // Chọn dòng qua popup (số dòng = cột #, không theo bộ lọc); luôn kèm dòng tiêu đề
      const range = await ToolShell.pickCopyRange(built.length, "bảng sản phẩm (33 cột, kèm tiêu đề)");
      if (!range) return;
      const part = built.slice(range.from - 1, range.to);
      await ToolShell.copyText(P.toTsv(part));
      const copied = { ...range, count: part.length };
      showToast(`📋 Đã copy ${ToolShell.copiedRangeText(copied, built.length)} (33 cột, kèm tiêu đề) - dán vào file Excel`, 3000);
    });

    btnClearAll.addEventListener("click", () => {
      if (!ToolShell.confirmByDoubleClick(btnClearAll, "Bấm lần nữa để xóa")) return;
      inputText = "";
      table = P.parseTable("");
      StorageHelper.set(STORAGE_KEYS.input, "");
      render();
      showToast("🗑️ Đã xóa trắng.");
    });
  }
})();
