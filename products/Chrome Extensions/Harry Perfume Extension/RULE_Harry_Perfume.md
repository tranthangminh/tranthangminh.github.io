# HARRY PERFUME EXTENSION - QUY CHUẨN VÀ NGUYÊN TẮC NGHIỆP VỤ (SSOT)
> **Tài liệu chuẩn (Single Source of Truth - SSOT)** cho toàn bộ logic vận hành, xử lý dữ liệu và giao diện của Harry Perfume Chrome Extension. Mọi tính năng phát triển mới hoặc bảo trì đều bắt buộc đối chiếu với tài liệu này để đảm bảo tính nhất quán và triệt tiêu nguy cơ hồi quy mã nguồn (regression).

---

# 1. QUY CHUẨN DÙNG CHUNG (COMMON & ARCHITECTURE)

## 1.1. Kiến trúc thư mục dùng chung (`common/`) & Thẩm định mã nguồn SSOT (Anti-Bloat 1.1.5)
1. **Nguyên tắc chia sẻ dùng chung**:
   - Mọi hàm tiện ích, thuật toán hoặc module dùng chéo từ 2 tab trở lên bắt buộc phải được đưa vào thư mục `common/` (thay vì viết lặp lại ở từng tab riêng lẻ).
   - Danh mục module chuẩn:
     - `common/product-search.js`: Tìm kiếm & xếp hạng nước hoa thông minh (Tiered Best-Match Scoring).
     - `common/formatters.js`: Định dạng tiền tệ VNĐ, làm sạch chuỗi, loại bỏ dấu tiếng Việt `removeAccents`, chống XSS `escHtml`, `escAttr`, debounce và bộ bắt lỗi ảnh CSP capture-phase toàn cục.
     - `common/date-helper.js`: Xử lý ngày tháng chuẩn `DD/MM/YYYY`, so sánh và chuyển đổi thời gian (`parseDateValue`, `sortItemsByDateDesc`).
     - `common/toast.js`: Quản lý thông báo Toast nhanh góc màn hình với icon và màu sắc trạng thái (`showToast`).
     - `common/modal-controller.js`: Bộ điều khiển popup/modal tự động xử lý backdrop click và phím `Escape`, kèm hộp xác nhận dùng chung `confirmAction(message, okLabel)`.
     - `common/auth-helper.js`: Quản lý phiên Quản Trị Viên (`checkIsAdminLoggedIn`, `getCurrentAdminUser`, `setAdminLoginSession`, `clearAdminLoginSession`).
     - `common/mini-window.js`: Quản lý mở Extension dạng Cửa sổ Mini Window độc lập (`chrome.windows.create`, 420x720px).
2. **Thẩm định Anti-Bloat 1.1.5 (Tuyệt đối tuân thủ SSOT)**:
   - Khi hàm hoặc tiện ích đã được định nghĩa tại `common/` và nạp sẵn vào DOM (`panel.html`), mọi file script con (`panel.js`, `perfume-search.js`, `order.js`, `import.js`, `stats/*.js`...) **phải gọi trực tiếp hàm đó**.
   - **Nghiêm cấm phòng thủ thái quá**: Tuyệt đối không viết `typeof func === "function" ? func(...) : fallback` hoặc viết lại logic lặp để dự phòng khi thứ tự nạp script đã được đảm bảo chắc chắn.
   - **Triệt tiêu toàn diện Dead Code & Listener trùng lặp**: Không lưu lại thẻ DOM thừa (như datalist mồ côi đã chuyển sang combobox động). Không gắn lặp lại các listener đóng modal trên nền mờ hoặc phím Escape khi `modal-controller.js` đã phụ trách.

## 1.2. Tài khoản quản trị & Bảo mật (Auth & Security)
1. **Danh sách tài khoản hợp lệ**:
   - Gồm đúng 3 tài khoản: `Dương`, `Quân`, `Minh` (không phân biệt chữ hoa/thường khi kiểm tra đăng nhập).
   - Đã xóa bỏ vĩnh viễn tài khoản cũ (`harryparfym`).
2. **Mật khẩu**:
   - Mỗi tài khoản một mật khẩu, khai báo trong `ADMIN_PASSWORDS` (`panel.js`, khóa là tên không dấu: `duong`, `quan`, `minh`). Dương và Quân dùng chung mật khẩu cũ, **Minh có mật khẩu riêng**. Không chép mật khẩu vào tài liệu này.
3. **Phân quyền tính năng**:
   - Chỉ khi đăng nhập quản trị thành công (`isAdminLoggedIn === true`), tab **Nhập**, tab **Thống Kê**, tab **Mini Tools** và nút xem giá vốn/sửa giá mới được phép kích hoạt và hiển thị.
   - **Quy tắc dấu "."**: tool hoặc trang Google Sheet trong Mini Tools có tên bắt đầu bằng dấu `.` viết sát chữ (vd `.Kiểm tra Tên & Dung Tích`) **chỉ hiện với tài khoản Minh**; tài khoản khác ẩn hẳn (không thấy, không bấm được). Kiểm tra lại mỗi lần mở tab Mini Tools (`applyOwnerOnlyCards` + `OWNER_ONLY_PREFIX` trong `mini-tools.js`). Thêm tool/sheet riêng cho Minh chỉ cần đặt tên có `.` ở đầu; tool cho mọi tài khoản thì tên **không** được bắt đầu bằng `.`.
   - Khi đăng xuất: tự động xóa sạch dữ liệu nhạy cảm trên DOM và RAM, tự động chuyển về tab Nước Hoa.

## 1.3. Bộ máy tìm kiếm nước hoa thống nhất (Tiered Best-Match Scoring)
1. **Thuật toán phân tầng ưu tiên (Scoring Engine)**:
   - Kế thừa và nâng cấp từ thuật toán đếm từ trùng của tool Matcher cũ (nay là `mini-tools/name-normalizer-parser.js`, xem §8.3) kết hợp cơ chế phân tầng độ ưu tiên:
     - **Tier 1 (100.000đ)**: Khớp tuyệt đối 100% từng chữ cái (`name` hoặc `tenrutgon`).
     - **Tier 2 (50.000đ)**: Bắt đầu bằng chuỗi tìm kiếm (StartsWith).
     - **Tier 3 (20.000đ)**: Chứa nguyên cụm chuỗi tìm kiếm liền khối (`includes`).
     - **Tier 4 (10.000đ)**: Chứa tất cả các từ khóa gõ vào (AND Multi-Token match).
     - **Tier 5 (Fuzzy Overlap)**: Khớp từng phần từ khóa theo số lượng từ trùng (`matchedCount`) và độ tương quan Jaccard Index.
2. **Xử lý linh hoạt từ khóa thừa**:
   - Khi người dùng gõ từ khóa chưa có trong kho (ví dụ: *"Clive Christian Town and Country"*), thuật toán vẫn bắt được các từ khóa trùng (*"Clive Christian"*) và đẩy các sản phẩm liên quan gần nhất lên đầu bảng thay vì trả về 0 kết quả.
3. **Phạm vi áp dụng đồng bộ toàn Extension**:
   - **Tab Nước hoa**: `performSearch(keyword)` trong `perfume-search.js`.
   - **Tab Đơn hàng**: `handleOrderSearch(query)` trong `order.js`.
   - **Tab Nhập hàng**: Menu gợi ý combobox trên từng thẻ kiện hàng và form thêm mới (`import.js`).

## 1.4. Quy chuẩn hiển thị ảnh chai nước hoa (Product Thumbnails & CSP)
1. **Hiển thị trực quan trước tên sản phẩm**:
   - Ở mỗi dòng sản phẩm trên thẻ kiện hàng hoặc trong form thêm mới kiện hàng, hiển thị ảnh chai nước hoa thu nhỏ (`.import-prod-thumb`, `.sender-item-thumb`) ngay trước tên sản phẩm nếu có trong kho dữ liệu sản phẩm `allProducts`.
   - Kích thước chuẩn: `26x26px` (trong tab Nhập) hoặc `36x36px` (trong tab Thống kê), bo góc `4-6px`, viền mờ tinh tế, `object-fit: contain` giữ nguyên vẹn tỉ lệ chai nước hoa, căn giữa thẳng hàng.
2. **Cơ chế khớp ảnh chính xác 100% từng chữ cái (`getProductImageByName`)**:
   - Tra cứu trực tiếp từ kho dữ liệu sản phẩm `allProducts`.
   - **Bắt buộc khớp chính xác 100% từng ký tự** (letter-by-letter exact match): Tên nhập vào phải khớp hoàn toàn với `name` hoặc `tenrutgon` của sản phẩm (hỗ trợ cả có dấu hoặc không dấu nguyên chuỗi).
   - **Tuyệt đối nghiêm cấm**: Không sử dụng tìm kiếm gần đúng hay chuỗi con `includes()`, không khớp khi người dùng mới gõ dở vài ký tự.
   - **Nguyên tắc hiển thị / ẩn ảnh tức thì**:
     - Khi tên chưa được chốt xong (đang gõ dở, gõ sai dù chỉ 1 ký tự, hoặc xóa bớt ký tự): Ảnh phải **biến mất ngay lập tức** (`display: none; src: ""`).
     - Chỉ khi người dùng chọn từ danh sách gợi ý combobox/dropdown/datalist HOẶC gõ chốt xong đúng 100% từng chữ cái thì ảnh chai nước hoa mới xuất hiện.
3. **Bảo toàn DOM và xử lý ảnh lỗi chuẩn CSP (No inline onerror)**:
   - Thẻ `img.import-prod-thumb` luôn được tạo sẵn tĩnh trong DOM lúc dựng thẻ (`display: none` nếu chưa có ảnh). Khi cập nhật ảnh, chỉ đổi `style.display` và gán/xóa `src`. Tuyệt đối không dùng `insertBefore` làm mất focus ô nhập.
   - TUYỆT ĐỐI không chèn thuộc tính inline `onerror="..."` vào HTML để tránh vi phạm chính sách bảo mật CSP (`script-src 'self'`) của Chrome Extension Manifest V3. Toàn bộ ảnh hỏng được tự động ẩn mượt mà thông qua bộ lắng nghe lỗi capture toàn cục `window.addEventListener('error', ..., true)` trong `common/formatters.js`, tuyệt đối không để lộ biểu tượng ảnh gãy (broken image icon).
4. **Ảnh dự phòng từ Fragrantica** (`fillProductImages` + `getFragranticaThumbUrl` trong `common/formatters.js`): chai có cột `img` trống / `-` / không phải link mà có `fragrantica_id` là số → `img` = `https://fimgs.net/mdimg/perfume-thumbs/dark-375x500.<ID>.2x.avif` (ảnh chai 750×1000 nền tối, AVIF), đánh dấu `img_from_fragrantica = true`. **Ảnh trên sheet luôn ưu tiên.** Gọi ngay khi nạp danh sách Nước Hoa: `panel.js` (tải từ Apps Script + đọc cache `cachedProducts`) và `ToolShell.loadProducts` (Mini Tools) → mọi chỗ dùng `prod.img` (danh sách, chi tiết, Mùi tương tự, Xem gần đây, Đơn hàng, preview Note Hương, thumbnail Mini Tools) đều có ảnh. Copy ảnh chính vẫn được (`copyImage` vẽ lại thành PNG). Thử thật 26/11/2026: Aventus 9828, Burberry Weekend 1000, Santal 33 12201, Sauvage 31861 đều có ảnh; ID không tồn tại → ảnh lỗi (bộ bắt lỗi ảnh toàn cục ẩn đi). Cùng thư mục còn `375x500.<ID>.avif` (nền sáng, 375×500) nếu sau này cần.

## 1.5. Quy chuẩn Modal / Popup toàn hệ thống (Unified Modal Standard)
1. **Cấu trúc DOM phân tầng chuẩn 100%**:
   - Áp dụng thống nhất cho tất cả các popup/modal trong Extension (`#addCardModal`, `#orderManualModal`, `#orderItemPriceModal`, `#orderPromoModal`, `#modalAddImport`, `#loginModal`):
     - **Lớp phủ nền (Backdrop overlay)**: `.modal-overlay` (`background: rgba(0, 0, 0, 0.75); backdrop-filter: blur(4px); position: fixed; inset: 0; z-index: 10000; display: flex; justify-content: center; align-items: center; animation: fadeIn 0.2s ease-out;`). Bắt buộc `padding: 0 !important;` trên toàn bộ overlay để tránh co rút bề ngang trong Sidepanel hoặc Mini Window.
     - **Hộp thoại trung tâm**: `.modal-content` (`background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 12px; padding: 16px; box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5); display: flex; flex-direction: column; animation: slideUp 0.2s ease-out;`).
     - **Tiêu đề bảng**: `.modal-header` gồm `h4` (`font-size: 14px; font-weight: 700; color: var(--gold-primary);`) và nút đóng `.modal-close-btn` (`&times;`, `cursor: pointer; font-size: 20px; line-height: 1;`). Phân cách bằng `border-bottom: 1px solid var(--border-color); padding-bottom: 8px; margin-bottom: 12px;`.
     - **Thân nội dung**: `.modal-body` (tự động cuộn `overflow-y: auto` khi nội dung dài, không đặt padding ngang lớn gây thụt lề kép).
     - **Chân trang hành động**: `.modal-footer` (`display: flex; justify-content: flex-end; gap: 8px; border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 8px;`).
2. **Quy chuẩn Form Group & Nút bấm**:
   - Dùng class chuẩn `.form-group` cho mọi trường nhập liệu. Nhãn `.form-group label` màu xám dịu mắt `color: var(--text-secondary); font-size: 11px; font-weight: bold;`.
   - Nút Hủy / Đóng: Bắt buộc dùng `.btn-secondary` (`Hủy`).
   - Nút Hành động chính: Bắt buộc dùng `.btn-primary` nền vàng gold thương hiệu.
   - Đóng modal tự động khi click vào vùng nền mờ bên ngoài (`backdrop click`) hoặc nhấn phím `Escape`.

## 1.6. Hệ thống thông báo Toast (No Browser Popups)
1. **Nghiêm cấm dùng `window.confirm()` và `window.alert()`**:
   - Tuyệt đối không sử dụng bất kỳ hộp thoại mặc định nào của trình duyệt (browser dialog) trong Extension.
2. **Sử dụng hệ thống Toast nội bộ (`showToast`)**:
   - Mọi thông báo hủy chỉnh sửa, lưu thành công, nhắc nhở hoặc lỗi mạng bắt buộc phải được hiển thị qua hàm `showToast(msg, autoHide = true, duration = 2500)` (hoặc `showSuccessToast` / `showWarningToast` / `showErrorToast`) nổi ngay bên dưới thanh tab của Extension.
3. **Hỏi xác nhận trước thao tác xóa / làm mới (`confirmAction`)**:
   - Dùng `await confirmAction("Câu hỏi?", "Nhãn nút")` (trả về `true`/`false`) với modal dùng chung `#confirmModal` cuối `panel.html` (chuẩn Unified Modal Standard). Bấm Hủy, ✕, click nền mờ hoặc nhấn `Escape` đều trả về `false`.
   - Đang áp dụng cho: xóa món khi bớt SL về 0 và Làm mới đơn (tab Đơn hàng), xóa thẻ văn mẫu tự tạo (tab Văn Mẫu).
   - Khi người dùng nhấn `✕ Hủy`: Tự động hoàn tác ngay lập tức và hiện toast `Đã hủy chỉnh sửa.`, không bật popup hỏi lại gây phiền phức.

## 1.7. Quy chuẩn Giao diện Sáng / Tối (Theme Controller: Dark & Light Mode)
1. **Vị trí và Biểu tượng Nút Theme (`#btnThemeToggle`)**:
   - Nằm trên thanh header thương hiệu, đặt **ngay bên phải nút Cập nhật (`#btnRefresh`)**.
   - Sử dụng 2 icon SVG chuẩn từ thư mục `svg/`:
     - Khi đang ở **Giao diện Tối (Dark Mode)**: Nút hiển thị **Biểu tượng Mặt Trời (`svg/light-mode.svg`)** kèm tooltip `"Chuyển sang giao diện Sáng (Light Mode)"`.
     - Khi đang ở **Giao diện Sáng (Light Mode)**: Nút hiển thị **Biểu tượng Mặt Trăng (`svg/dark-mode.svg`)** kèm tooltip `"Chuyển sang giao diện Tối (Dark Mode)"`.
2. **Cơ chế lưu trữ & Khôi phục tức thì (Zero-flicker)**:
   - Lưu lựa chọn qua `StorageHelper.set("theme", nextTheme)` và ghi bản sao đồng bộ vào `localStorage.theme` (`applyThemeUI` trong `panel.js`, `toggleTheme` trong `cost-checker.js`). Lý do: `chrome.storage` là bất đồng bộ, không đọc kịp trước khi trang vẽ.
   - Khi mở Extension: `theme-init.js` (nạp trong `<head>` của `panel.html` và mọi trang `mini-tools/*.html`, không được dùng inline script vì CSP) đọc `localStorage.theme` và gán `data-theme` lên `<html>` trước khi trang vẽ để tránh chớp giao diện. Panel và các cửa sổ Mini Tools dùng chung một giá trị theme.
   - Tự động hiển thị Toast thông báo nhanh: `☀️ Đã bật giao diện Sáng` hoặc `🌙 Đã bật giao diện Tối`.
3. **Quy tắc phối màu và cấu trúc chuẩn trong `theme.css`**:
   - File `theme.css` thiết kế theo chuẩn SSOT & token-only (tương tự chuẩn `MAX - Multi Chat/theme.css`): chỉ khai báo các biến CSS custom properties (`:root`, `[data-theme="dark"]`, `.light-theme`, `[data-theme="light"]`) và class tiện ích `.icon-mask`. Tuyệt đối không viết selector override từng component bên trong `theme.css` (như `[data-theme="light"] .header-container`).
   - Mọi thành phần giao diện toàn hệ thống bắt buộc sử dụng CSS variables (`var(--bg-primary)`, `var(--bg-card)`, `var(--text-primary)`, `var(--border-color)`, `var(--gold-primary)`), cùng các token hiệu ứng dùng chung: `var(--shadow-elevation)` (cho thanh header, menu sort dropdown), `var(--shadow-lg)` (cho modal popup), `var(--bg-hover)` (cho hover tab/button), tuyệt đối không hardcode mã màu cục bộ.
   - **Giao diện Tối (`[data-theme="dark"]`)**: Nền đen `#000000`, card `#1c1c1c`, chữ `#f8f8f8`, viền `#555555`, gold `#e5c158`, chữ trên nền gold `--gold-text: #121214`.
   - **Giao diện Sáng (`[data-theme="light"]`)**: Nền canvas xám dịu mắt `#e9edf2` (triệt tiêu độ chói lóa, tương phản nổi bật với card), nền header/toolbar & card trắng tinh tế `#ffffff`, ô nhập `#f1f4f8`, chữ chính Slate 900 `#0f172a`, chữ phụ Slate 600 `#475569`, viền Slate 300 `#cbd5e1` sắc nét dứt khoát, gold hoàng gia đậm nét `#b8860b`, chữ trên nền gold `--gold-text: #ffffff`.
4. **Bảo toàn ảnh hóa đơn xuất cho khách (`order-canvas.js`)**:
   - Ảnh hóa đơn kết xuất để gửi khách hàng qua Zalo/Facebook luôn được giữ nguyên nền Dark Luxury `#121214` và chữ `#f8f8f8` bất kể người dùng đang duyệt app ở chế độ Sáng hay Tối.

## 1.8. Quy chuẩn Quản lý Icon Vector SVG & Kỹ thuật CSS Masking (`.icon-mask`) (SSOT)
1. **Nghiêm cấm vẽ thủ công SVG inline**:
   - Tuyệt đối KHÔNG tự ý viết code vẽ thủ công `<svg>`, `<path>`, `<rect>`, `<line>` trực tiếp trong HTML/JS/CSS khi hiển thị icon giao diện hoặc nút bấm.
   - Bắt buộc tái sử dụng toàn bộ file vector có sẵn trong thư mục `svg/` (`refresh.svg`, `filter.svg`, `money.svg`, `cost-price.svg`, `light-mode.svg`, `dark-mode.svg`, `male.svg`, `female.svg`, `unisex.svg`, `recent.svg`, `logo-full.svg`, `logo.svg`).
2. **Kỹ thuật CSS Masking chuẩn (`.icon-mask`)**:
   - **HTML**:
     ```html
     <span class="icon-mask class-rieng" style="mask-image: url('svg/icon.svg'); -webkit-mask-image: url('svg/icon.svg');"></span>
     ```
   - **Bộ 3 thuộc tính bắt buộc chống lỗi nhân bản (Icon Tiling Bug)**:
     ```css
     .icon-mask {
       display: inline-block;
       vertical-align: middle;
       background-color: currentColor;
       -webkit-mask-size: contain; mask-size: contain;
       -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
       -webkit-mask-position: center; mask-position: center;
       flex-shrink: 0;
       pointer-events: none !important;
       border-radius: 0 !important;
     }
     ```
3. **Cơ chế đổi màu động (Dynamic Coloring)**:
   - Icon tự động đổi màu theo màu chữ của nút cha (`currentColor`) hoặc gán biến màu qua `background-color` (ví dụ: `background-color: var(--gold-primary)` khi hover/active, `var(--c-red)` khi thất bại).
   - Triệt tiêu hoàn toàn các selector can thiệp sâu `.st0`, `stroke`, `fill` phụ thuộc vào cấu trúc bên trong SVG.

---

# 2. TAB NƯỚC HOA (PERFUME TAB)

## 2.1. Tìm kiếm & Hiển thị danh mục sản phẩm
1. **Thanh tìm kiếm & Gợi ý**:
   - Áp dụng bộ máy tìm kiếm phân tầng `Tiered Best-Match Scoring` từ `common/product-search.js`.
   - Hỗ trợ tìm kiếm không dấu, đa từ khóa, tìm theo tên thương hiệu hoặc tên rút gọn.
   - **Ẩn chai `_HP`**: chai có `name` bắt đầu bằng `_HP` (không phân biệt hoa thường) **chỉ bị ẩn khỏi danh sách tab Nước Hoa** (`isHiddenInPerfumeList` trong `renderList`, cả lúc tìm / lọc, số đếm cũng không tính). `allProducts` giữ nguyên nên Đơn hàng, Note Hương, Mini Tools, Thống kê... vẫn thấy và dùng bình thường.
2. **Thẻ sản phẩm**:
   - Hiển thị ảnh chai, thương hiệu, tên nước hoa, nồng độ, dung tích và các mức giá bán.
   - Tích hợp nút sao chép nhanh thông tin sản phẩm để gửi khách hàng.
   - **Bảng giá 5 cột** (`renderProductPriceTable` trong `perfume/perfume.js`, CSS `.product-price-table` trong `perfume/perfume.css`, dùng chung Giá Bán / Giá Vốn và khung đáy Note Hương): **cột 1** loại (Full / Tester / Gốc kèm dung tích, thứ tự Full 1..10 → Tester 1..10 → Gốc 1..5; Gốc chỉ ở Giá Bán), **cột 2** giá, **cột 3** số lượng (rộng đúng 2 chữ số `2ch`, > 99 hiện "99+", rê chuột thấy số thật; 0 đỏ, còn xanh; Tester / không có số thì ô trống), **vạch dọc** (`.price-col-sep`, span đủ số dòng), **cột 4** size chiết (5ml / 10ml / 20ml), **cột 5** giá chiết. **Chiết không có tồn kho.** Hai bên xếp song song, **số dòng = bên nào nhiều hơn**. **Luôn đủ 5 cột + vạch dọc**: bên nào không có giá thì để trống. **Bề ngang cố định** để mọi thẻ thẳng cột: cột 2 vừa `88.888k` (`7.6ch`), cột 3 `2ch`, cột 4 vừa `20ml` (`4.6ch`), cột 5 vừa `8.888k` (`6.6ch`); **cột 1 ăn phần còn lại** (`minmax(0, 1fr)`, kéo panel rộng thì giãn, chữ căn phải sát cột giá); chữ dài thì **cắt "…" bên TRÁI, giữ phần cuối** (dung tích), ví dụ "…ull 20/100ml" (`.price-col-name`: `direction: rtl` + chữ trong `<bdi>` để vẫn đọc trái sang phải, "/" ")" không bị đảo; rê chuột xem đủ tên qua `title`). **Không khung bọc bảng**: bảng rộng hết `.item-info` (icon Fragrantica nằm ở góc ảnh, mục 5), ngăn với tên bằng **vạch ngang dưới `.item-name-row`** (`border-bottom`, chỉ khi có bảng giá; ẩn giá / không có giá thì không có vạch). Màu chữ theo loại như cũ (Full vàng / vốn tím, Tester cam, Gốc lam, chiết xám). **Cả bảng in thường** (`font-weight: 400` cho loại, giá, số lượng; số lượng ghi đè 700 của `.stock-zero` / `.stock-positive`).
3. **Icon giới tính** (`getGenderIconHTML`, `perfume/perfume.js`): `<img>` với `alt=""`, CSS `.gender-icon` / `.gender-text` có `user-select: none; pointer-events: none`. Bôi đen copy tên chỉ ra tên (không dính chữ "Unisex"/"Nam"/"Nữ"); icon không bấm được, click xuyên xuống phần tử cha.
4. **Tiêu đề tên ở trang chi tiết** (`#prodName`, `perfume/perfume-preview.js`): click để copy `prod.name` (không kèm icon, không kèm tên rút gọn). Đang bôi đen một đoạn trong tiêu đề thì click không copy đè.
5. **Nút Fragrantica** (`svg/fragrantica.svg`): chỉ hiện khi sản phẩm có `fragrantica_id` là số (cột `Frangratica_ID`, `getFragranticaUrl` trong `common/formatters.js`), mở `https://www.fragrantica.com/perfume/x/x-<ID>.html` ở tab mới. Danh sách kết quả: icon **25 × 25px đè góc phải dưới ảnh chai** (`.item-thumb-wrap` = ảnh 50 × 50px + `.item-fragrantica` `position: absolute; right: -6px; bottom: -6px`, lòi ra 6px, `z-index` trên ảnh phóng to khi rê chuột) - cột ảnh dư chỗ phía dưới nên không che chữ / giá, **không chiếm chỗ của bảng giá** (bảng giá rộng hết `.item-info`). Icon **ẩn sẵn (opacity 0)**, chỉ hiện khi rê chuột vào dòng (hoặc focus bàn phím). Không đặt icon trong hàng tên (tên nhảy dòng khi rê chuột) hay góc phải dưới thẻ (đè giá chiết, dễ bấm nhầm). **Dòng không có bảng giá** (`renderProductPriceTable` trả `""` → JS thêm class `.no-price` cho `.search-item`, hoặc đang bật ẩn giá `.prices-hidden`): `.item-info` thành lưới 2 cột (`display: contents` cho `.item-name-row`) — cột 1 tên, cột 2 tồn kho, cả 2 căn giữa trên dưới. Bấm icon **không** mở chi tiết. Trang chi tiết: `#prodFragrantica` ở **hàng ảnh**, sát mép phải, căn giữa theo chiều cao ảnh (`position: absolute; top: 50%; transform: translateY(-50%)` trong `.product-img-col`), để tên dùng hết bề ngang; bấm icon không copy tên.
5b. **Bố cục trang chi tiết** (giống preview Note Hương, CSS `perfume/perfume-preview.css`): hàng 1 **tên căn giữa, hết bề ngang, luôn 1 dòng** (`fitProdName` trong `perfume-preview.js`: cỡ 15px, không vừa thì giảm 0,5px tới 10px, vẫn không vừa thì CSS cắt "…" và rê chuột xem đủ; đo lại khi mở chai khác và khi bề ngang khung tên đổi - `ResizeObserver` trên khung bao tên, đo ở `requestAnimationFrame` kế tiếp để tránh lỗi "ResizeObserver loop"; kéo panel rộng ra thì chữ to lại tới 15px); hàng 2 **tag tồn kho / quốc gia / năm căn giữa, mỗi tag rộng vừa chữ** (flex, không chia 3 ô đều; tag trống ẩn, cả hàng trống thì ẩn hàng); hàng 3 **ảnh chính 100×100 + ảnh Fragrantica ngang hàng, căn giữa**, icon Fragrantica sát mép phải giữa theo chiều cao ảnh; hàng 4 **thanh 2 tab** (`#prodDetailTabs`, `perfume/perfume-detail-tabs.js` / `.css`; 2 nút chia đều, tab đang chọn chữ vàng + gạch dưới vàng): **Thông tin** (`#pdPaneInfo`) = **4 dòng Hương căn trái** (tên note dài xuống nhiều dòng, căn trái dễ đọc), **6 tag Mùa / Giờ** (`#tagsBlock`, ngay dưới Hương), Mùi tương tự, Người thích chai này cũng thích; **Giá và Tư vấn** (`#pdPanePrice`) = khối giá bán nhanh + nội dung tư vấn (`.price-section`, nằm trong thẻ chi tiết, bỏ nền / lề riêng). Phần trên (tên, tag, ảnh) luôn hiện ở cả 2 tab. **Nhớ tab đang chọn** (`StorageHelper` key `perfumeDetailTab`, mặc định Thông tin): mở chai khác, đổi giá bán / giá vốn, qua Note Hương rồi Trở về, đóng mở lại panel đều giữ tab. Cuối `showDetail` gọi `PerfumeDetailTabs.refresh(có giá?)`: chai chưa có giá thì tab Giá và Tư vấn vẫn bấm được, bên trong ghi "Chưa có giá" (`#pdPriceEmpty`). Chai không có dòng nào ở tab Thông tin thì vẫn hiện tab, bên trong để trống. **Không có đường kẻ** nào trong card: dưới tên / hàng tag, trên 6 tag mùa, trên Mùi tương tự, giữa Mùi tương tự và Người thích chai này cũng thích.
6. **Ảnh Fragrantica** (`getFragranticaImgUrl` trong `common/formatters.js`): `https://fimgs.net/mdimg/perfume-social-cards/en-p_c_<ID>.jpeg`, chỉ khi có `fragrantica_id` là số. Trang chi tiết: `#prodFragImg` nằm **bên phải ảnh chính, ngang hàng** trong `.product-img-col` (cao 100px bằng ảnh chính, rộng theo tỉ lệ ảnh, tối đa 220px); ảnh lỗi (Fragrantica chưa có ảnh) thì ẩn. Click **mở khung xem ảnh** `#imgViewer` (cuối `panel.html`, code trong `perfume/perfume-preview.js`), **không copy** như ảnh chính: ảnh `object-fit: contain` vừa cửa sổ, 2 nút **Copy ảnh** (dùng `copyImage` của `panel.js`) và **Đóng**; click ra ngoài ảnh / 2 nút hoặc bấm Esc cũng đóng. Copy cần `https://fimgs.net/*` trong `host_permissions` (fimgs.net không gửi header CORS, thiếu quyền thì `fetch` lỗi).
7. **Tên note trong phần Hương ở trang chi tiết** (`perfume/perfume-note-link.js` / `.css`, `showDetail` gọi `PerfumeNoteLinks.apply(prod)` sau khi vẽ 4 dòng Hương): 4 dòng Hương chính / đầu / giữa / cuối (`huongchinh` / `huongdau` / `huonggiua` / `huongcuoi`, tên Việt cách nhau dấu phẩy) ghép với ID note của chai (`main_note_id` / `top_notes_id` / `middle_notes_id` / `base_notes_id`, cột tab Master Data, Get Data của .Tìm ID Fragrantica §8.7). **Ghép theo vị trí** (tên thứ n ↔ ID thứ n; Hương chính thường ít tên hơn ID - 6 tên / hết ID - vẫn cùng thứ tự vote). Số tên **nhiều hơn** số ID (lệch) thì dò từng tên trong tab Note Hương (`NotesTab.findByName`: tên Việt / Anh / từng tên khác, không dấu), chỉ trong các ID của dòng đó; không ra thì tên đó để chữ thường. Tên có ID: **chữ bình thường, không gạch chân** (cho dễ đọc), rê chuột chữ vàng + con trỏ bàn tay.
   - **Rê chuột vào tên**: khung ảnh note (`.scent-note-hover`, ảnh `contain` + tên note đè dải dưới ảnh) hiện **đè đúng ô ảnh Fragrantica** `#prodFragImg` - bên phải ảnh chính, cùng vị trí và kích thước ô đó (`position: absolute` trong `.product-img-col`, JS đặt left / top / width / height; không đẩy giao diện). Chai không có ảnh Fragrantica, hoặc ảnh đó chưa tải xong (ô < 40px), thì khung 100×100 ngay bên phải ảnh chính; rời chuột thì ẩn. Ảnh: `note_img` của tab Note Hương (`_img`), note chưa có trong tab đó thì `t.<ID>.jpg`, lỗi thì `m.<ID>.jpg`, lỗi nữa thì ẩn khung.
   - **Bấm tên**: sang tab Note Hương mở preview note đó theo ID (`NotesPreview.open(note, { fromPerfume })`); nút **Trở về** của preview quay lại **đúng chai đó** ở tab Nước Hoa (giữ vị trí cuộn; chai đã bị thay - vd bấm chai khác trong preview rồi Trở về - thì mở lại chi tiết chai cũ). Note chưa có trong tab Note Hương (Metadata thiếu / chưa tải) → mở `https://www.fragrantica.com/notes/x-<ID>.html` ở tab mới.
8. **Mùi tương tự** (`#similarBlock`) và **Người thích chai này cũng thích** (`#alsoLikeBlock`, ngay dưới) - `renderIdCarousel` trong `perfume/perfume-preview.js`: lấy **`perfume_similar_id`** / **`perfume_also_like_id`** (tab Master Data, Get Data của .Tìm ID Fragrantica §8.7), **thay hẳn cột `muituongtu`** (cột đó vẫn còn trên sheet / Apps Script nhưng panel không đọc nữa; đã bỏ hàm dò tên `findProductByName`). Ghép từng ID với `fragrantica_id` của tab Nước Hoa, giữ thứ tự ID (thứ tự vote Fragrantica), 1 ID khớp nhiều chai thì hiện hết, bỏ chính chai đang xem; chỉ hiện chai shop đang có, không có chai nào thì ẩn cả khối. Giao diện như cũ: thẻ ảnh + tên (kèm tên rút gọn), **cuộn ngang** bằng con lăn hoặc kéo chuột (`enableDragScroll`, dùng chung 2 dải; vừa kéo thì bấm thẻ không mở), bấm thẻ mở chi tiết chai đó.

## 2.2. Lịch sử xem gần đây (Recent History) & Ẩn/Hiện giá vốn
1. **Lịch sử xem gần đây**:
   - Lưu trữ danh sách sản phẩm vừa tra cứu qua `StorageHelper` (`recentPerfumeHistory`).
   - Giới hạn hiển thị 20 sản phẩm gần nhất, tự động đẩy sản phẩm mới xem lên đầu danh sách.
2. **Bảo mật giá vốn**:
   - Ẩn/hiện giá vốn thông qua switch cấu hình an toàn, mặc định ẩn đối với nhân viên bán hàng.

---

# 2b. TAB NOTE HƯƠNG (NOTES TAB)

Nút tab nằm ngay bên phải **Nước Hoa** (trước Văn Mẫu), mọi người đều thấy. File riêng, không viết vào file của tab khác: danh sách `notes/notes-tab.js` / `notes/notes-tab.css` (`window.NotesTab`), trang preview `notes/notes-preview.js` / `notes/notes-preview.css` (`window.NotesPreview`); khung `#paneNotes` (gồm `#notesListView` + `#notesPreview`) trong `panel.html`.

1. **Dữ liệu**: tab **`Metadata`** của file Data Sets, đọc ở **PHẦN 2** của `google-data-sets.js` (`readMetadataNotes_`), gọi `PRODUCTS_API_URL?sheet=notes` (cùng URL với Master Data; không tham số = Master Data như cũ). **Tiêu đề hàng 2**, dữ liệu từ hàng 3, tìm cột theo tên (không phân biệt hoa thường). **Tên trường / biến = đúng tên tiêu đề** (`META_FIELDS`), dùng nguyên tên này cả trong extension: `note_id`, `note_categories`, `note_name_EN`, `note_name_EN_other`, `note_name_VN`, `note_img`, `note_count` (bỏ dấu chấm nghìn), `note_perfume_id` (chưa dùng), `note_perfume_id_available` (ID Fragrantica các chai tab Nước Hoa đang có), `note_perfume_id_available_where` (vị trí note trong từng chai trên, cùng thứ tự, tách bằng dấu phẩy; mỗi mục là các số nối bằng `-`: **1 top, 2 middle, 3 base, 4 main**, vd `2-4, 1-4`). Ô `-` coi như trống. **Bỏ dòng** `note_id` trống / không phải số / = 0, hoặc không có tên nào (tên Anh và tên Việt đều trống hay `-`). Trường tính thêm trong extension có dấu `_` đầu (`_count`, `_img`, `_available`, `_where`, `_search`, `_sortName`). **Ghép vị trí** (`pairAvailable`): tách 2 cột theo dấu phẩy, ghép cặp theo thứ tự **trước** rồi mới bỏ ID trùng (giữ lần đầu) → `_available` = danh sách ID, `_where[id]` = mảng mã 1..4; cột where thiếu mục / mục lạ → chai vẫn có, chỉ không có vị trí.
2. **Tải**: `fetchSheetData` (panel.js) gọi `NotesTab.fetch()` song song mỗi lần tải Nước Hoa (mở panel, nút Làm mới, 10 phút / lần, Thử lại), lỗi riêng không ảnh hưởng Nước Hoa. Lưu `cachedNotes` để mở panel là hiện ngay. Tải lỗi → giữ data cũ, thanh đếm hiện "⚠️ dùng dữ liệu cũ" (rê chuột xem lỗi). Apps Script chưa deploy phần Metadata mới (trả về danh sách Nước Hoa, hoặc không có trường `note_id`) → báo "Apps Script chưa có phần Metadata mới".
3. **Dòng**: 1 note = 1 thẻ **`.search-item`** của tab Nước Hoa (nền, bo góc, rê chuột, ảnh phóng to) xếp lưới: ảnh · **Tiếng Việt** · **Tiếng Anh** · **Tên khác** (· số `note_count` ở chế độ Phổ biến); ô trống ghi `-`, chữ dài cắt 2 dòng (rê chuột xem đủ), rê dòng thấy ID + nhóm. **Bấm dòng → trang preview note** (mục 7). Ảnh: `note_img` là link → dùng luôn; dạng `t, t2, t3` → ảnh đầu `https://fimgs.net/mdimg/sastojci/<t>.<ID>.jpg`; trống → `m.<ID>.jpg`; ảnh lỗi thì ẩn.
4. **Tìm**: 1 ô tìm trong cả 3 cột tên (không dấu, không phân biệt hoa thường); mỗi note chỉ ra 1 dòng (vd `musk`, `cashmere`, `xa huong` đều ra dòng Musk).
5. **Sắp xếp** (nhớ `notesTabSort`): **Phổ biến** (mặc định) - `note_count` cao nhất lên đầu, hiện số, ẩn note count trống / 0 (đang tìm thì vẫn ra, nằm cuối); **A-Z** - mọi note theo tên Việt (chưa có thì tên Anh), `Intl.Collator("vi")`, không hiện cột số. **Nhóm** (nhớ `notesTabCategory`): danh sách `note_categories` kèm số note. **Thanh tìm luôn 1 hàng** (`flex-wrap: nowrap`, không rớt dòng): ô tìm chiếm phần còn lại, ô sắp xếp 74px, ô nhóm 112px. 2 ô chọn là khung `.nh-select-box` hiện nhãn lựa chọn đang chọn **tối đa 2 dòng** (`<select>` thật trong suốt phủ lên để bấm mở danh sách): vừa 1 dòng thì chữ 12px, không vừa thì chữ 9,5px xuống 2 dòng (đo bằng canvas, `updateSelectLabels`), dài quá 2 dòng thì "..."; nhãn nhóm bỏ số đếm (danh sách thả xuống và tooltip vẫn có số).
6. **Hiệu năng**: vẽ 200 dòng đầu, nút **Xem thêm** thêm 200; đổi bộ lọc / tìm thì về 200 dòng đầu và cuộn lên trên.
7. **Trang preview note** (`NotesPreview.open(note)`):
   - Thanh trên: thêm nút **← Trở về** (`#btnNotesBack`, kiểu `.btn-back-header` của Nước Hoa) về danh sách (preview mở từ tên note ở trang chi tiết chai §2.1 mục 7 thì Trở về quay lại chai đó); **ô tìm note vẫn hiện** - gõ tìm hay bấm × thì đóng preview, ra danh sách note đã lọc (giống tab Nước Hoa gõ tìm lúc đang xem chi tiết). Ô tìm này **tìm note, không tìm nước hoa**. **Ẩn** ô sắp xếp, ô nhóm và thanh đếm (`#paneNotes.np-open`).
   - **Thẻ đầu layout riêng** (`.np-card`, notes-preview.css), căn giữa, từ trên xuống: chip **nhóm** (icon Fragrantica góc phải, mở `https://www.fragrantica.com/notes/x-<note_id>.html`) · **"Tên Việt (Tên Anh)"** (thiếu 1 tên thì chỉ tên còn lại, không ngoặc) · **"Tên khác: <note_name_EN_other>"** cỡ 11px (trống thì ẩn) · (không đường kẻ) · **tối đa 3 ảnh** 80×80 căn giữa theo `note_img` (`_imgs`: `t, t2, t3` → 3 ảnh; link → 1 ảnh; trống → `m.<ID>`; ảnh lỗi thì bỏ ô đó; bấm xem lớn bằng `openImgViewer`, có Copy ảnh / Đóng) · 2 chip **"ID: <note_id>"** · **"Shop có: N chai"** (xanh; 0 chai = đỏ). **Không có chip "Phổ biến"**: `note_count` chính là số chai shop có (công thức cũ trên Excel sai nên trước đây 2 số lệch); danh sách note vẫn sắp "Phổ biến" theo `note_count`.
   - **"Nước hoa có note này (N)"**: `note_perfume_id_available` ghép với `fragrantica_id` của tab Nước Hoa (`allProducts`), 1 ID khớp nhiều chai thì hiện hết, ID không khớp bỏ qua. **Thứ tự: chai còn hàng trước** (tổng tồn kho > 0, `getProductTotalStock`, như số 📦 trên thẻ; hết hàng / không có số tồn xếp sau), **rồi A-Z tên chai** (`PRODUCT_NAME_COLLATOR` như tab Nước Hoa). Hiện thành **lưới ô vuông co giãn** (responsive grid / gallery view, `.np-tile`): mỗi ô **ảnh vuông + tên tối đa 2 dòng** (rê chuột xem đủ tên); **trong ảnh**: góc phải trên = **số tồn kho** "📦N" (`.np-tile-stock`, `getProductTotalStock`; xanh, 0 = đỏ; chai không có số tồn thì không hiện), góc phải dưới = **4 chấm vị trí xếp dọc** (trên xuống: Chính / Đầu · Giữa · Cuối; `.np-dots`, không nền, 1 màu vàng, có = sáng, không = xám tối như thẻ Mùa, không chữ; vạch ngang nhỏ `.np-dots-sep` ngăn Chính với 3 chấm còn lại; rê chuột từng chấm thấy tên vị trí); `repeat(auto-fill, minmax(100px, 1fr))` - ô ~100px, panel 420px ~3 ô / hàng, kéo rộng tự thêm cột; ảnh = `prod.img` (có ảnh dự phòng Fragrantica §1.4), không có thì logo. **Bấm ô** mở chi tiết chai (như cũ). **Rê chuột vào ô** → **khung đáy** `#npFooter` (vị trí như "Xem gần đây" bên Nước Hoa; không padding, không viền trên, thẻ bên trong cũng padding 0 cho gọn) hiện **thẻ đầy đủ** = **`buildProductCard(prod, onOpen)`** (perfume.js, dùng chung với danh sách Nước Hoa: ảnh, tên, tồn kho, bảng giá, nút Fragrantica) + 4 nhãn vị trí; ô đang rê viền vàng. **Rời chuột là ẩn khung** (đợi 120ms, chuyển sang ô bên cạnh không nháy), không có dòng gợi ý; cuộn lưới / đổi lọc / vẽ lại cũng ẩn. Khung **đè lên đáy vùng lưới** (`position: absolute` trong `#paneNotes`, `pointer-events: none` → lưới không co giãn, chuột đi xuyên nên không nháy; vì vậy không bấm được thẻ trong khung, bấm ô là đủ); ô đang rê bị khung che quá 1/3 chiều cao (cửa sổ thấp / ô ở dưới cùng) thì khung chuyển lên đầu vùng lưới (`.np-footer-top`). Ẩn / hiện giá theo nút giá của tab Nước Hoa. Không có chai: "Shop chưa có nước hoa nào có note này." (có ID nhưng không khớp: nhắc kiểm tra cột `fragrantica_id`; Nước Hoa chưa tải xong: "Đang tải danh sách nước hoa...").
   - **Vị trí note trong chai** (`_where`): nhãn nhỏ dưới tên chai **trong thẻ ở khung đáy** theo thứ tự **Chính** (4, nền vàng đậm) · **Đầu** (1) · **Giữa** (2) · **Cuối** (3) (không ghi chữ "Hương"), chèn vào `.item-text` của thẻ (chỉ thẻ bên Note Hương, thẻ tab Nước Hoa không đổi); **luôn hiện đủ 4 nhãn**, vị trí chai không có thì **xám mờ** (`.np-pos-off`, như thẻ Mùa / Giờ), chai không có dữ liệu vị trí thì cả 4 mờ (thẻ chai nào cũng cao bằng nhau). **Hàng lọc vị trí** trên lưới (`#npPosFilter`): Tất cả / Chính / Đầu / Giữa / Cuối, **5 nút chia đều 1 hàng** (lưới 5 cột, không rớt dòng), chữ dòng trên, số chai dòng dưới; nút 0 chai mờ và không bấm được; lọc đổi cả số trong tiêu đề "Nước hoa có note này (N)"; mở note khác thì về **Tất cả**.
   - **Bấm 1 chai** → sang tab Nước Hoa mở trang chi tiết (`showDetail`). Nút **Trở về** ở đó (tab Nước Hoa về danh sách như thường) **quay lại đúng preview note** nếu chai đang xem là chai mở từ preview (so theo tên, vì Làm mới thay object). Mở chai khác trong lúc đó (vd Mùi tương tự) hoặc tự bấm tab khác → Trở về ở lại Nước Hoa như cũ.
   - Bấm lại tab Note Hương khi preview đang mở: giữ preview (vẽ lại), không về danh sách. Tải lại note mà note đang xem không còn → về danh sách.
8. **Chưa làm**: `note_perfume_id` (nước hoa phổ biến kể cả chai shop chưa có).

---

# 3. TAB VĂN MẪU / BẢNG TIN (NEWS & TEMPLATES TAB)

## 3.1. Danh mục bài viết mẫu & Thẻ nội dung
1. **Nguồn dữ liệu văn mẫu**:
   - Đồng bộ từ sheet `Tin tức` trên Google Sheet hoặc dữ liệu tạo nội bộ (`localNewsData`).
2. **Bố cục thẻ văn mẫu**:
   - Hiển thị tiêu đề, danh mục, nội dung tóm tắt và nút `Sao chép nội dung` tiện lợi.
   - Hỗ trợ định dạng icon và hashtag nhanh khi đăng bài lên mạng xã hội.

## 3.2. Modal thêm mới & Sao chép nhanh
1. **Thêm văn mẫu mới (`#addCardModal`)**:
   - Tuân thủ 100% kiến trúc Unified Modal Standard.
   - Lưu trữ tức thì vào bộ nhớ cục bộ và đồng bộ lên bộ nhớ đám mây khi có kết nối.

---

# 4. TAB ĐƠN HÀNG (ORDER TAB)

## 4.1. Tạo đơn hàng nhanh & Tìm kiếm sản phẩm
1. **Chọn sản phẩm vào đơn**:
   - Tích hợp tìm kiếm phân tầng từ `allProducts`, tự động gợi ý dung tích và giá bán tương ứng.
   - Cho phép tùy chỉnh số lượng, đơn giá thực bán và phụ thu/giảm giá.
2. **Thông tin khách hàng & Giao hàng**:
   - Điền tên khách hàng, số điện thoại, địa chỉ nhận hàng, phương thức vận chuyển và ghi chú đơn.

## 4.2. Quản lý chiết khấu, giá bán & Lưu bản nháp (Draft Persistence)
1. **Tự động lưu bản nháp đơn hàng (`activeOrderDraft`)**:
   - Bất kỳ thay đổi nào trong form tạo đơn (thêm món, sửa thông tin khách) đều được tự động lưu vào `StorageHelper`.
   - Khi người dùng vô tình đóng popup hoặc reload extension, toàn bộ thông tin đơn hàng đang soạn thảo được khôi phục nguyên vẹn 100%.
2. **Xóa bản nháp**:
   - Chỉ xóa sạch bản nháp khi người dùng hoàn tất tạo đơn hoặc chủ động nhấn nút Xóa đơn mới.

---

# 5. TAB NHẬP HÀNG (IMPORT TAB)

## 5.1. Nguồn dữ liệu Google Sheet & 6 Cột Danh sách Dropdown (List-*)
1. **6 Cột Danh sách Dropdown riêng biệt trên Google Sheet**:
   - Google Sheet bổ sung các cột riêng để quản lý các giá trị dropdown hợp lệ:
     - `List-Người Nhập`: Danh sách tên tài khoản Admin / Người nhập hàng.
     - `List-Nguồn Tiền`: Danh sách tài khoản ngân hàng, ví, quỹ tiền.
     - `List-Tình Trạng`: Danh sách trạng thái kiện hàng chuẩn (`Đã Nhận`, `Đang về`, `Hỏi Giá`, `Hoàn Hàng`).
     - `List-Người gửi`: Danh sách các đầu mối, đại lý, shop gửi hàng.
     - `List-Ghi chú`: Danh sách các mẫu ghi chú thường dùng.
     - `List-Dung tích`: Danh sách các dung tích định sẵn.
   - **Google Apps Script (`google-nhap.js`)**:
     - Quét chính xác đúng các cột này theo tên chỉ định, lọc bỏ các ô rỗng và trùng lặp, trả về đối tượng `lists` trong JSON phản hồi (`{ items: [...], lists: { "List-Người Nhập": [...], "List-Nguồn Tiền": [...], "List-Tình Trạng": [...], "List-Người gửi": [...], "List-Ghi chú": [...], "List-Dung tích": [...] } }`).
     - Bảo vệ an toàn: Các thao tác thêm mới (`add_import_rows`) hoặc sửa dòng (`update_import_rows`) chỉ ghi vào 12 cột dữ liệu sản phẩm, tuyệt đối không bao giờ ghi đè hoặc làm mất dữ liệu của các cột `List-*`.
2. **Nguồn dữ liệu của các trường chuyên biệt**:
   - **Tên sản phẩm (`ten`)**: CHỈ lấy từ danh mục sản phẩm nước hoa hiện hành (`allProducts`), không quét từ hơn 2.500 dòng nhập để tránh rác và sai chính tả.
   - **Dung tích (`dung_tich`)** - khi sửa thẻ hoặc thêm đơn, ô chia 2 phần `[Loại ▾] [Số] ml` (`buildCapacityEditorHtml` / `readCapacityValue` trong `import.js`):
     - **Loại**: ô `<select>` lấy từ cột `List-Dung tích` (Full, Full Nobox, Tester, Tester Nobox, Chiết, Refill, Mini, Set, Gốc Full, Gốc Full Nobox, Gốc Tester, Gốc Tester Nobox) + mục `(Trống)` (không ghi loại). Full / Tester = có hộp, thêm `Nobox` = không hộp. Tên cũ được đổi khi mở thẻ ra sửa (`LEGACY_CAPACITY_TYPES` trong `import.js`, chỉ ghi lên Sheet khi bấm Lưu): `Nobox` / `No Box` → Full Nobox, `Gốc Nobox` → Gốc Full Nobox, `Fullbox` / `Fullseal` → Full, `Testerbox` → Tester, `Gốc Fullbox` → Gốc Full, `Gốc Testerbox` → Gốc Tester. Loại lạ khác được thêm tạm vào ô chọn của dòng đó, không tự đổi tên.
     - **Số**: tự gõ, chữ `ml` luôn cố định phía sau (người dùng không cần gõ). Chỉ nhận chữ số, `/` (Gốc `35/50`), `.` và `,` (Mini `7.5`); ký tự khác bị chặn khi gõ và lọc sạch khi dán. Gợi ý: Chiết → `5 / 10 / 20`; loại khác → `dungtich1..10` của chai trùng tên trong tab Nước Hoa, đúng thứ tự cột (ô trống / `-` bỏ qua). Tên chưa có trong tab Nước Hoa (sản phẩm mới) → **không gợi ý**.
     - **Lưu lên Sheet**: `Loại Sốml` (vd `Full 100ml`, `Chiết 10ml`, `Gốc 35/50ml`); không có Loại → `100ml`; không có Số → `Full`; trống cả hai → rỗng.
     - Chọn tên chai khi ô Dung tích đang trống cả 2 phần → tự điền `Full` + dung tích đầu tiên của chai.
     - Lúc xem (không sửa) vẫn hiển thị 1 badge gộp như cũ.
   - **Đã thanh toán (`da_thanh_toan`)**: Chuẩn hóa text đẩy lên Google Sheet: chỉ lưu chính xác 2 giá trị text là `"Đã TT"` hoặc `"Chưa TT"` (đồng bộ 100% hiển thị và lưu trữ trên Sheet, không lưu dạng số 0).
   - **Ngày nhập (`ngay`)**: Khi click vào ô Ngày trên thẻ (chế độ sửa) hoặc ô Ngày trong modal "+ Thêm đơn", hiển thị dropdown 3 mục: `Hôm nay (DD/MM/YYYY)`, `Hôm qua (DD/MM/YYYY)`, `Hôm kia (DD/MM/YYYY)`. Khi click chọn sẽ điền chính xác chuỗi ngày tương ứng (`DD/MM/YYYY`).

## 5.2. Quy chuẩn tiền tệ, giá & số lượng (Không dùng đơn vị 'đ', nhập nhiêu lấy nhiêu)
1. **Bỏ hoàn toàn đơn vị `đ` trong tab Nhập**:
   - Toàn bộ giá trị tiền tệ trong tab Nhập (Đơn giá, Thành tiền món, Tổng tiền kiện hàng, Thanh tóm tắt, Gợi ý thanh toán) **không có chữ `đ` ở cuối**.
   - Định dạng hiển thị bắt buộc: Dấu chấm phân cách hàng nghìn (`toLocaleString("vi-VN")`, ví dụ: `2.500`, `250.000`, `2.500.000`).
2. **Giới hạn nhập số cho Giá và Số lượng (SL)**:
   - Ô `gia` và `sl` **chỉ cho phép nhập ký tự số từ `0` đến `9`**. Chặn toàn bộ ký tự chữ, dấu chấm, dấu phẩy, khoảng trắng trên sự kiện `keydown`.
   - Cho phép các phím điều hướng (`Backspace`, `Delete`, `Tab`, `Escape`, `Enter`, mũi tên) và tổ hợp phím tắt `Ctrl/Cmd + A, C, V, X, Z`.
   - Tự động lọc sạch ký tự không phải số khi dán từ clipboard (`replace(/\D/g, "")`).
3. **Cơ chế nhập giá - "Nhập nhiêu lấy nhiêu"**:
   - Không tự động nhân x1000. Gõ `2500` -> lưu `2.500`; Gõ `2500000` -> lưu `2.500.000`.
   - Trải nghiệm focus ô Giá: Khi focus vào ô giá đã có số (ví dụ `2.500.000`), tự động hiển thị chuỗi số nguyên gốc không dấu chấm (`2500000`) và bôi đen toàn bộ để người dùng gõ đè số mới ngay lập tức. Khi blur (rời ô hoặc gõ Enter), tự động format lại dấu chấm phân cách hàng nghìn.

## 5.3. Quy chuẩn Placeholder & Chế độ chỉnh sửa (Per-Card Edit)
1. **Ô trống là trống thật, chữ gợi ý chỉ hiển thị bằng CSS**:
   - Ô gõ (`span[contenteditable]`) có `data-ph` (thuần chữ, không dấu `+`, không icon): `Người gửi`, `Tên sản phẩm`, `Giá`, `SL`, `Số` (trước chữ `ml` cố định), `Ghi chú`. CSS `.card-editable [data-ph]:empty::before { content: attr(data-ph) }` hiện chữ gợi ý mờ khi ô trống. **Tuyệt đối không ghi chữ gợi ý vào nội dung ô** và không so chuỗi kiểu `"+ Giá"` khi lưu: ô trống đọc ra `""`.
   - Xóa hết chữ: bộ xử lý `input` bỏ `<br>` trình duyệt để lại (`innerHTML = ""`) để `:empty` khớp và chữ gợi ý hiện lại ngay.
   - Ô chọn (`select`): lựa chọn trống trong danh sách ghi `(Trống)`; khi đang chọn nó, select có class `is-empty` (`color: transparent`) nên ô hiện **trống**, danh sách xổ xuống vẫn đọc được. Lựa chọn trong dropdown **không có icon** (👤 💳 📅).
   - Dropdown gợi ý (combobox) bật lên ngay bên dưới ô khi click / focus.
2. **Chế độ chỉnh sửa từng thẻ kiện hàng (Per-Card Edit)**:
   - Bãi bỏ hoàn toàn chế độ sửa hàng loạt toàn cục. Nút `Sửa` và `Hủy` trên thanh tìm kiếm đã bị gỡ bỏ vĩnh viễn. Ô tìm kiếm mở rộng chiếm trọn chiều ngang toolbar.
   - Ở trạng thái bình thường (Xem): Nút `✏️ Sửa` mặc định ẩn, khi hover chuột vào thẻ `.import-card` thì nút sẽ xuất hiện ở góc trên bên phải (`top: -9px; right: 12px;`).
   - Khi click `✏️ Sửa`: Chỉ duy nhất kiện hàng đó kích hoạt chế độ chỉnh sửa (`.card-editable` với `activeEditingGroupId = groupId`). Nút chuyển thành cụm 2 nút: `✓ Xong` (Lưu lên Google Sheet qua `update_import_rows`) và `✕ Hủy` (Hoàn tác từ RAM và thoát chế độ sửa).
   - Chỉ khi giá trị thực tế sau khi sửa khác với dữ liệu ban đầu từ Google Sheet, thẻ mới được gắn class `card-dirty` và hiển thị badge `✏️ Đã sửa`.
3. **Chống ghi nhầm dòng khi Sheet bị chèn / xóa / sort (`_expect`)**:
   - Mỗi dòng gửi lên trong `update_import_rows` kèm `_expect: { ten, ngay, nguoi_gui }` là giá trị gốc lúc tải về.
   - Apps Script đọc lại dòng `_row` trên Sheet và so khớp 3 ô này (bỏ khoảng trắng thừa, không phân biệt hoa/thường, Ngày so theo giá trị ngày). Lệch thì **không ghi** dòng đó và trả về trong mảng `conflicts: [{ _row }]`.
   - Extension chỉ cập nhật RAM/cache cho các dòng ghi thành công; có conflict thì hiện toast nhắc bấm Làm mới rồi sửa lại.
   - `_expect` không phải cột dữ liệu, không bao giờ được ghi xuống Sheet.

## 5.4. Quy chuẩn trạng thái Inactive ("Hỏi Giá" / "Hoàn Hàng")
1. **Khóa các trường không phát sinh tiền**:
   - Khi trạng thái là `Hỏi Giá` (hoặc `Hỏi giá`) hoặc `Hoàn Hàng` (hoặc `Hoàn hàng`):
     - `da_thanh_toan` -> Khóa cứng, **để trống**, gỡ bỏ quyền edit (`contenteditable="false"`).
     - `nguon_tien` -> Khóa cứng, để trống, gỡ bỏ quyền edit.
     - `sl` -> Khóa cứng, để trống, gỡ bỏ quyền edit.
     - `thanh_tien` và Tổng kiện -> Để trống.
   - Đọc trạng thái hiện tại của thẻ qua `readCardStatus(card)`: ô `select` phải đọc `.value` (innerText của select là chữ của mọi lựa chọn, có cả "Hỏi Giá" → hiểu nhầm thành Inactive).
2. **Ghi nhận khi lưu lên Google Sheet**:
   - Các trường bị khóa trên được ghi nhận là chuỗi rỗng `""` khi gửi API POST lên Google Apps Script, không lưu rác `—` vào database.
3. **Mở khóa khi đổi trạng thái**:
   - Khi chuyển từ `Hỏi Giá` / `Hoàn Hàng` sang trạng thái bình thường (như `Đã Nhận`, `Đang về`), các ô trên tự động mở khóa, `sl` trở lại `1` hoặc số cũ, và hệ thống tự động tính toán lại Tổng tiền theo `Giá × SL`.

## 5.5. Quy chuẩn Layout & Giao diện kiện hàng (thẻ 1 cột, đầu thẻ 2 hàng khi hẹp / 1 hàng khi rộng)
1. **Màu (giữ đủ thông tin nhưng dịu, không tô kín khối màu)**:
   - **Trạng thái** (`theme-status-*` đặt biến `--st` trên `.import-card`): vạch dọc 4px chạy **hết chiều cao thẻ** ở mép trái (`.import-card::before`) + nền đầu thẻ pha nhạt `color-mix(in srgb, var(--st) 13%, var(--bg-card))`, chữ đầu thẻ `var(--text-primary)` (Ngày chữ phụ). Xanh lá `done` (Đã Nhận, Đã giao) · Vàng `pending` (Đang Về, Chờ hàng...) · Đỏ `cancel` (Hỏi Giá, Hoàn Hàng, Đã hủy) · Xanh dương `default` (khác) · Xám `empty` (rỗng / `—`).
   - **Thanh toán** (`theme-pay-*`): viền thẻ 1.5px màu mờ 75% - `Đã TT` xanh, `Chưa TT` đỏ, rỗng / `—` / Inactive dùng viền thường `var(--border-color)`. Tuyệt đối không tự ý gán Chưa TT khi ô rỗng.
   - **4 badge** (Trạng thái, Thanh toán, Người nhập, Nguồn tiền) dùng kiểu riêng của từng loại (nền nhạt + chữ màu), không ép nền chung; **cố định 70px**, chữ căn giữa, dài thì `…`, để kéo thẳng xuống các thẻ dễ dò.
2. **Đầu thẻ (`.import-card-row-top`, flex)**: `.import-top-col-1` (Ngày + Người gửi trên 1 hàng, Người gửi dài thì `…`); `.import-top-col-2` / `.import-top-col-3` dùng `display: contents` để 4 badge xếp 1 hàng theo thứ tự Trạng thái → Thanh toán → Người nhập → Nguồn tiền.
   - **Hẹp (< 550px)**: luôn 2 hàng - hàng 1 Ngày + Người gửi (`flex: 1 1 100%`), hàng 2 là 4 badge **căn phải**.
   - **Rộng (≥ 550px)**: 1 hàng - Ngày + Người gửi bên trái, 4 badge bên phải.
3. **Danh sách chai**: không khung riêng từng chai, ngăn bằng nét đứt mờ `1px dashed rgba(255,255,255,0.1)`, chai cuối không nét (hẹp và rộng như nhau).
   - **Hẹp**: mỗi chai 2 dòng (Tên + dung tích / Giá · SL · Thành tiền).
   - **Rộng**: mỗi chai 1 dòng (`.import-prod-col-main` grid `1fr auto`): tên bên trái (dài thì xuống dòng), Giá · SL · Thành tiền dồn phải. Nhiều chai thì thẻ chỉ dài thêm mỗi chai 1 dòng.
   - **Ghi chú riêng từng chai** (`item.ghi_chu`, cột "ghi chú" của chính dòng đó trên Sheet): nằm dưới dòng Giá · SL của chai (`.import-card-note` trong `.import-prod-col-main`, khi rộng trải hết bề ngang dòng). Chai không có ghi chú thì **ẩn**; đang sửa thì chai nào cũng có ô `Ghi chú`. Lưu đúng ghi chú của từng dòng, không gom / không chép 1 ghi chú cho cả kiện. Tìm kiếm tìm cả ghi chú của từng chai.
   - **Chân thẻ** (`.import-card-footer`): chỉ còn Tổng đơn (`.import-card-group-summary`, không khung) bên phải, ngăn với danh sách bằng vạch mảnh; kiện 1 chai thì không có chân thẻ.
   - **Ô trống để trống** (cả khi xem): không hiện `—`, `👤 —`, `💳 —`, `--/--/----`; badge trống vẫn giữ khung 70px. Icon 📅 👤 bên ngoài ô (trước Ngày, Người gửi) giữ nguyên; icon 👤 💳 trong badge và 📝 trước ghi chú chỉ có khi xem, khi sửa thì ô thuần chữ.
4. **Kiểu ô khi Sửa (`.card-editable`)**: mỗi ô chỉ có nền mờ `rgba(255,255,255,0.06)`, **không viền**; rê chuột / đang gõ mới hiện viền vàng (`box-shadow: inset 0 0 0 1px var(--gold-primary)`) + nền vàng nhạt. Badge (select) và ô Dung tích bỏ viền + nền riêng; ô Số ml nằm trong ô Dung tích không tạo ô lồng thứ 2.
5. **Nguyên tắc Single Source of Truth (100% CSS, Zero JS Duplication)**:
   - Chuyển layout hẹp / rộng **chỉ bằng `@container importPane (min-width: 550px)`** (cửa sổ riêng cũng mở `panel.html` nên luôn có `.import-container`). Không viết thêm bản `@media` chép lại.
   - Tuyệt đối KHÔNG nhân bản DOM hay viết nhánh điều kiện JavaScript `if (window.innerWidth >= 550)` để sinh HTML khác nhau. Cây DOM từ `createImportCardHtml()` phải luôn luôn giữ nguyên vẹn để bảo đảm cơ chế inline edit, combobox, tính tiền và đồng bộ Google Sheets không bao giờ bị phân mảnh lỗi.
6. **Kích thước tối thiểu ô Edit (Chống sụp layout)**:
   - Ô trong tiêu đề: `min-width: 52px` (riêng Ngày `68px`), `min-height: 18px`, `display: inline-flex`.
   - Ô Tên sản phẩm: `min-width: 80px`, `min-height: 20px`.
   - Ô Giá: `min-width: 45px`, `min-height: 18px`.
   - Ô SL: `min-width: 25px`, `min-height: 18px`.
7. **Quy chuẩn vị trí Thẻ Dung tích (`.import-badge-size`) - Cơ chế Inline Text-flow**:
   - **Chế độ xem thường (`:not(.card-editable)`)**: Bọc tên và dung tích trong `.import-prod-text-flow` với cơ chế text-flow inline (`display: inline;`). Thẻ dung tích (`display: inline-flex; vertical-align: middle;`) trôi tự nhiên sát ngay sau chữ cuối cùng của tên sản phẩm, kể cả khi tên rớt xuống dòng thứ 2 (ví dụ: `Montblanc - Signature` ở dòng 1 và `EDP [Fullbox 90ml]` ở dòng 2), không bao giờ bị văng sang mép phải tạo khoảng trống vô duyên.
   - **Chế độ chỉnh sửa (`.card-editable`)**: Thẻ dung tích chuyển thành ô 2 phần `.import-size-editor` (`select.import-size-type` + `span[data-field="dung_tich_ml"]` + chữ `ml` cố định, xem §5.1), căn cố định ở mép phải (`margin-left: auto; justify-content: space-between`), nhường toàn bộ không gian ngang cho ô nhập tên sản phẩm (`flex: 1; min-width: 80px`), giữ vị trí thao tác ổn định không bị xê dịch khi người dùng gõ tên.
8. **4 Badge đầu thẻ**: Trạng thái (`badge-status-*`, chữ thuần) · Đã thanh toán (`badge-paid-*`: `Đã TT` / `Chưa TT` / trống; ô Sheet rỗng thì để trống, tuyệt đối không tự gán Chưa TT) · Người nhập (`badge-importer`, cyan, khi xem `👤 <Tên>`) · Nguồn tiền (`badge-fund`, tím, khi xem `💳 <Nguồn>`). Cố định 70px, chữ căn giữa (xem mục 1); trống thì để trống.
9. **Cấu trúc 2 Cột cho từng Sản phẩm (`.import-product-item`)**:
   - Mỗi item sản phẩm được chia thành **2 cột ngang** (`display: flex; flex-direction: row; align-items: center; gap: 8px;`):
     - **Cột 1 (`.import-prod-col-thumb`)**: Ảnh thumbnail sản phẩm kích thước `38px × 38px`, bo góc `6px`, bọc trong container `flex-shrink: 0`. Khi không có ảnh hoặc tên không khớp trong danh mục, cột ảnh tự động ẩn (`display: none`) để nhường toàn bộ không gian cho cột 2.
     - **Cột 2 (`.import-prod-col-main`)**: Chiếm trọn bề ngang còn lại (`flex: 1; min-width: 0;`), gồm 2 dòng layout:
       - **Dòng 1 (`.import-prod-row-top`)**: Số thứ tự (`.import-prod-num`), Tên sản phẩm (`.import-prod-name-edit` / `.import-prod-name`), Thẻ tag dung tích (`.import-badge-size` bọc trong `.import-prod-text-flow`).
       - **Dòng 2 (`.import-prod-row-bottom`)**: Đơn giá (`gia`), Số lượng (`sl`), và Thành tiền (`thanh_tien`).

## 5.6. Gom nhóm kiện hàng & Tách biệt đơn thăm dò (Package Grouping & Auto-merge)
1. **Khóa gom nhóm kiện hàng**:
   - Kiện hàng gom các dòng sản phẩm có chung: **Ngày + Người gửi + Trạng thái**.
   - `groupKey = "${dateVal}___${cleanSender}___${statusKey}"`.
2. **Tách biệt bắt buộc giữa Đơn thật và Đơn thăm dò**:
   - Các dòng có trạng thái không phát sinh tiền nhập kho (`Hỏi Giá`, `Hoàn Hàng`) **bắt buộc phải tách thành thẻ riêng biệt**, tuyệt đối không được gom chung vào thẻ đơn hàng thực tế (`Đã Nhận`, `Đang về`, `Chờ hàng`) dù có cùng Ngày và cùng Người gửi.
3. **Cơ chế tự động Merge (Gom đơn thông minh)**:
   - Dữ liệu trên Google Sheet được lưu dưới dạng từng dòng riêng lẻ (Flat rows).
   - Bất kể một dòng nằm ở dòng thứ 2 hay vừa được thêm vào dòng 3000 ở cuối sheet, khi nạp vào Extension, nếu có cùng **Ngày + Người gửi + Trạng thái**, hệ thống **tự động merge** các dòng đó vào chung một thẻ kiện hàng duy nhất. Số lượng món và tổng tiền kiện sẽ tự động cộng dồn chính xác.

## 5.7. Thêm mới kiện hàng (Add New Package Modal - Chuẩn Thẻ Kiện Hàng Đồng Bộ .import-card.card-editable)
1. **Layout Thẻ Kiện Hàng Đồng Bộ (`#addImportCard.import-card.card-editable`)**:
   - Form thêm mới trong `#modalAddImport` được thiết kế tương tự 100% như một thẻ kiện hàng bình thường đang ở chế độ chỉnh sửa (`.import-card.card-editable`), chia sẻ 100% markup, CSS, font chữ, border, và bộ xử lý sự kiện:
     - **Header 3 Cột × 2 Hàng (`#addImportCardHeader.import-card-row-top`)**: Cột 1 (Ngày, Người gửi), Cột 2 (Trạng thái, Đã thanh toán), Cột 3 (Người nhập, Nguồn tiền). Toàn bộ là các thẻ `span[data-field][contenteditable="true"]` kế thừa trọn vẹn styling của thẻ bên ngoài (`.import-top-val`, `.import-badge`). 5 trường giá trị đơn giản gồm Ngày (`ngay`), Trạng thái (`tinh_trang`), Đã thanh toán (`da_thanh_toan`), Người nhập (`nguoi_nhap`), và Nguồn tiền (`nguon_tien`) sử dụng thẻ dropdown `<select>` mặc định của trình duyệt (`appearance: none; -webkit-appearance: none;`) gọn gàng, tiết kiệm không gian, phản hồi tức thì và không chiếm dụng DOM menu nổi. Riêng trường Người gửi (`nguoi_gui`) là `span[contenteditable="true"]` có gợi ý từ `List-Người gửi`.
     - **Bộ điều khiển Combobox dùng chung (`#importComboboxMenu`)**: Click hoặc focus vào bất kỳ ô nào (`ngay`, `nguoi_gui`, `tinh_trang`, `da_thanh_toan`, `nguoi_nhap`, `nguon_tien`, `ghi_chu`, `ten`, `dung_tich`) đều kích hoạt menu dropdown nền tối viền vàng gold đồng bộ 100% với bên ngoài, lấy dữ liệu từ các cột `List-*` và từ điển danh mục `allProducts`.
       - Ô **Tên sản phẩm** đã có chữ: vừa click/focus là **tìm ngay theo chữ đang có** (`searchProducts`, như lúc gõ), dòng đầu là tên khớp nhất (Enter chọn dòng này). Ô Tên trống → danh sách tên A-Z. Các ô khác: mở ra hiện đủ danh sách, chỉ lọc khi gõ.
     - **Đổi màu Header & Viền thẻ động**: Nền header đổi màu theo Trạng thái (Xanh lá `theme-status-done` khi `Đã Nhận`, Vàng khi `Đang về`, Đỏ khi `Hỏi Giá` / `Hoàn Hàng`); Viền thẻ 1.5px đổi theo Thanh toán (Xanh lá `theme-pay-paid` khi `Đã TT`, Đỏ `theme-pay-unpaid` khi `Chưa TT`). Tự động khóa/mở khóa thanh toán, nguồn tiền, SL khi chuyển trạng thái Hỏi Giá / Hoàn Hàng qua `applyStatusToCardUI`.
     - **Từng dòng sản phẩm 2 Cột (`.import-product-item.add-product-row-item`)**: Cột 1 là thumbnail 38×38px (tự động nhận diện và hiện ảnh từ catalog `allProducts`, ẩn khi chưa có tên), Cột 2 là Hàng 1 (STT + Tên sản phẩm + Ô Dung tích 2 phần Loại/Số ml như §5.1 + Nút xóa ✕) và Hàng 2 (Giá + SL + 💵 Thành tiền). Các trường đều là `span[data-field][contenteditable="true"]`, Giá và SL kiểm soát chỉ cho phép gõ số và tự động tính tổng tiền món và tổng kiện qua `updateCardLiveTotal`.
     - **Vị trí nút `+ Thêm sản phẩm` (`#btnAddImportProductRow`)**: Nằm ngay bên dưới dòng sản phẩm cuối cùng của kiện hàng, có đường viền nét đứt màu gold tinh tế.
     - **Ghi chú**: mỗi dòng sản phẩm có ô `Ghi chú` riêng (`[data-field="ghi_chu"]` trong dòng), lưu vào cột ghi chú của đúng dòng đó.
     - **Footer thẻ**: tóm tắt số lượng món + tổng tiền kiện hàng tự động cập nhật trực tiếp (`#addImportItemsCount`, `#addImportTotalAmount`).
2. **Giá trị mặc định**:
   - Ngày: Ngày hôm nay (`DD/MM/YYYY`).
   - Người nhập: Tự động điền chính xác tên tài khoản Admin đang đăng nhập hệ thống (`Dương`, `Quân`, hoặc `Minh`).
   - Người gửi: trống (chữ gợi ý `Người gửi`), click vào mở gợi ý từ `List-Người gửi`.
   - Trạng thái: Mặc định phần tử đầu tiên của `List-Tình Trạng` (hoặc `Đã Nhận`).
   - Thanh toán: Mặc định `Đã TT`.
   - Nguồn tiền: trống (lựa chọn `(Trống)`), chọn từ `List-Nguồn Tiền`.
3. **Cơ chế ghi nhận & Lưu trữ**:
   - Gửi API POST `action: "add_import_rows"`, Google Apps Script dò tìm dòng cuối cùng có dữ liệu của cột "Tên" (`lastNameRow`), và ghi chèn dữ liệu mới bắt đầu ngay tại dòng tiếp sau (`targetRow = lastNameRow + 1`) bằng lệnh `setValues` theo khối; tuyệt đối không dùng `appendRow` để tránh bị nhảy xuống đáy bảng tính do các cột khác có checkbox/công thức rác.
   - Nạp vào RAM, lưu cache, kích hoạt Auto-merge và render tức thì với thông báo Toast thành công.

## 5.8. Nút mở nhanh bảng tính Google Sheet (`#btnOpenImportSheet`)
1. **Vị trí & Bố cục**:
   - Nằm ở góc bên trái của thanh `.import-summary-bar` (ngay trên đầu danh sách cuộn kiện hàng, căn đều 2 bên với bộ đếm đơn hàng bên phải qua `justify-content: space-between`).
2. **Quy chuẩn hiển thị & Màu sắc (Token System)**:
   - Nút dạng nhỏ gọn (`font-size: 10px; font-weight: 600; padding: 2px 7px; border-radius: 4px;`).
   - Sử dụng đúng token màu xanh lá thương hiệu: viền và chữ `var(--c-green)`, nền `var(--c-green-bg)`. Khi hover: nền chuyển `var(--c-green)` và chữ chuyển trắng `#ffffff`.
   - Hiển thị chữ `"file Nhập"` gọn gàng, không dùng icon vẽ inline.
3. **Hành vi mở trang**:
   - Khi bấm, tự động mở bảng tính Google Sheet Nhập Hàng (`https://docs.google.com/spreadsheets/d/1jrlUYUTx2qlVw1URIbRCMLpxo6zA_HNXE7PeY86O3qA/edit?usp=sharing`) bằng `chrome.tabs.create` (trên Chrome MV3 Extension) hoặc `window.open(url, "_blank")`.

## 5.9. Bộ lọc kiện hàng & Soát lỗi dữ liệu (`#btnImportFilterToggle`, `#importFilterDropdown`)
1. **Vị trí & Biểu tượng**:
   - Nằm trên thanh toolbar `.import-toolbar`, đặt ngay bên trái nút `+ Thêm đơn`.
   - Sử dụng trực tiếp file biểu tượng có sẵn trong thư mục `svg/`: `<img src="svg/filter.svg" class="filter-svg" alt="Bộ lọc">` (tuyệt đối không nhúng mã SVG inline vẽ tay). Kích thước nút chuẩn 34x34px, bo góc 8px.
   - Có chấm đỏ `#importFilterDot` ở góc trên bên phải báo hiệu khi đang có bộ lọc hoạt động. Khi kích hoạt, nút sáng viền vàng gold + ánh hào quang `box-shadow: 0 0 10px var(--gold-glow);`.
2. **Menu Dropdown Popover (`#importFilterDropdown`)**:
   - Bố cục gọn gàng (rộng 230px, bo góc 10px, đổ bóng elevation, căn mép phải toolbar `right: 10px;` chống tràn màn hình).
   - Tự động đóng khi click ra ngoài hoặc nhấn phím `Escape`.
   - Hiển thị số đếm theo thời gian thực (real-time badge count) cho từng tiêu chí. Các mục soát lỗi có số lượng > 0 sẽ hiển thị badge màu đỏ `--c-red` / `--c-red-bg` cảnh báo.
3. **Danh mục 7 tiêu chí lọc chuẩn**:
   - **Mục mặc định**: `📋 Tất cả đơn` (xóa lọc, hiện toàn bộ danh sách).
   - **Nhóm Soát lỗi dữ liệu (Data Quality)**:
     1. `⚠️ Chưa thanh toán` (`unpaid`): Lọc đơn thực tế có `da_thanh_toan` chưa trả (`✗ Chưa TT`).
     2. `👤 Thiếu người gửi` (`missing_sender`): Lọc đơn có ô Người gửi bị trống hoặc `-`.
     3. `🏷️ Có tên thiếu giá` (`missing_price`): Lọc đơn có tên sản phẩm nhưng Giá bị trống hoặc `= 0` (bỏ qua đơn Hỏi Giá/Hoàn Hàng).
     4. `💳 Đã TT thiếu nguồn` (`missing_fund`): Lọc đơn đã đánh dấu `✓ Đã TT` nhưng ô Nguồn tiền lại để trống hoặc `—` (tránh lệch sổ quỹ).
     5. `🔢 Thiếu số lượng (SL ≤ 0)` (`missing_qty`): Lọc đơn có tên sản phẩm nhưng SL bị trống hoặc `<= 0`.
   - **Nhóm Trạng thái kiện hàng (Status - 5 mục chuẩn)**:
     6. `✅ Đã Nhận` (`status_danhan`): Lọc đơn đã nhận / đã về / hoàn thành.
     7. `⏳ Order` (`status_order`): Lọc đơn đang đặt hàng / đang về / chờ hàng.
     8. `↩️ Hoàn Hàng` (`status_hoanhang`): Lọc đơn trả hàng hoàn tiền / hủy.
     9. `❓ Hỏi Giá` (`status_hoigia`): Lọc đơn khảo giá thị trường.
     10. `⚪ Chưa Rõ Trạng Thái` (`status_chuaro`): Lọc đơn chưa rõ hoặc để trống trạng thái.
4. **Huy hiệu bộ lọc đang hoạt động (`#importActiveFilterBadge`)**:
   - Khi có bộ lọc đang bật, trên thanh `.import-summary-bar` (cạnh nút `file Nhập`) xuất hiện một badge vàng `[ Tên bộ lọc ✕ ]`.
   - Bấm vào dấu `✕` trên badge sẽ xóa lọc và trở về danh sách đầy đủ ngay lập tức.
5. **Ghi nhớ trạng thái (State Persistence - Rule 6.2)**:
   - Tiêu chí lọc được lưu tự động vào `StorageHelper` (`activeImportFilter`) và khôi phục nguyên vẹn khi mở lại Extension.

---

# 6. TAB THỐNG KÊ (ANALYTICS & STATS TAB)

## 6.1. Bảo mật & Quản lý Router phân hệ (Sub-tabs Dropdown List)
1. **Bảo mật và Phân quyền Quản trị (Admin-Only Access)**:
   - Toàn bộ tab Thống Kê (`#tabStats`, `#paneStats`) và các file logic thống kê chỉ xuất hiện, hoạt động và tải dữ liệu khi Quản Trị Viên đã đăng nhập thành công (`checkIsAdminLoggedIn()`).
   - Khi chưa đăng nhập hoặc khi đăng xuất (`btnConfirmLogout`), nút tab và nội dung thống kê phải được ẩn hoàn toàn (`display: none`), dữ liệu trong RAM được xóa sạch (`clearStatsData()`), không để lộ thông tin tài chính ra giao diện người dùng thông thường.
2. **Cấu trúc phân hệ Module bằng tiếng Anh (Modular English Naming)**:
   - Các file phục vụ thống kê được đặt tên tiếng Anh chuẩn mực trong thư mục `stats/`:
     - `stats/stats.js`: Controller điều phối dropdown list và quản lý router giữa các phân hệ thống kê.
     - `stats/stats.css`: Bố cục layout tổng thể, dropdown list chọn mục con và khung cuộn mượt mà.
     - `stats/stats-finance.js`: Bộ máy tính toán, tổng hợp số liệu chi tiêu thành tiền theo Tháng và Năm.
     - `stats/stats-finance.css`: Giao diện bộ lọc thời gian, thẻ KPI chỉ số, thanh tỷ lệ chi tiêu tiến trình và lưới so sánh các năm.
     - `stats/stats-sender.js`: Phân hệ thống kê người gửi, lịch sử nhập hàng của từng người gửi.
     - `stats/stats-product.js`: Phân hệ thống kê lịch sử giá & người bán của từng chai nước hoa trùng tên.

## 6.2. Quy tắc Lưu trạng thái người dùng (State Persistence Rule)
> **Nguyên tắc cốt lõi cho Tab Thống Kê**: Người dùng đã chọn xem mục nào và sắp xếp danh sách theo tiêu chí nào thì hệ thống **bắt buộc phải ghi nhớ 100%**, khi chuyển qua lại giữa các tab hoặc reload Extension phải khôi phục nguyên vẹn trạng thái đó.

1. **Lưu trạng thái Sub-tab được chọn cuối cùng (`statsActiveSubtab`)**:
   - Khi người dùng bấm chuyển giữa 3 nút phân hệ (`.stats-subnav-btn`: `finance`, `sender`, `product` chia đều 3 cột, thiết kế Icon-Only dùng icon vector nguyên bản `tab-money.svg`, `tab-seller.svg`, `tab-perfume.svg` kèm tooltip hover): Lựa chọn được lưu tức thì vào `StorageHelper` (với fallback đồng bộ sang `localStorage`).
   - Khi mở lại Tab Thống Kê hoặc mở lại Extension: Tự động khôi phục đúng sub-tab người dùng vừa thao tác (ví dụ: đang ở `Người Gửi` thì giữ nguyên ở `Người Gửi`, tuyệt đối không tự ý reset về `Tổng Thành Tiền`).
2. **Lưu trạng thái Sắp xếp (Sort Mode) và Tùy chọn hiển thị của từng phân hệ**:
   - **Phân hệ Tổng thành tiền (`stats-finance.js`)**:
     - `statsFinanceSortMode`: Ghi nhớ tiêu chí sắp xếp các dòng Năm (`recent`: Năm mới nhất, `oldest`: Năm cũ nhất, `total`: Theo tổng tiền).
     - `statsFinanceDetailMode`: Ghi nhớ trạng thái bật/tắt của nút `👁️ Chi tiết` (hiển thị số kiện, số chai, % cao điểm).
   - **Phân hệ Người gửi (`stats-sender.js`)**:
     - `statsSenderSortMode`: Ghi nhớ tiêu chí sắp xếp danh sách người gửi (`recent`: Nhập gần nhất, `total`: Theo tổng tiền, `name`: Theo chữ cái A-Z).
     - `statsSenderDetailSortMode`: Ghi nhớ tiêu chí sắp xếp danh sách chai trong chi tiết của người gửi (`recent`: Ngày mới nhất, `oldest`: Ngày cũ nhất, `name`: Tên chai A-Z, `price_desc`: Giá cao nhất).
3. **Quy tắc mở rộng bắt buộc cho mọi phân hệ mới trong tương lai**:
   - Bất kỳ phân hệ thống kê nào được bổ sung sau này (ví dụ: `stats-product.js` chai trùng tên, thống kê thương hiệu, v.v.) **bắt buộc phải áp dụng quy chuẩn lưu trữ trạng thái này** (Single Source of Truth về State Persistence):
     - Tự động nạp giá trị đã lưu khi khởi tạo module.
     - Tự động ghi lại giá trị mới ngay khi người dùng thay đổi sort/filter/view options qua `StorageHelper.set()`.
     - Khi đăng xuất Quản Trị Viên: Chỉ xóa sạch dữ liệu DOM hiển thị (`container.innerHTML = ""`) và các thông tin truy vấn tìm kiếm nhạy cảm, **tuyệt đối giữ nguyên tùy chọn sort/preferences** để khi Admin đăng nhập lại vẫn có trải nghiệm thân thuộc.

## 6.3. Quy tắc định dạng tiền tệ và số liệu tài chính (Dot Separator Without Unit)
- Toàn bộ các con số tài chính hiển thị trên giao diện Thống Kê bắt buộc sử dụng định dạng số có dấu chấm phân cách hàng nghìn và **tuyệt đối không kèm ký hiệu đơn vị tiền tệ** (ví dụ: `125.400.000`, không viết `125.400.000đ`). Sử dụng hàm `formatMoneyVND()` từ `common/formatters.js`.

## 6.4. Phân hệ Thống kê Tổng thành tiền (Finance Stats: Collapsible Years, Bar Chart, Month Grid, Nút Sort)
1. **Thanh Toolbar đầu trang (`.finance-toolbar`)**:
   - Tiêu đề hiển thị: `💰 Tổng: [số tiền]` tính tổng thành tiền của tất cả các năm cộng lại (`grandTotal`), số tiền làm nổi bật bằng màu vàng Gold thương hiệu.
   - Bên phải chứa nút Sắp xếp năm (`btnFinanceSortToggle`) và nút Bật/Tắt hiển thị chi tiết (`btnFinanceDetailToggle`).
2. **Giao diện dòng Năm Collapsible**:
   - Năm bên trái, tổng tiền năm bên phải (`formatMoneyVND`).
   - Thanh tiến trình `finance-progress-fill` bên dưới hiển thị tỷ lệ % so với năm cao điểm nhất để so sánh trực quan giữa các năm.
   - Click vào dòng Năm để mở rộng / thu gọn độc lập (`is-expanded`), tự động mở sẵn năm mới nhất chỉ duy nhất 1 lần khi khởi tạo (`isFinanceInitialized`). Cho phép đóng toàn bộ các năm hoặc mở nhiều năm tùy ý.
   - Tự động bảo lưu vị trí thanh cuộn (`scrollTop`) khi đóng / mở thẻ để tránh giật giao diện lên đầu.
3. **Nút Sắp xếp Năm (`btnFinanceSortToggle`)**:
   - Tích hợp nút Filter (reuse icon từ tab Nước hoa) ngay trên thanh toolbar cạnh nút Chi tiết.
   - Menu dropdown hỗ trợ 3 tiêu chí: 🗓️ Năm mới nhất (mặc định), 🗓️ Năm cũ nhất, 💵 Theo tổng tiền.
   - Tự động đóng menu khi click ra ngoài hoặc khi chọn xong.
4. **Nội dung mở rộng bên trong dòng Năm**:
   - Bắt buộc thiết lập `flex-shrink: 0` trên toàn bộ thẻ và mục con để ngăn flexbox co rút chiều cao, đảm bảo thanh cuộn mượt mà không bị ép vào chiều cao extension:
     1. **Biểu đồ cột đứng 12 tháng (`finance-bar-chart`)**: Thiết kế pure HTML/CSS flexbox `align-items: flex-end`, chiều cao chuẩn 120px, nhãn T1...T12 sắc nét, cột đổi màu gradient khi hover, làm nổi bật cột tháng cao điểm nhất năm (thẻ sao ⭐ / viền sáng).
     2. **Lưới 3 cột × 4 hàng 12 tháng (`finance-month-grid`)**: Hiển thị cố định 12 tháng trong năm. Tên tháng ở trên, tổng thành tiền của tháng ở dưới.
5. **Nút "Chi tiết" (`btnFinanceDetailToggle`)**:
   - Nút pill toggle ở toolbar trên cùng: Mặc định tắt cho gọn gàng.
   - Khi bật: trên mỗi dòng Năm và từng ô Tháng sẽ hiển thị thêm: số kiện hàng, số chai, và % cao điểm.
   - Hover vào từng cột biểu đồ có tooltip chi tiết (Tháng/Năm, tổng tiền, số kiện, số chai, % đỉnh).

## 6.5. Phân hệ Thống kê theo Người gửi (Sender Stats: Danh sách, Chi tiết, Phân cột Tên - Dung tích, Nút Sort)
1. **Danh sách tất cả người gửi**:
   - Hiển thị danh sách người gửi (`nguoi_gui`), thanh tìm kiếm tên người gửi không dấu (`removeAccents`).
   - Nút Filter danh sách người gửi hỗ trợ 3 chế độ sắp xếp: 🗓️ Nhập gần nhất, 💵 Theo tổng tiền, 🔤 Theo chữ cái (A-Z).
2. **Màn hình Chi tiết người gửi**:
   - Khi click vào 1 người gửi: hiển thị màn hình chi tiết gồm header tóm tắt (số món, số chai, tổng tiền) và nút Trở về danh sách.
   - Thanh tìm kiếm chai: bọc trong `.sender-search-row` với `flex-shrink: 0`, chiều cao chuẩn 32px, không bị co giãn chiều dọc.
   - **Nút Sort danh sách chai**: Nằm ngay bên phải ô tìm kiếm chai, hỗ trợ 4 tiêu chí sắp xếp:
     - 🗓️ **Ngày nhập mới nhất** (mặc định - mới nhất lên trên cùng).
     - 🗓️ **Ngày nhập cũ nhất** (xếp theo thứ tự ngày tăng dần).
     - 🔤 **Theo tên chai (A-Z)** (chuẩn bảng chữ cái tiếng Việt).
     - 💵 **Theo giá cao nhất** (xếp theo đơn giá từ cao xuống thấp).
   - Tự động đóng menu sort khi click ra ngoài hoặc khi bấm nút Trở về danh sách.
3. **Bố cục từng dòng chai nước hoa**:
   - Phía trước là ảnh thumbnail nếu tên khớp 100% trong `allProducts` qua hàm `getProductImageByName()` (nếu không khớp 100% thì ẩn ảnh).
   - **Hàng trên:** Tên chai (`ten`) và Thẻ tag dung tích (`dung_tich`) áp dụng cơ chế text-flow inline (`.sender-item-row-top { display: block; line-height: 1.4; }` và `.sender-item-name { display: inline; }`). Thẻ tag dung tích trôi dính liền sát ngay sau chữ cuối cùng của tên chai kể cả khi rớt dòng thứ 2, phong cách thẻ gold bo góc.
   - **Hàng dưới:** Phía bên dưới là các thẻ meta (Ngày `ngay`, Trạng thái, SL) và **Giá tiền** (`gia` / `formatMoneyVND`) nằm ở góc bên phải.

## 6.6. Nguồn dữ liệu & Loại trừ trạng thái không chi tiền (SSOT & Data Integrity)
- Lấy dữ liệu trực tiếp từ mảng `importRawData` của Tab Nhập hàng qua `window.getImportRawData()`.
- Tuyệt đối loại trừ các đơn hàng không phát sinh chi phí thực tế: Chỉ gồm `"Hỏi Giá"` và `"Hoàn Hàng"`.
- Tự động lắng nghe và cập nhật lại số liệu thống kê ngay khi dữ liệu Tab Nhập có thay đổi thông qua sự kiện `window.onImportDataUpdated()`.

## 6.7. Phân hệ Thống kê theo Sản phẩm (Product Stats: Danh sách chai chuẩn & Lịch sử nhập hàng)
1. **Nguồn dữ liệu danh mục & đồng bộ Google Sheet**:
   - Cột dữ liệu sản phẩm trên Google Sheet tab `Nhập` là `"Sản Phẩm"` (trước đây là `"Tên"`), được API Apps Script tự động đọc vào key `item.ten`.
   - Danh sách chuẩn các chai nước hoa được trích xuất từ cột `"List-Sản phẩm"` vào `cachedImportLists["List-Sản phẩm"]`.
   - Thuật toán tổng hợp tự động kết hợp danh sách từ `"List-Sản phẩm"` với các dòng thực tế trong `importRawData` để đảm bảo 100% không bao giờ bỏ sót bất kỳ chai nào đã từng nhập.
2. **Màn hình Cấp 1 (Master Product List)**:
   - Hiển thị danh sách các chai nước hoa kèm ảnh thumbnail (`getProductImageByName()`), tên chai, tổng số lần nhập, tổng số chai (`sl`), giá nhập gần nhất và ngày gần nhất.
   - Thanh tìm kiếm tức thì theo tên chai (bỏ dấu tiếng Việt qua `removeAccents`).
   - Nút Filter hỗ trợ 4 chế độ sắp xếp: 🗓️ Nhập gần nhất (mặc định), 📦 Nhập nhiều nhất, 🔤 Theo chữ cái (A-Z), 💵 Theo giá mới nhất (Cao → Thấp).
3. **Màn hình Cấp 2 (Product History Drill-down)**:
   - Khi click vào bất kỳ chai nước hoa nào, mở màn hình Lịch Sử Chi Tiết với nút `← Trở về`.
   - Header hiển thị ảnh chai, tên chai, thanh stats tổng kết: Đã nhập X lần • Tổng Y chai • Giá mới nhất Z đ • Khoảng giá biến động Min ~ Max.
   - Thanh tìm kiếm trong lịch sử: lọc nhanh theo Người gửi (`nguoi_gui`), Ngày (`ngay`), Ghi chú (`ghi_chu`), Dung tích (`dung_tich`).
   - Nút Filter sắp xếp lịch sử: 🗓️ Ngày mới nhất, 🗓️ Ngày cũ nhất, 💵 Giá cao nhất, 💵 Giá thấp nhất, 👤 Theo người gửi (A-Z).
   - Bố cục từng dòng lịch sử:
     - **Hàng trên:** Người gửi (`👤 nguoi_gui`) nổi bật bên trái, Giá nhập (`gia` / `formatMoneyVND` màu vàng kim) bên phải.
     - **Hàng dưới:** Ngày nhập `🗓️ ngay`, Thẻ dung tích (`dung_tich`), Thẻ số lượng (`SL: qty`), Thẻ trạng thái đơn hàng (`tinh_trang` color-coded), Ghi chú (`ghi_chu`).

---

# 7. HẠ TẦNG VÀ TÍCH HỢP HỆ THỐNG (SYSTEM INTEGRATION & STORAGE)

## 7.1. Cơ chế lưu trữ StorageHelper (chrome.storage.local & localStorage fallback)
1. **Kiến trúc Storage Wrapper**:
   - `StorageHelper` (`storage-helper.js`) là bộ điều phối đọc/ghi dữ liệu chính thức cho Extension.
   - Sử dụng `chrome.storage.local` khi chạy trong môi trường Chrome Extension và tự động fallback sang `localStorage` với JSON serialization an toàn khi chạy trên trình duyệt web thông thường.
   - **Bắt buộc quyền `"storage"` trong manifest** (kèm `"unlimitedStorage"` để không giới hạn dung lượng). Thiếu quyền này thì `chrome.storage` không tồn tại, StorageHelper rơi về `localStorage` (giới hạn ~5 triệu ký tự cho cả extension, ghi quá là **mất âm thầm**) - lỗi cũ làm dữ liệu dán ở Mini Tools mất khi đóng cửa sổ.
   - **Chuyển dữ liệu cũ**: lần đầu chạy với `chrome.storage`, StorageHelper chép mọi khóa `localStorage` chưa có sang `chrome.storage` (đánh dấu `__migratedFromLocalStorage`), rồi xóa khỏi `localStorage` - trừ các khóa nhỏ vẫn được đọc thẳng từ `localStorage` để áp ngay trước khi vẽ (`LOCAL_DIRECT_KEY`: `theme`, `stats*`, `costChecker*`, `*ShowLargeImage`). Thêm khóa đọc thẳng `localStorage` mới thì thêm vào `LOCAL_DIRECT_KEY`.
   - `StorageHelper.set()` trả về `true` / `false` (lưu không được). Dữ liệu lớn người dùng dán (Mini Tools) phải kiểm tra và toast "Không lưu được dữ liệu vừa dán…".
   - Kiểm thử phần lưu trữ phải chạy **trong extension thật** (Chrome for Testing `--headless=new --load-extension`), không dùng trang file:// (ở đó luôn là `localStorage`).
2. **Quy chuẩn đặt tên khóa lưu trữ (Storage Keys Standard)**:
   - Tất cả các khóa lưu trữ phải có tiền tố rõ ràng theo phân hệ (ví dụ: `statsActiveSubtab`, `statsFinanceSortMode`, `statsFinanceDetailMode`, `statsSenderSortMode`, `statsSenderDetailSortMode`, `activeOrderDraft`, `cachedProducts`, `cachedImportData`).

## 7.2. Tích hợp Google Apps Script API & Đồng bộ thời gian thực
1. **Kết nối API Google Sheet**:
   - Sử dụng Google Apps Script Web App làm cầu nối trung gian bảo mật (Backend proxy). Mã nguồn 2 script nằm trong thư mục extension (chép vào Apps Script rồi deploy, URL ở `common/api-config.js`): **`google-data-sets.js`** (file Data Sets, chia 2 phần: PHẦN 1 **tab `Master Data`** gọi URL không tham số, PHẦN 2 **tab `Metadata`** gọi `?sheet=notes` cho tab Note Hương - xem §2b; deploy bằng "New version" của deployment cũ để giữ URL. Phần Master Data: Nước Hoa + Văn mẫu, `PRODUCTS_API_URL`; **tiêu đề ở hàng 2**, hàng 1 là nhóm cột / ghi chú, dữ liệu từ hàng 3; thêm cột thì thêm vào `FIELD_MAP`, tên tiêu đề không phân biệt hoa thường, mỗi trường 1 tên cột. Trường `name` lấy cột **`brand_n_name`** (tên đầy đủ "Hãng - Tên nồng độ"); dòng có tên không chứa chữ cái (vd `?!?`) coi như trống. Trường `fragrantica_id` lấy cột `Frangratica_ID`. **Xuân / Hạ / Thu / Đông / Ngày / Đêm** (`xuan`, `ha`, `thu`, `dong`, `ngay`, `dem`) không đọc cột riêng mà lấy từ cột **`tag`**: `mùa_Xuân` → "Xuân", `mùa_Hạ`, `mùa_Thu`, `mùa_Đông`, `ngày_Ngày` → "Ngày", `ngày_Đêm` → "Đêm" (không phân biệt hoa thường, bỏ khoảng trắng; không có thì rỗng). Fullbox / Tester có **10 ô**: `dungtich`, `giafull`, `tonkhofull`, `giavonfull`, `giatester`, `giavontest` 1..10 cùng số thứ tự (Gốc vẫn 1..5); tab Nước Hoa (bảng giá, xem chi tiết, bộ lọc giá, tổng tồn kho), Đơn hàng, Kiểm tra Giá Vốn, gợi ý Số ml tab Nhập đều đọc đủ 10. Sheet thiếu cột (vd `dungtich7..10`) → trả về rỗng, chèn cột đúng tên là có). **Thứ tự**: Apps Script trả theo thứ tự dòng sheet; extension tự sắp **sản phẩm theo bảng chữ cái tên** (`sortProductsByName` trong `common/formatters.js`, gọi khi nạp từ API / cache ở `panel.js` và `ToolShell.loadProducts`; tiếng Việt, không phân biệt hoa thường, số so theo giá trị, tên trống để cuối, trùng tên giữ thứ tự sheet), không có nút chọn kiểu sắp. **Văn mẫu + text tư vấn** (`nhom`, `tieu_de`, `anh`, `noi_dung`, `text_mau_tu_van`, `text_freeship`, `text_tang5ml`) nằm chung dòng với sản phẩm nhưng **giữ nguyên thứ tự dòng sheet** (tách ra, sắp phần sản phẩm, ghép lại theo vị trí). và **`google-nhap.js`** (sheet Nhập, `IMPORT_API_URL`).
   - Phương thức GET: Nạp dữ liệu sản phẩm (`Nước hoa`), dữ liệu bài viết (`Tin tức`), và dữ liệu nhập hàng (`Nhập`).
   - Phương thức POST: Ghi dữ liệu sửa kiện hàng (`update_import_rows`) và thêm mới kiện hàng (`add_import_rows`).
2. **Cơ chế Cache và Live Update**:
   - Bộ nhớ đệm RAM (`importRawData`, `allProducts`) giúp giao diện phản hồi tức thì với độ trễ 0ms.
   - Nút `Làm mới dữ liệu` trên thanh thương hiệu cho phép đồng bộ cưỡng bức dữ liệu mới nhất từ Google Sheet về máy bất kỳ lúc nào.

## 7.3. Cửa sổ Mini Window độc lập & Chrome Extension Manifest V3
1. **Cửa sổ Mini Window**:
   - Hỗ trợ mở Extension dưới dạng popup extension thông thường hoặc cửa sổ nổi riêng biệt (`chrome.windows.create`, kích thước chuẩn 420x720px) thông qua `common/mini-window.js`.
2. **Tuân thủ Manifest V3**:
   - Sử dụng Service Worker làm background script (`background.js`).
   - Tuyệt đối tuân thủ chính sách Content Security Policy (CSP): không dùng `eval()`, không dùng inline JavaScript (`onclick="..."`, `onerror="..."`), tách bạch hoàn toàn mã xử lý logic vào các tệp `.js` độc lập.

---

# 8. PHÂN HỆ CÔNG CỤ QUẢN TRỊ (MINI TOOLS & COST CHECKER)

## 8.1. Phân quyền & Vị trí Tab Mini Tools
- Nằm ở **Hàng 2 (`#tabRowSub`)**, đứng bên cạnh tab `Nhập` và `Thống Kê`.
- Chỉ Quản Trị Viên đăng nhập thành công (`isAdminLoggedIn === true`) mới thấy và sử dụng tab này; khi đăng xuất tự động ẩn và chuyển về tab Nước Hoa.
- **Bố cục dạng lưới 2 cột (`grid-template-columns: repeat(2, 1fr)`) phân thành 2 nhóm rõ ràng**:
  - **Nhóm 1 (`Tools`)** - thẻ có `data-tool-page`, mở bằng `openToolWindow(page)` trong `mini-tools.js` (cửa sổ popup vuông 900×900px, co theo màn hình; mỗi tool chỉ 1 cửa sổ, bấm lại thì focus cửa sổ đang mở):
    1. 🏷️ **Nhập Chi phí Vốn** (`mini-tools/cost-checker.html`, §8.2).
    2. 🧹 **.Chuẩn hóa Tên file Nhập Hàng** (`mini-tools/name-normalizer.html`, §8.3) - chỉ tài khoản Minh.
    3. 📏 **.Kiểm tra Tên & Dung Tích** (`mini-tools/volume-checker.html`, §8.4) - chỉ tài khoản Minh.
    4. 👥 **.Đồng bộ DSKH** (`mini-tools/dskh-sync.html`, §8.5) - chỉ tài khoản Minh.
    5. 📝 **Cập nhật thông tin Sản phẩm** (`mini-tools/product-update.html`, §8.6) - mọi tài khoản.
    6. 🔎 **.Tìm ID Fragrantica** (`mini-tools/fragrantica-id.html`, §8.8) - chỉ tài khoản Minh.
    7. 🌿 **.Tìm ID Notes** (`mini-tools/fragrantica-notes.html`, §8.9) - chỉ tài khoản Minh.
  - **Nhóm 2 (`Google Sheet`)**:
    2. 📗 **Chi Phí Vốn**: Mở tab Google Sheet Chi Phí Vốn.
    3. 📗 **Tổng Kết Tháng**: Mở tab Google Sheet Tổng Kết Tháng.
    4. 📗 **File Nhập**: Mở tab Google Sheet File Nhập.
    5. 📗 **Gửi Khách Zalo**: Mở tab Google Sheet Gửi Khách Zalo (`https://docs.google.com/spreadsheets/d/1K8kMtmAG0ZwNC9mr-tPQ3VkcAU7RzRWbBWlGu0y9Dzw/edit?gid=1199644754#gid=1199644754`).
    6. 📗 **Bảng Giá CTV**: Mở tab Google Sheet Bảng Giá CTV (`https://docs.google.com/spreadsheets/d/1RpeA7re9vYjyYwghuQev9SD_fp3JfPc9VJ2UjdoSvVk/edit?usp=sharing`).
    7. 📗 **.Data Sets**: Mở Google Sheet Data Sets (`https://docs.google.com/spreadsheets/d/1gZ67ufW3saPQfE5qC7XapLt8feuuFCE9mJwLY06qTBE/edit?usp=sharing`) - chỉ tài khoản Minh.
    8. 📗 **.Sapo Data**: Mở Google Sheet Sapo Data (`https://docs.google.com/spreadsheets/d/1YnsjpWdine38XIkSsihAGzIMhNPaJ1I6Cj-JlVNUyKw/edit?usp=drive_link`) - chỉ tài khoản Minh.

## 8.1b. Giao diện & JS dùng chung cho cửa sổ Mini Tools (`mini-tools/common/`)
- `common/tool-base.css`: font Nunito, khung `.tool-app`, `.tool-header`, `.tool-toolbar`, nút (`.btn-topbar`, `.btn-action`, `.btn-th-action`), bảng Excel (`.excel-table`, header dính, cột Hình `.th-thumb` rộng cố định 52px - bảng nào cũng phải để ít nhất 1 cột tên không đặt width để nhận phần dư, nếu không cột cố định sẽ bị kéo giãn, `.td-text`, `.td-edit` + `.excel-cell-textarea`, sáng dòng khi hover). Ô textarea tự cao theo nội dung bằng CSS `field-sizing: content`; **cấm** đo `scrollHeight` bằng JS để giãn ô (mỗi lần đo bắt cả bảng tính lại bố cục, bảng 400 dòng mất ~2,6 giây), toast `.tool-toast`, popup xác nhận `.tool-modal-overlay` / `.tool-modal` (tool cần popup thì nạp `../common/modal-controller.js` và chép khối `#confirmModal` trong `dskh-sync.html`, gọi `confirmAction`), thanh cuộn. File CSS của từng tool chỉ chứa style riêng (độ rộng cột, màu kết quả...).
- `common/tool-shell.js` (`ToolShell`): nút đổi theme, `showToast` (cần `#toolToast` + `#toolToastMsg`), `copyText`, `iconHtml(tên)` (thẻ icon SVG `../svg/<tên>.svg` dạng `.icon-mask`), `initImagePreview` (nút Ảnh lớn chỉ icon `images.svg`: Bật = viền + icon vàng `.active`, chú thích rê chuột ghi Bật/Tắt; mặc định Bật + khung 128×128 theo dòng; dòng cần `data-img`; thẻ `img#cursorImageTag` **không được có `src=""`** vì src rỗng bắn lỗi ảnh và bộ bắt lỗi ảnh toàn cục trong `formatters.js` sẽ ẩn luôn thẻ img), `thumbHtml`, `bindColumnNavigation` (Enter/↓/↑ theo cột, textarea cần `data-row` + `data-col`), `readMultilinePaste`, `confirmByDoubleClick` (bấm 2 lần trong 3 giây cho thao tác ghi đè/xóa: lần 1 nút chuyển đỏ `.armed` + toast "Bấm lần nữa để …", không đổi nội dung nút; quá 3 giây tự trở lại), `loadProducts` / `loadImportRows` (đọc cache của panel, chưa có mới gọi Apps Script; dữ liệu Nhập chỉ nạp khi Admin đang đăng nhập), `setDbStatus`, đọc / ghi bảng dán từ Google Sheet / Excel: `parseTsv` (Tab = sang ô, ô nhiều dòng trong ngoặc kép), `parseHeaderTable(text, columns, requiredColumn, { trim })` (tìm dòng tiêu đề có `requiredColumn`, nhận cột theo **tên** tiêu đề - bỏ khoảng trắng thừa, không phân biệt hoa thường, gom cách gõ dấu - xếp lại theo `columns`; trả `{ error: "" | "empty" | "no-header", rows, missing }`), `toTsv(columns, rows)` (dòng tiêu đề + dữ liệu, ô có Tab / xuống dòng / `"` bọc ngoặc kép, đọc lại được bằng `parseHeaderTable`). Tool nào cần dán bảng có tiêu đề thì dùng 3 hàm này, không viết lại.
- **Nút "Cột" - chọn cột hiển thị (mọi Mini Tool)**: `ToolShell.initColumnPicker(button, { storageKey, columns: [{ key, label, locked }], defaults }, onChange)` bọc nút trong `.tool-colpicker`, menu `.tool-colpicker-menu` (style trong `tool-base.css`): tiêu đề "Cột hiển thị" + nút **Hiện hết** (bỏ ẩn mọi cột) và **Mặc định** (về `defaults`) + 1 ô tick mỗi cột; cột `locked` (luôn có `#` và cột tên / mã chính) ô tick mờ, không bỏ được. Nút ghi `Cột` (hiện hết) hoặc `Cột 7/34`. Bấm ra ngoài / Esc đóng menu (kiểm tra bằng `e.composedPath()` vì bấm Hiện hết / Mặc định vẽ lại menu, nút vừa bấm bị gỡ khỏi trang); đổi ô tick hoặc bấm 2 nút thì vẽ lại ngay, menu vẫn mở. Lưu **danh sách cột đang ẩn** (`StorageHelper`, `storageKey`) nên cột thêm sau (vd chi nhánh mới) tự hiện; `defaults: null` = mặc định hiện tất cả. `picker.setConfig(config)` đổi bộ cột (tab khác) - đã `preload` thì áp ngay không gọi `onChange`. Bảng HTML viết sẵn dùng `ToolShell.applyHiddenColumns(table, columns, picker.isVisible)` (CSS `nth-child`, `columns` đúng thứ tự cột của bảng, cột 1 phải locked vì dòng trống dùng colspan). Đang áp (khóa lưu): Nhập Chi phí Vốn `costCheckerColumns` (# · Hình · Input/Output Name 🔒 · Input/Output Vốn · Merge Vốn), .Chuẩn hóa Tên file Nhập Hàng `nameNormalizerColumns` (# · Ngày · Hình · Input/Output Sản phẩm 🔒 · Input/Output Dung Tích · Giá · Khớp), .Kiểm tra Tên & Dung Tích tab Nhập `volumeCheckerColumns` (# · Hình · Tên 🔒 · DT1..DT5) / tab Sapo Web `volumeCheckerSapoColumns` (# · Hình · Tên 🔒 · SL), đổi tab bằng `picker.setConfig` - 3 tool này mặc định hiện tất cả; .Đồng bộ DSKH (§8.5) và Cập nhật thông tin Sản phẩm (§8.6) vẽ cột bằng JS.
- **Nút "Cố định" - cố định cột đầu khi cuộn ngang** (giống Xem > Cố định của Google Sheet): `ToolShell.initFreeze({ button, menu, table, container, columns: [{ key, label, width }], storageKey, defaultCount, isVisible })` → `{ apply, applyRow }`. HTML: `<div class="tool-freeze"><button class="btn-action" id="btnFreeze">Cố định</button><div class="tool-freeze-menu" id="freezeMenu" hidden></div></div>`. Menu "Không có cột nào" → "N cột (đến <label>)" tính theo cột đang hiện (`isVisible`, lấy từ nút Cột), vùng cố định ≤ 60% khung bảng (mục quá rộng mờ, cửa sổ hẹp thì tự lùi, đổi cỡ cửa sổ tự tính lại), nhớ lựa chọn (`storageKey`). JS gắn `.tool-sticky` + `left` vào th / td (dòng trống colspan bỏ qua), cột cuối `.tool-freeze-edge` (vạch ranh giới); CSS trong `tool-base.css` (ô dính giữ nền đặc kể cả lúc sáng dòng). Vẽ lại bảng thì gọi `apply()`, vẽ lại 1 dòng thì `applyRow(tr)`, đổi cột hiện (nút Cột) thì `apply()`. Đang áp: .Tìm ID Fragrantica (`fragranticaIdFreeze`, mặc định 1 cột `#`). .Đồng bộ DSKH có bản riêng trước đó (`.dskh-sticky`, §8.5).
- **Popup Copy (bắt buộc cho mọi nút Copy bảng / cột trong Mini Tools)**: `ToolShell.pickCopyRange(total, label)` mở popup (tự tạo DOM, style `.copy-range-*` + `.tool-modal*` trong `tool-base.css`, không cần `modal-controller.js`) gồm 2 mục: **Copy tất cả (N dòng)** (mặc định) và **Copy từ dòng [ ] đến dòng [ ]** - số dòng là cột `#` của bảng (không theo bộ lọc); **bỏ trống "từ dòng" = 1, bỏ trống "đến dòng" = dòng cuối**; gõ số là tự chọn mục thứ 2; số không phải số nguyên trong 1..N hoặc từ > đến → báo lỗi đỏ trong popup, không đóng. Enter = Copy, Esc / ✕ / Hủy / bấm nền = thôi (không copy). Trả `{ from, to } | null`. Copy danh sách dòng chữ thì dùng `ToolShell.copyLines(lines, label)` (popup + copy, trả `{ from, to, count } | null`); câu toast dùng `ToolShell.copiedRangeText(result, total)` ("12 dòng" hoặc "dòng 3–10 (8 dòng)"). Đang áp: Nhập Chi phí Vốn (Copy Output Name / Output Vốn / Merge Vốn), .Chuẩn hóa Tên file Nhập Hàng (Copy Output Sản phẩm / Output Dung Tích - toast ghi dán vào dòng `từ + 1` trên Sheet Nhập), Cập nhật thông tin Sản phẩm (Copy bảng). Thêm nút Copy mới phải đi qua popup này.
- Thứ tự nạp script trong trang tool: `../common/formatters.js` → `../storage-helper.js` → `../common/api-config.js` → `common/tool-shell.js` → script riêng của tool. `<head>` nạp `../theme.css`, `common/tool-base.css`, CSS của tool, `../theme-init.js`.
- URL Apps Script dùng chung ở `common/api-config.js` (`PRODUCTS_API_URL`, `IMPORT_API_URL`), không chép URL vào file khác.
- **Ô 2 hàng Input/Output** (`.td-stack` > `.cell-stack` > textarea + `.cell-result`, tạo bằng `ToolShell.stackedCellHtml`) và **tiêu đề 2 dòng** (`.th-stack` > `.th-line-input` / `.th-line-output`) nằm trong common: hàng trên Input chữ phụ, hàng dưới Output vàng, trùng 100% xanh (`.is-same`), cần xem lại đỏ (`.is-alert`). Dùng ở Nhập Chi phí Vốn (Input/Output Name, Input/Output Vốn) và .Chuẩn hóa Tên file Nhập Hàng. `stackedCellHtml` nhận `tdClass` để gắn class riêng của cột (vd căn phải cột số).
- **Bộ lọc dòng chung** (`ToolShell.initRowFilter(select, tbody)`, trả về hàm lọc lại 1 dòng để gọi sau mỗi lần vẽ kết quả): select `#filterSelect.toolbar-select` gồm `Tất Cả` (all) · `Đã Đúng` (ok: có kết quả và toàn bộ ô kết quả xanh) · `Cần Xem Xét` (review: có ít nhất 1 ô vàng) · `Cần Sửa` (fix: có ít nhất 1 ô đỏ). Đọc màu các ô `.cell-result` có giá trị: đỏ `.is-alert`, xanh `.is-same`, còn lại là vàng. Dòng vừa vàng vừa đỏ nằm ở cả Cần Xem Xét và Cần Sửa (phép OR); dòng trống chỉ hiện ở Tất Cả. Có ở cả 2 tool.
- **Phần đếm dòng trên toolbar trái** (`ToolShell.renderRowSummary(#rowSummary, tbody)`, `.row-summary`): chữ thường, lưới 2 dòng × 2 cột, không kẻ khung; thứ tự `xx Tất Cả` (chữ phụ) · `xx Đã Đúng` (xanh) / `xx Cần Xem Xét` (vàng) · `xx Cần Sửa` (đỏ). Đếm đúng theo quy tắc bộ lọc; `Tất Cả` = dòng có dữ liệu (ô nhập hoặc ô kết quả có giá trị). Cập nhật mỗi lần kết quả đổi.
- **Theme cho phần trình duyệt tự vẽ**: `color-scheme` dark/light theo `data-theme` và `.toolbar-select option` dùng `--bg-card` / `--text-primary`, để danh sách xổ xuống không bị nền trắng chữ trắng.
- **Nét đứt giữa 2 hàng** (ô `.cell-result` và tiêu đề `.th-line-output`): màu viền mờ 50% (`color-mix(in srgb, var(--border-color) 50%, transparent)`). Dòng trống không hiện hàng dưới nên không có nét đứt.
- **Cỡ chữ thống nhất 12.5px**: tiêu đề bảng (kể cả `Hình`, chữ đậm 800), hàng trên (textarea) và hàng dưới (`.cell-result`) của ô 2 hàng đều 12.5px, chữ thường 400, line-height 1.4. Chữ đỏ báo lỗi (`.is-alert`) không in đậm.
- **Nút toolbar Ảnh lớn / Nạp lại / Xóa trắng**: chỉ icon (icon 18px), nút vuông 32×32 (`.btn-action.btn-toolbar-icon`), có `title` + `aria-label`. Luôn nằm sát nhau ở **cuối bên phải** toolbar, thứ tự **Ảnh → Nạp → Xóa**; các điều khiển khác (ngưỡng, lọc, Danh mục chuẩn) đứng trước. Tool không có nút nào thì bỏ nút đó (vd Nhập Chi phí Vốn không có Nạp lại).
- **Bề ngang cột có nút trên tiêu đề**: đặt đủ rộng để tiêu đề + nút Dán / X / Copy nằm 1 dòng ở cả cửa sổ 760px và 900px (đo lại khi đổi chữ tiêu đề hoặc cỡ chữ).
- **Viền bảng tách riêng từng ô** (`border-collapse: separate; border-spacing: 0`, ô vẽ viền phải + dưới): tiêu đề dính (sticky) mang theo viền khi cuộn, không hở khe. Viền đỏ cả dòng vẽ bằng `box-shadow: inset`. Không đổi lại `border-collapse: collapse`.
- Tool mới bắt buộc dùng lại 2 file này, không viết lại theme / toast / bảng Excel riêng.
- **Icon nút (cả 2 tool, không dùng emoji trên nút)**: Copy cột = `copy.svg` (nút vuông 22×22 `.btn-icon-square`, không chữ); Xóa cột = `close.svg` (nút vuông); Nạp lại = `refresh.svg`; Ảnh lớn = `images.svg`; Xóa trắng = `delete.svg`; nút giao diện = `light-mode.svg` khi đang Tối / `dark-mode.svg` khi đang Sáng (giống panel). Nút Dán chỉ để chữ "Dán". Emoji trong toast giữ nguyên.

## 8.2. Công cụ "Nhập Chi phí Vốn" (Cost Checker Standalone Tool)
1. **Kiến trúc Cửa sổ Độc lập & Đơn Nhất (Single Instance, Square 900×900px)**:
   - Mở từ thẻ card trong tab Mini Tools dưới dạng cửa sổ popup riêng biệt (`mini-tools/cost-checker.html`).
   - **Kích thước cửa sổ chuẩn hình vuông**: Chiều cao bằng chiều ngang (`cao = ngang`, chuẩn `900×900px`, tự động co giãn an toàn theo màn hình người dùng).
   - Đảm bảo **chỉ duy nhất 1 cửa sổ tồn tại cùng lúc**: Khi người dùng bấm mở lại, hệ thống tự động tìm và focus ngay cửa sổ đang mở thay vì tạo cửa sổ mới.
2. **Bố cục Dạng Bảng Tính Excel Thống Nhất (Unified Spreadsheet View)**:
   - Toàn bộ các cột và cột số thứ tự `#` nằm chung trong một bảng tính Excel thống nhất, sử dụng **thanh cuộn chung duy nhất** (không chia khung riêng lẻ).
   - **Các cột** lần lượt: `#` · **`Hình`** · **`Input Name / Output Name`** (1 cột, ô 2 hàng: trên ô gõ Input Name, dưới Output Name chỉ xem - vàng, khớp 100% xanh; tiêu đề 2 dòng: dòng Input có nút Dán + Xóa cột, dòng Output có nút Copy) · **`Input Vốn / Output Vốn`** (1 cột rộng 170px, ô 2 hàng như cột Name, số căn phải: trên ô gõ Input Vốn, dưới Output Vốn chỉ xem - vàng khi chưa có Input Vốn, khớp xanh `.is-same`, lệch đỏ `.is-alert`; dòng có Input Vốn hoặc Output Vốn (`td.is-filled`) luôn giữ đủ 2 hàng, hàng thiếu giá trị để trống, không placeholder; dòng trống hẳn vẫn 1 hàng; tiêu đề 2 dòng: dòng Input có Dán + Xóa cột, dòng Output có Copy) · **`Merge Vốn`** (giữ riêng, rộng 135px, chữ 12.5px).
   - **Toolbar phải**: Lọc (§8.1b) · 2 nút icon 32×32 `Ảnh lớn` → `Xóa trắng` (§8.1b). Xóa trắng ở tool này bấm 1 lần là xóa.
   - **Font chữ đồng bộ 100%**: Sử dụng font Nunito Variable offline chuẩn từ thư mục `Nunito/` (`@font-face`) chia sẻ cùng toàn bộ Extension.
   - **Định dạng hiển thị dữ liệu**: Output Name màu vàng; khi tên tìm được **khớp chính xác 100%** từng chữ cái với Input Name (đầy đủ hoặc tên rút gọn) thì chuyển **màu xanh lá (`.is-same`)**.
   - **Quy tắc bỏ chữ Chiết**: Riêng phân loại Chiết tuyệt đối **không ghi chữ 'Chiết'** mà chỉ ghi dung tích đi kèm (ví dụ: `Afnan - Supremacy Collector's Edition EDP - 10ml`).
   - **Cột Hình thumbnail**: Nằm ngay trước cột `Input Name / Output Name`, rộng cố định 52px, ảnh hiển thị trực tiếp trong ô mà không có khung viền con bên trong.
   - **Nút Ảnh lớn & Khung xem ảnh 128×128 neo theo dòng**: Nút toggle chỉ icon trên Toolbar (`#btnTogglePreview`), Bật thì viền + icon vàng (`.active`), rê chuột hiện chú thích "Ảnh lớn: Bật/Tắt". **Mặc định BẬT**; khi bật, khi rê chuột vào dòng bất kỳ có ảnh, khung xem ảnh kích thước **128×128px** sẽ hiển thị cố định ngay **phía trên (hoặc phía dưới nếu sát mép trên)** của dòng đó và căn thẳng hàng với cột `Hình` (không bám theo con trỏ chuột). Trạng thái nút được lưu vào `localStorage`. Dùng chung `ToolShell.initImagePreview` + `ToolShell.thumbHtml` (§8.1b).
   - **Viền đỏ dòng lệch giá**: dòng nào có `Output Vốn` lệch với `Input Vốn` (chữ đỏ) thì cả dòng có viền đỏ (`.excel-row.row-alert`); sửa lại cho khớp thì viền tự mất.
   - **Căn giữa dọc tuyệt đối (Vertical Middle Alignment)**: Toàn bộ nội dung văn bản và ô nhập liệu trên tất cả các cột (`#`, `Output Name`, `Hình`, `Input Name`, `Input Vốn`, `Output Vốn`, `Merge Vốn`) luôn được căn giữa dòng theo trục dọc (`vertical-align: middle;`, kết hợp khung bọc `.cell-flex-wrap { display: flex; align-items: center; }` cho textarea). Kể cả khi tên dài tự động ngắt dòng (word-wrap) làm tăng chiều cao hàng thì nội dung của các cột bên cạnh vẫn luôn giữ vị trí chính giữa dòng chuẩn xác.
   - **Hỗ trợ Word Wrap (xuống dòng tự nhiên)**: Khi tên sản phẩm hoặc nội dung quá dài, ô tự động ngắt dòng tự nhiên (`white-space: pre-wrap; word-break: break-word`) và tự co giãn chiều cao dòng mượt mà.
   - **Khởi động tức thì (Zero-latency Instant Display)**: Dữ liệu đã lưu ở các cột (Input Name, Input Vốn, Output Name, Output Vốn, Hình) được đọc đồng bộ từ `localStorage` và hiển thị lên màn hình ngay tức thì (0ms) khi mở popup mà không phải chờ quá trình tải mạng. Quá trình tra cứu đối chiếu từ Google Sheet diễn ra ngầm phía sau và tự động cập nhật lại.
   - **Hiệu ứng sáng dòng khi hover chuột rõ nét**: Khi di chuột vào bất kỳ ô nào trên dòng, toàn bộ dòng (`tr.excel-row:hover`) sáng lên màu vàng gold rõ rệt (`rgba(229, 193, 88, 0.22)`) và cột `#` sáng đậm (`0.35`) giúp người dùng đối chiếu ngang cực kỳ trực quan và không bị mỏi mắt. Toàn bộ màu sắc tuân thủ 100% design token từ `theme.css`.
   - Hỗ trợ gõ trực tiếp trong ô với phím điều hướng `Enter` / `ArrowDown` / `ArrowUp` như Excel thật.
3. **Bộ bóc tách phân tầng nghiêm ngặt (5-Tier Parser)**:
   - **Tầng 1 (Gốc)**: Nhận diện phân số `X/Y` hoặc từ khóa `gốc`, `goc` $\rightarrow$ xét lần lượt: có `tester`/`test`/`testerbox`/`tester box` **và** `nobox`/`no box` → `Gốc Tester Nobox`; chỉ có tester → `Gốc Tester`; chỉ có nobox → `Gốc Full Nobox`; còn lại (có `full`/`fullbox` hoặc không có từ khóa) → `Gốc Full`. Đánh dấu `isGoc = true` để bỏ qua tra cứu giá vốn.
   - **Tầng 2 (Mini)**: Bắt từ khóa `mini` $\rightarrow$ Loại `Mini`, quét số đi kèm.
   - **Tầng 3 (Dung tích)**: Quét số hợp lệ chia hết cho 5 (5-500) hoặc số 88.
   - **Tầng 4 (Loại)**: Chỉ nhận diện đúng các từ khóa có tiền tố `"- "` (không phân biệt chữ hoa chữ thường; tuyệt đối không tự ý thêm các biến thể khác như re-fill, ko box, no hộp). Thứ tự xét: **`- Refill`** → Refill; **`- Tester`** / **`- Test`** / **`- Testerbox`** / **`- Tester box`** → Tester; **`- Nobox`** / **`- No box`** → Full Nobox; **`- Full`** / **`- Fullbox`** / **`- Full box`** → Full. Tester hoặc Full mà trong dòng có thêm chữ `nobox` / `no box` (vd `- Tester Nobox`, `- Full No box`) → **Tester Nobox** / **Full Nobox**. **Tuyệt đối không tìm chữ "chiết"**; nếu dung tích là 5, 10, 20ml tự động gán là `Chiết`. Không có từ khóa và dung tích $\ge 30$ml tự gán là `Full`.
   - **Cách gọi loại xuất ra**: `Full` (có hộp) · `Full Nobox` (không hộp) · `Tester` (có hộp) · `Tester Nobox` (không hộp), Gốc tương tự. Tên cột giá trên Sheet (`giavonfull`, `giavontest`) giữ nguyên.
   - **Tầng 5 (Làm sạch & So khớp)**: Làm sạch tên (chỉ bóc tách từ khóa loại khi có tiền tố `"- "` để bảo tồn nguyên vẹn các tên nước hoa có chữ Full/Test trong tên như *Montale Full Incense*), đưa qua `searchProducts()` tìm Tên chuẩn trong `allProducts`.
4. **Quy tắc tra cứu & Định dạng Output Vốn Cột 4 (Cost Price Lookup)**:
   - **Chiết (5, 10, 20ml)**: Lấy tương ứng từ `giavon5ml`, `giavon10ml`, `giavon20ml`.
   - **Tester** (có hộp): Quét dung tích khớp slot `1..10` trong `dungtich1..10`, lấy giá từ `giavontest1..10`.
   - **Full (có hộp) / Refill / Mini**: Quét dung tích khớp slot `1..10`, lấy giá từ `giavonfull1..10`.
   - **Full Nobox / Tester Nobox (không hộp)**: không có cột giá vốn trên Sheet → **để trống**.
   - **Trường hợp là Gốc (`isGoc === true`)**: **Bỏ qua (skip)**, luôn xuất chuỗi rỗng `""`.
   - **Trường hợp không tìm thấy hoặc giá không tồn tại**: Xuất chuỗi rỗng `""`, tuyệt đối không điền bừa.
   - **Định dạng rút gọn chia 1000 (tối đa 1 chữ số sau dấu phẩy)**: Giá vốn xuất ra dưới dạng rút gọn chia cho 1.000, số thập phân sau dấu phẩy làm tròn lấy đúng 1 chữ số:
     - Số nguyên: `570000 -> 570`, `2100000 -> 2.100`
     - Số thập phân lẻ (làm tròn 1 chữ số sau dấu phẩy): `196588 -> 196,6`, `472667 -> 472,7`, `64100 -> 64,1`
     - Số lớn có phân cách hàng nghìn và thập phân: `1515300 -> 1.515,3`
5. **Cơ chế Đối Chiếu Output Vốn & Dung Sai $\pm 1$ (Cột 3 vs Cột 4)**:
   - Chuẩn hóa số học dòng-tương-ứng (tự động nhận diện cả `570`, `570k`, `570.000`, `64,1`, `64.1`, `64100`, `1.515,3`, `1515300`).
   - **Quy tắc dung sai cho phép lệch $\pm 1$**: Input Vốn và Output Vốn cho phép chênh lệch tối đa $\pm 1$ đơn vị ($|Giá_{recheck} - Giá_{vốn}| \le 1.001$, ví dụ: `472,7` và `472,667` chênh lệch 0.033) thì hệ thống vẫn tính là khớp chuẩn xác và hiển thị **màu xanh lá** (hàng Output Vốn `.is-same`, ô Merge `cell-match`), loại bỏ cảnh báo đỏ không đáng có khi làm tròn số. Khi lệch $> 1$ mới tô đỏ cảnh báo (hàng Output Vốn `.is-alert`, ô Merge `cell-mismatch`).
   - Phần đếm trên Toolbar là phần đếm chung 4 mục (§8.1b); dòng lệch giá tính vào `Cần Sửa`.
6. **Cột Hợp Nhất Dữ Liệu Giá (Cột Merge Vốn)**:
   - Tự động hợp nhất dữ liệu của `Output Vốn` (hệ thống) và `Input Vốn`.
   - **Quy tắc ưu tiên**: Ưu tiên hiển thị giá trị `Output Vốn` (output) trước; nếu `Output Vốn` rỗng (do chưa tìm thấy hoặc là dòng Gốc) mà `Input Vốn` có nhập liệu thì lấy giá trị của `Input Vốn` (tự động chuẩn hóa về định dạng rút gọn K tương đương như `570`, `64,1`, `1.515,3`).
   - **Màu sắc khớp 100% với trạng thái của Output Vốn (output)**:
     - Khi lấy từ `Output Vốn` (output hệ thống): Màu sắc của cột Merge Vốn **khớp 100% với màu của ô Output Vốn** tương ứng:
       - Nếu khớp giá ($\pm 1$): Hiển thị **màu xanh lá (`cell-match`)**.
       - Nếu lệch giá ($> 1$): Hiển thị **màu đỏ (`cell-mismatch`)**.
       - Nếu chưa có giá recheck để đối chiếu: Hiển thị **màu vàng gold mặc định (`var(--gold-primary)`)**.
     - Khi lấy từ `Input Vốn` (bù giá do Output Vốn rỗng): Hiển thị **text màu trắng (`#ffffff`)** nổi bật (ở giao diện sáng tự động chuyển sang màu tương phản cao `var(--text-primary)`).
   - Nút vuông icon `copy.svg` (chỉ icon, rê chuột hiện chú thích) trên tiêu đề cột Merge Vốn (`#btnCopyMerge`) hỗ trợ sao chép toàn bộ cột chỉ với 1 click để dán trực tiếp vào Google Sheet / Excel.
7. **Lưu trữ tự động & Khôi phục trạng thái (State Persistence)**:
   - Dữ liệu Cột 2 (`costCheckerInputNames`) và Cột 3 (`costCheckerInputCosts`) được tự động lưu ngay khi người dùng gõ hoặc dán qua `StorageHelper` và `localStorage`.
   - Khi mở lại cửa sổ, dữ liệu được phục hồi 100% và tự động chạy lại thuật toán tra cứu tức thì.
   - Bấm `Xóa trắng` sẽ dọn dẹp sạch cả bảng tính lẫn dữ liệu đã lưu trong storage.

## 8.3. Công cụ ".Chuẩn hóa Tên file Nhập Hàng" (Name Normalizer) - chỉ tài khoản Minh
Chuyển từ tool Matcher cũ ở `products/Temp` (đã xóa). File: `mini-tools/name-normalizer.html` / `.css` / `.js`, bộ tách + khớp tên `mini-tools/name-normalizer-parser.js`. Dùng chung khung `mini-tools/common/` (§8.1b).
1. **Nguồn dữ liệu (tự nạp, sửa được, tự lưu)**:
   - **Danh mục chuẩn**: cột `name` + `dungtich1` của tab Nước Hoa (`cachedProducts`). Hiện trong ngăn trái, bật/tắt bằng nút `Danh mục chuẩn (N)` trên toolbar (trạng thái ẩn/hiện được ghi nhớ).
   - **Dòng cần chuẩn hóa**: cột `Sản phẩm` (`ten`) + `Dung tích` (`dung_tich`) của tab Nhập (`cachedImportData`, chỉ khi Admin đăng nhập). **Xếp đúng theo số dòng trên Sheet Nhập** (dựa vào `_row`; dòng trên Sheet bị trống thì để trống), cột `#` hiển thị đúng số dòng Sheet.
   - Mọi ô đều sửa được, dán nhiều dòng vào 1 ô thì ghi xuống cột đó, Enter/↓/↑ như Excel. Lưu qua `StorageHelper` (`nameNormalizerMaster`, `nameNormalizerRows`, `nameNormalizerMinWords`, `nameNormalizerShowMaster`). Mở lại cửa sổ dùng dữ liệu đã lưu.
   - Toolbar phải: `Từ trùng ≥` · Lọc · `Danh mục chuẩn (N)` · 3 nút icon 32×32 `Ảnh lớn` → `Nạp lại` → `Xóa trắng` (§8.1b).
   - `Nạp lại` (`refresh.svg`): nạp lại từ 2 tab, **ghi đè phần đã sửa** nên phải bấm 2 lần trong 3 giây (lần 1 nút đỏ + toast "Bấm lần nữa để ghi đè"). `Xóa trắng` (`delete.svg`): xóa cả 2 bảng, cũng bấm 2 lần (toast "Bấm lần nữa để xóa").
2. **Bóc tách Loại & Dung tích (5 tầng: Gốc → Mini → Dung tích → Loại → Làm sạch tên)**, tách riêng cột Sản phẩm và cột Dung tích rồi gộp; Loại có từ khóa rõ ràng luôn thắng Loại suy theo dung tích. Khi cột Dung tích đã có số thì không bóc số khỏi tên sản phẩm (giữ "Santal 33", "212 VIP").
   - Thứ tự: **Set** → **Gốc** → **Mini** → loại thường → suy theo dung tích.
   - Loại thường: lấy **nhóm** có từ khóa xuất hiện sớm nhất: Refill (`refill`/`re-fill`); Tester (`tester box`/`testerbox`/`tester`/`test`); Full (`full box`/`fullbox`/`fullseal`/`nguyên seal`/`seal`/`full`); Chiết (`chiết`/`chiet`/`decant`, không có số thì mặc định 10ml). Sau đó xét chữ **nobox** (`nobox`/`no box`/`không hộp`/`ko box`/`k box`, đứng trước hay sau đều được): Tester + nobox → **Tester Nobox**, Tester → **Tester**; Full + nobox → **Full Nobox**, Full → **Full**; chỉ có nobox (không có nhóm nào) → **Full Nobox**.
   - Gốc (phân số `X/Y` hoặc chữ `gốc`): Tester + nobox → **Gốc Tester Nobox**; Tester → **Gốc Tester**; nobox → **Gốc Full Nobox**; còn lại (có Full hoặc không có từ khóa) → **Gốc Full**.
   - Không có từ khóa: 5 / 10 / 20ml → **Chiết**; ≥ 30ml → **Full**.
   - **Set (xét trước mọi tầng)**: cột Sản phẩm hoặc cột Dung tích có chữ `Set` là **một từ riêng** (không phân biệt hoa/thường: `Set`, `Gift Set`, `(SET)`) hoặc `Giftset` → Loại & Dung tích chỉ ghi đúng **`Set`**, không kèm ml (kể cả `Set 3x10ml`), thắng mọi loại khác (`Mini Set`, `Gốc Set` → `Set`). Không lấy dung tích danh mục, không báo đỏ thiếu ml. Chữ `set` nằm trong từ khác (`Settle`, `Caset`, `Sunset`) không tính. Khi khớp tên, `Giftset` được tách thành 2 từ `gift set` (cả 2 bên).
3. **Khớp Tên chuẩn**: đếm số từ trùng với từng tên trong danh mục (**không phân biệt dấu và hoa/thường**: bỏ dấu cả 2 bên bằng `removeAccents` trước khi so, `Wulong Cha` khớp `Wūlóng Chá`; cột Tên chuẩn vẫn trả đúng tên có dấu của danh mục), hòa thì lấy Jaccard cao hơn. Dưới ngưỡng `Từ trùng ≥` (mặc định 2) là **chưa khớp**. Ngưỡng **cố định, không tự hạ** khi ô Sản phẩm có ít từ hơn ngưỡng (ô 1 từ như `Ventana`, `s` với ngưỡng 2 là chưa khớp). Khi chưa khớp: cột Tên chuẩn **trả y nguyên tên ở cột Sản phẩm** (copy dán lên Sheet không làm mất tên).
   - **Tự điền dung tích**: khớp được tên mà dòng chưa có số ml → lấy `dungtich1` của tên chuẩn, **chỉ cho loại Full / Full Nobox / Tester / Tester Nobox / Refill hoặc chưa ghi loại**. Chiết không có số thì mặc định `10ml` (có số thì giữ đúng số đã nhập). **Mini và Gốc không lấy** (số ml danh mục là của chai full) → để trống, báo đỏ. Chưa ghi loại thì suy theo quy tắc trên.
4. **Bảng kết quả** (7 cột): `#` · `Ngày` · `Hình` · **`Input Sản phẩm / Output Sản phẩm`** · **`Input Dung Tích / Output Dung Tích`** (rộng cố định 180px để "Output Dung Tích" + nút Copy nằm chung 1 hàng) · `Giá` · `Khớp` (số từ trùng / ✕, rộng cố định 60px).
   - **Tiêu đề 2 dòng** (`.th-stack`) khớp với ô 2 hàng: dòng trên `Input ...` (màu chữ phụ), dòng dưới `Output ...` kèm nút Copy vuông (icon `copy.svg`) nằm ngay trên dòng Output, ngăn nét đứt.
   - **Ô 2 hàng** (`.td-stack` > `.nn-stack`): **hàng trên** là ô nhập dữ liệu tab Nhập (textarea, sửa được, Enter/↑/↓ và dán nhiều dòng như cũ); **hàng dưới** (`.nn-result`) là kết quả chuẩn hóa, chỉ xem, ngăn cách bằng vạch nét đứt. Màu: hàng trên `var(--text-secondary)`, hàng dưới `var(--gold-primary)`; hàng dưới **trùng 100% từng ký tự** với hàng trên (bỏ khoảng trắng thừa, phân biệt dấu và hoa/thường - nghĩa là đã chuẩn sẵn, không cần sửa) thì `var(--c-green)` (`.is-same`); báo đỏ `var(--c-red)` (`.is-alert`) luôn thắng xanh. Dòng trống không hiện hàng dưới. Nút 📋 trên tiêu đề copy **hàng dưới**. `Ngày`, `Giá` chỉ để xem: đọc từ tab Nhập (`ngay`, `gia`) theo số dòng Sheet mỗi lần mở cửa sổ, không lưu vào dữ liệu của tool, không sửa được. Copy giữ đúng thứ tự dòng (dòng trống giữ nguyên) để **dán vào dòng 2** của cột tương ứng trên Sheet Nhập.
   - **Báo đỏ**: Tên chuẩn chưa khớp → hàng dưới chữ đỏ; Loại & Dung tích thiếu số ml → hàng dưới chữ đỏ (`.nn-result.is-alert`). Có 1 trong 2 → viền đỏ cả dòng (`.row-alert`).
   - **Lọc**: Tất Cả / Đã Đúng / Cần Xem Xét / Cần Sửa (bộ lọc chung §8.1b).
   - **Hình + ảnh lớn**: ảnh lấy theo Tên chuẩn đã khớp từ tab Nước Hoa; nút icon `Ảnh lớn` (mặc định Bật) giống Nhập Chi phí Vốn (dùng chung `ToolShell.initImagePreview`).

## 8.4. Công cụ ".Kiểm tra Tên & Dung Tích" (Volume Checker) - chỉ tài khoản Minh
Đối chiếu danh sách tên sản phẩm dán vào với tên chuẩn + `dungtich1..10` của tab Nước Hoa, để đồng bộ tên chuẩn (thấy tên chưa có, dung tích gốc thiếu, dung tích bên nhập không có). File: `mini-tools/volume-checker.html` / `.css` / `.js`, bộ bóc tách + xếp cột `mini-tools/volume-checker-parser.js`. Dùng chung khung `mini-tools/common/` (§8.1b). Tên cũ ".Kiểm Tra Dung Tích (Data Sets - Nhập)"; tên file và khóa lưu tab Nhập giữ như cũ.
0. **2 tab** (thanh `.vc-tabs` dưới header, cùng kiểu tab của .Đồng bộ DSKH; nhớ tab đang mở `volumeCheckerActiveTab`): **Data Sets & Nhập** (mục 1-5 dưới) và **Data Sets & Sapo Web** (mục 6). Mỗi tab 1 bảng (`#tableNhap` / `#tableSapo`, chỉ hiện bảng của tab đang mở), lưu riêng: dữ liệu dán (`volumeCheckerInput` / `volumeCheckerSapoInput`), cột hiển thị (`volumeCheckerColumns` / `volumeCheckerSapoColumns`, nạp sẵn cả 2), bộ lọc (`volumeCheckerFilters` = `{ nhap, sapo }`, mặc định Nhập = Tất Cả, Sapo Web = **Cần Sửa**). Dán / Ctrl + V / Xóa trắng chỉ tác động tab đang mở; thanh đếm dòng, ghi chú và huy hiệu theo tab đang mở.
1. **Dữ liệu gốc**: tự lấy `name` + `dungtich1..10` + `img` của tab Nước Hoa (`ToolShell.loadProducts`; `dungtich6..10` cần cột trên tab Master Data + `google-data-sets.js` mới, thiếu cột thì để trống). Ô dung tích trống / `-` bỏ qua; `100ml` lấy số `100`.
2. **Dữ liệu nhập**: người dùng tự dán (nút **Dán** đọc clipboard, hoặc **Ctrl + V** ở bất kỳ đâu trong cửa sổ trừ ô nhập liệu), **thay toàn bộ** dữ liệu cũ; lưu lại (`volumeCheckerInput`) để mở lại vẫn còn. Nút **Xóa trắng** bấm 2 lần. **Không có nút Copy**, bảng chỉ xem.
3. **Bóc tách mỗi dòng** `Thương hiệu - Tên - Dung tích` (vd `LONGTIEN - Kẹo Bông Gòn EDP - Full 50ml` → Tên `LONGTIEN - Kẹo Bông Gòn EDP`, Dung tích `50`):
   - Tách ở dấu ` - ` **thứ 2** (tên chuẩn tab Nước Hoa luôn có đúng 1 dấu ` - `: `Thương hiệu - Tên`). Dòng chỉ có 1 dấu ` - ` thì **cả dòng là tên**, kể cả khi có số ml (`Armaf - Sữa tắm Club de Nuit Maleka Shower Gel 100ml` giữ nguyên). Đoạn sau dấu thứ 2 chỉ là dung tích khi có `ml`, hoặc chỉ gồm chữ loại + số (Full, Fullbox, Nobox, Tester, Testerbox, Refill, Mini, Seal, Set...); không phải thì cả dòng là tên. Tên có số (`Montale - Paris 2020`) giữ nguyên. Chữ loại bị bỏ, chỉ lấy số; số lẻ giữ nguyên (`7,5ml` → `7.5`). **Mỗi dòng chỉ lấy 1 dung tích** (ưu tiên số có `ml`, không có thì số đầu tiên).
   - **Phần trong ngoặc** `(...)` / `[...]` ở phần dung tích hoặc cuối dòng là mô tả / tên phụ (vd `Armaf - Club de Nuit Intense Man Limited Edition Parfum - Full 105ml (Mẫu 2024)` → Tên `Armaf - Club de Nuit Intense Man Limited Edition Parfum`, Dung tích `105`): **bỏ**, không lấy số và không đưa vào tên. Ngoặc nằm giữa tên (trước phần dung tích, vd `Dior - Sauvage (Elixir) - Full 60ml`) giữ nguyên trong tên.
   - Dòng có **Set / Gift Set / Giftset** ở bất kỳ đâu (đúng 1 từ riêng, không tính `Settle`, `Sunset`): **không lấy dung tích**, chỉ giữ tên thuần (bỏ phần dung tích / chữ `Set` ở đoạn cuối, vd `Dior - Sauvage EDT - Set 3x10ml` → `Dior - Sauvage EDT`).
   - Dán từ Excel nhiều cột (`Tên <Tab> 75 <Tab> 125`): ô đầu là Tên, các ô sau là dung tích.
   - **Bỏ qua** (không đưa vào bảng, đếm ở thanh công cụ "Bỏ qua N dòng Chiết, M dòng Gốc"): dòng **Chiết** (chữ `Chiết` / `decant`, hoặc chỉ ghi `5` / `10` / `20ml` không có chữ loại - dạng Nhập Chi phí Vốn xuất Chiết) và dòng **Gốc** (chữ `Gốc` hoặc phân số `35/50`). Dòng **phân loại** (chứa `___`) và dòng trống bỏ qua luôn, không đếm.
4. **Gộp + so tên**: các dòng cùng Tên gộp thành 1 dòng (giữ thứ tự xuất hiện đầu tiên, dung tích trùng tính 1 lần). So với tên chuẩn phải **trùng 100%** (phân biệt dấu và hoa/thường; chỉ bỏ qua khoảng trắng thừa và cách gõ dấu dựng sẵn / tổ hợp). Bảng chỉ hiện các tên có trong dữ liệu dán vào.
   - Không trùng 100% nhưng trùng khi bỏ dấu + hoa/thường + khoảng trắng → **gần giống**: hàng trên hiện tên chuẩn đề xuất (giữ màu chữ phụ như mọi dòng, kèm `dungtich1..10` của nó), **chỉ tên nhập ở hàng dưới chữ vàng**.
   - Không có tên nào → **dòng riêng**: hàng trên trống, hàng dưới chữ đỏ.
5. **Bảng** (chỉ xem): `#` · `Hình` · **`Tên Chuẩn (Data Sets)` / `Tên Nhập (Nhập -> Bảng làm giá)`** (tiêu đề 2 dòng) · `DT1`..`DT10` (`SLOT_COUNT` = 10 trong parser; 95px, số căn phải; `#tableNhap` rộng tối thiểu 1320px để cột Tên còn ~280px, cửa sổ hẹp hơn thì cuộn ngang). **Refill**: ô dung tích nhập có chữ `Refill` / `Re-fill` được đánh dấu; sau khi gộp các dòng cùng tên, số nào **chỉ có ở dòng Refill** (không có Full / Tester / loại khác cùng số) thì hàng dưới ghi thêm `(Refill)` (vd Full 90 + Refill 100 → `90` · `100 (Refill)`; Full 100 + Refill 100 → chỉ `100`). Số dư hết cột cũng ghi `+100ml (Refill)`. Xếp cột và màu xanh/đỏ vẫn chỉ theo số ml (tab Nước Hoa không ghi Refill ở `dungtich1..10`). Mỗi ô 2 hàng: **trên là gốc** (chữ phụ), **dưới là nhập** (`.cell-result`). Ô dung tích luôn đủ 2 hàng.
   - **Xếp cột**: dung tích nhập có trong gốc → đặt **đúng cột có cùng số**; không có trong gốc → lần lượt vào **các cột gốc còn trống** (gốc `75 30 50 125` nhập thêm `100` → cột 5; gốc `75 30` nhập `75 30 50 125` → `50` cột 3, `125` cột 4); hết cột trống → ghi thêm dưới tên `+200ml` chữ đỏ.
   - **Màu hàng dưới**: xanh (`.is-same`) = tên trùng 100% / dung tích có trong gốc; đỏ (`.is-alert`) = tên chưa có / dung tích gốc chưa có / dư cột; vàng = tên gần giống. Gốc có mà nhập không có → ô dưới để trống, không tính lỗi. Có đỏ → viền đỏ cả dòng (`.row-alert`).
   - **Lọc + đếm**: Tất Cả / Đã Đúng / Cần Xem Xét / Cần Sửa (bộ lọc chung §8.1b). **Hình + ảnh lớn** lấy theo tên chuẩn như §8.3.
6. **Tab Data Sets & Sapo Web** (`VolumeCheckerParser.buildSapoRows`): kiểm tra tên sản phẩm trên Sapo Web đã chuẩn theo tab Nước Hoa chưa.
   - **Đầu vào**: dán cột Tên sản phẩm của Sapo Web, mỗi dòng 1 tên (nhiều cột thì lấy ô đầu). Bỏ dòng trống và dòng tiêu đề `Tên sản phẩm`. Không tách dung tích, cả ô là tên. **Tên có chữ `Gốc` / `goc`** (1 từ riêng, không phân biệt hoa thường; `Góc`, `Gocce` không tính) **bỏ qua**, chỉ đếm: thanh công cụ ghi thêm `· bỏ qua N dòng Gốc`.
   - **Tên unique**: Sapo Web lặp tên theo biến thể nên gộp tên trùng (so như so tên: bỏ khoảng trắng thừa + cách gõ dấu) → mỗi tên 1 dòng theo thứ tự xuất hiện đầu tiên; cột **SL** = số lần lặp. Thanh công cụ ghi `N dòng dán → M tên unique`.
   - **So tên**: chỉ với cột `name` tab Nước Hoa (không dùng `tenrutgon`), 3 mức như mục 4 (`matchName`): trùng 100% xanh, gần giống vàng (hàng trên gợi ý tên chuẩn), không có đỏ + viền đỏ dòng.
   - **Bảng**: `#` · `Hình` · `Tên Chuẩn (Data Sets)` / `Tên Sapo Web` (ô 2 hàng) · `SL` (56px, căn phải, chữ phụ - không phải `.cell-result` nên không ảnh hưởng lọc/đếm).
   - Chưa làm: liệt kê tên tab Nước Hoa chưa có trên Sapo Web (chiều ngược lại).

## 8.5. Công cụ ".Đồng bộ DSKH" (Customer List Sync) - chỉ tài khoản Minh
Đối chiếu danh sách khách hàng Sapo của các chi nhánh với danh sách tổng, thay sheet "Gửi khách Zalo". File: `mini-tools/dskh-sync.html` / `.css` / `.js`, cột chuẩn + quy luật chi nhánh + bộ đọc dữ liệu dán + danh sách tab Đồng bộ `mini-tools/dskh-sync-parser.js` (`DskhParser`, cần `common/formatters.js`). Popup xác nhận dùng `confirmAction` của `common/modal-controller.js` (style `.tool-modal` trong `mini-tools/common/tool-base.css`). Dùng chung khung `mini-tools/common/` (§8.1b).
1. **Tab** (thứ tự trên thanh tab): **🛑DSKH** (danh sách tổng, luôn có, không xóa được) · các **tab chi nhánh** `DSKH-<Tên>` theo thứ tự tạo · nút **`+`** · **Đồng bộ** (luôn có, đứng riêng bên phải, mục 5). Tab đang chọn được nhớ (`dskhSyncActiveTab`). Tab có dữ liệu hiện số khách hàng cạnh tên tab.
   - **Quy luật chi nhánh** (`DskhParser.branchFromName`, 1 chỗ duy nhất) - mọi thứ suy ra từ `<Tên>` sau `DSKH-`:
     | | Quy luật | Quân | Hà | Tâm |
     |---|---|---|---|---|
     | `key` (khóa lưu dữ liệu) | bỏ dấu (`removeAccents`, `đ`→`d`), viết thường, chỉ giữ chữ + số | `quan` | `ha` | `tam` |
     | `prefix` (mã ở 🛑DSKH) | chữ cái đầu viết hoa + `-` | `Q-` | `H-` | `T-` |
     | `crossPrefix` (mã khi khách nằm ở chi nhánh khác, thay `CUZN` / `CUSFV`) | `key` viết hoa + `-` (tên nhiều chữ bỏ khoảng trắng: `Bình Dương` → `BINHDUONG-`) | `QUAN-` | `HA-` | `TAM-` |
   - **Thêm chi nhánh**: bấm **`+`** → ô nhập ngay trên thanh tab, chữ `DSKH-` cố định phía trước, gõ tên; bên cạnh xem trước `prefix · crossPrefix` (hoặc lý do lỗi chữ đỏ). **Enter** tạo + chuyển sang tab mới; **Esc** / bấm ra ngoài hủy. Không cho tạo khi (`validateBranchName`): tên không có chữ / số, trùng `key` với tab đã có (hoặc `master`), **trùng `prefix`** với chi nhánh đã có (vd có Hà rồi thì không thêm được Hải) - toast báo lý do.
   - **Xóa chi nhánh**: nút icon `close.svg` trên toolbar của tab chi nhánh (tab 🛑DSKH / Đồng bộ không có) → **popup xác nhận** ("Xóa tab DSKH-… và N khách hàng đã dán? Không hoàn tác được.", nút đỏ **Xóa tab**; Hủy / ✕ / nền mờ / Esc = không xóa). Xóa luôn dữ liệu đã dán của tab, chuyển về tab 🛑DSKH. Tạo lại cùng tên thì tab trống.
   - Danh sách tên chi nhánh lưu `dskhSyncBranches` (mảng tên, theo thứ tự tạo); chưa có thì mặc định `Quân`, `Hà` (`DEFAULT_BRANCH_NAMES`).
2. **42 cột chuẩn** (`DskhParser.COLUMNS`, thứ tự Sapo): `Mã khách hàng` … `Hạng thẻ hiện tại`. Không có `Ngày hết hạn thẻ`, `Giá trị còn lại để lên hạng`.
3. **Dán**: nút **Dán** (đọc clipboard) hoặc **Ctrl + V** ở bất kỳ đâu trong cửa sổ, dán vào **tab đang chọn**, **thay toàn bộ** dữ liệu cũ của tab đó. Đang ở tab Đồng bộ thì báo chọn tab DSKH trước.
   - Copy từ Google Sheet / Excel (Tab giữa các cột, ô nhiều dòng trong ngoặc kép). **Bắt buộc có dòng tiêu đề** chứa `Mã khách hàng`; dòng phía trên tiêu đề bỏ qua. Không thấy tiêu đề → toast báo, **giữ nguyên** dữ liệu cũ.
   - Cột nhận **theo tên tiêu đề** (bỏ khoảng trắng thừa, không phân biệt hoa thường, gom cách gõ dấu), không theo vị trí, xếp lại đúng 42 cột chuẩn. Cột thừa bỏ qua; cột thiếu để trống, thanh công cụ ghi "Thiếu N cột" chữ đỏ (rê chuột xem tên cột). Dòng trống hoàn toàn bỏ qua. Giá trị giữ nguyên dạng chữ (SĐT giữ số 0 đầu), chỉ cắt khoảng trắng 2 đầu.
   - Dữ liệu dán lưu trên máy, mỗi tab 1 khóa `dskhSyncInput_<key>` (StorageHelper; 🛑DSKH là `master`), mở lại cửa sổ vẫn còn. Nút **Xóa trắng** (bấm 2 lần) chỉ xóa dữ liệu tab đang chọn, giữ tab.
4. **Bảng tab nhập** (chỉ xem): `#` + 42 cột, cuộn ngang. Ô 1 dòng, dài thì `...`, rê chuột xem đủ.
   - **Cố định cột** (giống Xem > Cố định của Google Sheet; nút **`Cố định`** đầu toolbar, có ở mọi tab): cột `#` và hàng tiêu đề **luôn** đứng yên; menu chọn số cột đầu đứng yên khi cuộn ngang: `Không có cột nào` · `1 cột (Mã khách hàng)` · `2 cột (đến Nguồn)` … (mục đang chọn ✓ vàng). Nút ghi `Cố định N cột` (0 cột: `Cố định`). Cột cố định cuối có **vạch xám đậm bên phải** (`.dskh-freeze-edge`; 0 cột thì vạch ở cột `#`). Vùng cố định (gồm cột `#`) không quá **60% bề ngang bảng** (`FREEZE_MAX_RATIO`): menu liệt kê tới số cột lớn nhất còn vừa + 1 mục mờ không chọn được; lựa chọn đã lưu lớn hơn (cửa sổ hẹp lại, ít cột hơn sau khi xóa chi nhánh) thì tự lùi khi vẽ. Bấm ra ngoài / Esc đóng menu. Đổi số cột thì vẽ lại, giữ vị trí cuộn. Lưu riêng: các tab nhập chung `dskhSyncFreezeInput`, tab Đồng bộ `dskhSyncFreezeSync`; mặc định **1 cột** (Mã khách hàng). Ô cố định phải có nền đặc (ô mờ dùng màu chữ mờ, **không** dùng `opacity` cho cả ô, nếu không chữ cột cuộn phía sau sẽ lộ ra). Cột `Mã khách hàng` chữ đậm (`.dskh-code`).
   - **Độ rộng cột** (dùng chung tab nhập + tab Đồng bộ): số cố định cho từng cột trong `COL_WIDTHS` (`dskh-sync.js`) = max(tiêu đề xuống 2 dòng, nội dung điển hình định dạng Sapo) + 12px đệm + 1px viền + dư 2px, làm tròn lên 5 (vd `Giới tính` 40, `Điện thoại` 90, `Tên khách hàng *` 160, `Địa chỉ` 220). Cột nội dung dài (tên, email, địa chỉ, ghi chú) có giới hạn, phần dư `...`. Cột mã chi nhánh `DSKH-<Tên>` ở tab Đồng bộ 95 (`BRANCH_COL_WIDTH`); cột lạ 100. Cột `#` 44px (`NUM_COL_WIDTH`, vị trí cột cố định tính từ đây). Đổi tên cột / thêm cột thì đo lại theo cách trên.
   - **Nút "Cột"** (§8.1b): khóa lưu riêng - các tab nhập chung `dskhSyncColumnsInput`, tab Đồng bộ `dskhSyncColumnsSync` (nạp sẵn cả 2, đổi tab là áp ngay); `Mã khách hàng` bắt buộc. **Mặc định** (`DEFAULT_VISIBLE` trong `dskh-sync.js`, dùng cho cả 2 bộ): Mã khách hàng · Nguồn · mọi cột mã theo tab (🛑DSKH, DSKH-Quân, DSKH-Hà, chi nhánh thêm sau tự có) · Tên khách hàng * · Điện thoại · Địa chỉ · Ngày tạo · Nợ hiện tại · Điểm hiện tại · SL đơn hàng · Tổng chi tiêu · Tổng SL sản phẩm đã mua · Tổng SL sản phẩm hoàn trả · Ngày mua cuối cùng · Hạng thẻ hiện tại; tab nhập không có Nguồn / cột mã theo tab. Đã chỉnh cột rồi thì giữ lựa chọn đã lưu, bấm **Mặc định** để về bộ này. Chỉ vẽ cột đang hiện (`viewColIdx`): vị trí hiển thị `pos` dùng cho cố định cột (menu Cố định đếm theo cột đang hiện), vị trí trong dòng `ci` dùng để tra ô (`data-c`; ô ⁉️ thêm `data-p`). Ẩn cột không ảnh hưởng tính toán, bộ lọc, Trùng SĐT, Nhập vào 🛑DSKH.
   - **Tiêu đề khít**: đệm `4px 6px`, giãn dòng 1.25, chữ xuống **tối đa 2 dòng** ở khoảng trắng (`.dskh-th-text`), dài hơn thì `...`; ô dữ liệu đệm `4px 6px`. Bảng vài nghìn dòng **vẽ từng đợt 200 dòng**, cuộn gần cuối mới vẽ tiếp (không vẽ hết một lần).
5. **Tab Đồng bộ** (chỉ xem, tự tính lại mỗi lần mở tab từ dữ liệu các tab nhập; không có nút Dán / Xóa trắng / Xóa tab). Bảng: `#` · `Mã khách hàng` · `Nguồn` · `🛑DSKH` · `DSKH-<chi nhánh>` (mỗi chi nhánh 1 cột, theo thứ tự tab) · 41 cột còn lại của 42 cột chuẩn. Thanh công cụ: `N KH` (rê chuột: số theo từng chi nhánh; đang lọc thì `Đang hiện X / N KH`; `#tabSummary` **rộng cố định 175px** để bộ lọc bên cạnh không nhảy chỗ khi tick) + bộ lọc + nút **Nhập vào 🛑DSKH**.
   - **Danh sách dòng + thứ tự** (`DskhParser.buildSyncList`, thay công thức cột Mã khách hàng + Nguồn của sheet `DSKH-Đồng bộ`): lấy khách hàng ở **mọi tab chi nhánh** (theo thứ tự tab rồi thứ tự dòng; thêm chi nhánh là tự có); bỏ dòng không có mã hoặc mã **không chứa `CUZN` / `CUSFV`** (phân biệt hoa thường, nên mã chéo kiểu `QUAN-…` bị loại); xếp theo **Ngày tạo mới nhất lên đầu**, chỉ tính ngày (`dateValue`: `dd/MM/yyyy[ HH:mm]` bỏ giờ, giống DATEVALUE); trùng ngày giữ thứ tự cũ (tab chi nhánh tạo trước đứng trước); ngày sai định dạng / không có thật (`31/02`) tính là 0 nên xuống cuối.
   - `Mã khách hàng` = **mã gốc của chi nhánh** (vd `CUZN03098`); `Nguồn` = tên tab chi nhánh (`DSKH-Quân`).
   - **Cột mã ở từng tab** (thay công thức cột 🛑DSKH / DSKH-Quân / DSKH-Hà của sheet): `🛑DSKH` = `prefix` của chi nhánh nguồn + mã (`Q-CUZN03098`); cột của **chính chi nhánh nguồn** = giữ nguyên mã; cột **chi nhánh khác** = thay `CUZN` / `CUSFV` bằng `crossPrefix` **của chi nhánh nguồn** (khách Quân `CUZN03098` ở cột DSKH-Hà → `QUAN-03098`). Mỗi ô tìm mã đó trong **chính tab của cột** (như MATCH: không phân biệt hoa thường, trùng mã lấy dòng đầu). Tìm thấy → chữ vàng gạch chân, **bấm để chuyển sang tab đó, cuộn tới dòng và nháy sáng dòng**; không thấy → chữ mờ, không bấm được. Vị trí dòng tìm được (`refs[key].row`) để dành cho bước gộp 41 cột.
   - Khác sheet (sheet lỗi, chỉ ảnh hưởng link): cột 🛑DSKH của sheet không bao giờ ra link (dùng biến `Ma_Ghep` chưa khai báo); cột chi nhánh của sheet tìm trong tab **Nguồn** thay vì tab của cột nên ô khác chi nhánh không bao giờ ra link. Chữ hiển thị giống sheet.
   - **Số dòng ở từng tab** (thay cột phụ H:J của sheet - MATCH mã ở cột 🛑DSKH / chi nhánh trong cột A của tab đó): chính là `refs[key].row` ở trên (0 = dòng dữ liệu đầu tiên của tab, -1 = không thấy), không hiện thành cột. Các bước gộp lấy thẳng `tables[key].rows[row]`.
   - **Gộp 35 cột kiểu chữ** (`Tên khách hàng *` … `Nợ hiện tại`, `Ngày mua cuối cùng`; `DskhParser.mergeText`, thay nhánh "không phải Hạng thẻ" của công thức cột L:AZ): lấy giá trị cùng cột ở 🛑DSKH và từng chi nhánh theo số dòng trên (không thấy dòng = rỗng). So sánh như phép `=` / `<>` của sheet: **không phân biệt hoa thường**. Thứ tự ưu tiên chi nhánh = thứ tự tab (sheet: Quân trước Hà).
     | 🛑DSKH | Chi nhánh | Kết quả |
     |---|---|---|
     | có | ít nhất 1 chi nhánh có, **không** chi nhánh nào khác 🛑 | giữ 🛑 (ô thường) |
     | có | có chi nhánh khác 🛑 | chi nhánh **đầu tiên** khác 🛑 (**⁉️**) |
     | trống | từ 2 chi nhánh có, giá trị khác nhau | chi nhánh đầu tiên có giá trị (**⁉️**) |
     | trống | chỉ 1 giá trị (1 chi nhánh có, hoặc các chi nhánh giống nhau) | giá trị đó (**💎**) - sheet gắn ⁉️ khi các chi nhánh giống nhau, tool coi là 💎 vì chỉ có 1 giá trị |
     | có / trống | mọi chi nhánh trống | **rỗng** (giữ đúng sheet: mất giá trị 🛑) |
   - **Hiển thị ô gộp** (màn hình luôn như chế độ `Check`, không hiện ký tự ⁉️ / 💎): ô 💎 **chữ xanh dương** (`--c-blue`). Ô ⁉️ **chữ vàng, nhiều dòng**: mỗi giá trị khác nhau (không phân biệt hoa thường) 1 dòng `✓ nguồn giá trị`, thứ tự 🛑 rồi chi nhánh; nguồn là `🛑` / chữ tiền tố chi nhánh (`Q`, `H`), giá trị trùng gộp nguồn (`🛑 Q 0901`). **✓ (xanh lá, chữ đậm) ở giá trị được lấy**.
   - **✓ mặc định của ô ⁉️** (`datePick` trong `buildCells`; **khác sheet** - sheet luôn lấy Quân trước Hà, không xét ngày): giá trị của **nguồn có `Ngày mua cuối cùng` mới nhất** trong dòng (so cả giờ phút - `dateTimeValue`; kể cả 🛑DSKH, nên 🛑 mới nhất thì giữ giá trị 🛑; nguồn thiếu / sai ngày coi như cũ nhất). Riêng cột **`Ngày tạo`**: lấy **ngày cũ nhất** trong các giá trị. Trùng ngày: giữ lựa chọn sheet nếu nằm trong nhóm trùng, không thì giá trị đầu. Không nguồn nào có ngày đọc được → theo sheet (chi nhánh đứng trước thắng). Ô 💎 / ô thường không đổi. Vì luật này, ô ⁉️ có thể lệch với tab DSKH-Đồng bộ của sheet - đối chiếu cần tính đến.
   - **Chọn tay ô ⁉️**: bấm 1 dòng → ✓ chuyển sang dòng đó, ô có **viền vàng đứt nét** (`.is-manual`). Bấm lại dòng công thức chọn = bỏ chọn tay. Lưu `dskhSyncChoices` (`"<mã 🛑DSKH>|<tên cột>"` → giá trị; dùng mã 🛑DSKH vì mã `CUZN…` của 2 chi nhánh có thể trùng mà là 2 khách khác nhau), mở lại vẫn còn. Khi vẽ tab Đồng bộ, lựa chọn có giá trị **không còn trong ô** (dán dữ liệu mới) thì **tự bỏ**, quay về lựa chọn công thức. Copy / Nhập lấy giá trị đang ✓, không kèm nguồn / icon. Chọn tay ở cột Điện thoại thì vẽ lại cả bảng (Trùng SĐT có thể đổi), giữ vị trí cuộn.
   - **Bộ lọc** (ô tick trên toolbar, chỉ tab Đồng bộ, kèm số dòng mỗi loại; lưu `dskhSyncFilters`): **⁉️ Thay đổi** (dòng có ô chữ khác nhau, kể cả ô đã chọn tay) · **💎 Mới** (dòng có ô khách mới) · **➕ Tăng** (Điểm cờ `plus`) · **⚠️ Điều chỉnh** (Điểm cờ `raised`) · **☎ Trùng SĐT**. Tick nhiều ô = hiện dòng thỏa **ít nhất 1**; không tick = tất cả. **Chữ nhãn tô giống ô trên bảng** (`.dskh-filter-text.is-<key>`): Thay đổi vàng, Mới xanh dương, Tăng xanh lá, Điều chỉnh cam, Trùng SĐT viền đỏ như ô Điện thoại trùng; số dòng chữ phụ. Thêm bộ lọc mới thì thêm màu tương ứng. Cột `#` giữ số thứ tự gốc. Không dòng nào khớp → "Không có dòng nào khớp bộ lọc".
   - **Trùng SĐT**: chỉ xét cột `Điện thoại` (giá trị đang lấy), chuẩn hoá `normalizePhone` (chỉ giữ chữ số, đầu `84` 11 số → `0`; trống không tính). Dòng trùng: ô Điện thoại **viền đỏ** (`.dskh-dup`), rê chuột "Trùng SĐT với: <mã>". Khi tick Trùng SĐT, các dòng trùng nhau **xếp liền nhau** (theo dòng xuất hiện đầu của nhóm).
   - **Nhập vào 🛑DSKH** (nút chỉ ở tab Đồng bộ, viền vàng): ghi **toàn bộ** tab Đồng bộ (không theo bộ lọc) thành dữ liệu tab 🛑DSKH, **xóa sạch** dữ liệu 🛑DSKH cũ, thứ tự theo tab Đồng bộ. `Mã khách hàng` = mã cột 🛑DSKH (`Q-CUZN…`), 41 cột = giá trị đang lấy (ô ⁉️ dòng ✓, số dạng có dấu chấm như dữ liệu dán). Ghi ra dạng dán được (`DskhParser.toTsv`, ô có Tab / xuống dòng / `"` bọc ngoặc kép) rồi đọc lại bằng `parseTable`. **Popup xác nhận**: "Xóa sạch 🛑DSKH hiện tại (N khách) rồi ghi M khách từ tab Đồng bộ? [K khách chỉ có ở 🛑DSKH sẽ bị xóa.] Có thể khôi phục bản trước.", nút **Nhập**.
   - **Hoàn tác / Khôi phục**: trước khi nhập lưu 1 bản 🛑DSKH cũ (`dskhSyncMasterBackup`). Sau khi nhập hiện **thanh Hoàn tác 10 giây** (giữa đáy cửa sổ, nút Hoàn tác - không hỏi lại). Tab 🛑DSKH có nút **Khôi phục bản trước** (chỉ hiện khi còn bản lưu) → popup "Đưa 🛑DSKH về bản trước lần nhập (N khách)? Dữ liệu 🛑DSKH hiện tại (M khách) sẽ bị thay.", nút Khôi phục. Khôi phục xong thì xóa bản lưu; nhập lần sau ghi đè bản lưu.
   - **`Hạng thẻ hiện tại`** (`rankFromPoints`, nhánh "Hạng thẻ" của công thức): từ ô **Điểm hiện tại đã gộp**, bỏ mọi ký tự không phải số (icon, `.`, `,`, `-`), không có số = 0: ≥800 Thơm Đỉnh Cao · ≥500 Thơm Sang Chảnh · ≥200 Thơm Quyến Rũ · ≥100 Thơm Thanh Lịch · ≥1 Người Yêu Hương · còn lại Chập chững.
   - **Gộp 5 cột số** (`Điểm hiện tại`, `SL đơn hàng`, `Tổng chi tiêu`, `Tổng SL sản phẩm đã mua`, `Tổng SL sản phẩm hoàn trả`; `DskhParser.mergeNumber`, thay công thức cột AT:AX). Đọc số đang hiển thị (`parseNumber`): bỏ khoảng trắng + dấu `.` nghìn, `,` là thập phân (`35.500.000` → 35500000); ô trống = không có; chữ không đọc được = 0 (như `N()`). 🛑DSKH là mốc, mỗi chi nhánh tăng thêm từ mốc:
     | 🛑DSKH | Chi nhánh có giá trị | Kết quả |
     |---|---|---|
     | có | từ 2 chi nhánh | `S = 🛑 + Σ(chi nhánh − 🛑)` (2 chi nhánh: `Quân + Hà − 🛑`); `S > 🛑` ? S : 🛑 (không thấp hơn mốc) |
     | có | 1 chi nhánh | số lớn nhất (🛑, chi nhánh, 0) |
     | trống | từ 1 chi nhánh | tổng các chi nhánh |
     | có / trống | không có | **0** (giữ đúng sheet: mất giá trị 🛑) |
   - **Điểm hiện tại - điểm sàn theo chi tiêu** (`pointsFloor`): tính sau Tổng chi tiêu; `Q = INT(Tổng chi tiêu đã gộp / 100000 * 0,9)` (đúng thứ tự phép tính sheet). `Q > điểm gộp` → lấy Q, cờ **⚠️ `raised`**; không thì lấy điểm gộp, khác điểm ở 🛑 (trống = 0) → cờ **➕ `plus`**. 4 cột số còn lại không có cờ. Hạng thẻ tính sau, từ Điểm này.
   - **Hiển thị ô số** (`.dskh-num`): căn phải, số có dấu chấm nghìn (`toLocaleString("vi-VN")`). Điểm ⚠️ **chữ cam đậm** (`--c-orange`), rê chuột: "Nâng theo Tổng chi tiêu X → Q điểm (gộp được Y)"; Điểm ➕ **chữ xanh lá đậm** (`--c-green`). Mọi ô số rê chuột thấy giá trị từng nguồn: `🛑 100 · Q 130 · H 120 → 150` (`—` = trống). Copy (làm sau) lấy số thô.
   - Khác sheet ở chỗ hiếm: sheet dùng `VALUE("")` khi 🛑 và 1 chi nhánh đều ≤ 0 (chưa rõ sheet ra 0 hay lỗi), tool ra 0.
   - Kết quả `buildSyncList` được giữ lại (`syncCache`), chỉ tính lại khi dán / xóa trắng / thêm / xóa chi nhánh (~0,1 giây cho 3.500 khách).

## 8.6. Công cụ "Cập nhật thông tin Sản phẩm" (Product Update) - mọi tài khoản
Sửa 4 cột trong bảng sản phẩm đăng web (33 cột kiểu Haravan) theo tab Nước Hoa, rồi Copy ra dán lại file Excel. File: `mini-tools/product-update.html` / `.css` / `.js`, cột chuẩn + đọc + đối chiếu `mini-tools/product-update-parser.js` (`ProductUpdateParser`). Dùng chung khung `mini-tools/common/` (§8.1b). Tên không bắt đầu bằng dấu `.` nên cả 3 tài khoản quản trị đều thấy.
1. **Dữ liệu gốc**: 3 cột **`tag`**, **`SKU`**, **`ALT`** của tab Master Data (`google-data-sets.js`, trường `tag` / `sku` / `alt`), đọc qua `ToolShell.loadProducts` (cache của panel - thêm cột / deploy lại xong phải bấm **Làm mới dữ liệu** ở bảng tiện ích). Chưa sản phẩm nào có 3 trường này → badge header chấm cam "Nước Hoa chưa có tag / SKU / ALT", rê chuột xem cách làm.
2. **Dữ liệu nhập**: nút **Dán** / **Ctrl + V**, thay toàn bộ, lưu `productUpdateInput` (đóng mở lại cửa sổ vẫn còn; lưu không được thì toast cảnh báo). Mở cửa sổ là vẽ ngay dữ liệu đã lưu, không chờ tải tab Nước Hoa; tải xong mới đối chiếu và vẽ lại. Bảng 33 cột (`COLUMNS`: `Đường dẫn / Alias` … `Id tùy chọn`), **bắt buộc dòng tiêu đề** có `Tên sản phẩm` (dòng phía trên bỏ qua; không thấy → toast, giữ dữ liệu cũ); cột nhận theo tên (`ToolShell.parseHeaderTable`), thiếu cột thì thanh tổng ghi "Thiếu N cột" đỏ. **Không cắt khoảng trắng** giá trị để Copy ra giống hệt gốc.
3. **Đối chiếu từng dòng** (`buildRows`): dòng có `Tên sản phẩm` **trùng 100%** `name` hoặc `tenrutgon` của tab Nước Hoa (phân biệt dấu, hoa thường; chỉ bỏ khoảng trắng thừa và cách gõ dấu; trùng tên lấy sản phẩm đầu, `name` ưu tiên hơn `tenrutgon`) → sửa 4 ô của **chính dòng đó**: `Tags` = `tag`, `Mã (SKU)` = `SKU`, **`Mã vạch(Barcode)` = `SKU`** (dùng chung mã), `Chú thích ảnh` = `ALT`. Dòng không có Tên sản phẩm (dòng phiên bản / ảnh phụ) **giữ nguyên** (bản đầu, chưa xét dòng phụ). Tên không có trong Nước Hoa → giữ nguyên, tên chữ đỏ + viền đỏ cả dòng. Ô bên Nước Hoa trống hoặc `-` → **giữ giá trị cũ**, chữ vàng (rê chuột: "Tab Nước Hoa chưa có …").
   - **Hậu tố SKU / Mã vạch** (`skuSuffix`): SKU mới = `SKU` Nước Hoa + `-` + mã loại + số ml, đọc từ `Giá trị thuộc tính 1` của chính dòng (không phân biệt hoa thường / dấu, `100 ml` = `100ml`):
     | Thuộc tính 1 | Mã loại | Ví dụ (`AMN-ADGPPO`) |
     |---|---|---|
     | Full / Fullbox / Fullseal | `F` | `Full 100ml` → `AMN-ADGPPO-F100` |
     | Full + Nobox (`nobox`, `no box`, `không hộp`, `ko box`, `k box`; `Nobox` đứng một mình = Full Nobox) | `FN` | `-FN100` |
     | Tester / Test / Testerbox | `T` | `-T100` |
     | Tester + Nobox | `TN` | `-TN100` |
     | Gốc + loại | `G` + mã loại | `Gốc Full 100ml` → `-GF100`, `Gốc Tester Nobox` → `-GTN100`, `Gốc 100ml` → `-G100` |
     | Mini | `M` | `Mini 7,5ml` → `-M7.5` (số lẻ giữ dấu chấm) |
     | Refill | `R` | `-R100` |
     | chỉ có số ml (`5ml`, `10ml`, `20ml`) hoặc Chiết | (không) | `-5`, `-10` |
     | Set / Gift Set / Giftset (đúng 1 từ, không tính Sunset) | - | **giữ SKU cũ** (rê chuột "Set: giữ SKU cũ") |
     | Không đọc được: ô trống, `Default Title`, phân số `35/50ml`, loại lạ, chữ thừa cạnh số ml | - | **giữ SKU cũ, chữ đỏ** (rê chuột "Không đọc được thuộc tính: …"), thanh tổng đếm "N dòng không đọc được thuộc tính" |
   - **Tags** (`tagsCovered`): tách dấu phẩy, không phân biệt hoa thường; **mọi tag mới đều đã có trong Tags cũ → giữ Tags cũ** (ô 1 hàng, rê chuột "Tags cũ đã có đủ: …"); có tag mới chưa có → ghi Tags mới (ô đổi 2 hàng).
   - **Tự sửa `Giá trị thuộc tính 1`** (`fixOption`, mọi dòng kể cả tên không khớp; chỉ thuộc tính 1): sau cụm dung tích đầu tiên, nếu chỉ còn đúng dạng **`số + khoảng trắng + số ml`** thì xoá (`Full 100ml 20 5ml` → `Full 100ml`, `20ml 4 5ml` → `20ml`); đuôi khác dạng (`(Mẫu 2024)`, `20`) giữ nguyên. Ô hiện 2 hàng như ô đổi (rê chuột "Tự bỏ đuôi…"), tính vào Có Thay Đổi / "dòng đổi", Copy ra giá trị đã sửa, **hậu tố SKU đọc từ giá trị đã sửa**.
4. **Bảng** (chỉ xem): `#` + cột chọn bằng nút **Cột** (§8.1b, khóa lưu `productUpdateColumns`): `Hình` + đủ 33 cột của file; mặc định `Hình` · `Tên sản phẩm` (bắt buộc) · `Giá trị thuộc tính 1` · `Tags` · `Mã (SKU)` · `Mã vạch` · `Chú thích ảnh`, các cột khác xếp sau theo thứ tự file. Tên cột trên bảng bỏ phần tiếng Anh dính liền trong ngoặc (`Mã vạch(Barcode)` → `Mã vạch`; `Mã (SKU)` giữ), tiêu đề dài xuống dòng. **Tên sản phẩm, Tags và Chú thích ảnh không đặt width - chia đều phần còn lại** (mỗi cột tối thiểu 200px); cột khác width cố định (`COL_WIDTHS`, mặc định 110px), bảng có `min-width` nên nhiều cột thì cuộn ngang. Cột thêm (Nội dung, Giá…) 1 dòng, dài thì `...`. Copy luôn ra đủ 33 cột, không phụ thuộc cột đang hiện.
   - **Bộ lọc** (ô chọn đầu toolbar bên phải, mỗi mục kèm số dòng; 1 dòng có thể thuộc nhiều nhóm; dán lại vẫn giữ mục đang chọn): **Tất Cả** · **Có Thay Đổi** (có ô đổi chữ xanh) · **Đã Đúng** (tên khớp, không ô nào đổi / vàng / đỏ) · **Cần Xem Xét** (có ô vàng - Nước Hoa chưa có) · **Cần Sửa** (tên không có trong Nước Hoa hoặc không đọc được thuộc tính). Không dòng nào khớp → "Không có dòng nào khớp bộ lọc". Copy luôn ra **toàn bộ** dòng, không theo bộ lọc. **Ô đổi**: 1 ô 2 hàng - trên **giá trị mới chữ xanh lá đậm**, dưới giá trị cũ chữ mờ (nét đứt ngăn cách); cũ trống thì hàng dưới **để trống** (vẫn giữ cao 2 hàng). Ô không đổi: 1 hàng chữ thường. Thanh tổng: `N dòng · X dòng đổi (xanh) · Y tên không có trong Nước Hoa (đỏ)`.
5. **Copy**: mở popup Copy (§8.1b - tất cả hoặc từ dòng đến dòng theo cột `#`), copy **đủ 33 cột kèm dòng tiêu đề** (tiêu đề luôn có, kể cả khi chọn khoảng dòng) theo thứ tự `COLUMNS`, giá trị gốc + 4 cột đã cập nhật (`ToolShell.toTsv`, ô có Tab / xuống dòng / `"` bọc ngoặc kép), dán thẳng vào Excel. Nút **Xóa trắng** bấm 2 lần.

## 8.7. Trang bookmark "Fragrantica Get Data" (`mini-tools/fragrantica-get-data.html`)
Trang hướng dẫn + nút bookmarklet "Get data" (kéo lên thanh bookmark Chrome), **không phải thẻ Mini Tools**. Chạy trên trang nước hoa Fragrantica: tự cuộn cho Longevity/Sillage tải, bấm Show votes, copy 1 dòng **35 cột** (tab) để dán vào Google Sheets (28 cột cũ + 4 cột ID note + 3 cột ID nước hoa ở cuối), hiện khung bảng góc phải trên (thêm bảng ID Top / Middle / Base / Main và bảng ID Similar / Also like / Collection).
- **ID nước hoa** (`perfumeIds`, bookmarklet và `scrapePerfumePage` cùng code; 3 giá trị cuối = cột `perfume_similar_id` ← mục "This perfume reminds me of", `perfume_also_like_id` ← "People who like this also like", `perfume_collection_id` ← "Collections" - các bản cùng dòng): mỗi mục = khung của tiêu đề (thẻ cha gần nhất có link `/perfume/…-<ID>.html`, leo tối đa 5 cấp); khung chứa luôn tiêu đề mục khác / mốc review hoặc > 80 link = leo quá → bỏ. Bỏ ID chính chai đang xem, bỏ trùng, giữ thứ tự trang, nối ", ", không có ghi "-". **Không bắt buộc** (chai ít vote có thể không có mục "reminds me of"). Đợt này chỉ lấy về, chưa dùng. Thử thật 26/11/2026: Aventus 20 / 20 / 6 ID; Burberry Weekend (ID 1000) 20 / 20 / "-". "Collections" và "People who like this also like" có sẵn trong HTML; **"This perfume reminds me of" chỉ tải khi cuộn tới** (xem Cuộn trang).
- **ID note** (`noteIds`, bookmarklet và `scrapePerfumePage` cùng code; 4 giá trị cuối = cột `top_notes_id`, `middle_notes_id`, `base_notes_id`, `main_note_id`): mỗi note trên trang là link `/notes/<Tên>-<ID>.html` (ID trùng ID bên .Tìm ID Notes, vd Bergamot 75). **Main** = mọi link trong khung của tiêu đề "Main notes according to your votes" (thẻ cha gần nhất có link, sau khi đã bấm Show votes) - **lấy hết, không giới hạn 6 như cột tên** MainNote_EN; khung tìm được mà chứa luôn tiêu đề tầng hương thì bỏ (Main "-"). Link ngoài khung Main: đi theo thứ tự trang, tiêu đề Top / Middle / Base notes chọn khu ("Fragrance notes" khi không chia tầng → cột Top); gặp "Vote for ingredients" / "Sponsored:" / "Designer ..." thì hết khu. Bỏ ID trùng, giữ thứ tự trang, nối bằng ", ", không có ghi "-". **Phải tách Main theo khung, không theo thứ tự**: trang chỉ có "Fragrance notes" đặt khu Main ngay sau tiêu đề đó, trước danh sách note thật. Thử thật 26/11/2026: Aventus Top `75, 132, 146, 77, 91` · Middle `170, 34, 14` · Base `31, 4, 39, 41, 563` · Main 13 ID xếp theo vote `170, 31, 75, 4, 132, 39, 146, 34, 14, 77, 41, 563, 91`; Santal 33 (chỉ Fragrance notes) Top 8 ID, Main 8 ID. 4 cột ID không bắt buộc (thiếu không làm đọc lại / Cần sửa).
- **Cuộn trang** (bookmarklet `seek` + `scrapePerfumePage` của .Tìm ID Fragrantica, cùng logic): khu Longevity / Sillage chỉ tải khi nằm trên màn hình đủ lâu. Cuộn từ đầu trang xuống từng bước **80% màn hình** (ít nhất 400px), **dừng 0,3 giây** mỗi bước, **tối đa tới ~16.000px** (`SCROLL_MAX`; khu đó thường ở ~4.000-6.500px); thấy chữ "LONGEVITY" thì **cuộn tiếp** (cùng bước / cùng nhịp, `seekReviews` / `seekRv`) cho tới khi **1 trong các mốc review đã hiện trên màn hình**: "Add Your Review", "All Reviews By Date", "Most Helpful Reviews", "Newest Reviews" (nhiều mốc để lỡ cuộn lố vẫn dừng; chữ "Add Your Review" **có sẵn trong trang ngay từ đầu** nên phải xét vị trí `getBoundingClientRect().top < innerHeight`, chỉ xét có trong trang là dừng ngay). Mục đích: mục "This perfume reminds me of" (ngay trên mốc review) chỉ tải khi cuộn tới; tới mốc mà chưa thấy mục đó thì chờ thêm tối đa 1,5 giây. **Get Data của tool thu nhỏ tab còn 25%** (`DATA_ZOOM`, `setTabZoom`: `chrome.tabs.setZoomSettings(tab, { scope: "per-tab" })` + `chrome.tabs.setZoom(tab, 0.25)`, không cần xin quyền): một màn hình chứa gấp ~4 lần chiều ngang và chiều dọc nên các khu chỉ tải khi hiện trên màn hình tải ngay, chỉ cần 1-2 bước cuộn. **per-tab** = chỉ tab của tool, không đụng tab Fragrantica khác (mặc định Chrome nhớ zoom theo trang web, mọi tab fragrantica.com sẽ nhỏ theo). Zoom per-tab tự về mặc định mỗi lần chuyển trang → đặt lại sau `waitPageReady` mỗi trang; xong lượt có Get Data (xong / dừng / lỗi) trả về mặc định (`setZoom(tab, 0)`); Get ID giữ 100%. Chrome không cho dưới 25% (không ghép thêm CSS zoom: lợi ít, dễ lệch số đo vị trí / thanh vote, bố cục rộng quá dễ đổi). Đặt zoom lỗi thì bỏ qua, phần cuộn vẫn chạy như cũ. **Bookmarklet không đổi** (không có quyền đổi zoom Chrome; người dùng tự Ctrl + − tới 25% trước khi bấm nếu muốn). Thử thật 26/11/2026 (giả lập cửa sổ tool ~700px, so đủ 35 cột): Aventus 100% 15 bước 5,0 giây ↔ 25% 3 bước 1,4 giây, **giống hệt**; Burberry Weekend 14 bước 4,7 giây ↔ 3 bước 1,35 giây, giống hệt; Santal 33 ở 100% **không tải được Longevity / Sillage** (24 bước, 19 giây, Top Notes đọc lệch thứ tự) ↔ 25% 3 bước 1,5 giây, đủ và đúng thứ tự trên trang. Không cuộn xuống sâu hơn mốc review (trước đây lướt 0,04 giây/bước, trang chưa kịp tải nên cuộn tới cuối trang, rồi cuộn lại 2 lượt nữa → xuống tận comment, làm trang tải thêm nhiều request). Hết giới hạn vẫn không thấy thì **vẫn đọc thử** phần đang có (đủ thì dùng luôn). Thử thật (25/11/2026, Chrome thật): dừng 0,1 giây/bước thì Dior Sauvage **không tải** khu Longevity (cuộn tới đáy ~9.400px vẫn không có), dừng 0,3 giây thì tải ở ~5.600px; Creed Aventus tải ở ~4.400px, đọc đủ trong 1,2 giây. **Get Data của tool đọc khi trang vừa có nội dung** (waitPageReady: DOM xong + có h1 + đúng ID, không chờ ảnh / quảng cáo / review tải xong; đo thật Aventus: có nội dung ~1,2 giây, tải xong hẳn ~3,2 giây với ~195 file). Trước khi chuyển trang đánh dấu trang cũ window.__fiLeaving để mở lại đúng trang đó không đọc nhầm trang cũ. Cuộn sớm mà hết giới hạn chưa thấy khu Longevity: đợi trang tải xong (tối đa 5 giây), về đầu trang, **cuộn lại 1 lần**. Thử thật cuộn sớm trên Sauvage: tải kịp ở ~4.500px, cả trang ~3,8 giây.
- **Số vote chính xác** (Rating + When to wear): chữ trên trang ghi gọn từ 1.000 trở lên ("13.5k" = 13.450-13.549), số chính xác nằm ở **độ dài thanh vote** (`style.width` %, 6 chữ số). **Rating**: thanh = % trên tổng vote → số = % × tổng; tổng lấy thẻ `[itemprop="ratingCount"]` (không có thì dòng "out of 5 with N votes" trong `textContent` - dòng này bị ẩn khỏi `innerText` ở một số bề ngang cửa sổ). **When to wear**: thanh = % so với thanh dài nhất (100%), không có tổng → thử từng tổng trong khoảng chữ "k" của thanh 100% (tối đa 101 giá trị), chỉ nhận khi **đúng 1 tổng** khớp mọi thanh. Mỗi số tính ra phải khớp chữ trên trang (dưới 1.000 đúng y, có "k" lệch ≤ 50), không khớp / không chắc / không tìm đúng 5 (6) thanh → giữ số đọc từ chữ. Thanh tìm bằng: chữ "love" (winter) → đi lên tới phần tử chứa cả chữ "hate" (night) → các `div` có `width` %. Kiểm chứng: Aventus Rating 17.124 + 7.323 + 2.273 + 1.894 + 654 = 29.268 đúng tổng; Sauvage When to wear chỉ ra 1 tổng duy nhất. **Longevity / Sillage không làm được**: thanh chỉ ghi % số nguyên (1% ≈ 200 vote với chai ~20.000 vote), thô hơn chữ "k" (±50); thử ghép cả 2 trên số thật của Sauvage cũng không hẹp thêm được → giữ số đọc từ chữ (dưới 1.000 vẫn chính xác).
- **Chờ số vote**: chữ "LONGEVITY" hiện trước, các số vote tải sau. Đọc xong mà còn thiếu nguyên 1 nhóm (Rating / When to wear / Longevity / Sillage toàn "-") **hoặc Main Accords / Top Notes / Main Notes trống** (cột 1 / 24 / 27, "-" hoặc ""; 3 cột này **luôn phải có**) thì đưa chữ "Longevity" của khu Performance ra giữa màn hình (tìm text node đúng chữ đó, `perfAnchor` / `anc`; không thấy thì **đứng yên**, không cuộn tiếp), **chờ 2 giây rồi đọc lại, tối đa 5 lần** (bookmarklet hiện "Số vote / accord / note chưa tải đủ, chờ 2 giây rồi lấy lại (1/5)..."; chai thật sự không có Main Notes sẽ luôn tốn đủ 10 giây). Vẫn thiếu thì giữ "-": bookmarklet ghi chú trong khung (thấy khu Longevity → "Thiếu số vote / accord / note ở ô ghi - (Fragrantica không có?)"; không thấy → "chưa thấy khu Longevity / Sillage"). Get Data trong .Tìm ID Fragrantica: **chỉ mở lại trang khi không thấy khu Longevity / Sillage** (`loaded` = false), tối đa 2 lần mở (`DATA_ATTEMPTS`); thấy khu đó mà vẫn thiếu số = trang không có vote → giữ "-", dòng **Cần xem xét** (ô vote nhóm đó / ô Main Accords, Top, Main Notes vàng; ghi chú "thiếu số vote" / "thiếu accord / note" / "thiếu số vote + accord / note"), không tính lỗi. Thiếu accord / note không làm mở lại trang (`NOTE_REQUIRED` = `main_accords`, `top_notes_en`, `main_note_en` trong `missingVoteKeys`). Không thấy khu đó sau 2 lần → **Cần sửa** (ô đỏ), tính lỗi (3 dòng lỗi liền thì dừng cả lượt). Lấy lại mà kém hơn data cũ (đếm ô vote + Top / Main Notes có giá trị) thì giữ data cũ. Data lưu trước khi có `loaded` mà thiếu nhóm vote → vẫn Cần sửa.
- **Danh sách note / accord** (`list` trong bookmarklet, chép y vào `scrapePerfumePage` của .Tìm ID Fragrantica §8.8): bỏ số vote, chữ nút Show / Hide votes / labels, note trùng. Fragrantica **nhớ** lựa chọn "Show votes" (bookmarklet / tool bấm nút này để lấy Main Notes), nên các trang sau mở ra đã bật votes: trang không có Perfume Pyramid (chỉ có "Fragrance Notes") khi đó có khối "MAIN NOTES ACCORDING TO YOUR VOTES" + danh sách note kèm vote đứng trước danh sách thật → trước đây Top Notes dính cả tiêu đề này và note lặp 2 lần. Giờ: bỏ tiêu đề đó, chỉ lấy phần sau số vote cuối cùng (không có số thì chỉ bỏ tiêu đề), rồi bỏ trùng. Bookmarklet lưu trong `href` dạng `encodeURIComponent` (giữ `A-Z a-z 0-9 - _ . ! ~ * ' ( )`) rồi `'` → `&#x27;`; sửa code thì giải mã → sửa → mã hóa lại đúng kiểu đó (thử giải mã + mã hóa lại phải ra y bản cũ).
- **Kiểm tra trang trước khi lấy**: `location.hostname` phải khớp `/(^|\.)fragrantica\.[a-z]{2,4}(\.[a-z]{2})?$/i` (fragrantica.com, www.fragrantica.com, fragrantica.ru...). Không khớp → khung đỏ "Không đúng trang!..." 7 giây, **dừng luôn** (không cuộn trang, không copy).
- Code bookmarklet nằm trong `href` dạng URL-encode (dấu `'` viết `&#x27;`). Sửa thì giải mã, sửa JS, mã hóa lại đoạn thay đổi.

## 8.8. Công cụ ".Tìm ID Fragrantica" (Fragrantica ID Finder) - chỉ tài khoản Minh
Tìm ID Fragrantica cho các sản phẩm Data Sets chưa có ID (cột `Frangratica_ID` của tab Master Data). Công cụ chính thức (trước là tool tạm). File: `mini-tools/fragrantica-id.html` / `.css` / `.js`, bộ tách tên + chọn kết quả `mini-tools/fragrantica-id-matcher.js` (hàm thuần). Dùng khung `mini-tools/common/` (§8.1b); kết quả lưu khóa riêng `fragranticaIdRows`, `fragranticaIdColumns`, `fragranticaIdFilter`, `fragranticaIdSort`, `fragranticaIdShowLargeImage`, `fragranticaIdFreeze`.
- **Cố định cột** (nút **Cố định** cạnh nút Cột, giống tool Đồng bộ DSKH / Xem > Cố định của Google Sheet; `ToolShell.initFreeze` §8.1b): menu chọn số cột đầu đứng yên khi cuộn ngang ("Không có cột nào", "1 cột (đến #)", "5 cột (đến Tên / Tên trên Fragrantica)"...), tính theo **cột đang hiện** (ẩn Ghi chú / Chọn kết quả khác ở nút Cột thì cố định tới Tên hẹp hơn). Mặc định cố định cột `#`, nhớ lựa chọn. Vùng cố định không quá 60% khung bảng (mục quá rộng mờ đi; cửa sổ thu hẹp thì tự lùi). Cột cố định cuối có vạch ranh giới; tiêu đề nút ghi "Cố định N cột".
- **Sắp xếp** (ô chọn cạnh bộ lọc, nhớ lựa chọn): **Thứ tự sheet** (mặc định; dòng cuối = sản phẩm mới thêm cuối sheet) / **A-Z** (tên, `Intl.Collator("vi")`). Chỉ đổi thứ tự vẽ và thứ tự chạy Get ID / Get Data (`displayOrder`); `rows`, số `#` (vị trí dòng sheet) và Copy ID / Copy Data **luôn theo thứ tự sheet**. Lúc dùng cache tab Nước Hoa (lỗi mạng) thì "Thứ tự sheet" thực ra là A-Z.
- **Quyền**: `scripting` + `https://www.fragrantica.com/*` là quyền **có sẵn** trong manifest (người dùng không muốn bị hỏi quyền): tải lại extension là có, bấm Chạy không hỏi gì. Chưa có (chưa tải lại extension) → toast nhắc tải lại.
- **Dữ liệu** (không dán): mở tool / bấm **Tải lại** → tải thẳng `PRODUCTS_API_URL` (Apps Script `google-data-sets.js`, **thứ tự dòng sheet**, dòng trống tên đã bị bỏ); lỗi mạng thì dùng cache tab Nước Hoa (`ToolShell.loadProducts`, thứ tự A-Z). Tên = `name` (cột `brand_n_name`), Giới tính = `sex` (không có chữ cái, vd `?!?` → trống), Năm = `namramat` (không có thì `year_XXXX` trong `tag`), ID có sẵn = `fragrantica_id` (số). Sheet có ID → **"Có sẵn"**, nút Chạy không tìm; vẫn bấm **Tìm** riêng dòng đó được để đối chiếu (kết quả ở hàng dưới ô ID, ID sheet giữ hàng trên; Copy ID vẫn ưu tiên ID sheet). Tên có **Set / Gift Set / Giftset, Sữa tắm / Shower Gel, Xịt body / Body Mist** → bỏ qua (`skipReason`). **Kết quả đã tìm lưu theo tên**: Tải lại / mở lại giữ kết quả, năm / giới tính trên sheet đổi thì chọn lại từ kết quả đã có, không tìm lại (`repick`; dòng chọn tay giữ lựa chọn). Nút **Xóa** (bấm 2 lần) = xóa mọi kết quả đã tìm, dựng lại bảng từ Data Sets.
- **Get ID** (nút thay cho nút Chạy cũ, bấm ra menu 3 lựa chọn: **Get ID tất cả** = mọi dòng trừ dòng bỏ qua, kể cả dòng có ID sheet (kết quả hàng dưới ô ID để so); **Get sản phẩm chưa có ID** = không có ID sheet và chưa tìm ra (chưa tìm / Không thấy / Lỗi); **Get ID cần xem xét và cần sửa** = trạng thái vàng / đỏ): mở 1 cửa sổ Fragrantica riêng (không giành focus; dùng lại tab `/search/` đang mở nếu có), với mỗi dòng chờ tìm gõ câu tìm kiếm vào **ô tìm kiếm của trang** (kết quả do Algolia vẽ phía trình duyệt, tải HTML trang tìm kiếm không có kết quả) qua `chrome.scripting.executeScript(searchInPage)`. Chỉ đọc kết quả khi danh sách **đã đổi** sau khi gõ (đổi xong 800ms + URL `?query=` đã theo câu tìm); 5 giây không đổi gì = kết quả giống lần trước; tối đa 15 giây. Nghỉ ngẫu nhiên **1-2 giây** giữa các lần tìm (ID_DELAY; ô tìm kiếm chạy qua dịch vụ tìm kiếm riêng Algolia, không tải trang Fragrantica). Get Data nghỉ **1,5-3 giây** (DATA_DELAY; mỗi trang nước hoa ~195 file, từng bị 429 lúc nghỉ 2-4 giây). Lưu bảng vào máy sau mỗi 10 dòng (SAVE_EVERY) và lúc dừng / xong. Dừng ngay, không cố vượt: captcha / Cloudflare hiện ra (khung captcha thật sự hiện, không tính iframe reCAPTCHA ẩn 0px có sẵn trên trang), không thấy ô tìm kiếm, hết thời gian chờ 2 lần liền. Nút đang chạy thành Dừng, nút còn lại bị khóa (2 việc dùng chung 1 cửa sổ Fragrantica); tiến độ lưu sau mỗi dòng, mở lại chạy tiếp các dòng chưa tìm / lỗi.
- **Nút từng dòng** (cột Ghi chú): **Tìm / Tìm lại** (Get ID riêng dòng đó, cả dòng có ID sheet), **Lấy data / Lấy lại data** (Get Data riêng dòng, khi dòng có ID), **Xóa** (xóa hết kết quả Get ID + Get Data của dòng, về như lúc mới tải Data Sets, bấm 1 lần). Đang chạy thì bấm nút dòng khác = xếp cuối hàng chờ ("Đang chờ..."). Get ID lại mà lỗi / hết giờ → giữ kết quả cũ; lỗi chặn / captcha vẫn dừng cả lượt.
- **Get Data** (bấm ra menu: **Get Data tất cả** = mọi dòng có ID; **Get sản phẩm chưa có Data** = có ID mà chưa Get Data hoặc lần trước lỗi, **hoặc Data lấy trước khi có 4 cột ID note / 3 cột ID nước hoa (`NOTE_ID_KEYS`)**; **Get Data cần xem xét và cần sửa** = Data vàng / đỏ). ID dùng: **ưu tiên ID sheet**, không có mới dùng ID đang chọn từ Get ID (`dataIdOf`). Mở thẳng `https://www.fragrantica.com/perfume/x/x-<ID>.html` trong cửa sổ Fragrantica của tool rồi chạy `scrapePerfumePage` (chép logic bookmarklet §8.7: cuộn trang cho Longevity / Sillage tải, bấm "Show votes" lấy Main notes, đọc chữ trên trang). Lý do phải mở trang: HTML tải về đã có Main Accords / Notes / năm / Collections nhưng các số vote (Rating, When to wear, Longevity, Sillage) do trang tự tải thêm sau khi mở (ajax), không có trong HTML. Kiểm chứng thật (24/11/2026): Dior Sauvage 31861 đọc đủ 28 giá trị trong ~8 giây, kể cả khi trang chạy nền. Kết quả điền **hàng dưới** các cột Main Accords, Năm, Collections, 20 cột vote, Top / Middle / Base Notes, MainNote (năm Get Data thay năm Get ID). So với sheet: khớp hoặc sheet trống → xanh; khác → vàng (rê chuột xem giá trị sheet); "-" coi như trống, chữ không phân biệt hoa thường / khoảng trắng, số bỏ dấu phẩy. **Trạng thái Data** (ghi ở cột Ghi chú): Đã đúng = khớp sheet; Cần xem xét = lấy đủ nhưng có cột khác sheet (kèm số cột), hoặc đã thấy khu Longevity mà vẫn thiếu nguyên 1 nhóm số vote ("thiếu số vote (Fragrantica không có?)", ô nhóm đó vàng); Cần sửa = lỗi / trang không tải đủ (không thấy khu Longevity) mà thiếu nguyên 1 nhóm số vote (Rating, When to wear, Longevity hoặc Sillage; ô nhóm đó đỏ). Cách cuộn + chờ: §8.7. Lỗi trang (ID sai, không tải đủ) ghi vào dòng rồi chạy tiếp, 3 trang lỗi liền thì dừng; captcha / chặn thì dừng ngay. Lấy lại data mà lỗi → giữ data cũ. Ô đếm Đã Đúng / Cần Xem Xét / Cần Sửa tính cả trạng thái Get ID lẫn Get Data.
- **Câu tìm kiếm** (`parseName`): hãng viết tắt → tên đầy đủ (`BRAND_ALIASES`: CK → Calvin Klein, D&G → Dolce&Gabbana, JPG, MFK, YSL, BVL, CH, Narciso...) + tên bỏ nồng độ cuối (EDP / EDT / EDC luôn bỏ; Parfum / Extrait bỏ trừ khi tên còn < 3 ký tự, vd `Chloé - Le Parfum`; `EDP Intense` → tên + "Intense"). Không ra kết quả → tìm lại chỉ bằng tên; chưa khớp chắc → tìm thêm câu bỏ chữ phụ (Pour Homme / Femme, For Men / Women, Limited Edition, With Coffret, Perfume), gộp kết quả.
- **Chọn kết quả** (`pick`): phải đúng hãng. Level 3 = trùng tên + trùng nồng độ; 2 = trùng tên, Fragrantica không ghi nồng độ (bản gốc, vd Sauvage = EDT); 1 = trùng tên khác nồng độ / bản có năm; 0.5 = chỉ khác chữ phụ. Trùng tên tính cả: tiền tố hãng (`CK One`, `Dior Homme 2020`), "by hãng" (`K by Dolce & Gabbana`), đảo thứ tự từ, năm trong ngoặc (`Miss Dior Eau de Parfum (2017)`), bản dịch sau " - " (`Chợ Gạo - Rice Market`). Tên mình có năm thì kết quả phải cùng năm. **Xanh (tự chọn)** chỉ khi có đúng 1 kết quả level cao nhất ≥ 2 **và** không có bản nào cùng nồng độ chỉ khác chữ phụ (vd mình `D&G - The One EDP`: Fragrantica có cả "The One Eau de Parfum" lẫn "The One for Men Eau de Parfum" → vàng, chọn tay); còn lại vàng (chọn sẵn kết quả tốt nhất) hoặc đỏ (không có).
- **Năm + giới tính** (`pick(raw, hits, { sex, year })`): Fragrantica ghi giới tính cuối `title` mỗi kết quả (`... male 2015` / `female` / `unisex`) và năm ra mắt. Điểm: giới tính trùng +1, Nam ↔ Nữ -1 (Unisex với Nam / Nữ = 0, shop và Fragrantica hay xếp khác); năm trùng +1, lệch 1 năm 0, lệch ≥ 2 năm -1. Dùng để: xếp các bản cùng level; nhiều bản cùng tên mà đúng 1 bản điểm cao nhất > 0 → tự chọn (xanh, "chọn theo năm / giới tính"); bản chỉ khác chữ phụ khớp hơn (vd `The One EDP` Nam 2015 → "The One for Men Eau de Parfum" Nam 2015 thay vì "The One" Nữ 2006) → chọn bản đó, khớp đủ cả 2 mà bản kia lệch → xanh; tự chọn được nhưng lệch giới tính / năm với sheet → hạ vàng "lệch ... với sheet".
- **Bảng** (thứ tự cột): `#` · **Ghi chú** (rê chuột xem câu đã tìm; trạng thái Data; nút Tìm / Lấy data / Xóa) · **Chọn kết quả khác** (★ level 3, ☆ level 2; "Không chọn" = để trống) + ô gõ ID tay (số hoặc dán link, Enter) · Hình · **Tên** (trên Data Sets / dưới tên trên Fragrantica, link) · **Giới tính** (trên sheet / dưới Fragrantica) · **ID** (trên = **có sẵn trên sheet**, chữ xám, bấm mở trang; dưới = kết quả tìm: ID đang chọn (link; có ID sheet thì **dòng riêng bên dưới** ghi "✓ trùng sheet" / "≠ sheet", `.fi-meta-line`), không ra thì **"Không thấy"**, lỗi thì **"Lỗi"** - không bao giờ hiện lại ID sheet ở hàng dưới; dòng chưa tìm thì trống; nút Copy cột ở tiêu đề) · **Main Accords** · **Năm** (namramat; trên sheet / dưới Fragrantica) · **các cột dữ liệu Fragrantica còn lại** (`EXTRA_FIELDS`, Main Accords đứng trước Năm): Collections, Love, Like, Ok, Dislike, Hate, Winter, Spring, Summer, Fall, Day, Night, Very Weak, Weak, Moderate (Longevity), Long Lasting, Eternal, Intimate, Moderate (Sillage), Strong, Enormous, Top Notes - EN, Middle Notes - EN, Base Notes - EN, MainNote_EN, **`top_notes_id`, `middle_notes_id`, `base_notes_id`, `main_note_id`** (4 cột ID note; top / middle / base 90px, main 165px), **`perfume_similar_id`, `perfume_also_like_id`, `perfume_collection_id`** (3 cột ID nước hoa, 165px) - 7 cột ID ở **cuối bảng**, tên tiêu đề = tên biến = tên cột sheet, §8.7 - ô 2 hàng: **trên = dữ liệu có sẵn trên sheet** (Apps Script trả `main_accords`, `collections`, `love`..., `top_notes_en`, `middle_notes_en`, `base_notes_en`, `main_note_en`, 7 cột ID - tiêu đề sheet snake_case cùng tên; tối đa 3 dòng, rê chuột xem đủ), dưới = Fragrantica (chưa điền). **Bề ngang cột cố định** (px, `width` trong `COLUMNS`: 20 cột số 56px vừa 5 chữ số, tiêu đề dài bị cắt, rê chuột xem đủ; Collections 135px; Main Accords, Top / Middle / Base Notes, MainNote cùng 220px), bảng rộng = tổng các cột đang hiện (ẩn cột ở nút Cột thì bảng hẹp lại), cửa sổ hẹp thì cuộn ngang. Hàng dưới Năm / Giới tính: xanh = trùng, đỏ = lệch hẳn, chữ thường = không rõ (không tính vào bộ lọc). **Giới tính khác sheet là đỏ, kể cả Unisex với Nam / Nữ** (chỉ là màu hiển thị, tính từ `normGender`; điểm `gScore` dùng để tự chọn kết quả giữ nguyên Unisex với Nam / Nữ = 0); thiếu 1 bên thì chữ thường. Link mở trang nước hoa; ID không có link (có sẵn / gõ tay) dùng `https://www.fragrantica.com/perfume/x/x-<ID>.html` (chỉ cần đúng ID). Chọn / gõ tay → "Đã chọn tay" / "Nhập ID tay" (xanh).
- **Copy ID** (cột ID theo **thứ tự dòng sheet** dù bảng đang sắp A-Z = thứ tự dòng sheet đã bỏ dòng trống tên, nên dán vào sheet chỉ khớp khi không có dòng trống xen giữa; **ưu tiên ID có sẵn trên sheet**, sheet trống mới lấy ID tìm được đang chọn (xanh / vàng / chọn tay); chưa có để trống) và **Copy Data** (thay Copy Tên + ID: từ cột ID tới hết, đúng thứ tự cột sheet `fragrantica_id`, `main_accords`, `namramat`, `collections`, 20 cột vote, `top_notes_en`, `middle_notes_en`, `base_notes_en`, `main_note_en`, `top_notes_id`, `middle_notes_id`, `base_notes_id`, `main_note_id`, `perfume_similar_id`, `perfume_also_like_id`, `perfume_collection_id` = **35 cột**, giống bookmarklet (sheet phải có 7 cột ID ngay sau `main_note_en`, đúng thứ tự này, để dán khớp); **ưu tiên data Get về**; ô chưa Get hoặc Get về "-" (Fragrantica không có) thì giữ giá trị sheet để dán không xóa mất dữ liệu cũ, sheet cũng trống mới ghi "-"; cột ID = ID đã dùng để Get Data), popup chọn khoảng dòng (§8.1b). Bộ lọc + Cột + Ảnh lớn + Xóa trắng (2 lần) như các tool khác.
- Kiểm chứng (24/11/2026): chạy thật đủ quy trình trên 103 dòng sheet đã có ID, có năm + giới tính → xanh 84 (đúng cả 84, không tự chọn sai dòng nào; `D&G - The One EDP` chọn đúng bản nam theo năm + giới tính), vàng 14 (12 chọn sẵn đúng), đỏ 5 (4 đáp án có trong ô chọn). Không có năm + giới tính: xanh 78.
- Cả các lần tìm đều trống: nghỉ 5 giây, tìm lại câu chính 1 lần rồi mới chốt "không có kết quả" (lần tìm đầu ngay sau khi mở trang từng trả trống dù tên có thật).
- Danh sách trống sau khi đổi có thể chỉ là lúc trang đang tải: đợi thêm 2,5 giây 1 lần, vẫn trống mới coi là không có kết quả (tên không có thật mất ~4 giây, tên có kết quả ~1 giây).

## 8.9. Công cụ ".Tìm ID Notes" (Fragrantica Notes) - chỉ tài khoản Minh
Lấy ID / Tên / Group của mọi note trên Fragrantica rồi lấy thêm data từng note. Tool chạy **độc lập** (không tải Data Sets), lưu trong máy: `fragranticaNotesRows`, `fragranticaNotesMeta` (`probedTop`, `groups`), cột ẩn `fragranticaNotesColumns`, bộ lọc `fragranticaNotesFilter`. File: `mini-tools/fragrantica-notes.html` / `.js` / `.css` (dùng chung style `fi-*` của `fragrantica-id.css`). Cửa sổ Fragrantica riêng của tool giống §8.8 (`chrome.windows.create`, không giành focus).
- **Link**: trang note `https://www.fragrantica.com/notes/x-<ID>.html` (chỉ cần đúng ID); ảnh note `https://fimgs.net/mdimg/sastojci/m.<ID>.jpg` (chỉ hiện ở cột Hình / ảnh lớn, không copy).
- **Get ID** (menu): **Get ID (trang danh sách notes)** = mở `https://www.fragrantica.com/notes/` **1 lần**, đọc mọi link `.../Ten-<ID>.html`; Group = tiêu đề h1-h4 **toàn chữ in hoa** ngay phía trên (13 group: CITRUS SMELLS … UNCATEGORIZED); gặp tiêu đề thường ("Recently viewed by you") thì ngưng nhận note. Thử thật 25/11/2026: 1.962 note, ID lớn nhất 2040, 78 ID bị nhảy. Chạy lại: cập nhật Tên / Group, giữ Data.
- **Bảng luôn đủ ID 1 → ID lớn nhất, không nhảy số** (`rows[i].id === i + 1`). ID không có trong danh sách vẫn có dòng, các ô "-", Copy ra "-".
- **Dò ID thiếu** (menu Get ID, hoặc nút **Dò** từng dòng): mở thử trang các ID không có trong danh sách (chưa dò), rồi dò tiếp các ID **lớn hơn max(ID lớn nhất, `probedTop`)**, dừng khi **20 ID liền nhau** không có trang (`PROBE_MISS_STOP`). ID không có trang: Fragrantica **tự chuyển về `/notes/`** → `page: "no"` ("Không có trang note (ID trống)"). Có trang mà không có trong danh sách → `page: "yes"`, ô Tên **vàng** (Cần Xem Xét), lấy luôn Data của trang đó.
- **Get Data** (menu, chạy trên **các dòng đang hiện** để chạy từng đợt theo Group / ô tìm / bộ lọc): tất cả / chưa có Data (tính cả Data lấy trước khi có 2 cột ảnh, `needsData`) / bị lỗi; nút **Lấy data** từng dòng. **Tải thẳng HTML** (`fetchNotePage`): `fetch("/notes/x-<ID>.html")` chạy **trong tab Fragrantica của tool** (cùng trang web, cùng cookie như mở bằng tay), đọc bằng `DOMParser`, **không mở trang / không tải ảnh, quảng cáo**: 1 yêu cầu thay vì ~65, ~0,6-0,8 giây thay vì ~2,3 giây (đo thật 25/11/2026, kết quả giống hệt cách mở trang). Đọc: khối cùng cha với `h1` = `<p>` Latin (không có dạng "x:"), `<p>` "Other names: …", `<h3>` "Group: …"; `<p>` bắt đầu "Odor profile:"; **ID nước hoa phổ biến** = link `/perfume/…-<ID>.html` có tiêu đề h3 sau `<h2>` "Results" (mỗi chai 2 link → bỏ trùng), giữ hết (tối đa 200 = giới hạn của trang, thứ tự trên trang), nối bằng `", "`. **Ảnh**: tìm trong HTML các file `/mdimg/sastojci/<t|t2|t3…>.<ID>.jpg` **đúng ID note đó** (bỏ ảnh note khác, ảnh nhỏ `m.<ID>`, ảnh banner `splash.<ID>`, phần `?số`), xếp t, t2, t3…, bỏ trùng → cột **Số ảnh** (`img_count`, `0` khi không có) + cột **Ảnh** (`imgs`, dạng gọn `t, t2, t3`, `-` khi không có; link = `https://fimgs.net/mdimg/sastojci/<tên>.<ID>.jpg`). Thử thật 25/11/2026: Bergamot (75) và Lemon (77) 3 ảnh, Blush (1999) 1 ảnh. ID không có trang: `r.url` về `/notes/` → hủy tải ngay (không tải trang danh sách ~2MB). 429 / 403 / 503 / trang captcha → `blocked`. Mục không có → "-" (chữ thường, không tính vào bộ lọc).
- **Nhịp + lỗi**: nghỉ **1,5-3 giây** giữa các trang (`DELAY_MIN` / `DELAY_MAX`; mỗi trang ~0,7 giây → ~2,8 giây / dòng); lưu bảng vào máy sau mỗi 10 trang (`SAVE_EVERY`) và lúc dừng / xong; captcha / chặn / không chạy được trên tab → **dừng ngay**; lỗi 3 trang liền → dừng; lỗi khác ghi "Lỗi" đỏ ở ô Latin (giữ Data cũ nếu có). Cả 1.962 note mất khoảng 1 tiếng 30 phút → nên chạy từng đợt. Không giảm nghỉ dưới 1,5 giây (dễ bị 429).
- **Bảng** (thứ tự cột): ID (bấm mở trang note) · Ghi chú (trạng thái dò / Data, nút Lấy data / Dò) · Group · Tên · Số ảnh · Ảnh · Hình · Latin · Other names · Odor profile · Nước hoa phổ biến (ID). Thứ tự cột = thứ tự Copy. Lọc: ô tìm (số = đúng ID, chữ = có trong Tên / Other names), Group, trạng thái (`ToolShell.rowMatchesFilter`).
- **Copy** (2 nút; mọi dòng theo thứ tự ID, popup chọn dòng: số dòng = ID; ô trống "-", tab / xuống dòng trong chữ thành dấu cách):
  - **Copy ID**: 3 cột `ID, Group, Tên`.
  - **Copy Data**: 8 cột theo thứ tự bảng, bỏ Ghi chú / Số ảnh / Hình: `ID, Group, Tên, Ảnh, Latin, Other names, Odor profile, Nước hoa phổ biến`.
- **Chuẩn hóa ký tự** (`tidy` / `tidyRow`; Tên, Group, Latin, Other names, Odor profile): ký tự in ấn không có trên bàn phím đổi về ký tự gõ được: `’ ‘ ‚ ʼ ′ ´` → `'`, `“ ” „ ″` → `"`, `‐ – — −` → `-`, `…` → `...`, ký tự vô hình bỏ, khoảng trắng lạ / nhiều dấu cách → 1 dấu cách. **Giữ** `™ ®` và chữ có dấu (é, ç…). Chạy lúc nhận kết quả Get ID / Dò / Get Data, lúc mở tool (data cũ, có đổi thì lưu lại) và ở ô tìm (gõ `’` vẫn ra). Đếm 25/11/2026 trên 1.962 tên: `’` 4 tên (Priest’s Clothes, Baby’s Breath…), `™` 27, `®` 20, chữ có dấu ~18.