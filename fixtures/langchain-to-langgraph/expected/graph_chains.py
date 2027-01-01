"""Migrated sequential LangGraph StateGraph fixture (expected)."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class PipelineState(TypedDict):
    topic: str
    outline: str
    draft: str


def build_pipeline(llm, outline_prompt, draft_prompt):
    def outline_node(state: PipelineState) -> dict[str, str]:
        response = (outline_prompt | llm).invoke({"topic": state["topic"]})
        return {"outline": response.content}

    def draft_node(state: PipelineState) -> dict[str, str]:
        response = (draft_prompt | llm).invoke({"outline": state["outline"]})
        return {"draft": response.content}

    builder = StateGraph(PipelineState)
    builder.add_node("outline", outline_node)
    builder.add_node("draft", draft_node)
    builder.add_edge(START, "outline")
    builder.add_edge("outline", "draft")
    builder.add_edge("draft", END)
    return builder.compile()
