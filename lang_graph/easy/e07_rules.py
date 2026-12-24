# easy/e07_rules.py
"""
[목적] 모델은 말에서 값만 뽑고, 결정은 갈래 함수 안의 규칙(코드)이 내린다.

- 모델에게 "입장할 수 있어?"를 묻지 않는다. 모델은 틀릴 수 있고 같은 말에도 답이 달라질 수 있다.
- 모델은 나이(숫자)만 뽑는다. "20살 이상이면 입장"이라는 규칙은 코드가 지킨다.
  → 규칙이 바뀌어도 코드 한 줄만 고치면 되고, 결과는 늘 같다.
- e06과 그래프 모양은 같다. 다른 점은 갈래 함수가 이름표를 그대로 넘기지 않고 규칙으로 계산한다는 것이다.

흐름: START → read → (check_age) ─┬ 입장 → welcome → END
                                  └ 거절 → refuse  → END
"""
from typing import TypedDict

from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

ADULT_AGE = 20       # 규칙에 쓰는 값은 코드에 둔다
model = ChatOllama(model="gemma4:e4b", temperature=0, reasoning=False)


class Info(BaseModel):
    age: int = Field(description="말에 나온 나이. 숫자로만 적는다")


read_model = model.with_structured_output(Info)


class State(TypedDict):
    text: str
    age: int
    reply: str


def read(state: State) -> dict:
    info = read_model.invoke(f"이 말에서 나이를 찾아 숫자로 적는다: {state['text']}")
    return {"age": info.age}


# 규칙은 여기에만 있다
def check_age(state: State) -> str:
    if state["age"] >= ADULT_AGE:
        return "입장"
    return "거절"


def welcome(state: State) -> dict:
    return {"reply": f"{state['age']}살이시군요. 들어오세요."}


def refuse(state: State) -> dict:
    return {"reply": f"{state['age']}살이라 들어올 수 없습니다."}


builder = StateGraph(State)
builder.add_node("read", read)
builder.add_node("welcome", welcome)
builder.add_node("refuse", refuse)
builder.add_edge(START, "read")
builder.add_conditional_edges("read", check_age, {"입장": "welcome", "거절": "refuse"})
builder.add_edge("welcome", END)
builder.add_edge("refuse", END)
graph = builder.compile()

for text in ["저는 스물다섯 살이에요", "올해 열일곱 살입니다"]:
    result = graph.invoke({"text": text})
    print(text, "→", result["reply"])
