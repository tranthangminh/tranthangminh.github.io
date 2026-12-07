// Nút Sapo trên chai (góc trái dưới ảnh ở thẻ danh sách, cạnh nút Fragrantica ở trang chi tiết): mở trang bán hàng
// Sapo POS (chuyển sang tab đang mở hoặc mở tab mới), nhấn F3 (phím tắt của chính Sapo, đưa con trỏ vào ô "Thêm sản
// phẩm vào đơn") rồi điền tên chai để Sapo xổ danh sách sản phẩm kèm giá.
// - Chỉ chạy khi bấm nút, 1 lần trên tab đó (chrome.scripting.executeScript), không gắn sẵn script vào Sapo.
// - F3 không đưa được con trỏ vào ô nào (Sapo chỉ nhận phím thật) -> tìm ô theo chữ mờ "Thêm sản phẩm vào đơn".
// - Chỉ điền chữ, KHÔNG nhấn Enter / không chọn gì (Enter ở ô này = thêm sản phẩm vào đơn). Không gọi API của Sapo.
(function () {
  if (!window.SapoTabs) return;
  const { focusOrOpenPos } = window.SapoTabs;
  const LOAD_TIMEOUT_MS = 20000;
  const toast = (msg, autoHide, ms) => { if (typeof window.showToast === "function") window.showToast(msg, autoHide, ms); };

  // Chạy TRONG trang Sapo: nhấn F3, đợi ô tìm kiếm có con trỏ, điền tên. -> { ok, via, reason }
  async function fillSearch(name) {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const isField = el => !!el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA") && !el.disabled && !el.readOnly;
    const pressF3 = () => {
      for (const type of ["keydown", "keyup"]) {
        const ev = new KeyboardEvent(type, { key: "F3", code: "F3", bubbles: true, cancelable: true, composed: true });
        Object.defineProperty(ev, "keyCode", { get: () => 114 });
        Object.defineProperty(ev, "which", { get: () => 114 });
        (document.activeElement || document.body).dispatchEvent(ev);
      }
    };
    const byPlaceholder = () => [...document.querySelectorAll("input, textarea")].find(el =>
      isField(el) && /thêm sản phẩm vào đơn|\(F3\)/i.test(el.placeholder || "") && el.offsetParent !== null);

    // Nhấn F3 (bỏ chọn ô đang có con trỏ trước) -> ô vừa nhận con trỏ, hoặc null
    const f3Target = async () => {
      if (isField(document.activeElement)) document.activeElement.blur();
      pressF3();
      await sleep(200);
      return isField(document.activeElement) ? document.activeElement : null;
    };

    let input = null, via = "";
    // Trang vừa mở: đợi giao diện POS dựng xong (tối đa ~15 giây). Lúc đang tải, trang có thể tự đưa con trỏ sang ô
    // khác (ô khách hàng) -> nhấn F3 2 lần cách nhau, cả 2 lần cùng 1 ô mới nhận, rồi điền ngay
    for (let i = 0; i < 30 && !input; i++) {
      const a = await f3Target();
      if (a) {
        await sleep(400);
        if ((await f3Target()) === a) { input = a; via = "F3"; break; }
        continue;
      }
      const p = byPlaceholder();
      if (p && i >= 2) { p.focus(); input = p; via = "placeholder"; break; }
      await sleep(300);
    }
    if (!input) return { ok: false, reason: "no-input" };
    if (document.activeElement !== input) input.focus();

    // Điền như gõ: đặt giá trị bằng setter gốc rồi báo "input" để Sapo tự tìm
    const proto = input.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(input, name);
    input.dispatchEvent(new InputEvent("input", { bubbles: true, data: name, inputType: "insertText" }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return { ok: true, via };
  }

  // Đợi tab tải xong -> tab mới nhất
  async function waitLoaded(tabId) {
    const end = Date.now() + LOAD_TIMEOUT_MS;
    let tab = await chrome.tabs.get(tabId);
    while (tab.status !== "complete" && Date.now() < end) {
      await new Promise(r => setTimeout(r, 300));
      tab = await chrome.tabs.get(tabId);
    }
    return tab;
  }

  async function searchOnSapo(name) {
    name = String(name || "").trim();
    if (!name) return;
    try {
      const { tab } = await focusOrOpenPos();
      // Không đòi URL khớp đúng: sau khi mở, Sapo có thể tự đổi địa chỉ trang bán hàng. Cứ thử F3 + điền; không có ô
      // mới báo, kèm địa chỉ tab để biết đang ở trang nào (trang đăng nhập -> báo đăng nhập)
      const loaded = await waitLoaded(tab.id);
      const [res] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: fillSearch, args: [name] });
      const r = res && res.result;
      if (!r || !r.ok) {
        const url = String(loaded.url || "");
        toast(/login|signin|dang-nhap|accounts/i.test(url)
          ? "Sapo đang ở trang đăng nhập - đăng nhập Sapo rồi bấm lại."
          : "Không tìm thấy ô tìm kiếm Sapo - nhấn F3 rồi gõ tên sản phẩm. (" + url + ")", true, 6000);
      }
    } catch (e) {
      toast("Không mở được Sapo: " + (e && e.message ? e.message : e));
    }
  }

  // Thẻ chai (danh sách Nước Hoa, Note Hương): nút .item-sapo do buildProductCard dựng, data-name = tên chai
  document.addEventListener("click", e => {
    const btn = e.target.closest(".item-sapo");
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();
    searchOnSapo(btn.dataset.name);
  }, true);

  // Trang chi tiết: nút #prodSapo cạnh nút Fragrantica, lấy chai đang xem
  const prodBtn = document.getElementById("prodSapo");
  if (prodBtn) {
    prodBtn.addEventListener("click", () => {
      const prod = typeof currentProduct !== "undefined" ? currentProduct : null;
      if (prod) searchOnSapo(cleanString(prod.name));
    });
  }

  window.SapoPosSearch = { search: searchOnSapo };
})();
