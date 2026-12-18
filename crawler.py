import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))


def fetch_bunjang(keyword="던스스웨덴", limit=12):
    """번개장터 최신 검색 API에서 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    endpoints = [
        f"https://api.bunjang.co.kr/api/1/find_v3.json?q={query}&order=date&page=0&n={limit}",
        f"https://api.bunjang.co.kr/api/pms/v1/search/products?q={query}&order=date&page=0&n={limit}",
    ]
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
        "Referer": "https://m.bunjang.co.kr/",
        "Origin": "https://m.bunjang.co.kr",
    }

    items = []
    error_msg = ""
    for url in endpoints:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                product_list = data.get("list") or data.get("data", {}).get("list") or []
                for p in product_list:
                    pid = p.get("pid") or p.get("id")
                    if not pid:
                        continue
                    name = p.get("name") or p.get("title") or "던스 스웨덴 상품"
                    price_raw = p.get("price", "0")
                    try:
                        price = f"{int(price_raw):,}원"
                    except (ValueError, TypeError):
                        price = f"{price_raw}원"

                    items.append(
                        {
                            "id": f"auto-bj-{pid}",
                            "platform": "번개장터",
                            "title": name,
                            "size": "본문 확인",
                            "price": price,
                            "condition": "중고(자동수집)",
                            "uploadedAt": "최신",
                            "url": f"https://m.bunjang.co.kr/products/{pid}",
                        }
                    )
                if items:
                    return items, ""
        except Exception as e:
            error_msg = str(e)
            print(f"[경고] 번개장터 수집 실패 ({keyword} / {url}): {e}")
    return items, error_msg


def main():
    now_str = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    items = []
    last_error = ""

    # 붙여쓰기 → 띄어쓰기 → 영문 순서로 재시도
    for kw in ["던스스웨덴", "던스 스웨덴", "DUNS sweden"]:
        found, err = fetch_bunjang(kw, limit=12)
        if err:
            last_error = err
        if found:
            items = found
            print(f"[성공] '{kw}' 키워드로 {len(items)}건 수집 완료")
            break

    # 403 차단 등으로 0건이 수집된 경우, 기존 resales.json 데이터가 있다면 덮어쓰지 않고 유지
    if not items:
        try:
            with open("resales.json", "r", encoding="utf-8") as f:
                existing = json.load(f)
            if isinstance(existing.get("items"), list) and len(existing["items"]) > 0:
                print(
                    f"[유지] 신규 수집 실패({last_error})로 기존 데이터 {len(existing['items'])}건을 유지합니다."
                )
                return
        except Exception:
            pass

    output = {
        "updatedAt": now_str,
        "count": len(items),
        "items": items,
    }
    if not items and last_error:
        output["note"] = f"수집 실패 사유: {last_error}"

    with open("resales.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"resales.json 생성 완료: {len(items)}건 ({now_str})")


if __name__ == "__main__":
    main()
