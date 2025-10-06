"""
Unit tests for peer server - Cross-platform
"""
import unittest
import socket
import threading
import time
import os
import sys

# Cross-platform imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.servers.peer_server import PeerServer

class TestPeerServer(unittest.TestCase):
    """Test cases for peer server"""
    
    def setUp(self):
        """Set up test server"""
        self.server = PeerServer(
            peer_id='test_server',
            host='localhost',
            client_port=19999,
            peer_port=29999,
            neighbors=[]
        )
        self.server_thread = threading.Thread(target=self.server.start, daemon=True)
        self.server_thread.start()
        time.sleep(1)  # Give server time to start
    
    def tearDown(self):
        """Clean up after tests"""
        self.server.stop()
        time.sleep(1)
    
    def test_server_initialization(self):
        """Test that server initializes correctly"""
        self.assertEqual(self.server.peer_id, 'test_server')
        self.assertEqual(self.server.host, 'localhost')
        self.assertEqual(self.server.client_port, 19999)
    
    def test_client_connection(self):
        """Test client can connect to server"""
        try:
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('localhost', 19999))
            self.assertTrue(True)  # Connection successful
            client_socket.close()
        except Exception as e:
            self.fail(f"Client could not connect to server: {e}")

if __name__ == '__main__':
    unittest.main()