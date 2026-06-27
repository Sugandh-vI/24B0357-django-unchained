"""
bounty_board/throttles.py

Custom rate-limiting throttle classes with Wild West themed 429 responses.
The sheriff's office only has so much patience for impatient visitors.
"""
from rest_framework.throttling import UserRateThrottle, AnonRateThrottle


class BountyUserThrottle(UserRateThrottle):
    """
    Rate-limit authenticated users.
    Default: 60 requests per minute (configurable via settings).
    """
    scope = 'bounty_user'


class BountyAnonThrottle(AnonRateThrottle):
    """
    Rate-limit anonymous/unauthenticated requests by IP.
    Default: 20 requests per minute (configurable via settings).
    """
    scope = 'bounty_anon'
