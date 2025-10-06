#!/usr/bin/env python3
"""
Cross-platform script to start all peer servers
Works on Windows, Linux, and macOS
"""
import os
import sys
import subprocess
import time
import signal

def main():
    """Start all peer servers"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    src_dir = os.path.join(project_root, 'src')
    
    # Add src to Python path
    sys.path.insert(0, src_dir)
    
    from common.config import Config
    
    config = Config()
    peer_config = config.load_peer_config()
    
    processes = []
    
    print("Starting Distributed Peer Chat Servers...")
    print("=" * 50)
    
    try:
        # Start each peer server
        for peer in peer_config['peers']:
            print(f"Starting {peer['id']} on port {peer['client_port']}...")
            
            process = subprocess.Popen([
                sys.executable, 
                '-m', 'src.servers.peer_server',
                '--peer-id', peer['id'],
                '--client-port', str(peer['client_port']),
                '--peer-port', str(peer['peer_port'])
            ], cwd=project_root)
            
            processes.append(process)
            time.sleep(2)  # Stagger startup
        
        print("\nAll peer servers started!")
        print("Peers running:")
        for peer in peer_config['peers']:
            print(f"  {peer['id']}: clients={peer['client_port']}, peers={peer['peer_port']}")
        print("\nPress Ctrl+C to stop all servers")
        
        # Wait for Ctrl+C
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down all peer servers...")
        for process in processes:
            process.terminate()
        
        # Wait for processes to end
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        
        print("All servers stopped.")

if __name__ == "__main__":
    main()