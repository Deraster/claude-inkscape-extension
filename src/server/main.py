#!/usr/bin/env python3
"""
Inkscape MCP Server - Main Entry Point

A Model Context Protocol server that provides natural language access to Inkscape's
vector graphics capabilities including PNG to SVG conversion, text-based SVG generation,
and various vector manipulation operations.
"""

import asyncio
import logging
import os
import site
import sys
from pathlib import Path

# Make the bundled dependencies in server/lib/ importable.
# site.addsitedir() processes any .pth files (e.g. pywin32.pth, which registers
# win32/lib and pywin32_system32 sub-paths required by pywintypes); the manual
# sys.path.insert calls then ensure bundled packages win over the user's
# site-packages.
_server_dir = Path(__file__).parent
_lib_dir = _server_dir / "lib"
site.addsitedir(str(_lib_dir))
sys.path.insert(0, str(_server_dir))
sys.path.insert(0, str(_lib_dir))

from mcp.server.fastmcp import FastMCP
from inkscape_tools import InkscapeTools
from utils.logging_config import setup_logging
from utils.inkscape_detector import InkscapeDetector


def main():
    """Main entry point for the Inkscape MCP Server."""
    
    # Setup logging
    log_level = os.getenv('LOG_LEVEL', 'INFO')
    setup_logging(log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Inkscape MCP Server...")
    
    # Initialize Inkscape detection
    inkscape_path = os.getenv('INKSCAPE_PATH', '')
    working_directory = os.getenv('WORKING_DIRECTORY', str(Path.home() / 'Desktop'))
    
    try:
        # Detect Inkscape installation
        detector = InkscapeDetector()
        if inkscape_path:
            inkscape_executable = inkscape_path
            logger.info(f"Using user-specified Inkscape path: {inkscape_executable}")
        else:
            inkscape_executable = detector.find_inkscape()
            logger.info(f"Auto-detected Inkscape at: {inkscape_executable}")
        
        # Verify working directory
        work_dir = Path(working_directory)
        work_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Using working directory: {work_dir}")
        
        # Initialize the MCP server.
        # Note: FastMCP's `description` parameter was renamed to `instructions`
        # in newer versions of the mcp SDK.
        mcp = FastMCP(
            name="Inkscape Vector Graphics Tools",
            instructions="Convert images to SVG, create text-based graphics, and perform vector operations"
        )
        
        # Initialize Inkscape tools
        inkscape_tools = InkscapeTools(inkscape_executable, work_dir)
        
        # Register tools with the MCP server
        inkscape_tools.register_tools(mcp)
        
        logger.info("Inkscape MCP Server initialized successfully")
        
        # Run the server
        mcp.run()
        
    except Exception as e:
        logger.error(f"Failed to start Inkscape MCP Server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
