"""
Tests for gossip protocol - Cross-platform
"""
import unittest
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.servers.gossip_protocol import GossipProtocol

class MockServer:
    """Mock server for testing"""
    def __init__(self):
        self.peer_id = 'test_peer'
        self.peer_connections = {}

class TestGossipProtocol(unittest.TestCase):
    """Test cases for gossip protocol"""
    
    def setUp(self):
        self.server = MockServer()
        self.gossip = GossipProtocol(self.server)
    
    def test_gossip_initialization(self):
        """Test gossip protocol initializes correctly"""
        self.assertEqual(self.gossip.server, self.server)
        self.assertEqual(self.gossip.anti_entropy_interval, 30)
    
    def test_add_message_digest(self):
        """Test adding message digests"""
        self.gossip.add_message_digest('msg1')
        self.gossip.add_message_digest('msg2')
        
        # Check that digests are stored
        self.assertIn('msg1', self.gossip.message_digests)
        self.assertIn('msg2', self.gossip.message_digests)

if __name__ == '__main__':
    unittest.main()