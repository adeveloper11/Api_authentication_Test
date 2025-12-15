# core/middleware.py
from urllib.parse import parse_qs
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

@database_sync_to_async
def get_user_by_token(token_key):
    User = get_user_model()
    try:
        # 1. Validate the JWT token
        access_token = AccessToken(token_key)
        user_id = access_token['user_id']
        
        # 2. Retrieve the user from the database
        return User.objects.get(id=user_id)
    except (User.DoesNotExist, InvalidToken, TokenError, KeyError):
        return AnonymousUser()

class TokenAuthMiddleware:
    """
    Middleware that takes a JWT token from the query string and authenticates the user.
    Usage: ws://127.0.0.1:8000/ws/chat/?token=<JWT_ACCESS_TOKEN>
    """
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        # 1. Get query string from scope
        query_string = scope['query_string'].decode()
        query_params = parse_qs(query_string)
        
        # 2. Extract token
        token = query_params.get('token', [None])[0]
        
        # 3. Authenticate and attach user to scope
        if token:
            scope['user'] = await get_user_by_token(token)
        else:
            scope['user'] = AnonymousUser()

        return await self.inner(scope, receive, send)

# Stack the middleware for use in asgi.py
def TokenAuthMiddlewareStack(inner):
    return TokenAuthMiddleware(inner)