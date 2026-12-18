import json
import re
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))


def fetch_bunjang(keyword="던스스웨덴", limit=12):
    """당근마켓/번개장터 모바일 웹 페이지에서 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    endpoints = [
        f"https://www.daangn.com/kr/buy-sell/?search={query}",
        f"https://m.bunjang.co.kr/search/products?q={query}",
    ]
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8",
        "Referer": "https://m.bunjang.co.kr/",
    }

    items = []
    error_msg = ""
    for url in endpoints:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore")
                print(f"[진단] 응답 수신 ({len(raw_text)} bytes): {url}")

                # 1) __NEXT_DATA__ JSON 추출
                match = re.search(
                    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                    raw_text,
                    re.S,
                )
                if match:
                    next_data = json.loads(match.group(1))
                    # 페이지 JSON 전체에서 pid, name, price를 가진 상품 객체 탐색
                    stack = [next_data]
                    seen = set()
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
                    if items:
                        return items, ""

                # 2) __NEXT_DATA__가 없거나 구조가 다를 때 HTML에서 /products/{pid} 직접 추출
                seen = set()
                if "daangn.com" in url:
                    # 당근마켓 JSON-LD 또는 일반 링크/스크립트 데이터 추출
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
                    if items:
                        return items, ""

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
                if items:
                    return items, ""
                print(f"[진단] '{keyword}' HTML 내에서 상품 패턴을 찾지 못했습니다.")
        except Exception as e:
            error_msg = str(e)
            print(f"[경고] 수집 실패 ({keyword} / {url}): {e}")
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
