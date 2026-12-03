# Restaurant Management System trên Odoo Community

## Giới thiệu

Dự án học tập triển khai quản lý quán ăn bằng Odoo Community. POS dùng ứng dụng Odoo có sẵn; hai addon nhỏ chỉ bổ sung quản lý món và bàn giao tiền mặt ca. Inventory vẫn được giữ nguyên trong database nhưng không nằm trong quy trình thường ngày và menu bị ẩn với Cashier/Manager.

## Mục tiêu và chức năng

- Dùng Point of Sale để bán hàng; không phát triển nghiệp vụ kho, nhà cung cấp, nhân sự hoặc đặt hàng trực tuyến.
- Dùng `pos_restaurant` có sẵn của Odoo cho sơ đồ bàn, Dine In và Takeout; không viết lại chức năng bàn.
- Quản lý tên, mã món, ảnh món ăn, danh mục POS, giá bán, mô tả, bật/tắt nhanh trạng thái bán trên POS và trạng thái kinh doanh (giao diện Kanban, List, Form).
- Tìm kiếm theo tên/mã, lọc danh mục, lọc đang/tạm ẩn trên POS và lọc món đang/ngừng kinh doanh.
- Ràng buộc mã món duy nhất, tên/mã/danh mục bắt buộc và giá không âm.
- Dashboard quản lý hiển thị doanh thu và số đơn hôm nay, phiên POS hôm nay (kèm số phiên đang mở), bàn đang phục vụ, nhân viên đang làm việc, phiếu chờ, tiền mặt thu và chênh lệch thiếu/thừa, bộ lọc kỳ (**Hôm nay / 7 ngày / 30 ngày**), biểu đồ doanh thu, **Top 5 món bán chạy** và đơn gần đây (bấm mở chi tiết) bằng dữ liệu Odoo thật.
- Quy trình bàn giao tiền mặt ca POS đầy đủ: **Nháp → Đã gửi → Đã xác nhận**, hỗ trợ Quản lý **Trả về nháp** có popup nhập lý do, **Chatter** lưu vết trao đổi và **In PDF Biên bản bàn giao ca**.
- Tạo sẵn Phở bò, Cơm gà, Bún bò và Trà đá trong database mới.

## Công nghệ và kiến trúc

- Odoo Community `20.0-20261123` (image tag cố định).
- PostgreSQL `16.16-bookworm` (Odoo 20 minimum supported major version).
- Python, XML, Docker Desktop và Docker Compose.
- Trình duyệt truy cập Odoo tại `http://localhost:8069`.
- Odoo kết nối PostgreSQL qua mạng nội bộ Docker; chỉ cổng web Odoo được publish.
- Hai named volumes `postgres-data-v16` và `odoo-data` lưu database và filestore.

## Cấu trúc source

```text
.
├── docker-compose.yml
├── .env.example
├── .gitattributes
├── .gitignore
├── README.md
├── docker/
│   └── restaurant-entrypoint.sh
├── docs/
│   └── BAO_CAO.md
└── addons/
│   ├── restaurant_management/
│   │   ├── __init__.py
│   │   ├── __manifest__.py
│   │   ├── data/
│   │   │   └── restaurant_dishes.xml
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── restaurant_menu.py
│   │   │   └── restaurant_dashboard.py
│   │   ├── security/
│   │   │   ├── ir.access.csv
│   │   │   └── role_groups.xml
│   │   ├── static/
│   │   │   └── src/
│   │   │       ├── dashboard/
│   │   │       │   ├── dashboard.js
│   │   │       │   ├── dashboard.xml
│   │   │       │   └── dashboard.scss
│   │   │       └── pos/
│   │   │           ├── restaurant_payment_cash.js
│   │   │           ├── restaurant_payment_cash.xml
│   │   │           ├── restaurant_session_info.js
│   │   │           └── restaurant_session_info.xml
│   │   ├── tests/
│   │   │   ├── __init__.py
│   │   │   ├── test_restaurant_dashboard.py
│   │   │   └── test_restaurant_menu.py
│   │   └── views/
│   │       └── restaurant_menu_views.xml
│   └── pos_cash_handover/
│       ├── __init__.py
│       ├── __manifest__.py
│       ├── data/
│       │   └── pos_cash_handover_sequence.xml
│       ├── models/
│       │   ├── __init__.py
│       │   └── cash_handover.py
│       ├── report/
│       │   └── pos_cash_handover_report.xml
│       ├── security/
│       │   └── ir.access.csv
│       ├── tests/
│       │   ├── __init__.py
│       │   └── test_cash_handover.py
│       ├── views/
│       │   └── pos_cash_handover_views.xml
│       └── wizard/
│           ├── __init__.py
│           ├── pos_cash_handover_reject_wizard.py
│           └── pos_cash_handover_reject_wizard_views.xml
```

`restaurant_management` dùng quyền truy cập sản phẩm sẵn có trên `product.template`; file ACL chỉ có header vì addon không tạo model dữ liệu mới. `pos_cash_handover` khai báo quyền riêng trên model mới và tái sử dụng hai nhóm POS có sẵn. Odoo 20 dùng `ir.access.csv`.

## Cài đặt và khởi chạy

1. Cài Docker Desktop cho Windows, bật Linux containers và chờ Docker Engine hoạt động.
2. Tại thư mục dự án, sao chép `.env.example` thành `.env`.
3. Đổi `POSTGRES_PASSWORD`, `ODOO_MASTER_PASSWORD` và `ODOO_LOGIN_PASSWORD` trong `.env` thành các chuỗi ngẫu nhiên khác nhau. Không chia sẻ hoặc commit `.env`.
4. Khởi động:

   ```powershell
   docker compose up -d
   docker compose ps
   docker compose logs -f
   ```

5. Tạo database bằng lệnh CLI lần đầu (đã cấu hình tiếng Việt và Việt Nam):

   ```powershell
   docker compose exec -T odoo bash -lc 'odoo db -r "$USER" -w "$PASSWORD" --db_host=db init --language=vi_VN --country=vn --username=admin --password="$ODOO_LOGIN_PASSWORD" "$ODOO_DB_NAME"'
   ```

6. Mở `http://localhost:8069`, đăng nhập bằng `admin` và giá trị `ODOO_LOGIN_PASSWORD` trong `.env`.
7. Trong **Apps**, cập nhật danh sách và cài **Restaurant Management**. Addon phụ thuộc POS, POS Restaurant và Inventory để tương thích với database hiện tại; không gỡ hoặc sử dụng menu Inventory trong nghiệp vụ demo. Purchase không được cài.
8. Với công ty ở Việt Nam, cài **Vietnam - Accounting** (`l10n_vn`) để khởi tạo hệ thống tài khoản và nhật ký kế toán cần cho cấu hình POS.
9. Mở menu **Quản lý quán ăn → Món ăn**. Các món minh họa được nạp khi cài addon. Trong **Point of Sale → Configuration**, cấu hình quầy bán và chọn phương thức thanh toán tiền mặt hiện có nếu quầy chưa được cấu hình.
10. Gán vai trò theo mục **Phân quyền** bên dưới. Không cần thiết lập kho hoặc nhập xuất kho cho luồng demo.
11. Cập nhật danh sách ứng dụng nếu cần, rồi cài **POS Cash Handover**. Addon dùng lại quyền POS có sẵn: **Point of Sale / User** (thu ngân) và **Point of Sale / Administrator** (quản lý).

### Cập nhật addon sau khi sửa source

Giữ nguyên database và Docker volumes; cập nhật module hiện có bằng:

```powershell
docker compose exec -T odoo sh -lc 'odoo -d "$ODOO_DB_NAME" --db_host="$HOST" --db_port="$PORT" --db_user="$USER" --db_password="$PASSWORD" --http-port=18069 --stop-after-init -u pos_cash_handover,restaurant_management'
docker compose restart odoo
```

> Inventory được giữ để tránh ảnh hưởng dữ liệu/phụ thuộc hiện tại; menu kho chỉ dành cho Admin. Không phát triển module riêng cho mua hàng, công thức chế biến, nhân sự hoặc đặt bàn; bàn ăn dùng `pos_restaurant` native của Odoo.

## Trạng thái instance đã xác minh

- Instance hiện chạy Odoo 20, dù yêu cầu mới ghi Odoo 19. Đã chọn giữ nguyên Odoo 20/database hiện tại; không downgrade vì có nguy cơ làm hỏng database.
- Database `restaurant_db` dùng locale tiếng Việt và công ty ở Việt Nam.
- Đã cài `point_of_sale`, `pos_restaurant`, `stock`, `l10n_vn`, `restaurant_management` và `pos_cash_handover`; `purchase` không cài.
- `stock`/Inventory vẫn được cài, dữ liệu được giữ nguyên; menu Inventory chỉ hiện với Admin.
- `pos_restaurant` cung cấp sơ đồ bàn và kiểu phục vụ native. Odoo auto-install thêm `pos_hr_restaurant`, `pos_self_order`, `pos_online_payment_self_order` và `spreadsheet_dashboard_pos_restaurant`; các luồng self-order/thanh toán online không được cấu hình hoặc kiểm thử.
- Addon `pos_cash_handover` bổ sung bàn giao tiền mặt và tái sử dụng nhóm POS User/Administrator.
- Addon lưu snapshot sau khi Odoo đóng phiên thành công; phiếu bàn giao lấy lại số dự kiến từ `get_closing_control_data()` của session đã đóng, không dùng snapshot cũ có thể bị chụp trước lúc hoàn tất. Không sửa các giá trị kế toán/POS gốc.
- POS config `ca sang` (ID 2) giữ phương thức Card hiện có và được bổ sung phương thức Cash đã liên kết với journal Cash; đã bật cash control, chế độ nhà hàng, Dine In/Takeout và sơ đồ tầng gồm 6 bàn số 1–6. Bàn dùng nhãn số native của Odoo, không được định dạng tùy chỉnh thành “Bàn 01”.
- POS config `ca chieu` được giữ nguyên vì đang có phiên mở tại thời điểm cấu hình; chưa có Cash method hoặc sơ đồ nhà hàng. Dùng `ca sang` để demo cấu hình nhà hàng đã thiết lập.
- Bốn món mẫu có khả năng bán ở POS; dữ liệu tồn kho hiện có được giữ nguyên nhưng không thuộc quy trình sử dụng của dự án.
- Odoo trả HTTP 200 tại `/web/login`; dữ liệu món, quầy và tồn kho đã được xác nhận còn sau khi restart Odoo.
- Odoo test runner mới nhất (sau nâng cấp Dashboard, POS, Kanban món ăn, luồng Trả về nháp, Chatter và báo cáo PDF): **35/35 test đạt** (`pos_cash_handover`: 28, `restaurant_management`: 13; **0 lỗi, 0 thất bại, 0 bị bỏ qua**, chạy được cả trên database sạch).
- Đã kiểm thử xuất PDF thực tế `pos_cash_handover.report_cash_handover_document` qua `wkhtmltopdf` trong container Odoo 20 (sinh file `%PDF-` thành công).
- Đã bổ sung `.gitattributes` để ép LF cho `docker/restaurant-entrypoint.sh` và mã nguồn khi clone trên Windows.
- POS upgrade đã chạy trên database hiện tại; chưa kiểm thử tương tác POS/đóng ca thực tế trên trình duyệt. Dashboard và danh sách nhân viên chưa được xác minh trực quan qua đăng nhập.
- Database có dữ liệu đơn hàng và phiên POS từ trước; nguồn gốc không được xác minh. Không tạo giao dịch POS hoặc thay đổi dữ liệu bán hàng trong lần tinh gọn này. Thanh toán POS đầu-cuối chưa được kiểm thử lại.

## Sử dụng

- Tạo: vào **Quản lý quán ăn → Món ăn → Mới**, nhập tên, mã, ít nhất một danh mục POS và giá; bật **Có trong POS** nếu muốn bán tại quầy.
- Sửa: mở món, cập nhật thông tin và lưu.
- Lưu trữ/ngừng kinh doanh: bỏ chọn **Đang kinh doanh**. Món được ẩn khỏi danh sách mặc định nhưng vẫn được giữ trong database.
- Tìm/lọc: dùng ô tìm kiếm theo tên, mã hoặc danh mục; chọn bộ lọc **Đang kinh doanh** / **Ngừng kinh doanh**.
- Bán thử: mở phiên tại quầy POS đã cấu hình, chọn món và hoàn tất thanh toán theo quy trình POS chuẩn của Odoo.
- Xóa: chỉ xóa bản ghi nếu Odoo cho phép và chưa bị ràng buộc bởi giao dịch; ưu tiên lưu trữ để giữ lịch sử bán hàng.
- Quyền: chỉ Manager/Admin có menu quản lý món và quyền sửa `product.template`; Cashier bán món qua POS.

### Dashboard quản lý và màn hình thu ngân

- **Quản lý quán ăn → Tổng quan** dành cho Manager và Admin. Dashboard lấy doanh thu/đơn hôm nay từ POS, số phiên POS hôm nay (kèm số phiên đang mở), số bàn có đơn đang mở, nhân viên đang làm việc, phiếu chờ, tiền mặt từ payment line Cash và chênh lệch thiếu/thừa từ phiếu đã gửi/xác nhận trong ngày; hỗ trợ lọc theo kỳ **Hôm nay / 7 ngày / 30 ngày**, hiển thị **Top 5 món bán chạy** và bấm mở chi tiết từng đơn hàng gần đây; không có số liệu mẫu.
- Dashboard hiển thị tổng tiền đơn theo `amount_total` của đơn có trạng thái đã thanh toán/hoàn tất/xuất hóa đơn trong ngày theo múi giờ người dùng; biểu đồ hiển thị doanh thu theo 24 giờ (khi chọn *Hôm nay*) hoặc theo từng ngày (khi chọn *7 ngày* / *30 ngày*). Đây không phải số tiền mặt thực thu.
- Từ dashboard có thể mở món ăn, đơn POS, báo cáo POS, bàn giao ca, hoặc quay về **màn hình POS thu ngân**.
- Cashier tiếp tục dùng dashboard POS tiêu chuẩn của Odoo để mở phiên và bán hàng. Dashboard quản lý không thay đổi hay ghi đè nghiệp vụ POS hoặc dữ liệu tài chính.
- Trong `ca sang`, nhân viên chọn Dine In để gắn đơn với bàn hoặc Takeout để bán mang đi. POS Restaurant native phân biệt bàn trống/đang có đơn; trạng thái “chờ thanh toán” riêng không được custom thêm.
- POS navbar đã được mở rộng để lấy tên nhân viên, phiên/cấu hình POS và giờ bắt đầu từ session thực tế. Bundle POS trả HTTP 200 và chứa JS/XML extension; việc hiển thị trực tiếp trong POS chưa được kiểm thử trên trình duyệt.
- Navbar POS cũng có nút **Bàn giao ca** mở các phiên đã đóng còn chờ xử lý và nút **Kết thúc ca** gọi luồng đóng phiên chuẩn `pos.closeSession()` của Odoo.
- Màn hình thanh toán POS chỉ hiển thị phương thức tiền mặt cho cấu hình nhà hàng, có nút **Đủ tiền**, 50.000đ, 100.000đ, 200.000đ, 500.000đ và tiền thừa từ đơn native. Các nút chỉ tạo/cập nhật payment line Odoo; nếu thiếu Cash method sẽ báo rõ.

## Bàn giao tiền mặt ca POS

1. Thu ngân đóng phiên bằng luồng chuẩn của POS.
2. Mở bước **Bàn giao ca** trong POS hoặc **Điểm bán hàng → Bàn giao ca** sau khi đóng. Danh sách chỉ gồm phiên đã đóng, có Cash method/journal và đối soát native hợp lệ, chưa có phiếu. Thu ngân chỉ thấy phiên của mình; quản lý xem được mọi phiên đủ điều kiện.
3. Bấm **Tạo phiếu bàn giao**. Phiên, thu ngân, ngày, tiền đầu ca, doanh thu tiền mặt và tiền dự kiến lấy từ closing-control của Odoo; thu ngân nhập **Tiền thực đếm** và ghi chú (nếu cần), lưu rồi **Gửi phiếu**.
4. Chênh lệch tự tính = thực đếm − dự kiến. Thiếu hiển thị đỏ, khớp xanh lá, thừa xanh dương.
5. Quản lý mở menu con **Phiếu bàn giao**, kiểm tra phiếu **Đã gửi** rồi bấm **Xác nhận** hoặc bấm **Trả về nháp** (nhập lý do trong popup để thu ngân sửa lại và gửi lại). Hệ thống lưu người và thời điểm gửi/trả về/xác nhận, đồng thời ghi vết tự động trong **Chatter**.
6. Phiếu có trạng thái Nháp / Đã gửi / Đã xác nhận. Sau khi gửi, nội dung bị khóa cho đến khi được xác nhận hoặc quản lý trả về nháp; sau xác nhận không thể sửa, trả về hoặc xóa. Có thể bấm **In biên bản** để xuất file PDF biên bản bàn giao ca có khung ký tên hai bên.

Tiền dự kiến lấy từ `pos.session.get_closing_control_data()` **sau khi** Odoo đóng phiên thành công; không dùng tổng doanh thu hoặc tiền thực đếm để tính số dự kiến. Phải có phiên đóng, đúng một Cash method/journal hợp lệ, statement và giá trị `default_cash_details.amount` của Odoo. Số native bằng 0 hợp lệ; thiếu hoặc cấu hình Cash mơ hồ thì phiên không đủ điều kiện.

Addon không ghi đè số tiền hoặc bút toán POS. Báo cáo phiên POS của Odoo vẫn là nguồn để xem doanh thu và đối soát. Quản lý không tạo/gửi phiếu và thu ngân không xác nhận; các quyền này cũng được kiểm tra ở phía model, không chỉ ẩn nút trên giao diện.

Không có JS/widget chọn phiên riêng trong addon trước khi sửa; `PosOpenUIButton` là widget native Odoo. Luồng mới dùng action Odoo `ir.actions.act_window` có `type` hợp lệ để mở danh sách phiên và form phiếu, tránh gọi action manager bằng kết quả RPC không phải window action.

### Phân quyền

Vào **Settings → Users & Companies → Users** và gán nhóm cho người dùng hiện có; dự án không tạo tài khoản hoặc mật khẩu mặc định.

| Vai trò | Nhóm gán |
|---|---|
| Admin | **Settings / Administration** và **Point of Sale / Administrator** |
| Manager | **Quản lý quán ăn** (`restaurant_management.group_restaurant_manager`); nhóm này bao gồm POS Administrator và quyền quản lý sản phẩm |
| Cashier | **Point of Sale / User** |

Cashier dùng POS và tạo/gửi phiếu bàn giao. Manager quản lý món, xem báo cáo, xác nhận phiếu. Inventory chỉ dành cho Admin; không gỡ module hoặc xóa dữ liệu kho.

## Các lệnh Docker thường dùng

```powershell
docker compose up -d
docker compose ps
docker compose logs -f odoo
docker compose logs -f db
docker compose restart odoo
docker compose down
```

`docker compose down` không xóa named volumes. Không dùng `docker compose down -v` nếu muốn giữ database và filestore. Sao lưu database trước khi nâng phiên bản image hoặc thay đổi dữ liệu quan trọng.

## Tài liệu bàn giao và minh chứng

So sánh Community/Enterprise, mô tả nghiệp vụ, danh sách chức năng, kết quả kiểm thử và checklist ảnh nằm trong [docs/BAO_CAO.md](docs/BAO_CAO.md).

## Tham khảo chính thức

- [Odoo Docker Official Image](https://hub.docker.com/_/odoo)
- [Odoo 20.0 – Deploying Odoo](https://www.odoo.com/documentation/20.0/administration/on_premise/deploy.html)
- [Odoo 20.0 – ORM API](https://www.odoo.com/documentation/20.0/developer/reference/backend/orm.html)
- [Odoo 20.0 – View architectures](https://www.odoo.com/documentation/20.0/developer/reference/user_interface/view_architectures.html)
