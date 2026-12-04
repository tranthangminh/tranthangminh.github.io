// Thiết lập hành vi mở Side Panel khi click vào biểu tượng Extension
chrome.runtime.onInstalled.addListener(() => {
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
  }
});

// Báo tin nhắn Messenger / Fanpage / Zalo / Shopee / TikTok Shop (notify/)
importScripts("notify/notify-sources.js", "notify/notify-background.js");

// Thiết lập lại khi service worker khởi chạy
if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
}