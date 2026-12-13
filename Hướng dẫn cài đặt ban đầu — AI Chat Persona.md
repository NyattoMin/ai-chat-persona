# Hướng dẫn cài đặt ban đầu — AI Chat Persona

Bản tổng hợp hoàn chỉnh sau khi đã xử lý các lỗi thực tế gặp phải: Python 3.11, không dùng `av`/Whisper, OpenVoice mount từ bản clone cục bộ, Ollama chạy trên máy host (Windows + Docker Desktop).

## 0. Các quyết định đã chốt

- **Python 3.11** trong container (`python:3.11-slim`), `numpy==1.23.5` (không dùng 1.22.0 vì không có wheel cho 3.11).
- **Không dùng** `av`, `faster-whisper`, `whisper-timestamped`, `wavmark`. Gói `av` 10.x không có wheel cho Python 3.11 nên pip phải biên dịch với FFmpeg và rất dễ lỗi. Thay vào đó: tạo `ToneColorConverter(..., enable_watermark=False)`, lấy đặc trưng giọng bằng `extract_se([wav_da_tien_xu_ly])`, và **không** import `openvoice.se_extractor`.
- **OpenVoice** không cài bằng pip. Thư mục clone được mount vào `/openvoice` và đặt `PYTHONPATH=/openvoice`, nên không cần SHA.
- **MeloTTS** cài bằng `pip install --no-deps` từ GitHub (chưa ghim SHA; nên ghi lại SHA và ghim khi mọi thứ đã chạy ổn).
- **Ollama chạy trên host**, không nằm trong compose.
- **torch 2.5.1 (CPU)**: không nâng lên 2.6 trở lên.
- **Giới hạn đã biết:** MeloTTS không đọc được tiếng Việt (chỉ EN/JP/ZH/KR và vài ngôn ngữ khác). AI có thể trả lời tiếng Việt dạng văn bản, nhưng phần đọc thành tiếng cần chọn ngôn ngữ được hỗ trợ.

## 1. Chuẩn bị máy

1. Cài **Docker Desktop** (bật WSL2), **Git**, **Node.js 20+**, **Ollama** cho Windows.
2. Đảm bảo ổ C: còn trống ít nhất 15GB (đĩa ảo WSL2 nằm ở đó) và RAM trống ≥ 8GB.
3. Tạo file `.wslconfig` trong thư mục người dùng (C:/Users/\<tên-bạn>/.wslconfig) để Docker không bị sập vì thiếu RAM:

```ini
[wsl2]
memory=10GB
swap=8GB
processors=4
```

Đặt `memory` không quá khoảng 70% RAM máy, rồi chạy `wsl --shutdown` và mở lại Docker Desktop.

4. Kiểm tra:

```powershell
docker --version
node -v
ollama --version
```

## 2. Tải OpenVoice và checkpoint

```powershell
git clone https://github.com/myshell-ai/OpenVoice.git D:/VSProject/04_Github_Clones/OpenVoice
```

Tải **checkpoints\_v2** theo hướng dẫn trong README (docs/USAGE.md) của OpenVoice và giải nén vào thư mục clone, sao cho có:

- `OpenVoice/checkpoints_v2/converter/` (config.json, checkpoint.pth)
- `OpenVoice/checkpoints_v2/base_speakers/ses/` (các file .pth như en-default.pth)

## 3. Tạo khung dự án

```text
ai-chat-persona/
├── docker-compose.yml
├── .env                 # không commit
├── .env.example
├── .gitignore
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       └── main.py
└── frontend/            # tạo bằng create-next-app
```

```powershell
mkdir ai-chat-persona; cd ai-chat-persona
git init
mkdir backend/app
```

**.gitignore** (tối thiểu):

```text
node_modules/
.next/
venv/
__pycache__/
*.db
.env
backend/data/
```

**.env** (cạnh docker-compose.yml). Tạo thêm `.env.example` với cùng khóa nhưng bỏ giá trị:

```text
OPENVOICE_PATH=D:/VSProject/04_Github_Clones/OpenVoice
OPENAI_API_KEY=
OPENROUTER_API_KEY=
GEMINI_API_KEY=
```

## 4. Backend

### 4.1. requirements.txt

Dùng file `requirements.txt` bản Python 3.11 (đã bỏ nhóm av/STT) và đặt vào `backend/`. Các pin quan trọng nhất:

| Gói | Phiên bản | Lý do |
| :-- | :-- | :-- |
| torch, torchaudio | 2.5.1 (từ index CPU) | Tránh đổi mặc định `weights_only` của torch 2.6+ |
| numpy | 1.23.5 | Bản thấp nhất có wheel cho Python 3.11 |
| librosa | 0.9.1 | Yêu cầu của OpenVoice/MeloTTS |
| numba / llvmlite | 0.57.1 / 0.40.1 | Tương thích librosa 0.9.1 và numpy 1.23 |
| transformers / tokenizers | 4.27.4 / 0.13.3 | MeloTTS ghim đúng bản này |
| nltk | 3.8.1 | Tránh lỗi thiếu `averaged_perceptron_tagger_eng` |

Dòng đầu file phải là `--extra-index-url https://download.pytorch.org/whl/cpu`.

### 4.2. app/main.py (khung tối thiểu, đã bật CORS)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title='AI Chat Persona')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://127.0.0.1:3000'],
    allow_methods=['*'],
    allow_headers=['*'],
)

@app.get('/health')
def health():
    return {'status': 'ok'}
```

Khi viết code TTS, nhớ gọi `torch.set_num_threads(int(os.getenv('TORCH_NUM_THREADS', 4)))`, vì `TORCH_NUM_THREADS` không phải biến PyTorch tự đọc.

### 4.3. backend/Dockerfile

```dockerfile
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/models/hf NLTK_DATA=/models/nltk TORCH_HOME=/models/torch
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg git build-essential cmake pkg-config libsndfile1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN pip install --no-deps git+https://github.com/myshell-ai/MeloTTS.git \
 && python -m unidic download
COPY app ./app
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Cần `ffmpeg` (bản chạy lệnh) để `pydub` đọc mp3/m4a. Không cần các gói `libav*-dev` vì đã bỏ `av`. Khi dev, có thể thêm `--reload` vào lệnh uvicorn vì thư mục code được bind mount.

### 4.4. Build và kiểm tra riêng backend

```powershell
cd backend
docker build --progress=plain -t persona-backend .
docker run --rm persona-backend pip check
```

`pip check` chỉ được phép báo đúng một dòng: `melotts 0.1.2 requires gradio, which is not installed`. Dòng này có thể bỏ qua vì gradio chỉ phục vụ giao diện demo của MeloTTS. Phép thử thật là import:

```powershell
docker run --rm -e PYTHONPATH=/openvoice -v D:/VSProject/04_Github_Clones/OpenVoice:/openvoice persona-backend python -c "from melo.api import TTS; from openvoice.api import ToneColorConverter; print('OK')"
```

In ra `OK` là phần TTS và voice cloning đã sẵn sàng. Nếu báo `ModuleNotFoundError` với một gói khác, thêm gói đó vào `requirements.txt` rồi build lại.

## 5. Frontend

```powershell
cd ..
npx create-next-app@latest frontend --typescript --tailwind --app --src-dir --import-alias '@/*'
cd frontend
npm install lucide-react
```

**next.config.ts**:

```ts
import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  output: 'standalone',
};

export default nextConfig;
```

**src/lib/api.ts** đọc địa chỉ backend từ biến build-time:

```ts
export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';
```

**frontend/Dockerfile** (multi-stage, phải khai báo ARG trước khi build để biến được nhúng vào bundle):

```dockerfile
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG NEXT_PUBLIC_API_BASE_URL
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
EXPOSE 3000
CMD node server.js
```

Kiểm tra kiểu trước khi build (tùy chọn): `npx next typegen && npx tsc --noEmit`.

## 6. docker-compose.yml

```yaml
services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: ai-persona-backend
    ports:
      - '127.0.0.1:8000:8000'
    env_file:
      - path: .env
        required: false
    environment:
      - OLLAMA_BASE_URL=http://host.docker.internal:11434
      - OPENVOICE_ROOT=/openvoice
      - PYTHONPATH=/openvoice
      - TORCH_NUM_THREADS=4
      - OMP_NUM_THREADS=4
      - MKL_NUM_THREADS=4
      - HF_HOME=/models/hf
      - NLTK_DATA=/models/nltk
      - TORCH_HOME=/models/torch
    volumes:
      - ./backend:/app
      - ${OPENVOICE_PATH:-D:/VSProject/04_Github_Clones/OpenVoice}:/openvoice
      - models_cache:/models
    extra_hosts:
      - 'host.docker.internal:host-gateway'
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_API_BASE_URL: http://localhost:8000
    container_name: ai-persona-frontend
    ports:
      - '127.0.0.1:3000:3000'
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  models_cache:
```

Ghi chú: cổng chỉ mở cho máy bạn (127.0.0.1) vì API chưa có xác thực; volume `models_cache` giữ model đã tải qua các lần rebuild; luôn mở web bằng `localhost:3000` (không trộn với 127.0.0.1) để khớp CORS.

## 7. Tải model và khởi động

1. Trên **máy host**, tải model LLM:

```powershell
ollama pull qwen2.5:3b-instruct-q4_K_M
```

2. Build và chạy toàn bộ:

```powershell
docker compose up -d --build
```

3. Tải dữ liệu NLTK và model BERT cho MeloTTS (làm một lần, lưu vào volume):

```powershell
docker compose exec backend python -m melo.init_downloads
```

## 8. Kiểm tra

- API: <http://localhost:8000/health> và http://localhost:8000/docs
- Giao diện: http://localhost:3000
- Theo dõi log: `docker compose logs -f backend`
- Kiểm tra backend gọi được Ollama trên host:

```powershell
docker compose exec backend python -c "import httpx; print(httpx.get('http://host.docker.internal:11434/api/tags').status_code)"
```

Kết quả mong đợi là `200`.

## 9. Sự cố thường gặp

- **`Package libavformat was not found in the pkg-config`**: pip đang biên dịch `av`. Gỡ `av`, `faster-whisper`, `whisper-timestamped` khỏi requirements (đã làm trong bản này).
- **`unpacking to docker.io/... EOF` khi build**: Docker bị sập do thiếu RAM hoặc đầy đĩa. Đặt `.wslconfig` như mục 1, chạy `docker builder prune -f`, hoặc tắt tùy chọn containerd image store trong Docker Desktop (Settings, General).
- **`melotts requires gradio` trong pip check**: bỏ qua, không ảnh hưởng.
- **Backend báo connection refused tới Ollama**: đặt biến môi trường `OLLAMA_HOST=0.0.0.0` cho Ollama rồi khởi động lại nó.
- **Trình duyệt báo lỗi CORS**: kiểm tra `allow_origins` trong `main.py` và dùng `localhost` thống nhất.
- **`get_se` báo lỗi CUDA**: không dùng `se_extractor.get_se`; dùng `extract_se` trực tiếp.
- **Sửa code backend nhưng không có hiệu lực**: thêm `--reload` vào lệnh uvicorn hoặc chạy `docker compose restart backend`.

## 10. Thứ tự phát triển đề xuất

1. Chat văn bản qua Ollama (endpoint `POST /chat`)
2. CRUD nhân vật (SQLAlchemy + SQLite)
3. Lưu và tải lịch sử hội thoại
4. TTS bằng MeloTTS
5. Voice cloning bằng OpenVoice (`extract_se` + `ToneColorConverter`)
6. Hoàn thiện giao diện, phục vụ file audio tĩnh, giới hạn dung lượng upload, xóa audio khi xóa nhân vật
