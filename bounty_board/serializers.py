"""
bounty_board/serializers.py

Serializers for the Wild West Bounty Board API.
"""
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import serializers
from .models import Bounty


# ---------------------------------------------------------------------------
# Auth serializers
# ---------------------------------------------------------------------------

class UserRegistrationSerializer(serializers.ModelSerializer):
    """Register a new sheriff (user account)."""

    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password', 'password_confirm')
        extra_kwargs = {
            'email': {'required': False},
        }

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError(
                {"password": "Passwords don't match, partner. Try again."}
            )
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )
        return user


# ---------------------------------------------------------------------------
# Bounty serializer
# ---------------------------------------------------------------------------

class BountySerializer(serializers.ModelSerializer):
    """Full serializer for a Bounty record."""

    # Read-only computed fields
    owner = serializers.ReadOnlyField(source='owner.username')
    is_expired = serializers.SerializerMethodField()
    expiry_note = serializers.SerializerMethodField()

    class Meta:
        model = Bounty
        fields = [
            'id',
            'target_name',
            'reward',
            'status',
            'danger_level',
            'dead_or_alive',
            'expires_at',
            'is_expired',
            'expiry_note',
            'description',
            'owner',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at', 'is_expired', 'expiry_note']

    def get_is_expired(self, obj):
        return obj.is_expired

    def get_expiry_note(self, obj):
        if obj.is_expired:
            return (
                f"This bounty lapsed on {obj.expires_at.strftime('%B %d, %Y')}. "
                "The outlaw may have rode off into the sunset."
            )
        if obj.expires_at:
            remaining = obj.expires_at - timezone.now()
            days = remaining.days
            if days == 0:
                return "This bounty expires today — ride fast, partner."
            elif days == 1:
                return "This bounty expires tomorrow."
            else:
                return f"This bounty expires in {days} day(s)."
        return None

    def validate_reward(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "A reward can't be negative, partner. No one pays to keep an outlaw free."
            )
        return value

    def validate_status(self, value):
        allowed = [Bounty.STATUS_WANTED, Bounty.STATUS_CAPTURED]
        if value not in allowed:
            raise serializers.ValidationError(
                f"Status must be one of: {', '.join(allowed)}."
            )
        return value


class BountyListSerializer(BountySerializer):
    """Lighter serializer for list views — drops verbose description."""

    class Meta(BountySerializer.Meta):
        fields = [
            'id',
            'target_name',
            'reward',
            'status',
            'danger_level',
            'dead_or_alive',
            'expires_at',
            'is_expired',
            'expiry_note',
            'owner',
            'created_at',
        ]
