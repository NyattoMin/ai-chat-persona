# AI Chat Persona

Ứng dụng web trò chuyện với các nhân vật AI có tính cách riêng, chạy cục bộ trên máy bạn. Mỗi nhân vật có lịch sử hội thoại riêng, có thể đọc câu trả lời thành tiếng, và có thể nhân bản giọng nói từ một đoạn âm thanh mẫu ngắn.

## Tính năng

- Tạo, sửa, xóa nhiều nhân vật (tính cách, bối cảnh, kiến thức nền, chỉ dẫn cốt lõi).
- Chế độ **LLM thuần túy**: bỏ tính cách và bối cảnh để nhân vật trả lời như một trợ lý thông thường.
- Trò chuyện qua mô hình chạy cục bộ bằng [Ollama](https://ollama.com), lịch sử lưu bằng SQLite.
- Đọc câu trả lời thành tiếng bằng MeloTTS (EN, JP, ZH, KR).
- Nhân bản giọng nói từ file mẫu (.wav, .mp3, .m4a) bằng OpenVoice v2.
- Giao diện sáng, dùng được trên điện thoại.

## Kiến trúc

```text
Trình duyệt ── Frontend (Next.js, :3000) ── Backend (FastAPI, :8000) ── Ollama (chạy trên máy host, :11434)
                                                │
                                                ├─ SQLite + file audio/giọng mẫu  (backend/data/)
                                                └─ MeloTTS + OpenVoice v2 (CPU)
```

## Yêu cầu

- Docker Desktop (Windows: bật WSL2) hoặc Docker Engine + Compose v2
- [Ollama](https://ollama.com) cài trên máy host
- Git
- RAM trống tối thiểu 8GB (khuyến nghị 16GB), ổ đĩa trống khoảng 15GB

Windows: nên tạo `%UserProfile%\.wslconfig` để cấp đủ RAM cho Docker (ví dụ `memory=10GB`), rồi chạy `wsl --shutdown`.

## Cài đặt nhanh

**1. Tải mã nguồn và OpenVoice**

```bash
git clone <URL-repo-của-bạn> ai-chat-persona
cd ai-chat-persona
git clone https://github.com/myshell-ai/OpenVoice.git ../OpenVoice
```

Tải bộ **checkpoints_v2** theo hướng dẫn trong README của OpenVoice và giải nén vào thư mục `OpenVoice/` sao cho có `OpenVoice/checkpoints_v2/converter/` và `OpenVoice/checkpoints_v2/base_speakers/ses/`.

**2. Tạo file cấu hình của riêng bạn**

```bash
cp docker-compose.example.yml docker-compose.yml
cp .env.example .env
```

(PowerShell: dùng `Copy-Item` thay cho `cp`.) Mở `.env` và điền `OPENVOICE_PATH` là đường dẫn tới thư mục OpenVoice vừa clone, dùng dấu `/` ngay cả trên Windows, ví dụ `D:/Projects/OpenVoice`.

**3. Tải model ngôn ngữ (trên máy host)**

```bash
ollama pull qwen2.5:3b-instruct-q4_K_M
```

**4. Build và chạy**

```bash
docker compose up -d --build
docker compose exec backend python -m melo.init_downloads
```

Lệnh thứ hai tải dữ liệu NLTK và model BERT cho MeloTTS, chỉ cần chạy một lần. Lần đầu dùng giọng nói của mỗi ngôn ngữ sẽ tải thêm model nên khá chậm.

**5. Sử dụng**

- Giao diện: http://localhost:3000
- Tài liệu API (Swagger): http://localhost:8000/docs
- Kiểm tra trạng thái: `/health`, `/health/ollama`, `/health/voice`

## Cấu hình

Đặt trong `.env` hoặc mục `environment` của `docker-compose.yml`.

| Biến | Mặc định | Ý nghĩa |
| :--- | :--- | :--- |
| `OPENVOICE_PATH` | (bắt buộc) | Đường dẫn tới thư mục OpenVoice trên máy bạn |
| `DEFAULT_MODEL` | `qwen2.5:3b-instruct-q4_K_M` | Model Ollama dùng khi nhân vật không chỉ định |
| `OLLAMA_NUM_CTX` | `4096` | Cửa sổ ngữ cảnh (token) |
| `OLLAMA_TIMEOUT` | `300` | Thời gian chờ Ollama (giây) |
| `MAX_HISTORY_MESSAGES` / `MAX_HISTORY_CHARS` | `20` / `6000` | Giới hạn lịch sử đưa vào prompt |
| `TORCH_NUM_THREADS` | `4` | Số luồng CPU cho Ollama và TTS |
| `TTS_MAX_CHARS` | `500` | Độ dài tối đa văn bản được đọc thành tiếng |
| `VOICE_MAX_UPLOAD_MB` | `20` | Dung lượng tối đa file giọng mẫu |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Các địa chỉ web được phép gọi API |

`NEXT_PUBLIC_API_BASE_URL` (truyền qua `build.args` của frontend) được nhúng lúc build; đổi giá trị thì phải chạy lại `docker compose up -d --build frontend`.

## API chính

| Phương thức | Đường dẫn | Mô tả |
| :--- | :--- | :--- |
| GET/POST | `/characters` | Danh sách / tạo nhân vật |
| GET/PATCH/DELETE | `/characters/{id}` | Xem / sửa / xóa nhân vật |
| POST/DELETE | `/characters/{id}/voice` | Tải / xóa giọng mẫu |
| GET/DELETE | `/characters/{id}/messages` | Tải / xóa lịch sử hội thoại |
| POST | `/characters/{id}/messages/{mid}/audio` | Tạo giọng nói cho một tin nhắn |
| POST | `/chat` | Gửi tin nhắn (tùy chọn `enable_tts`) |
| GET | `/media/...` | File audio đã tạo |

## Cấu trúc thư mục

```text
backend/app/   core/ (cấu hình, DB) · models/ · schemas/ · routers/ · services/
frontend/src/  app/ · components/ · hooks/ · lib/ · types/
```

## Giới hạn đã biết

- MeloTTS **không đọc được tiếng Việt** (chỉ EN/JP/ZH/KR). Nhân vật vẫn trả lời tiếng Việt dạng chữ bình thường; muốn có giọng nói, hãy cho nhân vật trả lời bằng ngôn ngữ của giọng đọc.
- Chạy hoàn toàn trên CPU nên chậm: tin nhắn đầu tiên và lần đầu dùng giọng nói mất vài chục giây.
- Nguồn mô hình Cloud API (OpenAI, OpenRouter, Gemini) chưa được hỗ trợ.
- API chưa có xác thực: chỉ chạy trên máy cá nhân, không mở cổng ra Internet.
- Chưa có migration cơ sở dữ liệu: đổi cấu trúc bảng đã có cần xóa `backend/data/app.db`.

## Quyền riêng tư và sử dụng giọng nói

- Toàn bộ dữ liệu (lịch sử chat, giọng mẫu, audio) nằm trong `backend/data/` trên máy bạn và không được đưa lên Git.
- **Chỉ nhân bản giọng của chính bạn hoặc của người đã đồng ý.** Không dùng để mạo danh hay lừa đảo.

## Giấy phép

Chưa chọn giấy phép cho mã nguồn của dự án này (xem file `LICENSE` nếu có). Các thành phần bên thứ ba có giấy phép riêng, hãy xem trên repo gốc trước khi dùng cho mục đích thương mại:
[MeloTTS](https://github.com/myshell-ai/MeloTTS), [OpenVoice](https://github.com/myshell-ai/OpenVoice), [Ollama](https://ollama.com), và model Qwen2.5.
