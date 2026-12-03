# BÀI TẬP LỚN - LẬP TRÌNH WEB


**Đề tài:** Xây dựng hạ tầng máy chủ đa tên miền (Multi-domain Hosting) và tích hợp dịch vụ API RESTful bằng Docker, Nginx, Node-RED, Cloudflare Tunnel

---

## THÔNG TIN SINH VIÊN THỰC HIỆN

- **Họ và tên:** Nguyễn Hữu Doan

- **Mã sinh viên:** K235480106008

- **Lớp:** K59.KTP

- **Học phần:** Lập trình web

- **Môi trường Linux:** WSL (Windows Subsystem for Linux) - Ubuntu 22.04

- **Tên miền gốc:** huudoank59kmt.id.vn

- **Website Bài tập 1:** https://bai1.huudoank59kmt.id.vn

- **Website Bài tập 2:** https://bai2.huudoank59kmt.id.vn

- **API Bài tập 2:** https://bai2.huudoank59kmt.id.vn/api/tacke

---


# PHẦN 0: TỔNG QUAN HỆ THỐNG VÀ CẤU TRÚC DỰ ÁN

## 0.1. Mục tiêu

- Bài tập 1: Dựng môi trường Linux bằng WSL, cài Docker và Docker Compose, chạy đồng thời 5 dịch vụ (nginx, nodered, mariadb, phpmyadmin, cloudflared), cấu hình Nginx chạy độc lập 02 website tương ứng 02 tên miền phụ và đưa ra Internet bằng Cloudflare Tunnel.

- Bài tập 2: Kế thừa hạ tầng Bài tập 1, dùng Node-RED xây dựng RESTful API, dùng Nginx reverse proxy định tuyến `/api/` tới Node-RED, viết JavaScript (fetch API) ở trang web để gọi API và hiển thị dữ liệu.

## 0.2. Sơ đồ kiến trúc

```text
                       Internet (Người dùng)
                               |
                               | HTTPS
                               v
                     Cloudflare (DNS + SSL)
                               |
                               | Cloudflare Tunnel (kết nối đi ra từ máy chủ)
                               v
 +---------------------- WSL Ubuntu 22.04 + Docker ----------------------+
 |                                                                       |
 |   cloudflared  ------------------>  nginx:80                          |
 |                                     |                                 |
 |        bai1.huudoank59kmt.id.vn --> | root /html/bai1  (Website 1)    |
 |        bai2.huudoank59kmt.id.vn --> | root /html/bai2  (Website 2)    |
 |                                     |                                 |
 |                      location /api/ | proxy_pass                      |
 |                                     v                                 |
 |                              nodered:1880  (RESTful API)              |
 |                                                                       |
 |   mariadb:3306  <----------  phpmyadmin:80 (quản trị CSDL)            |
 +-----------------------------------------------------------------------+
```

## 0.3. Cấu trúc thư mục dự án

```text
BTL_Web_NguyenHuuDoan/
├── docker-compose.yml
├── nginx/
│   ├── conf.d/
│   │   └── default.conf
│   └── html/
│       ├── bai1/
│       │   └── index.html
│       └── bai2/
│           └── index.html
├── nodered/
│   └── flows_tacke.json
├── images/
│   └── (các ảnh minh chứng)
└── README.md
```

## 0.4. Danh sách dịch vụ

- **nginx:** Web server, reverse proxy, chạy 02 virtual host.

- **nodered:** Backend API (Node-RED) lắng nghe cổng 1880.

- **mariadb:** Hệ quản trị cơ sở dữ liệu MariaDB.

- **phpmyadmin:** Giao diện web quản trị MariaDB.

- **cloudflared:** Cloudflare Tunnel, đưa dịch vụ ra Internet bằng tên miền thật mà không cần mở cổng router.

---

# BÀI TẬP 1: XÂY DỰNG HẠ TẦNG MÁY CHỦ VÀ TRIỂN KHAI ĐA TÊN MIỀN (MULTI-DOMAIN HOSTING)

---

## BƯỚC 1: THIẾT LẬP MÔI TRƯỜNG HỆ ĐIỀU HÀNH LINUX BẰNG WSL

### 1.1. Bật tính năng WSL và Virtual Machine Platform trên Windows

Mở **Start**, gõ `Turn Windows features on or off` (Bật hoặc tắt các tính năng của Windows), tích chọn hai mục:

- Virtual Machine Platform

- Windows Subsystem for Linux

Bấm **OK** và khởi động lại máy khi được yêu cầu.

<img width="1917" height="1078" alt="image" src="images/image_001.png" />

Bật tính năng Windows Subsystem for Linux và Virtual Machine Platform

### 1.2. Kiểm tra ảo hóa đã được bật

Mở **Task Manager** → thẻ **Performance** → **CPU**, kiểm tra dòng **Virtualization: Enabled**.

<img width="1917" height="1078" alt="image" src="images/image_002.png" />

Kiểm tra ảo hóa Virtualization Enabled trong Task Manager

### 1.3. Cài đặt WSL và Ubuntu 22.04

Mở **PowerShell bằng quyền Administrator** và chạy các lệnh:

```powershell
wsl --update
wsl --set-default-version 2
wsl --list --online
wsl --install -d Ubuntu-22.04
```

<img width="1917" height="1078" alt="image" src="images/image_003.png" />

Cài đặt WSL và Ubuntu 22.04

### 1.4. Tạo tài khoản người dùng Ubuntu

Sau khi cài xong, Ubuntu tự mở cửa sổ terminal và yêu cầu tạo tài khoản. Nhập tên người dùng và mật khẩu (`doan`).

<img width="1917" height="1078" alt="image" src="images/image_004.png" />

Tạo tài khoản người dùng cho Ubuntu trên WSL

### 1.5. Kiểm tra phiên bản WSL

Trong PowerShell:

```powershell
wsl -l -v
```


<img width="1917" height="1078" alt="image" src="images/image_005.png" />


Kiểm tra phiên bản hệ điều hành Ubuntu

### 1.6. Bật systemd cho WSL (để Docker chạy như dịch vụ)

Trong Ubuntu, mở tệp cấu hình:

```bash
sudo nano /etc/wsl.conf
```

Đảm bảo nội dung có:

```ini
[boot]
systemd=true
```

Lưu tệp (`Ctrl + O`, `Enter`, `Ctrl + X`), sau đó mở PowerShell và khởi động lại WSL:

```powershell
wsl --shutdown
```

Mở lại Ubuntu và kiểm tra:

```bash
systemctl is-system-running
```
<img width="1917" height="1078" alt="image" src="images/image_006.png" />

Cấu hình systemd trong tệp wsl.conf

### 1.7. Cập nhật hệ thống Ubuntu

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg lsb-release git nano
```
<img width="1917" height="1078" alt="image" src="images/image_007.png" />

Cập nhật hệ thống Ubuntu bằng apt update và apt upgrade

---

## BƯỚC 2: CÀI ĐẶT DOCKER VÀ DOCKER COMPOSE

### 2.1. Thêm khóa GPG và kho phần mềm chính thức của Docker

```bash
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```
<img width="1917" height="1078" alt="image" src="images/image_008.png" />

Thêm kho phần mềm chính thức của Docker

### 2.2. Cài đặt Docker Engine, Docker CLI và Docker Compose plugin

```bash
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```
<img width="1917" height="1078" alt="image" src="images/image_009.png" />

Cài đặt Docker Engine và Docker Compose

### 2.3. Khởi động Docker và cho phép chạy không cần sudo

```bash
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER
newgrp docker
```

Nếu `systemctl` không hoạt động, có thể khởi động bằng lệnh:

```bash
sudo service docker start
```
<img width="1917" height="1078" alt="image" src="images/image_010.png" />

Khởi động dịch vụ Docker và thêm người dùng vào nhóm docker

### 2.4. Kiểm tra phiên bản và chạy thử container

```bash
docker --version
docker compose version
docker run hello-world
```

<img width="1917" height="1078" alt="image" src="images/image_011.png" />

Kiểm tra phiên bản Docker và Docker Compose và chạy container hello-world thành công

---

## BƯỚC 3: TẠO THƯ MỤC DỰ ÁN

Thư mục gốc làm việc đặt tên theo họ tên sinh viên: `BTL_Web_NguyenHuuDoan`.

```bash
cd ~
mkdir -p BTL_Web_NguyenHuuDoan
cd BTL_Web_NguyenHuuDoan
mkdir -p nginx/conf.d nginx/html/bai1 nginx/html/bai2 nodered images
```

Kiểm tra cấu trúc thư mục:

```bash
sudo apt install -y tree
tree
pwd
```

<img width="1917" height="1078" alt="image" src="images/image_012.png" />

Tạo thư mục dự án BTL_Web_NguyenHuuDoan và cấu trúc thư mục

---

## BƯỚC 4: CẤU HÌNH TÊN MIỀN TRÊN CLOUDFLARE

### 4.1. Thêm tên miền vào Cloudflare

Đăng nhập https://dash.cloudflare.com → **Add a domain** → nhập `huudoank59kmt.id.vn` → chọn gói **Free**.

<img width="1917" height="1078" alt="image" src="images/image_013.png" />

Thêm tên miền huudoank59kmt.id.vn vào Cloudflare

### 4.2. Đổi Nameserver tại nhà cung cấp tên miền

Cloudflare cung cấp hai nameserver (ví dụ `xxx.ns.cloudflare.com`). Đăng nhập trang quản lý tên miền .id.vn, vào mục quản lý **Nameserver** và thay bằng hai nameserver của Cloudflare.

<img width="1917" height="1078" alt="image" src="images/image_014.png" />

Nameserver do Cloudflare cung cấp

<img width="1917" height="1078" alt="image" src="images/image_015.png" />

Đổi nameserver tại nhà cung cấp tên miền id.vn

### 4.3. Kiểm tra tên miền đã Active

Quay lại Cloudflare bấm **Check nameservers now**, chờ trạng thái chuyển sang **Active**.

<img width="1917" height="1078" alt="image" src="images/image_016.png" />

Tên miền ở trạng thái Active trên Cloudflare

---

## BƯỚC 5: TẠO CLOUDFLARE TUNNEL VÀ KHAI BÁO TÊN MIỀN PHỤ

### 5.1. Tạo Tunnel

Trên Cloudflare vào **Zero Trust** → **Networks** → **Tunnels** → **Create a tunnel** → chọn **Cloudflared** → đặt tên tunnel: `btl-web-nguyenhuudoan` → **Save tunnel**.

<img width="1917" height="1078" alt="image" src="images/image_017.png" />

Truy cập chọn Tunnels

<img width="1917" height="1078" alt="image" src="images/image_018.png" />

Tạo Tunnel mới loại Cloudflared

### 5.2. Lấy Token của Tunnel

Ở bước **Install and run connectors**, chọn môi trường **Docker**. Cloudflare hiển thị lệnh dạng:

```bash
docker run cloudflare/cloudflared:latest tunnel --no-autoupdate run --token <TUNNEL_TOKEN>
```

<img width="1917" height="1078" alt="image" src="images/image_019.png" />

Màn hình lấy token Tunnel với môi trường Docker

### 5.3. Lưu token vào biến môi trường của phiên terminal 

Token được nạp vào biến môi trường của shell, tệp `docker-compose.yml` chỉ tham chiếu `${TUNNEL_TOKEN}`:

```bash
export TUNNEL_TOKEN="eyJhIjoiYzgzMDA2N2M2YThlNmY0OTliMDY1NDJkNDViOGY3M2MiLCJ0IjoiZjI1NGViZTktOTJjYi00Zjc2LTkyYWItYmU3MjIyNjQ2MzlmIiwicyI6Ill6TXdPREZsWW1ZdFlUTTRNQzAwWldVekxXSXpaRGd0TkdKbU0yWmpOV0U1TURWbSJ9"
echo ${#TUNNEL_TOKEN}
```

Để token không mất khi mở lại terminal, ghi vào `~/.bashrc`:

```bash
echo 'export TUNNEL_TOKEN="eyJhIjoiYzgzMDA2N2M2YThlNmY0OTliMDY1NDJkNDViOGY3M2MiLCJ0IjoiZjI1NGViZTktOTJjYi00Zjc2LTkyYWItYmU3MjIyNjQ2MzlmIiwicyI6Ill6TXdPREZsWW1ZdFlUTTRNQzAwWldVekxXSXpaRGd0TkdKbU0yWmpOV0U1TURWbSJ9"' >> ~/.bashrc
source ~/.bashrc
```

<img width="1917" height="1078" alt="image" src="images/image_020.png" />

Nạp token Tunnel vào biến môi trường

### 5.4. Khai báo Public Hostname cho Website 1

Trong tunnel vừa tạo, mở thẻ **Public Hostname** → **Add a public hostname**:

- **Subdomain:** `bai1`

- **Domain:** `huudoank59kmt.id.vn`

- **Type:** `HTTP`

- **URL:** `nginx:80`

Bấm **Save hostname**.

<img width="1917" height="1078" alt="image" src="images/image_021.png" />

Khai báo Public Hostname bai1 trỏ về nginx:80

### 5.5. Khai báo Public Hostname cho Website 2

Tiếp tục **Add a public hostname**:

- **Subdomain:** `bai2`

- **Domain:** `huudoank59kmt.id.vn`

- **Type:** `HTTP`

- **URL:** `nginx:80`

Bấm **Save hostname**.

<img width="1917" height="1078" alt="image" src="images/image_022.png" />

Khai báo Public Hostname bai2 trỏ về nginx:80

### 5.6. Danh sách Public Hostname của Tunnel

<img width="1917" height="1078" alt="image" src="images/image_023.png" />

Danh sách Public Hostname của Tunnel


---

## BƯỚC 6: VIẾT TỆP docker-compose.yml

Tạo tệp trong thư mục gốc dự án:

```bash
cd ~/BTL_Web_NguyenHuuDoan
nano docker-compose.yml
```

Nội dung:

```yaml
services:
  nginx:
    image: nginx:alpine
    container_name: nginx
    restart: unless-stopped
    ports:
      - "80:80"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./nginx/html:/usr/share/nginx/html:ro
    depends_on:
      - nodered
    networks:
      - btl-net

  nodered:
    image: nodered/node-red:latest
    container_name: nodered
    restart: unless-stopped
    environment:
      - TZ=Asia/Ho_Chi_Minh
    ports:
      - "1880:1880"
    volumes:
      - nodered_data:/data
    networks:
      - btl-net

  mariadb:
    image: mariadb:10.11
    container_name: mariadb
    restart: unless-stopped
    environment:
      - MARIADB_ROOT_PASSWORD=Doan@K59KTP
      - MARIADB_DATABASE=btl_web
      - MARIADB_USER=doan
      - MARIADB_PASSWORD=Doan@123456
      - TZ=Asia/Ho_Chi_Minh
    volumes:
      - mariadb_data:/var/lib/mysql
    networks:
      - btl-net

  phpmyadmin:
    image: phpmyadmin:latest
    container_name: phpmyadmin
    restart: unless-stopped
    environment:
      - PMA_HOST=mariadb
      - PMA_PORT=3306
    ports:
      - "8080:80"
    depends_on:
      - mariadb
    networks:
      - btl-net

  cloudflared:
    image: cloudflare/cloudflared:latest
    container_name: cloudflared
    restart: unless-stopped
    command: tunnel --no-autoupdate run --token ${TUNNEL_TOKEN}
    depends_on:
      - nginx
    networks:
      - btl-net

networks:
  btl-net:
    driver: bridge

volumes:
  nodered_data:
  mariadb_data:
```

Giải thích nhanh:

- `nginx` công khai cổng 80, mount cấu hình `conf.d` và thư mục website `html` ở chế độ chỉ đọc.

- `nodered` công khai cổng 1880 và lưu dữ liệu trong volume `nodered_data`.

- `mariadb` lưu dữ liệu trong volume `mariadb_data`, không công khai cổng ra ngoài.

- `phpmyadmin` kết nối tới host `mariadb`, truy cập qua cổng 8080.

- `cloudflared` chạy Tunnel bằng token lấy từ biến môi trường `TUNNEL_TOKEN`.

- Tất cả cùng mạng `btl-net` nên gọi nhau bằng tên dịch vụ (ví dụ `nginx`, `nodered`, `mariadb`).

<img width="1917" height="1078" alt="image" src="images/image_024.png" />

Nội dung tệp docker-compose.yml

Kiểm tra cú pháp tệp:

```bash
docker compose config --quiet && echo "docker-compose.yml hop le"
```

<img width="1917" height="1078" alt="image" src="images/image_025.png" />

Kiểm tra cú pháp docker-compose.yml hợp lệ

---

## BƯỚC 7: CẤU HÌNH NGINX VIRTUAL HOST CHO 02 WEBSITE

Tạo tệp cấu hình:

```bash
nano nginx/conf.d/default.conf
```

Nội dung (phiên bản dùng cho Bài tập 1, mỗi tên miền một server block riêng):

```nginx
# Website 1: bai1.huudoank59kmt.id.vn
server {
    listen 80 default_server;
    server_name bai1.huudoank59kmt.id.vn;

    root /usr/share/nginx/html/bai1;
    index index.html;

    access_log /var/log/nginx/bai1.access.log;
    error_log  /var/log/nginx/bai1.error.log;

    location / {
        try_files $uri $uri/ =404;
    }
}

# Website 2: bai2.huudoank59kmt.id.vn
server {
    listen 80;
    server_name bai2.huudoank59kmt.id.vn;

    root /usr/share/nginx/html/bai2;
    index index.html;

    access_log /var/log/nginx/bai2.access.log;
    error_log  /var/log/nginx/bai2.error.log;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

Giải thích:

- Nginx phân biệt website dựa vào `server_name` (trường Host trong yêu cầu HTTP).

- Mỗi website có thư mục gốc `root` riêng nên hai website hoạt động độc lập.

<img width="1917" height="1078" alt="image" src="images/image_026.png" />

Nội dung tệp cấu hình Nginx default.conf cho 02 virtual host

---

## BƯỚC 8: VIẾT MÃ NGUỒN 02 WEBSITE

### 8.1. Website 1 - bai1.huudoank59kmt.id.vn

```bash
nano nginx/html/bai1/index.html
```

```html
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>BTL Lập trình web - Website 1</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Segoe UI", Arial, sans-serif;
      background: linear-gradient(135deg, #1e3c72, #2a5298);
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #1f2937;
    }
    .card {
      background: #ffffff;
      width: 92%;
      max-width: 640px;
      padding: 32px;
      border-radius: 16px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.3);
    }
    h1 { font-size: 24px; color: #1e3c72; margin-bottom: 4px; }
    h2 { font-size: 16px; font-weight: 500; color: #6b7280; margin-bottom: 20px; }
    .info p { padding: 8px 0; border-bottom: 1px dashed #d1d5db; }
    .info b { display: inline-block; width: 140px; color: #374151; }
    .tag {
      display: inline-block;
      margin-top: 20px;
      padding: 6px 14px;
      background: #dbeafe;
      color: #1d4ed8;
      border-radius: 999px;
      font-size: 14px;
    }
    a { color: #1d4ed8; }
    footer { margin-top: 20px; font-size: 13px; color: #6b7280; }
  </style>
</head>
<body>
  <div class="card">
    <h1>BÀI TẬP LỚN - BÀI TẬP 1</h1>
    <h2>Website 1: Multi-domain Hosting với Docker, Nginx và Cloudflare Tunnel</h2>

    <div class="info">
      <p><b>Họ và tên:</b> Nguyễn Hữu Doan</p>
      <p><b>Mã sinh viên:</b> K235480106008</p>
      <p><b>Lớp:</b> K59.KTP</p>
      <p><b>Học phần:</b> Lập trình web</p>
      <p><b>Tên miền:</b> bai1.huudoank59kmt.id.vn</p>
    </div>

    <span class="tag">Chạy trên WSL + Docker + Nginx</span>

    <footer>
      Xem Website 2 tại:
      <a href="https://bai2.huudoank59kmt.id.vn">bai2.huudoank59kmt.id.vn</a>
    </footer>
  </div>
</body>
</html>
```
<img width="1917" height="1078" alt="image" src="images/image_027.png" />

Mã nguồn trang index.html của Website 1

### 8.2. Website 2 - bai2.huudoank59kmt.id.vn (bản dùng cho Bài tập 1)

Ở Bài tập 1, Website 2 là trang tĩnh hiển thị thông tin sinh viên. 

```bash
nano nginx/html/bai2/index.html
```

```html
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>BTL Lập trình web - Website 2</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Segoe UI", Arial, sans-serif;
      background: linear-gradient(135deg, #134e4a, #0f766e);
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #1f2937;
    }
    .card {
      background: #ffffff;
      width: 92%;
      max-width: 640px;
      padding: 32px;
      border-radius: 16px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.3);
    }
    h1 { font-size: 24px; color: #0f766e; margin-bottom: 4px; }
    h2 { font-size: 16px; font-weight: 500; color: #6b7280; margin-bottom: 20px; }
    .info p { padding: 8px 0; border-bottom: 1px dashed #d1d5db; }
    .info b { display: inline-block; width: 140px; color: #374151; }
    .tag {
      display: inline-block;
      margin-top: 20px;
      padding: 6px 14px;
      background: #ccfbf1;
      color: #0f766e;
      border-radius: 999px;
      font-size: 14px;
    }
  </style>
</head>
<body>
  <div class="card">
    <h1>BÀI TẬP LỚN - BÀI TẬP 1</h1>
    <h2>Website 2: Virtual Host thứ hai trên cùng một máy chủ</h2>

    <div class="info">
      <p><b>Họ và tên:</b> Nguyễn Hữu Doan</p>
      <p><b>Mã sinh viên:</b> K235480106008</p>
      <p><b>Lớp:</b> K59.KTP</p>
      <p><b>Học phần:</b> Lập trình web</p>
      <p><b>Tên miền:</b> bai2.huudoank59kmt.id.vn</p>
    </div>

    <span class="tag">Nginx Virtual Host độc lập</span>
  </div>
</body>
</html>
```

<img width="1917" height="1078" alt="image" src="images/image_028.png" />

Mã nguồn trang index.html của Website 2

### 8.3. Kiểm tra cây thư mục sau khi viết xong

```bash
tree -L 4
```

<img width="1917" height="1078" alt="image" src="images/image_029.png" />

Cây thư mục dự án sau khi viết mã nguồn hai website

---

## BƯỚC 9: KHỞI CHẠY TOÀN BỘ HỆ THỐNG BẰNG DOCKER COMPOSE

### 9.1. Kiểm tra biến môi trường token

```bash
echo ${#TUNNEL_TOKEN}
```

Kết quả phải là một số lớn hơn 0 (độ dài token).

### 9.2. Tải ảnh các dịch vụ

```bash
docker compose pull
```
<img width="1917" height="1078" alt="image" src="images/image_030.png" />

Tải các image Docker về máy bằng docker compose pull

### 9.3. Khởi chạy các dịch vụ

```bash
docker compose up -d
```
<img width="1917" height="1078" alt="image" src="images/image_031.png" />

Khởi chạy 5 dịch vụ bằng docker compose up -d

### 9.4. Kiểm tra trạng thái container

```bash
docker compose ps
docker ps
```

Cả 5 container `nginx`, `nodered`, `mariadb`, `phpmyadmin`, `cloudflared` phải ở trạng thái `Up`.

<img width="1917" height="1078" alt="image" src="images/image_032.png" />

Trạng thái 5 container đang chạy

### 9.5. Kiểm tra log của Cloudflare Tunnel

```bash
docker logs cloudflared --tail 30
```

Log hiển thị dòng `Registered tunnel connection` nghĩa là Tunnel đã kết nối thành công.

<img width="1917" height="1078" alt="image" src="images/image_033.png" />

Log cloudflared báo Registered tunnel connection

### 9.6. Kiểm tra cấu hình Nginx

```bash
docker exec nginx nginx -t
docker logs nginx --tail 20
```

<img width="1917" height="1078" alt="image" src="images/image_034.png" />

Kiểm tra cú pháp cấu hình Nginx bằng nginx -t


---

## BƯỚC 10: KIỂM TRA TỪNG DỊCH VỤ

### 10.1. Kiểm tra Nginx cục bộ

```bash
curl -I -H "Host: bai1.huudoank59kmt.id.vn" http://localhost
curl -I -H "Host: bai2.huudoank59kmt.id.vn" http://localhost
```

<img width="1917" height="1078" alt="image" src="images/image_035.png" />

Kiểm tra Nginx bằng curl với hai Host khác nhau

### 10.2. Kiểm tra Node-RED

Mở trình duyệt trên Windows, truy cập: `http://localhost:1880`

<img width="1916" height="1078" alt="image" src="images/image_036.png" />

Giao diện Node-RED chạy ở cổng 1880

### 10.3. Kiểm tra phpMyAdmin

Truy cập: `http://localhost:8080`, đăng nhập với:

- **Máy chủ:** mariadb

- **Tên người dùng:** root

- **Mật khẩu:** Doan@K59KTP

<img width="1916" height="1078" alt="image" src="images/image_037.png" />

Trang đăng nhập phpMyAdmin

<img width="1917" height="1078" alt="image" src="images/image_038.png" />

Giao diện phpMyAdmin kết nối MariaDB thành công

### 10.4. Kiểm tra MariaDB bằng dòng lệnh

```bash
docker exec -it mariadb mariadb -uroot -p"Doan@K59KTP" -e "SHOW DATABASES;"
```

<img width="1917" height="1078" alt="image" src="images/image_039.png" />

Kiểm tra MariaDB bằng lệnh SHOW DATABASES

---

## BƯỚC 11: TRUY CẬP 02 WEBSITE QUA TÊN MIỀN THẬT

### 11.1. Website 1

Truy cập `https://bai1.huudoank59kmt.id.vn` từ trình duyệt.

<img width="1917" height="1078" alt="image" src="images/image_040.png" />

Website 1 truy cập qua tên miền bai1.huudoank59kmt.id.vn

### 11.2. Website 2

Truy cập `https://bai2.huudoank59kmt.id.vn` từ trình duyệt.

<img width="1917" height="1078" alt="image" src="images/image_041.png" />

Website 2 truy cập qua tên miền bai2.huudoank59kmt.id.vn

### 11.3. Truy cập từ thiết bị khác (điện thoại, dùng mạng 4G)

Mở hai tên miền trên điện thoại dùng dữ liệu di động để chứng minh website đã được công khai ra Internet.

---

## TỔNG KẾT VÀ BÀI HỌC KINH NGHIỆM - BÀI TẬP 1

### Kết quả đạt được

- Dựng thành công môi trường Linux Ubuntu 22.04 trên WSL 2.

- Cài đặt và cấu hình hoàn chỉnh Docker, Docker Compose.

- Chạy đồng thời 5 dịch vụ nginx, nodered, mariadb, phpmyadmin, cloudflared bằng một tệp `docker-compose.yml`.

- Vận hành độc lập 02 website tương ứng 02 tên miền phụ `bai1` và `bai2` bằng Nginx virtual host.

- Đưa hệ thống ra Internet bằng Cloudflare Tunnel với tên miền thật và HTTPS tự động.

### Các lỗi kỹ thuật gặp phải và cách khắc phục

- **Lỗi `Cannot connect to the Docker daemon`:** Dịch vụ Docker chưa chạy trong WSL. Khắc phục: bật `systemd=true` trong `/etc/wsl.conf`, chạy `wsl --shutdown`, mở lại Ubuntu và dùng `sudo systemctl start docker` (hoặc `sudo service docker start`).

- **Lỗi `permission denied while trying to connect to the Docker daemon socket`:** Người dùng chưa thuộc nhóm `docker`. Khắc phục: `sudo usermod -aG docker $USER` rồi `newgrp docker` hoặc đăng nhập lại.

- **Cảnh báo `The "TUNNEL_TOKEN" variable is not set` và container cloudflared thoát liên tục:** Biến môi trường chưa được nạp trong phiên terminal hiện tại. Khắc phục: chạy `export TUNNEL_TOKEN=...` hoặc ghi vào `~/.bashrc` rồi `source ~/.bashrc` và chạy lại `docker compose up -d`.

- **Cổng 80 bị chiếm (`port is already allocated`):** Có dịch vụ khác trên Windows (IIS hoặc ứng dụng khác) đang dùng cổng 80. Khắc phục: tắt dịch vụ đang chiếm cổng hoặc kiểm tra bằng `sudo ss -tulpn | grep :80`.

- **Cloudflare báo lỗi 1033 hoặc 502 khi truy cập tên miền:** Tunnel chưa kết nối hoặc URL dịch vụ khai báo sai. Khắc phục: kiểm tra `docker logs cloudflared`, xác nhận Public Hostname dùng Type `HTTP` và URL `nginx:80` (dùng tên container, không dùng `localhost`).

- **Trang hiển thị sai website (luôn ra Website 1):** `server_name` không khớp với tên miền truy cập nên Nginx dùng `default_server`. Khắc phục: sửa lại `server_name` đúng tên miền và `nginx -s reload`.

- **phpMyAdmin báo không kết nối được máy chủ:** Điền sai host. Khắc phục: nhập host là `mariadb` (tên dịch vụ trong mạng Docker), không dùng `localhost`.

### Bài học rút ra

- Docker Compose cho phép mô tả toàn bộ hạ tầng bằng một tệp, dễ tái tạo và dễ chia sẻ.

- Các container cùng mạng Docker gọi nhau bằng tên dịch vụ, không cần biết địa chỉ IP.

- Cloudflare Tunnel giúp công khai dịch vụ chạy trong WSL ra Internet mà không cần mở cổng router, không cần IP tĩnh, đồng thời có HTTPS miễn phí.

- Token Tunnel và mật khẩu là thông tin nhạy cảm, cần tránh đưa trực tiếp lên kho mã nguồn công khai; giải pháp dùng biến môi trường của shell giúp tệp cấu hình an toàn khi đẩy lên GitHub.

- Nginx phân biệt website theo `server_name`, một máy chủ có thể phục vụ nhiều website độc lập.

---

# BÀI TẬP 2: XÂY DỰNG VÀ TÍCH HỢP DỊCH VỤ API 

---

## BƯỚC 1: KIỂM TRA HẠ TẦNG KẾ THỪA TỪ BÀI TẬP 1

Bài tập 2 dùng lại toàn bộ hạ tầng đã dựng ở Bài tập 1. Trước khi bắt đầu, kiểm tra các container vẫn đang chạy.

```bash
cd ~/BTL_Web_NguyenHuuDoan
docker compose ps
```

<img width="1916" height="1078" alt="image" src="images/image_042.png" />

Kiểm tra các container kế thừa từ Bài tập 1 vẫn hoạt động

---

## BƯỚC 2: TRUY CẬP GIAO DIỆN NODE-RED

Mở trình duyệt, truy cập `http://localhost:1880`. Giao diện soạn thảo flow của Node-RED hiển thị với một tab **Flow 1** mặc định.

<img width="1916" height="1078" alt="image" src="images/image_043.png" />

Giao diện soạn thảo flow Node-RED

---

## BƯỚC 3: XÂY DỰNG FLOW API

Flow gồm 3 node nối tiếp nhau: **http in** → **function** → **http response**.

### 3.1. Tạo tab Flow mới

Bấm dấu **+** ở thanh tab để thêm flow mới, nhấp đúp vào tab, đặt tên `API tacke`.

Tạo tab flow mới có tên API tacke

### 3.2. Thêm node http in

Kéo node **http in** (nhóm *network*) vào vùng làm việc, nhấp đúp để cấu hình:

- **Method:** `GET`

- **URL:** `/api/tacke`

- **Name:** `GET /api/tacke`

Bấm **Done**.

<img width="1910" height="1078" alt="image" src="images/image_044.png" />

Cấu hình node http in với method GET và URL /api/tacke

### 3.3. Thêm node function

Kéo node **function** (nhóm *function*) vào vùng làm việc, nhấp đúp để cấu hình:

- **Name:** `Xử lý danh sách sinh viên`

- Thẻ **On Message**: dán mã

<img width="1917" height="1078" alt="image" src="images/image_045.png" />

Kéo node function vào vùng làm việc và viết code

### 3.4. Thêm node http response

Kéo node **http response** (nhóm *network*) vào vùng làm việc, nhấp đúp để cấu hình:

- **Name:** `Trả JSON`

- **Status code:** để trống (dùng `msg.statusCode` từ node function)


<img width="1917" height="1078" alt="image" src="images/image_046.png" />

Cấu hình node http response trả về JSON

### 3.5. Nối dây các node

Nối đầu ra của **http in** vào đầu vào của **function**, nối đầu ra của **function** vào đầu vào của **http response**.

<img width="1917" height="1078" alt="image" src="images/image_047.png" />

Flow hoàn chỉnh gồm http in, function và http response

---

## BƯỚC 4: THIẾT KẾ THUẬT TOÁN XỬ LÝ DỮ LIỆU CHO API

### 4.1. Mô tả thuật toán do sinh viên tự thiết kế

API `GET /api/tacke` thực hiện các bước:

- Bước 1: Khởi tạo danh sách sinh viên gồm `name` và `money` (số tiền).

- Bước 2: Đọc tham số truy vấn `min` (lọc sinh viên có `money` lớn hơn hoặc bằng `min`) và `sort` (`asc` tăng dần hoặc `desc` giảm dần, mặc định `desc`).

- Bước 3: Sắp xếp danh sách bằng thuật toán **Selection Sort** do sinh viên tự cài đặt (không dùng hàm `sort` có sẵn).

- Bước 4: Tính thống kê: số lượng, tổng tiền, trung bình, lớn nhất, nhỏ nhất.

- Bước 5: Xếp loại từng sinh viên: `Trên trung bình` nếu `money` lớn hơn hoặc bằng mức trung bình, ngược lại `Dưới trung bình`; gắn số thứ tự `stt`.

- Bước 6: Trả JSON gồm `ok`, `msg`, `dssv` và `thongke`. Nếu không có dữ liệu phù hợp trả `ok = 0`.

### 4.2. Mã nguồn node function

Dán đoạn mã sau vào thẻ **On Message** của node function:

```javascript
var data = [
  { name: 'Nguyễn Hữu Doan', money: 1500000 },
  { name: 'Trần Văn An', money: 850000 },
  { name: 'Lê Thị Bình', money: 2300000 },
  { name: 'Phạm Quốc Cường', money: 430000 },
  { name: 'Hoàng Minh Dũng', money: 1200000 },
  { name: 'Vũ Thị Hoa', money: 980000 }
];

var q = msg.req.query || {};
var order = (q.sort === 'asc') ? 'asc' : 'desc';
var min = parseInt(q.min, 10) || 0;

var ds = data.filter(function (s) { return s.money >= min; });

if (ds.length === 0) {
  msg.statusCode = 200;
  msg.payload = { ok: 0, msg: 'không có sinh viên phù hợp', dssv: [] };
  return msg;
}

// Selection Sort tự cài đặt
for (var i = 0; i < ds.length - 1; i++) {
  var k = i;
  for (var j = i + 1; j < ds.length; j++) {
    var better = (order === 'asc')
      ? (ds[j].money < ds[k].money)
      : (ds[j].money > ds[k].money);
    if (better) { k = j; }
  }
  if (k !== i) {
    var t = ds[i];
    ds[i] = ds[k];
    ds[k] = t;
  }
}

var tong = 0, max = ds[0].money, minV = ds[0].money;
ds.forEach(function (s) {
  tong += s.money;
  if (s.money > max) { max = s.money; }
  if (s.money < minV) { minV = s.money; }
});
var tb = Math.round(tong / ds.length);

var kq = ds.map(function (s, idx) {
  return {
    stt: idx + 1,
    name: s.name,
    money: s.money,
    loai: (s.money >= tb) ? 'Trên trung bình' : 'Dưới trung bình'
  };
});

msg.statusCode = 200;
msg.payload = {
  ok: 1,
  msg: 'thành công',
  dssv: kq,
  thongke: { soluong: kq.length, tong: tong, trungbinh: tb, max: max, min: minV }
};
return msg;
```

---

## BƯỚC 5: DEPLOY VÀ KIỂM THỬ API TRỰC TIẾP TẠI NODE-RED

### 5.1. Deploy flow

Bấm nút **Deploy** màu đỏ ở góc trên bên phải của Node-RED.

### 5.2. Gọi thử API bằng trình duyệt

Truy cập `http://localhost:1880/api/tacke`.

<img width="1917" height="1078" alt="image" src="images/image_048.png" />

Kết quả JSON của API khi gọi trực tiếp cổng 1880

### 5.3. Gọi thử API bằng curl và các tham số

```bash
curl -s http://localhost:1880/api/tacke
curl -s "http://localhost:1880/api/tacke?sort=asc"
curl -s "http://localhost:1880/api/tacke?min=1000000"
curl -s "http://localhost:1880/api/tacke?min=999999999"
```

<img width="1917" height="1078" alt="image" src="images/image_049.png" />

Kiểm thử API bằng curl với các tham số sort và min

### 5.4. Dạng JSON phản hồi

```json
{
  "ok": 1,
  "msg": "thành công",
  "dssv": [
    { "stt": 1, "name": "Lê Thị Bình", "money": 2300000, "loai": "Trên trung bình" },
    { "stt": 2, "name": "Nguyễn Hữu Doan", "money": 1500000, "loai": "Trên trung bình" },
    { "stt": 3, "name": "Hoàng Minh Dũng", "money": 1200000, "loai": "Trên trung bình" },
    { "stt": 4, "name": "Vũ Thị Hoa", "money": 980000, "loai": "Dưới trung bình" },
    { "stt": 5, "name": "Trần Văn An", "money": 850000, "loai": "Dưới trung bình" },
    { "stt": 6, "name": "Phạm Quốc Cường", "money": 430000, "loai": "Dưới trung bình" }
  ],
  "thongke": {
    "soluong": 6,
    "tong": 7260000,
    "trungbinh": 1210000,
    "max": 2300000,
    "min": 430000
  }
}
```

---

## BƯỚC 6: XUẤT FLOW VÀ LƯU VÀO THƯ MỤC DỰ ÁN

Để flow được lưu cùng mã nguồn trên GitHub, xuất flow ra tệp JSON.

### 6.1. Xuất flow từ Node-RED

Vào menu **☰** → **Export** → chọn **current flow** → định dạng **JSON** → **Copy to clipboard**.


### 6.2. Lưu thành tệp trong dự án

```bash
cd ~/BTL_Web_NguyenHuuDoan
nano nodered/flows_tacke.json
```

Dán nội dung đã xuất (hoặc dùng nội dung mẫu bên dưới, có thể nhập lại bằng **Import** trong Node-RED):

```json
[
  {
    "id": "f1a2b3c4d5e6f701",
    "type": "tab",
    "label": "API tacke",
    "disabled": false,
    "info": ""
  },
  {
    "id": "a1b2c3d4e5f60001",
    "type": "http in",
    "z": "f1a2b3c4d5e6f701",
    "name": "GET /api/tacke",
    "url": "/api/tacke",
    "method": "get",
    "upload": false,
    "swaggerDoc": "",
    "x": 150,
    "y": 100,
    "wires": [["a1b2c3d4e5f60002"]]
  },
  {
    "id": "a1b2c3d4e5f60002",
    "type": "function",
    "z": "f1a2b3c4d5e6f701",
    "name": "Xử lý danh sách sinh viên",
    "func": "var data=[{name:'Nguyễn Hữu Doan',money:1500000},{name:'Trần Văn An',money:850000},{name:'Lê Thị Bình',money:2300000},{name:'Phạm Quốc Cường',money:430000},{name:'Hoàng Minh Dũng',money:1200000},{name:'Vũ Thị Hoa',money:980000}];var q=msg.req.query||{};var order=(q.sort==='asc')?'asc':'desc';var min=parseInt(q.min,10)||0;var ds=data.filter(function(s){return s.money>=min;});if(ds.length===0){msg.statusCode=200;msg.payload={ok:0,msg:'không có sinh viên phù hợp',dssv:[]};return msg;}for(var i=0;i<ds.length-1;i++){var k=i;for(var j=i+1;j<ds.length;j++){var better=(order==='asc')?(ds[j].money<ds[k].money):(ds[j].money>ds[k].money);if(better){k=j;}}if(k!==i){var t=ds[i];ds[i]=ds[k];ds[k]=t;}}var tong=0,max=ds[0].money,minV=ds[0].money;ds.forEach(function(s){tong+=s.money;if(s.money>max){max=s.money;}if(s.money<minV){minV=s.money;}});var tb=Math.round(tong/ds.length);var kq=ds.map(function(s,idx){return{stt:idx+1,name:s.name,money:s.money,loai:(s.money>=tb)?'Trên trung bình':'Dưới trung bình'};});msg.statusCode=200;msg.payload={ok:1,msg:'thành công',dssv:kq,thongke:{soluong:kq.length,tong:tong,trungbinh:tb,max:max,min:minV}};return msg;",
    "outputs": 1,
    "timeout": 0,
    "noerr": 0,
    "initialize": "",
    "finalize": "",
    "libs": [],
    "x": 400,
    "y": 100,
    "wires": [["a1b2c3d4e5f60003"]]
  },
  {
    "id": "a1b2c3d4e5f60003",
    "type": "http response",
    "z": "f1a2b3c4d5e6f701",
    "name": "Trả JSON",
    "statusCode": "",
    "headers": { "Content-Type": "application/json; charset=utf-8" },
    "x": 650,
    "y": 100,
    "wires": []
  }
]
```

<img width="1917" height="1078" alt="image" src="images/image_050.png" />

Tệp flows_tacke.json được lưu trong thư mục nodered của dự án

---

## BƯỚC 7: CẤU HÌNH NGINX REVERSE PROXY ĐỊNH TUYẾN API

### 7.1. Nguyên lý

- Trình duyệt chỉ gọi đường dẫn tương đối `/api/tacke` trên cùng tên miền `bai2.huudoank59kmt.id.vn`.

- Nginx nhận yêu cầu, dùng `location /api/` và `proxy_pass` chuyển tiếp tới dịch vụ `nodered:1880`.

- Vì trình duyệt thấy API và website cùng nguồn gốc (cùng giao thức, cùng tên miền, cùng cổng) nên **không phát sinh lỗi CORS**; và vì gọi qua HTTPS cùng tên miền nên **không phát sinh lỗi Mixed Content**.

### 7.2. Cập nhật tệp cấu hình Nginx

```bash
nano nginx/conf.d/default.conf
```

```nginx
    # Định tuyến API tới Node-RED
    location /api/ {
        proxy_pass http://nodered:1880;
        proxy_http_version 1.1;

        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_connect_timeout 10s;
        proxy_read_timeout    30s;

        add_header Cache-Control "no-store";
    }
}
```

<img width="1917" height="1078" alt="image" src="images/image_051.png" />

Nội dung tệp cấu hình Nginx có location /api/ và proxy_pass

### 7.3. Kiểm tra cú pháp và nạp lại cấu hình

```bash
docker exec nginx nginx -t
docker exec nginx nginx -s reload
```

<img width="1910" height="1078" alt="image" src="images/image_052.png" />

Kiểm tra cú pháp và reload cấu hình Nginx


## BƯỚC 8: KIỂM THỬ API QUA TÊN MIỀN THẬT

Mở trình duyệt, truy cập:

- `https://bai2.huudoank59kmt.id.vn/api/tacke`

- `https://bai2.huudoank59kmt.id.vn/api/tacke?sort=asc`

- `https://bai2.huudoank59kmt.id.vn/api/tacke?min=1000000`

<img width="1917" height="1078" alt="image" src="images/image_053.png" />

Kết quả JSON của API qua tên miền thật

<img width="1917" height="1078" alt="image" src="images/image_054.png" />

Kết quả API với tham số sort=asc qua tên miền thật

<img width="1917" height="1078" alt="image" src="images/image_055.png" />

Kết quả API với tham số min=1000000 qua tên miền thật

---

## BƯỚC 9: TÍCH HỢP FRONTEND - LẬP TRÌNH JAVASCRIPT GỌI API

### 9.1. Mô tả giao diện

Trang Website 2 gồm:

- Phần thông tin sinh viên (Họ và tên, Mã sinh viên, Lớp, Tên học phần).

- Bộ điều khiển: chọn thứ tự sắp xếp, nhập mức tiền tối thiểu, nút **Gọi API**.

- Khu vực thống kê (số lượng, tổng, trung bình, lớn nhất, nhỏ nhất).

- Bảng danh sách sinh viên.

- Khung hiển thị JSON thô nhận được từ API.

### 9.2. Mã nguồn trang bai2/index.html (bản hoàn chỉnh)

Ghi đè tệp:

```bash
nano nginx/html/bai2/index.html
```

```html
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>BTL Lập trình web - Website 2 - Gọi API</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: "Segoe UI", Arial, sans-serif;
      background: #f1f5f9;
      color: #1f2937;
      padding: 24px 12px;
    }
    .container { max-width: 900px; margin: 0 auto; }
    header {
      background: linear-gradient(135deg, #134e4a, #0f766e);
      color: #ffffff;
      padding: 24px;
      border-radius: 14px;
      margin-bottom: 20px;
    }
    header h1 { font-size: 22px; margin-bottom: 4px; }
    header h2 { font-size: 15px; font-weight: 400; opacity: 0.9; margin-bottom: 16px; }
    .info { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 8px 20px; }
    .info p { font-size: 14px; }
    .info b { display: block; font-size: 12px; opacity: 0.75; font-weight: 500; }
    .panel {
      background: #ffffff;
      border-radius: 14px;
      padding: 20px;
      margin-bottom: 20px;
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.06);
    }
    .panel h3 { font-size: 16px; margin-bottom: 12px; color: #0f766e; }
    .controls { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-end; }
    .controls label { display: flex; flex-direction: column; font-size: 13px; color: #4b5563; gap: 4px; }
    select, input {
      padding: 8px 10px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 14px;
      min-width: 160px;
    }
    button {
      padding: 9px 20px;
      border: none;
      border-radius: 8px;
      background: #0f766e;
      color: #ffffff;
      font-size: 14px;
      cursor: pointer;
    }
    button:hover { background: #115e59; }
    #status { margin-top: 12px; font-size: 14px; }
    .ok { color: #15803d; }
    .err { color: #b91c1c; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
    .stat { background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 10px; padding: 12px; }
    .stat span { display: block; font-size: 12px; color: #6b7280; }
    .stat strong { font-size: 18px; color: #0f766e; }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 14px; }
    th, td { padding: 10px 12px; text-align: left; border-bottom: 1px solid #e5e7eb; }
    th { background: #0f766e; color: #ffffff; }
    tr:hover td { background: #f8fafc; }
    .badge { padding: 3px 10px; border-radius: 999px; font-size: 12px; }
    .up { background: #dcfce7; color: #166534; }
    .down { background: #fee2e2; color: #991b1b; }
    pre {
      background: #0f172a;
      color: #e2e8f0;
      padding: 14px;
      border-radius: 10px;
      overflow-x: auto;
      font-size: 13px;
      max-height: 320px;
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>BÀI TẬP LỚN - BÀI TẬP 2: RESTful API với Node-RED</h1>
      <h2>Website 2 gọi API qua Nginx Reverse Proxy bằng fetch API</h2>
      <div class="info">
        <p><b>Họ và tên</b>Nguyễn Hữu Doan</p>
        <p><b>Mã sinh viên</b>K235480106008</p>
        <p><b>Lớp</b>K59.KTP</p>
        <p><b>Học phần</b>Lập trình web</p>
      </div>
    </header>

    <section class="panel">
      <h3>Gọi API: GET /api/tacke</h3>
      <div class="controls">
        <label>Thứ tự sắp xếp theo money
          <select id="sort">
            <option value="desc">Giảm dần</option>
            <option value="asc">Tăng dần</option>
          </select>
        </label>
        <label>Mức money tối thiểu
          <input type="number" id="min" value="0" min="0" step="100000">
        </label>
        <button id="btnGoi" type="button">Gọi API</button>
      </div>
      <p id="status"></p>
    </section>

    <section class="panel">
      <h3>Thống kê</h3>
      <div class="stats" id="stats"></div>
    </section>

    <section class="panel">
      <h3>Danh sách sinh viên (dssv)</h3>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>STT</th>
              <th>Họ tên (name)</th>
              <th>Số tiền (money)</th>
              <th>Xếp loại</th>
            </tr>
          </thead>
          <tbody id="tbody"></tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <h3>JSON nhận được từ API</h3>
      <pre id="raw">Chưa có dữ liệu</pre>
    </section>
  </div>

  <script>
    const elSort = document.getElementById('sort');
    const elMin = document.getElementById('min');
    const elStatus = document.getElementById('status');
    const elStats = document.getElementById('stats');
    const elBody = document.getElementById('tbody');
    const elRaw = document.getElementById('raw');

    function formatMoney(n) {
      return Number(n).toLocaleString('vi-VN') + ' đ';
    }

    function setStatus(text, cls) {
      elStatus.textContent = text;
      elStatus.className = cls || '';
    }

    function renderStats(tk) {
      elStats.innerHTML = '';
      const items = [
        ['Số lượng', tk.soluong],
        ['Tổng tiền', formatMoney(tk.tong)],
        ['Trung bình', formatMoney(tk.trungbinh)],
        ['Lớn nhất', formatMoney(tk.max)],
        ['Nhỏ nhất', formatMoney(tk.min)]
      ];
      items.forEach(function (it) {
        const box = document.createElement('div');
        box.className = 'stat';
        const label = document.createElement('span');
        label.textContent = it[0];
        const value = document.createElement('strong');
        value.textContent = it[1];
        box.appendChild(label);
        box.appendChild(value);
        elStats.appendChild(box);
      });
    }

    function renderTable(dssv) {
      elBody.innerHTML = '';
      dssv.forEach(function (sv) {
        const tr = document.createElement('tr');

        const tdStt = document.createElement('td');
        tdStt.textContent = sv.stt;

        const tdName = document.createElement('td');
        tdName.textContent = sv.name;

        const tdMoney = document.createElement('td');
        tdMoney.textContent = formatMoney(sv.money);

        const tdLoai = document.createElement('td');
        const badge = document.createElement('span');
        badge.className = 'badge ' + (sv.loai === 'Trên trung bình' ? 'up' : 'down');
        badge.textContent = sv.loai;
        tdLoai.appendChild(badge);

        tr.appendChild(tdStt);
        tr.appendChild(tdName);
        tr.appendChild(tdMoney);
        tr.appendChild(tdLoai);
        elBody.appendChild(tr);
      });
    }

    async function goiApi() {
      const url = '/api/tacke?sort=' + encodeURIComponent(elSort.value) +
                  '&min=' + encodeURIComponent(elMin.value || 0);

      setStatus('Đang gọi API: ' + url + ' ...', '');

      try {
        const res = await fetch(url, { method: 'GET', headers: { 'Accept': 'application/json' } });
        if (!res.ok) {
          throw new Error('Máy chủ trả về mã lỗi HTTP ' + res.status);
        }

        const data = await res.json();
        elRaw.textContent = JSON.stringify(data, null, 2);

        if (data.ok !== 1) {
          elStats.innerHTML = '';
          elBody.innerHTML = '';
          setStatus('API phản hồi: ' + data.msg, 'err');
          return;
        }

        renderStats(data.thongke);
        renderTable(data.dssv);
        setStatus('Thành công: ' + data.msg + ' (nhận ' + data.dssv.length + ' sinh viên)', 'ok');
      } catch (err) {
        setStatus('Lỗi khi gọi API: ' + err.message, 'err');
      }
    }

    document.getElementById('btnGoi').addEventListener('click', goiApi);
    goiApi();
  </script>
</body>
</html>
```

<img width="1917" height="1078" alt="image" src="images/image_056.png" />

Mã nguồn trang index.html của Website 2 tích hợp fetch API

### 9.3. Giải thích đoạn mã JavaScript chính

- `fetch('/api/tacke?...')` dùng đường dẫn tương đối nên tự động đi theo giao thức HTTPS và tên miền của trang, tránh lỗi Mixed Content và CORS.

- `await res.json()` chuyển phản hồi thành đối tượng JavaScript.

- Dữ liệu được vẽ lên bảng bằng `createElement` và `textContent` để tránh chèn mã HTML độc hại.

- Hàm `goiApi()` được gọi khi bấm nút và tự chạy một lần khi tải trang.

---

## BƯỚC 10: KIỂM THỬ TOÀN BỘ HỆ THỐNG TRÊN TÊN MIỀN THẬT

### 10.1. Tải lại Website 2

Truy cập `https://bai2.huudoank59kmt.id.vn`, bấm `Ctrl + F5` để tải lại trang không dùng bộ nhớ đệm.

<img width="1902" height="1078" alt="image" src="images/image_057.png" />

Website 2 hiển thị dữ liệu API trên tên miền thật

### 10.2. Thử đổi thứ tự sắp xếp

Chọn **Tăng dần** và bấm **Gọi API**.

<img width="1917" height="1078" alt="image" src="images/image_058.png" />


Kết quả sau khi chọn sắp xếp tăng dần

### 10.3. Thử lọc theo mức tiền tối thiểu

Nhập `1000000` vào ô **Mức money tối thiểu** và bấm **Gọi API**.

<img width="1917" height="1078" alt="image" src="images/image_059.png" />

Kết quả sau khi lọc money tối thiểu 1000000

### 10.4. Thử trường hợp không có dữ liệu

Nhập `999999999` và bấm **Gọi API**, trang hiển thị thông báo API trả `ok = 0`.

<img width="1917" height="1078" alt="image" src="images/image_060.png" />

Kết quả khi không có sinh viên thỏa điều kiện lọc

### 10.5. Kiểm chứng bằng DevTools (không có lỗi CORS và Mixed Content)

Nhấn `F12` → thẻ **Network** → lọc **Fetch/XHR** → chọn yêu cầu `tacke`. Yêu cầu có trạng thái `200` và địa chỉ bắt đầu bằng `https://bai2.huudoank59kmt.id.vn/api/tacke`.

<img width="1917" height="1078" alt="image" src="images/image_061.png" />

Thẻ Network trong DevTools thấy yêu cầu tacke trạng thái 200

### 10.6. Xem log truy cập của Nginx

```bash
docker exec nginx tail -n 10 /var/log/nginx/bai2.access.log
```
<img width="1917" height="1078" alt="image" src="images/image_062.png" />

Log truy cập Nginx ghi nhận các yêu cầu GET /api/tacke

---

## TỔNG KẾT VÀ BÀI HỌC KINH NGHIỆM - BÀI TẬP 2

### Kết quả đạt được

- Xây dựng thành công RESTful API `GET /api/tacke` bằng Node-RED (http in, function, http response) với thuật toán lọc, sắp xếp Selection Sort và thống kê do sinh viên tự thiết kế.

- Cấu hình Nginx bằng `location /api/` và `proxy_pass` để định tuyến yêu cầu từ trình duyệt tới Node-RED.

- Trang web dùng `fetch` API nhận JSON và hiển thị trực quan dưới dạng thống kê, bảng dữ liệu và JSON thô.

- Toàn bộ hoạt động qua tên miền thật `bai2.huudoank59kmt.id.vn` với HTTPS, không có lỗi CORS hay Mixed Content.

### Các lỗi kỹ thuật gặp phải và cách khắc phục

- **API trả về `Cannot GET /api/tacke` (404):** Do chưa nhấn Deploy hoặc URL trong node http in viết sai (thiếu dấu `/` đầu). Khắc phục: kiểm tra URL là `/api/tacke`, nhấn **Deploy** và thử lại.

- **Nginx trả `502 Bad Gateway` khi gọi `/api/`:** Nginx không kết nối được tới Node-RED. Khắc phục: xác nhận container `nodered` đang chạy, hai container cùng mạng `btl-net`, và `proxy_pass` dùng đúng `http://nodered:1880` (không dùng `localhost` vì `localhost` trong container Nginx là chính nó).

- **Nginx không khởi động, báo `host not found in upstream "nodered"`:** Nginx khởi động trước khi Node-RED tồn tại trong mạng Docker. Khắc phục: thêm `depends_on: nodered` cho dịch vụ `nginx` và chạy lại `docker compose up -d`.

- **Lỗi Mixed Content khi gọi `http://localhost:1880/...` từ trang HTTPS:** Trình duyệt chặn nội dung HTTP trên trang HTTPS. Khắc phục: không dùng URL tuyệt đối, đổi sang đường dẫn tương đối `/api/tacke` đi qua Nginx.

- **Lỗi CORS khi gọi API ở cổng khác:** Trình duyệt coi khác cổng là khác nguồn gốc (origin). Khắc phục: để Nginx định tuyến cùng tên miền bằng reverse proxy nên cùng origin, không cần bật CORS ở Node-RED.

- **Tiếng Việt trong JSON hiển thị sai ký tự:** Thiếu charset trong phản hồi. Khắc phục: đặt header `Content-Type: application/json; charset=utf-8` ở node http response và `<meta charset="UTF-8">` trong HTML.

- **Sửa mã nhưng kết quả không đổi:** Do bộ nhớ đệm của trình duyệt. Khắc phục: nhấn `Ctrl + F5`, và dùng `Cache-Control: no-store` cho đường dẫn `/api/`.

- **Cấu hình Nginx đã sửa nhưng chưa có hiệu lực:** Chưa nạp lại cấu hình. Khắc phục: chạy `docker exec nginx nginx -t` rồi `docker exec nginx nginx -s reload`.

### Bài học rút ra

- Reverse proxy là cách gọn nhất để ghép giao diện web và API thành cùng một tên miền, giải quyết đồng thời CORS và Mixed Content.

- Trong mạng Docker, phải gọi dịch vụ bằng tên container (`nodered`) thay vì `localhost`.

- Node-RED rất phù hợp để dựng nhanh backend API trực quan; luồng xử lý http in → function → http response dễ đọc, dễ kiểm thử.

- Luôn kiểm thử API ở từng tầng: trực tiếp Node-RED (1880), qua Nginx, rồi qua tên miền thật, giúp khoanh vùng lỗi nhanh.

- Xuất flow thành tệp JSON và lưu cùng mã nguồn giúp tái lập hệ thống dễ dàng.

- Dùng `fetch` kết hợp `async/await` làm mã gọn, dễ đọc; hiển thị dữ liệu bằng `textContent` giúp an toàn hơn so với `innerHTML`.

---

"# KTHP_LTW" 
