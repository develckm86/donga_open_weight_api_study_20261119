# easy/e10_tools.py
"""
[목적] 모델에게 도구(파이썬 함수)를 쥐여 주어, 짐작하지 않고 도구로 확인한 뒤 답하게 한다.

- @tool: 함수를 도구로 만든다. 함수의 독스트링이 도구 설명이 되어, 모델이 언제 쓸지 판단한다.
- model.bind_tools(tools): 모델에게 쓸 수 있는 도구 목록을 알려 준다.
  모델은 도구를 직접 실행하지 않는다. "이 도구를 이 값으로 불러 달라"는 요청(tool_calls)만 남긴다.
- ToolNode: 그 요청대로 함수를 실제로 실행하고, 결과를 메시지(ToolMessage)로 남긴다.
- tools_condition: 모델이 도구를 불렀으면 "tools" 노드로, 안 불렀으면 END로 보내는 갈래 함수다.
- tools → agent로 다시 이으므로, 모델은 결과를 보고 답하거나 도구를 또 부른다(고리).
- 도구를 늘리려면 tools 목록에 함수만 더하면 된다. 그래프는 바꾸지 않는다.

흐름: START → agent ─┬ 도구를 부름 → tools → agent (다시)
                     └ 안 부름     → END
"""
from datetime import date
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


@tool
def multiply(a: int, b: int) -> int:
    """두 정수를 곱한다."""
    return a * b


@tool
def today() -> str:
    """오늘 날짜를 YYYY-MM-DD 모양으로 알려 준다."""
    return date.today().isoformat()


tools = [multiply, today]
model_with_tools = model.bind_tools(tools)


class State(TypedDict):
    messages: Annotated[list, add_messages]


def agent(state: State) -> dict:
    return {"messages": [model_with_tools.invoke(state["messages"])]}


builder = StateGraph(State)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))      # tools_condition이 "tools"라는 이름으로 보내므로 이름을 맞춘다
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")
graph = builder.compile()

result = graph.invoke({"messages": [HumanMessage("1234 곱하기 5678은 얼마야? 그리고 오늘 날짜도 알려 줘.")]})
for m in result["messages"]:
    m.pretty_print()          # 사람 → AI(도구 요청) → 도구 결과 → AI(답) 순서를 보여 준다
