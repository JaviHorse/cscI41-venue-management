from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from .validators import validate_not_future, validate_past_date, seven_digit_id_validator

# 1. BUILDING
class Building(models.Model):
    building_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Building_ID'
    )
    building_name = models.CharField(max_length=100, db_column='Building_Name')
    street = models.CharField(max_length=100, db_column='Street')
    district = models.CharField(max_length=50, db_column='District')
    city = models.CharField(max_length=50, db_column='City')
    acquisition_date = models.DateField(
        validators=[validate_not_future],
        db_column='Acquisition_Date')

    class Meta:
        db_table = 'BUILDING'

    def __str__(self):
        return self.building_name


# 2. AGENT
class Agent(models.Model):
    agent_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Agent_ID'
    )
    first_name = models.CharField(max_length=50, db_column='First_Name')
    last_name = models.CharField(max_length=50, db_column='Last_Name')
    building = models.ForeignKey(
        Building,
        on_delete=models.PROTECT,
        related_name='agents',
        db_column='Building_ID'
    )

    class Meta:
        db_table = 'AGENT'

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# 3. VENUE
class Venue(models.Model):
    venue_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Venue_ID'
    )
    venue_name = models.CharField(max_length=100, db_column='Venue_Name')
    venue_type = models.CharField(max_length=100, db_column='Venue_Type')
    floor = models.CharField(max_length=5, db_column='Floor')
    floor_area_sqm = models.FloatField(db_column='Floor_Area_Sqm')
    capacity = models.PositiveIntegerField(db_column='Capacity')
    building = models.ForeignKey(
        Building,
        on_delete=models.PROTECT,
        related_name='venues',
        db_column='Building_ID'
    )

    class Meta:
        db_table = 'VENUE'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(floor_area_sqm__gt=0),
                name='venue_positive_floor_area'
            ),
            models.CheckConstraint(
                condition=models.Q(capacity__gt=0),
                name='venue_positive_capacity'
            ),
        ]

    def __str__(self):
        return self.venue_name


# 4. VENUE_ASSIGNMENT
class VenueAssignment(models.Model):
    assignment_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Assignment_ID'
    )
    start_date = models.DateField(db_column='Start_Date')
    end_date = models.DateField(
        null=True,
        blank=True,
        db_column='End_Date'
    )
    agent = models.ForeignKey(
        Agent,
        on_delete=models.PROTECT,
        related_name='venue_assignments',
        db_column='Agent_ID'
    )
    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name='assignments',
        db_column='Venue_ID'
    )

    class Meta:
        db_table = 'VENUE_ASSIGNMENT'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(end_date__gte=models.F('start_date')),
                name='assignment_valid_dates'
            )
        ]

    #Prevents the agents assignment from overlapping
    def clean(self):
        #Kailangan ng start date and venue before looking for the overlaps
        if not self.start_date:
            return
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValidationError({'end_date': 'End date cannot precede start date.'})
        if not self.venue_id:
            return
        #Find assignments that are still active based sa start date
        overlaps = VenueAssignment.objects.filter(venue_id=self.venue_id).filter(
            models.Q(end_date__isnull=True) | models.Q(end_date__gte=self.start_date)
        )
        if self.end_date is not None:
            overlaps = overlaps.filter(start_date__lte=self.end_date) #An assignment starting after this date cannot overlap
        if not self._state.adding:
            overlaps = overlaps.exclude(pk=self.pk)
        #When editing, it skips this assignment para it wont conflict with itself with the overlap logic
        if overlaps.exists():
            raise ValidationError('This venue already has an assignment during these dates.')

    def __str__(self):
        return f"{self.agent} - {self.venue}"


# 5. RENOVATION
class Renovation(models.Model):
    renovation_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Renovation_ID'
    )
    date_started = models.DateField(
        default=timezone.localdate,
        validators=[validate_not_future],
        db_column='Date_Started'
        )
    # The day the agent expects the work to end. Until the renovation is marked complete,
    # bookings are blocked only up to this date, not indefinitely.
    planned_end_date = models.DateField(db_column='Planned_End_Date')
    date_completed = models.DateField(
        null=True,
        blank=True,
        db_column='Date_Completed'
    )
    remarks = models.CharField(
        max_length=200,
        null=True,
        blank=True,
        db_column='Remarks'
    )
    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name='renovations',
        db_column='Venue_ID'
    )

    class Meta:
        db_table = 'RENOVATION'
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(date_completed__isnull=True) |
                    models.Q(date_completed__gte=models.F('date_started'))
                ),
                name='renovation_valid_dates'
            ),
            models.CheckConstraint(
                condition=models.Q(planned_end_date__gte=models.F('date_started')),
                name='renovation_valid_planned_end'
            ),
        ]

    def __str__(self):
        return f"Renovation {self.renovation_id} - {self.venue}"


# 6. AMENITY_TYPE
class AmenityType(models.Model):
    amenity_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Amenity_ID'
    )
    amenity_name = models.CharField(
        max_length=50,
        db_column='Amenity_Name'
    )

    class Meta:
        db_table = 'AMENITY_TYPE'

    def __str__(self):
        return self.amenity_name


# 7. VENUE_AMENITY
class VenueAmenity(models.Model):
    venue_amenity_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Venue_Amenity_ID'
    )
    description = models.CharField(max_length=150, db_column='Description')
    quantity = models.PositiveIntegerField(
        default=1,
        db_column='Quantity'
    )
    
    installation_date = models.DateField(
        default=timezone.localdate,
        validators=[validate_not_future],
        db_column='Installation_Date'
    )
    
    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name='venue_amenities',
        db_column='Venue_ID'
    )
    amenity = models.ForeignKey(
        AmenityType,
        on_delete=models.PROTECT,
        related_name='venue_amenities',
        db_column='Amenity_ID'
    )

    class Meta:
        db_table = 'VENUE_AMENITY'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='venue_amenity_positive_quantity'
            )
        ]

    def __str__(self):
        return f"{self.venue} - {self.amenity}"


# 8. CUSTOMER
class Customer(models.Model):
    customer_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Customer_ID'
    )
    first_name = models.CharField(max_length=50, db_column='First_Name')
    last_name = models.CharField(max_length=50, db_column='Last_Name')
    middle_initial = models.CharField(
        max_length=2,
        null=True,
        blank=True,
        default=None,
        db_column='Middle_Initial'
    )
    birth_date = models.DateField(
        validators=[validate_past_date],
        db_column='Birth_Date'
    )
    customer_location = models.CharField(
        max_length=100,
        db_column='Customer_Location'
    )

    class Meta:
        db_table = 'CUSTOMER'

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# 9. RESERVATION
class Reservation(models.Model):
    reservation_id = models.CharField(
        max_length=7,
        primary_key=True,
        validators=[seven_digit_id_validator],
        db_column='Reservation_ID'
    )
    start_datetime = models.DateTimeField(db_column='Start_DateTime')
    end_datetime = models.DateTimeField(db_column='End_DateTime')
    expected_participants = models.PositiveIntegerField(
        default=1,
        db_column='Expected_Participants'
    )
    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name='reservations',
        db_column='Venue_ID'
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='reservations',
        db_column='Customer_ID'
    )

    class Meta:
        db_table = 'RESERVATION'
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    end_datetime__gt=models.F('start_datetime')
                ),
                name='reservation_valid_dates'
            ),
            models.CheckConstraint(
                condition=models.Q(expected_participants__gt=0),
                name='reservation_positive_participants'
            )
        ]

    def __str__(self):
        return f"Reservation {self.reservation_id}"
