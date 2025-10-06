"""
Symmetric multi-peer server - Cross-platform compatible
"""
import socket
import threading
import time
import json
import os
import sys
import logging
import random
from typing import Dict, List, Set, Optional

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.common.config import Config
from src.common.protocol import PeerMessageProtocol
from src.common.constants import MESSAGE_TYPES
from src.utils.logger import setup_logging
from src.utils.duplicate_detector import DuplicateDetector
from src.utils.consistency_manager import ConsistencyManager

class PeerServer:
    """
    Symmetric multi-peer server that handles both clients and peer connections
    Cross-platform: Uses os.path for all file operations
    """
    
    def __init__(self, peer_id: str, host: str = 'localhost', 
                 client_port: int = 8888, peer_port: int = 18888, 
                 neighbors: List[str] = None):
        self.peer_id = peer_id
        self.host = host
        self.client_port = client_port
        self.peer_port = peer_port
        self.neighbors = neighbors or []
        
        # Cross-platform path setup
        self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # Setup logging with cross-platform paths
        setup_logging(f'peer_server_{peer_id}')
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.config = Config()
        self.duplicate_detector = DuplicateDetector()
        self.consistency_manager = ConsistencyManager(self)
        
        # Network components
        self.client_socket = None
        self.peer_socket = None
        self.running = False
        
        # Data stores
        self.clients: Dict[str, socket.socket] = {}  # username -> socket
        self.client_sockets: Dict[socket.socket, str] = {}  # socket -> username
        self.peer_connections: Dict[str, socket.socket] = {}  # peer_id -> socket
        self.peer_sockets: Dict[socket.socket, str] = {}  # socket -> peer_id
        
        self.logger.info(f"Initialized peer server {peer_id} on {host}:{client_port}")

    def _setup_client_server(self):
        """Setup server for client connections"""
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.client_socket.bind((self.host, self.client_port))
            self.client_socket.listen(5)
            self.logger.info(f"Client server listening on {self.host}:{self.client_port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to setup client server: {e}")
            return False

    def _setup_peer_server(self):
        """Setup server for peer connections"""
        try:
            self.peer_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.peer_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.peer_socket.bind((self.host, self.peer_port))
            self.peer_socket.listen(5)
            self.logger.info(f"Peer server listening on {self.host}:{self.peer_port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to setup peer server: {e}")
            return False

    def _connect_to_neighbors(self):
        """Connect to neighbor peers"""
        for neighbor_id in self.neighbors:
            # In a real implementation, you'd look up neighbor address from config
            # For now, we assume neighbors are on localhost with sequential ports
            neighbor_port = 18888 + int(neighbor_id[-1])  # peer1 -> 18889, peer2 -> 18890, etc.
            
            try:
                peer_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                peer_socket.connect(('localhost', neighbor_port))
                
                self.peer_connections[neighbor_id] = peer_socket
                self.peer_sockets[peer_socket] = neighbor_id
                
                # Start thread to handle messages from this peer
                thread = threading.Thread(
                    target=self._handle_peer_connection,
                    args=(peer_socket, neighbor_id),
                    daemon=True
                )
                thread.start()
                
                self.logger.info(f"Connected to peer {neighbor_id}")
                
            except Exception as e:
                self.logger.warning(f"Failed to connect to peer {neighbor_id}: {e}")

    def _handle_client_connection(self, client_socket: socket.socket, address: tuple):
        """Handle individual client connection"""
        username = None
        try:
            # Authenticate client
            auth_data = client_socket.recv(1024).decode('utf-8')
            auth_message = PeerMessageProtocol.parse_message(auth_data)
            
            if auth_message and auth_message.get('type') == MESSAGE_TYPES['USER_JOIN']:
                username = auth_message.get('username')
                
                if username in self.clients:
                    error_msg = PeerMessageProtocol.create_error_message(403, "Username taken")
                    client_socket.send(error_msg.encode('utf-8'))
                    return
                
                # Register client
                self.clients[username] = client_socket
                self.client_sockets[client_socket] = username
                
                # Send welcome
                welcome_msg = PeerMessageProtocol.create_peer_message(
                    'WELCOME', f"Welcome {username}!", username, self.peer_id
                )
                client_socket.send(welcome_msg.encode('utf-8'))
                
                # Notify other clients and peers
                join_msg = PeerMessageProtocol.create_user_join_message(username)
                self._broadcast_to_clients(join_msg, exclude_client=client_socket)
                self._broadcast_to_peers(join_msg)
                
                self.logger.info(f"User {username} joined from {address}")
                
                # Handle client messages
                while self.running:
                    message_data = client_socket.recv(1024).decode('utf-8')
                    if not message_data:
                        break
                    
                    self._handle_client_message(message_data, client_socket)
                    
        except Exception as e:
            self.logger.error(f"Error handling client {address}: {e}")
        finally:
            if username:
                self._remove_client(client_socket, username)

    def _handle_peer_connection(self, peer_socket: socket.socket, peer_id: str):
        """Handle connection from another peer"""
        try:
            while self.running:
                message_data = peer_socket.recv(1024).decode('utf-8')
                if not message_data:
                    break
                
                self._handle_peer_message(message_data, peer_id)
                
        except Exception as e:
            self.logger.error(f"Error handling peer {peer_id}: {e}")
        finally:
            self._remove_peer_connection(peer_socket, peer_id)

    def _handle_client_message(self, message_data: str, client_socket: socket.socket):
        """Handle message from client"""
        try:
            message = PeerMessageProtocol.parse_message(message_data)
            if not message:
                return
            
            message_id = message.get('message_id')
            
            # Check for duplicates
            if self.duplicate_detector.is_duplicate(message_id):
                return
            
            self.duplicate_detector.mark_seen(message_id)
            
            # Update consistency manager
            self.consistency_manager.update_vector_clock(message)
            
            # Broadcast to other clients
            self._broadcast_to_clients(message_data, exclude_client=client_socket)
            
            # Broadcast to other peers
            self._broadcast_to_peers(message_data)
            
        except Exception as e:
            self.logger.error(f"Error handling client message: {e}")

    def _handle_peer_message(self, message_data: str, source_peer: str):
        """Handle message from another peer"""
        try:
            message = PeerMessageProtocol.parse_message(message_data)
            if not message:
                return
            
            message_id = message.get('message_id')
            
            # Check for duplicates
            if self.duplicate_detector.is_duplicate(message_id):
                return
            
            self.duplicate_detector.mark_seen(message_id)
            
            # Update consistency manager
            self.consistency_manager.update_vector_clock(message)
            
            # Broadcast to all clients
            self._broadcast_to_clients(message_data)
            
            # Broadcast to other peers (except the source)
            self._broadcast_to_peers(message_data, exclude_peer=source_peer)
            
        except Exception as e:
            self.logger.error(f"Error handling peer message: {e}")

    def _broadcast_to_clients(self, message: str, exclude_client: socket.socket = None):
        """Broadcast message to all connected clients"""
        disconnected = []
        
        for username, client_socket in self.clients.items():
            if client_socket != exclude_client:
                try:
                    client_socket.send(message.encode('utf-8'))
                except:
                    disconnected.append((username, client_socket))
        
        # Clean up disconnected clients
        for username, client_socket in disconnected:
            self._remove_client(client_socket, username)

    def _broadcast_to_peers(self, message: str, exclude_peer: str = None):
        """Broadcast message to all connected peers"""
        disconnected = []
        
        for peer_id, peer_socket in self.peer_connections.items():
            if peer_id != exclude_peer:
                try:
                    peer_socket.send(message.encode('utf-8'))
                except:
                    disconnected.append((peer_id, peer_socket))
        
        # Clean up disconnected peers
        for peer_id, peer_socket in disconnected:
            self._remove_peer_connection(peer_socket, peer_id)

    def _remove_client(self, client_socket: socket.socket, username: str):
        """Remove a disconnected client"""
        if username in self.clients:
            del self.clients[username]
        if client_socket in self.client_sockets:
            del self.client_sockets[client_socket]
        
        # Notify others
        leave_msg = PeerMessageProtocol.create_user_leave_message(username)
        self._broadcast_to_clients(leave_msg)
        self._broadcast_to_peers(leave_msg)
        
        try:
            client_socket.close()
        except:
            pass
        
        self.logger.info(f"User {username} disconnected")

    def _remove_peer_connection(self, peer_socket: socket.socket, peer_id: str):
        """Remove a disconnected peer connection"""
        if peer_id in self.peer_connections:
            del self.peer_connections[peer_id]
        if peer_socket in self.peer_sockets:
            del self.peer_sockets[peer_socket]
        
        try:
            peer_socket.close()
        except:
            pass
        
        self.logger.info(f"Peer {peer_id} disconnected")

    def start(self):
        """Start the peer server"""
        if not self._setup_client_server() or not self._setup_peer_server():
            return False
        
        self.running = True
        
        # Connect to neighbors
        self._connect_to_neighbors()
        
        # Start accepting clients
        client_thread = threading.Thread(target=self._accept_clients, daemon=True)
        client_thread.start()
        
        # Start accepting peers
        peer_thread = threading.Thread(target=self._accept_peers, daemon=True)
        peer_thread.start()
        
        self.logger.info(f"Peer server {self.peer_id} started successfully")
        print(f"Peer server {self.peer_id} running on:")
        print(f"  Client port: {self.client_port}")
        print(f"  Peer port: {self.peer_port}")
        print("Press Ctrl+C to stop")
        
        return True

    def _accept_clients(self):
        """Accept client connections"""
        while self.running:
            try:
                client_socket, address = self.client_socket.accept()
                thread = threading.Thread(
                    target=self._handle_client_connection,
                    args=(client_socket, address),
                    daemon=True
                )
                thread.start()
            except socket.error as e:
                if self.running:
                    self.logger.error(f"Error accepting client: {e}")

    def _accept_peers(self):
        """Accept peer connections"""
        while self.running:
            try:
                peer_socket, address = self.peer_socket.accept()
                # For simplicity, we accept all peer connections
                # In production, you'd authenticate peers
                peer_id = f"peer_{address[1]}"  # Simple ID based on port
                
                self.peer_connections[peer_id] = peer_socket
                self.peer_sockets[peer_socket] = peer_id
                
                thread = threading.Thread(
                    target=self._handle_peer_connection,
                    args=(peer_socket, peer_id),
                    daemon=True
                )
                thread.start()
                
                self.logger.info(f"Accepted peer connection from {address}")
                
            except socket.error as e:
                if self.running:
                    self.logger.error(f"Error accepting peer: {e}")

    def stop(self):
        """Stop the server"""
        self.running = False
        
        # Close all connections
        for client_socket in list(self.client_sockets.keys()):
            try:
                client_socket.close()
            except:
                pass
        
        for peer_socket in list(self.peer_sockets.keys()):
            try:
                peer_socket.close()
            except:
                pass
        
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        
        if self.peer_socket:
            try:
                self.peer_socket.close()
            except:
                pass
        
        self.logger.info("Peer server stopped")

def main():
    """Main function to start peer server"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Start a peer server')
    parser.add_argument('--peer-id', required=True, help='Peer ID (e.g., peer1)')
    parser.add_argument('--client-port', type=int, help='Client port')
    parser.add_argument('--peer-port', type=int, help='Peer port')
    parser.add_argument('--host', default='localhost', help='Host address')
    
    args = parser.parse_args()
    
    # Load config to get default ports
    config = Config()
    peer_config = config.load_peer_config()
    
    # Find this peer's configuration
    peer_info = None
    for peer in peer_config['peers']:
        if peer['id'] == args.peer_id:
            peer_info = peer
            break
    
    if not peer_info:
        print(f"Error: Peer {args.peer_id} not found in configuration")
        return
    
    # Use provided ports or config ports
    client_port = args.client_port or peer_info['client_port']
    peer_port = args.peer_port or peer_info['peer_port']
    neighbors = peer_info.get('neighbors', [])
    
    server = PeerServer(
        peer_id=args.peer_id,
        host=args.host,
        client_port=client_port,
        peer_port=peer_port,
        neighbors=neighbors
    )
    
    try:
        if server.start():
            # Keep main thread alive
            while server.running:
                time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.stop()

if __name__ == "__main__":
    main()