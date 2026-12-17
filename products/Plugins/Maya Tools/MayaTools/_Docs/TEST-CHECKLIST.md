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
- [ ] Bấm shelf: tool mở, không lỗi đỏ, không warning `MAX Collections: ... failed`. Đủ 5 tab Setup / Model / UV / Bake / Proj.
- [ ] Đóng mở lại vài lần: không lỗi, không chậm dần.
- [ ] Dock, tắt Maya, mở lại: panel tự dựng đủ nội dung, chỉ 1 panel, không hỏi update lúc restore.
- [ ] Dán riêng `MAX_CollectionsLib.mel`, `MAX_Collections_UI.mel`, `MAX_Collections_UVUI.mel`, `MAX_Collections_ProjUI.mel` vào Script Editor, Run: panel mở. Đang mở mà Run lại: vẫn 1 panel.
- [ ] Không có U:: lần mở đầu có thể chậm, các lần sau mở ngay.
- [ ] U: có bản mới: hỏi update 1 lần mỗi phiên. Later: không hỏi lại. Yes: "Update Completed", tự mở lại; lỗi thì "Update Failed", bản cũ vẫn dùng được.
- [ ] Menu File > Update Tool, File > How to use? chạy.
- [ ] `Drag this into Maya to Install.mel` (09/12): kéo từ thư mục có `MayaTools` → cài, nút hiện ở shelf đang mở, cửa sổ ghi đúng nguồn; kéo lần 2 không thêm nút trùng. File nằm một mình: lấy từ U:; không có U:: "Install Failed", không xoá gì.

### 2.2 Giao diện
- [ ] Sub tab đúng bảng README 3.2; chọn sub tab, đóng mở tool: mở lại đúng tab đó.
- [ ] Nhóm thu gọn (13/12): tab Model (Modify Object, Tools, Ari Tools, Misc Actions), UV (Tools, Select by Type, Unfold, Snap and Pivot), Bake (Tools, LNB, LODs) đều bấm header đóng/mở được, không còn tab con; đóng vài nhóm rồi đóng mở tool / mở lại Maya: nhóm đó vẫn đóng. Các hàng nút sát nhau, divider 20px như trước (không thưa ra). Không có thanh cuộn ngang. Thử cả 2018 / 2019.
- [ ] Dải màu 3px dưới thanh tab chính, đúng màu từng tab, đứng yên khi cuộn. Tab cao ~24px, vẫn cao sau khi click sang viewport.
- [ ] Header nhóm ngả màu theo tab, chữ đọc rõ. Vạch ngăn đều 20px.
- [ ] Kéo rộng / hẹp panel: hàng nút chia đều (1/2, 1/3, 1/4) giãn theo, khe 1px; Model > Tools tự thêm / bớt cột, không ô trống, không thừa hàng. Không nhỏ hơn 330×600.
- [ ] Nút lặp (`-rpt 1`): nền #505050, icon repeat-last góc dưới trái; bấm G lặp được.
- [ ] Màu đúng `THEME.md`: header các nhóm tab Setup xanh dương #505661 (13/12, trước xám đen), thanh màu ngay dưới tab Setup xanh dương #7895cf (trước gần đen), Axis Y lục / Z lam, Working Unit đang dùng xanh dương #5285a6 (13/12, trước là #43ffa3), nút chế độ Background Color đang chọn cùng màu #5285a6, Layout Result đang dùng ở UV Max Power cũng #5285a6 (cả khi mở UV Max Power riêng, không mở MAX Collections), Auto Save / Undo ON lục OFF đỏ, nút thư mục vàng đất.
- [ ] Mở **riêng** (chưa mở MAX Collections) SwapTool, Assign Textures, Screenshot, Screenshot Set Up Tool, How to use, Ghost Story Path: đủ màu, không đen.
- [ ] Màu 6 tool đầu Model > Tools (01/12): Rename, Mirror Helper, Pivot & Transform, Swap Tool khung cam nhạt (headerModel); Screenshot khung xám như tab Setup; Assign Textures khung lục nhạt, nút Assign lục, ô prefix lục nhạt / suffix lam nhạt. Mirror / Pivot: nút X đỏ, Y lục, Z lam (màu token cRed / cGreen / cBlue, 07/12), chữ đọc rõ, nút lặp có icon repeat góc dưới trái và bấm G lặp được.
- [ ] Không có MAX Collections (08/12; Maya sạch, đổi tên tạm folder `MAX_Collections`): Mirror Helper, Pivot & Transform, Swap Tool, Rename, Assign Textures, Screenshot Set Up Tool, UV MaxPower mở được, màu như cũ, chỉ mất icon repeat; hàng nút nhóm UV chia đều. Có MAX Collections: giao diện như trước.
- [ ] Combine (08/12): group có 2 mesh + locator + curve → 2 mesh gộp lại, locator và curve còn trong group.
- [ ] Mirror Helper giao diện (08/12, Maya 2019 + 2027): Merge seam cạnh Combine after Mirror (bỏ Combine thì Merge seam xám), ô Check range (cm) 0.1, khung HALF nằm trên SELECTION, 3 nút, không bị cắt chữ; các nút có icon repeat, G lặp được.
- [ ] Mirror Helper Delete Left / Right (08/12): nhìn trước, sau, ngang đều xoá đúng nửa trái / phải đang thấy; góc gần 45° thì hỏi trước, ghi tên trục; Ctrl+Z 1 lần về.
- [ ] Mirror Helper Seam check (08/12): kéo lệch 1 điểm giữa rồi Delete Left → cửa sổ hiện, mesh chưa đổi; Select chọn và zoom tới điểm; Fix & continue sửa rồi xoá; Recheck sau khi sửa tay thì chạy tiếp; Cancel không đổi gì.
- [ ] Mirror Helper merge (08/12): nửa mesh → Merge X, và Selection X + Combine + Merge seam: kín, không điểm nào khác bị gộp, seam soft, cổ áo / lỗ gần giữa vẫn hở; thử Local, Mirror UV, vật scale 100.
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
- [ ] Background Color (13/12): 3 nút Maya Default / Solid / Gradient, nút đang dùng sáng xanh; chuyển qua lại thì khung không đổi chiều cao. Maya Default: mỗi lần bấm sang màu kế (đen → xám → xám sáng → gradient mặc định → đen, như Alt+B), dấu ^ dưới ô đang dùng; bấm 1 ô thì ra đúng màu đó; tới bước gradient luôn là gradient mặc định của Maya. Solid: Change BG color mở bảng màu, 8 ô 30px đổi màu. Gradient: Top / Bot mở bảng màu, nút đảo, 12 ô (khối 4×2 cầu vồng + xám, khối 2×2 bên phải Sunset / Ocean / Horizon / Studio) chuyển trên xuống dưới, sát nhau không viền, bấm là đổi cả trên lẫn dưới; panel không có thanh cuộn ngang. Đóng mở tool: mở đúng trang theo viewport. Thử cả 2018 / 2019.
- [ ] Reset Camera: scene Y-up về đúng hướng; Z-up chỉ freeze top/front/side. Camera user không bị đụng.
- [ ] Nút hiện normal: bật / tắt đúng loại.

### 2.5 Tab Model
- [ ] 4 nút đầu, Combine / Detach / Clone, Freeze T/R/S, FCC chạy; chuột phải Optimize / Freeze có Options.
- [ ] Normal Check (16/12): Bake > Tools có nút Normal Check (icon quả cầu normal + vòng đỏ), mở cửa sổ; chọn low poly có material gắn normal, bấm Check Normal Map không cần chọn file (ô Normal map tự điền / Find điền đúng file); thanh tiến trình bấm Esc huỷ được; dòng kết quả ghi số vertex, bấm chọn đúng mấy vertex đó ngay chỗ lỗi (không chọn cả shell), Ctrl / Shift chọn nhiều, chuột phải list có Select all từng loại; kéo cửa sổ cao thì list dài theo.
- [ ] Normal Check UV Editor (16/12, lưu scene trước khi thử lần đầu): Map in UV Editor mở UV Editor (nếu đóng) và hiện tấm normal; Errors in UV Editor hiện map tối kèm vạch màu trùng chỗ dòng kết quả chọn; bấm lại nhiều lần không lỗi, không crash (2019 và 2027); Clear trả lại ảnh cũ của UV Editor.
- [ ] Normal Check (16/12): cây Python (map 2K) báo Tilt ở viền báng / khung ô nhám, không báo vòng lỗ ổ đạn và rãnh nòng; tắt từng loại ở Look for thì loại đó không ra; Save error map ghi `_check.png` cạnh map; chạy trên Maya 2019 công ty (không numpy) cũng ra kết quả, khoảng vài giây.
- [ ] Model > Tools (16/12): không còn nút UV Set List (tab UV vẫn có), lưới icon tự dàn cột, không cuộn ngang.
- [ ] Swap Tool (16/12): 3 tab theo thứ tự Swap Tool, Swap 2 Objects, Layer Management; mọi nút trong từng tab chạy như trước (Get / Show All / list, Store / Swap, Update / Show All Layer / Layers Settings); đóng mở lại nhớ tab cuối; mở từ tab Bake cũng vậy; mở ra đã đủ chữ 3 tab, không có mũi tên cuộn tab; kéo cửa sổ cao lên thì list ở tab Swap Tool và Layer Management dài theo tới đáy, bấm Get / Store không làm cửa sổ co lại.
- [ ] Transform Constraint Edge / Surface / None đổi đúng.
- [ ] Insert Edge Loop, Merge Vertices, Bake Pivot (Advance Setting thu gọn được), Snap 2/3 Points, Moving Zero, Instance.
- [ ] Sau Speed Cut... nhóm 2 có 3 nút Unbevel, Edge Length, Average có icon; không còn nút unBevel 1.54 (01/12).
- [ ] Unbevel: chọn các cạnh **ngang qua** bevel (mọi segment), Unbevel (Bevel Edge) về góc nhọn; Unbevel (All Edge) như HS; Bevel + / − dời theo ô số. Chọn cạnh dọc bevel: chỉ cảnh báo. Object khác trong scene còn history (01/12).
- [ ] Edge Length: Get / Set Length, Lock vertex, Preserve UVs; Flow 2 cạnh: các cạnh giữa tăng đều; Flow 2 loop: đường kính các loop giữa tăng đều. Nút Ari Circle Vertex trong Ari Tools vẫn chạy bình thường sau đó (01/12).
- [ ] Average: Smooth / Even / Keep Shape / Step / Align như HS; duplicate cả group (2 object trùng tên) rồi Average trên bản copy: chạy, không lỗi `More than one object matches name`. Object khác còn history (01/12).
- [ ] Loop Rebuild: nút sau Average có icon (`loop-rebuild.png` từ 13/12, trước `polyReduce.png`), mở cửa sổ; chọn loop thì dòng info và các nút số Reduce / Increase đổi theo (01/12).
- [ ] Loop Rebuild: nắp cylinder 20 cạnh, chọn 2 vòng → 10: giữa 2 vòng là quad, ngoài / trong là tam giác chuyển tiếp như ảnh mẫu; Ctrl+Z 1 lần về như cũ; Shift lệch 1 đỉnh. Tăng lại 20: về lưới cũ (01/12).
- [ ] Loop Rebuild: 24 → 16 / 18, 1 vòng giáp quạt về tâm, loop hở trên plane, tăng 20 → 30 (phía quad thành quạt 3 tam giác); 20 → 8 chỉ cảnh báo (01/12).
- [ ] Loop Rebuild Keep Shape: cylinder 10 cạnh tăng 20 → tròn đều (tắt thì ra 10 góc có điểm giữa); cylinder scale X 2 → elip; hình chữ D / box bo góc → cạnh thẳng vẫn thẳng, góc giữ; checkbox nhớ sau khi mở lại; 1 Ctrl+Z về như cũ (02/12).
- [ ] Loop Rebuild: cylinder mặc định (nắp n-gon) chọn viền nắp 20 → 40: nắp không bị cắt tam giác mỏng, cả 20 đỉnh mới nằm trên vòng tròn, chọn lại đủ 40 cạnh; chọn viền trên + dưới cùng lúc đủ 40 đỉnh mới (02/12).
- [ ] Loop Rebuild Shape: chọn loop tròn → nút Circle cam (hiện Even Spacing), Corners sáng, Freeform tối; viền plane vuông → Corners cam, Circle sáng, hiện Corner angle + Keep Shape + Spacing (Off / Even / Smart); loop hở → Freeform (cũng vậy); chọn cả tròn + vuông → 2 nút sáng, bấm qua lại đổi bảng cài đặt, cửa sổ cao / thấp theo; không chọn gì → tối hết; mỗi shape nhớ cài đặt riêng sau khi mở lại (03/12).
- [ ] UV Checker giao diện (11/12, trước là khung trong tab): UV > Tools có 1 nút UV Checker cả hàng (không còn nút Texel Density). UV Checker mở cửa sổ (18 nút có ảnh và nhãn, Repeat, Remove Checker), kéo rộng cửa sổ thì số cột đổi theo. Dán riêng `UVMaxPower/UVChecker/UVChecker.mel`: mở cửa sổ.
- [ ] UV Checker lệnh (09/12): chọn mesh nhiều material → bấm ảnh: viewport hiện checker; kéo Repeat đổi ngay; Remove Checker trả đúng material từng face. Không chọn gì: bấm ảnh chỉ đổi texture, Remove gỡ hết.
- [ ] Tab (09/12): Model > Tools không còn UV Max Power, Flatten Model by UV; nút Flatten Model by UV ở UV > Tools chạy được. Cuối panel UV Max Power có dòng More products, bấm mở web.
- [ ] Icon repeat (09/12): mở → đóng → mở lại Loop Rebuild và View Flatten 3 lần: icon repeat luôn có, Script Editor không lỗi.
- [ ] View Flatten giao diện (09/12, Maya 2019 + 2027): nút ở Model > Tools sau Loop Rebuild có icon; cửa sổ không cắt chữ, 5 nút có icon riêng và icon repeat ở góc, Horizontal dẹt ngang, Vertical cao bằng 2 hàng, Perpendicular ô lớn, kéo rộng cửa sổ thì giãn theo, G lặp được; header Squash onto Line / Squash into Points / Settings; Settings: Snap to axis (bật sẵn), Slide along, Group distance có nhãn bên trái thẳng hàng nhau; Slide along sáng cam nút đang chọn và nhớ sau khi mở lại.
- [ ] View Flatten ép (09/12): front view, đường zigzag: Horizontal giữ độ cao, Vertical giữ vị trí ngang, Perpendicular đi vuông góc với đường, 2 đầu đứng yên; nhìn từ side độ sâu không đổi; Point ra 1 điểm trong view; Ctrl+Z 1 lần về. Persp hơi nghiêng + Snap to axis ra như front; tắt Snap thì theo đúng camera.
- [ ] View Flatten slide (09/12): đầu ống nghiêng lởm chởm + Edge + Perpendicular: đầu ống phẳng, thân ống không méo; mặt cầu + Surface: điểm vẫn nằm trên mặt.
- [ ] Hold Edges (17/12, Maya 2019 + 2027): nút ở Model > Tools sau View Flatten có icon; cửa sổ bảng 5 dòng không cắt chữ, cột thẳng hàng. Chọn cạnh góc khối hộp → Hold 2: 2 cạnh cách đúng Width, góc giữ; Hold 4: thêm support 2 × Width; smooth (3) góc vẫn sắc. Kéo Adjust last → độ dày đổi ngay, 1 Ctrl+Z mỗi lần kéo. Width quá lớn → báo và giảm còn nửa cạnh bên. Chọn 2 cạnh ngang qua phần chặn → Set Length: hàng ngoài đi, góc đứng yên; Flip đổi bên; chọn thêm 1 cạnh hàng ngoài → hàng đó đứng yên. G lặp lại đúng nút + Width. Kéo `_Drag to Maya to install.mel` vào viewport → nút shelf đúng icon.
- [ ] View Flatten squash hàng loạt (16/12, Maya 2019 + 2027): chọn cạnh của 3 đoạn zigzag rời nhau → Horizontal: mỗi đoạn thẳng theo 2 đầu của nó, 1 Ctrl+Z về hết; thêm 1 cạnh lẻ → nó đứng yên, viewport báo 1 cụm bỏ qua; chọn điểm hoặc mặt của 3 đoạn → 1 đường chung như cũ; tắt Each edge piece → 1 đường chung. Dòng đầu cửa sổ đổi theo selection (số squash, cạnh / điểm / mặt, "too small" màu cam), không nới rộng cửa sổ, ghi chú xám đọc đủ.
- [ ] View Flatten Multi Point (09/12): chọn 4 cụm 3 điểm → mỗi cụm thành 1 điểm, viewport hiện số cụm; lưới điểm cách đều → warning, không đổi; gõ Group distance thì chia theo số đó, nhớ sau khi mở lại.
- [ ] Loop Rebuild Even Spacing: nắp nằm ngang (lệch khỏi gốc toạ độ) 20 → 16: cách đều, 2 đỉnh ±Z đúng trên đường mirror qua tâm nắp; bánh xe dựng → 2 đỉnh ±Y; chọn thêm 1 vertex → vertex đó đứng yên; gõ Edges 20 + Enter trên loop 20 chỉ rải đều; vuông 16 → 8 / 32 góc giữ, cạnh chia đều (02/12, 03/12).
- [ ] Loop Rebuild: nút số chỉ 2^x / 3·2^x / 9·2^x; 20 → 6 và 20 → 64 chạy 2 lần, 1 Ctrl+Z về; 2 vòng nắp 20 → 6 / 64 không có ngũ giác (02/12).
- [ ] Loop Rebuild sửa thẳng: nắp tròn 20 bấm 10 → sửa luôn, bấm tiếp 5 → tính từ 10; mỗi lần 1 Ctrl+Z; Shift ngay sau đó lệch 1 đỉnh, 1 Ctrl+Z về số trước; gõ Edges 14 + Enter → 14 (cảnh báo số không đẹp) (03/12).
- [ ] Loop Rebuild cửa sổ: không còn Apply / Offset / Commit / Revert; Edges + Shift chung 1 hàng; Reduce | Increase cách 20px, có vạch dọc ở giữa; 12 / 16 / 24 / 32 chữ cam nền xám (2018 / 2019 / 2027); kéo rộng / hẹp nút giãn đều, không cuộn ngang; dòng info chữ to, số cạnh đậm cam, shape ở cuối dòng `(Circle)` (03/12).
- [ ] Loop Rebuild nhiều loop: chọn loop 20 + loop 12 → mỗi cỡ một dòng, cửa sổ cao thêm cho vừa, vẫn có nút số (theo số cạnh nhiều loop có nhất); bấm 16 thì cả 2 loop thành 16. Góc mặc định 65: lục giác ra Circle (03/12).
- [ ] Loop Rebuild shape kín / hở: nửa vòng nắp cylinder (loop hở) → Circle, tăng 20 / giảm 6 đỉnh mới đúng trên cung, rải đều, 2 đầu đứng yên; cung ngắn < 45° hoặc hàng thẳng → Freeform; elip kín → Corners; loop hở hình L trên plane → Freeform, bảng có Corner angle + Keep Shape + Spacing, góc 65 giữ góc vuông, góc 179 bo tròn; góc Freeform và Corners nhớ riêng (03/12).
- [ ] Loop Rebuild tên + file: nút Model > Tools ghi "Loop Rebuild", mở cửa sổ "Loop Rebuild"; Documents chỉ còn `MAX_Collections/LoopRebuild/` (6 file), không còn `max_loop_count.py`; lần đầu mở cài đặt về mặc định (Keep / Even bật, góc 65), đổi rồi mở lại thì nhớ; sửa 1 file con (VD `_shape`) rồi bấm nút lại thấy thay đổi, không cần tắt Maya; paste riêng `max_loop_rebuild.py` vào Script Editor (Python) vẫn mở cửa sổ; Ctrl+Z ghi `MAX Loop Rebuild` (03/12).
- [ ] Shortcut Master mở: nút "Hotkey Memory" ở Model > Tools có icon, mở cửa sổ "Shortcut Master": dòng trên ghi "Using 0 keys of tab Model" (số + Model đậm cam), nút ON xanh góc phải; tab Model + tab "+"; bảng Key / Name / Command 5 dòng 1–5, cột Key hẹp; kéo rộng / thu hẹp thì chỉ cột Command giãn / co, không hiện thanh cuộn ngang, lệnh dài cắt "…" (rê chuột hiện đủ); ghi chú dưới 2 dòng; chữ tiếng Anh trên 2018 / 2019 / 2027 (04/12).
- [ ] Shortcut Master ghi thao tác: chọn dòng 1, bấm Record (nút cam, hiện thanh Set / Cancel), Mesh > Combine → dòng 1 hiện "● Combine" + lệnh ngay; làm thêm Extrude → đổi thành Extrude; chọn object không làm đổi; Set → lưu, nút về thường; Cancel → dòng về như cũ. Chưa làm gì mà bấm Set: Set mờ; cửa sổ không tự rộng ra khi lệnh dài; ghi nút Combine của MAX Collections → Name "Combine", nút Loop Rebuild → "Loop Rebuild" (04/12).
- [ ] Shortcut Master phím: sau Set, bấm 1 trong viewport chạy lệnh (không đổi smoothness), Ctrl+Z 1 lần về; phím 2–5 chưa có lệnh vẫn là của Maya; Change Key → bấm Ctrl+Shift+Q → cột Key "Ctrl+Shift+Q", phím đó chạy; đổi sang phím đang dùng ở dòng khác → hỏi đổi chỗ; double-click ô Key gõ "alt+f5" → "Alt+F5"; gõ "abc" → từ chối, warning (04/12).
- [ ] Shortcut Master sửa / dòng / tab: double-click Name, Command để sửa; Command `py: print("hi")` chạy Python; lệnh sai bấm phím chỉ warning; + Row ra phím 6; − Row (hoặc Delete) xoá dòng đang chọn, dòng có lệnh thì hỏi; "+" thêm tab "Tab 2" 5 dòng mới; chuyển tab → phím của tab cũ hết tác dụng, phím tab mới chạy; chuột phải thanh tab: đổi tên, xoá tab (tab cuối không xoá được) (04/12).
- [ ] Shortcut Master trả phím: đóng cửa sổ → phím 1 lại đổi smoothness như cũ, Hotkey Editor về bộ phím của mình, không còn bộ `MAX_ShortcutMaster`; mở lại → dữ liệu còn, mở đúng tab lần trước; bấm nút Hotkey Memory lúc cửa sổ đang mở → mở lại, phím vẫn chạy; thoát Maya lúc cửa sổ mở → mở Maya lại phím 1 là của Maya (04/12).
- [ ] Máy 2019 (04/12): Shortcut Master Set dòng 1 → dòng trên "Using 1 key", bấm 1 chạy lệnh; Loop Rebuild với Working Unit = m (và cm): tăng / giảm, Even Spacing, cạnh không văng ra xa, 1 Ctrl+Z về.
- [ ] Shortcut Master ON / OFF: bấm ON → OFF (đỏ), phím 1 về smoothness của Maya, dòng trên ghi OFF, cửa sổ vẫn mở; bấm lại → ON (xanh), phím 1 chạy lệnh; đóng mở lại cửa sổ → luôn ON (04/12).
- [ ] Shortcut Master dữ liệu: `Documents\maya\scripts\MayaTools\MAX_Collections\ShortcutMaster\Data\shortcuts.json` có sau lần sửa đầu; chạy `Install maya tools by max.bat` → file vẫn còn (đã thử bằng file mẫu 04/12); copy folder `Data` sang máy 2019 → mở thấy đủ tab / dòng; dán riêng 1 file `max_sm_*.py` vào Script Editor (Python) → cửa sổ mở (04/12).
- [ ] Loop Rebuild đổi loại (07/12): loop hở cong → bấm Circle: mesh chưa đổi, info ghi "Freeform → Circle"; bấm 0 → thành cung, 2 đầu đứng yên, số cạnh giữ; Ctrl+Z 1 lần về và vẫn còn chọn Circle; chọn loop khác → tự nhận diện lại. Elip kín → Circle + 0 thành tròn. Loop thẳng → Circle + 0 chỉ warning. Chọn cả loop tròn và loop hở: bấm nút chỉ mở cài đặt.
- [ ] Loop Rebuild repeat + link (07/12): nút −3…+3, 0 và 2 nút OK có icon repeat góc dưới trái, 7 nút rộng bằng nhau; bấm −1 rồi chọn loop khác, bấm G → −1 nữa, kể cả đã đóng cửa sổ; ghi chú số 0 không bị cắt; slider Focus nhảy 5; bấm link cuối cửa sổ mở trang products (thử cả 2019).
- [ ] Loop Rebuild Smart Spacing (07/12): lần đầu mở Freeform là Smart 75%, Corners Even, Circle có tick Even Spacing; loop hở có 1 khúc cong gắt, chọn Smart → hàng Focus hiện ra, cửa sổ cao thêm, không bị cắt; chọn Off / Even → hàng Focus ẩn; kéo slider thì ô số đổi theo và ngược lại; mở lại tool vẫn nhớ. ± Edges gõ 0 + OK: số cạnh giữ nguyên, đỉnh dồn vào khúc cong, 2 đầu đứng yên; Focus 0 = như Even; 3 loop 15 / 8 / 9 không tròn vẫn 15 / 8 / 9; Spacing Off + 0 → chỉ warning; 1 Ctrl+Z về.
- [ ] Loop Rebuild (06/12): sau Reduce / Increase các đường cắt tam giác đều soft (Display > Polygons > Soft/Hard Edges), cạnh hard có sẵn vẫn hard; Edges gõ 12 + OK chạy như Enter; chọn 3 loop 15 / 8 / 9 bấm −1 → 14 / 7 / 8, +3 → cộng 3 mỗi loop, ± Edges −4 + OK / Enter chạy; loop kín 4 cạnh −3 → dừng ở 3, có warning; Shift sau Relative lệch 1 đỉnh; 1 Ctrl+Z về; có vạch chia trên phần Relative, header Settings bên dưới, trên cùng không có header (07/12), kéo rộng / hẹp nút giãn đều.
- [ ] rapidPlace, speedCut chạy; thiếu file thì warning "File not found".
- [ ] Ari Tools thu gọn được, nhớ trạng thái.

### 2.6 Tab Bake
- [ ] 3 nhóm Tools / LNB / LODs thu gọn được, nhớ trạng thái.
- [ ] Create BakeSet có Combine: `<group>_High` / `<group>_Low`, đúng group và layer, không xoá history / empty group của cả scene. Không Combine: rename và layer đúng.
- [ ] Export by Group → `BakeFBX/`. Export All High / Low → `BakeFBX/Highpoly.fbx`, `Lowpoly.fbx`, không lẫn layer / material.
- [ ] Export khi scene chưa lưu: "Save the scene first.". LOD Calculator đúng.

### 2.7 Tab UV
- [ ] Nhóm thu gọn Tools · Select by Type · Unfold · Snap and Pivot (13/12, thay sub tab Tools · Unfold / Snap; 12/12: Transform chuyển sang UV Max Power > Texel, Align sang UV Max Power > Layout). Unfold Along, Straighten UVs, Snap, Pivot, Match UVs chạy như cũ. Maya 2019: Straighten UV đúng.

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
- [ ] Cài xong (tắt Maya, mở lại): Documents\maya\scripts\MayaTools\MAX_Collections có `UVMaxPower` (3 thư mục Unwrap / GroupPin / Layout), MayaTools không còn `UV_MaxPower` (10/12).
- [ ] Bản chia file mới (10/12): bấm từng nút của 3 tab một lần, Script Editor không có lỗi `Cannot find procedure` / `ImportError` / `No module named`.
- [ ] Loop Rebuild Respace (13/12): hàng Relative: ô giữa ghi Respace (đủ chữ, không bị cắt), chữ cam, rộng hơn các ô số; bấm: mỗi loop giữ số cạnh, chỉ rải lại đỉnh; G lặp lại. Ghi chú dưới hàng: "Respace = same edge count...". Hàng ± Edges không đổi. Maya 2018 / 2019: chữ cam (Qt có) hoặc ít nhất đủ chữ.
- [ ] Tab UV > Tools (13/12): như Model > Tools (icon trên chữ dưới, cao 70px): hàng 1 UV Toolkit, UV Max Power, UV Checker; divider; hàng 2 UV Set List, Flatten Model by UV (chữ 2 dòng, đủ chữ). Không nền xanh; không còn nhóm UV Toolkit, UV Gridding, Delete Edge Preserve Border, Polyraven. Kéo hẹp panel: số cột giảm, không cuộn ngang. UV Toolkit bật / tắt được, UV Checker mở cửa sổ. Bake > Tools: Swap Tool, Assign Textures cùng kiểu.
- [ ] Nút **UV Max Power** ở tab UV > Tools: panel tiêu đề UV Max Power mở, không `missing` / `could not load`. 3 tab Unwrap · Group & Pin · Layout, nhớ tab cuối (01/12).
- [ ] Scene mới: New group / pin / lock tạo set dưới `UVMaxPower_Groups` / `UVMaxPower_Pins` / `UVMaxPower_Locks` (10/12). Scene cũ (set `MAX_UVGroups`): list trống, đã biết.
- [ ] Dock, tắt Maya, mở lại: tự dựng lại, 1 panel. Bấm lại nút UV Max Power: panel dựng lại.
- [ ] Dán riêng `UVMaxPowerLib.mel`, `GroupPin/GroupPin_Sets.mel` (tab MEL), `Unwrap/AutoUnwrap_Mirror.py`, `UVMaxPower_Core.py` (tab Python), Run: panel mở (10/12).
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
- [ ] Maya 2019, mesh phức tạp từng bị dừng (07/12): chạy hết 14 step; cửa sổ progress ghi "Step N/14 ..."; Script Editor in số face, thời gian từng step và total. Unfold3D lỗi thì warning "Legacy Unfold used on: ..." và vẫn chạy tiếp. Bấm Esc giữa chừng: warning "cancelled before step ...", Ctrl+Z 1 lần về như cũ.
- [ ] Mesh nhỏ / đơn giản (07/12): UV ra như trước. Layout (MAX / Smart) và Straighten vẫn đúng, Ctrl+Z 1 lần (ghi UV theo dải).

- [ ] Mirror (10/12): mesh đối xứng trên / dưới và tấm nằm đối xứng trái / phải: sau Auto Unwrap 2 nửa vẫn chồng khít, không nửa nào bị xoay 180°.

### 3.3 Straighten grid shells
- [ ] Straighten grid có tam giác (10/12): shell dải dài có góc vát / edge loop dừng giữa chừng → any shape: đường lưới thẳng, chỗ tam giác giãn theo, không lật; hình chữ nhật có 1 ô chia quạt → cả nút rectangle và Auto Unwrap bước 5 đều duỗi; shell nhiều tam giác (đầu sphere) không bị ép thành lưới.
- [ ] Straighten vùng face (10/12): chọn 1 khối face giữa shell → 2 nút grid: chỉ khối đó thẳng, phần còn lại giãn theo, không lật; nút border: viền khối thành hình chữ nhật đúng tỉ lệ 3D. Chọn hết face của shell = chọn object. Face vẫn được chọn sau khi bấm, Ctrl+Z 1 lần. Chọn 2 vùng tách rời trong 1 shell (như dải dài + khối có lỗ): cả 2 thẳng, dải nối giữa không lật.
- [ ] Khung Straighten thu gọn được; 2 nút có icon rõ nét, nhãn xuống dòng trước dấu ngoặc.
- [ ] Khung Unwrap (10/12): Cut / Sew Toggle trên cạnh chưa cắt → cắt; bấm lại → sew + mềm; chọn cạnh của 2 mesh cũng chạy; Ctrl+Z 1 lần. Soften Inner Edges: cạnh trong shell mềm, đường cắt giữ nguyên; chọn 1 face thì chỉ shell đó.
- [ ] Khung Straighten (13/12): nằm dưới Stack / Pack; trong đó Straighten grid shells ×2, Straighten border (icon straighten-grid-border), Straighten Edges (icon straighten-edges, nút info "What Straighten Edges does"), header Straighten Edges Options (luôn mở, không có mũi tên thu gọn) chứa list, Add / Remove, Corner angle. Không còn khung Keep Straight; cạnh đã Add từ trước vẫn còn trong list, Corner angle giữ số cũ. Icon svg đúng màu trên 2018 / 2019. Không có thanh cuộn ngang.
- [ ] Nút shelf (13/12): mở 1 shelf, kéo `loop-rebuild-shelf.mel` / `view-flatten-shelf.mel` / `uv-max-power-shelf.mel` vào viewport → mỗi file thêm 1 nút đúng icon, dòng lệnh báo tên shelf; bấm nút mở đúng tool (cả khi chưa mở MAX Collections). Kéo lại → báo "updated", không có nút thứ 2. Tắt / mở lại Maya: nút còn, đúng icon. Kéo từ folder khác (VD repo) → icon và tool theo folder đó. Chạy trên 2018 / 2019. Nút MAX Collections: Loop Rebuild, View Flatten (tab Model), UV Max Power (tab UV) dùng icon mới.
- [ ] Icon tab Unwrap (13/12): Planar (`polyCameraUVs`), Cut / Sew (`CutSewUVTool`), Soften Inner Edges (`polySoftEdge`), Unfold Inside (`textureEditorUnfoldUVsLarge`), Unstack, Stack Similar, Pack Meshes có icon, chữ 2 dòng; thứ tự hàng 1 Planar | Cut / Sew, hàng 2 Soften | Unfold Inside. Panel 300px không có thanh cuộn ngang. Maya 2018 / 2019: icon nào thiếu thì nút chỉ có chữ, không lỗi.
- [ ] Planar from Camera (10/12): nhìn persp hơi lệch, chọn mặt trước → shell mới thẳng, đúng tỉ lệ, cùng cỡ và cùng chỗ shell cũ; tắt "Planar: snap to axis" thì nghiêng theo camera; mặt nhìn từ sau không bị lật; check box nhớ sau khi mở lại panel.
- [ ] Unfold Inside (10/12): shell có điểm trong rối → phần trong giãn đều, viền đứng yên; UV mày đã pin vẫn pin, viền không bị pin lại. Ctrl+Z 1 lần.
- [ ] Straighten border (10/12): shell méo bất kỳ (tam giác, n-gon) → viền thành hình chữ nhật đúng tỉ lệ 3D, cạnh theo U / V, cùng cỡ và chỗ, bên trong không lật face; chọn 4 UV trên viền thì 4 điểm đó thành góc; shell có lỗ thì lỗ tự do; Ctrl+Z 1 lần; nút nằm dưới 2 nút Straighten cũ.
- [ ] Kept edges (10/12, 13/12 nằm trong Straighten > Straighten Edges Options; thay Lock Edges, không còn New lock / Rename / Unlock). Chọn cạnh trong 1 shell → Add: dòng "pCube1  UV 3  (n edges)"; Add tiếp cạnh cùng shell: cùng dòng; bấm dòng chọn lại cạnh; Remove cạnh / Remove khi không chọn cạnh (xoá dòng); lưu file mở lại list vẫn còn; Ctrl+Z / Ctrl+Y list cập nhật.
- [ ] Kept edges cạnh viền (10/12): chọn cạnh seam + 1 UV của shell A → Add: chỉ dòng của A. Chọn cả viền của A (không chọn UV) → chỉ A. Chỉ chọn đúng đoạn seam chung 2 shell → 2 dòng, có báo "both sides"; Remove dòng thừa. Straighten Edges dòng A: shell bên kia và mesh khác không nhúc nhích. Cut / Sew trong A sau khi Add: vẫn đúng bên.
- [ ] Keep Straight theo selection (10/12): chọn cạnh (chưa Add) → Straighten Edges thẳng luôn đúng cạnh đó, đúng shell. Chọn UV shell có dòng (kiểu chọn UV Shell trong UV Editor, hoặc đủ mọi face / UV của shell) → dòng đó tự sáng; Straighten Edges chỉ làm cạnh đã Add của shell đó, shell khác cùng mesh không nhúc nhích. Chọn vài face / vertex / vài UV / cả mesh / không chọn gì → dòng không sáng, Straighten Edges không làm gì, có báo. Chỉ chọn cạnh → không dòng nào sáng. Bấm dòng → chọn cạnh của nó, dòng vẫn sáng; Straighten Edges lúc đó thẳng đúng bên đã Add (kể cả chỉ là đoạn seam chung).
- [ ] Corner angle (10/12): ô trên nút Straighten Edges, mặc định 60, nhớ sau khi mở lại panel / Maya. Đường gãy ~50° trong 3D: 60 → 1 đường thẳng; đổi 45 → tách 2 đường (1 U 1 V).
- [ ] Lỗi Add gom nhầm (10/12): Add cạnh shell A; giữ A đang chọn (hoặc dòng A sáng), chọn thêm viền shell B (có đoạn seam chung với A) → Add: tất cả vào dòng B, dòng A không đổi. Chọn cạnh của A thành nhiều đoạn rời, 1 đoạn nằm trên seam chung với B → Add: chỉ dòng A.
- [ ] Layout Result sau khi sửa UV (10/12): Layout (MAX packer) ra nhiều ảnh; Straighten Edges / kéo tay 1 shell; bấm 1 ảnh → báo "UVs changed since the Layout", ảnh biến mất, UV không nhảy về cũ. Không sửa gì thì bấm ảnh qua lại vẫn được.
- [ ] Nút info bên phải Straighten Edges (10/12): cùng cỡ cao nút (36), icon chữ i (cả 2019). Bấm: cửa sổ "What Straighten Edges does" rộng 400px, đủ How to use + 5 bước + dòng cuối, chữ không bị cắt; OK đóng; bấm 2 lần vẫn 1 cửa sổ. Nút info Auto Unwrap vẫn như cũ.
- [ ] Straighten Edges (10/12): 1 đường cong → thẳng theo U hoặc V, điểm trượt trên đường, phần còn lại unfold, không lật. Shell chữ Y (BakeSet_5_Low): 2 nhánh đứng thẳng song song, không bẹp, không face lật; shell giữ cỡ và chỗ cũ. Chữ L: 2 nhánh 1 U 1 V, nối nhau; chữ T / +: đường xuyên qua thẳng 1 đường, nhánh vuông góc; vòng vuông 4 góc → hình chữ nhật; vòng tròn không góc để nguyên, có báo. Có group bật Auto select: chọn cạnh vẫn là cạnh.
- [ ] Stack Similar + Match (15/12): sau Stack, chọn từng UV của shell trên cùng: nằm đúng trên UV của shell dưới (Check Padding không báo stack lệch); shell có chi tiết rất nhỏ (2 UV sát nhau) vẫn giữ đủ điểm, không bị nhập. Shell xoay 90 hoặc lật gương không bị chồng. Checkbox "Stack Similar: scale to fit (up to 10%)" bật: shell to hơn 5% cũng chồng (scale cho vừa), to hơn 30% thì không; tắt: chỉ cùng cỡ. Auto Unwrap bước 10 theo cùng checkbox. Checkbox nhớ sau khi mở lại panel.
- [ ] Stack Similar chọn kết quả (15/12): chọn mesh có 2 cặp shell giống nhau + 1 shell lẻ → Stack Similar: chỉ 4 shell của 2 chồng được chọn (theo chế độ UV Shell / UV Vertices), shell lẻ không; không chồng được gì thì selection giữ nguyên. Ctrl+Z 1 bước.
- [ ] Stack Similar trên UV đã xếp tay (15/12): shell nằm nghiêng / dọc không bị xoay; chỉ shell giống nhau bị dời chồng lên nhau, shell không có cặp đứng yên.
- [ ] Stack Similar: mirrored too (15/12): tắt: tai trái / phải unwrap riêng (hình soi gương trong UV) không chồng; bật: shell lật được chồng khít (từng UV đúng chỗ), shell xoay 90 vẫn không chồng; texture trên shell lật hiện ngược. Auto Unwrap bước 10 theo cùng checkbox.
- [ ] Khung Stack / Pack (15/12): 2 cột, hàng 1 Unstack | Stack Similar, hàng 2 Pack Meshes (nửa bề ngang), dưới là 2 checkbox; panel 300 px không cuộn ngang.
- [ ] Khung Stack / Pack (10/12): Stack Similar chồng các shell giống nhau, không xoay lật; Unstack xếp kín vào ô vuông tại chỗ, chồng đi chung; chọn vài shell / UV / face (11/12): chỉ các shell đó (Unstack: cả chồng / group của chúng) bị đụng, shell khác đứng yên; chọn object: cả mesh; Pack Meshes nhiều mesh cùng texel trong 0-1. Mỗi nút 1 undo, G lặp, selection giữ nguyên, nút chia đều 2 cột (15/12).
- [ ] Rectangle shape: shell lưới chữ nhật thẳng; hình L / cong bị bỏ qua (báo skipped).
- [ ] Any shape: dải cong / L / bậc thang / có lỗ thành lưới thẳng; shell vuốt thon méo đều hơn (UV distortion).
- [ ] Chọn face 1 shell: chỉ shell đó đổi. Ctrl+Z 1 lần. Bấm G: lặp lệnh vừa bấm.

### 3.4 Group & Pin
- [ ] Tab Group (16/12): khung Auto Group Overlapping nằm trên Groups / Pins; icon info cạnh nút Select overlapping shells, bấm ra hộp mô tả đọc đủ (không bị cắt), OK đóng.
- [ ] Select UV as (UV Shell / UV Vertices) đổi cả vùng đang chọn.
- [ ] New group từ 1 UV của shell: lấy cả shell, `Group_01 (N shells)`. Shell đang ở group khác thì chuyển sang (`Moved from ...`); group rỗng tự biến mất. Ctrl+Z 1 bước.
- [ ] Select + move whole Group / Pin bật (12/12): click 1 shell chọn cả group, dòng sáng; Ctrl+click bỏ cả group; Layout / Unstack / Align / Snap giữ cả group. Tắt: chọn đúng 1 shell, các lệnh đó làm từng shell; nút Layout ghi "NOT groups", Result có Note. Ctrl+Z lùi về trước lần click.
- [ ] Auto Group Overlapping chỉ gộp cố ý (15/12): shell nhỏ nằm trên mặt shell lớn, hoặc trong lỗ của nó → click 1 cái chọn cả 2, Layout / Align / Snap dời chung; 2 shell cùng hình chồng khít hoặc lệch 2 px → 1 khối; shell nhỏ thò nửa ra ngoài viền shell lớn, 2 hình khác nhau đè nhau, bản sao lệch nửa cạnh → KHÔNG gộp, click chỉ chọn shell đó, tab Check dòng Overlap báo. Unstack (bật hay tắt checkbox): shell trong giữ nguyên vị trí trong shell lớn, shell lỡ đè bị tách ra.
- [ ] Select + move whole Auto Group Overlapping (12/12): click shell đè thì chọn cả chồng, kể cả trên 2 mesh; tab Group & Pin không còn checkbox "Overlapping shells move as one block", nút Select overlapping shells vẫn chạy.
- [ ] Alt+Shift+G (12/12): lần đầu mở panel báo đã gán phím; bấm: cả 2 checkbox tắt, có chữ trên viewport / UV Editor; bấm lại: bật như trước đó. Hotkey Editor > Custom Scripts có `UVMaxPower_ToggleAutoSelect`. Phím đã có lệnh khác: chỉ báo, không ghi đè. Restart Maya vẫn còn.
- [ ] Align (12/12, tab Layout > Snap and Align): 7 icon giống bên MAX Collections cũ. Chọn vài shell / mesh: dóng đúng cạnh, không đổi cỡ; group / chồng shell đi nguyên khối theo 2 checkbox; chọn vài UV: dồn về 1 đường như Maya; chọn đúng 1 khối: có báo. G lặp, Ctrl+Z 1 lần.
- [ ] Move snaps to padding grid (13/12): bật rồi kéo shell trong UV Editor (W), checker 8px, shell đang lệch lưới: lúc kéo đi mượt (không nhảy bước); thả chuột thì 1 trong 4 góc khung bao (góc gần nhất) nằm đúng điểm lưới; shell không méo; **Ctrl+Z 1 lần** về đúng chỗ trước khi kéo, Ctrl+Y ra lại chỗ đã bám. Bấm chọn shell (không kéo) thì shell không nhúc nhích; shell đã đúng lưới kéo đi đúng bội số thì không có bước undo thừa. Group / chồng shell theo 2 checkbox; kéo vài UV cũng bám. Step Snap của UV Toolkit không bị đụng. Thử cả mesh có history và 2019.
- [ ] Align 4 góc (13/12): Layout > Manual > Align, lưới 3×3 đủ 9 ô, 4 góc có icon mới (trái trên, phải trên, trái dưới, phải dưới). Chọn 3 shell lệch nhau, bấm từng góc: shell dồn vào góc đó của khung chung, không đổi cỡ; Ctrl+Z 1 lần về như cũ; G lặp lại. Bật Group / Stack: nhóm đi chung. Chọn vài UV lẻ: dồn về 1 điểm ở góc. Nút cạnh / giữa cũ chạy như trước. Không cuộn ngang.
- [ ] Tab Layout 2 tab con (13/12): Manual = Snap and Align + Selection Info; Auto = Layout settings, nút Layout, Layout Result. Không còn hàng tab Result / Info. Selection Info chỉ tự đo khi Manual mở; bấm Layout ở Auto thì kết quả hiện ngay đó. Đóng mở panel: mở lại đúng tab con. Không cuộn ngang ở cả 2 tab.
- [ ] Maya Checker (13/12, cửa sổ UV Checker, khung thứ 2): mở UV Editor; nút Checker On / Off bật tắt checker của UV Editor, nút trên toolbar UV Editor đổi theo; Size ghi 256 (2048 / 8); bấm từng mẫu 2 màu: checker đổi đúng màu; tick Gradient + bấm mẫu gradient: có gradient phủ; ô nhiều màu: Multi-Color; mở Checker Map Options của Maya: đúng màu / size vừa chọn. Đổi Map size hoặc Shell padding ở UV Max Power khi checker bật: ô checker đổi cỡ (1 ô = 1 padding). Không mở UV Editor: báo "open the UV Editor", mở ra thì thấy đúng. Mẫu là ô vuông: 2 màu chia chéo (màu 1 trên trái), gradient chuyển chéo, Multi-Color lưới nhiều màu; 2019 hiện đủ hình (SVG). Cửa sổ mở rộng 280px, kéo hẹp / rộng được. Thử cả 2019.
- [ ] Dòng hotkey (13/12): dưới 2 checkbox ghi "Toggle Select + Move: Alt+Shift+G" (chữ nghiêng, 13/12). Change: cửa sổ có Ctrl / Alt / Shift + ô phím đúng phím đang gán; đổi sang phím khác → Set: dòng đổi, phím cũ hết tác dụng, phím mới bật / tắt 2 checkbox; phím đang có lệnh khác → hỏi Replace, Cancel thì giữ nguyên; Remove → "none"; Shift + số → báo; set `Maya_Default` → báo. Đổi phím trong Hotkey Editor rồi mở lại panel: dòng ghi đúng phím mới.
- [ ] Chú thích màu Texel (13/12): hàng trên 13 ô màu, hàng dưới số chữ nhỏ (<5, 10 … 110, 115+) nằm đúng dưới ô của nó; ô <5% màu đen, heatmap dưới 5% cũng đen (cả scene cũ đã có shader `MAX_TexelHeat0` xám); kéo rộng / hẹp panel: cột giãn đều, không cuộn ngang.
- [ ] Unstack (12/12): khe đúng Shell padding (Check Padding không báo); group giữ nguyên khối khi checkbox bật, group trên 2 mesh cũng vậy; tắt thì tách.
- [ ] Lock pins bật (12/12): Unstack / Align / Snap không đụng khối có shell pin, dòng lệnh báo số khối.
- [ ] Straighten Edges trên shell UV lật (12/12, tô đỏ trong UV Editor): thẳng và vẫn lật; có pin: UV pin không nhúc nhích.
- [ ] Lock pins: click / kéo khung không chọn được shell pin; chọn từ danh sách thì được.
- [ ] Rename (double click), Ungroup / Unpin, Select overlapping shells (chạm cạnh không tính). New group / pin lặp bằng G.
- [ ] Mở file khác / New Scene: danh sách đổi theo. Set cũ `UVG_*` / `UVP_*` tự đổi thành `Group_` / `Pin_`.

### 3.5 Layout
- [ ] Hàng Map size / Shell padding / Tile padding (11/12): dưới 2 checkbox Auto select, 3 cột đều (tiêu đề trên, ô dưới), panel 300px không cuộn ngang; tab Layout không còn khung Map settings, tab Texel không còn ô Map Size. Lần đầu mở: Map size = số cũ của tab Texel (hoặc tab Layout). Map 2048: padding 8 / 4; đổi Map size thì padding nhảy theo, sửa tay thì giữ, mở lại panel vẫn giữ; đổi Map size thì Live Texel / Selection Info đo lại, Layout và Texel (Set / Scale / Heatmap) dùng đúng số mới, UV Toolkit (nếu mở) nhận số.
- [ ] Khung Layout settings thu gọn được.
- [ ] Fit into Free Space (15/12): layout có sẵn, vài shell mới để ngoài tile, chọn chúng → bấm: vào chỗ trống, không đè shell nào, khe >= Shell padding (checker 8px), cách mép >= Tile padding, kích thước không đổi; shell khác (cả mesh khác đang highlight) đứng yên; Ctrl+Z 1 lần về cũ. Shell quá to → đứng yên, Result báo "did not fit". Khe chỉ dọc mà shell nằm ngang: Rotate tắt không vừa, bật thì xoay 90° vào được. Chồng stack / group (checkbox bật) đi nguyên khối. Chạy được trên 2019 (máy công ty).
- [ ] Fit tìm nhiều cách (16/12): layout có sẵn, rút ~10 shell ra ngoài tile, chọn rồi Fit → vào hết (thanh tiến trình đếm lượt thử, xong sớm khi vào hết); khối không vừa được chọn sẵn, Result ghi số lượt thử và lưới; Esc giữ kết quả tốt nhất. Ô Padding + (Layout settings, dùng chung) -2 / -4: Fit nhét được lỗ sát hơn, Layout cũng xếp khe nhỏ hơn đúng số đó (dòng Gap của Result); ô nhớ khi mở lại; ô Padding + của tab Check không đổi theo. Rotate (Layout settings, dùng chung): tắt giữ hướng; 90 deg thử xoay vuông; menu bước có "Free": shell dài để nghiêng 30°, chỉ còn 1 dải ngang trống → 90 deg không vừa, Free xoay thẳng lại và vào được; chọn Free rồi bấm Layout (Smart / Maya / MAX) vẫn chạy; menu nhớ Free khi mở lại. Khung Layout settings thêm hàng Padding + không làm panel cuộn ngang.
- [ ] Clean All (16/12): nằm trên cùng khung Clean Up, xanh như Check All, vẫn hỏi lại trước khi xoá.
- [ ] Hàng Map size (11/12): nằm trên cùng panel, trên 2 checkbox; không còn warning `Converting string "2048"` khi Scale (12/12); tiêu đề sát ô như 2 dòng thường, kẻ ngang giữa hàng này và checkbox, 2 kẻ dọc nằm giữa 3 cột, không có kẻ giữa hàng này và hàng tab.
- [ ] Nút lặp bằng G (12/12): Snap to Padding, 7 nút Align, Set của Texel Density có nền repeat-last, Scale vẫn xanh lá (có góc repeat); bấm 1 lần, chọn shell khác, G chạy lại đúng nút đó.
- [ ] Snap to Padding (11/12): chọn shell chữ nhật 101x37px, padding 8 → 104x40px, 4 cạnh trùng vạch checker 8px, shell dời không quá 4px; shell không chọn đứng yên; chọn 1 face là cả shell; chồng shell scale chung; Ctrl+Z 1 lần về cũ; không chọn gì → warning.
- [ ] Check Padding (11/12; 15/12: dòng Padding của tab Check, nút Select): 2 shell cách 5px, Shell padding 8, ô Padding + 0 → chọn UV vertex 2 bên chỗ sát, dòng lệnh báo số UV; ô -3 → báo đủ khoảng cách; ô âm hết padding → báo không có khe để kiểm; ô nhớ sau khi mở lại. Chọn 1 mesh: chỉ kiểm trong đó; không chọn gì: cả scene. Scene nặng: thời gian chấp nhận được.
- [ ] Check Padding, shell đè nhau (15/12; giờ là dòng Overlap / Loose stack của tab Check), bật hay tắt checkbox Auto Group Overlapping đều như nhau: stack khít (sau Stack Similar) và bản mirror chồng khít không bị báo / chọn; stack lệch nhẹ báo "stack not exactly on each other" và chọn viền; shell khác hình đè nhau, hoặc 2 shell giống nhau lệch nửa cạnh, báo "overlap another shape".
- [ ] Packer MAX (exact), MAX (size tiers), Smart, Maya; nút Layout đổi chữ theo Packer. Keep parts together mờ khi Smart / Maya.
- [ ] Layout MAX: group và chồng không rã, không đè, trong 0-1, pin đứng yên; Result có `Gap min 8.0 px`, + Padding đậm xanh, Texel. Ctrl+Z 1 lần.
- [ ] Thanh tiến trình đếm `giây / Layout Time`; Esc dừng, giữ kết quả tốt nhất.
- [ ] 5 mẫu: hình thu nhỏ, click #2 áp mẫu 2, Ctrl+Z về #1. Sửa UV rồi click mẫu: báo phải Layout lại.
- [ ] Chọn shell trong ô 0-1: bản copy ở U 1–2 đứng yên.
- [ ] Smart / Maya tắt Rotate: không shell nào xoay, group giữ hình.
- [ ] Dòng kết quả (11/12): Live Texel luôn 4 dòng (Texel, vs Base, Size, Range), Selection Info 7 dòng, Layout Result 8 dòng (… Details, Notes), tên dòng luôn hiện, không chọn gì thì giá trị trống. Click nhiều shell / 1 shell / không chọn / mesh lớn, kéo rộng / hẹp panel: khung không đổi cao, không khoảng trắng dư, không dòng bị khung dưới che; chữ dài bị cắt thì rê chuột xem đủ. Chú thích màu 2 dòng không đè nút Heatmap. Layout lỗi (không chọn mesh): warning ở dòng lệnh, Result giữ kết quả cũ.
- [ ] Selection Info: đổi selection thì số đổi; Coverage + Padding khớp Result. Maya 2018 / 2019 (không numpy, 15/12): đủ Coverage, + Padding, Gap, Outside (lệch bản 2027 vài phần mười %); Outside luôn hiện, "0" khi không có shell ngoài tile.
- [ ] Tab Unwrap (15/12): 2 checkbox "Select + move whole ..." xám, không bấm được; qua Texel / Group & Pin / Layout thì bật lại, giữ đúng giá trị cũ. Hotkey Alt+Shift+G ở tab Unwrap vẫn đổi giá trị (xám nhưng tick đổi).
- [ ] Tab Check (15/12): 5 tab Unwrap · Texel · Group · Layout · Check, vừa panel 300 px không có mũi tên cuộn (tab đã nhớ là "Group & Pin" mở ra Group); tab Layout chỉ còn Snap to Padding, tab Texel vẫn có khung Check (Select in Range, Heatmap) như cũ; panel 300 px không cuộn ngang.
- [ ] Tab Check, Clean Up (15/12): 3 dòng Groups / Pins / Straighten list (không có Heatmap): có thì đèn đỏ + số, không có thì xanh "clean". Chọn 1 mesh: số chỉ đếm set có mesh đó; Delete xoá set chỉ của mesh đó, set chung với mesh khác chỉ mất phần mesh đó; không chọn gì: xoá hết, list Group & Pin / Straighten Edges cập nhật. Clean All hỏi trước, 1 lần Ctrl+Z trả lại hết.
- [ ] Tab Check, Check (15/12): Check All nằm trên cùng, không đổi selection, mỗi dòng đèn đỏ / xanh + số. Loose stack, Hard edge, Zero UV ở trên có thêm Fix; dưới vạch các dòng chỉ có Select, nút Select thẳng cột. Select từng dòng: Padding chọn UV vertex, Overlap / Loose stack / Tiny / Flipped / Outside chọn shell (theo UV Shell / UV Vertices), Self-overlap / Zero UV chọn face, Hard edge chọn edge, UV set chọn object; không thấy gì thì selection giữ nguyên. Mirror stack (nửa trái / phải chồng khít) không báo Flipped; cube mặc định có 5 Hard edge khi mọi cạnh hard. Ô Padding +, Tiny < nhớ sau khi mở lại panel.
- [ ] Tab Check, Fix (15/12): Loose stack: 2 shell cùng hình lệch 2 px → Fix → chồng khít từng UV, đèn xanh, selection giữ nguyên. Hard edge: cube mọi cạnh hard → Fix → 5 cạnh trong shell soft, 7 cạnh seam vẫn hard, đèn xanh. Zero UV: face UV dồn 1 điểm + face không có UV → Fix → các face đó thành mảnh riêng đã unfold, nằm giữa ô U -1 V 1 và được chọn, shell quanh không đổi. Mỗi Fix 1 lần Ctrl+Z trả lại.
- [ ] Delete Heatmap (15/12): mesh gán lambert1 cả object, mesh gán material khác, mesh gán 2 material theo face → Show Heatmap → Delete: không mesh nào xanh lá (mất shader), material về đúng từng face; Hypershade không còn `MAX_TexelHeat*`. Ctrl+Z hiện lại heatmap, Ctrl+Y xoá lại, Maya không crash. Show lại lần 2 vẫn có màu, Delete lần 2 vẫn đúng.

### 3.6 Texel (11/12)
- [ ] Thứ tự tab Unwrap · Texel · Group & Pin · Layout; mở lại panel về đúng tab cuối (kể cả tab đã nhớ từ bản trước); panel 300px không cuộn ngang; khung Live Texel / Texel Density / Check thu gọn được, nhớ trạng thái (11/12).
- [ ] Nút UV Checker mở cửa sổ UV Checker, cùng cửa sổ với nút ở MAX Collections. Scene cũ có checker (texture ở `MAX_Collections/UVChecker/...`): mở cửa sổ thì texture hiện lại (11/12).
- [ ] Live Texel (11/12): chọn mesh / UV shell / vài face / 1 UV → Texel, vs Base (số tô màu như heatmap), Size (px), Range ở cuối khi từ 2 shell; không có dòng Off. Kéo chọn liên tục không giật; mesh rất lớn (> 100k face trên 2019, > 300k trên 2027) báo "Big selection: click Measure". Tắt Update on selection: chỉ đổi khi bấm Measure. Rê chuột lên tên dòng có giải thích.
- [ ] Texel Density (12/12): 1 hàng Base Texel + Get (không còn Update), lưới 2 cột 10–50% | 60–100% có kẻ giữa, Set / Scale mỗi dòng đều nhau, 1 hàng slider 5–200% bước 5; panel 300px không cuộn ngang. Get: số đổi và lưu luôn, mở lại panel / Maya vẫn còn, không chọn gì thì giữ số cũ; gõ số + Enter cũng lưu, UV Toolkit nhận số; rê chuột nút thấy px/cm. Set: từng shell về đúng mức; Scale: cả khối; chạy cả khi chưa mở UV Editor, Ctrl+Z 1 lần. Ratio ô đầu = 0: "-" và warning; Flip U / V nhiều object. Maya 2019: Get / Set / Scale nhiều lần không lỗi "Maximum value must be greater", nút Get của UV Toolkit và marking menu cũng vậy.
- [ ] Select in Range (11/12): 1 hàng: nút "Select in Range (% of Base)" giãn theo bề ngang, rồi 2 ô số mặc định 0 to 80, nhớ sau khi mở lại; chọn vài mesh → chỉ shell có texel trong khoảng % của Base được chọn (kiểu UV Shell), dòng lệnh "N of M shells between ..."; không chọn gì → cả scene; không shell nào trong khoảng → "No shells between ...".
- [ ] Heatmap (11/12): Show → mesh tô 13 màu như chú thích 2 hàng (mốc ở giữa dải, 12/12: 85–95% màu 90%; dưới 5% đen (13/12), từ 115% đỏ; màu trong viewport gần đúng màu chú thích); Hide → material cũ từng face trở lại (mesh nhiều material); heatmap trên checker: Hide về checker, Remove Checker gỡ cả hai; bấm ảnh checker khi heatmap bật: heatmap gỡ trước. Set / Scale khi heatmap bật: màu tự đổi (scale đúng 80% ra màu dải 80%), Ctrl+Z 1 lần trả cả UV lẫn màu.
- [ ] Delete Heatmap (tên cũ Hide) trên file cũ bị lỗi (12/12): mở lại file lưu lúc còn heatmap, hoặc Combine khi đang có heatmap → Delete: hết màu, material cũ về, không lỗi. Remove Checker cũng vậy.
- [ ] Marking menu Separate (16/12; cài prefs: đóng Maya, Install.bat chọn 3): chọn 3 mesh (2 cái nhiều phần, 1 cái 1 phần) → Separate: 2 cái được tách, cái 1 phần để yên, các phần mới được chọn; dòng lệnh báo số; Ctrl+Z 1 lần về cũ. Chọn 1 mesh như cũ vẫn chạy.
- [ ] Fit chọn lại (16/12): Fit 10 shell (vài cái không vừa) → xong cả 10 được chọn (UV shell), Result vẫn báo số không vừa.
- [ ] Marking menu Maya 2018 / 2019 (12/12): chép `menu_MaxMakingMenu.mel` vào `prefs\markingMenus`, mở Maya: không lỗi `-header`, menu đủ mục.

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
