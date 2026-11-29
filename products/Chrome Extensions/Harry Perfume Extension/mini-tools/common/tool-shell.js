/**
 * Khung JS dùng chung cho các cửa sổ Mini Tools (Nhập Chi phí Vốn, Chuẩn hóa Tên file Nhập Hàng...)
 * Theme Sáng/Tối, toast, clipboard, điều hướng ô kiểu Excel (ô tự giãn bằng CSS field-sizing trong tool-base.css),
 * nút xác nhận 2 lần bấm, nạp kho Nước Hoa / Nhập từ cache của panel.
 * Cần nạp trước: common/formatters.js, storage-helper.js, common/api-config.js
 */
const ToolShell = (function () {
  let toastTimer = null;

  // Icon SVG dạng mask (.icon-mask trong theme.css, RULE §1.8): tô theo màu chữ của nút.
  // Trang tool nằm trong mini-tools/ nên file icon ở ../svg/<tên>.svg
  function iconUrl(name) {
    return `url('../svg/${name}.svg')`;
  }

  function iconHtml(name) {
    return `<span class="icon-mask tool-icon" style="mask-image:${iconUrl(name)};-webkit-mask-image:${iconUrl(name)}"></span>`;
  }

  function setIcon(iconEl, name) {
    iconEl.style.maskImage = iconUrl(name);
    iconEl.style.webkitMaskImage = iconUrl(name);
  }

  // theme-init.js đã áp data-theme trong <head>. Ghi cả localStorage (đọc trước khi vẽ) lẫn StorageHelper (panel đọc).
  // Icon giống panel: đang Tối hiện light-mode.svg (bấm để sang Sáng), đang Sáng hiện dark-mode.svg.
  function initThemeToggle(btn, iconEl) {
    const paintIcon = (theme) => {
      setIcon(iconEl, theme === "light" ? "dark-mode" : "light-mode");
      btn.title = theme === "light" ? "Chuyển sang giao diện Tối" : "Chuyển sang giao diện Sáng";
    };
    paintIcon(document.documentElement.getAttribute("data-theme") || "dark");
    btn.addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", JSON.stringify(next));
      } catch (e) {}
      StorageHelper.set("theme", next);
      paintIcon(next);
    });
  }

  // Toast: cần #toolToast và #toolToastMsg trong trang
  function showToast(msg, duration = 2200) {
    const el = document.getElementById("toolToast");
    const msgEl = document.getElementById("toolToastMsg");
    msgEl.innerText = msg;
    el.style.display = "block";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.style.display = "none";
    }, duration);
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
  }

  // ---------- Nút chọn cột hiển thị ----------
  // Mỗi tool 1 nút "Cột" trên toolbar: menu ô tick từng cột + nút "Mặc định"; cột locked luôn hiện (ô tick mờ).
  // Lưu danh sách cột ĐANG ẨN (StorageHelper, config.storageKey) nên cột mới thêm sau (vd chi nhánh mới) tự hiện.
  // config: { storageKey, columns: [{ key, label, locked }], defaults: [key hiện mặc định] | null (null = hiện tất cả) }
  // onChange(picker) được gọi sau khi nạp lựa chọn đã lưu và mỗi lần người dùng đổi. Trả về picker:
  //   isVisible(key)
  //   setConfig(config): đổi bộ cột (vd tab khác / thêm cột). Lựa chọn của storageKey đó đã nạp (preload) thì áp ngay,
  //     trả true, KHÔNG gọi onChange (nơi gọi đang vẽ); chưa nạp thì nạp xong mới gọi onChange, trả false
  //   preload(storageKeys): nạp sẵn lựa chọn đã lưu của nhiều bộ cột
  async function initColumnPicker(button, config, onChange) {
    const wrap = document.createElement("span");
    wrap.className = "tool-colpicker";
    button.parentNode.insertBefore(wrap, button);
    wrap.appendChild(button);
    const menu = document.createElement("div");
    menu.className = "tool-colpicker-menu";
    menu.hidden = true;
    wrap.appendChild(menu);
    button.setAttribute("aria-haspopup", "true");
    button.setAttribute("aria-expanded", "false");

    let cfg = config;
    let hidden = new Set();
    const savedCache = {}; // storageKey -> mảng cột đang ẩn đã lưu | null (chưa lưu)
    const isLocked = key => cfg.columns.some(c => c.key === key && c.locked);
    const defaultHidden = () => new Set(cfg.defaults
      ? cfg.columns.filter(c => !c.locked && !cfg.defaults.includes(c.key)).map(c => c.key)
      : []);

    async function fetchSaved(storageKey) {
      if (!(storageKey in savedCache)) savedCache[storageKey] = await StorageHelper.get(storageKey, null);
    }

    function applySaved() {
      const saved = savedCache[cfg.storageKey];
      const keys = new Set(cfg.columns.map(c => c.key));
      hidden = Array.isArray(saved) ? new Set(saved.filter(k => keys.has(k) && !isLocked(k))) : defaultHidden();
      paint();
    }

    const picker = {
      isVisible: key => !hidden.has(key),
      setConfig: (newConfig) => {
        cfg = newConfig;
        if (cfg.storageKey in savedCache) {
          applySaved();
          return true;
        }
        load().then(() => onChange(picker));
        return false;
      },
      preload: storageKeys => Promise.all(storageKeys.map(fetchSaved))
    };

    function paint() {
      const total = cfg.columns.length;
      const shown = cfg.columns.filter(c => !hidden.has(c.key)).length;
      button.innerText = shown === total ? "Cột" : `Cột ${shown}/${total}`;
      button.title = "Chọn cột hiển thị (lưu lại cho lần sau)";
      menu.innerHTML = `<div class="tool-colpicker-head"><span>Cột hiển thị</span><span class="tool-colpicker-actions">` +
        `<button type="button" class="btn-th-action" data-colpicker-all title="Hiện tất cả các cột">Hiện hết</button>` +
        `<button type="button" class="btn-th-action" data-colpicker-reset title="Về bộ cột mặc định của tool">Mặc định</button></span></div>` +
        cfg.columns.map(c => `<label class="tool-colpicker-item${c.locked ? " is-locked" : ""}"${c.locked ? ' title="Cột bắt buộc, luôn hiện"' : ""}>` +
          `<input type="checkbox" data-col-key="${escAttr(c.key)}"${hidden.has(c.key) ? "" : " checked"}${c.locked ? " disabled" : ""}>` +
          `<span>${escHtml(c.label)}</span></label>`).join("");
    }

    async function load() {
      await fetchSaved(cfg.storageKey);
      applySaved();
    }

    function commit() {
      savedCache[cfg.storageKey] = [...hidden];
      StorageHelper.set(cfg.storageKey, [...hidden]);
      paint();
      onChange(picker);
    }

    function close() {
      menu.hidden = true;
      button.setAttribute("aria-expanded", "false");
    }

    button.addEventListener("click", () => {
      menu.hidden = !menu.hidden;
      button.setAttribute("aria-expanded", String(!menu.hidden));
    });
    menu.addEventListener("change", (e) => {
      const key = e.target.dataset.colKey;
      if (!key || isLocked(key)) return;
      if (e.target.checked) hidden.delete(key);
      else hidden.add(key);
      commit();
    });
    // "Hiện hết": bỏ ẩn mọi cột; "Mặc định": về bộ cột mặc định của tool (config.defaults)
    menu.addEventListener("click", (e) => {
      if (e.target.closest("[data-colpicker-all]")) hidden = new Set();
      else if (e.target.closest("[data-colpicker-reset]")) hidden = defaultHidden();
      else return;
      commit();
    });
    // Bấm ra ngoài thì đóng. Dùng composedPath (đường đi lúc bấm) vì bấm Hiện hết / Mặc định vẽ lại menu,
    // nút vừa bấm bị gỡ khỏi trang nên wrap.contains(e.target) sẽ sai và menu tự đóng
    document.addEventListener("click", (e) => {
      if (!menu.hidden && !e.composedPath().includes(wrap)) close();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !menu.hidden) close();
    });

    await load();
    onChange(picker);
    return picker;
  }

  // Ẩn cột của bảng HTML viết sẵn (thead / tbody cố định): CSS nth-child theo vị trí trong columns (đúng thứ tự cột của bảng).
  // Dùng được khi bảng không có ô gộp cột, trừ dòng trống 1 ô colspan (cột 1 phải locked để dòng đó không bị ẩn)
  let hiddenStyleCount = 0;
  function applyHiddenColumns(table, columns, isVisible) {
    if (!table.id) table.id = `toolTable${++hiddenStyleCount}`;
    if (!table._hiddenColumnStyle) {
      table._hiddenColumnStyle = document.createElement("style");
      document.head.appendChild(table._hiddenColumnStyle);
    }
    table._hiddenColumnStyle.textContent = columns
      .map((c, i) => (isVisible(c.key) ? "" : `#${table.id} > thead > tr > :nth-child(${i + 1}), #${table.id} > tbody > tr > :nth-child(${i + 1}) { display: none; }`))
      .join("\n");
  }

  // ---------- Cố định cột đầu (giống Xem > Cố định của Google Sheet) ----------
  // Nút + menu chọn số cột đầu đứng yên khi cuộn ngang (tính theo cột đang hiện, từ cột đầu bảng), nhớ lựa chọn.
  // Vùng cố định không quá 60% bề ngang khung bảng (cửa sổ hẹp thì tự lùi). JS gắn class tool-sticky + left vào th / td
  // (CSS ở tool-base.css); bảng vẽ lại thì gọi apply(), vẽ lại 1 dòng thì applyRow(tr).
  // opts: { button, menu, table, container, columns: [{ key, label, width }], storageKey, defaultCount, isVisible(key) }
  const FREEZE_MAX_RATIO = 0.6;
  async function initFreeze(opts) {
    const { button, menu, table, container, columns, storageKey } = opts;
    const saved = await StorageHelper.get(storageKey, opts.defaultCount ?? 1);
    let count = Number.isInteger(saved) && saved >= 0 ? saved : (opts.defaultCount ?? 1);
    let lefts = new Map();   // chỉ số cột (trong columns) -> left px
    let edge = -1;           // chỉ số cột cố định cuối (có vạch ranh giới)

    const visibleCols = () => columns.map((c, i) => ({ c, i })).filter(x => (opts.isVisible ? opts.isVisible(x.c.key) : true));
    const widthOf = (list, k) => list.slice(0, k).reduce((s, x) => s + x.c.width, 0);
    const limit = () => (container.clientWidth || window.innerWidth) * FREEZE_MAX_RATIO;
    const effective = list => {
      let k = Math.min(count, list.length);
      while (k > 0 && widthOf(list, k) > limit()) k--;
      return k;
    };
    const label = (list, k) => (k === 0 ? "Không có cột nào" : `${k} cột (đến ${list[k - 1].c.label})`);

    function paintCell(cell, ci) {
      if (!cell) return;
      if (lefts.has(ci)) {
        cell.classList.add("tool-sticky");
        cell.classList.toggle("tool-freeze-edge", ci === edge);
        cell.style.left = `${lefts.get(ci)}px`;
      } else if (cell.classList.contains("tool-sticky")) {
        cell.classList.remove("tool-sticky", "tool-freeze-edge");
        cell.style.left = "";
      }
    }
    // Chỉ dòng đủ ô (bỏ dòng trống 1 ô colspan)
    function applyRow(tr) {
      if (!tr || tr.children.length !== columns.length) return;
      columns.forEach((_, ci) => paintCell(tr.children[ci], ci));
    }
    function apply() {
      const list = visibleCols();
      const k = effective(list);
      lefts = new Map(list.slice(0, k).map((x, j) => [x.i, widthOf(list, j)]));
      edge = k ? list[k - 1].i : -1;
      const head = table.querySelector("thead tr");
      if (head) columns.forEach((_, ci) => paintCell(head.children[ci], ci));
      Array.from(table.tBodies[0] ? table.tBodies[0].rows : []).forEach(applyRow);
      button.innerText = k ? `Cố định ${k} cột` : "Cố định";
      button.title = k ? `Đang cố định ${k} cột đầu khi cuộn ngang (đến ${list[k - 1].c.label})` : "Không cố định cột nào";
    }
    function renderMenu() {
      const list = visibleCols();
      const current = effective(list);
      const items = [];
      for (let k = 0; k <= list.length; k++) {
        const tooWide = widthOf(list, k) > limit();
        const picked = k === current;
        items.push(`<button type="button" class="tool-freeze-item${picked ? " is-current" : ""}" data-freeze="${k}" role="menuitemradio" aria-checked="${picked}"` +
          `${tooWide ? ' disabled title="Vùng cố định quá rộng so với cửa sổ"' : ""}>` +
          `<span class="tool-freeze-mark">${picked ? "✓" : ""}</span>${escHtml(label(list, k))}</button>`);
        if (tooWide) break;
      }
      menu.innerHTML = items.join("");
    }
    const close = () => { menu.hidden = true; button.setAttribute("aria-expanded", "false"); };
    button.addEventListener("click", (e) => {
      e.stopPropagation();
      if (menu.hidden) { renderMenu(); menu.hidden = false; button.setAttribute("aria-expanded", "true"); } else close();
    });
    menu.addEventListener("click", (e) => {
      const item = e.target.closest(".tool-freeze-item");
      if (!item || item.disabled) return;
      count = Number(item.dataset.freeze) || 0;
      StorageHelper.set(storageKey, count);
      close();
      apply();
    });
    document.addEventListener("click", (e) => { if (!menu.hidden && !e.target.closest(".tool-freeze")) close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !menu.hidden) close(); });
    // Đổi cỡ cửa sổ làm vùng cố định vượt / hết vượt 60% thì vẽ lại
    let resizeTimer = null;
    window.addEventListener("resize", () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(apply, 150); });
    apply();
    return { apply, applyRow };
  }

  // ---------- Popup chọn dòng để Copy ----------
  // Mọi nút Copy bảng / cột trong Mini Tools mở popup này: "Copy tất cả (N dòng)" hoặc "Copy từ dòng … đến dòng …"
  // (số dòng = cột # của bảng). Bỏ trống "từ dòng" = 1, bỏ trống "đến dòng" = N. Enter = Copy, Esc / ✕ / Hủy / bấm nền = thôi.
  // Trả về Promise<{ from, to } | null> (from, to tính từ 1, gồm cả 2 đầu)
  let copyDialog = null;

  function buildCopyDialog() {
    const el = document.createElement("div");
    el.className = "tool-modal-overlay copy-range-overlay";
    el.hidden = true;
    el.innerHTML = `<div class="tool-modal" role="dialog" aria-modal="true" aria-labelledby="copyRangeTitle">
      <div class="tool-modal-header"><h4 id="copyRangeTitle">Copy</h4>
        <button type="button" class="tool-modal-close" data-copy-cancel aria-label="Đóng">&times;</button></div>
      <label class="copy-range-option"><input type="radio" name="copyRangeMode" value="all" checked>
        <span>Copy tất cả <span class="copy-range-total"></span></span></label>
      <label class="copy-range-option"><input type="radio" name="copyRangeMode" value="range">
        <span>Copy từ dòng</span><input type="number" class="copy-range-input" data-copy-from min="1" step="1">
        <span>đến dòng</span><input type="number" class="copy-range-input" data-copy-to min="1" step="1"></label>
      <div class="copy-range-error"></div>
      <div class="tool-modal-footer">
        <button type="button" class="btn-action" data-copy-cancel>Hủy</button>
        <button type="button" class="btn-action tool-modal-primary" data-copy-ok>Copy</button>
      </div></div>`;
    document.body.appendChild(el);
    return el;
  }

  function pickCopyRange(total, label) {
    if (!copyDialog) copyDialog = buildCopyDialog();
    const el = copyDialog;
    const q = sel => el.querySelector(sel);
    const fromInput = q("[data-copy-from]");
    const toInput = q("[data-copy-to]");
    const errorEl = q(".copy-range-error");
    q("#copyRangeTitle").innerText = label ? `Copy ${label}` : "Copy";
    q(".copy-range-total").innerText = `(${total.toLocaleString("vi-VN")} dòng)`;
    q('input[value="all"]').checked = true;
    [fromInput, toInput].forEach(inp => { inp.value = ""; inp.max = String(total); });
    fromInput.placeholder = "1";
    toInput.placeholder = String(total);
    errorEl.innerText = "";
    el.hidden = false;
    q("[data-copy-ok]").focus();

    return new Promise((resolve) => {
      const close = (result) => {
        el.hidden = true;
        el.removeEventListener("click", onClick);
        el.removeEventListener("keydown", onKey);
        el.removeEventListener("input", onInput);
        resolve(result);
      };
      const submit = () => {
        if (q('input[value="all"]').checked) {
          close({ from: 1, to: total });
          return;
        }
        const read = (inp, fallback) => (inp.value.trim() === "" ? fallback : Number(inp.value));
        const from = read(fromInput, 1);
        const to = read(toInput, total);
        if (![from, to].every(n => Number.isInteger(n) && n >= 1 && n <= total)) {
          errorEl.innerText = `Số dòng phải là số nguyên từ 1 đến ${total.toLocaleString("vi-VN")}`;
          return;
        }
        if (from > to) {
          errorEl.innerText = "\"Từ dòng\" phải nhỏ hơn hoặc bằng \"đến dòng\"";
          return;
        }
        close({ from, to });
      };
      const onClick = (e) => {
        if (e.target === el || e.target.closest("[data-copy-cancel]")) close(null);
        else if (e.target.closest("[data-copy-ok]")) submit();
      };
      const onKey = (e) => {
        if (e.key === "Escape") {
          e.preventDefault();
          close(null);
        } else if (e.key === "Enter") {
          e.preventDefault();
          submit();
        }
      };
      // Gõ số dòng là tự chọn mục "Copy từ dòng … đến dòng …"
      const onInput = (e) => {
        if (e.target.classList.contains("copy-range-input")) q('input[value="range"]').checked = true;
        errorEl.innerText = "";
      };
      el.addEventListener("click", onClick);
      el.addEventListener("keydown", onKey);
      el.addEventListener("input", onInput);
    });
  }

  // Copy danh sách dòng chữ (1 phần tử = 1 dòng bảng) qua popup chọn dòng.
  // Trả về { from, to, count } khi đã copy, null khi người dùng thôi
  async function copyLines(lines, label) {
    const range = await pickCopyRange(lines.length, label);
    if (!range) return null;
    const part = lines.slice(range.from - 1, range.to);
    await copyText(part.join("\n"));
    return { ...range, count: part.length };
  }

  // Câu báo dùng chung sau khi copy: "dòng 3-10 (8 dòng)" hoặc "12 dòng" khi copy tất cả
  function copiedRangeText(result, total) {
    const count = result.count.toLocaleString("vi-VN");
    if (result.from === 1 && result.to === total) return `${count} dòng`;
    return `dòng ${result.from.toLocaleString("vi-VN")}–${result.to.toLocaleString("vi-VN")} (${count} dòng)`;
  }

  // Điều hướng kiểu Excel: Enter / ↓ xuống ô cùng cột, ↑ lên ô trên.
  // Textarea cần data-row và data-col. Ở dòng cuối, onNeedMoreRows(rowIdx) cho tool tự thêm dòng.
  function bindColumnNavigation(tbody, onNeedMoreRows) {
    tbody.addEventListener("keydown", (e) => {
      const ta = e.target;
      if (!ta.classList.contains("excel-cell-textarea")) return;
      const rowIdx = parseInt(ta.getAttribute("data-row"), 10);
      const col = ta.getAttribute("data-col");
      const focusRow = (r) => {
        const cell = tbody.querySelector(`.excel-cell-textarea[data-row="${r}"][data-col="${col}"]`);
        if (cell) {
          cell.focus();
          cell.select();
        }
        return Boolean(cell);
      };

      if ((e.key === "Enter" && !e.shiftKey) || e.key === "ArrowDown") {
        e.preventDefault();
        if (!focusRow(rowIdx + 1) && onNeedMoreRows) {
          onNeedMoreRows(rowIdx);
          focusRow(rowIdx + 1);
        }
      } else if (e.key === "ArrowUp" && rowIdx > 0) {
        e.preventDefault();
        focusRow(rowIdx - 1);
      }
    });
  }

  // Dán nhiều dòng vào 1 ô: trả về mảng dòng (đã chặn dán mặc định), dán 1 dòng thì trả null để trình duyệt tự xử lý
  function readMultilinePaste(e) {
    const text = e.clipboardData ? e.clipboardData.getData("text") : "";
    if (!text || !text.includes("\n")) return null;
    e.preventDefault();
    return text.replace(/\r?\n$/, "").split(/\r?\n/);
  }

  // Nút cần xác nhận (ghi đè / xóa), nút chỉ có icon: bấm lần 1 nút chuyển đỏ (.armed) + toast cảnh báo,
  // bấm lần 2 trong 3 giây mới trả về true; quá 3 giây thì nút trở lại bình thường.
  function confirmByDoubleClick(btn, armedText) {
    const reset = () => {
      clearTimeout(btn._armTimer);
      btn.dataset.armed = "";
      btn.classList.remove("armed");
    };
    if (btn.dataset.armed === "1") {
      reset();
      return true;
    }
    btn.dataset.armed = "1";
    btn.classList.add("armed");
    showToast(`⚠️ ${armedText}`, 3000);
    btn._armTimer = setTimeout(reset, 3000);
    return false;
  }

  // Nút bật/tắt "Ảnh lớn" (chỉ icon images.svg, mặc định BẬT; Bật = viền + icon vàng .active, chú thích ghi trạng thái)
  // + khung ảnh 128x128 neo phía trên dòng đang rê chuột
  // (sát mép trên thì phía dưới), thẳng cột Hình.
  // Cần trong trang: #cursorImagePreview > img#cursorImageTag (KHÔNG đặt src="": src rỗng bắn lỗi ảnh và
  // bộ bắt lỗi ảnh toàn cục trong formatters.js sẽ ẩn thẻ img). Mỗi tr.excel-row có data-img (URL ảnh) và ô .td-thumb.
  function initImagePreview(container, toggleBtn, storageKey) {
    const preview = document.getElementById("cursorImagePreview");
    const previewImg = document.getElementById("cursorImageTag");
    const PREVIEW_SIZE = 128;
    const GAP = 8;
    let enabled = true;
    try {
      enabled = localStorage.getItem(storageKey) !== "false";
    } catch (e) {}

    const paintButton = () => {
      toggleBtn.classList.toggle("active", enabled);
      toggleBtn.innerHTML = iconHtml("images");
      toggleBtn.title = enabled ? "Ảnh lớn: Bật (bấm để tắt)" : "Ảnh lớn: Tắt (bấm để bật)";
      toggleBtn.setAttribute("aria-pressed", String(enabled));
    };
    paintButton();

    toggleBtn.addEventListener("click", () => {
      enabled = !enabled;
      paintButton();
      try {
        localStorage.setItem(storageKey, enabled);
      } catch (e) {}
      if (!enabled) preview.style.display = "none";
      showToast(enabled ? "🖼️ Đã BẬT xem ảnh lớn 128x128 khi rê chuột vào dòng!" : "🖼️ Đã TẮT xem ảnh lớn!");
    });

    container.addEventListener("mousemove", (e) => {
      const row = enabled ? e.target.closest("tr.excel-row") : null;
      const url = row ? row.dataset.img : "";
      if (!url) {
        preview.style.display = "none";
        return;
      }
      if (previewImg.getAttribute("src") !== url) {
        // Ảnh trước bị lỗi thì bộ bắt lỗi toàn cục đã ẩn thẻ img: hiện lại khi đổi sang ảnh mới
        previewImg.style.display = "";
        previewImg.src = url;
      }

      const rowRect = row.getBoundingClientRect();
      const thumbCell = row.querySelector(".td-thumb");
      const thumbRect = thumbCell ? thumbCell.getBoundingClientRect() : rowRect;
      let top = rowRect.top - PREVIEW_SIZE - GAP;
      if (top < 10) top = rowRect.bottom + GAP;
      let left = thumbRect.left + thumbRect.width / 2 - PREVIEW_SIZE / 2;
      left = Math.max(10, Math.min(window.innerWidth - PREVIEW_SIZE - 10, left));

      preview.style.top = top + "px";
      preview.style.left = left + "px";
      preview.style.display = "flex";
    });

    container.addEventListener("mouseleave", () => {
      preview.style.display = "none";
    });
  }

  // HTML ô 2 hàng (CSS .td-stack / .cell-stack / .cell-result trong tool-base.css):
  // trên là textarea nhập (sửa được, data-row + data-col cho điều hướng Excel), dưới là kết quả chỉ xem.
  // tdClass: class riêng của cột (vd căn phải cột số)
  function stackedCellHtml(row, col, value, opts = {}) {
    const { tdClass = "", textareaClass = "", placeholder = "", resultId = "", resultClass = "", resultText = "" } = opts;
    return `<td class="td-edit td-stack${tdClass ? ` ${tdClass}` : ""}"><div class="cell-stack">` +
      `<textarea class="excel-cell-textarea ${textareaClass}" data-row="${row}" data-col="${col}" rows="1" spellcheck="false"${placeholder ? ` placeholder="${escAttr(placeholder)}"` : ""}>${escHtml(value)}</textarea>` +
      `<div class="cell-result ${resultClass}"${resultId ? ` id="${resultId}"` : ""} title="${escAttr(resultText)}">${escHtml(resultText)}</div>` +
      `</div></td>`;
  }

  // Bộ lọc dòng dùng chung, đọc màu các ô kết quả .cell-result đang hiện trên dòng:
  // đỏ = .is-alert, xanh = .is-same, vàng = có giá trị nhưng không xanh không đỏ. Ô rỗng không tính.
  //   all    Tất Cả       mọi dòng (kể cả dòng trống)
  //   ok     Đã Đúng      có kết quả và toàn bộ đều xanh
  //   review Cần Xem Xét  có ít nhất 1 ô vàng
  //   fix    Cần Sửa      có ít nhất 1 ô đỏ
  // (dòng vừa vàng vừa đỏ nằm ở cả Cần Xem Xét lẫn Cần Sửa)
  function rowMatchesFilter(tr, filter) {
    if (filter === "all") return true;
    const results = Array.from(tr.querySelectorAll(".cell-result")).filter(r => r.textContent.trim());
    const hasRed = results.some(r => r.classList.contains("is-alert"));
    const hasGold = results.some(r => !r.classList.contains("is-alert") && !r.classList.contains("is-same"));
    if (filter === "fix") return hasRed;
    if (filter === "review") return hasGold;
    if (filter === "ok") return results.length > 0 && !hasRed && !hasGold;
    return true;
  }

  // Gắn select lọc (value all / ok / review / fix) vào bảng; trả về hàm lọc lại 1 dòng để tool gọi sau khi vẽ lại kết quả
  function initRowFilter(select, tbody) {
    const applyToRow = (tr) => {
      tr.style.display = rowMatchesFilter(tr, select.value) ? "" : "none";
    };
    select.addEventListener("change", () => Array.from(tbody.rows).forEach(applyToRow));
    return applyToRow;
  }

  // Đếm dòng theo đúng 4 mục của bộ lọc, hiện dạng chữ lưới 2×2 trong #rowSummary (.row-summary, tool-base.css):
  // xx Tất Cả | xx Đã Đúng / xx Cần Xem Xét | xx Cần Sửa. Tất Cả = dòng có dữ liệu (ô nhập hoặc ô kết quả có giá trị).
  // Dòng vừa vàng vừa đỏ được đếm ở cả Cần Xem Xét và Cần Sửa, giống bộ lọc.
  function renderRowSummary(el, tbody) {
    const counts = { all: 0, ok: 0, review: 0, fix: 0 };
    Array.from(tbody.rows).forEach(tr => {
      const hasInput = Array.from(tr.querySelectorAll("textarea")).some(t => t.value.trim());
      const hasResult = Array.from(tr.querySelectorAll(".cell-result")).some(r => r.textContent.trim());
      if (!hasInput && !hasResult) return;
      counts.all++;
      ["ok", "review", "fix"].forEach(f => { if (rowMatchesFilter(tr, f)) counts[f]++; });
    });
    const item = (key, label) => `<span class="row-summary-item is-${key}">${counts[key].toLocaleString("vi-VN")} ${label}</span>`;
    el.innerHTML = item("all", "Tất Cả") + item("ok", "Đã Đúng") + item("review", "Cần Xem Xét") + item("fix", "Cần Sửa");
  }

  // HTML ô ảnh thumbnail (rỗng nếu không có ảnh)
  function thumbHtml(url) {
    return url ? `<img src="${escAttr(url)}" class="excel-thumb-img" alt="" loading="lazy">` : "";
  }

  // Kho Nước Hoa: dùng cache panel đang giữ (cachedProducts), chưa có cache thì tải từ Apps Script
  async function loadProducts() {
    const cached = await StorageHelper.get("cachedProducts", []);
    // Sản phẩm theo bảng chữ cái tên như tab Nước Hoa (sortProductsByName, common/formatters.js)
    // Chai chưa có ảnh mà có fragrantica_id: ảnh chai từ Fragrantica (fillProductImages, common/formatters.js)
    if (Array.isArray(cached) && cached.length > 0) return fillProductImages(sortProductsByName(cached));
    const res = await fetch(`${PRODUCTS_API_URL}?t=${Date.now()}`);
    const data = await res.json();
    const list = Array.isArray(data) ? fillProductImages(sortProductsByName(data)) : [];
    if (list.length > 0) await StorageHelper.set("cachedProducts", list);
    return list;
  }

  // Dữ liệu tab Nhập (chỉ khi Admin đang đăng nhập): dùng cache cachedImportData, chưa có thì tải từ Apps Script
  async function loadImportRows() {
    const isAdmin = await StorageHelper.get("isAdminLoggedIn", false);
    if (!isAdmin) return [];
    const cached = await StorageHelper.get("cachedImportData", []);
    if (Array.isArray(cached) && cached.length > 0) return cached;
    const res = await fetch(`${IMPORT_API_URL}?t=${Date.now()}`);
    const data = await res.json();
    const items = Array.isArray(data.items) ? data.items : [];
    if (items.length > 0) await StorageHelper.set("cachedImportData", items);
    if (data.lists) await StorageHelper.set("cachedImportLists", data.lists);
    return items;
  }

  // ---------- Bảng dán từ Google Sheet / Excel ----------
  // So tên cột: bỏ khoảng trắng thừa, không phân biệt hoa thường, gom 2 cách gõ dấu (dựng sẵn / tổ hợp)
  function headerKey(text) {
    return String(text || "").normalize("NFC").replace(/\s+/g, " ").trim().toLowerCase();
  }

  // Tách văn bản dán thành lưới ô: Tab = sang ô, xuống dòng = sang dòng.
  // Ô bắt đầu bằng " là ô trong ngoặc kép (có thể chứa Tab / xuống dòng, "" = 1 dấu ")
  function parseTsv(text) {
    const s = String(text || "").replace(/\r\n?/g, "\n");
    const grid = [];
    let row = [];
    let cell = "";
    let inQuotes = false;
    let atCellStart = true;
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (inQuotes) {
        if (ch !== '"') {
          cell += ch;
        } else if (s[i + 1] === '"') {
          cell += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else if (ch === '"' && atCellStart) {
        inQuotes = true;
        atCellStart = false;
      } else if (ch === "\t") {
        row.push(cell);
        cell = "";
        atCellStart = true;
      } else if (ch === "\n") {
        row.push(cell);
        grid.push(row);
        row = [];
        cell = "";
        atCellStart = true;
      } else {
        cell += ch;
        atCellStart = false;
      }
    }
    if (cell !== "" || row.length > 0) {
      row.push(cell);
      grid.push(row);
    }
    return grid;
  }

  // Đọc bảng dán có dòng tiêu đề (dòng đầu tiên có ô trùng tên requiredColumn; các dòng phía trên bỏ qua).
  // Cột nhận theo TÊN tiêu đề, xếp lại đúng thứ tự columns; cột thừa bỏ qua, cột thiếu để trống. Bỏ dòng trống hoàn toàn.
  // opts.trim: cắt khoảng trắng 2 đầu mỗi ô. Trả về { error: "" | "empty" | "no-header", rows, missing (tên cột thiếu) }
  function parseHeaderTable(text, columns, requiredColumn, opts = {}) {
    if (!String(text || "").trim()) return { error: "empty", rows: [], missing: [] };
    const grid = parseTsv(text);
    const requiredKey = headerKey(requiredColumn);
    const headerIdx = grid.findIndex(r => r.some(c => headerKey(c) === requiredKey));
    if (headerIdx < 0) return { error: "no-header", rows: [], missing: [] };

    const header = grid[headerIdx].map(headerKey);
    const colIndex = columns.map(name => header.indexOf(headerKey(name)));
    const missing = columns.filter((_, i) => colIndex[i] < 0);
    const rows = [];
    for (let r = headerIdx + 1; r < grid.length; r++) {
      const src = grid[r];
      const values = colIndex.map(ci => {
        const v = ci < 0 || src[ci] === undefined ? "" : src[ci];
        return opts.trim ? v.trim() : v;
      });
      if (values.some(v => v.trim())) rows.push(values);
    }
    return { error: "", rows, missing };
  }

  // Ghi bảng ra dạng dán được vào Google Sheet / Excel: dòng tiêu đề columns + rows, Tab giữa ô,
  // ô có Tab / xuống dòng / dấu " thì bọc ngoặc kép ("" = 1 dấu "). Đọc lại được bằng parseHeaderTable
  function toTsv(columns, rows) {
    const cell = v => (/[\t\n\r"]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
    return [columns, ...rows].map(r => r.map(v => cell(String(v))).join("\t")).join("\n");
  }

  // Badge trạng thái kho trên header (.db-status-badge > .status-dot + text)
  function setDbStatus(badgeEl, textEl, isReady, text) {
    badgeEl.querySelector(".status-dot").classList.toggle("ready", isReady);
    textEl.innerText = text;
  }

  return {
    initThemeToggle,
    showToast,
    copyText,
    pickCopyRange,
    copyLines,
    copiedRangeText,
    initColumnPicker,
    applyHiddenColumns,
    initFreeze,
    bindColumnNavigation,
    readMultilinePaste,
    confirmByDoubleClick,
    initImagePreview,
    initRowFilter,
    rowMatchesFilter,
    renderRowSummary,
    thumbHtml,
    stackedCellHtml,
    iconHtml,
    loadProducts,
    loadImportRows,
    setDbStatus,
    parseTsv,
    parseHeaderTable,
    toTsv
  };
})();
