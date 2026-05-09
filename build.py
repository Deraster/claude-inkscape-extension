#!/usr/bin/env python3
"""
Build script for the Inkscape MCP Extension.

This script packages the extension into a distributable .dxt file that can be
installed in Claude Desktop and other MCP-compatible applications.
"""

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import List, Optional


def setup_logging(verbose: bool = False) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )


def validate_manifest(manifest_path: Path) -> dict:
    """Validate and load the manifest.json file."""
    logger = logging.getLogger(__name__)
    
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in manifest: {e}")
    
    # Validate required fields
    required_fields = ['dxt_version', 'name', 'version', 'description', 'author', 'server']
    for field in required_fields:
        if field not in manifest:
            raise ValueError(f"Missing required field in manifest: {field}")
    
    # Validate server configuration
    server_config = manifest.get('server', {})
    if 'type' not in server_config:
        raise ValueError("Missing 'type' in server configuration")
    
    if 'entry_point' not in server_config:
        raise ValueError("Missing 'entry_point' in server configuration")
    
    logger.info(f"Validated manifest for {manifest['name']} v{manifest['version']}")
    return manifest


def install_dependencies(src_dir: Path, temp_dir: Path) -> None:
    """Install Python dependencies into the temporary directory."""
    logger = logging.getLogger(__name__)
    
    requirements_file = src_dir / "server" / "requirements.txt"
    if not requirements_file.exists():
        logger.warning("No requirements.txt found, skipping dependency installation")
        return
    
    logger.info("Installing Python dependencies...")
    
    # Create lib directory for dependencies
    lib_dir = temp_dir / "server" / "lib"
    lib_dir.mkdir(parents=True, exist_ok=True)
    
    # Install dependencies (including transitive deps) into server/lib/
    # so the DXT runs self-contained without relying on the user's site-packages.
    cmd = [
        sys.executable, "-m", "pip", "install",
        "-r", str(requirements_file),
        "--target", str(lib_dir),
        "--upgrade"
    ]
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        logger.debug(f"pip install output: {result.stdout}")
        logger.info("Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to install dependencies: {e.stderr}")
        raise


def copy_source_files(src_dir: Path, temp_dir: Path, manifest: dict) -> None:
    """Copy source files to the temporary directory."""
    logger = logging.getLogger(__name__)
    
    logger.info("Copying source files...")
    
    # Copy manifest.json
    shutil.copy2(src_dir / "manifest.json", temp_dir / "manifest.json")
    
    # Copy server directory
    server_src = src_dir / "server"
    server_dst = temp_dir / "server"
    
    if server_src.exists():
        shutil.copytree(server_src, server_dst, dirs_exist_ok=True)
        logger.info(f"Copied server files from {server_src}")
    else:
        raise FileNotFoundError(f"Server directory not found: {server_src}")
    
    # Copy assets if they exist
    assets_src = src_dir / "assets"
    if assets_src.exists():
        assets_dst = temp_dir / "assets"
        shutil.copytree(assets_src, assets_dst, dirs_exist_ok=True)
        logger.info(f"Copied assets from {assets_src}")
    
    # Copy any additional files mentioned in manifest
    icon_path = manifest.get('icon')
    if icon_path and not icon_path.startswith('assets/'):
        icon_src = src_dir / icon_path
        if icon_src.exists():
            shutil.copy2(icon_src, temp_dir / icon_path)
            logger.info(f"Copied icon: {icon_path}")


def create_dxt_archive(temp_dir: Path, output_path: Path, manifest: dict) -> None:
    """Create the .dxt archive file."""
    logger = logging.getLogger(__name__)
    
    logger.info(f"Creating .dxt archive: {output_path}")
    
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(temp_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(temp_dir)
                zf.write(file_path, arc_path)
                logger.debug(f"Added to archive: {arc_path}")
    
    file_size = output_path.stat().st_size
    logger.info(f"Created {output_path.name} ({file_size:,} bytes)")


def build_extension(
    src_dir: Path,
    output_dir: Path,
    name_override: Optional[str] = None,
    install_deps: bool = True,
    verbose: bool = False
) -> Path:
    """
    Build the extension into a .dxt file.
    
    Args:
        src_dir: Source directory containing manifest.json and server files
        output_dir: Directory where the .dxt file will be created
        name_override: Optional name override for the output file
        install_deps: Whether to install Python dependencies
        verbose: Enable verbose logging
        
    Returns:
        Path to the created .dxt file
    """
    setup_logging(verbose)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting extension build process...")
    
    # Validate inputs
    manifest_path = src_dir / "manifest.json"
    manifest = validate_manifest(manifest_path)
    
    # Determine output filename
    if name_override:
        output_filename = f"{name_override}.dxt"
    else:
        output_filename = f"{manifest['name']}-{manifest['version']}.dxt"
    
    output_path = output_dir / output_filename
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create temporary directory for building
    with tempfile.TemporaryDirectory() as temp_dir_str:
        temp_dir = Path(temp_dir_str)
        logger.debug(f"Using temporary directory: {temp_dir}")
        
        try:
            # Copy source files
            copy_source_files(src_dir, temp_dir, manifest)
            
            # Install dependencies if requested
            if install_deps:
                install_dependencies(src_dir, temp_dir)
            
            # Create the .dxt archive
            create_dxt_archive(temp_dir, output_path, manifest)
            
            logger.info(f"✅ Extension built successfully: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"❌ Build failed: {e}")
            raise


def main():
    """Main entry point for the build script."""
    parser = argparse.ArgumentParser(description="Build Inkscape MCP Extension")
    parser.add_argument(
        "--src", "-s",
        type=Path,
        default=Path("src"),
        help="Source directory (default: src)"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=Path("dist"),
        help="Output directory (default: dist)"
    )
    parser.add_argument(
        "--name", "-n",
        help="Override output filename (without .dxt extension)"
    )
    parser.add_argument(
        "--no-deps",
        action="store_true",
        help="Skip dependency installation"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    try:
        output_path = build_extension(
            src_dir=args.src,
            output_dir=args.output,
            name_override=args.name,
            install_deps=not args.no_deps,
            verbose=args.verbose
        )
        
        print(f"\nExtension ready for distribution: {output_path}")
        print(f"Install in Claude Desktop via Settings -> Extensions -> Advanced Settings -> Install Extension")

    except Exception as e:
        print(f"\nBuild failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
