import streamlit as st
import time
from langgraph_database_backend import chatbot, retrieve_all_threads
from langchain_core.messages import HumanMessage
import uuid

# **********************Utility Functions*****************************
def generate_thread_id():
    thread_id = uuid.uuid4()
    return thread_id

def reset_chat():
    thread_id = uuid.uuid4()
    st.session_state["thread_id"] = thread_id
    add_thread(thread_id)
    st.session_state["message_history"] = []

def add_thread(thread_id):
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)

def load_conversation(thread_id):
    return chatbot.get_state(config={"configurable": {"thread_id": thread_id}}).values["messages"]


# *********************************************Session Setup******************************************
# by using session_state -> dict
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrieve_all_threads()


add_thread(st.session_state["thread_id"])  #adding initial thread_id 


# *********************************************Sidebar UI********************************************
st.sidebar.title("Langgraph ChatBot")

if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My Conversation")

for thread_id in st.session_state["chat_threads"][::-1]:
    if st.sidebar.button(str(thread_id)):
        try:
            st.session_state["thread_id"] = thread_id
            messages = load_conversation(thread_id)

            temp_messages = []
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    role = "user"
                else:
                    role = "assistant"
                temp_messages.append({"role": role, "content": msg.content})

            st.session_state["message_history"] = temp_messages
        except:
            placeholder = st.empty()
            placeholder.warning("⚠️ Warning: Please start a conversation first....")
            time.sleep(2)
            placeholder.empty()



# *********************************************Main UI************************************************

# loading the conversation history
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])


user_input = st.chat_input("type here")

if user_input:

    # first add the user message to the message_history
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)


    # CONFIG = {"configurable": {"thread_id": st.session_state["thread_id"]}}

    # use this config to store the thread by thread chat
    CONFIG = {   
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata":{
            "thread_id": st.session_state["thread_id"]
        },
        "run_name": "chat_turn"
    }

    # now add the model message to the message_history
    with st.chat_message("assistant"):
        generator = chatbot.stream(
            {"messages": [HumanMessage(user_input)]},
            config=CONFIG,
            stream_mode="messages"
        )
        ai_message = st.write_stream(message_chunk.content for message_chunk, metadata in generator)

    st.session_state["message_history"].append({"role": "assistant", "content": ai_message})