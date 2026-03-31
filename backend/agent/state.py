from langgraph.graph import MessagesState


class AgentState(MessagesState):
    """
    Shared state for the ReAct agent graph.

    Inherits from MessagesState which provides:
        messages: Annotated[list[BaseMessage], add_messages]

    The add_messages reducer deduplicates messages by ID and handles
    updates correctly — safer than operator.add for message lists.

    Extend this class to add extra fields, e.g.:
        user_id: str
        iteration_count: int
    """
    pass
