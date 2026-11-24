# Changelog

## Unreleased

### Added
- New Mini Tool ".Tìm ID Notes" (Minh only): Get ID reads Fragrantica's notes list page once and fills ID, name and group for every note (1,962 notes, IDs 1-2040); the table always lists every ID from 1 to the highest with no gaps, IDs without a note page show "-". "Dò ID thiếu" opens the pages of IDs missing from the list, then keeps checking higher IDs until 20 in a row have no page. Get Data downloads each note page's HTML directly inside the tool's Fragrantica tab instead of opening the page (about 0.7 s per page, no images or ads; 1.5-3 s apart, only the rows currently shown, stops on a block or 429) for the Latin name, other names, odor profile and the IDs of its popular perfumes (comma separated). It also counts the note's images and lists their short file names ("t, t2, t3"; link = https://fimgs.net/mdimg/sastojci/<name>.<ID>.jpg) in two columns, Số ảnh and Ảnh; "Get Data … chưa có Data" also picks up notes fetched before these columns existed. One Copy button copies all 9 columns in ID order.
- Perfume detail view: the perfume's Fragrantica image (from its Fragrantica ID) under the main product image. Clicking it opens the image inside the extension, fitted to the window, with Copy ảnh and Đóng buttons; clicking outside the image or pressing Esc closes it. Hidden when the product has no Fragrantica ID or Fragrantica has no image. The extension now asks for access to fimgs.net (Fragrantica's image server) so the image can be copied.
- Fragrantica Get data bookmarklet and .Tìm ID Fragrantica Get Data: exact vote counts for Rating (Love ... Hate) and When to wear (Winter ... Night) instead of the rounded "13.5k" shown on the page. They are worked out from the vote bar lengths (and, for Rating, the total vote count on the page) and used only when every number matches the text on the page; otherwise the rounded numbers are kept. Longevity and Sillage stay as shown (exact below 1,000, rounded above), since their bars only carry whole percentages.
- .Tìm ID Fragrantica: a sort box next to the filter - Thứ tự sheet (default, the newest products added at the bottom of the sheet stay at the bottom) or A-Z. Get ID / Get Data run in the order shown; the # column, Copy ID and Copy Data always follow the sheet row order. The choice is remembered.
- Perfume tab: a Fragrantica button (Fragrantica logo) opens the perfume's Fragrantica page in a new tab - 25 px, on the same line as the price table in the search list, top-aligned with it and shown only while the mouse is over the row (its space is kept, so the row never shifts; the table narrows from 250 px to at least 240 px to make room). A search row with no price table (no prices, or prices hidden) uses two columns instead: the name on the left, and the stock badge above the icon on the right, both vertically centred. In the detail view the button sits to the right of the product name. Shown only for products with a Fragrantica ID (column `Frangratica_ID`, field `fragrantica_id`); clicking it does not open the detail view or copy the name.
- Temporary Mini Tool ".Tìm ID Fragrantica (tạm)" (Minh only, to be removed later). Paste each column on its own (name, then year from the tag column, then gender, optionally the existing ID - copied from the same start row): each of the Tên / Năm / Giới tính / ID columns has its own Dán and X (clear) button in the header like Nhập Chi phí Vốn (clearing Tên clears the whole table, so it needs a second click), and Ctrl + V recognises which column was pasted; pasting year / gender after a run re-picks from the results already found without searching again. Or paste the Master Data block from column E to BZ starting at the header row (the tool picks brand_n_name, sex, the year_XXXX tag and the existing ID from the Fragrantica link by header name), or just a name column (optionally with the current ID column). Names with Set / Sữa tắm / Xịt body are skipped. Sheet year and gender are shown next to Fragrantica's (green = same, red = clearly different) and used to choose between same-name versions (e.g. The One EDP men's vs women's, Miss Dior 2017 vs 2021); a clear mismatch is never auto-picked. Press Chạy: the tool opens its own Fragrantica window, types each name into the site's search box (2-4 s random pause between searches), and picks the best match - green when the brand, name and concentration clearly match, gold when it needs a check, red when nothing fits. Each row links to the Fragrantica page, offers the other results in a dropdown and accepts a typed ID. Copy ID keeps the pasted row order for pasting back into column BZ; rows that already had an ID are kept as-is. Stops on captcha / Cloudflare, a missing search box or two timeouts in a row. Runs can be repeated: each row has a Tìm / Tìm lại button in the Ghi chú column to search just that row again (queued if a run is in progress; a failed re-search keeps the old result), and pressing Chạy when nothing is left to search re-searches the "not found" rows. Uses only its own storage keys. The manifest now includes the `scripting` permission and `https://www.fragrantica.com/*` host access, so the tool runs without asking (reload the extension once).
- `mini-tools/fragrantica-get-data.html`: the "Get data" bookmarklet now checks the page first. Run anywhere other than a Fragrantica site (fragrantica.com, fragrantica.ru…) it shows a red "Không đúng trang!" box and stops without scrolling or copying anything.
- Perfume tab: clicking the product name heading on the detail view copies the name (without the gender icon or the short name). Clicking while part of the heading is selected doesn't overwrite the selection.
- .Kiểm tra Tên & Dung Tích (renamed from .Kiểm Tra Dung Tích (Data Sets - Nhập)) now has two tabs. "Data Sets & Nhập" keeps the existing name + capacity check. The new "Data Sets & Sapo Web" tab takes a pasted Tên sản phẩm column from Sapo Web, drops blank lines, the header and names containing the word "Gốc" (counted as "bỏ qua N dòng Gốc"), merges repeated names into one row with an SL count, and checks each name against the Perfume tab's `name` column (exact = green, differs only in accents / case / spaces = gold with the standard name above, missing = red). It opens on the Cần Sửa filter. Each tab keeps its own pasted data, visible columns and filter; the tool remembers the open tab. Existing pasted data is kept.
- .Kiểm Tra Dung Tích (Data Sets - Nhập): an imported capacity that only comes from Refill lines shows "(Refill)" after the number (Full 90 + Refill 100 → 90 · 100 (Refill)). If the same number also appears as Full / Tester for that name, no tag is shown. Slot matching and colours still go by the ml number only. Capacity columns are 95px wide to fit the tag.
- New Mini Tool "Cập nhật thông tin Sản phẩm" (all accounts). Paste a 33-column product table (Đường dẫn / Alias … Id tùy chọn, header row with "Tên sản phẩm" required). Rows whose Tên sản phẩm exactly matches a Perfume tab name get Tags, Mã (SKU), Mã vạch (same code as SKU) and Chú thích ảnh from the Perfume tab's new tag / SKU / ALT columns. Changed cells show the new value in green with the old value below; empty Perfume values keep the old value (gold); unknown names are shown in red. Copy gives all 33 columns with the header row, ready to paste into Excel.
- Mini Tools: a Cột button on every tool picks which columns to show (Mặc định resets; the main name / code column and # always stay). The choice is saved per tool (per tab type in (M) Đồng bộ DSKH, where frozen columns follow the visible ones). Kiểm Tra Giá Vốn, (M) Chuẩn hóa Tên file Nhập, (M) Kiểm Tra Dung Tích and (M) Đồng bộ DSKH show every column by default; Cập nhật thông tin Sản phẩm can show any of the 33 file columns and starts with the previous 7.
- Cập nhật thông tin Sản phẩm: Giá trị thuộc tính 1 drops a trailing "number number ml" part (Full 100ml 20 5ml → Full 100ml, 20ml 4 5ml → 20ml). The fixed value shows as a changed cell, is copied out and is used for the SKU suffix.
- Mini Tools: every Copy button (Kiểm Tra Giá Vốn, (M) Chuẩn hóa Tên file Nhập, Cập nhật thông tin Sản phẩm) opens a popup to copy all rows or a row range ("từ dòng" left empty = 1, "đến dòng" left empty = last row). Invalid ranges are flagged in the popup; Enter copies, Esc cancels.
- Perfume data (`google-data-sets.js`) reads 3 new 📜Share columns: tag, SKU, ALT. Requires adding the columns to the sheet and redeploying the script.

### Fixed
- Fragrantica Get data bookmarklet and .Tìm ID Fragrantica Get Data: vote numbers (often Very Weak ... Enormous) that had not finished loading came back as "-". Both now bring the Longevity heading to the middle of the screen, wait 2 s and read again, up to 5 times. This also happens when Top Notes or Main Notes come back empty; if they are still empty after that, the row is marked Cần xem xét ("thiếu note") with yellow cells, or Cần sửa if the page never loaded. Get Data reopens the page once more only when the Longevity / Sillage section never showed up (row marked Cần sửa, cells red, counts toward the 3-failures stop). If the section is there but a group still has no numbers (Fragrantica has no votes for it), the row keeps "-", is marked Cần xem xét with yellow cells, and the run moves on.
- Fragrantica Get data bookmarklet and .Tìm ID Fragrantica Get Data: the page no longer scrolls far down into the reviews and comments. Scrolling now goes down in steps of 80% of the screen with a 0.3 s pause (0.1 s was too short for Fragrantica to load the section on a real page), stops as soon as the Longevity section appears and gives up after about 12,000 px, then reads what is on the page anyway. Before, it raced past the section before it loaded, reached the bottom of the page and swept it twice more, which also made the page load many more comments.
- Fragrantica Get data bookmarklet and the .Tìm ID Fragrantica Get Data: on pages that only list "Fragrance Notes" (no pyramid), Top Notes no longer starts with "MAIN NOTES ACCORDING TO YOUR VOTES" followed by every note twice. This happened once "Show votes" had been clicked, because Fragrantica remembers that choice for the next pages.
- Perfume tab: selecting and copying a product name no longer picks up the gender icon's text ("UnisexAfnan - 9 PM Rebel EDP" → "Afnan - 9 PM Rebel EDP"). The icon can't be selected or clicked anymore.
- Data saved by the extension (pasted Mini Tools tables, caches, settings) now goes to chrome.storage: the manifest lacked the "storage" permission, so everything fell back to localStorage, where large pastes were silently dropped and Mini Tools reopened empty. Existing localStorage data is moved over automatically on first run. Pasting shows a warning if the data still could not be saved.
- Cập nhật thông tin Sản phẩm: the saved table shows as soon as the window opens instead of waiting for the Perfume tab to load.
- Sapo push (`google-sapo-data.js`): a row with Giá = 0 is no longer skipped when the price on Sapo is also 0 - the price is left alone and the row's other fields (SKU, Mã vạch, Thuộc tính 1…) are pushed. If Sapo has a non-zero price the row is still skipped, now with the Sapo price in the message. Requires pasting the new code into Apps Script.

### Changed
- .Tìm ID Fragrantica is faster: Get ID now waits 1-2 s between searches (was 2-4 s; searches go through Fragrantica's search service, not page loads) and Get Data 1.5-3 s between pages (was 2-4 s). Get Data starts reading a perfume page as soon as its content is there instead of waiting for every image and ad to finish (about 2 s saved per page); if the Longevity section has not shown up by the end of the scroll, it waits for the page to finish loading and scrolls once more. The table is saved every 10 rows and when the run ends instead of after every row. About 3.5 s per row for Get ID (was ~5 s) and 5.5-6 s for Get Data (was 8-9 s).
- .Tìm ID Fragrantica: Copy ID now puts the sheet's existing ID first and uses the ID found by Get ID only when the sheet has none. Copy Data puts the fetched data first, but a "-" from Fragrantica no longer overwrites a value already on the sheet (it is copied only when the sheet cell is empty too).
- .Tìm ID Fragrantica is now a permanent Mini Tool (no longer "tạm"). Names, gender, year and existing IDs are loaded straight from Data Sets (Master Data via the products Apps Script, in sheet row order; the Perfume tab cache is used when offline) instead of being pasted - the Dán / X column buttons and Ctrl + V pasting are gone, a Tải lại button reloads the data and keeps the results already found (saved by name). Rows that already have a Frangratica_ID on the sheet are shown as existing and not searched. Column order is now Ghi chú, Chọn kết quả khác, Hình, Tên, Giới tính, ID, Năm. The ID cell shows the sheet's existing ID on top (grey) and the ID found on Fragrantica below; rows that already have an ID can still be searched again with their Tìm button. 26 Fragrantica data columns were added after Năm (Main Accords, Collections, Love ... Hate, Winter ... Night, the longevity and sillage votes, Top / Middle / Base Notes - EN, MainNote_EN): the top line of each cell shows the value already on the sheet, read through `google-data-sets.js` (new fields, needs a redeploy). Column widths are now fixed in px and the table scrolls horizontally (number columns 56 px, Collections 135 px, the five accord / note columns 220 px each). After a search the lower line of the ID cell always says what happened - the chosen ID (marked as matching or differing from the sheet ID), "Không thấy" or "Lỗi" - instead of staying blank or repeating the sheet ID. Each searched row has a Xóa button next to Tìm lại that clears that row's search results. The Chạy button is now **Get ID** with a menu (all rows / rows without an ID / rows needing review or fixing), and a new **Get Data** button (same three choices) opens each perfume's Fragrantica page by ID - the sheet ID first, then the ID found by Get ID - reads the same data as the Get data bookmarklet (accords, year, collections, rating / season / longevity / sillage votes, notes) and fills the lower line of those columns, yellow where it differs from the sheet. Each row also has a Lấy data button. Copy Tên + ID became **Copy Data**, which copies the 28 columns from ID to MainNote in sheet order, keeping sheet values where no data was fetched. The Năm column now sits after Main Accords. The Xóa button clears the search results only.
- Perfume data (`google-data-sets.js`) now reads the **Master Data** tab of Data Sets instead of 📜Share, with the header on row 2 and data from row 3. Column names are unchanged except the product name, which now comes from `brand_n_name` (the app field is still `name`); rows whose name has no letters (e.g. `?!?`) are skipped. Spring / Summer / Autumn / Winter / Day / Night are now taken from the `tag` column (`mùa_Xuân`, `mùa_Hạ`, `mùa_Thu`, `mùa_Đông`, `ngày_Ngày`, `ngày_Đêm`) instead of their own columns. New field `fragrantica_id` from the `Frangratica_ID` column. Fullbox and Tester now have 10 slots each: `dungtich`, `giafull`, `tonkhofull`, `giavonfull`, `giatester` and `giavontest` 1..10 (Gốc stays 1..5), and the Perfume tab (price list, detail view, price filter, total stock), Orders, the cost checker and the Nhập ml suggestions read all 10. Missing columns (e.g. `dungtich7..10`) return empty until they are added. Requires pasting the new script into Apps Script and deploying a new version. Products are now always listed alphabetically by name (Vietnamese order, case-insensitive, numbers by value) everywhere in the extension; Văn mẫu and the consultation texts keep the sheet row order.
- .Kiểm tra Tên & Dung Tích, Data Sets & Nhập tab: 10 capacity columns (DT1..DT10) instead of 5, read from the Perfume tab's `dungtich1..10`. The table keeps the name column at least ~280px wide and scrolls sideways in a narrow window. `google-data-sets.js` now also returns `dungtich6..10` (empty until those columns exist on 📜Share) - add the columns to the sheet, paste the new script into Apps Script and redeploy. Other features (price buttons, Nhập tab suggestions, Nhập Chi phí Vốn) still use slots 1..5.
- .Kiểm Tra Dung Tích (Data Sets - Nhập): the name column header reads "Tên Chuẩn (Data Sets)" / "Tên Nhập (Nhập -> Bảng làm giá)" (also in the Cột menu).
- .Kiểm Tra Dung Tích (Data Sets - Nhập): a pasted line is split into name and capacity at the second " - " instead of the last one. A line with a single " - " is kept whole as the name, so `Armaf - Sữa tắm Club de Nuit Maleka Shower Gel 100ml` no longer becomes just "Armaf".
- .Đồng bộ DSKH: filter labels use the same look as the cells they match - Thay đổi gold, Mới blue, Tăng green, Điều chỉnh orange, Trùng SĐT with a red outline. Row counts are now plain secondary text.
- Mini Tools: the Cột menu has a Hiện hết button (show every column) next to Mặc định. Clicking either button no longer closes the menu, and the menu is a bit wider so it doesn't scroll sideways.
- Cập nhật thông tin Sản phẩm: Chú thích ảnh joins Tên sản phẩm and Tags as a flexible column - the three share the free width equally (200px minimum each).
- .Đồng bộ DSKH: the Cột button's default (first open, or Mặc định) shows only Mã khách hàng, Nguồn, every per-tab code column (🛑DSKH, DSKH-Quân, DSKH-Hà and any branch added later), Tên khách hàng *, Điện thoại, Địa chỉ, Ngày tạo, Nợ hiện tại, Điểm hiện tại, SL đơn hàng, Tổng chi tiêu, Tổng SL sản phẩm đã mua, Tổng SL sản phẩm hoàn trả, Ngày mua cuối cùng and Hạng thẻ hiện tại. Input tabs use the same set. A column choice already saved is kept.
- Mini Tools renamed: Kiểm Tra Giá Vốn → "Nhập Chi phí Vốn", (M) Chuẩn hóa Tên file Nhập → ".Chuẩn hóa Tên file Nhập Hàng", (M) Kiểm Tra Dung Tích → ".Kiểm Tra Dung Tích (Data Sets - Nhập)" (panel cards, window titles and headings). File names and saved settings are unchanged.
- Mini Tools: the Minh-only marker is now a leading "." instead of "(M) " (.Chuẩn hóa Tên file Nhập Hàng, .Kiểm Tra Dung Tích (Data Sets - Nhập), .Đồng bộ DSKH, .Data Sets, .Sapo Data). Cards whose title starts with "." are still hidden from the other accounts (`OWNER_ONLY_PREFIX` in `mini-tools.js`).
- Cập nhật thông tin Sản phẩm: Mã (SKU) and Mã vạch get a suffix from Giá trị thuộc tính 1 (Full → -F100, Full Nobox → -FN100, Tester → -T100, Tester Nobox → -TN100, Gốc + type → -GF100…, Mini → -M, Refill → -R, plain 5ml / 10ml / 20ml → -5 / -10 / -20). Set keeps the old SKU; unreadable values keep the old SKU in red. Tags keep the old value when every new tag is already in it. The Tên sản phẩm and Tags columns now share the free width equally.
- Cập nhật thông tin Sản phẩm: row filter with counts - Tất Cả, Có Thay Đổi, Đã Đúng, Cần Xem Xét (Perfume value missing) and Cần Sửa (name not found or unreadable variant). Copy still copies every row.
- Apps Script sources renamed: `google-apps-script.js` → `google-data-sets.js`, `google-apps-script-import.js` → `google-nhap.js`.
- Mini Tools: reading pasted tables with a header row (`parseTsv`, `parseHeaderTable`) and writing them back (`toTsv`) moved to `mini-tools/common/tool-shell.js`, shared by (M) Đồng bộ DSKH and the new tool.

## 1.0.13

### Fixed
- Nước Hoa: the product detail card is laid out top to bottom again instead of squeezed into one row. The Thống Kê → Sản phẩm list used the same `.product-card` class; its classes are now `.stats-product-card*`.
- Mini Tools: the filter dropdown list follows the theme instead of showing white text on a white background.
- Nhập tab: editing a price or quantity no longer blanks the line totals and the order total. The status dropdown was read as "Hỏi Giá" because its text included every option.

### Added
- New Mini Tool "(M) Đồng bộ DSKH" (Minh account only). Tabs DSKH Tổng, DSKH-Quân and DSKH-Hà each take a pasted Sapo customer table (Dán button or Ctrl + V, header row with "Mã khách hàng" required). Columns are matched by header name into the 42 standard columns; missing columns are reported. Each tab shows a read-only table (# and Mã khách hàng stay in place when scrolling sideways, rows drawn 200 at a time) and keeps its data after the window is closed.
- (M) Đồng bộ DSKH, Đồng bộ tab: lists every customer from the branch tabs whose code contains CUZN or CUSFV (case-sensitive, so Hà's QUAN- codes are left out), newest Ngày tạo first (date only, ties keep branch order then row order, unreadable dates last). Columns: # · Mã khách hàng (branch code) · Nguồn (branch tab) · 🛑DSKH · one column per branch · the other 41 columns, still empty.
- (M) Đồng bộ DSKH: branch tabs can be added with the + button (type the name after the fixed "DSKH-") and removed with a toolbar button that asks for confirmation in a popup. Prefixes come from the name: first letter + "-" in 🛑DSKH (Quân → Q-), unaccented name + "-" in other branches (Quân → QUAN-). Names that are empty, already used or give the same first-letter prefix as another branch are refused. The master tab is now called 🛑DSKH. Data already pasted into DSKH-Quân and DSKH-Hà is kept.
- (M) Đồng bộ DSKH, Đồng bộ tab: the 🛑DSKH and branch columns show the customer's code in that tab (Q-CUZN03098 in 🛑DSKH, QUAN-03098 in another branch). Codes found in that tab are underlined in gold; clicking one opens that tab, scrolls to the row and highlights it. Codes not found are dimmed. Unlike the Sheet, these links also work for 🛑DSKH and for the other-branch columns.
- (M) Đồng bộ DSKH, Đồng bộ tab: the 35 text columns (Tên khách hàng * … Nợ hiện tại, Ngày mua cuối cùng) are merged like the Sheet: keep 🛑DSKH unless a branch has a different value (case-insensitive), the earlier branch tab wins, a value found only in branches is new, and the cell is empty when every branch is empty. Cells with different values show every value on its own line in gold with its source (🛑, Q, H) and a ✓ on the value taken; click another line to take it instead (dashed gold outline, saved on this computer, dropped when that value disappears after a new paste). New-customer values show in blue. Hạng thẻ hiện tại is ranked from Điểm hiện tại (Chập chững until the number columns are done). The 5 number columns are still empty.
- (M) Đồng bộ DSKH: tighter tables. Headers wrap to 2 lines with less padding, every column has its own fixed width sized to its header and typical Sapo content (about 27% narrower overall), and the # column is narrower.
- (M) Đồng bộ DSKH: a Cố định button freezes the first columns when scrolling sideways, like View > Freeze in Google Sheets (none, 1 column = Mã khách hàng, 2 columns, …). The last frozen column has a grey bar, frozen columns may take at most 60% of the table width, and the choice is saved separately for the DSKH tabs and the Đồng bộ tab (default 1 column). The # column and header row are always frozen.
- (M) Đồng bộ DSKH, Đồng bộ tab: the 5 number columns (Điểm hiện tại, SL đơn hàng, Tổng chi tiêu, Tổng SL sản phẩm đã mua / hoàn trả) are merged like the Sheet: 🛑DSKH is the baseline and each branch adds its increase (Quân + Hà − 🛑, never below 🛑), one branch takes the larger value, new customers add up the branches, and the result is 0 when no branch has a value. Điểm hiện tại is raised to 0.9 point per 100.000đ of merged Tổng chi tiêu when that is higher (orange), and shown in green when it differs from 🛑DSKH. Numbers are right-aligned with thousand dots, and hovering shows each source's value. Hạng thẻ hiện tại now follows the merged points.
- (M) Đồng bộ DSKH, Đồng bộ tab: in cells with different values, the ✓ now goes by default to the source with the newest Ngày mua cuối cùng (🛑DSKH included) instead of always Quân before Hà; Ngày tạo takes the oldest date. Without readable dates the Sheet rule is kept.
- (M) Đồng bộ DSKH, Đồng bộ tab: filter checkboxes with counts for ⁉️ Thay đổi, 💎 Mới, ➕ Tăng, ⚠️ Điều chỉnh and ☎ Trùng SĐT (same Điện thoại as another customer, +84 counted as 0). Duplicate phone cells get a red outline and list the other codes; with Trùng SĐT ticked, duplicates are grouped together. Row numbers keep their original value while filtering.
- (M) Đồng bộ DSKH: Nhập vào 🛑DSKH button on the Đồng bộ tab replaces the whole 🛑DSKH tab with the Đồng bộ result (🛑DSKH codes, the values currently ticked) after a confirmation popup. A 10-second Hoàn tác bar and a Khôi phục bản trước button on the 🛑DSKH tab bring back the previous data.
- Mini Tools: shared confirmation popup style (`.tool-modal` in `mini-tools/common/tool-base.css`) for `confirmAction`.
- New Mini Tool "(M) Kiểm Tra Dung Tích" (Minh account only). Paste a list of product names (`Brand - Name - Type Nml`, or Excel columns `Name ⇥ 75 ⇥ 125`) with the Dán button or Ctrl + V. Lines with the same name are merged and checked against the Perfume tab's standard names (exact match, accents and case included) and `dungtich1..5`. The table shows # · Hình · Tên · DT1–DT5, each cell with the catalog value on top and the pasted value below. Pasted volumes sit under the matching catalog column; volumes the catalog doesn't have fill its empty columns in red. Unknown names get their own red row, and names that only differ by accents, case or spacing show the pasted name in gold with the catalog name above it. Chiết and Gốc lines are skipped and counted; divider lines containing `___` are skipped silently. Each line gives at most one volume (the number with ml first), and text in brackets after the volume or at the end of the line, such as `(Mẫu 2024)`, is ignored for both the volume and the name. Lines with Set, Gift Set or Giftset keep only the plain name and no volume. Same filter and counts as the other tools; no Copy button.
- Chuẩn hóa Tên file Nhập: when the product or capacity cell has "Set" as its own word (Set, Gift Set, Giftset, any case), Loại & Dung tích is just `Set` with no ml, and the row isn't flagged red for a missing volume. Words that only contain "set" (Settle, Caset, Sunset) don't count. "Giftset" is matched as the two words "gift set".
- Nhập tab: each bottle has its own note, saved to that row's note column on the Sheet. The note shows under the bottle's price line and stays hidden when empty. Search also looks in bottle notes. The Thêm đơn dialog has a note field on each product row instead of one shared note.

### Changed
- Nhập tab: clicking a product name box that already has text searches for that text right away (best match first, Enter picks it), instead of showing the A-Z list until a character is typed or deleted. An empty name box still shows the A-Z list. Applies to cards being edited and the Thêm đơn dialog.
- Nhập tab: the ml box only suggests the bottle's own volumes (dungtich1..5 from the Perfume tab, in column order) when the product name matches a bottle there. A new product name gets no suggestions instead of the catalog's common volumes. Chiết still suggests 5 / 10 / 20.
- New capacity type names across the Nhập tab and both Mini Tools: Full (boxed), Full Nobox (no box), Tester (boxed), Tester Nobox (no box), and Gốc Full / Gốc Full Nobox / Gốc Tester / Gốc Tester Nobox. They replace Fullbox / Full / Testerbox / Tester and Gốc Fullbox / Gốc Full / Gốc Testerbox / Gốc Tester. Lines with no type and 30ml or more now default to Full.
- Chuẩn hóa Tên file Nhập: the type comes from the earliest Refill / Tester / Full / Chiết keyword, then a no-box word (nobox, no box, không hộp, ko box, k box) anywhere in the line turns Tester or Full into its Nobox type. A no-box word on its own gives Full Nobox.
- Kiểm Tra Giá Vốn: `- Full`, `- Fullbox` and `- Full box` mean boxed and use the `giavonfull` cost; `- Tester`, `- Test`, `- Testerbox` and `- Tester box` mean boxed and use `giavontest`. `- Nobox`, `- No box`, or a no-box word after `- Full` / `- Tester` give Full Nobox / Tester Nobox, which have no cost column and stay empty. Lists written with the old meaning (`- Full` / `- Tester` = no box) now get a cost.
- Nhập tab: the type list still comes from the Sheet's `List-Dung tích` column. Old type names are renamed when a card is opened for editing and saved: Nobox / No Box → Full Nobox, Gốc Nobox → Gốc Full Nobox, Fullbox / Fullseal → Full, Testerbox → Tester, Gốc Fullbox → Gốc Full, Gốc Testerbox → Gốc Tester.
- Nhập tab: empty fields are left blank instead of showing "—". Dropdowns list the empty choice as "(Trống)" and show a blank box when it is selected.
- Nhập tab edit mode: plain-text hints without "+" (Người gửi, Tên sản phẩm, Giá, SL, Số ml, Ghi chú). Fields are really empty when blank, and the hint is only displayed. No icons inside dropdowns or edit fields; the 📅 and 👤 labels outside the fields stay. Edit fields have a soft background with no border, and a gold outline appears on hover or while typing.
- Nhập tab cards: calmer colors. The status color is now a 4px strip down the whole left edge plus a light tint on the card header, instead of a solid colored block. The payment border is thinner and softer. The four badges keep their own colors and all have the same fixed width.
- Nhập tab cards: one-column layout at every width. Narrow: the header has two rows (date and sender, then the four badges aligned right). Wide: the header is one row and each bottle takes one line, so cards with many bottles no longer stretch a tall left column. Bottles are separated by faint dashed lines instead of separate boxes, and the note and the order total share one footer row.
- Mini Tools: table headers (including "Hình") and both lines of the two-line cells are all 12.5px; red warning text is no longer bold.
- Mini Tools toolbar: Ảnh lớn, Nạp lại and Xóa trắng are icon-only 32×32 buttons, side by side at the far right in the order Ảnh → Nạp → Xóa (Kiểm Tra Giá Vốn has no Nạp lại). Ảnh lớn shows its on state with a gold border and icon, and the tooltip says Bật/Tắt. Buttons that need a second click turn red and show a "Bấm lần nữa để …" toast instead of changing their label.
- Kiểm Tra Giá Vốn: Input Vốn and Output Vốn share one right-aligned two-line column (Input on top, Output below: gold, green when it matches, red when it doesn't). Merge Vốn stays separate and uses the same 12.5px text.
- Mini Tools: both tools have the same row filter: Tất Cả, Đã Đúng (every result green), Cần Xem Xét (any gold result) and Cần Sửa (any red result). A row with both gold and red shows under both. Replaces the old Đã khớp / Chưa khớp / Cần xem lại filter in the name tool.
- Mini Tools: the toolbar counts now show the same four groups as plain text in two rows and two columns: Tất Cả, Đã Đúng / Cần Xem Xét, Cần Sửa. They replace the old dòng / khớp / chưa khớp / khớp giá counts.
- Mini Tools: the dashed line between the two lines of a cell (and of a header) is 50% fainter.
- Kiểm Tra Giá Vốn: a Vốn cell keeps both lines whenever it has an Input Vốn or an Output Vốn; the missing line stays blank (no "..." placeholder). Fully empty rows stay one line.
- Kiểm Tra Giá Vốn: the Vốn and Merge Vốn columns are wider so the Dán, X and Copy buttons stay on the same line as their titles.

## 1.0.12

### Added
- Mini Tools: items whose name starts with "(M)" are only shown to the Minh account; other accounts don't see them at all. New "(M) Data Sets" and "(M) Sapo Data" Google Sheet cards.
- The Minh account has its own admin password; Dương and Quân keep the existing one.

### Changed
- Name tool renamed "(M) Chuẩn hóa Tên file Nhập".
- Kiểm Tra Giá Vốn: Input Name and Output Name share one column with a two-line cell and header (Input editable on top, Output read-only below in gold, green on a 100% match). Input Vốn, Output Vốn and Merge Vốn stay separate.
- The two-line cell and header styles and `ToolShell.stackedCellHtml` moved to `mini-tools/common` so both tools use the same code.

### Fixed
- Mini Tools tables: the sticky header no longer leaves a thin gap where scrolled rows show through (tables now use separate cell borders).

## 1.0.11

### Changed
- Mini Tools (Kiểm Tra Giá Vốn, Chuẩn hóa Tên file Nhập): button emojis replaced with SVG icons from `svg/` - Copy `copy.svg` (square, icon only), clear column `close.svg` (square), Nạp lại `refresh.svg`, Ảnh lớn `images.svg`, Xóa trắng `delete.svg`, theme `light-mode.svg` / `dark-mode.svg`. The Dán buttons show text only.
- Chuẩn hóa Tên file Nhập: the capacity column is a fixed 180px so "Output Dung Tích" and its Copy button stay on one line.

## 1.0.10

### Changed
- Chuẩn hóa Tên file Nhập: product name and standard name now share one column, and capacity and Loại & Dung tích share another. Each cell has two lines: the top line is the editable Import value, the bottom line is the read-only result (red when unmatched or missing a volume). Columns: # · Ngày · Hình · Input/Output Sản phẩm · Input/Output Dung Tích · Giá · Khớp, with two-line headers (Input on top, Output with its Copy button below). Copy buttons in both Mini Tools windows are icon-only (📋) with a tooltip. Copy buttons still copy the results. Input lines use the secondary text color, result lines use gold, green when the result is exactly the same as the input (already standard), and red when flagged.

### Fixed
- Chuẩn hóa Tên file Nhập: the "Từ trùng ≥" threshold is now strict. It no longer drops to 1 when the product cell has a single word, which made `s` match `Penhaligon's - Sartorial EDT` (the apostrophe split off an "s").

## 1.0.9

### Fixed
- Chuẩn hóa Tên file Nhập: name matching ignores accents, so `Nishan Wulong Cha Extrait` matches `Nishane - Wūlóng Chá Extrait de Parfum` and `Narciso Ambree` matches `Narciso - Ambrée EDP`. The output still uses the catalog name with its accents.

## 1.0.8

### Added
- Chuẩn hóa Tên file Nhập: read-only Ngày and Giá columns from the Import tab. Column order is now # · Sản phẩm · Dung tích · Ngày · Hình · Tên chuẩn · Loại & Dung tích · Giá · Khớp, with Khớp fixed at 60px.

### Changed
- The large-image toggle is on by default and its label shows the state ("🖼️ Ảnh lớn: Bật / Tắt") in both tools.
- The Hình column keeps a fixed 52px width in both tools (name columns now take the remaining space).

### Fixed
- Large image preview showed an empty frame: the preview `<img>` had `src=""`, which fired an image error on load and the global broken-image handler hid it permanently.

## 1.0.7

### Added
- Cost Checker: rows whose Output Vốn does not match Input Vốn get a red border around the whole row.
- Name tool: image column and the "🖼️ Hiện ảnh lớn" hover preview (shared with Cost Checker through `ToolShell.initImagePreview`), plus a "Cần xem lại" filter.

### Changed
- Name tool renamed to "Chuẩn hóa Tên file Nhập" with a 🧹 icon.
- Unmatched rows return the original product name in the Tên chuẩn column (also when copied), shown in red with a red row border; Loại & Dung tích without a volume is also shown in red.
- Catalog volume is filled only for Fullbox / Full / Testerbox / Tester / Refill or untyped rows; Mini and Gốc without a volume stay empty and are flagged. Chiết without a number still defaults to 10ml.

### Fixed
- Name tool: decimal volumes like `Mini 7.5ml` are kept as typed (previously read as `5ml`).

## 1.0.6

### Changed
- Cost Checker opens much faster: table cells grow with CSS `field-sizing: content` instead of measuring each cell in JS (which forced a full table re-layout per cell).
- After the catalog loads, Cost Checker only refills the result cells instead of redrawing the whole table, so text being typed is not interrupted.
- Cell column headers renamed: Output Name, Input Name, Input Vốn, Output Vốn, Merge Vốn.

## 1.0.5

### Changed
- Cost Checker outputs the new type names: Fullbox (boxed), Full (no box), Testerbox (boxed), Tester (no box). Lines without a type keyword and ≥ 30ml default to Fullbox; Gốc without a subtype defaults to Gốc Fullbox.
- Cost lookup: Fullbox uses `giavonfull`, Testerbox uses `giavontest`; Full and Tester (no box) have no cost and stay empty.
- New input keywords `- Fullbox` and `- Testerbox`; the old `- Nobox` keyword is still read and output as Full.

### Fixed
- `testerbox` / `fullbox` are no longer misread as plain Tester / Full.

## 1.0.4

### Added
- Mini Tools: new "Chuẩn hóa Tên Nhập" window (moved from the standalone `products/Temp` matcher). It loads the standard names from the Perfume tab (`name` + `dungtich1`) and the Import tab's `Sản phẩm` + `Dung tích` columns in Sheet row order, all editable, and outputs the standard name plus `Type Nml` using Fullbox / Full / Testerbox / Tester.
- `mini-tools/common/` (`tool-base.css`, `tool-shell.js`): shared window layout, Excel-style table, theme toggle, toast and data loading for Mini Tools windows.
- `common/api-config.js`: single place for both Apps Script URLs.

### Changed
- Cost Checker now uses the shared Mini Tools files (no behavior change).
- Mini Tools cards open through one shared single-window opener.

### Fixed
- Cost Checker: "Merge" cells taken from Giá Recheck now switch to a readable color in Light mode (the old selector never matched).

### Removed
- `products/Temp` standalone matcher page.

## 1.0.3

### Changed
- Import tab: when editing a card or adding a package, the capacity field is split into a type picker (from the Sheet's `List-Dung tích` column) and a number box with a fixed `ml` suffix. Saved as `Type Nml` (e.g. `Full 100ml`, `Chiết 10ml`, `Gốc 35/50ml`).
- The number box only accepts digits, `/`, `.` and `,`; it suggests 5/10/20 for Chiết and the selected bottle's volumes otherwise.
- Old capacity values with unknown types (`Fullbox`, `Fullseal`, `No Box`) are kept as-is when a card is edited.

## 1.0.2

### Added
- Shared confirm dialog `confirmAction()` (`#confirmModal`) replacing the browser `confirm()` popups.
- `theme-init.js` applies the saved theme in `<head>` before the page paints.
- Import edits now send the original `ten` / `ngay` / `nguoi_gui` values; the Apps Script skips rows that changed on the Sheet and reports them as `conflicts`. Requires redeploying `google-apps-script-import.js`.

### Changed
- Panel and the Cost Checker window now share one theme setting.
- Product image lookup by name uses a cached index instead of scanning every product on each call.
- Removed redundant `typeof` guards for helpers that are always loaded.

### Fixed
- Refresh button stuck spinning on the first run without cache (and the next click cancelled instead of refreshing).
- An older cancelled refresh could clear the controller of a newer one; the 10-minute auto refresh no longer overlaps a running one.
- Theme flicker when opening the panel in Light mode.
- Logout now also clears the cached dropdown lists (`cachedImportLists`).
- Choosing an image over 20 MB alongside other images no longer leaves the upload preview unfinished.
- Validation messages in the Add Card form use toasts instead of `alert()`.
