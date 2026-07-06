// ============================================================
// WEBCAM.JS - Xử lý mở camera, chụp ảnh và gửi nhận diện (Mục 4.3, 4.4)
// ============================================================

const video = document.getElementById("webcam-video");
const canvas = document.getElementById("webcam-canvas");
const statusText = document.getElementById("webcam-status");

const btnOpen = document.getElementById("btn-open-camera");
const btnCapture = document.getElementById("btn-capture");
const btnRetake = document.getElementById("btn-retake");
const btnClose = document.getElementById("btn-close-camera");

const loading = document.getElementById("loading");
const resultContainer = document.getElementById("result-container");
const top3List = document.getElementById("res-top3-list");

let currentStream = null;

// ------------------------------------------------------------
// 1. MỞ CAMERA - dùng navigator.mediaDevices.getUserMedia()
// ------------------------------------------------------------
async function openCamera() {
  try {
    currentStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 640 }, height: { ideal: 480 } },
      audio: false,
    });
    video.srcObject = currentStream;
    video.classList.remove("hidden");
    canvas.classList.add("hidden");

    btnOpen.classList.add("hidden");
    btnCapture.classList.remove("hidden");
    btnClose.classList.remove("hidden");
    btnRetake.classList.add("hidden");
    resultContainer.classList.add("hidden");

    statusText.textContent = "📡 Camera đang hoạt động — đưa lá cây vào khung hình rồi nhấn 'Chụp & Nhận diện'.";
  } catch (err) {
    console.error(err);
    statusText.textContent =
      "❌ Không thể mở camera. Vui lòng cấp quyền truy cập Camera trong Settings trình duyệt, " +
      "và đảm bảo bạn đang truy cập qua localhost hoặc HTTPS.";
  }
}

// ------------------------------------------------------------
// 2. CHỤP ẢNH TỪ FRAME HIỆN TẠI - vẽ vào canvas rồi lấy base64
// ------------------------------------------------------------
function captureFrame() {
  const ctx = canvas.getContext("2d");
  canvas.width = video.videoWidth || 640;
  canvas.height = video.videoHeight || 480;
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  // Hiển thị ảnh đã chụp (đóng băng frame) thay cho video
  video.classList.add("hidden");
  canvas.classList.remove("hidden");

  // Chuyển canvas sang base64 JPEG (chất lượng 0.9)
  return canvas.toDataURL("image/jpeg", 0.9);
}

// ------------------------------------------------------------
// 3. GỬI ẢNH BASE64 LÊN /predict_webcam VÀ HIỂN THỊ KẾT QUẢ
// ------------------------------------------------------------
async function sendForPrediction(base64Image) {
  loading.classList.remove("hidden");
  resultContainer.classList.add("hidden");

  try {
    const response = await fetch("/predict_webcam", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: base64Image }),
    });

    const result = await response.json();
    loading.classList.add("hidden");

    if (result.status === "SUCCESS") {
      document.getElementById("res-name").innerText = result.disease_name;
      document.getElementById("res-conf").innerText = result.confidence;
      document.getElementById("res-treatment").innerText = result.treatment;

      top3List.innerHTML = "";
      result.top3.forEach(function (item, index) {
        const pct = parseFloat(item.confidence);
        const row = document.createElement("div");
        row.className = "top3-bar-row";
        row.innerHTML = `
          <span class="top3-bar-label">Top ${index + 1}: ${item.class}</span>
          <span class="top3-bar-track">
            <span class="top3-bar-fill ${index === 0 ? "rank1" : ""}" style="width:${pct}%"></span>
          </span>
          <span class="top3-bar-value">${item.confidence}</span>
        `;
        top3List.appendChild(row);
      });

      resultContainer.classList.remove("hidden");
    } else if (result.status === "REJECTED") {
      alert(`Hệ thống từ chối: ${result.message}`);
    } else {
      alert("Đã xảy ra lỗi trong quá trình xử lý ảnh webcam.");
    }
  } catch (error) {
    loading.classList.add("hidden");
    alert("Không thể kết nối tới máy chủ Flask Server (Kiểm tra lại terminal).");
  }
}

// ------------------------------------------------------------
// 4. TẮT CAMERA - giải phóng track để đèn báo camera tắt đúng
// ------------------------------------------------------------
function closeCamera() {
  if (currentStream) {
    currentStream.getTracks().forEach((track) => track.stop());
    currentStream = null;
  }
  video.classList.add("hidden");
  canvas.classList.add("hidden");

  btnOpen.classList.remove("hidden");
  btnCapture.classList.add("hidden");
  btnRetake.classList.add("hidden");
  btnClose.classList.add("hidden");

  statusText.textContent =
    'Nhấn "Mở Camera" và cho phép trình duyệt truy cập webcam của bạn. ' +
    "Lưu ý: webcam chỉ hoạt động trên localhost hoặc kết nối HTTPS.";
}

// ------------------------------------------------------------
// EVENT LISTENERS
// ------------------------------------------------------------
btnOpen.addEventListener("click", openCamera);

btnCapture.addEventListener("click", function () {
  const base64Image = captureFrame();
  btnCapture.classList.add("hidden");
  btnRetake.classList.remove("hidden");
  sendForPrediction(base64Image);
});

btnRetake.addEventListener("click", function () {
  canvas.classList.add("hidden");
  video.classList.remove("hidden");
  btnRetake.classList.add("hidden");
  btnCapture.classList.remove("hidden");
  resultContainer.classList.add("hidden");
});

btnClose.addEventListener("click", closeCamera);

// Tự động giải phóng camera khi rời trang để tránh đèn camera vẫn sáng
window.addEventListener("beforeunload", closeCamera);
