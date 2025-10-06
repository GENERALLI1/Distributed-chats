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

from src.common.protocol import PeerMessageProtocol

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
            # Send sync request (in a real implementation, you'd exchange digests)
            sync_msg = PeerMessageProtocol.create_peer_message(
                'SYNC_REQUEST', 
                f"Anti-entropy from {self.server.peer_id}",
                origin_peer=self.server.peer_id
            )
            
            peer_socket = self.server.peer_connections[target_peer]
            peer_socket.send(sync_msg.encode('utf-8'))
            
            self.logger.debug(f"Sent anti-entropy sync to {target_peer}")
            
        except Exception as e:
            self.logger.warning(f"Anti-entropy failed with {target_peer}: {e}")
    
    def add_message_digest(self, message_id: str):
        """Add message ID to our digest for anti-entropy"""
        self.message_digests.add(message_id)
        
        # Limit the size of digests (simple approach)
        if len(self.message_digests) > 1000:
            # Remove some old digests (in production, use better strategy)
            self.message_digests = set(list(self.message_digests)[-500:])
    
    def get_missing_messages(self, remote_digests: Set[str]) -> Set[str]:
        """Get messages we have that remote peer doesn't"""
        return self.message_digests - remote_digests
    
    def gossip_message(self, message_data: str, exclude_peers: List[str] = None):
        """Spread message using gossip protocol"""
        if exclude_peers is None:
            exclude_peers = []
        
        if not hasattr(self.server, 'peer_connections'):
            return
        
        available_peers = [
            peer_id for peer_id in self.server.peer_connections.keys()
            if peer_id not in exclude_peers
        ]
        
        if not available_peers:
            return
        
        # Gossip to a subset of peers (typically 2-3)
        gossip_count = min(3, len(available_peers))
        targets = random.sample(available_peers, gossip_count)
        
        for peer_id in targets:
            try:
                peer_socket = self.server.peer_connections[peer_id]
                peer_socket.send(message_data.encode('utf-8'))
                self.logger.debug(f"Gossiped message to {peer_id}")
            except Exception as e:
                self.logger.warning(f"Failed to gossip to {peer_id}: {e}")
                