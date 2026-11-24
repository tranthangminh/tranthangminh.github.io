/**
 * VOLUME-CHECKER.JS - Cửa sổ ".Kiểm tra Tên & Dung Tích" (2 tab, mỗi tab 1 bảng chỉ xem)
 * - Dữ liệu gốc (chung): tên chuẩn (cột name) + dungtich1..10 của tab Nước Hoa
 * - Tab "Data Sets & Nhập": dán danh sách "Thương hiệu - Tên - Dung tích" (Nhập -> Bảng làm giá).
 *   Bảng # · Hình · Tên · DT1..DT10, mỗi ô 2 hàng (trên: gốc, dưới: nhập)
 * - Tab "Data Sets & Sapo Web": dán cột Tên sản phẩm của Sapo Web, gộp tên trùng (mỗi tên 1 dòng).
 *   Bảng # · Hình · Tên (trên: tên chuẩn, dưới: tên Sapo Web) · SL (số lần lặp)
 * - Màu hàng dưới: xanh = tên trùng 100% / dung tích có trong gốc; đỏ = tên chưa có trong tên chuẩn / dung tích gốc chưa có;
 *   vàng = tên gần giống (khác dấu, hoa thường, khoảng trắng); hàng trên hiện tên chuẩn đề xuất, giữ màu thường
 * - Mỗi tab lưu riêng: dữ liệu dán, cột hiển thị (nút "Cột"), bộ lọc. Nhớ tab đang mở.
 *   Dán / Ctrl + V / Xóa trắng chỉ tác động tab đang mở
 * Bóc tách + so tên + xếp cột: volume-checker-parser.js
 */
(function () {
  const { showToast } = ToolShell;
  const P = VolumeCheckerParser;
  const ACTIVE_TAB_KEY = "volumeCheckerActiveTab";
  const FILTERS_KEY = "volumeCheckerFilters";
  const LARGE_IMAGE_KEY = "volumeCheckerShowLargeImage";

  const dbStatusBadge = document.getElementById("dbStatusBadge");
  const dbCountText = document.getElementById("dbCountText");
  const rowSummary = document.getElementById("rowSummary");
  const skipNote = document.getElementById("skipNote");
  const filterSelect = document.getElementById("filterSelect");
  const btnPaste = document.getElementById("btnPaste");
  const btnClearAll = document.getElementById("btnClearAll");
  const spreadsheetContainer = document.getElementById("spreadsheetContainer");
  const NAME_LABEL_NHAP = "Tên Chuẩn (Data Sets) / Tên Nhập (Nhập -> Bảng làm giá)";
  const NAME_LABEL_SAPO = "Tên Chuẩn (Data Sets) / Tên Sapo Web";

  // Cấu hình từng tab. Khóa lưu của tab Nhập giữ tên cũ (volumeChecker*) để dữ liệu đã dán trước đây vẫn còn
  const TABS = {
    nhap: {
      inputKey: "volumeCheckerInput",
      columnsKey: "volumeCheckerColumns",
      defaultFilter: "all",
      table: document.getElementById("tableNhap"),
      tbody: document.getElementById("rowsNhap"),
      columns: [
        { key: "num", label: "#", locked: true },
        { key: "thumb", label: "Hình" },
        { key: "name", label: NAME_LABEL_NHAP, locked: true },
        ...Array.from({ length: P.SLOT_COUNT }, (_, i) => ({ key: `dt${i + 1}`, label: `DT${i + 1}` }))
      ],
      pasteTitle: "Dán danh sách tên sản phẩm (Thương hiệu - Tên - Dung tích), thay toàn bộ dữ liệu cũ của tab này. Cũng có thể bấm Ctrl + V",
      emptyHtml: `<tr><td class="vc-empty" colspan="${3 + P.SLOT_COUNT}">Bấm <b>Dán</b> hoặc <b>Ctrl + V</b> để dán danh sách tên sản phẩm (Thương hiệu - Tên - Dung tích)</td></tr>`
    },
    sapo: {
      inputKey: "volumeCheckerSapoInput",
      columnsKey: "volumeCheckerSapoColumns",
      defaultFilter: "fix",
      table: document.getElementById("tableSapo"),
      tbody: document.getElementById("rowsSapo"),
      columns: [
        { key: "num", label: "#", locked: true },
        { key: "thumb", label: "Hình" },
        { key: "name", label: NAME_LABEL_SAPO, locked: true },
        { key: "count", label: "SL" }
      ],
      pasteTitle: "Dán cột Tên sản phẩm của Sapo Web (mỗi dòng 1 tên, tên trùng tự gộp), thay toàn bộ dữ liệu cũ của tab này. Cũng có thể bấm Ctrl + V",
      emptyHtml: `<tr><td class="vc-empty" colspan="4">Bấm <b>Dán</b> hoặc <b>Ctrl + V</b> để dán cột Tên sản phẩm của Sapo Web (mỗi dòng 1 tên)</td></tr>`
    }
  };

  let master = P.prepareMaster([]);
  let masterCount = 0;
  let activeTab = "nhap";
  const inputs = { nhap: "", sapo: "" };
  const filters = { nhap: TABS.nhap.defaultFilter, sapo: TABS.sapo.defaultFilter };
  const built = {
    nhap: { rows: [], skipped: { chiet: 0, goc: 0 } },
    sapo: { rows: [], lineCount: 0, gocCount: 0 }
  };
  let picker = null;
  // Lọc 1 dòng theo giá trị đang chọn của filterSelect (ToolShell.initRowFilter, mỗi bảng 1 hàm)
  const applyFilter = {
    nhap: ToolShell.initRowFilter(filterSelect, TABS.nhap.tbody),
    sapo: ToolShell.initRowFilter(filterSelect, TABS.sapo.tbody)
  };

  document.addEventListener("DOMContentLoaded", init);

  async function init() {
    const savedTab = await StorageHelper.get(ACTIVE_TAB_KEY, activeTab);
    if (TABS[savedTab]) activeTab = savedTab;
    const savedFilters = await StorageHelper.get(FILTERS_KEY, {});
    Object.keys(TABS).forEach(key => {
      const v = savedFilters && savedFilters[key];
      if (["all", "ok", "review", "fix"].includes(v)) filters[key] = v;
    });
    inputs.nhap = await StorageHelper.get(TABS.nhap.inputKey, "");
    inputs.sapo = await StorageHelper.get(TABS.sapo.inputKey, "");

    // Nút "Cột": nạp sẵn lựa chọn của cả 2 tab để đổi tab là áp ngay
    picker = await ToolShell.initColumnPicker(document.getElementById("btnColumns"), columnConfig(activeTab), applyColumns);
    await picker.preload(Object.values(TABS).map(t => t.columnsKey));
    ToolShell.initThemeToggle(document.getElementById("btnToggleTheme"), document.getElementById("themeIcon"));
    ToolShell.initImagePreview(spreadsheetContainer, document.getElementById("btnTogglePreview"), LARGE_IMAGE_KEY);
    bindEvents();
    showTab(activeTab);

    let products = [];
    try {
      products = await ToolShell.loadProducts();
    } catch (e) {
      showToast("⚠️ Không tải được tab Nước Hoa. Kiểm tra kết nối rồi mở lại cửa sổ.", 4000);
    }
    master = P.prepareMaster(products);
    masterCount = master.exact.size;
    render("nhap");
    render("sapo");
    updateToolbar();
  }

  // ---------- Tab ----------
  function columnConfig(key) {
    return { storageKey: TABS[key].columnsKey, columns: TABS[key].columns, defaults: null };
  }

  function applyColumns(p) {
    const tab = TABS[activeTab];
    ToolShell.applyHiddenColumns(tab.table, tab.columns, (p || picker).isVisible);
  }

  // Hiện bảng + nút tab + bộ lọc + cột của tab key (không vẽ lại bảng)
  function showTab(key) {
    activeTab = key;
    document.querySelectorAll("#vcTabs .vc-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === key));
    Object.keys(TABS).forEach(k => { TABS[k].table.hidden = k !== key; });
    if (picker.setConfig(columnConfig(key))) applyColumns(picker);
    filterSelect.value = filters[key];
    reapplyFilter(key);
    btnPaste.title = TABS[key].pasteTitle;
    spreadsheetContainer.scrollTop = 0;
    updateToolbar();
  }

  function reapplyFilter(key) {
    if (built[key].rows.length) Array.from(TABS[key].tbody.rows).forEach(applyFilter[key]);
  }

  // ---------- Render ----------
  function render(key) {
    const tab = TABS[key];
    if (key === "nhap") {
      built.nhap = P.buildRows(inputs.nhap, master);
      tab.tbody.innerHTML = built.nhap.rows.length ? built.nhap.rows.map(nhapRowHtml).join("") : tab.emptyHtml;
    } else {
      built.sapo = P.buildSapoRows(inputs.sapo, master);
      tab.tbody.innerHTML = built.sapo.rows.length ? built.sapo.rows.map(sapoRowHtml).join("") : tab.emptyHtml;
    }
    if (key === activeTab) filterSelect.value = filters[key];
    reapplyFilter(key);
  }

  // Ô tên 2 hàng dùng chung 2 tab: trên = tên chuẩn khớp được, dưới = tên dán vào (xanh / vàng gần giống / đỏ)
  function nameCellHtml(match, masterName, inputName, extra) {
    const nameTop = match === "none" ? "" : masterName;
    const nameCls = match === "exact" ? "is-same" : (match === "near" ? "" : "is-alert");
    const nameTitle = match === "near" ? "Gần giống tên chuẩn (khác dấu / hoa thường / khoảng trắng): sửa cho trùng 100%" :
      (match === "none" ? "Tên chưa có trong tên chuẩn tab Nước Hoa" : "");
    return `<td class="vc-cell vc-name"><div class="vc-top">${escHtml(nameTop)}</div>` +
      `<div class="cell-result ${nameCls}" title="${escAttr(nameTitle)}">${escHtml(inputName)}</div>${extra || ""}</td>`;
  }

  function nhapRowHtml(row, i) {
    const extra = row.overflow.length
      ? `<div class="cell-result is-alert vc-extra" title="Hết cột trống: dung tích chưa có trong gốc">${row.overflow.map(o => `+${escHtml(o.value)}ml${o.refill ? " (Refill)" : ""}`).join(" ")}</div>`
      : "";
    const volCells = row.top.map((top, slot) => {
      const b = row.bottom[slot];
      const cls = b ? (b.inMaster ? "is-same" : "is-alert") : "";
      const title = b && !b.inMaster ? "Dung tích chưa có trong gốc (dungtich1..10 tab Nước Hoa)" : "";
      // Số chỉ có ở dòng Refill (không có Full / Tester cùng số) -> ghi thêm "(Refill)"
      const refill = b && b.refill ? `<span class="vc-refill"> (Refill)</span>` : "";
      return `<td class="vc-cell vc-vol"><div class="vc-top">${escHtml(top)}</div>` +
        `<div class="cell-result ${cls}" title="${escAttr(title)}">${b ? escHtml(b.value) : ""}${refill}</div></td>`;
    }).join("");

    const hasRed = row.match === "none" || row.overflow.length > 0 || row.bottom.some(b => b && !b.inMaster);
    return `<tr class="excel-row${hasRed ? " row-alert" : ""}" data-img="${escAttr(row.img)}">` +
      `<td class="td-num">${i + 1}</td><td class="td-thumb">${ToolShell.thumbHtml(row.img)}</td>` +
      `${nameCellHtml(row.match, row.masterName, row.importName, extra)}${volCells}</tr>`;
  }

  function sapoRowHtml(row, i) {
    return `<tr class="excel-row${row.match === "none" ? " row-alert" : ""}" data-img="${escAttr(row.img)}">` +
      `<td class="td-num">${i + 1}</td><td class="td-thumb">${ToolShell.thumbHtml(row.img)}</td>` +
      `${nameCellHtml(row.match, row.masterName, row.webName)}` +
      `<td class="vc-count" title="Tên này lặp ${row.count.toLocaleString("vi-VN")} lần trong dữ liệu dán">${row.count.toLocaleString("vi-VN")}</td></tr>`;
  }

  // Thanh công cụ + huy hiệu theo tab đang mở
  function updateToolbar() {
    const tab = TABS[activeTab];
    ToolShell.renderRowSummary(rowSummary, tab.tbody);
    const fmt = n => n.toLocaleString("vi-VN");
    if (activeTab === "nhap") {
      const parts = [];
      if (built.nhap.skipped.chiet) parts.push(`${fmt(built.nhap.skipped.chiet)} dòng Chiết`);
      if (built.nhap.skipped.goc) parts.push(`${fmt(built.nhap.skipped.goc)} dòng Gốc`);
      skipNote.innerText = parts.length ? `Bỏ qua ${parts.join(", ")}` : "";
    } else {
      const goc = built.sapo.gocCount ? ` · bỏ qua ${fmt(built.sapo.gocCount)} dòng Gốc` : "";
      skipNote.innerText = built.sapo.lineCount ? `${fmt(built.sapo.lineCount)} dòng dán → ${fmt(built.sapo.rows.length)} tên unique${goc}` : "";
    }
    const lineCount = activeTab === "nhap" ? inputs.nhap.split(/\n/).filter(l => l.trim()).length : built.sapo.lineCount;
    ToolShell.setDbStatus(dbStatusBadge, dbCountText, masterCount > 0, `${fmt(masterCount)} tên chuẩn • ${fmt(lineCount)} dòng dán`);
  }

  // ---------- Dán / Xóa ----------
  function setInput(text) {
    inputs[activeTab] = String(text || "").replace(/\r\n?/g, "\n");
    StorageHelper.set(TABS[activeTab].inputKey, inputs[activeTab]);
    render(activeTab);
    updateToolbar();
  }

  function pasteText(text) {
    if (!text || !text.trim()) {
      showToast("⚠️ Clipboard đang trống!");
      return;
    }
    setInput(text);
    const fmt = n => n.toLocaleString("vi-VN");
    showToast(activeTab === "nhap"
      ? `📋 Đã dán ${fmt(built.nhap.rows.length)} tên sản phẩm!`
      : `📋 Đã dán ${fmt(built.sapo.lineCount)} dòng → ${fmt(built.sapo.rows.length)} tên unique!`);
  }

  function bindEvents() {
    document.getElementById("vcTabs").addEventListener("click", (e) => {
      const btn = e.target.closest(".vc-tab");
      if (!btn || btn.dataset.tab === activeTab) return;
      showTab(btn.dataset.tab);
      StorageHelper.set(ACTIVE_TAB_KEY, activeTab);
    });

    // Bộ lọc lưu riêng từng tab (initRowFilter đã gắn lọc lại bảng khi đổi)
    filterSelect.addEventListener("change", () => {
      filters[activeTab] = filterSelect.value;
      StorageHelper.set(FILTERS_KEY, { ...filters });
    });

    btnPaste.addEventListener("click", async () => {
      try {
        pasteText(await navigator.clipboard.readText());
      } catch (e) {
        showToast("⚠️ Không đọc được clipboard, hãy bấm Ctrl + V trong cửa sổ này!");
      }
    });

    // Ctrl + V ở bất kỳ đâu trong cửa sổ (trừ ô nhập liệu) = Dán vào tab đang mở
    document.addEventListener("paste", (e) => {
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      e.preventDefault();
      pasteText(e.clipboardData ? e.clipboardData.getData("text") : "");
    });

    btnClearAll.addEventListener("click", () => {
      if (!ToolShell.confirmByDoubleClick(btnClearAll, "Bấm lần nữa để xóa")) return;
      setInput("");
      showToast("🗑️ Đã xóa trắng tab đang mở.");
    });
  }
})();
