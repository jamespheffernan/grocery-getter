#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from src.stores.playwright_manager import PlaywrightManager
from src.stores.ocado_store import OcadoStore
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

with PlaywrightManager(headless=True) as pm:
    browser, context, page = pm.create_context(store_name='ocado')
    ocado = OcadoStore(pm)

    logger.info("Searching for bread...")
    products = ocado.search_product(page, 'bread', max_results=4)

    print('\n' + '='*70)
    print('IMAGE EXTRACTION TEST RESULTS')
    print('='*70 + '\n')

    images_found = 0
    for i, p in enumerate(products, 1):
        img_url = p.get('image_url')
        has_image = '✓' if img_url else '✗'

        print(f'{i}. {has_image} {p["name"][:45]}')
        print(f'   Price: £{p["price"]}')
        if img_url:
            # Show just the image ID part
            if 'images-v3' in img_url:
                parts = img_url.split('/')
                img_id = parts[-2] if len(parts) > 2 else 'unknown'
                print(f'   Image: .../{img_id}/300x300.jpg')
                images_found += 1
            else:
                print(f'   Image: {img_url[:60]}...')
                images_found += 1
        else:
            print(f'   Image: None')
        print()

    print('='*70)
    print(f'SUCCESS RATE: {images_found}/{len(products)} images found')
    print('='*70)
