"""
Read-only (SELECT) queries used by the views.

Each function returns a Django ORM queryset. Keeping them here lets the views stay
thin and lets `python manage.py export_queries` print the exact SQL for the paper.
Writes (INSERT) go through services.py instead.
"""
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import (
    Agent,
    AmenityType,
    Building,
    Renovation,
    Reservation,
    Venue,
    VenueAmenity,
    VenueAssignment,
)


# ---------- Filter dropdown options (venue list page) ----------

def building_options():
    return Building.objects.order_by('building_name')


def venue_type_options():
    return (
        Venue.objects
        .order_by('venue_type')
        .values_list('venue_type', flat=True)
        .distinct()
    )


def amenity_options():
    return AmenityType.objects.order_by('amenity_name')

# ---------- Agent pages: /agent/ ----------
# Reference used: https://docs.djangoproject.com/en/5.2/topics/db/queries/

def agent_for_user(user):
    """
    Get the agent assigned to the user
    """
    return Agent.objects.filter(profile__user=user).first()

def agent_venues(user, today=None):
    """
    Return the venues that the agent is currently managing.
    """
    today = today or timezone.localdate()

    
    current_assignment = VenueAssignment.objects.filter(
        venue=OuterRef('pk'),                                      # subquery venues using its pk
        agent__profile__user=user,                                 # where the current user is the agent
        start_date__lte=today,                                     # and they started managing it on or before the current date
    ).filter(Q(end_date__isnull=True) | Q(end_date__gte=today))    # make sure that the assignment is still valid

    under_renovation = Renovation.objects.filter(
        venue=OuterRef('pk'),
        date_started__lte=today,
    ).filter(Q(date_completed__isnull=True) | Q(date_completed__gte=today)) 

    return(
        Venue.objects.filter(Exists(current_assignment))
        .annotate(is_under_renovation=Exists(under_renovation))
        .select_related('building')
        .order_by('building__building_name', 'venue_name')
    )

def upcoming_venue_reservations(venue, now=None):
    """
    Return upcoming or ongoing venue reservations 
    """
    now = now or timezone.now()
    return (
        Reservation.objects.filter(venue=venue, end_datetime__gte=now)
        .select_related('customer')
        .order_by('start_datetime') # sort by nearest first
    )

def past_venue_reservations(venue, now=None):
    """
    Return reservations that have already ended
    """
    now = now or timezone.now()
    return (
        Reservation.objects.filter(venue=venue, end_datetime__lt=now)
        .select_related('customer')
        .order_by('-start_datetime') # sort by most recent first
    )

def agent_venue_amenities(user, today=None):
    """
    VenueAmenity records of the agent's managed venues.
    """
    return (
        VenueAmenity.objects
        .filter(venue__in=agent_venues(user, today).values('pk'))
        .select_related('venue', 'amenity')
    )
# ---------- Venue list page: /venues/ ----------

def search_venues(building=None, venue_type=None, min_capacity=None,
                  amenities=None, start=None, end=None):
    """Venues matching the filters; any filter left as None is skipped."""
    venues = Venue.objects.select_related('building')

    if building:
        venues = venues.filter(building=building)
    if venue_type:
        venues = venues.filter(venue_type=venue_type)
    if min_capacity:
        venues = venues.filter(capacity__gte=min_capacity)
    for amenity in amenities or []:
        venues = venues.filter(venue_amenities__amenity=amenity)
    if amenities:
        venues = venues.distinct()

    if start and end:
        # Two time ranges overlap when each one starts before the other ends.
        booked = Reservation.objects.filter(
            venue=OuterRef('pk'),
            start_datetime__lt=end,
            end_datetime__gt=start,
        )
        # Renovations are stored as dates. A finished one ends on Date_Completed;
        # an unfinished one blocks bookings only up to its Planned_End_Date.
        start_day = timezone.localtime(start).date()
        under_renovation = Renovation.objects.filter(
            venue=OuterRef('pk'),
            date_started__lte=timezone.localtime(end).date(),
        ).filter(
            Q(date_completed__gte=start_day)
            | Q(date_completed__isnull=True, planned_end_date__gte=start_day)
        )
        venues = venues.exclude(Exists(booked)).exclude(
            Exists(under_renovation))

    return venues.order_by('building__building_name', 'venue_name')


# ---------- Venue detail page: /venues/<venue_id>/ ----------

def venue_with_building():
    return Venue.objects.select_related('building')


def venue_amenities(venue):
    return (
        VenueAmenity.objects
        .filter(venue=venue)
        .select_related('amenity')
        .order_by('amenity__amenity_name')
    )


def current_agent_assignment(venue, today=None):
    """The agent handling the venue today; an assignment with no End_Date is still ongoing."""
    today = today or timezone.localdate()
    return (
        VenueAssignment.objects
        .filter(venue=venue, start_date__lte=today)
        .filter(Q(end_date__isnull=True) | Q(end_date__gte=today))
        .select_related('agent')
        .order_by('-start_date')
    )


def ongoing_renovations(venue, today=None):
    # "Ongoing" means started and not yet marked complete, even if it runs past its planned end,
    # so the agent can still see it and mark it complete.
    today = today or timezone.localdate()
    return (
        Renovation.objects
        .filter(venue=venue, date_started__lte=today)
        .filter(Q(date_completed__isnull=True) | Q(date_completed__gte=today))
    )


# ---------- Reservation pages: /reservations/ and /reservations/<reservation_id>/ ----------

def customer_reservations(user):
    # User -> Profile -> Customer; returns nothing for accounts that aren't customers.
    return (
        Reservation.objects
        .filter(customer__profile__user=user)
        .select_related('venue__building')
        .order_by('start_datetime')
    )
