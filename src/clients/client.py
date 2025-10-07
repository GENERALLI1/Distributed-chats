"""
WORKING Command-line client for symmetric multi-peer chat
Cross-platform compatible
"""
import socket
import threading
import time
import sys
import logging
import json
from typing import List, Dict, Optional
import os

# Cross-platform imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.common.config import Config

class MultiPeerChatClient:
    """
    WORKING Chat client - Simplified and tested
    """
    
    def __init__(self):
        self.config = Config()
        self.client_config = self.config.load_client_config()
        self.available_peers = self.client_config['available_peers']
        self.current_peer_index = 0
        self.socket = None
        self.connected = False
        self.username = None
        self.receive_thread = None
        self.running = False
        
    def connect(self) -> bool:
        """Connect to a peer server"""
        # Reset connection state
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
            
        for peer in self.available_peers:
            try:
                print(f"Trying {peer['id']} at {peer['host']}:{peer['port']}...")
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.settimeout(10)
                self.socket.connect((peer['host'], peer['port']))
                self.connected = True
                print(f"✓ Connected to {peer['id']}")
                return True
            except Exception as e:
                print(f"✗ Failed to connect to {peer['id']}: {e}")
                if self.socket:
                    try:
                        self.socket.close()
                    except:
                        pass
                    self.socket = None
                continue
                
        print("✗ Could not connect to any server")
        self.socket = None
        self.connected = False
        return False
    
    def authenticate(self, username: str) -> bool:
        """Authenticate with the server - SIMPLE AND WORKING"""
        if not self.connected or self.socket is None:
            print("Not connected to server")
            return False
            
        try:
            # Simple join message
            join_msg = {
                'type': 'JOIN',
                'username': username,
                'content': f'{username} joined chat',
                'timestamp': time.time()
            }
            
            # Send join message
            print(f"DEBUG: Sending auth message: {json.dumps(join_msg)}")
            self._safe_send(json.dumps(join_msg).encode('utf-8'))
            
            # Wait for response
            self.socket.settimeout(5.0)
            response_data = self.socket.recv(1024).decode('utf-8')
            self.socket.settimeout(None)
            
            print(f"DEBUG: Auth response: {response_data}")
            
            try:
                response = json.loads(response_data)
                if response.get('type') == 'WELCOME':
                    self.username = username
                    print(f"✓ Authenticated as {username}")
                    return True
                else:
                    print(f"✗ Auth failed: {response.get('content', 'Unknown error')}")
                    return False
            except json.JSONDecodeError:
                print(f"✗ Invalid server response: {response_data}")
                return False
                
        except socket.timeout:
            print("✗ Authentication timeout")
            return False
        except Exception as e:
            print(f"✗ Auth error: {e}")
            self.connected = False
            self.socket = None
            return False
    
    def _safe_send(self, data: bytes) -> bool:
        """Safely send data with None checking"""
        if self.socket is None or not self.connected:
            print("Cannot send: socket is None or not connected")
            return False
        try:
            self.socket.send(data)
            return True
        except Exception as e:
            print(f"Send error: {e}")
            self.connected = False
            self.socket = None
            return False
    
    def start_receiving(self):
        """Start receiving messages"""
        self.receive_thread = threading.Thread(target=self._receive_messages, daemon=True)
        self.receive_thread.start()
    
    def _receive_messages(self):
        """Receive messages from server"""
        while self.running and self.connected and self.socket is not None:
            try:
                data = self.socket.recv(1024).decode('utf-8')
                if not data:
                    break
                    
                try:
                    message = json.loads(data)
                    msg_type = message.get('type')
                    content = message.get('content', '')
                    username = message.get('username', 'Unknown')
                    
                    if msg_type == 'CHAT':
                        print(f"\n[{username}]: {content}")
                    elif msg_type == 'JOIN':
                        print(f"\n[System]: {content}")
                    elif msg_type == 'LEAVE':
                        print(f"\n[System]: {content}")
                    elif msg_type == 'WELCOME':
                        print(f"\n[System]: {content}")
                        
                    # Show prompt
                    if self.running:
                        sys.stdout.write("You: ")
                        sys.stdout.flush()
                        
                except json.JSONDecodeError:
                    print(f"\n[System]: Received: {data}")
                    
            except Exception as e:
                print(f"\nReceive error: {e}")
                break
                
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
    
    def send_message(self, text: str) -> bool:
        """Send a chat message"""
        if not self.connected or self.socket is None:
            print("Not connected to server")
            return False
            
        try:
            message = {
                'type': 'CHAT',
                'username': self.username,
                'content': text,
                'timestamp': time.time()
            }
            return self._safe_send(json.dumps(message).encode('utf-8'))
        except Exception as e:
            print(f"Message send error: {e}")
            self.connected = False
            self.socket = None
            return False

    def disconnect(self):
        """Disconnect from server"""
        self.running = False
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        print("Disconnected from server")
    
    def start(self):
        """Start the client"""
        print("=== Distributed Chat Client ===")
        
        if not self.connect():
            return
            
        # Get username
        while not self.username:
            username = input("Enter username: ").strip()
            if username:
                if self.authenticate(username):
                    break
                else:
                    print("Please try again")
        
        # Start receiving
        self.running = True
        self.start_receiving()
        
        print(f"\n✓ Connected as {self.username}")
        print("Type messages below (Ctrl+C to quit)")
        print("-" * 40)
        
        try:
            while self.running:
                try:
                    text = input("You: ").strip()
                    if text.lower() == '/quit':
                        break
                    if text:
                        if not self.send_message(text):
                            print("Failed to send message - connection lost")
                            break
                except (KeyboardInterrupt, EOFError):
                    break
        finally:
            self.disconnect()

def main():
    client = MultiPeerChatClient()
    client.start()

if __name__ == "__main__":
    main()