from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.forms.widgets import PasswordInput, Textarea, TextInput
from django.core.exceptions import ValidationError

from core.models import UserProfile, Question, Answer, Tag


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        max_length=128,
        widget=PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
            'autocomplete': 'current-password'
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')

        if username and password:
            self.user = authenticate(username=username, password=password)
            if self.user is None:
                raise forms.ValidationError(
                    'Invalid username or password'
                )

        return cleaned_data


class SignupForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email',
            'autocomplete': 'email'
        })
    )
    first_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name'
        })
    )
    last_name = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name'
        })
    )
    avatar = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control-file',
            'accept': 'image/*'
        })
    )

    class Meta:
        model = UserProfile
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2', 'avatar')
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Username',
                'autocomplete': 'username'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password',
            'autocomplete': 'new-password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password',
            'autocomplete': 'new-password'
        })

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if UserProfile.objects.filter(email=email).exists():
            raise ValidationError('User with this email already exists')
        return email


class QuestionForm(forms.ModelForm):
    tags_input = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter tags separated by commas'
        }),
        label='Tags',
        help_text='Separate tags with commas'
    )

    class Meta:
        model = Question
        fields = ('title', 'content')
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Question title',
                'maxlength': '200'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Detailed description of your question',
                'rows': 6
            }),
        }
        labels = {
            'title': 'Title',
            'content': 'Question text',
        }
        help_texts = {
            'title': 'Briefly formulate your question',
            'content': 'Describe your problem in detail',
        }

    def clean_tags_input(self):
        tags_input = self.cleaned_data.get('tags_input', '')
        tag_names = [tag.strip() for tag in tags_input.split(',') if tag.strip()]
        
        if len(tag_names) > 5:
            raise ValidationError('Maximum number of tags is 5')
        
        for tag_name in tag_names:
            if len(tag_name) > 50:
                raise ValidationError(f'Tag "{tag_name}" is too long (max 50 characters)')
            if not tag_name.isalnum():
                raise ValidationError(f'Tag "{tag_name}" should contain only letters and numbers')
        
        return tags_input

    def save(self, commit=True, author=None):
        question = super().save(commit=False)
        if author:
            question.author = author
        
        if commit:
            question.save()
            
            tags_input = self.cleaned_data.get('tags_input', '')
            if tags_input:
                tag_names = [tag.strip() for tag in tags_input.split(',') if tag.strip()]
                tags = []
                for tag_name in tag_names:
                    tag, created = Tag.objects.get_or_create(name=tag_name)
                    tags.append(tag)
                question.tags.set(tags)
            else:
                question.tags.clear()
        
        return question


class AnswerForm(forms.ModelForm):
    class Meta:
        model = Answer
        fields = ('content',)
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your answer here...',
                'rows': 6,
                'minlength': 10
            }),
        }
        labels = {
            'content': 'Answer',
        }
        help_texts = {
            'content': 'Minimum answer length is 10 characters',
        }

    def __init__(self, *args, **kwargs):
        self.question = kwargs.pop('question', None)
        self.author = kwargs.pop('author', None)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        answer = super().save(commit=False)
        if self.question:
            answer.question = self.question
        if self.author:
            answer.author = self.author
        
        if commit:
            answer.save()
        
        return answer


class VoteForm(forms.Form):
    """Form for voting on questions and answers"""
    VOTE_CHOICES = (
        ('up', 'Upvote'),
        ('down', 'Downvote'),
    )
    
    vote_type = forms.ChoiceField(
        choices=VOTE_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'vote-radio'
        })
    )
    object_type = forms.ChoiceField(
        choices=(('question', 'Question'), ('answer', 'Answer')),
        widget=forms.HiddenInput()
    )
    object_id = forms.IntegerField(widget=forms.HiddenInput())


class ProfileEditForm(forms.ModelForm):
    """Profile edit form"""
    class Meta:
        model = UserProfile
        fields = ('first_name', 'last_name', 'email', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'First Name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Last Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'image/*'
            }),
        }

class ProfileEditFormWithPassword(forms.ModelForm):
    """Profile edit form with password change capability"""
    current_password = forms.CharField(
        label='Current Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter current password to change password'
        }),
        required=False,
        help_text='Required to change password'
    )
    
    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'New password'
        }),
        required=False,
        help_text='At least 8 characters'
    )
    
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new password'
        }),
        required=False
    )

    class Meta:
        model = UserProfile
        fields = ('first_name', 'last_name', 'email', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'First Name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Last Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email'
            }),
            'avatar': forms.FileInput(attrs={
                'class': 'form-control-file',
                'accept': 'image/*'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        
        # Password change validation
        current_password = cleaned_data.get('current_password')
        new_password1 = cleaned_data.get('new_password1')
        new_password2 = cleaned_data.get('new_password2')
        
        # If current password is entered, check if we can change password
        if current_password:
            # Check if current password is correct
            if not self.instance.check_password(current_password):
                raise ValidationError('Incorrect current password')
            
            # Check that both new passwords are entered
            if not new_password1 or not new_password2:
                raise ValidationError('To change password, fill all fields')
            
            # Check that new passwords match
            if new_password1 != new_password2:
                raise ValidationError('New passwords do not match')
            
            # Check password strength
            if len(new_password1) < 8:
                raise ValidationError('New password must be at least 8 characters')
        
        # If new password is entered without current password
        elif new_password1 or new_password2:
            raise ValidationError('To change password, enter current password')
        
        return cleaned_data
    
    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Change password
        new_password1 = self.cleaned_data.get('new_password1')
        if new_password1:
            user.set_password(new_password1)
        
        if commit:
            user.save()
        
        return user

class SearchForm(forms.Form):
    """Search form"""
    q = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control search-input',
            'placeholder': 'Search questions...',
            'aria-label': 'Search'
        })
    )
    search_type = forms.ChoiceField(
        choices=(
            ('all', 'Everywhere'),
            ('title', 'In titles'),
            ('content', 'In content'),
            ('tag', 'By tags'),
        ),
        initial='all',
        widget=forms.RadioSelect(attrs={
            'class': 'search-type-radio'
        })
    )


class MarkCorrectForm(forms.Form):
    """Form for marking correct answer"""
    answer_id = forms.IntegerField(widget=forms.HiddenInput())
    is_correct = forms.BooleanField(required=False, widget=forms.HiddenInput())
