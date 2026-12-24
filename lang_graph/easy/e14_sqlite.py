# easy/e14_sqlite.py
"""
[목적] 체크포인터를 파일(SQLite)로 바꿔, 프로그램을 껐다 켜도 상태가 남게 한다.

- InMemorySaver: 메모리에 저장한다. 프로그램이 꺼지면 사라진다.
- SqliteSaver: e14.sqlite 파일에 저장한다. 프로그램을 다시 실행해도 이어진다.
- 바꾼 것은 체크포인터를 만드는 줄뿐이다. 그래프와 노드는 e03과 같다.
- interrupt로 멈춘 자리도 파일에 남으므로, 다음 날 켜서 이어 갈 수도 있다(e15).

해 보기: 같은 이름으로 여러 번 실행하면 숫자가 계속 늘어난다. 다른 이름은 1부터 센다.
처음부터 다시 하려면 e14.sqlite 파일을 지운다.

흐름: START → add_one → END
"""
import sqlite3
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

DB = Path(__file__).parent / "e14.sqlite"      # 이 파일과 같은 폴더에 만든다


class State(TypedDict):
    count: int


def add_one(state: State) -> dict:
    return {"count": state.get("count", 0) + 1}


builder = StateGraph(State)
builder.add_node("add_one", add_one)
builder.add_edge(START, "add_one")
builder.add_edge("add_one", END)
memory = SqliteSaver(sqlite3.connect(DB, check_same_thread=False))    # 바꾼 줄: 파일에 저장한다
graph = builder.compile(checkpointer=memory)

name = input("이름: ").strip()
config = {"configurable": {"thread_id": name}}
print(f"{name}님은 {graph.invoke({}, config)['count']}번째로 실행했습니다.")
