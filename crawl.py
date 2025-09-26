import asyncio
import re
import os
import json
from datetime import datetime
from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext


async def convert_table_to_markdown(table_element):
    """Convert HTML table to markdown format"""
    try:
        # Get all rows
        rows = await table_element.query_selector_all('tr')
        if not rows:
            return ""
        
        markdown_table = []
        
        for i, row in enumerate(rows):
            cells = await row.query_selector_all('td, th')
            row_data = []
            
            for cell in cells:
                cell_text = await cell.inner_text()
                # Escape pipes in cell content
                cell_text = cell_text.replace('|', '\\|').strip()
                row_data.append(cell_text)
            
            if row_data:
                markdown_table.append('| ' + ' | '.join(row_data) + ' |')
                
                # Add header separator after first row
                if i == 0:
                    separator = '| ' + ' | '.join(['---'] * len(row_data)) + ' |'
                    markdown_table.append(separator)
        
        return '\n'.join(markdown_table)
    except:
        return ""


async def extract_structured_content(element):
    """Extract structured content from element"""
    try:
        structured = []
        
        # Extract all child elements with their types
        child_elements = await element.query_selector_all('p, h1, h2, h3, h4, h5, h6, ul, ol, li, blockquote, div')
        
        for child in child_elements:
            tag_name = await child.evaluate('el => el.tagName.toLowerCase()')
            text_content = await child.inner_text()
            
            if text_content.strip():
                element_data = {
                    'type': tag_name,
                    'text': text_content.strip()
                }
                
                # Extract links within this element
                links_in_element = []
                link_elements = await child.query_selector_all('a')
                for link in link_elements:
                    link_href = await link.get_attribute('href')
                    link_text = await link.inner_text()
                    if link_href and link_text:
                        links_in_element.append({
                            'text': link_text.strip(),
                            'url': link_href
                        })
                
                if links_in_element:
                    element_data['links'] = links_in_element
                
                structured.append(element_data)
        
        return structured
    except:
        return []


async def preserve_markdown_formatting(page, html_content, text_content):
    """Preserve markdown formatting from HTML content"""
    try:
        # Basic HTML to Markdown conversion
        markdown_text = text_content
        
        # Convert bold text
        markdown_text = re.sub(r'<strong>(.*?)</strong>', r'**\1**', markdown_text)
        markdown_text = re.sub(r'<b>(.*?)</b>', r'**\1**', markdown_text)
        
        # Convert italic text
        markdown_text = re.sub(r'<em>(.*?)</em>', r'*\1*', markdown_text)
        markdown_text = re.sub(r'<i>(.*?)</i>', r'*\1*', markdown_text)
        
        # Convert code
        markdown_text = re.sub(r'<code>(.*?)</code>', r'`\1`', markdown_text)
        
        # Convert headers
        for i in range(1, 7):
            markdown_text = re.sub(f'<h{i}>(.*?)</h{i}>', f'{"#" * i} \\1', markdown_text)
        
        # Convert lists
        markdown_text = re.sub(r'<li>(.*?)</li>', r'- \1', markdown_text)
        
        return markdown_text
    except:
        return text_content


async def create_markdown_output(data):
    """Create a formatted markdown output from the data"""
    try:
        markdown_output = []
        
        # Title
        markdown_output.append(f"# 질문: {data['question']}\n")
        
        # Response
        markdown_output.append("## 응답\n")
        markdown_output.append(f"{data['response']['markdown']}\n")
        
        # Tables if any
        if data['tables']:
            markdown_output.append("## 표\n")
            for i, table in enumerate(data['tables']):
                markdown_output.append(f"### 표 {i+1}\n")
                markdown_output.append(f"{table['markdown']}\n")
        
        # Sources (모달에서 가져온 상세 정보 + 본문 인용도 포함해서 프리뷰 제공)
        # 1) 후단에 한 번에 렌더링하기 위해 먼저 수집
        sources_md_items = []
        try:
            from urllib.parse import urlparse
        except:
            urlparse = None
        
        # 본문 인용도 Sources 섹션에 다시 표시 (중복 허용, 프리뷰 우선)
        if data.get('citations'):
            for c in data['citations']:
                if c.get('type') == 'response_citation' and c.get('url'):
                    domain = c.get('domain') or (urlparse(c['url']).netloc if urlparse else '')
                    title = c.get('title') or c.get('text') or c.get('url')
                    desc = c.get('description') or ''
                    sources_md_items.append({
                        'domain': domain,
                        'title': title,
                        'url': c['url'],
                        'description': desc,
                        'is_cited': True  # 본문에 인용된 링크
                    })
        
        # 모달 More에서 수집된 sources_citation
        if data.get('citations'):
            for c in data['citations']:
                if c.get('type') == 'sources_citation' and c.get('url'):
                    domain = c.get('domain') or (urlparse(c['url']).netloc if urlparse else '')
                    # text/title이 "도메인\n제목" 형태일 수 있으니 제목만 정제
                    title = c.get('title') or c.get('text') or c.get('url')
                    if '\n' in title:
                        parts = title.split('\n')
                        title = parts[-1].strip() or title
                    desc = c.get('description') or ''
                    sources_md_items.append({
                        'domain': domain,
                        'title': title,
                        'url': c['url'],
                        'description': desc,
                        'is_cited': False  # 본문에는 인용되지 않은 링크 (More)
                    })
        
        # 모달 실패시 보강용 inferred_source (기존 로직 유지)
        if data.get('sources'):
            for s in data['sources']:
                sources_md_items.append({
                    'domain': s.get('domain', ''),
                    'title': s.get('title', s.get('url', '')),
                    'url': s.get('url', ''),
                    'description': s.get('description', ''),
                    'is_cited': False  # 페이지 스캔 보강도 기본적으로 미인용으로 표시
                })
        
        if sources_md_items:
            # 0) 모달에서 가져온 순서를 유지하기 위해, 가능한 경우 nested_json의 modal_sources_order를 사용
            try:
                # modal_sources_order: {'main': [...], 'more': [...]} 형태
                # 먼저 main 순서로, 이어서 more 순서로 URL 배열 생성
                sources_order = []
                if isinstance(data.get('modal_sources_order'), dict):
                    sources_order.extend([it.get('href') for it in data['modal_sources_order'].get('main', []) if it.get('href')])
                    sources_order.extend([it.get('href') for it in data['modal_sources_order'].get('more', []) if it.get('href')])
                order_index = {u: i for i, u in enumerate(sources_order)}
                def order_key(item):
                    u = item.get('url')
                    return (0 if item.get('is_cited', False) else 1, order_index.get(u, 10_000), item.get('domain') or '', item.get('title') or '')
                sources_md_items.sort(key=order_key)
            except Exception:
                # 폴백: 인용 우선 정렬
                sources_md_items.sort(key=lambda x: (not x.get('is_cited', False), (x.get('domain') or ''), (x.get('title') or '')))
            # 2) URL 기준 중복 제거 (첫 항목 유지)
            seen_urls = set()
            deduped = []
            for it in sources_md_items:
                u = it.get('url')
                if u and u not in seen_urls:
                    seen_urls.add(u)
                    deduped.append(it)
            sources_md_items = deduped

            markdown_output.append("## Sources\n")
            for item in sources_md_items:
                domain = item.get('domain') or ''
                title = item.get('title') or item.get('url')
                url = item.get('url')
                desc = item.get('description') or ''
                is_cited = item.get('is_cited', False)
                not_cited_label = "[미인용] " if not is_cited else ""
                if domain:
                    markdown_output.append(f"- {not_cited_label}**{domain}**: [{title}]({url})")
                else:
                    markdown_output.append(f"- {not_cited_label}[{title}]({url})")
                if desc:
                    markdown_output.append(f"  - {desc}")
                markdown_output.append("")
        
        # Citations - 3가지로 분리해서 표시
        if data['citations']:
            response_citations = [c for c in data['citations'] if c.get('type') == 'response_citation']
            sources_citations = [c for c in data['citations'] if c.get('type') == 'sources_citation']
            
            # 본문 내 인용 (프리뷰 포함)
            if response_citations:
                markdown_output.append("## 인용\n")
                for citation in response_citations:
                    if citation['url']:
                        text = citation['text']
                        title = citation['title']
                        url = citation['url']
                        description = citation.get('description', '')
                        
                        if description:
                            markdown_output.append(f"- {text}: [{title}]({url})")
                            markdown_output.append(f"  - {description}")
                        else:
                            markdown_output.append(f"- {text}: [{title}]({url})")
                    else:
                        markdown_output.append(f"- {citation['text']}")
                markdown_output.append("")
            
            # Sources 모달에서 가져온 상세 정보 (프리뷰 포함)
            # 위에서 sources_md_items로 통합 렌더링하므로 이 블록은 제거됨
        
        # Links
        if data['links']:
            markdown_output.append("\n## 관련 링크\n")
            for link in data['links']:
                markdown_output.append(f"- [{link['text']}]({link['url']})")
        
        return "\n".join(markdown_output)
    except:
        return f"# {data.get('question', '질문')}\n\n{data.get('response', {}).get('text', '응답 없음')}"


async def wait_for_crawling_trigger():
    """Wait for user to indicate they want to start crawling"""
    print("\n=== 크롤링 대기 ===")
    print("1. 브라우저에서 ChatGPT에 질문을 입력하고 응답을 기다리세요.")
    print("2. 응답이 완료되면 'Sources' 버튼을 클릭하여 Citations 모달을 여세요.")
    print("3. 모달이 열린 후 터미널에서 'c' 또는 'crawl'을 입력하여 크롤링을 시작하세요.")
    print("종료하려면 'q' 또는 'quit'을 입력하거나 Ctrl+C를 누르세요.")
    
    import sys
    import select
    
    while True:
        try:
            user_input = input("\n명령을 입력하세요 (c/crawl/q/quit): ").strip().lower()
            if user_input in ['c', 'crawl']:
                print("크롤링을 시작합니다...")
                return True
            elif user_input in ['q', 'quit']:
                print("프로그램을 종료합니다.")
                return False
            else:
                print("'c' (크롤링) 또는 'q' (종료)를 입력해주세요.")
        except (KeyboardInterrupt, EOFError):
            print("\n\nCtrl+C로 종료합니다.")
            return False


async def crawl_chatgpt_response(context: PlaywrightCrawlingContext):
    """크롤링 로직"""
    # Extract the user's question from the conversation
    user_question = "사용자 질문"  # Default fallback
    try:
        # Try to find the user's message (second to last message usually)
        question_selectors = [
            '[data-message-id]:nth-last-child(2)',
            '.conversation-turn:nth-last-child(2)',
            'div[data-testid*="conversation-turn"]:nth-last-child(2)'
        ]
        
        for q_selector in question_selectors:
            try:
                question_element = await context.page.query_selector(q_selector)
                if question_element:
                    question_text = await question_element.inner_text()
                    if question_text and len(question_text.strip()) > 0:
                        user_question = question_text.strip()
                        context.log.info(f'사용자 질문 추출됨: {user_question[:100]}...')
                        break
            except:
                continue
    except Exception as e:
        context.log.warning(f'사용자 질문 추출 실패: {str(e)}')

    # Initialize data variable to avoid scope issues
    data = {
        'url': context.request.url,
        'question': user_question,
        'error': '크롤링 실패',
        'page_content': ''
    }

    # Try to crawl the response
    try:
        # Wait for response to fully load
        await context.page.wait_for_timeout(3000)
        
        # Wait for the response to appear and be complete
        try:
            # Wait for answer content to appear
            await context.page.wait_for_selector('[data-message-id]:last-child, .conversation-turn:last-child', timeout=10000)
            
            # Additional wait for citations and sources to load
            await context.page.wait_for_timeout(5000)

            # Sources 버튼 클릭은 사용자가 직접 수행
            # 모달이 열려있다면 스크롤하여 모든 콘텐츠 로드
            try:
                await context.page.evaluate('''
                    const modal = document.querySelector('[role="dialog"]');
                    if (modal) {
                        modal.scrollTop = modal.scrollHeight;
                    }
                ''')
                await context.page.wait_for_timeout(1000)
                context.log.info('모달 스크롤 완료')
            except:
                context.log.info('모달 스크롤 실패 또는 모달 없음')
                pass

            # Scroll down to ensure all content is loaded
            context.log.info('페이지 하단으로 스크롤 중...')
            last_height = await context.page.evaluate('document.body.scrollHeight')
            while True:
                await context.page.evaluate('window.scrollBy(0, document.body.scrollHeight);')
                await context.page.wait_for_timeout(2000)
                new_height = await context.page.evaluate('document.body.scrollHeight')
                if new_height == last_height:
                    break
                last_height = new_height
            context.log.info('스크롤 완료.')
                
        except Exception as e:
            context.log.error(f'응답 대기 및 로딩 중 에러 발생: {str(e)}')

        # Wait for any loading indicators to disappear
        loading_selectors = ['.loading', '[data-loading]', '.spinner', '.result-streaming']
        for loading_selector in loading_selectors:
            try:
                await context.page.wait_for_selector(loading_selector, state='detached', timeout=3000)
            except:
                continue

        # Try to extract the complete response from ChatGPT
        response_selectors = [
            '.markdown',
            '[data-message-id]',
            '.message-content',
            '.conversation-turn',
            'div[data-testid*="conversation-turn"]',
            '.text-message-content'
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
                # Select the last message/turn to get the full response
                elements = await context.page.query_selector_all(selector)
                if elements:
                    # Get the last element which should be the latest response
                    element = elements[-1]
                    text = await element.inner_text()
                    if text and len(text.strip()) > 50:  # Meaningful response
                        response_text = text.strip()
                        
                        # Get HTML content to preserve formatting
                        response_html = await element.inner_html()

                        # Extract structured content
                        structured_content = await extract_structured_content(element)

                        # Extract tables
                        table_elements = await element.query_selector_all('table')
                        for table_elem in table_elements:
                            try:
                                table_html = await table_elem.inner_html()
                                table_text = await table_elem.inner_text()
                                tables.append({
                                    'html': table_html,
                                    'text': table_text,
                                    'markdown': await convert_table_to_markdown(table_elem)
                                })
                            except:
                                continue

                        # Extract links and classify them as citations or regular links
                        link_elements = await element.query_selector_all('a')
                        for link_elem in link_elements:
                            try:
                                href = await link_elem.get_attribute('href')
                                link_text = await link_elem.inner_text()
                                link_title = await link_elem.get_attribute('title')
                                
                                if href and link_text.strip():
                                    # ChatGPT response 내의 모든 외부 링크는 citations로 간주
                                    # (뉴스, 웹사이트, 블로그, 학술 논문 등 모든 인용 소스 포함)
                                    is_citation = True
                                    
                                    # 단, 진짜 내부 링크나 무의미한 링크만 제외 (utm_source=chatgpt.com은 외부 링크임)
                                    if any(pattern in href.lower() for pattern in [
                                        'javascript:', 'mailto:', '#', 'openai.com'
                                    ]) or any(domain in href.lower() for domain in [
                                        'sora.chatgpt.com', 'help.openai.com'
                                    ]) or (href.lower().startswith('https://chatgpt.com') and 'utm_source' not in href):
                                        is_citation = False
                                    
                                    if is_citation:
                                        # Extract domain
                                        domain = ''
                                        try:
                                            from urllib.parse import urlparse
                                            domain = urlparse(href).netloc
                                        except:
                                            pass
                                        
                                        # Extract description from nearby elements (response context)
                                        description = ''
                                        try:
                                            # ChatGPT response에서는 링크 뒤에 오는 문단을 설명으로 사용
                                            # 전체 response 컨테이너에서 링크가 포함된 문단과 다음 문단 찾기
                                            response_container = element  # 현재 response element
                                            response_text = await response_container.inner_text()
                                            
                                            # 링크 텍스트 뒤에 오는 내용을 찾기
                                            if link_text in response_text:
                                                # 링크 텍스트가 포함된 줄 찾기
                                                lines = response_text.split('\n')
                                                for i, line in enumerate(lines):
                                                    if link_text in line:
                                                        # 다음 줄들에서 의미있는 설명 찾기
                                                        for j in range(i+1, min(i+5, len(lines))):  # 최대 4줄 후까지
                                                            next_line = lines[j].strip()
                                                            if (next_line and 
                                                                len(next_line) > 30 and 
                                                                not any(kw in next_line for kw in ['PubMed', 'MDPI', 'AAFP', 'Nature', 'Oxford', 'CenterWatch', 'Frontiers'])):
                                                                description = next_line[:300]  # 첫 300자
                                                                break
                                                        break
                                        except:
                                            pass
                                        
                                        citations.append({
                                            'id': f'response_citation_{len(citations)+1}',
                                            'text': link_text.strip(),
                                            'title': link_title or link_text.strip(),
                                            'url': href,
                                            'domain': domain,
                                            'description': description,
                                            'type': 'response_citation'
                                        })
                                    else:
                                        links.append({
                                            'text': link_text.strip(),
                                            'url': href,
                                            'title': link_title or '',
                                            'type': 'response_link'
                                        })
                            except:
                                continue

                        # Extract citations
                        citation_elements = await element.query_selector_all('sup, .citation, [data-footnote], [data-citation]')
                        for citation_elem in citation_elements:
                            try:
                                citation_text = await citation_elem.inner_text()
                                citation_link = await citation_elem.query_selector('a')
                                
                                if citation_link:
                                    citation_href = await citation_link.get_attribute('href')
                                    citation_title = await citation_link.get_attribute('title') or await citation_link.inner_text()
                                else:
                                    citation_href = await citation_elem.get_attribute('href')
                                    citation_title = await citation_elem.get_attribute('title')
                                
                                citation_id = await citation_elem.get_attribute('data-footnote') or await citation_elem.get_attribute('data-citation') or citation_text.strip()
                                
                                citations.append({
                                    'id': citation_id,
                                    'text': citation_text.strip(),
                                    'title': citation_title or '',
                                    'url': citation_href or '',
                                    'type': 'citation'
                                })
                            except:
                                continue

                        break
            except:
                continue

        # Sources/Citations 모달에서 직접 항목을 추출하여 구분 수집 (본문 중복 허용)
        modal_success = False
        try:
            await context.page.wait_for_timeout(1500)
            extract = await context.page.evaluate(r'''() => {
                const dialog = document.querySelector('[role="dialog"]');
                if (!dialog) return { main: [], more: [] };
                const anchors = Array.from(dialog.querySelectorAll('a[href^="http"]'));
                const results = { main: [], more: [] };
                
                function sectionFor(el){
                  // 가장 가까운 이전 형제 중 텍스트가 'More'를 포함하면 more, 'Citations'를 포함하면 main
                  let n = el.closest('li') || el;
                  while (n && n !== dialog){
                    let p = n.previousElementSibling;
                    while (p){
                      const t = (p.textContent||'').trim();
                      if (/^\\s*More\\s*$/i.test(t)) return 'more';
                      if (/^\\s*Citations\\s*$/i.test(t)) return 'main';
                      p = p.previousElementSibling;
                    }
                    n = n.parentElement;
                  }
                  // 기본값: main
                  return 'main';
                }
                
                anchors.forEach(a => {
                  try{
                    const li = a.closest('li') || a.parentElement;
                    const block = li ? li.innerText.trim() : a.innerText.trim();
                    const lines = block.split('\n').map(s => s.trim()).filter(Boolean);
                    let domain = '', title = '', desc = '';
                    if (lines.length >= 2){
                      domain = lines[0];
                      title = lines[1];
                      // 이후 줄에서 by/연도/Cited by 등 설명 찾기
                      const meta = lines.slice(2).find(l => /by |\b20\d{2}\b|cited by|—|·/i.test(l));
                      if (meta) desc = meta;
                    } else if (lines.length === 1) {
                      title = lines[0];
                    }
                    const href = a.getAttribute('href');
                    const sec = sectionFor(a);
                    results[sec].push({ href, domain, title, desc, raw:block });
                  }catch(e){}
                });
                return results;
            }''')

            # 1) 모달 Citations → 본문 인용 제목/설명 보정
            # Python에서 모달 메타 매핑 구성
            url_to_meta = {}
            try:
                for item in extract.get('main', []):
                    href = item.get('href')
                    if href:
                        url_to_meta[href] = item
            except Exception:
                url_to_meta = {}

            new_citations = []
            for c in citations:
                if c.get('type') == 'response_citation' and c.get('url') in url_to_meta:
                    meta = url_to_meta[c['url']]
                    title_from_modal = (meta.get('title') or '').strip()
                    desc_from_modal = (meta.get('desc') or '').strip()
                    if title_from_modal:
                        c['title'] = title_from_modal
                    if desc_from_modal and not c.get('description'):
                        c['description'] = desc_from_modal
                new_citations.append(c)

            citations = new_citations

            # 2) 모달 More → sources_citation 추가 (본문과 중복 허용)
            for item in extract.get('more', []):
                href = item.get('href')
                if not href:
                    continue
                lu = href.lower()
                if ('javascript:' in lu or 'mailto:' in lu or '#' in lu or 'openai.com' in lu) or ('sora.chatgpt.com' in lu or 'help.openai.com' in lu) or (lu.startswith('https://chatgpt.com') and 'utm_source' not in lu):
                    continue
                domain = ''
                try:
                    from urllib.parse import urlparse
                    domain = urlparse(href).netloc
                except:
                    pass
                title = (item.get('title') or '').strip() or domain or href
                desc = (item.get('desc') or '').strip()
                citations.append({
                    'id': f'sources_citation_{len(citations)+1}',
                    'text': (item.get('domain') or domain) + ("\n" + title if title else ''),
                    'title': (item.get('domain') or domain) + ("\n" + title if title else ''),
                    'url': href,
                    'domain': domain,
                    'description': desc,
                    'type': 'sources_citation'
                })

            modal_success = True
            # Keep DOM order within sections
            modal_sources_order = extract

            # 기존 response_citation 유지. 아래는 외부 링크 필터만 사용
            def is_external(u: str) -> bool:
                if not u: return False
                lu = u.lower()
                if any(p in lu for p in ['javascript:', 'mailto:', '#', 'openai.com']):
                    return False
                if any(d in lu for d in ['sora.chatgpt.com', 'help.openai.com']):
                    return False
                if lu.startswith('https://chatgpt.com') and 'utm_source' not in lu:
                    return False
                return True

            # 메인 섹션 -> response_citation
            for item in extract.get('main', []):
                href = item.get('href')
                if not is_external(href):
                    continue
                domain = ''
                try:
                    from urllib.parse import urlparse
                    domain = urlparse(href).netloc
                except:
                    pass
                title = item.get('title') or domain or href
                desc = item.get('desc') or ''
                citations.append({
                    'id': f'response_citation_{len(citations)+1}',
                    'text': item.get('domain') or domain,
                    'title': title,
                    'url': href,
                    'domain': domain,
                    'description': desc,
                    'type': 'response_citation'
                })

            # More 섹션 -> sources_citation (본문과 중복 허용)
            for item in extract.get('more', []):
                href = item.get('href')
                if not is_external(href):
                    continue
                domain = ''
                try:
                    from urllib.parse import urlparse
                    domain = urlparse(href).netloc
                except:
                    pass
                title = item.get('title') or domain or href
                desc = item.get('desc') or ''
                citations.append({
                    'id': f'sources_citation_{len(citations)+1}',
                    'text': (item.get('domain') or domain) + ("\n" + title if title else ''),
                    'title': (item.get('domain') or domain) + ("\n" + title if title else ''),
                    'url': href,
                    'domain': domain,
                    'description': desc,
                    'type': 'sources_citation'
                })

            context.log.info(f"모달에서 추출: main={len(extract.get('main', []))}, more={len(extract.get('more', []))}")
            context.log.info(f'총 {len(citations)}개의 citations 추출됨')

        except Exception as e:
            context.log.warning(f'모달 기반 citations 추출 중 오류: {str(e)}')

        # Look for sources in the entire page (모달 실패 시에만 실행)
        if not modal_success:
            all_links = await context.page.query_selector_all('a[href*="http"]')
            for link_elem in all_links:
                try:
                    href = await link_elem.get_attribute('href')
                    text = await link_elem.inner_text()
                    
                    # Skip if already in sources, links, or citations
                    if href and text and not any(s['url'] == href for s in sources) and not any(l['url'] == href for l in links) and not any(c['url'] == href for c in citations):
                        # 모든 외부 링크를 source로 간주 (ChatGPT 내부 링크 제외)
                        is_source = True
                        
                        # 진짜 내부 링크는 제외 (utm_source=chatgpt.com은 외부 링크임)
                        if any(pattern in href.lower() for pattern in [
                            'javascript:', 'mailto:', '#', 'openai.com'
                        ]) or any(domain in href.lower() for domain in [
                            'sora.chatgpt.com', 'help.openai.com'
                        ]) or (href.lower().startswith('https://chatgpt.com') and 'utm_source' not in href):
                            is_source = False
                            
                        if is_source:
                            sources.append({
                                'title': text.strip(),
                                'url': href,
                                'domain': '',
                                'description': '',
                                'type': 'inferred_source'
                            })
                except:
                    continue

        # Create markdown-preserved response
        response_markdown = await preserve_markdown_formatting(context.page, response_html, response_text)

        if response_text:
            # Create nested data structure
            nested_data = {
                'url': context.request.url,
                'question': user_question,
                'response': {
                    'text': response_text,
                    'html': response_html,
                    'markdown': response_markdown,
                    'structured_content': structured_content
                },
                'links': links,
                'citations': citations,
                'sources': sources,
                'tables': tables,
                'modal_sources_order': modal_sources_order,
                'timestamp': str(await context.page.evaluate('Date.now()')),
                'metadata': {
                    'links_count': len(links),
                    'citations_count': len(citations),
                    'sources_count': len(sources),
                    'tables_count': len(tables),
                    'response_length': len(response_text),
                    'has_markdown_tables': len(tables) > 0,
                    'has_citations': len(citations) > 0,
                    'has_sources': len(sources) > 0,
                    'structured_content_count': len(structured_content)
                }
            }

            # Create markdown format output
            markdown_output = await create_markdown_output(nested_data)
            
            # Create combined data structure
            data = {
                'nested_json': nested_data,
                'markdown_output': markdown_output
            }

            context.log.info(f'ChatGPT 응답: {response_text[:200]}...')
            context.log.info('데이터 추출 완료')

        # If no response was found, keep the default error data
        if not response_text:
            data.update({
                'error': '응답을 찾을 수 없음',
                'page_content': (await context.page.content())[:500]
            })
            context.log.warning('응답 텍스트를 찾지 못함')

    except Exception as e:
        context.log.error(f'에러 발생: {str(e)}')
        data.update({
            'error': str(e),
            'page_content': (await context.page.content())[:500]
        })

    return data


async def save_results(data):
    """결과 저장"""
    # Create results directory if it doesn't exist
    os.makedirs('results', exist_ok=True)

    # Generate timestamp for filenames
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    file_suffix = f"_{timestamp}"
    
    if 'nested_json' in data:
        # Save nested JSON format
        nested_json_filename = f'results/chatgpt_nested{file_suffix}.json'
        with open(nested_json_filename, 'w', encoding='utf-8') as f:
            json.dump(data['nested_json'], f, ensure_ascii=False, indent=2)
        
        # Save markdown format
        markdown_filename = f'results/chatgpt_response{file_suffix}.md'
        with open(markdown_filename, 'w', encoding='utf-8') as f:
            if 'markdown_output' in data:
                f.write(data['markdown_output'])
        
        print(f'파일 저장 완료: {nested_json_filename}, {markdown_filename}')
    else:
        # Error case
        error_filename = f'results/chatgpt_error{file_suffix}.json'
        with open(error_filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f'에러 정보 저장: {error_filename}')


async def main() -> None:
    try:
        crawler = PlaywrightCrawler(
            max_requests_per_crawl=1,
            headless=False,
            browser_type='chromium'
        )

        # Define the request handler for ChatGPT
        @crawler.router.default_handler
        async def request_handler(context: PlaywrightCrawlingContext) -> None:
            context.log.info(f'Processing {context.request.url} ...')

            # Wait for page to load
            await context.page.wait_for_load_state('networkidle')
            
            # Set viewport size for consistent layout and resize browser window
            await context.page.set_viewport_size({'width': 1280, 'height': 800})
            
            # Try to resize the browser window using JavaScript
            try:
                await context.page.evaluate('window.resizeTo(1280, 900);')
            except:
                pass  # Some browsers might not allow window resizing
            
            # 연속 크롤링을 위한 메인 루프
            try:
                while True:
                    # Wait for user to input question manually and trigger crawling
                    should_continue = await wait_for_crawling_trigger()
                    
                    if not should_continue:  # User chose to quit
                        print("=== 프로그램 종료 ===")
                        try:
                            await context.page.close()
                            await context.browser.close()
                        except:
                            pass
                        # 강제 종료
                        import os
                        import signal
                        os._exit(0)  # 즉시 프로세스 종료
                        
                    # Perform crawling
                    data = await crawl_chatgpt_response(context)
                    
                    # Save results
                    await save_results(data)
                    
                    # 크롤링 완료 메시지
                    print("\n=== 크롤링 완료 ===")
                    print("결과가 저장되었습니다.")
            
            except KeyboardInterrupt:
                print("\n\n=== 프로그램 종료 ===")
                print("Ctrl+C로 종료되었습니다.")
                return

        # Run the crawler with ChatGPT URL
        await crawler.run(['https://chatgpt.com'])
        
    except KeyboardInterrupt:
        print("\n\n=== 프로그램 강제 종료 ===")
        print("Ctrl+C로 종료되었습니다.")
    except SystemExit as e:
        print(f"\n\n=== 정상 종료 ===")
        print(f"{str(e)}")
    except Exception as e:
        print(f"\n\n=== 예상치 못한 오류 ===")
        print(f"오류: {str(e)}")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n=== 최종 종료 ===")
        print("프로그램이 종료되었습니다.")
    except Exception as e:
        print(f"\n=== 오류 발생 ===")
        print(f"오류: {str(e)}")
    finally:
        print("=== 프로그램 완전 종료 ===")
        exit(0)
