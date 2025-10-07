"""
Load testing for the distributed chat system - Cross-platform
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

from src.clients.client_manager import ClientManager

class AdvancedLoadTester:
    """Advanced load testing utility"""
    
    def __init__(self):
        self.manager = ClientManager()
        self.results = {
            'total_messages': 0,
            'successful_messages': 0,
            'failed_messages': 0,
            'start_time': 0.0,
            'end_time': 0.0
        }
    
    def run_comprehensive_test(self, client_count: int = 10, duration: int = 60):
        """Run comprehensive load test"""
        print(f"Starting comprehensive load test with {client_count} clients for {duration} seconds")
        print("=" * 60)
        
        self.results['start_time'] = time.time()
        self.results['end_time'] = self.results['start_time'] + duration
        
        # Create client threads
        threads = []
        for i in range(client_count):
            thread = threading.Thread(
                target=self._client_worker,
                args=(f"load_user_{i}", duration),
                daemon=True
            )
            threads.append(thread)
            thread.start()
            time.sleep(0.1)  # Stagger startup
        
        # Wait for test duration
        time.sleep(duration)
        
        # Calculate results
        self.results['end_time'] = time.time()
        actual_duration = self.results['end_time'] - self.results['start_time']
        
        print("\n" + "=" * 60)
        print("Load Test Results:")
        print(f"  Clients: {client_count}")
        print(f"  Duration: {actual_duration:.2f} seconds")
        print(f"  Total Messages: {self.results['total_messages']}")
        print(f"  Successful: {self.results['successful_messages']}")
        print(f"  Failed: {self.results['failed_messages']}")
        
        if self.results['total_messages'] > 0:
            success_rate = (self.results['successful_messages'] / self.results['total_messages']) * 100
            messages_per_second = self.results['total_messages'] / actual_duration
            print(f"  Success Rate: {success_rate:.1f}%")
            print(f"  Messages/Second: {messages_per_second:.2f}")
    
    def _client_worker(self, username: str, duration: int):
        """Worker function for each test client"""
        from src.clients.client import MultiPeerChatClient
        
        client = MultiPeerChatClient()
        start_time = time.time()
        
        try:
            if client.connect() and client.authenticate(username):
                client.running = True
                client.start_receiving()
                
                # Send messages for the test duration
                while time.time() - start_time < duration and client.connected:
                    message = f"Test message from {username} at {time.time()}"
                    if client.send_message(message):
                        self.results['total_messages'] += 1
                        self.results['successful_messages'] += 1
                    else:
                        self.results['total_messages'] += 1
                        self.results['failed_messages'] += 1
                    
                    # Random delay between messages
                    time.sleep(random.uniform(0.5, 2.0))
                
                client.disconnect()
            else:
                self.results['failed_messages'] += 1
                
        except Exception as e:
            print(f"Error in client {username}: {e}")
            self.results['failed_messages'] += 1

def main():
    """Run load test"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run load tests')
    parser.add_argument('--clients', type=int, default=5, help='Number of clients')
    parser.add_argument('--duration', type=int, default=30, help='Test duration in seconds')
    parser.add_argument('--simple', action='store_true', help='Run simple load test')
    
    args = parser.parse_args()
    
    if args.simple:
        # Use the simple load test from client_manager
        manager = ClientManager()
        manager.run_load_test(
            client_count=args.clients,
            messages_per_client=args.duration // 2  # Approximate
        )
    else:
        # Use advanced load tester
        tester = AdvancedLoadTester()
        tester.run_comprehensive_test(
            client_count=args.clients,
            duration=args.duration
        )

if __name__ == "__main__":
    main()