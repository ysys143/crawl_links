"""
crawl_scrapling.py

ChatGPT 응답 크롤러 - Scrapling 버전
Scrapling의 DynamicFetcher + page_action 패턴을 사용하여
사용자가 브라우저에서 ChatGPT와 직접 상호작용하는 동안
응답, 인용, 소스, 테이블, 링크를 추출합니다.

핵심 설계:
  - page_action 콜백 내부에서 연속 크롤링 루프를 구현
  - Playwright Page 객체를 직접 사용하여 동적 DOM 조작
  - 정적 HTML 파싱에는 Scrapling Adaptor 활용 (선택적)
  - 결과는 crawl.py와 동일한 JSON + Markdown 형식으로 저장
"""

import re
import os
import sys
import json
from datetime import datetime
from urllib.parse import urlparse


# ---------------------------------------------------------------------------
# Helper functions (모두 동기, playwright page 객체 기반)
# ---------------------------------------------------------------------------


def convert_table_to_markdown(table_element):
    """HTML table playwright ElementHandle을 Markdown 표로 변환"""
    try:
        rows = table_element.query_selector_all("tr")
        if not rows:
            return ""

        markdown_table = []

        for i, row in enumerate(rows):
            cells = row.query_selector_all("td, th")
            row_data = []

            for cell in cells:
                cell_text = cell.inner_text()
                # 셀 내용의 파이프 문자 이스케이프
                cell_text = cell_text.replace("|", "\\|").strip()
                row_data.append(cell_text)

            if row_data:
                markdown_table.append("| " + " | ".join(row_data) + " |")

                # 첫 번째 행(헤더) 뒤에 구분선 추가
                if i == 0:
                    separator = "| " + " | ".join(["---"] * len(row_data)) + " |"
                    markdown_table.append(separator)

        return "\n".join(markdown_table)
    except Exception:
        return ""


def extract_structured_content(element):
    """Element 하위에서 구조화된 콘텐츠 추출 (playwright ElementHandle)"""
    try:
        structured = []

        child_elements = element.query_selector_all(
            "p, h1, h2, h3, h4, h5, h6, ul, ol, li, blockquote, div"
        )

        for child in child_elements:
            tag_name = child.evaluate("el => el.tagName.toLowerCase()")
            text_content = child.inner_text()

            if text_content.strip():
                element_data = {"type": tag_name, "text": text_content.strip()}

                # 요소 내 링크 추출
                links_in_element = []
                link_elements = child.query_selector_all("a")
                for link in link_elements:
                    link_href = link.get_attribute("href")
                    link_text = link.inner_text()
                    if link_href and link_text:
                        links_in_element.append(
                            {"text": link_text.strip(), "url": link_href}
                        )

                if links_in_element:
                    element_data["links"] = links_in_element

                structured.append(element_data)

        return structured
    except Exception:
        return []


def preserve_markdown_formatting(html_content, text_content):  # noqa: ARG001
    """HTML 콘텐츠에서 마크다운 서식 보존 (정규식 기반 변환)

    html_content는 향후 고급 변환에 활용할 수 있도록 시그니처에 유지합니다.
    """
    try:
        markdown_text = text_content

        # 굵게
        markdown_text = re.sub(r"<strong>(.*?)</strong>", r"**\1**", markdown_text)
        markdown_text = re.sub(r"<b>(.*?)</b>", r"**\1**", markdown_text)

        # 이탤릭
        markdown_text = re.sub(r"<em>(.*?)</em>", r"*\1*", markdown_text)
        markdown_text = re.sub(r"<i>(.*?)</i>", r"*\1*", markdown_text)

        # 코드
        markdown_text = re.sub(r"<code>(.*?)</code>", r"`\1`", markdown_text)

        # 헤더
        for i in range(1, 7):
            markdown_text = re.sub(
                f"<h{i}>(.*?)</h{i}>", f"{'#' * i} \\1", markdown_text
            )

        # 목록 항목
        markdown_text = re.sub(r"<li>(.*?)</li>", r"- \1", markdown_text)

        return markdown_text
    except Exception:
        return text_content


def create_markdown_output(data):
    """추출된 데이터를 Markdown 형식 문자열로 변환"""
    try:
        markdown_output = []

        # 제목
        markdown_output.append(f"# 질문: {data['question']}\n")

        # 응답
        markdown_output.append("## 응답\n")
        markdown_output.append(f"{data['response']['markdown']}\n")

        # 표 (있을 경우)
        if data["tables"]:
            markdown_output.append("## 표\n")
            for i, table in enumerate(data["tables"]):
                markdown_output.append(f"### 표 {i + 1}\n")
                markdown_output.append(f"{table['markdown']}\n")

        # Sources 섹션 구성
        sources_md_items = []

        # 본문 인용(response_citation)을 Sources 섹션에도 표시
        if data.get("citations"):
            for c in data["citations"]:
                if c.get("type") == "response_citation" and c.get("url"):
                    try:
                        domain = c.get("domain") or urlparse(c["url"]).netloc
                    except Exception:
                        domain = ""
                    title = c.get("title") or c.get("text") or c.get("url")
                    desc = c.get("description") or ""
                    sources_md_items.append(
                        {
                            "domain": domain,
                            "title": title,
                            "url": c["url"],
                            "description": desc,
                            "is_cited": True,
                        }
                    )

        # 모달 More에서 수집된 sources_citation
        if data.get("citations"):
            for c in data["citations"]:
                if c.get("type") == "sources_citation" and c.get("url"):
                    try:
                        domain = c.get("domain") or urlparse(c["url"]).netloc
                    except Exception:
                        domain = ""
                    title = c.get("title") or c.get("text") or c.get("url")
                    if "\n" in title:
                        parts = title.split("\n")
                        title = parts[-1].strip() or title
                    desc = c.get("description") or ""
                    sources_md_items.append(
                        {
                            "domain": domain,
                            "title": title,
                            "url": c["url"],
                            "description": desc,
                            "is_cited": False,
                        }
                    )

        # 모달 실패 시 보강용 inferred_source
        if data.get("sources"):
            for s in data["sources"]:
                sources_md_items.append(
                    {
                        "domain": s.get("domain", ""),
                        "title": s.get("title", s.get("url", "")),
                        "url": s.get("url", ""),
                        "description": s.get("description", ""),
                        "is_cited": False,
                    }
                )

        if sources_md_items:
            # modal_sources_order로 순서 정렬 시도
            try:
                sources_order = []
                if isinstance(data.get("modal_sources_order"), dict):
                    sources_order.extend(
                        [
                            it.get("href")
                            for it in data["modal_sources_order"].get("main", [])
                            if it.get("href")
                        ]
                    )
                    sources_order.extend(
                        [
                            it.get("href")
                            for it in data["modal_sources_order"].get("more", [])
                            if it.get("href")
                        ]
                    )
                order_index = {u: i for i, u in enumerate(sources_order)}

                def order_key(item):
                    u = item.get("url")
                    return (
                        0 if item.get("is_cited", False) else 1,
                        order_index.get(u, 10_000),
                        item.get("domain") or "",
                        item.get("title") or "",
                    )

                sources_md_items.sort(key=order_key)
            except Exception:
                sources_md_items.sort(
                    key=lambda x: (
                        not x.get("is_cited", False),
                        x.get("domain") or "",
                        x.get("title") or "",
                    )
                )

            # URL 기준 중복 제거 (첫 항목 유지)
            seen_urls = set()
            deduped = []
            for it in sources_md_items:
                u = it.get("url")
                if u and u not in seen_urls:
                    seen_urls.add(u)
                    deduped.append(it)
            sources_md_items = deduped

            markdown_output.append("## Sources\n")
            for item in sources_md_items:
                domain = item.get("domain") or ""
                title = item.get("title") or item.get("url")
                url = item.get("url")
                desc = item.get("description") or ""
                is_cited = item.get("is_cited", False)
                not_cited_label = "[미인용] " if not is_cited else ""
                if domain:
                    markdown_output.append(
                        f"- {not_cited_label}**{domain}**: [{title}]({url})"
                    )
                else:
                    markdown_output.append(f"- {not_cited_label}[{title}]({url})")
                if desc:
                    markdown_output.append(f"  - {desc}")
                markdown_output.append("")

        # Citations 섹션 (본문 내 인용만)
        if data["citations"]:
            response_citations = [
                c for c in data["citations"] if c.get("type") == "response_citation"
            ]

            if response_citations:
                markdown_output.append("## 인용\n")
                for citation in response_citations:
                    if citation["url"]:
                        text = citation["text"]
                        title = citation["title"]
                        url = citation["url"]
                        description = citation.get("description", "")

                        if description:
                            markdown_output.append(f"- {text}: [{title}]({url})")
                            markdown_output.append(f"  - {description}")
                        else:
                            markdown_output.append(f"- {text}: [{title}]({url})")
                    else:
                        markdown_output.append(f"- {citation['text']}")
                markdown_output.append("")

        # 관련 링크 섹션
        if data["links"]:
            markdown_output.append("\n## 관련 링크\n")
            for link in data["links"]:
                markdown_output.append(f"- [{link['text']}]({link['url']})")

        return "\n".join(markdown_output)
    except Exception:
        return (
            f"# {data.get('question', '질문')}\n\n"
            f"{data.get('response', {}).get('text', '응답 없음')}"
        )


def wait_for_crawling_trigger():
    """터미널에서 사용자 명령을 기다림 (동기)"""
    print("\n=== 크롤링 대기 ===")
    print("1. 브라우저에서 ChatGPT에 질문을 입력하고 응답을 기다리세요.")
    print("2. 응답이 완료되면 'Sources' 버튼을 클릭하여 Citations 모달을 여세요.")
    print(
        "3. 모달이 열린 후 터미널에서 'c' 또는 'crawl'을 입력하여 크롤링을 시작하세요."
    )
    print("종료하려면 'q' 또는 'quit'을 입력하거나 Ctrl+C를 누르세요.")

    while True:
        try:
            user_input = input("\n명령을 입력하세요 (c/crawl/q/quit): ").strip().lower()
            if user_input in ["c", "crawl"]:
                print("크롤링을 시작합니다...")
                return True
            elif user_input in ["q", "quit"]:
                print("프로그램을 종료합니다.")
                return False
            else:
                print("'c' (크롤링) 또는 'q' (종료)를 입력해주세요.")
        except (KeyboardInterrupt, EOFError):
            print("\n\nCtrl+C로 종료합니다.")
            return False


def _is_external_url(href):
    """내부/무의미 링크 제외 필터. 외부 링크이면 True"""
    if not href:
        return False
    lu = href.lower()
    if any(p in lu for p in ["javascript:", "mailto:", "#", "openai.com"]):
        return False
    if any(d in lu for d in ["sora.chatgpt.com", "help.openai.com"]):
        return False
    if lu.startswith("https://chatgpt.com") and "utm_source" not in lu:
        return False
    return True


def crawl_chatgpt_response(page):
    """
    Playwright Page 객체를 받아 ChatGPT 응답 데이터를 추출한다 (동기).

    Parameters
    ----------
    page : playwright.sync_api.Page
        Scrapling page_action 콜백에서 전달된 동기 Playwright Page 객체

    Returns
    -------
    dict
        crawl.py와 동일한 구조의 데이터 딕셔너리
    """
    # ---------- 사용자 질문 추출 ----------
    user_question = "사용자 질문"
    question_selectors = [
        "[data-message-id]:nth-last-child(2)",
        ".conversation-turn:nth-last-child(2)",
        'div[data-testid*="conversation-turn"]:nth-last-child(2)',
    ]
    for q_selector in question_selectors:
        try:
            question_element = page.query_selector(q_selector)
            if question_element:
                question_text = question_element.inner_text()
                if question_text and len(question_text.strip()) > 0:
                    user_question = question_text.strip()
                    print(f"[INFO] 사용자 질문 추출됨: {user_question[:100]}...")
                    break
        except Exception:
            continue

    # 기본 에러 데이터 (크롤링 실패 시 반환)
    current_url = page.url
    data = {
        "url": current_url,
        "question": user_question,
        "error": "크롤링 실패",
        "page_content": "",
    }

    try:
        # ---------- 응답 로딩 대기 ----------
        page.wait_for_timeout(3000)

        try:
            page.wait_for_selector(
                "[data-message-id]:last-child, .conversation-turn:last-child",
                timeout=10000,
            )
            page.wait_for_timeout(5000)

            # 모달이 열려있으면 스크롤하여 모든 콘텐츠 로드
            try:
                page.evaluate("""
                    const modal = document.querySelector('[role="dialog"]');
                    if (modal) {
                        modal.scrollTop = modal.scrollHeight;
                    }
                """)
                page.wait_for_timeout(1000)
                print("[INFO] 모달 스크롤 완료")
            except Exception:
                print("[INFO] 모달 스크롤 실패 또는 모달 없음")

            # 페이지 하단으로 스크롤하여 모든 콘텐츠 로드
            print("[INFO] 페이지 하단으로 스크롤 중...")
            last_height = page.evaluate("document.body.scrollHeight")
            while True:
                page.evaluate("window.scrollBy(0, document.body.scrollHeight);")
                page.wait_for_timeout(2000)
                new_height = page.evaluate("document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
            print("[INFO] 스크롤 완료.")

        except Exception as e:
            print(f"[ERROR] 응답 대기 및 로딩 중 에러 발생: {str(e)}")

        # 로딩 인디케이터 사라질 때까지 대기
        loading_selectors = [
            ".loading",
            "[data-loading]",
            ".spinner",
            ".result-streaming",
        ]
        for loading_selector in loading_selectors:
            try:
                page.wait_for_selector(loading_selector, state="detached", timeout=3000)
            except Exception:
                continue

        # ---------- 응답 콘텐츠 추출 ----------
        response_selectors = [
            ".markdown",
            "[data-message-id]",
            ".message-content",
            ".conversation-turn",
            'div[data-testid*="conversation-turn"]',
            ".text-message-content",
        ]

        response_text = ""
        response_html = ""
        structured_content = []
        links = []
        citations = []
        sources = []
        tables = []
        modal_sources_order = None

        for selector in response_selectors:
            try:
                elements = page.query_selector_all(selector)
                if not elements:
                    continue

                # 마지막 요소 = 가장 최근 응답
                element = elements[-1]
                text = element.inner_text()
                if not (text and len(text.strip()) > 50):
                    continue

                response_text = text.strip()
                response_html = element.inner_html()

                # 구조화 콘텐츠 추출
                structured_content = extract_structured_content(element)

                # 표 추출
                table_elements = element.query_selector_all("table")
                for table_elem in table_elements:
                    try:
                        table_html = table_elem.inner_html()
                        table_text = table_elem.inner_text()
                        tables.append(
                            {
                                "html": table_html,
                                "text": table_text,
                                "markdown": convert_table_to_markdown(table_elem),
                            }
                        )
                    except Exception:
                        continue

                # 링크 추출 및 분류 (citation vs 일반 링크)
                link_elements = element.query_selector_all("a")
                for link_elem in link_elements:
                    try:
                        href = link_elem.get_attribute("href")
                        link_text = link_elem.inner_text()
                        link_title = link_elem.get_attribute("title")

                        if not (href and link_text.strip()):
                            continue

                        # ChatGPT 응답 내 외부 링크는 모두 citation으로 간주
                        is_citation = _is_external_url(href)

                        if is_citation:
                            try:
                                domain = urlparse(href).netloc
                            except Exception:
                                domain = ""

                            # 링크 근처 문맥에서 설명 추출
                            description = ""
                            try:
                                full_text = element.inner_text()
                                if link_text in full_text:
                                    lines = full_text.split("\n")
                                    for i, line in enumerate(lines):
                                        if link_text in line:
                                            for j in range(
                                                i + 1, min(i + 5, len(lines))
                                            ):
                                                next_line = lines[j].strip()
                                                if (
                                                    next_line
                                                    and len(next_line) > 30
                                                    and not any(
                                                        kw in next_line
                                                        for kw in [
                                                            "PubMed",
                                                            "MDPI",
                                                            "AAFP",
                                                            "Nature",
                                                            "Oxford",
                                                            "CenterWatch",
                                                            "Frontiers",
                                                        ]
                                                    )
                                                ):
                                                    description = next_line[:300]
                                                    break
                                            break
                            except Exception:
                                pass

                            citations.append(
                                {
                                    "id": f"response_citation_{len(citations) + 1}",
                                    "text": link_text.strip(),
                                    "title": link_title or link_text.strip(),
                                    "url": href,
                                    "domain": domain,
                                    "description": description,
                                    "type": "response_citation",
                                }
                            )
                        else:
                            links.append(
                                {
                                    "text": link_text.strip(),
                                    "url": href,
                                    "title": link_title or "",
                                    "type": "response_link",
                                }
                            )
                    except Exception:
                        continue

                # 각주/인용 요소 추출
                citation_elements = element.query_selector_all(
                    "sup, .citation, [data-footnote], [data-citation]"
                )
                for citation_elem in citation_elements:
                    try:
                        citation_text = citation_elem.inner_text()
                        citation_link = citation_elem.query_selector("a")

                        if citation_link:
                            citation_href = citation_link.get_attribute("href")
                            citation_title = (
                                citation_link.get_attribute("title")
                                or citation_link.inner_text()
                            )
                        else:
                            citation_href = citation_elem.get_attribute("href")
                            citation_title = citation_elem.get_attribute("title")

                        citation_id = (
                            citation_elem.get_attribute("data-footnote")
                            or citation_elem.get_attribute("data-citation")
                            or citation_text.strip()
                        )

                        citations.append(
                            {
                                "id": citation_id,
                                "text": citation_text.strip(),
                                "title": citation_title or "",
                                "url": citation_href or "",
                                "type": "citation",
                            }
                        )
                    except Exception:
                        continue

                break  # 첫 번째 유효한 selector에서 중단
            except Exception:
                continue

        # ---------- Sources/Citations 모달 추출 ----------
        modal_success = False
        try:
            page.wait_for_timeout(1500)

            extract = page.evaluate(r"""() => {
                const dialog = document.querySelector('[role="dialog"]');
                if (!dialog) return { main: [], more: [] };
                const anchors = Array.from(dialog.querySelectorAll('a[href^="http"]'));
                const results = { main: [], more: [] };

                function sectionFor(el) {
                    let n = el.closest('li') || el;
                    while (n && n !== dialog) {
                        let p = n.previousElementSibling;
                        while (p) {
                            const t = (p.textContent || '').trim();
                            if (/^\s*More\s*$/i.test(t)) return 'more';
                            if (/^\s*Citations\s*$/i.test(t)) return 'main';
                            p = p.previousElementSibling;
                        }
                        n = n.parentElement;
                    }
                    return 'main';
                }

                anchors.forEach(a => {
                    try {
                        const li = a.closest('li') || a.parentElement;
                        const block = li ? li.innerText.trim() : a.innerText.trim();
                        const lines = block.split('\n').map(s => s.trim()).filter(Boolean);
                        let domain = '', title = '', desc = '';
                        if (lines.length >= 2) {
                            domain = lines[0];
                            title = lines[1];
                            const meta = lines.slice(2).find(
                                l => /by |\b20\d{2}\b|cited by|—|·/i.test(l)
                            );
                            if (meta) desc = meta;
                        } else if (lines.length === 1) {
                            title = lines[0];
                        }
                        const href = a.getAttribute('href');
                        const sec = sectionFor(a);
                        results[sec].push({ href, domain, title, desc, raw: block });
                    } catch(e) {}
                });
                return results;
            }""")

            # 1) 모달 Citations → 본문 인용 제목/설명 보정
            url_to_meta = {}
            try:
                for item in extract.get("main", []):
                    href = item.get("href")
                    if href:
                        url_to_meta[href] = item
            except Exception:
                url_to_meta = {}

            new_citations = []
            for c in citations:
                if c.get("type") == "response_citation" and c.get("url") in url_to_meta:
                    meta = url_to_meta[c["url"]]
                    title_from_modal = (meta.get("title") or "").strip()
                    desc_from_modal = (meta.get("desc") or "").strip()
                    if title_from_modal:
                        c["title"] = title_from_modal
                    if desc_from_modal and not c.get("description"):
                        c["description"] = desc_from_modal
                new_citations.append(c)
            citations = new_citations

            # 2) 모달 More → sources_citation 추가 (본문과 중복 허용)
            for item in extract.get("more", []):
                href = item.get("href")
                if not _is_external_url(href):
                    continue
                try:
                    domain = urlparse(href).netloc
                except Exception:
                    domain = ""
                title = (item.get("title") or "").strip() or domain or href
                desc = (item.get("desc") or "").strip()
                citations.append(
                    {
                        "id": f"sources_citation_{len(citations) + 1}",
                        "text": (item.get("domain") or domain)
                        + ("\n" + title if title else ""),
                        "title": (item.get("domain") or domain)
                        + ("\n" + title if title else ""),
                        "url": href,
                        "domain": domain,
                        "description": desc,
                        "type": "sources_citation",
                    }
                )

            modal_success = True
            modal_sources_order = extract

            # 메인 섹션 → response_citation 추가
            for item in extract.get("main", []):
                href = item.get("href")
                if not _is_external_url(href):
                    continue
                try:
                    domain = urlparse(href).netloc
                except Exception:
                    domain = ""
                title = item.get("title") or domain or href
                desc = item.get("desc") or ""
                citations.append(
                    {
                        "id": f"response_citation_{len(citations) + 1}",
                        "text": item.get("domain") or domain,
                        "title": title,
                        "url": href,
                        "domain": domain,
                        "description": desc,
                        "type": "response_citation",
                    }
                )

            # More 섹션 → sources_citation 추가 (본문과 중복 허용)
            for item in extract.get("more", []):
                href = item.get("href")
                if not _is_external_url(href):
                    continue
                try:
                    domain = urlparse(href).netloc
                except Exception:
                    domain = ""
                title = item.get("title") or domain or href
                desc = item.get("desc") or ""
                citations.append(
                    {
                        "id": f"sources_citation_{len(citations) + 1}",
                        "text": (item.get("domain") or domain)
                        + ("\n" + title if title else ""),
                        "title": (item.get("domain") or domain)
                        + ("\n" + title if title else ""),
                        "url": href,
                        "domain": domain,
                        "description": desc,
                        "type": "sources_citation",
                    }
                )

            print(
                f"[INFO] 모달에서 추출: "
                f"main={len(extract.get('main', []))}, "
                f"more={len(extract.get('more', []))}"
            )
            print(f"[INFO] 총 {len(citations)}개의 citations 추출됨")

        except Exception as e:
            print(f"[WARNING] 모달 기반 citations 추출 중 오류: {str(e)}")

        # 모달 실패 시 전체 페이지 링크에서 source 보강
        if not modal_success:
            all_links = page.query_selector_all('a[href*="http"]')
            for link_elem in all_links:
                try:
                    href = link_elem.get_attribute("href")
                    text = link_elem.inner_text()

                    if (
                        href
                        and text
                        and not any(s["url"] == href for s in sources)
                        and not any(lk["url"] == href for lk in links)
                        and not any(c["url"] == href for c in citations)
                    ):
                        if _is_external_url(href):
                            sources.append(
                                {
                                    "title": text.strip(),
                                    "url": href,
                                    "domain": "",
                                    "description": "",
                                    "type": "inferred_source",
                                }
                            )
                except Exception:
                    continue

        # ---------- 마크다운 포맷 응답 생성 ----------
        response_markdown = preserve_markdown_formatting(response_html, response_text)

        if response_text:
            timestamp_ms = page.evaluate("Date.now()")
            nested_data = {
                "url": current_url,
                "question": user_question,
                "response": {
                    "text": response_text,
                    "html": response_html,
                    "markdown": response_markdown,
                    "structured_content": structured_content,
                },
                "links": links,
                "citations": citations,
                "sources": sources,
                "tables": tables,
                "modal_sources_order": modal_sources_order,
                "timestamp": str(timestamp_ms),
                "metadata": {
                    "links_count": len(links),
                    "citations_count": len(citations),
                    "sources_count": len(sources),
                    "tables_count": len(tables),
                    "response_length": len(response_text),
                    "has_markdown_tables": len(tables) > 0,
                    "has_citations": len(citations) > 0,
                    "has_sources": len(sources) > 0,
                    "structured_content_count": len(structured_content),
                },
            }

            markdown_output = create_markdown_output(nested_data)

            data = {"nested_json": nested_data, "markdown_output": markdown_output}

            print(f"[INFO] ChatGPT 응답: {response_text[:200]}...")
            print("[INFO] 데이터 추출 완료")

        else:
            data.update(
                {"error": "응답을 찾을 수 없음", "page_content": page.content()[:500]}
            )
            print("[WARNING] 응답 텍스트를 찾지 못함")

    except Exception as e:
        print(f"[ERROR] 에러 발생: {str(e)}")
        try:
            data.update({"error": str(e), "page_content": page.content()[:500]})
        except Exception:
            pass

    return data


def save_results(data):
    """결과를 results/ 디렉터리에 JSON + Markdown으로 저장"""
    os.makedirs("results", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    file_suffix = f"_{timestamp}"

    if "nested_json" in data:
        nested_json_filename = f"results/chatgpt_nested{file_suffix}.json"
        with open(nested_json_filename, "w", encoding="utf-8") as f:
            json.dump(data["nested_json"], f, ensure_ascii=False, indent=2)

        markdown_filename = f"results/chatgpt_response{file_suffix}.md"
        with open(markdown_filename, "w", encoding="utf-8") as f:
            if "markdown_output" in data:
                f.write(data["markdown_output"])

        print(f"파일 저장 완료: {nested_json_filename}, {markdown_filename}")
    else:
        error_filename = f"results/chatgpt_error{file_suffix}.json"
        with open(error_filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"에러 정보 저장: {error_filename}")


# ---------------------------------------------------------------------------
# Scrapling page_action callback
# ---------------------------------------------------------------------------


def chatgpt_page_action(page):
    """
    Scrapling DynamicFetcher의 page_action 콜백.

    이 함수는 브라우저가 열린 직후 호출되며, 사용자가 종료를 선택할 때까지
    연속 크롤링 루프를 실행한다. 반환하면 브라우저가 닫힌다.

    Parameters
    ----------
    page : playwright.sync_api.Page  (동기)
        Scrapling이 전달하는 Playwright Page 객체
    """
    print("[INFO] ChatGPT 페이지 로드 완료")

    # 뷰포트 설정
    try:
        page.set_viewport_size({"width": 1280, "height": 800})
    except Exception:
        pass
    try:
        page.evaluate("window.resizeTo(1280, 900);")
    except Exception:
        pass

    # networkidle 대기
    try:
        page.wait_for_load_state("networkidle")
    except Exception:
        pass

    # 연속 크롤링 메인 루프
    try:
        while True:
            should_continue = wait_for_crawling_trigger()

            if not should_continue:
                print("=== 프로그램 종료 ===")
                break

            # 크롤링 수행
            data = crawl_chatgpt_response(page)

            # 결과 저장
            save_results(data)

            print("\n=== 크롤링 완료 ===")
            print("결과가 저장되었습니다.")

    except KeyboardInterrupt:
        print("\n\n=== 프로그램 종료 ===")
        print("Ctrl+C로 종료되었습니다.")

    # page_action이 반환되면 Scrapling이 브라우저를 닫음
    return page


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    """
    메인 진입점.

    Scrapling DynamicFetcher를 사용하여 비헤드리스 브라우저를 열고
    chatgpt_page_action 콜백에서 모든 대화형 크롤링을 처리한다.
    """
    try:
        from scrapling.fetchers import DynamicFetcher
    except ImportError:
        print("[ERROR] scrapling 패키지가 설치되지 않았습니다.")
        print("설치 방법: pip install scrapling")
        print("Playwright 백엔드 설치: scrapling install playwright")
        sys.exit(1)

    print("=== ChatGPT 크롤러 (Scrapling 버전) 시작 ===")
    print("비헤드리스 브라우저를 여는 중...")

    try:
        # DynamicFetcher.fetch()는 동기 호출이며, page_action 완료 후 반환된다.
        # headless=False: 사용자가 직접 ChatGPT와 상호작용해야 하므로 브라우저를 표시
        # disable_resources=False: ChatGPT는 JS/CSS/이미지 등 모든 리소스가 필요
        DynamicFetcher.fetch(
            "https://chatgpt.com",
            headless=False,
            page_action=chatgpt_page_action,
            disable_resources=False,
            network_idle=True,
        )

    except KeyboardInterrupt:
        print("\n\n=== 프로그램 강제 종료 ===")
        print("Ctrl+C로 종료되었습니다.")
    except SystemExit as e:
        print("\n\n=== 정상 종료 ===")
        print(f"{str(e)}")
    except Exception as e:
        print("\n\n=== 예상치 못한 오류 ===")
        print(f"오류: {str(e)}")
    finally:
        print("=== 프로그램 완전 종료 ===")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n=== 최종 종료 ===")
        print("프로그램이 종료되었습니다.")
    except Exception as e:
        print("\n=== 오류 발생 ===")
        print(f"오류: {str(e)}")
    finally:
        print("=== 프로그램 완전 종료 ===")
        sys.exit(0)
