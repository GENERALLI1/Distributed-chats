#!/usr/bin/env python3
"""
Cross-platform client starter
"""
import os
import sys

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    src_dir = os.path.join(project_root, 'src')
    
    # Add to Python path
    sys.path.insert(0, src_dir)
    
    from clients.client import MultiPeerChatClient
    
    client = MultiPeerChatClient()
    client.start()

if __name__ == "__main__":
    main()