from django import forms

from .models import Link


class LinkForm(forms.ModelForm):
    class Meta:
        model = Link
        fields = ['url_destination']  # o dono nunca entra no form
        labels = {'url_destination': 'URL de destino'}
        widgets = {
            'url_destination': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://exemplo.com'}),
        }
