"""
bounty_board/exceptions.py

Wild West-flavoured exception handler.
Every error gets a proper frontier tongue-lashing instead of boring HTTP jargon.
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


# Themed error messages keyed by HTTP status code
THEMED_MESSAGES = {
    400: "Whoa there, partner — your request don't make a lick of sense.",
    401: "This town don't recognize you, stranger. Show your badge (JWT token).",
    403: "That bounty ain't yours to claim, partner. Move along.",
    404: "Outlaw's gone — no record found in these parts.",
    405: "That trail don't exist round here. Check your method, cowboy.",
    429: "Slow down, partner. The sheriff's watching — you're riding too fast.",
    500: "Something's spooked the horses. The server's thrown a shoe.",
}


def themed_exception_handler(exc, context):
    """
    Custom DRF exception handler that wraps standard error responses
    in Wild West-flavoured language while preserving the original detail
    for debugging.
    """
    # Let DRF handle the exception first so we get a Response object
    response = exception_handler(exc, context)

    if response is not None:
        status_code = response.status_code
        original_detail = response.data

        themed_message = THEMED_MESSAGES.get(status_code, "Something went wrong out on the frontier.")

        response.data = {
            'error': themed_message,
            'status_code': status_code,
            'detail': original_detail,
        }

    return response
