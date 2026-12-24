# easy: LangGraph 쉬운 버전

`lg/` 수업 파일에서 **차시마다 배우려는 개념 하나**만 뽑아 다시 만든 예제입니다.
쇼핑몰이나 마왕 루카 같은 상황 설정은 빼고, 개념이 잘 보이는 가장 작은 예로 바꿨습니다.
개념에 모델이 필요 없으면 모델 없이 돌아가게 만들었습니다(✗ 표시).

## 실행

`graph_test` 폴더에서 실행합니다.

```
python easy/e01_first_graph.py
```

- 모델이 필요한 파일은 Ollama에 `gemma4:e4b`가 있어야 합니다.
- e14, e15는 `langgraph-checkpoint-sqlite` 패키지가 필요합니다: `pip install langgraph-checkpoint-sqlite`

## 파일과 원래 차시

| 파일 | 배우는 것 | 모델 | 원래 차시 |
|---|---|---|---|
| e01_first_graph | 상태, 노드, 엣지, invoke | ○ | l01 |
| e02_reducer | 리듀서: 덮어쓰기와 이어 붙이기 | ✗ | l02 |
| e03_checkpointer | 체크포인터와 thread_id | ✗ | l03 |
| e04_chat_loop | 기억하는 챗봇(리듀서 + 체크포인터 + 루프) | ○ | l04, l05 |
| e05_sequence | 노드 여러 개를 이어 칸으로 일 넘기기, stream | ✗ | l06 |
| e06_branch | 모델의 분류 + 갈래 함수 | ○ | l07 |
| e07_rules | 모델은 값만 뽑고, 결정은 코드 규칙 | ○ | l08, l09 |
| e08_fill_slots | 빈칸 채우기: 물은 뒤 END, 다음 말에 이어 감 | ○ | l10, l12 |
| e09_side_question | 딴 질문에 답하고 하던 물음으로 돌아오기 | ○ | l11 |
| e10_tools | 도구, ToolNode, tools_condition 고리 | ○ | l13, l14, l15 |
| e11_agent_factory | 에이전트를 찍어 내는 함수(make_agent) | ○ | l16 |
| e12_subagent_tool | 에이전트를 도구로 감싸 일 맡기기 | ○ | l17, l18 |
| e13_interrupt | interrupt로 멈추고 Command(resume)로 이어 가기 | ✗ | l19, l23 |
| e14_sqlite | 파일(SQLite) 체크포인터 | ✗ | l20 |
| e15_approval + e15_admin | 다른 프로그램에서 승인해 이어 가기 | ✗ | l21, l22 |
| e16_send | Send로 나눠 보내고 operator.add로 모으기 | ✗ | l24, l25 |
| e17_review_loop | 그래프 안의 고리(쓰기 → 검사 → 고쳐 쓰기)와 멈추는 조건 | ○ | l24 |
| e18_researcher | 필요한 자료만 골라 읽는 조사원 에이전트 | ○ | l26 |
| e19_plan_send | 계획 → 나눠 맡기기 → 모으기 | ○ | l27 |
| e20_plan_confirm | 계획을 사람이 확인한 뒤 조사하고 파일로 저장 | ○ | l28, l29 |

루카 차시(l05, l09, l12, l15, l18, l23, l25, l29)는 앞 차시의 개념을 게임에 옮긴 것이라 따로 만들지 않고 같은 개념의 파일에 묶었습니다.
l14(도구 하나 더하기)와 l22(파일에 기록 남기기)도 새 개념이 작아서 e10, e20의 설명에 넣었습니다.
