#!/usr/bin/env python3
"""
Simple working chat server and client for testing
"""
import socket
import threading
import time
import json

class SimpleChatServer:
    def __init__(self, port=8888):
        self.port = port
        self.clients = {}
        self.running = True
        
    def handle_client(self, client_sock, addr):
        print(f"Client connected from {addr}")
        username = None
        
        try:
            # Receive join message
            data = client_sock.recv(1024).decode('utf-8')
            print(f"Received: {data}")
            
            try:
                msg = json.loads(data)
                if msg.get('type') == 'JOIN':
                    username = msg.get('username', 'unknown')
                    
                    # Check if username exists
                    if username in self.clients:
                        error = {'type': 'ERROR', 'content': 'Username taken'}
                        client_sock.send(json.dumps(error).encode('utf-8'))
                        return
                    
                    # Register client
                    self.clients[username] = client_sock
                    print(f"User {username} registered")
                    
                    # Send welcome
                    welcome = {
                        'type': 'WELCOME', 
                        'content': f'Welcome {username}!',
                        'username': 'system'
                    }
                    client_sock.send(json.dumps(welcome).encode('utf-8'))
                    print(f"Sent welcome to {username}")
                    
                    # Handle messages
                    while self.running:
                        msg_data = client_sock.recv(1024).decode('utf-8')
                        if not msg_data:
                            break
                            
                        msg_obj = json.loads(msg_data)
                        if msg_obj.get('type') == 'CHAT':
                            print(f"Broadcasting: {msg_obj}")
                            # Broadcast to other clients
                            for user, sock in self.clients.items():
                                if user != username:
                                    try:
                                        sock.send(msg_data.encode('utf-8'))
                                    except:
                                        pass
                                        
            except json.JSONDecodeError as e:
                print(f"JSON error: {e}")
                error = {'type': 'ERROR', 'content': 'Invalid JSON'}
                client_sock.send(json.dumps(error).encode('utf-8'))
                
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            if username and username in self.clients:
                del self.clients[username]
            client_sock.close()
            print(f"Client {username} disconnected")
            
    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            sock.bind(('localhost', self.port))
            sock.listen(5)
            print(f"Simple server listening on port {self.port}")
            
            while self.running:
                client_sock, addr = sock.accept()
                thread = threading.Thread(target=self.handle_client, args=(client_sock, addr), daemon=True)
                thread.start()
                
        except Exception as e:
            print(f"Server error: {e}")
        finally:
            sock.close()

class SimpleChatClient:
    def __init__(self, port=8888):
        self.port = port
        self.sock = None
        self.username = None
        
    def connect(self, username):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect(('localhost', self.port))
            
            # Send join message
            join_msg = {
                'type': 'JOIN',
                'username': username,
                'content': f'{username} joined'
            }
            self.sock.send(json.dumps(join_msg).encode('utf-8'))
            
            # Get response
            response = self.sock.recv(1024).decode('utf-8')
            print(f"Server response: {response}")
            
            resp_obj = json.loads(response)
            if resp_obj.get('type') == 'WELCOME':
                self.username = username
                print("✓ Successfully connected!")
                return True
            else:
                print(f"Connection failed: {resp_obj.get('content')}")
                return False
                
        except Exception as e:
            print(f"Connection error: {e}")
            return False
            
    def send_message(self, text):
        if not self.sock or not self.username:
            print("Not connected")
            return
            
        msg = {
            'type': 'CHAT',
            'username': self.username,
            'content': text
        }
        self.sock.send(json.dumps(msg).encode('utf-8'))
        print(f"Sent: {text}")

def test_simple():
    print("=== Testing Simple Chat ===")
    
    # Start server in background thread
    server = SimpleChatServer(8888)
    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()
    
    time.sleep(1)  # Let server start
    
    # Test client 1
    print("\n--- Client 1 ---")
    client1 = SimpleChatClient(8888)
    if client1.connect("user1"):
        client1.send_message("Hello from user1!")
    
    time.sleep(1)
    
    # Test client 2  
    print("\n--- Client 2 ---")
    client2 = SimpleChatClient(8888)
    if client2.connect("user2"):
        client2.send_message("Hello from user2!")
    
    time.sleep(2)
    print("\nTest completed!")

if __name__ == "__main__":
    test_simple()