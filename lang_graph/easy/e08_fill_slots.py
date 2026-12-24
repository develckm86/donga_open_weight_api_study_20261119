# easy/e08_fill_slots.py
"""
[목적] 필요한 정보(빈칸)가 다 모일 때까지 하나씩 묻는다.

- 빈칸 두 개: name(이름), city(사는 도시).
- read는 이번 말에서 찾은 칸만 돌려준다. 못 찾은 칸(빈 글자)은 돌려주지 않으므로 저장된 값이 그대로 남는다.
- 빈칸이 남으면 ask가 물은 뒤 END로 끝난다. 그래프 안에서는 사람의 다음 말을 기다릴 수 없기 때문이다.
  사람의 대답은 다음 invoke로 들어오고, 그때까지 채운 칸은 체크포인터가 기억한다.
- 다 차면 done이 정리해서 말한다.

해 보기: "안녕" → (이름을 묻는다) → "민수야" → (도시를 묻는다) → "부산"
         또는 한 번에 "나는 부산 사는 민수야"

흐름: START → read → (route) ─┬ 다시 묻기 → ask  → END   (다음 말을 기다린다)
                             └ 다 참     → done → END
"""
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Slots(BaseModel):
    name: str = Field(description="사람 이름. 말에 없으면 빈 글자")
    city: str = Field(description="사는 도시. 말에 없으면 빈 글자")


read_chain = ChatPromptTemplate.from_messages([
    ("system", "AI의 물음과 사용자의 마지막 말을 보고 사용자의 이름과 사는 도시를 찾는다. "
               "사용자가 말하지 않은 칸은 빈 글자로 둔다."),
    MessagesPlaceholder("messages"),
]) | model.with_structured_output(Slots)


class State(TypedDict):
    messages: Annotated[list, add_messages]
    name: str
    city: str


# 도우미 함수: 아직 빈 첫 칸의 이름. 다 찼으면 빈 글자
def missing(state: State) -> str:
    if not state.get("name"):
        return "이름"
    if not state.get("city"):
        return "도시"
    return ""


def read(state: State) -> dict:
    found = read_chain.invoke({"messages": state["messages"][-2:]})   # AI의 물음 + 사용자의 대답
    update = {}
    if found.name:                 # 찾은 칸만 담는다
        update["name"] = found.name
    if found.city:
        update["city"] = found.city
    return update


def route(state: State) -> str:
    if missing(state):
        return "다시 묻기"
    return "다 참"


def ask(state: State) -> dict:
    questions = {"이름": "이름이 뭐예요?", "도시": "어느 도시에 살아요?"}
    return {"messages": [AIMessage(questions[missing(state)])]}


def done(state: State) -> dict:
    return {"messages": [AIMessage(f"{state['name']}님, {state['city']}에 사시는군요! 다 받았습니다.")]}


builder = StateGraph(State)
builder.add_node("read", read)
builder.add_node("ask", ask)
builder.add_node("done", done)
builder.add_edge(START, "read")
builder.add_conditional_edges("read", route, {"다시 묻기": "ask", "다 참": "done"})
builder.add_edge("ask", END)       # 물었으면 끝내고 사람의 다음 말을 기다린다
builder.add_edge("done", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
print("끝내려면 '끝'을 입력합니다.")
while True:
    text = input("나: ").strip()
    if text == "끝":
        break
    result = graph.invoke({"messages": [HumanMessage(text)]}, config)
    print("AI:", result["messages"][-1].content)
