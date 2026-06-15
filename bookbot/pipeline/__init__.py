"""Sales pipeline - LLM + Python 分工的售书对话流水线."""

__all__ = ["SalesAgent", "SessionStore"]

def __getattr__(name):
    if name == "SalesAgent":
        from bookbot.pipeline.sales_agent import SalesAgent
        return SalesAgent
    if name == "SessionStore":
        from bookbot.pipeline.session import SessionStore
        return SessionStore
    raise AttributeError(name)
