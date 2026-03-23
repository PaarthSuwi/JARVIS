"""
JARVIS Custom Exceptions
-------------------------
Centralised exception hierarchy so callers can catch at the right level.
"""


class JARVISError(Exception):
    """Base class for all JARVIS errors."""


# ── LLM ──────────────────────────────────────────────────────
class LLMError(JARVISError):
    """Raised when the LLM provider returns an error."""


class LLMAuthError(LLMError):
    """Invalid or missing API key."""


class LLMRateLimitError(LLMError):
    """Rate limit exceeded."""


class LLMTimeoutError(LLMError):
    """Request to LLM timed out."""


# ── Agent ─────────────────────────────────────────────────────
class AgentError(JARVISError):
    """Raised by the agent engine."""


class MaxIterationsError(AgentError):
    """Agent exceeded maximum tool-call iterations."""


# ── Tools ─────────────────────────────────────────────────────
class ToolError(JARVISError):
    """Raised when a tool fails."""


class ToolNotFoundError(ToolError):
    """Requested tool is not registered."""


class ToolSecurityError(ToolError):
    """Tool execution was blocked for security reasons."""


class ToolTimeoutError(ToolError):
    """Tool execution timed out."""


# ── Memory ────────────────────────────────────────────────────
class MemoryError(JARVISError):
    """Raised by the memory subsystem."""


class ConversationNotFoundError(MemoryError):
    """Conversation ID does not exist."""


# ── Voice ─────────────────────────────────────────────────────
class VoiceError(JARVISError):
    """Raised by the voice subsystem."""


class VoiceNotAvailableError(VoiceError):
    """Voice features are disabled or unavailable."""
