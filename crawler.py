import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))


def fetch_bunjang(keyword="던스스웨덴", limit=12):
    """번개장터 공개 검색 API에서 최신 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    url = f"https://api.bunjang.co.kr/api/1/find_v2.json?q={query}&order=date&page=0&n={limit}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; DUNSHubBot/1.0)",
            "Accept": "application/json",
        },
    )
    items = []
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for p in data.get("list", []):
                pid = p.get("pid")
                name = p.get("name", "던스 스웨덴 상품")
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
    except Exception as e:
        print(f"[경고] 번개장터 수집 실패: {e}")
    return items


def main():
    now_str = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    items = fetch_bunjang("던스스웨덴", limit=12)

    output = {
        "updatedAt": now_str,
        "count": len(items),
        "items": items,
    }

    with open("resales.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"resales.json 생성 완료: {len(items)}건 ({now_str})")


if __name__ == "__main__":
    main()
