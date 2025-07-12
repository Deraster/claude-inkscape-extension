#!/usr/bin/env python3
"""
Create a simple icon for the Inkscape MCP Extension.
This script generates a basic PNG icon that can be used as a placeholder.
"""

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("PIL (Pillow) not available. Please install with: pip install Pillow")
    exit(1)

def create_icon():
    """Create a simple icon for the extension."""
    # Create a 64x64 image with a blue background
    size = (64, 64)
    background_color = (74, 144, 226)  # Blue color
    
    # Create image
    img = Image.new('RGBA', size, background_color)
    draw = ImageDraw.Draw(img)
    
    # Draw a border
    border_color = (255, 255, 255)  # White
    draw.rectangle([2, 2, 61, 61], outline=border_color, width=2)
    
    # Draw "SVG" text
    try:
        # Try to use a system font
        font = ImageFont.truetype("Arial.ttf", 14)
    except:
        # Fall back to default font
        font = ImageFont.load_default()
    
    text = "SVG"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    # Center the text
    x = (size[0] - text_width) // 2
    y = (size[1] - text_height) // 2
    
    draw.text((x, y), text, fill=(255, 255, 255), font=font)
    
    # Save the icon
    img.save('icon.png')
    print("Icon created: icon.png")

if __name__ == "__main__":
    create_icon()
