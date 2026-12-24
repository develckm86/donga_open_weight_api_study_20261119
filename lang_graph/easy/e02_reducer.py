# easy/e02_reducer.py
"""
[목적] 리듀서: 노드가 돌려준 값을 칸에 "덮어쓸지, 이어 붙일지" 정한다.

- 리듀서가 없는 칸: 노드가 돌려준 값으로 덮어쓴다. → 마지막 노드의 값만 남는다.
- Annotated[list, operator.add]: 돌려준 리스트를 + 로 이어 붙인다. → 모든 노드의 값이 남는다.
- 대화 기록 칸에는 같은 일을 메시지에 맞게 해 주는 add_messages를 쓴다(e04).

노드는 똑같고 리듀서만 다른 그래프 둘을 만들어 결과를 비교한다. 모델 없이 실행된다.

흐름: START → first → second → END
"""
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class PlainState(TypedDict):
    log: list                               # 리듀서 없음: 덮어쓴다


class AddState(TypedDict):
    log: Annotated[list, operator.add]      # 리듀서 있음: 이어 붙인다


def first(state) -> dict:
    return {"log": ["first가 다녀감"]}


def second(state) -> dict:
    return {"log": ["second가 다녀감"]}


# 상태 양식만 바꿔 같은 모양의 그래프를 만든다
def build(state_type):
    builder = StateGraph(state_type)
    builder.add_node("first", first)
    builder.add_node("second", second)
    builder.add_edge(START, "first")
    builder.add_edge("first", "second")
    builder.add_edge("second", END)
    return builder.compile()


start = {"log": ["시작"]}
print("리듀서 없음:", build(PlainState).invoke(start)["log"])
print("리듀서 있음:", build(AddState).invoke(start)["log"])
