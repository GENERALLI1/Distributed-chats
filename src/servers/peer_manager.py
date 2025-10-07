"""
Manages peer connections - Cross-platform
"""
import socket
import threading
import time
import logging
from typing import Dict, List, Optional
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

class PeerManager:
    """
    Manages connections to other peer servers
    Cross-platform compatible
    """
    
    def __init__(self, server, neighbors: List[str]):
        self.server = server
        self.neighbors = neighbors
        self.connected_peers: Dict[str, socket.socket] = {}
        self.peer_sockets: Dict[socket.socket, str] = {}
        self.heartbeat_thread = None
        self.running = False
        
        self.logger = logging.getLogger(__name__)
    
    def connect_to_peers(self):
        """Connect to all neighbor peers"""
        self.running = True
        
        for neighbor_id in self.neighbors:
            self._connect_to_peer(neighbor_id)
        
        # Start heartbeat monitoring
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_monitor, daemon=True)
        self.heartbeat_thread.start()
    
    def _connect_to_peer(self, peer_id: str):
        """Connect to a specific peer"""
        try:
            # Look up peer address (simplified - using sequential ports)
            peer_port = 18888 + int(peer_id[-1])  # peer1 -> 18889, etc.
            
            peer_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            peer_socket.connect(('localhost', peer_port))
            
            self.connected_peers[peer_id] = peer_socket
            self.peer_sockets[peer_socket] = peer_id
            
            # Start thread to handle messages from this peer
            thread = threading.Thread(
                target=self._handle_peer_messages,
                args=(peer_socket, peer_id),
                daemon=True
            )
            thread.start()
            
            self.logger.info(f"Connected to peer {peer_id}")
            
        except Exception as e:
            self.logger.warning(f"Failed to connect to peer {peer_id}: {e}")
    
    def _handle_peer_messages(self, peer_socket: socket.socket, peer_id: str):
        """Handle incoming messages from a peer"""
        try:
            while self.running:
                message_data = peer_socket.recv(1024).decode('utf-8')
                if not message_data:
                    break
                
                # Pass message to server for processing
                if hasattr(self.server, '_handle_peer_message'):
                    self.server._handle_peer_message(message_data, peer_id)
                
        except Exception as e:
            self.logger.error(f"Error handling messages from peer {peer_id}: {e}")
        finally:
            self._remove_peer_connection(peer_socket, peer_id)
    
    def _heartbeat_monitor(self):
        """Monitor peer health with heartbeats"""
        while self.running:
            time.sleep(30)  # Send heartbeat every 30 seconds
            
            for peer_id, peer_socket in list(self.connected_peers.items()):
                try:
                    # Simple heartbeat message
                    heartbeat_msg = {
                        'type': 'HEARTBEAT',
                        'content': 'alive',
                        'timestamp': time.time()
                    }
                    import json
                    peer_socket.send(json.dumps(heartbeat_msg).encode('utf-8'))
                except:
                    self.logger.warning(f"Peer {peer_id} seems dead, removing...")
                    self._remove_peer_connection(peer_socket, peer_id)
    
    def _remove_peer_connection(self, peer_socket: socket.socket, peer_id: str):
        """Remove a disconnected peer"""
        if peer_id in self.connected_peers:
            del self.connected_peers[peer_id]
        if peer_socket in self.peer_sockets:
            del self.peer_sockets[peer_socket]
        
        try:
            peer_socket.close()
        except:
            pass
        
        self.logger.info(f"Disconnected from peer {peer_id}")
    
    def broadcast_to_peers(self, message: str, exclude_peer: Optional[str] = None):
        """Broadcast message to all connected peers"""
        disconnected = []
        
        for peer_id, peer_socket in self.connected_peers.items():
            if peer_id != exclude_peer:
                try:
                    peer_socket.send(message.encode('utf-8'))
                except:
                    disconnected.append((peer_id, peer_socket))
        
        # Clean up disconnected peers
        for peer_id, peer_socket in disconnected:
            self._remove_peer_connection(peer_socket, peer_id)
    
    def stop(self):
        """Stop the peer manager"""
        self.running = False
        
        for peer_socket in list(self.connected_peers.values()):
            try:
                peer_socket.close()
            except:
                pass
        
        self.connected_peers.clear()
        self.peer_sockets.clear()