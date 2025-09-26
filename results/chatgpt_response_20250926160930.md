# 질문: 사용자 질문

## 응답

2025년 현재 오픈소스/오픈 모델(Open / Open-weight LLM) 분야에서 주목할 만한 모델들과 그 라이선스 특징들을 정리해볼게요. 필요하면 특정 국가(예: 한국) 또는 산업용(의료, 금융 등)에 특화된 조건도 같이 볼 수 있고요.

경쟁력 있는 오픈소스 모델들

아래 모델들은 공개된 파라미터(가중치) 혹은 상당히 개방적인 조건을 허용하는 라이선스를 가진 것들 중에서, 성능·활용도 면에서 주목받는 것들입니다.

모델 이름	개발자 / 조직	주요 특징	라이선스 및 제약 등
Gemma 3 (Google DeepMind)	Google DeepMind	가벼운 모델 경량화, 멀티모달 및 긴 컨텍스트 처리 등의 기능 강화됨. 
Wikipedia
+1
	“terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님. 
TechCrunch
+1

Qwen 시리즈 (Alibaba)	Alibaba	Vision-Language 기능, 대용량 (예: 72B 파라미터) 모델도 있음. 멀티모달, 멀티언어 지원이 강점. 
Wikipedia
	대부분 Apache-2.0 라이선스를 채택 (상업적 이용 가능). 단, 일부 제약 있는 버전이 있을 수 있음. 
Wikipedia

Mistral (Mixtral, 또한 Magistral)	Mistral AI	“Chain of thought” 또는 reasoning 능력 강화, 효율성 높고 속도/자원 소모가 적은 버전들도 있음. 경량 모델들도 좋고, 일반 사용자/개발자에게 활용도가 높음. 
Wikipedia
+2
Axios
+2
	공개 라이선스(Open source, 혹은 very permissive) 모델들이 많고, 상업적 사용 가능성이 높음. 다만 특정 버전/파생 버전마다 제약이 달라질 수 있음. 
Wikipedia
+1

DBRX (Databricks / Mosaic)	Databricks / Mosaic ML	거대 파라미터, mixture-of-experts 구조, instruction-tuned 버전 포함. 여러 벤치마크들에서 좋은 성능. 
Wikipedia
	Databricks Open Model License 이라는 커스텀 라이선스. 완전한 오픈소스 라이선스 (예: MIT, Apache)와는 다르고, 라이선스 조항을 잘 따져야 함. 
Wikipedia
라이선스 / 오픈 모델 사용시 유의 사항

“오픈”이라고 말해도, 실제로는 여러 제약 조항이 있는 경우가 많아. 아래 항목들을 보면 어떤 점이 중요할지 감 잡을 수 있고, 조직 입장에서는 위험 요인이 될 수 있어.

상업적 이용 가능 여부
  MIT, Apache-2.0 등은 상업적 이용에 거의 제약이 없음.
  그러나 일부 모델 라이선스는 “비영리용(non-commercial)”으로 제한하거나, “사용자 수(active users)” 등 특정 조건이 넘으면 별도 라이선스가 필요하게 함. 예: Llama / Gemma 모델 등의 경우 사용자 수나 기업 규모에 따라 라이선스 조건이 달라지는 조항이 있음. 
TechCrunch
+2
Wikipedia
+2

파생작업(derivatives), fine-tuning, 재배포 가능성
  어떤 라이선스는 모델의 출력을 사용해 다른 모델을 ‘훈련’하는 것(training or improving) 또는 fine-tune한 버전을 배포하는 것을 금지하거나 제한함.
  또한 출력(output)을 상업적 이용이나 재배포에 사용할 수 있는지 여부도 라이선스마다 다름. 
TechCrunch

라이선스의 일관성 / 변경 가능성
  커스텀 라이선스(custom model license)의 경우, 조항이 복잡하고 모호한 경우가 많고, 나중에 조건이 바뀌거나 enforcement(집행)가 불확실할 수 있음.
  기존에 “오픈”이라고 광고했던 모델들도 라이선스 조항이 실제로는 제한적이라는 지적이 있음. 
loyaltyinnovators.com
+1

출처와 데이터 사용, 법적 준수
  모델이 학습된 데이터가 공개 데이터인지, 저작권이 있는 자료를 포함하는지 등의 이슈.
  또한 “Acceptable use policy”나 “출력의 책임 책임 범위” 조항들이 있어서, 법적·윤리적 위험 관리가 필요함.

컨텍스트 길이 / 하드웨어 제약 vs 실제 배포 비용
  모델이 가진 컨텍스트 길이(context window), 메모리 사용량, 추론(inference) 비용 등이 실제 운영 환경(예: 서버, 에지 디바이스)에서 부담이 될 수 있음. 오픈 모델이라도 “가벼운 것(light)”이냐 “거대하고 무거운 것(heavy)”이냐가 중요함.

어떤 모델/라이선스가 “경쟁력 있음”으로 볼 수 있을까?

조직 또는 개인 입장에서 어떤 것이 경쟁력 있다고 할지 판단 기준을 몇 가지 기준으로 제안하면 다음과 같고, 그 기준을 만족하는 모델 라이선스 유형이 보통 유리해.

상업적으로 자유롭게 사용할 수 있는 라이선스 (Apache 2.0, MIT, 혹은 비슷한 퍼미시브(permissive) 라이선스).

파생작업(fine-tuning, 커스터마이징, 배포 등)이 가능한 것.

비교적 하드웨어 요구사항이 낮아 인프라 구축 비용 줄일 수 있는 것.

컨텍스트 길이나 멀티모달 처리 등, 실제 어플리케이션 요건 만족 가능성.

라이선스 조항이 명확하고, 법적 불확실성(예: 사용자 수 제한, 지역 제한, “acceptable-use” 와 같은 조항)에 덜 걸리는 것.

필요하면 한국 내에서 법적/상업적 활용 관점에서 특히 주의해야 할 조항들을 같이 비교해 줄까? 아니면 특정 용도(예: 챗봇, 고객응대, 의료 문서 요약 등)에 맞는 추천 모델들을 골라줄까?

## 표

### 표 1

| 모델 이름 | 개발자 / 조직 | 주요 특징 | 라이선스 및 제약 등 |
| --- | --- | --- | --- |
| Gemma 3 (Google DeepMind) | Google DeepMind | 가벼운 모델 경량화, 멀티모달 및 긴 컨텍스트 처리 등의 기능 강화됨. 
Wikipedia
+1 | “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님. 
TechCrunch
+1 |
| Qwen 시리즈 (Alibaba) | Alibaba | Vision-Language 기능, 대용량 (예: 72B 파라미터) 모델도 있음. 멀티모달, 멀티언어 지원이 강점. 
Wikipedia | 대부분 Apache-2.0 라이선스를 채택 (상업적 이용 가능). 단, 일부 제약 있는 버전이 있을 수 있음. 
Wikipedia |
| Mistral (Mixtral, 또한 Magistral) | Mistral AI | “Chain of thought” 또는 reasoning 능력 강화, 효율성 높고 속도/자원 소모가 적은 버전들도 있음. 경량 모델들도 좋고, 일반 사용자/개발자에게 활용도가 높음. 
Wikipedia
+2
Axios
+2 | 공개 라이선스(Open source, 혹은 very permissive) 모델들이 많고, 상업적 사용 가능성이 높음. 다만 특정 버전/파생 버전마다 제약이 달라질 수 있음. 
Wikipedia
+1 |
| DBRX (Databricks / Mosaic) | Databricks / Mosaic ML | 거대 파라미터, mixture-of-experts 구조, instruction-tuned 버전 포함. 여러 벤치마크들에서 좋은 성능. 
Wikipedia | Databricks Open Model License 이라는 커스텀 라이선스. 완전한 오픈소스 라이선스 (예: MIT, Apache)와는 다르고, 라이선스 조항을 잘 따져야 함. 
Wikipedia |

## Sources

- **en.wikipedia.org**: [Wikipedia](https://en.wikipedia.org/wiki/Qwen?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.

- **en.wikipedia.org**: [Wikipedia](https://en.wikipedia.org/wiki/DBRX?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.

- **en.wikipedia.org**: [Wikipedia
+1](https://en.wikipedia.org/wiki/Gemma_%28language_model%29?utm_source=chatgpt.com)

- **en.wikipedia.org**: [Wikipedia
+1](https://en.wikipedia.org/wiki/Mistral_AI?utm_source=chatgpt.com)

- **loyaltyinnovators.com**: [loyaltyinnovators.com
+1](https://loyaltyinnovators.com/index.php/2025/03/14/open-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)

- **techcrunch.com**: [TechCrunch](https://techcrunch.com/2025/03/14/open-ai-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)
  - Qwen 시리즈 (Alibaba)	Alibaba	Vision-Language 기능, 대용량 (예: 72B 파라미터) 모델도 있음. 멀티모달, 멀티언어 지원이 강점.

## 인용

- Wikipedia
+1: [Wikipedia
+1](https://en.wikipedia.org/wiki/Gemma_%28language_model%29?utm_source=chatgpt.com)
- TechCrunch
+1: [TechCrunch
+1](https://techcrunch.com/2025/03/14/open-ai-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)
- Wikipedia: [Wikipedia](https://en.wikipedia.org/wiki/Qwen?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.
- Wikipedia: [Wikipedia](https://en.wikipedia.org/wiki/Qwen?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.
- Wikipedia
+2
Axios
+2: [Wikipedia
+2
Axios
+2](https://en.wikipedia.org/wiki/Mistral_AI?utm_source=chatgpt.com)
- Wikipedia
+1: [Wikipedia
+1](https://en.wikipedia.org/wiki/Mistral_AI?utm_source=chatgpt.com)
- Wikipedia: [Wikipedia](https://en.wikipedia.org/wiki/DBRX?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.
- Wikipedia: [Wikipedia](https://en.wikipedia.org/wiki/DBRX?utm_source=chatgpt.com)
  - “terms” 라이선스가 존재하며, 오픈이라지만 상업적 이용이나 출력(output)의 활용, 파생작업(derivatives)에 제약이 있을 수 있음. “완전한 자유” 수준은 아님.
- TechCrunch
+2
Wikipedia
+2: [TechCrunch
+2
Wikipedia
+2](https://techcrunch.com/2025/03/14/open-ai-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)
- TechCrunch: [TechCrunch](https://techcrunch.com/2025/03/14/open-ai-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)
  - Qwen 시리즈 (Alibaba)	Alibaba	Vision-Language 기능, 대용량 (예: 72B 파라미터) 모델도 있음. 멀티모달, 멀티언어 지원이 강점.
- loyaltyinnovators.com
+1: [loyaltyinnovators.com
+1](https://loyaltyinnovators.com/index.php/2025/03/14/open-model-licenses-often-carry-concerning-restrictions/?utm_source=chatgpt.com)
