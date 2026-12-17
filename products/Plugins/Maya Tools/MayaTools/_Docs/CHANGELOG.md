# Changelog: MayaTools

Mỗi thay đổi ghi dưới **Unreleased**: `### <ngày>` → `#### <thay đổi>`, 1–3 dòng (sửa gì, vì sao). Chi tiết test nằm ở `TEST-CHECKLIST.md`. Version (`MAX_Collections/SYS_Version.mel`) chỉ tăng khi được yêu cầu; lúc đó khối Unreleased thành mục version mới.

Bản đang chạy: `SYS_Version.mel` = `20240411`. Bản đầy đủ cũ của file này (có chi tiết test): `Maya Tools\_Docs_old_20261130\CHANGELOG.md`.

## [Unreleased]

### 2026-12-17

#### MAX Collections: Hold Edges (tool mới, Model > Tools sau View Flatten)
- Chặn cạnh cho highpoly. Bảng 5 dòng, mỗi dòng: Get (độ dài trung bình cạnh đang chọn), Width, Hold 2, Hold 4, Set Length; 5 giá trị nhớ qua lần mở sau (mặc định 0.1 / 0.2 / 0.5 / 1 / 2).
- Hold 2: thêm 1 cạnh mỗi bên cạnh đang chọn, cách đúng Width (world, theo scene unit), cạnh gốc đứng yên. Hold 4: thêm 2 cạnh support cách 2 × Width. Làm bằng Bevel chamfer off nên loop kín, đoạn hở, góc chữ L đều chạy. Width quá nửa cạnh bên ngắn nhất thì tự giảm còn nửa cạnh đó và báo; mặt mỏng cạnh loop có sẵn và face không phải tứ giác (đầu hở, góc) cũng báo.
- Adjust last Hold: kéo thanh Width để đổi độ dày lần Hold vừa rồi ngay trên node bevel, mỗi lần kéo 1 bước undo.
- Set Length: chọn các cạnh ngang qua phần chặn → đặt dài đúng Width, 1 đầu đứng yên. Tự giữ bên có góc gắt hơn; chọn thêm 1 cạnh của bên muốn giữ, hoặc Keep side > Flip để đổi. Preserve UVs. Không phân biệt được bên nào thì báo.
- Settings > Smooth preview: phím 1 / 3 cho mesh đang chọn. Dòng đầu cửa sổ: số cụm (cam đậm), số cạnh, max width. Mỗi nút 1 Ctrl+Z, G lặp lại đúng nút + đúng Width. File kéo vào shelf: `HoldEdges/_Drag to Maya to install.mel`.

### 2026-12-16

#### MAX Collections: View Flatten squash hàng loạt theo cạnh
- Squash onto Line (Horizontal / Perpendicular / Vertical) khi chỉ chọn cạnh: mỗi cụm cạnh nối nhau (chung một điểm) squash lên đường riêng theo 2 đầu của nó, nhiều cụm một lần, 1 Ctrl+Z. Cụm chỉ 1 cạnh (2 điểm) đứng yên, các cụm khác vẫn ép; viewport báo số cụm đã ép và số cụm bỏ qua. Chọn điểm, mặt hoặc lẫn lộn: 1 squash như cũ. Point / Multi Point không đổi. Slide Edge / Surface tính theo từng cụm.
- Dòng đầu cửa sổ: số squash sẽ làm và cái đang chọn (`3 squashes · 24 edges (27 points)`, `8 faces (15 points) · 1 squash`), cụm quá nhỏ ghi màu cam; tự cập nhật khi đổi selection. Dưới nó là ghi chú xám "Batch squash: select edges, one squash per piece".
- Settings > Each edge piece (mặc định bật, optionVar `MAXVF_eachPiece`): tắt thì cạnh rời nhau ép chung 1 đường như trước.

#### UV Max Power: soát theo Master Code Review Checklist
- Scale theo texel (Texel), Fit into Free Space và Auto Unwrap: mọi lệnh giữa mở và đóng undo chunk đều nằm trong `catch`, lỗi giữa chừng (mesh khoá, reference) không còn để chunk mở làm undo của Maya chập chờn. Scale lỗi thì báo warning.
- Move snaps to padding grid: bỏ `eval` của Python, tham số đọc bằng `ast.literal_eval` (chỉ nhận số, chuỗi, list, True/False).
- Đèn xám của tab Check lấy màu `bgControl` của THEME thay vì màu viết cứng.
- Group set chứa thành viên Maya không tìm thấy (đã xoá, trùng tên): báo warning một lần thay vì bỏ qua im lặng.
- Bỏ các import thừa (math, random, numpy, _poly_area).

#### MAX Collections: Normal Check (tool mới, tab Bake > Tools)
- Chọn low poly rồi bấm Check Normal Map: đọc tấm normal (tự lấy từ material: bump2d Tangent Space Normals, aiNormalMap, StingrayPBS...; hoặc chọn file), xem qua UV của mesh và liệt kê chỗ nghi lỗi bake. Mỗi dòng ghi số vertex ngay chỗ lỗi (VD `BakeSet_4_Low vtx 438, 509`), bấm là chọn đúng các vertex đó: Triangle = 2 đầu các cạnh bị hằn, Hard edge = 2 đầu edge, Tilt / Spot = vertex nằm sát pixel lỗi trong UV (8 px trên map 2K), không có thì vertex gần nhất; không chọn cả face / shell (cây Python: trung bình 2.4 vertex một dòng). Thư mục `MAX_Collections/NormalCheck/`.
- Nút **Map in UV Editor** (hiện tấm normal trong UV Editor), **Errors in UV Editor** (tấm normal tối đi, lỗi tô màu lên: Triangle vàng, Hard edge xanh lơ, Tilt đỏ, Spot cam), **Clear** (gỡ ảnh, trả ảnh cũ của UV Editor). Nạp bằng `textureWindow -loadImage` nên hiện được cả khi material không có texture đó; bản sao tối đa 1024 px trong thư mục temp của Maya, tên mới mỗi lần, tắt quản lý màu cho ảnh này (Maya 2027 từng crash trong OCIO với ảnh 2048 nạp kiểu này).
- 4 loại: **Triangle** (màu đổi bậc ngang một cạnh low poly / đường chéo quad dọc gần hết chiều dài, 2 bên phẳng và vẫn khác màu cách 6 px: hằn tam giác; bevel dạng dốc mượt và rãnh highpoly nằm đúng trên cạnh không tính), **Hard edge** (hard edge nằm giữa UV shell, chỉ đọc mesh), **Tilt** (pixel nghiêng quá 70° thành mảng rộng từ 5 px, hoặc quay ngược quá 90°: chỗ nhìn đen trong viewport, tia bake hụt highpoly / thiếu cage; thành dựng đứng mảnh của lỗ / panel không tính), **Spot** (đốm nhỏ tròn nghiêng hẳn một phía giữa vùng phẳng; rivet, lỗ, vạch bevel đứt khúc, vùng nhám không tính).
- Không cần numpy (chạy được 2018 / 2019): lọc pixel bằng thao tác byte chạy trong C. Map 2K + 10k tam giác (cây Python) khoảng 2 giây. Không phân biệt OpenGL / DirectX (chỉ dùng độ nghiêng và độ chênh màu). Chỉ xét UV trong tile 0-1 (báo số face nằm ngoài).
- Setting (optionVar `MAXNC_*`): góc Tilt, góc Spot, bậc màu Triangle, bật / tắt từng loại, Save error map (`<tên map>_check.png` cạnh map: mỗi loại một màu trên nền shell xám).
- Maya 2027 đọc ảnh có alpha thì nhân sẵn alpha vào màu (alpha 0 thành đen): map có pixel alpha < 255 được đọc lại bằng Qt để lấy đúng màu.
- Không bắt được chỗ tia trượt mà baker tô màu phẳng (128, 128, 255): nhìn map giống hệt mặt phẳng thật.

#### Marking menu: Separate nhiều object một lúc
- Mục Separate gọi `MAX_Collections/Separate.mel` thay cho `SeparatePolygon` của Maya (báo lỗi khi chọn nhiều object): tách từng mesh đang chọn (chọn component thì lấy object của nó), mesh chỉ 1 phần thì bỏ qua, xong chọn hết các phần, 1 lần Ctrl+Z. Cần cài prefs (Install.bat chọn 3, đóng Maya trước).

#### MAX Collections: Swap Tool thành 3 tab, tab Model bỏ UV Set List
- Cửa sổ Swap Tool: 3 tab (Swap Tool, Swap 2 Objects, Layer Management) thay cho 3 khung thu gọn; nhớ tab đang mở (optionVar `MAX_SwapToolTab`). Tên giữ như cũ. Rộng tối thiểu 320 px (trước 240) cho đủ 3 tab (đo trong Maya 2027: 300 px). List của Swap 2 Objects cao 40 px (trước 30) cho hiện đủ 2 dòng. List của tab Swap Tool và Layer Management giãn theo chiều cao cửa sổ (formLayout), bỏ giới hạn 500 px; cửa sổ mở ra cao 400 px và không còn tự thu nhỏ khi bấm Get / Store / mở Layers Settings.
- Tab Model > Tools: bỏ nút UV Set List (vẫn còn ở tab UV).

#### UV Max Power: Fit chọn lại toàn bộ, Auto Group Overlapping lên đầu tab Group
- Fit into Free Space xong thì chọn lại tất cả shell đã đem đi xếp (cả khối đã vào lẫn khối không vừa), không chỉ chọn khối không vừa; Result vẫn báo số khối không vừa.
- Tab Group: khung Auto Group Overlapping lên trên Groups / Pins; icon info cạnh nút Select overlapping shells, bấm ra hộp mô tả shell nào được gộp, shell nào không, bật tắt ở đâu, lệnh nào dùng.

#### UV Max Power: Clean All lên đầu khung Clean Up
- Nút Clean All nằm trên cùng khung Clean Up như Check All, màu xanh (bỏ đỏ); vẫn hỏi lại trước khi xoá.

### 2026-12-15

#### UV Max Power: Fit into Free Space (tab Layout > Auto)
- Nút mới dưới nút Layout: nhét các shell đang chọn vào chỗ trống của tile 0-1, mọi shell khác của các mesh đang hiện trong UV Editor (chọn hoặc highlight) đứng yên. Giữ nguyên kích thước (texel), khối lớn trước, chỗ trống thấp nhất trước; khe >= Shell padding, cách mép >= Tile padding. Checkbox Rotate bật: thử thêm xoay 90°. Group / pin / stack đi nguyên khối theo 2 checkbox đầu panel, Lock pins: khối có pin khoá đứng yên.
- Khối không có chỗ thì để nguyên, Layout Result báo số khối không vừa; dòng Shells, Coverage, + Padding đo lại cả tile. 1 lần Ctrl+Z.
- Chạy cả Maya 2018 / 2019 (không cần numpy): cả tile là 1 số nguyên Python, chỗ trống của 1 hình trên cả tile = vài phép dịch bit cho mỗi hình chữ nhật của nó. Vẽ dư để không bao giờ hụt padding (khe thực tế 8-10 px với padding 8).
- Tìm nhiều cách (16/12), trong Layout Time, xong sớm khi đã vào hết, Esc giữ kết quả tốt nhất: thứ tự (diện tích / cao / rộng / cạnh dài), chỗ đặt (thấp nhất, hoặc lỗ chật nhất vừa khối: lỗ nhỏ lấp trước, chỗ rộng để cho khối to), khối không vừa thì gỡ khối nhỏ hơn ra nhét khối to vào rồi đặt lại khối nhỏ, gỡ 1-4 khối rồi xếp lại (ruin & recreate). Lưới ~2 px cho nhiều lượt thử, rồi lưới 1 px cho lỗ vừa khít. Khối không vừa được chọn sẵn sau khi chạy.
- Xoay (16/12): Fit dùng chung checkbox Rotate + menu bước của Layout settings; menu bước có thêm "Free": Fit thử mỗi 15° cộng góc đưa từng shell vào hộp nhỏ nhất (và 3 góc vuông của nó); Layout Smart / Maya xoay theo bước 15°; bộ MAX vẫn xoay mỗi khối về hộp nhỏ nhất rồi theo góc vuông.
- Ô Padding + trong Layout settings (16/12), dùng chung cho Layout và Fit: cộng / trừ vào Shell padding cho khe 2 nút này để lại (ví dụ -2 để nhét lỗ sát hơn), nhớ khi mở lại. Check Padding vẫn có ô riêng.
- Chưa có: dời bớt shell xung quanh để lấy chỗ (Allow nudging).

#### UV Max Power: Auto Group Overlapping chỉ gộp shell đặt chồng cố ý
- Checkbox "Select + move whole Auto Group Overlapping" (giữ tên) giờ chỉ gộp thành 1 khối: shell cùng hình chồng lên nhau (như Stack Similar, cả bản mirror; lệch dưới 1% khung), hoặc shell nằm trọn trong viền ngoài của shell lớn hơn (nằm trên mặt nó hay trong lỗ của nó) và nhỏ hơn rõ (dưới 95% diện tích). Shell lỡ đè một phần (thò ra ngoài viền, hoặc 2 hình khác nhau cùng viền chồng nhau) không gộp nữa: Layout / Unstack tách ra, tab Check báo ở dòng Overlap.
- Unstack luôn giữ shell nằm trong shell lớn đi chung với nó (như stack cùng hình), dù checkbox bật hay tắt.
- Một chỗ cho luật này: `build_clusters` (UVMaxPower_Shells.py). Chọn theo khối, Layout, Unstack, Align, Snap to Padding, nút Select overlapping shells đều theo; các phép đo (tab Check, Selection Info) vẫn thấy mọi chỗ đè để báo được chỗ lỡ đè.

#### UV Max Power: tab Check mới (Clean Up + Check)
- Tab thứ 5 sau Layout. Mọi dòng làm trên selection, không chọn gì thì cả scene. Mỗi dòng có đèn (đỏ: còn / có lỗi, xanh: sạch, xám: chưa check), số đếm và nút Select (Clean Up: Delete).
- **Clean Up**: Groups, Pins, Straighten list (danh sách Straighten Edges), mỗi dòng nút Delete, thêm nút đỏ **Clean All** (hỏi trước, 1 lần Ctrl+Z trả lại hết). Set chứa cả mesh khác chỉ bỏ phần của mesh đang chọn. Heatmap không nằm ở đây: xoá bằng Delete Heatmap ở tab Texel.
- Tab Group & Pin đổi tên thành **Group** cho 5 tab vừa panel 300 px (không còn mũi tên cuộn); tab đã nhớ tên cũ vẫn mở đúng.
- **Check**: nút **Check All** trên cùng (chạy hết, không đổi selection), rồi ô Padding + / Tiny <. Dòng có nút **Fix** ở trên: Loose stack (cùng hình chồng lệch; Fix đặt từng UV lên UV cặp như Stack Similar), Hard edge (cạnh hard không phải đường cắt UV; Fix = Soften Inner Edges trên các shell đó, seam vẫn hard), Zero UV (face không có diện tích UV, face không có UV; Fix chiếu planar riêng các face đó, unfold, dời vào giữa ô U -1 V 1 và chọn để đặt tay). Dưới vạch là dòng chỉ có Select: Padding (chuyển từ tab Layout, ô offset giữ nguyên), Overlap (khác hình đè nhau), Self-overlap (shell tự gập lên mình), Tiny UV (dưới N px, mặc định 2), Flipped (shell lật mà không nằm lên bản không lật của nó), Outside (ngoài 0-1 hoặc vắt qua mép tile), UV set (nhiều hơn 1 set hoặc set hiện tại không phải map1). Select check lại rồi chọn; Fix 1 lần Ctrl+Z, xong tự check lại dòng đó.
- Tab Layout chỉ còn Snap to Padding. Tab Texel giữ nguyên khung Check (Select in Range, Show / Delete Heatmap, bảng màu).
- Padding, Overlap, Loose stack dùng chung phần tính với Check Padding cũ (`find_padding`); "cùng hình" dùng `UVMaxPower_Similar.py`.

#### UV Max Power: nhận diện shell cùng hình (1 chỗ dùng chung)
- File mới `UVMaxPower_Similar.py`: 2 shell cùng hình khi ghép được từng face theo lưới (mỗi UV đúng 1 UV, không ghép theo điểm gần nhất) và sau khi dời (+ scale nếu cho) mọi UV lệch dưới 1% khung. Dùng cho Stack Similar, bước 10 Auto Unwrap và Check Padding.

#### UV Max Power: Stack Similar khớp từng UV, thêm Scale to fit
- Trước đây chỉ dời tâm nên các điểm lệch nhẹ (đến 1%); giờ mỗi UV đặt đúng lên UV cặp của nó, chi tiết nhỏ không bị nhập như Match UV của Maya.
- Checkbox mới "Stack Similar: scale to fit (up to 10%)" ở khung Stack / Pack: shell cùng hình to / nhỏ hơn đến 10% cũng được chồng. Nút Stack Similar và bước 10 Auto Unwrap dùng chung checkbox này.
- Checkbox mới "Stack Similar: mirrored too" (mặc định tắt): shell là hình soi gương của shell kia (lật theo U hoặc V, ví dụ tai trái / phải unwrap riêng) được lật rồi chồng khít lên. Texture trên shell đó bị ngược, nên chỉ bật khi muốn mirror UV.
- Khung Stack / Pack: 2 cột, Unstack | Stack Similar ở hàng 1, Pack Meshes xuống hàng 2.
- Bấm Stack Similar xong chỉ còn chọn các shell vừa được chồng (shell bị dời và shell nó nằm lên); không chồng được gì thì selection giữ nguyên.
- Nút Stack Similar không xoay shell nữa: trước đây sau khi chồng còn chạy bước 11 của Auto Unwrap (xoay mỗi chồng về hướng thẳng), làm UV đã xếp tay bị xoay lung tung. Giờ nút chỉ dời / khớp điểm; Auto Unwrap vẫn có bước 11.

#### UV Max Power: Check Padding không bắt nhầm stack
- Shell đè nhau giờ được phân loại, không theo checkbox Auto Group Overlapping nữa: stack khít (cả bản mirror) không báo; stack lệch nhẹ báo riêng "not exactly on each other"; shell khác hình đè nhau luôn báo "overlap another shape". Trước đây tắt checkbox thì stack cố ý cũng bị chọn, bật thì shell khác hình đè nhau bị bỏ qua.

#### UV Max Power: Delete Heatmap
- Nút Hide Heatmap đổi thành **Delete Heatmap** (shader / shading group heat vốn đã bị xoá).
- Mesh mà mọi face về cùng 1 material thì được gán lại cả object như trước khi tô (trước đây thành gán theo face), nên history còn ít `groupId` / `groupParts` hơn.
- Bản đầu hôm nay có xoá luôn `groupId` / `groupParts`: mesh mất shader (màu xanh lá) và Ctrl+Z / Ctrl+Y làm Maya crash, nên đã bỏ. Còn lại vài `groupId` trống, vô hại (Maya tự gán material cũng để lại như vậy).

#### UV Max Power: Selection Info đủ dòng trên Maya 2018 / 2019
- + Padding và Gap trước cần numpy nên Maya 2018 / 2019 không hiện; giờ có cách tính bằng Python thường (lưới thô hơn, lệch vài phần mười %, chậm hơn: 257 shell khoảng 1.8 s).
- Dòng Outside luôn hiện, ghi "0" khi không có shell ngoài tile.

#### UV Max Power: 2 checkbox Select + Move xám ở tab Unwrap
- Tab Unwrap không chọn theo group, nên 2 checkbox "Select + move whole ..." xám và không bấm được ở đó; qua tab khác thì bật lại, giữ giá trị.

### 2026-12-13

#### UV Max Power: icon Cut / Sew
- Nút Cut / Sew Toggle dùng icon `CutSewUVTool.png` của Maya thay cho icon chéo cut + sew tự vẽ.
- Dòng "Toggle Select + Move: <phím>" (Group & Pin) chữ nghiêng (`obliqueLabelFont`).

#### MAX Collections: tab UV, Bake theo kiểu Model > Tools
- Nút trong khung Tools của tab UV và Bake: icon trên chữ dưới, cao 70px, 3 cột tự giảm khi panel hẹp, như Model > Tools.
- Tab UV: hàng 1 UV Toolkit, UV Max Power, UV Checker; divider; hàng 2 UV Set List, Flatten Model by UV. Bỏ Polyraven khỏi tab (file vẫn còn).

#### Loop Rebuild: nút 0 thành Respace
- Nút 0 ở Relative ghi "Respace", chữ cam, ô rộng hơn để đủ chữ; ghi chú dưới hàng đổi theo. Chức năng không đổi.

#### UV Max Power: Align thêm 4 góc
- Tab Layout > Align: 4 ô góc trống của lưới 3×3 giờ là Align trái trên / phải trên / trái dưới / phải dưới (icon `AlignUpLeft` / `AlignUpRight` / `AlignBottomLeft` / `AlignBottomRight`), canh 2 cạnh một lần, 1 bước undo, G lặp được. UV lẻ thì dồn về góc đó.

#### MAX Collections: tab UV gọn lại
- Bỏ nhóm UV Toolkit: nút UV Toolkit và UV Max Power thành 2 ô đầu lưới Tools, cùng kiểu các ô khác, bỏ nền xanh lá.
- Bỏ UV Gridding và Delete Edge Preserve Border khỏi tab (file vẫn còn trong `Ari_Cgjishu.net`).

#### Loop Rebuild, View Flatten, UV Max Power: icon riêng + file thêm nút shelf
- Nút trong MAX Collections dùng icon riêng của tool (`loop-rebuild.png`, `view-flatten.png`, `uv-max-power.png`) thay icon Maya (`polyReduce`, `alignTool`, `polyLayoutUV`).
- Mới: `<tên>-shelf.mel` cạnh icon, kéo vào viewport là thêm nút vào shelf đang mở (kéo lại thì cập nhật, không trùng). Icon và tool lấy từ folder của file, không ghi cứng đường dẫn; chạy trên 2018.

#### MAX Collections: tab Setup màu chủ đạo xanh dương
- `headerSetup` từ xám đen `bgTertiary` (#343434) thành `cBlueBg` (#505661): header các nhóm tab Setup và khung cửa sổ Screenshot giờ xanh dương, cùng kiểu cam (Model), xanh lá (UV).
- Thanh màu dưới tab Setup (`-topStrip`) từ `bgSecondary` (#222222, gần đen) thành `cBlue` (#7895cf).

#### MAX Collections: màu active đổi sang #5285a6
- Token `cActive` (Working Unit đang dùng, toggle ON ở Attribute Editor, Main Obj, view đang chọn) từ #43ffa3 thành #5285a6.
- Nút chế độ Background Color đang chọn (trước `cGreen`) và kết quả Layout Result đang dùng ở UV Max Power (trước số cứng) cũng xài `cActive`. UV Max Power chạy riêng có màu dự phòng #5285a6; Screenshot Set Up Tool sửa số dự phòng.

#### UV Max Power: Straighten Locked thành Straighten Edges, gộp Keep Straight vào Straighten
- Khung Straighten xuống dưới Stack / Pack, chứa luôn Straighten Edges (icon mới, kèm nút info) và header Straighten Edges Options (luôn mở, không thu gọn: list cạnh, Add / Remove, Corner angle). Không còn khung Keep Straight.
- Straighten border có icon. 2 svg mới ghi màu trực tiếp để 2018 / 2019 hiện đúng. Chỉ đổi giao diện và chữ; cạnh đã lưu và optionVar giữ nguyên.

#### UV Max Power: icon cho các nút tab Unwrap
- Khung Unwrap: hàng 1 Planar from Camera | Cut / Sew Toggle, hàng 2 Soften Inner Edges | Unfold Inside. Icon Maya cạnh chữ 2 dòng; Cut / Sew là icon Cut + Sew xếp chéo.
- Khung Stack / Pack: icon Unstack, Stack Similar, Pack Meshes, chữ 2 dòng. Panel 300px không còn thanh cuộn ngang.

#### MAX Collections: tab UV và Model bỏ sub tab, về nhóm thu gọn
- UV: 5 nhóm UV Toolkit / Tools / Select by Type / Unfold / Snap and Pivot. Model: 4 nhóm Modify Object / Tools / Ari Tools / Misc Actions. Mỗi nhóm nhớ đóng/mở.
- Proc chung `MAX_CollapseFrameCMD` (Bake dùng luôn, optionVar giữ như cũ). Trong mỗi nhóm có `columnLayout`, nên các hàng sát nhau và divider đúng 20px như cũ (frameLayout trống tự chèn 7px).

#### MAX Collections: icon góc nút lặp dùng PNG
- Icon repeat-last ở góc dưới trái các nút lặp (`maxIconTextButton`) đổi từ `icons/repeat-last.svg` sang `icons/repeat-last.png`.
- Loop Rebuild, View Flatten, UV Max Power dùng `repeat-last.png` riêng trong thư mục của mình (`-cornerIcon` nhận đường dẫn tính từ MayaTools).

#### MAX Collections: Background Color chia 3 chế độ
- Setup > Start: 3 nút Maya Default / Solid / Gradient, chỉ hiện trang của chế độ đang dùng, 3 trang cao bằng nhau. Maya Default vẫn bấm là sang màu kế (thêm hàng 4 ô: đen, xám, xám sáng, gradient mặc định).
- Gradient: 12 mẫu chuyển trên xuống dưới: khối 4×2 (7 màu cầu vồng + xám) và khối 2×2 bên phải (4 cặp hay dùng Sunset / Ocean / Horizon / Studio); trên pastel dịu, dưới tối, tương phản rõ), nút Top / Bot hẹp lại, bấm đặt cả 2 màu; bỏ 18 ô màu lẻ, 2 checkbox Top / Bot và nút Default Gradient. Ô Solid to lên 30px.

#### UV Checker: khung Maya Checker (checker của UV Editor)
- Bật / tắt checker của Maya, Size = Map size / Shell padding của UV Max Power (2048 / 8 = 256), 6 mẫu 2 màu, Gradient + 4 mẫu, ô Multi-Color; mỗi mẫu là ô vuông, 2 màu chia chéo 2 góc. Ghi vào optionVar của Maya nên Checker Map Options khớp.
- Cửa sổ UV Checker luôn mở rộng 280px (trước đó đã rộng thì không thu hẹp lại được).

#### UV Max Power: tab Layout chia 2 tab con Manual / Auto
- Manual: Snap and Align + Selection Info. Auto: Layout settings, nút Layout, Layout Result. Bỏ hàng tab con Result / Info cũ; Layout xong tự mở Auto.

#### UV Max Power: Move snap chỉ bám lưới lúc thả chuột, 1 lần Ctrl+Z
- Bỏ Step Snap (kéo mượt, setting Move của Maya trả về như cũ). Thả chuột: góc gần nhất của khung bao vào điểm lưới Shell padding, gộp với cú kéo thành 1 bước undo.
- Trước đó vẫn lệch lưới: Maya không phát `DragRelease` cho UV Editor, giờ nhận cú kéo qua tên undo.

#### UV Max Power: phím tắt hiện trên panel, đổi được
- Dòng "Toggle Select + Move: Alt+Shift+G" dưới 2 checkbox, nút Change: chọn Ctrl / Alt / Shift + phím, báo khi phím đang có lệnh khác.

#### UV Max Power: chú thích màu Texel thành ô màu + số
- Hàng trên 13 ô màu, hàng dưới số % chữ nhỏ, chia đều theo bề ngang panel. Dưới 5% giờ màu đen (cả heatmap).

### 2026-12-12

#### UV Max Power: 2 checkbox trên cùng là luật chung cho group / pin / chồng shell
- Tên mới "Select + move whole Group / Pin" và "Select + move whole Auto Group Overlapping": chọn, Layout, Unstack, Align, Snap to Padding, Check Padding đều theo. Checkbox "Overlapping shells move as one block" (tab Group & Pin) gộp vào checkbox thứ hai. Layout giờ chỉ giữ group khi checkbox bật.
- Alt+Shift+G tắt / bật lại cả hai (Alt+Shift+A bận: lệnh Fluids mặc định của Maya). Lock pins bật: Unstack, Align, Snap không đụng khối có shell pin.

#### UV Max Power: khung Snap and Align (tab Layout)
- Align 7 nút chuyển từ MAX Collections (UV > Unfold / Align, đã bỏ bên đó), giữ group / chồng shell, G lặp lại. Checkbox "Move snaps to padding grid": kéo shell bằng Move xong thì góc gần nhất của khung bao (1 trong 4) rơi đúng vạch checker Shell padding (tính từ UV 0).
- Snap to Padding: group là 1 khung; báo khi có khối sát hơn padding sau khi snap.

#### UV Max Power: Unstack giữ group, khe = Shell padding
- Group nằm trên nhiều mesh thì các mesh đó xếp chung. Auto Unwrap vẫn khe 2%.

#### UV Max Power: Straighten Locked giữ shell UV lật
- Trước đây unfold làm shell lật thành thuận. Giờ lật lại sau khi thẳng, UV pin về đúng chỗ cũ.

#### UV Max Power: Texel Density gọn lại, Get lưu luôn
- 10 mức 10–100% (2 cột) + 1 slider 5–200% bước 5. Get gộp Update: đo rồi lưu (trước đây quên Update là mất số).
- Get / Set / Scale dùng phép đo của tool: hết lỗi "Maximum value must be greater than minimum value" ở 2019. Hết warning `Converting string "2048"`.

#### UV Max Power: dải màu heatmap đặt mốc 10% ở giữa
- 85–95% = màu 90%, 105–115% = màu 110%, dưới 5% và từ 115% là 2 màu ngoài cùng. Màu không đổi.

#### UV Max Power, UV Checker: Hide Heatmap / Remove Checker không sót
- Lỗi khi mesh đã Combine còn history, node bị lock, hoặc mất link material: 1 chỗ lỗi làm dừng hết. Giờ trả từng mesh; mất link thì về lambert1 và báo tên.

#### Marking menu chạy được ở Maya 2018 / 2019
- Bỏ cờ `-header` và `-visible` (chỉ Maya mới có) khỏi `menu_MaxMakingMenu.mel`; installer tự bỏ nếu Maya mới ghi lại.

### 2026-12-11

#### UV Max Power: Snap to Padding, Set / Scale (Texel Density) lặp bằng G
- Thành `iconTextButton -rpt 1` với nền repeat-last như các nút lặp khác của panel; Scale giữ màu xanh lá (vẫn có góc repeat).

#### UV Max Power: nút Snap to Padding (tab Layout); hàng Map size lên trên cùng
- Dưới Check Padding: đưa bounding box của shell đang chọn lên lưới Shell padding (padding 8: vạch mỗi 8px từ UV 0, khớp checker 8px): cỡ thành 8, 16, 24…px (ngang, dọc riêng), dời tới vạch gần nhất (tối đa nửa padding) nên 4 cạnh nằm đúng vạch. Chồng shell tính 1 box. Ctrl+Z 1 lần.
- Hàng Map size / Shell padding / Tile padding lên đầu panel, kẻ ngang giữa nó và 2 checkbox Auto select.

#### UV Max Power: nút Check Padding (tab Layout); hàng Map size gọn lại
- Dưới nút Layout: `[Check Padding] [0] px`. Chọn (UV vertex) chỗ 2 shell cách nhau dưới Shell padding + số chỉnh (8 và -1 → dưới 7px), đo viền tới viền; shell đè nhau cũng bắt. Chồng cố ý ("Overlapping shells move as one block") tính là 1 khối. Có chọn: mesh / shell đó; không chọn: cả scene.
- Hàng Map size: tiêu đề sát ô (1 khối cao cố định), kẻ ngang trên, 2 kẻ dọc giữa 3 cột, bỏ kẻ trước hàng tab.

#### UV Max Power: Map size / Shell padding / Tile padding chung cho mọi tab
- 1 hàng 3 cột (tiêu đề, rồi ô chỉnh) ngay dưới 2 checkbox Auto select; bỏ khung Map settings ở tab Layout và ô Map Size ở tab Texel. Layout, Selection Info, Texel đều đọc từ đây (`UVMP_MapSize`, `UVMP_Padding`).
- Map size là menu 512–8192, lưu `MAX_MapSize` (px); lần đầu lấy số cũ của tab Texel, không có thì của tab Layout; số lạ làm tròn về mức gần nhất.

#### UV Max Power: Stack / Unstack theo vùng chọn, bỏ Equalize; MAX Collections bỏ nút Texel Density
- Stack Similar / Unstack chỉ làm trên shell đang chọn (shell, UV, face: trọn shell; Unstack: trọn chồng); chọn object thì cả mesh như cũ. Auto Unwrap không đổi.
- Tab Texel: bỏ Equalize (nút và code); 1 hàng nút "Select in Range (% of Base)" + 2 ô số; dải màu / Range bỏ qua sai số float32 của UV (scale đúng 80% ra đúng dải 80%).
- MAX Collections > UV: bỏ nút Texel Density và `MAX_LoadUVValuesCMD` (chuyển số của bản rất cũ); UV Checker một nút cả hàng.

#### UV Max Power: Scale texel không qua UV Toolkit, tab Texel sau Unwrap
- Scale (5 hàng) và Ratio Scale tự scale bằng `polyEditUV` quanh tâm vùng chọn (như Scale của UV Toolkit), không ghi đè số trong UV Toolkit, không cần mở UV Editor; 1 bước undo.
- Hàng Ratio Scale: nút Scale giãn theo bề ngang, 2 ô số giữ cỡ. Thứ tự tab: Unwrap · Texel · Group & Pin · Layout.

#### UV Max Power: dòng kết quả không còn nhảy, tab nhớ theo tên
- Layout Result, Selection Info, Live Texel: dòng cố định, tên dòng luôn hiện, chỉ đổi chữ giá trị (trước xoá rồi tạo lại dòng mỗi lần chọn, Maya tính chiều cao theo số dòng cũ nên dư khoảng trắng hoặc dòng bị che). Mỗi dòng 1 hàng 18px, bỏ phần Python đo chữ theo bề ngang; chữ ngắn, đủ ở tooltip; lỗi khi bấm nút báo ở dòng lệnh. Result gộp Details / Notes; chú thích màu 2 dòng cố định.
- Hết khoảng trắng dưới dòng và chú thích bị cắt: ô chữ không còn tự xuống dòng (ô tự xuống dòng báo cho Maya chiều cao cần ở bề ngang nhỏ nhất, 2–3 hàng, nên khung cao dư); chữ dài bị cắt ở mép, không làm panel rộng ra.
- Tab được nhớ và kiểm theo tên (`UVMP_TabIs`), đổi thứ tự tab chỉ sửa `UVMP_TabNames`.

#### UV Max Power: tab Texel (UV Checker, texel live, Texel Density, Check)
- Tab **Texel** (sau Unwrap): nút UV Checker mở cửa sổ checker; Live Texel (texel của selection theo shell chạm tới, % so với Base, cỡ pixel, Range min–max khi từ 2 shell); Texel Density (chuyển nguyên từ MAX Collections > UV > Transform: Map Size, Base Texel, 5 hàng Set / Scale, Ratio Scale, Flip); Check: Select in Range (shell có texel từ X% đến Y% của Base), Equalize, Show / Hide Heatmap.
- Heatmap 13 màu theo % của Base (dưới 10% xám đen, 10% → trên 120% tím → đỏ), đổi material giống UV Checker (shading group tạm nối về group cũ), Hide trả đúng material; Set / Scale / Equalize tự tô lại. 5 hàng Set / Scale giờ theo thanh trượt khi Update (trước luôn về 100/80/60/40/20%).

#### MAX Collections: UV Checker và Transform chuyển sang UV Max Power
- `UVChecker/` chuyển vào `UVMaxPower/UVChecker/` (1 bản dùng chung; scene cũ trỏ đường dẫn cũ thì tự sửa khi mở cửa sổ). UV > Tools còn 2 nút: UV Checker (mở cửa sổ) và Texel Density (mở UV Max Power ở tab Texel). Bỏ sub tab Transform.
- Bản sửa `texCalculateTexelDensity` cho Maya 2018 chuyển sang `UVMaxPower/Texel/Texel_Maya2018Fix.mel`, cả 2 tool cùng nạp.

### 2026-12-10

#### UV Max Power: ô Corner angle cho Straighten Locked (mặc định 60°)
- Góc tách đường (đường gãy hơn góc này trong 3D thì tách thành 2 đường, 1 U 1 V) trước cố định 45°, giờ chỉnh được trong khung Keep Straight, mặc định 60°, nhớ qua optionVar `UVMP_KeepCorner`.

#### UV Max Power: Keep Straight theo selection, Add không gom nhầm shell, Layout Result không trả UV cũ
- Straighten Locked: chọn cạnh thì thẳng luôn (không cần Add); chọn cả UV shell (kiểu UV Shell của Maya, lưu thành face của shell; hoặc đủ mọi face / UV của shell) thì dùng cạnh đã Add của shell đó; vertex / vài face / vài UV / cả mesh / không chọn gì thì không làm gì. Dòng trong list chỉ sáng khi UV shell của nó được chọn trọn.
- Add: shell A còn đang chọn (hoặc dòng A còn sáng) khi chọn viền của B thì cạnh seam chung bị gom vào A. Giờ vẫn đếm trên mọi cạnh đang chọn như cũ (cạnh của A, có dính seam với B, dù rời nhiều đoạn: vào A), nhưng UV chọn kèm chỉ quyết khi hoà, dòng sáng không tính.
- Bấm ảnh Layout Result sau khi đã sửa UV (Straighten, Unfold, kéo tay) trả shell về hình lúc Layout. Giờ báo và bỏ các kết quả cũ.

#### UV Max Power: nút info cho Straighten Locked
- Nút info vuông bên phải Straighten Locked mở cửa sổ "What Straighten Locked does": cách dùng (Add, chọn dòng) và 5 bước. Nút info và cửa sổ giờ dùng chung với Auto Unwrap (`UVMP_InfoButton`, `UVMP_InfoWindow` trong `UVMaxPower_Panel.mel`).

#### UV Max Power: Straighten Locked relax và giữ thẳng cùng lúc
- Bản trước đặt đường thẳng trước rồi ghim, shell bị ép quanh đường: shell chữ Y bị bẹp nhánh, 57 face lật. Giờ 1 lần giải ARAP (`KeepStraight_Solver.py`, Python thuần, chạy cả 2018): mỗi đường U / V là 1 ẩn số chung nên vẫn thẳng nhưng được dời, điểm trượt; nhánh xoay đứng giữ bề rộng, 0 face lật, méo ít hơn UV gốc. Shell giữ diện tích và chỗ cũ.

#### UV Max Power: Lock Edges thành Keep Straight (mỗi dòng 1 UV shell, cạnh viền chỉ 1 bên)
- Chọn cạnh viền trước đây dính cả shell bên kia (1 cạnh 3D có 2 bên UV). Giờ mỗi dòng là 1 UV shell, lưu cạnh + face của shell nên chỉ giữ bên đó; bên của cạnh viền lấy từ UV / face chọn kèm, dòng đang chọn, hoặc shell mà nhiều cạnh chạm nhất. Bỏ New lock / Rename / Unlock: chỉ Add / Remove / bấm dòng / Straighten Locked.
- Straighten Locked tách đường ở góc gắt (L) và chỗ giao (T, +), đường gặp nhau vuông thì 1 U 1 V, vòng vuông thành hình chữ nhật; điểm trượt trên đường khi unfold; chỉ unfold shell có đường.

#### UV Max Power: chuyển vào MAX_Collections/UVMaxPower, chia file theo tab, đổi hết tên
- 3 thư mục ứng 3 tab (Unwrap, GroupPin, Layout), mỗi tính năng một file `Header_Tínhnăng` (vd `AutoUnwrap_Mirror.py`, `StackPack_Unstack.py`); Python thành package `UVMaxPower`. Code không đổi, chỉ dời chỗ.
- Tên bên trong đổi theo UV Max Power: proc / optionVar `UVMP_*`, panel `UVMaxPowerWS`, set gốc `UVMaxPower_Groups` / `_Pins` / `_Locks`, plugin `uvMaxPowerSetUVs`. Bỏ code chuyển đổi bản cũ (tool chưa public): scene cũ không còn đọc được group / pin.

#### UV Max Power: Straighten chỉ một vùng face
- Cả 3 nút Straighten (grid rectangle, grid any shape, border): chọn face thì chỉ vùng face đó được duỗi / thành hình chữ nhật, phần còn lại của shell unfold bám theo. Nhiều vùng tách rời trong 1 shell: mỗi vùng một lưới / một hình chữ nhật riêng, các vùng xoay chung quanh tâm shell nên dải nối giữa không bị xô. Chọn UV / cạnh / object vẫn làm cả shell như cũ; Auto Unwrap bước 5 không đổi.

#### UV Max Power: Straighten grid shells chịu tam giác lẻ / n-gon
- Trước đây 1 tam giác lẻ (edge loop dừng giữa chừng, góc vát) hay 1 n-gon là bỏ cả shell. Giờ phần lưới vẫn duỗi thẳng, chỗ tam giác / n-gon được unfold quanh lưới đã ghim. Lưới phải chiếm ≥ 60% diện tích shell.
- Dùng chung 1 code cho bước 5 Auto Unwrap, nút rectangle và nút any shape. Rectangle: ô bị chia tam giác bên trong vẫn tính đủ hình chữ nhật, lỗ thủng thật thì không.

#### UV Max Power: khung Lock Edges (cuối tab Unwrap)
- Danh sách cạnh lock như Group / Pin: New lock, Add, Remove, Rename, Unlock; bấm dòng chọn lại cạnh; mỗi cạnh chỉ ở 1 lock.
- Straighten Locked: lock đang chọn trong list (không thì cạnh đang chọn, không nữa thì mọi lock của mesh đang chọn) thành đường thẳng theo U / V, rải theo độ dài 3D, rồi unfold phần còn lại; đường gặp nhau vẫn nối liền, vòng kín để nguyên.
- Đang chọn cạnh thì panel không còn tự đổi thành cả shell của group / pin nữa.

#### UV Max Power: Straighten border (rectangle outline)
- Nút mới ở khung Straighten, chạy với shell bất kỳ (không cần lưới ô vuông): viền ngoài thành hình chữ nhật, cạnh dài theo 3D, cùng diện tích và chỗ cũ, cạnh nằm theo U / V; bên trong unfold với viền ghim. Góc: chọn 4 UV trên viền, không thì lấy 4 chỗ gấp nhọn nhất. Lỗ bên trong để tự do.

#### UV Max Power: Planar from Camera, Unfold Inside
- Planar from Camera: face đang chọn chiếu phẳng theo hướng view (không phối cảnh) thành shell riêng, cùng diện tích UV và cùng chỗ như cũ; check box "Planar: snap to axis" (mặc định bật) dùng front / side / top gần nhất. Nhìn từ phía sau thì tự lật để UV không ngược.
- Unfold Inside: unfold phần trong shell, viền đứng yên (ghim viền tạm, Unfold3D, trả pin như cũ; pin của mày vẫn giữ).

#### UV Max Power: 2 nửa mirror lệch 180° sau Auto Unwrap
- Bước 11 (xoay lại các shell đang chồng) xoay từng shell theo hướng lên của nó; nửa mirror có hướng lên ngược nên bị xoay thêm 180°, rời khỏi chồng (kể cả hộp thường). Giờ cả chồng xoay một góc, theo shell nằm phía +X+Y+Z.

#### UV Max Power: 5 nút mới ở tab Unwrap
- Khung Unwrap: Cut / Sew Toggle (có cạnh đã cắt thì soften + Move and Sew, không thì Cut), Soften Inner Edges (mềm mọi cạnh trong shell, đường cắt UV giữ nguyên).
- Khung Stack / Pack, chạy trên cả mesh: Unstack (bước 12), Stack Similar (bước 10-11), Pack Meshes (bước 13-14). Khung 2 nút Straighten đổi tên thành Straighten.

### 2026-12-09

#### Kéo thả để cài: `Drag this into Maya to Install.mel`
- Nằm cạnh thư mục `MayaTools` (thay `MAX_Collections/Drag this to Maya to Install.mel`). Kéo vào Maya: chép `MayaTools` cạnh file, không có thì `U:/minhtran/MayaTools`, rồi `U:/minhtran/MAX_Collections/MayaTools`; thêm nút vào shelf đang mở.
- Chép đủ ra thư mục tạm rồi mới thay bản cũ; giữ `ShortcutMaster/Data` của máy. `Pack Maya Tools zip.bat` đóng gói kèm file này.

#### UV Checker trong tab UV
- `MAX_Collections/UVChecker/UVChecker.mel` (MEL), thay bản HS Tool: 18 ảnh, bấm ảnh là gán cho mesh / face đang chọn, Repeat, Remove Checker.
- Remove trả lại material cũ (cả gán theo face, cả khi đã sửa lưới): mỗi shading group cũ có một shading group checker riêng, nối bằng attribute `maxCheckerFrom`. Bản HS đưa hết về lambert1.

#### Dọn tab, credit UV Max Power
- Tab UV đứng trước Bake. UV Max Power chỉ còn ở tab UV; Flatten Model by UV chuyển từ Model > Tools sang UV > Tools.
- UV Max Power có dòng More products ở cuối panel.

#### Icon repeat mất khi mở lại cửa sổ
- `MAX_Collections_Widgets.py` nhớ icon theo tên nút, mở lại Loop Rebuild / View Flatten thì nút mới trùng tên, lấy nhầm icon đã xoá ("_Corner already deleted"). Giờ kiểm icon còn sống và đúng nút mới dùng lại.

#### View Flatten: tool mới, ép điểm theo camera
- Model > Tools, sau Loop Rebuild (`MAX_Collections/ViewFlatten/`). Squash Horizontal / Perpendicular / Vertical ép vào đường nối 2 đầu (đi ngang / vuông góc với đường / đi dọc), Point ép thành 1 điểm. Icon PNG nằm cạnh code. Hình nút theo hướng ép: Horizontal dẹt ngang, Vertical cao dọc, Perpendicular ô lớn. Độ sâu so với camera giữ nguyên, không merge.
- Slide along Off / Edge / Surface: bám cạnh hoặc bề mặt, độ cao có thể đổi. Snap to axis (mặc định bật) dùng hướng front / side / top gần nhất.
- Multi Point: mỗi cụm điểm gần nhau trên màn hình ép về 1 điểm riêng, tự tìm cụm theo chỗ khoảng cách nhảy vọt, hoặc theo Group distance. Điểm lẻ đứng yên.

### 2026-12-08

#### Combine: không xoá locator / curve trong group
- `Combine.mel` chỉ lấy mesh (trước đây lấy mọi shape, nên locator, curve trong group hay chọn kèm bị xoá theo). Vật nằm làm con của chính mesh được combine thì vẫn mất.

#### Tool MEL chạy được khi không có MAX Collections
- Mirror Helper, Pivot & Transform, Swap Tool, Rename, Assign Textures, Screenshot Set Up Tool, UV MaxPower: thiếu file theme / widgets thì dùng màu dự phòng ghi sẵn (cùng giá trị), chỉ mất icon repeat ở góc. Trước đây 6 tool đầu không mở được.
- Mirror Helper thiếu `Combine.mel` thì dùng `MHcombine` (giữ tên, group, vị trí, pivot, layer). Assign Textures không cần `ScenePath` nữa. UV MaxPower tự chia cột hàng nút nhóm.

#### Mirror Helper: merge seam theo cặp điểm, xoá nửa mesh theo camera, kiểm tra seam
- Merge X / Y / Z và Selection + Combine (checkbox Merge seam): mỗi điểm hở trên mặt phẳng mirror chỉ gộp với đúng bản mirror của nó, không gộp theo khoảng cách. Bỏ Merge Tolerance, thêm Check range (chỉ để dò điểm lệch). Seam luôn soft. Merge ở Local không freeze scale nữa.
- Khung HALF mới, nằm trên SELECTION: Check seam, Delete Left / Delete Right theo view đang dùng.
- Trước khi xoá / merge: kiểm điểm lệch hoặc thiếu trên mặt phẳng, có lỗi thì mở cửa sổ Seam check (Select, Fix & continue, Recheck). Code ở `ToolsAroundTheWorld/MirrorSeam/`.

### 2026-12-07

#### Loop Rebuild: đổi loại shape, repeat last, nút 0, link web
- Các loop cùng loại đổi được: kín Circle ↔ Corners, hở Circle ↔ Freeform (loop hở uốn thành cung, 2 đầu đứng yên). Lẫn loại thì tự nhận diện như cũ.
- Nút Relative và 2 nút OK lặp bằng G. Relative thêm nút 0 và ghi chú "0 = same edge count, only re-spaces the edges".
- Focus mặc định 75%, slider nhảy 5%. Cuối cửa sổ có link More products.

#### Loop Rebuild: Smart Spacing, Relative 0
- Corners / Freeform: checkbox Even Spacing thành 3 nút Off / Even / Smart. Smart dồn đỉnh vào khúc cong gắt, Focus 0–90% chỉnh dồn nhiều hay ít. Mặc định: Freeform Smart, Corners Even, Circle Even.
- `± Edges` = 0: mỗi loop giữ số cạnh, không cắt, chỉ rải lại đỉnh theo Even / Smart (trước đây chỉ báo warning).
- Cửa sổ: bỏ header Loop Rebuild ở trên, thêm header Settings trên phần Shape settings (thay vạch chia).

#### Auto Unwrap: không dừng giữa chừng trên mesh phức tạp, nhanh hơn
- Unfold3D lỗi trên một mesh (mayapy 2018: "Unfold3D process error" từ khoảng 700 face) thì mesh đó dùng Legacy Unfold + warning, không dừng cả chuỗi nữa.
- Có cửa sổ progress (Esc huỷ giữa các step), in thời gian từng step. Mesh dày nhanh hơn khoảng 4 lần (stack similar, đọc face, ghi UV theo dải); UV ra như cũ.

#### Mirror Helper, Pivot & Transform: nút X / Y / Z dùng màu token
- `cRed` / `cGreen` / `cBlue` thay cho `cRedBg` / `cGreenBg` / `cBlueBg`.

### 2026-12-06

#### Loop Rebuild: đường cắt soft edge, nút OK, cộng / trừ theo từng loop
- Mọi đường cắt mới (tam giác chuyển tiếp, quạt, cắt giữa loop song song) là soft edge; cạnh cũ và cạnh của loop giữ nguyên hard / soft.
- Ô Edges có nút OK. Phần mới Relative (`−3 −2 −1 +1 +2 +3` + ô `± Edges`): mỗi loop đổi từ số cạnh của chính nó (15 / 8 / 9, −1 → 14 / 7 / 8), có vạch chia trên và dưới.

#### Average (HS_ModelTools): lỗi progress bar trên 2019, bản copy ẩn bị bỏ lại
- 2019 báo `Maximum value must be greater than minimum value` ở progress bar chính (tool khác để minValue > 0). Giờ đặt minValue 0 trước, lỗi progress bar không chặn Average nữa.
- Bản copy ẩn của Keep Shape được tạo trước khối `try`, nên lúc lỗi không bị xoá và nằm lại trong scene. Giờ progress bar nằm trong `try`, lỗi gì bản copy cũng bị xoá.

### 2026-12-04

#### Sửa Loop Rebuild và Shortcut Master trên máy 2019
- Loop Rebuild: Working Unit khác cm (VD m) thì đỉnh mới / rải đều văng xa gấp 100 lần, vì vị trí OpenMaya luôn là cm mà `xform` hiểu theo unit đang đặt. Giờ đổi đơn vị trước khi ghi.
- Shortcut Master: Python 2 (2018–2020) không gán được phím nào (`cmds.hotkey(**kw)` với tên cờ unicode → `Invalid flag ''`), dòng trên báo 0. Tên cờ giờ là `str`; phím gán lỗi thì dòng trên hiện chữ đỏ kèm lý do.

#### Shortcut Master: giao diện tiếng Anh, nút ON / OFF, bảng không giãn ngang, tên gọn
- Chữ cửa sổ sang tiếng Anh; nút ON / OFF tắt phím tạm thời mà cửa sổ vẫn mở; số phím + tên tab đậm cam; ghi chú 2 dòng. Cột Key hẹp, chỉ cột Command co giãn, không còn thanh cuộn ngang, ghi thao tác dài không làm cửa sổ rộng ra.
- Nút không có tên riêng tự rút tên gọn (`Combine.mel` → "Combine"). Sửa lỗi bấm phím báo `Invalid use of Maya object "r"`: hotkey chạy nameCommand như MEL, nên lệnh phím giờ là `python("...")`.

#### Tool mới Shortcut Master (nút "Hotkey Memory", Model > Tools)
- Lưu thao tác Maya vào phím tắt tuỳ ý: nhiều tab, mỗi tab bảng Phím / Tên / Lệnh (mặc định 1–5); "Cài phím tắt" ghi thao tác cuối (live) rồi Set / Huỷ; đổi phím kèm Ctrl / Shift / Alt. Phím chỉ chạy khi cửa sổ mở và chỉ của tab đang mở (bộ hotkey tạm `MAX_ShortcutMaster`, đóng cửa sổ / thoát Maya / sau crash đều trả lại bộ cũ).
- 27 file `max_sm_*` trong `MAX_Collections/ShortcutMaster/`, dữ liệu ở `Data/shortcuts.json` cạnh tool; `Install.bat` loại folder `Data` khỏi mirror nên cài lại không mất.

### 2026-12-03

#### Loop Count đổi tên Loop Rebuild, tách 6 file vào `MAX_Collections/LoopRebuild/`
- Tên mới theo Rebuild Curve của Maya (số cạnh, Keep Shape, Even Spacing cho edge loop): nút, cửa sổ, undo chunk `MAX Loop Rebuild`, `open_loop_rebuild()`, `rebuild_loops()` (tên `apply_count` cũ vẫn gọi được). Control và optionVar đổi prefix `MAXLC_` → `MAXLR_`: cài đặt cũ (Keep, Even, góc) về mặc định một lần.
- `max_loop_count.py` (1 file 1700 dòng) tách thành `max_loop_rebuild.py` (cửa sổ) + `_apply` / `_mesh` / `_shape` / `_loops` / `_base`; file chính tự reload các phần, paste riêng vẫn chạy.

#### Loop Count: chia shape theo kín / hở, cung tròn hở, Freeform đủ cài đặt
- Circle = loop kín tròn hoặc loop hở nằm trên cung tròn (≥ 45°, 2 đầu giữ, Even rải đều trên cung); Corners = mọi loop kín còn lại (kể cả elip, hình trứng); Freeform = mọi loop hở còn lại. Corner angle không quyết định loại nữa, chỉ quyết định góc nào giữ nhọn.
- Bảng Freeform có đủ như Corners: Corner angle riêng (`MAXLR_cornerDegFreeform`), Keep Shape, Even Spacing (`MAXLR_evenFreeform`); góc 179 = cong trơn cả góc, 65 = giữ góc vuông.

#### Loop Count: gọn lại, bỏ xem trước, nút shape = cài đặt riêng
- Bỏ xem trước và các nút Apply, Offset, Commit, Revert: bấm số (hoặc gõ Edges + Enter) là sửa luôn, 1 undo; chỉ giữ Shift (làm lại lần vừa rồi lệch 1 đỉnh).
- 3 nút Circle / Corners / Freeform không đổi loại nữa: sáng theo shape có trong selection (không có thì tối, không bấm được), bấm để xem cài đặt riêng của shape đó (Circle: Even Spacing; Corners: Corner angle, Keep Shape, Even Spacing; Freeform: Keep Shape); mỗi loop dùng cài đặt của shape của nó. Shape ghi cuối dòng info: `1 loop x 20 edges (Circle)`.
- Reduce | Increase cách nhau 20px, giữa có vạch dọc; nút gợi ý 12 / 16 / 24 / 32 chữ cam thay vì nền cam. 6 nút số và 3 nút shape rộng bằng nhau (trước đó cột cạnh vạch giữa hẹp hơn).

#### Loop Count: xem trước rồi chốt (đã bỏ phần xem trước, xem mục trên), cửa sổ dựng sẵn 2 cột, góc 65°
- Bấm số / Apply / Shift / đổi Shape, Even, góc khi lệnh cuối vẫn là của tool thì undo bản xem trước rồi làm lại từ loop gốc (20 → 6 → 24 = 20 → 24, không mất hình tròn). Chốt khi bấm Commit, làm lệnh khác hoặc đổi selection; Revert về loop gốc; sau khi chốt 1 Ctrl+Z vẫn về gốc.
- Cửa sổ dựng sẵn 6 nút mỗi cột Reduce | Increase (lưới 3 cột, chia theo phần trăm, giãn theo bề ngang) nên không còn mất Even Spacing / Apply ở dưới; dòng info chữ 13px, số cạnh đậm màu cam, mỗi cỡ loop một dòng, cửa sổ cao theo số dòng. Nút 12 / 16 / 24 / 32 màu cam.
- Chọn nhiều loop khác số cạnh vẫn đề xuất số (tính theo số cạnh nhiều loop có nhất). Góc Corner mặc định 65° (lục giác 60° vẫn là Circle), ai đang lưu 60 tự đổi 65 một lần.

### 2026-12-02

#### Loop Count: nhận diện shape, Even Spacing, mirror, số 2^x / 3·2^x / 9·2^x
- 3 nút Circle / Corners / Freeform: tự nhận diện (góc > 60°, chỉnh được), bấm để đổi. Even Spacing: Circle rải đều quanh tròn, Corners rải đều từng đoạn giữa các góc, Freeform không rải. Ép Circle cho loop không tròn thì uốn tròn (kiểu Ari Circle Vertex). Apply giữ số cạnh = chỉ rải đều.
- Đỉnh cố định: đỉnh đang chọn, không thì đỉnh trên đường mirror qua tâm của loop (mặt YZ → XY/XZ theo trục up → mặt còn lại); bỏ / thêm đỉnh đối xứng nên giữ được 2 đỉnh đối diện, trải UV mirror được.
- Nút số chỉ còn 2^x, 3·2^x, 9·2^x (N/4 → 4N); quá nửa / gấp đôi tự chạy 2 lần trong 1 undo. Sửa ngũ giác khi Giảm / Tăng lần 2 trên lưới đã có tam giác chuyển tiếp, và loop chọn lại sai khi `polyDelEdge -cv` xoá thêm đỉnh.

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
