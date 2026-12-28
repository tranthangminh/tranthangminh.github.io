/**
 * Trang chấm công trên điện thoại (Harry Perfume). Mở bằng mã QR cố định (extension hoặc bản in dán ở shop).
 * VÀO ca: chụp ảnh rồi gửi. RA ca: không chụp, quét mã là tự chấm; mở lại trang cũ hoặc vừa vào ca thì phải bấm nút.
 * VÀO ca phải cho phép cả Camera lẫn Vị trí, RA ca chỉ cần Vị trí; cho phép rồi mà máy không bắt được GPS thì vẫn chấm được.
 * Không hiện khoảng cách, sai số GPS hay cảnh báo cho nhân viên: chỉ chủ shop thấy trên sheet.
 * Trang này chỉ gửi ảnh, GPS; mọi kiểm tra + giờ giấc nằm ở web app (google-extension.js PHẦN 5).
 * Không có bí mật nào trong file này. Điện thoại lưu: cc_device (mã ngẫu nhiên của máy), cc_phone (phiên chấm công), cc_last_out (lần ra ca gần nhất, để nhắc)
 */
(function () {
  // Giống EXTENSION_API_URL trong repo Harry Perfume Extension: common/api-config.js
  const API_URL = "https://script.google.com/macros/s/AKfycbyiD-3wbAxaWn0GEaFArMjj3RzD1bIrctsDvEWZNFHvbVIDZ3Kr_jXemj4yftqfOCqD/exec";
  const PHOTO_SIZE = 480;
  const GPS_WAIT_MS = 10000;     // bấm chấm công mà chưa có GPS thì chờ thêm tối đa chừng này
  const GPS_GOOD_METERS = 60;
  const CLOSE_SECONDS = 10;      // chấm xong thì tự đóng trang

  const ERRORS = {
    network: "Không kết nối được, kiểm tra mạng rồi thử lại.",
    wrong: "Sai tài khoản hoặc mật khẩu.",
    locked: "Sai mật khẩu quá 5 lần, tài khoản này bị khóa 15 phút.",
    permission: "Tài khoản này chưa được cấp quyền, báo chủ shop.",
    photo: "Ảnh chụp bị lỗi, bấm chụp lại.",
    server: "Google đang lỗi, thử lại sau ít phút."
  };

  const $ = (id) => document.getElementById(id);
  // Đường dẫn trong mã QR không có #. Mở xong thì gắn # vào, nên trang được tải lại / mở lại từ tab cũ không tính là vừa quét
  let justScanned = location.hash === "";
  history.replaceState(null, "", "#da-mo");
  let autoOut = false; // vừa quét + đang trong ca: có vị trí là tự chấm RA
  let nextType = "in";
  let stream = null;
  let position = null; // lần đọc GPS chính xác nhất
  let gpsWatch = null;
  let gpsError = "";      // đã cho phép nhưng máy chưa lấy được vị trí
  let gpsDenied = false;
  let cameraDenied = false;
  let cameraReady = false;
  let sending = false;

  // ---------- Chung ----------
  function show(id) {
    document.querySelectorAll(".screen").forEach((el) => { el.hidden = el.id !== id; });
  }

  function showMessage(text) {
    stopSensors();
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

  // ---------- Camera + GPS ----------
  function permissionSteps() {
    return /iPhone|iPad/.test(navigator.userAgent)
      ? ["Bấm nút ngay cạnh địa chỉ trang trên Safari, mở phần cài đặt trang web, đặt Camera và Vị trí thành Cho phép.",
        "Vẫn chưa được: mở Cài đặt của iPhone, phần Quyền riêng tư và Bảo mật, bật Dịch vụ định vị rồi cho phép Safari.",
        "Quay lại đây, bấm Thử lại và chọn Cho phép khi điện thoại hỏi."]
      : ["Bấm biểu tượng ngay cạnh địa chỉ trang trên Chrome, mở phần Quyền, bật Camera và Vị trí.",
        "Vẫn chưa được: bật Vị trí của điện thoại, rồi vào Cài đặt, Ứng dụng, Chrome, Quyền và cho phép Camera, Vị trí.",
        "Quay lại đây, bấm Thử lại và chọn Cho phép khi điện thoại hỏi."];
  }

  // Vẽ lại phần quyền + nút chấm công theo tình trạng camera, GPS
  function updatePunch() {
    const needCamera = nextType === "in";
    const denied = [needCamera && cameraDenied && "Camera", gpsDenied && "Vị trí"].filter(Boolean);
    const blocked = denied.length > 0;
    $("permissionBox").hidden = !blocked;
    $("cameraBox").hidden = blocked || !needCamera;
    $("btnPunch").hidden = blocked;
    if (blocked) {
      $("permissionTitle").textContent = `Cần cho phép ${denied.join(" và ")} mới chấm công được`;
      $("permissionSteps").replaceChildren(...permissionSteps().map((text) => Object.assign(document.createElement("li"), { textContent: text })));
    }
    const waiting = !position && !gpsError;
    $("btnPunch").disabled = sending || blocked || (needCamera && !cameraReady) || waiting;
    $("gpsStatus").textContent = blocked || position ? "" : gpsError || "Đang chuẩn bị, bấm Cho phép nếu điện thoại hỏi.";
    if (autoOut && !$("btnPunch").disabled) {
      autoOut = false;
      punch();
    }
  }

  $("btnRetryPermission").addEventListener("click", () => location.reload());

  async function startCamera() {
    cameraReady = cameraDenied = false;
    $("cameraStatus").textContent = "";
    if (!navigator.mediaDevices) {
      $("cameraStatus").textContent = "Trình duyệt này không mở được camera. Mở trang bằng Safari hoặc Chrome (quét bằng camera của điện thoại, không quét bằng Zalo).";
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
      $("video").srcObject = stream;
      await $("video").play();
      cameraReady = true;
    } catch (e) {
      cameraDenied = e.name === "NotAllowedError";
      if (!cameraDenied) $("cameraStatus").textContent = "Không mở được camera. Tắt ứng dụng khác đang dùng camera rồi tải lại trang.";
    }
    updatePunch();
  }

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

  function stopSensors() {
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (gpsWatch !== null) navigator.geolocation.clearWatch(gpsWatch);
    stream = null;
    gpsWatch = null;
  }

  async function waitGps() {
    const end = Date.now() + GPS_WAIT_MS;
    while (Date.now() < end && !(position && position.acc <= GPS_GOOD_METERS)) {
      await new Promise((r) => setTimeout(r, 200));
    }
  }

  // Ảnh vuông giữa khung hình, đúng phần đang thấy trên màn hình
  function takePhoto() {
    const video = $("video");
    const side = Math.min(video.videoWidth, video.videoHeight);
    if (!side) return "";
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = PHOTO_SIZE;
    canvas.getContext("2d").drawImage(video, (video.videoWidth - side) / 2, (video.videoHeight - side) / 2, side, side, 0, 0, PHOTO_SIZE, PHOTO_SIZE);
    return canvas.toDataURL("image/jpeg", 0.75).split(",")[1];
  }

  // ---------- Chấm công ----------
  // Giờ ra ca gần nhất trên máy này (cc_last_out), chỉ tính trong ngày làm việc (từ 4 giờ sáng, giống web app). Chỉ để nhắc khi quét lại
  const workDay = () => new Date(Date.now() - 4 * 60 * 60 * 1000).toDateString();

  function lastOutToday() {
    const [day, time] = (localStorage.getItem("cc_last_out") || "").split("|");
    return day === workDay() ? time : "";
  }

  function setNext(account) {
    nextType = account.next;
    $("punchName").textContent = account.name;
    const lastOut = lastOutToday();
    $("punchSince").textContent = nextType === "out" ? `Đã vào ca lúc ${account.since}`
      : lastOut ? `Đã ra ca lúc ${lastOut}. Chụp bên dưới là vào ca mới.` : "";
    $("btnPunch").textContent = nextType === "out" ? "Chấm RA ca" : "Chụp và chấm VÀO ca";
  }

  function startPunch(account) {
    setNext(account);
    autoOut = justScanned && Boolean(account.auto);
    justScanned = false;
    show("screenPunch");
    if (nextType === "in") startCamera();
    startGps();
  }

  async function punch() {
    const btn = $("btnPunch");
    const label = btn.textContent;
    const photo = nextType === "in" ? takePhoto() : "";
    $("punchError").textContent = photo || nextType === "out" ? "" : ERRORS.photo;
    if (!photo && nextType === "in") return;
    sending = true;
    updatePunch();
    btn.textContent = nextType === "out" ? "Đang chấm RA ca..." : "Đang gửi...";
    await waitGps();
    const data = await call("cc_punch", { expect: nextType, photo, ...position });
    sending = false;
    updatePunch();
    btn.textContent = label;
    if (data.ok) return showDone(data);
    if (data.error === "phone") {
      stopSensors();
      show("screenLogin");
    } else if (data.error === "changed") {
      // Lần gửi trước đã ghi nhưng rớt mạng lúc trả lời
      stopSensors();
      startPunch(data.account);
      $("punchError").textContent = data.account.next === "out"
        ? `Lượt VÀO đã được ghi lúc ${data.account.since}, không cần chấm lại.`
        : "Lượt RA đã được ghi, không cần chấm lại.";
    } else {
      $("punchError").textContent = ERRORS[data.error] || ERRORS.server;
    }
  }

  $("btnPunch").addEventListener("click", punch);

  function showDone(data) {
    stopSensors();
    if (data.type === "out") localStorage.setItem("cc_last_out", `${workDay()}|${data.time}`);
    $("doneTitle").textContent = `Đã chấm ${data.type === "out" ? "RA" : "VÀO"} ca`;
    $("doneTime").textContent = data.time;
    show("screenDone");
    closeSoon();
  }

  // ---------- Tự đóng, đỡ đầy tab ----------
  // Trình duyệt chỉ cho đóng tab chưa đi qua trang nào khác (đúng kiểu tab mở từ mã QR). Không cho thì trang vẫn còn, đổi thành câu nhắc
  function closePage(whenStillOpen) {
    stopSensors();
    window.close();
    setTimeout(whenStillOpen, 500);
  }

  function closeSoon() {
    let left = CLOSE_SECONDS;
    const close = () => {
      clearInterval(timer);
      closePage(() => {
        $("doneCountdown").hidden = $("btnCloseNow").hidden = true;
        $("doneClose").textContent = "Xong rồi, đóng trang này được rồi.";
      });
    };
    const tick = () => {
      $("doneSeconds").textContent = left;
      if (left <= 0) return close();
      left--;
      $("doneRing").style.strokeDashoffset = 100 - left * 100 / CLOSE_SECONDS; // vơi dần trong đúng 1 giây (transition)
    };
    $("btnCloseNow").addEventListener("click", close);
    const timer = setInterval(tick, 1000);
    tick();
    // Thoát ra màn hình chính / sang app khác / tắt màn hình: đóng ngay, vì trang chạy ngầm bị điện thoại cho ngủ, không đếm tiếp
    document.addEventListener("visibilitychange", () => { if (document.hidden) close(); });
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
  start();
})();
