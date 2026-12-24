# easy/e15_approval.py
"""
[목적] 사람 담당자의 승인을 기다린다. 요청하는 사람과 승인하는 사람이 다른 프로그램, 다른 때에 이어 간다.

- 요청 프로그램(이 파일): 요청을 받으면 approve 노드의 interrupt에서 멈추고, 프로그램은 그대로 끝난다.
- 승인 프로그램(e15_admin.py): 같은 SQLite 파일을 열어 멈춘 요청을 찾고, Command(resume=...)로 이어 간다.
- e13의 interrupt + e14의 SqliteSaver를 합친 것이다. 멈춘 자리가 파일에 남기 때문에
  다른 프로그램이, 나중에 이어 갈 수 있다.
- e15_admin.py는 이 파일의 graph를 import해서 쓴다.
  if __name__ == "__main__": 아래는 이 파일을 직접 실행할 때만 돈다. import할 때는 돌지 않는다.

실행 순서:
  1) python easy/e15_approval.py  → 이름과 요청 입력 (멈춘 채 끝남)
  2) python easy/e15_admin.py     → 승인 또는 거절
  3) python easy/e15_approval.py  → 같은 이름으로 들어와 결과 확인

흐름: START → approve(멈춤: 담당자를 기다림) ─┬ 승인 → accept → END
                                              └ 거절 → reject → END
"""
import sqlite3
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

DB = Path(__file__).parent / "e15.sqlite"


class State(TypedDict):
    request: str      # 요청 내용
    decision: str     # 담당자의 결정
    result: str       # 결과 안내


def approve(state: State) -> dict:
    decision = interrupt(state["request"])      # 담당자가 결정할 때까지 멈춘다
    return {"decision": decision}


def route(state: State) -> str:
    if state["decision"].strip() == "승인":
        return "승인"
    return "거절"


def accept(state: State) -> dict:
    return {"result": f"'{state['request']}' 요청이 승인되었습니다."}


def reject(state: State) -> dict:
    return {"result": f"'{state['request']}' 요청이 거절되었습니다."}


builder = StateGraph(State)
builder.add_node("approve", approve)
builder.add_node("accept", accept)
builder.add_node("reject", reject)
builder.add_edge(START, "approve")
builder.add_conditional_edges("approve", route, {"승인": "accept", "거절": "reject"})
builder.add_edge("accept", END)
builder.add_edge("reject", END)
memory = SqliteSaver(sqlite3.connect(DB, check_same_thread=False))
graph = builder.compile(checkpointer=memory)

if __name__ == "__main__":
    name = input("이름: ").strip()
    config = {"configurable": {"thread_id": name}}
    saved = graph.get_state(config)
    if saved.next:                                  # 멈춘 곳이 있으면 아직 기다리는 중
        print("담당자의 승인을 기다리는 중입니다. 나중에 다시 확인하세요.")
    else:
        if saved.values.get("result"):              # 끝난 요청이 있으면 결과를 보여 준다
            print("지난 요청 결과:", saved.values["result"])
        request = input("새 요청(그만두려면 Enter): ").strip()
        if request:
            graph.invoke({"request": request, "decision": "", "result": ""}, config)   # approve에서 멈춘다
            print("요청했습니다. 담당자가 처리하면 다시 실행해 결과를 확인하세요.")
