/*
    ========================================
        Author:     Dušica Tasić
        Index:      2023/0429
        Created:    14.04.2026.
    ========================================
*/

const preview = document.getElementById("image-preview");
const previewImg = document.getElementById("preview-img");

document.querySelectorAll(".clickable").forEach(img => {
    img.addEventListener("click", () => {
        preview.style.display = "flex";
        previewImg.src = img.src;
    });
});

preview.addEventListener("click", () => {
    preview.style.display = "none";
});