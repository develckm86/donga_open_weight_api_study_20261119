# easy/e17_review_loop.py
"""
[목적] 그래프 안에 고리를 만든다: 쓰기 → 검사 → (모자라면) 고쳐 쓰기 → 다시 검사 …

- 검사는 갈래 함수(check)의 규칙이다: LIMIT 글자 이하면 통과.
- 통과하지 못하면 rewrite로 가고, rewrite는 다시 check로 돌아온다(고리).
- 고리가 끝없이 돌지 않게 tries 칸에 고쳐 쓴 횟수를 세고, MAX_TRIES에 이르면 멈춘다.
  고리를 만들 때는 늘 "언제 멈추는가"를 함께 정한다.

흐름: START → write → (check) ─┬ 통과          → END
                       ↑       ├ 그만(횟수 끝) → END
                       │       └ 고쳐 쓰기 → rewrite
                       └─────────────────────────┘
"""
from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph

LIMIT = 40          # 통과 기준: 40글자 이하
MAX_TRIES = 3       # 고쳐 쓰기는 많아야 세 번
model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class State(TypedDict):
    topic: str
    draft: str
    tries: int


def write(state: State) -> dict:
    text = model.invoke(f"'{state['topic']}'을(를) 소개하는 글을 세 문장으로 써라.").content
    return {"draft": text, "tries": 0}


def rewrite(state: State) -> dict:
    text = model.invoke(f"다음 글을 {LIMIT}글자 이하 한 문장으로 줄여라. 줄인 글만 적어라.\n{state['draft']}").content
    return {"draft": text.strip(), "tries": state["tries"] + 1}


def check(state: State) -> str:
    if len(state["draft"]) <= LIMIT:
        return "통과"
    if state["tries"] >= MAX_TRIES:
        return "그만"
    return "고쳐 쓰기"


builder = StateGraph(State)
builder.add_node("write", write)
builder.add_node("rewrite", rewrite)
builder.add_edge(START, "write")
builder.add_conditional_edges("write", check, {"통과": END, "그만": END, "고쳐 쓰기": "rewrite"})
builder.add_conditional_edges("rewrite", check, {"통과": END, "그만": END, "고쳐 쓰기": "rewrite"})
graph = builder.compile()

for step in graph.stream({"topic": "고양이"}):
    for node, update in step.items():
        print(f"[{node}] {len(update['draft'])}글자: {update['draft']}\n")
