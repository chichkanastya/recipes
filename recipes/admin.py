from django.contrib import admin
from .models import Ingredient, Recipe, RecipeIngredient, Favorite

   
class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1

@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    inlines = [RecipeIngredientInline]

admin.site.register(Ingredient)
admin.site.register(Favorite)