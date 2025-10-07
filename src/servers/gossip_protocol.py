"""
Gossip protocol implementation - Cross-platform
"""
import threading
import time
import random
import logging
from typing import Dict, List, Set
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

class GossipProtocol:
    """
    Implements gossip protocol for efficient message propagation
    Cross-platform compatible
    """
    
    def __init__(self, server, anti_entropy_interval: int = 30):
        self.server = server
        self.anti_entropy_interval = anti_entropy_interval
        self.running = False
        self.anti_entropy_thread = None
        self.message_digests: Set[str] = set()
        
        self.logger = logging.getLogger(__name__)
    
    def start(self):
        """Start gossip protocol services"""
        self.running = True
        self.anti_entropy_thread = threading.Thread(
            target=self._anti_entropy_loop, 
            daemon=True
        )
        self.anti_entropy_thread.start()
        self.logger.info("Gossip protocol started")
    
    def stop(self):
        """Stop gossip protocol services"""
        self.running = False
        if self.anti_entropy_thread:
            self.anti_entropy_thread.join(timeout=5)
        self.logger.info("Gossip protocol stopped")
    
    def _anti_entropy_loop(self):
        """Periodic anti-entropy to ensure eventual consistency"""
        while self.running:
            try:
                time.sleep(self.anti_entropy_interval)
                self._run_anti_entropy()
            except Exception as e:
                self.logger.error(f"Error in anti-entropy loop: {e}")
    
    def _run_anti_entropy(self):
        """Exchange message digests with random peer"""
        if not hasattr(self.server, 'peer_connections') or not self.server.peer_connections:
            return
        
        # Select a random peer for anti-entropy
        available_peers = list(self.server.peer_connections.keys())
        if not available_peers:
            return
            
        target_peer = random.choice(available_peers)
        
        try:
            # Send sync request
            import json
            sync_msg = {
                'type': 'SYNC_REQUEST',
                'content': f"Anti-entropy from {self.server.peer_id}",
                'timestamp': time.time()
            }
            
            peer_socket = self.server.peer_connections[target_peer]
            peer_socket.send(json.dumps(sync_msg).encode('utf-8'))
            
            self.logger.debug(f"Sent anti-entropy sync to {target_peer}")
            
        except Exception as e:
            self.logger.warning(f"Anti-entropy failed with {target_peer}: {e}")
    
    def add_message_digest(self, message_id: str):
        """Add message ID to our digest for anti-entropy"""
        self.message_digests.add(message_id)
        
        # Limit the size of digests (simple approach)
        if len(self.message_digests) > 1000:
            # Remove some old digests
            self.message_digests = set(list(self.message_digests)[-500:])