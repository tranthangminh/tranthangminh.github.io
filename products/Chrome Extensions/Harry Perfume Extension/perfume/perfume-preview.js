// Cấu hình DOM Chi Tiết Sản Phẩm (Perfume Preview / Detail View)
const prodName = document.getElementById("prodName");
const prodMetaCountry = document.getElementById("prodMetaCountry");
const prodMetaYear = document.getElementById("prodMetaYear");
const prodImgContainer = document.getElementById("prodImgContainer");
const prodMetaTonKho = document.getElementById("prodMetaTonKho");
const prodFragrantica = document.getElementById("prodFragrantica");
const prodFragImg = document.getElementById("prodFragImg");

// ---------- Ảnh Fragrantica dưới ảnh chính + khung xem ảnh lớn ----------
const imgViewer = document.getElementById("imgViewer");
const imgViewerImg = document.getElementById("imgViewerImg");
let imgViewerUrl = "";

function openImgViewer(url) {
  if (!imgViewer || !url) return;
  imgViewerUrl = url;
  imgViewerImg.src = url;
  imgViewer.style.display = "flex";
}

function closeImgViewer() {
  if (!imgViewer) return;
  imgViewer.style.display = "none";
  imgViewerImg.removeAttribute("src");
  imgViewerUrl = "";
}

if (imgViewer) {
  // Click ra ngoài ảnh và 2 nút (nền mờ, khoảng trống quanh ảnh) -> ẩn
  imgViewer.addEventListener("click", (e) => {
    if (e.target.closest(".img-viewer-img, .img-viewer-actions")) return;
    closeImgViewer();
  });
  document.getElementById("btnImgViewerClose").addEventListener("click", closeImgViewer);
  document.getElementById("btnImgViewerCopy").addEventListener("click", () => { if (imgViewerUrl) copyImage(imgViewerUrl); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && imgViewer.style.display !== "none") closeImgViewer();
  });
}

if (prodFragImg) {
  const fragImgEl = prodFragImg.querySelector("img");
  // Ảnh lỗi (Fragrantica chưa có ảnh cho ID này) -> ẩn
  fragImgEl.addEventListener("error", () => { prodFragImg.style.display = "none"; });
  prodFragImg.addEventListener("click", () => openImgViewer(fragImgEl.getAttribute("src")));
}

// Chỉ hiện khi sản phẩm có fragrantica_id
function showFragranticaImg(prod) {
  if (!prodFragImg) return;
  const url = getFragranticaImgUrl(prod);
  const fragImgEl = prodFragImg.querySelector("img");
  if (!url) {
    prodFragImg.style.display = "none";
    fragImgEl.removeAttribute("src");
    return;
  }
  prodFragImg.style.display = "";
  fragImgEl.src = url;
}

const scentMain = document.getElementById("scentMain");
const scentTop = document.getElementById("scentTop");
const scentMiddle = document.getElementById("scentMiddle");
const scentBase = document.getElementById("scentBase");

const rowScentMain = document.getElementById("rowScentMain");
const rowScentTop = document.getElementById("rowScentTop");
const rowScentMiddle = document.getElementById("rowScentMiddle");
const rowScentBase = document.getElementById("rowScentBase");

// Click tiêu đề tên sản phẩm -> copy tên (prod.name, không kèm icon giới tính / tên rút gọn).
// Đang bôi đen 1 đoạn trong tiêu đề thì không copy đè, để copy tay phần đã chọn.
if (prodName) {
  prodName.title = "Click để copy tên";
  prodName.addEventListener("click", () => {
    const sel = window.getSelection();
    if (sel && !sel.isCollapsed && prodName.contains(sel.anchorNode)) return;
    if (!currentProduct) return;
    copyText(cleanString(currentProduct.name), "tên sản phẩm");
  });
}

// Tên chai luôn 1 dòng: bắt đầu cỡ 15px, không vừa bề ngang thì giảm dần 0,5px tới 10px; vẫn không vừa thì CSS cắt "…"
// (rê chuột xem đủ). Đo lại khi mở chai khác và khi bề ngang khung tên đổi (kéo panel rộng / hẹp, ResizeObserver);
// khung đang ẩn (bề ngang 0) thì bỏ qua, lúc hiện lại ResizeObserver tự đo
const PROD_NAME_MAX = 15;
const PROD_NAME_MIN = 10;
function fitProdName() {
  if (!prodName || !prodName.clientWidth) return;
  let size = PROD_NAME_MAX;
  prodName.style.fontSize = `${size}px`;
  while (size > PROD_NAME_MIN && prodName.scrollWidth > prodName.clientWidth) {
    size -= 0.5;
    prodName.style.fontSize = `${size}px`;
  }
  prodName.title = prodName.scrollWidth > prodName.clientWidth ? `${prodName.textContent.trim()} - click để copy tên` : "Click để copy tên";
}
// Theo dõi khung bao tên (bề ngang không phụ thuộc cỡ chữ), đo ở khung hình kế tiếp: đổi cỡ chữ ngay trong callback
// làm Chrome báo "ResizeObserver loop completed with undelivered notifications"
if (prodName && prodName.parentElement && typeof ResizeObserver !== "undefined") {
  let lastWidth = 0;
  let raf = 0;
  new ResizeObserver(() => {
    const w = prodName.parentElement.clientWidth;
    if (w === lastWidth) return;
    lastWidth = w;
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(fitProdName);
  }).observe(prodName.parentElement);
}

const similarBlock = document.getElementById("similarBlock");
const similarList = document.getElementById("similarList");
const alsoLikeBlock = document.getElementById("alsoLikeBlock");
const alsoLikeList = document.getElementById("alsoLikeList");

// Cuộn lăn chuột + kéo rê chuột (Mouse Drag Scroll) cho dải thẻ ngang (Mùi tương tự, Người thích chai này cũng thích).
// listEl._dragged = vừa kéo (bấm thẻ sau khi kéo thì không mở chi tiết)
function enableDragScroll(listEl) {
  if (!listEl) return;
  let dragging = false;
  let startX = 0;
  let startScroll = 0;
  listEl._dragged = false;
  // Ngăn chặn Native Drag Image (Ghost Image)
  listEl.addEventListener("dragstart", (e) => e.preventDefault());
  // 1. Cuộn ngang bằng con lăn chuột
  listEl.addEventListener("wheel", (e) => {
    if (e.deltaY !== 0) {
      e.preventDefault();
      listEl.scrollLeft += e.deltaY;
    }
  }, { passive: false });
  // 2. Kéo rê chuột (bấm vào thanh cuộn ở đáy thì để thanh cuộn tự xử lý)
  listEl.addEventListener("mousedown", (e) => {
    if (e.offsetY > listEl.clientHeight) return;
    dragging = true;
    listEl._dragged = false;
    listEl.classList.add("dragging");
    startX = e.pageX - listEl.offsetLeft;
    startScroll = listEl.scrollLeft;
  });
  const stop = () => {
    dragging = false;
    listEl.classList.remove("dragging");
  };
  listEl.addEventListener("mouseleave", stop);
  listEl.addEventListener("mouseup", stop);
  listEl.addEventListener("mousemove", (e) => {
    if (!dragging) return;
    e.preventDefault();
    const walk = (e.pageX - listEl.offsetLeft - startX) * 1.5;
    if (Math.abs(walk) > 4) listEl._dragged = true;
    listEl.scrollLeft = startScroll - walk;
  });
}
enableDragScroll(similarList);
enableDragScroll(alsoLikeList);

// Dải thẻ chai theo ID Fragrantica (perfume_similar_id / perfume_also_like_id, "256, 4512, ..."): ghép với
// fragrantica_id của tab Nước Hoa, giữ thứ tự ID (thứ tự vote trên Fragrantica), 1 ID khớp nhiều chai thì hiện hết,
// bỏ chính chai đang xem. Chỉ hiện chai shop đang có; không có chai nào thì ẩn cả khối. Bấm thẻ = mở chi tiết chai đó
function renderIdCarousel(blockEl, listEl, idsRaw, prod) {
  if (!blockEl || !listEl) return;
  const ids = Array.from(new Set(String(idsRaw || "").split(/[^\d]+/).filter(x => x && x !== "0")));
  const byId = new Map();
  (Array.isArray(allProducts) ? allProducts : []).forEach(p => {
    const id = cleanString(p && p.fragrantica_id);
    if (!/^\d+$/.test(id) || p === prod || (prod && p.name === prod.name)) return;
    if (!byId.has(id)) byId.set(id, []);
    byId.get(id).push(p);
  });
  const matched = [];
  ids.forEach(id => (byId.get(id) || []).forEach(p => { if (!matched.includes(p)) matched.push(p); }));
  listEl.innerHTML = "";
  listEl.scrollLeft = 0;
  if (!matched.length) {
    blockEl.style.display = "none";
    return;
  }
  matched.forEach(p => {
    const itemEl = document.createElement("div");
    itemEl.className = "similar-item";
    const name = cleanString(p.name);
    const shortName = cleanString(p.tenrutgon);
    const displayName = shortName && shortName !== "-" ? `${name} (${shortName})` : name;
    const imgUrl = cleanString(p.img);
    const imgHTML = imgUrl && imgUrl !== "-" && imgUrl.startsWith("http")
      ? `<img src="${escAttr(imgUrl)}" class="similar-thumb" alt="${escAttr(name)}" loading="lazy" draggable="false">`
      : `<img src="svg/logo.svg" class="similar-thumb similar-thumb-placeholder" alt="${escAttr(name)}" draggable="false">`;
    itemEl.innerHTML = `${imgHTML}<span class="similar-name" title="${escAttr(displayName)}">${escHtml(displayName)}</span>`;
    itemEl.addEventListener("click", (e) => {
      if (listEl._dragged) {
        e.preventDefault();
        return;
      }
      showDetail(p);
    });
    listEl.appendChild(itemEl);
  });
  blockEl.style.display = "block";
}

const tagsBlock = document.getElementById("tagsBlock");
const tagXuan  = document.getElementById("tagXuan");
const tagHa    = document.getElementById("tagHa");
const tagThu   = document.getElementById("tagThu");
const tagDong  = document.getElementById("tagDong");
const tagNgay  = document.getElementById("tagNgay");
const tagDem   = document.getElementById("tagDem");

// DOM cho dải tư vấn & giá bán
const rowPriceFull = document.getElementById("rowPriceFull");
const gridPriceFull = document.getElementById("gridPriceFull");
const rowPriceTester = document.getElementById("rowPriceTester");
const gridPriceTester = document.getElementById("gridPriceTester");
const rowPriceChiet = document.getElementById("rowPriceChiet");
const gridPriceChiet = document.getElementById("gridPriceChiet");
const rowPriceGoc = document.getElementById("rowPriceGoc");
const gridPriceGoc = document.getElementById("gridPriceGoc");

const priceConsultationArea = document.getElementById("priceConsultationArea");
const warningConsultation = document.getElementById("warningConsultation");
const titleConsultation = document.getElementById("titleConsultation");
const btnCopyConsultation = document.getElementById("btnCopyConsultation");
const boxConsultation = document.getElementById("boxConsultation");

// Biến lưu trữ nội dung tư vấn hiện tại đang chọn
let currentActiveConsultationText = "";
let currentActiveLabel = "";

// Các hàm định dạng dung tích và tạo text tư vấn đã được tách riêng ra file perfume-template.js

// Ẩn hiện các hàng thông tin hương thơm
function renderScentRow(rowEl, valEl, rawValue) {
  const value = cleanString(rawValue);
  if (value && value !== "-") {
    valEl.innerText = value;
    rowEl.style.display = "block";
  } else {
    rowEl.style.display = "none";
  }
}

// Hiển thị chi tiết nước hoa (Preview / Detail View)
async function showDetail(prod) {
  currentProduct = prod;
  searchResult.style.display = "none";
  detailView.style.display = "block";
  btnBack.style.display = "flex";
  if (searchCountBar) {
    searchCountBar.style.display = "none";
  }
  scrollToTop();
  
  await saveToRecent(prod);
  await renderRecentBar();
  prodName.innerHTML = getProductDisplayNameHTML(prod);
  fitProdName();
  // Nút Fragrantica bên phải tên: chỉ hiện khi có fragrantica_id
  if (prodFragrantica) {
    const fragUrl = getFragranticaUrl(prod);
    prodFragrantica.style.display = fragUrl ? "" : "none";
    prodFragrantica.href = fragUrl || "#";
  }
  
  const quocgia = cleanString(prod.quocgia);
  const namramat = cleanString(prod.namramat);
  
  if (quocgia && quocgia !== "-") {
    prodMetaCountry.innerText = quocgia;
    prodMetaCountry.style.display = "inline-block";
  } else {
    prodMetaCountry.style.display = "none";
  }
  
  if (namramat && namramat !== "-") {
    prodMetaYear.innerText = namramat;
    prodMetaYear.style.display = "inline-block";
  } else {
    prodMetaYear.style.display = "none";
  }
  
  const imgUrl = cleanString(prod.img);
  if (imgUrl && imgUrl !== "-" && imgUrl.startsWith("http")) {
    prodImgContainer.innerHTML = `<img src="${imgUrl}" class="product-img" alt="${cleanString(prod.name)}" title="Click để copy hình ảnh" style="cursor: pointer;">`;
    const imgEl = prodImgContainer.querySelector(".product-img");
    imgEl.addEventListener("click", () => copyImage(imgUrl));
  } else {
    prodImgContainer.innerHTML = `<img src="svg/logo.svg" class="product-img product-img-placeholder" alt="${cleanString(prod.name)}">`;
  }
  showFragranticaImg(prod);
  
  renderScentRow(rowScentMain, scentMain, prod.huongchinh);
  renderScentRow(rowScentTop, scentTop, prod.huongdau);
  renderScentRow(rowScentMiddle, scentMiddle, prod.huonggiua);
  renderScentRow(rowScentBase, scentBase, prod.huongcuoi);
  // Tên note có ID: rê chuột hiện ảnh note, bấm sang tab Note Hương (perfume/perfume-note-link.js)
  if (window.PerfumeNoteLinks) window.PerfumeNoteLinks.apply(prod);

  // Mùi tương tự = perfume_similar_id (thay hẳn cột muituongtu gõ tay); Người thích chai này cũng thích = perfume_also_like_id
  renderIdCarousel(similarBlock, similarList, prod.perfume_similar_id, prod);
  renderIdCarousel(alsoLikeBlock, alsoLikeList, prod.perfume_also_like_id, prod);

  // Tồn kho (Tổng của 5 dung tích Fullbox)
  const stockInfo = getProductTotalStock(prod);
  if (stockInfo.hasValid) {
    prodMetaTonKho.innerText = "📦Tồn kho: " + stockInfo.total;
    prodMetaTonKho.style.display = "inline-block";
    prodMetaTonKho.classList.toggle("meta-tonkho-zero", stockInfo.total === 0);
  } else {
    prodMetaTonKho.style.display = "none";
  }

  // Quản lý hiển thị hàng badge
  const metaRow = document.querySelector(".product-meta-row");
  if (metaRow) {
    const hasTonKho = stockInfo.hasValid;
    const hasCountry = (quocgia && quocgia !== "-");
    const hasYear = (namramat && namramat !== "-");
    const isVisible = (hasTonKho || hasCountry || hasYear);
    metaRow.style.display = isVisible ? "flex" : "none";
  }

  // Tags mùa & thời điểm
  function showTag(el, val) {
    const v = cleanString(val);
    const active = v && v !== "-" && v.toLowerCase() !== "0" && v !== "";
    el.classList.toggle("tag-dim", !active);
  }
  showTag(tagXuan, prod.xuan);
  showTag(tagHa,   prod.ha);
  showTag(tagThu,  prod.thu);
  showTag(tagDong, prod.dong);
  showTag(tagNgay, prod.ngay);
  showTag(tagDem,  prod.dem);
  
  // Tổng hợp danh sách biến thể dung tích & giá khả dụng
  const activeBadges = [];
  
  function addOption(type, dungtichRaw, priceRaw, key, stockRaw, costPriceRaw = "") {
    const sellPrice = cleanString(priceRaw);
    const costPrice = cleanString(costPriceRaw);
    const isCost = !!window.isCostPriceMode;
    const isCostActive = isCost && costPrice && costPrice !== "-";

    // Ở chế độ giá vốn, ưu tiên lấy costPrice nếu có
    const activePrice = isCostActive ? costPrice : sellPrice;
    const dtVal = formatDungTichValue(dungtichRaw);
    const stock = cleanString(stockRaw);
    
    // Nếu không có giá thì không hiển thị nút này
    const hasPrice = (activePrice && activePrice !== "-");
    if (!hasPrice) return;
    
    let dungtichText = getDungTichText(type, dungtichRaw);
    let labelText = "";
    let group = type;
    
    if (type === "Full") {
      labelText = dtVal || "Full";
    } else if (type === "Tester") {
      labelText = dtVal || "Tester";
    } else if (type === "Gốc") {
      labelText = dtVal || "Gốc";
      group = "Gốc";
    } else {
      labelText = dungtichRaw;
      group = "Chiết";
    }

    const displayPrice = hasPrice ? activePrice : "-";
    // AN TOÀN TUYỆT ĐỐI: Văn mẫu tư vấn gửi khách hàng LUÔN dùng Giá Bán (sellPrice), không bao giờ để lộ giá vốn!
    const text = generateConsultationText(prod, dungtichText, (sellPrice && sellPrice !== "-") ? sellPrice : displayPrice);
    const isMissing = isConsultationMissingData(prod, dungtichText, (sellPrice && sellPrice !== "-") ? sellPrice : displayPrice);

    activeBadges.push({
      key: key,
      type: type,
      group: group,
      label: labelText,
      price: displayPrice,
      isCostActive: isCostActive,
      text: text,
      isMissing: isMissing,
      stock: stock
    });
  }

  // 1. Fullbox 1..10
  for (let i = 1; i <= 10; i++) {
    const p = cleanString(prod['giafull' + i]);
    const cost = cleanString(prod['giavonfull' + i]);
    const dt = cleanString(prod['dungtich' + i]);
    const st = cleanString(prod['tonkhofull' + i]);
    addOption("Full", dt, p, `full_${i}`, st, cost);
  }

  // 2. Tester 1..10
  for (let i = 1; i <= 10; i++) {
    const p = cleanString(prod['giatester' + i]);
    const cost = cleanString(prod['giavontest' + i]);
    const dt = cleanString(prod['dungtich' + i]);
    addOption("Tester", dt, p, `tester_${i}`, "", cost);
  }

  // 3. Chiết 5ml, 10ml, 20ml
  addOption("5ml", "5ml", prod.gia5ml, "5ml", "", prod.giavon5ml);
  addOption("10ml", "10ml", prod.gia10ml, "10ml", "", prod.giavon10ml);
  addOption("20ml", "20ml", prod.gia20ml, "20ml", "", prod.giavon20ml);

  // 4. Gốc 1..5 (Chỉ hiển thị khi không ở chế độ giá vốn vì gốc không có giá vốn)
  if (!window.isCostPriceMode) {
    for (let i = 1; i <= 5; i++) {
      const p = cleanString(prod['giagoc' + i]);
      const dt = cleanString(prod['dungtichgoc' + i]);
      const st = cleanString(prod['tonkhogoc' + i]);
      addOption("Gốc", dt, p, `goc_${i}`, st);
    }
  }

  // Vẽ các nút giá linh hoạt vào 4 hàng (Full, Tester, Chiết, Gốc)
  if (gridPriceFull) gridPriceFull.innerHTML = "";
  if (gridPriceTester) gridPriceTester.innerHTML = "";
  if (gridPriceChiet) gridPriceChiet.innerHTML = "";
  if (gridPriceGoc) gridPriceGoc.innerHTML = "";

  if (rowPriceFull) rowPriceFull.style.display = "none";
  if (rowPriceTester) rowPriceTester.style.display = "none";
  if (rowPriceChiet) rowPriceChiet.style.display = "none";
  if (rowPriceGoc) rowPriceGoc.style.display = "none";

  // Hàm xử lý chọn thẻ giá (shouldCopy quyết định có tự động copy vào clipboard hay không)
  function selectBadge(badge, btn, shouldCopy) {
    const allBtns = document.querySelectorAll(".price-badge");
    allBtns.forEach(b => b.classList.remove("active"));
    btn.classList.add("active");

    currentActiveConsultationText = badge.text;
    currentActiveLabel = badge.group + " " + badge.label;

    if (titleConsultation) titleConsultation.innerText = `Nội dung ${badge.group} ${badge.label}`;
    if (boxConsultation) {
      boxConsultation.innerText = badge.text;
      boxConsultation.classList.toggle("warning", badge.isMissing);
    }
    if (warningConsultation) {
      warningConsultation.style.display = badge.isMissing ? "block" : "none";
    }
    if (priceConsultationArea) {
      priceConsultationArea.style.display = "block";
    }

    if (shouldCopy) {
      copyText(badge.text, `Nội dung ${badge.group} ${badge.label}`);
    }
  }

  let firstActiveBadge = null;
  let firstActiveBtn = null;

  activeBadges.forEach(badge => {
    const btn = document.createElement("button");
    btn.className = "price-badge";
    
    const hasPrice = badge.price && badge.price !== "-";
    if (!hasPrice) {
      btn.classList.add("no-price");
    }

    if (badge.group === "Full") {
      btn.classList.add(badge.isCostActive ? "price-badge-full-cost" : "price-badge-full");
    } else if (badge.group === "Tester") {
      btn.classList.add("price-badge-tester");
    } else if (badge.group === "Chiết") {
      btn.classList.add("price-badge-chiet");
    } else if (badge.group === "Gốc") {
      btn.classList.add("price-badge-goc");
    }

    btn.type = "button";
    btn.title = `Copy ${badge.group} ${badge.label}`;
    const hasStock = badge.stock && badge.stock !== "-";
    if (hasStock) {
      btn.classList.add("has-stock");
      btn.innerHTML = `
        <div class="price-badge-left">
          <span class="price-label">${badge.label}</span>
          <span class="price-val">${formatPriceShort(badge.price)}</span>
        </div>
        <div class="price-badge-right">
          <span class="price-stock-icon">📦</span>
          <span class="price-stock-num ${badge.stock === "0" ? "out-of-stock" : ""}">${badge.stock === "0" ? "0" : badge.stock}</span>
        </div>
      `;
    } else {
      btn.innerHTML = `
        <span class="price-label">${badge.label}</span>
        <span class="price-val">${formatPriceShort(badge.price)}</span>
      `;
    }

    btn.addEventListener("click", () => {
      selectBadge(badge, btn, true); // Click thủ công -> Copy vào clipboard
    });

    // Thêm nút vào đúng dòng tương ứng và hiện dòng đó lên
    if (badge.group === "Full") {
      if (gridPriceFull) gridPriceFull.appendChild(btn);
      if (rowPriceFull) rowPriceFull.style.display = "flex";
    } else if (badge.group === "Tester") {
      if (gridPriceTester) gridPriceTester.appendChild(btn);
      if (rowPriceTester) rowPriceTester.style.display = "flex";
    } else if (badge.group === "Chiết") {
      if (gridPriceChiet) gridPriceChiet.appendChild(btn);
      if (rowPriceChiet) rowPriceChiet.style.display = "flex";
    } else if (badge.group === "Gốc") {
      if (gridPriceGoc) gridPriceGoc.appendChild(btn);
      if (rowPriceGoc) rowPriceGoc.style.display = "flex";
    }

    if (!firstActiveBadge) {
      firstActiveBadge = badge;
      firstActiveBtn = btn;
    }
  });

  // Mặc định chọn nút đầu tiên có dữ liệu (không tự động copy)
  if (firstActiveBtn && firstActiveBadge) {
    selectBadge(firstActiveBadge, firstActiveBtn, false);
  } else {
    if (priceConsultationArea) priceConsultationArea.style.display = "none";
  }

  // 2 tab Thông tin / Giá và Tư vấn (perfume/perfume-detail-tabs.js): giữ tab đang chọn, báo chai có giá hay không
  if (window.PerfumeDetailTabs) window.PerfumeDetailTabs.refresh(activeBadges.length > 0);
}

// Nút copy trong khu vực tư vấn
if (btnCopyConsultation) {
  btnCopyConsultation.addEventListener("click", () => {
    if (currentActiveConsultationText) {
      copyText(currentActiveConsultationText, `Nội dung ${currentActiveLabel || 'tư vấn'}`);
    }
  });
}
