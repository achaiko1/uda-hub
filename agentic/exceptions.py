class InfrastructureError(Exception):
    """Base exception for infrastructure failures."""
    pass


class LLMExecutionError(InfrastructureError):
    """Raised when an LLM request fails."""
    pass


class RetrievalError(InfrastructureError):
    """Raised when the retrieval infrastructure fails."""
    pass


class PersistenceError(InfrastructureError):
    """Raised when database persistence fails."""
    pass

class DatabaseError(InfrastructureError):
    """Raised when a support database operation fails."""
    pass