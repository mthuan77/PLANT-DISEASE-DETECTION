import os
import numpy as np
import tensorflow as tf
from PIL import Image

# =====================================================================
# ĐỊNH NGHĨA DICT CLASS_NAMES (TIẾNG VIỆT) & DISEASE_INFO
# =====================================================================
CLASS_NAMES_VI = {
    'Corn_(maize)___Common_rust_': 'Bệnh gỉ sắt trên cây ngô (bắp)',
    'Corn_(maize)___healthy': 'Cây ngô (bắp) khỏe mạnh',
    'Potato___Early_blight': 'Bệnh đốm vòng (sớm) trên cây khoai tây',
    'Potato___Late_blight': 'Bệnh sương mai (muộn) trên cây khoai tây',
    'Potato___healthy': 'Cây khoai tây khỏe mạnh',
    'Tomato___Bacterial_spot': 'Bệnh đốm vi khuẩn trên cây cà chua',
    'Tomato___Early_blight': 'Bệnh đốm vòng (sớm) trên cây cà chua',
    'Tomato___Late_blight': 'Bệnh sương mai (muộn) trên cây cà chua',
    'Tomato___Leaf_Mold': 'Bệnh nấm mốc lá trên cây cà chua',
    'Tomato___healthy': 'Cây cà chua khỏe mạnh'
}

DISEASE_INFO = {
    'Bệnh gỉ sắt trên cây ngô (bắp)': {
        'treatment': 'Sử dụng các giống ngô kháng bệnh. Phun thuốc trừ nấm chứa hoạt chất Azoxystrobin hoặc Mancozeb khi bệnh mới xuất hiện. Tiêu hủy tàn dư cây bệnh sau thu hoạch.'
    },
    'Cây ngô (bắp) khỏe mạnh': {
        'treatment': 'Cây phát triển tốt. Tiếp tục duy trì chế độ tưới nước, bón phân cân đối và kiểm tra định kỳ tình hình sâu bệnh.'
    },
    'Bệnh đốm vòng (sớm) trên cây khoai tây': {
        'treatment': 'Luân canh cây trồng khác họ. Phun các loại thuốc đặc trị nấm như Chlorothalonil hoặc Copper fungicides. Tỉa bỏ các lá già sát gốc để tạo độ thông thoáng.'
    },
    'Bệnh sương mai (muộn) trên cây khoai tây': {
        'treatment': 'Bệnh nguy hiểm lây lan nhanh trong mùa mưa ẩm. Phun phòng hoặc trị kịp thời bằng Metalaxyl, Ridomil Gold hoặc gốc Đồng. Hạn chế tưới nước vào chiều muộn.'
    },
    'Cây khoai tây khỏe mạnh': {
        'treatment': 'Cây khỏe mạnh, không có dấu hiệu bệnh lý. Cần bón thêm Kali giai đoạn nuôi củ và giữ đất thông thoáng.'
    },
    'Bệnh đốm vi khuẩn trên cây cà chua': {
        'treatment': 'Tránh tưới nước phun mưa trực tiếp lên lá. Phun hỗn hợp thuốc gốc Đồng (Copper) kết hợp với Kasugamycin để diệt khuẩn. Loại bỏ triệt để các cây nhiễm bệnh nặng.'
    },
    'Bệnh đốm vòng (sớm) trên cây cà chua': {
        'treatment': 'Cắt tỉa các lá già bị bệnh ở tầng dưới để hạn chế bào tử nấm bắn lên theo nước tưới. Phun thuốc chứa hoạt chất Difenoconazole hoặc Mancozeb.'
    },
    'Bệnh sương mai (muộn) trên cây cà chua': {
        'treatment': 'Cắt giảm độ ẩm trong vườn nuôi. Phun thuốc đặc trị sương mai chứa Mancozeb + Metalaxyl hoặc Cymoxanil ngay khi xuất hiện vết đốm sũng nước.'
    },
    'Bệnh nấm mốc lá trên cây cà chua': {
        'treatment': 'Tăng cường thông gió trong nhà màng, giảm mật độ trồng. Sử dụng thuốc phun trị nấm nhóm gốc triazole hoặc Chlorothalonil khi độ ẩm không khí vượt mức 85%.'
    },
    'Cây cà chua khỏe mạnh': {
        'treatment': 'Cây sinh trưởng tốt. Duy trì tỉa bớt chồi phụ, bón phân hữu cơ định kỳ để tăng cường sức đề kháng tự nhiên cho cây.'
    }
}

# =====================================================================
# THUẬT TOÁN 1: TIỀN XỬ LÝ ẢNH ĐẦU VÀO
# =====================================================================
def preprocess_image(image_input, target_size=(224, 224)):
    if isinstance(image_input, str):
        if not os.path.exists(image_input):
            raise FileNotFoundError(f"❌ Không tìm thấy file ảnh tại: {image_input}")
        img = Image.open(image_input).convert('RGB')
    else:
        img = image_input.convert('RGB')
        
    img = img.resize(target_size)
    img_array = np.array(img, dtype=np.float32)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = tf.keras.applications.mobilenet_v2.preprocess_input(img_array)
    return img_array

# =====================================================================
# THUẬT TOÁN 3: SUY LUẬN VÀ PHÂN LOẠI (INFERENCE)
# =====================================================================
def predict_disease(model, image_input, raw_class_list, confidence_threshold=60.0):
    img_tensor = preprocess_image(image_input)
    predictions = model.predict(img_tensor, verbose=0)
    class_index = np.argmax(predictions[0])
    confidence = predictions[0][class_index] * 100
    
    eng_class_name = raw_class_list[class_index]
    disease_name_vi = CLASS_NAMES_VI.get(eng_class_name, eng_class_name)
    
    if confidence < confidence_threshold:
        return {
            'status': 'REJECTED',
            'message': f'Không nhận diện được - Vui lòng chụp ảnh rõ nét hơn (Độ tin cậy thấp: {confidence:.2f}%)'
        }
        
    treatment_info = DISEASE_INFO.get(disease_name_vi, {'treatment': 'Chưa cập nhật hướng dẫn điều trị.'})['treatment']
    
    return {
        'status': 'SUCCESS',
        'disease_name': disease_name_vi,
        'confidence': f"{confidence:.2f}%",
        'treatment': treatment_info,
        'raw_predictions': predictions[0].tolist()
    }