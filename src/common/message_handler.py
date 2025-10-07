"""
Message handling and processing - Cross-platform
Simplified for debugging
"""
import json
import logging
from typing import Dict, Any, List, Callable, Optional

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
                      server_instance=None) -> Optional[str]:
        """
        Process an incoming message and return response
        """
        try:
            message = json.loads(message_str)
            if not message:
                return json.dumps({
                    'type': 'ERROR', 
                    'content': 'Invalid message format'
                })
            
            message_type = message.get('type')
            handler = self.message_handlers.get(message_type)
            
            if handler:
                return handler(message, client_socket, server_instance)
            else:
                return json.dumps({
                    'type': 'ERROR',
                    'content': f'Unknown message type: {message_type}'
                })
                
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error: {e}")
            return json.dumps({
                'type': 'ERROR',
                'content': 'Invalid JSON format'
            })
        except Exception as e:
            self.logger.error(f"Error handling message: {e}")
            return json.dumps({
                'type': 'ERROR', 
                'content': 'Internal server error'
            })
    
    def validate_message(self, message: Dict[str, Any]) -> bool:
        """Validate message structure"""
        required_fields = ['type', 'content', 'timestamp']
        return all(field in message for field in required_fields)
    
    def broadcast_to_clients(self, message: str, clients: List, exclude_client=None):
        """Broadcast message to all clients except the excluded one"""
        for client in clients:
            if client != exclude_client:
                try:
                    client.send(message.encode('utf-8'))
                except Exception as e:
                    self.logger.error(f"Error broadcasting to client: {e}")