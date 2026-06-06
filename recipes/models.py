from django.db import models
import random
from django.utils import timezone
from django.contrib.auth.models import User 

class Ingredient(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # Добавляем поля БЖУ на 100 грамм продукта
    proteins = models.FloatField(default=0.0)
    fats = models.FloatField(default=0.0)
    carbs = models.FloatField(default=0.0)
    calories = models.FloatField(default=0.0) 

    def __str__(self):
        return self.name 
    

class Recipe(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    instructions = models.TextField()
    cooking_time = models.PositiveIntegerField(help_text="Время в минутах", null=True, blank=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, null=True) # Для старых рецептов (по ссылкам)
    image = models.ImageField(upload_to='recipes/', blank=True, null=True) # Для новых рецептов (файлом)
    ingredients = models.ManyToManyField(Ingredient, through='RecipeIngredient')

    def __str__(self):
        return self.title


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)
    amount = models.FloatField(null=True, blank=True)
    unit = models.CharField(max_length=50) # например, "г", "шт", "ст. ложка"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'recipe') 


class EmailVerificationCode(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='verification_code')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def generate_code(self):
        # Генерируем случайный 6-значный код
        self.code = f"{random.randint(100000, 999999)}"
        self.save()
        return self.code

    def is_valid(self):
        # Код действителен, например, 10 минут
        return (timezone.now() - self.created_at).total_seconds() < 600
