from django import forms
from django.utils import timezone
from .models import Order, Reservation


class CustomerOrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer_name', 'customer_email', 'customer_phone', 'notes']
        widgets = {
            'customer_name': forms.TextInput(attrs={'placeholder': 'Your name'}),
            'customer_email': forms.EmailInput(attrs={'placeholder': 'email@example.com'}),
            'customer_phone': forms.TextInput(attrs={'placeholder': 'Phone number'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Any allergy or special request?'}),
        }


class ReservationForm(forms.ModelForm):
    booking_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        initial=timezone.now,
    )

    class Meta:
        model = Reservation
        fields = [
            'customer_name',
            'customer_email',
            'customer_phone',
            'booking_time',
            'party_size',
            'table',
            'special_request',
        ]
        widgets = {
            'special_request': forms.Textarea(attrs={'rows': 3}),
        }
