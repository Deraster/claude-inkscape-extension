"""
Cross-platform Inkscape installation detection utility.
"""

import logging
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional, List


logger = logging.getLogger(__name__)


class InkscapeDetector:
    """Detects Inkscape installation across different operating systems."""
    
    def __init__(self):
        self.system = platform.system().lower()
        logger.debug(f"Detected operating system: {self.system}")
    
    def find_inkscape(self) -> str:
        """
        Find Inkscape executable on the system.
        
        Returns:
            Path to Inkscape executable
            
        Raises:
            FileNotFoundError: If Inkscape is not found
        """
        logger.info("Searching for Inkscape installation...")
        
        # First try to find inkscape in PATH
        inkscape_path = shutil.which('inkscape')
        if inkscape_path:
            if self._verify_inkscape(inkscape_path):
                logger.info(f"Found Inkscape in PATH: {inkscape_path}")
                return inkscape_path
        
        # Try platform-specific locations
        search_paths = self._get_platform_search_paths()
        
        for path in search_paths:
            if path.exists() and self._verify_inkscape(str(path)):
                logger.info(f"Found Inkscape at: {path}")
                return str(path)
        
        # If not found, raise an error with helpful message
        error_msg = self._get_installation_help()
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)
    
    def _get_platform_search_paths(self) -> List[Path]:
        """Get platform-specific search paths for Inkscape."""
        paths = []
        
        if self.system == "windows":
            # Windows common installation paths
            program_files = [
                Path(os.environ.get('PROGRAMFILES', 'C:\\Program Files')),
                Path(os.environ.get('PROGRAMFILES(X86)', 'C:\\Program Files (x86)'))
            ]
            
            for pf in program_files:
                paths.extend([
                    pf / "Inkscape" / "bin" / "inkscape.exe",
                    pf / "Inkscape" / "inkscape.exe",
                ])
            
            # Also check AppData for user installations
            appdata = Path(os.environ.get('LOCALAPPDATA', ''))
            if appdata.exists():
                paths.append(appdata / "Programs" / "Inkscape" / "bin" / "inkscape.exe")
                
        elif self.system == "darwin":
            # macOS common installation paths
            paths.extend([
                Path("/Applications/Inkscape.app/Contents/MacOS/inkscape"),
                Path("/Applications/Inkscape.app/Contents/Resources/bin/inkscape"),
                Path("/usr/local/bin/inkscape"),
                Path("/opt/homebrew/bin/inkscape"),
                Path("/usr/bin/inkscape"),
            ])
            
        else:
            # Linux and other Unix-like systems
            paths.extend([
                Path("/usr/bin/inkscape"),
                Path("/usr/local/bin/inkscape"),
                Path("/opt/inkscape/bin/inkscape"),
                Path("/snap/bin/inkscape"),
                Path("/var/lib/flatpak/exports/bin/org.inkscape.Inkscape"),
                Path(f"{os.path.expanduser('~')}/.local/bin/inkscape"),
            ])
        
        return paths
    
    def _verify_inkscape(self, path: str) -> bool:
        """
        Verify that the given path is a working Inkscape executable.
        
        Args:
            path: Path to potential Inkscape executable
            
        Returns:
            True if path is a working Inkscape executable
        """
        try:
            # Try to run inkscape --version
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0 and "inkscape" in result.stdout.lower():
                logger.debug(f"Verified Inkscape at {path}: {result.stdout.strip()}")
                return True
                
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError) as e:
            logger.debug(f"Failed to verify Inkscape at {path}: {e}")
        
        return False
    
    def _get_installation_help(self) -> str:
        """Get platform-specific installation help message."""
        base_msg = "Inkscape not found on this system. Please install Inkscape:\n"
        
        if self.system == "windows":
            return base_msg + (
                "Windows: Download from https://inkscape.org/release/ or install via:\n"
                "  - Chocolatey: choco install inkscape\n"
                "  - Winget: winget install Inkscape.Inkscape\n"
                "  - Scoop: scoop install inkscape"
            )
        elif self.system == "darwin":
            return base_msg + (
                "macOS: Download from https://inkscape.org/release/ or install via:\n"
                "  - Homebrew: brew install inkscape\n"
                "  - MacPorts: sudo port install inkscape"
            )
        else:
            return base_msg + (
                "Linux: Install via your package manager:\n"
                "  - Ubuntu/Debian: sudo apt install inkscape\n"
                "  - Fedora: sudo dnf install inkscape\n"
                "  - Arch: sudo pacman -S inkscape\n"
                "  - Snap: sudo snap install inkscape\n"
                "  - Flatpak: flatpak install org.inkscape.Inkscape"
            )
