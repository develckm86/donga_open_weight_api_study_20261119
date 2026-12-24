# easy/e05_sequence.py
"""
[목적] 노드 여러 개를 한 줄로 잇고, 상태의 칸을 통해 일을 넘겨준다.

- 노드끼리는 값을 직접 주고받지 않는다. 앞 노드가 칸에 적으면 뒤 노드가 그 칸을 읽는다.
- 노드마다 일 하나만 맡는다: 나누기 → 세기 → 보고하기.
- graph.stream()으로 실행하면 노드가 끝날 때마다 그 노드가 바꾼 칸을 하나씩 볼 수 있다.

모델 없이 실행된다.

흐름: START → split → count → report → END
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    text: str         # 처음에 넣는 문장
    words: list       # split이 채운다
    count: int        # count가 채운다
    report: str       # report가 채운다


def split(state: State) -> dict:
    return {"words": state["text"].split()}


def count(state: State) -> dict:
    return {"count": len(state["words"])}          # split이 적은 words 칸을 읽는다


def report(state: State) -> dict:
    return {"report": f"단어 {state['count']}개: {', '.join(state['words'])}"}


builder = StateGraph(State)
builder.add_node("split", split)
builder.add_node("count", count)
builder.add_node("report", report)
builder.add_edge(START, "split")
builder.add_edge("split", "count")
builder.add_edge("count", "report")
builder.add_edge("report", END)
graph = builder.compile()

for step in graph.stream({"text": "랭그래프는 노드를 엣지로 잇는다"}):
    print(step)       # {노드 이름: 그 노드가 돌려준 칸}
