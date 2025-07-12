"""
Tests for the Inkscape detector utility.
"""

import pytest
import platform
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys
import os

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src" / "server"))

from utils.inkscape_detector import InkscapeDetector


class TestInkscapeDetector:
    """Test cases for InkscapeDetector class."""
    
    def test_init(self):
        """Test detector initialization."""
        detector = InkscapeDetector()
        assert detector.system == platform.system().lower()
    
    @patch('shutil.which')
    @patch.object(InkscapeDetector, '_verify_inkscape')
    def test_find_inkscape_in_path(self, mock_verify, mock_which):
        """Test finding Inkscape in PATH."""
        mock_which.return_value = "/usr/bin/inkscape"
        mock_verify.return_value = True
        
        detector = InkscapeDetector()
        result = detector.find_inkscape()
        
        assert result == "/usr/bin/inkscape"
        mock_which.assert_called_once_with('inkscape')
        mock_verify.assert_called_once_with("/usr/bin/inkscape")
    
    @patch('shutil.which')
    @patch.object(InkscapeDetector, '_verify_inkscape')
    @patch.object(InkscapeDetector, '_get_platform_search_paths')
    def test_find_inkscape_in_search_paths(self, mock_search_paths, mock_verify, mock_which):
        """Test finding Inkscape in platform-specific search paths."""
        mock_which.return_value = None  # Not in PATH
        mock_search_paths.return_value = [Path("/opt/inkscape/bin/inkscape")]
        mock_verify.side_effect = lambda path: path == "/opt/inkscape/bin/inkscape"
        
        # Mock Path.exists()
        with patch.object(Path, 'exists', return_value=True):
            detector = InkscapeDetector()
            result = detector.find_inkscape()
            
            assert result == "/opt/inkscape/bin/inkscape"
    
    @patch('shutil.which')
    @patch.object(InkscapeDetector, '_get_platform_search_paths')
    def test_find_inkscape_not_found(self, mock_search_paths, mock_which):
        """Test behavior when Inkscape is not found."""
        mock_which.return_value = None
        mock_search_paths.return_value = []
        
        detector = InkscapeDetector()
        
        with pytest.raises(FileNotFoundError) as exc_info:
            detector.find_inkscape()
        
        assert "Inkscape not found" in str(exc_info.value)
    
    def test_get_platform_search_paths_windows(self):
        """Test Windows-specific search paths."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'windows')):
            detector = InkscapeDetector()
            paths = detector._get_platform_search_paths()
            
            # Should contain Windows-specific paths
            path_strings = [str(p) for p in paths]
            assert any("Program Files" in path for path in path_strings)
            assert any("inkscape.exe" in path for path in path_strings)
    
    def test_get_platform_search_paths_macos(self):
        """Test macOS-specific search paths."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'darwin')):
            detector = InkscapeDetector()
            paths = detector._get_platform_search_paths()
            
            # Should contain macOS-specific paths
            path_strings = [str(p) for p in paths]
            assert any("Applications/Inkscape.app" in path for path in path_strings)
            assert any("/usr/local/bin" in path for path in path_strings)
    
    def test_get_platform_search_paths_linux(self):
        """Test Linux-specific search paths."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'linux')):
            detector = InkscapeDetector()
            paths = detector._get_platform_search_paths()
            
            # Should contain Linux-specific paths
            path_strings = [str(p) for p in paths]
            assert any("/usr/bin/inkscape" in path for path in path_strings)
            assert any("/snap/bin/inkscape" in path for path in path_strings)
    
    @patch('subprocess.run')
    def test_verify_inkscape_success(self, mock_run):
        """Test successful Inkscape verification."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Inkscape 1.0 (4035a4fb49, 2020-05-01)"
        mock_run.return_value = mock_result
        
        detector = InkscapeDetector()
        result = detector._verify_inkscape("/usr/bin/inkscape")
        
        assert result is True
        mock_run.assert_called_once()
    
    @patch('subprocess.run')
    def test_verify_inkscape_failure(self, mock_run):
        """Test failed Inkscape verification."""
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result
        
        detector = InkscapeDetector()
        result = detector._verify_inkscape("/usr/bin/inkscape")
        
        assert result is False
    
    @patch('subprocess.run')
    def test_verify_inkscape_exception(self, mock_run):
        """Test Inkscape verification with exception."""
        mock_run.side_effect = FileNotFoundError()
        
        detector = InkscapeDetector()
        result = detector._verify_inkscape("/usr/bin/inkscape")
        
        assert result is False
    
    def test_get_installation_help_windows(self):
        """Test Windows installation help message."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'windows')):
            detector = InkscapeDetector()
            help_msg = detector._get_installation_help()
            
            assert "Windows:" in help_msg
            assert "choco install inkscape" in help_msg
            assert "winget install" in help_msg
    
    def test_get_installation_help_macos(self):
        """Test macOS installation help message."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'darwin')):
            detector = InkscapeDetector()
            help_msg = detector._get_installation_help()
            
            assert "macOS:" in help_msg
            assert "brew install inkscape" in help_msg
    
    def test_get_installation_help_linux(self):
        """Test Linux installation help message."""
        with patch.object(InkscapeDetector, '__init__', lambda x: setattr(x, 'system', 'linux')):
            detector = InkscapeDetector()
            help_msg = detector._get_installation_help()
            
            assert "Linux:" in help_msg
            assert "sudo apt install inkscape" in help_msg
            assert "sudo dnf install inkscape" in help_msg
