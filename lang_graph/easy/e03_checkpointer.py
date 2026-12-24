# easy/e03_checkpointer.py
"""
[목적] 체크포인터: invoke가 끝나도 상태를 저장해 두었다가, 다음 invoke에서 이어 쓴다.

- 체크포인터가 없으면 invoke할 때마다 상태가 처음부터 시작한다.
- compile(checkpointer=InMemorySaver())로 만들면 상태를 메모리에 저장한다.
- thread_id는 저장 칸의 이름표다. 같은 thread_id면 이어지고, 다르면 따로 저장된다.
  대화로 치면 사람마다 대화 기록을 따로 두는 것과 같다.
- get_state(config)로 저장된 상태를 꺼내 볼 수 있다.

모델 없이 실행된다. 노드는 count 칸에 1을 더할 뿐이다.

흐름: START → add_one → END
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict):
    count: int


def add_one(state: State) -> dict:
    return {"count": state.get("count", 0) + 1}     # 저장된 값이 없으면 0에서 시작한다


builder = StateGraph(State)
builder.add_node("add_one", add_one)
builder.add_edge(START, "add_one")
builder.add_edge("add_one", END)

# 체크포인터 없이: 매번 처음부터
no_memory = builder.compile()
print("체크포인터 없음:", no_memory.invoke({})["count"], no_memory.invoke({})["count"])   # 1 1

# 체크포인터와 함께: thread_id마다 이어서
graph = builder.compile(checkpointer=InMemorySaver())
a = {"configurable": {"thread_id": "가"}}
b = {"configurable": {"thread_id": "나"}}
print("가:", graph.invoke({}, a)["count"])     # 1
print("가:", graph.invoke({}, a)["count"])     # 2
print("가:", graph.invoke({}, a)["count"])     # 3
print("나:", graph.invoke({}, b)["count"])     # 1  (다른 칸이라 따로 센다)
print("가에 저장된 상태:", graph.get_state(a).values)
