# Changelog: MayaTools

Mỗi thay đổi ghi dưới **Unreleased**: `### <ngày>` → `#### <thay đổi>`, 1–3 dòng (sửa gì, vì sao). Chi tiết test nằm ở `TEST-CHECKLIST.md`. Version (`MAX_Collections/SYS_Version.mel`) chỉ tăng khi được yêu cầu; lúc đó khối Unreleased thành mục version mới.

Bản đang chạy: `SYS_Version.mel` = `20240411`. Bản đầy đủ cũ của file này (có chi tiết test): `Maya Tools\_Docs_old_20261130\CHANGELOG.md`.

## [Unreleased]

### 2026-12-02

#### Loop Count: Keep Shape, sửa lỗi mở cửa sổ
- Checkbox Keep Shape (mặc định bật): khi Tăng, đỉnh mới nằm trên đường cong của loop thay vì giữa cạnh thẳng: tròn vẫn tròn (đúng tuyệt đối), elip sai ~0.2% (giữa cạnh: 3.4%), đoạn thẳng và góc giữ nguyên.
- Bấm nút Loop Count báo `Value must be greater than or equal to minimum value`: ô Edges đặt 0 mà `min=2`. Bỏ min, nhập < 2 thì cảnh báo.
- Cylinder nắp n-gon (mặc định Maya): Tăng cắt từ đỉnh mới sang đỉnh kề trong n-gon (tam giác mỏng), nhận nhầm 1 đỉnh nên Keep Shape bỏ sót; chọn cả nắp trên + dưới thì thiếu đỉnh. Giờ n-gon ≥ 6 cạnh không bị cắt (chỉ thêm đỉnh), ngũ giác cắt sang góc đối diện (2 quad), đỉnh mới tìm theo trung điểm.

### 2026-12-01

#### Loop Count (tool mới, Model > Tools sau Average)
- Đổi số cạnh của edge loop đang chọn (VD 20 → 10, 24 → 16 / 18 / 20, hoặc tăng 10 → 20) và nối lại lưới: loop song song thành quad, phía còn lại thành tam giác chuyển tiếp; Giảm rồi Tăng về đúng lưới cũ. Nút số "đẹp", Offset / Shift, 1 undo. `MAX_Collections/max_loop_count.py`.

#### MAX UV Groups thành UV Max Power
- Thư mục `MAX_UVGroups/` đổi thành `UV_MaxPower/` (21 file sửa đường dẫn); tên hiển thị UV Max Power (nút, panel, thông báo, undo). Tên file, proc `MAXUVG_*`, optionVar, set gốc trong scene giữ nguyên.
- Nút UV Max Power ở Model > Tools (sau Assign Textures) và ở tab UV cạnh UV Toolkit (mỗi nút 1/2, giãn theo panel); bỏ nút UV Groups trong lưới Tools của tab UV.

#### Màu token cho 6 tool đầu Model > Tools
- Rename, Mirror Helper, Pivot & Transform, Swap Tool: khung `headerModel`. Mirror / Pivot: nút trục X / Y / Z `cRedBg` / `cGreenBg` / `cBlueBg`, giữ màu mà vẫn có icon repeat ở góc (`maxMarkRepeatCorners`, mới trong Widgets); ghi chú Pivot `cYellowBg`; nút thường `bgControl`, nút lặp không trục `repeatLast`.
- Screenshot: khung `headerSetup`. Assign Textures: khung `headerUV`, nút Assign `cGreen`, ô / chữ prefix `cGreenBg`, suffix `cBlueBg`.
- Rename: cửa sổ không kéo giãn mà không đặt chiều cao, Maya dùng cỡ đã lưu nên có thể cắt mất khung dưới. Giờ xoá cỡ đã lưu và `-rtf 1`.
#### MAX UV Groups: nút info thay khung "What Auto Unwrap does"
- Khung thu gọn bỏ; nút info vuông 40×40 bên phải nút Auto Unwrap mở cửa sổ "What Auto Unwrap does" (rộng 400px, nút OK đóng, chỉ 1 cửa sổ). Ghi thêm: block tính theo mesh.
- Step 13–14 kiểm lại trên 2018 và 2027 (6 mesh có history trong group, 1 instance): 6 block không đè, giữ sau khi history tính lại và sau khi lưu / mở lại. Không sửa code.

#### Dọn MayaTools\icons
- Xoá 76 file không chỗ nào gọi (72 PNG / BMP, 4 PSD; quét code MayaTools, shelf / marking menu trong `maya_YEAR` và shelf trong Documents). Còn 22 file. Bản cũ ở `Maya Tools\_icons_removed_20261201`.

#### HS Tool mở nhanh khi không có mạng công ty
- Ở nhà HS Tool mở mất ~43 s: mỗi lần mở đọc `HS_TOOL_VERSION.txt` trên `//virtuosgames.com`, Windows chờ hết giờ mới báo lỗi; cache cũ bị `HSTool_Run.py` reload xoá. `Fix HS tool.ps1` helper v2: gõ cổng 445 trong luồng riêng (tối đa 2 s), nhớ kết quả trong `sys`; quy tắc mới cho bản HS đã sửa tay. Đo: lần đầu 2.0 s, sau đó 0 s (2018 và 2027). Đã vá Documents 2027.

#### HS Unbevel bỏ maya.OpenMaya
- Toán vector của `hs_unbevel.py` viết bằng Python thuần (`_Vec`) thay `maya.OpenMaya.MVector` (API 1), để 3 tool chỉ phụ thuộc `maya.cmds` / `maya.mel`. Kết quả giống hệt (so với HS trên 2018 và 2027).

#### Unbevel, Edge Length, Average tách từ HS Tool
- 3 nút mới ở Model > Tools sau unBevel, chạy `ToolsAroundTheWorld/HS_ModelTools/` (không cần HS Tool). Nút unBevel 1.54 tắt, file giữ lại.
- Sửa so với HS: object trùng tên vẫn chạy (HS lỗi `More than one object matches name`); chỉ xoá history của mesh đang sửa (HS xoá cả scene); Unbevel (Bevel Edge) hết lỗi `MVector.dot`; chọn sai cạnh thì cảnh báo thay vì lỗi Python. Edge Length Flow theo loop dùng bản AriCircleVertex đổi tên, không đè Ari gốc.
- `MAX_RunPythonModuleCMD`: import + reload module rồi gọi hàm, không chạy trong `__main__`.

### 2026-11-30

#### Gọn lại _Docs
- README theo tầng mục; CHANGELOG mỗi thay đổi 1–3 dòng; TEST-CHECKLIST theo tính năng. Bỏ `MEL-RULES.md` (bản copy cũ của `_RULE-maya-mel.md`). Bản cũ ở `_Docs_old_20261130`.

#### unBevel 1.54
- Nút unBevel (tab Model) chạy `ToolsAroundTheWorld/unBevel1.54.py` (Joe Wu 2024/10: falloff, HUD, sửa lỗi 2022+). Bỏ `Im3dJoe/unBevel1.12.py`.

#### Chạy được Maya 2018 / 2019 / 2027
- `trunc` sau Save & Bakeup báo `Invalid call` (máy công ty; 2018 và 2027 cũng bị): kết quả `timerX` gán vào biến float trước.
- Icon SVG đen / trống trên 2018/2019 (Qt 5.6 bỏ qua `<style>`): 10 SVG chuyển sang thuộc tính trên từng nét; thêm `Fix SVG icons.bat`.
- Icon PNG trên shelf mất ở máy khác (Maya ghi đường dẫn đầy đủ): `Install.bat` gọi `_install_paths.ps1` đổi đường dẫn Documents/maya và năm trong shelf / userPrefs vừa cài.
- UV Groups trên Python 2: `MItMesh*.next()` cần tham số, dùng `_step()`. MAX Collections trên 2018: không có `workspaceControl -minimumHeight`, hỏi `help` trước.
- Lỗi Average của HS Tool (`More than one object matches name`, `listRelatives` thiếu `pa=True`): đã tìm ra, tạm giữ.

### 2026-11-29

#### Fix HS tool.bat
- Vá HS Tool lấy từ server cho bản đang cài (hoặc thư mục kéo thả): đường dẫn OneDrive (8 file), `getpass`, `_maxfix_server_ok` nhớ kết quả, không có server thì bỏ qua kiểm version / setting / các nút server, Update All Maya theo thư mục năm có thật. Mỗi chỗ vá 1 quy tắc, backup + xoá `.pyc`.

#### Install bat
- `Install.bat`: menu 1 MayaTools / 2 scripts / 3 prefs / 4 tất cả (`/tools` `/scripts` `/prefs` `/allscripts` `/all`), cài vào mọi bản Maya, backup phần bị thay. Chỉ prefs cần đóng Maya. `maya_version` đổi tên `maya_YEAR`.
- `Install maya tools by max.bat` (`/tools`), `Install all scripts.bat` (`/allscripts`: MayaTools + scripts + chỉ `prefs\shelves`).
- Từ nay chỉ sửa trong repo, cài vào Maya bằng bat.

#### Mọi file chạy riêng mở được tool
- MAX Collections và MAX UV Groups: dán / source riêng bất kỳ file nào cũng nạp đủ tool và mở panel (`MAX_ShouldOpenCMD`, `MAXUVG_ShouldOpen`: không batch, không đang nạp, không lúc Maya restore panel). Quy tắc chung ở `_RULE-maya-mel.md` §5.3.

#### MAX UV Groups: Unwrap
- Khung **Unwrap** dưới Auto Unwrap, 2 nút **Straighten grid shells (rectangle shape)** và **(any shape)**: lặp bằng G, có icon, 1 bước undo, chọn mesh hoặc shell.
- Any shape ít méo hơn: bề rộng cột / chiều cao hàng khớp log 50/50 diện tích và kích thước ô (`GRID_FIT_SHAPE`), Unfold 1 chiều chỉ giữ khi giảm méo.
- File chia vào thư mục theo tab (`Unwrap/`, `Groups/`, `Layout/`, `Info/`, `Common/`).

#### MAX UV Groups: Auto Unwrap thành 14 bước
- Auto Map → cắt hard edge → may soft edge theo cây (không thành ống / mặt kín) + Unfold → **Close slits** (giữ cắt cạnh cần thiết, may khe còn lại, Unfold lại) → straighten shell lưới → texel → orient (góc gọn nhất, +Y lên +V) → unstack → mirror mesh đối xứng → stack similar (chỉ dời, tự viết vì Maya xoay shell) → orient lại chồng → pack vuông MaxRects → cùng texel, block lưới tăng dần theo số mesh.
- Bỏ Match UV: có lần làm shell mirror dẹp thành một đường, không tái hiện được nên bỏ hẳn.
- Tab Unwrap lên đầu; check box Straighten / Mirror / Stack similar; mô tả các bước trong khung thu gọn.

### 2026-11-28

#### Đặt tên file `<Tool>_<Phần>`, tách theo tab
- MAX Collections: Lib tách thành `MAX_Collections_UI.mel` + mỗi tab `<Tab>UI` / `<Tab>Cmd`; đổi tên 19 file (`MAX_Theme` → `MAX_Collections_Theme`...). Launcher và Lib giữ tên. Một tab lỗi không làm sập cả tool (`MAX_TabUICMD`).

#### MAX UV Groups: tab Unwrap đầu tiên
- Tab Unwrap với Auto Unwrap (per mesh), 1 bước undo. Gọi thẳng `polyAutoProjection` (menu `UVAutomaticProjection` không chạy từ script); lọc hard edge bằng `polySelectConstraint` thay `SelectEdgeMask`.

#### MAX UV Groups: Group, Pin, chọn
- 1 shell chỉ ở 1 group và 1 pin (`assign_shells`), set rỗng tự xoá. Tên `Group_01` / `Pin_01`, set cũ tự đổi tên.
- Chọn 1 shell thì chọn cả group / chồng (Auto select whole Group / Pin, Auto select whole Auto Group Overlapping); Lock pins; lần tự chọn không ghi undo.
- Danh sách tự cập nhật khi mở scene / undo / Layout. Select UV as (UV Shell / UV Vertices). New group / pin lặp bằng G.

#### MAX UV Groups: bộ xếp và Layout
- Khe đúng bằng Shell padding (mask nở hình vuông, `tighten` kéo sát theo viền thật); bỏ ô Quality (`auto_grid`).
- Bộ MAX nhanh gấp 3–4, bước nhỏ dần, mài mép trên, giữ 5 mẫu (hình thu nhỏ, click để áp), Keep parts together, MAX (size tiers), Layout theo vùng chọn.
- Smart / Maya không tự xoay khi tắt Rotate (giữ group đúng hình).
- Tab con Layout Result / Selection Info; Result và Info cùng cách đo Coverage + Padding; dòng Texel; thanh tiến trình đếm giây.
- Panel giãn theo bề ngang, chữ dài tự xuống dòng, không còn thanh cuộn ngang; thông báo in ra dòng lệnh Maya.

### 2026-11-27

#### Tool mới MAX UV Groups
- Group (objectSet theo face) giữ nguyên hình khi Layout: mesh tạm nối cầu mỏng, `u3dLayout`, áp phép biến đổi lên UV thật 1 bước undo. Auto group shell đè nhau. Ghi UV qua `polyTweakUV` hoặc plugin `maxUVGroupsSetUVs`.
- Bộ xếp MAX (numpy, lưới đúng hình), Smart (`u3dLayout` nhiều lượt), ghim, thanh tiến trình.
- Thử tô màu shell trong UV Editor: crash OpenColorIO, đã gỡ.

#### MAX Collections: giao diện
- Sub tab thay frame thu gọn (nhớ tab cuối); Bake về 3 nhóm thu gọn; UV 3 sub tab.
- Token màu `MAX_Collections_Theme.mel` (thay ~90 số `-bgc`), màu header theo tab, dải màu đầu tab, tab cao 24px.
- MAX Widgets (`maxIconTextButton`, `maxFormLayout`...): hàng nút chia đều, lưới tự thêm cột, góc icon repeat-last, nền nút lặp #505050.
- Panel giãn theo bề ngang (`-cr`), khe 1px giữa nút, vạch ngăn 20px, icon SVG cho 4 nút đầu tab Model và Freeze T/R/S.
- Nhắc Save & Bakeup: đỏ sau mỗi 10 phút kể từ lần bakeup đầu.
- craIcons có tìm kiếm và nhóm.

#### HS Tool: chạy khi không có mạng, đường dẫn OneDrive
- Bỏ qua kiểm version khi không có server, file setting màu mặc định; 8 file lấy đường dẫn từ `cmds.internalVar` (sửa lỗi `AriCircleVertex.mel` khi Documents trên OneDrive).

### 2026-11-19

#### Chạy lâu ổn định hơn
- Path theo scene reset trước khi load (trước đó scene mới giữ path của scene trước). Load từng bước qua `MAX_TryStepCMD`.
- Screenshot / Render trả lại HUD, format, renderer như cũ; sửa `sysFile -copy` ngược; đánh số 4 chữ số `_(0001)`.
- Update check U: 1 lần mỗi phiên, đọc `SYS_Version.mel` như dữ liệu. Tách launcher và Lib.
- Map Size / Texel qua optionVar; path theo scene lưu `.txt` `key=value`. 46 global đổi prefix `$gMAX_`.

### 2026-11-18

#### Review và sửa lỗi
- Copy server an toàn (`SYS_SafeMirror`), update không lặp vô hạn, Python 2/3 (`MAX_RunPythonFileCMD`, `reload`, `print()`).
- Sửa lỗi các tab UV, Bake, Proj, Setup, Model, Screenshot, shelf; dọn rác.
