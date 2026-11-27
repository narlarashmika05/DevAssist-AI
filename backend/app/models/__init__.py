"""Importing this package registers every table on Base.metadata."""
from app.models.conversation import Conversation, Folder, Message
from app.models.document import Document
from app.models.revoked_token import RevokedToken
from app.models.user import User

__all__ = ["User", "RevokedToken", "Conversation", "Message", "Folder", "Document"]
