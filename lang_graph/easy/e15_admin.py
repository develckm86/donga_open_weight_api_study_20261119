# easy/e15_admin.py
"""
[목적] e15_approval.py에서 멈춰 둔 요청을, 담당자가 다른 프로그램에서 이어 간다.

- e15_approval.py의 graph와 memory를 import한다. 같은 e15.sqlite 파일을 보게 된다.
- memory.list(None): 저장된 모든 체크포인트를 돈다. 여기서 이름(thread_id)을 모은다.
- get_state(config).next가 비어 있지 않으면 멈춘 요청이다. 멈출 때 넘긴 값은
  tasks[0].interrupts[0].value에 있다.
- Command(resume="승인")을 넣으면 그 요청의 approve부터 이어 가 accept 또는 reject까지 실행된다.
"""
from langgraph.types import Command

from e15_approval import graph, memory      # 요청 프로그램의 그래프와 체크포인터를 가져온다

names = []
for item in memory.list(None):              # 모든 이름의 체크포인트를 돈다
    name = item.config["configurable"]["thread_id"]
    if name not in names:
        names.append(name)

for name in names:
    config = {"configurable": {"thread_id": name}}
    saved = graph.get_state(config)
    if not saved.next:
        continue                            # 멈춰 있지 않으면 건너뛴다
    request = saved.tasks[0].interrupts[0].value
    decision = input(f"[{name}] {request} → 승인 또는 거절: ").strip()
    graph.invoke(Command(resume=decision), config)
    print("   처리했습니다.")
print("기다리는 요청이 더 없습니다.")
