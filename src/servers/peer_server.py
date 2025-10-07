"""
Symmetric multi-peer server - Cross-platform compatible
FIXED VERSION with proper None checking
"""
import socket
import threading
import time
import json
import os
import sys
import logging
from typing import Optional

# Cross-platform imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.common.config import Config
from src.utils.logger import setup_logging

class PeerServer:
    """
    Symmetric multi-peer server with FIXED authentication
    """
    def __init__(self, peer_id: str, host: str = 'localhost', 
                 client_port: int = 8888, peer_port: int = 18888, 
                 neighbors: Optional[list] = None):
        self.peer_id = peer_id
        self.host = host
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
        
        # Network components
        self.client_socket = None
        self.peer_socket = None
        self.running = False
        
        # Data stores - FIXED: Using lists to track clients
        self.clients = []  # List of client sockets
        self.client_info = {}  # socket -> username mapping
        
        self.logger.info(f"Initialized peer server {peer_id} on {host}:{client_port}")

    def _setup_client_server(self):
        """Setup server for client connections - FIXED"""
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

    def _handle_client_connection(self, client_socket: socket.socket, address: tuple):
        """Handle individual client connection - FIXED AUTHENTICATION"""
        username = None
        try:
            self.logger.info(f"New connection from {address}")
            
            # Receive authentication message
            data = client_socket.recv(1024).decode('utf-8')
            self.logger.info(f"Received auth data: {data}")
            
            try:
                message = json.loads(data)
                self.logger.info(f"Parsed auth message: {message}")
                
                if message.get('type') == 'JOIN':
                    username = message.get('username')
                    
                    if not username:
                        error_msg = json.dumps({
                            'type': 'ERROR', 
                            'content': 'Username required'
                        })
                        self._safe_send(client_socket, error_msg.encode('utf-8'))
                        return
                    
                    # Check if username is already connected
                    if username in [info.get('username') for info in self.client_info.values()]:
                        error_msg = json.dumps({
                            'type': 'ERROR',
                            'content': 'Username already taken'
                        })
                        self._safe_send(client_socket, error_msg.encode('utf-8'))
                        return
                    
                    # Register client - FIXED: Store socket and username
                    self.clients.append(client_socket)
                    self.client_info[client_socket] = {
                        'username': username,
                        'address': address
                    }
                    
                    # Send welcome message - FIXED: Simple JSON response
                    welcome_msg = {
                        'type': 'WELCOME',
                        'content': f'Welcome {username} to the chat!',
                        'username': 'system',
                        'timestamp': time.time()
                    }
                    self._safe_send(client_socket, json.dumps(welcome_msg).encode('utf-8'))
                    
                    # Notify other clients
                    join_notification = {
                        'type': 'JOIN',
                        'content': f'{username} joined the chat',
                        'username': username,
                        'timestamp': time.time()
                    }
                    self._broadcast_to_clients(json.dumps(join_notification), exclude_client=client_socket)
                    
                    self.logger.info(f"User {username} authenticated successfully from {address}")
                    
                    # Handle client messages
                    while self.running and client_socket in self.clients:
                        try:
                            message_data = client_socket.recv(1024).decode('utf-8')
                            if not message_data:
                                break
                            
                            self._handle_client_message(message_data, client_socket)
                        except Exception as e:
                            self.logger.error(f"Error receiving from client {username}: {e}")
                            break
                        
                else:
                    error_msg = json.dumps({
                        'type': 'ERROR',
                        'content': 'First message must be JOIN'
                    })
                    self._safe_send(client_socket, error_msg.encode('utf-8'))
                    
            except json.JSONDecodeError as e:
                self.logger.error(f"JSON decode error: {e}")
                error_msg = json.dumps({
                    'type': 'ERROR',
                    'content': 'Invalid JSON format'
                })
                self._safe_send(client_socket, error_msg.encode('utf-8'))
                
        except Exception as e:
            self.logger.error(f"Error handling client {address}: {e}")
        finally:
            self._remove_client(client_socket)

    def _safe_send(self, client_socket: socket.socket, data: bytes) -> bool:
        """Safely send data with error handling"""
        if client_socket is None:
            return False
        try:
            client_socket.send(data)
            return True
        except Exception as e:
            self.logger.error(f"Failed to send to client: {e}")
            self._remove_client(client_socket)
            return False

    def _handle_client_message(self, message_data: str, client_socket: socket.socket):
        """Handle message from client - FIXED"""
        try:
            message = json.loads(message_data)
            if not message:
                return
            
            message_type = message.get('type')
            
            if message_type == 'CHAT':
                # Broadcast to all other clients
                self._broadcast_to_clients(message_data, exclude_client=client_socket)
                
                # Also broadcast to peers (in a real implementation)
                username = self.client_info.get(client_socket, {}).get('username', 'unknown')
                self.logger.info(f"Broadcasting message from {username}")
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid message JSON: {e}")

    def _broadcast_to_clients(self, message: str, exclude_client: Optional[socket.socket] = None):
        """Broadcast message to all connected clients - FIXED"""
        disconnected_clients = []
        
        for client_socket in self.clients:
            if client_socket is None:
                disconnected_clients.append(client_socket)
                continue
                
            if client_socket != exclude_client:
                try:
                    client_socket.send(message.encode('utf-8'))
                except Exception as e:
                    self.logger.warning(f"Failed to send to client: {e}")
                    disconnected_clients.append(client_socket)
        
        # Remove disconnected clients
        for client_socket in disconnected_clients:
            self._remove_client(client_socket)

    def _remove_client(self, client_socket: socket.socket):
        """Remove a disconnected client - FIXED"""
        if client_socket in self.clients:
            self.clients.remove(client_socket)
        
        client_info = self.client_info.get(client_socket)
        if client_info:
            username = client_info.get('username')
            # Notify other clients
            if username:
                leave_msg = {
                    'type': 'LEAVE',
                    'content': f'{username} left the chat',
                    'username': username,
                    'timestamp': time.time()
                }
                self._broadcast_to_clients(json.dumps(leave_msg))
            
            del self.client_info[client_socket]
            self.logger.info(f"User {username} disconnected")
        
        try:
            if client_socket:
                client_socket.close()
        except:
            pass

    def start(self):
        """Start the peer server - FIXED"""
        if not self._setup_client_server():
            self.logger.error("Failed to start client server")
            return False
        
        self.running = True
        
        # Start accepting clients
        client_thread = threading.Thread(target=self._accept_clients, daemon=True)
        client_thread.start()
        
        self.logger.info(f"Peer server {self.peer_id} started successfully")
        print(f"✓ Peer server {self.peer_id} running on:")
        print(f"  Client port: {self.client_port}")
        print(f"  Peer port: {self.peer_port}")
        print("Press Ctrl+C to stop")
        
        return True

    def _accept_clients(self):
        """Accept client connections"""
        while self.running and self.client_socket is not None:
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

    def stop(self):
        """Stop the server"""
        self.running = False
        
        # Close all client connections
        for client_socket in self.clients[:]:  # Use copy for safe iteration
            try:
                if client_socket:
                    client_socket.close()
            except:
                pass
        
        self.clients.clear()
        self.client_info.clear()
        
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
            self.client_socket = None
        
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