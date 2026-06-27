"""
bounty_board/urls.py

URL routes for the Bounty Board app.
Note: these are mounted at /api/bounties/ in the project urls.py,
so paths here are relative to that prefix.
"""
from django.urls import path
from .views import BountyListCreateView, BountyDetailView, BountySummaryView

urlpatterns = [
    # GET  /api/bounties/          — list (cached, filterable)
    # POST /api/bounties/          — create (cache invalidated)
    path('', BountyListCreateView.as_view(), name='bounty-list-create'),

    # GET  /api/bounties/summary/  — sheriff's aggregate stats
    path('summary/', BountySummaryView.as_view(), name='bounty-summary'),

    # GET    /api/bounties/<id>/   — retrieve (ownership enforced)
    # PUT    /api/bounties/<id>/   — full update (ownership + cache invalidated)
    # PATCH  /api/bounties/<id>/   — partial update (ownership + cache invalidated)
    # DELETE /api/bounties/<id>/   — delete (ownership + cache invalidated)
    path('<int:pk>/', BountyDetailView.as_view(), name='bounty-detail'),
]
