# Changelog: MayaTools (MAX Collections + HS Tool)

Mỗi thay đổi ghi vào **Unreleased**. Version (`MAX_Collections/SYS_Version.mel`) chỉ tăng khi được yêu cầu; lúc tăng thì chuyển khối Unreleased thành mục version mới.
Bản đang chạy: `SYS_Version.mel` = `20240411`.

## [Unreleased]

### 2026-11-30: unBevel 1.54
- Nút unBevel (tab Model) chạy `ToolsAroundTheWorld/unBevel1.54.py` (Joe Wu, 2024/10: falloff, HUD, sửa lỗi 2022+), nhãn `unBevel 1.54`. Bỏ `Im3dJoe/unBevel1.12.py` (vào Recycle Bin). Compile được trên Python 2.7 và 3.13.
### 2026-11-30: Chạy được Maya 2018 / 2019 / 2027, icon và shelf trên máy khác
- MAX Collections: Save & Bakeup xong, mọi thao tác báo `Invalid call to "trunc"` (`MAX_Collections_UI.mel` dòng 37, máy công ty 2019; mayapy 2018 và 2027 cũng lỗi y vậy). Kết quả `timerX` giờ gán vào biến float rồi mới `trunc`.
- Icon SVG không hiện trên Maya 2018/2019: Qt 5.6 bỏ qua khối `<style>` của Illustrator. 10 SVG (`icons\`, `MAX_UVGroups\icons\`) chuyển sang ghi màu thẳng vào từng nét; render bằng Qt của 2018 giống hệt bản gốc trên 2027 (sai khác 0). Thêm `Fix SVG icons.bat` + `.ps1` (cạnh `Install.bat`) cho icon vẽ sau này.
- Icon PNG trên shelf mất ở máy khác: Maya ghi đường dẫn đầy đủ `C:/Users/Max/OneDrive/Documents/maya/...` vào shelf (40 dòng). `Install.bat` sau khi chép `prefs` / `prefs\shelves` gọi `_install_paths.ps1`: đường dẫn Documents/maya của máy bất kỳ thành của máy đang cài, `maya/20xx/` thành năm đang cài. Cũng sửa 10 dòng đường dẫn `C:/Users/minhtran/Documents/maya` trong `userPrefs.mel` (project mặc định, Script Editor...); 3 mục sidebar hộp chọn file (`Desktop`, `Documents`, thư mục user) giữ nguyên.
- MAX UV Groups trên Python 2 (2018/2019): Auto Unwrap và 2 nút Straighten lỗi `next() takes exactly one argument` (OpenMaya 2.0 cũ bắt `next()` có tham số). 10 chỗ trong `max_uvgroups_unwrap.py` đi qua hàm `_step()`.
- MAX Collections không mở được trên 2018: `workspaceControl -minimumHeight` không có. `StartToolCMD` hỏi `help workspaceControl` rồi mới dùng cờ đó.
- Test: thư mục maya giả + `MAYA_APP_DIR`, mayapy 2018 và 2027 (không đụng Documents). 516 cờ MEL + 114 lệnh/cờ Python đối chiếu với `help` của 2018: chỉ `-minimumHeight` là thiếu thật. Source 48 file MEL: không có lỗi cú pháp; lỗi chỉ có ở 2018 là 3 file mở cửa sổ ngay khi source (batch không có UI), còn lại là file chạy lệnh ngay khi source, lỗi như nhau ở cả 2 bản. Auto Unwrap (cylinder, box, plane, sphere): 2018 và 2027 ra cùng số shell, cùng block, cùng vùng UV; Straighten, Layout, Info chạy êm. Cài shelf vào 2019 giả: 40 icon trỏ đúng file có thật, chạy lại không đổi thêm.
- Lỗi Average (`More than one object matches name`, ModelTool `get_mesh`, do `listRelatives` không có `pa=True`): đã tìm ra nguyên nhân, tạm giữ chưa sửa.
### 2026-11-29: Fix HS tool.bat (vá HS Tool lấy từ server)
- `products/Plugins/Maya Tools/scripts/` giữ bản gốc HS Tool của server. `scripts/Fix HS tool.bat` + `Fix HS tool.ps1` vá bản đang cài trong `<maya>\<năm>\scripts` (bản nào có `HardSurface_Tool`), hoặc thư mục kéo thả vào. Chạy được khi Maya mở. 1 quy tắc / chỗ vá: đã vá thì bỏ qua, không thấy code gốc (server đổi code) thì báo và bỏ qua, file khác vẫn vá.
- Chỗ vá: đường dẫn OneDrive (8 file), tên user (ModelTool), helper `_maxfix_server_ok` có nhớ kết quả, kiểm version + file setting khi mở tool, chốt cho Update This / All Maya, Document, Change user command, Library, Help Image Camera, Update All Maya theo các thư mục năm đang có. Backup file đổi, xoá `.pyc` cũ.
- Test (máy này không vào được server): vá bản copy code gốc: 9 file, chạy lần 2 không đổi gì, compile Python 2.7 và 3.13; mayapy 2027: import đủ module với đường dẫn OneDrive đúng, các nút server trả về không lỗi, GUI qua được kiểm version và setting (file setting màu mặc định được tạo), lần kiểm server đầu 22 s, lần sau 0 s; code gốc bị đổi 1 dòng: quy tắc đó bỏ qua, quy tắc khác vẫn vá; thư mục không có HS Tool: báo lỗi.
### 2026-11-29: Install all scripts.bat chép thêm shelves
- `Install all scripts.bat` (`Install.bat /allscripts`) chép thêm `maya_YEAR\prefs\shelves` vào `<năm>\prefs\shelves` của mọi bản Maya, có backup. Chỉ shelves, các prefs khác (userPrefs, hotkey, marking menu...) không đụng.
- Maya đang mở vẫn cài, cuối có nhắc: Maya lưu lại shelf đang nạp khi thoát, đè lên shelf vừa cài.
- Test thư mục maya giả, Maya mở và đóng: shelf_Max_Model mới, shelf riêng giữ nguyên, userPrefs không đổi, không chép hotkeys, shelf cũ có trong backup. `/all` khi Maya mở vẫn bỏ qua cả prefs (gồm shelves) như trước.
### 2026-11-29: Install all scripts.bat
- File mới `Install all scripts.bat`: cài MayaTools vào `scripts\MayaTools` và `maya_YEAR\scripts` vào `<năm>\scripts` của mọi bản Maya, không đụng prefs nên Maya mở vẫn cài được. Gọi `Install.bat /allscripts` (option mới).
- Test trên thư mục maya giả, Maya mở và đóng: tools + scripts có, prefs giữ nguyên.
### 2026-11-29: Install.bat: chỉ prefs cần đóng Maya
- MayaTools và scripts cài được khi Maya đang mở. Chỉ prefs cần đóng Maya (Maya ghi lại prefs khi thoát, sẽ đè lên bản vừa cài): chọn 3 khi Maya mở thì dừng, báo đóng Maya; chọn 4 thì cài MayaTools + scripts, bỏ qua prefs và nhắc đóng Maya rồi chọn 3. Menu ghi rõ 2 điều này.
- Test trên thư mục maya giả (giả lập Maya mở bằng `MAXINSTALL_TEST_RUNNING=1`): /all cài tools + scripts, bỏ prefs, có nhắc; /prefs dừng; /tools, /scripts cài bình thường; Maya đóng thì /all cài đủ.
### 2026-11-29: Install.bat có menu 4 lựa chọn, đổi tên maya_version thành maya_YEAR
- `maya_version\` đổi tên thành **`maya_YEAR\`**: nhìn tên là biết nó chép vào `Documents\maya\<năm>`. Con `scripts\`, `prefs\` giữ tên.
- `Install.bat` bấm đúp hiện menu: 1. MayaTools, 2. scripts trong maya_YEAR, 3. prefs trong maya_YEAR, 4. tất cả. Gọi kèm option `/tools` `/scripts` `/prefs` `/all`. Mỗi lựa chọn chỉ backup và chép đúng phần của nó.
- File mới `Install maya tools by max.bat`: chỉ cài MayaTools (gọi `Install.bat /tools`).
- Test trên thư mục maya giả: 4 option + file mới, mỗi option chỉ đụng đúng phần của nó (backup đúng phần, file riêng của user giữ nguyên), menu chọn 3 chỉ cài prefs, option sai báo lỗi.
### 2026-11-29: Install.bat cho Maya Tools
- `products/Plugins/Maya Tools/Install.bat` (bấm đúp): mirror `MayaTools\` vào `<Documents>\maya\scripts\MayaTools` (xoá file cũ của tool, bỏ `__pycache__`), rồi chép gộp `maya_version\` vào `<maya>\<năm>` của mọi bản Maya (thư mục năm đã có + bản cài trong Program Files). `<maya>` = `MAYA_APP_DIR` nếu có, không thì Documents (cả Documents trên OneDrive). Trước khi thay, `prefs\` và `scripts\` của mỗi bản được chép vào `<năm>\_install_backup\<ngày_giờ>\`. Maya đang mở thì dừng, báo đóng Maya.
- Từ nay sửa tool trong repo (`products/Plugins/Maya Tools`), cài vào Maya bằng Install.bat. Repo được đồng bộ từ Documents trước (Documents mới hơn, repo không có file nào mới hơn; 14 file bố cục cũ của MAX UV Groups bị bỏ).
- Test trên thư mục maya giả: MayaTools 266 file, file cũ bị xoá, userPrefs 2027 được thay, file riêng (icon) giữ nguyên, bản cũ có trong backup, cài vào 2018 / 2022 / 2027.
### 2026-11-29: MAX Collections: các file thành phần chạy riêng trong Script Editor mở tool
- `MAX_CollectionsLib.mel`: nạp các phần (cờ `$gMAX_PartsLoading`) rồi mở tool như launcher (`MAX_CheckUpdateAndStartCMD`: check update 1 lần mỗi phiên, rồi panel) nếu `MAX_ShouldOpenCMD()`: không batch, không đang nạp, không lúc Maya restore panel (panel có sẵn mà `MAXCollectionsUI` chưa định nghĩa trước khi source). Launcher `Max_Collections.mel` chỉ còn source lib; shelf, installer, update vẫn source launcher như cũ.
- 11 file thành phần (UI, Setup / Model / Bake / UV Cmd + UI, ProjUI, UVMaya2018Fix): cuối file tự source lib khi không phải lib đang nạp.
- `_PROJ_Ghost_UI.mel` (đoạn dựng sub tab Ghost Story): chỉ dựng khi `$gMAX_GhostUIBuilding` = 1 (ProjUI bật quanh lệnh source, có `catch`), chạy riêng thì mở tool.
- `MAX_Collections_ProjUI.mel` dòng serverPath: `{MAX_DataValue(...)}` thành gán từng phần tử. Source riêng (trước lib) MEL không biết proc trả 1 chuỗi, báo lỗi lúc dịch.
- Không đổi: nhóm lệnh (Screenshot, SETUP_*, _PROJ_Ghost_CMD...), Theme / Widgets dùng chung, file SYS_* và installer.
- Test mayapy, mỗi file 1 phiên mới: 14/14 file chạy riêng nạp đủ tool (11 proc chính), cờ về 0. Mở panel, check update và restore lúc khởi động chưa thử trong Maya thật.
### 2026-11-29: MAX UV Groups: mọi file chạy riêng trong Script Editor đều mở tool
- Dán bất kỳ file nào của tool vào Script Editor (`.mel` tab MEL, `.py` tab Python) rồi Run, hoặc `source` riêng file đó: tool nạp đủ và mở panel. Quy tắc chung cho mọi tool ghi ở `_RULE-maya-mel.md` §5.3.
- `MAX_UVGroupsLib.mel`: cuối file nạp các phần rồi mở panel nếu `MAXUVG_ShouldOpen()`: không ở batch (mayapy), không lúc đang nạp các phần (`$gMAXUVG_Loading`), không lúc Maya restore panel lúc khởi động (panel có sẵn mà `MAXUVG_UI` chưa định nghĩa trước khi source; chạy cả với uiScript cũ trong prefs). Launcher `MAX_UVGroups.mel` chỉ còn source lib.
- 7 file MEL thành phần: cuối file tự source lib khi không phải lib đang nạp. 11 file Python: khối `if __name__ == "__main__":` (sau `from __future__`) thêm thư mục vào `sys.path` rồi source lib. `max_uvgroups_cmd.py` (plugin) không thêm.
- Test mayapy, mỗi file một phiên mới: 20/20 file chạy riêng đều nạp đủ tool, cờ nạp về 0. Python 2 compile 12 file. Mở panel và restore lúc khởi động chưa thử trong Maya thật.
### 2026-11-29: MAX UV Groups: 2 nút Straighten lặp được, icon
- Nút chữ nhật đổi nhãn thành **"Straighten grid shells (rectangle shape)"** và có icon `MAX_UVGroups/icons/straighten-grid-shell-rectangle.svg`.
- Cả 2 nút Straighten là `iconTextButton -rpt 1`: G lặp lại lệnh vừa bấm, có góc repeat + nền repeatLast như nút của MAX Collections (`MAXUVG_RepeatLookIcon` trong `MAX_UVGroups_UI.mel`, gọi `maxIconTextButton` nếu có).
- Nút any shape cũng có icon: `MAX_UVGroups/icons/straighten-grid-shell-any.svg` (đặt trước chữ như nút chữ nhật).
- Nhãn 2 nút xuống dòng ngay trước dấu ngoặc ("Straighten grid shells" / "(rectangle shape)", "(any shape)"), 2 nút cao 36.
- Kiểm: MEL load, đường dẫn icon tồn tại. Giao diện chưa mở trong Maya.
### 2026-11-29: MAX UV Groups: nút Straighten any shape ít méo hơn
- Nút **Straighten grid shells (any shape)**: dải vuốt thon / cong không giữ được kích thước 3D mọi ô với 1 bề rộng mỗi cột, 1 chiều cao mỗi hàng. Bề rộng / chiều cao giờ khớp trong log space, nửa theo diện tích từng ô, nửa theo kích thước ô (`GRID_FIT_SHAPE = 0.5`), thay vì trung bình độ dài cạnh.
- Unfold 1 chiều + làm thẳng lại vẫn chạy, nhưng từng shell chỉ giữ khi méo diện tích (so với 3D, `_grid_area_error`) thấp hơn lưới thẳng đầu tiên. Với shell vuốt thon, bước này làm méo gấp đôi.
- Nút chữ nhật và bước 5 Auto Unwrap không đổi.
- Test mayapy: shell pPlane1 của user (vuốt thon 2.7 lần, cong): méo diện tích 0.565 → 0.201, tỉ lệ diện tích ô 0.20–1.78 → 0.52–1.37, lưới vẫn thẳng tuyệt đối, không lật. L / bậc thang có tam giác / dải cong / khung có lỗ vẫn thẳng, diện tích giữ. Nút chữ nhật và bước 5 trên 19 mesh: UV giống hệt bản trước. Python 2 compile được.
### 2026-11-29: MAX UV Groups: khung Unwrap, 2 nút Straighten grid shells
- Tab Unwrap có **khung mới "Unwrap"** (thu gọn được, nhớ trạng thái) dưới Auto Unwrap, 2 nút độc lập, mỗi nút 1 bước undo, giữ selection:
  - **Straighten grid shells**: như bước 5 của Auto Unwrap (shell là khung chữ nhật đủ ô tứ giác / tứ giác chia đôi).
  - **Straighten grid shells (any shape)**: lưới vuông hình bất kỳ: L, bậc thang, dải cong, khung có lỗ. Bỏ điều kiện n×m; vẫn đòi mỗi điểm UV một toạ độ lưới, không trùng, không mâu thuẫn (điểm 3 / 5 cạnh, khe trong shell, n-gon thì bỏ qua). Bề rộng cột / chiều cao hàng lấy từ các cạnh thật, giữ diện tích theo các ô thật.
  - Chọn mesh: mọi shell lưới của mesh. Chọn face / UV / edge: chỉ shell chứa chúng. Dòng lệnh báo số shell làm thẳng và số shell bỏ qua.
- Auto Unwrap không đổi (bước 5 vẫn chỉ khung chữ nhật, check box như cũ).
- Test mayapy (UV ban đầu uốn cung + nhiễu): L, bậc thang có ô chia tam giác, dải cong, khung có lỗ: nút any shape làm thẳng tuyệt đối (lệch 0), diện tích giữ, không lật; nút chữ nhật bỏ qua các hình đó; cầu bỏ qua cả 2. Chọn face 1 trong 2 shell: chỉ shell đó. Undo 1 lần về nguyên. Bước 5 Auto Unwrap cũ / mới trên 19 mesh: 94 / 94 shell, UV giống hệt. Python 2 compile được.
### 2026-11-29: MAX UV Groups: bước 4 mới Close slits, bỏ chốt góc 20°
- Lượt may khe tách khỏi bước 3 thành **bước 4 riêng** (`close_slits`): xác định trước các cạnh phải giữ cắt (hard edge, đường giữa 2 shell, trong shell chỉ đủ để shell còn là tấm phẳng), may mọi khe còn lại trong shell (= UV shell > contained edges > sew rồi cắt lại các cạnh giữ), rồi **Unfold lại** các mesh có khe được may. Bỏ chốt góc 20°: chỉ xét hình (không thành ống, không khép kín). May thẳng các khe thay vì sew cả shell rồi cắt lại: kết quả giống hệt nhưng không xáo vị trí các shell khác.
- Auto Unwrap thành **14 bước**: straighten 5, texel 6, orient 7, unstack 8, mirror 9, stack 10-12, block 13-14. Nhãn check box và khung mô tả đánh số lại.
- Test mayapy (bước 1-4): khe cạnh mềm trong shell 118 → 20 (còn lại: đường cắt bắt buộc của cầu / xuyến, khe không có mũi ở BakeSet_4 / 19), shell không phẳng 38 → 38. BakeSet_5 (quai chữ Y trong ảnh) hết khe, méo 0.010 → 0.005; BakeSet_8 0.068 → 0.028, BakeSet_3 / 6 / 16 đỡ méo; BakeSet_7 méo hơn 0.008 → 0.028, BakeSet_13 / 19 nhỉnh hơn chút. Cầu, trụ, hộp, xuyến không đổi. Chạy đủ quy trình MEL 19 mesh không lỗi. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Auto Unwrap may khe cụt trong shell
- **Bước 3 thêm lượt may khe** (`_slit_edges` trong `Unwrap/max_uvgroups_unwrap.py`), sau lượt may theo cây, trước Unfold. Trước đây một đường may bị bỏ vì 2 mảnh đã nối nhau ở chỗ khác có thể chỉ là một khe cụt trong cùng shell (ảnh ống quần): không bao giờ được may.
- May kiểu kéo khoá, từng cạnh từ mũi khe: chỉ may khi 2 bên đã chung đúng 1 đầu và mũi khe không có cạnh hở nào khác, nên shell luôn là tấm phẳng (không chung đầu nào = thành ống, chung cả 2 = khép kín: đều bỏ). Mũi khe vào trong shell thì góc 3D quanh nó phải gần 360°: phần thiếu / thừa cộng dồn dọc khe, quá 20° (`SLIT_CURVE`) thì dừng. Chỉ cạnh mềm; hard edge giữ cắt (cần cho bake). Dòng lệnh báo thêm "N slit edges sewn".
- Test mayapy (bước 1-3 cũ / mới): lưới có khe mềm + khe cứng: khe mềm kín, khe cứng giữ, shell phẳng. Trụ, cầu, hộp, xuyến: không đổi. 19 mesh BakeSet_*_Low: khe cạnh mềm trong shell 102 → 58, mọi shell phẳng như trước; méo ít hơn ở BakeSet_8 (diện tích 0.068 → 0.028), 3, 4, 5; nhỉnh hơn chút ở BakeSet_13 (0.009 → 0.011) và 19 (0.021 → 0.026). Bỏ chốt 20° thì BakeSet_7 méo diện tích 0.008 → 0.028, nên giữ chốt. Python 2 compile được.
### 2026-11-29: MAX UV Groups: chia file vào thư mục theo tab
- `MAX_UVGroups/` giờ có thư mục `Unwrap/`, `Groups/`, `Layout/` (gồm packer raster / tighten / search, choices), `Info/`, `Common/` (shells, write, cmd). Gốc còn `MAX_UVGroups.mel`, `MAX_UVGroupsLib.mel`, `MAX_UVGroups_UI.mel`, `max_uvgroups_core.py`; shelf và nút bên MAX Collections không đổi.
- Tên file giữ nguyên. `max_uvgroups_core.py` thêm các thư mục con vào `sys.path` và biết mỗi module ở thư mục nào (`_FOLDER_OF`); module đang nạp từ chỗ cũ (Maya đang mở lúc đổi) được import mới thay vì reload. `MAXUVG_LoadParts` source MEL theo đường dẫn có thư mục. Xoá `__pycache__` cũ ở gốc.
- Test mayapy 2027: module cũ nạp sẵn từ thư mục phẳng vẫn chuyển sang chỗ mới, mọi proc MEL có đủ, Info / auto_grid / Auto Unwrap 19 mesh chạy, plugin ghi UV nạp từ `Common/`. Update / Backup (`SYS_SafeMirror`, `xcopy /S/E`) copy cả thư mục con. Python 2 compile được.
### 2026-11-29: MAX UV Groups: bỏ Match UV khỏi Auto Unwrap
- **Bỏ bước Match UV** (`match_uvs` và các hàm ghép theo hình, wrapper trong `max_uvgroups_core.py`). Lý do: một lần chạy trên 19 mesh BakeSet_*_Low để lại shell dẹp thành một đường ở các mesh mirror (BakeSet_2 / 7 / 13 / 17, một chiều còn ~1e-7). Khả năng cao là 2 nửa soi gương bị ghép lật qua trục giữa: shell dài, mảnh có bề ngang nhỏ hơn chốt 5% cạnh dài nên lọt chốt, gom về trung bình thì sập thành đường. Chạy lại 3 lần (mayapy và Maya đang mở) không tái hiện được, nên bỏ hẳn cho an toàn.
- Auto Unwrap còn **13 bước**: … 9 Stack similar → 10 Orient lại các shell đã stack → 11 Pack vuông → 12–13 scale chung, xếp block. Check box "Stack similar shells (steps 9-11)" bao 3 bước. Stack similar vẫn chồng trong 1% khung như trước, chỉ không còn gom điểm trùng khít tuyệt đối.
### 2026-11-29: MAX UV Groups: Match UV theo hình, pack vuông lấp chỗ trống
- **Thứ tự mới, 14 bước:** … 7 Unstack → 8 Mirror (dời lên trước: 2 nửa được pack chung, không còn lỗ chỗ nửa âm cũ) → 9 Stack similar (chỉ dời, không pack nữa) → 10 Match UV → 11 Orient lại các shell đã stack → 12 Pack từng mesh vào hình vuông → 13–14 scale chung, xếp block. Check box "Stack similar shells (steps 9-12)" bao cả 4 bước; check box mirror thành step 8.
- **Match UV theo hình** (`match_uvs`): với mỗi chồng, shell được ghép vào shell đầu từng face một (face mồi hiếm nhất, lan qua cạnh chung), chỉ nhận khi phủ trọn shell và mọi cạnh 3D dài bằng nhau (2%); nhiều cách ghép (shell đối xứng) thì lấy cách gần nhất, không xoay. Mỗi bộ điểm tương ứng về vị trí trung bình, chồng trùng khít. Chốt an toàn: điểm ghép cách nhau quá 5% khung shell thì bỏ (hình soi gương bị chồng theo viền, như nắp trên / dưới của trụ, sẽ bị méo nếu gom).
- **Orient lần 2** chỉ trên shell của các chồng (`orient_shells(..., True)`), cả chồng xoay như một.
- **Pack vuông** (`pack_shells` / `_square_pack`, thay `_shelf_pack`): MaxRects, mỗi mảnh vào chỗ trống cao nhất rồi trái nhất (lấp lỗ cạnh / dưới mảnh to), tìm nhị phân cạnh hình vuông nhỏ nhất, mỗi cỡ thử 3 thứ tự (cạnh dài, diện tích, chiều cao). Không xoay, không scale, khe 2%, chồng đi nguyên mảnh.
- Test mayapy: pack 65 / 105 / 145 mảnh (4 mảnh dài to + 1 mảnh vuông to + nhiều mảnh nhỏ): khung vuông nhỏ hơn 15–19%, lấp kín 39 / 44 / 47% → 59 / 68 / 64%, không đè, tối đa 0.7 s. Match: 3 trụ chồng UV, 1 điểm lệch 0.004: trụ giống nhau gom khít, trụ khác hình 3D không gom, nắp chồng khít (1e-8), không điểm nào bị kéo quá 0.0035; orient lần 2 giữ chồng khít. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Auto Unwrap làm thẳng shell lưới
- **Bước 4 mới: Straighten grid shells** (sau Unfold, trước texel), `max_uvgroups_unwrap.py` `straighten_grids`:
  - Nhận diện shell là lưới chữ nhật đủ n×m ô: điểm trong chạm 4 ô, viền 2 ô, 4 góc 1 ô. Một ô là tứ giác, hoặc 2 tam giác của tứ giác bị chia đôi (đường chéo = cạnh đối diện góc 3D lớn nhất, 2 tam giác cùng chọn cạnh đó thì ghép). Còn tam giác lẻ, n-gon, lỗ, điểm 3 / 5 cạnh thì giữ nguyên.
  - Làm thẳng: bề rộng cột / chiều cao hàng = trung bình độ dài cạnh 3D, cạnh lưới theo U / V gần nhất với hướng shell đang nằm, giữ diện tích và tâm.
  - Unfold 1 chiều (`polyOptUvs -optimizeAxis`, lệnh Straighten Shell của Maya cũng dùng) theo cạnh dài của shell, rồi làm thẳng lại (mỗi đường lưới về trung bình các điểm của nó). Shell gần vuông (lệch dưới 25%) làm cả V rồi U. Đường lưới bị lộn thứ tự thì giữ bản làm thẳng lần đầu.
- Check box "Straighten grid shells (step 4)", mặc định bật (`MAXUVG_UnwrapStraight`). Đánh số lại 11 bước: Stack similar thành step 8, mirror step 9. Dòng lệnh báo thêm số shell lưới đã làm thẳng.
- Test mayapy: plane 6×10 uốn cong, plane có 5 ô chia tam giác, trụ hình chai: đều thành lưới thẳng; plane có lỗ, cầu, hộp: bỏ qua. Unfold 1 chiều giảm méo diện tích so với làm thẳng 1 lần (plane 0.015 → 0.010, plane tam giác 0.018 → 0.012). Python 2 compile được.
### 2026-11-29: MAX UV Groups: Stack Similar xong thì pack lại, giữ stack
- **Bước 7 giờ gồm 2 việc:** chồng shell giống nhau (chỉ dời), rồi **pack lại các mảnh của từng mesh**: mỗi chồng là một mảnh không bao giờ bị bung, xếp theo kệ (mảnh cao trước, trái sang phải), không xoay không scale (giữ chiều lên và texel), khe 2%, chọn bề ngang kệ cho khung gần vuông nhất (`_shelf_pack`). Trước đó Stack Similar để lại lỗ trống và chỗ đè, vùng UV nát. Unstack ở bước 6 (của Maya) độc lập với bước này.
- Bỏ tick "Stack similar shells (step 7)" thì bỏ cả chồng lẫn pack.
- **Bỏ check box Orient:** bước 5 luôn chạy.
- Lợi thêm: shell mỗi mesh khít lại nên mesh nhỏ có khung nhỏ, lấy block nhỏ ở bước xếp block.
- Test mayapy: mesh gộp 4 trụ + 4 hộp, 48 shell: chồng còn 6 mảnh, không mảnh nào đè nhau, khung UV của mesh từ 0.86 × 0.89 còn 0.020 × 0.019. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Auto Unwrap xoay shell đúng trục, Stack Similar tự viết
- **Bước 5 mới: Orient shells** (sau texel, trước Unstack: shell xoay xong có thể đè hàng xóm, Unstack dọn). `max_uvgroups_unwrap.py` `orient_shells`:
  - Chạy Orient Shells của Maya trước (lệnh gốc `polyLayoutUV -rotateForBestFit 3`, từng mesh).
  - Kiểm góc gọn nhất: khung của Maya to hơn khung bao nhỏ nhất của shell (rotating calipers, `_min_area_angle`) quá 2% thì dùng góc nhỏ nhất.
  - Chọn chiều lên: xoay thêm 0 / 90 / 180 / 270° cho trục +Y của object (trục riêng của object) chỉ lên +V trong UV; shell nằm ngang (pháp tuyến gần Y) thì +X của object chỉ +U. Hướng 3D sang UV tính bằng least squares từng tam giác, cộng theo diện tích.
  - Check box "Orient shells to axes (step 5)", mặc định bật (`MAXUVG_UnwrapOrient`).
- **Stack Similar tự viết** (bước 7, `stack_similar`): Stack Similar của Maya xoay shell cho khớp (mặt sau hộp bị lật ngược) và không có cờ cấm xoay. Giờ chồng bằng cách chỉ dời: shell cùng số face / UV, cùng khung, mọi điểm trùng (sai số 1% khung) sau khi dời tâm thì chồng. Giữ chiều lên; hình soi gương trái / phải không chồng nhầm. Vẫn chỉ trong từng mesh.
- Đánh số lại: 10 bước. Check box Stack similar thành step 7, mirror step 8. Dòng lệnh báo thêm số shell xoay và số shell chồng.
- Test mayapy: hộp, trụ đứng / nằm / nghiêng: mọi shell đứng có trục lên chỉ +V (90°), nắp hộp X theo +U; trước khi tự viết Stack Similar thì mặt sau hộp bị lật -90°. Mesh 2 trụ + hộp: bật stack 26 shell còn 5 vị trí, tắt 26. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Auto Unwrap thêm Stack Similar, mô tả vào khung thu gọn
- **Bước 6 mới: Stack similar shells**, sau Unstack (Unstack sẽ tách lại nếu đặt trước), trước Mirror (nửa âm chép luôn phần đã stack). Gọi lệnh gốc của Maya `polyUVStackSimilarShells -to <tolerance>` (cái mà menu Stack Similar chạy, tolerance lấy từ option của Maya) **từng mesh một**, để shell của 2 mesh khác nhau không bị chồng lên nhau (bước xếp block đặt cả mesh theo khung của nó).
- **Check box "Stack similar shells (step 6)"** (mặc định bật, optionVar `MAXUVG_UnwrapStack`). Check box mirror đổi tên thành "(step 7)".
- **Danh sách bước vào khung thu gọn "What Auto Unwrap does"** dưới nút Auto Unwrap, mặc định đóng, nhớ đóng / mở (`MAXUVG_UnwrapStepsClosed`). Giờ 9 bước.
- Test mayapy: mesh gộp 2 trụ giống nhau + 1 hộp: bật Stack Similar thì 26 shell chồng còn 5 vị trí, tắt thì 26 vị trí.
### 2026-11-29: MAX UV Groups: Auto Unwrap xếp block theo số mesh rồi tự tăng
- **Bước 7 mới** (`max_uvgroups_unwrap.py` `grid_layout` / `plan_blocks`, thay `MAXUVG_UnwrapGrid` / `MAXUVG_UnwrapBlockCells` của MEL):
  - Lưới 10×10 ô mỗi tile. Block khởi đầu của mesh lớn nhất tính từ số mesh: `k0 = floor(10 / ceil(sqrt(n)))` (100 → 1×1, 25 → 2×2, 9 → 3×3, 4 → 5×5, 1 → 10×10); n block k0 luôn vừa.
  - Mọi mesh một hệ số scale (cùng texel); mỗi mesh lấy block nhỏ nhất vừa nó (1..k ô). Xếp block lớn trước, mỗi block vào ô trống đầu tiên (hàng trên xuống, trái sang phải), block nhỏ lấp khe.
  - k tăng dần (k0 + 1, ...) tới khi không còn vừa tile 0-1 thì giữ k lớn nhất.
  - Hơn 100 mesh: 4 tile U / V 0-2 (0-1 trước), rồi ô mịn hơn (20, 40... mỗi tile).
  - Dòng lệnh báo block cuối, ví dụ "biggest mesh 5x5 of 10 cells per tile".
- Danh sách bước 7–8 trong tab sửa theo.
- Test mayapy: 1 / 4 / 9 / 25 / 100 / 150 / 500 mesh cùng cỡ và lẫn lộn: k khởi đầu đúng bảng, k cuối không tăng thêm được, không block nào chồng; mesh lẫn lộn tăng được (9 mesh 3×3 → 5×5). Chạy thật 9 mesh: không chồng, trong 0-1; texel 3 cỡ cube bằng nhau (6.65 px).
- Ghi nhận: `UVUnstackShells` rải shell của mỗi mesh theo khung gần cố định, nên mesh nhỏ (shell nhỏ) vẫn có khung UV to, shell nằm thưa trong block. Texel vẫn đúng, chỉ tốn chỗ.
### 2026-11-29: MAX UV Groups: Auto Unwrap chồng UV mesh đối xứng (mirror)
- **Bước 6 mới** (sau Unstack, trước scale chung): mesh có 2 nửa soi gương nhau thì nửa âm lấy đúng UV của nửa dương, 2 nửa chồng khít trong UV (một texture cho cả 2 bên; nửa âm tự lật, không cần flip thêm). `max_uvgroups_unwrap.py` `mirror_uvs`.
  - Nhận diện: thử mặt phẳng X / Y / Z qua tâm bbox theo trục của object, rồi theo world. Mỗi vertex phải có vertex soi gương (sai số 0.01% đường chéo bbox), mỗi face phải có face soi gương. Lệch một chút là bỏ qua (không khớp ẩu).
  - Face tự đối xứng nằm vắt giữa (nắp trụ, mặt trên / dưới cube) giữ UV riêng, tách seam khỏi 2 nửa. Face vắt giữa mà không tự đối xứng thì thử mặt phẳng khác.
  - Cắt seam giữa các phần, cho seam nửa âm giống hệt nửa dương (`polyMapCut` / `polyMapSew`), rồi chép toạ độ (ghi qua `apply_uvs`, undo được).
  - Đặt sau Unstack vì `UVUnstackShells` sẽ tách 2 nửa đã chồng; trước scale chung vì scale chung giữ chúng chồng. Qua Layout, Auto Group Overlapping coi 2 nửa là một stack.
  - Dòng lệnh báo mesh nào đã mirror (trục nào), mesh nào bỏ qua và vì sao.
- Danh sách bước trong tab thêm bước 6 (8 bước).
- **Check box "Auto detect mirror meshes (step 6)"** (mặc định bật, nhớ qua optionVar `MAXUVG_UnwrapMirror`): bỏ tick thì bỏ qua bước 6.
- Test mayapy: cube chia đôi, sphere, cylinder đang xoay, cube nguyên: nửa âm chồng khít 100% face-vertex; cube lệch 1 vertex: bỏ qua "not symmetric"; mọi mảnh vẫn phẳng; 1 Ctrl+Z trả lại. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Auto Unwrap may lại soft edge (không thành ống / mặt kín) + Unfold
- **Bước mới sau khi cắt hard edge:** may lại soft edge rồi `u3dUnfold` (tự nạp plugin Unfold3D).
- **Không may hết:** may hết soft edge thì thân trụ thành ống, sphere thành mặt kín, không trải phẳng được. `max_uvgroups_unwrap.py` (`sew_soft`) coi mỗi mảnh UV là một nút, mỗi dãy soft edge liên tiếp nối 2 mảnh là một đường may; duyệt từ dài đến ngắn, chỉ may khi 2 mảnh chưa dính nhau (cây, kiểu Kruskal), đường sẽ khép vòng thì giữ làm seam. Đường may khép kín cả vòng thì chừa cạnh ngắn nhất. May một lần mỗi mesh (`polyMapSewMove`).
- Mesh có lỗ xuyên (donut, quai) vẫn có thể còn mảnh chưa phẳng: tool báo warning tên mesh để cắt tay.
- Danh sách bước trong tab Unwrap thêm bước 3. Dòng lệnh báo số cạnh đã may và số seam giữ lại.
- Test mayapy: thân trụ thành 1 tấm phẳng chừa 1 đường dọc, sphere và cube mềm 1 tấm, cube cứng 6 mảnh, torus báo warning; mọi mảnh khác đều phẳng (Euler 1, 1 viền); Ctrl+Z trả lại. Python 2 compile được.
### 2026-11-29: MAX UV Groups: Unwrap là tab đầu, mọi mesh cùng texel
- **Tab Unwrap lên đầu:** Unwrap · Group & Pin · Layout. Tab nhớ lần cuối được dời theo một lần (`MAXUVG_OptionsV4`), Selection Info hiểu Layout là tab 3.
- **Bỏ 3 ô Texel / Map size / Grid.** Tab chỉ còn đoạn mô tả và nút Auto Unwrap (per mesh).
- **Mọi mesh cùng texel:** `texSetTexelDensity 10 2048` chỉ để mọi shell cùng mật độ, rồi `MAXUVG_UnwrapGrid` scale **một hệ số chung** cho mọi mesh: mesh có cạnh khung UV dài nhất vừa khít khối của nó (chừa 5% mỗi bên), mesh khác nhỏ theo cùng tỉ lệ. Chọn theo cạnh khung (không theo diện tích) để mesh dài mảnh không tràn khối. Cỡ khối và thứ tự tile giữ như cũ. Dòng lệnh báo texel đạt được (px mỗi đơn vị scene ở 2048).
- Chưa test (mày tự test).
### 2026-11-28: MAX UV Groups: tab Unwrap, lệnh Auto Unwrap (per mesh)
- **Tab 3 Unwrap** trong MAX UV Groups (sau Group & Pin / Layout), đúng cấu trúc của tool: `MAX_UVGroups_UnwrapUI.mel` (`MAXUVG_UnwrapTab`) + `MAX_UVGroups_UnwrapCmd.mel` (lệnh `MAXUVG_*Unwrap*`), Lib nạp cả hai. Ô Texel / Map size / Grid gọn 50px, nút xanh như nút Layout, khung nhớ đóng / mở.
- **Auto Unwrap (per mesh)** trên các mesh đang chọn, 1 bước undo:
  1. Automatic Mapping: `polyAutoProjection` từng mesh, thông số mặc định của Maya (6 mặt). Lệnh menu `UVAutomaticProjection` không tạo được projection khi chạy từ script (lỗi ở `performPolyAutoProj.mel` chỗ manip), nên gọi thẳng lệnh gốc.
  2. Cắt UV ở hard edge: chọn mọi edge rồi lọc hard (`polySelectConstraint -m 2 -t 0x8000 -sm 1`), `CutUVs`. Không dùng `SelectEdgeMask` vì nó đổi chế độ chọn của giao diện và báo lỗi khi chạy từ script.
  3. `texSetTexelDensity` (ô Texel, mặc định 10; Map size 2048).
  4. `UVUnstackShells`.
  5. Mỗi mesh một khối ô của lưới (Grid 10 ô mỗi cạnh tile), cỡ khối theo số mesh (`MAXUVG_UnwrapBlockCells`): ≤ 4 mesh 5×5, ≤ 12 4×4, ≤ 16 3×3, nhiều hơn 2×2. Lấp tile 0-1 trước (trái sang phải, hàng trên xuống), rồi tràn sang U 1-2, V 1-2, U 1-2 V 1-2, không quá 2 theo cả U lẫn V; vẫn thiếu chỗ thì khối tự nhỏ lại. Mesh to hơn khối thì thu nhỏ cho vừa (chừa 5% mỗi bên), nhỏ hơn thì giữ cỡ (giữ texel).
  - Test 3 / 10 / 14 / 30 / 120 mesh: cỡ khối đúng bảng, mọi mesh trong 0-2, không mesh nào chồng nhau, tile 0-1 lấp trước; 120 mesh thì khối còn 1/6 tile.
  - Trong lúc chạy, bộ theo dõi selection của panel đứng yên (`$gMAXUVG_Quiet`).
- Lúc đầu tao làm nhầm thành tab của MAX Collections; đã dời hết sang UV Groups, MAX Collections trở lại như trước (không còn file / token màu Unwrap).
- Test mayapy (12 mesh cube / cylinder / sphere): 12/12 nằm trong ô của mình, shell cắt đúng ở hard edge, 1 Ctrl+Z trả lại hết, không lỗi. **Chưa mở tab trên Maya.**
### 2026-11-28: Đặt tên file chung kiểu `<Tool>_<Phần>` cho MAX Collections và MAX UV Groups
- **Đổi tên 19 file, nội dung giữ nguyên** (chỉ sửa chỗ nhắc tên file):
  - MAX Collections: `MAX_CollectionsUI.mel` → `MAX_Collections_UI.mel`; `_SETUP_UI` / `_SETUP_CMD` → `MAX_Collections_SetupUI` / `MAX_Collections_SetupCmd` (tương tự Model, Bake, UV, Proj); `_UV_Maya2018Fix` → `MAX_Collections_UVMaya2018Fix`; `MAX_Theme.mel` → `MAX_Collections_Theme.mel`; `MAX_Widgets.mel/.py` → `MAX_Collections_Widgets.mel/.py` (module Python cũng đổi tên).
  - MAX UV Groups: `MAX_UVGroupsSets/Select/Layout/Info/UI.mel` → `MAX_UVGroups_Sets/Select/Layout/Info/UI.mel`.
  - Giữ tên: launcher (`Max_Collections.mel`, `MAX_UVGroups.mel`) và Lib (`MAX_CollectionsLib.mel`, `MAX_UVGroupsLib.mel`), vì shelf, installer và layout dock Maya đã lưu gọi đúng tên này. Tên proc giữ nguyên (`MAX_ThemeInitCMD`, `MAX_WidgetsLoadCMD`...). Python của UV Groups giữ `max_uvgroups_*.py`.
  - Đã sửa mọi chỗ nạp theo tên: Lib, khung UI, menu chuột phải nút Save & Bakeup, UV Groups (Theme / Widgets), `HowToUseCMD.mel`, `PROJ_GhostStoryPath.mel`, `Screenshot.mel`, `SwapTool.mel`, `AssignTexture.mel`, `Max_ScreenshotSetUpTool.mel`, `craIcons.mel`, README, THEME.md, MEL-RULES.md.
- **Cách nạp giống UV Groups:** `MAX_LoadPartsCMD` giờ nạp mọi phần, cả các file Cmd của tab (trước đây `MAXCollectionsUI` tự nạp lúc dựng panel), fix Maya 2018 ngay sau UVCmd, `_PROJ_Ghost_CMD.mel`. Đã kiểm: các file này chỉ chứa proc, nạp sớm không chạy gì.
- Kiểm trong mayapy 2027 (không ghi cache): cả 2 tool nạp được; mọi proc của bản trước có lại (4 proc `SETUP_*Texture*` nằm trong khối chú thích từ trước, chưa từng chạy); token màu và module `MAX_Collections_Widgets` chạy. Tìm lại cả MayaTools: không còn chỗ nào gọi tên cũ. **Chưa mở panel trên Maya.**
### 2026-11-28: MAX Collections: tách MAX_CollectionsLib.mel theo tab
- **Tách file, chỉ dời code, hành vi giữ nguyên.** `MAX_CollectionsLib.mel` từ 1471 dòng còn 285 dòng; phần giao diện chia ra:
  - `MAX_CollectionsUI.mel`: khung `MAXCollectionsUI` (theme, widgets, source các `_*_CMD.mel`, menu bar, tabLayout chính, thanh Save & Bakeup + bộ nhắc Bakeup).
  - `_SETUP_UI.mel`, `_MODEL_UI.mel`, `_BAKE_UI.mel`, `_UV_UI.mel`, `_PROJ_UI.mel`: mỗi tab một proc (`MAX_SetupTabUI`... `MAX_ProjTabUI`), kèm các proc nạp trạng thái / lệnh riêng của tab đó (`MAX_Load*CMD`, Map size / Texel, `AMAZON_AssignID`, `PROJ_Server*`).
  - Lib còn: start, update, data file, bước load, sub tab, helper đường dẫn / tên, và 1 dòng top-level `MAX_LoadPartsCMD()` source các file trên (thiếu file thì warning).
- **Một tab lỗi không làm sập cả tool:** `MAX_TabUICMD` dựng từng tab trong `catch`, lỗi thì warning tên tab rồi dựng tiếp tab sau, thanh Save và các bước load vẫn chạy. Trước đó chỉ một lỗi ở tab Setup là cả tool không mở.
- Tách bằng script chép nguyên khối dòng: mọi dòng của file cũ nằm đúng một chỗ trong file mới, chỉ bỏ dòng trống và banner `/*SETUP TAB ...*/`. Tên proc, tên control, tên layout giữ y nguyên nên `_*_CMD.mel`, shelf, installer, HowToUse không phải sửa. Update / Backup mirror cả thư mục nên file mới tự đi theo.
- Đã kiểm trong mayapy (Maya 2027 và 2018): source được, đủ 39 proc cũ + 8 proc mới. Cảnh báo "Global variable is already initialized" khi source lần 2 có từ bản cũ (dòng `$gMAX_TextureNameOptVar`). **Chưa mở panel trên Maya.**
### 2026-11-28: MAX UV Groups: Selection Info thành tab con của Layout, + Padding trong Result, Smart hết tự xoay
- **Tab Layout có 2 tab con** dưới nút Layout: **Layout Result** (kết quả, 5 mẫu) và **Selection Info** (tab Info cũ). Panel còn 2 tab chính. Layout xong tự nhảy về Layout Result. Tab con nhớ lần mở cuối, cũng cao 24px. Selection Info chỉ đo theo selection khi đang mở đúng tab con đó.
- **Selection Info có đoạn mô tả** ở đầu (đo shell đang chọn đúng như đang nằm, không xếp lại). Rê chuột lên tên mỗi dòng (cả bên Result) để xem nghĩa (`MAXUVG_RowHelp`).
- **Result và Info cùng thứ tự, cùng cách đo:** Shells, Coverage, **+ Padding**, Gap, Texel. Coverage của Result giờ đo trên UV vừa ghi bằng `max_uvgroups_info.coverage` (phần ô bị phủ, chỗ đè tính 1 lần), nên Result và Info ra cùng số (Colt 357: 64.6% / 76.7% cả hai bên). Số trên ảnh mẫu cũng theo cách đo này khi mẫu được áp. Chọn mẫu khác thì các dòng thay đúng chỗ, giữ thứ tự.
- **Số % của + Padding in đậm màu xanh** của MAX Collections (`MAXUVG_GreenHex`, nhãn HTML).
- **Bỏ thanh thông báo** ở đáy panel. Thông báo in ra dòng lệnh của Maya; lỗi in bằng `warning` (vàng).
- **Ô số gọn:** Shell padding, Tile padding, Layout Time, ô số của Keep parts together rộng cố định 50px (`MAXUVG_FieldRow`). "Keep parts / together" bẻ 2 dòng trong cột chữ, cùng hàng với ô số và thanh trượt (thanh trượt vẫn giãn).
- **Layout Time mặc định 60s** (số đã lưu thì giữ).
- **Sửa mất responsive ở tab Layout** (lỗi của bản này): tab con thiếu `-cr 1` nên đoạn mô tả Selection Info đòi rộng bằng cả câu dài, kéo cả tab Layout rộng ra và hiện thanh cuộn ngang. Giờ tab con co theo panel, chữ dài (mô tả, Warning / Note) chỉ đòi tối thiểu 100px. Đo trên Maya thì thủ phạm chính là hàng Keep parts together: `intSliderGrp` không có nhãn chỉ có 2 cột, nên `-cw3` bị bỏ qua, ô số và thanh trượt về mặc định (80 + 160px) làm hàng rộng 344px. Đổi sang `-cw2 50 60 -adj 2`: trang còn 292px trong vùng 294px.
- **Nút Layout ghi theo Packer** (2 dòng, `MAXUVG_LayoutLabel`): MAX (exact) / MAX (size tiers) ghi "Layout (keeps groups and pins)", Smart / Maya ghi "Layout (keeps groups, not pins)"; tooltip theo. Đã chạy Smart và Maya trên scene Colt 357 thật của mày (4 group, 375 shell, Rotate tắt): cả 4 group giữ nguyên hình (shell lệch nhau 0 px, góc 0), Undo trả UV về đúng. Nên Smart / Maya có giữ group, chỉ không giữ pin. Trước bản sửa xoay, mỗi khối bị xoay riêng nên nhìn như group bị vỡ.
- **2 checkbox Auto select whole Group / Pin và Auto select whole Auto Group Overlapping ra ngoài, phía trên thanh tab** (`MAXUVG_TopCL`), vì chúng có tác dụng ở mọi tab.
- **Số % dưới ảnh mẫu là + Padding** (`_padded` trong choices). Trước đó mẫu đã áp hiện Coverage đo lại, mẫu chưa áp hiện tổng diện tích của bộ xếp, nên #1 69.5% đứng cạnh #3 81.0%. Mẫu chưa áp đo ở chỗ bộ xếp đặt (chưa kéo sát), áp rồi thì đo lại đúng bằng dòng + Padding (thường nhích lên dưới 1%).
- **Bấm lại nút UV Groups thì panel tự dựng lại** (`MAXUVG_Open` xoá panel cũ rồi mở mới, trước chỉ đưa panel cũ ra trước), nên file vừa sửa có hiệu lực ngay. Chữ nút Smart / Maya ghi "NOT pins".
- **Lại mất responsive (do dòng Result / Selection Info):** chữ giá trị không xuống dòng nên câu dài (Outside "375 shells out of the 0-1 tile...") kéo rộng cả tab. Giờ giá trị xuống dòng tối đa 2 hàng (dài hơn 26 ký tự thì hàng cao 30px) và chỉ đòi tối thiểu 60px. Chữ dài hơn bề ngang thật thì tự xuống hàng: `core.fit_rows` hỏi Qt chiều cao chữ cần ở bề ngang hiện tại (`heightForWidth`) rồi đặt lại `text -h` và hàng; một bộ theo dõi Qt đo lại mỗi khi khung đổi bề ngang (kéo panel), làm lúc Maya rảnh. Mọi chữ canh lên trên (Maya mặc định canh giữa theo chiều dọc nên tên dòng và giá trị bị lệch hàng). Áp cho dòng giá trị, Warning / Note và đoạn mô tả Selection Info. Không có PySide thì giữ 1 hàng. Câu rút gọn: Outside "375 shells (not in Coverage)", Gap "click Get", + Padding "(shell 8, tile 4 px)".
- **Ảnh mẫu nhỏ lại** (112px, nút 124 × 136) để panel 300px vẫn hiện 2 cột.
- **Smart / Maya tắt Rotate mà vẫn xoay:** Smart luôn xoay sẵn từng khối theo hình chữ nhật bao nhỏ nhất. Giờ chỉ xoay sẵn khi bật Rotate, và khi tắt thì góc đo được sau `u3dLayout` bị bỏ (`_fit_moves(turn=False)`). Colt 357 có 25 group: trước 192/336 shell bị xoay, giờ 0. Group vẫn giữ đúng hình (lệch 0px) cả trước và sau, nên "không giữ group" chắc là do bị xoay.
- Đã kiểm trong mayapy (Maya 2027) và compile Python 2. **Giao diện chưa kiểm trên Maya.**
### 2026-11-28: MAX UV Groups: tab Info, bố cục hàng kiểu BakeSet, tab cao 24px, nút Layout xanh, đếm giây khi Layout
- **Tab Info** (tab 3, `MAX_UVGroupsInfo.mel` + `max_uvgroups_info.py`): số đo các shell đang chọn, nằm như hiện tại.
  - Chọn object thì đo mọi shell; chọn UV / face / shell thì đo nguyên các shell chạm tới.
  - Các dòng: Shells (số khối, số stack), Coverage (UV shell), + Padding, Gap, Texel, Outside (shell ngoài ô 0-1). Map size và padding lấy từ tab Layout.
  - **Coverage** = phần ô 0-1 bị shell phủ, vẽ trên lưới 2048 (stack và chỗ đè chỉ tính 1 lần), nên có thể thấp hơn số Result khoảng 1%.
  - **+ Padding** = như trên nhưng mỗi shell nở thêm nửa shell padding (hình tròn) và cộng viền tile padding: xếp kín hết mức thì gần 100%.
  - **Update on selection** (mặc định bật): đo lại khi Maya rảnh sau mỗi lần đổi selection, chỉ khi đang mở tab Info. Trên 120 khối thì bỏ Gap (dòng Gap ghi "click Get"). Nút **Get** đo đủ.
  - Colt 357 (375 shell): đo đủ khoảng 0.5s, cập nhật theo selection khoảng 0.25s.
- **Bố cục tab Layout:** mỗi hàng là chữ riêng canh trái, ô nhập / dropdown kéo hết phần giữa, đơn vị ở cuối, mọi hàng cùng cột (`MAXUVG_RowStart` / `MAXUVG_RowEnd`). Dropdown Rotate thẳng cột với các ô trên. "Keep parts together" xuống dòng riêng, thanh trượt kéo hết bề ngang. "Time" thành **Layout Time**, bỏ chữ trong ngoặc (chuyển vào tooltip).
- **Tab cao 24px:** trước đó gọi `maxTabLayout` nhưng không ăn (dò thanh tab theo đúng chữ, `Group && Pin` không khớp). Giờ `core.tab_height` dò theo chữ đã bỏ `&` và dấu cách, chạy lại lúc Maya rảnh nếu thanh tab chưa có.
- **Nút Layout (keep groups) và Get màu xanh** `$gMAX_cGreen` của MAX Collections.
- **Thanh tiến trình đếm giây:** MAX / Smart ghi `53 / 90 s` ở đầu dòng trạng thái (`Progress(..., budget)`).
- Phần tính đã kiểm trong mayapy (Maya 2027), compile Python 2. **Giao diện chưa kiểm trên Maya.**
### 2026-11-28: MAX UV Groups: tách file, xếp nhanh gấp 3–4, bước nhỏ dần, mài mép trên, dòng Texel
- **Tách file**, chỉ dời code, hành vi giữ y hệt:
  - Python: `max_uvgroups_core.py` (cửa cho MEL) cộng `shells`, `write`, `raster`, `tighten`, `search`, `sets`, `choices`, `layout`.
  - MEL: `MAX_UVGroupsLib.mel` (cầu nối + nạp phần) cộng `Sets`, `Select`, `Layout`, `UI`.
  - Core nạp lại mọi file con theo thứ tự khi có file bị sửa.
  - Plugin `maxUVGroupsSetUVs` lấy dữ liệu ở `max_uvgroups_write._PENDING`; vẫn đọc được `core._PENDING` nếu Maya đang giữ plugin bản cũ.
  - Đã chạy lại mọi test cũ: kết quả giống hệt (coverage, pin, group, undo, 5 mẫu).
- **Nhanh hơn, cho kết quả giống hệt** (đã so mask và chỗ đặt của bản cũ):
  - Vẽ cả loạt tam giác một lúc (`_raster`).
  - Lưu hình đã vẽ trên khối theo cỡ (`_mask_of`), vì nhiều lượt thử cùng một cỡ.
  - Bảng cộng dồn chỉ cập nhật phần khối vừa đặt (`_Atlas.put`).
  - Một lượt (Colt 357, không xoay): 2.8s → 0.6–0.8s. Trong 30s chạy khoảng 130–250 lượt (trước khoảng 20).
- **Bước tăng nhỏ dần:** thất bại 20 lần liền thì thử +0.5%, 50 lần liền thì +0.25% (`STEPS`).
- **Mài mép trên** (`_polish`):
  - Thất bại 30 lần liền thì giữ phần dưới, chỉ thử lại thứ tự các khối nhô ở dải 20% trên cùng, kể cả best fit (`_place_best_fit`).
  - Tối đa 4s, hoặc 13% Time. Thường trượt sát (513/512 hàng), lâu lâu mới ăn.
- **Đo Colt 357** (336 shell trong ô 0-1, map 2048, 30s, 3 seed):
  - Coverage 65.9% → 67.5–68.1%.
  - Mép trên trống trung bình 101–196 px → 56–156 px.
  - Đủ 5 mẫu.
  - UV tay vẫn hơn: 78.5%, trống 11 px.
- **Dòng Texel** trong Result (và khi đổi mẫu): texel trung bình của các shell vừa xếp, ví dụ `69.22 px/cm (6922 px/m)` (theo cm nội bộ của Maya).
- **Phương án "scale texel lên xuống cho vừa ô":** chính là bước Scale search đang có (chia đôi tới khi 2 mức cách nhau 0.4%). Phần trống trên là do cách đặt khối ở mức texel đó, nên công sức dồn vào cách đặt.
- Đã kiểm trong mayapy (Maya 2027) và compile Python 2. **Panel chưa kiểm trên Maya.**

### 2026-11-28: MAX UV Groups: phẳng mép trên, 5 mẫu để chọn, Keep parts together, size tiers, Layout theo vùng chọn
- **Mép trên phẳng hơn:**
  - Đột biến mới (`_mutate`): sau mỗi lần xếp vừa, các khối nhô vào dải 12% trên cùng được đưa lên sớm hơn trong thứ tự đặt, rồi thử lại lớn hơn 1.2%. 30% số lượt có tráo ngẫu nhiên vài khối kề nhau để không bị kẹt.
  - Đo trên Colt 357 (336 shell trong ô 0-1, map 2048, 30s): coverage 62.8% → 65.9%, mép trên trung bình trống 196 px → 128 px.
  - UV tay: 78.5%, trống 11 px.
- **Giữ 5 mẫu để chọn:**
  - Các lần xếp vừa được giữ lại (`ctx.pool`, `_choices`): khác nhau thật, kém mẫu tốt nhất không quá 5% coverage.
  - 15% thời gian cuối tìm thêm mẫu ở cỡ nhỏ hơn 1.5% nếu chưa đủ 5. Colt 30s ra 3 mẫu; tăng Time thì ra nhiều hơn.
  - Khung Result có hình thu nhỏ 128 px của từng mẫu, mỗi mesh một màu (Qt, lưu PNG vào thư mục temp của Maya).
  - Click một hình là áp mẫu đó (`apply_choice`): 1 bước undo, mẫu đang dùng sáng lên. Chỉ mẫu #1 được kéo sát ngay; mẫu khác kéo sát lúc được chọn (khoảng 3s).
  - Mẫu chỉ sống tới lần Layout sau hoặc khi tắt Maya. Nếu UV của mesh đổi số lượng thì báo phải Layout lại.
- **Keep parts together** (thanh trượt 0–100%, optionVar `MAXUVG_KeepParts`, mặc định 0):
  - Chỉ dùng cho bộ MAX. Shell cùng mesh được đặt gần nhau: xét mọi chỗ trống, chấm điểm theo độ cao + khoảng cách tới cụm cùng mesh (`Atlas.find_near`).
  - Không gộp thành group, shell khác vẫn chen vào được.
  - Colt 357: độ tản của shell cùng mesh 647 px → 447 px ở 50% (UV tay 427 px). Coverage 65.9% (0%) → 62.4% (50%) → 61.2% (100%).
- **Packer "MAX (size tiers)":**
  - Chia khối theo cỡ trên map 2048, ô 8×8 px:
    - Lớn > 512 ô (> 0.78% ô 0-1).
    - Trung 16–512 ô.
    - Nhỏ 4–16 ô.
    - Siêu nhỏ ≤ 4 ô (≤ 0.0061%).
  - Tính theo % nên áp được cho mọi map size.
  - Thứ tự đặt luôn theo tầng, đột biến không cho khối rời tầng của nó. Dòng Result ghi số khối mỗi tầng.
  - Colt 357: lớn 15 khối (62.7% diện tích), trung 124 (34.8%), nhỏ 99 (2.0%), siêu nhỏ 57 (0.4%). Đo được 62.8% so với 65.9% của MAX (exact), vì khối trung cần chen giữa các khối lớn.
  - Menu Packer: MAX (exact), MAX (size tiers), Smart, Maya. Lựa chọn đã lưu được dời đúng 1 lần (`MAXUVG_OptionsV3`).
- **Layout theo vùng chọn:** chọn UV / face / shell thì chỉ các khối đó được xếp (kèm cả group / chồng của chúng); chọn cả object thì xếp hết như trước. Shell không chọn đứng yên. Pin của mesh luôn được tính để tránh. Colt 357: chọn shell trong ô 0-1 thì 39 bản copy ở U 1–2 (1017 UV) không đổi chỗ.
- Đổi tên: khung "Auto group" → **Auto Group Overlapping**, checkbox → **Auto select whole Auto Group Overlapping**.
- Đã kiểm trong mayapy (Maya 2027) + compile Python 2: các case cũ (pin, group, chồng, 0 overlap, khe 8.0 / 2.0 px), Lock pins, Layout theo vùng chọn, 5 mẫu, áp mẫu + Ctrl+Z, Keep parts 50%, size tiers. **Panel (hình thu nhỏ, thanh trượt) chưa kiểm trên Maya.**

### 2026-11-28: MAX UV Groups: Auto select whole Auto Group, Lock pins, undo khi tự chọn
- Checkbox **Auto select whole Auto Group** (mặc định bật, optionVar `MAXUVG_AutoSelectStack`):
  - Chọn 1 shell trong chồng shell đè nhau thì chọn cả chồng, kể cả chồng nằm trên nhiều mesh đang hiện trong UV Editor (hilite). Bỏ chọn 1 shell thì bỏ cả chồng.
  - Checkbox mờ đi khi "Overlapping shells move as one block" tắt.
  - Kết quả dò chồng được lưu theo mesh (`_stack_index`), chỉ dò lại khi UV đổi.
  - Group và chồng nối với nhau thành đúng khối mà Layout giữ chung. Pin chỉ mở rộng cho shell chọn bằng tay.
- Đổi chữ checkbox thành **Auto select whole Group / Pin**. Khung "Pins (MAX packer)" đổi thành **Pins** (ý "chỉ bộ MAX giữ pin" chuyển vào chú thích).
- Checkbox **Lock pins** trong khung Pins (mặc định tắt, optionVar `MAXUVG_LockPins`):
  - Khi bật, click / kéo khung / chọn hết trong viewport hay UV Editor đều bỏ qua shell đã pin, nên không chọn được và không Move được.
  - Chọn từ danh sách pin (hoặc nút Select overlapping shells) thì vẫn được, Shift+click thêm shell khác vẫn giữ pin.
  - Lệnh Maya chạy trên cả object vẫn dời được pin.
- **Sửa lỗi:** lần chọn tự động của panel bị ghi vào undo, nên Ctrl+Z quay về 1 shell rồi panel lại chọn cả group, không lùi qua được. Giờ lần chọn đó chạy với `undoInfo -stateWithoutFlush 0`, Ctrl+Z lùi đúng về trước lần click.
- Đã kiểm trong mayapy (Maya 2027) và compile Python 2: chồng trên 2 mesh, khối group + chồng, Lock pins (click, kéo khung, chọn từ danh sách + Shift), Ctrl+Z. **Panel và scriptJob chưa kiểm trên Maya.**

### 2026-11-28: MAX UV Groups: 1 shell chỉ ở 1 group / pin, chọn cả group, khung Result, repeat last
- **Mỗi UV shell chỉ nằm trong 1 group và 1 pin** (`assign_shells` trong core):
  - New / Add / Remove luôn lấy cả shell của vùng chọn, chọn 1 UV cũng tính cả shell.
  - Shell đang ở group khác thì tự chuyển sang, status báo ví dụ `Created Group_02 (3 shells). Moved from Group_01 (1).`
  - Group / pin bị rút hết shell thì tự xoá, nên bỏ nút **Clean**.
  - Mỗi thao tác là 1 bước undo.
  - Trước đây set lưu theo face: shell nằm một phần ở 2 group thì lúc Layout 2 group bị gộp âm thầm.
  - Scene cũ lỡ trùng thì dòng danh sách ghi `(3 shells, 1 also in Group_01)`, Result của Layout cảnh báo các group bị xếp thành 1 khối.
- **Chọn theo group:**
  - scriptJob `SelectionChanged` chạy khi panel mở.
  - Chọn một shell thì dòng group / pin chứa nó sáng lên.
  - Có checkbox **Auto select whole group / pin** (mặc định bật, optionVar `MAXUVG_AutoSelect`): chọn 1 shell thì chọn cả group, bỏ chọn 1 shell thì bỏ cả group. Chỉ mở rộng 1 lớp, không kéo dây chuyền sang group khác.
  - Click ra chỗ trống thì danh sách bỏ chọn.
  - Muốn Remove từng shell thì tắt checkbox này.
  - Add / Rename dùng dòng mày click cuối cùng khi có nhiều dòng đang sáng.
- **Danh sách tự cập nhật:** mở / tạo file mới (`SceneOpened` / `NewSceneOpened`: đổi tên set cũ, xoá set rỗng), Undo / Redo (chỉ đếm lại, không xoá gì để giữ chuỗi redo), đổi tab, sau Layout. Bỏ nút **Refresh**. Trước đây mở file khác thì danh sách vẫn hiện set của file cũ.
- **New group / New pin có repeat last:** lặp lại bằng phím G. Nút có icon góc repeat-last và nền #505050 như MAX Collections (`MAXUVG_RepeatLook`, cần MAX Widgets).
- **Select UV as** và checkbox Auto select chuyển vào đầu tab **Group & Pin**.
- **Khung Result** dưới nút Layout trong tab Layout: mỗi thông tin một dòng (Shells, Coverage, Gap, Time, Pinned; Warning / Note / Error xuống dòng riêng). Giữ tới lần Layout sau, kể cả khi dựng lại panel. `run_layout` giờ trả từng dòng `Nhãn<TAB>giá trị`. Status dưới đáy chỉ còn báo ngắn.
- Core thêm `refresh()` (đếm + bảng tra face → set), `on_selection()`, `assign_shells()`; `set_stats` giữ cho script cũ.
- Đã kiểm trong mayapy (Maya 2027) và compile Python 2: chuyển shell, xoá set rỗng, undo 1 bước, chọn / bỏ chọn cả group, dòng Result. **Panel, scriptJob, phím G chưa kiểm trên Maya** (mayapy không có giao diện).

### 2026-11-28: MAX UV Groups: khe đúng bằng Shell padding, bỏ Quality, 2 header trong tab Layout
- **Sửa lỗi bộ xếp MAX:** mask chỉ nở theo 4 hướng (hình chữ thập), góc chéo không được nở, nên 2 shell đặt chéo nhau có khe chỉ khoảng 5px dù padding 8px. Giờ nở hình vuông (`_dilate`).
- **Kéo sát bằng hình học thật** (`tighten()` trong `max_uvgroups_raster.py`):
  - Lưới làm tròn mép shell ra nguyên ô nên khe thực tế bị dư (8px thành 8–16px).
  - Sau khi xếp trên lưới, mỗi khối trượt xuống rồi sang trái theo viền thật, cho tới khi cách hàng xóm (hoặc mép tile) đúng bằng padding.
  - Không có pin thì phóng to cả bố cục vào chỗ trống vừa dư ra, rồi kéo sát lại.
  - Dòng kết quả báo `Gap min / typical` (`gap_stats`).
  - Đo trên Colt (375 shell, map 2048, padding 8, 30s): trước là khe min 5.2px, typical 8.5px, coverage 78.6%; giờ là khe min 8.0px, typical 8.0px, coverage 77.6–79.5%, 0 overlap. Map 512 / 1024 / 4096 ra đúng 2 / 4 / 16px.
- **Bỏ ô Quality:**
  - Lưới tự chọn bằng `auto_grid()`: ô không nhỏ hơn 1px, padding chia ô ra số chẵn, khoảng 512 ô và không quá 1024.
  - Map 4096/16, 2048/8, 1024/4, 512/2 đều ra lưới 512. Padding 6 trên map 2048 ra lưới 683.
  - Lý do: đã đo lưới 1024 trên map 2048, mỗi lượt chậm khoảng 3 lần, 30s chỉ được 72–75% coverage; khe thì như nhau vì bước kéo sát đã lo.
  - Lưới trên 512 thì tìm thô trên 512 trước (`ROUGH_SHARE` 40% thời gian), rồi tinh chỉnh. Kết quả tinh chỉnh chỉ được giữ khi lớn hơn bản thô.
  - Packer Maya dùng `-res 512`.
- **Thời gian:** lượt bị cắt vì hết giờ không còn bị tính là "scale quá to" (trước đó làm lệch phép tìm scale).
- **Coverage:** đếm lại đúng. Shell chồng trùng được lọc theo UV cũ; lọc theo UV mới thì làm tròn có thể tách bản sao, làm coverage tăng ảo.
- **Panel:**
  - Danh sách chỉ ghi số shell: `Group_01  (3 shells)`.
  - Min width 300 (`-mcw 290`).
  - Rotate và Scale mặc định off. Tab Layout chia 2 khung thu gọn được:
    - **Map settings:** Map size, Shell padding, Tile padding.
    - **Layout settings:** Packer, Time, Rotate, Scale.
  - Nút Layout nằm ngoài 2 khung.
  - Đổi Map size thì Shell padding = 1/256, Tile padding = 1/512 của map (sửa tay được).
  - Lần đầu mở panel, optionVar cũ Rotate / Scale / Padding / Margin / Quality được xoá 1 lần (`MAXUVG_OptionsV2`).
- Đã kiểm trong mayapy (Maya 2027): pin đứng yên, group và chồng shell không tách, 0 overlap; compile Python 2 (Maya 2018). **Panel chưa kiểm trên Maya.**

### 2026-11-28: MAX UV Groups giãn theo bề ngang panel
- Panel dựng lại theo kiểu MAX Collections: `formLayout` phủ kín panel, trên cùng hàng Select UV as, giữa là `tabLayout -scr 1 -cr 1 -mcw 250` (mỗi trang rộng bằng panel, mỗi tab tự cuộn khi panel thấp), dưới cùng dòng báo kết quả. Trước đó `tabLayout` thường nằm trong `scrollLayout` nên trang tab không giãn. Chưa kiểm trên Maya.

### 2026-11-28: MAX UV Groups: nút "Select UV as", tên Group_01 / Pin_01, khung thu gọn
- Trên cùng panel có **Select UV as [UV Shell]**: bấm để đổi qua lại **UV Shell** (mặc định) / **UV Vertices** (optionVar `MAXUVG_SelectAs`). Áp cho click group, click pin và nút chọn shell chồng nhau (auto group, trước đây luôn chọn UV vertices). Bấm đổi chế độ thì vùng đang chọn cũng đổi theo.
- Tên mới: `Group_01`, `Pin_01` (bỏ `UVG_` / `UVP_`). Tool tìm set qua set gốc `MAX_UVGroups` / `MAX_UVPinned`, nên đổi tên thoải mái. Mở panel: set cũ tự đổi tên (`UVG_Group03` → `Group_03`, `UVG_Wheel` → `Wheel`, `UVP_Pin01` → `Pin_01`) nếu tên mới chưa có. Rename không còn tự thêm tiền tố.
- Groups, Pins, Auto group là khung thu gọn được, nhớ trạng thái (optionVar `MAXUVG_Frame_group` / `_pin` / `_auto`).
- Đã kiểm trong mayapy: đổi tên set cũ, tạo Group_01 / Pin_02, chế độ chọn mặc định. Panel chưa kiểm trên Maya.
### 2026-11-28: MAX UV Groups: 2 tab con, danh sách pin, đếm shell / UV / face, chọn theo UV Shell
- Panel chia 2 tab con (nhớ tab mở lần trước, optionVar `MAXUVG_Tab`, thanh tab cao 24): **Group & Pin** (Groups, Pins, Auto group) và **Layout** (Packer, Time, xoay, scale, padding, map size, quality, nút Layout). Dòng báo kết quả nằm dưới 2 tab.
- **Pin thành danh sách** như group: mỗi pin là set `UVP_*` dưới `MAX_UVPinned`, nút New pin / Add / Remove / Rename / Unpin / Clean. Pin bản đầu (face nằm thẳng trong `MAX_UVPinned`) tự chuyển vào `UVP_Pin01` khi mở panel. Một face thuộc một pin; pin và group độc lập.
- Danh sách ghi `tên  (3 shells, 120 UVs, 60 faces)`, đếm trên **cả shell** mà set chạm tới (`max_uvgroups_core.set_stats`). Dòng nối với set bằng `textScrollList -uniqueTag`, nên đổi chữ hiển thị không ảnh hưởng.
- Click group / pin: chọn ở chế độ **UV Shell** (`ConvertSelectionToUVShell`), Maya cũ thì chọn UV của cả shell như trước.
- Code: các thao tác group / pin dùng chung proc theo `$kind` ("group" / "pin"); tên cũ (`MAXUVG_NewGroup`, `MAXUVG_Groups`...) vẫn gọi được.
- Đã kiểm trong mayapy: chuyển pin cũ, tạo group / pin, đếm. **Chưa kiểm panel trên Maya** (commandPort đã đóng sau lần Maya crash).
> Ghi chú: các mục dưới (từ "MAX Widgets" tới "MAX UV Groups: màu shell") được viết bù ngày 27/11/2026. Lúc làm, script chèn của AI tìm `## [Unreleased]` theo kiểu xuống dòng CRLF trong khi file này dùng LF, nên các mục đó đã không được ghi dù báo là đã ghi.

### 2026-11-27 (khuya): MAX UV Groups: nhãn padding; thử tô màu shell (đã gỡ)
- **Gỡ bỏ tô màu shell** (theo user): bản ảnh 256 px tự ghi PNG chạy không crash, nhưng nó chỉ là texture nằm sau UV (không đi theo shell khi kéo, che texture thật). UV Editor không có cách tô màu riêng từng shell; UVPackmaster vẽ được số / màu lên shell vì là plugin C++ dùng `MPxTexContext::drawFeedback` (Python API 1.0 không có hàm này, API 2.0 không có lớp này). Đã xoá `paint_colors` / `show_colors` / `hide_colors` / `_write_png` và checkbox. Có thể xoá cờ thử bằng `optionVar -rm MAXUVG_ColorsUnsafe;`.
- Nhãn panel: **Shell padding** (khoảng cách giữa các shell) và **Tile padding** (khoảng cách tới mép ô 0-1), đơn vị px theo Map size.
- Checkbox **Show colours in UV Editor** + Refresh: shell group tay màu cam (cOrange), shell chồng nhau màu cyan (cCyan), shell ghim màu đỏ (cRed), shell thường không tô. Tool vẽ PNG trong suốt bằng Qt rồi nạp vào UV Editor bằng `textureWindow -loadImage` (không đụng material); tên file mới mỗi lần (UV Editor cache theo đường dẫn). Tự vẽ lại sau New group / Add / Remove / Ungroup / Pin / Unpin / Layout. Tắt: về texture đang xem trước đó, xoá PNG tạm.
- **Crash khi bật (Maya 2027, 2 lần):** access violation trong `OpenColorIOMaya_2_5.dll` (đọc từ `%TEMP%\MayaCrashLog*.dmp`) lúc UV Editor quản lý màu ảnh 2048 px vừa nạp. Thử tắt quản lý màu của ảnh UV Editor (`textureWindow -cmEnabled 0`), ảnh 1024 px, bỏ chunk pHYs: **vẫn crash lần 3, cùng chỗ** (23:43). Tính năng **tạm khoá**: checkbox mờ, chỉ chạy khi optionVar `MAXUVG_ColorsUnsafe` = 1 (để test trong scene bỏ đi). Bản thử tiếp theo làm giống hệt ảnh thử 64 px không crash: ảnh 256 px, PNG tự ghi (chỉ IHDR / IDAT / IEND, Qt chỉ vẽ), chỉ gọi `-loadImage`, bỏ lệnh `-imageDisplay` / `-cmEnabled`.

### 2026-11-27 (khuya): MAX UV Groups: bộ xếp MAX / Smart, ghim, thanh tiến trình
- Panel thêm **Packer** (`MAX (exact)` mặc định / `Smart (Maya + search)` / `Maya`), ô **Time** (giây, mặc định 30), nút **Pin / Unpin / Select pinned** (set `MAX_UVPinned`).
- **MAX (exact)** = `max_uvgroups_raster.py` (numpy, Maya 2022+; không có numpy thì tự dùng Smart): mỗi khối vẽ thành lưới ô đúng hình (có lỗ, chỗ lõm), nới nửa padding; khối to trước, thử 0/90° (khối lõm thêm 180/270°), đặt chỗ trống thấp nhất; tìm scale chung lớn nhất (chia đôi) rồi xáo thứ tự ("mutations") trong thời gian còn lại; ghim vẽ sẵn vào lưới. Kiểm chỗ trống bằng numpy (integral image + dải ngang của khối, mọi ứng viên cùng lúc). Quality = độ mịn lưới (128→384, 256→512 mặc định, 512→768, 1024→1024 ô).
- **Smart**: khối xoay trước theo hình chữ nhật bao nhỏ nhất (rotating calipers), chạy `u3dLayout` nhiều lượt trong quỹ thời gian (ước trước thời gian từng lượt), giữ lượt phủ cao nhất.
- Thanh tiến trình thật (`progressWindow`), Esc dừng và giữ kết quả tốt nhất; panel báo độ phủ % và thời gian.
- Đo trên dữ liệu Colt (375 shell, map 2048, padding/margin 8px): Maya mặc định 61.6%; Maya chỉnh cao nhất 64.8% (23.6s); Smart 64.5%; MAX 67.2% (30s), 0 khối đè. Trên Maya user: 0 đè, ghim đứng yên, đúng quỹ thời gian.

### 2026-11-27 (khuya): Tool mới MAX UV Groups
- Thư mục `MayaTools/MAX_UVGroups/`: `MAX_UVGroups.mel` (launcher), `MAX_UVGroupsLib.mel` (UI dock được `MAX_UVGroupsWS`, group, optionVar `MAXUVG_*`), `max_uvgroups_core.py` (tính toán, Python 2 và 3), `max_uvgroups_cmd.py` (plugin lệnh có undo `maxUVGroupsSetUVs`). Mở từ nút **UV Groups** trong MAX Collections > UV > Tools.
- Group = objectSet `UVG_*` chứa face dưới set `MAX_UVGroups` (theo face, không theo id shell). Auto group: shell đè nhau thật (kiểm tam giác, chạm cạnh không tính) đi chung.
- Layout giữ group: mỗi khối chép đúng hình vào mesh tạm, nối shell bằng cầu mỏng cho `u3dLayout` coi là một shell, shell chồng khít chỉ giữ một bản; đo phép dời / xoay / scale rồi áp lên UV thật trong một bước undo. Xếp xong tự kiểm đè nhau, khối lỗi xếp lại bằng bao lồi (tối đa 3 lượt) — sửa sau khi test trên file Colt của user thấy 24 cặp đè và lỗi tích dần.
- Ghi UV: mesh có history dùng một `polyTweakUV` mỗi mesh, mesh không history dùng `setUVs` qua plugin có undo. Lỗi đã sửa khi test: `-ls 1` làm UV lố khung; `-res 4096` (độ phân giải lưới tính, không phải map size) làm 640 shell mất 160s; Maya dùng lại `polyTweakUV` có sẵn nên phải lấy node phía trên shape.

### 2026-11-27 (khuya): craIcons có tìm kiếm và nhóm
- `ToolsAroundTheWorld/craIcons.mel` (Carlos Rico, MIT, giữ ghi công) v1.2.0: ô Search (nhiều từ phải khớp đủ), menu 11 nhóm đoán theo tên (`craIconsGroupRules`), nạp icon một lần rồi chỉ dựng lại lưới, ô "Selected" để copy tên, cửa sổ đổi kích thước được (dựng lại lưới khi số cột đổi, `scrollLayout -resizeCommand`), hiện hết icon (`craIconsShowLimit` 100000), nền lưới tối `bgSecondary`.
- Lỗi đã sửa: lưới `formLayout` 600 nút làm Maya treo (mỗi lệnh attach xếp lại cả form) → `gridLayout`; `tokenize (tolower(`textField -q ...`))` báo "Invalid call to tolower" → tách từng bước.

### 2026-11-27 (khuya): Tab Bake về 3 nhóm thu gọn
- Bỏ 2 tab con. Tab Bake: 3 `frameLayout -cll 1` Tools / LNB (Lan Ngo Bake) / LODs, header `headerBake`, nhớ đóng / mở qua optionVar `MAX_BakeCollapsed_*`.

### 2026-11-27 (khuya): Màu tab, dải màu đầu tab, tab cao hơn
- Tô màu chữ thanh tab bằng Qt (`setTabTextColor`): style sheet của Maya giành lại khi Maya có focus; vạch tự vẽ trên thanh tab không hiện; `tabLayout -bgc` tô cả nội dung → bỏ cả 3 cách.
- Thay bằng dải màu 3px đầu mỗi tab chính (Setup bgSecondary, Model cOrange, Bake cRedOrange, UV cGreen, Proj cPurple): thử `canvas` + `maxCanvas`, rồi thanh dọc bên trái (bỏ), cuối cùng `maxColumnLayout -topStrip`: dải vẽ trên vùng cuộn của tab nên dính trên cùng khi cuộn, đầu tab chừa 13px.
- `maxTabLayout -tabHeight 24` cho thanh tab chính và mọi tab con (style sheet riêng của thanh tab).
- Bake: checkbox "Combine Objects when create Bakeset" lên trên vạch ngăn, bỏ nền.

### 2026-11-27 (khuya): Nhắc Save & Bakeup đếm từ lần bakeup đầu
- Mở tool / mở scene: nút thường, chưa đếm. Đếm từ lần Save & Bakeup thành công đầu tiên (Ctrl+S không tính). Mỗi 10 phút: nền cRed, chữ trắng (`maxIconTextButton -textColor white`), nhãn "Not saved for 10 / 20 ... min". Vẫn chỉ kiểm khi đổi vùng chọn.

### 2026-11-27 (khuya): Vạch ngăn 20px, cỡ tối thiểu panel, Tools icon dọc
- Mọi `separator -style "in"` trong panel: `-h 20`. Thêm vạch giữa hàng Unhide…Freeze và Combine, tách Freeze T/R/S thành form riêng để có vạch giữa Clone và Freeze Translate.
- `workspaceControl`: min 330×600, mở lần đầu 330×600.
- Model > Tools: 26 nút `iconAndTextVertical`, cao 70, ô lưới tối thiểu 72px.

### 2026-11-27 (khuya): Nút Repeat Last: icon góc, nền
- Góc nút lặp: tam giác → icon `MayaTools/icons/repeat-last.svg` 10px (`-cornerIcon`), cuối cùng ở góc **dưới trái**. Góc từng nằm sai chỗ vì Maya giữ module Python cũ: `maxWidgetsPython` giờ tự reload khi file .py đổi.
- Nền nút lặp: bỏ hẳn rồi khôi phục #505050 (`repeatLast`); `maxMarkRepeatButtons` tô nền qua `maxIconTextButton -bgColor`; Screenshot / SwapTool / How to use gắn lại nền.

### 2026-11-27 (khuya): Sửa lỗi objectTypeUI, nhóm Ari Tools thu gọn
- `maxMarkRepeatButtons` gọi `objectTypeUI` trên đường dẫn layout dài → lỗi, chặn `MAXCollectionsLoadCMD`. Giờ kiểm bằng `iconTextButton -exists`, lời gọi bọc `catch`.
- Freeze T/R/S icon trái chữ phải; Setup > Start bỏ 3 vạch giữa header; Model > Tools có frame thu gọn **Ari Tools (cgjishu)** (optionVar `MAX_ToolsAriCollapsed`).

### 2026-11-27 (khuya): MAX Widgets
- File mới `MAX_Collections/MAX_Widgets.mel` + `MAX_Widgets.py` (đổi tên từ `MAX_Responsive.py`): widget riêng tên `max<LệnhMaya>`, control tạo bằng lệnh gốc rồi proc max thêm tính năng (`maxIconTextButton`, `maxButton`, `maxFormLayout`, `maxTabLayout`, `maxColumnLayout`, `maxCanvas`, `maxMarkRepeatButtons`). `MAX_EqualColumnsCMD` / `MAX_ResponsiveGridCMD` vẫn gọi được.
### 2026-11-27 (khuya): Separator cao 10px, icon SVG
- Mọi `separator -style "in"` trong panel MAX Collections (`MAX_CollectionsLib.mel`, `_PROJ_Ghost_UI.mel`) giờ là `-h 10` (trước lẫn lộn mặc định, 1 và 15px).
- 4 nút đầu tab Model dùng icon vector mới trong `MayaTools/icons/`: `unhide-all.svg`, `delete-history.svg`, `optimize-screen-size.svg`, `freeze-transformations.svg` (viewBox 48×32, bằng PNG cũ).
- Shelf `Max_Model`: Unhide All, Optimize Scene Size, Freeze Transformations cũng đổi sang SVG đó. Nút Non-Deformer History giữ icon cũ vì là lệnh khác.
- PNG cũ vẫn để nguyên trong thư mục, chưa xoá.
- 4 nút đó đổi từ chỉ icon sang icon + chữ bên dưới (`iconAndTextVertical`, cao 56): Unhide All, Del History, Optimize, Freeze.
- Freeze Translate / Rotate / Scale: `button` → `iconTextButton` icon + chữ dưới (`freeze-translate.svg`, `freeze-rotate.svg`, `freeze-scale.svg`), cao 56, `-rpt 1` + màu `repeatLast` (bấm G để lặp).
- Token `repeatLast` #999999 → #505050: sáng hơn nền panel #444, tối hơn nút thường #5d5d5d, đỡ chói.

### 2026-11-27 (khuya): Lưới Tools tự làm, Misc Actions, màu header theo tab, divider
- **Ô trống ở Model > Tools:** không phải nút dư. `gridLayout -columnsResizable` sau khi tự đổi số cột thì không vẽ hàng cuối (Screenshot, Assign Textures ở nhóm 1, Sort Outliner ở nhóm 3). Bỏ `gridLayout`:
  - Mỗi nhóm là một `formLayout`, xếp bằng `MAX_EqualColumnsCMD` như các hàng chia đều khác: nút giãn đều, khe 1px.
  - Proc mới `MAX_ResponsiveGridCMD($form, $cell, $columns)`: xếp trước 3 cột, rồi nhờ file mới `MAX_Responsive.py` theo dõi sự kiện resize của form (bộ lọc Qt, con của widget nên tự mất khi đóng UI, không scriptJob). Số cột = bề ngang / 88, chỉ xếp lại khi số cột đổi. Python lỗi thì lưới giữ 3 cột và in warning.
- **Misc Actions:**
  - Moving Zero / Duplicate Special và Create Instance / Instance to Object gộp vào một form 2 cột, nên giữa hàng trên và hàng dưới có khe 1px (trước là 2 form riêng nằm sát nhau).
  - Snap 2 Points / Snap 3 Points / Snap Together: `rowLayout` → form chia 3, mỗi nút 1/3, bỏ `-w 89`.
- **Màu header nhóm theo tab:** token mới trong `MAX_Theme.mel`: `headerSetup` (= `bgTertiary`, như cũ), `headerModel` (= `cOrangeBg`), `headerBake` (= `cRedOrangeBg`), `headerUV` (= `cGreenBg`), `headerProj` (= `cPurpleBg`). Mọi `frameLayout` của từng tab dùng token đó (Color ID Table trước không có màu).
- **Divider:** `separator -style "in"` phía trên thanh tab con của Setup, Model, UV, Proj. Bake không cần vì tab con nằm trên cùng.
- Đã source `MAX_Theme.mel` và `MAX_CollectionsLib.mel` trong mayapy 2027: không lỗi cú pháp. Chưa mở UI trong Maya.

### 2026-11-27 (khuya): Sửa hàng chia đều bị chồng, tab Tools không xuống hàng
- **Hàng chia đều bị chồng nút:**
  - Nguyên nhân khả dĩ nhất: proc đổi `-numberOfDivisions` sau khi tạo form nhưng Maya không nhận, nên vị trí 0, 1, 2 thành 0%, 1%, 2% và nút dồn lại mép trái.
  - `MAX_EqualColumnsCMD` giờ dùng luôn thang mặc định 100 và tự tính phần trăm: 1/2 = 0-50-100, 1/3 = 0-33-67-100, 1/4 = 0-25-50-75-100.
- **Tab Tools chỉ có 1 hàng:** `flowLayout` đòi đủ bề ngang cho cả hàng, panel có thanh cuộn nên nới ra thay vì xuống hàng. Đổi 4 lưới sang `gridLayout -columnsResizable 1 -cellWidthHeight 92 50`: theo tài liệu Maya, số cột tự đổi theo bề ngang layout.
  - Lưới xếp các ô sát nhau. Nút vẫn đặt rộng 91 trong ô 92, nếu Maya giữ đúng bề rộng nút thì vẫn có khe 1px.

### 2026-11-27 (khuya): Hàng nút chia đều theo bề ngang
- **Proc mới `MAX_EqualColumnsCMD($form, $columns)`:**
  - Xếp các nút trong một `formLayout` thành N cột bằng nhau (`-numberOfDivisions N` + `-attachPosition`), khe 1px.
  - Đủ N nút thì tự xuống hàng. Chiều cao form tính theo `-h` của nút.
  - Nút giãn theo bề ngang tool.
- **Áp cho:**
  - Start: Auto Save / Undo (1/2), Color Management / Axis (1/2).
  - Model: Unhide / Delete History / Optimize / Freeze (1/4), Combine / Detach / Clone và Freeze T / R / S (1/3, chung một form 2 hàng), FCC (1/3, thêm nút vào form là tự chiếm ô kế tiếp).
  - Misc Actions: Moving Zero / Duplicate Special (1/2), Create Instance / Instance to Object (1/2).
  - Bỏ `-w` cố định của các nút này, giữ `-h`.
- **Model > Tools:** 4 lưới nút đổi sang `flowLayout -wrap 1 -columnSpacing 1`. Nút giữ cỡ 91×50, panel rộng ra thì tự thêm cột (3, 4, 5...).
  - `flowLayout` không có cờ khoảng cách giữa các hàng, nên hàng có thể dính sát nhau. Chưa xử lý, chờ xem trong Maya.

### 2026-11-27 (khuya): Panel giãn theo bề ngang tool
- **tabLayout chính:** `tabLayout -scr 1` thành `tabLayout -scr 1 -cr 1 -mcw 275`.
  - Theo tài liệu Maya, `-cr` (childResizable) làm trang con rộng bằng vùng cuộn. Thiếu cờ này thì các tab Setup / Model / Bake / UV / Proj giữ cứng bề rộng 275, nên kéo rộng tool không giãn theo.
  - `-mcw 275` giữ bề rộng tối thiểu như cũ: hẹp hơn 275 thì hiện thanh cuộn ngang, không bóp nhỏ nội dung.
- **5 tabLayout con không thêm `-cr`:** cờ này chỉ có tác dụng với vùng cuộn, mà tab con không cuộn. Tab con nằm trong `columnLayout -adj 1` nên tự giãn theo tab chính.
- **Vẫn không giãn (như trước):** các hàng nút có bề rộng cột cố định (Working Unit, Color Management / Axis, các lưới nút).

### 2026-11-27 (khuya): Khe 1px giữa các nút
- **Hạ khe từ 2px xuống 1px:**
  - `columnLayout -rowSpacing 1`.
  - Mỗi cột `-columnAttach i "left" 0`, nút rộng bằng ô trừ 1px, phần 1px thừa bên phải thành khe.
  - Kích thước nút: Color Management / Axis 135×50, Working Unit 39×24, Combine / Detach / Clone và Freeze 90×40, Model > Tools 91×50. Reset Grid và nút option cao 49.
- Phần dưới đây ghi bản 2px trước đó, giữ để tham khảo.

#### Bản 2px trước đó
- **Lần thử đầu bị lỗi, đã gỡ:** dùng `rowColumnLayout -nc` kèm các cờ hàng `-rh`, `-rat`, `-rs` thì UI dừng ngay ở lưới đầu tiên, panel trống. Nghi là các cờ hàng không dùng được khi layout tạo bằng `-numberOfColumns`.
- **Cách đang dùng:** mỗi lưới thành `columnLayout -rowSpacing 2` (khe dọc), mỗi hàng là `rowLayout -numberOfColumns N -columnWidthN <như ô cũ> -columnAttach i "both" 1` (khe ngang: mỗi nút lùi 1px hai bên, giữa hai nút thành 2px).
  - Bề rộng ô giữ nguyên như lưới cũ, nên bề ngang tool không đổi.
  - Nút có kích thước cố định bằng ô trừ 2px: Color Management / Axis 134×50, Working Unit 38×24, Combine / Detach / Clone và Freeze T/R/S 89×40, Model > Tools 90×50.
  - Reset Grid và nút option cao 48 → 50 cho khớp 2 hàng đơn vị.
- **Áp cho:** Color Management / Axis, Working Unit, Combine / Detach / Clone + Freeze T/R/S, 4 lưới trong Model > Tools.

### 2026-11-27 (khuya): Nút lặp, màu trục
- **Thêm lại token `repeatLast`** (0.6 xám sáng như cũ), chỉ dùng cho nút có `-rpt 1`, giữ đúng quy ước trong How to use. Các nút lặp hôm trước bị đổi sang cam / lục / lam nay về `repeatLast`.
- **Nút Axis** theo quy ước màu của Maya: Y dùng `cGreen`, Z dùng `cBlue` (màu đặc, không dùng `...Bg`).
- **Đã thử rồi gỡ bỏ:** đổi nền toàn panel theo bộ bg (nền #191919, card #222, ô nhập #343434). Panel trả về y như trước, xem `THEME.md` mục "Nền panel".
- **Mức `...Bg` giữ 20%.**

### 2026-11-27 (tối): Nhắc Save & Bakeup
- **Nút Save & Bakeup chuyển đỏ (`cRed`)** khi lần bakeup cuối, hoặc lúc mở scene, đã cách đây từ 10 phút trở lên. Bakeup xong hoặc mở scene khác thì nút về màu thường.
- **Cách kiểm tra:** MEL không có timer, nên tool kiểm tra ở mỗi lần `SelectionChanged`. Mỗi lần chỉ tốn một lệnh `timerX`, và chỉ sửa UI khi trạng thái đổi. scriptJob gắn `-parent SaveBakeupButton` nên đóng tool là job tự huỷ.
- **Proc mới:** `MAX_BakeupReminderStartCMD` (một bước trong load), `MAX_BakeupReminderCheckCMD`, `MAX_BakeupReminderResetCMD`. `SETUP_SaveNBakeUpCMD` gọi Reset sau khi copy bakeup thành công.

### 2026-11-27 (tối): Token màu
- **File mới `MAX_Collections/MAX_Theme.mel`** (`MAX_ThemeInitCMD()`): toàn bộ màu giao diện thành token `$gMAX_*`.
  - Tên token theo `theme.css`: `bgPrimary/Secondary/Tertiary`, `bgControl`.
  - Bảng màu 7 sắc riêng của MayaTools (`cRed`, `cRedOrange`, `cOrange`, `cYellow`, `cGreen`, `cCyan`, `cBlue`, `cPurple`) cộng `cActive` #43ffa3, kèm biến thể `...Bg`.
  - Giữ nguyên màu `folder` và `colorMgmtOn/Off`. Không dùng `accentPrimary`.
- **Đổi biến:** `coNor` → `bgControl`, `coFol` → `folder`, `coAct` → `cActive`, `coGre` → `cGreen` (UV) / `cCyan` (Checking Tool), `FrameColor` → `bgTertiary`, xoá `coRed`.
  - `RepLastButColor` thay bằng màu theo nhóm: Model và SwapTool dùng `cOrange`, UV dùng `cGreen`, còn lại dùng `cCyan`.
- **Đổi khoảng 90 số `-bgc` viết thẳng sang token** trong 11 file: Lib, `_SETUP_CMD`, `PROJ_GhostStoryPath`, `Screenshot`, `HowToUseCMD`, `AMAZON_InputMetrics`, `_PROJ_Ghost_CMD`, `_PROJ_Ghost_UI`, `SwapTool`, `AssignTexture`, `Max_ScreenshotSetUpTool`. Màu dữ liệu giữ nguyên số (danh sách trong `THEME.md`).
- **Không còn đọc optionVar** `MAX_FrameColor*`, `RepLastButColor*`.
- **Rule MEL** thêm §3.4 (màu dùng token) và mục 11 trong checklist review.

### 2026-11-27 (sau): Bỏ frame thu gọn còn lại, gộp sub tab UV
- **Setup:** bỏ frame **Check**, 2 nút Auto Save / Undo nằm thẳng ở đầu tab.
- **Model:** bỏ frame **Modify Object**, các nút giữ nguyên ở đầu tab.
- **UV:** gộp còn 3 sub tab.
  - **Tools** = nhóm Tools + nhóm Select by Type.
  - **Transform**.
  - **Unfold / Align** = nhóm Unfold + nhóm Align and Snap.
  - Mỗi nhóm có header không thu gọn, kiểu Working Unit / Camera (`frameLayout -bgc .2 .2 .2`).
- **Bake:** còn 2 sub tab.
  - **Tools & Bake** = nhóm Tools + nhóm LNB (Lan Ngo Bake), có header như trên.
  - **LODs**.
- **Xoá code chết:**
  - Không còn frame nào để tô màu, nên xoá `ChangeColorCMD` và menu **UI Color**.
  - Xoá toàn bộ phần nhớ thu gọn (`$gMAX_*_CollapseFrame` và các vòng đọc optionVar) cùng các mảng `$gMAX_*_FrameLayout`.
  - Xoá frame "Swap Tool" bị ẩn và không có nội dung trong tab Bake.
  - `$gMAX_FrameColor` vẫn được nạp từ optionVar, vì SwapTool dùng nó.

### 2026-11-27: Sub tab, HS Tool chạy khi không có mạng, đường dẫn OneDrive
- **MAX Collections, sub tab:**
  - Các frame thu gọn trong Setup, Model, Bake, UV, Proj giờ là tab con (tabLayout). Giữ nguyên frame **Check** (Setup) và **Modify Object** (Model).
  - Tool nhớ tab con mở lần cuối, lưu trong optionVar `MAX_SubTab_<tên>`.
  - Frame màu (UI Color) giờ chỉ còn áp lên Check và Modify Object.
  - Frame ẩn "Swap Tool" của tab Bake được dời lên trên nhóm sub tab.
  - Thêm `MAX_SubTabChangedCMD`, `MAX_SubTabEndCMD`.
  - `MAXCollectionsUI` xoá các mảng `$gMAX_*_FrameLayout` trước khi dựng lại UI.
- **HS Tool khi không có mạng công ty:**
  - `HardSurfaceTool.GUI()` bỏ qua bước check version khi không đọc được `HS_TOOL_VERSION.txt` trên server.
  - Lần đầu chạy mà không copy được file setting từ server thì tạo `HardSurfaceTool_Setting.json` với màu mặc định.
- **HS Tool, đường dẫn:**
  - 8 file Python (`HardSurfaceTool`, `ModelTool`, `BakeSetTool`, `CheckTool`, `NormalTools_Main`, `UVToolsMain`, `UVChecker`, `Shader_Kit`) bỏ cách tự ghép `~/Documents/maya/...`, giờ lấy từ `cmds.internalVar(...)`. Sửa lỗi `Cannot find file ".../AriCircleVertex.mel"` khi Documents nằm trong OneDrive.
  - Menu Update > All Maya dùng `userAppDir`.
  - Library dùng `getpass.getuser()` để lấy tên user, thay cho việc cắt chuỗi đường dẫn home.

### 2026-11-19: Chạy lâu ổn định hơn (đợt 1–5)
- **Path theo từng scene:**
  - Global path P4, Unreal, Server giờ được reset bằng lệnh gán trước khi load. Lý do: phần khởi tạo của global MEL chỉ chạy một lần, nên trước đây scene mới không có path vẫn giữ path của scene trước, và Export hay Copy đi nhầm chỗ.
- **Load từng bước:**
  - `MAXCollectionsLoadCMD` chạy từng bước qua `MAX_TryStepCMD`, một bước lỗi không làm dừng cả UI.
  - HUD chỉ đọc khi `modelPanel4` tồn tại.
- **Screenshot (playblast):**
  - Ghi nhớ rồi trả lại HUD và image format, kể cả khi playblast lỗi.
  - Không còn ép HUD bật.
- **Render Screenshot:**
  - Chỉ đổi renderer, PNG, color profile, SSAO, MSAA, texture max res trong lúc render, render xong trả về như cũ.
  - Kiểm tra panel đang focus có phải viewport.
  - Sửa `sysFile -copy` bị ngược thứ tự (đích trước, nguồn sau).
  - Sửa lỗi đánh số `_010`.
- **Đánh số file:**
  - Thêm `MAX_NextFileNumber` / `MAX_PadNumber`: đọc thư mục một lần, số mới = lớn nhất + 1.
  - Save & Bakeup đổi sang 4 chữ số `_(0001)`, vẫn đếm cả bản 3 số cũ. Screenshot và Render giới hạn 9999 bản.
  - Đầy giới hạn thì báo rõ, không im lặng bỏ qua như trước.
- **Update:**
  - Mỗi phiên Maya chỉ check U: một lần.
  - `SYS_Version.mel` được đọc như dữ liệu, không `source` nữa.
  - Update xong thì mở lại bằng `evalDeferred`.
- **Tách launcher và thư viện:**
  - `Max_Collections.mel` giờ chỉ là launcher, toàn bộ proc chuyển sang `MAX_CollectionsLib.mel`.
  - `-uiScript` của workspaceControl tự source lib, nên mở Maya lúc tool đang dock không còn ra panel trống.
- **Cách lưu dữ liệu:**
  - Map Size và Texel lưu bằng optionVar `MAX_MapSize` / `MAX_Texel`.
  - Path theo scene lưu thành `FileInformation/*.txt` dạng `key=value`. File `.mel` cũ được đọc mà không chạy, rồi tự chuyển sang định dạng mới.
  - Bỏ lệnh `refresh -cv` dùng để "tạo file". Mọi `fopen` đều kiểm tra kết quả.
  - List shader được xoá (`-ra`) trước khi nạp lại.
- **Global:** 46 global đổi sang prefix `$gMAX_` (933 chỗ, 13 file), trừ `$gSysCopyResult` và `$gMainProgressBar`.

### 2026-11-18 → 19: Review và sửa lỗi
- **Lỗi đỏ:**
  - Copy từ server an toàn hơn (`SYS_SafeMirror.mel`: temp, đếm file, đổi chỗ, rollback).
  - Source `SYS_Copy.mel` vẫn là copy luôn, kết quả nằm ở `$gSysCopyResult`.
  - Installer và Update báo lỗi rõ ràng.
  - `SYS_Backup` bỏ bước copy server → local.
  - Update flow không còn lặp vô hạn.
- **Python 2/3:**
  - `execfile` được thay bằng `MAX_RunPythonFileCMD`, dùng `exec(compile(...))`.
  - Thêm `reload` từ `importlib`.
  - Sửa cú pháp `print()`.
- **Tab UV:**
  - Kiểm tra UV Toolkit có mở trước khi dùng.
  - Chặn chia cho 0.
  - `_UV_Maya2018Fix.mel` chỉ source khi Maya < 2019.
- **Tab Bake:**
  - Combine đặt tên `<group>_<High|Low>_combined`.
  - Create BakeSet không còn xoá history và empty group của cả scene.
  - Export ra `BakeFBX/`, chặn khi scene chưa lưu.
  - Export All High/Low chỉ lấy transform.
- **Tab Proj:**
  - Ghost Story: kiểm tra file Scale_Ref, export ra `Export/`, kiểm tra path khi Copy to Server.
  - Amazon: kiểm tra file và load plugin FBX trước khi import.
- **Tab Setup:**
  - Reset Camera làm lại cho cả Y-up và Z-up, không đụng camera của user.
  - Sửa `normalType`.
- **Tab Model:** Transform Constraint dùng `MODEL_TransformConstraintCMD`.
- **Screenshot:**
  - Gộp về `MAX_Collections/Screenshot.mel`.
  - Sửa ô Height đọc nhầm sang ô Width.
- **Shelf `shelf_Max_Model`:** sửa nút Unbeveled và LockNormal, bỏ `-image` bị trùng.
- **Dọn dẹp:**
  - Xoá rác nhóm A, các proc chết `SETUP_SwapImageSizeCMD` / `RENDER_SizeDafaultCMDMain`, và link sai.
  - Rác này đã quay lại sau khi giải nén `Maya Tools.zip`, chi tiết ở README mục 4.
