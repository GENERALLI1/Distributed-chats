"""
Tests for duplicate detection - Cross-platform
"""
import unittest
import time
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from src.utils.duplicate_detector import DuplicateDetector

class TestDuplicateDetector(unittest.TestCase):
    """Test cases for duplicate detection"""
    
    def setUp(self):
        self.detector = DuplicateDetector(window_size=5)
    
    def test_duplicate_detection(self):
        """Test basic duplicate detection"""
        message_id = 'test_msg_123'
        
        # First time should not be duplicate
        self.assertFalse(self.detector.is_duplicate(message_id))
        
        # Mark as seen
        self.detector.mark_seen(message_id)
        
        # Second time should be duplicate
        self.assertTrue(self.detector.is_duplicate(message_id))
    
    def test_window_size_limit(self):
        """Test that window size limit works"""
        # Add more messages than window size
        for i in range(10):
            self.detector.mark_seen(f'msg_{i}')
        
        # Should only remember the most recent ones (window_size=5)
        stats = self.detector.get_stats()
        self.assertEqual(stats['total_tracked'], 5)

if __name__ == '__main__':
    unittest.main()