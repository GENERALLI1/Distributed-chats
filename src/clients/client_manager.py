"""
Client manager for testing - Cross-platform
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
        """Create a test client that sends multiple messages"""
        def run_client():
            try:
                client = MultiPeerChatClient()
                if client.connect() and client.authenticate(username):
                    # Send test messages
                    for i in range(message_count):
                        message = f"Test message {i+1} from {username}"
                        if client.send_message(message):
                            self.messages_sent += 1
                        time.sleep(delay + random.uniform(0, 0.5))
                    
                    # Keep client alive for a bit
                    time.sleep(2)
                    client.disconnect()
                else:
                    self.errors += 1
            except Exception as e:
                self.errors += 1
                print(f"Error in client {username}: {e}")
        
        thread = threading.Thread(target=run_client)
        return thread
    
    def run_load_test(self, client_count: int = 5, messages_per_client: int = 3):
        """Run load test with multiple clients"""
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
            time.sleep(0.2)
        
        # Wait for all clients to complete
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        duration = end_time - start_time
        
        print("\n" + "=" * 50)
        print("Load test completed:")
        print(f"  Clients: {client_count}")
        print(f"  Messages sent: {self.messages_sent}")
        print(f"  Errors: {self.errors}")
        print(f"  Duration: {duration:.2f} seconds")
        print(f"  Messages per second: {self.messages_sent/duration:.2f}")
        
        success_rate = (self.messages_sent / (client_count * messages_per_client)) * 100
        print(f"  Success rate: {success_rate:.1f}%")
    
    def create_interactive_client(self, username: str):
        """Create and start an interactive client"""
        client = MultiPeerChatClient()
        
        def run_interactive():
            client.start()
        
        thread = threading.Thread(target=run_interactive, daemon=True)
        thread.start()
        
        self.clients.append(client)
        self.threads.append(thread)
        return client

def main():
    """Test function for multiple clients"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Client Manager for testing')
    parser.add_argument('--load-test', action='store_true', help='Run load test')
    parser.add_argument('--clients', type=int, default=3, help='Number of clients for load test')
    parser.add_argument('--messages', type=int, default=2, help='Messages per client')
    
    args = parser.parse_args()
    
    manager = ClientManager()
    
    if args.load_test:
        manager.run_load_test(
            client_count=args.clients,
            messages_per_client=args.messages
        )
    else:
        print("Starting interactive client manager")
        print("Create clients with create_interactive_client() method")
        
        # Example: Start a few test clients
        for i in range(2):
            manager.create_interactive_client(f"test_user_{i+1}")
        
        # Keep manager running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nStopping clients...")
            for client in manager.clients:
                client.disconnect()

if __name__ == "__main__":
    main()