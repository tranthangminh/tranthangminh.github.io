// Báo tin nhắn - chuông (chạy trong trang ẩn offscreen do notify-background.js tạo).
// Tiếng "ting - tong" 2 nốt nhẹ, tròn (sóng sin, lên / tắt êm, không chói), tạo bằng Web Audio - không cần file âm thanh.
// Nhận HP_NOTIFY_SOUND: action "loop" = kêu ngay rồi lặp mỗi 4 giây (gọi lại khi đang kêu chỉ cập nhật âm lượng),
// "once" = kêu 1 lần (Nghe thử), "stop" = im.
(function () {
  const REPEAT_MS = 4000;
  let ctx = null;
  let timer = null;
  let volume = 0.5;

  function note(freq, start, dur, gain) {
    const osc = ctx.createOscillator();
    const amp = ctx.createGain();
    osc.type = "sine";
    osc.frequency.value = freq;
    // Lên nhanh, tắt dần theo hàm mũ: tiếng như chuông nhỏ, không bị "bụp"
    amp.gain.setValueAtTime(0.0001, start);
    amp.gain.exponentialRampToValueAtTime(gain, start + 0.02);
    amp.gain.exponentialRampToValueAtTime(0.0001, start + dur);
    osc.connect(amp).connect(ctx.destination);
    osc.start(start);
    osc.stop(start + dur + 0.05);
  }

  function chime() {
    ctx = ctx || new AudioContext();
    if (ctx.state === "suspended") ctx.resume();
    const g = Math.max(0.0002, 0.35 * volume);
    const t = ctx.currentTime + 0.02;
    // Mi6 rồi Si5 (quãng 4 đi xuống), kèm bội âm nhẹ cho tròn tiếng
    note(1318.5, t, 0.55, g);
    note(2637, t, 0.25, g * 0.12);
    note(987.8, t + 0.22, 0.75, g);
    note(1975.5, t + 0.22, 0.3, g * 0.1);
  }

  chrome.runtime.onMessage.addListener(msg => {
    if (msg?.type !== "HP_NOTIFY_SOUND") return;
    if (typeof msg.volume === "number") volume = Math.min(1, Math.max(0, msg.volume / 100));
    if (msg.action === "stop") {
      clearInterval(timer);
      timer = null;
    } else if (msg.action === "once") {
      chime();
    } else if (msg.action === "loop" && !timer) {
      chime();
      timer = setInterval(chime, REPEAT_MS);
    }
  });
})();
