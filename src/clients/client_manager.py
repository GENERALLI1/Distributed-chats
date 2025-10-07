"""
Client manager for testing - Cross-platform
Updated to work with the fixed client
"""
import threading
import time
import random
from typing import List
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from .client import MultiPeerChatClient

class ClientManager:
    """
    Manages multiple client instances for testing
    Cross-platform compatible
    """
    
    def __init__(self):
        self.clients: List[MultiPeerChatClient] = []
        self.threads: List[threading.Thread] = []
        self.messages_sent = 0
        self.errors = 0
    
    def create_test_client(self, username: str, message_count: int = 5, delay: float = 1.0):
        """Create a test client that sends multiple messages - UPDATED"""
        def run_client():
            try:
                client = MultiPeerChatClient()
                if client.connect() and client.authenticate(username):
                    print(f"✓ Test client {username} connected and authenticated")
                    
                    # Send test messages
                    for i in range(message_count):
                        message = f"Test message {i+1} from {username}"
                        if client.send_message(message):
                            self.messages_sent += 1
                            print(f"✓ {username} sent message {i+1}")
                        else:
                            print(f"✗ {username} failed to send message {i+1}")
                            self.errors += 1
                        
                        time.sleep(delay + random.uniform(0, 0.5))
                    
                    # Keep client alive for a bit
                    time.sleep(2)
                    client.disconnect()
                    print(f"✓ Test client {username} completed")
                else:
                    self.errors += 1
                    print(f"✗ Test client {username} failed to connect/authenticate")
            except Exception as e:
                self.errors += 1
                print(f"✗ Error in client {username}: {e}")
        
        thread = threading.Thread(target=run_client)
        return thread
    
    def run_load_test(self, client_count: int = 5, messages_per_client: int = 3):
        """Run load test with multiple clients - UPDATED"""
        print(f"Starting load test with {client_count} clients...")
        print("=" * 50)
        
        threads = []
        start_time = time.time()
        
        # Create and start clients
        for i in range(client_count):
            username = f"load_test_{i+1}"
            print(f"Starting client: {username}")
            
            thread = self.create_test_client(
                username=username,
                message_count=messages_per_client,
                delay=0.5
            )
            thread.start()
            threads.append(thread)
            
            # Stagger client startup
            time.sleep(0.5)  # Increased delay to avoid overwhelming the server
        
        # Wait for all clients to complete
        for thread in threads:
            thread.join(timeout=30)  # Timeout after 30 seconds
        
        end_time = time.time()
        duration = end_time - start_time
        
        print("\n" + "=" * 50)
        print("Load test completed:")
        print(f"  Clients: {client_count}")
        print(f"  Messages sent: {self.messages_sent}")
        print(f"  Errors: {self.errors}")
        print(f"  Duration: {duration:.2f} seconds")
        
        if duration > 0:
            print(f"  Messages per second: {self.messages_sent/duration:.2f}")
        else:
            print(f"  Messages per second: N/A")
        
        total_attempts = client_count * messages_per_client
        if total_attempts > 0:
            success_rate = (self.messages_sent / total_attempts) * 100
            print(f"  Success rate: {success_rate:.1f}%")
        else:
            print(f"  Success rate: N/A")
    
    def create_interactive_client(self, username: str):
        """Create and start an interactive client - UPDATED"""
        client = MultiPeerChatClient()
        
        def run_interactive():
            try:
                if client.connect() and client.authenticate(username):
                    client.running = True
                    client.start_receiving()
                    
                    # Simple interactive loop for testing
                    print(f"Interactive client {username} ready.")
                    while client.running and client.connected and client.socket is not None:
                        try:
                            # For testing, send periodic messages
                            time.sleep(5)
                            if client.connected and client.socket is not None:
                                msg = f"Auto message from {username} at {time.time()}"
                                if not client.send_message(msg):
                                    break
                        except KeyboardInterrupt:
                            break
                        except Exception as e:
                            print(f"Error in interactive client {username}: {e}")
                            break
                else:
                    print(f"Failed to start interactive client {username}")
            except Exception as e:
                print(f"Error in interactive client {username}: {e}")
            finally:
                client.disconnect()
        
        thread = threading.Thread(target=run_interactive, daemon=True)
        thread.start()
        
        self.clients.append(client)
        self.threads.append(thread)
        return client

    def run_simple_test(self, client_count: int = 2):
        """Run a simple test with basic functionality - NEW"""
        print("Running simple functionality test...")
        print("=" * 50)
        
        test_clients = []
        
        # Create and test clients
        for i in range(client_count):
            username = f"test_user_{i+1}"
            print(f"Testing client: {username}")
            
            client = MultiPeerChatClient()
            if client.connect() and client.authenticate(username):
                test_clients.append(client)
                print(f"✓ {username} - Connection successful")
            else:
                print(f"✗ {username} - Connection failed")
                self.errors += 1
        
        # Test message sending between clients
        if len(test_clients) >= 2:
            print("\nTesting message exchange...")
            sender = test_clients[0]
            if sender.send_message("Hello from test user 1!"):
                print("✓ Message sent successfully")
                self.messages_sent += 1
            else:
                print("✗ Failed to send message")
                self.errors += 1
        
        # Cleanup
        for client in test_clients:
            client.disconnect()
        
        print(f"\nSimple test completed: {len(test_clients)}/{client_count} clients connected")

def main():
    """Test function for multiple clients - UPDATED"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Client Manager for testing')
    parser.add_argument('--load-test', action='store_true', help='Run load test')
    parser.add_argument('--simple-test', action='store_true', help='Run simple functionality test')
    parser.add_argument('--clients', type=int, default=3, help='Number of clients for load test')
    parser.add_argument('--messages', type=int, default=2, help='Messages per client')
    
    args = parser.parse_args()
    
    manager = ClientManager()
    
    if args.load_test:
        manager.run_load_test(
            client_count=args.clients,
            messages_per_client=args.messages
        )
    elif args.simple_test:
        manager.run_simple_test(client_count=args.clients)
    else:
        print("Starting interactive client manager")
        print("Available commands:")
        print("  --load-test: Run load test")
        print("  --simple-test: Run simple functionality test")
        print("  --clients N: Number of clients (default: 3)")
        print("  --messages N: Messages per client (default: 2)")
        
        # Run simple test by default
        manager.run_simple_test(client_count=2)

if __name__ == "__main__":
    main()