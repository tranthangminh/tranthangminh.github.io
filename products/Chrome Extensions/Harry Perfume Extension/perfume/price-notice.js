// Ghi chú giá tham khảo ở tab Nước Hoa: bấm vào thì chuyển sang tab trang giá gốc Sapo (Omni Quân) nếu đang mở sẵn,
// chưa mở thì mở tab mới (SapoTabs, sapo-tabs.js). Panel giữ nguyên.
(function () {
  const link = document.getElementById("priceNoticeLink");
  if (!link || !window.SapoTabs) return;

  link.addEventListener("click", e => {
    e.preventDefault();
    window.SapoTabs.focusOrOpenPos()
      .catch(() => window.open(window.SapoTabs.SAPO_POS_URL, "_blank", "noopener"));
  });
})();
