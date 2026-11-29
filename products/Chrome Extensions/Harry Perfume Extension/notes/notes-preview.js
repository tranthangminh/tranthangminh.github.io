/**
 * NOTES-PREVIEW.JS - Trang preview 1 note trong tab "Note Hương" (danh sách note ở notes/notes-tab.js)
 * - Mở: bấm 1 dòng note (NotesPreview.open(note)). Nút "← Trở về" (kiểu nút của tab Nước Hoa) về lại danh sách.
 *   Ô tìm note vẫn hiện (sắp xếp / nhóm ẩn): gõ tìm thì đóng preview, ra danh sách note đã lọc (như tab Nước Hoa)
 * - Thẻ đầu layout riêng (notes-preview.css): chip nhóm (+ icon Fragrantica mở trang note) · "Tên Việt (Tên Anh)" ·
 *   "Tên khác: ..." · tối đa 3 ảnh căn giữa (theo note_img, bấm xem lớn bằng openImgViewer) · chip ID /
 *   Shop có
 * - "Nước hoa có note này": note_perfume_id_available (ID Fragrantica) ghép với fragrantica_id của tab Nước Hoa
 *   (allProducts), 1 ID khớp nhiều chai thì hiện hết. Xếp: chai còn hàng (tổng tồn kho > 0) trước, rồi A-Z tên chai.
 *   Hiện thành LƯỚI Ô VUÔNG ~100px (ảnh + tên 2 dòng, số cột tăng theo bề ngang panel); rê chuột vào ô -> khung đáy
 *   #npFooter (như "Xem gần đây" bên Nước Hoa) hiện thẻ đầy đủ = buildProductCard của tab Nước Hoa + 4 nhãn vị trí,
 *   rời chuột là ẩn. Ẩn / hiện giá theo nút giá của tab Nước Hoa
 * - Vị trí note trong từng chai (note_perfume_id_available_where, ghép sẵn ở NotesTab: _where[id] = [1..4]): nhãn
 *   Chính / Đầu / Giữa / Cuối trong thẻ ở khung đáy (luôn đủ 4, vị trí không có thì xám mờ) + hàng lọc vị trí 5 nút chia đều
 *   1 hàng, số chai ở dòng dưới (mở note khác thì về Tất cả)
 * - Bấm 1 chai: sang tab Nước Hoa mở trang chi tiết (showDetail); nút Trở về ở đó quay lại đúng preview note này
 * - note_perfume_id (nước hoa phổ biến cả chai shop chưa có) chưa dùng
 */
(function () {
  let els = null;
  let current = null;        // note đang xem (object của NotesTab, có _imgs / _available / _where / _count)
  let returnTo = null;       // { name } chai mở từ preview -> nút Trở về tab Nước Hoa quay lại preview
  let posFilter = 0;         // lọc vị trí note trong chai: 0 tất cả, 4 chính, 1 đầu, 2 giữa, 3 cuối
  let fromPerfume = null;    // { prod, scrollTop } preview mở từ tên note trong trang chi tiết chai -> Trở về quay lại chai đó
  let gridList = [];         // các chai đang vẽ trong lưới (theo thứ tự ô)
  let footerProd = null;     // chai đang hiện ở khung đáy (đang / vừa rê chuột)

  const fragranticaNoteUrl = id => `https://www.fragrantica.com/notes/x-${id}.html`;
  // Vị trí note trong chai (note_perfume_id_available_where): 1 top, 2 middle, 3 base, 4 main. Thứ tự hiện: chính, đầu, giữa, cuối
  const POSITIONS = [[4, "Chính"], [1, "Đầu"], [2, "Giữa"], [3, "Cuối"]];
  const posOf = prod => (current && current._where[cleanString(prod.fragrantica_id)]) || [];
  const COLLATOR = typeof PRODUCT_NAME_COLLATOR !== "undefined" ? PRODUCT_NAME_COLLATOR : new Intl.Collator("vi", { sensitivity: "base", numeric: true });
  const inStock = prod => {
    if (typeof getProductTotalStock !== "function") return false;
    const s = getProductTotalStock(prod);
    return Boolean(s && s.hasValid && s.total > 0);
  };

  // Chai tab Nước Hoa có fragrantica_id nằm trong danh sách ID; xếp còn hàng trước, rồi A-Z tên chai
  function matchProducts(ids) {
    const list = typeof allProducts !== "undefined" && Array.isArray(allProducts) ? allProducts : [];
    const want = new Set(ids);
    const out = list.filter(p => want.has(cleanString(p && p.fragrantica_id)));
    const stock = new Map(out.map(p => [p, inStock(p)]));
    out.sort((a, b) => (stock.get(b) - stock.get(a)) || COLLATOR.compare(cleanString(a.name), cleanString(b.name)));
    return { products: out, loaded: list.length > 0 };
  }

  function setChip(el, text) {
    el.textContent = text;
    el.style.display = text ? "" : "none";
  }

  function renderHeader(n, products) {
    setChip(els.category, n.note_categories);
    els.frag.href = fragranticaNoteUrl(n.note_id);
    els.name.textContent = n.note_name_VN && n.note_name_EN ? `${n.note_name_VN} (${n.note_name_EN})` : (n.note_name_VN || n.note_name_EN);
    els.other.textContent = n.note_name_EN_other ? `Tên khác: ${n.note_name_EN_other}` : "";
    els.other.style.display = n.note_name_EN_other ? "" : "none";
    els.imgs.innerHTML = n._imgs.map((url, i) =>
      `<button type="button" class="np-img" data-i="${i}" title="Ảnh note - click để xem lớn"><img src="${escAttr(url)}" alt="" draggable="false"></button>`).join("");
    setChip(els.id, `ID: ${n.note_id}`);
    setChip(els.available, `Shop có: ${products.length.toLocaleString("vi-VN")} chai`);
    els.available.classList.toggle("np-chip-zero", products.length === 0);
  }

  function render() {
    if (!els || !current) return;
    const n = current;
    const { products, loaded } = matchProducts(n._available);
    renderHeader(n, products);

    // Hàng lọc vị trí: Tất cả + 4 vị trí, 5 nút chia đều 1 hàng, chữ dòng trên / số chai dòng dưới (0 chai thì mờ, không bấm được)
    const countAt = code => products.filter(p => posOf(p).includes(code)).length;
    if (posFilter && !countAt(posFilter)) posFilter = 0;
    const shown = posFilter ? products.filter(p => posOf(p).includes(posFilter)) : products;
    els.posFilter.style.display = products.length ? "" : "none";
    els.posFilter.innerHTML = [[0, "Tất cả", products.length], ...POSITIONS.map(([c, label]) => [c, label, countAt(c)])]
      .map(([c, label, cnt]) => `<button type="button" class="np-pos-btn${c === posFilter ? " active" : ""}" data-pos="${c}"` +
        `${cnt ? "" : " disabled"}><span class="np-pos-btn-label">${label}</span><span class="np-pos-btn-count">${cnt.toLocaleString("vi-VN")}</span></button>`).join("");

    els.title.textContent = `Nước hoa có note này (${shown.length.toLocaleString("vi-VN")})`;
    els.grid.innerHTML = "";
    gridList = shown;
    // Vẽ lại lưới (đổi lọc / tải lại): ô cũ mất, ẩn khung đáy tới khi rê lại
    clearTimeout(hideTimer);
    footerProd = null;
    renderFooter();
    if (!products.length) {
      els.grid.innerHTML = `<div class="nh-empty np-empty">${!loaded ? "Đang tải danh sách nước hoa..." :
        n._available.length ? "Chưa khớp được chai nào trong tab Nước Hoa (kiểm tra cột fragrantica_id)." :
          "Shop chưa có nước hoa nào có note này."}</div>`;
      return;
    }
    // Lưới ô vuông (ảnh + tên), bấm ô mở chi tiết chai; rê chuột -> khung đáy hiện thẻ đầy đủ
    els.grid.innerHTML = shown.map((p, i) => tileHtml(p, i)).join("");
  }

  // 1 ô vuông: ảnh chai (prod.img, đã có ảnh dự phòng Fragrantica - fillProductImages) + tên tối đa 2 dòng. Trong ảnh:
  // góc phải trên = số tồn kho "📦N" (xanh / 0 đỏ, chai không có số tồn thì không hiện); sát mép dưới = 4 chấm vị trí
  // note Chính | Đầu · Giữa · Cuối (1 màu vàng, có = sáng, không = tối; vạch dọc nhỏ ngăn Chính với 3 chấm còn lại)
  function tileHtml(p, i) {
    const name = cleanString(p.name);
    const img = cleanString(p.img);
    const imgTag = img && img !== "-" && img.startsWith("http")
      ? `<img src="${escAttr(img)}" class="np-tile-img" alt="" loading="lazy" draggable="false">`
      : `<img src="svg/logo.svg" class="np-tile-img np-tile-placeholder" alt="" draggable="false">`;
    const st = typeof getProductTotalStock === "function" ? getProductTotalStock(p) : null;
    const stock = st && st.hasValid ? `<span class="np-tile-stock${st.total === 0 ? " is-zero" : ""}">📦${st.total}</span>` : "";
    const codes = posOf(p);
    const dot = ([c, label]) => `<span class="np-dot${codes.includes(c) ? " is-on" : ""}" title="${label}"></span>`;
    const dots = `<span class="np-dots">${dot(POSITIONS[0])}<span class="np-dots-sep"></span>${POSITIONS.slice(1).map(dot).join("")}</span>`;
    return `<button type="button" class="np-tile" data-i="${i}" title="${escAttr(name)}"><span class="np-tile-media">${imgTag}${stock}${dots}</span>` +
      `<span class="np-tile-name">${escHtml(name)}</span></button>`;
  }

  // Khung đáy (#npFooter, vị trí như "Xem gần đây" bên Nước Hoa): thẻ đầy đủ (buildProductCard + 4 nhãn vị trí) của chai
  // ĐANG rê chuột; rời chuột là ẩn. Khung đè lên đáy vùng lưới (position: absolute, pointer-events: none -> chuột đi
  // xuyên, lưới không co giãn nên không nháy); ô đang rê nằm dưới chỗ khung che thì khung chuyển lên đầu vùng lưới
  function renderFooter() {
    if (!els || !els.footer) return;
    const visible = Boolean(current) && Boolean(footerProd);
    els.footer.style.display = visible ? "" : "none";
    if (!visible) {
      els.footer.innerHTML = "";
      return;
    }
    // Ẩn / hiện giá theo nút giá của tab Nước Hoa
    const sr = document.getElementById("searchResult");
    els.footer.classList.toggle("prices-hidden", Boolean(sr && sr.classList.contains("prices-hidden")));
    els.footer.innerHTML = "";
    els.footer.appendChild(withPositions(buildProductCard(footerProd, openPerfume), posOf(footerProd)));
    placeFooter();
  }

  // Đáy vùng lưới (mặc định); ô đang rê bị khung che quá 1/3 chiều cao thì đặt khung ở đầu vùng lưới
  function placeFooter() {
    const tile = els.grid.querySelector(".np-tile.is-hover");
    const pane = els.pane.getBoundingClientRect();
    const area = els.scroll.getBoundingClientRect();
    const h = els.footer.offsetHeight;
    const tr = tile ? tile.getBoundingClientRect() : null;
    const covered = tr && tr.bottom - (area.bottom - h) > tr.height / 3;
    els.footer.classList.toggle("np-footer-top", Boolean(covered));
    els.footer.style.top = covered ? `${Math.round(area.top - pane.top)}px` : "";
  }

  let hideTimer = 0;
  function hoverTile(i) {
    clearTimeout(hideTimer);
    const p = gridList[i];
    if (!p || (footerProd && footerProd.name === p.name)) return;
    footerProd = p;
    els.grid.querySelectorAll(".np-tile.is-hover").forEach(t => t.classList.remove("is-hover"));
    const tile = els.grid.querySelector(`.np-tile[data-i="${i}"]`);
    if (tile) tile.classList.add("is-hover");
    renderFooter();
  }

  // Rời ô: ẩn khung sau 120ms (chuyển sang ô bên cạnh qua khe hở thì không nháy tắt / bật)
  function leaveTiles() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      footerProd = null;
      els.grid.querySelectorAll(".np-tile.is-hover").forEach(t => t.classList.remove("is-hover"));
      renderFooter();
    }, 120);
  }

  // Nhãn vị trí note dưới tên chai (chỉ thẻ bên Note Hương): luôn đủ 4 nhãn Chính / Đầu / Giữa / Cuối, vị trí chai không
  // có thì xám mờ (.np-pos-off, như thẻ Mùa / Giờ) - chai không có dữ liệu vị trí thì cả 4 mờ, thẻ chai nào cũng cao bằng
  // nhau. Chèn vào .item-text để đứng chung cột với tên ở cả 2 kiểu thẻ (có / không bảng giá)
  function withPositions(card, codes) {
    const text = card.querySelector(".item-text");
    if (!text) return card;
    const box = document.createElement("span");
    box.className = "np-pos";
    box.innerHTML = POSITIONS.map(([c, label]) => `<span class="np-pos-tag np-pos-${c}${codes.includes(c) ? "" : " np-pos-off"}"` +
      `${codes.includes(c) ? "" : ' title="Note này không nằm ở vị trí này trong chai"'}>${label}</span>`).join("");
    text.appendChild(box);
    return card;
  }

  function show(open) {
    els.pane.classList.toggle("np-open", open);
    els.view.style.display = open ? "" : "none";
    els.listView.style.display = open ? "none" : "";
    els.back.style.display = open ? "flex" : "none";
    els.scroll.scrollTop = 0;
    renderFooter();
  }

  // opts.fromPerfume = { prod, scrollTop }: mở từ tên note trong trang chi tiết chai (perfume/perfume-note-link.js)
  function open(note, opts) {
    if (!els || !note) return;
    current = note;
    posFilter = 0;
    footerProd = null;
    fromPerfume = (opts && opts.fromPerfume) || null;
    render();
    show(true);
  }

  function close() {
    if (!els) return;
    current = null;
    fromPerfume = null;
    footerProd = null;
    gridList = [];
    show(false);
  }

  // Nút Trở về của preview: mở từ trang chi tiết chai thì quay lại đúng chai đó (giữ vị trí cuộn), không thì về danh sách note
  function back() {
    const from = fromPerfume;
    close();
    if (!from) return;
    const tabPerfumeBtn = document.getElementById("tabPerfume");
    if (tabPerfumeBtn) tabPerfumeBtn.click();
    const dv = document.getElementById("detailView");
    const showing = dv && dv.style.display !== "none" && typeof currentProduct !== "undefined" && currentProduct && currentProduct.name === from.prod.name;
    const restoreScroll = () => { const w = document.querySelector(".perfume-scroll-wrapper"); if (w) w.scrollTop = from.scrollTop || 0; };
    if (showing) restoreScroll();
    else Promise.resolve(showDetail(from.prod)).then(restoreScroll);
  }

  // Bấm 1 chai: sang tab Nước Hoa mở trang chi tiết, nhớ để nút Trở về quay lại preview
  function openPerfume(prod) {
    const tabPerfumeBtn = document.getElementById("tabPerfume");
    if (tabPerfumeBtn) tabPerfumeBtn.click();
    returnTo = { name: prod.name };
    showDetail(prod);
  }

  function init() {
    const $ = id => document.getElementById(id);
    if (!$("notesPreview")) return;
    els = {
      pane: $("paneNotes"), view: $("notesPreview"), listView: $("notesListView"), back: $("btnNotesBack"),
      scroll: $("paneNotes").querySelector(".nh-scroll"),
      category: $("npCategory"), frag: $("npFragrantica"), name: $("npName"), other: $("npOther"), imgs: $("npImgs"),
      id: $("npId"), available: $("npAvailable"),
      title: $("npPerfumeTitle"), posFilter: $("npPosFilter"), grid: $("npPerfumes"), footer: $("npFooter")
    };
    els.back.addEventListener("click", back);
    // Lưới ô vuông: rê chuột -> khung đáy; bấm ô -> mở chi tiết chai (như bấm thẻ trước đây)
    els.grid.addEventListener("mouseover", (e) => {
      const tile = e.target.closest(".np-tile");
      if (tile) hoverTile(Number(tile.dataset.i));
    });
    els.grid.addEventListener("mouseout", (e) => {
      const from = e.target.closest(".np-tile");
      const to = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest(".np-tile") : null;
      if (from && from !== to) leaveTiles();
    });
    // Cuộn lưới thì ẩn khung (ô dưới con trỏ đổi), rê lại sẽ hiện
    els.scroll.addEventListener("scroll", () => { if (footerProd) leaveTiles(); }, { passive: true });
    els.grid.addEventListener("click", (e) => {
      const tile = e.target.closest(".np-tile");
      const p = tile && gridList[Number(tile.dataset.i)];
      if (p) openPerfume(p);
    });
    els.posFilter.addEventListener("click", (e) => {
      const btn = e.target.closest(".np-pos-btn");
      if (!btn || btn.disabled) return;
      posFilter = Number(btn.dataset.pos) || 0;
      render();
    });
    els.imgs.addEventListener("click", (e) => {
      const btn = e.target.closest(".np-img");
      if (btn && current && typeof openImgViewer === "function") openImgViewer(current._imgs[Number(btn.dataset.i)]);
    });
    // Ảnh lỗi (Fragrantica không có ảnh đó) -> bỏ ô ảnh đó
    els.imgs.addEventListener("error", (e) => {
      const btn = e.target.tagName === "IMG" && e.target.closest(".np-img");
      if (btn) btn.style.display = "none";
    }, true);

    // Nút Trở về của tab Nước Hoa (perfume-search.js đã đưa tab đó về danh sách trước): chai đang xem mở từ preview
    // note -> quay lại tab Note Hương (preview vẫn mở). Mở chai khác (vd Mùi tương tự) thì về danh sách Nước Hoa như cũ
    const btnBackPerfume = $("btnBack");
    if (btnBackPerfume) {
      btnBackPerfume.addEventListener("click", () => {
        const back = returnTo && typeof currentProduct !== "undefined" && currentProduct && currentProduct.name === returnTo.name;
        returnTo = null;
        if (back && current) { const t = $("tabNotes"); if (t) t.click(); }
      });
    }
    // Bấm tab khác bằng tay: bỏ nhớ quay lại
    document.querySelectorAll(".tab-btn").forEach(btn => btn.addEventListener("click", (e) => {
      if (e.isTrusted) returnTo = null;
    }));
  }

  window.NotesPreview = {
    open,
    close,
    isOpen: () => Boolean(current),
    // Vẽ lại (dữ liệu note / Nước Hoa / ẩn giá có thể đã đổi); note không còn thì về danh sách
    refresh: () => {
      if (!current) return;
      const fresh = window.NotesTab && window.NotesTab.findNote(current.note_id);
      if (!fresh) { close(); return; }
      current = fresh;
      render();
    }
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
