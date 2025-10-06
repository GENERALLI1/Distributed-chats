"""
Command-line client for symmetric multi-peer chat - Cross-platform
"""
import socket
import threading
import time
import sys
import logging
import random
from typing import List, Dict, Optional
import os

# Cross-platform imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.common.config import Config
from src.common.protocol import PeerMessageProtocol
from src.common.constants import MESSAGE_TYPES
from src.utils.logger import setup_logging

class MultiPeerChatClient:
    """
    Chat client that can connect to any available peer
    Cross-platform compatible
    """
    
    def __init__(self):
        self.config = Config()
        self.client_config = self.config.load_client_config()
        self.available_peers = self.client_config['available_peers']
        self.current_peer_index = 0
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.username = None
        self.receive_thread = None
        self.running = False
        self.current_peer_id = None
        
        # Setup logging with cross-platform paths
        setup_logging('chat_client')
        self.logger = logging.getLogger(__name__)
    
    def get_next_peer(self) -> Dict:
        """Get next available peer using round-robin"""
        peer = self.available_peers[self.current_peer_index]
        self.current_peer_index = (self.current_peer_index + 1) % len(self.available_peers)
        return peer
    
    def connect(self) -> bool:
        """Connect to a chat server with failover support"""
        attempts = 0
        max_attempts = self.client_config.get('reconnect_attempts', 3)
        
        while attempts < max_attempts and not self.connected:
            peer = self.get_next_peer()
            
            try:
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.settimeout(10)
                self.socket.connect((peer['host'], peer['port']))
                self.connected = True
                self.current_peer_id = peer['id']
                
                self.logger.info(f"Connected to peer {peer['id']} at {peer['host']}:{peer['port']}")
                print(f"Connected to peer {peer['id']} at {peer['host']}:{peer['port']}")
                return True
                
            except Exception as e:
                self.logger.warning(f"Failed to connect to {peer['id']}: {e}")
                print(f"Failed to connect to {peer['id']} at {peer['host']}:{peer['port']}")
                
                # Try next server
                attempts += 1
                
                if attempts < max_attempts:
                    delay = self.client_config.get('reconnect_delay', 2)
                    print(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
        
        print("Could not connect to any peer. Please try again later.")
        return False
    
    def authenticate(self, username: str) -> bool:
        """Authenticate with the peer server"""
        if not self.connected:
            return False
        
        try:
            auth_message = PeerMessageProtocol.create_user_join_message(username)
            self.socket.send(auth_message.encode('utf-8'))
            
            # Wait for response
            response = self.socket.recv(1024).decode('utf-8')
            message = PeerMessageProtocol.parse_message(response)
            
            if message and message.get('type') == 'WELCOME':
                self.username = username
                print(f"Authenticated as {username}")
                return True
            else:
                error_msg = message.get('content', 'Authentication failed') if message else 'Invalid response'
                print(f"Authentication failed: {error_msg}")
                return False
                
        except Exception as e:
            self.logger.error(f"Authentication error: {e}")
            return False
    
    def start_receiving(self):
        """Start thread to receive messages"""
        self.receive_thread = threading.Thread(target=self._receive_messages, daemon=True)
        self.receive_thread.start()
    
    def _receive_messages(self):
        """Receive messages from server"""
        while self.connected and self.running:
            try:
                message = self.socket.recv(1024).decode('utf-8')
                if not message:
                    self.connected = False
                    break
                
                self._handle_incoming_message(message)
                
            except socket.timeout:
                continue
            except Exception as e:
                self.logger.error(f"Error receiving message: {e}")
                self.connected = False
                break
        
        if not self.connected and self.running:
            print("\nDisconnected from peer. Attempting to reconnect...")
            self._handle_disconnection()
    
    def _handle_incoming_message(self, message_str: str):
        """Handle incoming message from server"""
        message = PeerMessageProtocol.parse_message(message_str)
        if not message:
            return
        
        msg_type = message.get('type')
        content = message.get('content', '')
        username = message.get('username', 'System')
        
        if msg_type == MESSAGE_TYPES['CHAT_MESSAGE']:
            print(f"\n[{username}]: {content}")
        elif msg_type == MESSAGE_TYPES['USER_JOIN']:
            print(f"\n[System]: {content}")
        elif msg_type == MESSAGE_TYPES['USER_LEAVE']:
            print(f"\n[System]: {content}")
        elif msg_type == 'ERROR':
            print(f"\n[Error]: {content}")
        elif msg_type == 'WELCOME':
            print(f"\n[System]: {content}")
        
        # Show prompt again
        if self.running:
            sys.stdout.write("You: ")
            sys.stdout.flush()
    
    def _handle_disconnection(self):
        """Handle server disconnection"""
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        
        print("Attempting to reconnect...")
        if self.connect() and self.username:
            if self.authenticate(self.username):
                self.start_receiving()
    
    def send_message(self, content: str) -> bool:
        """Send a chat message"""
        if not self.connected or not self.username:
            print("Not connected to server")
            return False
        
        try:
            message = PeerMessageProtocol.create_chat_message(content, self.username)
            self.socket.send(message.encode('utf-8'))
            return True
        except Exception as e:
            self.logger.error(f"Error sending message: {e}")
            self.connected = False
            return False
    
    def start(self):
        """Start the chat client"""
        print("Welcome to Distributed Multi-Peer Chat System!")
        print("=" * 50)
        print("Available peers:", [peer['id'] for peer in self.available_peers])
        print("Connecting to peers...")
        
        if not self.connect():
            return
        
        # Get username
        while not self.username:
            username = input("Enter your username: ").strip()
            if username:
                if self.authenticate(username):
                    break
                else:
                    print("Please try a different username.")
        
        # Start receiving messages
        self.running = True
        self.start_receiving()
        
        print("\nConnected to chat! Type your messages below")
        print("Commands: /quit - exit, /peers - show connected peers")
        print("-" * 50)
        print("You: ", end="")
        
        # Main input loop
        try:
            while self.running:
                try:
                    message = input()
                    
                    if message.lower() == '/quit':
                        break
                    elif message.lower() == '/peers':
                        print(f"Current peer: {self.current_peer_id}")
                        continue
                    elif message.strip():
                        if not self.send_message(message):
                            print("Failed to send message. Connection may be lost.")
                            break
                    
                    if self.running:
                        sys.stdout.write("You: ")
                        sys.stdout.flush()
                        
                except KeyboardInterrupt:
                    break
                except EOFError:
                    break
                    
        finally:
            self.disconnect()
    
    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        self.connected = False
        
        if self.socket:
            try:
                # Send leave message if authenticated
                if self.username:
                    leave_msg = PeerMessageProtocol.create_user_leave_message(self.username)
                    self.socket.send(leave_msg.encode('utf-8'))
                self.socket.close()
            except:
                pass
        
        print("\nDisconnected from chat server.")

def main():
    """Main function to start the client"""
    client = MultiPeerChatClient()
    client.start()

if __name__ == "__main__":
    main()