# Breaking Changes — Legacy LangChain -> LangGraph

Affected versions: `langchain 0.x` (legacy chains/agents/memory) -> `langgraph 0.x / 1.x` (and `langchain 1.x` `create_agent`, Python `>= 3.10`).

Official migration guides:
- LangChain v1 migration guide: https://docs.langchain.com/oss/python/migrate/langchain-v1
- LangGraph v1 migration guide: https://docs.langchain.com/oss/python/migrate/langgraph-v1
- LangGraph Graph API: https://docs.langchain.com/oss/python/langgraph/graph-api
- LangGraph Persistence & Checkpointers: https://docs.langchain.com/oss/python/langgraph/persistence
- LangGraph Memory: https://docs.langchain.com/oss/python/langgraph/add-memory

| Rule ID | Old API (`langchain 0.x`) | New API (`langgraph` / `langchain 1.x`) | Auto / Manual | Severity |
| :--- | :--- | :--- | :--- | :--- |
| `LCG-001` | `from langchain.chains import ...` | `StateGraph` nodes or LCEL (`prompt \| llm`) inside nodes | Manual | `error` |
| `LCG-002` | `LLMChain(llm=..., prompt=...)` | `prompt \| llm` directly or inside a `StateGraph` node | Manual | `error` |
| `LCG-003` | `SequentialChain` / `SimpleSequentialChain` | `StateGraph` nodes connected via `add_edge(...)` | Manual | `error` |
| `LCG-004` | `ConversationChain(...)` | `StateGraph` + `add_messages` reducer + checkpointer | Manual | `error` |
| `LCG-005` | `from langchain.agents import initialize_agent, AgentExecutor, AgentType` | `from langchain.agents import create_agent` or custom `StateGraph` | Manual | `error` |
| `LCG-006` | `initialize_agent(tools, llm, agent=...)` | `create_agent(model=..., tools=...)` or custom `StateGraph` loop | Manual | `error` |
| `LCG-007` | `AgentExecutor(agent=..., tools=...)` | Compiled `StateGraph` (`builder.compile(...)`) or `create_agent` | Manual | `error` |
| `LCG-008` | `AgentType.*` | Explicit conditional edges in `StateGraph` or `create_agent` | Manual | `warning` |
| `LCG-009` | `ConversationBufferMemory(...)` / `from langchain.memory import ...` | Graph `State` (`add_messages`) + checkpointer (`InMemorySaver`, Postgres) | Manual | `warning` |

---

## Before / After Patterns

### 1. `LLMChain` & `SequentialChain` -> `StateGraph` (`LCG-001`, `LCG-002`, `LCG-003`)

**Provenance:** `langchain 0.x -> langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/graph-api and https://docs.langchain.com/oss/python/migrate/langchain-v1

Before:
```python
from langchain.chains import LLMChain, SequentialChain

outline_chain = LLMChain(llm=llm, prompt=outline_prompt, output_key="outline")
draft_chain = LLMChain(llm=llm, prompt=draft_prompt, output_key="draft")
pipeline = SequentialChain(
    chains=[outline_chain, draft_chain],
    input_variables=["topic"],
    output_variables=["outline", "draft"],
)
```

After:
```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph


class PipelineState(TypedDict):
    topic: str
    outline: str
    draft: str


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
pipeline = builder.compile()
```

### 2. `initialize_agent` & `AgentExecutor` -> `StateGraph` (`LCG-005`, `LCG-006`, `LCG-007`, `LCG-008`)

**Provenance:** `langchain 0.x -> langgraph 0.x / 1.x` (`langgraph.prebuilt.create_react_agent` is deprecated in LangGraph v1 in favor of `langchain.agents.create_agent` or a custom `StateGraph`) — https://docs.langchain.com/oss/python/migrate/langgraph-v1

Before:
```python
from langchain.agents import AgentExecutor, AgentType, initialize_agent

agent = initialize_agent(tools, llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION)
executor = AgentExecutor(agent=agent.agent, tools=tools, verbose=True)
result = executor.invoke({"input": "Check order status"})
```

After (custom `StateGraph` loop):
```python
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def route(state: AgentState) -> str:
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


builder = StateGraph(AgentState)
builder.add_node("model", call_model)
builder.add_node("tools", run_tools)
builder.add_edge(START, "model")
builder.add_conditional_edges("model", route, {"tools": "tools", END: END})
builder.add_edge("tools", "model")
agent = builder.compile()
```

For standard tool-calling loops without custom topology, use `from langchain.agents import create_agent` (`create_agent(model=llm, tools=tools, system_prompt=...)`), which runs on LangGraph underneath.

### 3. `ConversationChain` & `ConversationBufferMemory` -> State + Checkpointer (`LCG-004`, `LCG-009`)

**Provenance:** `langchain 0.x -> langgraph 0.x / 1.x` — https://docs.langchain.com/oss/python/langgraph/persistence and https://docs.langchain.com/oss/python/langgraph/add-memory

Before:
```python
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory

memory = ConversationBufferMemory()
chain = ConversationChain(llm=llm, memory=memory)
```

After:
```python
from typing import Annotated, TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class ChatState(TypedDict):
    messages: Annotated[list, add_messages]


def chat_node(state: ChatState) -> dict[str, list]:
    return {"messages": [llm.invoke(state["messages"])]}


builder = StateGraph(ChatState)
builder.add_node("chat", chat_node)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
app = builder.compile(checkpointer=InMemorySaver())
# Invoke with: app.invoke({"messages": [("user", "Hi")]}, {"configurable": {"thread_id": "t-1"}})
```
