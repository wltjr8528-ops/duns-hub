import json
import re
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))


def _make_headers(referer="https://www.daangn.com/"):
    return {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
        "Referer": referer,
    }


def fetch_daangn(keyword="던스스웨덴", limit=4):
    """당근마켓 모바일 웹 페이지에서 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    url = f"https://www.daangn.com/kr/buy-sell/?search={query}"
    items = []
    seen = set()
    req = urllib.request.Request(url, headers=_make_headers("https://www.daangn.com/"))
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
            for m in re.finditer(
                r'href="(/kr/buy-sell/[^"]+-[0-9a-zA-Z]+/)"[^>]*>(.*?)</a>',
                raw_text,
                re.S,
            ):
                href = m.group(1)
                if href in seen:
                    continue
                seen.add(href)
                block = re.sub(r"<[^>]+>", " ", m.group(2))
                block = re.sub(r"\s+", " ", block).strip()
                if not block or len(block) < 3:
                    continue
                price_m = re.search(r"([\d,]+)\s*원", block)
                price = price_m.group(0) if price_m else "가격 본문 확인"
                title = block.replace(price, "").strip()[:60] if price_m else block[:60]
                items.append(
                    {
                        "id": f"auto-dg-{abs(hash(href)) % 100000000}",
                        "platform": "당근마켓",
                        "title": title,
                        "size": "본문 확인",
                        "price": price,
                        "condition": "중고(자동수집)",
                        "uploadedAt": "최신",
                        "url": f"https://www.daangn.com{href}",
                    }
                )
                if len(items) >= limit:
                    break
    except Exception as e:
        print(f"[경고] 당근마켓 수집 실패 ({keyword}): {e}")
    return items


def fetch_bunjang(keyword="던스스웨덴", limit=2):
    """번개장터 검색 페이지에서 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    url = f"https://m.bunjang.co.kr/search/products?q={query}"
    items = []
    seen = set()
    req = urllib.request.Request(url, headers=_make_headers("https://m.bunjang.co.kr/"))
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
            match = re.search(
                r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                raw_text,
                re.S,
            )
            if match:
                next_data = json.loads(match.group(1))
                stack = [next_data]
                while stack and len(items) < limit:
                    node = stack.pop()
                    if isinstance(node, dict):
                        pid = node.get("pid") or node.get("productId")
                        name = node.get("name") or node.get("title")
                        price_raw = node.get("price")
                        if pid and name and price_raw is not None and str(pid) not in seen:
                            seen.add(str(pid))
                            try:
                                price = f"{int(price_raw):,}원"
                            except (ValueError, TypeError):
                                price = f"{price_raw}원"
                            items.append(
                                {
                                    "id": f"auto-bj-{pid}",
                                    "platform": "번개장터",
                                    "title": str(name),
                                    "size": "본문 확인",
                                    "price": price,
                                    "condition": "중고(자동수집)",
                                    "uploadedAt": "최신",
                                    "url": f"https://m.bunjang.co.kr/products/{pid}",
                                }
                            )
                        else:
                            stack.extend(node.values())
                    elif isinstance(node, list):
                        stack.extend(node)
            if not items:
                for m in re.finditer(r'href="/products/(\d+)[^"]*"[^>]*>(.*?)</a>', raw_text, re.S):
                    pid = m.group(1)
                    if pid in seen:
                        continue
                    seen.add(pid)
                    block = re.sub(r"<[^>]+>", " ", m.group(2))
                    block = re.sub(r"\s+", " ", block).strip()
                    price_m = re.search(r"([\d,]+)\s*원", block)
                    price = price_m.group(0) if price_m else "가격 본문 확인"
                    title = block[:60] if block else f"던스 스웨덴 상품 ({pid})"
                    items.append(
                        {
                            "id": f"auto-bj-{pid}",
                            "platform": "번개장터",
                            "title": title,
                            "size": "본문 확인",
                            "price": price,
                            "condition": "중고(자동수집)",
                            "uploadedAt": "최신",
                            "url": f"https://m.bunjang.co.kr/products/{pid}",
                        }
                    )
                    if len(items) >= limit:
                        break
    except Exception as e:
        print(f"[경고] 번개장터 수집 실패 ({keyword}): {e}")
    return items


def fetch_joongna(keyword="던스스웨덴", limit=2):
    """중고나라 웹 검색 페이지에서 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    url = f"https://web.joongna.com/search/{query}"
    items = []
    seen = set()
    req = urllib.request.Request(url, headers=_make_headers("https://web.joongna.com/"))
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
            for m in re.finditer(r'href="(/product/\d+)"[^>]*>(.*?)</a>', raw_text, re.S):
                href = m.group(1)
                if href in seen:
                    continue
                seen.add(href)
                block = re.sub(r"<[^>]+>", " ", m.group(2))
                block = re.sub(r"\s+", " ", block).strip()
                if not block or len(block) < 3:
                    continue
                price_m = re.search(r"([\d,]+)\s*원", block)
                price = price_m.group(0) if price_m else "가격 본문 확인"
                title = block.replace(price, "").strip()[:60] if price_m else block[:60]
                items.append(
                    {
                        "id": f"auto-jn-{href.split('/')[-1]}",
                        "platform": "중고나라/카페",
                        "title": title,
                        "size": "본문 확인",
                        "price": price,
                        "condition": "중고(자동수집)",
                        "uploadedAt": "최신",
                        "url": f"https://web.joongna.com{href}",
                    }
                )
                if len(items) >= limit:
                    break
    except Exception as e:
        print(f"[경고] 중고나라 수집 실패 ({keyword}): {e}")
    return items


def fetch_mnkl(limit=2):
    """뭉클 리마켓 DUNS Sweden 카테고리에서 매물을 수집합니다."""
    url = "https://mnkl.co.kr/category/duns-sweden/254/"
    items = []
    seen = set()
    req = urllib.request.Request(url, headers=_make_headers("https://mnkl.co.kr/"))
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode("utf-8", errors="ignore")
            for m in re.finditer(
                r'href="(/product/[^"]+/\d+/[^"]*)"[^>]*>(.*?)</a>',
                raw_text,
                re.S,
            ):
                href = m.group(1)
                if href in seen:
                    continue
                seen.add(href)
                block = re.sub(r"<[^>]+>", " ", m.group(2))
                block = re.sub(r"\s+", " ", block).strip()
                if not block or len(block) < 3:
                    continue
                price_m = re.search(r"([\d,]+)\s*원", block)
                price = price_m.group(0) if price_m else "가격 본문 확인"
                title = block.replace(price, "").strip()[:60] if price_m else block[:60]
                items.append(
                    {
                        "id": f"auto-mk-{abs(hash(href)) % 100000000}",
                        "platform": "뭉클 리마켓",
                        "title": title,
                        "size": "본문 확인",
                        "price": price,
                        "condition": "리마켓(자동수집)",
                        "uploadedAt": "최신",
                        "url": f"https://mnkl.co.kr{href}",
                    }
                )
                if len(items) >= limit:
                    break
    except Exception as e:
        print(f"[경고] 뭉클 리마켓 수집 실패: {e}")
    return items


def main():
    now_str = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
    # 목표 비율 4 : 2 : 2 : 2 (당근마켓 4, 번개장터 2, 중고나라/카페 2, 뭉클 리마켓 2)
    daangn_items = []
    bunjang_items = []
    joongna_items = []
    mnkl_items = fetch_mnkl(limit=2)

    for kw in ["던스스웨덴", "던스 스웨덴", "DUNS sweden"]:
        if len(daangn_items) < 4:
            daangn_items.extend(fetch_daangn(kw, limit=4 - len(daangn_items)))
        if len(bunjang_items) < 2:
            bunjang_items.extend(fetch_bunjang(kw, limit=2 - len(bunjang_items)))
        if len(joongna_items) < 2:
            joongna_items.extend(fetch_joongna(kw, limit=2 - len(joongna_items)))

    items = daangn_items[:4] + bunjang_items[:2] + joongna_items[:2] + mnkl_items[:2]
    print(
        f"[비율 수집 완료] 당근:{len(daangn_items)} / 번개:{len(bunjang_items)} / "
        f"중고나라:{len(joongna_items)} / 뭉클:{len(mnkl_items)}"
    )

    if not items:
        try:
            with open("resales.json", "r", encoding="utf-8") as f:
                existing = json.load(f)
            if isinstance(existing.get("items"), list) and len(existing["items"]) > 0:
                print(f"[유지] 신규 수집 실패로 기존 데이터 {len(existing['items'])}건을 유지합니다.")
                return
        except Exception:
            pass

    output = {
        "updatedAt": now_str,
        "count": len(items),
        "ratio": "4:2:2:2",
        "items": items,
    }

    with open("resales.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"resales.json 생성 완료: {len(items)}건 ({now_str})")


if __name__ == "__main__":
    main()
