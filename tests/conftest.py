"""
Pytest configuration and shared fixtures.
"""

import pytest
import asyncio
import tempfile
from pathlib import Path


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace directory for testing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        workspace = Path(tmp_dir)
        
        # Create basic directory structure
        (workspace / "input").mkdir()
        (workspace / "output").mkdir()
        (workspace / "temp").mkdir()
        
        yield workspace


@pytest.fixture
def sample_png_file(temp_workspace):
    """Create a sample PNG file for testing."""
    png_file = temp_workspace / "input" / "sample.png"
    # Create a minimal PNG file (just placeholder bytes)
    png_file.write_bytes(b'\x89PNG\r\n\x1a\n' + b'\x00' * 100)
    return png_file


@pytest.fixture
def sample_svg_file(temp_workspace):
    """Create a sample SVG file for testing."""
    svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg width="100" height="100" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
    <rect x="10" y="10" width="80" height="80" fill="blue" stroke="black" stroke-width="2"/>
    <circle cx="50" cy="50" r="20" fill="red"/>
    <text x="50" y="90" text-anchor="middle" font-family="Arial" font-size="12">Test</text>
</svg>'''
    
    svg_file = temp_workspace / "input" / "sample.svg"
    svg_file.write_text(svg_content)
    return svg_file


@pytest.fixture
def mock_inkscape_path():
    """Provide a mock Inkscape executable path."""
    return "/usr/bin/inkscape"
