from rest_framework import serializers
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import User, UserProfile


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration (relaxed validation for MVP)
    """
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'last_name', 'password', 'password_confirm')
        extra_kwargs = {
            'email': {'required': True},
            'username': {'required': False},
            'first_name': {'required': False, 'allow_blank': True},
            'last_name': {'required': False, 'allow_blank': True},
        }
    
    def validate(self, attrs):
        email = attrs.get('email')
        if not email:
            raise serializers.ValidationError({'email': 'Email is required'})
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': "Passwords don't match"})
        if len(attrs['password']) < 8:
            raise serializers.ValidationError({'password': 'Password must be at least 8 characters'})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm', None)
        password = validated_data.pop('password')
        # Default username to email if not provided
        username = validated_data.get('username') or validated_data.get('email')
        validated_data['username'] = username
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        # Create user profile
        UserProfile.objects.create(user=user)
        return user


class UserLoginSerializer(serializers.Serializer):
    """
    Serializer for user login
    """
    email = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True, style={'input_type': 'password'})
    
    def validate_email(self, value):
        """Validate and normalize email field"""
        if not value:
            raise serializers.ValidationError('Email is required')
        value = str(value).strip()
        if not value:
            raise serializers.ValidationError('Email cannot be empty')
        # Basic email validation
        if '@' not in value:
            raise serializers.ValidationError('Enter a valid email address')
        return value.lower()
    
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        
        if not email or not password:
            raise serializers.ValidationError({
                'detail': 'Both email and password are required'
            })
        
        # Try authenticating with email
        request = self.context.get('request')
        try:
            user = authenticate(request=request, username=email, password=password)
        except Exception as e:
            raise serializers.ValidationError({
                'detail': f'Authentication error: {str(e)}'
            })
        
        if not user:
            raise serializers.ValidationError({
                'detail': 'Invalid email or password'
            })
        
        if not user.is_active:
            raise serializers.ValidationError({
                'detail': 'User account is disabled'
            })
        
        attrs['user'] = user
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile
    """
    class Meta:
        model = UserProfile
        fields = '__all__'
        read_only_fields = ('user', 'created_at', 'updated_at')


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for user data
    """
    full_name = serializers.ReadOnlyField()
    
    class Meta:
        model = User
        fields = (
            'id', 'email', 'username', 'first_name', 'last_name', 'full_name',
            'avatar', 'bio', 'is_verified', 'created_at', 'updated_at',
            'default_language', 'theme_preference', 'auto_translate', 
            'target_language'
        )
        read_only_fields = ('id', 'created_at', 'updated_at', 'is_verified')


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user data
    """
    class Meta:
        model = User
        fields = (
            'first_name', 'last_name', 'avatar', 'bio', 'default_language',
            'theme_preference', 'auto_translate', 'target_language'
        )


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for password change
    """
    old_password = serializers.CharField()
    new_password = serializers.CharField()
    new_password_confirm = serializers.CharField()
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': "New passwords don't match"})
        if len(attrs['new_password']) < 8:
            raise serializers.ValidationError({'new_password': 'Password must be at least 8 characters'})
        return attrs
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Old password is incorrect')
        return value
