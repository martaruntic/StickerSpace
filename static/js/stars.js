/*
    ========================================
        Author:     Dušica Tasić
        Index:      2023/0429
        Created:    14.04.2026.
    ========================================
*/

function createStars() {
    const starContainer = document.getElementById("stars");

    for (let i = 0; i < 150; i++) {
        const star = document.createElement("div");
        star.classList.add("star");

        star.style.top = Math.random() * 100 + "%";
        star.style.left = Math.random() * 100 + "%";

        starContainer.appendChild(star);
    }
}

window.onload = createStars;
