"""
bounty_board/views.py

Views for the Wild West Bounty Board API.

Endpoints:
  POST   /api/auth/register/        — Register a new sheriff
  POST   /api/auth/login/           — JWT token pair (via ThemedTokenObtainPairView)
  POST   /api/auth/refresh/         — Refresh access token (via simplejwt default)

  GET    /api/bounties/             — List user's bounties (cached, filterable)
  POST   /api/bounties/             — Post a new bounty (invalidates cache)
  GET    /api/bounties/summary/     — Sheriff's summary stats
  GET    /api/bounties/<id>/        — Get a single bounty (ownership enforced)
  PUT    /api/bounties/<id>/        — Full update (ownership enforced, cache invalidated)
  PATCH  /api/bounties/<id>/        — Partial update (ownership enforced, cache invalidated)
  DELETE /api/bounties/<id>/        — Delete bounty (ownership enforced, cache invalidated)
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.db.models import Sum, Max, Count, Q

from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from django_filters import rest_framework as filters

from .cache_utils import (
    get_cached_bounty_list,
    set_cached_bounty_list,
    invalidate_bounty_cache,
    register_cache_key,
)
from .models import Bounty
from .serializers import BountySerializer, BountyListSerializer, UserRegistrationSerializer
from .throttles import BountyUserThrottle, BountyAnonThrottle


# ---------------------------------------------------------------------------
# Auth Views
# ---------------------------------------------------------------------------

class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Register a new user account (no authentication required).
    """
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]
    throttle_classes = [BountyAnonThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': "Welcome to the frontier, Sheriff! Your account has been created.",
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class ThemedTokenObtainPairView(TokenObtainPairView):
    """
    POST /api/auth/login/
    Returns JWT access + refresh token pair. Uses standard simplejwt logic
    with our themed exception handler wrapping any auth failures.
    """
    throttle_classes = [BountyAnonThrottle]


# ---------------------------------------------------------------------------
# Bounty Filters
# ---------------------------------------------------------------------------

class BountyFilter(filters.FilterSet):
    """Supports ?status=wanted&danger_level=high&ordering=-reward"""
    status = filters.ChoiceFilter(choices=Bounty.STATUS_CHOICES)
    danger_level = filters.ChoiceFilter(choices=Bounty.DANGER_CHOICES)
    min_reward = filters.NumberFilter(field_name='reward', lookup_expr='gte')
    max_reward = filters.NumberFilter(field_name='reward', lookup_expr='lte')
    dead_or_alive = filters.BooleanFilter()

    class Meta:
        model = Bounty
        fields = ['status', 'danger_level', 'dead_or_alive']


# ---------------------------------------------------------------------------
# Bounty List / Create
# ---------------------------------------------------------------------------

class BountyListCreateView(APIView):
    """
    GET  /api/bounties/  — List all bounties for the authenticated user (cached).
    POST /api/bounties/  — Create a new bounty (cache invalidated).

    Query params supported:
      ?status=wanted|captured
      ?danger_level=low|medium|high|legendary
      ?ordering=reward|-reward  (sort by reward ascending / descending)
      ?min_reward=100&max_reward=9999
      ?dead_or_alive=true|false
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [BountyUserThrottle]

    def _build_queryset(self, request):
        qs = Bounty.objects.filter(owner=request.user)

        # Filtering
        status_param = request.query_params.get('status')
        if status_param in [Bounty.STATUS_WANTED, Bounty.STATUS_CAPTURED]:
            qs = qs.filter(status=status_param)

        danger_param = request.query_params.get('danger_level')
        valid_dangers = [d[0] for d in Bounty.DANGER_CHOICES]
        if danger_param in valid_dangers:
            qs = qs.filter(danger_level=danger_param)

        min_reward = request.query_params.get('min_reward')
        if min_reward is not None:
            try:
                qs = qs.filter(reward__gte=Decimal(min_reward))
            except Exception:
                pass

        max_reward = request.query_params.get('max_reward')
        if max_reward is not None:
            try:
                qs = qs.filter(reward__lte=Decimal(max_reward))
            except Exception:
                pass

        doa_param = request.query_params.get('dead_or_alive')
        if doa_param is not None:
            if doa_param.lower() in ('true', '1', 'yes'):
                qs = qs.filter(dead_or_alive=True)
            elif doa_param.lower() in ('false', '0', 'no'):
                qs = qs.filter(dead_or_alive=False)

        # Ordering
        ordering = request.query_params.get('ordering', '-created_at')
        allowed_orderings = ['reward', '-reward', 'created_at', '-created_at', 'target_name', '-target_name']
        if ordering in allowed_orderings:
            qs = qs.order_by(ordering)
        else:
            qs = qs.order_by('-created_at')

        return qs

    def get(self, request, *args, **kwargs):
        query_string = request.META.get('QUERY_STRING', '')
        user_id = request.user.id

        # Try cache first
        cached_data = get_cached_bounty_list(user_id, query_string)
        if cached_data is not None:
            response = Response(cached_data)
            response['X-Cache'] = 'HIT'
            return response

        # Cache miss — hit the database
        qs = self._build_queryset(request)
        serializer = BountyListSerializer(qs, many=True)
        data = serializer.data

        # Store in cache and register key for later invalidation
        set_cached_bounty_list(user_id, data, query_string)
        register_cache_key(user_id, query_string)

        response = Response(data)
        response['X-Cache'] = 'MISS'
        return response

    def post(self, request, *args, **kwargs):
        serializer = BountySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bounty = serializer.save(owner=request.user)

        # Invalidate user's entire bounty list cache
        invalidate_bounty_cache(request.user.id)

        return Response(
            BountySerializer(bounty).data,
            status=status.HTTP_201_CREATED,
        )


# ---------------------------------------------------------------------------
# Sheriff's Summary
# ---------------------------------------------------------------------------

class BountySummaryView(APIView):
    """
    GET /api/bounties/summary/

    Returns aggregate statistics for the requesting user's bounty board:
      - total_bounties
      - total_reward_pool
      - wanted_count
      - captured_count
      - highest_value_target (name + reward)
      - expired_count
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [BountyUserThrottle]

    def get(self, request, *args, **kwargs):
        qs = Bounty.objects.filter(owner=request.user)

        agg = qs.aggregate(
            total_bounties=Count('id'),
            total_reward_pool=Sum('reward'),
            wanted_count=Count('id', filter=Q(status=Bounty.STATUS_WANTED)),
            captured_count=Count('id', filter=Q(status=Bounty.STATUS_CAPTURED)),
            max_reward=Max('reward'),
        )

        # Highest value target
        highest = None
        if agg['max_reward'] is not None:
            top_bounty = qs.filter(reward=agg['max_reward']).first()
            if top_bounty:
                highest = {
                    'id': top_bounty.id,
                    'target_name': top_bounty.target_name,
                    'reward': str(top_bounty.reward),
                    'status': top_bounty.status,
                    'danger_level': top_bounty.danger_level,
                }

        # Count expired bounties
        from django.utils import timezone
        now = timezone.now()
        expired_count = qs.filter(expires_at__isnull=False, expires_at__lt=now).count()

        return Response({
            'sheriff': request.user.username,
            'total_bounties': agg['total_bounties'],
            'total_reward_pool': str(agg['total_reward_pool'] or '0.00'),
            'wanted_count': agg['wanted_count'],
            'captured_count': agg['captured_count'],
            'expired_count': expired_count,
            'highest_value_target': highest,
            'summary': (
                f"Sheriff {request.user.username} has {agg['total_bounties']} bounty/ies posted. "
                f"{agg['wanted_count']} outlaw(s) still wanted, {agg['captured_count']} brought in."
            ),
        })


# ---------------------------------------------------------------------------
# Bounty Detail — Get / Update / Delete (ownership enforced)
# ---------------------------------------------------------------------------

class BountyDetailView(APIView):
    """
    GET    /api/bounties/<id>/  — Retrieve a single bounty (ownership enforced)
    PUT    /api/bounties/<id>/  — Full update (ownership enforced)
    PATCH  /api/bounties/<id>/  — Partial update (ownership enforced)
    DELETE /api/bounties/<id>/  — Delete (ownership enforced)
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [BountyUserThrottle]

    def _get_bounty(self, pk, user):
        """
        Retrieve a bounty by PK.

        - 404 if the bounty does not exist at all (outlaw's gone)
        - 403 if it exists but belongs to another user (ain't yours to claim)

        This two-step approach prevents ID enumeration attacks: a user cannot
        determine whether a bounty exists if they don't own it.
        """
        try:
            bounty = Bounty.objects.get(pk=pk)
        except Bounty.DoesNotExist:
            raise NotFound(
                detail="Outlaw's gone — no record found in these parts."
            )

        if bounty.owner != user:
            # Return 404 rather than 403 to avoid revealing that the record exists
            raise NotFound(
                detail="Outlaw's gone — no record found in these parts."
            )

        return bounty

    def get(self, request, pk, *args, **kwargs):
        bounty = self._get_bounty(pk, request.user)
        serializer = BountySerializer(bounty)
        return Response(serializer.data)

    def put(self, request, pk, *args, **kwargs):
        bounty = self._get_bounty(pk, request.user)
        serializer = BountySerializer(bounty, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        invalidate_bounty_cache(request.user.id)
        return Response(serializer.data)

    def patch(self, request, pk, *args, **kwargs):
        bounty = self._get_bounty(pk, request.user)
        serializer = BountySerializer(bounty, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        invalidate_bounty_cache(request.user.id)
        return Response(serializer.data)

    def delete(self, request, pk, *args, **kwargs):
        bounty = self._get_bounty(pk, request.user)
        target_name = bounty.target_name
        bounty.delete()
        invalidate_bounty_cache(request.user.id)
        return Response(
            {
                'message': f"The bounty on {target_name} has been pulled from the board.",
                'id': pk,
            },
            status=status.HTTP_200_OK,
        )
