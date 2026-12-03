# Báo cáo và checklist bàn giao

## 1. Tìm hiểu Odoo & So sánh Community với Enterprise

Odoo là nền tảng ERP mã nguồn mở viết bằng Python (ORM + PostgreSQL) kết hợp frontend **OWL** (Odoo Web Library) và kiến trúc modular: mỗi nghiệp vụ được đóng gói thành một addon độc lập, dễ mở rộng bằng cơ chế kế thừa model (`_inherit`), kế thừa view (XPath) và kế thừa component JS (`patch`).

| Tiêu chí | Odoo Community (bản nhóm triển khai) | Odoo Enterprise (kể cả bản Education Trial) |
|---|---|---|
| Giấy phép & chi phí | Mã nguồn mở **LGPL-3**, miễn phí bản quyền theo người dùng | Giấy phép thương mại OEEL-1, trả phí thuê bao theo người dùng/tháng (bản Edu miễn phí học tập giới hạn thời gian) |
| Triển khai & vận hành | Tự host (Docker/Linux), toàn quyền can thiệp mã nguồn và database | Dùng Odoo Online (SaaS), Odoo.sh hoặc tự host kèm license |
| Giao diện & Mobile | Giao diện web chuẩn, không có app mobile chính thức đi kèm | Giao diện responsive tối ưu hơn, có app mobile iOS/Android chính thức và Odoo Studio kéo-thả |
| POS & Nhà hàng | Có `point_of_sale`, `pos_restaurant` (sơ đồ bàn, Dine In/Takeout, thanh toán, kiểm soát tiền mặt) | Có thêm **Kitchen / Preparation Display** nâng cao, **Self-Order QR** mở rộng, tích hợp thanh toán & IoT nâng cao |
| Kế toán & Báo cáo | Kế toán cơ bản (`account`, `l10n_vn`), thiếu báo cáo tài chính động và đối soát ngân hàng tự động | Kế toán đầy đủ (báo cáo động, đối soát ngân hàng AI/OCR, khóa sổ, ngân sách) |
| Hỗ trợ & nâng cấp | Cộng đồng và tài liệu công khai; tự xử lý nâng cấp phiên bản | Hỗ trợ kỹ thuật chính hãng và dịch vụ nâng cấp database |
| Phù hợp bài toán quán ăn | Rất phù hợp để học tập, tự tùy chỉnh sâu 2 module riêng (`restaurant_management`, `pos_cash_handover`) với chi phí 0đ | Phù hợp thử nghiệm nhanh toàn hệ sinh thái (POS + Bếp + Kho + Nhân sự) và đối chiếu khoảng trống tính năng (Fit-Gap) |

### Kế hoạch thử nghiệm đối chiếu trên Odoo Education Enterprise (`odoo.com/trial?edu`)

Để đáp ứng yêu cầu thử nghiệm nhiều module trên bản Edu và đối chiếu với bản Community:
1. Đăng ký database Education Enterprise với các ứng dụng: **Point of Sale (Restaurant)**, **Inventory**, **Purchase**, **Employees**, **Accounting**.
2. Kiểm thử trải nghiệm chuẩn trên Enterprise: màn hình **Preparation/Kitchen Display**, **Self-Order QR**, cấu hình định mức/tồn kho nguyên liệu và báo cáo POS nâng cao.
3. Đối chiếu trực tiếp các điểm Enterprise có sẵn so với các phần nhóm tự tùy chỉnh code trên Community (quản lý thực đơn Kanban có mã món duy nhất, màn hình thu ngân tiền mặt nhanh, Dashboard quản lý lọc kỳ + Top 5 món, và quy trình bàn giao ca có Trả về nháp + Chatter + In PDF).

## 2. Phân tích nghiệp vụ quán ăn, Fit-Gap và Kế hoạch triển khai (2 thành viên)

### 2.1 Mô tả nghiệp vụ (AS-IS → TO-BE)
- **Hiện trạng (AS-IS):** Quán ăn nhỏ ghi order giấy, tính tiền thủ công, cuối ca cộng sổ tiền mặt dễ nhầm lẫn/thất thoát, quản lý khó theo dõi doanh thu theo ngày/giờ và món bán chạy theo thời gian thực.
- **Mục tiêu số hóa (TO-BE):**
  - **Thu ngân (Cashier):** Mở ca POS, chọn bàn (Dine In) hoặc mang đi (Takeout), gọi món, thu tiền mặt nhanh có tự động tính tiền thừa, đóng ca bằng cơ chế kiểm soát tiền mặt chuẩn Odoo, tạo phiếu bàn giao ca đối chiếu số thực đếm và gửi quản lý duyệt.
  - **Quản lý quán ăn (Manager):** Quản lý thực đơn trực quan (ảnh món, mã món chuẩn hóa, bật/tắt nhanh món bán trên POS khi hết món), theo dõi Dashboard tổng quan (KPI trong ngày, lọc kỳ Hôm nay/7 ngày/30 ngày, biểu đồ doanh thu, Top 5 món bán chạy), kiểm duyệt phiếu bàn giao ca (Xác nhận hoặc Trả về nháp kèm lý do, trao đổi qua Chatter, in PDF biên bản ký nhận).
  - **Quản trị hệ thống (Admin):** Cấu hình tài khoản, phân quyền, bảo trì hạ tầng Docker/PostgreSQL và giữ nguyên phân hệ Inventory ẩn khỏi vận hành thường ngày của thu ngân/quản lý.

### 2.2 Bảng ánh xạ nghiệp vụ & Module (Fit-Gap Analysis)

| Nhu cầu người dùng | Module chuẩn Odoo Community | Phần tùy chỉnh code của nhóm |
|---|---|---|
| Sơ đồ tầng/bàn, gọi món Dine In & Takeout | `pos_restaurant` | Giữ nguyên native, cấu hình tầng/bàn và mở rộng POS Navbar hiển thị thông tin ca + nút Bàn giao/Kết thúc ca |
| Thanh toán tiền mặt nhanh & tính tiền thừa | `point_of_sale`, `l10n_vn` | Tùy chỉnh `PaymentScreen` thêm nút Đủ tiền / 50k / 100k / 200k / 500k và hiển thị tiền thừa (tương thích Odoo 20) |
| Quản lý danh mục món ăn, mã món, hết món | `product` (`product.template`) | Module `restaurant_management`: thêm `is_restaurant_dish`, `restaurant_code` duy nhất, ràng buộc giá/danh mục, Kanban có ảnh & bật/tắt POS nhanh |
| Theo dõi doanh thu, ca làm việc, top món | `point_of_sale` (báo cáo pivot cơ bản) | Client Action OWL Dashboard riêng: 8 KPI thực, lọc Hôm nay/7 ngày/30 ngày, biểu đồ doanh thu, Top 5 món bán chạy, đơn gần đây |
| Bàn giao tiền mặt cuối ca có duyệt & biên bản | Chưa có quy trình phiếu bàn giao 2 cấp độc lập | Module `pos_cash_handover`: model `pos.cash.handover`, đối soát từ `get_closing_control_data()`, Nháp → Đã gửi → Xác nhận / Trả về nháp, Chatter & in PDF |
| Phân tách quyền Cashier / Manager / Admin | `base`, `point_of_sale` groups | Nhóm `group_restaurant_manager`, ẩn menu nhạy cảm khỏi Cashier, ẩn Inventory chỉ cho Admin |

### 2.3 Kế hoạch triển khai (2–3 tuần, 2 thành viên)
- **Tuần 1:** Khảo sát nghiệp vụ quán ăn, so sánh Community vs Enterprise, dựng hạ tầng Docker Odoo 20 + PostgreSQL 16, cài đặt `point_of_sale`, `pos_restaurant`, `l10n_vn`, xây dựng khung 2 module `restaurant_management` và `pos_cash_handover`.
- **Tuần 2:** Hoàn thiện phân quyền, giao diện POS, Dashboard quản lý; sửa lỗi tương thích Odoo 20 & Windows LF; nâng cấp luồng *Trả về nháp* + *Chatter* + *In PDF biên bản* và *Kanban ảnh món ăn* + *Dashboard lọc kỳ / Top 5 món*.
- **Tuần 3:** Thử nghiệm đối chiếu trên bản Edu Enterprise, kiểm thử tự động (35/35 unit test) & kiểm thử đầu-cuối trên trình duyệt, chụp bộ ảnh minh chứng và hoàn thiện báo cáo/slide thuyết trình.

## 3. Danh sách chức năng

- Quản lý món ăn bằng `product.template` của Odoo: hỗ trợ **ảnh món ăn (`image_1920`)**, giao diện **Kanban / List / Form**, bật/tắt nhanh `available_in_pos` để tạm ẩn món hết trên POS.
- Quản lý bàn native qua `pos_restaurant`; config `ca sang` có Dine In/Takeout và 6 bàn số 1–6.
- Config `ca sang` dùng payment method Cash hiện có cùng journal Cash, giữ nguyên Card và bật cash control. Config `ca chieu` không đổi vì đang có session mở.
- POS navbar extension hiển thị thông tin cashier/session/start time lấy từ session POS; nút **Bàn giao ca** gọi RPC kiểm tra phiên đủ điều kiện (hiện thông báo ngay trong POS nếu chưa có phiên, hoặc điều hướng chuẩn sang màn hình bàn giao backend) và nút **Kết thúc ca** gọi popup đóng phiên native.
- Thanh toán tiền mặt dùng phương thức/native payment line của Odoo; nút nhanh (*Đủ tiền*, 50k, 100k, 200k, 500k) truyền đúng giá trị số `currentOrder.totalDue`, chọn đúng dòng thanh toán qua `cashLine.uuid`, và tính tiền thừa bằng `Math.abs(currentOrder.change)` tương thích Odoo 20.
- Dashboard quản lý riêng bằng client action native Owl: 8 thẻ KPI cân đối (doanh thu/đơn hôm nay, phiên POS hôm nay kèm số phiên đang mở, nhân viên đang làm việc, bàn đang phục vụ, phiếu chờ xác nhận, tiền mặt thu hôm nay, chênh lệch thiếu/thừa hôm nay), bộ lọc kỳ **Hôm nay (24h) / 7 ngày / 30 ngày**, biểu đồ doanh thu, bảng **Top 5 món bán chạy** và bảng **Đơn hàng gần đây** (bấm mở chi tiết đơn).
- Dashboard quản lý giới hạn cho Manager/Admin; Cashier tiếp tục dùng màn hình POS chuẩn của Odoo.
- Nhóm `restaurant_management.group_restaurant_manager` bao gồm POS Administrator và quyền quản lý sản phẩm để Manager có thể quản lý món.
- Menu POS Products, Reporting, Configuration và menu Inventory bị ẩn khỏi Cashier; Inventory chỉ hiển thị với Admin.
- Dashboard dùng dữ liệu ORM thật, theo company và múi giờ người dùng; không tạo giao dịch hoặc dữ liệu minh họa riêng cho biểu đồ.
- Mã món duy nhất, chuẩn hóa chữ hoa và loại bỏ khoảng trắng đầu/cuối.
- Chặn tên/mã/danh mục trống và giá bán âm đối với món được đánh dấu.
- Màn hình list, form, search; tìm theo tên/mã/danh mục; lọc trạng thái.
- Lưu trữ bằng trường Active; phân quyền kế thừa sản phẩm Odoo.
- Dữ liệu minh họa: Phở bò, Cơm gà, Bún bò, Trà đá.
- Bàn giao tiền mặt phiên POS đã đóng qua module `pos_cash_handover`; nút thu ngân mở danh sách phiên đã đóng, đủ điều kiện và chưa có phiếu.
- Số tiền mặt đầu ca, doanh thu tiền mặt và tiền dự kiến được đọc từ `get_closing_control_data()` của Odoo sau khi đóng phiên thành công; cần đúng một Cash method/journal, bank statement và giá trị native `amount`. Giá trị native bằng 0 được chấp nhận; thiếu hoặc cấu hình mơ hồ không bị đổi thành 0.
- Quy trình **Nháp → Đã gửi → Đã xác nhận** kèm luồng **Trả về nháp** (popup nhập lý do bắt buộc cho Quản lý), tự động mở lại quyền sửa cho Thu ngân và lưu vết đầy đủ trong **Chatter (`mail.thread`)**.
- Hỗ trợ **In PDF Biên bản bàn giao ca** (`pos_cash_handover.report_cash_handover_document`) có bảng đối soát tiền mặt, chênh lệch và khung ký tên hai bên.
- Form tạo phiếu điền sẵn ngay cả `opening_cash`, `cash_sales` và `expected_cash` trước khi lưu; nút **Gửi phiếu** ẩn khỏi Quản lý trên giao diện lẫn model.
- Cashier chỉ thấy phiên của mình đang chờ bàn giao; manager xem phiên đủ điều kiện. Nếu chưa có phiên, giao diện báo rõ thay vì mở danh sách trống.
- Phiếu lưu ghi chú thu ngân, tiền đầu ca, tiền mặt từ POS, tiền thực đếm, chênh lệch, người gửi/người nhận và thời gian xử lý.
- Thu ngân chỉ tạo/sửa/gửi phiếu của mình ở Nháp; manager chỉ xem và xác nhận; phiếu đã gửi/xác nhận bị khóa. Ràng buộc phiên duy nhất vẫn được bảo vệ ở ORM và database.
- Không sửa số liệu doanh thu hoặc bút toán POS; module không tạo report tài chính song song.

## 4. Test cases

> Lưu ý phiên bản: yêu cầu nêu Odoo 19 nhưng Docker/database đang chạy Odoo `20.0-20261123`. Người dùng chọn giữ nguyên Odoo 20 để bảo toàn database; thay đổi và kiểm thử dưới đây nhắm tới đúng phiên bản đang chạy, không phải xác nhận tương thích Odoo 19.

| ID | Kiểm tra | Kết quả mong đợi | Kết quả thực tế |
|---|---|---|---|
| TC01 | `docker compose config` | Cấu hình hợp lệ, không thiếu biến môi trường | Đạt |
| TC02 | Khởi động stack | PostgreSQL healthy, Odoo trả HTTP 200 | Đạt |
| TC03 | Tạo database và đăng nhập | Có thể mở giao diện Odoo | Đạt |
| TC04 | Cài POS, Inventory và localization | POS, stock, `l10n_vn` cài; Purchase chưa cài; quầy có phương thức thanh toán | Đạt |
| TC05 | Cài/cập nhật `restaurant_management` | Module cài thành công | Đạt |
| TC06 | Kiểm tra món mẫu | Có Phở bò, Cơm gà, Bún bò, Trà đá; mã và giá đúng, có trong POS | Đạt |
| TC07 | Tạo, sửa món hợp lệ | Lưu thay đổi thành công | Đạt qua Odoo `TransactionCase` |
| TC08 | Tạo mã trùng (không phân biệt hoa thường) | Bị từ chối bởi validation | Đạt qua Odoo `TransactionCase` |
| TC09 | Giá âm, tên chỉ có khoảng trắng, mã/danh mục trống | Bị từ chối | Đạt qua Odoo `TransactionCase` |
| TC10 | Lưu trữ món | Ẩn khỏi tìm kiếm mặc định, vẫn tồn tại khi bao gồm archived | Đạt qua Odoo `TransactionCase` |
| TC11 | Khởi động lại Odoo | Database, món và cấu hình POS còn nguyên | Đạt |
| TC12 | Phạm vi Inventory | Inventory vẫn cài và dữ liệu không bị xóa; menu kho chỉ hiển thị với Admin | Đạt qua kiểm tra menu ORM: Admin thấy, Cashier/Manager không thấy; module `stock` vẫn cài |
| TC13 | Hoàn tất một giao dịch POS thực tế | Thanh toán được đơn thử | Chưa kiểm thử đầu-cuối; database đã có 1 đơn `paid` từ trước task, chưa xác minh nguồn |
| TC14 | Cài module bàn giao | Model, access rules, menu và các view được nạp | Đạt |
| TC15 | Tạo phiếu và tính chênh lệch | Tiền dự kiến lấy từ closing-control của POS; delta bằng thực đếm trừ dự kiến | Đạt qua Odoo `TransactionCase`; được kiểm tra lại trong bộ test mới |
| TC16 | Gửi và xác nhận phiếu | Thu ngân gửi; chỉ quản lý xác nhận; audit người/thời gian được lưu | Đạt qua Odoo `TransactionCase` |
| TC17 | Khóa dữ liệu theo trạng thái | Phiếu đã gửi/xác nhận không sửa/xóa; không xác nhận phiếu Nháp | Đạt qua Odoo `TransactionCase` |
| TC18 | Dữ liệu và phân quyền | Chặn tiền âm, phiên chưa đóng, thiếu dữ liệu đối soát, phiên trùng và truy cập chéo thu ngân | Đạt qua Odoo `TransactionCase`; được kiểm tra lại trong bộ test mới |
| TC19 | Tìm kiếm và giao diện | List/Form/Search, filter và Group By trạng thái/phiên được nạp | Đạt qua kiểm tra module/view |
| TC20 | Dashboard quản lý | KPI lấy dữ liệu POS thật; cashier không được phép gọi dữ liệu quản lý | Quyền Manager/Admin được kiểm tra trước đó; KPI hiện đã bổ sung số đơn hôm nay, bàn phục vụ và nhân viên làm việc. Giao diện chưa được nghiệm thu trực quan |
| TC21 | Điều hướng dashboard | Mở POS thu ngân, món ăn, danh sách đơn, báo cáo và bàn giao ca | Đạt qua trình duyệt; các action mở đúng màn hình |
| TC22 | Vai trò và menu | Cashier chỉ có menu POS/bàn giao; Manager có món/báo cáo/bàn giao; Admin giữ quyền quản trị | Đạt: menu Cashier/Admin kiểm tra trực tiếp; Manager được mô phỏng trong savepoint và rollback |
| TC23 | POS Restaurant | Cài module và xác nhận quầy có floor, 6 bàn, Dine In/Takeout | Đạt qua module upgrade và kiểm tra cấu hình ORM; chưa kiểm tra thao tác bàn trong POS UI |
| TC24 | Cash method và cash control | Dùng payment method/journal Cash hiện có; không thay Card hoặc dữ liệu POS gốc | Đạt qua kiểm tra cấu hình `ca sang` |
| TC25 | POS navbar bundle | Bundle POS biên dịch và chứa JS/XML extension | HTTP 200; asset có extension. Hiển thị trực tiếp trong POS chưa xác minh |
| TC26 | Phiếu khi thiếu Cash method/snapshot | Không có Cash method hoặc dữ liệu native thì không đủ điều kiện; số native bằng 0 vẫn hợp lệ | Đạt qua Odoo `TransactionCase` |
| TC27 | Bán hàng đến xác nhận bàn giao thực tế | Bán/thu tiền, đóng session, gửi và xác nhận bằng hai vai trò | Chưa kiểm thử; không tạo giao dịch POS hoặc session thử trong database đang dùng |

### Kiểm thử bàn giao ca sau khi sửa

| Ca kiểm thử | Kết quả |
|---|---|
| TC01: Thu ngân tạo phiếu cho phiên mình mở | Đạt qua Odoo `TransactionCase` |
| TC02: Thu ngân không tạo được phiếu cho phiên người khác | Đạt qua Odoo `TransactionCase` |
| TC03: Không tạo được phiếu cho phiên chưa đóng | Đạt qua Odoo `TransactionCase` |
| TC04: Tiền dự kiến khớp API đối soát native của POS | Đạt: test so sánh trực tiếp với `get_closing_control_data()`; giá trị 0 native được kiểm tra riêng |
| TC05: Chênh lệch thực đếm trừ dự kiến | Đạt; thiếu 2.000 cho kết quả -2.000 |
| TC06: Không tạo phiếu trùng phiên | Đạt qua kiểm tra ORM; có unique constraint |
| TC07: Thu ngân gửi phiếu | Đạt qua Odoo `TransactionCase`, lưu người và thời gian gửi |
| TC08: Quản lý xác nhận | Đạt qua Odoo `TransactionCase`, lưu người và thời gian xác nhận |
| TC09: Thu ngân không xác nhận | Đạt qua Odoo `TransactionCase` |
| TC10: Phiếu xác nhận không sửa/xóa | Đạt qua Odoo `TransactionCase` |
| TC11: Chọn phiên/action Odoo | Đạt qua test model và kiểm tra action/defaults: trả `ir.actions.act_window` hợp lệ, điền sẵn `opening_cash`, `cash_sales`, `expected_cash` |
| TC12: Dữ liệu sau khi restart | Odoo/PostgreSQL healthy sau restart; các session lịch sử và đối soát native vẫn đọc được |
| TC13: Luồng Trả về nháp & gửi lại | Đạt qua `TransactionCase`: chỉ Manager mới trả về nháp được, bắt buộc lý do, ghi Chatter, Cashier sửa & gửi lại thành công |
| TC14: Chatter & In PDF biên bản | Đạt qua `TransactionCase` (`message_post` cho cả Cashier & Manager) và kiểm thử xuất PDF thực tế qua `wkhtmltopdf` (`%PDF-`, ~44.5 KB) |
| TC15: Dashboard bộ lọc kỳ & Top 5 món | Đạt qua `TestRestaurantDashboard`: chạy an toàn trên DB trống (không crash `None`), lọc đúng `pos_session_count` hôm nay, kiểm chứng đúng `today`/`7d`/`30d` và thứ hạng Top món |

Odoo test runner lần cuối sau nâng cấp toàn diện: **35/35 test đạt** (`pos_cash_handover`: 28, `restaurant_management`: 13; **0 lỗi, 0 thất bại, 0 bị bỏ qua**). Test chạy trong giao dịch kiểm thử độc lập trên database sạch, không để lại dữ liệu rác.

Trong test log có `FileNotFoundError` cho một file cũ trong filestore; test vẫn đạt và không có cleanup/sửa chữa thủ công để tránh tác động dữ liệu ngoài phạm vi.

Kiểm tra runtime trên database sau nâng cấp xác nhận thu ngân chỉ thấy phiên do mình mở, quản lý nhận được danh sách toàn bộ phiên hợp lệ và action trả về đúng kiểu. Tiền native Odoo khác snapshot cũ của addon ở một số phiên đóng, do mã cũ đọc trước khi `super().close_session_from_ui()` hoàn tất; danh sách/form mới lấy số từ dữ liệu đối soát native của phiên đã đóng thay vì tin snapshot cũ. Không sửa dữ liệu POS hiện có.

Dashboard POS gốc của Odoo được giữ nguyên cho luồng mở quầy, đồng thời có dashboard quản lý riêng trên UI Odoo. Dashboard dùng ORM thật và có kiểm tra quyền ở backend; các chỉ số mới về bàn/nhân viên được cập nhật source, nhưng chưa kiểm thử hiển thị trên trình duyệt sau lần cập nhật này. Trong lần tinh gọn này đã gỡ shortcut Inventory khỏi dashboard.

Trong lúc kiểm tra, dữ liệu POS thay đổi từ 2 đơn/540.000 ₫ thành 3 đơn/640.000 ₫ (phát sinh thêm một đơn 100.000 ₫ lúc 13:53 theo thời gian hiển thị). Dashboard cập nhật đúng sau khi bấm **Làm mới**. Không tạo đơn POS thử nghiệm trong quá trình cập nhật dashboard; nguồn của đơn mới không được xác minh.

TC13 vẫn chưa được thử qua giao diện POS. Không tạo hoặc sửa đơn hàng/phiên POS trong lần tinh gọn này. Khi tải lại dashboard, database có 5 đơn đã thanh toán và 2 phiên đang mở; một đơn có giá trị 2.500.105.000 ₫, làm tổng doanh thu dashboard thành 2.500.900.000 ₫. Nguồn gốc các bản ghi/giá trị này không được xác minh; giữ nguyên dữ liệu và cần đối soát riêng, không dùng con số đó làm bằng chứng của kiểm thử. Phân quyền Cashier/Admin được xác minh từ menu ORM; quyền Manager được thử bằng cách gán nhóm trong savepoint rồi rollback, không để lại thay đổi nhóm/tài khoản.

Trong lần nâng cấp POS nhà hàng, Odoo `20.0-20261123` và PostgreSQL `16.16-bookworm` vẫn chạy healthy; `/web/login` trả HTTP 200. `pos_restaurant` đã cài; cấu hình ORM xác nhận floor, sáu bàn, Takeout/Dine In, payment method Cash/journal Cash và cash control ở `ca sang`. POS asset bundle trả HTTP 200 và chứa extension navbar. Không mở hoặc thanh toán đơn trong POS, không đóng phiên thật, không tạo phiếu bàn giao thực tế; vì vậy luồng chọn bàn → gọi món → thanh toán → đóng phiên → gửi → quản lý xác nhận vẫn cần nghiệm thu trực tiếp. `ca chieu` còn phiên mở nên được giữ nguyên và chưa được cấu hình.

Ghi chú kiểm thử: sau dòng tổng kết test, tiến trình Odoo CLI ghi lỗi khi đóng/reload registry (`cursor already closed`) dù lệnh kết thúc với exit code 0. Odoo service chính đã được khởi động lại và xác nhận healthy, HTTP 200; dữ liệu vẫn nguyên vẹn. Đây là log hậu kiểm thử cần theo dõi nếu tiếp tục chạy test bằng CLI này.

## 5. Danh sách ảnh minh chứng cần chụp

1. Docker Desktop đang chạy và `docker compose ps` hiển thị hai service.

   ![Docker Desktop chạy hai service db và odoo](images/01-docker-desktop.jpg)

2. Trang đăng nhập hoặc Apps của Odoo trên trình duyệt.

   ![Trang đăng nhập Odoo trên trình duyệt](images/02-odoo-login.png)

3. Danh sách Apps có POS, Inventory và Restaurant Management.

   ![Danh sách Ứng dụng đã cài gồm POS, Nhà hàng, Tồn kho và Restaurant Management](images/03-apps-installed.jpg)

4. List món ăn có bốn dữ liệu minh họa.

   ![Danh sách bốn món ăn mẫu trong Quản lý quán ăn](images/04-dishes-list.png)

5. Form chi tiết một món (tên, mã, danh mục, giá, mô tả).

   ![Form chi tiết món Phở bò](images/05-dish-form.png)

6. Thông báo lỗi khi nhập mã trùng hoặc giá âm.

   ![Thông báo lỗi xác nhận khi nhập mã món trùng](images/06-dish-validation-error.png)

7. Bộ lọc món đang kinh doanh/ngừng kinh doanh.

   ![Bộ lọc trạng thái kinh doanh và bán trên POS](images/07-dish-filters.png)

8. POS hiển thị món được đánh dấu khả dụng.

   ![Màn hình POS hiển thị danh mục Món chính, Đồ uống và các món ăn của quán](images/08-pos-dishes-and-navbar.png)

9. Giao diện người dùng Cashier không hiển thị menu Inventory.

   ![Menu của tài khoản Thu ngân (Cashier) không hiển thị Tồn kho và Quản lý quán ăn](images/09-cashier-no-inventory.png)

10. Containers sau restart và dữ liệu món vẫn còn.

    ![Khởi động lại container odoo và xác nhận cả db lẫn odoo đều healthy](images/10a-restart-containers-healthy.jpg)

    ![Danh sách bốn món ăn vẫn giữ nguyên đầy đủ sau khi restart container](images/10b-dishes-persisted-after-restart.png)
11. Danh sách **Bàn giao ca** với trạng thái, tìm kiếm và Group By.

    ![Danh sách Bàn giao ca nhóm theo Phiên POS, Thu ngân và Trạng thái](images/11-handover-list-groupby.png)

12. Phiếu Nháp có tiền dự kiến, ô nhập tiền thực đếm và chênh lệch.

    ![Phiếu bàn giao Nháp hiển thị tiền đầu ca, doanh thu tiền mặt, dự kiến, thực đếm và chênh lệch thiếu màu đỏ](images/12-handover-draft.png)

13. Phiếu Đã gửi khóa trường nhập và chờ quản lý.

    ![Phiếu bàn giao Đã gửi khóa chỉnh sửa và ghi nhận Chatter](images/13-handover-submitted.png)

14. Phiếu Đã xác nhận hiển thị người xác nhận và thời gian.

    ![Phiếu bàn giao Đã xác nhận hiển thị người gửi, người nhận, thời gian và lịch sử Chatter](images/14-handover-confirmed.png)

15. So sánh quyền xem phiếu của thu ngân và quản lý POS.

    ![Danh sách phiếu bàn giao góc nhìn Thu ngân (chỉ xem phiếu của mình, không có quyền xác nhận)](images/15-handover-cashier-view.png)

16. Dashboard quản lý: KPI doanh thu, đơn, bàn, nhân viên/phiên, bàn giao, biểu đồ doanh thu, điều hướng và đơn gần đây.

    ![Dashboard quản lý quán ăn với 8 thẻ KPI, biểu đồ doanh thu 7 ngày và khối điều hướng](images/16-dashboard-overview.png)
17. Danh sách nhóm quyền Admin, Manager và Cashier trong Settings.

    ![Danh sách tài khoản và nhóm quyền Admin, Manager và Cashier](images/17-user-role-groups.png)

18. Cấu hình `ca sang` hiển thị Dine In/Takeout, phương thức Cash và floor sáu bàn.

    ![Cấu hình quầy POS nhà hàng Ca sáng với Dùng tại chỗ/Mang đi, Tầng 1 và Tiền mặt/Thẻ](images/18-pos-config-ca-sang.png)

19. POS Restaurant mở sơ đồ bàn và chọn một bàn; chụp sau khi kiểm thử trên phiên an toàn.

    ![Sơ đồ bàn POS Restaurant trên quầy Ca sáng](images/19-pos-floor-tables.png)

20. POS navbar có cashier, session và giờ bắt đầu; chụp sau khi xác minh trên POS UI.

    ![Thanh Navbar POS hiển thị phiên Ca sáng/00002, giờ bắt đầu, nút Bàn giao ca và Kết thúc ca](images/08-pos-dishes-and-navbar.png)

21. Giao diện Kanban món ăn có ảnh và nút bật/tắt nhanh bán trên POS.

    ![Giao diện Kanban món ăn với bốn món mẫu](images/21-dishes-kanban.png)

22. Dashboard quản lý ở chế độ lọc Hôm nay / 7 ngày / 30 ngày kèm bảng Top 5 món bán chạy.

    ![Dashboard quản lý ở chế độ lọc Hôm nay hiển thị biểu đồ cột doanh thu theo giờ](images/22-dashboard-filter-today.png)
23. Popup Quản lý **Trả về nháp** có lý do, banner cảnh báo vàng và lịch sử **Chatter** trên phiếu bàn giao.

    ![Popup Quản lý nhập lý do trả phiếu bàn giao BH/2026/0044 về nháp](images/23a-handover-reject-wizard.png)

    ![Phiếu BH/2026/0044 sau khi trả về nháp hiển thị banner cảnh báo vàng và lịch sử kiểm toán Chatter](images/23b-handover-rejected-banner-chatter.png)
24. File PDF **Biên bản bàn giao tiền mặt ca POS** sau khi bấm nút **In biên bản**.

    ![Biên bản bàn giao tiền mặt ca POS xuất PDF](images/24-handover-pdf-report.png)

    ![Z Report phiên Ca sáng/00002 đối chiếu khớp doanh thu tiền mặt 160.000 đ](images/24b-pos-z-report.png)

25. Ảnh thử nghiệm đối chiếu trên bản **Odoo Education Enterprise** (POS Restaurant / Kitchen Display / Self-Order).

Không chụp hoặc chia sẻ `.env`, mật khẩu database, mật khẩu master hay thông tin đăng nhập.
