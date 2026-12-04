from django import forms
from apps.cms.models import ContactMessage

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'phone', 'subject', 'message')
        widgets = {'message': forms.Textarea(attrs={'rows': 5})}
