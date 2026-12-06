const choices = document.querySelectorAll('.planner-choice');
const total = document.getElementById('credit-total');
const selected = document.getElementById('selected-sections');

function updatePreview() {
    let credits = 0;
    selected.replaceChildren();

    for (const choice of choices) {
        if (choice.checked) {
            credits += Number(choice.dataset.credits);
            const item = document.createElement('li');
            item.textContent = choice.dataset.label;
            selected.appendChild(item);
        }
    }

    total.textContent = credits;
}

for (const choice of choices) {
    choice.addEventListener('change', updatePreview);
}

document.getElementById('search').addEventListener('input', (event) => {
    const query = event.target.value.toLowerCase();
    for (const option of document.querySelectorAll('.planner-option')) {
        option.hidden = !option.dataset.search.toLowerCase().includes(query);
    }
});

updatePreview();
