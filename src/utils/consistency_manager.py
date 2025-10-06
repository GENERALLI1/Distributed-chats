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
            
            self.logger.debug(f"Vector clock updated: {self.vector_clock}")
    
    def get_current_vector_clock(self) -> Dict[str, int]:
        """Get current vector clock state"""
        with self.lock:
            return self.vector_clock.copy()
    
    def compare_clocks(self, other_clock: Dict[str, int]) -> str:
        """
        Compare two vector clocks
        Returns: 'before', 'after', 'concurrent', or 'equal'
        """
        with self.lock:
            our_clock = self.vector_clock.copy()
            
            # Ensure all keys are present in both clocks
            all_keys = set(our_clock.keys()) | set(other_clock.keys())
            
            for key in all_keys:
                our_val = our_clock.get(key, 0)
                other_val = other_clock.get(key, 0)
                our_clock[key] = our_val
                if key not in other_clock:
                    other_clock[key] = 0
            
            # Compare
            all_before = all(our_clock[k] <= other_clock[k] for k in all_keys)
            all_after = all(our_clock[k] >= other_clock[k] for k in all_keys)
            
            if all_before and all_after:
                return 'equal'
            elif all_before:
                return 'before'
            elif all_after:
                return 'after'
            else:
                return 'concurrent'
    
    def is_causally_ready(self, message: Dict) -> bool:
        """
        Check if a message is causally ready to be delivered
        Based on vector clock comparison
        """
        message_clock = message.get('vector_clock', {})
        comparison = self.compare_clocks(message_clock)
        
        # Message is ready if it's concurrent or our clock is before
        return comparison in ['concurrent', 'after']
    
    def increment_clock(self):
        """Increment our own sequence number in vector clock"""
        with self.lock:
            if hasattr(self.server, 'peer_id'):
                current = self.vector_clock.get(self.server.peer_id, 0)
                self.vector_clock[self.server.peer_id] = current + 1
    
    def get_clock_string(self) -> str:
        """Get string representation of vector clock for debugging"""
        with self.lock:
            items = [f"{k}:{v}" for k, v in sorted(self.vector_clock.items())]
            return "{" + ", ".join(items) + "}"