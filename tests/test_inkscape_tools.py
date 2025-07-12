"""
Tests for the Inkscape tools functionality.
"""

import pytest
import asyncio
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock
import sys

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src" / "server"))

from inkscape_tools import InkscapeTools


class TestInkscapeTools:
    """Test cases for InkscapeTools class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            yield Path(tmp_dir)
    
    @pytest.fixture
    def inkscape_tools(self, temp_dir):
        """Create an InkscapeTools instance for testing."""
        return InkscapeTools("/usr/bin/inkscape", temp_dir)
    
    def test_init(self, temp_dir):
        """Test InkscapeTools initialization."""
        tools = InkscapeTools("/usr/bin/inkscape", temp_dir)
        
        assert tools.inkscape_path == "/usr/bin/inkscape"
        assert tools.working_directory == temp_dir
        assert temp_dir.exists()
    
    @pytest.mark.asyncio
    async def test_convert_png_to_svg_success(self, inkscape_tools, temp_dir):
        """Test successful PNG to SVG conversion."""
        # Create a mock input file
        input_file = temp_dir / "test.png"
        input_file.write_bytes(b"fake png data")
        
        output_file = temp_dir / "test_converted.svg"
        
        # Mock the subprocess call
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (b"", b"")
            mock_process.returncode = 0
            mock_subprocess.return_value = mock_process
            
            # Create the output file to simulate successful conversion
            output_file.write_text("<svg>test</svg>")
            
            result = await inkscape_tools._convert_png_to_svg(
                str(input_file), str(output_file), "brightness", None
            )
            
            assert result["success"] is True
            assert result["input_path"] == str(input_file)
            assert result["output_path"] == str(output_file)
            assert result["trace_mode"] == "brightness"
    
    @pytest.mark.asyncio
    async def test_convert_png_to_svg_file_not_found(self, inkscape_tools):
        """Test PNG to SVG conversion with missing input file."""
        result = await inkscape_tools._convert_png_to_svg(
            "/nonexistent/file.png", None, "brightness", None
        )
        
        assert result["success"] is False
        assert "not found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_convert_png_to_svg_invalid_format(self, inkscape_tools, temp_dir):
        """Test PNG to SVG conversion with invalid file format."""
        # Create a file with unsupported extension
        input_file = temp_dir / "test.txt"
        input_file.write_text("not an image")
        
        result = await inkscape_tools._convert_png_to_svg(
            str(input_file), None, "brightness", None
        )
        
        assert result["success"] is False
        assert "Unsupported input format" in result["error"]
    
    @pytest.mark.asyncio
    async def test_create_text_svg_success(self, inkscape_tools, temp_dir):
        """Test successful text SVG creation."""
        result = await inkscape_tools._create_text_svg(
            "Hello World", None, 24, "Arial", "#000000", 400, 100, None
        )
        
        assert result["success"] is True
        assert result["text"] == "Hello World"
        assert result["font_size"] == 24
        assert result["font_family"] == "Arial"
        assert result["color"] == "#000000"
        
        # Check that the file was created
        output_path = Path(result["output_path"])
        assert output_path.exists()
        
        # Check SVG content
        content = output_path.read_text()
        assert "Hello World" in content
        assert 'font-family="Arial"' in content
        assert 'font-size="24"' in content
    
    @pytest.mark.asyncio
    async def test_create_text_svg_custom_output_path(self, inkscape_tools, temp_dir):
        """Test text SVG creation with custom output path."""
        output_path = temp_dir / "custom_text.svg"
        
        result = await inkscape_tools._create_text_svg(
            "Custom Text", str(output_path), 32, "Times", "#FF0000", 500, 200, None
        )
        
        assert result["success"] is True
        assert result["output_path"] == str(output_path)
        assert output_path.exists()
    
    @pytest.mark.asyncio
    async def test_resize_svg_success(self, inkscape_tools, temp_dir):
        """Test successful SVG resizing."""
        # Create a mock SVG file
        input_file = temp_dir / "test.svg"
        input_file.write_text('<svg width="100" height="100"><rect/></svg>')
        
        output_file = temp_dir / "test_resized.svg"
        
        # Mock the subprocess call
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (b"", b"")
            mock_process.returncode = 0
            mock_subprocess.return_value = mock_process
            
            # Create the output file to simulate successful resize
            output_file.write_text('<svg width="200" height="200"><rect/></svg>')
            
            result = await inkscape_tools._resize_svg(
                str(input_file), 200, 200, str(output_file), True, None
            )
            
            assert result["success"] is True
            assert result["new_dimensions"]["width"] == 200
            assert result["new_dimensions"]["height"] == 200
            assert result["maintain_aspect"] is True
    
    @pytest.mark.asyncio
    async def test_get_svg_info_success(self, inkscape_tools, temp_dir):
        """Test successful SVG info extraction."""
        # Create a mock SVG file
        svg_content = '''<?xml version="1.0"?>
<svg width="100" height="200" viewBox="0 0 100 200" xmlns="http://www.w3.org/2000/svg">
    <rect x="10" y="10" width="80" height="180"/>
    <circle cx="50" cy="100" r="30"/>
</svg>'''
        input_file = temp_dir / "test.svg"
        input_file.write_text(svg_content)
        
        result = await inkscape_tools._get_svg_info(str(input_file), None)
        
        assert result["success"] is True
        assert result["dimensions"]["width"] == "100"
        assert result["dimensions"]["height"] == "200"
        assert result["dimensions"]["viewbox"] == "0 0 100 200"
        assert result["elements_count"] > 0  # Should have multiple elements
    
    @pytest.mark.asyncio
    async def test_get_svg_info_invalid_svg(self, inkscape_tools, temp_dir):
        """Test SVG info extraction with invalid SVG."""
        # Create an invalid SVG file
        input_file = temp_dir / "invalid.svg"
        input_file.write_text("not valid xml")
        
        result = await inkscape_tools._get_svg_info(str(input_file), None)
        
        assert result["success"] is False
        assert "Invalid SVG file" in result["error"]
    
    @pytest.mark.asyncio
    async def test_optimize_svg_success(self, inkscape_tools, temp_dir):
        """Test successful SVG optimization."""
        # Create a mock SVG file
        input_file = temp_dir / "test.svg"
        input_file.write_text('<svg><rect/></svg>')
        
        output_file = temp_dir / "test_optimized.svg"
        
        # Mock the subprocess call
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (b"", b"")
            mock_process.returncode = 0
            mock_subprocess.return_value = mock_process
            
            # Create the output file to simulate successful optimization
            output_file.write_text('<svg><rect/></svg>')  # Smaller file
            
            result = await inkscape_tools._optimize_svg(
                str(input_file), str(output_file), True, True, None
            )
            
            assert result["success"] is True
            assert "original_size" in result
            assert "optimized_size" in result
            assert "reduction_percent" in result
    
    @pytest.mark.asyncio
    async def test_subprocess_failure(self, inkscape_tools, temp_dir):
        """Test handling of subprocess failures."""
        # Create a mock input file
        input_file = temp_dir / "test.png"
        input_file.write_bytes(b"fake png data")
        
        # Mock a failing subprocess call
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = AsyncMock()
            mock_process.communicate.return_value = (b"", b"Inkscape error")
            mock_process.returncode = 1
            mock_subprocess.return_value = mock_process
            
            result = await inkscape_tools._convert_png_to_svg(
                str(input_file), None, "brightness", None
            )
            
            assert result["success"] is False
            assert "Inkscape conversion failed" in result["error"]
