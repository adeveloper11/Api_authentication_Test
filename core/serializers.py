# core/serializers.py

from rest_framework import serializers
from .models import CustomUser, Organisation, Product

# 1. Signup Serializer
class SignupSerializer(serializers.ModelSerializer):
    organisation_name = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    class Meta:
        model = CustomUser
        fields = ('email', 'password', 'first_name', 'last_name', 'organisation_name')
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        org_name = validated_data.pop('organisation_name')
        
        # 1. Create Organisation (with a default plan, e.g., Plan.objects.get(name='Free'))
        organisation = Organisation.objects.create(name=org_name)
        
        # 2. Create User
        user = CustomUser.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            organisation=organisation
        )
        
        return user

# 2. Product Serializer
class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'
        read_only_fields = ('organisation',)