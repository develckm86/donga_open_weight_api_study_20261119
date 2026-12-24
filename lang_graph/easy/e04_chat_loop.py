# easy/e04_chat_loop.py
"""
[목적] e02의 리듀서와 e03의 체크포인터를 합쳐, 앞의 말을 기억하는 챗봇을 만든다.

- messages 칸은 add_messages 리듀서라 대화가 이어 붙는다.
- 체크포인터가 대화 기록을 저장하므로, 매번 "이번 말 하나"만 넣어도 모델은 전체 기록을 본다.
- 대화 루프(while)는 그래프 밖에 있다. 그래프 한 번 실행 = 말 한 번 주고받기.

해 보기: "내 이름은 민수야"라고 한 뒤 "내 이름이 뭐라고?"라고 물어 본다.

흐름: START → chat → END (말할 때마다 한 바퀴)
"""
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class State(TypedDict):
    messages: Annotated[list, add_messages]    # 대화 기록. 덮어쓰지 않고 이어 붙인다


def chat(state: State) -> dict:
    return {"messages": [model.invoke(state["messages"])]}    # 기록 전체를 보고 답한다


builder = StateGraph(State)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
print("끝내려면 '끝'을 입력합니다.")
while True:
    text = input("나: ").strip()
    if text == "끝":
        break
    result = graph.invoke({"messages": [HumanMessage(text)]}, config)   # 이번 말 하나만 넣는다
    print("AI:", result["messages"][-1].content)
