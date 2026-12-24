# easy/e12_subagent_tool.py
"""
[목적] 에이전트를 도구로 감싸, 팀장 에이전트가 담당자 에이전트에게 일을 맡기게 한다.

- ask_math, ask_text 도구 안에서 e11의 담당자 에이전트를 invoke한다. 팀장 눈에는 그냥 도구 두 개다.
- 고리가 두 겹이다: 팀장의 agent⇄tools 고리 안에서, 담당자의 agent⇄tools 고리가 또 돈다.
- 담당자는 팀장과 대화 기록을 나누지 않는다. 맡을 때마다 빈 기록으로 시작한다.
  그래서 팀장은 일을 맡길 때 필요한 내용을 request에 모두 적어야 한다.
  도구 설명에 request 예시를 적어 두면 팀장이 할 일을 빠뜨리지 않는다.
  (예시가 없을 때 팀장이 '안녕하세요'만 넘겨, 글자 담당이 뒤집지 않고 글자 수를 센 적이 있다.)
- 팀장은 도구 네 개를 직접 들지 않고 담당자 둘만 안다. 일이 늘어도 팀장의 도구는 단순하다.

흐름(팀장): START → boss ─┬ 도구 요청 → tools(ask_math / ask_text → 담당자 그래프 실행) → boss
                          └ 안 부름   → END
"""
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


# 1) 담당자들이 쓰는 도구(e11과 같다)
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


def make_agent(system: str, tools: list):        # e11과 같다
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
text_agent = make_agent("너는 글자 담당이다. 글자 일은 반드시 도구로 하고, 결과를 한 문장으로 답한다.",
                        [count_chars, reverse_text])


# 2) 새로 만든 것: 담당자를 부르는 도구
@tool
def ask_math(request: str) -> str:
    """계산 담당에게 계산을 맡긴다. request에는 할 일과 숫자를 모두 적는다(예: 15 곱하기 4를 계산해 줘)."""
    result = math_agent.invoke({"messages": [HumanMessage(request)]})    # 담당자는 빈 기록에서 시작한다
    return result["messages"][-1].content


@tool
def ask_text(request: str) -> str:
    """글자 담당에게 글자 세기나 뒤집기를 맡긴다. request에는 할 일과 글자를 모두 적는다(예: '안녕'을 거꾸로 뒤집어 줘)."""
    result = text_agent.invoke({"messages": [HumanMessage(request)]})
    return result["messages"][-1].content


# 3) 팀장: 담당자 도구 둘만 가진 에이전트
boss = make_agent("너는 팀장이다. 계산은 ask_math, 글자 일은 ask_text에게 맡기고, "
                  "담당자들의 답을 모아 한두 문장으로 답한다.", [ask_math, ask_text])

result = boss.invoke({"messages": [HumanMessage("15 곱하기 4를 계산하고, '안녕하세요'를 거꾸로 뒤집어 줘.")]})
for m in result["messages"]:
    m.pretty_print()          # 팀장이 어떤 담당자에게 무엇을 맡겼는지 보인다
