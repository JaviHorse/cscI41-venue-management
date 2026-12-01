from django.contrib import admin
from .models import Building, Agent, Venue, VenueAssignment, AmenityType, VenueAmenity, Customer

# Register your models here.
admin.site.register([Building, Agent, Venue, VenueAssignment, AmenityType, VenueAmenity, Customer])
