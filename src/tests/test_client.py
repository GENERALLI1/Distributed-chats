"""
Unit tests for client - Cross-platform
"""
import unittest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.clients.client import MultiPeerChatClient

class TestChatClient(unittest.TestCase):
    """Test cases for chat client"""
    
    def setUp(self):
        self.client = MultiPeerChatClient()
    
    def test_client_initialization(self):
        """Test client initializes correctly"""
        self.assertIsNotNone(self.client.config)
        self.assertIsNotNone(self.client.available_peers)
        self.assertFalse(self.client.connected)
        self.assertIsNone(self.client.username)

if __name__ == '__main__':
    unittest.main()