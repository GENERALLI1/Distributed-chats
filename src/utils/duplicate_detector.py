"""
Duplicate message detection - Cross-platform
"""
import time
from collections import deque
from typing import Set
import threading

class DuplicateDetector:
    """
    Detects and prevents duplicate messages using time-window set
    Cross-platform compatible
    """
    
    def __init__(self, window_size: int = 1000, ttl: int = 3600):
        """
        Initialize duplicate detector
        
        Args:
            window_size: Maximum number of message IDs to keep in memory
            ttl: Time-to-live for message IDs in seconds
        """
        self.seen_messages: Set[str] = set()
        self.message_queue = deque(maxlen=window_size)
        self.message_timestamps = {}
        self.ttl = ttl
        self.lock = threading.Lock()
        self.cleanup_interval = 300  # Clean up every 5 minutes
        self.last_cleanup = time.time()
    
    def is_duplicate(self, message_id: str) -> bool:
        """
        Check if a message ID is a duplicate
        """
        with self.lock:
            self._cleanup_expired()
            return message_id in self.seen_messages
    
    def mark_seen(self, message_id: str):
        """
        Mark a message ID as seen
        """
        with self.lock:
            current_time = time.time()
            
            # Remove oldest if at capacity
            if len(self.message_queue) >= self.message_queue.maxlen:
                old_id = self.message_queue.popleft()
                self.seen_messages.discard(old_id)
                if old_id in self.message_timestamps:
                    del self.message_timestamps[old_id]
            
            # Add new message ID
            self.seen_messages.add(message_id)
            self.message_queue.append(message_id)
            self.message_timestamps[message_id] = current_time
            
            # Periodic cleanup
            if current_time - self.last_cleanup > self.cleanup_interval:
                self._cleanup_expired()
                self.last_cleanup = current_time
    
    def _cleanup_expired(self):
        """Remove expired message IDs based on TTL"""
        current_time = time.time()
        expired_ids = [
            msg_id for msg_id, timestamp in self.message_timestamps.items()
            if current_time - timestamp > self.ttl
        ]
        
        for msg_id in expired_ids:
            self.seen_messages.discard(msg_id)
            if msg_id in self.message_timestamps:
                del self.message_timestamps[msg_id]
        
        # Also remove from queue (will be handled naturally as we add new items)
    
    def clear(self):
        """Clear all tracked message IDs"""
        with self.lock:
            self.seen_messages.clear()
            self.message_queue.clear()
            self.message_timestamps.clear()
    
    def get_stats(self) -> dict:
        """Get statistics about tracked messages"""
        with self.lock:
            return {
                'total_tracked': len(self.seen_messages),
                'queue_size': len(self.message_queue),
                'timestamps_count': len(self.message_timestamps)
            }