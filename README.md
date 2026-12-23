<div align="center">

# AI Chat Persona

**Ứng dụng web trò chuyện với các nhân vật AI có tính cách riêng, chạy hoàn toàn cục bộ trên máy của bạn.**

Mỗi nhân vật sở hữu lịch sử hội thoại riêng, có thể đọc câu trả lời thành tiếng và nhân bản giọng nói từ một đoạn âm thanh mẫu ngắn.

![Frontend](https://img.shields.io/badge/Frontend-Next.js-000000?style=flat-square) ![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square) ![LLM](https://img.shields.io/badge/LLM-Ollama-ffffff?style=flat-square&labelColor=222222) ![Voice](https://img.shields.io/badge/TTS%20%26%20Clone-MeloTTS%20%7C%20OpenVoice%20v2-4f46e5?style=flat-square) ![Deploy](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED?style=flat-square) ![License](https://img.shields.io/badge/License-Apache%202.0-blue?style=flat-square)

[Tính năng](#t%C3%ADnh-n%C4%83ng) · [Kiến trúc](#ki%E1%BA%BFn-tr%C3%BAc) · [Cài đặt nhanh](#c%C3%A0i-%C4%91%E1%BA%B7t-nhanh) · [Cấu hình](#c%E1%BA%A5u-h%C3%ACnh) · [API chính](#api-ch%C3%ADnh) · [Giới hạn](#gi%E1%BB%9Bi-h%E1%BA%A1n-%C4%91%C3%A3-bi%E1%BA%BFt)

</div>

---

## Tính năng

* **Quản lý nhiều nhân vật:** Tạo, chỉnh sửa và xóa nhân vật với tính cách, bối cảnh, kiến thức nền và chỉ dẫn cốt lõi riêng biệt.
* **Chế độ LLM thuần túy:** Tắt tính cách và bối cảnh để trò chuyện với AI như một trợ lý thông thường.
* **Chạy cục bộ & riêng tư:** Kết nối mô hình ngôn ngữ qua [Ollama](https://ollama.com) trên máy cá nhân, lưu lịch sử chat bằng SQLite.
* **Đọc câu trả lời thành tiếng (TTS):** Hỗ trợ 4 ngôn ngữ **EN, JP, ZH, KR** thông qua MeloTTS.
* **Nhân bản giọng nói (Voice Cloning):** Tải lên file âm thanh mẫu (`.wav`, `.mp3`, `.m4a`) và tổng hợp giọng bằng OpenVoice v2.
* **Giao diện thân thiện:** Thiết kế tông sáng, hiển thị tốt trên cả máy tính lẫn điện thoại.

## Kiến trúc

```text
Trình duyệt
    │
    ▼
Frontend (Next.js :3000)
    │
    ▼
Backend (FastAPI :8000) ────► Ollama (Máy host :11434)
    │
    ├──► SQLite + Audio / Giọng mẫu (backend/data/)
    └──► MeloTTS + OpenVoice v2 (CPU)
```

## Yêu cầu hệ thống

* **Docker:** Docker Desktop (trên Windows cần bật WSL2) hoặc Docker Engine + Compose v2
* **Ollama:** Cài đặt trực tiếp trên máy host — [tải tại ollama.com](https://ollama.com)
* **Git**
* **Phần cứng:** RAM trống tối thiểu **8 GB** (khuyến nghị **16 GB**), dung lượng ổ đĩa trống khoảng **15 GB**

> \[!TIP\] **Dành cho người dùng Windows:** Nên tạo file `%UserProfile%\.wslconfig` để giới hạn/cấp đủ RAM cho Docker (ví dụ `memory=10GB`), sau đó chạy lệnh `wsl --shutdown` để áp dụng cấu hình mới.

## Cài đặt nhanh

### 1. Tải mã nguồn và OpenVoice

```bash
git clone https://github.com/NyattoMin/ai-chat-persona
cd ai-chat-persona
git clone https://github.com/myshell-ai/OpenVoice.git ../OpenVoice
```

Sau đó, tải bộ **`checkpoints_v2`** theo hướng dẫn trong README của OpenVoice và giải nén vào thư mục `OpenVoice/` sao cho cấu trúc đúng như sau:

```text
OpenVoice/
└── checkpoints_v2/
    ├── converter/
    └── base_speakers/
        └── ses/
```

### 2. Tạo file cấu hình

**Linux / macOS / Git Bash:**

```bash
cp docker-compose.example.yml docker-compose.yml
cp .env.example .env
```

**Windows PowerShell:**

```powershell
Copy-Item docker-compose.example.yml docker-compose.yml
Copy-Item .env.example .env
```

Mở file `.env` và điền biến `OPENVOICE_PATH` bằng đường dẫn tới thư mục `OpenVoice` vừa clone.

> \[!IMPORTANT\] Luôn dùng dấu gạch chéo `/` kể cả trên Windows — ví dụ: `OPENVOICE_PATH=D:/Projects/OpenVoice`.

### 3. Tải model ngôn ngữ trên máy host

```bash
ollama pull qwen2.5:3b-instruct-q4_K_M
```

### 4. Build và khởi chạy ứng dụng

```bash
docker compose up -d --build
docker compose exec backend python -m melo.init_downloads
```

> \[!NOTE\] Lệnh thứ hai tải dữ liệu NLTK và model BERT cho MeloTTS — chỉ cần chạy **một lần duy nhất**. Ở lần đầu sử dụng giọng nói cho từng ngôn ngữ, hệ thống sẽ tải thêm model nên phản hồi có thể chậm.

### 5. Truy cập

| Dịch vụ | Địa chỉ |
| :--- | :--- |
| Giao diện web | http://localhost:3000 |
| Tài liệu API (Swagger) | http://localhost:8000/docs |
| Kiểm tra trạng thái | `/health` · `/health/ollama` · `/health/voice` |

## Cấu hình

Các biến môi trường dưới đây được đặt trong file `.env` hoặc mục `environment` của `docker-compose.yml`:

| Biến | Mặc định | Ý nghĩa |
| :--- | :--- | :--- |
| `OPENVOICE_PATH` | *(bắt buộc)* | Đường dẫn tới thư mục `OpenVoice` trên máy host |
| `DEFAULT_MODEL` | `qwen2.5:3b-instruct-q4_K_M` | Model Ollama mặc định khi nhân vật không chỉ định riêng |
| `OLLAMA_NUM_CTX` | `4096` | Kích thước cửa sổ ngữ cảnh (token) |
| `OLLAMA_TIMEOUT` | `300` | Thời gian chờ tối đa từ Ollama (giây) |
| `MAX_HISTORY_MESSAGES` / `MAX_HISTORY_CHARS` | `20` / `6000` | Giới hạn lịch sử hội thoại đưa vào prompt |
| `TORCH_NUM_THREADS` | `4` | Số luồng CPU cấp cho Ollama và TTS |
| `TTS_MAX_CHARS` | `500` | Độ dài văn bản tối đa được đọc thành tiếng |
| `VOICE_MAX_UPLOAD_MB` | `20` | Dung lượng tối đa của file giọng mẫu |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Các địa chỉ frontend được phép gọi API |

> \[!NOTE\] Biến `NEXT_PUBLIC_API_BASE_URL` (truyền qua `build.args` của service `frontend`) được nhúng trực tiếp lúc build. Nếu thay đổi giá trị này, bạn cần build lại container frontend:
>
> ```bash
> docker compose up -d --build frontend
> ```

## API chính

| Phương thức | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` / `POST` | `/characters` | Lấy danh sách / tạo nhân vật mới |
| `GET` / `PATCH` / `DELETE` | `/characters/{id}` | Xem / chỉnh sửa / xóa nhân vật |
| `POST` / `DELETE` | `/characters/{id}/voice` | Tải lên / xóa giọng mẫu |
| `GET` / `DELETE` | `/characters/{id}/messages` | Tải / xóa lịch sử hội thoại |
| `POST` | `/characters/{id}/messages/{mid}/audio` | Tạo giọng nói cho một tin nhắn cụ thể |
| `POST` | `/chat` | Gửi tin nhắn (hỗ trợ tùy chọn `enable_tts`) |
| `GET` | `/media/...` | Truy cập các file audio đã tạo |

## Cấu trúc thư mục

```text
ai-chat-persona/
├── backend/
│   ├── app/
│   │   ├── core/          # Cấu hình, DB
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routers/
│   │   └── services/
│   └── data/              # SQLite, giọng mẫu, file audio (local)
└── frontend/
    └── src/
        ├── app/
        ├── components/
        ├── hooks/
        ├── lib/
        └── types/
```

## Giới hạn đã biết

* **MeloTTS chưa hỗ trợ tiếng Việt** (chỉ đọc được EN, JP, ZH, KR). Nhân vật vẫn trả lời tiếng Việt dạng văn bản bình thường; nếu muốn nghe giọng nói, hãy thiết lập nhân vật trả lời bằng một trong các ngôn ngữ được hỗ trợ.
* **Tốc độ xử lý trên CPU còn chậm:** Tin nhắn đầu tiên và lần đầu tổng hợp giọng nói có thể mất vài chục giây.
* **Chưa hỗ trợ Cloud API:** Các nguồn model bên ngoài như OpenAI, OpenRouter, Gemini chưa được tích hợp.
* **Chưa có cơ chế xác thực API:** Chỉ nên chạy trên máy cá nhân, không mở cổng (port forward) trực tiếp ra Internet.
* **Chưa có database migration:** Nếu thay đổi cấu trúc bảng hiện có, cần xóa file `backend/data/app.db` để khởi tạo lại.

## Quyền riêng tư và sử dụng giọng nói

* Toàn bộ dữ liệu của bạn (lịch sử hội thoại, file giọng mẫu, audio đã tạo) được lưu cục bộ trong `backend/data/` và không được đưa lên Git.

> \[!WARNING\] **Chỉ nhân bản giọng nói của chính bạn hoặc của người đã đồng ý rõ ràng.** Tuyệt đối không sử dụng tính năng này cho mục đích mạo danh hay lừa đảo.

## Giấy phép

Mã nguồn của dự án này được phát hành theo giấy phép **Apache License 2.0**. Xem toàn bộ nội dung giấy phép trong file [`LICENSE`](./LICENSE).

Các thành phần bên thứ ba áp dụng giấy phép riêng — vui lòng xem trực tiếp trên kho mã nguồn gốc trước khi sử dụng cho mục đích thương mại:

* [MeloTTS](https://github.com/myshell-ai/MeloTTS)
* [OpenVoice](https://github.com/myshell-ai/OpenVoice)
* [Ollama](https://ollama.com)
* Model **Qwen2.5**