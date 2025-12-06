"""
Setup script for algo-trading-backend package
"""
from setuptools import setup, find_packages
from pathlib import Path

# Read requirements
requirements_path = Path(__file__).parent / "requirements.txt"
with open(requirements_path) as f:
    requirements = [
        line.strip() 
        for line in f 
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="algo-trading-backend",
    version="1.0.0",
    description="Algorithmic Trading Platform - Backend Services",
    author="Ashwin",
    python_requires=">=3.10",
    packages=find_packages(exclude=["tests", "tests.*"]),
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "algo-api=api.main:main",
        ],
    },
)