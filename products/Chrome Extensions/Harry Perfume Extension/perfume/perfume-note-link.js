/**
 * PERFUME-NOTE-LINK.JS - Tên note trong phần Hương của trang chi tiết nước hoa (tab Nước Hoa)
 * - 4 dòng Hương chính / đầu / giữa / cuối (huongchinh / huongdau / huonggiua / huongcuoi, tên tiếng Việt cách nhau
 *   dấu phẩy) ghép với ID note của chai (main_note_id / top_notes_id / middle_notes_id / base_notes_id, tab Master Data,
 *   Get Data của .Tìm ID Fragrantica). Ghép THEO VỊ TRÍ (tên thứ n <-> ID thứ n; Hương chính có thể ít tên hơn ID, vẫn
 *   cùng thứ tự vote). Số tên nhiều hơn số ID (lệch) thì dò tên trong tab Note Hương, chỉ trong các ID của dòng đó;
 *   không ra thì tên đó để chữ thường
 * - Rê chuột vào tên: ảnh note hiện đè đúng ô ảnh Fragrantica bên phải ảnh chính (#prodFragImg), không đẩy giao diện;
 *   rời chuột thì ẩn. Ảnh: note_img của tab Note Hương, không có thì t.<ID>.jpg, lỗi thì m.<ID>.jpg
 * - Bấm tên: sang tab Note Hương mở preview note đó (NotesPreview.open, Trở về quay lại chai này). Note chưa có trong
 *   tab Note Hương thì mở trang note trên Fragrantica ở tab mới
 * - showDetail (perfume-preview.js) gọi PerfumeNoteLinks.apply(prod) sau khi vẽ 4 dòng Hương
 */
(function () {
  const LAYERS = [
    { val: "scentMain", text: "huongchinh", ids: "main_note_id" },
    { val: "scentTop", text: "huongdau", ids: "top_notes_id" },
    { val: "scentMiddle", text: "huonggiua", ids: "middle_notes_id" },
    { val: "scentBase", text: "huongcuoi", ids: "base_notes_id" }
  ];
  const IMG_BASE = "https://fimgs.net/mdimg/sastojci/";
  const noteUrl = id => `https://www.fragrantica.com/notes/x-${id}.html`;
  const idList = v => String(v || "").split(/[^\d]+/).filter(x => x && x !== "0");
  const nameList = v => String(v || "").split(/[,;\n]/).map(s => s.trim()).filter(Boolean);
  const findNote = id => (window.NotesTab ? window.NotesTab.findNote(id) : null);

  let box = null;      // khung ảnh note lúc rê chuột (đè chỗ #prodFragImg)
  let boxImg = null;
  let boxName = null;
  let hoverId = "";
  let currentProd = null;

  // Tên thứ i -> ID: số tên <= số ID thì theo vị trí; nhiều hơn (lệch) thì dò tên trong tab Note Hương (chỉ các ID dòng đó)
  function pairIds(names, ids) {
    if (!ids.length) return names.map(() => "");
    if (names.length <= ids.length) return names.map((_, i) => ids[i]);
    return names.map(nm => {
      const n = window.NotesTab ? window.NotesTab.findByName(nm, ids) : null;
      return n ? n.note_id : "";
    });
  }

  function apply(prod) {
    currentProd = prod;
    hideBox();
    LAYERS.forEach(layer => {
      const valEl = document.getElementById(layer.val);
      const raw = cleanString(prod && prod[layer.text]);
      if (!valEl || !raw || raw === "-") return;
      const names = nameList(raw);
      const ids = pairIds(names, idList(prod[layer.ids]));
      valEl.innerHTML = names.map((nm, i) => (ids[i]
        ? `<span class="scent-note-link" data-note-id="${escAttr(ids[i])}" data-note-name="${escAttr(nm)}">${escHtml(nm)}</span>`
        : escHtml(nm))).join(", ");
    });
  }

  function ensureBox() {
    if (box) return box;
    const col = document.querySelector("#detailView .product-img-col");
    if (!col) return null;
    box = document.createElement("div");
    box.className = "scent-note-hover";
    box.hidden = true;
    box.innerHTML = `<img alt="" draggable="false"><div class="scent-note-hover-name"></div>`;
    boxImg = box.querySelector("img");
    boxName = box.querySelector(".scent-note-hover-name");
    // t.<ID> lỗi -> m.<ID>; m cũng lỗi -> ẩn khung
    boxImg.addEventListener("error", () => {
      const src = boxImg.getAttribute("src") || "";
      if (hoverId && !src.includes(`/m.${hoverId}.`)) boxImg.src = `${IMG_BASE}m.${hoverId}.jpg`;
      else box.hidden = true;
    });
    col.appendChild(box);
    return box;
  }

  function showBox(id, name) {
    if (!ensureBox()) return;
    hoverId = id;
    const note = findNote(id);
    boxImg.src = (note && note._img) || `${IMG_BASE}t.${id}.jpg`;
    boxName.textContent = name;
    // Đè đúng ô ảnh Fragrantica (#prodFragImg, bên phải ảnh chính, cùng kích thước); chai không có ảnh Fragrantica thì
    // đặt ở chỗ ảnh đó sẽ nằm (ngay bên phải ảnh chính, 100×100). Không đẩy nội dung (position: absolute)
    const main = document.getElementById("prodImgContainer");
    const frag = document.getElementById("prodFragImg");
    // Ảnh Fragrantica chưa tải xong (ô chỉ còn viền ~2px) thì coi như chưa có, dùng khung 100×100
    const fragShown = frag && frag.offsetParent !== null && frag.offsetWidth >= 40;
    if (fragShown) {
      box.style.left = `${frag.offsetLeft}px`;
      box.style.top = `${frag.offsetTop}px`;
      box.style.width = `${frag.offsetWidth}px`;
      box.style.height = `${frag.offsetHeight}px`;
    } else {
      box.style.left = main ? `${main.offsetLeft + main.offsetWidth + 8}px` : "0px";
      box.style.top = main ? `${main.offsetTop}px` : "0px";
      box.style.width = "100px";
      box.style.height = main ? `${main.offsetHeight}px` : "100px";
    }
    box.hidden = false;
  }

  function hideBox() {
    hoverId = "";
    if (box) box.hidden = true;
  }

  function openNote(id) {
    const note = findNote(id);
    if (!note || !window.NotesPreview) {
      window.open(noteUrl(id), "_blank", "noopener");
      return;
    }
    const wrap = document.querySelector(".perfume-scroll-wrapper");
    const from = { prod: currentProd, scrollTop: wrap ? wrap.scrollTop : 0 };
    const tabNotes = document.getElementById("tabNotes");
    if (tabNotes) tabNotes.click();
    window.NotesPreview.open(note, { fromPerfume: from });
  }

  function init() {
    const info = document.querySelector("#detailView .product-scent-info");
    if (!info) return;
    info.addEventListener("mouseover", (e) => {
      const el = e.target.closest(".scent-note-link");
      if (el) showBox(el.dataset.noteId, el.dataset.noteName);
    });
    info.addEventListener("mouseout", (e) => {
      const el = e.target.closest(".scent-note-link");
      if (el && !(e.relatedTarget && el.contains(e.relatedTarget))) hideBox();
    });
    info.addEventListener("click", (e) => {
      const el = e.target.closest(".scent-note-link");
      if (!el) return;
      e.stopPropagation();
      hideBox();
      openNote(el.dataset.noteId);
    });
  }

  window.PerfumeNoteLinks = { apply };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
