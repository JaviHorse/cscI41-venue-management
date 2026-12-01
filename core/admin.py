from django.contrib import admin
from .models import Building, Agent, Venue, VenueAssignment, Renovation, AmenityType, VenueAmenity, Customer

# Register your models here.
admin.site.register([Building, Agent, Venue, VenueAssignment, Renovation, AmenityType, VenueAmenity, Customer])
