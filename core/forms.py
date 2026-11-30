from django import forms
from django.utils import timezone
from .models import Reservation, Renovation, VenueAmenity
from . import queries


class ReservationForm(forms.ModelForm):
    start_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )
    end_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )

    class Meta:
        model = Reservation
        fields = ['expected_participants']


class VenueFilterForm(forms.Form):
    # Submitted with method="get", so the field names become the URL query string:
    # /venues/?building=...&type=...&min_capacity=...&amenities=...&amenities=...&start=...&end=...
    building = forms.ModelChoiceField(queryset=queries.building_options(), required=False)
    type = forms.ChoiceField(required=False)
    min_capacity = forms.IntegerField(min_value=1, required=False)
    # Checkboxes, so a customer can tick several amenities; a venue must have all of them.
    amenities = forms.ModelMultipleChoiceField(
        queryset=queries.amenity_options(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    start = forms.DateTimeField(
        required=False, widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )
    end = forms.DateTimeField(
        required=False, widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Built per request so newly added venue types show up without a restart.
        self.fields['type'].choices = [('', 'Any type')] + [
            (t, t) for t in queries.venue_type_options()
        ]

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get('start'), cleaned.get('end')
        if bool(start) != bool(end):
            raise forms.ValidationError('Please provide both a start and an end date/time.')
        if start and end and start >= end:
            raise forms.ValidationError('End date/time must be later than start date/time.')
        return cleaned


class RenovationForm(forms.ModelForm):
    class Meta:
        model = Renovation
        fields = ['planned_end_date', 'remarks']
        labels = {'planned_end_date': 'Planned end date'}
        widgets = {
            'planned_end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def clean_planned_end_date(self):
        # Renovations start today (see AgentVenueDetailView), so the planned end can't be in the past.
        planned_end_date = self.cleaned_data['planned_end_date']
        if planned_end_date < timezone.localdate():
            raise forms.ValidationError('The planned end date cannot be in the past.')
        return planned_end_date

class VenueAmenityForm(forms.ModelForm):
    quantity = forms.IntegerField(min_value=1, initial=1)

    class Meta:
        model = VenueAmenity
        fields = ['amenity', 'description', 'quantity', 'installation_date']
        widgets = {
            'installation_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')
        }