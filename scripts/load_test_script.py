#!/usr/bin/env python3
"""
Load testing script for distributed chat system - Cross-platform
"""
import os
import sys
import time
import argparse

def main():
    """Main load testing function"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    src_dir = os.path.join(project_root, 'src')
    
    sys.path.insert(0, src_dir)
    
    from tests.load_test import AdvancedLoadTester
    from clients.client_manager import ClientManager
    
    parser = argparse.ArgumentParser(description='Load testing for distributed chat')
    parser.add_argument('--clients', type=int, default=5, help='Number of clients')
    parser.add_argument('--duration', type=int, default=30, help='Test duration in seconds')
    parser.add_argument('--messages', type=int, default=10, help='Messages per client (for simple test)')
    parser.add_argument('--advanced', action='store_true', help='Use advanced load tester')
    parser.add_argument('--simple', action='store_true', help='Use simple load tester')
    
    args = parser.parse_args()
    
    print("Distributed Chat System - Load Testing")
    print("=" * 50)
    
    if args.advanced:
        print("Running advanced load test...")
        tester = AdvancedLoadTester()
        tester.run_comprehensive_test(
            client_count=args.clients,
            duration=args.duration
        )
    else:
        print("Running simple load test...")
        manager = ClientManager()
        manager.run_load_test(
            client_count=args.clients,
            messages_per_client=args.messages
        )

if __name__ == "__main__":
    main()