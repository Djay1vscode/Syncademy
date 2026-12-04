from django import forms
from .models import Schedule


class ScheduleForm(forms.ModelForm):
    title_color = forms.CharField(
        label="Title text color (HEX)",
        initial="#10e7b7",
        widget=forms.TextInput(attrs={"list": "title-color-palette", "placeholder": "#10e7b7"}),
    )
    days = forms.MultipleChoiceField(
        choices=Schedule.DAYS,
        help_text="Select one or more weekdays (Ctrl/Cmd-click to select multiple).",
        widget=forms.SelectMultiple(attrs={"size": "7"}),
    )

    class Meta:
        model = Schedule
        fields = "__all__"
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["course"].help_text = "Choose a course from the Course Dashboard."
        self.fields["instructor"].help_text = "Assign this schedule to an instructor."
        if self.instance.pk:
            self.initial["days"] = [str(day) for day in self.instance.days]

    def clean_days(self):
        return [int(day) for day in self.cleaned_data["days"]]
