"""
bounty_board/models.py

The Bounty Board — every outlaw posted, every reward posted.
"""
from django.db import models
from django.contrib.auth.models import User


class Bounty(models.Model):
    """
    A single bounty on the board.
    Each bounty belongs to exactly one user (the sheriff who posted it).
    """

    # -----------------------------------------------------------------------
    # Required fields (must match the API spec exactly)
    # -----------------------------------------------------------------------
    target_name = models.CharField(
        max_length=255,
        help_text="The outlaw's name or alias",
    )
    reward = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Gold coins on their head",
    )

    STATUS_WANTED = 'wanted'
    STATUS_CAPTURED = 'captured'
    STATUS_CHOICES = [
        (STATUS_WANTED, 'Wanted — still at large'),
        (STATUS_CAPTURED, 'Captured — brought in'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_WANTED,
    )

    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bounties',
        help_text="The user who posted this bounty",
    )

    # -----------------------------------------------------------------------
    # Creative / extra fields
    # -----------------------------------------------------------------------
    DANGER_LOW = 'low'
    DANGER_MEDIUM = 'medium'
    DANGER_HIGH = 'high'
    DANGER_LEGENDARY = 'legendary'
    DANGER_CHOICES = [
        (DANGER_LOW, 'Low — a pickpocket or petty thief'),
        (DANGER_MEDIUM, 'Medium — armed and unpredictable'),
        (DANGER_HIGH, 'High — known killer'),
        (DANGER_LEGENDARY, 'Legendary — the most dangerous outlaw alive'),
    ]
    danger_level = models.CharField(
        max_length=20,
        choices=DANGER_CHOICES,
        default=DANGER_MEDIUM,
        help_text="Threat rating of the outlaw",
    )

    dead_or_alive = models.BooleanField(
        default=True,
        help_text="True = bounty hunter may bring them in dead or alive. "
                  "False = must be brought in alive.",
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Optional expiry date for this bounty. Past this date the bounty has lapsed.",
    )

    description = models.TextField(
        blank=True,
        default='',
        help_text="Additional notes about the outlaw or the job",
    )

    # -----------------------------------------------------------------------
    # Timestamps
    # -----------------------------------------------------------------------
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Bounty'
        verbose_name_plural = 'Bounties'

    def __str__(self):
        return f"[{self.status.upper()}] {self.target_name} — {self.reward} gold"

    @property
    def is_expired(self):
        """True if the bounty has an expiry date and it has passed."""
        if self.expires_at is None:
            return False
        from django.utils import timezone
        return timezone.now() > self.expires_at
