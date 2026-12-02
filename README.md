<div align="center">

# 🌊 Morning Radar — Personal Briefing & 24/7 Telegram Bot

**Hệ thống tổng hợp bản tin sáng tự động & trợ lý tra cứu tức thì qua Telegram — vận hành Serverless 24/7 với chi phí 0đ.**

<img src="https://img.shields.io/badge/Python-3.11%20Stdlib-0b1428?style=flat-square&logo=python&logoColor=64dfdf" alt="Python" />
<img src="https://img.shields.io/badge/GitHub%20Actions-Scheduled%20Cron-0b1428?style=flat-square&logo=githubactions&logoColor=c77dff" alt="GitHub Actions" />
<img src="https://img.shields.io/badge/Cloudflare%20Workers-24%2F7%20Webhook-0b1428?style=flat-square&logo=cloudflareworkers&logoColor=64dfdf" alt="Cloudflare Workers" />
<img src="https://img.shields.io/badge/Telegram-Bot%20API-0b1428?style=flat-square&logo=telegram&logoColor=c77dff" alt="Telegram Bot" />

</div>

---

## ✦ Tính năng nổi bật

- **🌤 Thời tiết Đà Nẵng chuẩn thực tế (WeatherAPI):** Quét dự báo từng giờ từ thời điểm hiện tại đến 22h tối và lọc theo ngưỡng lượng mưa thật để cảnh báo chính xác có cần mang áo mưa hay không (loại bỏ lỗi báo mưa phùn ảo).
- **🎬 Theo dõi kênh YouTube qua RSS:** Tự động quét video mới đăng trong 26 giờ qua từ các kênh yêu thích; hỗ trợ nhận diện trực tiếp `@handle` (kể cả tiếng Việt có dấu), link kênh hoặc `Channel ID`.
- **📰 Radar tin tức & xu hướng (Google News RSS):** Tổng hợp bài báo mới nhất trong 24h theo danh sách từ khóa tùy chọn, lọc khớp chính xác cụm từ để tránh tin lạc đề.
- **⚡ Tương tác 2 chiều 24/7 trên Telegram:** Tra cứu thời tiết, tìm tin nóng tức thì, và **thêm/xóa kênh YouTube hoặc từ khóa ngay trong khung chat** — hệ thống tự động đồng bộ vào `config.json` qua GitHub API mà không cần mở máy tính.

---

## ✦ Kiến trúc hệ thống

Hệ thống kết hợp **GitHub Actions** (chạy định kỳ miễn phí) và **Cloudflare Workers** (xử lý Webhook 24/7, phản hồi `200 OK` tức thì không bị trễ hay lặp tin), cùng đọc chung một file cấu hình duy nhất là `config.json`.

```mermaid
flowchart LR
    A["GitHub Actions (06:05 GMT+7)"] --> B["bot.py (Python Stdlib)"]
    C["Telegram User (/tin, /tt, /tim, /them, /xoa)"] --> D["Cloudflare Workers (Webhook 24/7)"]
    D -->|"/tin (workflow_dispatch)"| A
    D -->|"/them, /xoa (Contents API)"| E["config.json (Single Source of Truth)"]
    D -->|"/tt, /tim (Instant Reply)"| C
    E --> B
    B -->|"WeatherAPI + YouTube RSS + Google News RSS"| C
```

---

## ✦ Bảng lệnh Telegram

| Lệnh | Chức năng | Tốc độ phản hồi |
| :--- | :--- | :--- |
| `/tin` | Kích hoạt bản tin đầy đủ (Thời tiết + YouTube + Google News) | ~15 giây |
| `/tt` | Xem nhanh thời tiết Đà Nẵng lúc này & cảnh báo áo mưa | ~1–2 giây |
| `/tim <từ khóa>` | Tìm nhanh 5 tin nóng (Google News & tự động dự phòng Bing News) | ~1–2 giây |
| `/ds` | Xem toàn bộ danh sách kênh YouTube & từ khóa đang theo dõi | ~1 giây |
| `/them <@kênh / từ khóa>` | Thêm kênh YouTube (`@handle`) hoặc từ khóa mới vào `config.json` | ~1–2 giây |
| `/xoa <@kênh / từ khóa>` | Xóa kênh YouTube hoặc từ khóa khỏi danh sách theo dõi | ~1–2 giây |
| `/help` | Hiển thị hướng dẫn nhanh các lệnh | Tức thì |

---

## ✦ Cấu trúc dự án

```text
morning-radar/
├── .github/workflows/
│   └── daily.yml       # Lịch chạy tự động 06:05 sáng (GMT+7) & kích hoạt thủ công
├── bot.py              # Script Python thuần (không cần cài thư viện ngoài)
├── config.json         # File cấu hình trung tâm (đồng bộ 2 chiều với Telegram)
└── README.md           # Tài liệu giới thiệu dự án
```

---

## ✦ Công nghệ & Bảo mật

- **Backend / Automation:** Python 3.11 (100% Standard Library), GitHub Actions, GitHub REST API (`workflow_dispatch` & `contents`).
- **Serverless Webhook:** Cloudflare Workers (`ctx.waitUntil` xử lý nền bất đồng bộ).
- **Nguồn dữ liệu:** WeatherAPI, YouTube Atom RSS, Google News RSS & Bing News RSS.
- **Bảo mật:** Toàn bộ API Key và Token được lưu trong GitHub Secrets & biến môi trường; Webhook khóa cứng chỉ phản hồi đúng `CHAT_ID` chính chủ.

---

<div align="center">
  <sub>Built by <a href="https://github.com/dnh2506-del">Han Dang</a> · Marketing · Digital Strategy · Interactive Web Lab</sub>
</div>
