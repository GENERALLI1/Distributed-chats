"""
Configuration management - Cross-platform
"""
import json
import os
from typing import Dict, Any, List

class Config:
    """Cross-platform configuration manager"""
    
    def __init__(self):
        # Get project root using cross-platform method
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.base_dir = os.path.dirname(os.path.dirname(current_dir))
        self.config_dir = os.path.join(self.base_dir, 'config')
        
    def _get_full_path(self, filename: str) -> str:
        """Get full path to config file using os.path.join"""
        return os.path.join(self.config_dir, filename)
    
    def load_peer_config(self) -> Dict[str, Any]:
        """Load peer configuration"""
        config_path = self._get_full_path('peers.json')
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return self._get_default_peer_config()
        except Exception as e:
            print(f"Error loading peer config: {e}")
            return self._get_default_peer_config()
    
    def load_client_config(self) -> Dict[str, Any]:
        """Load client configuration"""
        config_path = self._get_full_path('client_config.json')
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return self._get_default_client_config()
        except Exception as e:
            print(f"Error loading client config: {e}")
            return self._get_default_client_config()
    
    def _get_default_peer_config(self) -> Dict[str, Any]:
        """Default peer configuration"""
        return {
            "peers": [
                {
                    "id": "peer1",
                    "host": "localhost",
                    "client_port": 8888,
                    "peer_port": 18888,
                    "neighbors": ["peer2", "peer3"]
                },
                {
                    "id": "peer2",
                    "host": "localhost", 
                    "client_port": 8889,
                    "peer_port": 18889,
                    "neighbors": ["peer1", "peer3"]
                },
                {
                    "id": "peer3",
                    "host": "localhost",
                    "client_port": 8890,
                    "peer_port": 18890,
                    "neighbors": ["peer1", "peer2"]
                }
            ],
            "gossip_factor": 2,
            "message_ttl": 10,
            "heartbeat_interval": 5
        }
    
    def _get_default_client_config(self) -> Dict[str, Any]:
        """Default client configuration"""
        return {
            "available_peers": [
                {"host": "localhost", "port": 8888, "id": "peer1"},
                {"host": "localhost", "port": 8889, "id": "peer2"},
                {"host": "localhost", "port": 8890, "id": "peer3"}
            ],
            "reconnect_attempts": 3,
            "reconnect_delay": 2,
            "load_balancing": "round_robin"
        }
    
    def get_peer_by_id(self, peer_id: str) -> Dict[str, Any]:
        """Get specific peer configuration"""
        config = self.load_peer_config()
        for peer in config['peers']:
            if peer['id'] == peer_id:
                return peer
        return {}