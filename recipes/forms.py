# recipes/forms.py
from django import forms
from django.contrib.auth.models import User 
from django.contrib.auth.forms import UserCreationForm
from .models import Recipe, Ingredient
class RecipeForm(forms.ModelForm):

    ingredients_str = forms.CharField(
        label="Ингредиенты (через запятую)",
        widget=forms.TextInput(attrs={
            'placeholder': 'Пример: Мука, Сахар, Молоко',
            'autocomplete': 'off'
        }),
        required=True
    )

    class Meta:
        model = Recipe
        # Выводим название, описание, ссылку на картинку и файл
        fields = ['title', 'description', 'image_url', 'image']
        labels = {
            'title': 'Название рецепта',
            'description': 'Способ приготовления',
            'image_url': 'Ссылка на картинку (вариант 1)',
            'image': 'Загрузить картинку с устройства (вариант 2)',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Например: Блины домашние'}),
            'description': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Опишите пошагово процесс...'}),
            'image_url': forms.URLInput(attrs={'placeholder': 'https://example.com/image.jpg'}),
        }

class ExtendedRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    # Проверяем, чтобы почта была уникальной
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с такой почтой уже зарегистрирован.")
        return email