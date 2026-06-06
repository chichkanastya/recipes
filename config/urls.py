
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from django.contrib.auth import views as auth_views 
from recipes.views import (
    home, get_ingredients, search_recipes, 
    register, add_recipe, toggle_favorite, profile, get_recipe_detail
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    
    path('api/ingredients/', get_ingredients, name='get_ingredients'),
    path('api/recipes/search/', search_recipes, name='search_recipes'),
    path('api/recipes/<int:recipe_id>/', get_recipe_detail, name='recipe_detail'),

    path('register/', register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='recipes/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('profile/', profile, name='profile'),

    path('add-recipe/', add_recipe, name='add_recipe'),
    path('api/recipes/<int:recipe_id>/favorite/', toggle_favorite, name='toggle_favorite'),
    
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)