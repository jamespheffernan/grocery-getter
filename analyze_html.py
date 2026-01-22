#!/usr/bin/env python3
"""Analyze the HTML structure to find product images."""

from bs4 import BeautifulSoup

with open('/tmp/ocado_search_debug.html', 'r') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

# Find all img tags with images-v3 in src
images_v3 = soup.find_all('img', src=lambda x: x and 'images-v3' in x)

print(f"Found {len(images_v3)} img tags with images-v3 URLs\n")

if images_v3:
    img = images_v3[0]
    print("First image structure:")
    print(f"  Tag: {img.name}")
    print(f"  src: {img.get('src', 'None')}")
    print(f"  srcset: {img.get('srcset', 'None')[:100]}...")
    print(f"  alt: {img.get('alt', 'None')}")
    print(f"  loading: {img.get('loading', 'None')}")

    # Find parent elements
    print("\n  Parent chain:")
    parent = img.parent
    for i in range(5):
        if parent:
            attrs = ' '.join([f'{k}="{v[:30]}..."' if len(str(v)) > 30 else f'{k}="{v}"'
                             for k, v in list(parent.attrs.items())[:3]])
            print(f"    {i+1}. <{parent.name} {attrs}>")
            parent = parent.parent

# Check for picture elements
pictures = soup.find_all('picture')
print(f"\n\nFound {len(pictures)} picture elements total")

# Find pictures that contain images-v3
product_pictures = []
for pic in pictures:
    imgs = pic.find_all('img')
    sources = pic.find_all('source')
    for elem in imgs + sources:
        src = elem.get('src') or elem.get('srcset', '')
        if 'images-v3' in str(src):
            product_pictures.append(pic)
            break

print(f"Found {len(product_pictures)} picture elements with images-v3")

if product_pictures:
    pic = product_pictures[0]
    print("\nFirst product picture structure:")
    print(pic.prettify()[:800])
