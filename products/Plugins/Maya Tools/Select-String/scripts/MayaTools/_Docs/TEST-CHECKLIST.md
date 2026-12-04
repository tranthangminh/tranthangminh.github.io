# MayaTools: checklist test

Theo tính năng, ghi đúng hành vi **hiện tại**. Ô nào thêm hoặc đổi gần đây có ngày `(30/11)`. Bản cũ theo từng lần sửa: `Maya Tools\_Docs_old_20261130\TEST-CHECKLIST.md`.

Mục nào sai thì ghi lại 3 thứ: tên mục, dòng lỗi đỏ trong Script Editor, và Maya bản nào. Test trên cả **2019** (máy công ty) và **2027** (máy nhà) khi được.

---

## 0. Chuẩn bị

- [ ] Cài bằng bat, không chép tay: `Install all scripts.bat` (Maya đóng), hoặc `Install.bat` → 4.
- [ ] Sao lưu riêng `Documents/maya/scripts/FileInformation`.
- [ ] **Chưa bấm Backup** (menu Backup mirror bản local lên U:, máy khác nhận bản chưa test).
- [ ] Mở Script Editor, bật Stack Trace (menu **Error Fix > Stack Trace** của tool).

## 1. Cài đặt và máy khác

### 1.1 Install bat
- [ ] `Install.bat` → 4 khi Maya đóng: MayaTools, scripts, prefs đều `done`, có dòng backup. Khi Maya mở: prefs bị bỏ qua, có nhắc.
- [ ] `Install.bat` → 3 khi Maya mở: báo lỗi, dừng.
- [ ] Dòng `<năm> prefs\shelves done` có `(paths set to this PC: N lines ...)` (30/11).
- [ ] `Fix HS tool.bat` sau khi lấy HS Tool mới từ server: mỗi quy tắc báo FIXED / already / skipped, chạy lần 2 không đổi gì.

### 1.2 Máy công ty 2019 (30/11)
- [ ] Shelf Max_Model: icon PNG tự vẽ hiện đủ (Unhide All, Freeze..., Combine / Detach / Clone, Ari, 2 icon HS Tool).
- [ ] Icon SVG có màu, không đen / trống: 4 nút đầu tab Model, Freeze T/R/S, góc nút lặp, 2 nút Straighten của UV Max Power.
- [ ] Nếu có Maya 2018: MAX Collections mở được.
- [ ] Máy nhà 2027: shelf, icon, các tool vẫn như cũ.

## 2. MAX Collections

### 2.1 Mở tool, update, restore
- [ ] Bấm shelf: tool mở, không lỗi đỏ, không warning `MAX Collections: ... failed`. Đủ 5 tab Setup / Model / Bake / UV / Proj.
- [ ] Đóng mở lại vài lần: không lỗi, không chậm dần.
- [ ] Dock, tắt Maya, mở lại: panel tự dựng đủ nội dung, chỉ 1 panel, không hỏi update lúc restore.
- [ ] Dán riêng `MAX_CollectionsLib.mel`, `MAX_Collections_UI.mel`, `MAX_Collections_UVUI.mel`, `MAX_Collections_ProjUI.mel` vào Script Editor, Run: panel mở. Đang mở mà Run lại: vẫn 1 panel.
- [ ] Không có U:: lần mở đầu có thể chậm, các lần sau mở ngay.
- [ ] U: có bản mới: hỏi update 1 lần mỗi phiên. Later: không hỏi lại. Yes: "Update Completed", tự mở lại; lỗi thì "Update Failed", bản cũ vẫn dùng được.
- [ ] Menu File > Update Tool, File > How to use? chạy.
- [ ] `Drag this to Maya to Install.mel` khi có U:: cài, tạo nút shelf. Khi không có U:: "Install Failed", không xoá gì.

### 2.2 Giao diện
- [ ] Sub tab đúng bảng README 3.2; chọn sub tab, đóng mở tool: mở lại đúng tab đó.
- [ ] Dải màu 3px dưới thanh tab chính, đúng màu từng tab, đứng yên khi cuộn. Tab cao ~24px, vẫn cao sau khi click sang viewport.
- [ ] Header nhóm ngả màu theo tab, chữ đọc rõ. Vạch ngăn đều 20px.
- [ ] Kéo rộng / hẹp panel: hàng nút chia đều (1/2, 1/3, 1/4) giãn theo, khe 1px; Model > Tools tự thêm / bớt cột, không ô trống, không thừa hàng. Không nhỏ hơn 330×600.
- [ ] Nút lặp (`-rpt 1`): nền #505050, icon repeat-last góc dưới trái; bấm G lặp được.
- [ ] Màu đúng `THEME.md`: Axis Y lục / Z lam, Working Unit đang dùng xanh #43ffa3, Auto Save / Undo ON lục OFF đỏ, nút thư mục vàng đất.
- [ ] Mở **riêng** (chưa mở MAX Collections) SwapTool, Assign Textures, Screenshot, Screenshot Set Up Tool, How to use, Ghost Story Path: đủ màu, không đen.
- [ ] Màu 6 tool đầu Model > Tools (01/12): Rename, Mirror Helper, Pivot & Transform, Swap Tool khung cam nhạt (headerModel); Screenshot khung xám như tab Setup; Assign Textures khung lục nhạt, nút Assign lục, ô prefix lục nhạt / suffix lam nhạt. Mirror / Pivot: nút X đỏ nhạt, Y lục nhạt, Z lam nhạt, nút lặp có icon repeat góc dưới trái và bấm G lặp được.
- [ ] Rename: mở lần đầu thấy đủ 4 khung tới Remove Name Space, không bị cắt (01/12).

### 2.3 Save & Bakeup
- [ ] Scene có backup 3 số cũ: file mới `_(0xxx)` 4 số, nối tiếp số lớn nhất. Scene chưa có: `_(0001)`.
- [ ] Nút thư mục cạnh Save & Bakeup mở đúng `_mayaBakeup`.
- [ ] Bấm Save & Bakeup rồi click chọn object vài lần: không có lỗi `Invalid call to "trunc"` (30/11).
- [ ] Mở tool: nút thường, chưa đếm. Sau lần Save & Bakeup đầu, quá 10 phút rồi click chọn: nền đỏ, chữ trắng, "Not saved for 10 min" (20, 30...).
- [ ] Bấm lại Save & Bakeup: về thường. Mở scene khác / New: về thường, ngừng đếm. Ctrl+S không bắt đầu đếm.

### 2.4 Tab Setup
- [ ] Color Management, Axis Y/Z, Working Unit, Auto Save / Undo: đổi màu đúng trạng thái, bấm mở đúng trang Preferences.
- [ ] Màu nền (Background, Top/Bottom, Swap), Near/Far Clip, Focal Length, HUD: chạy.
- [ ] Reset Camera: scene Y-up về đúng hướng; Z-up chỉ freeze top/front/side. Camera user không bị đụng.
- [ ] Nút hiện normal: bật / tắt đúng loại.

### 2.5 Tab Model
- [ ] 4 nút đầu, Combine / Detach / Clone, Freeze T/R/S, FCC chạy; chuột phải Optimize / Freeze có Options.
- [ ] Transform Constraint Edge / Surface / None đổi đúng.
- [ ] Insert Edge Loop, Merge Vertices, Bake Pivot (Advance Setting thu gọn được), Snap 2/3 Points, Moving Zero, Instance.
- [ ] Sau Speed Cut... nhóm 2 có 3 nút Unbevel, Edge Length, Average có icon; không còn nút unBevel 1.54 (01/12).
- [ ] Unbevel: chọn các cạnh **ngang qua** bevel (mọi segment), Unbevel (Bevel Edge) về góc nhọn; Unbevel (All Edge) như HS; Bevel + / − dời theo ô số. Chọn cạnh dọc bevel: chỉ cảnh báo. Object khác trong scene còn history (01/12).
- [ ] Edge Length: Get / Set Length, Lock vertex, Preserve UVs; Flow 2 cạnh: các cạnh giữa tăng đều; Flow 2 loop: đường kính các loop giữa tăng đều. Nút Ari Circle Vertex trong Ari Tools vẫn chạy bình thường sau đó (01/12).
- [ ] Average: Smooth / Even / Keep Shape / Step / Align như HS; duplicate cả group (2 object trùng tên) rồi Average trên bản copy: chạy, không lỗi `More than one object matches name`. Object khác còn history (01/12).
- [ ] Loop Count: nút sau Average có icon (`polyReduce.png`), mở cửa sổ; chọn loop thì dòng info và các nút số Reduce / Increase đổi theo (01/12).
- [ ] Loop Count: nắp cylinder 20 cạnh, chọn 2 vòng → 10: giữa 2 vòng là quad, ngoài / trong là tam giác chuyển tiếp như ảnh mẫu; Ctrl+Z 1 lần về như cũ; Shift lệch 1 đỉnh. Tăng lại 20: về lưới cũ (01/12).
- [ ] Loop Count: 24 → 16 / 18, 1 vòng giáp quạt về tâm, loop hở trên plane, tăng 20 → 30 (phía quad thành quạt 3 tam giác); 20 → 8 chỉ cảnh báo (01/12).
- [ ] Loop Count Keep Shape: cylinder 10 cạnh tăng 20 → tròn đều (tắt thì ra 10 góc có điểm giữa); cylinder scale X 2 → elip; hình chữ D / box bo góc → cạnh thẳng vẫn thẳng, góc giữ; checkbox nhớ sau khi mở lại; 1 Ctrl+Z về như cũ (02/12).
- [ ] Loop Count: cylinder mặc định (nắp n-gon) chọn viền nắp 20 → 40: nắp không bị cắt tam giác mỏng, cả 20 đỉnh mới nằm trên vòng tròn, chọn lại đủ 40 cạnh; chọn viền trên + dưới cùng lúc đủ 40 đỉnh mới (02/12).
- [ ] rapidPlace, speedCut chạy; thiếu file thì warning "File not found".
- [ ] Ari Tools thu gọn được, nhớ trạng thái.

### 2.6 Tab Bake
- [ ] 3 nhóm Tools / LNB / LODs thu gọn được, nhớ trạng thái.
- [ ] Create BakeSet có Combine: `<group>_High` / `<group>_Low`, đúng group và layer, không xoá history / empty group của cả scene. Không Combine: rename và layer đúng.
- [ ] Export by Group → `BakeFBX/`. Export All High / Low → `BakeFBX/Highpoly.fbx`, `Lowpoly.fbx`, không lẫn layer / material.
- [ ] Export khi scene chưa lưu: "Save the scene first.". LOD Calculator đúng.

### 2.7 Tab UV
- [ ] Chưa mở UV Editor: Set / Scale Texel, Ratio Scale chỉ warning "Open UV Editor (with UV Toolkit) first.".
- [ ] Có UV Toolkit: Get Texel, Set / Scale, Ratio Scale đúng. Ô Ratio bằng 0: "-", warning. Không chọn UV: warning, không chia 0.
- [ ] Map Size / Texel lưu và nạp lại đúng sau restart Maya.
- [ ] Maya 2019: Get / Scale Texel, Straighten UV đúng.

### 2.8 Tab Proj
- [ ] Scene A chọn P4 + Server path; mở scene B chưa chọn, Refresh: ô path trống. Export ở B ra `<scene B>/Export/`. Mở lại A: path còn.
- [ ] Copy ALL P4 → Server khi chưa đủ path: "Choose both Server Location and P4 path first.". Copy Maya & Substance to P4 đúng chỗ.
- [ ] Danh sách shader không có lambert1..., Refresh không nhân đôi.
- [ ] Không có U:: Create Hierarchy, Import Scaleman, Amazon Assign ID chỉ warning "File not found".
- [ ] Amazon Input Metrics, EARespawn Checking / LOD Tool, Ghost Story Checking Tool chạy trên 2019 và 2027.
- [ ] `FileInformation/GHOST_<scene>.txt`, `ServerPath_<scene>.txt` dạng `key=value`; Open Information file mở đúng.

### 2.9 Screenshot
- [ ] Mở từ cả 2 nút (Model, Proj/Amazon). Sửa Height đổi đúng ô Height.
- [ ] Viewport Screenshot: `_screenshot/<scene>_N.jpg` nối số, đúng cỡ; HUD và Image format như trước khi chụp.
- [ ] Render Screenshot (click viewport trước): `<scene>.png` và `RD_<scene>_NN.png` có SSAO / anti-alias; Render Settings về như cũ. Click Outliner rồi bấm: chỉ warning.

### 2.10 Backup (làm cuối, user minhtran)
- [ ] Backup > Bakeup Tool: "Backup Completed" hoặc báo rõ đích FAILED; đích lỗi giữ nguyên bản cũ.
- [ ] Máy khác mở tool: được hỏi update và cập nhật được.

## 3. UV Max Power (trước là MAX UV Groups)

### 3.1 Mở panel
- [ ] Cài xong (tắt Maya, mở lại): Documents\maya\scripts\MayaTools có `UV_MaxPower`, không còn `MAX_UVGroups` (01/12).
- [ ] Nút **UV Max Power** ở Model > Tools (sau Assign Textures) và ở tab UV (bên phải UV Toolkit, 2 nút chia đôi, kéo panel thì giãn đều): panel tiêu đề UV Max Power mở, không `missing` / `could not load`. 3 tab Unwrap · Group & Pin · Layout, nhớ tab cuối (01/12).
- [ ] Scene cũ có group / pin: vẫn còn đủ trong danh sách (01/12).
- [ ] Dock, tắt Maya, mở lại: tự dựng lại, 1 panel. Bấm lại nút UV Max Power: panel dựng lại.
- [ ] Dán riêng `MAX_UVGroupsLib.mel`, `Unwrap/MAX_UVGroups_UnwrapUI.mel` (tab MEL), `Unwrap/max_uvgroups_unwrap.py` (tab Python), Run: panel mở.
- [ ] Panel 300px: không thanh cuộn ngang ở mọi tab; chữ dài tự xuống dòng. Thông báo hiện ở dòng lệnh dưới đáy Maya, lỗi màu vàng.

### 3.2 Auto Unwrap
- [ ] Bên phải nút Auto Unwrap có nút info vuông (icon chữ i, hiện cả trên 2019). Bấm: cửa sổ "What Auto Unwrap does" rộng 400px, 14 step đủ, chữ không bị cắt; OK đóng; bấm info 2 lần vẫn chỉ 1 cửa sổ (01/12). Check box Straighten (step 5), mirror (step 9), Stack similar (steps 10-12) nhớ trạng thái.
- [ ] Chọn **nhiều mesh** (hoặc group chứa chúng) rồi Auto Unwrap: mỗi mesh một block riêng trong 0-1 (01/12). Chọn 1 mesh: lấp cả ô.
- [ ] Không chọn gì: chỉ warning. Ctrl+Z 1 lần hoàn tác hết.
- [ ] Trụ có nắp cứng: thân 1 tấm phẳng chừa 1 đường dọc, nắp riêng. Cầu / mesh mềm: 1 tấm. Donut: warning tên mesh.
- [ ] Khe cụt cạnh mềm (ống quần, quai chữ Y BakeSet_5): may kín; khe trên hard edge giữ cắt; dòng lệnh "N slit edges sewn".
- [ ] Shell lưới tứ giác (kể cả ô chia tam giác): thẳng hàng. Nắp quạt, mặt có lỗ, cầu: không bị làm thẳng.
- [ ] Trụ đứng / nằm / nghiêng: thân dựng theo V, chi tiết không lộn ngược; hộp: mặt sau không lật.
- [ ] Mesh đối xứng: 2 nửa chồng khít, "mirrored UVs: <mesh>"; mesh lệch: "not symmetric". Bỏ tick mirror: không chồng.
- [ ] Phần giống nhau trong 1 mesh chồng khít; 2 mesh khác nhau không chồng; trái / phải soi gương không chồng nhầm. Vùng UV mỗi mesh gọn, không đè.
- [ ] 4 / 9 / 25 mesh cùng cỡ: block 5×5 / 3×3 / 2×2; mesh lẫn lộn: tile 0-1 kín, không chồng, cùng texel. Dòng lệnh "biggest mesh NxN of 10 cells per tile".
- [ ] 19 mesh BakeSet_*_Low: không shell nào dẹp thành đường.
- [ ] Maya 2019: không lỗi `next() takes exactly one argument` (30/11).

### 3.3 Straighten grid shells
- [ ] Khung Unwrap thu gọn được; 2 nút có icon rõ nét, nhãn xuống dòng trước dấu ngoặc.
- [ ] Rectangle shape: shell lưới chữ nhật thẳng; hình L / cong bị bỏ qua (báo skipped).
- [ ] Any shape: dải cong / L / bậc thang / có lỗ thành lưới thẳng; shell vuốt thon méo đều hơn (UV distortion).
- [ ] Chọn face 1 shell: chỉ shell đó đổi. Ctrl+Z 1 lần. Bấm G: lặp lệnh vừa bấm.

### 3.4 Group & Pin
- [ ] Select UV as (UV Shell / UV Vertices) đổi cả vùng đang chọn.
- [ ] New group từ 1 UV của shell: lấy cả shell, `Group_01 (N shells)`. Shell đang ở group khác thì chuyển sang (`Moved from ...`); group rỗng tự biến mất. Ctrl+Z 1 bước.
- [ ] Auto select whole Group / Pin bật: click 1 shell chọn cả group, dòng sáng; Ctrl+click bỏ cả group. Tắt: chọn đúng 1 shell. Ctrl+Z lùi về trước lần click.
- [ ] Auto select whole Auto Group Overlapping: click shell đè thì chọn cả chồng, kể cả trên 2 mesh.
- [ ] Lock pins: click / kéo khung không chọn được shell pin; chọn từ danh sách thì được.
- [ ] Rename (double click), Ungroup / Unpin, Select overlapping shells (chạm cạnh không tính). New group / pin lặp bằng G.
- [ ] Mở file khác / New Scene: danh sách đổi theo. Set cũ `UVG_*` / `UVP_*` tự đổi thành `Group_` / `Pin_`.

### 3.5 Layout
- [ ] Khung Map settings / Layout settings thu gọn được. Map 2048: padding 8 / 4; đổi Map size thì padding nhảy theo; sửa tay thì giữ.
- [ ] Packer MAX (exact), MAX (size tiers), Smart, Maya; nút Layout đổi chữ theo Packer. Keep parts together mờ khi Smart / Maya.
- [ ] Layout MAX: group và chồng không rã, không đè, trong 0-1, pin đứng yên; Result có `Gap min 8.0 px`, + Padding đậm xanh, Texel. Ctrl+Z 1 lần.
- [ ] Thanh tiến trình đếm `giây / Layout Time`; Esc dừng, giữ kết quả tốt nhất.
- [ ] 5 mẫu: hình thu nhỏ, click #2 áp mẫu 2, Ctrl+Z về #1. Sửa UV rồi click mẫu: báo phải Layout lại.
- [ ] Chọn shell trong ô 0-1: bản copy ở U 1–2 đứng yên.
- [ ] Smart / Maya tắt Rotate: không shell nào xoay, group giữ hình.
- [ ] Selection Info: đổi selection thì số đổi; Coverage + Padding khớp Result. Maya 2019 (không numpy): Coverage ghi "whole shells", không có Padding / Gap (30/11).

## 4. HS Tool

- [ ] Có mạng: tool mở, server có bản mới thì hỏi update.
- [ ] Không mạng: tool mở, Script Editor có dòng `can't reach the server`; lần mở đầu chờ khoảng 2 s, các lần sau (cả bấm lại HS Tool) mở ngay (01/12).
- [ ] Ở công ty: HS Tool vẫn hỏi update khi server có bản mới (cổng 445 tới server mở) (01/12).
- [ ] Xoá `%TEMP%\HardSurfaceTool_Setting.json`, mở khi không mạng: màu mặc định.
- [ ] Documents trên OneDrive: tab Check, Model, Normal, UV, Bake mở được, không lỗi `AriCircleVertex.mel`.
- [ ] Update This / All Maya, Document, Change user command, Library, Help Image Camera khi không mạng: báo rồi bỏ qua, không lỗi Python.
- [ ] (Lỗi đã biết của HS, không sửa code server) Average trong HS với 2 object trùng tên vẫn lỗi: dùng nút Average ở MAX Collections > Model > Tools.

## 5. Shelf Max_Model và tool lẻ

- [ ] Unbeveled, LockNormal (lần đầu import, lần sau reload), Pivot Changer, nút MAX Collections chạy.
- [ ] Icon Finder (craIcons): lọc khi gõ, đổi nhóm, bấm icon in tên, kéo cửa sổ đổi số cột.

---

## Quay về bản cũ

1. Xoá `Documents/maya/scripts/MayaTools`, chạy lại Install từ bản repo cũ (hoặc đổi `MayaTools_old` lại thành `MayaTools`).
2. Chép lại `FileInformation` đã sao lưu. Bản mới không xoá file `.mel` cũ trong đó.
3. scripts / prefs cũ nằm trong `<năm>\_install_backup\<ngày_giờ>\`.
