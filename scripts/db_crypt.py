"""Encrypt or decrypt the agent database with the key in the DB_KEY environment variable.

    DB_KEY=... python3 scripts/db_crypt.py encrypt    # agent_data.db -> agent_data.db.enc
    DB_KEY=... python3 scripts/db_crypt.py decrypt    # agent_data.db.enc -> agent_data.db

Uses the openssl command: AES-256-CBC, PBKDF2 with 200000 iterations, salted. The key is passed to
openssl through an environment variable, never on the command line. Without DB_KEY nothing is read
or written. A failed decrypt leaves no partial file behind. Only the encrypted file goes into git.
"""
import gzip
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import tarfile
import zlib

PLAIN = "agent_data.db"
ENCRYPTED = "agent_data.db.enc"
OPENSSL_ARGS = ["-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-salt"]
KEY_VAR = "DB_KEY"
PRODUCTS = os.path.join("exported_content", "products")
PRODUCTS_ENCRYPTED = "products.tar.gz.enc"


class CryptError(Exception):
    """A clear, safe message. Never contains the key."""


def require_key(environ=None):
    key = (os.environ if environ is None else environ).get(KEY_VAR, "")
    if not key.strip():
        raise CryptError("DB_KEY is not set. Nothing was read or written.")
    return key


def _verify_plaintext(path, plaintext_type):
    try:
        if plaintext_type == "database":
            with open(path, "rb") as plain:
                if plain.read(16) != b"SQLite format 3\x00":
                    raise ValueError
        else:
            with gzip.open(path, "rb") as plain:
                with tarfile.open(fileobj=plain, mode="r|") as archive:
                    for member in archive:
                        pass
                # Read through the gzip trailer to check for truncation or corruption.
                while plain.read(1024 * 1024):
                    pass
    except (OSError, EOFError, ValueError, tarfile.TarError, zlib.error):
        raise CryptError("decrypt failed: the DB_KEY is wrong or the file is damaged.") from None


def _expand(path):
    """A database that was squeezed before encryption (DB_SQUEEZE=1) becomes the plain database again."""
    with open(path, "rb") as squeezed:
        if squeezed.read(2) != b"\x1f\x8b":
            return
    whole = path + ".whole"
    try:
        with gzip.open(path, "rb") as squeezed, open(whole, "wb") as plain:
            shutil.copyfileobj(squeezed, plain, 1024 * 1024)
        os.replace(whole, path)
    except (OSError, EOFError, zlib.error):
        raise CryptError("decrypt failed: the DB_KEY is wrong or the file is damaged.") from None
    finally:
        if os.path.exists(whole):
            os.remove(whole)


def _openssl(mode, src, dst, key, plaintext_type="database"):
    """Run openssl. The key travels in a child environment variable, not in argv."""
    if not os.path.exists(src):
        raise CryptError(f"{os.path.basename(src)} not found. Nothing was written.")
    if shutil.which("openssl") is None:
        raise CryptError("openssl is not installed.")
    dst_dir = os.path.dirname(os.path.abspath(dst))
    fd, tmp = tempfile.mkstemp(prefix=".db-crypt-", dir=dst_dir)
    os.close(fd)
    try:
        env = dict(os.environ)
        env["DB_CRYPT_PASS"] = key
        cmd = ["openssl", "enc", *OPENSSL_ARGS, "-pass", "env:DB_CRYPT_PASS", "-in", src, "-out", tmp]
        if mode == "decrypt":
            cmd.insert(2, "-d")
        result = subprocess.run(cmd, env=env, capture_output=True, check=False)
        if result.returncode != 0:
            raise CryptError("decrypt failed: the DB_KEY is wrong or the file is damaged." if mode == "decrypt"
                             else "encrypt failed.")
        if mode == "decrypt":
            if plaintext_type == "database":
                _expand(tmp)
            _verify_plaintext(tmp, plaintext_type)
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _squeeze(environ):
    """DB_SQUEEZE=1, or the database goes to the release (state_store.DATABASE_MODE); every reader opens both forms."""
    if environ.get("DB_SQUEEZE") == "1":
        return True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isfile(os.path.join(root, "state_store.py")):      # this script alone, copied by a migration helper
        return False
    if root not in sys.path:
        sys.path.insert(0, root)
    import state_store
    return state_store.database_mode(environ) != "git"


def encrypt(src=PLAIN, dst=ENCRYPTED, environ=None):
    key = require_key(environ)
    if not _squeeze(os.environ if environ is None else environ) or not os.path.exists(src):
        _openssl("encrypt", src, dst, key)
        return
    # Every save stays in the git history for ever, so a smaller file counts about a hundred times a day.
    fd, small = tempfile.mkstemp(prefix=".db-small-", dir=os.path.dirname(os.path.abspath(dst)))
    os.close(fd)
    try:
        with open(src, "rb") as plain, open(small, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as squeezed:
            shutil.copyfileobj(plain, squeezed, 1024 * 1024)
        _openssl("encrypt", small, dst, key)
    finally:
        if os.path.exists(small):
            os.remove(small)


def decrypt(src=ENCRYPTED, dst=PLAIN, environ=None):
    _openssl("decrypt", src, dst, require_key(environ))


def _products_archive(source):
    """Build a stable tar.gz of regular product files, without following symlinks."""
    if not os.path.isdir(source):
        raise CryptError("exported_content/products not found. Nothing was written.")
    fd, archive = tempfile.mkstemp(prefix=".products-", suffix=".tar.gz")
    os.close(fd)
    try:
        with open(archive, "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w|") as tar:
                for root, dirs, files in os.walk(source, followlinks=False):
                    dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(root, d)))
                    for name in sorted(files):
                        path = os.path.join(root, name)
                        if os.path.islink(path):
                            raise CryptError("Product bundle contains an unsupported file. Nothing was written.")
                        info = tar.gettarinfo(path, arcname=os.path.relpath(path, source))
                        info.mtime = 0
                        with open(path, "rb") as content:
                            tar.addfile(info, content)
        return archive
    except Exception:
        if os.path.exists(archive):
            os.remove(archive)
        raise


def _same_products(source, archive):
    """True when the archive holds exactly these files (name, rights, every byte). Anything unusual is False: then the
    normal way compresses, compares and complains as always."""
    waiting = {}
    for root, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
        for name in files:
            path = os.path.join(root, name)
            if os.path.islink(path) or not os.path.isfile(path):
                return False
            waiting[os.path.relpath(path, source)] = path
    try:
        with tarfile.open(archive, "r|gz") as tar:
            for member in tar:
                path = waiting.pop(member.name, None)
                if path is None or not member.isfile():
                    return False
                state = os.stat(path)
                if state.st_size != member.size or stat.S_IMODE(state.st_mode) != member.mode:
                    return False
                packed = tar.extractfile(member)
                with open(path, "rb") as handle:
                    while True:
                        left, right = packed.read(1024 * 1024), handle.read(1024 * 1024)
                        if left != right:
                            return False
                        if not left:
                            break
    except (tarfile.TarError, OSError, EOFError, zlib.error):
        return False
    return not waiting


def _nothing_new(source, dst, key):
    if not os.path.isfile(dst) or not os.path.isdir(source):
        return False
    fd, plain = tempfile.mkstemp(prefix=".products-existing-")
    os.close(fd)
    try:
        _openssl("decrypt", dst, plain, key, plaintext_type="archive")
        return _same_products(source, plain)
    except CryptError:
        return False
    finally:
        os.remove(plain)


def pack_products(source=PRODUCTS, dst=PRODUCTS_ENCRYPTED, environ=None):
    key = require_key(environ)
    if _nothing_new(source, dst, key):     # most runs: no compressing, the saved archive stays as it is
        return
    archive = _products_archive(source)
    plain_existing = None
    try:
        if os.path.exists(dst):
            existing_fd, plain_existing = tempfile.mkstemp(prefix=".products-existing-")
            os.close(existing_fd)
            try:
                _openssl("decrypt", dst, plain_existing, key, plaintext_type="archive")
                if _file_digest(archive) == _file_digest(plain_existing):
                    return
            except CryptError:
                pass
        _openssl("encrypt", archive, dst, key)
    finally:
        for path in (archive, plain_existing):
            if path and os.path.exists(path):
                os.remove(path)


def unpack_products(src=PRODUCTS_ENCRYPTED, destination="exported_content/products", environ=None):
    key = require_key(environ)
    fd, archive = tempfile.mkstemp(prefix=".products-unpack-")
    os.close(fd)
    try:
        _openssl("decrypt", src, archive, key, plaintext_type="archive")
        os.makedirs(destination, exist_ok=True)
        with tarfile.open(archive, "r:gz") as tar:
            root = os.path.realpath(destination)
            for member in tar.getmembers():
                target = os.path.realpath(os.path.join(root, member.name))
                if not member.name or os.path.commonpath((root, target)) != root or not member.isfile():
                    raise CryptError("Product bundle contains an unsafe entry. Nothing was extracted.")
            tar.extractall(root)
    except (tarfile.TarError, OSError, ValueError) as error:
        if isinstance(error, CryptError):
            raise
        raise CryptError("Product bundle is damaged. Nothing was extracted.") from error
    finally:
        if os.path.exists(archive):
            os.remove(archive)


def compare_products(src=PRODUCTS_ENCRYPTED, live=None, environ=None):
    """Open the encrypted archive once, from the first to the last byte, and compare every file with the folder `live`.

    The same questions as unpack_products + compare_product_trees (key, damage, unsafe names, every file and no other),
    without writing 300 MB to the disk and without unpacking three times. live=None: only open and check the archive."""
    key = require_key(environ)
    if not os.path.exists(src):
        raise CryptError(f"{os.path.basename(src)} not found. Nothing was written.")
    if shutil.which("openssl") is None:
        raise CryptError("openssl is not installed.")
    command = ["openssl", "enc", "-d", *OPENSSL_ARGS, "-pass", "env:DB_CRYPT_PASS", "-in", src]
    found = {}
    process = subprocess.Popen(command, env=dict(os.environ, DB_CRYPT_PASS=key), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        with process.stdout, gzip.open(process.stdout, "rb") as plain:
            with tarfile.open(fileobj=plain, mode="r|") as archive:
                for member in archive:
                    name = os.path.normpath(member.name)
                    if not member.name or not member.isfile() or os.path.isabs(name) or name.split(os.sep)[0] == "..":
                        raise CryptError("Product bundle contains an unsafe entry. Nothing was extracted.")
                    digest = hashlib.sha256()
                    content = archive.extractfile(member)
                    for chunk in iter(lambda: content.read(1024 * 1024), b""):
                        digest.update(chunk)
                    found[name] = digest.hexdigest()
            while plain.read(1024 * 1024):                  # to the end: only the last bytes prove that nothing is cut
                pass
    except (OSError, EOFError, ValueError, tarfile.TarError, zlib.error):
        raise CryptError("decrypt failed: the DB_KEY is wrong or the file is damaged.") from None
    finally:
        failed = process.wait() != 0
    if failed:
        raise CryptError("decrypt failed: the DB_KEY is wrong or the file is damaged.")
    return live is None or found == _tree(live)


def _file_digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compare_product_trees(left, right):
    """Compare relative file lists and content checksums without revealing file names."""
    return _tree(left) == _tree(right)


def _tree(root):
    """{relative name: check sum} of a product folder."""
    result = {}
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(base, d))]
        for name in files:
            path = os.path.join(base, name)
            if os.path.islink(path):
                raise CryptError("Product tree contains an unsupported file.")
            result[os.path.relpath(path, root)] = _file_digest(path)
    return result


def _delivery_receipt(encrypted):
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # Migration helpers also copy this script into standalone temporary repos.
    if not os.path.isfile(os.path.join(project_root, "product_pipeline.py")):
        return
    sys.path.insert(0, project_root)
    import product_pipeline
    if encrypted:
        product_pipeline.mark_encrypted(archive=PRODUCTS_ENCRYPTED)
    else:
        product_pipeline.encryption_failed()


def main(argv):
    if len(argv) < 2 or argv[1] not in ("encrypt", "decrypt", "pack-products", "unpack-products") or len(argv) > 4:
        print("usage: db_crypt.py encrypt|decrypt|pack-products|unpack-products [path] [destination]", file=sys.stderr)
        return 2
    try:
        if argv[1] == "encrypt":
            encrypt()
        elif argv[1] == "decrypt":
            decrypt()
        elif argv[1] == "pack-products":
            pack_products(*(argv[2:]))
            if len(argv) == 2:
                # The scheduled builder and encryption run in separate processes.
                # Confirm encryption before Save state, then Telegram can deliver
                # the persisted readiness receipt on its next owner inbox cycle.
                _delivery_receipt(encrypted=True)
        else:
            unpack_products(*(argv[2:]))
    except CryptError as error:
        if argv[1] == "pack-products" and len(argv) == 2:
            _delivery_receipt(encrypted=False)
        print(f"db_crypt: {error}", file=sys.stderr)
        return 1
    print(f"db_crypt: {argv[1]} done")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
