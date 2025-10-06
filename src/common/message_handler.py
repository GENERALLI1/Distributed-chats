"""
Message handling and processing - Cross-platform
"""
import json
import logging
from typing import Dict, Any, List, Callable, Optional
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from .protocol import PeerMessageProtocol

class MessageHandler:
    """
    Handles message processing, validation, and routing
    Cross-platform compatible
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.message_handlers = {}
    
    def register_handler(self, message_type: str, handler: Callable):
        """Register a handler for a specific message type"""
        self.message_handlers[message_type] = handler
    
    def handle_message(self, message_str: str, client_socket=None, 
                      server_instance=None, source_peer: str = None) -> Optional[str]:
        """
        Process an incoming message and return response
        """
        try:
            message = PeerMessageProtocol.parse_message(message_str)
            if not message:
                return PeerMessageProtocol.create_error_message(400, "Invalid message format")
            
            message_type = message.get('type')
            handler = self.message_handlers.get(message_type)
            
            if handler:
                return handler(message, client_socket, server_instance, source_peer)
            else:
                # Default handling for unknown message types
                return self._handle_unknown_message(message, source_peer)
                
        except Exception as e:
            self.logger.error(f"Error handling message: {e}")
            return PeerMessageProtocol.create_error_message(500, "Internal server error")
    
    def _handle_unknown_message(self, message: Dict[str, Any], source_peer: Optional[str]) -> str:
        """Handle unknown message types"""
        self.logger.warning(f"Unknown message type: {message.get('type')} from {source_peer or 'client'}")
        return PeerMessageProtocol.create_error_message(400, f"Unknown message type: {message.get('type')}")
    
    def validate_message(self, message: Dict[str, Any]) -> bool:
        """Validate message structure"""
        required_fields = ['type', 'content', 'timestamp', 'message_id']
        return all(field in message for field in required_fields)
    
    def broadcast_to_clients(self, message: str, clients: List, exclude_client=None):
        """Broadcast message to all clients except the excluded one"""
        for client in clients:
            if client != exclude_client:
                try:
                    client.send(message.encode('utf-8'))
                except Exception as e:
                    self.logger.error(f"Error broadcasting to client: {e}")
    
    def create_chat_message_handler(self, server_instance):
        """Create a handler for chat messages"""
        def handler(message: Dict, client_socket, server, source_peer: str = None):
            username = message.get('username')
            content = message.get('content', '')
            
            if not username or not content:
                return PeerMessageProtocol.create_error_message(400, "Missing username or content")
            
            # Update vector clock if consistency manager exists
            if hasattr(server, 'consistency_manager'):
                server.consistency_manager.update_vector_clock(message)
            
            # Broadcast to other clients
            if hasattr(server, 'clients'):
                broadcast_msg = PeerMessageProtocol.create_chat_message(content, username)
                self.broadcast_to_clients(broadcast_msg, server.clients.values(), exclude_client=client_socket)
            
            # Route to other peers if from client
            if source_peer is None and hasattr(server, 'message_router'):
                server.message_router.route_message(
                    PeerMessageProtocol.create_chat_message(content, username),
                    source_peer=None
                )
            
            return PeerMessageProtocol.create_message("ACK", "Message delivered", username)
        
        return handler
    
    def create_user_join_handler(self, server_instance):
        """Create a handler for user join messages"""
        def handler(message: Dict, client_socket, server, source_peer: str = None):
            username = message.get('username')
            
            if not username:
                return PeerMessageProtocol.create_error_message(400, "Username required")
            
            # Check if username is taken (only if from client)
            if source_peer is None:
                if hasattr(server, 'clients') and username in server.clients:
                    return PeerMessageProtocol.create_error_message(403, "Username already taken")
                
                # Register client
                server.clients[username] = client_socket
                if hasattr(server, 'client_sockets'):
                    server.client_sockets[client_socket] = username
            
            # Broadcast join notification
            join_msg = PeerMessageProtocol.create_user_join_message(username)
            
            if hasattr(server, 'clients'):
                self.broadcast_to_clients(join_msg, server.clients.values(), exclude_client=client_socket)
            
            # Route to peers if from client
            if source_peer is None and hasattr(server, 'message_router'):
                server.message_router.route_message(join_msg, source_peer=None)
            
            return PeerMessageProtocol.create_message("WELCOME", f"Welcome {username}!", username)
        
        return handler