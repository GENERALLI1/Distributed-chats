"""
Message protocol definitions - Cross-platform
Simplified version for debugging
"""
import json
import time
import uuid
from typing import Dict, Any, Optional

class MessageProtocol:
    """
    Simplified message protocol for debugging
    """
    
    @staticmethod
    def create_message(msg_type: str, content: str, username: Optional[str] = None, 
                      target: Optional[str] = None, message_id: Optional[str] = None) -> str:
        """
        Create a standardized message
        """
        message = {
            'type': msg_type,
            'content': content,
            'username': username,
            'timestamp': time.time(),
            'target': target,
            'message_id': message_id or str(uuid.uuid4())
        }
        return json.dumps(message)
    
    @staticmethod
    def parse_message(message_str: str) -> Optional[Dict[str, Any]]:
        """
        Parse a message string into a dictionary
        """
        try:
            message = json.loads(message_str)
            return message
        except json.JSONDecodeError:
            return None
    
    @staticmethod
    def create_chat_message(content: str, username: str) -> str:
        """Create a chat message"""
        return MessageProtocol.create_message('CHAT', content, username)
    
    @staticmethod
    def create_user_join_message(username: str) -> str:
        """Create a user join notification"""
        return MessageProtocol.create_message('JOIN', f"{username} joined the chat", username)
    
    @staticmethod
    def create_user_leave_message(username: str) -> str:
        """Create a user leave notification"""
        return MessageProtocol.create_message('LEAVE', f"{username} left the chat", username)
    
    @staticmethod
    def create_error_message(error_code: int, error_msg: str) -> str:
        """Create an error message"""
        return MessageProtocol.create_message('ERROR', error_msg)

# Alias for compatibility
PeerMessageProtocol = MessageProtocol