# 🚀 Hướng dẫn Deploy WebAI

## Phương án 1: Render.com (Khuyến nghị — Free tier)

Render cung cấp 750 giờ/tháng miễn phí, tự động deploy từ GitHub.

### Bước 1: Đẩy code lên GitHub
```bash
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/<username>/webai-plant-disease.git
git push -u origin main
```

### Bước 2: Upload model lên GitHub LFS (vì model.h5 ~14MB)
```bash
git lfs install
git lfs track "model/model.h5"
git add .gitattributes model/model.h5
git commit -m "add model via LFS"
git push
```
> Nếu không muốn dùng LFS: upload model.h5 lên Google Drive,
> thêm bước download vào `buildCommand` trong render.yaml.

### Bước 3: Tạo Web Service trên Render
1. Vào https://render.com → "New" → "Web Service"
2. Kết nối repo GitHub vừa tạo
3. Cấu hình:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --workers 1 --threads 2 --timeout 120 --bind 0.0.0.0:$PORT`
   - **Instance Type:** Free
4. Thêm Environment Variables:
   - `SECRET_KEY` = (nhấn "Generate" để tạo ngẫu nhiên)
5. Nhấn "Create Web Service" — Render tự build và deploy

### Bước 4: Sau khi deploy xong
- URL dạng: `https://webai-plant-disease.onrender.com`
- Đăng nhập bằng: **admin / admin123**
- ⚠️ **Đổi mật khẩu admin ngay sau lần đăng nhập đầu tiên!**

---

## Phương án 2: Railway.app

```bash
# Cài Railway CLI
npm install -g @railway/cli
railway login
railway init
railway up
```
Thêm env var `SECRET_KEY` trong dashboard Railway.

---

## Phương án 3: VPS (Ubuntu 22.04) — Nginx + Gunicorn

### Cài đặt
```bash
sudo apt update
sudo apt install python3-pip python3-venv nginx

cd /var/www
git clone <repo_url> webai
cd webai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Tạo systemd service
```bash
sudo nano /etc/systemd/system/webai.service
```
```ini
[Unit]
Description=WebAI Gunicorn Service
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/webai
Environment="SECRET_KEY=your-secret-key-here"
ExecStart=/var/www/webai/venv/bin/gunicorn app:app \
          --workers 2 --threads 2 --timeout 120 \
          --bind unix:/run/webai.sock
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable webai
sudo systemctl start webai
```

### Cấu hình Nginx
```nginx
# /etc/nginx/sites-available/webai
server {
    listen 80;
    server_name yourdomain.com;

    client_max_body_size 20M;

    location / {
        proxy_pass http://unix:/run/webai.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static {
        alias /var/www/webai/static;
        expires 30d;
    }
}
```
```bash
sudo ln -s /etc/nginx/sites-available/webai /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Thêm HTTPS với Let's Encrypt (bắt buộc cho Webcam)
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

---

## Lưu ý quan trọng sau khi deploy

| Việc cần làm | Tại sao |
|---|---|
| Đổi `SECRET_KEY` thành chuỗi ngẫu nhiên dài | Session security |
| Đổi mật khẩu admin ngay | Mặc định là admin123 |
| Bật HTTPS | Webcam không hoạt động trên HTTP |
| Cân nhắc dùng PostgreSQL thay SQLite | SQLite không phù hợp cho nhiều user đồng thời |
| Đặt giới hạn upload size phù hợp | Hiện là 16MB |
