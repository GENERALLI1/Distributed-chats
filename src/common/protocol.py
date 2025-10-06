"""
Message protocol definitions - Cross-platform
"""
import json
import time
import uuid
from typing import Dict, Any, Optional
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from .constants import MESSAGE_TYPES, ERROR_CODES

class PeerMessageProtocol:
    """
    Extended protocol for peer-to-peer communication
    Cross-platform compatible
    """
    
    @staticmethod
    def create_message(msg_type: str, content: str, username: str = None, 
                      target: str = None, message_id: str = None) -> str:
        """
        Create a standardized message
        """
        message = {
            'type': msg_type,
            'content': content,
            'username': username,
            'timestamp': time.time(),
            'target': target,  # For private messages
            'message_id': message_id or str(uuid.uuid4()),
            'vector_clock': {}  # For causal ordering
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
        return PeerMessageProtocol.create_message(
            MESSAGE_TYPES['CHAT_MESSAGE'], content, username
        )
    
    @staticmethod
    def create_user_join_message(username: str) -> str:
        """Create a user join notification"""
        return PeerMessageProtocol.create_message(
            MESSAGE_TYPES['USER_JOIN'], f"{username} joined the chat", username
        )
    
    @staticmethod
    def create_user_leave_message(username: str) -> str:
        """Create a user leave notification"""
        return PeerMessageProtocol.create_message(
            MESSAGE_TYPES['USER_LEAVE'], f"{username} left the chat", username
        )
    
    @staticmethod
    def create_peer_message(msg_type: str, content: str, username: str = None, 
                           origin_peer: str = None) -> str:
        """Create message with peer routing information"""
        message = PeerMessageProtocol.create_message(msg_type, content, username)
        message.update({
            'origin_peer': origin_peer,
            'hop_count': 0,  # For loop prevention
            'ttl': 10,  # Time-to-live for gossip
        })
        return json.dumps(message)
    
    @staticmethod
    def create_peer_heartbeat(peer_id: str, status: str = 'alive') -> str:
        """Create heartbeat message for peer health monitoring"""
        return PeerMessageProtocol.create_peer_message(
            'PEER_HEARTBEAT', status, origin_peer=peer_id
        )
    
    @staticmethod
    def create_sync_request(peer_id: str, digests: list = None) -> str:
        """Create sync request for anti-entropy"""
        return PeerMessageProtocol.create_peer_message(
            'SYNC_REQUEST', 
            {'digests': digests or []},
            origin_peer=peer_id
        )
    
    @staticmethod
    def create_sync_response(peer_id: str, missing_messages: list = None) -> str:
        """Create sync response for anti-entropy"""
        return PeerMessageProtocol.create_peer_message(
            'SYNC_RESPONSE',
            {'missing_messages': missing_messages or []},
            origin_peer=peer_id
        )
    
    @staticmethod
    def create_error_message(error_code: int, error_msg: str) -> str:
        """Create an error message"""
        return PeerMessageProtocol.create_message(
            "ERROR", error_msg, message_id=f"error_{error_code}"
        )

# Alias for backward compatibility
MessageProtocol = PeerMessageProtocol