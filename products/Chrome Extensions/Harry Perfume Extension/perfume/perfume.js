// Cấu hình DOM của Nước Hoa (Perfume Tab)
const btnTogglePrice = document.getElementById("btnTogglePrice");
window.isCostPriceMode = false;
window.currentPerfumeList = [];



// Hàm tạo icon giới tính từ file SVG (Nam -> male.svg, Nữ -> female.svg, Unisex -> unisex.svg)
// alt rỗng + CSS user-select/pointer-events none: bôi đen copy tên không dính chữ "Unisex", icon không tương tác được
function getGenderIconHTML(rawSex) {
  const sex = cleanString(rawSex).trim().toLowerCase();
  const icon = file => `<img src="svg/${file}" class="gender-icon" alt="" aria-hidden="true" draggable="false">`;
  if (sex === "nam") return icon("male.svg");
  if (sex === "nữ" || sex === "nu") return icon("female.svg");
  if (sex === "unisex") return icon("unisex.svg");
  if (rawSex && rawSex !== "-") {
    return `<span class="gender-text">${escAttr(cleanString(rawSex))}</span>`;
  }
  return "";
}

// Hàm ghép tên hiển thị đầy đủ của sản phẩm (dạng text cho tìm kiếm)
function getProductDisplayName(prod) {
  const sex = cleanString(prod.sex);
  const name = cleanString(prod.name);
  const shortName = cleanString(prod.tenrutgon);
  
  let displayName = name;
  if (sex && sex !== "-") {
    displayName = sex + " " + displayName;
  }
  if (shortName && shortName !== "-") {
    displayName += ` (${shortName})`;
  }
  return displayName;
}

// Hàm ghép tên hiển thị dạng HTML (chứa icon SVG giới tính, chống XSS)
function getProductDisplayNameHTML(prod) {
  const genderIcon = getGenderIconHTML(prod.sex);
  const name = cleanString(prod.name);
  const shortName = cleanString(prod.tenrutgon);
  
  const safeName = escAttr(name);
  let displayName = safeName;
  if (shortName && shortName !== "-") {
    const safeShort = escAttr(shortName);
    displayName += ` (${safeShort})`;
  }
  
  return genderIcon ? `${genderIcon}${displayName}` : displayName;
}

const searchCountBar = document.getElementById("searchCountBar");
const countCurrent = document.getElementById("countCurrent");
const countTotal = document.getElementById("countTotal");

function updateProductCount(visibleCount, totalCount) {
  if (countCurrent) countCurrent.innerText = visibleCount;
  if (countTotal) countTotal.innerText = totalCount;
  if (searchCountBar) searchCountBar.style.display = totalCount > 0 ? "flex" : "none";
}

// Bảng giá 5 cột dùng chung cho Giá Bán và Giá Vốn:
//   Loại (Full / Tester / Gốc) | Giá | SL (tối đa 2 chữ số)  ┃  Chiết | Giá chiết
// Bên trái và bên phải xếp song song, số dòng = bên nào nhiều hơn; luôn đủ 5 cột + vạch dọc (bên nào không có giá
// thì để trống)
function renderProductPriceTable(prod, isCost) {
  const left = [];
  const right = [];
  const isSet = v => v && v !== "-";
  const label = (dt, kind, prefixes) => {
    const dtVal = formatDungTichValue(dt);
    if (!dtVal) return kind;
    const low = dtVal.toLowerCase();
    return prefixes.some(p => low.startsWith(p)) ? dtVal : `${kind} ${dtVal}`;
  };
  // Số lượng: không có = ô trống; 0 = đỏ; > 99 = "99+" (cột chỉ rộng 2 chữ số)
  const qtyHTML = (st, cls) => {
    if (!isSet(st)) return `<span class="price-col-stock ${cls}"></span>`;
    const n = Number(st);
    const txt = Number.isFinite(n) && n > 99 ? "99+" : st;
    return `<span class="price-col-stock ${cls} ${st === "0" ? "stock-zero" : "stock-positive"}" title="${escAttr(st)}">${escAttr(txt)}</span>`;
  };
  // Tên loại dài: cắt "…" bên TRÁI để giữ phần cuối (dung tích) - xem .price-col-name trong perfume.css
  const pushLeft = (cls, typeName, p, st) => left.push(
    `<span class="price-col-type price-col-name ${cls}" title="${escAttr(typeName)}"><bdi>${escAttr(typeName)}</bdi></span>` +
    `<span class="price-col-val ${cls}">${formatPriceShort(p)}</span>` +
    qtyHTML(st, cls)
  );

  // 1. Fullbox 1..10
  for (let i = 1; i <= 10; i++) {
    const p = cleanString(isCost ? prod['giavonfull' + i] : prod['giafull' + i]);
    if (isSet(p)) {
      pushLeft(isCost ? "price-row-full-cost" : "price-row-full", label(cleanString(prod['dungtich' + i]), "Full", ["full"]),
        p, cleanString(prod['tonkhofull' + i]));
    }
  }

  // 2. Tester 1..10 (không có cột tồn kho)
  for (let i = 1; i <= 10; i++) {
    const p = cleanString(isCost ? prod['giavontest' + i] : prod['giatester' + i]);
    if (isSet(p)) pushLeft("price-row-tester", label(cleanString(prod['dungtich' + i]), "Tester", ["tester"]), p, "");
  }

  // 3. Gốc 1..5 (chỉ Giá Bán vì không có cột giá vốn gốc)
  if (!isCost) {
    for (let i = 1; i <= 5; i++) {
      const p = cleanString(prod['giagoc' + i]);
      if (isSet(p)) {
        pushLeft("price-row-goc", label(cleanString(prod['dungtichgoc' + i]), "Gốc", ["gốc", "goc"]),
          p, cleanString(prod['tonkhogoc' + i]));
      }
    }
  }

  // 4. Chiết 5ml, 10ml, 20ml (cột phải, không có tồn kho)
  ["5ml", "10ml", "20ml"].forEach(k => {
    const p = cleanString(isCost ? prod['giavon' + k] : prod['gia' + k]);
    if (isSet(p)) {
      right.push(`<span class="price-col-type price-row-chiet">${k}</span>` +
        `<span class="price-col-val price-row-chiet">${formatPriceShort(p)}</span>`);
    }
  });

  const rowCount = Math.max(left.length, right.length);
  if (rowCount === 0) return "";
  const emptyLeft = "<span></span><span></span><span></span>";
  const emptyRight = "<span></span><span></span>";
  const cells = [];
  for (let r = 0; r < rowCount; r++) {
    cells.push(left[r] || emptyLeft);
    if (r === 0) cells.push(`<span class="price-col-sep" style="grid-row: 1 / span ${rowCount}"></span>`);
    cells.push(right[r] || emptyRight);
  }
  return `<div class="product-price-table ${isCost ? 'price-table-cost' : 'price-table-sell'}">${cells.join("")}</div>`;
}

// Chai tên bắt đầu bằng "_HP" (hàng nội bộ): chỉ ẩn khỏi danh sách tab Nước Hoa. allProducts vẫn giữ nguyên nên
// Đơn hàng, Note Hương, Mini Tools... vẫn thấy
function isHiddenInPerfumeList(prod) {
  return cleanString(prod && prod.name).toUpperCase().startsWith("_HP");
}

// Hiển thị danh sách sản phẩm
function renderList(products) {
  products = products.filter(p => !isHiddenInPerfumeList(p));
  window.currentPerfumeList = products;
  searchResult.innerHTML = "";

  updateProductCount(products.length, allProducts.filter(p => !isHiddenInPerfumeList(p)).length);
  
  if (products.length === 0) {
    searchResult.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">🔍</span>
        <p>Không tìm thấy sản phẩm nào khớp</p>
      </div>
    `;
    return;
  }
  
  products.forEach(prod => searchResult.appendChild(buildProductCard(prod)));
}

// 1 thẻ sản phẩm (ảnh, tên, tồn kho, bảng giá, nút Sapo + Fragrantica). Dùng chung cho danh sách Nước Hoa và trang preview
// Note Hương (notes/notes-preview.js). onOpen: bấm thẻ (mặc định mở chi tiết showDetail)
function buildProductCard(prod, onOpen) {
  const isCost = !!window.isCostPriceMode;
  const item = document.createElement("div");
  item.className = "search-item";

  const imgUrl = cleanString(prod.img);
  let imgHTML = "";
  if (imgUrl && imgUrl !== "-" && imgUrl.startsWith("http")) {
    imgHTML = `<img src="${imgUrl}" class="item-thumb" alt="${cleanString(prod.name)}" loading="lazy">`;
  } else {
    imgHTML = `<img src="svg/logo.svg" class="item-thumb item-thumb-placeholder" alt="${cleanString(prod.name)}">`;
  }
  
  const stockInfo = getProductTotalStock(prod);
  const stockBadge = stockInfo.hasValid
    ? `<span class="item-stock${stockInfo.total === 0 ? ' item-stock-zero' : ''}">📦${stockInfo.total}</span>`
    : "";

  // Nút Fragrantica đè góc phải dưới ảnh chai (chỉ khi có fragrantica_id): mở trang ở tab mới, không mở chi tiết.
  // Không chiếm chỗ của bảng giá -> bảng giá dùng hết bề ngang
  const fragUrl = getFragranticaUrl(prod);
  const fragLink = fragUrl
    ? `<a class="item-fragrantica" href="${escAttr(fragUrl)}" target="_blank" rel="noopener noreferrer" title="Xem trên Fragrantica"><img src="svg/fragrantica.svg" alt="Fragrantica" draggable="false"></a>`
    : "";

  // Nút Sapo đè góc trái dưới ảnh chai: mở trang bán hàng Sapo, nhấn F3, điền tên chai (perfume/sapo-pos-search.js)
  const sapoBtn = `<button type="button" class="item-sapo" data-name="${escAttr(cleanString(prod.name))}" title="Xem giá trên Sapo"><img src="svg/sapo.svg" alt="Sapo" draggable="false"></button>`;

  const priceTable = renderProductPriceTable(prod, isCost);
  // Không có bảng giá: CSS xếp 2 cột (tên | tồn kho), xem .search-item.no-price trong perfume.css
  if (!priceTable) item.classList.add("no-price");

  item.innerHTML = `
    <div class="item-thumb-wrap">${imgHTML}${sapoBtn}${fragLink}</div>
    <div class="item-info">
      <div class="item-name-row">
        <span class="item-text">${getProductDisplayNameHTML(prod)}</span>
        ${stockBadge}
      </div>
      ${priceTable}
    </div>
  `;
  item.addEventListener("click", (e) => {
    if (e.target.closest(".item-fragrantica, .item-sapo")) return;
    (onOpen || showDetail)(prod);
  });
  return item;
}
window.buildProductCard = buildProductCard;

// Hàm performSearch đã được chuyển sang perfume-search.js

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

// Hàm cuộn wrapper nội dung lên trên cùng
function scrollToTop() {
  const el = document.querySelector(".perfume-scroll-wrapper");
  if (el) el.scrollTop = 0;
}

// Lịch sử xem gần đây -> Đã được tách riêng ra file perfume-recent.js

// Cập nhật hiển thị tồn kho sau khi auto-fetch
function refreshStockDisplay() {
  if (searchResult && searchResult.style.display !== "none") {
    performSearch(searchBox ? searchBox.value : "");
  }
  
  if (detailView && detailView.style.display !== "none" && currentProduct) {
    const updated = allProducts.find(p => p.name === currentProduct.name);
    if (updated) {
      currentProduct = updated;
      const stockInfo = getProductTotalStock(updated);
      if (prodMetaTonKho) {
        if (stockInfo.hasValid) {
          prodMetaTonKho.innerText = "📦Tồn kho: " + stockInfo.total;
          prodMetaTonKho.style.display = "inline-block";
          prodMetaTonKho.classList.toggle("meta-tonkho-zero", stockInfo.total === 0);
        } else {
          prodMetaTonKho.style.display = "none";
        }
      }
    }
  }
}

// Chi tiết sản phẩm đã được di chuyển hoàn toàn sang perfume-preview.js

// Hàm làm mới lại hiển thị Tab Nước hoa khi chuyển đổi trạng thái (Giá Vốn / Giá Bán)
window.refreshPerfumeView = function() {
  if (detailView.style.display !== "none" && currentProduct) {
    showDetail(currentProduct);
  } else if (searchResult.style.display !== "none") {
    const listToRender = (window.currentPerfumeList && window.currentPerfumeList.length > 0) ? window.currentPerfumeList : allProducts;
    renderList(listToRender);
  }
};


// Các bộ lắng nghe sự kiện tìm kiếm và ẩn/hiện giá đã được chuyển sang perfume-search.js
