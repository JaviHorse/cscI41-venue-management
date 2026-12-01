
from datetime import date, datetime

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import (
    Building,
    Agent,
    Venue,
    VenueAssignment,
    Renovation,
    AmenityType,
    VenueAmenity,
    Customer,
    Reservation,
)


class Command(BaseCommand):
    # Populates our database with sample records
    # We can run it using: python manage.py seed_data
    help = "Populate the SQLite database with sample venue management data."

    @transaction.atomic
    def handle(self, *args, **options):

        # Using get_or_create instead of create so we won't keep adding
        # duplicate records every time we run the seed script
        
        # If the ID already exists, Django will just retrieve that record
        # If it doesn't exist, Django will create it using the provided fields
        def seed(model, pk, **fields):
            obj, created = model.objects.get_or_create(
                pk=pk,
                defaults=fields
            )
            return obj, created
        
        # Keep track of how many new records are added per table
        counts = {}

        # 1. BUILDING

        # Start with BUILDING since AGENT and VENUE both reference it
        # Each building has its own ID, name, location, and acquisition date
        # Using 1000001-1000005 as fixed sample IDs for easier referencing later
        buildings = [
            ("1000001", "Ateneo Events Center", "Katipunan Avenue",
             "Loyola Heights", "Quezon City", date(2015, 6, 1)),
            ("1000002", "Rizal Convention Hall", "Ortigas Avenue",
             "San Antonio", "Pasig City", date(2018, 3, 15)),
            ("1000003", "Makati Corporate Center", "Ayala Avenue",
             "Bel-Air", "Makati City", date(2020, 8, 10)),
            ("1000004", "Manila Cultural Center", "Roxas Boulevard",
             "Malate", "Manila", date(2012, 11, 20)),
            ("1000005", "BGC Conference Tower", "5th Avenue",
             "Bonifacio Global City", "Taguig City", date(2022, 1, 5)),
            # Demo assumption: acquisition dates were not supplied.
            ("1000006", "Revana Peak", "81st Street",
             "3rd District", "Metro City", date(2024, 1, 1)),
            ("1000007", "Mavia Center", "Maker Street",
             "4th District", "Metro City", date(2024, 1, 1)),
        ]

        counts["BUILDING"] = 0
        # THIS IS EQUIVALENT TO THE INSERT INTO SINCE ITS DONE IN DJANGO ORM
        # Loop through the sample buildings and insert them
        for pk, name, street, district, city, acquired in buildings:
            _, created = seed(
                Building, pk,
                building_name=name,
                street=street,
                district=district,
                city=city,
                acquisition_date=acquired
            )
            counts["BUILDING"] += created

        # 2. AGENT

        # Each agent is assigned to a building through Building_ID
        # The buildings must already exist before inserting agents kasi we'll run into foreign key issues
        agents = [
            ("1000001", "Maria", "Santos", "1000001"),
            ("1000002", "Juan", "Dela Cruz", "1000002"),
            ("1000003", "Angela", "Reyes", "1000003"),
            ("1000004", "Carlos", "Mendoza", "1000004"),
            ("1000005", "Patricia", "Garcia", "1000005"),
            ("1000006", "Luke", "Mendoza", "1000006"),
            ("1000007", "Giulio", "Zamora", "1000006"),
            ("1000008", "Rebecca", "Miller", "1000007"),
        ]

        counts["AGENT"] = 0

        for pk, first, last, building_id in agents:
            _, created = seed(
                Agent, pk,
                first_name=first,
                last_name=last,
                building_id=building_id
            )
            counts["AGENT"] += created

        # 3. VENUE

        # VENUES ARE LOCATED INSIDE THE BUILDINGS
        # Each venue contains its type, floor, area, and capacity
        # Building_ID tells us which building the venue belongs to
    
        # We'll also use these capacities later when testing
        venues = [
            ("1000001", "Blue Eagle Gym", "Gym", 1, 450.0, 300, "1000001"),
            ("1000002", "Rizal Ballroom", "Ballroom", 2, 300.0, 200, "1000002"),
            ("1000003", "Executive Meeting Room", "Meeting Room", 5, 80.0, 30, "1000003"),
            ("1000004", "Cultural Exhibition Hall", "Exhibition Hall", 1, 600.0, 400, "1000004"),
            ("1000005", "BGC Function Room", "Function Room", 10, 150.0, 100, "1000005"),
            ("2018631", "Agila Room", "Meeting room", "6F", 30.0, 22, "1000006"),
            ("1000006", "Lumina Workstation", "Computer workstations", "5F", 156.0, 50, "1000006"),
            ("1000007", "White Table Pantry", "Pantry", "5F", 82.0, 59, "1000006"),
            # Demo assumptions: floor areas and capacities for these two venues.
            ("1000008", "Maestro Cuisina", "Banquet Hall", "GF", 120.0, 60, "1000006"),
            ("1000009", "Lancasteria Study Halls", "Study Area", "2F", 40.0, 20, "1000007"),
        ]

        counts["VENUE"] = 0

        for pk, name, venue_type, floor, area, capacity, building_id in venues:
            _, created = seed(
                Venue, pk,
                venue_name=name,
                venue_type=venue_type,
                floor=floor,
                floor_area_sqm=area,
                capacity=capacity,
                building_id=building_id
            )
            counts["VENUE"] += created



        # 4. VENUE_ASSIGNMENT

        # This table connects an agent to a  venue
        # It also keeps track of the assignment's start and end dates
        # Since this references both AGENT and VENUE, those two tables need to be populated first
        assignments = [
            ("1000001", date(2026, 9, 1), date(2027, 8, 31), "1000001", "1000001"),
            ("1000002", date(2026, 9, 1), date(2027, 8, 31), "1000002", "1000002"),
            ("1000003", date(2026, 9, 1), date(2027, 8, 31), "1000003", "1000003"),
            ("1000004", date(2026, 9, 1), date(2027, 8, 31), "1000004", "1000004"),
            ("1000005", date(2026, 9, 1), date(2027, 8, 31), "1000005", "1000005"),
            # Demo assumption: assignments start before the 2024 bookings and are open-ended.
            ("1000006", date(2024, 8, 1), None, "1000006", "2018631"),
            ("1000007", date(2024, 8, 1), None, "1000006", "1000006"),
            ("1000008", date(2024, 8, 1), None, "1000006", "1000007"),
            ("1000009", date(2024, 8, 1), None, "1000007", "1000008"),
            ("1000010", date(2024, 8, 1), None, "1000008", "1000009"),
        ]

        counts["VENUE_ASSIGNMENT"] = 0

        for pk, start, end, agent_id, venue_id in assignments:
            _, created = seed(
                VenueAssignment, pk,
                start_date=start,
                end_date=end,
                agent_id=agent_id,
                venue_id=venue_id
            )
            counts["VENUE_ASSIGNMENT"] += created

        # 5. RENOVATION

        # Stores the renovation history
        # Has start, end date, and short description
        # The last record has None as its completion date to signify that its an ongoing renovation
        # Its planned end (Dec 15, 2026) is before that venue's Jan 20, 2027 reservation
        renovations = [
            ("1000001", date(2025, 1, 10), date(2025, 2, 10), date(2025, 2, 10),
             "Sound system upgrade", "1000001"),
            ("1000002", date(2025, 3, 5), date(2025, 3, 31), date(2025, 4, 1),
             "Flooring replacement", "1000002"),
            ("1000003", date(2025, 5, 12), date(2025, 5, 30), date(2025, 5, 30),
             "Lighting improvement", "1000003"),
            ("1000004", date(2025, 7, 1), date(2025, 8, 1), date(2025, 8, 15),
             "Air conditioning upgrade", "1000004"),
            ("1000005", date(2026, 10, 1), date(2026, 12, 15), None,
             "Interior repainting in progress", "1000005"),
            # Demo assumption: start and planned end dates for Agila's ongoing renovation.
            ("1000006", date(2026, 11, 1), date(2026, 12, 31), None,
             None, "2018631"),
        ]

        counts["RENOVATION"] = 0

        for pk, start, planned_end, completed, remarks, venue_id in renovations:
            _, created = seed(
                Renovation, pk,
                date_started=start,
                planned_end_date=planned_end,
                date_completed=completed,
                remarks=remarks,
                venue_id=venue_id
            )
            counts["RENOVATION"] += created


        # 6. AMENITY_TYPE

        # Lists down the amenities that a venue has
        # Separate table so we don't have to repeatedly store the amenity names for every venue
        amenities = [
            ("1000001", "Projector"),
            ("1000002", "Sound System"),
            ("1000003", "Air Conditioning"),
            ("1000004", "Wi-Fi Router"),
            ("1000005", "Conference Tables"),
            ("1000006", "LCD TV"),
            ("1000007", "Table"),
            ("1000008", "Chair"),
            ("1000009", "PC workstations"),
            ("1000010", "Microwave oven"),
            ("1000011", "Coffee press"),
            ("1000012", "Sink"),
            ("1000013", "Plate"),
            ("1000014", "Utensil set"),
            ("1000015", "Long table"),
            ("1000016", "Round table"),
        ]

        counts["AMENITY_TYPE"] = 0

        for pk, name in amenities:
            _, created = seed(
                AmenityType, pk,
                amenity_name=name
            )
            counts["AMENITY_TYPE"] += created




        # 7. VENUE_AMENITY

        # Connect the amenities to the venues that have them
        # Records quantity, description, and installation date
        # Venue_ID references VENUE while Amenity_ID references AMENITY_TYPE
        venue_amenities = [
            ("1000001", "HD projector", 2, date(2025, 2, 15), "1000001", "1000001"),
            ("1000002", "Surround sound speakers", 4, date(2025, 4, 5), "1000002", "1000002"),
            ("1000003", "Ceiling-mounted AC units", 3, date(2025, 6, 1), "1000003", "1000003"),
            ("1000004", "High-speed wireless router", 5, date(2025, 8, 20), "1000004", "1000004"),
            ("1000005", "Modular conference tables", 10, date(2026, 1, 15), "1000005", "1000005"),
            # Demo assumption: August 1, 2024 installation dates. Where only the
            # amenity name was supplied, reuse it for the required description.
            ("1000006", "45-inch widescreen Samsung LCD screen", 1, date(2024, 8, 1), "2018631", "1000006"),
            ("1000007", "8 ft × 3 ft wooden table with glass top", 1, date(2024, 8, 1), "2018631", "1000007"),
            ("1000008", "Micaiah C33 office chair", 22, date(2024, 8, 1), "2018631", "1000008"),
            ("1000009", "PC workstations", 50, date(2024, 8, 1), "1000006", "1000009"),
            ("1000010", "Microwave oven", 2, date(2024, 8, 1), "1000007", "1000010"),
            ("1000011", "Coffee press", 1, date(2024, 8, 1), "1000007", "1000011"),
            ("1000012", "Sink", 2, date(2024, 8, 1), "1000007", "1000012"),
            ("1000013", "Plate", 50, date(2024, 8, 1), "1000007", "1000013"),
            ("1000014", "Utensil set", 80, date(2024, 8, 1), "1000007", "1000014"),
            ("1000015", "Long table", 6, date(2024, 8, 1), "1000007", "1000015"),
            ("1000016", "Round table", 4, date(2024, 8, 1), "1000007", "1000016"),
            ("1000017", "Chair", 65, date(2024, 8, 1), "1000007", "1000008"),
        ]

        counts["VENUE_AMENITY"] = 0

        for pk, description, quantity, installed, venue_id, amenity_id in venue_amenities:
            _, created = seed(
                VenueAmenity, pk,
                description=description,
                quantity=quantity,
                installation_date=installed,
                venue_id=venue_id,
                amenity_id=amenity_id
            )
            counts["VENUE_AMENITY"] += created


        # 8. CUSTOMER
        
        # Sample customers who will be making venue reservations
        # Each customer has their own ID and personal information
        # These records will be referenced later in RESERVATION
        customers = [
            ("1000001", "Javier", "Macasaet", "M", date(2000, 3, 12), "Quezon City"),
            ("1000002", "Gabe", "Labariento", "R", date(1998, 7, 25), "Pasig City"),
            ("1000003", "Erin", "Maranan", "A", date(2001, 1, 8), "Makati City"),
            ("1000004", "CJ", "Landicho", "J", date(1997, 11, 19), "Manila"),
            ("1000005", "Carl", "Basco", "C", date(1999, 5, 30), "Taguig City"),
            ("1000006", "Colleen", "Reyes", "L", date(2002, 7, 17), "Metro"),
        ]

        counts["CUSTOMER"] = 0

        for pk, first, last, middle, birth, location in customers:
            _, created = seed(
                Customer, pk,
                first_name=first,
                last_name=last,
                middle_initial=middle,
                birth_date=birth,
                customer_location=location
            )
            counts["CUSTOMER"] += created

 
        # 9. RESERVATION

        # Insert the sample reservations
        # This is last because each reservation needs a customer and venue thats already in the db

        # Helper function for creating timezone-aware dates
        # Django uses timezone-aware datetimes when USE_TZ is enabled
        def local_dt(year, month, day, hour, minute=0):
            return timezone.make_aware(
                datetime(year, month, day, hour, minute)
            )

        reservations = [
            ("1000001", local_dt(2027, 1, 10, 9),
             local_dt(2027, 1, 10, 12), 150, "1000001", "1000001"),
            ("1000002", local_dt(2027, 1, 12, 13),
             local_dt(2027, 1, 12, 17), 120, "1000002", "1000002"),
            ("1000003", local_dt(2027, 1, 15, 10),
             local_dt(2027, 1, 15, 12), 20, "1000003", "1000003"),
            ("1000004", local_dt(2027, 1, 18, 8),
             local_dt(2027, 1, 18, 16), 250, "1000004", "1000004"),
            ("1000005", local_dt(2027, 1, 20, 14),
             local_dt(2027, 1, 20, 18), 80, "1000005", "1000005"),
            ("1000006", local_dt(2024, 8, 24, 9),
             local_dt(2024, 8, 25, 17), 25, "1000006", "1000006"),
            ("1000007", local_dt(2024, 8, 24, 11),
             local_dt(2024, 8, 25, 19), 25, "1000007", "1000006"),
            ("1000008", local_dt(2024, 8, 25, 19, 30),
             local_dt(2024, 8, 25, 23), 48, "1000008", "1000006"),
            ("1000009", local_dt(2024, 9, 1, 10),
             local_dt(2024, 9, 1, 17), 2, "1000009", "1000006"),
        ]

        counts["RESERVATION"] = 0

        for pk, start, end, participants, venue_id, customer_id in reservations:
            _, created = seed(
                Reservation, pk,
                start_datetime=start,
                end_datetime=end,
                expected_participants=participants,
                venue_id=venue_id,
                customer_id=customer_id
            )
            counts["RESERVATION"] += created


        # SEEDING SUMMARY

        # Display the number of new records inserted into each table
        # This also helps us verify if the script added the expected data
        self.stdout.write(self.style.SUCCESS(
            "\nDatabase seeding completed successfully!"
        ))

        for table, created in counts.items():
            self.stdout.write(
                f"{table}: {created} new record(s)"
            )

        # If we run this script again, the total should be 0
        # since the records already exist in the database
        self.stdout.write(
            f"\nTotal new records: {sum(counts.values())}"
        )
