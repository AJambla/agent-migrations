"""Legacy LangChain agent fixture (before migration)."""

from langchain.agents import AgentExecutor, AgentType, initialize_agent


def build_legacy_agent(llm, tools):
    agent = initialize_agent(
        tools,
        llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    )
    executor = AgentExecutor(agent=agent.agent, tools=tools, verbose=True)
    return executor
