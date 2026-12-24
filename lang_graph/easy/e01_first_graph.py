# easy/e01_first_graph.py
"""
[목적] 그래프의 네 부품(상태, 노드, 엣지, 실행)을 가장 작게 만들어 본다.

- 상태(State): 노드들이 함께 보는 딕셔너리의 모양. 여기서는 question, answer 두 칸이다.
- 노드: 상태를 받아 "바꿀 칸만" 딕셔너리로 돌려주는 함수다.
- 엣지: 노드를 실행하는 순서다. START에서 시작해 END에서 끝난다.
- compile()은 설계도를 실행할 수 있는 그래프로 만들고,
  invoke()는 처음 상태를 넣어 실행한 뒤 마지막 상태를 돌려준다.

흐름: START → answer → END
"""
from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


# 1) 상태: 칸 두 개
class State(TypedDict):
    question: str     # 질문
    answer: str       # 답


# 2) 노드: question 칸을 읽고 answer 칸만 돌려준다. question 칸은 그대로 남는다
def answer(state: State) -> dict:
    reply = model.invoke(state["question"])
    return {"answer": reply.content}


# 3) 그래프: 노드를 넣고 엣지로 잇는다
builder = StateGraph(State)
builder.add_node("answer", answer)
builder.add_edge(START, "answer")
builder.add_edge("answer", END)
graph = builder.compile()

# 4) 실행: 처음 상태를 넣으면 마지막 상태가 나온다
result = graph.invoke({"question": "하늘은 왜 파란가요? 한 문장으로 답해 주세요."})
print("질문:", result["question"])
print("답:", result["answer"])
