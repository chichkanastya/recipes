from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.http import JsonResponse
from django.db.models import Q
from django.db.models.functions import Lower
from .models import Ingredient, Recipe, Favorite, RecipeIngredient
from .forms import RecipeForm
import requests
from deep_translator import GoogleTranslator
import re


def home(request):
    return render(request, 'recipes/index.html')


def get_ingredients(request):
    ingredients = Ingredient.objects.all().values('id', 'name')
    return JsonResponse(list(ingredients), safe=False)


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():  
            user = form.save()
            login(request, user) 
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'recipes/register.html', {'form': form})


@login_required
def profile(request):
    my_recipes = Recipe.objects.filter(author=request.user)
    favorites = Favorite.objects.filter(user=request.user).select_related('recipe')
    return render(request, 'recipes/profile.html', {
        'my_recipes': my_recipes,
        'favorites': favorites
    })


@login_required
def toggle_favorite(request, recipe_id):
    recipe = get_object_or_404(Recipe, id=recipe_id)
    fav, created = Favorite.objects.get_or_create(user=request.user, recipe=recipe)
    if not created:
        fav.delete()
        return JsonResponse({'status': 'removed'})
    return JsonResponse({'status': 'added'})


def fetch_recipe_from_web(query_text):
    clean_query = query_text.strip()
    if not clean_query:
        return []

    url = "https://ru.openfoodfacts.org/cgi/search.pl"
    
    params = {
        'search_terms': clean_query,
        'search_simple': 1,
        'action': 'process',
        'json': 1,
        'page_size': 5
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        if response.status_code != 200:
            return []
        data = response.json()
    except Exception:
        return []

    products = data.get('products', [])
    if not products:
        return []

    web_recipes_list = []

    for item in products:
        title = item.get('product_name_ru') or item.get('product_name')
        if not title:
            continue

        nutriments = item.get('nutriments', {})
        
        bju_p_100 = nutriments.get('proteins_100g', 0.0)
        bju_f_100 = nutriments.get('fat_100g', 0.0)
        bju_c_100 = nutriments.get('carbohydrates_100g', 0.0)

        ingredients_text = item.get('ingredients_text_ru') or item.get('ingredients_text', 'Специи, вода, соль')
        
        raw_ingredients = ingredients_text.split(',')
        parsed_ingredients = []
        
        total_weight = 400.0
        
        for ing in raw_ingredients:
            clean_ing = ing.strip().strip('*._').capitalize()
            if clean_ing:
                parsed_ingredients.append({'name': clean_ing})

        total_p = (bju_p_100 / 100.0) * total_weight
        total_f = (bju_f_100 / 100.0) * total_weight
        total_c = (bju_c_100 / 100.0) * total_weight

        image_url = item.get('image_front_url') or item.get('image_small_url') or ''

        web_recipes_list.append({
            'id': f"web_{item.get('_id', '0000')}",
            'title': title,
            'description': f"Качественное готовое блюдо. Содержит: {ingredients_text[:150]}...",
            'image_url': image_url,
            'ingredients': parsed_ingredients[:10],
            'nutrition': {
                'total_weight': round(total_weight, 1),
                'total_bju': {
                    'p': round(total_p, 1), 
                    'f': round(total_f, 1), 
                    'c': round(total_c, 1)
                },
                'bju_100g': {
                    'p': round(bju_p_100, 1),
                    'f': round(bju_f_100, 1),
                    'c': round(bju_c_100, 1)
                }
            }
        })

    return web_recipes_list


def search_recipes(request):
    title_query = request.GET.get('title', '').strip().lower()
    
    raw_ingredients = request.GET.getlist('ingredients')
    if not raw_ingredients or (len(raw_ingredients) == 1 and ',' in raw_ingredients[0]):
        raw_ingredients = request.GET.get('ingredients', '').split(',')
        
    ingredient_ids = [ing.strip() for ing in raw_ingredients if ing.strip()]

    recipes_queryset = Recipe.objects.all().prefetch_related('ingredients')

    if title_query:
        recipes_queryset = recipes_queryset.filter(title__icontains=title_query)

    if ingredient_ids:
        for ing_id in ingredient_ids:
            if ing_id.isdigit():
                recipes_queryset = recipes_queryset.filter(ingredients__id=int(ing_id))
            else:
                recipes_queryset = recipes_queryset.filter(ingredients__name__icontains=ing_id)

    filtered_recipes = list(recipes_queryset.distinct())

    local_data = []
    for recipe in filtered_recipes:
        recipe_ingredients = RecipeIngredient.objects.filter(recipe=recipe).select_related('ingredient')
        
        total_weight = 0
        total_p = total_f = total_c = 0

        for ri in recipe_ingredients:
            weight = ri.amount if ri.amount else 0
            total_weight += weight
            total_p += (ri.ingredient.proteins / 100) * weight
            total_f += (ri.ingredient.fats / 100) * weight
            total_c += (ri.ingredient.carbs / 100) * weight

        if total_weight > 0:
            bju_p_100 = (total_p / total_weight) * 100
            bju_f_100 = (total_f / total_weight) * 100
            bju_c_100 = (total_c / total_weight) * 100
        else:
            bju_p_100 = bju_f_100 = bju_c_100 = 0

        image_url = recipe.image.url if recipe.image else recipe.image_url

        local_data.append({
            'id': recipe.id,
            'title': recipe.title,
            'description': recipe.description,
            'image_url': image_url,
            'ingredients': list(recipe.ingredients.values('name')), 
            'nutrition': {
                'total_weight': round(total_weight, 1),
                'total_bju': {'p': round(total_p, 1), 'f': round(total_f, 1), 'c': round(total_c, 1)},
                'bju_100g': {'p': round(bju_p_100, 1), 'f': round(bju_f_100, 1), 'c': round(bju_c_100, 1)}
            }
        })

    web_data = []
    if request.GET.get('title', '').strip():
        web_data = fetch_recipe_from_web(request.GET.get('title', ''))

    final_data = local_data + web_data

    return JsonResponse(final_data, safe=False)


@login_required
def add_recipe(request):
    if request.method == 'POST':
        form = RecipeForm(request.POST, request.FILES)
        if form.is_valid():
            recipe = form.save(commit=False)
            recipe.author = request.user
            recipe.save() 

            raw_ingredients = form.cleaned_data['ingredients_str']
            ingredients_list = [name.strip().capitalize() for name in raw_ingredients.split(',') if name.strip()]

            for ing_name in ingredients_list:
                ingredient, created = Ingredient.objects.get_or_create(name=ing_name)
                RecipeIngredient.objects.get_or_create(
                    recipe=recipe,
                    ingredient=ingredient,
                    defaults={'amount': 100.0, 'unit': 'г'}
                )

            return redirect('profile')
    else:
        form = RecipeForm()
        
    return render(request, 'recipes/add_recipe.html', {'form': form})


def get_recipe_detail(request, recipe_id):
    recipe = get_object_or_404(Recipe, id=recipe_id)
    
    recipe_ingredients = RecipeIngredient.objects.filter(recipe=recipe).select_related('ingredient')
    
    total_weight = 0
    total_p = total_f = total_c = 0

    for ri in recipe_ingredients:
        weight = ri.amount if ri.amount else 0
        total_weight += weight
        total_p += (ri.ingredient.proteins / 100) * weight
        total_f += (ri.ingredient.fats / 100) * weight
        total_c += (ri.ingredient.carbs / 100) * weight

    bju = {
        'total_weight': round(total_weight, 1),
        'bju_100g': {
            'p': round((total_p / total_weight * 100), 1) if total_weight > 0 else 0,
            'f': round((total_f / total_weight * 100), 1) if total_weight > 0 else 0,
            'c': round((total_c / total_weight * 100), 1) if total_weight > 0 else 0
        }
    }

    image_url = recipe.image.url if recipe.image else recipe.image_url

    data = {
        'id': recipe.id,
        'title': recipe.title,
        'description': recipe.description,
        'image_url': image_url,
        'ingredients': [
            {'name': ri.ingredient.name, 'amount': ri.amount, 'unit': ri.unit} 
            for ri in recipe_ingredients
        ],
        'nutrition': bju
    }
    return JsonResponse(data)