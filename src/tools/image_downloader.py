"""
Bio+AI 캐러셀 이미지 다운로더
- 학술 이미지: Europe PMC (CC BY / CC0만 필터링)
- 감성 이미지: Unsplash (약관 준수 다운로드 추적 포함)

사용법:
    python image_downloader.py

환경변수 (.env):
    UNSPLASH_ACCESS_KEY=your_key_here
"""

import os
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

OUTPUT_DIR = Path(__file__).parent.parent / "carousel" / "01-jensen-huang" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ──────────────────────────────────────────
# 1. 학술 이미지 (Europe PMC — CC BY / CC0)
# ──────────────────────────────────────────

def download_academic_image(keyword: str, slide_num: int) -> bool:
    """
    Europe PMC에서 CC BY 또는 CC0 라이선스 논문의 이미지만 다운로드.
    상업적 이용·재배포 모두 안전.
    """
    clean_keyword = keyword.replace(" ", " AND ")
    query = f'({clean_keyword}) AND (LICENSE:"cc-by" OR LICENSE:"cc0") HAS_LAB_EDITIONS:y'
    url = f"https://europepmc.org/RestWebService/v1/search?query={query}&format=json&resultType=lite"

    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
    except requests.RequestException as e:
        print(f"❌ Europe PMC API 오류: {e}")
        return False

    results = res.json().get("resultList", {}).get("result", [])
    if not results:
        print(f"❌ '{keyword}' — CC BY/CC0 논문 이미지 없음")
        return False

    pmcid = results[0].get("pmcid")
    if not pmcid:
        print(f"❌ PMC ID 없음")
        return False

    img_list_url = f"https://europepmc.org/RestWebService/v1/{pmcid}/images"
    try:
        img_res = requests.get(img_list_url, timeout=10)
        img_res.raise_for_status()
    except requests.RequestException as e:
        print(f"❌ 이미지 목록 요청 실패: {e}")
        return False

    images = img_res.json().get("downloadableValues", [])
    if not images:
        print(f"❌ 다운로드 가능한 이미지 없음 (PMCID: {pmcid})")
        return False

    target_url = images[0].get("largeUrl")
    if not target_url:
        print(f"❌ 이미지 URL 없음")
        return False

    try:
        img_bytes = requests.get(target_url, timeout=15).content
    except requests.RequestException as e:
        print(f"❌ 이미지 다운로드 실패: {e}")
        return False

    filename = OUTPUT_DIR / f"slide{slide_num:02d}_academic_{pmcid}.jpg"
    filename.write_bytes(img_bytes)
    print(f"✅ [학술·CC BY/CC0] 슬라이드 {slide_num} → {filename.name}  (PMCID: {pmcid})")
    return True


# ──────────────────────────────────────────
# 2. 감성 이미지 (Unsplash — 약관 준수)
# ──────────────────────────────────────────

def download_unsplash_image(keyword: str, slide_num: int) -> bool:
    """
    Unsplash에서 이미지 다운로드.
    ⚠️  Unsplash API 약관: download_location 호출 필수 (누락 시 API 키 차단 위험).
    """
    access_key = os.getenv("UNSPLASH_ACCESS_KEY")
    if not access_key:
        print("❌ UNSPLASH_ACCESS_KEY 환경변수 없음 (.env 확인)")
        return False

    headers = {"Authorization": f"Client-ID {access_key}"}
    search_url = f"https://api.unsplash.com/search/photos?query={keyword}&per_page=1&orientation=portrait"

    try:
        res = requests.get(search_url, headers=headers, timeout=10)
        res.raise_for_status()
    except requests.RequestException as e:
        print(f"❌ Unsplash API 오류: {e}")
        return False

    results = res.json().get("results", [])
    if not results:
        print(f"❌ '{keyword}' — Unsplash 검색 결과 없음")
        return False

    image_data = results[0]

    # ⚠️ Unsplash 약관 필수: 다운로드 추적 호출
    track_url = image_data["links"]["download_location"]
    requests.get(track_url, headers=headers, timeout=10)

    img_url = image_data["urls"]["regular"]
    photographer = image_data["user"]["name"]
    photo_id = image_data["id"]

    try:
        img_bytes = requests.get(img_url, timeout=15).content
    except requests.RequestException as e:
        print(f"❌ 이미지 다운로드 실패: {e}")
        return False

    filename = OUTPUT_DIR / f"slide{slide_num:02d}_unsplash_{photo_id}.jpg"
    filename.write_bytes(img_bytes)
    print(f"✅ [Unsplash] 슬라이드 {slide_num} → {filename.name}  (Photo by {photographer})")
    print(f"   📌 인스타 캡션에 'Photo by {photographer} on Unsplash' 표기 권장")
    return True


# ──────────────────────────────────────────
# 젠슨 황 캐러셀 #1 슬라이드별 키워드 매핑
# ──────────────────────────────────────────

SLIDE_PLAN = [
    # (슬라이드 번호, 소스, 키워드)
    (1, "unsplash",  "futuristic biology technology"),      # 표지 — 감성 배경
    (2, "academic",  "protein structure AlphaFold"),        # AlphaFold 논문 이미지
    (3, "academic",  "drug discovery artificial intelligence"),  # 신약 AI
    (4, "unsplash",  "pharmaceutical research laboratory"), # 연구소 감성
    (5, "unsplash",  "digital biology data visualization"), # 디지털 바이오
    (6, "unsplash",  "biotech startup innovation"),         # 커리어 이미지
    (7, "unsplash",  "scientist future technology"),        # 미래 감성
    (8, "unsplash",  "notebook checklist minimal"),         # 저장 슬라이드
    (9, "unsplash",  "green nature minimal background"),    # CTA 배경
]


def run():
    print(f"\n📁 저장 경로: {OUTPUT_DIR}\n")
    success, fail = 0, 0

    for slide_num, source, keyword in SLIDE_PLAN:
        print(f"── 슬라이드 {slide_num} | {source.upper()} | '{keyword}'")
        if source == "academic":
            ok = download_academic_image(keyword, slide_num)
        else:
            ok = download_unsplash_image(keyword, slide_num)

        if ok:
            success += 1
        else:
            fail += 1
        print()

    print(f"완료: 성공 {success}개 / 실패 {fail}개")
    if fail:
        print("💡 실패한 슬라이드는 키워드를 바꿔서 재시도하거나 직접 다운로드하세요.")


if __name__ == "__main__":
    run()
