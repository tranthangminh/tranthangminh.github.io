/**
 * Trang chấm công trên điện thoại (Harry Perfume). Mở bằng mã QR cố định (extension hoặc bản in dán ở shop).
 * Quét mã là tự chấm VÀO / RA. Phải bấm nút khi: mở lại trang cũ, vừa vào ca, vừa đăng nhập, hoặc hôm nay đã ra ca rồi (web app trả auto).
 * Phải cho phép Vị trí mới chấm được; cho phép rồi mà máy không bắt được GPS thì vẫn chấm được.
 * Không hiện khoảng cách, sai số GPS hay cảnh báo cho nhân viên: chỉ chủ shop thấy trên sheet.
 * Trang này chỉ gửi GPS; mọi kiểm tra + giờ giấc nằm ở web app (google-extension.js PHẦN 5).
 * Không có bí mật nào trong file này. Điện thoại lưu: cc_device (mã ngẫu nhiên của máy), cc_phone (phiên chấm công)
 */
(function () {
  // Giống EXTENSION_API_URL trong repo Harry Perfume Extension: common/api-config.js
  const API_URL = "https://script.google.com/macros/s/AKfycbyiD-3wbAxaWn0GEaFArMjj3RzD1bIrctsDvEWZNFHvbVIDZ3Kr_jXemj4yftqfOCqD/exec";
  const GPS_WAIT_MS = 10000;     // bấm chấm công mà chưa có GPS thì chờ thêm tối đa chừng này
  const GPS_GOOD_METERS = 60;
  const CLOSE_SECONDS = 2;       // chấm xong thì tự đóng trang

  const ERRORS = {
    network: "Không kết nối được, kiểm tra mạng rồi thử lại.",
    wrong: "Sai tài khoản hoặc mật khẩu.",
    locked: "Sai mật khẩu quá 5 lần, tài khoản này bị khóa 15 phút.",
    permission: "Tài khoản này chưa được cấp quyền, báo chủ shop.",
    server: "Google đang lỗi, thử lại sau ít phút."
  };

  const $ = (id) => document.getElementById(id);
  // Đường dẫn trong mã QR không có #. Mở xong thì gắn # vào, nên trang được tải lại / mở lại từ tab cũ không tính là vừa quét
  let justScanned = location.hash === "";
  // Tab đã chấm xong thì # là "#xong-in-09:05": có tải lại cũng chỉ tự đóng, không chấm thêm
  const finished = /^#xong-(in|out)-(\d\d:\d\d)$/.exec(location.hash);
  if (!finished) history.replaceState(null, "", "#da-mo");
  let autoPunch = false; // vừa quét mã: có vị trí là tự chấm
  let nextType = "in";
  let position = null; // lần đọc GPS chính xác nhất
  let gpsWatch = null;
  let gpsError = "";      // đã cho phép nhưng máy chưa lấy được vị trí
  let gpsDenied = false;
  let sending = false;

  // ---------- Chung ----------
  function show(id) {
    document.querySelectorAll(".screen").forEach((el) => { el.hidden = el.id !== id; });
    if (id !== "screenDone") delete document.body.dataset.done;
  }

  function showMessage(text) {
    stopGps();
    $("messageText").textContent = text;
    show("screenMessage");
  }

  function deviceId() {
    let id = localStorage.getItem("cc_device");
    if (!id) {
      id = Array.from(crypto.getRandomValues(new Uint8Array(20)), (b) => b.toString(16).padStart(2, "0")).join("");
      localStorage.setItem("cc_device", id);
    }
    return id;
  }

  function deviceModel() {
    const ua = navigator.userAgent;
    const android = /Android [\d.]+; ([^;)]+)/.exec(ua);
    return /iPhone|iPad/.exec(ua)?.[0] || (android && android[1].trim()) || "May khac";
  }

  async function call(action, params) {
    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify({ ...params, action, device: deviceId(), phone: localStorage.getItem("cc_phone") || "" })
      });
      const data = await res.json();
      if (data.ok && data.phone) localStorage.setItem("cc_phone", data.phone);
      return data;
    } catch (e) {
      return { ok: false, error: "network" };
    }
  }

  // ---------- Đăng nhập lần đầu ----------
  $("screenLogin").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("btnLogin").disabled = true;
    $("loginError").textContent = "";
    const data = await call("cc_login", { name: $("inputName").value, password: $("inputPassword").value, model: deviceModel() });
    $("btnLogin").disabled = false;
    if (data.ok) {
      $("inputPassword").value = "";
      justScanned = false; // vừa đăng nhập: cho xem đang vào hay ra ca rồi tự bấm
      startPunch(data.account);
      return;
    }
    if (data.error === "device_used") {
      $("loginError").textContent = `Điện thoại này đã gắn với tài khoản ${data.message}. Mỗi điện thoại chỉ chấm công cho 1 người.`;
    } else if (data.error === "device_other") {
      $("loginError").textContent = `Tài khoản ${data.message} đã gắn với điện thoại khác. Nếu đổi điện thoại, báo chủ shop gỡ máy cũ.`;
    } else {
      $("loginError").textContent = ERRORS[data.error] || ERRORS.server;
    }
  });

  // ---------- GPS ----------
  function permissionSteps() {
    return /iPhone|iPad/.test(navigator.userAgent)
      ? ["Bấm nút ngay cạnh địa chỉ trang trên Safari, mở phần cài đặt trang web, đặt Vị trí thành Cho phép.",
        "Vẫn chưa được: mở Cài đặt của iPhone, phần Quyền riêng tư và Bảo mật, bật Dịch vụ định vị rồi cho phép Safari.",
        "Quay lại đây, bấm Thử lại và chọn Cho phép khi điện thoại hỏi."]
      : ["Bấm biểu tượng ngay cạnh địa chỉ trang trên Chrome, mở phần Quyền, bật Vị trí.",
        "Vẫn chưa được: bật Vị trí của điện thoại, rồi vào Cài đặt, Ứng dụng, Chrome, Quyền và cho phép Vị trí.",
        "Quay lại đây, bấm Thử lại và chọn Cho phép khi điện thoại hỏi."];
  }

  // Vẽ lại phần quyền + nút chấm công theo tình trạng GPS
  function updatePunch() {
    $("permissionBox").hidden = !gpsDenied;
    $("btnPunch").hidden = gpsDenied;
    if (gpsDenied) $("permissionSteps").replaceChildren(...permissionSteps().map((text) => Object.assign(document.createElement("li"), { textContent: text })));
    const ready = !gpsDenied && Boolean(position || gpsError);
    $("btnPunch").disabled = sending || !ready;
    $("gpsStatus").textContent = gpsDenied || position ? "" : gpsError || "Đang chuẩn bị, bấm Cho phép nếu điện thoại hỏi.";
    if (autoPunch && ready) {
      autoPunch = false;
      punch();
    }
  }

  $("btnRetryPermission").addEventListener("click", () => location.reload());

  function startGps() {
    position = null;
    gpsError = "";
    gpsDenied = false;
    gpsWatch = navigator.geolocation.watchPosition((p) => {
      const now = { lat: p.coords.latitude, lng: p.coords.longitude, acc: p.coords.accuracy };
      if (!position || now.acc <= position.acc) position = now;
      updatePunch();
    }, (e) => {
      if (e.code === 1) gpsDenied = true;
      else gpsError = "Chưa lấy được vị trí, ra chỗ thoáng hơn hoặc bật Vị trí trên điện thoại.";
      updatePunch();
    }, { enableHighAccuracy: true, maximumAge: 0, timeout: 20000 });
    updatePunch();
  }

  function stopGps() {
    if (gpsWatch !== null) navigator.geolocation.clearWatch(gpsWatch);
    gpsWatch = null;
  }

  async function waitGps() {
    const end = Date.now() + GPS_WAIT_MS;
    while (Date.now() < end && !(position && position.acc <= GPS_GOOD_METERS)) {
      await new Promise((r) => setTimeout(r, 200));
    }
  }

  // ---------- Chấm công ----------
  function startPunch(account) {
    nextType = account.next;
    $("punchName").textContent = account.name;
    $("punchSince").textContent = !account.since ? "" : nextType === "out" ? `Đã vào ca lúc ${account.since}`
      : `Đã ra ca lúc ${account.since}. Bấm bên dưới là vào ca mới.`;
    $("btnPunch").textContent = nextType === "out" ? "Chấm RA ca" : account.since ? "Chấm VÀO ca mới" : "Chấm VÀO ca";
    $("btnPunch").dataset.type = nextType;
    autoPunch = justScanned && account.auto;
    justScanned = false;
    show("screenPunch");
    startGps();
  }

  async function punch() {
    const btn = $("btnPunch");
    const label = btn.textContent;
    $("punchError").textContent = "";
    sending = true;
    updatePunch();
    btn.textContent = `Đang chấm ${nextType === "out" ? "RA" : "VÀO"} ca...`;
    await waitGps();
    const data = await call("cc_punch", { expect: nextType, ...position });
    sending = false;
    updatePunch();
    btn.textContent = label;
    if (data.ok) {
      showDone(data);
      return closeSoon();
    }
    if (data.error === "phone") {
      stopGps();
      show("screenLogin");
    } else if (data.error === "changed") {
      // Lần gửi trước đã ghi nhưng rớt mạng lúc trả lời
      stopGps();
      startPunch(data.account);
      $("punchError").textContent = data.account.next === "out"
        ? `Lượt VÀO đã được ghi lúc ${data.account.since}, không cần chấm lại.`
        : "Lượt RA đã được ghi, không cần chấm lại.";
    } else {
      $("punchError").textContent = ERRORS[data.error] || ERRORS.server;
    }
  }

  $("btnPunch").addEventListener("click", punch);

  // Cả màn hình 1 màu: xanh = vào ca, cam = ra ca (cham-cong.css)
  function showDone(data) {
    stopGps();
    history.replaceState(null, "", `#xong-${data.type}-${data.time}`);
    document.body.dataset.done = data.type;
    $("doneTitle").textContent = data.type === "out" ? "Ra ca" : "Vào ca";
    $("doneTime").textContent = data.time;
    $("doneName").textContent = data.name || "";
    show("screenDone");
  }

  // ---------- Tự đóng, đỡ đầy tab ----------
  // Trình duyệt chỉ cho đóng tab chưa đi qua trang nào khác (đúng kiểu tab mở từ mã QR). Không cho thì trang vẫn còn, đổi thành câu nhắc
  function closePage(whenStillOpen) {
    stopGps();
    window.close();
    setTimeout(whenStillOpen, 500);
  }

  function closeDone() {
    $("doneBar").hidden = true;
    closePage(() => { $("doneClose").textContent = "Đóng trang này được rồi"; });
  }

  function closeSoon() {
    $("doneBar").style.animationDuration = `${CLOSE_SECONDS}s`;
    $("doneBar").hidden = false;
    setTimeout(closeDone, CLOSE_SECONDS * 1000);
    // Thoát ra màn hình chính / sang app khác / tắt màn hình: đóng ngay, vì trang chạy ngầm bị điện thoại cho ngủ
    document.addEventListener("visibilitychange", () => { if (document.hidden) closeDone(); });
  }

  // Vừa quét mã: báo các tab chấm công cũ còn mở tự đóng (tab đang gửi dữ liệu thì để yên)
  function closeOldTabs() {
    if (!("BroadcastChannel" in window)) return;
    const channel = new BroadcastChannel("cham-cong");
    channel.onmessage = () => {
      if (!sending) closePage(() => showMessage("Trang này đã cũ, đóng lại được rồi. Muốn chấm công thì quét lại mã."));
    };
    if (justScanned) channel.postMessage("vua-quet");
  }

  // ---------- Bắt đầu ----------
  async function start() {
    showMessage("Đang mở...");
    const data = await call("cc_open", {});
    if (!data.ok) return showMessage((ERRORS[data.error] || ERRORS.server) + " Tải lại trang để thử lại.");
    if (data.account) startPunch(data.account);
    else show("screenLogin");
  }

  // Bấm nút Quay lại về trang đã chấm xong: trình duyệt hiện lại trang cũ, phải hỏi lại đang vào hay ra ca
  window.addEventListener("pageshow", (e) => { if (e.persisted) location.reload(); });
  closeOldTabs();
  if (finished) {
    showDone({ type: finished[1], time: finished[2] });
    closeDone();
  } else {
    start();
  }
})();
