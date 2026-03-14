import streamlit as st
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage


# *********************************************Session Setup******************************************
# create session_state -> dict
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []


# *********************************************Main UI************************************************

# loading the conversation history
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])


user_input = st.chat_input("type here")

if user_input:

    # first add the user message to the message history
    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    
    CONFIG = {"configurable": {"thread_id": "thread-1"}}
    
    # now add the model message to the message history
    with st.chat_message("assistant"):
        generator = chatbot.stream(
            {"messages": [HumanMessage(user_input)]},
            config=CONFIG,
            stream_mode="messages"
        )
        ai_message = st.write_stream(message_chunk.content for message_chunk, metadata in generator)

    st.session_state["message_history"].append({"role": "assistant", "content": ai_message})