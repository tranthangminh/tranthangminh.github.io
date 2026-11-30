> **Bản sao** của `D:/Installer/Rules for AI/_RULE-maya-mel.md`. Sửa ở bản gốc rồi copy lại đây, để hai bản không lệch nhau.

# MAYA MEL TOOL RULES & PROTOCOL

> **Mục đích:** Quy chuẩn bắt buộc khi viết, sửa hoặc review tool MEL (kèm Python gọi từ MEL) cho Maya, bản gốc nhắm tới Maya 2019 trở lên. Ưu tiên số 1 là tool chạy lâu trong một phiên Maya mà không tích tụ lỗi, không làm bẩn scene, không treo Maya.
> Áp dụng cho `products/Plugins/Maya Tools/` và mọi tool Maya khác. Script mua hoặc tải về (Ari, Polyraven, Im3dJoe...) chỉ đọc để tham khảo, không bắt sửa theo file này.

---

# 1. BIẾN GLOBAL & STATE

## 1.1 Khởi tạo global chỉ chạy một lần
- Theo tài liệu Autodesk, phần khởi tạo của biến global (`global string $x = "";`) chỉ chạy **một lần**, trước khi script chạy, và giá trị khởi tạo phải là hằng số lúc biên dịch. Còn biến local thì lần nào chạy cũng khởi tạo lại.
- **Cấm** dùng `global ... = <giá trị>` bên trong proc với ý định reset mỗi lần gọi. Muốn reset thì khai báo một dòng rồi gán ở dòng sau:
  ```mel
  global string $p4Path;
  $p4Path = "";
  ```
- Với global đọc từ file hoặc optionVar theo từng scene: reset về rỗng trước, load sau. Nếu không làm vậy, mở scene B sẽ vẫn mang path của scene A.

## 1.2 Đặt tên global có prefix riêng
- Global nằm chung một không gian tên cho cả phiên Maya, mọi script đều thấy. Tên chung chung như `$menuBar`, `$serverPath`, `$textureName`, `$FrameColor` rất dễ đụng script khác.
- Hai script khai báo cùng một tên mà khác kiểu (`string` với `string[]`) sẽ báo lỗi cho tới khi restart Maya.
- **Bắt buộc** đặt prefix theo tool: `$gMAX_...`, `$gGHOST_...`. Mỗi biến chỉ khai báo kiểu ở đúng một file, file khác chỉ khai báo lại y hệt kiểu đó.
- Cái gì truyền được qua tham số proc thì truyền, đừng dùng global.

## 1.3 Lưu cài đặt
- Cài đặt của user (màu, collapse, size, path) thì lưu bằng `optionVar`. Maya tự lo việc ghi và đọc, không cần tự sinh file.
- **Cấm** sinh file `.mel` chứa dữ liệu rồi `source` lại. Chỉ cần một ký tự `"` hoặc `\` trong giá trị là file đó lỗi cú pháp, và lần mở tool nào cũng lỗi cho tới khi xoá file bằng tay.
- Dữ liệu riêng của từng scene và từng máy (path P4, server...) thì lưu thành file text `key=value`, đọc như dữ liệu và không bao giờ chạy như code. MAX Collections dùng các helper `MAX_WriteDataFileCMD`, `MAX_ReadDataFileCMD`, `MAX_DataValue`.
  - Không lưu vào `fileInfo`: scene dùng chung qua P4, nên path riêng của máy này sẽ đi theo sang máy khác.
  - Không lưu vào optionVar theo từng scene: `userPrefs.mel` sẽ phình ra theo số scene.
- **Cấm** `refresh -cv -fe ... -fn` để "tạo file". Lệnh đó chụp viewport ra ảnh, vừa chậm vừa vô nghĩa. Tạo file thì chỉ cần `fopen ... "w"`.

---

# 2. XỬ LÝ LỖI & DỌN DẸP

## 2.1 Lỗi runtime dừng toàn bộ chuỗi lệnh
- Lỗi runtime trong MEL làm dừng script/proc đang chạy và cả các proc gọi nó.
- Một proc load nhiều phần (ví dụ `MAXCollectionsLoadCMD`) mà lỗi ở dòng 5 thì dòng 6 trở đi không chạy. Kết quả là UI nạp dở dang.
- Mỗi bước có thể fail vì môi trường (panel không tồn tại, mạng, plugin chưa load, file thiếu) phải được bọc bằng `catch()` hoặc kiểm tra `-exists` trước. Bước này lỗi thì bước sau vẫn phải chạy.
- `catch(expr)` trả về 1 khi có lỗi runtime và không bắt warning. Dùng `catchQuiet` khi muốn im lặng, `getLastError` (MEL) khi cần lấy nội dung lỗi.

## 2.2 Đổi state tạm thì phải trả lại kể cả khi lỗi
- Các thứ hay bị đổi tạm: HUD, `colorManagementPrefs`, `defaultRenderGlobals.*`, renderer, selection, current tool, `undoInfo -state`.
- MEL không có `finally`. Pattern bắt buộc:
  ```mel
  int $old = `getAttr defaultRenderGlobals.imageFormat`;
  setAttr defaultRenderGlobals.imageFormat 8;
  int $failed = catch(`playblast ...`);
  setAttr defaultRenderGlobals.imageFormat $old;   // always restore
  if ($failed) warning "Playblast failed, see Script Editor.";
  ```
- Không ép state về một giá trị cố định (ví dụ `headsUpDisplay -layoutVisibility 1`). Phải trả về đúng giá trị trước đó.
- Render settings và renderer bị đổi sẽ lưu luôn vào scene của user. Tool muốn render theo setting riêng thì phải trả lại sau khi render xong.

## 2.3 Undo chunk
- Một nút làm nhiều bước có thể gom thành một lần undo bằng `undoInfo -openChunk` / `undoInfo -closeChunk`.
- Autodesk cảnh báo dùng sai lệnh này có thể làm undo queue hỏng. Nếu có lỗi giữa open và close mà chunk không được đóng, Maya sẽ chập chờn tới khi restart.
- Chỉ mở chunk khi đảm bảo được chunk sẽ đóng: đặt công việc trong một proc riêng, gọi qua `catch()`, rồi `closeChunk` ở dòng ngay sau, luôn chạy.
  ```mel
  undoInfo -openChunk;
  int $failed = catch(MAX_DoWorkCMD());
  undoInfo -closeChunk;
  ```
- **Cấm** `undoInfo -state off` trong tool, trừ khi bật lại theo đúng pattern ở trên.

## 2.4 Kết quả trả về của file I/O
- `fopen` trả về 0 khi thất bại. Bắt buộc kiểm tra trước khi `fprint`, và lần `fopen` nào cũng phải có `fclose`.
- Trước khi ghi file: `sysFile -makeDir` thư mục. Khi đọc file: `filetest -f` trước.
- `sysFile -copy <file mới> <file nguồn>`: **đích đứng trước, nguồn đứng sau**. Viết ngược là ghi đè lên file nguồn.

---

# 3. UI (WINDOW, WORKSPACECONTROL, CALLBACK)

## 3.1 Tạo UI
- Trước khi tạo window/workspaceControl: `if (\`window -exists X\`) deleteUI X;`.
- Mọi control mà proc khác edit hoặc query phải có tên cố định, và kiểm tra `-exists` trước khi edit nếu control đó có thể chưa mở (ví dụ UV Toolkit, Tool Settings).
- `textScrollList -e -a` sẽ append thêm vào danh sách. Muốn nạp lại thì phải `-ra` (removeAll) trước.
- `tabLayout -scr 1` (có cuộn) phải kèm `-cr 1` thì trang con mới rộng bằng vùng cuộn và giãn theo cửa sổ; thêm `-mcw <px>` để giữ bề rộng tối thiểu. `-cr` và `-mcw` chỉ đặt được lúc tạo.
- **Hiện thanh cuộn ngang (mất responsive):** trang con không bao giờ hẹp hơn control đòi rộng nhất bên trong, nên chỉ một hàng quá rộng là cả tab cuộn ngang. `tabLayout` lồng trong tab (tab con) để thường như MAX Collections là được, không phải thủ phạm. Thủ phạm hay gặp: các lệnh `*Grp` không có `-l` thì **không có cột nhãn**, chỉ còn 2 cột (ô số, thanh trượt). Khi đó `-cw3` bị bỏ qua mà không báo lỗi, và hai cột về mặc định (ô 80 + thanh 160 px). Phải dùng `-cw2 <ô> <thanh> -adj 2`. Chữ dài có `-ww 1` thì đặt `-w` nhỏ (ví dụ 100) cho `columnLayout -adj` kéo giãn. Tìm hàng nào đòi rộng: đọc `minimumSizeHint().width()` của các widget Qt con trong trang (`MQtUtil.findLayout` + `wrapInstance`), so với bề ngang viewport của vùng cuộn.
- **Hàng nút chia đều theo bề ngang:** `formLayout` + `-attachPosition <nút> "left"/"right" <offset> <vị trí>`, vị trí tính trên thang mặc định 100 (phần trăm). **Đừng đổi `-numberOfDivisions` bằng `-e` sau khi tạo form**: lần thử ở MayaTools nó không ăn, nút chỉ rộng 1% và chồng lên nhau. Nút chỉ đặt `-h`. Nên gom thành một proc dùng chung (MayaTools: `MAX_EqualColumnsCMD`).
- Nhiều hàng chia đều cần khe giữa hàng thì để **chung một `formLayout`** (proc tự xuống hàng, `attachControl` +1px). Hai form riêng đặt liền nhau trong `columnLayout` sẽ dính sát.
- **Lưới tự thêm cột khi rộng ra:** MEL không có sự kiện resize cho layout thường. Cách đã chạy ở MayaTools: `formLayout` xếp bằng proc chia đều, cộng một bộ lọc sự kiện Qt (Python, `installEventFilter` lên widget của form, lấy bằng `MQtUtil.findLayout` + `wrapInstance`) gọi lại proc khi số cột (`bề ngang // ô tối thiểu`) đổi. Bộ lọc là con của widget nên tự mất khi xoá UI; xếp lại bằng `maya.utils.executeDeferred`, không làm ngay trong sự kiện resize. Python lỗi thì giữ số cột cố định (MayaTools: `maxFormLayout -responsive` trong `MAX_Collections_Widgets.mel` + `MAX_Collections_Widgets.py`).
- **Widget riêng:** đặt tên `max<LệnhMaya>` (`maxIconTextButton`...), gom trong một file proc riêng. Control **luôn tạo bằng lệnh gốc** rồi proc max nhận tên control + chuỗi tuỳ chọn `-cờ giá trị` để thêm tính năng, nên giữ đủ 100% cờ của Maya. **Không** bọc lệnh gốc bằng `eval` một chuỗi cờ (lệnh `-c "..."` phải escape chồng 2 lớp, dễ hỏng). Phần MEL không làm được (viền, góc màu, bắt resize) vẽ bằng widget Qt con trong suốt với chuột (`WA_TransparentForMouseEvents`), không dùng stylesheet để khỏi đè `-bgc`.
- **Không dùng** `gridLayout -columnsResizable 1`: sau khi tự đổi số cột nó không vẽ hàng cuối, nhìn như ô trống. **Không dùng `flowLayout -wrap`** trong vùng có thanh cuộn: nó đòi đủ bề ngang cho cả hàng nên cha nới rộng ra thay vì xuống hàng.
- **Kiểm loại control:** dùng `<lệnh> -exists $tên` (chỉ trả true/false). **Không** dùng `objectTypeUI` trên danh sách `lsUI -long`: nó báo lỗi "not found" với một số đường dẫn layout.
- Proc chỉ để trang trí (màu, góc, viền) gọi trong lúc dựng UI phải bọc `catch`, không bao giờ được làm dừng phần nạp trạng thái phía sau.
- **Không tô màu thanh tab** (`tabLayout`) bằng Qt: `setTabTextColor` bị style sheet của Maya giành lại khi Maya có focus, widget vẽ đè lên thanh tab cũng không hiện. Muốn tab có màu thì đặt `canvas -h 3 -rgbValue ...` đầu nội dung của tab. `tabLayout -bgc` cũng không dùng được: nó tô cả phần nội dung bên dưới tab, không chỉ dải sau tab (đã thử trên Maya 2027).
- `formLayout` chỉ dùng cho vài chục control. Mỗi lệnh `formLayout -e -attach...` làm Maya xếp lại cả form, nên vài trăm nút (lưới icon) chạy rất lâu, UI đứng. Lưới lớn dùng `gridLayout` số cột cố định, đổi cột thì dựng lại qua `scrollLayout -resizeCommand`.
- Không lồng lệnh backtick vào trong lời gọi hàm nằm trong cú pháp lệnh, ví dụ `tokenize (tolower(`textField -q -tx X`)) " " $a;` báo "Invalid call to tolower" trong Maya (mayapy không bắt được vì test thay giá trị). Query vào biến trước, mỗi bước một dòng.
- **Ghi UV hàng loạt, undo được:** `polyEditUV` mỗi lần gọi trên mesh có history đẻ thêm node, gọi hàng trăm lần thì mesh nặng dần. Mesh có history: một `polyEditUV -u 0 -v 0` tạo (hoặc dùng lại) `polyTweakUV` ngay trên shape, rồi `setAttr node.uvTweak[i]` (cộng dồn vào giá trị cũ). Mesh không history: `MFnMesh.setUVs` qua một lệnh plugin (MPxCommand) có undo. `setUVs` thẳng vào shape có history mất khi mở lại file; `setAttr shape.uvpt[...]` không ghi được UV.
- Gom nhiều shell thành một shell giả (nối cầu) cho `u3dLayout`: shell tự cắt chính nó (các shell đè chéo nhau) làm packer tính sai chỗ trống, kết quả đè nhau. Luôn kiểm đè nhau sau khi xếp, và đổi khối lỗi sang bao lồi rồi xếp lại. Kiểm đè nhau phải so theo khối **trước** khi xếp, không gom lại sau khi xếp (gom lại thì các khối đè nhau tự nhập chung, che mất lỗi).
- `u3dLayout`: `-res` là độ phân giải lưới tính (mặc định 256; 4096 chậm hàng trăm lần), `-box minU maxU minV maxV`, không truyền `-ls` nếu muốn scale đều cho vừa khung (`-ls 1` = không scale). Xem cách Maya gọi trong `scripts/others/performPolyLayoutUV.mel`.- **Python nặng trong Maya:** tránh vòng lặp Python trên từng ô / từng ứng viên (hàng trăm nghìn lượt là vài chục giây). Gom thành phép numpy trên cả mảng (integral image, prefix sum theo hàng, lọc chỉ số hàng loạt). Maya 2022+ có numpy; bản cũ hơn phải có đường dự phòng.
- **Thanh tiến trình:** `progressWindow -isInterruptable 1`, cập nhật theo việc thật đã xong (lượt, số phần tử), kiểm `-isCancelled` trong vòng lặp và giữ kết quả tốt nhất khi người dùng bấm Esc; luôn `-endProgress` trong `finally`. Không dùng tiến trình ảo theo thời gian.- **Vẽ thêm lên UV Editor:** không có lệnh vẽ tuỳ ý, nhưng `textureWindow <panel> -e -loadImage <file>` nạp được một ảnh bất kỳ (không cần material); `-imageNames` chỉ liệt kê texture nằm trong material của object. Muốn tô màu / đánh dấu shell thì vẽ ảnh PNG trong suốt (Qt `QImage` + `QPainter`, v lật thành `1 - v`) rồi nạp; đổi tên file mỗi lần vì UV Editor cache theo đường dẫn; nhớ `-imageNumber` cũ để trả lại. Maya 2027 đã crash trong `OpenColorIOMaya_2_5.dll` khi quản lý màu ảnh 2048 px nạp kiểu này: tắt `-cmEnabled` cho ảnh tạm (trả lại sau), dùng ảnh nhỏ. Crash Maya thì đọc file `%TEMP%\MayaCrashLog*.dmp` (exception stream + module list) để biết module gây lỗi. Ảnh nạp kiểu này chỉ là nền, không đi theo shell. Vẽ chữ / màu bám theo shell trong UV Editor (như UVPackmaster) cần `MPxTexContext::drawFeedback` của C++; Python API 1.0 có `MPxTexContext` nhưng không có `drawFeedback`, API 2.0 không có lớp này.
- `separator -style`: `none`, `single`, `double`, `singleDash`, `doubleDash`, `in`, `out`, `shelf`. Vạch không đổi màu được; cần vạch màu thì dùng `canvas -h 2 -rgbValue r g b`.
- `gridLayout` không có khoảng cách giữa ô. Cần khe thì dùng `columnLayout -rowSpacing` bao các `rowLayout` (`-columnWidthN`, `-columnAttach i "left"|"both" <offset>`). **Không** dùng `rowColumnLayout -nc` kèm cờ hàng `-rh`/`-rat`/`-rs`: đã làm UI dừng hẳn.

## 3.2 workspaceControl
- Script trong `-uiScript` sẽ được Maya chạy lại khi khởi động để restore workspace đã lưu. Mọi proc nó gọi phải có sẵn lúc Maya khởi động.
- Proc nằm trong file khác tên thì Maya không tự source được, nên `-uiScript` phải tự `source` đúng file chứa proc.
- File được `-uiScript` source **không được có code top-level** gây side effect lúc Maya restore (check update, `deleteUI`, mở dialog). Ngoại lệ duy nhất: dòng tự mở tool của §5.3, có chốt bỏ qua lúc restore.

## 3.3 scriptJob
- Mọi `scriptJob` gắn với UI phải có `-parent <tên UI>`. Khi UI bị xoá, job bị kill theo.
- Job không gắn UI thì phải lưu số job vào global và `scriptJob -kill $id -force` trước khi tạo job mới. Nếu không, mỗi lần mở tool lại thêm một job và Maya chậm dần.
- Window có `modelPanel` bên trong: xoá window không xoá model panel. Phải tự `deleteUI -panel` panel đó (Autodesk có ghi chú trường hợp này).

## 3.4 Màu (token)
- **Không viết số màu `-bgc` thẳng vào code.** Mọi màu giao diện lấy từ biến token `$gMAX_<token>[]`, gán trong một proc init duy nhất. MayaTools dùng `MAX_Collections/MAX_Collections_Theme.mel` → `MAX_ThemeInitCMD()`.
- Tên token theo `theme.css`: `bgPrimary`, `bgSecondary`, `bgTertiary`, `cRed`, `cGreen`... Màu nền có độ trong suốt (`--c-*-bg`) phải tính sẵn thành màu đặc trộn trên nền panel Maya, vì MEL không có alpha.
- Proc nào có thể được mở riêng (cửa sổ tool) thì source file theme và gọi proc init trước. Proc nào dùng token thì khai báo `global float $gMAX_<token>[];` trong chính proc đó.
- Được viết số thẳng chỉ khi màu đó là **dữ liệu**: ô chọn màu nền viewport, bảng color ID, màu mà lệnh sẽ gán vào scene. Màu nằm trong chuỗi callback (`-c "..."`) thì chưa dùng biến được.
- Bảng token và các ngoại lệ của từng bộ tool ghi trong tài liệu của bộ đó (MayaTools: `_Docs/THEME.md`).

---

# 4. MẠNG, FILE & SCENE

## 4.1 Ổ mạng (U:, server)
- `filetest` hay `source` lên ổ mạng bị mất kết nối có thể treo Maya vài chục giây.
- **Cấm** truy cập mạng ở đường mở tool mỗi lần. Check update chỉ chạy khi user bấm, hoặc tối đa một lần mỗi phiên (đánh dấu bằng global).
- `source` file trên server nghĩa là chạy code từ xa. Chỉ source file của chính mình trên share mình kiểm soát. Với số version thì đọc dữ liệu (`fopen`/`fread`), không `source`.

## 4.2 Scene chưa lưu
- `file -q -sn` trả về `""` khi scene chưa lưu. Lúc đó `ScenePath()` trả về `"/"`, tức là gốc ổ đĩa.
- Mọi lệnh ghi file cạnh scene (export, backup, screenshot) phải chặn khi scene chưa lưu, dùng chung một proc kiểm tra kiểu `BAKE_ReadyToExport`.

## 4.3 Thư mục tự sinh không được phình mãi
- Các thư mục backup/screenshot đánh số (`_mayaBakeup`, `_screenshot`) phải có giới hạn và báo rõ khi chạm giới hạn. **Cấm** âm thầm không làm gì.
- Không dò số bằng vòng `filetest` từ 1 tới N. Thư mục càng đầy, mỗi lần bấm càng chậm. Thay vào đó, dùng `getFileList` một lần rồi lấy số lớn nhất +1.
- Nên có tuỳ chọn giữ N bản mới nhất.
- File thông tin theo từng scene (`FileInformation/*`) cũng phải có cách dọn.

## 4.4 Thao tác scene
- Đừng giả định node mặc định luôn tồn tại (`modelPanel4`, `top`/`front`/`side`, `lambert1`, `persp`). Kiểm tra `objExists` hoặc `-exists`, hoặc lấy động (`getPanel -withFocus` kèm `getPanel -typeOf`).
- `getPanel -withFocus` có thể trả về Outliner hay panel khác. Phải kiểm tra `getPanel -typeOf $p` == `"modelPanel"` trước khi `modelPanel -q`.
- `select` ở giữa tool thì cuối tool phải trả lại selection cũ, trừ khi chọn kết quả là việc chủ ý.
- `ls -type mesh` có cả intermediate object. Cần shape thật thì thêm `-noIntermediate`.
- `setAttr` trên node referenced hoặc attr bị lock sẽ lỗi. Trong vòng lặp nhiều node thì bọc `catch` từng node, đừng để một node lỗi dừng cả vòng.

---

# 5. SOURCE & PYTHON

## 5.1 Source
- `source` một file là chạy lại toàn bộ code top-level của file đó và định nghĩa lại proc. File thư viện proc **không có code top-level**, trừ các dòng tự nạp / tự mở tool của §5.3.
- File "lệnh nút bấm" (source là chạy) phải tách khỏi file thư viện.
- Đường dẫn source build từ `internalVar -uad` thì phải luôn qua một proc helper. Không chép chuỗi `eval("source \"" + ...)` khắp nơi. Ngoại lệ: dòng tự nạp ở cuối file thành phần (§5.3), vì lúc đó thư viện và helper có thể chưa nạp.
- MEL định nghĩa mọi `global proc` của file **trước** khi chạy code top-level của file đó (đã thử Maya 2027: `exists` ở dòng đầu đã thấy proc khai báo ở cuối file).

## 5.3 Mọi file chạy độc lập được (dán vào Script Editor là mở tool)
- **Bắt buộc cho mọi tool:** dán nguyên **bất kỳ file nào** của tool (`.mel` vào tab MEL, `.py` vào tab Python) vào Script Editor rồi Run, hoặc `source` riêng file đó, là tool nạp đủ và mở lên, không cần launcher, shelf hay môi trường khác.
- **File thư viện** (file mà launcher và `-uiScript` source, ví dụ `<Tool>Lib.mel`):
  - Dòng đầu (sau comment): `global int $g<TOOL>_HadUI; $g<TOOL>_HadUI = \`exists <ProcDựngUI>\`;` (proc dựng UI nằm ở file khác nên chưa có lúc nạp lần đầu).
  - Proc nạp các phần bật `$g<TOOL>_Loading = 1` trong lúc source, nhớ giá trị cũ và trả lại sau.
  - Cuối file: nạp các phần, rồi `if (<Tool>_ShouldOpen()) <Tool>_Open();`. `ShouldOpen` trả 0 khi `about -batch` (mayapy), khi `$g<TOOL>_Loading`, và khi **Maya đang restore**: workspaceControl của tool đã tồn tại mà `$g<TOOL>_HadUI` = 0 (uiScript đang source thư viện để tự dựng panel). Cách này chạy được cả với uiScript cũ đã lưu trong prefs, không phải đổi uiScript.
  - Launcher chỉ còn một dòng source thư viện (thư viện tự mở), không gọi `Open` lần nữa.
- **File thành phần `.mel`**: cuối file thêm `global int $g<TOOL>_Loading; if (!$g<TOOL>_Loading) eval("source \"" + \`internalVar -uad\` + "scripts/.../<Tool>Lib.mel\"");` kèm comment giải thích. Đang được thư viện nạp thì bỏ qua (không vòng lặp).
- **File `.py`**: ngay sau dòng `from __future__` (phải đứng đầu file), thêm khối `if __name__ == "__main__":` đưa các thư mục của tool vào `sys.path` rồi `maya.mel.eval('source ".../<Tool>Lib.mel"')`. Import như module thì `__name__` khác `__main__`, khối bị bỏ qua. File plugin (nạp bằng `loadPlugin`) không thêm.
- Test: mayapy mở mới cho **từng file**, `source` file `.mel` hoặc `runpy.run_path(file, run_name="__main__")` file `.py`, kiểm mọi proc chính đã có và cờ `Loading` về 0 (MAX UV Groups: 20/20 file). Phần mở panel (GUI) và restore lúc khởi động phải thử trong Maya thật: dock panel, tắt Maya, mở lại.
- Tránh `os._exit` cuối script test mayapy: Maya coi là crash và để lại `untitled[Recovered-...].ma` trong `%TEMP%`. Thoát bằng `maya.standalone.uninitialize()` rồi để script kết thúc bình thường.

## 5.2 Python từ MEL
- Module Python gọi từ MEL được Maya giữ tới khi tắt. Sửa file `.py` mà không reload thì UI vẫn chạy bản cũ. Helper gọi module nên reload khi giờ sửa (`os.path.getmtime`) khác lần nạp trước.
- Chạy file `.py` qua helper `MAX_RunPythonFileCMD`, kiểm tra file tồn tại, và dùng `exec(compile(...))` cho cả Py2 lẫn Py3. Cấm dùng `execfile`.
- `exec` vào namespace `__main__` để lại biến của script trong phiên. Tool Python nên viết thành module có hàm `run()`, gọi bằng `import` cộng `reload`.
- `reload`: `try: from importlib import reload` / `except ImportError: pass`.
- **Test không để rác trong thư mục tool** (mày copy nguyên folder lên GitHub): mayapy chạy với `-B` (không tạo `__pycache__`). Kiểm cú pháp Python 2 thì ghi `.pyc` ra chỗ tạm (`py_compile.compile(src, cfile=<temp>)`), đừng để `-m py_compile` đặt `.pyc` cạnh source. **Không chạy `maya.standalone.initialize` của bản Maya chưa từng mở** (đã xảy ra với Maya 2018): lần đầu Maya tự tạo `maya/<version>/` và copy nguyên `scripts/MayaTools` vào `prefs`, thành bộ MayaTools thứ hai. File test, backup, ảnh tạm luôn để ngoài `Documents/maya`.

---

# 6. TƯƠNG THÍCH VERSION

- Phân nhánh theo version bằng `getApplicationVersionAsFloat()`. Không so `about -v` dạng chuỗi.
- Proc override proc của Maya (cùng tên proc gốc của Maya) chỉ được source cho đúng version cần, và phải ghi chú version đó.
- Maya 2022+ dùng Python 3. Mọi file `.py` phải chạy được trên cả Python 2.7 (Maya 2019–2021) và 3: `print()`, không `execfile`, không `reload` trần.

---

# 7. CHECKLIST REVIEW TOOL MEL

1. Global nào khởi tạo bên trong proc mà lại muốn reset mỗi lần gọi? (§1.1)
2. Có tên global chung chung, có biến khai báo khác kiểu giữa các file? (§1.2)
3. Có file `.mel` dữ liệu tự sinh rồi `source` lại? (§1.3)
4. Proc load hay proc nhiều bước có điểm fail nào làm dừng phần còn lại? (§2.1)
5. State nào bị đổi mà không trả lại khi lỗi? (§2.2)
6. `fopen` có kiểm tra 0 không? `sysFile -copy` có đúng thứ tự đích rồi nguồn? (§2.4)
7. Có scriptJob nào không `-parent`, không được kill? Có list nào append mà không `-ra`? (§3)
8. Có lệnh truy cập mạng nào chạy mỗi lần mở tool? (§4.1)
9. Có lệnh ghi file nào chạy được khi scene chưa lưu? (§4.2)
10. Thư mục nào tự sinh file mà không có giới hạn hay cách dọn? (§4.3)
11. Có số màu `-bgc` nào viết thẳng mà không phải màu dữ liệu? Proc dùng token có khai báo `global float` chưa? (§3.4)
12. Dán riêng từng file (`.mel`, `.py`) vào Script Editor có mở được tool không? Lúc Maya restore panel có bị mở thêm không? (§5.3)

---

## Nguồn tham khảo (Autodesk Maya docs)
- Initialization vs assignment (global init only once): https://help.autodesk.com/cloudhelp/2017/ENU/Maya/files/GUID-761FFD7D-895D-420B-B17D-0541FC3C4ECD.htm
- Global/local variables: https://help.autodesk.com/cloudhelp/2025/ENU/Maya-Scripting/files/GUID-5B492F70-86B5-4CE0-B102-6005E86F1960.htm
- catch: https://help.autodesk.com/cloudhelp/2022/ENU/Maya-Tech-Docs/Commands/catch.html
- undoInfo: https://help.autodesk.com/cloudhelp/2024/ENU/Maya-Tech-Docs/Commands/undoInfo.html
- Writing Workspace controls (uiScript runs on startup restore): https://help.autodesk.com/cloudhelp/2022/ENU/Maya-SDK/Maya-Python-API/Writing-Workspace-controls.html
- scriptJob & system events (-parent): https://help.autodesk.com/cloudhelp/2024/ENU/Maya-Scripting/files/GUID-A42F2A04-0216-408D-8073-F4D4D896CE8D.htm
- Model panel persists after window is deleted: https://help.autodesk.com/cloudhelp/2016/ENU/Maya/files/GUID-4D3EEFBA-B875-40D1-B09D-23A50C67D3F9.htm
