# MAX Collections + HS Tool: checklist test

Checklist này gồm các thay đổi ghi trong `CHANGELOG.md` mục Unreleased (18/11 → 27/11/2026), chưa thay đổi nào được chạy thử trong Maya. Sau này sửa gì thì thêm mục test tương ứng vào đây.

Mục nào sai thì ghi lại 3 thứ: tên mục, dòng lỗi đỏ trong Script Editor, và Maya bản nào.

---

## 0. Chuẩn bị (bắt buộc làm trước)

- [ ] **Sao lưu dữ liệu.** Copy riêng thư mục `Documents/maya/scripts/FileInformation` ra chỗ khác. Bản mới sẽ chuyển dữ liệu từ thư mục này sang định dạng mới.
- [ ] Nếu test trên máy khác (máy công ty): đổi tên `Documents/maya/scripts/MayaTools` cũ thành `MayaTools_old`, rồi copy bản mới vào.
- [ ] **Chưa bấm Backup (menu Backup).** Lệnh đó mirror bản local lên U: và `D:/MULTIMEDIA/...`, máy khác sẽ nhận bản chưa test.
- [ ] Mở Script Editor. Bật Stack Trace bằng menu **Error Fix > Stack Trace** của tool, hoặc trong Script Editor. Lỗi nào hiện ra cũng chụp lại.
- [ ] Nếu có thể, test trên cả **Maya 2019** (Python 2) và **2022+** (Python 3).

---

## 1. Mở tool, update, restore workspace (test trước tiên, hỏng là hỏng hết)

- [ ] Bấm shelf **MAX Collections**: tool mở ra, Script Editor không có lỗi đỏ, không có warning `MAX Collections: ... failed`.
- [ ] Đóng rồi mở lại tool vài lần: vẫn không lỗi.
- [ ] Dock tool vào cạnh màn hình, tắt Maya, mở lại Maya. Panel phải có đủ nội dung, không trống, không báo `Cannot find procedure`.
- [ ] Không có ổ U:: lần mở đầu có thể chậm, các lần mở sau trong cùng phiên phải mở ngay.
- [ ] Có ổ U: và version trên server cao hơn local:
  - [ ] Hộp thoại "Update Available" hiện ra ở lần mở đầu tiên.
  - [ ] Bấm **Later**, tool mở bình thường. Mở lại trong cùng phiên thì **không** hỏi lại.
  - [ ] Phiên khác bấm **Yes**: hiện "Update Completed", tool tự mở lại bằng bản mới. Nếu copy lỗi thì hiện "Update Failed" và bản cũ vẫn dùng được.
- [ ] Menu **File > Update Tool**: copy xong báo Completed, lỗi thì báo Failed.
- [ ] Menu **File > How to use?** mở được trang hướng dẫn.
- [ ] Nút **HS Tool** và menu **Edit Script** (tab Save, chuột phải): Edit Script phải mở `MAX_CollectionsLib.mel`.

## 2. Cài mới bằng file Drag (máy chưa có tool, hoặc user Windows khác)

- [ ] Kéo `Drag this to Maya to Install.mel` vào Maya khi **có** U:: tool được copy về, shelf button được tạo, cửa sổ hướng dẫn hiện ra, bấm "OK, I understand" thì tool mở.
- [ ] Kéo khi **không có** U:: hiện "Install Failed", không có gì bị xoá.

## 3. Dữ liệu cũ được chuyển sang định dạng mới

- [ ] **Map Size và Texel:** tab UV hiện đúng giá trị đã lưu từ trước. Đổi giá trị, bấm lưu, restart Maya: giá trị mới còn nguyên.
- [ ] **Path Ghost Story / Server:** mở một scene đã từng chọn path. Path cũ phải hiện ra đúng.
- [ ] Sau bước trên, trong `FileInformation` có thêm `GHOST_<scene>.txt` / `ServerPath_<scene>.txt`. Mở thử bằng Notepad: mỗi dòng dạng `key=value`.
- [ ] Menu chuột phải **Open Information file** (cả 2 chỗ) mở đúng file `.txt`.
- [ ] Gõ một texture name có dấu `"` hoặc `\`, Enter, đóng rồi mở lại tool: tool mở bình thường và giá trị vẫn giữ nguyên.

## 4. Path theo từng scene (lỗi lấy nhầm path của scene trước)

- [ ] Scene A: chọn P4 path và Server path.
- [ ] Giữ tool mở, mở scene B chưa từng chọn path, bấm **Refresh**: các ô path phải **trống**.
- [ ] Ở scene B bấm **Export Multiple Selected Objects**: FBX phải ra `<thư mục scene B>/Export/`, không được nhảy vào P4 của scene A.
- [ ] Mở lại scene A: path của A vẫn còn.
- [ ] **Copy ALL file from P4 to Server** khi chưa chọn đủ path: phải báo "Choose both Server Location and P4 path first."
- [ ] **Copy Maya & Substance to P4** khi đã chọn path: copy đúng chỗ, nút "View file in Folder" mở đúng thư mục.
- [ ] Danh sách shader: không hiện lambert1, particleCloud1, standardSurface1, và bấm Refresh nhiều lần không bị nhân đôi.
- [ ] **Create Hierarchy** và **Import Scaleman** khi không có U:: chỉ warning "File not found", không lỗi đỏ.
- [ ] Export khi scene **chưa lưu** và chưa chọn P4 FBX path: phải báo "Save the scene or choose the P4 FBX path first."

## 5. Màu UI và các tool dùng chung màu

- [ ] Mở **SwapTool**, **AssignTexture**, **Screenshot Setup Tool** (Max_ScreenshotSetUpTool) sau khi đã mở MAX Collections: màu nút và frame phải như trước, không bị đen.
- [ ] Menu bar chỉ còn File / Others / Error Fix (Backup nếu là minhtran). Menu UI Color đã bỏ.

## 6. Save & Bakeup

- [ ] Scene **đã có** bản backup 3 số cũ (`_(001)`… `_(0xx)`): bấm **Save & Bakeup**. File mới phải là `_(0xxx)` 4 số và nối tiếp số lớn nhất.
- [ ] Scene **chưa có** backup: file đầu tiên là `_(0001)`.
- [ ] Nút thư mục cạnh Save & Bakeup mở đúng `_mayaBakeup`.
- [ ] (Không cần test 9999 bản, chỉ cần biết tới đó tool sẽ hiện dialog báo.)

## 7. Screenshot

- [ ] Mở cửa sổ Screenshot từ **cả 2 nút**: tab Model và tab Project/Amazon.
- [ ] Sửa **Height** trong cửa sổ Screenshot: đúng ô Height thay đổi. Lỗi cũ là đọc nhầm sang Width.
- [ ] **Viewport Screenshot:**
  - [ ] Ảnh ra `_screenshot/<scene>_N.jpg`, số N nối tiếp ảnh cũ, đúng kích thước đã đặt.
  - [ ] HUD đang **tắt**, chụp xong HUD vẫn tắt.
  - [ ] HUD đang **bật** và tick Hide Text: ảnh không có HUD, chụp xong HUD bật lại.
  - [ ] Render Settings > Image format sau khi chụp vẫn như trước.
- [ ] **Render Screenshot:**
  - [ ] Click vào viewport trước rồi bấm: ra `_screenshot/<scene>.png` **và** `RD_<scene>_NN.png`, đúng ảnh vừa render (có SSAO, anti-alias).
  - [ ] Sau khi render, Render Settings phải về như cũ: renderer, image format, SSAO, MSAA.
  - [ ] Click vào Outliner rồi bấm Render: chỉ warning "Click in a viewport first", không lỗi đỏ.
  - [ ] Ảnh ra không có SSAO hay sai định dạng thì báo tao: có thể render chạy bất đồng bộ.

## 8. Tab UV

Test 2 lần: **chưa mở** UV Editor và **đã mở** UV Editor (có UV Toolkit).

- [ ] Chưa mở UV Editor: bấm Set/Scale Texel, Ratio Scale. Chỉ warning "Open UV Editor (with UV Toolkit) first.", không lỗi đỏ.
- [ ] Đã mở UV Editor: **Get Texel**, 5 nút **Set** / **Scale** theo từng mức texel, **Ratio Scale** đều chạy đúng.
- [ ] Ô đầu của Ratio Scale bằng 0: phần trăm hiện "-", bấm Ratio Scale thì warning.
- [ ] Scale Texel khi không chọn UV (texel = 0): warning, không lỗi chia 0.
- [ ] **Maya 2019:** Get/Scale Texel và **Straighten UV** chạy đúng. Nếu hỏng thì báo tao. File fix cũ `_UV_Maya2018Fix.mel` giờ chỉ load trên bản < 2019, có thể phải nâng mốc lên 2020.
- [ ] Match UV, Map Size: lưu và load lại đúng.

## 9. Tab Setup

- [ ] **Color Management**, **Axis Y/Z**, **Working Unit**: nút đổi màu đúng trạng thái.
- [ ] Màu nền (Background, Top/Bottom, Swap): đổi được, nút hiện đúng màu.
- [ ] Near/Far Clip, Focal Length, HUD Toggle chạy được.
- [ ] **Reset Camera** khi scene **Y-up**: top/front/side về đúng hướng nhìn. Camera user tự tạo không bị đụng.
- [ ] **Reset Camera** khi scene **Z-up**: chỉ freeze top/front/side, camera của user không bị freeze.
- [ ] Các nút hiện Normal (display normal): bật/tắt đúng và đúng loại normal.
- [ ] Nút **Open Location** của Server path mở đúng thư mục.

## 10. Tab Model

- [ ] **Transform Constraint** Edge / Surface / None: lần đầu chọn Edge hoặc Surface thì mở Tool Settings một lần, constraint đổi đúng.
- [ ] Insert Edge Loop, Merge Vertices, Bake Pivot, Freeze, Selection Constraint vẫn chạy như cũ.
- [ ] Các nút Python: **unBevel, rapidPlace, speedCut**. Chạy được trên 2019 **và** 2022+. Nếu thiếu file thì phải warning "File not found", không lỗi đỏ.

## 11. Bake (tab Swap/Bake)

- [ ] **Create Bake Set** có tick Combine:
  - [ ] Mesh High gộp thành `<group>_High`, Low thành `<group>_Low`, nằm đúng group, đúng display layer.
  - [ ] **Không** còn xoá history và empty group của cả scene.
- [ ] Create Bake Set không tick Combine: rename và gán layer đúng.
- [ ] **Export by Group**: FBX ra `<thư mục scene>/BakeFBX/`.
- [ ] **Export All High / Low**:
  - [ ] Ra `BakeFBX/Highpoly.fbx` và `BakeFBX/Lowpoly.fbx`.
  - [ ] Scene không có object nào tên chứa High/Low: chỉ warning.
  - [ ] Layer hay material tên chứa High/Low không bị export lẫn vào.
- [ ] Export khi scene **chưa lưu**: hiện dialog "Save the scene first."
- [ ] LOD Calculator: tính đúng như cũ.

## 12. Project: Amazon, EA Respawn

- [ ] **Amazon Assign ID** (các nút màu): gán shader đúng. Không có U: thì warning "File not found", không lỗi.
- [ ] **Amazon Input Metrics**: import được metric, có kiểm tra file tồn tại.
- [ ] **EARespawn Checking Tool** và **LOD Tool**: chạy được trên 2019 và 2022+.
- [ ] **Ghost Story Checking Tool**: chạy được trên 2019 và 2022+.

## 13. Shelf Max_Model

- [ ] Load lại shelf `shelf_Max_Model.mel` (thay bản cũ trong `prefs/shelves` nếu mày dùng shelf này).
- [ ] Nút **Unbeveled** chạy được.
- [ ] Nút **LockNormal**: lần đầu import, lần sau reload, không lỗi. Cần có `Documents/maya/<version>/scripts/Normal_Tools/Scripts/Python`.
- [ ] Nút **Pivot Changer** có icon và chạy được.
- [ ] Nút MAX Collections trên shelf mở tool.

## 14. Backup (làm cuối, chỉ khi mọi mục trên đã ổn, chỉ user minhtran)

- [ ] Menu **Backup > Bakeup Tool**: hiện dialog "Backup Completed", hoặc báo rõ đích nào (D:/U:) FAILED.
- [ ] Rút ổ mạng hoặc cố tình làm lỗi một đích: đích đó phải giữ nguyên bản cũ, không bị xoá dở.
- [ ] Sau khi backup lên U:, máy khác mở tool: được hỏi update và cập nhật được.

---

## 15. Sub tab (27/11)

- [ ] Từng tab Setup, Model, Bake, UV, Proj có thanh tab con đúng như bảng trong README mục 3.
- [ ] Setup: 2 nút Auto Save / Undo nằm ngay đầu tab, không có khung, vẫn hiện đúng trạng thái (xanh hoặc đỏ). Bấm vào vẫn mở đúng trang Preferences.
- [ ] Model: các nút Unhide All, Delete History, Optimize, Freeze, Combine/Detach/Clone, Freeze T/R/S, FCC nằm ngay đầu tab, không có khung, bấm được.
- [ ] UV có 3 tab con:
  - [ ] Tab **Tools** có 2 nhóm Tools và Select by Type, mỗi nhóm có header giống Working Unit.
  - [ ] Tab **Transform**: các nút Set/Scale texel chạy như cũ.
  - [ ] Tab **Unfold / Align** có 2 nhóm Unfold và Align and Snap.
- [ ] Bake có 2 tab con:
  - [ ] Tab **Tools & Bake**: nhãn hiện đủ dấu `&`, có 2 nhóm Tools và LNB (Lan Ngo Bake), mỗi nhóm có header.
  - [ ] Tab **LODs**: tính LOD như cũ.
- [ ] Bấm qua tất cả tab con: nút nào cũng còn và chạy được. Chú ý tab Misc Actions của Model: ô Advance Setting bên trong vẫn thu gọn được.
- [ ] Chọn một tab con, đóng rồi mở lại tool: tool mở lại đúng tab con đó. Riêng UV: nếu lần trước đang ở tab thứ 4 hoặc 5 cũ thì tool tự về tab Tools.

## 16. HS Tool (27/11)

- [ ] Có mạng công ty: tool mở, nếu server có bản mới thì hỏi update như cũ.
- [ ] Không có mạng: tool vẫn mở, Script Editor có dòng `HardSurface Tool: can't reach the server, update check skipped.`
- [ ] Xoá `%TEMP%\HardSurfaceTool_Setting.json` rồi mở khi không có mạng: tool mở với màu mặc định (frame cam, nút xám).
- [ ] Documents nằm trong OneDrive: không còn lỗi `Cannot find file ".../AriCircleVertex.mel"`. Các tab Check, Model, Normal, UV, Bake của HS Tool đều mở được.
- [ ] Check tab > Debug Mesh, UV Checker, Shader Kit (RS Tools): load đúng file trong `maya/<version>/scripts`.
- [ ] (Có mạng) Library: mở được. Nút Edit chỉ bật với user nằm trong danh sách managers, tên lấy theo tên đăng nhập Windows.

## 17. Màu token (27/11)

- [ ] Mở MAX Collections: không có lỗi `Cannot find procedure "MAX_ThemeInitCMD"` hay lỗi khai báo `global float`.
- [ ] Màu đúng như `THEME.md`:
  - [ ] Header nhóm xám tối.
  - [ ] Nút thường xám.
  - [ ] Nút lặp được (bấm G để lặp) màu xám sáng `repeatLast`, đúng như cửa sổ How to use mô tả.
  - [ ] UV Toolkit, Get/Scale texel màu lục.
  - [ ] HS Tool, Checking Tool màu lam.
  - [ ] Nút Axis: Y Up màu lục, Z Up màu lam.
  - [ ] Nút thư mục giữ màu vàng đất.
  - [ ] Color Management ON/OFF giữ màu cũ.
- [ ] Đổi Working Unit: ô đơn vị đang dùng màu xanh active #43ffa3.
- [ ] Attribute Editor: bấm toggle ON thì xanh active, OFF thì đỏ nhạt.
- [ ] Auto Save / Undo: ON xanh lục, OFF đỏ.
- [ ] Mở **riêng** từng cửa sổ (chưa mở MAX Collections, hoặc ngay sau khi mở Maya): SwapTool, Assign Textures, Screenshot, Screenshot Set Up Tool, How to use, Ghost Story Path. Màu phải có đủ, không bị đen.
- [ ] Chữ trên các nút màu sáng (xanh active, lam, lục, cam) đọc được: Maya tự đổi sang chữ tối.

## 71. Máy công ty Maya 2019: trunc, icon, shelf (30/11)

Cài bằng `Install all scripts.bat` (hoặc `Install.bat` → 4), không chép tay.
- [ ] Dòng cài `2019 prefs\shelves done` có thêm `(paths set to this PC: 40 lines ...)`.
- [ ] Shelf Max_Model: các icon PNG tự vẽ hiện đủ (Unhide All, Freeze..., Combine / Detach / Clone, Ari, 2 icon HS Tool).
- [ ] MAX Collections tab Model: các icon SVG (Unhide All, Delete History, Optimize, Freeze...) có màu, không đen / trống. Góc nút lặp lại có icon repeat.
- [ ] MAX UV Groups tab Unwrap: icon của 2 nút Straighten grid shells hiện.
- [ ] Bấm **Save & Bakeup** (scene đã lưu), rồi click chọn object vài lần: không còn lỗi `Invalid call to "trunc"`. Sau 10 phút không Save & Bakeup: nút đỏ "Not saved for 10 min".
- [ ] MAX UV Groups: Auto Unwrap, 2 nút Straighten grid shells chạy không lỗi `next() takes exactly one argument`. Tab Info hiện Coverage kèm chữ "whole shells" (2019 không có numpy, không có dòng Padding / Gap: đúng như vậy).
- [ ] Nếu có Maya 2018: MAX Collections mở được (trước lỗi vì `-minimumHeight`).
- [ ] Máy nhà 2027: shelf, icon, MAX Collections, Auto Unwrap vẫn như cũ.

## 70. MAX Collections: file thành phần chạy riêng mở tool (29/11)

- [ ] Bấm shelf MAX Collections: mở như cũ (check update 1 lần mỗi phiên).
- [ ] Đóng panel. Mở `MAX_CollectionsLib.mel` trong Script Editor, Run: panel mở. Làm lại với `MAX_Collections_UI.mel`, `MAX_Collections_UVUI.mel`, `MAX_Collections_ProjUI.mel`: panel mở, không lỗi đỏ.
- [ ] Tab Proj > Ghost Story: sub tab dựng đủ như trước. Run riêng `GhostStory_Replay_HS_22/_PROJ_Ghost_UI.mel`: panel mở (không có nút nằm lạc ngoài panel).
- [ ] Panel đang mở, Run lại 1 file: chỉ có 1 panel.
- [ ] Dock panel, tắt Maya, mở lại: panel tự dựng lại, không bị 2 panel, không hỏi update lần nữa trong lúc restore.
- [ ] Nút UV Groups trong tab UV vẫn mở MAX UV Groups.
## 69. MAX UV Groups: mọi file chạy riêng mở tool (29/11)

- [ ] Đóng panel. Mở `MAX_UVGroupsLib.mel` trong Script Editor (tab MEL), Run: panel mở.
- [ ] Làm lại với `MAX_UVGroups_UI.mel`, `Unwrap/MAX_UVGroups_UnwrapUI.mel`, `Groups/MAX_UVGroups_Sets.mel`: panel mở, không lỗi đỏ.
- [ ] Tab Python: dán `Unwrap/max_uvgroups_unwrap.py` (hoặc `max_uvgroups_core.py`), Run: panel mở.
- [ ] Panel đang mở, Run lại 1 file: panel dựng lại, chỉ có 1 panel.
- [ ] Dock panel, tắt Maya, mở lại: panel tự dựng lại đủ nội dung, không bị 2 panel, không lỗi.
- [ ] Shelf / nút UV Groups bên MAX Collections vẫn mở tool như cũ.
## 68. MAX UV Groups: 2 nút Straighten lặp được, icon (29/11)

- [ ] Khung Unwrap: nhãn 2 nút xuống dòng ngay trước dấu ngoặc; nút đầu ghi "Straighten grid shells / (rectangle shape)" có icon lưới cong → lưới vuông, rõ nét, không bị cắt; nút thứ 2 "Straighten grid shells (any shape)" có icon lưới cong hình bất kỳ → lưới vuông, rõ nét.
- [ ] Cả 2 nút có góc repeat. Bấm 1 nút rồi chọn shell khác, bấm G: lệnh đó chạy lại.
## 67. MAX UV Groups: Straighten any shape ít méo hơn (29/11)

- [ ] Shell dải cong / vuốt thon (pPlane1): bấm "Straighten grid shells (any shape)", bật UV distortion: màu đều hơn trước rõ (không còn 1 đầu đỏ đậm, 1 đầu xanh đậm), lưới vẫn thẳng.
- [ ] Shell lưới chữ nhật: nút chữ nhật cho kết quả như trước.
## 66. MAX UV Groups: khung Unwrap, 2 nút Straighten grid shells (29/11)

- [ ] Tab Unwrap: dưới Auto Unwrap có khung "Unwrap" với 2 nút, thu gọn / mở lại nhớ trạng thái.
- [ ] Chọn mesh có shell lưới hình chữ nhật, bấm "Straighten grid shells": lưới thẳng; shell hình L / cong bị bỏ qua (dòng lệnh báo skipped).
- [ ] Bấm "Straighten grid shells (any shape)" trên shell dải cong / hình L / có ô chia tam giác (như ảnh 1 → ảnh 2): lưới thẳng, các bậc thẳng hàng.
- [ ] Chọn face của 1 shell rồi bấm: chỉ shell đó đổi. Ctrl+Z 1 lần hoàn tác hết. Không chọn gì: warning "Select meshes...".
- [ ] Auto Unwrap cho kết quả như trước.
## 65. MAX UV Groups: bước 4 Close slits (29/11)

- [ ] Tab Unwrap: khung mô tả 14 bước, dòng 4 "Close slits inside a shell (hard edges stay cut) > Unfold again", chữ không bị cắt; check box ghi step 5, step 9, steps 10-12.
- [ ] Quai chữ Y (BakeSet_5): không còn khe ở chỗ chia nhánh.
- [ ] Khe trên hard edge vẫn cắt; cầu, xuyến, trụ kín không bị khép.
- [ ] Dòng lệnh báo "N slit edges sewn".
## 64. MAX UV Groups: may khe cụt trong shell (29/11)

- [ ] Tab Unwrap: dòng 3 ghi "Sew soft edges back + close slits (never a tube / ball) > Unfold".
- [ ] Mesh có khe cụt cạnh mềm trong một shell (như ống quần): sau Auto Unwrap khe được may kín, shell không méo thêm.
- [ ] Khe trên hard edge vẫn giữ cắt. Cầu, trụ có nắp: vẫn mở, không thành ống / khối kín.
- [ ] Dòng lệnh báo "N slit edges sewn" khi có khe được may.
## 63. MAX UV Groups: file chia vào thư mục theo tab (29/11)

- [ ] Bấm nút UV Groups (shelf hoặc MAX Collections): panel mở, Script Editor không có `missing` / `could not load`.
- [ ] Mỗi tab bấm thử 1 nút: Unwrap (Auto Unwrap), Group & Pin (New group, Select UV as), Layout (Layout + Result), Info (đổi selection thì số đổi theo).
- [ ] Dock panel, tắt và mở lại Maya: panel tự dựng lại đủ nội dung.
- [ ] Máy chưa restart Maya từ trước khi đổi: vẫn chạy (module cũ tự nạp lại từ thư mục mới).
## 62. MAX UV Groups: bỏ Match UV (29/11)

- [ ] Tab Unwrap: check box Stack similar ghi "(steps 9-11)"; khung mô tả 13 bước, không còn dòng Match UV, chữ không bị cắt.
- [ ] Chạy Auto Unwrap trên cả 19 mesh BakeSet_*_Low: không shell nào bị dẹp thành đường (nhất là BakeSet_2 / 6 / 7 / 13 / 17).
- [ ] Dòng lệnh không còn chữ "matched". Shell giống nhau vẫn chồng lên nhau, được orient lại và pack vuông.
## 61. MAX UV Groups: Match UV theo hình, pack vuông (29/11)

- [ ] Tab Unwrap: check box Straighten (step 4), mirror (step 8), Stack similar (steps 9-12); khung mô tả 14 bước.
- [ ] Mesh có mảnh to bất thường + nhiều mảnh nhỏ: khung UV của mỗi mesh gần vuông, mảnh nhỏ lấp vào khoảng trống cạnh / dưới mảnh to, không đè.
- [ ] Các shell giống nhau trùng khít tuyệt đối (zoom sát vào điểm), shell khác hình không bị kéo về nhau.
- [ ] Shell đã stack được orient lại, shell lẻ giữ nguyên hướng của bước 6.
- [ ] Mesh đối xứng: 2 nửa chồng nhau và không còn chỗ trống chỗ nửa âm cũ.
- [ ] Bỏ tick Stack similar: không stack, không match, không pack.
## 60. MAX UV Groups: làm thẳng shell lưới (29/11)

- [ ] Tab Unwrap có 3 check box: "Straighten grid shells (step 4)", Stack similar (step 8), mirror (step 9). Khung mô tả 11 bước.
- [ ] Mesh trụ / ống / dải lưới tứ giác (kể cả lưới có vài ô bị chia đôi thành tam giác): sau Auto Unwrap shell thân là lưới thẳng hàng, đường chéo nằm gọn trong ô.
- [ ] Nắp quạt tam giác, mặt có lỗ, cầu: vẫn giữ kết quả Unfold, không bị làm thẳng.
- [ ] Dòng lệnh báo "N grid shells straightened". Ctrl+Z một lần hoàn tác hết.
- [ ] Bỏ tick Straighten: UV như trước (không làm thẳng).
## 59. MAX UV Groups: pack lại sau Stack Similar (29/11)

- [ ] Không còn check box Orient; còn 2 check box Stack similar (step 7) và mirror (step 8).
- [ ] Mesh nhiều phần giống nhau: sau Auto Unwrap vùng UV của mesh gọn, không lỗ, không đè; các shell giống nhau vẫn chồng khít.
- [ ] Bỏ tick Stack similar: không chồng, không pack (UV như sau Unstack).
## 58. MAX UV Groups: Orient shell đúng trục (29/11)

- [ ] Có check box "Orient shells to axes (step 5)", khung mô tả 10 bước.
- [ ] Trụ đứng, trụ nằm ngang, object xoay nghiêng: thân trụ dựng đứng trong UV (trục dài theo V), mặt chữ / chi tiết trên texture không lộn ngược.
- [ ] Hộp: các mặt bên đứng thẳng, mặt sau không bị lật ngược sau Stack Similar; nắp trên / đáy cùng hướng.
- [ ] Mesh có phần giống nhau vẫn chồng (Stack Similar), mesh trái / phải soi gương không bị chồng nhầm.
## 57. MAX UV Groups: Stack Similar + khung thu gọn (29/11)

- [ ] Tab Unwrap: 2 check box (Stack similar step 6, mirror step 7) trên nút, khung "What Auto Unwrap does" dưới nút, mặc định đóng, mở ra thấy 9 bước, đóng mở panel vẫn nhớ.
- [ ] Mesh có nhiều phần giống nhau (bulông, nan): bật Stack similar thì các shell giống nhau chồng lên nhau; tắt thì không. Shell của 2 mesh khác nhau không chồng nhau.
## 56. MAX UV Groups: block theo số mesh, tự tăng (29/11)

- [ ] 4 mesh cùng cỡ: mỗi mesh 5×5 ô (một góc tile). 9 mesh cùng cỡ: 3×3. 25 mesh: 2×2.
- [ ] Mesh to nhỏ lẫn lộn: mesh lớn nhất được block lớn hơn mức khởi đầu, mesh nhỏ chui vào khe, tile 0-1 kín, không chồng nhau.
- [ ] Dòng lệnh báo "biggest mesh NxN of 10 cells per tile".
## 55. MAX UV Groups: mirror UV mesh đối xứng (29/11)

- [ ] Mesh đối xứng (nhân vật, vũ khí đối xứng): 2 nửa chồng khít trong UV, checker 2 bên soi gương nhau. Dòng lệnh: "mirrored UVs: <mesh> (local X)".
- [ ] Mesh đã sửa lệch một bên: không mirror, dòng lệnh "no mirror: <mesh>: not symmetric".
- [ ] Qua Layout: 2 nửa đi chung một khối (Auto Group Overlapping).
- [ ] Bỏ tick "Auto detect mirror meshes": mesh đối xứng không chồng 2 nửa nữa; đóng mở panel vẫn nhớ tick.
## 54. MAX UV Groups: may soft edge + Unfold (29/11)

- [ ] Hình trụ có cạnh nắp cứng: thân thành 1 tấm phẳng (chừa 1 đường dọc), 2 nắp riêng, checker không méo nhiều.
- [ ] Sphere / mesh tròn mềm: 1 tấm phẳng, không chồng UV.
- [ ] Donut / mesh có quai: dòng lệnh hiện warning tên mesh.
- [ ] Danh sách bước trong tab có bước 3 "Sew soft edges back ... > Unfold".
## 53. MAX UV Groups: Unwrap tab đầu, cùng texel (29/11)

- [ ] Tab theo thứ tự Unwrap · Group & Pin · Layout. Mở lại panel: đúng tab đang dùng lần trước. Selection Info (trong Layout) vẫn cập nhật theo selection.
- [ ] Tab Unwrap không còn ô Texel / Map size / Grid, chỉ mô tả + nút.
- [ ] Chọn mesh to nhỏ khác nhau, Auto Unwrap: mesh to nhất lấp khối của nó, mesh khác nhỏ theo tỉ lệ, checker cùng cỡ ô trên mọi mesh (cùng texel). Dòng lệnh báo texel.
## 52. MAX UV Groups: tab Unwrap (28/11)

- [ ] UV Groups có tab thứ 3 Unwrap, khung Auto Unwrap với Texel 10 / Map size 2048 / Grid 10, nút xanh. MAX Collections không còn tab Unwrap.
- [ ] Chọn 3 mesh: mỗi mesh 1 khối 5×5 ô (nửa tile). 10 mesh: khối 4×4, tràn sang U 1-2 / V 1-2. 14 mesh: 3×3. 20+ mesh: 2×2. Không mesh nào vượt quá 2 theo U hay V, hard edge thành đường cắt UV, shell không chồng nhau.
- [ ] Ctrl+Z một lần: UV trở lại như trước. Đổi Texel / Grid, đóng mở tool: giữ số. Mở lại panel khi đang ở tab Unwrap: mở đúng tab đó.
- [ ] Không chọn gì bấm Auto Unwrap: chỉ hiện warning.
## 51. Đổi tên file `<Tool>_<Phần>` (28/11)

- [ ] Bấm shelf MAX Collections: mở bình thường, Script Editor không có `missing ...` / `failed`. Đủ 5 tab, màu header / dải màu đúng (Theme), hàng nút chia đều và lưới Model > Tools tự thêm cột khi kéo rộng (Widgets).
- [ ] Bấm thử nút mỗi tab (lệnh trong `MAX_Collections_<Tab>Cmd.mel`), Ghost Story sub tab. Chuột phải Save & Bakeup > Open SETUP script: mở đúng thư mục.
- [ ] SwapTool, Assign Textures, Screenshot, How to use?: mở được, đúng màu.
- [ ] UV Groups: mở panel, đủ tab, màu xanh nút Layout, Layout chạy.
- [ ] Tắt Maya khi 2 tool đang dock, mở lại: cả 2 tự dựng lại.
## 50. MAX Collections: tách MAX_CollectionsLib.mel theo tab (28/11)

- [ ] Bấm shelf MAX Collections: tool mở bình thường, Script Editor không có `MAX Collections: missing ...` hay `... failed`.
- [ ] Đủ 5 tab Setup / Model / Bake / UV / Proj, đúng thứ tự, mỗi tab có dải màu, sub tab mở lại đúng tab dùng lần cuối.
- [ ] Setup: nút Auto Save / Undo / Color Management / Axis / Unit hiện đúng trạng thái scene. UV: Map size / Texel nạp đúng số đã lưu. Proj: Server Location hiện đúng đường dẫn của scene.
- [ ] Bấm thử vài nút mỗi tab, Save & Bakeup (đổi nhãn giờ bakeup), menu File / Others / Error Fix.
- [ ] Tắt Maya khi tool đang dock, mở lại: tool tự dựng lại.
- [ ] Maya 2018: tool mở được.
## 49. MAX UV Groups: tab con Layout Result / Selection Info, + Padding, Smart (28/11)

- [ ] Panel còn 2 tab: Group & Pin / Layout. Dưới nút Layout có 2 tab con Layout Result / Selection Info, cao 24px như tab chính.
- [ ] Ô Shell padding / Tile padding / Layout Time / ô số Keep parts gọn, không giãn; thanh trượt Keep parts vẫn giãn. "Keep parts / together" 2 dòng cùng hàng. Layout Time mặc định 60 (máy chưa lưu số).
- [ ] Không còn dòng thông báo dưới đáy panel. New group / Layout: chữ hiện ở dòng lệnh dưới đáy Maya; lỗi hiện vàng.
- [ ] Layout MAX: Result có + Padding, số % đậm màu xanh. Selection Info chọn đúng các shell đó: Coverage và + Padding ra cùng số với Result.
- [ ] Click mẫu #2: thứ tự dòng giữ nguyên (Result #2 of 5 ở đầu). Panel 300px: ảnh mẫu 2 cột.
- [ ] Panel 300px, tab Layout (cả 2 tab con): không có thanh cuộn ngang, dropdown / nút Layout không tràn ra ngoài.
- [ ] Đổi Packer: nút Layout đổi chữ 2 dòng (MAX: keeps groups and pins; Smart / Maya: keeps groups, not pins), tooltip đổi theo.
- [ ] Rê chuột lên tên dòng (Coverage, + Padding...): có tooltip giải thích.
- [ ] Smart, Rotate tắt, có group: không shell nào bị xoay, group giữ hình.
## 48. MAX UV Groups: tab Info, bố cục, tab cao, đếm giây (28/11)

- [ ] Tab cao bằng tab của MAX Collections (24px), có 3 tab: Group & Pin / Layout / Info.
- [ ] Tab Layout: chữ canh trái, ô / dropdown thẳng cột, dropdown Rotate thẳng với Packer. Keep parts together ở dòng riêng. "Layout Time ... seconds". Nút Layout màu xanh.
- [ ] Layout MAX 30s: cửa sổ tiến trình ghi `12 / 30 s ...` và số chạy lên.
- [ ] Tab Info, Update on selection bật: chọn 1 mesh rồi vài shell trong UV Editor: số đổi theo. Chọn cả Colt 357: Gap ghi "click Get", bấm Get thì có số.
- [ ] Sau Layout, sang Info chọn đúng các shell vừa xếp: Coverage gần số Result (thấp hơn tối đa khoảng 1%), + Padding cao hơn Coverage.
- [ ] Tắt Update on selection: đổi selection không đo nữa; mở lại panel vẫn nhớ.
## 47. MAX UV Groups: tách file, nhanh hơn, Texel (28/11)

- [ ] Đóng panel, bấm lại **UV Groups**: panel mở bình thường, Script Editor không báo thiếu file (`MAX UV Groups: missing ...`).
- [ ] Mở lại Maya khi panel đang dock: panel tự dựng lại.
- [ ] Mọi nút cũ (New / Add / Remove / Rename / Ungroup, Select UV as, Lock pins, Select overlapping shells, Layout, 5 mẫu) chạy như trước.
- [ ] Layout MAX 30s trên Colt 357: Result có dòng **Texel** (px/cm và px/m); mép trên đỡ lởm chởm hơn bản trước. Click mẫu #2: dòng Texel đổi theo.
- [ ] Sửa một file `.py` của tool (thêm dòng trống) rồi bấm Layout: chạy được, không phải tắt Maya.

## 46. MAX UV Groups: 5 mẫu, Keep parts together, size tiers, Layout theo vùng chọn (28/11)

- [ ] Tab Group & Pin: khung tên **Auto Group Overlapping**, checkbox **Auto select whole Auto Group Overlapping**.
- [ ] Packer có 4 mục: MAX (exact), MAX (size tiers), Smart, Maya. Ai đã chọn Smart / Maya trước đây thì vẫn thấy đúng mục đó.
- [ ] Thanh trượt **Keep parts together** (0–100): mờ khi chọn Smart / Maya.
- [ ] Colt 357, chọn các shell trong ô 0-1 (không chọn bản copy ở U 1–2) → Layout MAX: bản copy ở U 1–2 đứng yên; mép trên phẳng hơn bản cũ.
- [ ] Khung Result: các dòng số liệu + hình thu nhỏ `#1 65.9%`, `#2 …` (mỗi mesh một màu), #1 sáng. Click #2: UV đổi sang mẫu 2, dòng Result ghi `#2 of N`, hình #2 sáng. Ctrl+Z: về lại #1.
- [ ] Keep parts together 50%: shell cùng mesh (cùng màu trong hình thu nhỏ) nằm gần nhau hơn lúc 0%.
- [ ] MAX (size tiers): Result có dòng Tiers (large / medium / small / tiny).
- [ ] Sửa UV (cắt shell) rồi click một hình thu nhỏ: báo phải Layout lại, không làm hỏng UV.

## 45. MAX UV Groups: Auto Group select, Lock pins, undo (28/11)

- [ ] Đầu tab Group & Pin: **Auto select whole Group / Pin** và **Auto select whole Auto Group** (cả hai bật). Khung pin tên **Pins**, có checkbox **Lock pins** (tắt).
- [ ] Tắt "Overlapping shells move as one block": checkbox Auto select whole Auto Group mờ đi.
- [ ] 2 mesh chồng UV lên nhau (duplicate), cùng hiện trong UV Editor: click 1 shell thì shell đè của mesh kia cũng được chọn. Ctrl+click bỏ: cả chồng bỏ chọn.
- [ ] Group có shell nằm đè shell khác: click 1 shell của group thì chọn cả group + các shell đè.
- [ ] Bật Lock pins: click / kéo khung qua shell pin trong viewport và UV Editor thì shell pin không được chọn, không Move được. Click dòng Pin_01 trong danh sách: chọn được, Move được; Shift+click thêm shell khác vẫn giữ pin.
- [ ] Click shell làm cả group được chọn, rồi Ctrl+Z: vùng chọn lùi về trước lần click (không kẹt lại ở cả group).

## 44. MAX UV Groups: 1 shell / 1 group, chọn cả group, Result, repeat last (28/11)

- [ ] Tab Group & Pin: trên cùng là Select UV as và checkbox **Auto select whole group / pin** (bật). Hàng nút dưới danh sách: New / Add / Remove, rồi Rename / Ungroup (Unpin). Không còn Clean, Refresh.
- [ ] Chọn 1 UV của shell 1 + shell 2, 3 → New group: Group_01 có 3 shells (cả shell, không phải vài face).
- [ ] Chọn shell 2, 4, 5 → New group: Group_02 có 3 shells, Group_01 còn 2; status ghi `Moved from Group_01 (1)`.
- [ ] Add hết shell của một group sang group khác: group cũ tự biến mất. Ctrl+Z: về lại đúng 1 bước.
- [ ] Auto select bật: click shell 1 trong viewport / UV Editor thì cả Group_01 được chọn, dòng Group_01 sáng. Ctrl+click bỏ shell 1: cả group bỏ chọn. Click ra chỗ trống: danh sách bỏ chọn.
- [ ] Auto select tắt: click shell 1 chỉ sáng dòng Group_01, chọn đúng 1 shell; Remove lấy riêng shell đó ra.
- [ ] New group xong, chọn shell khác rồi nhấn G: tạo Group tiếp theo. Nút New group / New pin có icon góc repeat-last.
- [ ] Mở file khác / New Scene khi panel đang mở: danh sách đổi theo file mới. Undo / Redo: số shell đúng.
- [ ] Layout: khung **Result** dưới nút Layout, mỗi dòng một thông tin (Shells, Coverage, Gap, Time, Pinned). Đóng mở panel: Result vẫn còn.
- [ ] Scene cũ có shell nằm ở 2 group: dòng ghi `also in Group_xx`; Result của Layout có Warning gộp khối.

## 43. MAX UV Groups: khe đúng padding, Map settings / Layout settings (28/11)

- [ ] Đóng panel, bấm lại **UV Groups**: không kéo hẹp quá 300px được.
- [ ] Danh sách Groups / Pins ghi `Group_01  (3 shells)` (1 shell thì `(1 shell)`).
- [ ] Tab Layout có 2 khung thu gọn **Map settings** (Map size, Shell padding, Tile padding) và **Layout settings** (Packer, Time, Rotate, Scale); nút Layout ở dưới, ngoài khung. Không còn ô Quality.
- [ ] Lần mở đầu: Rotate và Scale off, Map 2048 có Shell padding 8, Tile padding 4.
- [ ] Đổi Map size: 4096 → 16 / 8, 1024 → 4 / 2, 512 → 2 / 1. Sửa tay padding rồi đóng mở panel: vẫn giữ số đã sửa.
- [ ] Layout bằng MAX: dòng kết quả có `Gap min 8.0 px, typical 8.0 px` (map 2048). Soi UV Editor: shell đặt chéo nhau không còn sát hơn padding; khe giữa 2 cạnh đối diện nhìn bằng nhau.
- [ ] Có pin: pin đứng yên, khe tới pin cũng đúng padding.
- [ ] Shell cách mép tile đúng Tile padding.

## 42. MAX UV Groups: Select UV as, tên, khung thu gọn (28/11)

- [ ] Nút **Select UV as** trên cùng: mặc định "UV Shell". Click group / pin / "Select overlapping shells": chọn cả shell ở chế độ UV Shell. Bấm nút thành "UV Vertices": các lần chọn sau chọn điểm UV của cả shell; vùng đang chọn cũng đổi theo.
- [ ] New group / New pin ra `Group_01`, `Pin_01`. Scene có set cũ `UVG_Group01` / `UVP_Pin01`: mở panel thấy đổi thành `Group_01` / `Pin_01`, group vẫn giữ khi Layout.
- [ ] Groups / Pins / Auto group thu gọn được; đóng mở panel vẫn giữ trạng thái.
- [ ] Kéo rộng / hẹp panel (nổi hoặc dock): danh sách, nút, ô chọn giãn theo; panel thấp thì tab tự có thanh cuộn; dòng báo kết quả luôn ở đáy.
## 41. MAX UV Groups: 2 tab con, danh sách pin, số lượng (28/11)

- [ ] Panel có 2 tab: Group & Pin, Layout. Đổi tab, đóng mở lại panel: mở đúng tab lần trước.
- [ ] Groups và Pins đều có danh sách dạng `UVG_Group01  (3 shells, 120 UVs, 60 faces)`; số khớp với số shell / UV / face thấy trong UV Editor.
- [ ] Click một group / pin: UV Editor chọn ở chế độ UV Shell (cả shell sáng lên, không phải từng điểm UV).
- [ ] New pin / Add / Remove / Rename / Unpin / Clean chạy như bên group. Scene cũ có pin bản đầu: mở panel thấy `UVP_Pin01`.
- [ ] Layout bằng MAX: shell trong mọi pin đứng yên.
## 40. MAX UV Groups: nhãn padding (27/11)

- [ ] Panel hiện Shell padding / Tile padding (px), rê chuột có chú thích. (Tô màu shell đã gỡ.)

## 39. MAX UV Groups: bộ xếp MAX / Smart, ghim (27/11)

- [ ] Packer MAX, Time 30: thanh tiến trình chạy thật (lượt, số khối), xong đúng khoảng 30 giây, panel báo độ phủ %. 0 khối đè, nằm trong 0-1 đúng margin.
- [ ] Esc giữa chừng: dừng, giữ kết quả tốt nhất đã tìm (hoặc báo không xếp được nếu chưa xong lượt nào).
- [ ] So độ phủ: Maya / Smart / MAX trên cùng một mesh (mở lại file gốc giữa các lần): MAX cao nhất.
- [ ] Chọn shell > Pin > Layout bằng MAX: shell ghim đứng yên, shell khác xếp quanh, không đè. Packer Smart / Maya: panel báo ghim không được giữ.
- [ ] Tắt Rotate: không khối nào xoay (kể cả xoay gọn trước). Tắt Scale: kích thước tương đối giữ nguyên.
- [ ] Maya 2018 (không numpy): chọn MAX tự chạy Smart, panel ghi rõ.
## 38. MAX UV Groups (27/11)

- [ ] MAX Collections > UV > Tools > **UV Groups**: panel mở, dock được vào cạnh Maya / tab cạnh Attribute Editor. Tắt mở Maya khi đang dock: panel tự dựng lại.
- [ ] Chọn vài shell trong UV Editor > **New group**: list có `UVG_Group01`. Click group: chọn lại đúng các shell đó. Double click: đổi tên.
- [ ] Add / Remove / Ungroup / Clean chạy đúng. Một face không nằm ở 2 group.
- [ ] **Select overlapping shells**: chọn đúng các shell đè lên nhau, shell chỉ chạm cạnh không bị chọn.
- [ ] Chọn mesh > **Layout (keep groups)**: group và shell chồng nhau không rã ra, không khối nào đè lên nhau, nằm trong 0-1. Ctrl+Z một lần về như cũ.
- [ ] Tắt Rotate: không khối nào xoay. Tắt Scale: kích thước tương đối giữa các shell giữ nguyên.
- [ ] Mesh có history và mesh đã Delete History đều chạy; lưu file, mở lại vẫn đúng.
- [ ] Nhiều mesh chọn cùng lúc: xếp chung một khung, group gồm shell của 2 mesh vẫn giữ nguyên.
## 37. Dải màu tab dính trên cùng (27/11)

- [ ] Dải màu 3px nằm ngay dưới thanh tab chính, đúng màu từng tab (Setup xám đậm, Model cam, Bake đỏ cam, UV lục, Proj tím). Đổi tab thì đổi màu.
- [ ] Cuộn nội dung xuống: dải vẫn đứng yên trên cùng. Script Editor không có warning `maxColumnLayout`.

## 36. Thanh màu dọc bên trái tab (27/11)

- [ ] Mỗi tab chính có thanh màu 3px dọc mép trái suốt chiều cao nội dung (Setup xám đậm, Model cam, Bake đỏ cam, UV lục, Proj tím). Không còn dải ngang ở trên.
- [ ] Đổi tab con / thu gọn nhóm / kéo panel: thanh vẫn kéo dài đúng. Nút sát mép trái vẫn bấm được, không bị thanh che.

## 35. Tab Bake 3 nhóm thu gọn (27/11)

- [ ] Tab Bake: không còn tab con, có 3 nhóm Tools / LNB / LODs, bấm header thu gọn / mở được.
- [ ] Thu gọn một nhóm, đóng mở lại tool: nhóm đó vẫn thu gọn.
- [ ] Create BakeSet, Export, tính LOD vẫn chạy như cũ.

## 34. craIcons tìm kiếm, nhóm (27/11)

- [ ] Shelf Max_Model > Icon Finder: cửa sổ mở, menu nhóm có số đếm, lưới hiện icon, dòng đếm đúng.
- [ ] Gõ `poly` rồi `poly bevel`: lọc ngay khi gõ. Nút x xoá ô tìm kiếm, hiện lại tất cả.
- [ ] Đổi nhóm (ví dụ Node types, Other): lưới đổi theo, kết hợp được với ô tìm kiếm.
- [ ] Bấm một icon: tên in ra Script Editor và nằm trong ô "Selected".
- [ ] Kéo to / nhỏ cửa sổ: số cột lưới đổi theo.
- [ ] Load All Maya icons: hiện đủ hết icon, nền lưới tối #222. Gõ tìm kiếm vẫn đủ nhanh.
## 33. Nền nút Repeat Last (27/11)

- [ ] Mọi nút lặp trong panel có nền xám #505050 (hơi sáng hơn nền panel, tối hơn nút thường) và icon repeat-last góc dưới trái.
- [ ] Screenshot, SwapTool, How to use: nút lặp cũng nền #505050.

## 32. Tab cao hơn (27/11)

- [ ] Thanh tab chính và các thanh tab con cao khoảng 24px, chữ nằm giữa, vẫn bấm chuyển tab bình thường. Script Editor không có warning `maxTabLayout`.
- [ ] Click sang viewport rồi quay lại: tab vẫn cao.

## 31. Nhắc Save & Bakeup mới, dải Setup (27/11)

- [ ] Mở tool: nút Save & Bakeup màu thường dù đã lâu chưa bakeup. Đợi hơn 10 phút, click chọn object: vẫn thường (chưa bakeup lần nào).
- [ ] Bấm Save & Bakeup (scene đã lưu): nhãn "Last Bakeup...". Hơn 10 phút sau, click chọn object: nền đỏ, chữ trắng, "Not saved for 10 min". Hơn 20 phút: "20 min".
- [ ] Bấm Save & Bakeup lại: về màu thường, chữ thường, nhãn "Last Bakeup" mới.
- [ ] Đóng mở lại tool, hoặc mở scene khác: nút về thường, không đếm tiếp.
- [ ] Ctrl+S thường không làm bắt đầu đếm.
- [ ] Tab Setup có dải màu xám đậm ở đầu. Dưới dải màu mọi tab có khoảng trống 10px.
## 30. Màu chữ tab, Bake checkbox (27/11)

- [ ] Mở từng tab chính: ngay dưới thanh tab có dải màu 3px (Model cam, Bake đỏ cam, UV lục, Proj tím, Setup không có), giãn theo bề ngang, focus sang Maya không mất.
- [ ] Bake > Tools && Bake: checkbox Combine Objects nằm trên vạch ngăn, không có nền đen. Create BakeSet vẫn đọc đúng checkbox.

## 29. Vạch ngăn 20px (27/11)

- [ ] Mọi vạch ngăn trong panel cao 20px.
- [ ] Tab Model: có vạch giữa hàng Freeze (Unhide…Freeze) và hàng Combine, và giữa Clone và Freeze Translate. Các hàng vẫn chia đều 1/4, 1/3.

## 28. Cỡ tối thiểu panel (27/11)

- [ ] Kéo hẹp panel nổi: không nhỏ hơn 330px ngang, 600px dọc. Dock vào cạnh Maya vẫn được.

## 27. Tools icon dọc (27/11)

- [ ] Model > Tools: mọi nút icon ở trên, chữ ở dưới, chữ 3 dòng (Select Edge Loop Ring, Same Position Selector) không bị cắt.
- [ ] Panel mặc định khoảng 3 cột, kéo rộng thêm cột. Icon repeat-last vẫn ở góc dưới trái các nút lặp.

## 26. Góc Repeat Last (27/11)

- [ ] Nút lặp không có màu nền riêng, góc **dưới trái** có icon `repeat-last.svg` 10px, nét rõ.
- [ ] How to use: nút mẫu "CAN do Repeat Last" có góc xám, bấm G vẫn đếm. Screenshot, SwapTool, Ghost Story mở được, không lỗi.
- [ ] Kéo rộng / hẹp panel, thu gọn Ari Tools: tam giác vẫn bám góc dưới trái.

## 25. Sửa objectTypeUI, Ari Tools thu gọn (27/11)

- [ ] Mở tool: Script Editor không còn lỗi `objectTypeUI`. Auto Save / Undo, Working Unit, path... hiện đúng trạng thái (phần nạp chạy hết).
- [ ] Freeze Translate / Rotate / Scale: icon trái, chữ phải, vẫn có góc xanh và bấm G lặp được.
- [ ] Setup > Start: không còn vạch giữa các header Working Unit / Background Color / Camera.
- [ ] Model > Tools: có frame "Ari Tools (cgjishu)" ngay dưới nhóm Speed Cut, bọc nhóm Split Polygon và nhóm Circle Vertex... Thu gọn rồi đóng mở tool: vẫn thu gọn. Mở ra: lưới vẫn tự thêm cột.
## 24. MAX Widgets, góc nút Repeat Last (27/11)

- [ ] Tool load đủ, Script Editor không có warning `maxFormLayout` / `maxWidgets` hay lỗi Python.
- [ ] Mọi nút lặp (màu #505050: FCC, Freeze T/R/S, Combine/Detach/Clone, Moving Zero, Create Instance, Snap, Bake Pivot, unBevel, Split Polygon..., các nút lặp tab UV) có tam giác xanh #43ffa3 ở góc trên phải. Nút thường không có.
- [ ] Bấm ngay vào góc tam giác vẫn ăn vào nút. Bấm G vẫn lặp lệnh.
- [ ] Kéo rộng / hẹp panel: tam giác luôn bám góc trên phải. Lưới Tools vẫn tự thêm / bớt cột, các hàng chia đều vẫn đúng.
- [ ] Đóng mở lại tool vài lần: góc không bị vẽ chồng đậm dần, Maya không chậm dần.
## 23. Separator 10px, icon SVG (27/11)

- [ ] Mọi vạch ngăn trong panel (Setup, Model, Bake, UV, Proj, Ghost Story) cao đều 10px, có khoảng thở trên dưới.
- [ ] 4 nút đầu tab Model (Unhide All, Delete History, Optimize, Freeze) hiện icon SVG mới, nét không vỡ, không bị cắt khi kéo rộng panel.
- [ ] Mở trên Maya 2018 nếu còn dùng: icon SVG có hiện không.
- [ ] Shelf Max_Model (cài lại shelf): Unhide All, Optimize Scene Size, Freeze Transformations hiện icon SVG.

## 22. Lưới Tools tự làm, Misc Actions, màu header, divider (27/11)

- [ ] Tool load đủ, Script Editor không có warning "responsive grid unavailable" hay lỗi Python.
- [ ] Model > Tools: không còn ô trống. Nhóm 1 có đủ Screenshot, Assign Textures; nhóm 3 có Sort Outliner.
- [ ] Kéo rộng / hẹp panel: số cột trong cả 4 nhóm Tools đổi theo (khoảng 3 cột ở bề ngang mặc định), nút giãn đều, khe 1px, không thừa hàng trống.
- [ ] Đóng mở lại tool vài lần rồi kéo panel: vẫn chạy, không chậm dần.
- [ ] Misc Actions: Moving Zero / Duplicate với Create Instance / Instance to Object có khe 1px giữa 2 hàng.
- [ ] Snap 2 Points / Snap 3 Points / Snap Together mỗi nút 1/3, chuột phải vẫn có Option.
- [ ] Header nhóm: Setup xám như cũ, Advance Setting (Model) ngả cam, Bake ngả đỏ cam, UV ngả lục, Color ID Table (Proj) ngả tím. Chữ header đọc rõ.
- [ ] Có vạch `in` phía trên thanh tab con ở Setup, Model, UV, Proj.

## 21. Hàng nút chia đều, tab Tools tự thêm cột (27/11)

- [ ] Tool load đủ, Script Editor không lỗi đỏ (nhất là `MAX_EqualColumnsCMD`).
- [ ] Kéo rộng / hẹp panel, các hàng sau luôn chia đều và giãn theo:
  - [ ] Auto Save / Undo, Color Management / Axis: mỗi nút 1/2.
  - [ ] Unhide / Delete History / Optimize / Freeze: mỗi nút 1/4.
  - [ ] Combine / Detach / Clone và Freeze T / R / S: mỗi nút 1/3, 2 hàng.
  - [ ] FCC: chiếm 1/3 bên trái.
  - [ ] Moving Zero / Duplicate Special, Create Instance / Instance to Object: mỗi nút 1/2.
- [ ] Giữa các nút có khe 1px. Chiều cao hàng đúng (không bị dẹt, không cao thừa).
- [ ] Nút trạng thái Auto Save / Undo vẫn đổi màu và chữ đúng. Chuột phải Optimize / Freeze vẫn có menu Options.
- [ ] Model > Tools: panel hẹp thì 3 cột, kéo rộng ra thành 4, 5, 6 cột và tự xuống hàng (không còn 1 hàng dài kèm thanh cuộn ngang). Xem giữa các nút còn khe 1px không.

## 20. Panel giãn theo bề ngang (27/11)

- [ ] Kéo rộng panel MAX Collections: thanh tab con, header nhóm (Working Unit, Camera...), nút UV Toolkit, các nút Checking Tool, ô Server path giãn theo.
- [ ] Các hàng nút cố định (Working Unit, Color Management / Axis, lưới nút) giữ nguyên kích thước, đúng như dự tính.
- [ ] Kéo hẹp dưới 275px: hiện thanh cuộn ngang, nội dung không bị bóp.
- [ ] Cuộn dọc vẫn chạy bình thường khi tab dài hơn panel.

## 19. Khe 1px giữa các nút (27/11)

- [ ] Tool load đủ cả 5 tab, không lỗi đỏ.
- [ ] Color Management / Axis, Working Unit, Combine / Detach / Clone + Freeze T/R/S, các lưới trong Model > Tools: giữa các nút có khe khoảng 1px, cả ngang lẫn dọc.
- [ ] Bề ngang tool không đổi, không có thanh cuộn ngang.
- [ ] Working Unit: Reset Grid và nút option cao bằng 2 hàng nút đơn vị. Nút đơn vị đang chọn vẫn đổi màu đúng.
- [ ] Chuột phải các nút trong Model > Tools vẫn có menu (How to use, Source link).

## 18. Nhắc Save & Bakeup (27/11)

- [ ] Mở scene, làm việc bình thường (chọn object/component) hơn 10 phút: nút Save & Bakeup chuyển đỏ, rê chuột vào thì tooltip báo "No Save & Bakeup for 10 minutes or more".
- [ ] Bấm Save & Bakeup: nút về màu xám ngay, 10 phút sau lại đỏ.
- [ ] Mở scene khác hoặc File > New: nút về xám.
- [ ] Đóng mở lại tool: thời gian đếm vẫn giữ (không bị reset chỉ vì mở lại tool), không có lỗi trong Script Editor.
- [ ] Bakeup bị chặn vì đủ 9999 bản: nút vẫn đỏ (không reset).

---

## Nếu cần quay về bản cũ
1. Xoá `Documents/maya/scripts/MayaTools`, đổi `MayaTools_old` lại thành `MayaTools`.
2. Copy lại thư mục `FileInformation` đã sao lưu. Các file `.mel` cũ vẫn còn nguyên, bản mới không xoá chúng.
3. Map Size và Texel đã nằm trong optionVar `MAX_MapSize` / `MAX_Texel`. Bản cũ không đọc tới hai optionVar này nên không ảnh hưởng gì.
