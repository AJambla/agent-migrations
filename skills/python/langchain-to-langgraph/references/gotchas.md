# Gotchas — Legacy LangChain -> LangGraph

Common runtime bugs and silent failures encountered when migrating from `langchain 0.x` chains / `AgentExecutor` to `langgraph 0.x / 1.x` (and `langchain 1.x`).

## 1. Message history silently overwritten on every node update

- **Symptom:** The model only sees the most recent message and forgets earlier turns.
- **Cause:** Defining `messages: list` in a `TypedDict` state without a reducer replaces the list on every node return instead of appending.
- **Verified Fix:**
  ```python
  from typing import Annotated, TypedDict
  from langgraph.graph.message import add_messages

  class ChatState(TypedDict):
      messages: Annotated[list, add_messages]
  ```
- **Provenance:** `langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/graph-api

## 2. Persistence enabled in code, but state resets between calls

- **Symptom:** Multi-turn calls start with an empty conversation even when using `add_messages`.
- **Cause:** Either `builder.compile()` was called without a `checkpointer`, or `app.invoke(...)` omitted `config={"configurable": {"thread_id": "..."}}`.
- **Verified Fix:**
  ```python
  from langgraph.checkpoint.memory import InMemorySaver

  app = builder.compile(checkpointer=InMemorySaver())
  app.invoke({"messages": [("user", "Hi")]}, {"configurable": {"thread_id": "conv-1"}})
  ```
- **Provenance:** `langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/persistence

## 3. Agent loops until `GraphRecursionError`

- **Symptom:** A migrated tool-calling graph runs forever or throws `GraphRecursionError`.
- **Cause:** Conditional edge routing back to the model node never terminates at `END` when tool calls are absent or malformed.
- **Verified Fix:** Always include an explicit termination branch to `END` in `add_conditional_edges(...)` and set an appropriate `recursion_limit` in runtime config when bounded retries are required.
- **Provenance:** `langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/graph-api

## 4. Using deprecated `langgraph.prebuilt.create_react_agent` in LangGraph v1

- **Symptom:** Deprecation warnings or parameter mismatch (`prompt` vs `system_prompt`) when adopting LangGraph v1 + LangChain v1.
- **Cause:** `create_react_agent` in `langgraph.prebuilt` is deprecated in LangGraph v1 in favor of `langchain.agents.create_agent` (which runs on LangGraph underneath and renames `prompt` to `system_prompt`).
- **Verified Fix:**
  ```python
  from langchain.agents import create_agent

  agent = create_agent(model=model, tools=tools, system_prompt="You are a helpful assistant.")
  ```
- **Provenance:** `langgraph 0.x -> 1.x`, `langchain 0.x -> 1.x` — https://docs.langchain.com/oss/python/migrate/langgraph-v1

## 5. Mixing `ConversationBufferMemory` inside `StateGraph` nodes

- **Symptom:** State diverges across concurrent requests or cannot be serialized by checkpointers.
- **Cause:** Legacy memory objects hold mutable internal state outside LangGraph's checkpointed state channels.
- **Verified Fix:** Store conversation history in `State` with `add_messages` and let the checkpointer persist it per `thread_id` (use `trim_messages` or a summarization node for window/summary behavior).
- **Provenance:** `langchain 0.x -> langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/add-memory
