"""
bounty_board/cache_utils.py

Caching helpers for the Bounty Board API.

Strategy:
  - Each authenticated user gets their own cache key for the bounty list.
  - The cache is per-user + per-query-string so filtering still works correctly.
  - Any write operation (POST / PUT / PATCH / DELETE) invalidates the cache
    for that user so the next GET always returns fresh data.
"""
from django.core.cache import cache
from django.conf import settings

CACHE_TIMEOUT = getattr(settings, 'BOUNTY_LIST_CACHE_TIMEOUT', 60 * 5)  # default 5 min
CACHE_KEY_PREFIX = 'bounty_list'


def _make_cache_key(user_id: int, query_string: str = '') -> str:
    """Build a deterministic per-user, per-query cache key."""
    safe_qs = query_string.replace(' ', '_').replace('&', '-').replace('=', '_')
    return f"{CACHE_KEY_PREFIX}:user_{user_id}:{safe_qs}"


def get_cached_bounty_list(user_id: int, query_string: str = ''):
    """Return cached bounty list data or None if cache miss."""
    key = _make_cache_key(user_id, query_string)
    return cache.get(key)


def set_cached_bounty_list(user_id: int, data, query_string: str = ''):
    """Store serialized bounty list data in the cache."""
    key = _make_cache_key(user_id, query_string)
    cache.set(key, data, CACHE_TIMEOUT)


def invalidate_bounty_cache(user_id: int):
    """
    Invalidate ALL cached bounty list entries for a given user.

    Because we may have multiple cache keys per user (one per unique query
    string), we maintain a registry of keys so we can wipe them all at once.
    """
    registry_key = f"{CACHE_KEY_PREFIX}:registry:user_{user_id}"
    registered_keys = cache.get(registry_key) or []

    if registered_keys:
        cache.delete_many(registered_keys)

    # Reset the registry too
    cache.delete(registry_key)


def register_cache_key(user_id: int, query_string: str = ''):
    """
    Add this key to the per-user registry so it can be batch-invalidated later.
    """
    registry_key = f"{CACHE_KEY_PREFIX}:registry:user_{user_id}"
    registered_keys = cache.get(registry_key) or []
    new_key = _make_cache_key(user_id, query_string)
    if new_key not in registered_keys:
        registered_keys.append(new_key)
        cache.set(registry_key, registered_keys, CACHE_TIMEOUT * 2)
