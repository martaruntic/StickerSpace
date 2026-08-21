/*
    ========================================
        Author:     Dušica Tasić
        Index:      2023/0429
        Created:    14.04.2026.

        Changes:    Marta Runtić
        Date:       09.07.2026.
        Description: Searching for users by a substring of their username
                    via an AJAX call to the Django backend.
                    Results are displayed on clicking the Search button.
    ========================================
*/

const resultsDiv = document.getElementById('results');
const emptyDiv   = document.getElementById('empty');
const searchBtn  = document.getElementById('searchBtn');
const searchInput = document.querySelector('input[type="text"]');

// Search on button click
searchBtn.addEventListener('click', () => {
    searchUsers();
});

// Search on Enter
searchInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') searchUsers();
});

function searchUsers() {
    const query = searchInput.value.trim();

    resultsDiv.innerHTML = '';
    emptyDiv.style.display = 'none';

    if (query === '') return;

    const csrfToken = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];

    fetch(`/api/search-profiles/?q=${encodeURIComponent(query)}`, {
        method: 'GET',
        headers: { 'X-CSRFToken': csrfToken || '' },
    })
    .then(r => r.json())
    .then(data => {
        if (!data.users || data.users.length === 0) {
            emptyDiv.style.display = 'block';
            return;
        }

        data.users.forEach(user => {
            const div = document.createElement('div');
            div.className = 'userRow';
            div.textContent = user.username;

            div.addEventListener('click', () => {
                window.location.href = `/profile/?user=${encodeURIComponent(user.username)}`;
            });

            resultsDiv.appendChild(div);
        });
    })
    .catch(() => {
        emptyDiv.textContent = 'Error loading users.';
        emptyDiv.style.display = 'block';
    });
}
