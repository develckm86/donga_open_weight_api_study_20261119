#l38_chat_loop2.py
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.output_parsers import StrOutputParser

chat_chain = ChatPromptTemplate.from_messages([
    ("system","너는 '경민 옷 쇼핑몰' 상담사야. 한문장으로 짧게 대답해!"),
    MessagesPlaceholder("history"),
    ("human","{msg}")
]) | ChatOllama(model="gemma4:e4b") | StrOutputParser()

history=[]

while True :
    msg = input("질문 (종료 exit): ")
    if msg=="exit" : break
    # answer=chat_chain.invoke({"msg":msg, "history":history})
    # print(answer)
    answer=""
    for piece in chat_chain.stream({"msg":msg,"history":history}) :
        print(piece, end="", flush=True)
        answer+=piece
    print()
    history.append(HumanMessage(msg))
    history.append(AIMessage(answer))