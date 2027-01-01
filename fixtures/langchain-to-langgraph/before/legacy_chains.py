"""Legacy LangChain chains fixture (before migration)."""

from langchain.chains import ConversationChain, LLMChain, SequentialChain
from langchain.memory import ConversationBufferMemory


def build_legacy_chains(llm, outline_prompt, draft_prompt):
    outline_chain = LLMChain(llm=llm, prompt=outline_prompt, output_key="outline")
    draft_chain = LLMChain(llm=llm, prompt=draft_prompt, output_key="draft")
    pipeline = SequentialChain(
        chains=[outline_chain, draft_chain],
        input_variables=["topic"],
        output_variables=["outline", "draft"],
    )
    memory = ConversationBufferMemory()
    chat = ConversationChain(llm=llm, memory=memory)
    return pipeline, chat
