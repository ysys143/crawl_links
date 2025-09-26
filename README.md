
# ChatGPT 응답 크롤러

ChatGPT 웹사이트에서 사용자의 질문과 AI 응답을 자동으로 크롤링하여 구조화된 데이터로 저장하는 도구입니다. 응답 텍스트, 표, 인용(citations), 출처(sources) 정보를 추출하고 JSON 및 Markdown 형식으로 저장합니다.


## 요구사항

- Python 3.8 이상
- uv (패키지 관리)
- Playwright 지원 브라우저 (Chrome/Chromium)

## 설치 방법

### 1. 가상환경 생성 및 활성화
```bash
uv venv
source .venv/bin/activate
```

### 2. 의존성 설치
```bash
# uv를 사용하여 의존성 설치
uv pip install -r requirements.txt

# Playwright 브라우저 설치 (Chrome/Chromium)
playwright install chromium
```

## 사용 방법

### 기본 실행
```bash
python crawl.py
```

### 사용 절차

1. **브라우저 준비**: 프로그램 실행 시 ChatGPT 웹사이트(https://chatgpt.com)가 자동으로 열립니다.

2. **수동 질문 입력**: 브라우저에서 직접 ChatGPT에 질문을 입력하고 응답을 기다립니다.

3. **Sources 모달 열기**: 응답이 완료되면 결과 하단의 'Sources' 버튼을 클릭하여 인용 출처 모달을 엽니다.

4. **크롤링 시작**: 터미널에서 `c` 또는 `crawl`을 입력하여 데이터 추출을 시작합니다.

5. **결과 확인**: 크롤링이 완료되면 `results/` 폴더에 JSON과 Markdown 파일이 저장됩니다.

### 제어 명령어
- `c` 또는 `crawl`: 크롤링 시작
- `q` 또는 `quit`: 프로그램 종료
- `Ctrl+C`: 강제 종료

## 출력 형식

크롤링 결과는 `results/` 폴더에 다음과 같은 파일들로 저장됩니다:

### JSON 파일 (`chatgpt_nested_타임스탬프.json`)
구조화된 데이터를 포함:
- 질문 텍스트
- AI 응답 (텍스트, HTML, Markdown)
- 추출된 표 데이터
- 인용(citations) 목록
- 출처(sources) 정보
- 메타데이터 (링크 수, 인용 수 등)

### Markdown 파일 (`chatgpt_response_타임스탬프.md`)
읽기 쉬운 형식:
- 질문과 응답 텍스트
- 표 데이터 (Markdown 표 형식)
- 인용 목록
- 출처 링크
- 관련 링크
