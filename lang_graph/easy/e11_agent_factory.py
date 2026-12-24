# easy/e11_agent_factory.py
"""
[목적] e10의 "모델 + 도구 고리" 그래프를 함수로 감싸, 역할이 다른 에이전트를 여러 개 찍어 낸다.

- make_agent(system, tools): 역할(시스템 메시지)과 도구 목록만 받아, 다 만든 그래프를 돌려준다.
- 그래프 모양은 모두 같고 역할과 도구만 다르다. 여기서는 계산 담당과 글자 담당을 만든다.
- 에이전트마다 자기 도구만 가지므로, 맡은 일에만 집중한다. 도구가 적을수록 모델이 덜 헷갈린다.
- 에이전트도 그래프이므로 invoke로 부른다.

에이전트 하나의 흐름: START → agent ─┬ 도구를 부름 → tools → agent
                                     └ 안 부름     → END
"""
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


@tool
def add(a: int, b: int) -> int:
    """두 정수를 더한다."""
    return a + b


@tool
def multiply(a: int, b: int) -> int:
    """두 정수를 곱한다."""
    return a * b


@tool
def count_chars(text: str) -> int:
    """글자 수를 센다(띄어쓰기 포함)."""
    return len(text)


@tool
def reverse_text(text: str) -> str:
    """글자를 거꾸로 뒤집는다."""
    return text[::-1]


class State(TypedDict):
    messages: Annotated[list, add_messages]


# 에이전트를 찍어 내는 함수
def make_agent(system: str, tools: list):
    model_with_tools = model.bind_tools(tools)

    def agent(state: State) -> dict:
        return {"messages": [model_with_tools.invoke([SystemMessage(system)] + state["messages"])]}

    builder = StateGraph(State)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile()


math_agent = make_agent("너는 계산 담당이다. 계산은 반드시 도구로 하고, 결과를 한 문장으로 답한다.", [add, multiply])
text_agent = make_agent("너는 글자 담당이다. 글자 일은 반드시 도구로 하고, 결과를 한 문장으로 답한다.",[count_chars, reverse_text])

for agent_graph, question in [(math_agent, "(12 + 30) 곱하기 7은?"),
                              (text_agent, "'랭그래프 수업'을 거꾸로 뒤집어 줘")]:
    result = agent_graph.invoke({"messages": [HumanMessage(question)]})
    print(question, "→", result["messages"][-1].content)
