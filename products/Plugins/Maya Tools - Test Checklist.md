# MAX Collections: checklist test (18–19/11/2026)

Các bản sửa từ hôm qua tới nay chưa được chạy trong Maya lần nào. Mục nào sai thì ghi lại 3 thứ: tên mục, dòng lỗi đỏ trong Script Editor, và mày đang ở Maya bản nào.

---

## 0. Chuẩn bị (bắt buộc làm trước)

- [ ] **Sao lưu bản đang chạy.** Trên máy test, đổi tên `Documents/maya/scripts/MayaTools` thành `MayaTools_old`.
- [ ] **Sao lưu dữ liệu.** Copy riêng thư mục `Documents/maya/scripts/FileInformation` ra chỗ khác. Bản mới sẽ chuyển dữ liệu từ thư mục này sang định dạng mới.
- [ ] **Copy bản mới vào.** Copy `products/Plugins/Maya Tools/maya/scripts/MayaTools` từ repo vào `Documents/maya/scripts/`.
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

- [ ] Menu **UI Color > Frame Color**: đổi màu, mọi frame đổi theo, kể cả các frame tab Project. **Default** trả màu về mặc định.
- [ ] Mở **SwapTool**, **AssignTexture**, **Screenshot Setup Tool** (Max_ScreenshotSetUpTool) sau khi đã mở MAX Collections: màu nút và frame phải như trước, không bị đen.
- [ ] Thu gọn hay mở rộng vài frame, đóng rồi mở lại tool: trạng thái thu gọn được nhớ (frame thứ 3 tab Setup mặc định thu gọn).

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

## Nếu cần quay về bản cũ
1. Xoá `Documents/maya/scripts/MayaTools`, đổi `MayaTools_old` lại thành `MayaTools`.
2. Copy lại thư mục `FileInformation` đã sao lưu. Các file `.mel` cũ vẫn còn nguyên, bản mới không xoá chúng.
3. Map Size và Texel đã nằm trong optionVar `MAX_MapSize` / `MAX_Texel`. Bản cũ không đọc tới hai optionVar này nên không ảnh hưởng gì.
