# Symmetric Multi-Peer Chat System Architecture

## System Overview

┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│ Peer 1 │ │ Peer 2 │ │ Peer 3 │
│ (peer1) │ │ (peer2) │ │ (peer3) │
│ │ │ │ │ │
│ Clients:8888│ │ Clients:8889│ │ Clients:8890│
│ Peers: 18888│ │ Peers: 18889│ │ Peers: 18890│
└──────┬──────┘ └──────┬──────┘ └──────┬──────┘
│ │ │
└──────────────────┼──────────────────┘
│
┌──────────────────┼──────────────────┐
│                  │                  │
┌──────┴──────┐ ┌──────┴──────┐ ┌──────┴──────┐
│ Client A │ │ Client B │ │ Client C │
└─────────────┘ └─────────────┘ └─────────────┘
Peer-to-Peer Connections
(Gossip Protocol)

## Component Architecture

### 1. Peer Servers

- **3 Equal Peers**: peer1, peer2, peer3
- **Each peer runs two services**:
  - Client service (ports 8888, 8889, 8890)
  - Peer service (ports 18888, 18889, 18890)
- **No single point of failure**

### 2. Communication Protocols

#### Client-Peer Protocol

- TCP sockets for reliable communication
- JSON message format
- Authentication and session management

#### Peer-Peer Protocol

- TCP connections between peers
- Gossip-based message propagation
- Heartbeat for health monitoring
- Anti-entropy for consistency

### 3. Message Flow

Client A → Peer1 → Gossip → Peer2, Peer3 → Clients B,C
↓
Message stored locally
↓
Anti-entropy syncs with other peers

### 4. Key Features

#### Fault Tolerance

- Clients automatically reconnect to available peers
- Message propagation continues if any peer fails
- No single point of failure

#### Scalability

- Easy to add more peer servers
- Load distribution across multiple peers
- Gossip protocol scales well

#### Consistency

- Vector clocks for causal ordering
- Eventual consistency model
- Duplicate detection and prevention

## Technical Specifications

### Port Configuration

Peer1: Clients=8888, Peers=18888
Peer2: Clients=8889, Peers=18889
Peer3: Clients=8890, Peers=18890

### Message Types

- CHAT: Regular chat messages
- JOIN: User joining notification
- LEAVE: User leaving notification
- HEARTBEAT: Peer health monitoring
- SYNC: Anti-entropy synchronization

### Cross-Platform Support

- ✅ Windows 10/11
- ✅ Linux (Ubuntu, Kali, etc.)
- ✅ macOS
- Pure Python implementation
- No external dependencies
