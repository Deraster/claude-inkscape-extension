"""
Inkscape Tools - Core functionality for vector graphics operations.

This module provides the main tools for interacting with Inkscape CLI to perform
various vector graphics operations including PNG to SVG conversion, text-based
SVG generation, and file manipulation.
"""

import asyncio
import json
import logging
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

from mcp.server.fastmcp import FastMCP, Context


logger = logging.getLogger(__name__)


@dataclass
class SVGInfo:
    """Information about an SVG file."""
    width: float
    height: float
    viewbox: str
    elements_count: int
    file_size: int


class InkscapeTools:
    """Main class for Inkscape-based vector graphics operations."""
    
    def __init__(self, inkscape_path: str, working_directory: Path):
        """
        Initialize Inkscape tools.
        
        Args:
            inkscape_path: Path to Inkscape executable
            working_directory: Directory for temporary files and outputs
        """
        self.inkscape_path = inkscape_path
        self.working_directory = Path(working_directory)
        self.working_directory.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized InkscapeTools with executable: {inkscape_path}")
        logger.info(f"Working directory: {self.working_directory}")
    
    def register_tools(self, mcp: FastMCP) -> None:
        """Register all tools with the MCP server."""
        
        @mcp.tool()
        async def convert_png_to_svg(
            input_path: str,
            output_path: Optional[str] = None,
            trace_mode: str = "brightness",
            ctx: Context = None
        ) -> Dict[str, Any]:
            """
            Convert a PNG image to SVG vector format using Inkscape's trace functionality.
            
            Args:
                input_path: Path to the input PNG file
                output_path: Optional output path for SVG (auto-generated if not provided)
                trace_mode: Tracing mode ('brightness', 'edge', 'quantized', 'multicolor')
                ctx: MCP context for logging
                
            Returns:
                Dictionary with conversion results and file paths
            """
            return await self._convert_png_to_svg(input_path, output_path, trace_mode, ctx)
        
        @mcp.tool()
        async def create_text_svg(
            text: str,
            output_path: Optional[str] = None,
            font_size: int = 24,
            font_family: str = "Arial",
            color: str = "#000000",
            width: int = 400,
            height: int = 100,
            ctx: Context = None
        ) -> Dict[str, Any]:
            """
            Create an SVG file with the specified text content and styling.
            
            Args:
                text: Text content to include in the SVG
                output_path: Optional output path for SVG (auto-generated if not provided)
                font_size: Font size in pixels
                font_family: Font family name
                color: Text color in hex format
                width: SVG canvas width
                height: SVG canvas height
                ctx: MCP context for logging
                
            Returns:
                Dictionary with creation results and file path
            """
            return await self._create_text_svg(text, output_path, font_size, font_family, color, width, height, ctx)
        
        @mcp.tool()
        async def resize_svg(
            input_path: str,
            width: int,
            height: int,
            output_path: Optional[str] = None,
            maintain_aspect: bool = True,
            ctx: Context = None
        ) -> Dict[str, Any]:
            """
            Resize an SVG file to specified dimensions.
            
            Args:
                input_path: Path to the input SVG file
                width: Target width in pixels
                height: Target height in pixels
                output_path: Optional output path (auto-generated if not provided)
                maintain_aspect: Whether to maintain aspect ratio
                ctx: MCP context for logging
                
            Returns:
                Dictionary with resize results and file path
            """
            return await self._resize_svg(input_path, width, height, output_path, maintain_aspect, ctx)
        
        @mcp.tool()
        async def get_svg_info(
            input_path: str,
            ctx: Context = None
        ) -> Dict[str, Any]:
            """
            Get detailed information about an SVG file.
            
            Args:
                input_path: Path to the SVG file
                ctx: MCP context for logging
                
            Returns:
                Dictionary with SVG file information
            """
            return await self._get_svg_info(input_path, ctx)
        
        @mcp.tool()
        async def optimize_svg(
            input_path: str,
            output_path: Optional[str] = None,
            remove_metadata: bool = True,
            simplify_paths: bool = True,
            ctx: Context = None
        ) -> Dict[str, Any]:
            """
            Optimize an SVG file for smaller size and better performance.
            
            Args:
                input_path: Path to the input SVG file
                output_path: Optional output path (auto-generated if not provided)
                remove_metadata: Whether to remove metadata
                simplify_paths: Whether to simplify path elements
                ctx: MCP context for logging
                
            Returns:
                Dictionary with optimization results
            """
            return await self._optimize_svg(input_path, output_path, remove_metadata, simplify_paths, ctx)

    async def _convert_png_to_svg(
        self,
        input_path: str,
        output_path: Optional[str],
        trace_mode: str,
        ctx: Optional[Context]
    ) -> Dict[str, Any]:
        """Internal implementation for PNG to SVG conversion."""
        try:
            if ctx:
                await ctx.info(f"Starting PNG to SVG conversion: {input_path}")

            # Validate input file
            input_file = Path(input_path)
            if not input_file.exists():
                raise FileNotFoundError(f"Input file not found: {input_path}")

            if not input_file.suffix.lower() in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']:
                raise ValueError(f"Unsupported input format: {input_file.suffix}")

            # Generate output path if not provided
            if not output_path:
                output_path = str(self.working_directory / f"{input_file.stem}_converted.svg")

            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Build Inkscape command for tracing
            trace_options = {
                "brightness": ["--trace-bitmap", "--trace-brightness"],
                "edge": ["--trace-bitmap", "--trace-edge"],
                "quantized": ["--trace-bitmap", "--trace-quantized"],
                "multicolor": ["--trace-bitmap", "--trace-multicolor"]
            }

            if trace_mode not in trace_options:
                trace_mode = "brightness"
                if ctx:
                    await ctx.warning(f"Unknown trace mode, using 'brightness'")

            cmd = [
                self.inkscape_path,
                str(input_file),
                *trace_options[trace_mode],
                f"--export-plain-svg={output_file}",
                "--export-area-page"
            ]

            if ctx:
                await ctx.debug(f"Running command: {' '.join(cmd)}")

            # Execute Inkscape command
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory
            )

            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = f"Inkscape conversion failed: {stderr.decode()}"
                logger.error(error_msg)
                return {"success": False, "error": error_msg}

            # Verify output file was created
            if not output_file.exists():
                return {"success": False, "error": "Output file was not created"}

            file_size = output_file.stat().st_size

            if ctx:
                await ctx.info(f"Successfully converted PNG to SVG: {output_file}")

            return {
                "success": True,
                "input_path": str(input_file),
                "output_path": str(output_file),
                "trace_mode": trace_mode,
                "file_size": file_size,
                "message": f"Successfully converted {input_file.name} to SVG using {trace_mode} tracing"
            }

        except Exception as e:
            error_msg = f"PNG to SVG conversion failed: {str(e)}"
            logger.error(error_msg)
            if ctx:
                await ctx.error(error_msg)
            return {"success": False, "error": error_msg}

    async def _create_text_svg(
        self,
        text: str,
        output_path: Optional[str],
        font_size: int,
        font_family: str,
        color: str,
        width: int,
        height: int,
        ctx: Optional[Context]
    ) -> Dict[str, Any]:
        """Internal implementation for text-based SVG creation."""
        try:
            if ctx:
                await ctx.info(f"Creating text SVG with content: '{text[:50]}...'")

            # Generate output path if not provided
            if not output_path:
                safe_text = "".join(c for c in text[:20] if c.isalnum() or c in (' ', '-', '_')).strip()
                safe_text = safe_text.replace(' ', '_')
                output_path = str(self.working_directory / f"text_{safe_text}.svg")

            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Create SVG content with embedded text
            svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}"
     xmlns="http://www.w3.org/2000/svg">
  <text x="{width//2}" y="{height//2}"
        font-family="{font_family}"
        font-size="{font_size}"
        fill="{color}"
        text-anchor="middle"
        dominant-baseline="middle">{text}</text>
</svg>'''

            # Write SVG content to file
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(svg_content)

            file_size = output_file.stat().st_size

            if ctx:
                await ctx.info(f"Successfully created text SVG: {output_file}")

            return {
                "success": True,
                "output_path": str(output_file),
                "text": text,
                "font_size": font_size,
                "font_family": font_family,
                "color": color,
                "dimensions": {"width": width, "height": height},
                "file_size": file_size,
                "message": f"Successfully created SVG with text: '{text[:30]}...'"
            }

        except Exception as e:
            error_msg = f"Text SVG creation failed: {str(e)}"
            logger.error(error_msg)
            if ctx:
                await ctx.error(error_msg)
            return {"success": False, "error": error_msg}

    async def _resize_svg(
        self,
        input_path: str,
        width: int,
        height: int,
        output_path: Optional[str],
        maintain_aspect: bool,
        ctx: Optional[Context]
    ) -> Dict[str, Any]:
        """Internal implementation for SVG resizing."""
        try:
            if ctx:
                await ctx.info(f"Resizing SVG: {input_path} to {width}x{height}")

            # Validate input file
            input_file = Path(input_path)
            if not input_file.exists():
                raise FileNotFoundError(f"Input file not found: {input_path}")

            if not input_file.suffix.lower() == '.svg':
                raise ValueError(f"Input must be an SVG file: {input_file.suffix}")

            # Generate output path if not provided
            if not output_path:
                output_path = str(self.working_directory / f"{input_file.stem}_resized_{width}x{height}.svg")

            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Build Inkscape command for resizing
            cmd = [
                self.inkscape_path,
                str(input_file),
                f"--export-width={width}",
                f"--export-height={height}",
                f"--export-plain-svg={output_file}"
            ]

            if not maintain_aspect:
                cmd.append("--export-ignore-aspect")

            if ctx:
                await ctx.debug(f"Running command: {' '.join(cmd)}")

            # Execute Inkscape command
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory
            )

            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = f"Inkscape resize failed: {stderr.decode()}"
                logger.error(error_msg)
                return {"success": False, "error": error_msg}

            # Verify output file was created
            if not output_file.exists():
                return {"success": False, "error": "Output file was not created"}

            file_size = output_file.stat().st_size

            if ctx:
                await ctx.info(f"Successfully resized SVG: {output_file}")

            return {
                "success": True,
                "input_path": str(input_file),
                "output_path": str(output_file),
                "new_dimensions": {"width": width, "height": height},
                "maintain_aspect": maintain_aspect,
                "file_size": file_size,
                "message": f"Successfully resized SVG to {width}x{height}"
            }

        except Exception as e:
            error_msg = f"SVG resize failed: {str(e)}"
            logger.error(error_msg)
            if ctx:
                await ctx.error(error_msg)
            return {"success": False, "error": error_msg}

    async def _get_svg_info(
        self,
        input_path: str,
        ctx: Optional[Context]
    ) -> Dict[str, Any]:
        """Internal implementation for getting SVG file information."""
        try:
            if ctx:
                await ctx.info(f"Getting SVG info for: {input_path}")

            # Validate input file
            input_file = Path(input_path)
            if not input_file.exists():
                raise FileNotFoundError(f"Input file not found: {input_path}")

            if not input_file.suffix.lower() == '.svg':
                raise ValueError(f"Input must be an SVG file: {input_file.suffix}")

            # Parse SVG file to extract information
            try:
                tree = ET.parse(input_file)
                root = tree.getroot()

                # Extract dimensions
                width = root.get('width', 'unknown')
                height = root.get('height', 'unknown')
                viewbox = root.get('viewBox', 'unknown')

                # Count elements
                elements_count = len(list(root.iter()))

                # Get file size
                file_size = input_file.stat().st_size

                # Try to get numeric dimensions
                numeric_width = None
                numeric_height = None

                if width != 'unknown':
                    try:
                        numeric_width = float(width.replace('px', '').replace('pt', '').replace('mm', ''))
                    except ValueError:
                        pass

                if height != 'unknown':
                    try:
                        numeric_height = float(height.replace('px', '').replace('pt', '').replace('mm', ''))
                    except ValueError:
                        pass

                svg_info = {
                    "success": True,
                    "file_path": str(input_file),
                    "file_size": file_size,
                    "dimensions": {
                        "width": width,
                        "height": height,
                        "numeric_width": numeric_width,
                        "numeric_height": numeric_height,
                        "viewbox": viewbox
                    },
                    "elements_count": elements_count,
                    "message": f"SVG info extracted for {input_file.name}"
                }

                if ctx:
                    await ctx.info(f"Successfully extracted SVG info: {elements_count} elements, {file_size} bytes")

                return svg_info

            except ET.ParseError as e:
                raise ValueError(f"Invalid SVG file: {str(e)}")

        except Exception as e:
            error_msg = f"SVG info extraction failed: {str(e)}"
            logger.error(error_msg)
            if ctx:
                await ctx.error(error_msg)
            return {"success": False, "error": error_msg}

    async def _optimize_svg(
        self,
        input_path: str,
        output_path: Optional[str],
        remove_metadata: bool,
        simplify_paths: bool,
        ctx: Optional[Context]
    ) -> Dict[str, Any]:
        """Internal implementation for SVG optimization."""
        try:
            if ctx:
                await ctx.info(f"Optimizing SVG: {input_path}")

            # Validate input file
            input_file = Path(input_path)
            if not input_file.exists():
                raise FileNotFoundError(f"Input file not found: {input_path}")

            if not input_file.suffix.lower() == '.svg':
                raise ValueError(f"Input must be an SVG file: {input_file.suffix}")

            # Generate output path if not provided
            if not output_path:
                output_path = str(self.working_directory / f"{input_file.stem}_optimized.svg")

            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # Get original file size
            original_size = input_file.stat().st_size

            # Build Inkscape command for optimization
            cmd = [
                self.inkscape_path,
                str(input_file),
                f"--export-plain-svg={output_file}",
                "--export-area-page"
            ]

            # Add optimization flags
            if remove_metadata:
                cmd.append("--export-ignore-filters")

            if ctx:
                await ctx.debug(f"Running command: {' '.join(cmd)}")

            # Execute Inkscape command
            result = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_directory
            )

            stdout, stderr = await result.communicate()

            if result.returncode != 0:
                error_msg = f"Inkscape optimization failed: {stderr.decode()}"
                logger.error(error_msg)
                return {"success": False, "error": error_msg}

            # Verify output file was created
            if not output_file.exists():
                return {"success": False, "error": "Output file was not created"}

            optimized_size = output_file.stat().st_size
            size_reduction = original_size - optimized_size
            reduction_percent = (size_reduction / original_size) * 100 if original_size > 0 else 0

            if ctx:
                await ctx.info(f"Successfully optimized SVG: {reduction_percent:.1f}% size reduction")

            return {
                "success": True,
                "input_path": str(input_file),
                "output_path": str(output_file),
                "original_size": original_size,
                "optimized_size": optimized_size,
                "size_reduction": size_reduction,
                "reduction_percent": round(reduction_percent, 1),
                "remove_metadata": remove_metadata,
                "simplify_paths": simplify_paths,
                "message": f"Successfully optimized SVG with {reduction_percent:.1f}% size reduction"
            }

        except Exception as e:
            error_msg = f"SVG optimization failed: {str(e)}"
            logger.error(error_msg)
            if ctx:
                await ctx.error(error_msg)
            return {"success": False, "error": error_msg}
