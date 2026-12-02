import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

# ==============================================================================
# CẤU HÌNH CÁ NHÂN (BẠN TỰ SỬA THOẢI MÁI TẠI ĐÂY)
# ==============================================================================

CITY_NAME = "Đà Nẵng"
WEATHER_QUERY = "Da Nang"

# Danh sách kênh YouTube muốn theo dõi:
# Điền @handle (có dấu tiếng Việt vẫn được), link kênh, hoặc Channel ID ("UC...")
YOUTUBE_CHANNELS = [
    ("Phê Phim", "@PhêPhim"),
    ("Vui Vẻ", "@VuiVe"),
]
# Quét video mới trong 26 giờ qua (muốn test thấy video gần đây có thể đổi tạm thành 168 = 7 ngày)
YOUTUBE_LOOKBACK_HOURS = 26

# Danh sách từ khóa theo dõi trên Google News Việt Nam (bọc ngoặc kép tự động để khỏi lạc đề)
NEWS_KEYWORDS = [
    "AI Marketing",
    "Du lịch Đà Nẵng",
    "Dự án Đà Nẵng",
    "Xu hướng giới trẻ",
]
MAX_NEWS_PER_KEYWORD = 3

# ==============================================================================
# CÁC HÀM HỖ TRỢ
# ==============================================================================

VN_TZ = timezone(timedelta(hours=7))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Cookie": "CONSENT=YES+cb",
}


def http_get(url: str, timeout: int = 20, retries: int = 3) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(2)
    raise RuntimeError("Không thể tải dữ liệu từ " + url)


# ==============================================================================
# 1. THỜI TIẾT ĐÀ NẴNG (WEATHERAPI - ĐO SÁT TRẠM SÂN BAY ĐÀ NẴNG)
# ==============================================================================

def get_weather_section() -> str:
    api_key = os.environ.get("WEATHERAPI_KEY", "").strip()
    if not api_key:
        return "⚠️ <b>THỜI TIẾT:</b> Chưa thêm secret <code>WEATHERAPI_KEY</code> trên GitHub."

    params = urllib.parse.urlencode({
        "key": api_key,
        "q": WEATHER_QUERY,
        "days": 1,
        "aqi": "no",
        "alerts": "no",
        "lang": "vi",
    })
    url = "https://api.weatherapi.com/v1/forecast.json?" + params
    data = json.loads(http_get(url).decode("utf-8"))

    cur = data["current"]
    day = data["forecast"]["forecastday"][0]["day"]
    hours = data["forecast"]["forecastday"][0]["hour"]

    temp_now = round(cur["temp_c"])
    feels_now = round(cur["feelslike_c"])
    hum_now = round(cur["humidity"])
    cond_now = (cur.get("condition", {}).get("text") or "").strip()
    precip_now = float(cur.get("precip_mm", 0) or 0)

    t_min = round(day["mintemp_c"])
    t_max = round(day["maxtemp_c"])

    # Chỉ quét các giờ TỪ HIỆN TẠI ĐẾN 22h tối (không tính lại giờ đã qua)
    now_hour = datetime.now(VN_TZ).hour
    start_hour = max(7, now_hour)
    rain_hours = []
    remain_rain = 0.0
    max_chance = 0

    for h in hours:
        hour_num = int(h["time"][11:13])
        if start_hour <= hour_num <= 22:
            p = float(h.get("precip_mm", 0) or 0)
            chance = int(h.get("chance_of_rain", 0) or 0)
            will_rain = int(h.get("will_it_rain", 0) or 0)
            remain_rain += p
            if chance > max_chance:
                max_chance = chance
            # Mưa thật: lượng mưa >= 0.8mm/h, hoặc >= 0.4mm/h kèm xác suất >= 65%
            if p >= 0.8 or (p >= 0.4 and (chance >= 65 or will_rain == 1)):
                rain_hours.append(hour_num)

    if precip_now >= 0.4:
        advice = f"☔ <b>Đang có mưa ({precip_now:.1f}mm/h) — nhớ mang áo mưa!</b>"
    elif rain_hours or (remain_rain >= 2.5 and max_chance >= 60):
        if rain_hours:
            if len(rain_hours) == 1:
                khung_gio = f"tầm {rain_hours[0]}h"
            else:
                khung_gio = f"tầm {rain_hours[0]}h–{rain_hours[-1] + 1}h"
            advice = f"☔ <b>Nên mang áo mưa!</b> Dễ mưa {khung_gio} (dự báo ~{remain_rain:.1f}mm, xác suất {max_chance}%)."
        else:
            advice = f"☔ <b>Nên mang áo mưa!</b> Có khả năng mưa từ nay đến tối (~{remain_rain:.1f}mm, xác suất {max_chance}%)."
    elif remain_rain >= 0.8 and max_chance >= 50:
        advice = f"🌂 <b>Có thể mưa nhẹ thoáng qua</b> (~{remain_rain:.1f}mm) — mang áo mưa dự phòng cho chắc."
    else:
        advice = "☀️ <b>Không cần mang áo mưa</b> — từ giờ đến tối trời khô ráo."

    cond_line = f" ({html.escape(cond_now)})" if cond_now else ""
    return (
        f"🌤 <b>THỜI TIẾT {html.escape(CITY_NAME.upper())} HÔM NAY</b>\n"
        f"• Hiện tại: <b>{temp_now}°C</b>{cond_line} · Cảm giác {feels_now}°C · Độ ẩm {hum_now}%\n"
        f"• Trong ngày: {t_min}°C – {t_max}°C\n"
        f"• {advice}"
    )


# ==============================================================================
# 2. VIDEO YOUTUBE MỚI
# ==============================================================================

def resolve_channel_id(identifier: str) -> str:
    identifier = identifier.strip()
    if identifier.startswith("UC") and len(identifier) >= 20:
        return identifier

    if identifier.startswith("http"):
        parsed = urllib.parse.urlsplit(identifier)
        safe_path = urllib.parse.quote(parsed.path, safe="/@")
        page_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, safe_path, parsed.query, ""))
    else:
        handle = identifier if identifier.startswith("@") else f"@{identifier}"
        page_url = f"https://www.youtube.com/{urllib.parse.quote(handle, safe='@')}"

    page_html = http_get(page_url, timeout=20, retries=2).decode("utf-8", errors="ignore")
    for pattern in (
        r'https://www\.youtube\.com/feeds/videos\.xml\?channel_id=(UC[a-zA-Z0-9_-]{20,})',
        r'"externalId":"(UC[a-zA-Z0-9_-]{20,})"',
        r'"browseId":"(UC[a-zA-Z0-9_-]{20,})"',
    ):
        match = re.search(pattern, page_html)
        if match:
            return match.group(1)
    raise ValueError(f"Không tìm thấy Channel ID cho {identifier}")


def get_youtube_section() -> str:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=YOUTUBE_LOOKBACK_HOURS)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    lines = ["🎬 <b>VIDEO YOUTUBE MỚI</b>"]
    found = 0

    for name, ident in YOUTUBE_CHANNELS:
        try:
            cid = resolve_channel_id(ident)
            rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"
            root = ET.fromstring(http_get(rss_url, timeout=20, retries=2))

            for entry in root.findall("atom:entry", ns):
                pub_text = entry.findtext("atom:published", default="", namespaces=ns)
                if not pub_text:
                    continue
                pub_dt = datetime.fromisoformat(pub_text.replace("Z", "+00:00"))
                if pub_dt < cutoff:
                    continue

                title = entry.findtext("atom:title", default="(Không tiêu đề)", namespaces=ns).strip()
                link_el = entry.find("atom:link", ns)
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                if link:
                    lines.append(f'• <b>{html.escape(name)}:</b> <a href="{html.escape(link)}">{html.escape(title)}</a>')
                    found += 1
        except Exception as e:
            lines.append(f"• <i>Lỗi tải kênh {html.escape(name)}: {html.escape(str(e)[:60])}</i>")

    if found == 0:
        lines.append(f"• Chưa có video mới trong {YOUTUBE_LOOKBACK_HOURS}h qua.")
    return "\n".join(lines)


# ==============================================================================
# 3. TIN TỨC THEO TỪ KHÓA (GOOGLE NEWS RSS - LỌC CHÍNH XÁC CỤM TỪ)
# ==============================================================================

def get_news_section() -> str:
    lines = ["📰 <b>TIN TỨC & XU HƯỚNG (24H QUA)</b>"]
    seen_titles = set()
    total_found = 0

    for kw in NEWS_KEYWORDS:
        try:
            # Bọc cụm từ trong dấu ngoặc kép để Google News chỉ lấy bài khớp đúng chủ đề
            q = urllib.parse.quote(f'"{kw}" when:1d')
            rss_url = f"https://news.google.com/rss/search?q={q}&hl=vi&gl=VN&ceid=VN:vi"
            root = ET.fromstring(http_get(rss_url, timeout=20, retries=2))

            kw_items = []
            for item in root.findall("./channel/item"):
                raw_title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                if not raw_title or not link or raw_title in seen_titles:
                    continue
                seen_titles.add(raw_title)
                kw_items.append((raw_title, link))
                if len(kw_items) >= MAX_NEWS_PER_KEYWORD:
                    break

            if kw_items:
                lines.append(f"\n🔎 <b>{html.escape(kw)}</b>")
                for title, link in kw_items:
                    lines.append(f'• <a href="{html.escape(link)}">{html.escape(title)}</a>')
                    total_found += 1
        except Exception:
            lines.append(f"\n🔎 <b>{html.escape(kw)}</b>: <i>Tạm không tải được tin</i>")

    if total_found == 0:
        lines.append("• Hôm nay chưa có tin mới khớp các từ khóa đã chọn.")
    return "\n".join(lines)


# ==============================================================================
# 4. GỬI TIN NHẮN TELEGRAM
# ==============================================================================

def send_telegram(text: str) -> None:
    token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    chat_id = os.environ["TELEGRAM_CHAT_ID"].strip()
    api_url = f"https://api.telegram.org/bot{token}/sendMessage"

    chunks = []
    while len(text) > 3900:
        split_at = text.rfind("\n", 0, 3900)
        if split_at == -1:
            split_at = 3900
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    chunks.append(text)

    for chunk in chunks:
        payload = urllib.parse.urlencode({
            "chat_id": chat_id,
            "text": chunk,
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
        }).encode("utf-8")
        req = urllib.request.Request(api_url, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            if not result.get("ok"):
                raise RuntimeError(f"Telegram API error: {result}")


def main() -> None:
    now_str = datetime.now(VN_TZ).strftime("%d/%m/%Y · %H:%M")
    header = f"🌊 <b>BẢN TIN SÁNG · {now_str}</b>"

    sections = [header]
    for label, fn in (
        ("Thời tiết", get_weather_section),
        ("YouTube", get_youtube_section),
        ("Tin tức", get_news_section),
    ):
        try:
            sections.append(fn())
        except Exception as e:
            sections.append(f"⚠️ <b>{label}:</b> Không tải được dữ liệu ({html.escape(str(e)[:80])})")

    message = "\n\n".join(sections)
    send_telegram(message)
    print("Đã gửi bản tin Telegram thành công!")


if __name__ == "__main__":
    main()
