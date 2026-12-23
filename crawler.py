import json
import re
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))

MONITOR_STORES = [
    {
        "id": "auto-st-1",
        "storeName": "포레포레",
        "region": "domestic",
        "url": "https://www.foretforet.com/shop/shopbrand.html?type=N&xcode=021&mcode=001&scode=090",
    },
    {
        "id": "auto-st-2",
        "storeName": "해피리틀애틱",
        "region": "domestic",
        "url": "https://happylittleattic.kr/collections/duns-sweden",
    },
    {
        "id": "auto-st-3",
        "storeName": "커들리버니",
        "region": "domestic",
        "url": "https://cuddlybunny.co.kr/product/list.html?cate_no=72",
    },
    {
        "id": "auto-st-4",
        "storeName": "뭉클 (mnkl.)",
        "region": "domestic",
        "url": "https://mnkl.co.kr/category/duns-sweden/254/",
    },
    {
        "id": "auto-st-5",
        "storeName": "루리 (rulii)",
        "region": "domestic",
        "url": "https://m.rulii.co.kr/product/list_thumb.html?cate_no=338",
    },
    {
        "id": "auto-st-6",
        "storeName": "구름 (gurm)",
        "region": "domestic",
        "url": "https://www.gurm.kr/product/list.html?cate_no=70",
    },
    {
        "id": "auto-st-7",
        "storeName": "블링앤온 (Bling&On)",
        "region": "domestic",
        "url": "https://www.blingandon.com/untitled-18",
    },
    {
        "id": "auto-st-8",
        "storeName": "DUNS Sweden 공식몰",
        "region": "global",
        "url": "https://www.officialdunssweden.se/",
    },
]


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


def _parse_daangn_html(raw_text, seen, limit):
    """당근마켓 HTML(a 태그 + script 내 JSON 데이터)에서 매물을 이중 추출합니다."""
    items = []

    # 1차: /kr/buy-sell/ 및 /articles/ 링크 기반 HTML 파싱
    link_patterns = [
        r'href="(/kr/buy-sell/[^"?#]+)"[^>]*>(.*?)</a>',
        r'href="(/articles/\d+[^"?#]*)"[^>]*>(.*?)</a>',
    ]
    for pat in link_patterns:
        for m in re.finditer(pat, raw_text, re.S):
            href = m.group(1)
            if href in seen or "/buy-sell/?" in href:
                continue
            inner_html = m.group(2)
            img_m = re.search(r'<img[^>]+src="([^"]+)"', inner_html, re.I)
            image = img_m.group(1).strip() if img_m else ""
            block = re.sub(r"<[^>]+>", " ", inner_html)
            block = re.sub(r"\s+", " ", block).strip()
            if not block or len(block) < 3:
                continue
            seen.add(href)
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
                    "image": image,
                    "url": f"https://www.daangn.com{href}",
                }
            )
            if len(items) >= limit:
                return items

    # 2차: JSON(application/ld+json 또는 스크립트 내 href/title/price) 폴백 파싱
    for m in re.finditer(
        r'"href"\s*:\s*"(/kr/buy-sell/[^"]+)"[^}]{0,400}"title"\s*:\s*"([^"]+)"',
        raw_text,
    ):
        href, title = m.group(1), m.group(2)
        if href in seen:
            continue
        seen.add(href)
        ctx = raw_text[m.start() : m.start() + 800]
        price_m = re.search(r'"price"\s*:\s*"?(\d+(?:\.\d+)?)"?', ctx)
        if price_m:
            try:
                price = f"{int(float(price_m.group(1))):,}원"
            except ValueError:
                price = "가격 본문 확인"
        else:
            price = "가격 본문 확인"
        img_m = re.search(r'"thumbnail"\s*:\s*"(https?:[^"]+)"', ctx)
        image = img_m.group(1).replace("\\/", "/") if img_m else ""
        items.append(
            {
                "id": f"auto-dg-{abs(hash(href)) % 100000000}",
                "platform": "당근마켓",
                "title": title.strip()[:60],
                "size": "본문 확인",
                "price": price,
                "condition": "중고(자동수집)",
                "uploadedAt": "최신",
                "image": image,
                "url": f"https://www.daangn.com{href}",
            }
        )
        if len(items) >= limit:
            break

    return items


def fetch_daangn(keyword="던스스웨덴", limit=4):
    """당근마켓 모바일/웹 검색 페이지 여러 경로를 순차 시도해 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    urls = [
        f"https://www.daangn.com/kr/buy-sell/?search={query}",
        f"https://www.daangn.com/search/{query}",
    ]
    items = []
    seen = set()
    for url in urls:
        if len(items) >= limit:
            break
        req = urllib.request.Request(url, headers=_make_headers("https://www.daangn.com/"))
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore")
                parsed = _parse_daangn_html(raw_text, seen, limit - len(items))
                items.extend(parsed)
                print(f"[당근 체크] {url} -> {len(parsed)}건 (HTML {len(raw_text)} bytes)")
        except Exception as e:
            print(f"[경고] 당근마켓 수집 실패 ({url}): {e}")
    return items


def fetch_bunjang(keyword="던스스웨덴", limit=2):
    """번개장터 API + 모바일 웹 검색 페이지를 순차 시도해 매물을 수집합니다."""
    query = urllib.parse.quote(keyword)
    items = []
    seen = set()

    # 1차: 공식 검색 API (최신 v2/v1 엔드포인트 순차 시도)
    api_urls = [
        f"https://api.bunjang.co.kr/api/1/find_v2.json?q={query}&order=date&page=0&n={limit * 3}&version=4",
        f"https://api.bunjang.co.kr/api/pms/v3/search/product?q={query}&order=date&page=0&n={limit * 3}",
        f"https://api.bunjang.co.kr/api/1/search/products.json?q={query}&order=date&page=0&n={limit * 3}",
    ]
    for api_url in api_urls:
        if len(items) >= limit:
            break
        headers = _make_headers("https://m.bunjang.co.kr/")
        headers["Accept"] = "application/json, text/plain, */*"
        req = urllib.request.Request(api_url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                node_list = data.get("list") or data.get("data", {}).get("list") or []
                for node in node_list:
                    pid = node.get("pid")
                    name = node.get("name")
                    price_raw = node.get("price")
                    image = str(node.get("product_image") or "").replace("{res}", "292")
                    if not pid or not name or str(pid) in seen:
                        continue
                    seen.add(str(pid))
                    try:
                        price = f"{int(price_raw):,}원" if price_raw is not None else "가격 본문 확인"
                    except (ValueError, TypeError):
                        price = f"{price_raw}원"
                    items.append(
                        {
                            "id": f"auto-bj-{pid}",
                            "platform": "번개장터",
                            "title": str(name).strip()[:60],
                            "size": "본문 확인",
                            "price": price,
                            "condition": "중고(자동수집)",
                            "uploadedAt": "최신",
                            "image": image,
                            "url": f"https://m.bunjang.co.kr/products/{pid}",
                        }
                    )
                    if len(items) >= limit:
                        break
        except Exception as e:
            print(f"[경고] 번개장터 API 수집 실패 ({keyword}): {e}")

    # 2차: 모바일 웹 검색 페이지 HTML/JSON 폴백 파싱
    if len(items) < limit:
        web_url = f"https://m.bunjang.co.kr/search/products?q={query}"
        req = urllib.request.Request(web_url, headers=_make_headers("https://m.bunjang.co.kr/"))
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore")
                parsed_count = 0
                for m in re.finditer(r'href="(/products/(\d+)[^"]*)"[^>]*>(.*?)</a>', raw_text, re.S):
                    href, pid = m.group(1), m.group(2)
                    if pid in seen:
                        continue
                    inner_html = m.group(3)
                    img_m = re.search(r'<img[^>]+src="([^"]+)"', inner_html, re.I)
                    image = img_m.group(1).strip() if img_m else ""
                    block = re.sub(r"<[^>]+>", " ", inner_html)
                    block = re.sub(r"\s+", " ", block).strip()
                    if not block or len(block) < 3:
                        continue
                    seen.add(pid)
                    price_m = re.search(r"([\d,]+)\s*원", block)
                    price = price_m.group(0) if price_m else "가격 본문 확인"
                    title = block.replace(price, "").strip()[:60] if price_m else block[:60]
                    items.append(
                        {
                            "id": f"auto-bj-{pid}",
                            "platform": "번개장터",
                            "title": title,
                            "size": "본문 확인",
                            "price": price,
                            "condition": "중고(자동수집)",
                            "uploadedAt": "최신",
                            "image": image,
                            "url": f"https://m.bunjang.co.kr{href}",
                        }
                    )
                    parsed_count += 1
                    if len(items) >= limit:
                        break
                print(f"[번개 웹 체크] {web_url} -> {parsed_count}건 (HTML {len(raw_text)} bytes)")
        except Exception as e:
            print(f"[경고] 번개장터 웹 수집 실패 ({keyword}): {e}")

    return items


def fetch_joongna(keyword="던스스웨덴", limit=2):
    """중고나라 웹 검색 페이지에서 매물과 썸네일 이미지를 수집합니다."""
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
                inner_html = m.group(2)
                img_m = re.search(r'<img[^>]+src="([^"]+)"', inner_html, re.I)
                image = img_m.group(1).strip() if img_m else ""
                block = re.sub(r"<[^>]+>", " ", inner_html)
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
                        "image": image,
                        "url": f"https://web.joongna.com{href}",
                    }
                )
                if len(items) >= limit:
                    break
    except Exception as e:
        print(f"[경고] 중고나라 수집 실패 ({keyword}): {e}")
    return items


def fetch_mnkl(limit=2):
    """뭉클 리마켓 DUNS Sweden 카테고리(PC/모바일/리스트)에서 매물을 순차 수집합니다."""
    urls = [
        "https://mnkl.co.kr/category/duns-sweden/254/",
        "https://m.mnkl.co.kr/category/duns-sweden/254/",
        "https://mnkl.co.kr/product/list.html?cate_no=254",
    ]
    items = []
    seen = set()
    patterns = [
        r'href=["\']((?:https?://(?:www\.|m\.)?mnkl\.co\.kr)?/product/[^"\'#?]+/\d+/[^"\'#?]*(?:\?[^"\']*)?)["\'][^>]*>(.*?)</a>',
        r'href=["\']((?:https?://(?:www\.|m\.)?mnkl\.co\.kr)?/product/detail\.html\?[^"\']*product_no=\d+[^"\']*)["\'][^>]*>(.*?)</a>',
        r'href=["\']((?:https?://(?:www\.|m\.)?mnkl\.co\.kr)?/product/[^"\']+/\d+/?(?:\?[^"\']*)?)["\'][^>]*>(.*?)</a>',
    ]

    for url in urls:
        if len(items) >= limit:
            break
        req = urllib.request.Request(url, headers=_make_headers("https://mnkl.co.kr/"))
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_text = resp.read().decode("utf-8", errors="ignore")
                before_cnt = len(items)
                for pat in patterns:
                    if len(items) >= limit:
                        break
                    for m in re.finditer(pat, raw_text, re.S | re.I):
                        href = m.group(1)
                        if "/category/" in href or href in seen:
                            continue
                        seen.add(href)
                        inner_html = m.group(2)
                        img_m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', inner_html, re.I)
                        image = img_m.group(1).strip() if img_m else ""
                        if not image:
                            # 링크 주변(앞뒤 400자)에서 상품 썸네일 이미지 탐색
                            ctx = raw_text[max(0, m.start() - 400) : min(len(raw_text), m.end() + 400)]
                            ctx_img = re.search(r'<img[^>]+src=["\']([^"\']*(?:product|web/product)[^"\']*)["\']', ctx, re.I)
                            if ctx_img:
                                image = ctx_img.group(1).strip()
                        if image.startswith("//"):
                            image = "https:" + image
                        elif image.startswith("/"):
                            image = "https://mnkl.co.kr" + image
                        block = re.sub(r"<[^>]+>", " ", inner_html)
                        block = re.sub(r"\s+", " ", block).strip()
                        if not block or len(block) < 2:
                            ctx_txt = re.sub(r"<[^>]+>", " ", raw_text[max(0, m.start() - 250) : min(len(raw_text), m.end() + 350)])
                            block = re.sub(r"\s+", " ", ctx_txt).strip()
                        if not block or len(block) < 2:
                            continue
                        price_m = re.search(r"([\d,]+)\s*원", block)
                        price = price_m.group(0) if price_m else "가격 본문 확인"
                        title = block.replace(price, "").strip()[:60] if price_m else block[:60]
                        full_url = href if href.startswith("http") else f"https://mnkl.co.kr{href}"
                        items.append(
                            {
                                "id": f"auto-mk-{abs(hash(href)) % 100000000}",
                                "platform": "뭉클 리마켓",
                                "title": title,
                                "size": "본문 확인",
                                "price": price,
                                "condition": "리마켓(자동수집)",
                                "uploadedAt": "최신",
                                "image": image,
                                "url": full_url,
                            }
                        )
                        if len(items) >= limit:
                            break
                print(f"[뭉클 체크] {url} -> {len(items) - before_cnt}건 (HTML {len(raw_text)} bytes)")
        except Exception as e:
            print(f"[경고] 뭉클 리마켓 수집 실패 ({url}): {e}")
    return items


def extract_notice_schedule(plain, now_dt):
    """공지·팝업·본문 텍스트에서 실제 오픈/재오픈 날짜와 문구를 추출합니다."""
    keywords = r"(오픈|재오픈|재입고|리오더|프리오더|취소분|반품분|open|restock|pre-?order|coming\s*soon|drop)"
    date_pat = re.compile(
        r"(?:(20\d{2})[.\-/년]\s*)?(\d{1,2})[.\-/월]\s*(\d{1,2})일?"
        r"(?:\s*(\d{1,2})\s*[:시]\s*(\d{2})?)?"
    )

    for m in re.finditer(keywords, plain, re.I):
        start = max(0, m.start() - 40)
        end = min(len(plain), m.end() + 80)
        snippet = re.sub(r"\s+", " ", plain[start:end]).strip()
        dm = date_pat.search(snippet)
        if not dm:
            continue
        year = int(dm.group(1)) if dm.group(1) else now_dt.year
        month = int(dm.group(2))
        day = int(dm.group(3))
        if not (1 <= month <= 12 and 1 <= day <= 31):
            continue
        hour = int(dm.group(4)) if dm.group(4) and int(dm.group(4)) < 24 else 10
        minute = int(dm.group(5)) if dm.group(5) and int(dm.group(5)) < 60 else 0
        is_restock = bool(re.search(r"재입고|리오더|취소분|반품분|restock", snippet, re.I))
        return {
            "date": f"{year:04d}-{month:02d}-{day:02d}",
            "time": f"{hour:02d}:{minute:02d}",
            "snippet": snippet[:70],
            "is_restock": is_restock,
        }
    return None


def extract_popup_image(html, base_url):
    """HTML에서 팝업/공지/배너 이미지 URL을 추출합니다 (작은 아이콘·로고 제외)."""
    ignore_re = re.compile(
        r"(?:icon|ico|btn|button|logo|arrow|bullet|sprite|badge|emoji|megaphone|speaker|common/|\.svg(?:\?|$))",
        re.I,
    )
    patterns = [
        r'<img[^>]+(?:class|id|alt|src)=["\'][^"\']*(?:popup|pop|layer|notice|modal|event_pop)[^"\']*["\'][^>]*src=["\']([^"\']+)["\']',
        r'<img[^>]+src=["\']([^"\']*(?:popup|pop|notice|banner|modal)[^"\']*\.(?:png|jpe?g|webp|gif)(?:\?[^"\']*)?)["\']',
    ]
    for pat in patterns:
        for m in re.finditer(pat, html, re.I):
            img_url = m.group(1).strip()
            if ignore_re.search(img_url):
                continue
            if img_url.startswith("//"):
                return "https:" + img_url
            if img_url.startswith("/"):
                parsed = urllib.parse.urlparse(base_url)
                return f"{parsed.scheme}://{parsed.netloc}{img_url}"
            if re.match(r"^https?://", img_url, re.I):
                return img_url
    return ""


def detect_store_schedules(now_str):
    """8개 판매처의 오픈/재입고/신상품 키워드, 공지 날짜, 팝업 이미지를 자동 감지합니다."""
    now_dt = datetime.now(KST)
    results = []
    date_part = now_str.split(" ")[0]
    time_part = now_str.split(" ")[1] if len(now_str.split(" ")) > 1 else "00:00"

    for store in MONITOR_STORES:
        url = store["url"]
        status = "판매중"
        sched_type = "official"
        memo = "자동 스캔 완료 (상세 공지는 사이트 확인)"
        detected_event = None
        popup_image = ""
        try:
            req = urllib.request.Request(url, headers=_make_headers(url))
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                plain = re.sub(r"<[^>]+>", " ", html)
                plain_lower = plain.lower()

                detected_event = extract_notice_schedule(plain, now_dt)
                popup_image = extract_popup_image(html, url)
                soldout_hits = len(re.findall(r"sold\s*out|품절", plain_lower))
                restock_hits = len(re.findall(r"restock|재입고|리오더|취소분|반품분", plain_lower))
                open_hits = len(re.findall(r"오픈예정|coming\s*soon|pre-?order|프리오더|new\s*arrival", plain_lower))

                if detected_event:
                    status = "품절주의" if detected_event["is_restock"] else "오픈예정"
                    sched_type = "restock" if detected_event["is_restock"] else "official"
                    memo = f"공지 감지: {detected_event['snippet']} ({now_str})"
                elif open_hits >= 1:
                    status = "오픈예정"
                    memo = f"오픈/프리오더 키워드 감지 ({now_str})"
                elif restock_hits >= 1:
                    status = "품절주의"
                    sched_type = "restock"
                    memo = f"재입고/리오더 키워드 감지 ({now_str})"
                elif soldout_hits >= 5:
                    status = "품절주의"
                    memo = f"품절 상품 다수 감지 ({now_str})"
                else:
                    status = "판매중"
                    memo = f"정상 접속·판매 중 ({now_str})"
        except Exception as e:
            print(f"[경고] 판매처 감지 실패 ({store['storeName']}): {e}")
            memo = f"접속 지연으로 확인 필요 ({now_str})"

        item = {
            "id": store["id"],
            "storeName": store["storeName"],
            "region": store["region"],
            "status": status,
            "season": detected_event["snippet"] if detected_event else f"[{status}] 자동 감지 상태",
            "date": detected_event["date"] if detected_event else date_part,
            "time": detected_event["time"] if detected_event else time_part,
            "type": sched_type,
            "hasNoticeDate": bool(detected_event),
            "popupImage": popup_image,
            "originalOpenDate": "",
            "url": url,
            "memo": memo,
        }
        results.append(item)
    return results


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

    # 기존 resales.json을 불러와 수집 실패(0건)한 플랫폼은 기존 데이터로 유지(Fallback)
    existing_by_platform = {
        "당근마켓": [],
        "번개장터": [],
        "중고나라/카페": [],
        "뭉클 리마켓": [],
    }
    try:
        with open("resales.json", "r", encoding="utf-8") as f:
            existing_data = json.load(f)
        for ex_item in existing_data.get("items", []):
            p = ex_item.get("platform")
            if p in existing_by_platform:
                existing_by_platform[p].append(ex_item)
    except Exception:
        pass

    if not daangn_items and existing_by_platform["당근마켓"]:
        daangn_items = existing_by_platform["당근마켓"][:4]
        print(f"[유지] 당근마켓 수집 실패로 기존 {len(daangn_items)}건 유지")
    if not bunjang_items and existing_by_platform["번개장터"]:
        bunjang_items = existing_by_platform["번개장터"][:2]
        print(f"[유지] 번개장터 수집 실패로 기존 {len(bunjang_items)}건 유지")
    if not joongna_items and existing_by_platform["중고나라/카페"]:
        joongna_items = existing_by_platform["중고나라/카페"][:2]
        print(f"[유지] 중고나라 수집 실패로 기존 {len(joongna_items)}건 유지")
    if not mnkl_items and existing_by_platform["뭉클 리마켓"]:
        mnkl_items = existing_by_platform["뭉클 리마켓"][:2]
        print(f"[유지] 뭉클 리마켓 수집 실패로 기존 {len(mnkl_items)}건 유지")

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

    schedules = detect_store_schedules(now_str)
    sched_output = {
        "updatedAt": now_str,
        "count": len(schedules),
        "items": schedules,
    }
    with open("schedules.json", "w", encoding="utf-8") as f:
        json.dump(sched_output, f, ensure_ascii=False, indent=2)

    print(f"schedules.json 생성 완료: {len(schedules)}건 ({now_str})")


if __name__ == "__main__":
    main()
