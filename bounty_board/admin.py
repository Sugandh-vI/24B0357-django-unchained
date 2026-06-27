"""
bounty_board/admin.py

Register bounty models with the Django admin for easy inspection.
"""
from django.contrib import admin
from .models import Bounty


@admin.register(Bounty)
class BountyAdmin(admin.ModelAdmin):
    list_display = ['id', 'target_name', 'reward', 'status', 'danger_level', 'dead_or_alive', 'owner', 'expires_at', 'created_at']
    list_filter = ['status', 'danger_level', 'dead_or_alive', 'owner']
    search_fields = ['target_name', 'description']
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
