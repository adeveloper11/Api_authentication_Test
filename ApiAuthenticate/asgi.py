# myproject/asgi.py (New file, or modify existing one)
import os
from channels.routing import ProtocolTypeRouter, URLRouter
from django.core.asgi import get_asgi_application

from core.middleware import TokenAuthMiddlewareStack # Import custom middleware
import core.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ApiAuthenticate.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": TokenAuthMiddlewareStack(
        URLRouter(
            core.routing.websocket_urlpatterns
        )
    ),
})