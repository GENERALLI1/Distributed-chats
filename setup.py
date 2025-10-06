"""
Setup script for Distributed Chat System - Cross-platform
"""
from setuptools import setup, find_packages
import os

def read_readme():
    """Read the README.md file for long description"""
    with open('README.md', 'r', encoding='utf-8') as f:
        return f.read()

setup(
    name="distributed-chat-system",
    version="1.0.0",
    description="A symmetric multi-peer distributed chat system for educational purposes",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        # No external dependencies - uses only Python standard library
    ],
    python_requires=">=3.8",
    author="Distributed Systems Team",
    author_email="team@university.edu",
    url="https://github.com/your-team/distributed-chat-system",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Education",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Education",
        "Topic :: Communications :: Chat",
        "Topic :: System :: Distributed Computing",
    ],
    keywords="distributed-systems chat p2p peer-to-peer education",
    project_urls={
        "Source": "https://github.com/your-team/distributed-chat-system",
        "Bug Reports": "https://github.com/your-team/distributed-chat-system/issues",
    },
    entry_points={
        'console_scripts': [
            'chat-server=src.servers.peer_server:main',
            'chat-client=src.clients.client:main',
            'chat-gui=src.clients.gui_client:main',
            'chat-test=src.tests.load_test:main',
        ],
    },
    package_data={
        '': ['*.json', '*.md'],
    },
    include_package_data=True,
)