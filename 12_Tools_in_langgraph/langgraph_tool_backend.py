from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, BaseMessage
from dotenv import load_dotenv

import os
import requests
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages

import sqlite3

load_dotenv()


llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", api_key=os.getenv("GOOGLE_API_KEY"))


# Tools
search_tool = DuckDuckGoSearchRun(region="us-en")

@tool
def calculator(first_num: float, second_num: float, operation: str) -> dict:
    '''
    Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div
    '''

    try: 
        if operation == "add":
            result =  first_num + second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Divison by zero is not allowed"}
            result = first_num / second_num
        else: 
            return {"error": f"Unsupported operation '{operation}'"}
        
        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    
    except Exception as e:
        return {"error": str(e)}
    

@tool 
def get_stock_price(symbol: str) -> dict:
    '''
    fetch the latest satock price for a given symbol (eg: "AAPL", "TSLA")
    using Alpha Vantage with API key in the URL
    '''
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=ZR31HJNYRA6VTQT4"
    response = requests.get(url)
    return response.json()


# make tool list
tools = [get_stock_price, search_tool, calculator]

# make the LLM tool-aware (tool binding)
llm_with_tools = llm.bind_tools(tools)


# state
class ChatState(TypedDict):
    messages : Annotated[list[BaseMessage], add_messages]


# graph nodes
def chat_node(state: ChatState):
    """LLM node that may answer or request a tool call."""
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}

tool_node = ToolNode(tools) #executes tool calls


conn = sqlite3.connect(database="chatbot.db", check_same_thread=False)
# checkpointer
checkpointer = SqliteSaver(conn=conn)


# ---------Define Graph-----------
# -----Nodes----
graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)
# ----Edges----
graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

# Compile the graph
chatbot = graph.compile(checkpointer=checkpointer)

# checkpointer.list() ye method ek generator object return karta hai of all the checkpoints.
# or of those checkpoints associated those are associated with a paritcular thread.
# None pass karna matlab sabhi threades se associated sabhi checkpoints dega

def retrieve_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config["configurable"]["thread_id"])
        
    return list(all_threads)

