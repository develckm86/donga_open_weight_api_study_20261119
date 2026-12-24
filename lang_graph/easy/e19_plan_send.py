# easy/e19_plan_send.py
"""
[목적] 큰 일을 계획 → 나눠 맡기기 → 모으기로 푼다. (e16의 Send를 모델과 함께 쓴다)

- plan: 모델이 주제를 보고 작은 질문 세 개를 만든다. with_structured_output(Plan)으로 질문 목록만 받는다.
- send_questions: 질문마다 Send를 하나씩 보낸다. 질문 수는 모델이 정하므로 미리 알 수 없다 → Send가 맞다.
- research: 질문 하나에 답한다. 여러 research가 동시에 돈다.
- notes 칸은 operator.add 리듀서라 모든 답이 모인다.
- write: 모인 답으로 짧은 보고서를 쓴다.
  한 번에 "보고서를 써라"라고 하는 것보다, 나눠서 조사하면 빠뜨리는 내용이 줄어든다.

흐름: START → plan → (Send × 질문 수) → research, research, research → write → END
"""
import operator
from typing import Annotated, TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Plan(BaseModel):
    questions: list[str] = Field(description="주제를 알아보기 위한 짧은 질문 세 개. 질문 하나에 한 가지만 묻는다")


plan_model = model.with_structured_output(Plan)


class State(TypedDict):
    topic: str
    questions: list
    notes: Annotated[list, operator.add]     # research들의 답이 모인다
    report: str


class QuestionState(TypedDict):              # research 하나가 받는 작은 상태
    question: str


def plan(state: State) -> dict:
    result = plan_model.invoke(f"'{state['topic']}'을(를) 알아보기 위한 질문 세 개를 만든다.")
    return {"questions": result.questions}


def send_questions(state: State) -> list:
    return [Send("research", {"question": q}) for q in state["questions"]]


def research(state: QuestionState) -> dict:
    answer = model.invoke(f"{state['question']} 두 문장으로 답하라.").content
    return {"notes": [f"Q: {state['question']}\nA: {answer}"]}


def write(state: State) -> dict:
    notes = "\n\n".join(state["notes"])
    report = model.invoke(f"다음 메모로 '{state['topic']}'에 대한 다섯 문장 이내의 보고서를 써라.\n\n{notes}").content
    return {"report": report}


builder = StateGraph(State)
builder.add_node("plan", plan)
builder.add_node("research", research)
builder.add_node("write", write)
builder.add_edge(START, "plan")
builder.add_conditional_edges("plan", send_questions, ["research"])
builder.add_edge("research", "write")
builder.add_edge("write", END)
graph = builder.compile()

result = graph.invoke({"topic": "광합성"})
print("계획:", result["questions"])
print("\n보고서:\n" + result["report"])
