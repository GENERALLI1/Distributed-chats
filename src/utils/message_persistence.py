"""
Message persistence utilities - Cross-platform
"""
import json
import os
import time
from typing import Dict, List
import threading

class MessageStore:
    """
    Stores and manages chat messages with cross-platform file paths
    """
    
    def __init__(self, storage_file: str = "messages.log"):
        # Cross-platform path handling
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(current_dir))
        self.storage_path = os.path.join(project_root, storage_file)
        
        self.messages: List[Dict] = []
        self.lock = threading.Lock()
        self.load_messages()
    
    def save_message(self, message: Dict):
        """Save a message to storage"""
        with self.lock:
            self.messages.append(message)
            
            try:
                with open(self.storage_path, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(message) + '\n')
            except Exception as e:
                print(f"Error saving message: {e}")
    
    def load_messages(self):
        """Load messages from storage"""
        if not os.path.exists(self.storage_path):
            return
        
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        message = json.loads(line.strip())
                        self.messages.append(message)
                    except json.JSONDecodeError:
                        continue  # Skip invalid lines
        except Exception as e:
            print(f"Error loading messages: {e}")
    
    def get_recent_messages(self, count: int = 50) -> List[Dict]:
        """Get recent messages"""
        with self.lock:
            return self.messages[-count:] if self.messages else []
    
    def clear_messages(self):
        """Clear all messages"""
        with self.lock:
            self.messages = []
            try:
                if os.path.exists(self.storage_path):
                    os.remove(self.storage_path)
            except Exception as e:
                print(f"Error clearing messages: {e}")