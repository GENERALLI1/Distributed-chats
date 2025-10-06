"""
GUI client for distributed chat system - Cross-platform
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import os
import sys

# Cross-platform imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, parent_dir)

from .client import MultiPeerChatClient

class ChatGUI:
    """Graphical user interface for the chat client - Cross-platform"""
    
    def __init__(self):
        self.client = MultiPeerChatClient()
        self.root = tk.Tk()
        self.setup_gui()
    
    def setup_gui(self):
        """Setup the GUI components"""
        self.root.title("Distributed Multi-Peer Chat System")
        self.root.geometry("700x550")
        
        # Connection frame
        conn_frame = ttk.Frame(self.root, padding="10")
        conn_frame.pack(fill=tk.X)
        
        ttk.Label(conn_frame, text="Username:").grid(row=0, column=0, padx=5, pady=5)
        self.username_entry = ttk.Entry(conn_frame, width=15)
        self.username_entry.grid(row=0, column=1, padx=5, pady=5)
        self.username_entry.bind('<Return>', lambda e: self.connect())
        
        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self.connect)
        self.connect_btn.grid(row=0, column=2, padx=5, pady=5)
        
        self.status_label = ttk.Label(conn_frame, text="Disconnected", foreground="red")
        self.status_label.grid(row=0, column=3, padx=10, pady=5)
        
        # Peer info frame
        peer_frame = ttk.Frame(self.root, padding="10")
        peer_frame.pack(fill=tk.X)
        
        self.peer_label = ttk.Label(peer_frame, text="Not connected", foreground="gray")
        self.peer_label.pack()
        
        # Chat display
        chat_frame = ttk.Frame(self.root)
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.chat_display = scrolledtext.ScrolledText(
            chat_frame, wrap=tk.WORD, width=80, height=25, state=tk.DISABLED
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)
        
        # Message input
        input_frame = ttk.Frame(self.root, padding="10")
        input_frame.pack(fill=tk.X)
        
        self.message_entry = ttk.Entry(input_frame)
        self.message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.message_entry.bind('<Return>', self.send_message)
        
        self.send_btn = ttk.Button(input_frame, text="Send", command=self.send_message)
        self.send_btn.pack(side=tk.RIGHT)
        
        # Disable message input initially
        self.message_entry.config(state=tk.DISABLED)
        self.send_btn.config(state=tk.DISABLED)
        
        # Start message checking thread
        self.setup_message_checker()
    
    def setup_message_checker(self):
        """Setup thread to check for incoming messages"""
        def check_messages():
            while True:
                # We'll use the client's receive thread for actual message handling
                # This thread just ensures the GUI stays responsive
                time.sleep(0.1)
        
        thread = threading.Thread(target=check_messages, daemon=True)
        thread.start()
    
    def connect(self):
        """Connect to chat server"""
        username = self.username_entry.get().strip()
        if not username:
            messagebox.showerror("Error", "Please enter a username")
            return
        
        def connect_thread():
            self.connect_btn.config(state=tk.DISABLED)
            self.status_label.config(text="Connecting...", foreground="orange")
            
            if self.client.connect() and self.client.authenticate(username):
                self.client.running = True
                self.client.start_receiving()
                
                # Update GUI in main thread
                self.root.after(0, self.on_connected)
            else:
                self.root.after(0, self.on_connection_failed)
        
        threading.Thread(target=connect_thread, daemon=True).start()
    
    def on_connected(self):
        """Called when successfully connected"""
        self.status_label.config(text="Connected", foreground="green")
        self.username_entry.config(state=tk.DISABLED)
        self.message_entry.config(state=tk.NORMAL)
        self.send_btn.config(state=tk.NORMAL)
        self.message_entry.focus()
        
        self.peer_label.config(text=f"Connected to: {self.client.current_peer_id}")
        
        self.display_message("System", "Connected to chat server!")
        self.display_message("System", f"Joined as {self.client.username}")
    
    def on_connection_failed(self):
        """Called when connection fails"""
        self.status_label.config(text="Disconnected", foreground="red")
        self.connect_btn.config(state=tk.NORMAL)
        messagebox.showerror("Connection Error", "Failed to connect to any peer server")
    
    def send_message(self, event=None):
        """Send chat message"""
        message = self.message_entry.get().strip()
        if message and self.client.connected:
            if self.client.send_message(message):
                self.display_message("You", message)
                self.message_entry.delete(0, tk.END)
    
    def display_message(self, username: str, message: str):
        """Display message in chat window"""
        self.chat_display.config(state=tk.NORMAL)
        
        # Color coding
        if username == "You":
            self.chat_display.insert(tk.END, f"[{username}]: {message}\n", "you")
        elif username == "System":
            self.chat_display.insert(tk.END, f"[{username}]: {message}\n", "system")
        else:
            self.chat_display.insert(tk.END, f"[{username}]: {message}\n")
        
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.see(tk.END)
    
    def start(self):
        """Start the GUI application"""
        # Configure tags for colored text
        self.chat_display.tag_config("you", foreground="blue")
        self.chat_display.tag_config("system", foreground="green")
        
        self.root.mainloop()

def main():
    """Main function to start GUI client"""
    gui = ChatGUI()
    gui.start()

if __name__ == "__main__":
    main()