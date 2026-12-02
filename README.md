# Restaurant Management System trên Odoo Community

## Giới thiệu

Dự án học tập triển khai quản lý quán ăn bằng Odoo Community. POS dùng ứng dụng Odoo có sẵn; hai addon nhỏ chỉ bổ sung quản lý món và bàn giao tiền mặt ca. Inventory vẫn được giữ nguyên trong database nhưng không nằm trong quy trình thường ngày và menu bị ẩn với Cashier/Manager.

## Mục tiêu và chức năng

- Dùng Point of Sale để bán hàng; không phát triển nghiệp vụ kho, nhà cung cấp, nhân sự hoặc đặt hàng trực tuyến.
- Dùng `pos_restaurant` có sẵn của Odoo cho sơ đồ bàn, Dine In và Takeout; không viết lại chức năng bàn.
- Quản lý tên, mã món, danh mục POS, giá bán, mô tả và trạng thái kinh doanh.
- Tìm kiếm theo tên/mã, lọc danh mục và lọc món đang/ngừng kinh doanh.
- Ràng buộc mã món duy nhất, tên/mã/danh mục bắt buộc và giá không âm.
- Dashboard quản lý hiển thị doanh thu hôm nay, tổng đơn đã thanh toán, món đang kinh doanh, phiên POS đang mở, biểu đồ 7 ngày và đơn gần đây bằng dữ liệu Odoo.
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
│   │   │           ├── restaurant_session_info.js
│   │   │           └── restaurant_session_info.xml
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
│       ├── security/
│       │   └── ir.access.csv
│       ├── tests/
│       │   ├── __init__.py
│       │   └── test_cash_handover.py
│       └── views/
│           └── pos_cash_handover_views.xml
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

> Inventory được giữ để tránh ảnh hưởng dữ liệu/phụ thuộc hiện tại; menu kho chỉ dành cho Admin. Không phát triển module riêng cho mua hàng, công thức chế biến, nhân sự hoặc đặt bàn; bàn ăn dùng `pos_restaurant` native của Odoo.

## Trạng thái instance đã xác minh

- Database `restaurant_db` dùng locale tiếng Việt và công ty ở Việt Nam.
- Đã cài `point_of_sale`, `pos_restaurant`, `stock`, `l10n_vn`, `restaurant_management` và `pos_cash_handover`; `purchase` không cài.
- `stock`/Inventory vẫn được cài, dữ liệu được giữ nguyên; menu Inventory chỉ hiện với Admin.
- `pos_restaurant` cung cấp sơ đồ bàn và kiểu phục vụ native. Odoo auto-install thêm `pos_hr_restaurant`, `pos_self_order`, `pos_online_payment_self_order` và `spreadsheet_dashboard_pos_restaurant`; các luồng self-order/thanh toán online không được cấu hình hoặc kiểm thử.
- Addon `pos_cash_handover` bổ sung bàn giao tiền mặt và tái sử dụng nhóm POS User/Administrator.
- Addon lưu số tiền mặt dự kiến vào hai trường bổ sung của `pos.session` lúc đóng phiên; không sửa các giá trị kế toán/POS gốc.
- POS config `ca sang` (ID 2) giữ phương thức Card hiện có và được bổ sung phương thức Cash đã liên kết với journal Cash; đã bật cash control, chế độ nhà hàng, Dine In/Takeout và sơ đồ tầng gồm 6 bàn số 1–6. Bàn dùng nhãn số native của Odoo, không được định dạng tùy chỉnh thành “Bàn 01”.
- POS config `ca chieu` được giữ nguyên vì đang có phiên mở tại thời điểm cấu hình; chưa có Cash method hoặc sơ đồ nhà hàng. Dùng `ca sang` để demo cấu hình nhà hàng đã thiết lập.
- Bốn món mẫu có khả năng bán ở POS; dữ liệu tồn kho hiện có được giữ nguyên nhưng không thuộc quy trình sử dụng của dự án.
- Odoo trả HTTP 200 tại `/web/login`; dữ liệu món, quầy và tồn kho đã được xác nhận còn sau khi restart Odoo.
- Bộ test `restaurant_management` đã chạy: 4 test, 0 lỗi, 0 thất bại.
- Test bàn giao ca đã chạy bằng `TransactionCase`; các fixture POS nằm trong giao dịch test và không tạo doanh thu thực.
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

- **Quản lý quán ăn → Tổng quan** dành cho Manager và Admin. Các chỉ số lấy trực tiếp từ đơn POS đã thanh toán, sản phẩm đang hoạt động và phiên POS; không có dữ liệu mẫu tạo riêng cho dashboard.
- Dashboard hiển thị tổng tiền đơn theo `amount_total` của đơn có trạng thái đã thanh toán/hoàn tất/xuất hóa đơn trong ngày theo múi giờ người dùng; biểu đồ dùng cùng nguồn dữ liệu trong 7 ngày gần nhất. Đây không phải số tiền mặt thực thu.
- Từ dashboard có thể mở món ăn, đơn POS, báo cáo POS, bàn giao ca, hoặc quay về **màn hình POS thu ngân**.
- Cashier tiếp tục dùng dashboard POS tiêu chuẩn của Odoo để mở phiên và bán hàng. Dashboard quản lý không thay đổi hay ghi đè nghiệp vụ POS hoặc dữ liệu tài chính.
- Trong `ca sang`, nhân viên chọn Dine In để gắn đơn với bàn hoặc Takeout để bán mang đi. POS Restaurant native phân biệt bàn trống/đang có đơn; trạng thái “chờ thanh toán” riêng không được custom thêm.
- POS navbar đã được mở rộng để lấy tên nhân viên, phiên/cấu hình POS và giờ bắt đầu từ session thực tế. Bundle POS trả HTTP 200 và chứa JS/XML extension; việc hiển thị trực tiếp trong POS chưa được kiểm thử trên trình duyệt.

## Bàn giao tiền mặt ca POS

1. Thu ngân đóng phiên bằng luồng chuẩn trong POS. Addon chụp **tiền mặt dự kiến** từ dữ liệu native của POS trước khi Odoo hoàn tất phiên; đây là số tiền mặt, không phải tổng doanh thu.
2. Vào **Điểm bán hàng → Bàn giao ca**, tạo phiếu cho phiên POS đã đóng của chính thu ngân, nhập **Tiền thực đếm**, rồi chọn **Gửi phiếu**.
3. Quản lý POS mở phiếu trạng thái **Đã gửi**, kiểm tra chênh lệch và chọn **Xác nhận**.
4. Phiếu có trạng thái Nháp / Đã gửi / Đã xác nhận. Sau khi gửi, nội dung bị khóa; sau xác nhận không thể sửa hoặc xóa. Hệ thống lưu người và thời điểm gửi/xác nhận.
5. Thu ngân chỉ thấy phiếu của mình; quản lý POS thấy phiếu trong các công ty đang hoạt động. Chỉ phiên đóng bằng luồng POS chuẩn sau khi cài addon, có dữ liệu tiền mặt dự kiến, mới đủ điều kiện tạo phiếu.

Chênh lệch = tiền thực đếm − tiền mặt dự kiến. Addon không ghi đè số tiền hoặc bút toán của POS. Báo cáo phiên POS có sẵn vẫn là nguồn để xem doanh thu, số lượng đơn, tiền mặt dự kiến/thực đếm và chênh lệch; xem phiên hoặc màn hình đóng phiên POS để đối chiếu.

Với session không có phương thức tiền mặt, addon coi tiền mặt dự kiến là `0.0`; nếu có phương thức Cash nhưng Odoo không cung cấp snapshot tiền mặt thì không cho tạo phiếu. Nhánh cashless và cấu hình Cash có snapshot được kiểm tra bằng runtime assertions; chưa thực hiện đóng một phiên bán hàng thật qua POS trong lần nâng cấp này.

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
