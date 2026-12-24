# easy/e18_researcher.py
"""
[목적] 자료를 모두 프롬프트에 넣지 않고, 에이전트가 목록을 보고 필요한 자료만 골라 읽은 뒤 근거를 붙여 답한다.

- 도구 두 개: list_docs(자료 목록 보기), read_doc(자료 하나 읽기). 자료는 docs 폴더의 txt 파일이다.
- 모델은 질문을 보고 목록부터 확인한 뒤, 필요한 파일만 읽는다. 관계없는 파일(금붕어)은 읽지 않는다.
  자료가 수백 개여도 필요한 것만 읽으므로 프롬프트가 길어지지 않는다.
- 그래프는 e10과 같다. 새 LangGraph 기능은 없고, 도구와 역할(시스템 메시지)만 다르다.

흐름: START → agent ─┬ 도구를 부름 → tools → agent
                     └ 안 부름     → END
"""
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

DOCS = Path(__file__).parent / "docs"
model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


@tool
def list_docs() -> list:
    """읽을 수 있는 자료 파일 이름 목록을 돌려준다."""
    return [p.name for p in DOCS.glob("*.txt")]


@tool
def read_doc(name: str) -> str:
    """자료 파일 하나의 내용을 돌려준다. name에는 list_docs에 나온 파일 이름을 그대로 적는다."""
    path = DOCS / name
    if not path.exists():
        return f"{name} 파일이 없습니다."
    return path.read_text(encoding="utf-8")


tools = [list_docs, read_doc]
model_with_tools = model.bind_tools(tools)
SYSTEM = ("너는 조사원이다. 먼저 list_docs로 목록을 보고, 질문에 필요한 파일만 read_doc으로 읽는다. "
          "자료에 있는 내용으로만 답하고, 답 끝에 근거로 읽은 파일 이름을 적는다.")


class State(TypedDict):
    messages: Annotated[list, add_messages]


def agent(state: State) -> dict:
    return {"messages": [model_with_tools.invoke([SystemMessage(SYSTEM)] + state["messages"])]}


builder = StateGraph(State)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")
graph = builder.compile()

result = graph.invoke({"messages": [HumanMessage("고양이와 강아지 중 누가 잠을 더 많이 자?")]})
for m in result["messages"]:
    if m.type == "ai" and m.tool_calls:
        for call in m.tool_calls:
            print("도구 사용:", call["name"], call["args"])
print("\n답:", result["messages"][-1].content)
