/**
 * FRAGRANTICA-NOTES.JS - Cửa sổ ".Tìm ID Notes"
 * - Get ID: mở trang danh sách https://www.fragrantica.com/notes/ (1 trang) trong cửa sổ Fragrantica riêng của tool,
 *   đọc ID / Tên / Group của mọi note (Group = tiêu đề chữ in hoa phía trên nhóm note). Bảng luôn đủ ID từ 1 tới ID lớn
 *   nhất, không nhảy số: ID không có trong danh sách vẫn có dòng, các ô ghi "-"
 * - Dò ID thiếu: mở thử trang notes/x-<ID>.html của các ID không có trong danh sách, rồi dò tiếp các ID lớn hơn ID lớn
 *   nhất cho tới khi 20 ID liền nhau không có trang. ID không có trang: Fragrantica tự chuyển về /notes/
 * - Get Data: mở từng trang note theo ID, lấy Latin / Other names / Odor profile / ID nước hoa phổ biến (cách nhau ", ").
 *   Chạy trên các dòng đang hiện (lọc Group / tìm / trạng thái để chạy từng đợt)
 * - Get Data / Dò ID tải thẳng HTML trang note trong tab Fragrantica của tool (fetchNotePage), không mở trang
 * - Nghỉ ngẫu nhiên 1,5-3 giây giữa các trang. Gặp captcha / 429 / chặn: dừng ngay; lỗi 3 trang liền: dừng
 * - Copy ID: ID, Group, Tên. Copy Data: ID, Group, Tên, Ảnh, Latin, Other names, Odor profile, Nước hoa phổ biến.
 *   Dòng theo thứ tự ID, ô trống "-"
 * - Chuẩn hóa ký tự (tidy): ’ “ ” – — … khoảng trắng lạ -> ký tự gõ được trên bàn phím; giữ ™ ® và chữ có dấu
 * - Lưu trong máy (chrome.storage.local): fragranticaNotesRows, fragranticaNotesMeta
 */
(function () {
  const { showToast } = ToolShell;
  const ROWS_KEY = "fragranticaNotesRows";
  const META_KEY = "fragranticaNotesMeta";
  const COLUMNS_KEY = "fragranticaNotesColumns";
  const FILTER_KEY = "fragranticaNotesFilter";
  const LARGE_IMAGE_KEY = "fragranticaNotesShowLargeImage";
  const LIST_URL = "https://www.fragrantica.com/notes/";
  // Nghỉ giữa 2 trang note (Get Data / Dò ID). Mỗi trang chỉ 1 yêu cầu tải HTML (~0,5 giây) nên nghỉ ngắn hơn tool
  // .Tìm ID Fragrantica (2-4 giây). Bị 429 / chặn thì tool vẫn dừng ngay
  const DELAY_MIN = 1500;
  const DELAY_MAX = 3000;
  const SAVE_EVERY = 10;        // lưu bảng vào máy sau mỗi 10 trang (và lúc dừng / xong), không lưu sau từng trang
  const PROBE_MISS_STOP = 20;   // Dò ID thiếu: dừng khi 20 ID liền nhau (lớn hơn ID lớn nhất) không có trang

  // Đổi ký tự in ấn không có trên bàn phím về ký tự gõ được (Fragrantica ghi "Priest’s Clothes" -> "Priest's Clothes").
  // Giữ ™ ® và chữ có dấu (é, ç...) vì đó là tên / chính tả đúng. Áp cho Tên, Group, Latin, Other names, Odor profile
  // lúc nhận kết quả Get ID / Dò / Get Data, data cũ lúc mở tool, và ô tìm
  const TIDY_RULES = [
    [/[​-‍⁠﻿]/g, ""],                     // ký tự vô hình
    [/[‘’‚‛ʼ′´]/g, "'"],   // ’ ‘ ‚ ʼ ′ ´
    [/[“”„‟″]/g, '"'],               // “ ” „ ″
    [/[‐-―−]/g, "-"],                          // ‐ – — −
    [/…/g, "..."],                                       // …
    [/\s+/g, " "]                                             // khoảng trắng lạ / nhiều dấu cách -> 1 dấu cách
  ];
  const tidy = s => TIDY_RULES.reduce((t, [re, to]) => t.replace(re, to), String(s ?? "")).trim();
  const TIDY_DATA = ["latin", "other", "odor"];
  // Chuẩn hóa 1 dòng tại chỗ, trả về true nếu có đổi
  function tidyRow(r) {
    let changed = false;
    const fix = (o, k) => {
      if (typeof o[k] !== "string") return;
      const v = tidy(o[k]);
      if (v !== o[k]) { o[k] = v; changed = true; }
    };
    fix(r, "name");
    fix(r, "group");
    if (r.data) TIDY_DATA.forEach(k => fix(r.data, k));
    return changed;
  }

  const noteUrl = id => `https://www.fragrantica.com/notes/x-${id}.html`;
  const noteImg = id => `https://fimgs.net/mdimg/sastojci/m.${id}.jpg`;

  // Ảnh trong khung ảnh trang note: số ảnh + tên file gọn "t, t2, t3" (link = https://fimgs.net/mdimg/sastojci/<tên>.<ID>.jpg). Nằm trước cột Hình
  const IMG_FIELDS = [
    { key: "img_count", label: "Số ảnh", width: 64 },
    { key: "imgs", label: "Ảnh", width: 110 }
  ];
  const TEXT_FIELDS = [
    { key: "latin", label: "Latin", width: 170 },
    { key: "other", label: "Other names", width: 200 },
    { key: "odor", label: "Odor profile", width: 320 },
    { key: "perfumes", label: "Nước hoa phổ biến (ID)", width: 260 }
  ];
  // Bề ngang cố định từng cột (px); bảng rộng = tổng các cột đang hiện, cửa sổ hẹp hơn thì cuộn ngang
  const COLUMNS = [
    { key: "id", label: "ID", locked: true, width: 64 },
    { key: "note", label: "Ghi chú", width: 180 },
    { key: "group", label: "Group", width: 170 },
    { key: "name", label: "Tên", locked: true, width: 190 },
    ...IMG_FIELDS.map(f => ({ key: f.key, label: f.label, width: f.width })),
    { key: "thumb", label: "Hình", width: 52 },
    ...TEXT_FIELDS.map(f => ({ key: f.key, label: f.label, width: f.width }))
  ];

  const tbody = document.getElementById("rows");
  const table = document.getElementById("ntTable");
  const filterSelect = document.getElementById("filterSelect");
  const groupSelect = document.getElementById("groupSelect");
  const searchInput = document.getElementById("searchInput");
  const rowSummary = document.getElementById("rowSummary");
  const progressNote = document.getElementById("progressNote");
  const statusBadge = document.getElementById("statusBadge");
  const statusText = document.getElementById("statusText");
  const btnGetId = document.getElementById("btnGetId");
  const btnGetData = document.getElementById("btnGetData");
  const btnClearAll = document.getElementById("btnClearAll");
  const spreadsheetContainer = document.getElementById("spreadsheetContainer");

  // row: { id (số), name, group, listed (có trong trang danh sách), page: "" (chưa dò) | "yes" | "no" (ID không có trang),
  //        data: { latin, other, odor, perfumes, error, at } }
  // Luôn đủ ID 1..N theo thứ tự: rows[i].id === i + 1
  let rows = [];
  let meta = { probedTop: 0, groups: [] };
  let running = false;
  let stopRequested = false;
  let jobKind = "";
  let tabId = null;

  const EMPTY_HTML = `<tr><td class="fi-empty" colspan="${COLUMNS.length}"><div class="fi-empty-box">Chưa có dữ liệu. ` +
    `Bấm <b>Get ID ▾</b> → <b>Get ID (trang danh sách notes)</b> để lấy ID / Tên / Group của mọi note.</div></td></tr>`;

  document.addEventListener("DOMContentLoaded", init);

  async function init() {
    const saved = await StorageHelper.get(ROWS_KEY, []);
    rows = Array.isArray(saved) ? saved : [];
    meta = Object.assign({ probedTop: 0, groups: [] }, await StorageHelper.get(META_KEY, {}));
    // Data lấy trước khi có chuẩn hóa ký tự: chuẩn hóa luôn, không cần Get lại
    const oldGroups = JSON.stringify(meta.groups || []);
    meta.groups = [...new Set((meta.groups || []).map(tidy))];
    if (rows.map(tidyRow).some(Boolean) || JSON.stringify(meta.groups) !== oldGroups) await save();
    const savedFilter = await StorageHelper.get(FILTER_KEY, "all");
    if (["all", "ok", "review", "fix"].includes(savedFilter)) filterSelect.value = savedFilter;
    Array.from(table.querySelectorAll("thead th")).forEach((th, i) => { th.style.width = `${COLUMNS[i].width}px`; });
    await ToolShell.initColumnPicker(document.getElementById("btnColumns"),
      { storageKey: COLUMNS_KEY, columns: COLUMNS, defaults: null }, applyColumns);
    ToolShell.initThemeToggle(document.getElementById("btnToggleTheme"), document.getElementById("themeIcon"));
    ToolShell.initImagePreview(spreadsheetContainer, document.getElementById("btnTogglePreview"), LARGE_IMAGE_KEY);
    fillGroups();
    bindEvents();
    render();
    setStatus(rows.length > 0, rows.length ? "Đã có dữ liệu" : "Chưa chạy");
  }

  function applyColumns(p) {
    ToolShell.applyHiddenColumns(table, COLUMNS, p.isVisible);
    table.style.width = `${COLUMNS.filter(c => p.isVisible(c.key)).reduce((s, c) => s + c.width, 0)}px`;
  }

  function save() {
    return Promise.all([StorageHelper.set(ROWS_KEY, rows), StorageHelper.set(META_KEY, meta)]);
  }

  const hasPage = r => Boolean(r && (r.listed || r.page === "yes"));
  // Cần Get Data: chưa có, bị lỗi, hoặc Data lấy trước khi có 2 cột ảnh (Số ảnh / Ảnh)
  const needsData = r => !r.data || Boolean(r.data.error) || r.data.img_count === undefined;

  // ---------- Vẽ bảng ----------
  function rowNote(r) {
    if (r.listed) return "";
    if (r.page === "yes") return "Không có trong danh sách, dò thấy trang";
    if (r.page === "no") return "Không có trang note (ID trống)";
    return "Chưa dò: không có trong danh sách";
  }

  function dataCell(r, key) {
    const d = r.data;
    if (!d) return `<td class="nt-cell"></td>`;
    if (d.error) {
      return key === "latin" ? `<td class="nt-cell"><div class="cell-result is-alert" title="${escAttr(d.error)}">Lỗi</div></td>` : `<td class="nt-cell"></td>`;
    }
    const v = String(d[key] ?? "").trim() || "-";
    // "-" = Fragrantica không ghi mục này: chữ thường, không tính vào bộ lọc
    if (v === "-") return `<td class="nt-cell"><div class="fi-plain">-</div></td>`;
    return `<td class="nt-cell"><div class="cell-result is-same" title="${escAttr(v)}">${escHtml(v)}</div></td>`;
  }

  function rowHtml(r, i) {
    const page = hasPage(r);
    const idCell = page
      ? `<td class="nt-id"><a href="${escAttr(noteUrl(r.id))}" target="_blank" rel="noopener noreferrer" title="Mở trang note trên Fragrantica">${r.id}</a></td>`
      : `<td class="nt-id">${r.id}</td>`;
    let nameCell;
    if (r.listed) nameCell = `<div class="cell-result is-same" title="${escAttr(r.name)}">${escHtml(r.name)}</div>`;
    else if (r.page === "yes") nameCell = `<div class="cell-result" title="Không có trong trang danh sách notes, dò thấy trang note">${escHtml(r.name || "-")}</div>`;
    else nameCell = `<div class="fi-plain">-</div>`;
    const group = page ? (r.group || "-") : "-";

    let dataNote = "";
    if (r.data) {
      dataNote = r.data.error
        ? `<div class="fi-data-note is-fix" title="${escAttr(r.data.error)}">Data: lỗi</div>`
        : `<div class="fi-data-note is-ok">Data: đã lấy</div>`;
    }
    let actions = "";
    if (!running) {
      const btns = [];
      if (page) btns.push(`<button type="button" class="btn-th-action fi-getdata" data-getdata="${i}" title="Get Data riêng note này">${r.data ? "Lấy lại data" : "Lấy data"}</button>`);
      else if (!r.page) btns.push(`<button type="button" class="btn-th-action fi-probe" data-probe="${i}" title="Mở thử trang notes/x-${r.id}.html xem có note không">Dò</button>`);
      if (btns.length) actions = `<div class="fi-row-actions">${btns.join("")}</div>`;
    }

    const search = `${r.id} ${r.name || ""} ${(r.data && r.data.other) || ""}`.toLowerCase();
    return `<tr class="excel-row${page ? "" : " nt-missing"}${r._searching ? " fi-searching" : ""}" data-row="${i}" data-img="${page ? escAttr(noteImg(r.id)) : ""}"` +
      ` data-group="${escAttr(page ? r.group || "" : "")}" data-search="${escAttr(search)}">` +
      idCell +
      `<td class="fi-note">${escHtml(rowNote(r))}${dataNote}${actions}</td>` +
      `<td class="nt-cell"><div class="fi-plain" title="${escAttr(group)}">${escHtml(group)}</div></td>` +
      `<td class="nt-cell">${nameCell}</td>` +
      IMG_FIELDS.map(f => dataCell(r, f.key)).join("") +
      `<td class="td-thumb">${page ? ToolShell.thumbHtml(noteImg(r.id)) : ""}</td>` +
      TEXT_FIELDS.map(f => dataCell(r, f.key)).join("") + `</tr>`;
  }

  // Lọc: trạng thái (màu ô, giống các tool khác) + Group + ô tìm (số = đúng ID, chữ = có trong tên / Other names)
  function applyFilter(tr) {
    const q = tidy(searchInput.value).toLowerCase();
    const g = groupSelect.value;
    let show = ToolShell.rowMatchesFilter(tr, filterSelect.value);
    if (show && g) show = tr.dataset.group === g;
    if (show && q) show = /^\d+$/.test(q) ? tr.dataset.search.split(" ")[0] === q : tr.dataset.search.includes(q);
    tr.style.display = show ? "" : "none";
  }

  function render() {
    tbody.innerHTML = rows.length ? rows.map(rowHtml).join("") : EMPTY_HTML;
    if (rows.length) Array.from(tbody.rows).forEach(applyFilter);
    updateSummary();
  }

  function renderRow(i) {
    const old = tbody.querySelector(`tr[data-row="${i}"]`);
    if (!old) return render();
    const tmp = document.createElement("tbody");
    tmp.innerHTML = rowHtml(rows[i], i);
    const tr = tmp.firstElementChild;
    old.replaceWith(tr);
    applyFilter(tr);
    updateSummary();
  }

  function updateSummary() {
    if (rows.length) ToolShell.renderRowSummary(rowSummary, tbody);
    else rowSummary.innerHTML = "";
    if (running) return;
    const noData = rows.filter(r => hasPage(r) && needsData(r)).length;
    const unprobed = rows.filter(r => !r.listed && !r.page).length;
    const parts = [];
    if (rows.length) parts.push(`${rows.filter(hasPage).length.toLocaleString("vi-VN")} note / ${rows.length.toLocaleString("vi-VN")} ID`);
    if (noData) parts.push(`${noData.toLocaleString("vi-VN")} note chưa có Data`);
    if (unprobed) parts.push(`${unprobed.toLocaleString("vi-VN")} ID chưa dò`);
    progressNote.innerText = parts.join(" · ");
  }

  function fillGroups() {
    const cur = groupSelect.value;
    groupSelect.innerHTML = `<option value="">Mọi Group</option>` +
      (meta.groups || []).map(g => `<option value="${escAttr(g)}">${escHtml(g)}</option>`).join("");
    if ((meta.groups || []).includes(cur)) groupSelect.value = cur;
  }

  function setStatus(ready, text) {
    statusBadge.querySelector(".status-dot").classList.toggle("ready", ready);
    statusText.innerText = text;
  }

  function paintRunButtons() {
    [[btnGetId, "id", "Get ID"], [btnGetData, "data", "Get Data"]].forEach(([btn, kind, label]) => {
      const active = running && jobKind === kind;
      btn.innerText = active ? (stopRequested ? "Đang dừng..." : "Dừng") : `${label} ▾`;
      btn.classList.toggle("is-running", active);
      btn.disabled = running && !active;
    });
  }

  // ---------- Chạy TRONG trang Fragrantica (chrome.scripting.executeScript, phải tự chứa đủ, không dùng biến ngoài) ----------
  // Trang danh sách /notes/: Group = tiêu đề h1-h4 toàn chữ in hoa (CITRUS SMELLS...), note = link .../Ten-<ID>.html
  // nằm sau tiêu đề đó. Gặp tiêu đề thường (vd "Recently viewed by you") thì ngưng nhận note cho tới Group kế
  async function scrapeNotesList() {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const BLOCK_RE = /just a moment|attention required|access denied|too many requests|verify you are human|captcha/i;
    const shown = el => { const b = el.getBoundingClientRect(); return b.width > 40 && b.height > 40; };
    const blocked = () => BLOCK_RE.test(document.title) || Boolean(document.querySelector("#challenge-form, .cf-turnstile")) ||
      Array.from(document.querySelectorAll('iframe[src*="challenges.cloudflare.com"], iframe[src*="captcha"]')).some(shown);
    if (blocked()) return { error: "blocked", detail: document.title };
    const count = () => document.querySelectorAll('a[href*="/notes/"]').length;
    for (let i = 0; i < 50 && count() < 200; i++) await sleep(200);
    if (blocked()) return { error: "blocked", detail: document.title };
    const GROUP_RE = /^[A-Z][A-Z ,&'’-]{3,}$/;
    const notes = [];
    const groups = [];
    const seen = new Set();
    let group = "";
    for (const el of document.querySelectorAll('h1, h2, h3, h4, a[href*="/notes/"]')) {
      if (/^H[1-4]$/.test(el.tagName)) {
        const t = (el.innerText || "").trim();
        group = GROUP_RE.test(t) ? t : "";
        if (group && !groups.includes(group)) groups.push(group);
        continue;
      }
      if (!group) continue;
      const m = (el.getAttribute("href") || "").match(/-(\d+)\.html/);
      const name = (el.innerText || "").trim();
      if (!m || !name || seen.has(m[1])) continue;
      seen.add(m[1]);
      notes.push([m[1], name, group]);
    }
    if (notes.length < 100) return { error: "list-short", detail: `Chỉ đọc được ${notes.length} note | ${location.href}` };
    return { notes, groups };
  }

  // Trang 1 note: TẢI THẲNG HTML /notes/x-<ID>.html bằng fetch ngay trong tab Fragrantica của tool (cùng trang web, cùng
  // cookie như mở bằng tay) rồi đọc bằng DOMParser - không mở trang, không tải ảnh / quảng cáo (~0,5 giây thay vì ~2,3 giây,
  // 1 yêu cầu thay vì ~65). Đo thật 25/11/2026: HTML có sẵn tên, Latin, Other names, Group, Odor profile, 200 link nước hoa.
  // ID không có trang: Fragrantica chuyển về /notes/ -> { missing: true } (hủy tải ngay, không tải trang danh sách ~2MB).
  // Trả về { name, group, latin, other, odor, perfumes } (mục không có = "-")
  async function fetchNotePage(id) {
    const BLOCK_RE = /just a moment|attention required|access denied|too many requests|verify you are human|captcha/i;
    const clean = s => String(s || "").replace(/\s+/g, " ").trim();
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 20000);
    let r;
    try {
      r = await fetch(`/notes/x-${id}.html`, { credentials: "include", cache: "no-store", signal: ctrl.signal });
    } catch (e) {
      clearTimeout(timer);
      return { error: ctrl.signal.aborted ? "timeout" : "fetch", detail: e.message || String(e) };
    }
    const path = new URL(r.url).pathname;
    if (/^\/notes\/?$/.test(path)) {
      clearTimeout(timer);
      ctrl.abort();
      return { missing: true };
    }
    if (r.status === 429) { clearTimeout(timer); return { error: "blocked", detail: "429 Too Many Requests" }; }
    let html = "";
    try {
      html = await r.text();
    } catch (e) {
      clearTimeout(timer);
      return { error: ctrl.signal.aborted ? "timeout" : "fetch", detail: e.message || String(e) };
    }
    clearTimeout(timer);
    const doc = new DOMParser().parseFromString(html, "text/html");
    const title = clean(doc.title);
    if (BLOCK_RE.test(title) || doc.querySelector("#challenge-form, .cf-turnstile") || r.status === 403 || r.status === 503) {
      return { error: "blocked", detail: `${r.status} ${title}` };
    }
    if (r.status === 404 || r.status === 410) return { missing: true };
    if (!r.ok) return { error: "http", detail: `HTTP ${r.status}` };
    const pid = (path.match(/-(\d+)\.html$/) || [])[1] || "";
    const h1 = doc.querySelector("h1");
    if (pid !== String(id) || !h1) return { error: "wrong-page", detail: `${title} | ${r.url}` };
    const name = clean(h1.textContent);
    // Khối dưới tên (cùng cha với h1): <p> Latin (không có "x:"), <p> "Other names: ...", <h3> "Group: ..."
    let latin = "-", other = "-", group = "-", odor = "-";
    for (const el of Array.from(h1.parentElement ? h1.parentElement.children : [])) {
      if (el === h1) continue;
      const t = clean(el.textContent);
      let m;
      if ((m = t.match(/^other names?:\s*(.*)$/i))) other = m[1] || "-";
      else if ((m = t.match(/^group:\s*(.*)$/i))) group = m[1] || "-";
      else if (el.tagName === "P" && t && !/^[^:]{1,30}:/.test(t) && latin === "-") latin = t;
    }
    if (group === "-") {
      const g = Array.from(doc.querySelectorAll("h3, p, div")).find(e => /^group:/i.test(clean(e.textContent)) && clean(e.textContent).length < 80);
      if (g) group = clean(g.textContent).replace(/^group:\s*/i, "") || "-";
    }
    const op = Array.from(doc.querySelectorAll("p")).find(e => /^odor profile:/i.test(clean(e.textContent)));
    if (op) odor = clean(op.textContent).replace(/^odor profile:\s*/i, "") || "-";
    // Nước hoa phổ biến: link trang nước hoa có tiêu đề h3, nằm sau tiêu đề "Results" (mỗi chai có 2 link -> bỏ trùng)
    const results = Array.from(doc.querySelectorAll("h2")).find(h => /^results$/i.test(clean(h.textContent)));
    const ids = [];
    const seen = new Set();
    for (const a of doc.querySelectorAll('a[href*="/perfume/"]')) {
      if (results && !(results.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      if (!a.querySelector("h3") && !a.closest("h3")) continue;
      const m = (a.getAttribute("href") || "").match(/-(\d+)\.html/);
      if (!m || seen.has(m[1])) continue;
      seen.add(m[1]);
      ids.push(m[1]);
    }
    // Ảnh của note: các file /mdimg/sastojci/<t|t2|t3...>.<ID>.jpg trong HTML (chỉ đúng ID của note này: bỏ ảnh note khác,
    // bỏ ảnh nhỏ m.<ID> của trang danh sách, bỏ phần ?số sau tên file), xếp t, t2, t3..., bỏ trùng
    const names = new Set();
    for (const m of html.matchAll(new RegExp(`/mdimg/sastojci/(t\\d*)\\.${id}\\.jpg`, "gi"))) names.add(m[1].toLowerCase());
    const imgs = Array.from(names).sort((a, b) => (Number(a.slice(1)) || 1) - (Number(b.slice(1)) || 1));
    return {
      name, group, latin, other, odor, perfumes: ids.length ? ids.join(", ") : "-",
      img_count: String(imgs.length), imgs: imgs.length ? imgs.join(", ") : "-"
    };
  }
  // ---------- Tab Fragrantica của tool ----------
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const rand = (a, b) => Math.round(a + Math.random() * (b - a));

  async function waitTabComplete(id) {
    for (let i = 0; i < 100; i++) {
      const tab = await chrome.tabs.get(id);
      if (tab.status === "complete") return tab;
      await sleep(300);
    }
    throw new Error("Trang Fragrantica tải quá lâu");
  }

  // Dùng lại cửa sổ Fragrantica của tool (còn mở), không có thì mở cửa sổ mới (không giành focus)
  async function ensureTab() {
    if (tabId !== null) {
      try {
        const tab = await chrome.tabs.get(tabId);
        if (/^https:\/\/www\.fragrantica\.com\//.test(tab.url || "")) return tab.id;
      } catch (e) {}
      tabId = null;
    }
    const win = await chrome.windows.create({ url: LIST_URL, focused: false, width: 1100, height: 800, type: "normal" });
    tabId = win.tabs[0].id;
    await waitTabComplete(tabId);
    return tabId;
  }

  // Mở url trong tab của tool, đợi tải xong rồi chạy func trong trang
  async function openAndRun(url, func, args) {
    try {
      const id = await ensureTab();
      await chrome.tabs.update(id, { url });
      // Đợi tab bắt đầu tải trang mới (không đọc nhầm trang cũ)
      for (let i = 0; i < 20; i++) {
        const t = await chrome.tabs.get(id);
        if (t.status !== "complete") break;
        await sleep(150);
      }
      await waitTabComplete(id);
      const [inj] = await chrome.scripting.executeScript({ target: { tabId: id }, func, args: args || [] });
      return (inj && inj.result) || { error: "inject", detail: "Không nhận được kết quả" };
    } catch (e) {
      return { error: /quá lâu/.test(e.message || "") ? "timeout" : "inject", detail: e.message || String(e) };
    }
  }

  // Chạy func trong tab Fragrantica của tool, không đổi trang (Get Data / Dò ID: tải thẳng HTML trong tab đó)
  async function runInTab(func, args) {
    try {
      const id = await ensureTab();
      await waitTabComplete(id);
      const [inj] = await chrome.scripting.executeScript({ target: { tabId: id }, func, args: args || [] });
      return (inj && inj.result) || { error: "inject", detail: "Không nhận được kết quả" };
    } catch (e) {
      return { error: /quá lâu/.test(e.message || "") ? "timeout" : "inject", detail: e.message || String(e) };
    }
  }

  const ERROR_TEXT = {
    blocked: "Fragrantica hiện captcha / chặn truy cập",
    inject: "Không chạy được trên tab Fragrantica",
    timeout: "Trang Fragrantica tải quá lâu",
    fetch: "Không tải được trang note (mạng lỗi)",
    http: "Fragrantica trả lỗi",
    "wrong-page": "Mở ra trang lạ (không phải trang note)",
    "list-short": "Trang danh sách notes chưa tải đủ"
  };
  const STOP_ERRORS = ["blocked", "inject"];

  // ---------- Get ID: trang danh sách ----------
  // Ghép danh sách vào bảng: đủ ID 1..ID lớn nhất (kể cả ID dò thấy trước đó), giữ Data đã lấy
  function mergeList(notes, groups) {
    const listed = new Map(notes.map(([id, name, group]) => [Number(id), { name: tidy(name), group: tidy(group) }]));
    groups = [...new Set(groups.map(tidy))];
    const old = new Map(rows.map(r => [r.id, r]));
    const maxId = Math.max(0, ...listed.keys(), ...rows.filter(hasPage).map(r => r.id));
    let added = 0;
    const next = [];
    for (let id = 1; id <= maxId; id++) {
      const o = old.get(id) || { id, name: "", group: "", listed: false, page: "" };
      const l = listed.get(id);
      if (l) {
        if (!o.listed) added++;
        next.push({ ...o, id, name: l.name, group: l.group, listed: true, page: "yes" });
      } else {
        next.push({ ...o, id, listed: false });
      }
    }
    rows = next;
    meta.groups = groups;
    return { total: listed.size, added, maxId };
  }

  async function getIdList() {
    const res = await openAndRun(LIST_URL, scrapeNotesList);
    if (res.error) return { stop: `${ERROR_TEXT[res.error] || "Lỗi"}${res.detail ? `: ${res.detail}` : ""}` };
    const out = mergeList(res.notes, res.groups);
    fillGroups();
    await save();
    render();
    showToast(`✅ Danh sách notes: ${out.total.toLocaleString("vi-VN")} note, ID lớn nhất ${out.maxId}` +
      `${out.added ? `, thêm mới ${out.added.toLocaleString("vi-VN")}` : ""}. ${rows.filter(r => !r.listed && !r.page).length.toLocaleString("vi-VN")} ID không có trong danh sách (Dò ID thiếu để kiểm tra).`, 6000);
    return { done: true };
  }

  // ---------- Dò ID thiếu / Get Data: 1 trang note ----------
  const blankRow = id => ({ id, name: "", group: "", listed: false, page: "no" });

  // Lưu kết quả trang note vào dòng (thêm dòng nếu ID lớn hơn bảng: các ID xen giữa đã dò không có trang)
  function applyPage(id, res) {
    while (rows.length < id - 1) rows.push(blankRow(rows.length + 1));
    if (rows.length < id) rows.push({ id, name: "", group: "", listed: false, page: "" });
    const r = rows[id - 1];
    if (!r.listed) Object.assign(r, { page: "yes", name: res.name, group: res.group === "-" ? "" : res.group });
    r.data = { latin: res.latin, other: res.other, odor: res.odor, perfumes: res.perfumes, img_count: res.img_count, imgs: res.imgs, error: "", at: Date.now() };
    tidyRow(r);
    if (r.group && !(meta.groups || []).includes(r.group)) {
      meta.groups = [...(meta.groups || []), r.group];
      fillGroups();
    }
    meta.probedTop = Math.max(meta.probedTop || 0, id);
  }

  // Kết quả lỗi chung: chặn / không chạy được -> dừng cả lượt; lỗi khác ghi vào dòng (giữ Data cũ), tính 1 lần lỗi
  function errorOut(r, res) {
    const msg = `${ERROR_TEXT[res.error] || "Lỗi"}${res.detail ? `: ${res.detail}` : ""}`;
    if (STOP_ERRORS.includes(res.error)) return { stop: ERROR_TEXT[res.error] };
    if (r && !(r.data && !r.data.error)) r.data = { error: msg, at: Date.now() };
    return { failed: true };
  }

  async function probeId(id) {
    const res = await runInTab(fetchNotePage, [id]);
    const r = rows[id - 1] || null;
    if (res.error) return errorOut(r, res);
    if (res.missing) {
      if (r && !r.listed) r.page = "no";
      meta.probedTop = Math.max(meta.probedTop || 0, id);
      return { miss: true };
    }
    applyPage(id, res);
    return {};
  }

  async function dataId(id) {
    const r = rows[id - 1];
    const res = await runInTab(fetchNotePage, [id]);
    if (res.error) return errorOut(r, res);
    if (res.missing) {
      r.data = { error: "Trang note không còn (Fragrantica chuyển về danh sách notes)", at: Date.now() };
      if (!r.listed) r.page = "no";
      return {};
    }
    applyPage(id, res);
    return {};
  }

  // ---------- Chạy ----------
  // next() trả về { id, run } cho bước kế, null khi hết. Nghỉ DELAY_MIN-DELAY_MAX giữa các trang
  async function runLoop(kind, label, next) {
    if (typeof chrome === "undefined" || !chrome.scripting) {
      showToast("⚠️ Chưa có quyền chạy trên Fragrantica: tải lại extension rồi mở lại tool.", 5000);
      return;
    }
    jobKind = kind;
    running = true;
    stopRequested = false;
    paintRunButtons();
    render();
    setStatus(true, `Đang ${label}`);
    let done = 0;
    let fails = 0;
    let stopReason = "";
    try {
      for (let step = next(); step; step = next()) {
        if (stopRequested) { stopReason = "Đã dừng"; break; }
        if (done > 0 || fails > 0) await sleep(rand(DELAY_MIN, DELAY_MAX));
        if (stopRequested) { stopReason = "Đã dừng"; break; }
        progressNote.innerText = `${label} ${(done + 1).toLocaleString("vi-VN")}${step.total ? `/${step.total.toLocaleString("vi-VN")}` : ""}: ID ${step.id}`;
        const i = step.id - 1;
        if (rows[i]) { rows[i]._searching = true; renderRow(i); scrollRowIntoView(i); }
        const out = await step.run();
        if (rows[i]) delete rows[i]._searching;
        if ((done + 1) % SAVE_EVERY === 0) await save();
        if (rows[i] && tbody.querySelector(`tr[data-row="${i}"]`)) renderRow(i);
        else render();
        if (step.after) step.after(out);
        if (out.stop) { stopReason = out.stop; break; }
        if (out.failed) {
          if (++fails >= 3) { stopReason = "Lỗi 3 trang liền (trang không tải được / bị giới hạn)"; break; }
        } else fails = 0;
        done++;
      }
    } catch (e) {
      stopReason = `Lỗi: ${e.message || e}`;
    } finally {
      rows.forEach(r => { delete r._searching; });
      try { await save(); } catch (e) {}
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
        showToast(stopReason ? `⏸️ Đã dừng sau ${done.toLocaleString("vi-VN")} trang.` : `✅ ${label}: xong ${done.toLocaleString("vi-VN")} trang!`, 4000);
      }
    }
  }

  // Get ID: chỉ 1 trang, vẫn khóa nút như lúc chạy
  async function runGetId() {
    jobKind = "id";
    running = true;
    stopRequested = false;
    paintRunButtons();
    setStatus(true, "Đang đọc trang danh sách notes");
    progressNote.innerText = "Get ID: đang đọc trang danh sách notes...";
    let out = {};
    try {
      out = await getIdList();
    } catch (e) {
      out = { stop: `Lỗi: ${e.message || e}` };
    } finally {
      running = false;
      jobKind = "";
      paintRunButtons();
      render();
      if (out.stop) {
        setStatus(false, "Lỗi Get ID");
        showToast(`⛔ ${out.stop}`, 6000);
      } else setStatus(true, "Xong Get ID");
    }
  }

  // Dò ID thiếu: (1) ID không có trong danh sách, chưa dò, nhỏ hơn ID lớn nhất; (2) ID lớn hơn ID lớn nhất (và lớn hơn ID
  // đã dò lần trước), dừng khi PROBE_MISS_STOP ID liền nhau không có trang
  function startProbe(onlyId) {
    if (!rows.length) {
      showToast("📋 Chưa có danh sách, bấm Get ID trước.");
      return;
    }
    if (onlyId) {
      let used = false;
      runLoop("id", "Dò ID", () => (used ? null : (used = true, { id: onlyId, run: () => probeId(onlyId) })));
      return;
    }
    const gaps = rows.filter(r => !r.listed && !r.page).map(r => r.id);
    let k = 0;
    let cursor = Math.max(rows.length, meta.probedTop || 0) + 1;
    let misses = 0;
    showToast(`▶️ Dò ${gaps.length.toLocaleString("vi-VN")} ID không có trong danh sách, rồi dò tiếp từ ID ${cursor} tới khi ${PROBE_MISS_STOP} ID liền không có trang.`, 5000);
    runLoop("id", "Dò ID thiếu", () => {
      if (k < gaps.length) {
        const id = gaps[k++];
        return { id, total: gaps.length, run: () => probeId(id) };
      }
      if (misses >= PROBE_MISS_STOP) return null;
      const id = cursor++;
      return { id, run: () => probeId(id), after: out => { misses = out.miss ? misses + 1 : (out.failed ? misses : 0); } };
    });
  }

  // Get Data: các dòng đang hiện (lọc Group / tìm / trạng thái để chạy từng đợt)
  function startData(job, onlyId) {
    if (!rows.length) {
      showToast("📋 Chưa có danh sách, bấm Get ID trước.");
      return;
    }
    let ids;
    if (onlyId) ids = [onlyId];
    else {
      const shown = Array.from(tbody.rows).filter(tr => tr.style.display !== "none" && tr.dataset.row !== undefined)
        .map(tr => rows[Number(tr.dataset.row)]).filter(hasPage);
      ids = shown.filter(r => job === "data:shown" || (job === "data:missing" ? needsData(r) : r.data && r.data.error)).map(r => r.id);
    }
    if (!ids.length) {
      showToast("✅ Không có dòng nào cần Get Data.", 3500);
      return;
    }
    if (!onlyId) showToast(`▶️ Get Data ${ids.length.toLocaleString("vi-VN")} note (khoảng ${Math.ceil(ids.length * 2.8 / 60).toLocaleString("vi-VN")} phút).`, 4000);
    let k = 0;
    runLoop("data", "Get Data", () => {
      if (k >= ids.length) return null;
      const id = ids[k++];
      return { id, total: ids.length, run: () => dataId(id) };
    });
  }

  function scrollRowIntoView(i) {
    const tr = tbody.querySelector(`tr[data-row="${i}"]`);
    if (tr && tr.style.display !== "none") tr.scrollIntoView({ block: "nearest" });
  }

  // ---------- Copy (dòng theo thứ tự ID, ô trống "-") ----------
  const toLine = cells => cells.map(x => String(x ?? "").replace(/[\t\r\n]+/g, " ").trim() || "-").join("\t");
  // Copy ID: ID, Group, Tên
  function copyIdLine(r) {
    const page = hasPage(r);
    return toLine([r.id, page ? r.group : "", page ? r.name : ""]);
  }
  // Copy Data: các cột theo thứ tự bảng, bỏ Ghi chú / Số ảnh / Hình
  function copyDataLine(r) {
    const page = hasPage(r);
    const d = page && r.data && !r.data.error ? r.data : null;
    return toLine([r.id, page ? r.group : "", page ? r.name : "", d ? d.imgs : "", ...TEXT_FIELDS.map(f => (d ? d[f.key] : ""))]);
  }

  async function copyRows(lineOf, what) {
    if (!rows.length) {
      showToast("⚠️ Chưa có dữ liệu để copy!");
      return;
    }
    const result = await ToolShell.copyLines(rows.map(lineOf), `${what} (dòng = ID)`);
    if (!result) return;
    showToast(`✨ Đã copy ${what} ${ToolShell.copiedRangeText(result, rows.length)}!`, 3000);
  }

  // ---------- Sự kiện ----------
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
      const job = it.dataset.job;
      if (job === "id:list") runGetId();
      else if (job === "id:probe") startProbe();
      else startData(job);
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
    tbody.addEventListener("click", (e) => {
      if (running) return;
      const gd = e.target.closest(".fi-getdata");
      if (gd) startData("", rows[Number(gd.dataset.getdata)].id);
      const pb = e.target.closest(".fi-probe");
      if (pb) startProbe(rows[Number(pb.dataset.probe)].id);
    });
    const refilter = () => {
      Array.from(tbody.rows).forEach(tr => { if (tr.dataset.row !== undefined) applyFilter(tr); });
    };
    filterSelect.addEventListener("change", () => {
      StorageHelper.set(FILTER_KEY, filterSelect.value);
      refilter();
    });
    groupSelect.addEventListener("change", refilter);
    searchInput.addEventListener("input", refilter);
    document.getElementById("btnCopyId").addEventListener("click", () => copyRows(copyIdLine, "ID"));
    document.getElementById("btnCopyData").addEventListener("click", () => copyRows(copyDataLine, "Data"));
    btnClearAll.addEventListener("click", async () => {
      if (running) {
        showToast("⚠️ Đang chạy, bấm Dừng trước.");
        return;
      }
      if (!ToolShell.confirmByDoubleClick(btnClearAll, "Bấm lần nữa để xóa toàn bộ bảng notes (ID + Data)!")) return;
      rows = [];
      meta = { probedTop: 0, groups: [] };
      await save();
      fillGroups();
      render();
      setStatus(false, "Chưa chạy");
      showToast("🗑️ Đã xóa toàn bộ bảng notes!");
    });
  }
})();
