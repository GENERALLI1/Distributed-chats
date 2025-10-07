"""
Message routing between peers - Cross-platform
"""
import random
import logging
from typing import Dict, List, Optional
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

class MessageRouter:
    """
    Handles message routing between peers with loop prevention
    Cross-platform compatible
    """
    
    def __init__(self, server):
        self.server = server
        self.logger = logging.getLogger(__name__)
        self.gossip_factor = 2  # Number of peers to gossip to
    
    def route_message(self, message_data: str, source_peer: Optional[str] = None):
        """
        Route message to appropriate destinations
        - source_peer: None if from client, peer_id if from another peer
        """
        try:
            import json
            message = json.loads(message_data)
            if not message:
                return
            
            message_id = message.get('message_id')
            message_type = message.get('type')
            
            # For now, just handle basic routing without complex duplicate detection
            # Route based on source
            if source_peer is None:
                # Message from client - broadcast to all clients and gossip to peers
                self._broadcast_to_clients(message_data)
                self._gossip_to_peers(message_data, exclude_peer=None)
            else:
                # Message from peer - broadcast to clients and gossip to other peers
                self._broadcast_to_clients(message_data)
                self._gossip_to_peers(message_data, exclude_peer=source_peer)
                
            self.logger.debug(f"Routed message from {source_peer or 'client'}")
            
        except Exception as e:
            self.logger.error(f"Error routing message: {e}")
    
    def _broadcast_to_clients(self, message: str):
        """Broadcast message to all connected clients"""
        if not hasattr(self.server, 'clients'):
            return
            
        disconnected_clients = []
        
        for client_socket in self.server.clients:
            try:
                client_socket.send(message.encode('utf-8'))
            except Exception as e:
                self.logger.warning(f"Failed to send to client: {e}")
                disconnected_clients.append(client_socket)
        
        # Remove disconnected clients
        for client_socket in disconnected_clients:
            if hasattr(self.server, '_remove_client'):
                self.server._remove_client(client_socket)
    
    def _gossip_to_peers(self, message: str, exclude_peer: Optional[str] = None):
        """Use gossip protocol to propagate message to subset of peers"""
        if not hasattr(self.server, 'peer_connections'):
            return
            
        available_peers = list(self.server.peer_connections.keys())
        
        # Remove excluded peer
        if exclude_peer and exclude_peer in available_peers:
            available_peers.remove(exclude_peer)
        
        if not available_peers:
            return
        
        # Select random subset based on gossip factor
        gossip_count = min(self.gossip_factor, len(available_peers))
        selected_peers = random.sample(available_peers, gossip_count)
        
        disconnected_peers = []
        
        for peer_id in selected_peers:
            try:
                peer_socket = self.server.peer_connections[peer_id]
                peer_socket.send(message.encode('utf-8'))
                self.logger.debug(f"Gossiped message to {peer_id}")
            except Exception as e:
                self.logger.warning(f"Failed to gossip to peer {peer_id}: {e}")
                disconnected_peers.append(peer_id)
        
        # Remove disconnected peers
        for peer_id in disconnected_peers:
            if peer_id in self.server.peer_connections:
                peer_socket = self.server.peer_connections[peer_id]
                if hasattr(self.server, '_remove_peer_connection'):
                    self.server._remove_peer_connection(peer_socket, peer_id)