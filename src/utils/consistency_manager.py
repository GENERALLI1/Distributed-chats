"""
Consistency management for eventual consistency - Cross-platform
"""
import time
import threading
from typing import Dict
import logging

class ConsistencyManager:
    """
    Manages eventual consistency between peers using vector clocks
    Cross-platform compatible
    """
    
    def __init__(self, server):
        self.server = server
        self.vector_clock: Dict[str, int] = {}
        self.lock = threading.Lock()
        self.logger = logging.getLogger(__name__)
        
        # Initialize our own entry in vector clock
        if hasattr(server, 'peer_id'):
            self.vector_clock[server.peer_id] = 0
    
    def update_vector_clock(self, message: Dict):
        """
        Update vector clock based on incoming message
        """
        with self.lock:
            incoming_clock = message.get('vector_clock', {})
            
            # Merge vector clocks (take maximum for each peer)
            for peer_id, seq in incoming_clock.items():
                current_seq = self.vector_clock.get(peer_id, 0)
                self.vector_clock[peer_id] = max(current_seq, seq)
            
            # Increment our own sequence number if we're processing the message
            if hasattr(self.server, 'peer_id'):
                our_seq = self.vector_clock.get(self.server.peer_id, 0)
                self.vector_clock[self.server.peer_id] = our_seq + 1
    
    def get_current_vector_clock(self) -> Dict[str, int]:
        """Get current vector clock state"""
        with self.lock:
            return self.vector_clock.copy()