# core/consumers.py

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser

class OrgChatConsumer(AsyncWebsocketConsumer):
    
    async def connect(self):
        # 1. Check for authentication and organization
        user = self.scope["user"]
        
        if not user or isinstance(user, AnonymousUser) or not user.is_authenticated or not user.organisation:
            # Reject connection if not authenticated or missing organisation
            await self.close()
            return

        # 2. Define the unique group name based on the organization ID
        # e.g., 'org_chat_1', 'org_chat_2'
        self.org_id = user.organisation.id
        self.org_group_name = f'chat_{self.org_id}'

        # 3. Add channel to the organization group (handled by Redis)
        await self.channel_layer.group_add(
            self.org_group_name,
            self.channel_name
        )

        await self.accept()
        print(f"WS CONNECTED: {user.email} joined group {self.org_group_name}")


    async def disconnect(self, close_code):
        # Leave room group
        if hasattr(self, 'org_group_name'):
            await self.channel_layer.group_discard(
                self.org_group_name,
                self.channel_name
            )
        print(f"WS DISCONNECTED from group {self.org_group_name}")


    async def receive(self, text_data):
        """Receives message from WebSocket and sends it to the group."""
        data_json = json.loads(text_data)
        message = data_json.get('message', '')

        # Format the message payload
        payload = {
            'type': 'chat_message', # Method name to call on consumer
            'message': message,
            'sender': self.scope['user'].first_name or self.scope['user'].email,
            'timestamp': str(self.now()),
        }

        # Send message to room group (Redis handles the broadcast)
        await self.channel_layer.group_send(
            self.org_group_name,
            payload
        )

    # Handler for 'chat.message' events received from the group layer (Redis)
    async def chat_message(self, event):
        """Receives message from the group layer and sends it to the WebSocket."""
        # Send data back to the client over WebSocket
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'sender': event['sender'],
            'timestamp': event['timestamp'],
        }))
        
    @database_sync_to_async
    def now(self):
        # Simple utility to get current time (sync-to-async wrapper needed for ORM/utilities)
        from django.utils import timezone
        return timezone.now().strftime("%H:%M:%S")

class OrganisationProductConsumer(AsyncWebsocketConsumer):
    # This consumer will handle real-time updates for a specific organization

    async def connect(self):
        # 1. Get the organization ID (e.g., from the URL or JWT auth, which is complex)
        # For simplicity, let's assume a static room name for now
        self.organisation_name = 'organisation_default_room'
        self.organisation_group_name = 'org_%s' % self.organisation_name

        # 2. Join room group
        await self.channel_layer.group_add(
            self.organisation_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.organisation_group_name,
            self.channel_name
        )

    # Receive message from WebSocket
    async def receive(self, text_data):
        data_json = json.loads(text_data)
        message = data_json['message']
        
        # Example: send message to room group
        await self.channel_layer.group_send(
            self.organisation_group_name,
            {
                'type': 'product_message', # This calls the product_message method below
                'message': message
            }
        )

    # Receive message from room group (Redis)
    async def product_message(self, event):
        message = event['message']

        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'message': message
        }))