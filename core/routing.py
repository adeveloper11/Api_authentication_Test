# core/routing.py
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    # The endpoint doesn't need the org ID in the URL, as it's pulled from the user's object
    re_path(r'ws/chat/$', consumers.OrgChatConsumer.as_asgi()), 
]