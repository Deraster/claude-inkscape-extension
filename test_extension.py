#!/usr/bin/env python3
"""
Test script to verify the Inkscape MCP Extension can be loaded and initialized.
This script tests the extension without requiring Claude Desktop.
"""

import asyncio
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path


def test_dxt_file_structure():
    """Test that the .dxt file has the correct structure."""
    print("🔍 Testing .dxt file structure...")
    
    dxt_file = Path("dist/inkscape-tools-1.0.1.dxt")
    if not dxt_file.exists():
        print("❌ .dxt file not found. Run 'python build.py' first.")
        return False
    
    with zipfile.ZipFile(dxt_file, 'r') as zf:
        files = zf.namelist()
        
        # Check required files
        required_files = [
            "manifest.json",
            "server/main.py",
            "server/inkscape_tools.py",
            "server/utils/inkscape_detector.py",
            "server/utils/logging_config.py"
        ]
        
        for required_file in required_files:
            if required_file not in files:
                print(f"❌ Missing required file: {required_file}")
                return False
        
        # Check manifest.json content
        manifest_content = zf.read("manifest.json").decode('utf-8')
        manifest = json.loads(manifest_content)
        
        required_manifest_fields = [
            "dxt_version", "name", "version", "description", 
            "author", "server", "tools"
        ]
        
        for field in required_manifest_fields:
            if field not in manifest:
                print(f"❌ Missing manifest field: {field}")
                return False
        
        print(f"✅ .dxt file structure is valid")
        print(f"   📦 Extension: {manifest['name']} v{manifest['version']}")
        print(f"   🔧 Tools: {len(manifest['tools'])} available")
        return True


def test_server_imports():
    """Test that the server can be imported without errors."""
    print("\n🔍 Testing server imports...")
    
    # Add src/server to path
    sys.path.insert(0, str(Path("src/server")))
    
    try:
        # Test individual module imports
        from utils.inkscape_detector import InkscapeDetector
        from utils.logging_config import setup_logging
        from inkscape_tools import InkscapeTools
        
        print("✅ All server modules imported successfully")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_inkscape_detector():
    """Test the Inkscape detector functionality."""
    print("\n🔍 Testing Inkscape detector...")
    
    try:
        sys.path.insert(0, str(Path("src/server")))
        from utils.inkscape_detector import InkscapeDetector
        
        detector = InkscapeDetector()
        
        # Test platform detection
        print(f"   🖥️  Platform: {detector.system}")
        
        # Test search paths generation
        search_paths = detector._get_platform_search_paths()
        print(f"   📁 Search paths: {len(search_paths)} locations")
        
        # Try to find Inkscape (this might fail if not installed)
        try:
            inkscape_path = detector.find_inkscape()
            print(f"   ✅ Inkscape found: {inkscape_path}")
        except FileNotFoundError:
            print(f"   ⚠️  Inkscape not found (this is OK for testing)")
        
        return True
        
    except Exception as e:
        print(f"❌ Inkscape detector test failed: {e}")
        return False


async def test_inkscape_tools():
    """Test the Inkscape tools functionality."""
    print("\n🔍 Testing Inkscape tools...")
    
    try:
        sys.path.insert(0, str(Path("src/server")))
        from inkscape_tools import InkscapeTools
        
        # Create a temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Initialize tools with a dummy Inkscape path
            tools = InkscapeTools("/usr/bin/inkscape", temp_path)
            
            print(f"   📁 Working directory: {tools.working_directory}")
            print(f"   🔧 Inkscape path: {tools.inkscape_path}")
            
            # Test text SVG creation (doesn't require Inkscape)
            result = await tools._create_text_svg(
                "Test Text", None, 24, "Arial", "#000000", 400, 100, None
            )
            
            if result["success"]:
                print(f"   ✅ Text SVG creation: {result['output_path']}")
                
                # Verify the file was created
                output_file = Path(result['output_path'])
                if output_file.exists():
                    content = output_file.read_text()
                    if "Test Text" in content:
                        print(f"   ✅ SVG content verification passed")
                    else:
                        print(f"   ❌ SVG content verification failed")
                        return False
                else:
                    print(f"   ❌ Output file not created")
                    return False
            else:
                print(f"   ❌ Text SVG creation failed: {result.get('error')}")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Inkscape tools test failed: {e}")
        return False


def test_manifest_validation():
    """Test manifest validation."""
    print("\n🔍 Testing manifest validation...")
    
    try:
        sys.path.insert(0, str(Path(".")))
        from build import validate_manifest
        
        manifest_path = Path("src/manifest.json")
        manifest = validate_manifest(manifest_path)
        
        print(f"   ✅ Manifest validation passed")
        print(f"   📋 Name: {manifest['name']}")
        print(f"   📋 Version: {manifest['version']}")
        print(f"   📋 Tools: {len(manifest['tools'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Manifest validation failed: {e}")
        return False


async def main():
    """Run all tests."""
    print("🚀 Testing Inkscape MCP Extension\n")
    
    tests = [
        ("DXT File Structure", test_dxt_file_structure),
        ("Server Imports", test_server_imports),
        ("Inkscape Detector", test_inkscape_detector),
        ("Inkscape Tools", test_inkscape_tools),
        ("Manifest Validation", test_manifest_validation),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            
            if result:
                passed += 1
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The extension is ready for use.")
        print("\n📦 To install in Claude Desktop:")
        print("   1. Open Claude Desktop")
        print("   2. Go to Settings → Extensions")
        print("   3. In Claude Desktop: Settings -> Extensions -> Advanced Settings -> Install Extension")
        print("      and select dist/inkscape-tools-1.0.1.dxt")
        print("   4. Click 'Install' and configure your settings")
        return True
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
