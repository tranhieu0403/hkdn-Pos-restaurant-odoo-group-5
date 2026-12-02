# Báo cáo và checklist bàn giao

## 1. So sánh Odoo Community và Enterprise

| Tiêu chí | Community | Enterprise |
|---|---|---|
| Giấy phép | Mã nguồn mở, chủ yếu LGPL-3 | Có thêm các ứng dụng/tính năng thương mại theo giấy phép và thuê bao Odoo |
| Triển khai | Tự quản lý, phù hợp học tập và tùy chỉnh | Có thể dùng dịch vụ Odoo hoặc tự triển khai tùy hợp đồng |
| POS và Inventory | Có các ứng dụng cơ bản dùng cho dự án | Có thể có thêm tính năng nâng cao tùy gói |
| Hỗ trợ | Cộng đồng và tài liệu công khai | Có dịch vụ hỗ trợ thương mại theo điều kiện thuê bao |
| Phù hợp dự án | Đáp ứng POS và addon nhỏ này | Không cần thiết cho phạm vi bài tập |

Chi tiết chức năng Enterprise có thể thay đổi theo phiên bản và gói dịch vụ. Bảng này mang tính tổng quan, không phải bảng báo giá hay cam kết tính năng.

## 2. Mô tả nghiệp vụ quán ăn

Manager quản lý món ăn bằng `product.template`, xem danh sách tài khoản nhân viên và đơn POS; Cashier bán hàng qua POS chuẩn. Phiếu bàn giao dùng số tiền mặt dự kiến từ phiên đã đóng, thu ngân nhập số đếm và Manager xác nhận. Inventory vẫn cài để bảo toàn database/phụ thuộc nhưng không nằm trong nghiệp vụ demo; không xây dựng HR hoặc quy trình kho, mua hàng, công thức hay đặt bàn riêng.

## 3. Danh sách chức năng

- Quản lý món ăn bằng `product.template` của Odoo.
- Quản lý bàn native qua `pos_restaurant`; config `ca sang` có Dine In/Takeout và 6 bàn số 1–6.
- Config `ca sang` dùng payment method Cash hiện có cùng journal Cash, giữ nguyên Card và bật cash control. Config `ca chieu` không đổi vì đang có session mở.
- POS navbar extension hiển thị thông tin cashier/session/start time lấy từ session POS; không dùng dữ liệu hardcode.
- Navbar POS có nút Bàn giao ca và Kết thúc ca; Kết thúc ca gọi popup đóng phiên native, không tự viết luồng thanh toán/closing account.
- Thanh toán tiền mặt dùng phương thức/native payment line của Odoo; nút nhanh, tổng tiền và tiền thừa chỉ hỗ trợ nhập liệu, không tạo cơ chế thanh toán độc lập.
- Dashboard quản lý riêng bằng client action native Owl, hiển thị doanh thu/số đơn POS hôm nay, số bàn đang phục vụ, nhân viên và phiên đang làm việc, phiếu chờ xác nhận, tiền mặt thu và tổng thiếu/thừa từ dữ liệu bàn giao trong ngày, biểu đồ 7 ngày và đơn gần đây.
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
- Quy trình Nháp → Đã gửi → Đã xác nhận; có audit người gửi/xác nhận và thời điểm.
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
| TC11: Chọn phiên/action Odoo | Đạt qua test model và chạy server action menu trực tiếp: action danh sách/form trả `ir.actions.act_window` có kiểu hợp lệ. UI chưa được mở do phiên trình duyệt chưa đăng nhập; không tuyên bố đã quan sát lỗi JS qua trình duyệt |
| TC12: Dữ liệu sau khi restart | Odoo/PostgreSQL healthy sau restart; các session lịch sử và đối soát native vẫn đọc được. Không tạo phiếu thật nên không có phiếu mới để kiểm tra persistence |

Odoo test runner lần cuối sau cập nhật: `pos_cash_handover` 25 test và `restaurant_management` 6 test, 0 lỗi/0 thất bại. Test chạy trong giao dịch kiểm thử; không tạo đơn bán hàng hoặc phiếu bàn giao lưu lại trong database.

Trong test log có `FileNotFoundError` cho một file cũ trong filestore; test vẫn đạt và không có cleanup/sửa chữa thủ công để tránh tác động dữ liệu ngoài phạm vi.

Kiểm tra runtime trên database sau nâng cấp xác nhận thu ngân chỉ thấy phiên do mình mở, quản lý nhận được danh sách toàn bộ phiên hợp lệ và action trả về đúng kiểu. Tiền native Odoo khác snapshot cũ của addon ở một số phiên đóng, do mã cũ đọc trước khi `super().close_session_from_ui()` hoàn tất; danh sách/form mới lấy số từ dữ liệu đối soát native của phiên đã đóng thay vì tin snapshot cũ. Không sửa dữ liệu POS hiện có.

Dashboard POS gốc của Odoo được giữ nguyên cho luồng mở quầy, đồng thời có dashboard quản lý riêng trên UI Odoo. Dashboard dùng ORM thật và có kiểm tra quyền ở backend; các chỉ số mới về bàn/nhân viên được cập nhật source, nhưng chưa kiểm thử hiển thị trên trình duyệt sau lần cập nhật này. Trong lần tinh gọn này đã gỡ shortcut Inventory khỏi dashboard.

Trong lúc kiểm tra, dữ liệu POS thay đổi từ 2 đơn/540.000 ₫ thành 3 đơn/640.000 ₫ (phát sinh thêm một đơn 100.000 ₫ lúc 13:53 theo thời gian hiển thị). Dashboard cập nhật đúng sau khi bấm **Làm mới**. Không tạo đơn POS thử nghiệm trong quá trình cập nhật dashboard; nguồn của đơn mới không được xác minh.

TC13 vẫn chưa được thử qua giao diện POS. Không tạo hoặc sửa đơn hàng/phiên POS trong lần tinh gọn này. Khi tải lại dashboard, database có 5 đơn đã thanh toán và 2 phiên đang mở; một đơn có giá trị 2.500.105.000 ₫, làm tổng doanh thu dashboard thành 2.500.900.000 ₫. Nguồn gốc các bản ghi/giá trị này không được xác minh; giữ nguyên dữ liệu và cần đối soát riêng, không dùng con số đó làm bằng chứng của kiểm thử. Phân quyền Cashier/Admin được xác minh từ menu ORM; quyền Manager được thử bằng cách gán nhóm trong savepoint rồi rollback, không để lại thay đổi nhóm/tài khoản.

Trong lần nâng cấp POS nhà hàng, Odoo `20.0-20261123` và PostgreSQL `16.16-bookworm` vẫn chạy healthy; `/web/login` trả HTTP 200. `pos_restaurant` đã cài; cấu hình ORM xác nhận floor, sáu bàn, Takeout/Dine In, payment method Cash/journal Cash và cash control ở `ca sang`. POS asset bundle trả HTTP 200 và chứa extension navbar. Không mở hoặc thanh toán đơn trong POS, không đóng phiên thật, không tạo phiếu bàn giao thực tế; vì vậy luồng chọn bàn → gọi món → thanh toán → đóng phiên → gửi → quản lý xác nhận vẫn cần nghiệm thu trực tiếp. `ca chieu` còn phiên mở nên được giữ nguyên và chưa được cấu hình.

Ghi chú kiểm thử: sau dòng tổng kết test, tiến trình Odoo CLI ghi lỗi khi đóng/reload registry (`cursor already closed`) dù lệnh kết thúc với exit code 0. Odoo service chính đã được khởi động lại và xác nhận healthy, HTTP 200; dữ liệu vẫn nguyên vẹn. Đây là log hậu kiểm thử cần theo dõi nếu tiếp tục chạy test bằng CLI này.

## 5. Danh sách ảnh minh chứng cần chụp

1. Docker Desktop đang chạy và `docker compose ps` hiển thị hai service.
2. Trang đăng nhập hoặc Apps của Odoo trên trình duyệt.
3. Danh sách Apps có POS, Inventory và Restaurant Management.
4. List món ăn có bốn dữ liệu minh họa.
5. Form chi tiết một món (tên, mã, danh mục, giá, mô tả).
6. Thông báo lỗi khi nhập mã trùng hoặc giá âm.
7. Bộ lọc món đang kinh doanh/ngừng kinh doanh.
8. POS hiển thị món được đánh dấu khả dụng.
9. Giao diện người dùng Cashier không hiển thị menu Inventory.
10. Containers sau restart và dữ liệu món vẫn còn.
11. Danh sách **Bàn giao ca** với trạng thái, tìm kiếm và Group By.
12. Phiếu Nháp có tiền dự kiến, ô nhập tiền thực đếm và chênh lệch.
13. Phiếu Đã gửi khóa trường nhập và chờ quản lý.
14. Phiếu Đã xác nhận hiển thị người xác nhận và thời gian.
15. So sánh quyền xem phiếu của thu ngân và quản lý POS.
16. Dashboard quản lý: KPI doanh thu, đơn, bàn, nhân viên/phiên, bàn giao, biểu đồ doanh thu, điều hướng và đơn gần đây.
17. Danh sách nhóm quyền Admin, Manager và Cashier trong Settings.
18. Cấu hình `ca sang` hiển thị Dine In/Takeout, phương thức Cash và floor sáu bàn.
19. POS Restaurant mở sơ đồ bàn và chọn một bàn; chụp sau khi kiểm thử trên phiên an toàn.
20. POS navbar có cashier, session và giờ bắt đầu; chụp sau khi xác minh trên POS UI.

Không chụp hoặc chia sẻ `.env`, mật khẩu database, mật khẩu master hay thông tin đăng nhập.
