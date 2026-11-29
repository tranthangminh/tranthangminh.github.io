// Trang chi tiết nước hoa: 2 tab dưới ảnh
//   Thông tin      = 4 dòng Hương, 6 tag mùa, Mùi tương tự, Người thích chai này cũng thích (#pdPaneInfo)
//   Giá và Tư vấn  = lưới giá bán nhanh + nội dung tư vấn (#pdPanePrice)
// Phần trên (tên, tag tồn kho / quốc gia / năm, ảnh) luôn hiện. Nhớ tab đang chọn (StorageHelper): mở chai khác,
// đổi giá bán / giá vốn, qua Note Hương rồi Trở về, đóng mở lại panel đều giữ tab.
(function () {
  const STORAGE_KEY = "perfumeDetailTab";
  const TABS = ["info", "price"];
  // StorageHelper khai báo bằng const ở storage-helper.js -> không nằm trên window, phải kiểm tra bằng typeof
  const HAS_STORAGE = typeof StorageHelper !== "undefined";
  const tabBar = document.getElementById("prodDetailTabs");
  const priceEmpty = document.getElementById("pdPriceEmpty");
  const priceSection = document.querySelector("#pdPanePrice .price-section");
  if (!tabBar) return;

  let current = "info";

  function apply() {
    tabBar.querySelectorAll(".pd-tab").forEach(btn => {
      const on = btn.dataset.pdTab === current;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll("#detailView .pd-pane").forEach(pane => {
      pane.style.display = pane.dataset.pdPane === current ? "" : "none";
    });
  }

  function select(tab) {
    if (!TABS.includes(tab) || tab === current) return;
    current = tab;
    apply();
    if (HAS_STORAGE) StorageHelper.set(STORAGE_KEY, tab);
  }

  // Gọi cuối showDetail (perfume-preview.js): chai chưa có giá -> tab Giá ghi "Chưa có giá"
  function refresh(hasPrice) {
    if (priceEmpty) priceEmpty.style.display = hasPrice ? "none" : "";
    if (priceSection) priceSection.style.display = hasPrice ? "" : "none";
    apply();
  }

  tabBar.addEventListener("click", e => {
    const btn = e.target.closest(".pd-tab");
    if (btn) select(btn.dataset.pdTab);
  });

  apply();
  if (HAS_STORAGE) {
    StorageHelper.get(STORAGE_KEY, "info").then(saved => {
      if (TABS.includes(saved) && saved !== current) { current = saved; apply(); }
    }).catch(() => {});
  }

  window.PerfumeDetailTabs = { refresh, select, current: () => current };
})();
