
const input = document.getElementById("ingredientsInput");
const titleInput = document.getElementById("titleInput"); 
const suggestions = document.getElementById("suggestions");
const selectedContainer = document.getElementById("selectedIngredientsContainer"); 
const button = document.getElementById("searchBtn");
const resultsContainer = document.getElementById("results");

let allIngredients = [];

async function loadIngredients() {
    try {
        const response = await fetch('/api/ingredients/'); 
        allIngredients = await response.json();
    } catch (error) {
        console.error("Не удалось загрузить ингредиенты:", error);
    }
}
loadIngredients();

input.addEventListener("input", () => {
    const value = input.value.toLowerCase().trim();
    suggestions.innerHTML = ""; 

    if (value.length > 0) {
        const filtered = allIngredients.filter(item => 
            item.name.toLowerCase().includes(value)
        );

        filtered.forEach(item => {
            const div = document.createElement("div");
            div.textContent = item.name;
            div.classList.add("suggestion-item");
            div.onclick = () => addIngredient(item);
            suggestions.appendChild(div);
        });
    }
});

function addIngredient(item) {
   
    if (document.getElementById(`ing-${item.id}`)) {
        input.value = "";
        suggestions.innerHTML = "";
        return;
    }

    const label = document.createElement("label");
    label.className = "ingredient-checkbox-item";
    label.id = `container-${item.id}`; 

   
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = true;
    checkbox.value = item.id;
    checkbox.id = `ing-${item.id}`;
    

    const tag = document.createElement("span");
    tag.className = "recipe-ing-tag";
    tag.style.cursor = "pointer";
    tag.innerHTML = `${item.name} <b style="margin-left:5px; color:#ff6b6b;">×</b>`;
    
    tag.onclick = () => label.remove();

    label.appendChild(checkbox);
    label.appendChild(tag);


    selectedContainer.appendChild(label);
    
    input.value = ""; 
    suggestions.innerHTML = ""; 
}

button.addEventListener("click", async () => {
    const checkboxes = selectedContainer.querySelectorAll('input[type="checkbox"]:checked');
    const ingredientIds = Array.from(checkboxes).map(cb => cb.value);
    const titleValue = titleInput.value.trim();

    if (ingredientIds.length === 0 && titleValue === "") {
        alert("Пожалуйста, выберите ингредиент или введите название блюда!");
        return;
    }

    resultsContainer.innerHTML = "<p>Ищем лучшие рецепты...</p>";

    try {
    
        const response = await fetch(`/api/recipes/search/?ingredients=${ingredientIds.join(',')}&title=${encodeURIComponent(titleValue)}`);
        const recipes = await response.json();

        renderRecipes(recipes);
    } catch (error) {
        resultsContainer.innerHTML = "<p>Ошибка при загрузке данных</p>";
    }
});


function renderRecipes(recipes) {
    if (recipes.length === 0) {
        resultsContainer.innerHTML = "<p>К сожалению, ничего не найдено :(</p>";
        return;
    }

    resultsContainer.innerHTML = recipes.map(recipe => {
        const tagsHtml = recipe.ingredients 
            ? recipe.ingredients.map(ing => `<span class="recipe-ing-tag">${ing.name}</span>`).join("")
            : "";


        const nut = recipe.nutrition;

        const nutritionHtml = nut ? `
            <div class="recipe-nutrition" style="margin-top: 15px; padding: 12px; background: #fdfdfd; border: 1px solid #eef0f2; border-radius: 8px; font-size: 0.9em; color: #555;">
                <b style="color: #333; display: block; margin-bottom: 6px;">Пищевая ценность:</b>
                
                <div style="margin-bottom: 6px;">
                    <span style="color: #666; font-weight: 500;">На 100 г блюда:</span><br>
                    Б: <b>${nut.bju_100g.p}г</b> | 
                    Ж: <b>${nut.bju_100g.f}г</b> | 
                    У: <b>${nut.bju_100g.c}г</b>
                </div>
                
                <div style="border-top: 1px dashed #e2e8f0; padding-top: 6px; margin-top: 6px;">
                    <span style="color: #666; font-weight: 500;">На порцию (~${nut.total_weight} г):</span><br>
                    Б: <b>${nut.total_bju.p}г</b> | 
                    Ж: <b>${nut.total_bju.f}г</b> | 
                    У: <b>${nut.total_bju.c}г</b>
                </div>
            </div>
        ` : '';

        return `
            <div class="recipe-card">
                ${recipe.image_url ? `<img src="${recipe.image_url}" class="recipe-img">` : ''}
                <button type="button" onclick="toggleFav(${recipe.id}, this)" class="fav-btn">❤</button>
                <h3>${recipe.title}</h3>
                <div class="recipe-tags-list">${tagsHtml}</div>
                <div class="recipe-description">${recipe.description}</div>
                
                ${nutritionHtml}
            </div>
        `;
    }).join("");
}


async function toggleFav(id, btn) {
    try {
        const response = await fetch(`/api/recipes/${id}/favorite/`);
        
        if (response.url.includes('/login/')) {
            alert("Пожалуйста, сначала войдите в свой аккаунт!");
            window.location.href = '/login/';
            return;
        }

        const data = await response.json();
        btn.classList.toggle('active', data.status === 'added');
    } catch (error) {
        console.error("Ошибка при работе с избранным:", error);
    }
}