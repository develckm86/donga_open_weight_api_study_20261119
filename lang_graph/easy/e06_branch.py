# easy/e06_branch.py
"""
[목적] 모델이 말을 분류하고, 갈래 함수가 그 결과를 보고 다음 노드를 고른다.

- with_structured_output(Kind): 모델의 답을 자유로운 글이 아니라 정해 둔 이름표 하나로만 받는다.
- 갈래 함수(route): 상태를 보고 이름표(글자)를 돌려준다.
- add_conditional_edges(노드, 갈래 함수, {이름표: 다음 노드}): 이름표에 맞는 노드로 간다.
- 분류 기준은 프롬프트에 직접 적는다. 작은 모델은 기준을 적어 주지 않으면 자주 틀린다.

흐름: START → classify ─┬ 긍정 → cheer   → END
                        └ 부정 → comfort → END
"""
from typing import Literal, TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Kind(BaseModel):            # 모델이 채울 양식: 이름표 둘 중 하나
    label: Literal["긍정", "부정"] = Field(description="문장의 기분")


classify_model = model.with_structured_output(Kind)


class State(TypedDict):
    text: str
    label: str
    reply: str


def classify(state: State) -> dict:
    kind = classify_model.invoke("문장을 긍정과 부정 가운데 하나로 나눈다. "
                                 "기쁘거나 좋은 일이면 긍정, 슬프거나 나쁜 일이면 부정.\n"
                                 f"문장: {state['text']}")
    return {"label": kind.label}


def cheer(state: State) -> dict:
    return {"reply": "좋은 일이 있었군요! 축하해요."}


def comfort(state: State) -> dict:
    return {"reply": "힘든 일이 있었군요. 푹 쉬세요."}


# 갈래 함수: 노드가 아니다. 상태를 바꾸지 않고 이름표만 돌려준다
def route(state: State) -> str:
    return state["label"]


builder = StateGraph(State)
builder.add_node("classify", classify)
builder.add_node("cheer", cheer)
builder.add_node("comfort", comfort)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route, {"긍정": "cheer", "부정": "comfort"})
builder.add_edge("cheer", END)
builder.add_edge("comfort", END)
graph = builder.compile()

for text in ["오늘 시험에 합격했어!", "지갑을 잃어버렸어..."]:
    result = graph.invoke({"text": text})
    print(text, "→", result["label"], "→", result["reply"])
