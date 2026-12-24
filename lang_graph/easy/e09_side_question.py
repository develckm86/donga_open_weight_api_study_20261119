# easy/e09_side_question.py
"""
[목적] 빈칸을 묻는 중에 사람이 딴 질문을 해도, 답해 준 뒤 하던 물음으로 돌아온다.

e08은 모든 말을 대답으로 읽는다. 이름을 묻는데 "근데 너는 누구야?"라고 하면,
질문에는 답하지 않고 같은 물음만 되풀이한다.

e09에서 더한 것:
- classify: 이번 말이 "대답"인지 "질문"인지 먼저 나눈다.
- chat: 질문이면 답한다.
- route_back: 답한 뒤 빈칸이 남았으면 ask로 돌아가 하던 물음을 다시 한다.
- 그래서 한 번에 AI의 말이 두 개(질문의 답 + 다시 묻기) 나올 수 있다. 루프가 새로 생긴 말을 모두 출력한다.

말할 때마다 그래프는 START(classify)부터 다시 시작한다. 그래도 채운 칸은 체크포인터가 기억하므로
하던 일을 잊지 않는다.

흐름: START → classify ─┬ 질문 → chat ─┬ 빈칸 남음 → ask → END
                        │              └ 다 참     → END
                        └ 대답 → read ─┬ 다시 묻기 → ask  → END
                                       └ 다 참     → done → END
"""
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Kind(BaseModel):
    label: Literal["대답", "질문"]


classify_chain = ChatPromptTemplate.from_messages([
    ("system", "사용자의 마지막 말을 대답과 질문 가운데 하나로 나눈다.\n"
               "- 대답: 자기 이름이나 사는 도시를 알려 주는 말(예: 민수야, 부산 살아)\n"
               "- 질문: AI에게 궁금한 것을 묻는 말(예: 너는 누구야?, 오늘 무슨 요일이야?)"),
    MessagesPlaceholder("messages"),
]) | model.with_structured_output(Kind)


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
    kind: str         # 이번 말의 종류: 대답, 질문
    name: str
    city: str


def missing(state: State) -> str:
    if not state.get("name"):
        return "이름"
    if not state.get("city"):
        return "도시"
    return ""


def classify(state: State) -> dict:
    return {"kind": classify_chain.invoke({"messages": state["messages"][-2:]}).label}


def chat(state: State) -> dict:
    system = SystemMessage("너는 친절한 AI다. 사용자의 마지막 질문에만 한두 문장으로 짧게 답하고, 되묻지 않는다.")   # 다시 묻기는 ask가 맡는다
    return {"messages": [model.invoke([system] + state["messages"])]}


def read(state: State) -> dict:
    found = read_chain.invoke({"messages": state["messages"][-2:]})
    update = {}
    if found.name:
        update["name"] = found.name
    if found.city:
        update["city"] = found.city
    return update


def route_kind(state: State) -> str:
    return state["kind"]


def route_read(state: State) -> str:
    if missing(state):
        return "다시 묻기"
    return "다 참"


# 새로 더한 갈래 함수: 질문에 답한 뒤 돌아갈 곳
def route_back(state: State) -> str:
    if missing(state):
        return "빈칸 남음"
    return "다 참"


def ask(state: State) -> dict:
    questions = {"이름": "이름이 뭐예요?", "도시": "어느 도시에 살아요?"}
    text = questions[missing(state)]
    if state["kind"] == "질문":            # 질문에 답하고 돌아온 경우
        text = "그럼 다시 여쭤볼게요. " + text
    return {"messages": [AIMessage(text)]}


def done(state: State) -> dict:
    return {"messages": [AIMessage(f"{state['name']}님, {state['city']}에 사시는군요! 다 받았습니다.")]}


builder = StateGraph(State)
for name, node in [("classify", classify), ("chat", chat), ("read", read), ("ask", ask), ("done", done)]:
    builder.add_node(name, node)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route_kind, {"질문": "chat", "대답": "read"})
builder.add_conditional_edges("chat", route_back, {"빈칸 남음": "ask", "다 참": END})
builder.add_conditional_edges("read", route_read, {"다시 묻기": "ask", "다 참": "done"})
builder.add_edge("ask", END)
builder.add_edge("done", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
print("끝내려면 '끝'을 입력합니다. 먼저 인사해 보세요.")
while True:
    text = input("나: ").strip()
    if text == "끝":
        break
    before = len(graph.get_state(config).values.get("messages", []))    # 이번 말을 넣기 전의 메시지 수
    result = graph.invoke({"messages": [HumanMessage(text)]}, config)
    for m in result["messages"][before + 1:]:                    # 이번에 새로 생긴 AI의 말을 모두 출력한다
        print("AI:", m.content)
