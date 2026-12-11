"""Chat screen for the travel insurance chatbot. Run: streamlit run app.py"""
import traceback
import yaml
from pathlib import Path

import streamlit as st

from rag import ask

CONFIG = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))

st.set_page_config(CONFIG["page_title"])
st.title(CONFIG["app_title"])
st.warning("This is a demo. Answers come from credit card booklets and may not be accurate. "
           "Always confirm your coverage with your insurer before you rely on it.")


def show(message):
    """Draw one message, with its passages if it has any."""
    with st.chat_message(message["role"]):
        st.markdown(message["text"].replace("$", "\\$"))
        if message.get("passages"):
            with st.expander("Passages the answer came from"):
                for p in message["passages"]:
                    st.markdown(f"**{p.card}, page {p.page}** (distance {p.distance:.2f})")
                    st.text(p.text)


if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    show(message)

question = st.chat_input("Ask about CIBC Aventura, TD First Class or BMO Ascend travel insurance")
if question:
    asked = {"role": "user", "text": question}
    show(asked)
    st.session_state.messages.append(asked)
    try:
        with st.spinner("Searching the booklets..."):
            answer = ask(question)
        reply = {"role": "assistant", "text": answer.text, "passages": answer.passages}
    except Exception:
        traceback.print_exc()
        reply = {"role": "assistant",
                 "text": "Sorry, the chatbot can't answer right now. Please try again in a minute."}
    show(reply)
    st.session_state.messages.append(reply)