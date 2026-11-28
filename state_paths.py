"""One lexical boundary for private runtime state, including atomic-write siblings.

Use repository-relative paths when available. Absolute and Windows-style paths
are accepted so code-copy and scan callers cannot disagree about separators.
Plaintext state still needs the explicit pre-encryption secret scan.
"""
from pathlib import PurePosixPath


def is_private_state(path):
    parts = PurePosixPath(str(path).replace('\\', '/')).parts
    return (any(part.startswith(('agent_data.db', 'products.tar.gz.enc', 'products.version'))
                or part == '.scheduler_locks' for part in parts)
            or any(parts[i:i + 2] == ('web', 'data') and parts[i + 2].startswith('status.json')
                   for i in range(len(parts) - 2)))
