# 🌿 WebAI — Nhận diện bệnh cây trồng bằng học sâu

Hệ thống web nhận diện bệnh trên lá cây (cà chua, khoai tây, ngô) sử dụng mô hình
MobileNetV2 (Transfer Learning), xây dựng bằng Flask + TensorFlow/Keras.

## 1. Tính năng

| Trang | URL | Mô tả |
|---|---|---|
| Trang chủ / Upload | `/` | Tải ảnh lên, xem trước, nhận diện, hiển thị top-3 dự đoán |
| Webcam | `/webcam` | Chụp ảnh trực tiếp từ camera, nhận diện realtime |
| Lịch sử | `/history` | Xem lại lịch sử nhận diện, lọc theo bệnh/ngày, xuất CSV |
| Thông tin bệnh | `/diseases` | Thư viện tra cứu 10 lớp bệnh/khỏe mạnh bằng tiếng Việt |

## 2. Yêu cầu hệ thống

- Python 3.10 – 3.11 (khuyến nghị; TensorFlow chưa hỗ trợ ổn định Python 3.13+)
- pip

## 3. Hướng dẫn cài đặt

```bash
# 1. Clone hoặc giải nén project, di chuyển vào thư mục gốc
cd plant-disease-detection

# 2. Tạo virtual environment (khuyến nghị)
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```

## 4. Cấu trúc thư mục

```
plant-disease-detection/
├── app.py                  # Flask app chính — toàn bộ routes
├── models.py                # SQLAlchemy model lưu lịch sử (SQLite)
├── predict_utils.py         # Tiền xử lý ảnh & suy luận mô hình
├── requirements.txt
├── README.md
├── model/
│   └── model.h5              # Model MobileNetV2 đã huấn luyện
├── static/
│   ├── css/style.css         # Toàn bộ giao diện
│   ├── js/webcam.js           # Xử lý webcam (mở camera, chụp, gửi predict)
│   ├── data/disease_info.json # Thông tin 10 lớp bệnh tiếng Việt
│   └── uploads/               # Ảnh người dùng upload/chụp (tự tạo khi chạy)
├── templates/
│   ├── index.html             # Trang Upload
│   ├── webcam.html            # Trang Webcam
│   ├── history.html           # Trang Lịch sử
│   └── diseases.html          # Trang Thông tin bệnh
├── images_test/               # Ảnh mẫu dùng để test thử hệ thống
└── database.db                # SQLite, tự động tạo khi chạy lần đầu
```

## 5. Chạy ứng dụng

```bash
python app.py
```

Server khởi động tại: **http://localhost:5000**

> ⚠️ Tính năng Webcam chỉ hoạt động trên `localhost` hoặc kết nối HTTPS — đây là
> giới hạn bảo mật của trình duyệt đối với `navigator.mediaDevices.getUserMedia()`.

## 6. Kiểm thử nhanh

Dùng các ảnh mẫu có sẵn trong thư mục `images_test/<tên_lớp>/` để thử nghiệm
trang Upload — mỗi lớp có 10 ảnh đại diện không thuộc tập huấn luyện.

```bash
curl -X POST http://localhost:5000/predict \
  -F "image=@images_test/Tomato___Early_blight/<tên_file>.JPG"
```

## 7. Công nghệ sử dụng

- **Backend:** Flask, Flask-SQLAlchemy, TensorFlow/Keras
- **Model:** MobileNetV2 (Transfer Learning, fine-tuned trên Google Colab GPU T4)
- **Frontend:** HTML/CSS/JavaScript thuần (vanilla JS), không dùng framework
- **Database:** SQLite (lưu lịch sử nhận diện)
- **Dataset:** PlantVillage (Hughes & Salathé, 2015) qua Kaggle "New Plant Diseases Dataset"

## 8. Ghi chú

- Ngưỡng độ tin cậy (confidence threshold) mặc định là **60%** — dưới mức này hệ
  thống trả về "Không nhận diện được" thay vì đưa ra kết quả sai lệch.
- File `database.db` được tạo tự động ở lần chạy đầu tiên, không cần thiết lập gì thêm.
