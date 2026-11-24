// Hằng số trạng thái mặc định (Single Source of Truth)
const DEFAULT_SETTINGS = Object.freeze({
  theme: "dark",
  hidePrices: false,
  lastPayloadSizeBytes: 0
});

if (typeof window !== "undefined") {
  window.DEFAULT_SETTINGS = DEFAULT_SETTINGS;
}

// StorageHelper: Wrapper giúp đọc/ghi dữ liệu qua chrome.storage.local (quyền "storage" + "unlimitedStorage" trong manifest,
// không giới hạn dung lượng). Có fallback tự động sang localStorage nếu chạy ngoài môi trường extension.
// set() trả về true / false (false = không lưu được, vd localStorage hết chỗ) để nơi gọi báo người dùng.
//
// Chuyển dữ liệu cũ: trước khi có quyền "storage", mọi thứ nằm trong localStorage (giới hạn ~5 triệu ký tự, ghi quá thì mất).
// Lần đầu chạy với chrome.storage: chép mọi khóa localStorage chưa có sang chrome.storage, rồi xóa khỏi localStorage
// (giải phóng chỗ) - trừ các khóa nhỏ còn được đọc thẳng từ localStorage để áp ngay trước khi vẽ (LOCAL_DIRECT_KEY).
const STORAGE_MIGRATED_FLAG = "__migratedFromLocalStorage";
const LOCAL_DIRECT_KEY = /^theme$|^stats|^costChecker|ShowLargeImage$/;

const STORAGE_HAS_CHROME = typeof chrome !== "undefined" && chrome.storage && chrome.storage.local;
let storageMigrationPromise = null;

function migrateFromLocalStorage() {
  if (!storageMigrationPromise) {
    storageMigrationPromise = new Promise((resolve) => {
      chrome.storage.local.get(null, (existing) => {
        if (chrome.runtime?.lastError || existing[STORAGE_MIGRATED_FLAG]) {
          resolve();
          return;
        }
        const toCopy = { [STORAGE_MIGRATED_FLAG]: true };
        const toRemove = [];
        try {
          for (let i = 0; i < localStorage.length; i++) {
            const key = localStorage.key(i);
            let value;
            try {
              value = JSON.parse(localStorage.getItem(key));
            } catch (e) {
              value = localStorage.getItem(key);
            }
            if (existing[key] === undefined) toCopy[key] = value;
            if (!LOCAL_DIRECT_KEY.test(key)) toRemove.push(key);
          }
        } catch (e) {
          // localStorage bị chặn: không có gì để chuyển
        }
        chrome.storage.local.set(toCopy, () => {
          if (!chrome.runtime?.lastError) {
            toRemove.forEach(key => {
              try {
                localStorage.removeItem(key);
              } catch (e) {}
            });
          }
          resolve();
        });
      });
    });
  }
  return storageMigrationPromise;
}

const StorageHelper = {
  get: async function (key, defaultValue = null) {
    if (STORAGE_HAS_CHROME) {
      await migrateFromLocalStorage();
      return new Promise((resolve) => {
        chrome.storage.local.get([key], (result) => {
          if (chrome.runtime?.lastError) {
            resolve(defaultValue);
          } else {
            resolve(result[key] !== undefined ? result[key] : defaultValue);
          }
        });
      });
    }
    try {
      const val = localStorage.getItem(key);
      return val !== null ? JSON.parse(val) : defaultValue;
    } catch (e) {
      // Fallback an toàn khi localStorage bị chặn hoặc chuỗi JSON hỏng
      return defaultValue;
    }
  },

  set: async function (key, value) {
    if (STORAGE_HAS_CHROME) {
      await migrateFromLocalStorage();
      return new Promise((resolve) => {
        chrome.storage.local.set({ [key]: value }, () => {
          resolve(!chrome.runtime?.lastError);
        });
      });
    }
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (e) {
      // localStorage hết chỗ / bị chặn
      return false;
    }
  },

  remove: async function (key) {
    if (STORAGE_HAS_CHROME) {
      await migrateFromLocalStorage();
      return new Promise((resolve) => {
        chrome.storage.local.remove([key], () => {
          resolve();
        });
      });
    }
    try {
      localStorage.removeItem(key);
    } catch (e) {
      // Bỏ qua nếu key không tồn tại
    }
  }
};
