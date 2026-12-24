# easy/e13_interrupt.py
"""
[목적] 그래프를 중간에 멈추고 사람의 대답을 받은 뒤, 멈춘 그 자리부터 이어 간다.

- interrupt(물음): 노드 안에서 그래프를 멈춘다. invoke는 멈춘 채로 돌아오고,
  넘긴 물음은 result["__interrupt__"]에 담겨 있다.
- Command(resume=대답): 같은 thread_id로 이것을 invoke하면 멈춘 노드부터 이어 가고,
  멈췄던 interrupt(...)가 그 대답을 돌려준다.
- 멈춘 곳을 기억해야 하므로 체크포인터가 꼭 필요하다.
- e08(물은 뒤 END로 끝냄)과의 차이: e08은 다음 말이 START부터 다시 시작한다.
  interrupt는 멈춘 노드에서 바로 이어 가므로, "확인받기"처럼 중간에 한 번 묻는 일에 맞다.
- 주의: 이어 갈 때 멈춘 노드는 첫 줄부터 다시 실행된다. interrupt 앞에 한 번만 해야 하는 일을 두지 않는다.

모델 없이 실행된다.

흐름: START → prepare → confirm(여기서 멈춤) ─┬ 네   → run    → END
                                              └ 그 밖 → cancel → END
"""
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    job: str
    answer: str
    result: str


def prepare(state: State) -> dict:
    print("(prepare 실행)")
    return {"job": "사진 100장 지우기"}


def confirm(state: State) -> dict:
    print("(confirm 실행)")      # 이어 갈 때 한 번 더 찍힌다: 노드가 처음부터 다시 실행되기 때문이다
    answer = interrupt(f"'{state['job']}'을(를) 할까요? (네/아니요)")    # 여기서 멈춘다
    return {"answer": answer}    # 이어 가면 Command(resume=...)에 넣은 값이 answer에 들어 있다


def route(state: State) -> str:
    if state["answer"].strip().startswith("네"):
        return "네"
    return "아니요"


def run(state: State) -> dict:
    return {"result": f"'{state['job']}'을(를) 했습니다."}


def cancel(state: State) -> dict:
    return {"result": "취소했습니다."}


builder = StateGraph(State)
for name, node in [("prepare", prepare), ("confirm", confirm), ("run", run), ("cancel", cancel)]:
    builder.add_node(name, node)
builder.add_edge(START, "prepare")
builder.add_edge("prepare", "confirm")
builder.add_conditional_edges("confirm", route, {"네": "run", "아니요": "cancel"})
builder.add_edge("run", END)
builder.add_edge("cancel", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
result = graph.invoke({}, config)                     # confirm에서 멈춘 채 돌아온다
question = result["__interrupt__"][0].value           # interrupt에 넘긴 물음
answer = input(question + " ")
result = graph.invoke(Command(resume=answer), config)  # 멈춘 confirm부터 이어 간다
print(result["result"])
