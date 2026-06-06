"""
Bio+AI 캐러셀 이미지 다운로더 (API 키 불필요)
- 학술 이미지: Wikimedia Commons (CC BY / CC0 필터링)
- 감성 이미지: Wikimedia Commons (CC BY / CC0 필터링)

사용법:
    python src/tools/image_downloader.py
"""

import time
import requests
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "carousel" / "01-jensen-huang" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SAFE_LICENSES = {"CC BY", "CC BY 4.0", "CC BY 3.0", "CC BY 2.0",
                 "CC0", "CC0 1.0", "Public domain", "PDM"}

HEADERS = {"User-Agent": "bio-ai-note-carousel-builder/1.0"}


def download_wikimedia_image(keyword: str, slide_num: int, label: str = "") -> bool:
    """
    Wikimedia Commons에서 CC BY / CC0 이미지만 필터링하여 다운로드.
    API 키 불필요. 상업적 이용·재배포 안전.
    """
    search_url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,           # File 네임스페이스
        "gsrsearch": keyword,
        "gsrlimit": 10,              # 10개 후보 중 라이선스 필터링
        "prop": "imageinfo",
        "iiprop": "url|thumburl|extmetadata|size",
        "iiurlwidth": 1080,          # 썸네일 URL (rate limit 없음)
        "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription",
        "format": "json",
    }

    try:
        res = requests.get(search_url, params=params, headers=HEADERS, timeout=10)
        res.raise_for_status()
    except requests.RequestException as e:
        print(f"  ❌ Wikimedia API 오류: {e}")
        return False

    pages = res.json().get("query", {}).get("pages", {})
    if not pages:
        print(f"  ❌ '{keyword}' — 검색 결과 없음")
        return False

    # 안전한 라이선스 필터링
    candidates = []
    for page in pages.values():
        info_list = page.get("imageinfo", [])
        if not info_list:
            continue
        info = info_list[0]
        meta = info.get("extmetadata", {})
        license_name = meta.get("LicenseShortName", {}).get("value", "")
        artist = meta.get("Artist", {}).get("value", "Unknown")
        url = info.get("url", "")
        thumb_url = info.get("thumburl", url)  # 썸네일 우선, 없으면 원본

        # JPG / PNG만 허용
        if not any(url.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png")):
            continue

        if any(safe in license_name for safe in SAFE_LICENSES):
            candidates.append({
                "url": thumb_url,
                "orig_url": url,
                "license": license_name,
                "artist": artist,
                "title": page.get("title", ""),
            })

    if not candidates:
        print(f"  ❌ '{keyword}' — CC BY/CC0 이미지 없음")
        return False

    target = candidates[0]

    try:
        img_res = requests.get(target["url"], headers=HEADERS, timeout=20, allow_redirects=True)
        img_res.raise_for_status()
    except requests.RequestException as e:
        print(f"  ❌ 이미지 다운로드 실패: {e}")
        return False

    content_type = img_res.headers.get("Content-Type", "")
    if "image" not in content_type:
        print(f"  ❌ 이미지가 아님 (Content-Type: {content_type})")
        print(f"     URL: {target['url']}")
        return False

    ext = Path(target.get("orig_url", target["url"])).suffix or ".jpg"
    safe_label = label.replace(" ", "_")[:30]
    filename = OUTPUT_DIR / f"slide{slide_num:02d}_{safe_label}{ext}"
    filename.write_bytes(img_res.content)

    print(f"  ✅ 저장: {filename.name}")
    print(f"     라이선스: {target['license']}  |  출처: {target['title']}")
    print(f"     📌 캡션 표기: © {target['artist']} ({target['license']})")
    return True


# ──────────────────────────────────────────
# 젠슨 황 캐러셀 #1 — 슬라이드별 키워드
# ──────────────────────────────────────────

SLIDE_PLAN = [
    # (슬라이드 번호, 라벨,            검색 키워드)
    (1,  "cover",       "Jensen Huang NVIDIA CEO"),
    (2,  "alphafold",   "AlphaFold protein structure"),
    (3,  "drug",        "drug discovery research"),
    (4,  "biology_eng", "DNA molecule structure"),
    (5,  "digital_bio", "genomics data visualization"),
    (6,  "investment",  "pharmaceutical laboratory scientist"),
    (7,  "career",      "biology student researcher laboratory"),
    (8,  "summary",     "DNA helix molecule"),
    (9,  "cta",         "green nature leaf minimal"),
]


def run():
    print(f"\n📁 저장 경로: {OUTPUT_DIR}\n")
    success, fail = 0, 0

    for slide_num, label, keyword in SLIDE_PLAN:
        print(f"── 슬라이드 {slide_num:02d} | '{keyword}'")
        ok = download_wikimedia_image(keyword, slide_num, label)
        if ok:
            success += 1
        else:
            fail += 1
        print()
        time.sleep(3)  # API 레이트 리밋 방지

    print(f"{'─'*50}")
    print(f"완료: 성공 {success}개 / 실패 {fail}개")
    if fail:
        print("💡 실패한 슬라이드는 keywords를 변경해 재시도하세요.")
    print(f"📁 {OUTPUT_DIR}")


if __name__ == "__main__":
    run()
