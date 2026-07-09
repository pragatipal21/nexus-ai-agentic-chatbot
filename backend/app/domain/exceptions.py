class NexusError(Exception):
    """Base exception for all domain errors."""
    pass

class WebSearchError(NexusError):
    """Base exception for web search failures."""
    pass

class WebSearchConfigurationError(WebSearchError):
    """Raised when the web search API key or configuration is missing/invalid."""
    pass

class WebSearchAuthenticationError(WebSearchError):
    """Raised when the web search provider rejects authentication."""
    pass

class WebSearchTimeoutError(WebSearchError):
    """Raised when the web search provider times out."""
    pass

class WebSearchUnavailableError(WebSearchError):
    """Raised when the web search provider is unreachable or returns a 5xx error."""
    pass

class WebSearchNoResultsError(WebSearchError):
    """Raised when the web search returns successfully but yields zero results."""
    pass

class SessionError(NexusError):
    """Base exception for session-related errors."""
    pass

class SessionNotFoundError(SessionError):
    """Raised when a requested session does not exist."""
    pass

class SessionAuthorizationError(SessionError):
    """Raised when a user attempts to access a session they do not own."""
    pass

class WorkspaceResolutionError(SessionError):
    """Raised when a session does not have a valid workspace associated with it."""
    pass