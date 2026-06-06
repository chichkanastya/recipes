import requests
import time
from django.core.management.base import BaseCommand
from recipes.models import Recipe, Ingredient, RecipeIngredient 
from deep_translator import GoogleTranslator  

class Command(BaseCommand):
    help = 'Загружает рецепты из API с автоматическим переводом на русский'

    def add_arguments(self, parser):
        parser.add_argument('total', type=int, help='Сколько рецептов скачать')

    def handle(self, *args, **options):
        total = options['total']
        translator = GoogleTranslator(source='en', target='ru')
        
        self.stdout.write(f"Начинаю загрузку и перевод {total} рецептов...")

        for i in range(total):
            url = "https://www.themealdb.com/api/json/v1/1/random.php"
            try:
                time.sleep(0.6) 
                response = requests.get(url)
                meal = response.json()['meals'][0]

                title_ru = translator.translate(meal['strMeal'])
                desc_ru = translator.translate(meal['strInstructions'])

                recipe, created = Recipe.objects.get_or_create(
                    title=title_ru,
                    defaults={
                        'description': desc_ru,
                        'image_url': meal['strMealThumb']  
                    }
                )

                if created:
                    # ИСПРАВЛЕНО: Теперь весь блок находится ВНУТРИ цикла for
                    for j in range(1, 21):
                        ing_en = meal.get(f'strIngredient{j}')
                        measure_en = meal.get(f'strMeasure{j}') 
                        
                        if ing_en and ing_en.strip():
                            ing_ru = translator.translate(ing_en.strip().lower()).capitalize()
                            
                            ingredient, ing_created = Ingredient.objects.get_or_create(name=ing_ru)
                            if ing_created:
                                try:
                                    headers = {
                                        'User-Agent': 'EasyFoodRecipeProject/1.0 (chich@example.com) Python-requests/2.31.0'
                                    }
                                    search_url = f"https://ru.openfoodfacts.org/cgi/search.pl?search_terms={ing_ru}&search_simple=1&action=process&json=1&page_size=1"
                                    response = requests.get(search_url, headers=headers, timeout=5)
                                    if response.status_code == 200:
                                        res = response.json()
                                        if res.get('products'):
                                            nutriments = res['products'][0].get('nutriments', {})
                                            ingredient.proteins = nutriments.get('proteins_100g', 0.0)
                                            ingredient.fats = nutriments.get('fats_100g', 0.0)
                                            ingredient.carbs = nutriments.get('carbohydrates_100g', 0.0)
                                            ingredient.calories = nutriments.get('energy-kcal_100g', 0.0)
                                            ingredient.save()
                                except Exception as e:
                                    self.stdout.write(self.style.WARNING(f"Не удалось загрузить БЖУ для {ing_ru}: {e}"))
                                if not ingredient.proteins and not ingredient.fats and not ingredient.carbs:
                                    ingredient.proteins = 2.0
                                    ingredient.fats = 1.5
                                    ingredient.carbs = 15.0
                                    ingredient.save()    
                            # Логика парсинга веса
                            amount = 100.0  # Дефолтное значение
                            unit = "г"
                            
                            if measure_en and measure_en.strip():
                                measure_ru = translator.translate(measure_en.strip().lower())
                                # Ищем цифры в строке меры
                                digits = ''.join([c for c in measure_ru if c.isdigit() or c == '.'])
                                if digits:
                                    try:
                                        amount = float(digits)
                                    except ValueError:
                                        amount = 100.0
                                unit = measure_ru if measure_ru else "г"

                            # Создаем связь в БД
                            RecipeIngredient.objects.create(
                                recipe=recipe,
                                ingredient=ingredient,
                                amount=amount,
                                unit=unit
                            )    
                    
                    self.stdout.write(self.style.SUCCESS(f'[{i+1}] Добавлен: {title_ru}'))
                else:
                    self.stdout.write(self.style.WARNING(f'[{i+1}] Пропущен (уже есть): {title_ru}'))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Ошибка: {e}"))