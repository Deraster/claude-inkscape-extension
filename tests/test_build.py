"""
Tests for the build system.
"""

import pytest
import json
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys

# Add root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from build import validate_manifest, copy_source_files, create_dxt_archive


class TestBuildSystem:
    """Test cases for the build system."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            yield Path(tmp_dir)
    
    @pytest.fixture
    def sample_manifest(self):
        """Create a sample manifest for testing."""
        return {
            "dxt_version": "0.1",
            "name": "test-extension",
            "version": "1.0.0",
            "description": "Test extension",
            "author": {"name": "Test Author"},
            "server": {
                "type": "python",
                "entry_point": "server/main.py"
            }
        }
    
    def test_validate_manifest_success(self, temp_dir, sample_manifest):
        """Test successful manifest validation."""
        manifest_file = temp_dir / "manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(sample_manifest, f)
        
        result = validate_manifest(manifest_file)
        
        assert result == sample_manifest
    
    def test_validate_manifest_missing_file(self, temp_dir):
        """Test manifest validation with missing file."""
        manifest_file = temp_dir / "nonexistent.json"
        
        with pytest.raises(FileNotFoundError):
            validate_manifest(manifest_file)
    
    def test_validate_manifest_invalid_json(self, temp_dir):
        """Test manifest validation with invalid JSON."""
        manifest_file = temp_dir / "manifest.json"
        manifest_file.write_text("invalid json {")
        
        with pytest.raises(ValueError) as exc_info:
            validate_manifest(manifest_file)
        
        assert "Invalid JSON" in str(exc_info.value)
    
    def test_validate_manifest_missing_required_field(self, temp_dir, sample_manifest):
        """Test manifest validation with missing required field."""
        # Remove required field
        del sample_manifest["name"]
        
        manifest_file = temp_dir / "manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(sample_manifest, f)
        
        with pytest.raises(ValueError) as exc_info:
            validate_manifest(manifest_file)
        
        assert "Missing required field" in str(exc_info.value)
        assert "name" in str(exc_info.value)
    
    def test_validate_manifest_missing_server_type(self, temp_dir, sample_manifest):
        """Test manifest validation with missing server type."""
        del sample_manifest["server"]["type"]
        
        manifest_file = temp_dir / "manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(sample_manifest, f)
        
        with pytest.raises(ValueError) as exc_info:
            validate_manifest(manifest_file)
        
        assert "Missing 'type' in server configuration" in str(exc_info.value)
    
    def test_copy_source_files_success(self, temp_dir, sample_manifest):
        """Test successful source file copying."""
        # Create source structure
        src_dir = temp_dir / "src"
        src_dir.mkdir()
        
        # Create manifest
        manifest_file = src_dir / "manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(sample_manifest, f)
        
        # Create server directory
        server_dir = src_dir / "server"
        server_dir.mkdir()
        (server_dir / "main.py").write_text("# Main server file")
        (server_dir / "utils.py").write_text("# Utils file")
        
        # Create assets directory
        assets_dir = src_dir / "assets"
        assets_dir.mkdir()
        (assets_dir / "icon.png").write_bytes(b"fake png data")
        
        # Create destination
        dst_dir = temp_dir / "dst"
        dst_dir.mkdir()
        
        # Copy files
        copy_source_files(src_dir, dst_dir, sample_manifest)
        
        # Verify files were copied
        assert (dst_dir / "manifest.json").exists()
        assert (dst_dir / "server" / "main.py").exists()
        assert (dst_dir / "server" / "utils.py").exists()
        assert (dst_dir / "assets" / "icon.png").exists()
    
    def test_copy_source_files_missing_server(self, temp_dir, sample_manifest):
        """Test source file copying with missing server directory."""
        # Create source structure without server directory
        src_dir = temp_dir / "src"
        src_dir.mkdir()
        
        manifest_file = src_dir / "manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(sample_manifest, f)
        
        dst_dir = temp_dir / "dst"
        dst_dir.mkdir()
        
        with pytest.raises(FileNotFoundError) as exc_info:
            copy_source_files(src_dir, dst_dir, sample_manifest)
        
        assert "Server directory not found" in str(exc_info.value)
    
    def test_create_dxt_archive(self, temp_dir, sample_manifest):
        """Test DXT archive creation."""
        # Create source files
        src_dir = temp_dir / "src"
        src_dir.mkdir()
        
        (src_dir / "manifest.json").write_text(json.dumps(sample_manifest))
        (src_dir / "test.txt").write_text("test content")
        
        sub_dir = src_dir / "subdir"
        sub_dir.mkdir()
        (sub_dir / "nested.txt").write_text("nested content")
        
        # Create archive
        archive_path = temp_dir / "test.dxt"
        create_dxt_archive(src_dir, archive_path, sample_manifest)
        
        # Verify archive was created
        assert archive_path.exists()
        assert archive_path.stat().st_size > 0
        
        # Verify archive contents
        with zipfile.ZipFile(archive_path, 'r') as zf:
            files = zf.namelist()
            assert "manifest.json" in files
            assert "test.txt" in files
            assert "subdir/nested.txt" in files
            
            # Verify content
            assert zf.read("test.txt").decode() == "test content"
            assert zf.read("subdir/nested.txt").decode() == "nested content"
    
    @patch('subprocess.run')
    def test_install_dependencies_success(self, mock_run, temp_dir):
        """Test successful dependency installation."""
        from build import install_dependencies
        
        # Create requirements file
        src_dir = temp_dir / "src"
        src_dir.mkdir()
        server_dir = src_dir / "server"
        server_dir.mkdir()
        
        requirements_file = server_dir / "requirements.txt"
        requirements_file.write_text("mcp>=1.0.0\nPillow>=10.0.0")
        
        # Mock successful pip install
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Successfully installed packages"
        mock_run.return_value = mock_result
        
        dst_dir = temp_dir / "dst"
        dst_dir.mkdir()
        
        # Should not raise an exception
        install_dependencies(src_dir, dst_dir)
        
        # Verify pip was called
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "pip" in call_args
        assert "install" in call_args
    
    def test_install_dependencies_no_requirements(self, temp_dir):
        """Test dependency installation with no requirements file."""
        from build import install_dependencies
        
        src_dir = temp_dir / "src"
        src_dir.mkdir()
        
        dst_dir = temp_dir / "dst"
        dst_dir.mkdir()
        
        # Should not raise an exception
        install_dependencies(src_dir, dst_dir)
