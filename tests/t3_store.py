"""A small stateful Gumroad for the T3 picture tests (official API shapes). Not a test module."""
import copy
from pathlib import Path

from gumroad_api import APIError

HOST = 'https://public-files.gumroad.com/'


class Store:
    """fail_at={n: 'before'|'lost'}: the n-th picture upload fails before / after the store kept it."""

    def __init__(self, products=(), fail_at=None, hide=False):
        self.products = {str(p['id']): dict({'covers': [], 'thumbnail_url': None, 'published': True}, **p) for p in products}
        self.fail_at, self.hide, self.n, self.log = dict(fail_at or {}), hide, 0, []

    def list_products(self):
        return [copy.deepcopy(p) for p in self.products.values()]

    def get_product(self, pid):
        return copy.deepcopy(self.products[pid])

    def upload_image(self, pid, path, *, thumbnail=False):
        from PIL import Image
        with Image.open(path) as image:
            size = image.size
        assert Path(path).stat().st_size < 5 * 1024 * 1024
        assert not thumbnail or (size[0] == size[1] and size[0] >= 600)
        self.n += 1
        how = self.fail_at.get(self.n)
        if how == 'before':
            raise APIError('API timeout leda network ledu')
        self.log.append(('square' if thumbnail else 'cover', pid, size))
        if not self.hide:
            link = f'{HOST}{pid}/{self.n}.png'
            if thumbnail:
                self.products[pid]['thumbnail_url'] = link
            else:
                self.products[pid]['covers'].append({'id': f'c{self.n}', 'url': link, 'original_url': link, 'type': 'image'})
        if how == 'lost':
            raise APIError('API timeout leda network ledu')
        return {'success': True}

    def _request(self, method, path, data=None, **_kw):
        parts = path.strip('/').split('/')
        assert parts[0] == 'products', path
        product = self.products[parts[1]]
        self.log.append((method, path, copy.deepcopy(data)))
        if method == 'DELETE' and parts[2] == 'covers':
            product['covers'] = [c for c in product['covers'] if c['id'] != parts[3]]
        elif method == 'DELETE' and parts[2] == 'thumbnail':
            product['thumbnail_url'] = None
        elif method == 'PUT' and len(parts) == 2:
            assert set(data) == {'cover_ids'}, data          # pictures only, never text / price / file
            by = {c['id']: c for c in product['covers']}
            product['covers'] = [by.pop(i) for i in data['cover_ids'] if i in by] + list(by.values())
        else:
            raise AssertionError((method, path))
        return {'success': True, 'product': copy.deepcopy(product)}


def keep_pictures(client):
    """An older test's Mock client that now keeps the pictures of a Draft, like the real store does."""
    from unittest.mock import Mock
    kept, answer = {}, client.get_product.side_effect

    def get(pid):
        base = answer(pid) if answer else {'id': pid}
        return dict(base, **copy.deepcopy(kept.get(pid, {'covers': [], 'thumbnail_url': None})))

    def upload(pid, path, *, thumbnail=False):
        row = kept.setdefault(pid, {'covers': [], 'thumbnail_url': None})
        link = f'{HOST}{pid}/{len(row["covers"])}.png'
        if thumbnail:
            row['thumbnail_url'] = link
        else:
            row['covers'].append({'id': f'c{len(row["covers"])}', 'url': link, 'type': 'image'})
    client.get_product = Mock(side_effect=get)
    client.upload_image = Mock(side_effect=upload)
    return client
