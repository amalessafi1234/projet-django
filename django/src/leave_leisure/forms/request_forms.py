from django import forms
from leave_leisure.models import LeaveRequest, LeaveType

class LeaveRequestForm(forms.ModelForm):
    leave_type = forms.ModelChoiceField(
        queryset=LeaveType.objects.all(),
        widget=forms.Select(attrs={'class': 'input'})
    )
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': forms.DateInput(attrs={'class': 'input', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'input', 'type': 'date'}),
            'reason': forms.Textarea(attrs={'class': 'textarea', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['leave_type'].widget.attrs.update({'class': 'input'})
        # Optionally filter leave types for the user
        if user and hasattr(user, 'gender') and user.gender != 'F':
            self.fields['leave_type'].queryset = LeaveType.objects.filter(female_only=False)
        else:
            self.fields['leave_type'].queryset = LeaveType.objects.all()