# easy/e16_send.py
"""
[목적] Send로 같은 노드를 값만 바꿔 여러 번 동시에 실행하고(나눠 보내기), 결과를 한 칸에 모은다.

- 몇 개로 나눌지 미리 모를 때 쓴다. 개수를 모르면 노드를 개수만큼 미리 그려 둘 수 없기 때문이다.
- 갈래 함수(split)가 이름표 대신 Send 목록을 돌려준다.
  Send("work", {"word": "사과"}) = "work 노드를 이 값으로 한 번 실행하라".
- work는 작은 상태(WorkState)를 받는다. 전체 상태가 아니라 자기 몫의 값만 본다.
- results 칸은 operator.add 리듀서다. 동시에 끝난 결과들이 서로 덮어쓰지 않고 모두 모인다(e02).
- 보낸 work가 모두 끝나면 combine이 한 번 실행된다.

모델 없이 실행된다. 실제로는 work 자리에서 모델을 불러 일을 나눠 맡긴다(e19).

흐름: START → (split: 단어마다 Send) → work, work, work … → combine → END
"""
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class State(TypedDict):
    words: list
    results: Annotated[list, operator.add]     # 여러 work의 결과를 이어 붙인다
    summary: str


class WorkState(TypedDict):                    # work 하나가 받는 작은 상태
    word: str


# 갈래 함수: 단어마다 Send를 하나씩 만든다
def split(state: State) -> list:
    return [Send("work", {"word": w}) for w in state["words"]]


def work(state: WorkState) -> dict:
    return {"results": [f"{state['word']}({len(state['word'])}글자)"]}


def combine(state: State) -> dict:
    return {"summary": " / ".join(state["results"])}


builder = StateGraph(State)
builder.add_node("work", work)
builder.add_node("combine", combine)
builder.add_conditional_edges(START, split, ["work"])    # Send를 돌려주는 갈래: 갈 수 있는 노드 목록만 적는다
builder.add_edge("work", "combine")                       # 보낸 work가 모두 끝나면 combine이 한 번 실행된다
builder.add_edge("combine", END)
graph = builder.compile()

result = graph.invoke({"words": ["사과", "바나나", "키위", "블루베리"]})
print(result["summary"])
