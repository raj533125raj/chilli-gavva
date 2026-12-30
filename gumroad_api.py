"""Official Gumroad API transport. Credentials and server error bodies never escape."""
import copy
import hashlib
import http.client
import json
import math
import re
from pathlib import Path
import time
from urllib import error, parse, request

BASE = 'https://api.gumroad.com/v2'
PART_SIZE = 100 * 1024 * 1024


class APIError(Exception):
    def __init__(self, reason, status=None, refused=False):
        self.reason, self.status = reason, status
        # The shop gave a clear "no" (it understood the request and changed nothing); a lost answer is never this.
        self.refused = bool(refused or status in (400, 404, 409, 413, 415, 422))
        super().__init__(reason)


# What the owner reads instead of the words for programmers. The exact reason stays in the private records.
# The messages about the key (missing, 401, 403, 404) already say what to do and stay as they are.
_PLAIN = tuple((re.compile(rx), words) for rx, words in (
    (r'API limit vachindi \(429\)', 'Gumroad ippudu busy ga undi'),
    (r'API timeout leda network ledu', 'Gumroad nunchi answer raledu (internet leda Gumroad slow ga undi)'),
    (r'API request fail ayindi', 'Gumroad ee pani cheyaledu'),
    (r'API success confirm kaaledu|API response sari ledu|API user field ledu|Product read-back sari ledu|Launch offer readback ledu|Sales pagination sari ledu|'
     r'Products pagination (?:sari ledu|limit vachindi)|(?:Offer codes response|Categories field|Products field|Sales field) (?:sari )?ledu|'
     r'(?:Image upload|Upload) (?:fields|parts|part numbers) (?:sari )?levu|Upload (?:ETag|file_url) ledu', 'Gumroad sari aina answer ivvaledu'),
))


def plain(text):
    """The same message in words the owner knows."""
    for rx, words in _PLAIN:
        text = rx.sub(words, str(text))
    return text


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def https_url(value):
    if not isinstance(value, str):      # a list or a number in a shop answer is no address
        return False
    try:
        url = parse.urlsplit(value)
        return bool(url.scheme == 'https' and url.hostname and not url.username and not url.password)
    except (TypeError, ValueError):
        return False


def has_file(product, name, size):
    """True when the store's own list shows exactly one file with this name (with or without .zip) and size."""
    files = product.get('files') if isinstance(product, dict) else None
    if not isinstance(files, list) or len(files) != 1 or not isinstance(files[0], dict):
        return False
    return files[0].get('name') in (name, Path(name).stem) and files[0].get('size') == size


_PAGES, PAGE_SECONDS = {}, 600        # {(whose shop, product): (when, page)} of this one program run


class Client:
    def __init__(self, token, *, opener=None, sleep=time.sleep, timeout=30):
        self._token = str(token or '').strip()
        self._pages = _PAGES if opener is None else {}
        self._open = opener or request.build_opener(NoRedirect()).open
        self._sleep, self.timeout = sleep, timeout

    def _request(self, method, endpoint, data=None, *, raw=False, unwrapped=False, retry=True):
        if not raw and not self._token:
            raise APIError('token ledu: GitHub secret GUMROAD_ACCESS_TOKEN pettandi')
        url = endpoint if raw else BASE + endpoint
        if not https_url(url):
            raise APIError('API URL sari ledu')
        # Y5-G-1: while the shop answers in a form this code does not know, nothing new is written. Taking something down always works.
        if not raw and method in ('POST', 'PUT') and not endpoint.endswith(('/disable', '/files/abort')):
            import safety_shapes
            words = safety_shapes.held('gumroad')
            if words:
                raise APIError(words, refused=True)
        headers = {'Accept': 'application/json'}
        if raw:
            body = data
        else:
            headers['Authorization'] = 'Bearer ' + self._token
            headers['Content-Type'] = 'application/json'
            body = json.dumps(data).encode() if data is not None else None
        if method != 'GET' and not raw:                       # what we send may change this page: the kept copy is forgotten
            named = re.match(r'/products/([^/?]+)', endpoint)
            self._forget(parse.unquote(named.group(1)) if named else None)
        for attempt in range(4):
            try:
                req = request.Request(url, data=body, method=method, headers=headers)
                with self._open(req, timeout=self.timeout) as response:
                    if raw:
                        etag = response.headers.get('ETag')
                        if not etag:
                            raise APIError('Upload ETag ledu')
                        return etag
                    result = json.loads(response.read())
                if not isinstance(result, dict) or (not unwrapped and result.get('success') is not True):
                    raise APIError('API success confirm kaaledu', refused=isinstance(result, dict) and result.get('success') is False)
                if method == 'GET' and not unwrapped:
                    import safety_shapes
                    part, first = safety_shapes.gumroad_part(endpoint)
                    words = part and safety_shapes.guard(part, result, first=first)
                    if words:
                        raise APIError(words)
                return result
            except error.HTTPError as exc:
                status = exc.code
                exc.close()
                # retry='limit': only "too many requests" is a sure no. After any 5xx the thing may have been made.
                if retry and (status == 429 or 500 <= status <= 599 and retry != 'limit') and attempt < 3:
                    self._sleep(2 ** attempt)
                    continue
                reason = {401: 'token sari ledu (401)', 403: 'scope ledu (403)',
                          404: 'API live lo ledu (404)', 429: 'API limit vachindi (429)'}.get(status, 'API request fail ayindi')
                raise APIError(reason, status) from None
            except (OSError, error.URLError, TimeoutError, http.client.HTTPException):   # the last: an answer cut off in the middle
                # A timed-out create may already exist: never repeat an ambiguous write.
                raise APIError('API timeout leda network ledu') from None
            except (ValueError, TypeError, RecursionError):
                raise APIError('API response sari ledu') from None

    def check_token(self):
        result = self._request('GET', '/user')
        if not isinstance(result.get('user'), dict):
            raise APIError('API user field ledu')
        return result['user']

    def upload_file(self, path):
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
            raise APIError('Upload file ledu')
        size = path.stat().st_size
        start = self._request('POST', '/files/presign', {'filename': path.name, 'file_size': size})
        upload_id, key = start.get('upload_id'), start.get('key')
        try:
            if not isinstance(upload_id, str) or not upload_id or not isinstance(key, str) or not key:
                raise APIError('Upload fields levu')
            parts = start.get('parts')
            count = math.ceil(size / PART_SIZE)
            if not isinstance(parts, list) or len(parts) != count:
                raise APIError('Upload parts sari levu')
            if any(not isinstance(p, dict) for p in parts):
                raise APIError('Upload parts sari levu')
            if any(type(p.get('part_number')) is not int for p in parts):
                raise APIError('Upload part numbers sari levu')
            parts = sorted(parts, key=lambda p: p['part_number'])
            if [p.get('part_number') for p in parts] != list(range(1, count + 1)):
                raise APIError('Upload part numbers sari levu')
            completed = []
            with path.open('rb') as source:
                for part in parts:
                    etag = self._request('PUT', part.get('presigned_url'), source.read(PART_SIZE), raw=True)
                    completed.append({'part_number': part['part_number'], 'etag': etag})
            result = self._request('POST', '/files/complete', {'upload_id': upload_id, 'key': key, 'parts': completed})
            if not https_url(result.get('file_url')):
                raise APIError('Upload file_url ledu')
            return result['file_url']
        except Exception:
            if upload_id and key:
                try:
                    self._request('POST', '/files/abort', {'upload_id': upload_id, 'key': key})
                except APIError:
                    pass
            raise

    def create_product(self, *, name, description, price, file_url, display_name='product.zip',
                       tags=(), currency='usd', permalink='', summary='', taxonomy_id=None, published=False, customizable_price=False):
        if published is not False:
            raise APIError('Create draft maatrame; enable tarvata')
        if type(price) is not int or price < 0 or not https_url(file_url):
            raise APIError('Private listing profile sari ledu')
        data = {'name': name, 'description': description, 'price': price, 'price_currency_type': currency,
                'tags': list(tags)[:5], 'custom_permalink': permalink, 'custom_summary': summary,
                'files': [{'url': file_url, 'display_name': display_name}], 'published': 'false'}
        if customizable_price:
            if price != 0:raise APIError('Free sample minimum must be zero')
            data['customizable_price'] = 'true'
            data['suggested_price_cents'] = 0
        if taxonomy_id is not None:
            data['taxonomy_id'] = taxonomy_id
        for attempt in range(4):
            try:
                result = self._request('POST', '/products', data, retry='limit')
                break
            except APIError as exc:
                if exc.status is None or exc.status < 500 or attempt == 3:
                    raise
                # The shop stumbled. The draft may be there all the same: look first, then ask again.
                made = self._made(permalink, name)
                if made is None:
                    raise
                if made:
                    return made
                self._sleep(2 ** attempt)
        product = result.get('product')
        if not isinstance(product, dict) or not product.get('id'):
            raise APIError('Product id ledu; /autolist off chesi Store drafts chudandi')
        return product

    def _made(self, permalink, name):
        """The unpublished product with this address and name; {} = surely none; None = cannot tell."""
        if not permalink:
            return None
        try:
            rows = [row for row in self.list_products() if row.get('custom_permalink') == permalink
                    or str(row.get('short_url') or '').endswith('/l/' + permalink)]
        except APIError:
            return None
        if not rows:
            return {}
        return rows[0] if len(rows) == 1 and rows[0].get('name') == name and rows[0].get('id') and rows[0].get('published') is not True else None

    def _product(self, method, product_id, suffix=''):
        if not isinstance(product_id, str) or not product_id.strip():
            raise APIError('Product id ledu')
        return self._request(method, '/products/' + parse.quote(product_id, safe='') + suffix)

    def get_product(self, product_id):
        """Always asked from the shop. Every check after a write uses this one."""
        self._pages.pop((self._whose(), product_id), None)
        result = self._product('GET', product_id).get('product')
        if not isinstance(result, dict) or str(result.get('id', '')) != product_id:
            raise APIError('Product read-back sari ledu')
        self._pages[(self._whose(), product_id)] = (time.monotonic(), copy.deepcopy(result))
        return result

    def page(self, product_id):
        """For a look at the whole shop: a page read less than ten minutes ago, when nothing was sent for it since."""
        kept = self._pages.get((self._whose(), product_id))
        if kept and time.monotonic() - kept[0] < PAGE_SECONDS:
            return copy.deepcopy(kept[1])
        return self.get_product(product_id)

    def _whose(self):
        return hashlib.sha256(self._token.encode()).hexdigest()

    def _forget(self, product_id=None):
        for key in [k for k in self._pages if k[0] == self._whose() and product_id in (None, k[1])]:
            self._pages.pop(key, None)

    def update_product(self, product_id, *, name, description):
        """Update copy only: never replace files, URL, price or published state."""
        if not isinstance(product_id,str) or not product_id.strip() or not name or not description:
            raise APIError('Listing copy leda Product id ledu')
        result = self._request('PUT', '/products/' + parse.quote(product_id,safe=''),
                               {'name':name,'description':description}).get('product')
        if not isinstance(result,dict) or str(result.get('id','')) != product_id:
            raise APIError('Updated product confirm kaaledu')
        return result

    def update_listing(self, product_id, **fields):
        allowed = {'name', 'description', 'tags', 'taxonomy_id', 'category', 'custom_summary'}   # B12-I: summary
        if not product_id or not fields or set(fields) - allowed or ('category' in fields and 'taxonomy_id' in fields):
            raise APIError('Listing fields sari levu')
        if 'tags' in fields and (not isinstance(fields['tags'], list) or not 1 <= len(fields['tags']) <= 10):
            raise APIError('Useful tags kavali')
        if any(not 2 <= len(str(tag)) <= 20 for tag in fields.get('tags', ())):      # the shop would refuse every field
            raise APIError('Tag 2-20 aksharalu undali')
        product = self._request('PUT', '/products/' + parse.quote(product_id, safe=''), fields).get('product')
        if not isinstance(product, dict) or str(product.get('id')) != product_id:
            raise APIError('Updated listing confirm kaaledu')
        return product

    def upload_image(self, product_id, path, *, thumbnail=False):
        import base64
        import hashlib
        from PIL import Image
        path = Path(path)
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size < 5 * 1024 * 1024:
            raise APIError('Image file sari ledu')
        with Image.open(path) as image:
            content_type = Image.MIME.get(image.format)
            if content_type not in ('image/png', 'image/jpeg', 'image/gif') or (thumbnail and (image.width != image.height or image.width < 600)):
                raise APIError('Image format leda dimensions sari levu')
            image.verify()
        data = path.read_bytes()
        start = self._request('POST', '/direct_uploads', {'blob': {
            'filename': path.name, 'byte_size': len(data), 'content_type': content_type,
            'checksum': base64.b64encode(hashlib.md5(data).digest()).decode()}}, unwrapped=True, retry=False)
        upload, signed_id = start.get('direct_upload'), start.get('signed_id')
        url, headers = (upload.get('url'), upload.get('headers')) if isinstance(upload, dict) else (None, None)
        if not signed_id or not https_url(url) or not isinstance(headers, dict) or any(k.lower() in ('authorization','cookie','host') for k in headers):
            raise APIError('Image upload fields sari levu')
        try:
            # Exact signed headers, no Bearer token, redirects forbidden, no ambiguous retries.
            with self._open(request.Request(url, data=data, headers=headers, method='PUT'), timeout=self.timeout):
                pass
        except (OSError, error.URLError, ValueError, http.client.HTTPException):
            raise APIError('Image upload fail ayindi') from None
        suffix = '/thumbnail' if thumbnail else '/covers'
        return self._request('POST', '/products/' + parse.quote(product_id, safe='') + suffix,
                             {'signed_blob_id': signed_id}, retry=False)

    def replace_files(self, product_id, path, name):
        """T1-H-1: the product's whole file list becomes this one file; returns the product as it is read back.

        The write is sent once. When its answer is lost the error carries `sent = True`: the file may already be
        live, so the caller looks again later and never repeats it blindly."""
        path = Path(path)
        if not isinstance(product_id, str) or not product_id.strip() or not name or '/' in name:
            raise APIError('Product id leda file name ledu')
        file_url = self.upload_file(path)
        size = path.stat().st_size
        try:
            self._request('PUT', '/products/' + parse.quote(product_id, safe=''),
                          {'files': [{'url': file_url, 'display_name': name}]}, retry=False)
            product = self.get_product(product_id)
        except APIError as exc:
            exc.sent = exc.status is None or exc.status >= 500 or exc.status == 429
            raise
        if not has_file(product, name, size):
            failure = APIError('Kotha file name/size match kaaledu')
            failure.sent = True
            raise failure
        return product

    def add_cover(self, product_id, url):
        if not https_url(url):
            raise APIError('Public cover HTTPS URL ledu')
        return self._request('POST', '/products/' + parse.quote(product_id, safe='') + '/covers', {'url': url}, retry='limit')

    def list_offer_codes(self, product_id):
        result=self._product('GET',product_id,'/offer_codes').get('offer_codes')
        if not isinstance(result,list):raise APIError('Offer codes response sari ledu')
        return result

    def create_offer_code(self, product_id, name, percent, valid_at, expires_at):
        import datetime as dt
        try:
            start=dt.datetime.fromisoformat(valid_at.replace('Z','+00:00'))
            end=dt.datetime.fromisoformat(expires_at.replace('Z','+00:00'))
            if start.tzinfo is None or end.tzinfo is None or end-start!=dt.timedelta(days=7):raise ValueError()
        except (ValueError,TypeError,AttributeError):raise APIError('Launch offer seven-day window kavali') from None
        if type(percent) is not int or not 1<=percent<100 or not re.fullmatch('[A-Za-z0-9]+',name):
            raise APIError('Private launch offer profile sari ledu')
        result=self._request('POST','/products/'+parse.quote(product_id,safe='')+'/offer_codes',
                             {'name':name,'offer_type':'percent','amount_off':percent,'universal':'false',
                              'valid_at':valid_at,'expires_at':expires_at},retry='limit')
        code=result.get('offer_code')
        if not isinstance(code,dict) or not code.get('id'):raise APIError('Launch offer readback ledu')
        return code

    def delete_offer_code(self, product_id, offer_id):
        return self._product('DELETE',product_id,'/offer_codes/'+parse.quote(str(offer_id),safe=''))

    def enable(self, product_id):
        return self._product('PUT', product_id, '/enable')

    def disable(self, product_id):
        return self._product('PUT', product_id, '/disable')

    def delete(self, product_id):
        return self._product('DELETE', product_id)

    def list_categories(self):
        rows = self._request('GET', '/categories').get('categories')
        if not isinstance(rows, list):
            raise APIError('Categories field ledu')
        return rows

    def list_products(self):
        products, cursor, seen = [], None, set()
        for _ in range(100):
            endpoint = '/products' + ('?' + parse.urlencode({'page_key':cursor}) if cursor else '')
            result = self._request('GET',endpoint)
            page = result.get('products')
            if not isinstance(page,list) or any(not isinstance(row,dict) for row in page):
                raise APIError('Products field ledu')
            products.extend(page)
            cursor = result.get('next_page_key')
            if not cursor:
                return products
            if not isinstance(cursor,str) or cursor in seen:
                raise APIError('Products pagination sari ledu')
            seen.add(cursor)
        raise APIError('Products pagination limit vachindi')

    def list_sales(self, after=None, page_key=None, product_id=None):
        params = {k: v for k, v in [('after', after), ('page_key', page_key), ('product_id', product_id)] if v}
        result = self._request('GET', '/sales' + ('?' + parse.urlencode(params) if params else ''))
        if not isinstance(result.get('sales'), list):
            raise APIError('Sales field ledu')
        return result

    # ---- Y6-F: the small calls that other files used to make by hand (shop_plug.LIST) ----
    def set_fields(self, product_id, fields):
        if any('price' in str(key) or str(key) == 'currency' for key in fields):
            raise APIError('Price ee darilo maaradu')            # Y6-J: a price has one door only: set_price, after the owner's yes
        return self._request('PUT', '/products/' + parse.quote(product_id, safe=''), dict(fields))

    def set_price(self, product_id, cents):
        if type(cents) is not int or cents < 0:
            raise APIError('Price sari ledu')
        return self._request('PUT', '/products/' + parse.quote(product_id, safe=''), {'price': cents}, retry=False)

    def order_pictures(self, product_id, ids):
        return self._request('PUT', f'/products/{product_id}', {'cover_ids': list(ids)})

    def remove_picture(self, product_id, picture_id):
        return self._request('DELETE', f'/products/{product_id}/covers/{picture_id}')

    def remove_square(self, product_id):
        return self._request('DELETE', f'/products/{product_id}/thumbnail')

    def make_code(self, product_id, fields):
        """Sent once; the caller reads the codes to see whether it is there."""
        return self._request('POST', '/products/' + parse.quote(product_id, safe='') + '/offer_codes', dict(fields), retry=False)

    def change_code(self, offer_id, fields):
        return self._request('PUT', '/offer_codes/' + parse.quote(str(offer_id), safe=''), dict(fields), retry=False)

    def refund_policy(self):
        return self._request('GET', '/refund_policy').get('refund_policy')

    def set_refund_policy(self, period):
        return self._request('PUT', '/refund_policy', {'refund_period': period})

    def shop_page(self):
        return self._request('GET', '/user/custom_html').get('custom_html') or None

    def check_shop_page(self, text, path='/user/preview_custom_html'):
        return self._request('POST', path, {'custom_html': text})

    def set_shop_page(self, text):
        return self._request('PUT', '/user/custom_html', {'custom_html': text})
