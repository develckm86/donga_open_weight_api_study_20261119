# easy/e20_plan_confirm.py
"""
[목적] e19에 사람의 확인과 파일 저장을 더한다: 모델이 세운 계획을 사람이 본 뒤에만 일을 시작한다.

- confirm: e13의 interrupt로 계획을 보여 주고 멈춘다. 사람이 "네"라고 해야 조사를 시작한다.
  모델의 계획이 엉뚱하면 시간을 쓰기 전에 멈출 수 있다.
- after_confirm: 갈래 함수가 "네"면 Send 목록을, 아니면 END를 돌려준다.
  그래서 add_conditional_edges에 갈 수 있는 곳으로 ["research", END]를 적는다.
- save: 보고서를 report.md 파일로 저장한다. 노드는 상태를 바꾸는 일 말고 파일 쓰기 같은 일도 할 수 있다.
- interrupt를 쓰므로 체크포인터가 필요하다.

흐름: START → plan → confirm(멈춤) ─┬ 네   → (Send × 질문 수) → research … → write → save → END
                                    └ 그 밖 → END
"""
import operator
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send, interrupt
from pydantic import BaseModel, Field

OUT = Path(__file__).parent / "report.md"
model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Plan(BaseModel):
    questions: list[str] = Field(description="주제를 알아보기 위한 짧은 질문 세 개. 질문 하나에 한 가지만 묻는다")


plan_model = model.with_structured_output(Plan)


class State(TypedDict):
    topic: str
    questions: list
    answer: str                              # 계획을 본 사람의 대답
    notes: Annotated[list, operator.add]
    report: str


class QuestionState(TypedDict):
    question: str


def plan(state: State) -> dict:
    result = plan_model.invoke(f"'{state['topic']}'을(를) 알아보기 위한 질문 세 개를 만든다.")
    return {"questions": result.questions}


# 새로 더한 노드 1: 계획을 보여 주고 사람의 대답을 기다린다
def confirm(state: State) -> dict:
    lines = "\n".join(f"  {i}. {q}" for i, q in enumerate(state["questions"], 1))
    answer = interrupt(f"이 계획으로 조사할까요? (네/아니요)\n{lines}")
    return {"answer": answer}


def after_confirm(state: State):
    if not state["answer"].strip().startswith("네"):
        return END
    return [Send("research", {"question": q}) for q in state["questions"]]


def research(state: QuestionState) -> dict:
    answer = model.invoke(f"{state['question']} 두 문장으로 답하라.").content
    return {"notes": [f"Q: {state['question']}\nA: {answer}"]}


def write(state: State) -> dict:
    notes = "\n\n".join(state["notes"])
    report = model.invoke(f"다음 메모로 '{state['topic']}'에 대한 다섯 문장 이내의 보고서를 써라.\n\n{notes}").content
    return {"report": report}


# 새로 더한 노드 2: 파일로 저장한다
def save(state: State) -> dict:
    OUT.write_text(f"# {state['topic']}\n\n{state['report']}\n", encoding="utf-8")
    return {}


builder = StateGraph(State)
for name, node in [("plan", plan), ("confirm", confirm), ("research", research), ("write", write), ("save", save)]:
    builder.add_node(name, node)
builder.add_edge(START, "plan")
builder.add_edge("plan", "confirm")
builder.add_conditional_edges("confirm", after_confirm, ["research", END])
builder.add_edge("research", "write")
builder.add_edge("write", "save")
builder.add_edge("save", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "1"}}
topic = input("조사할 주제: ").strip()
result = graph.invoke({"topic": topic}, config)                   # confirm에서 멈춘다
answer = input(result["__interrupt__"][0].value + "\n> ")
result = graph.invoke(Command(resume=answer), config)              # confirm부터 이어 간다
if result.get("report"):
    print(f"\n{OUT}에 저장했습니다.\n\n{result['report']}")
else:
    print("조사하지 않고 끝냈습니다.")
