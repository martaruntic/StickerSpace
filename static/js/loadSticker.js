/*
    ========================================
        Author:     Dušica Tasić
        Index:      2023/0429
        Created:    14.04.2026.
    ========================================
*/

const loadBtn = document.getElementById("loadBtn");
const fileInput = document.getElementById("fileInput");
const previewImg = document.getElementById("preview-sticker");

loadBtn.addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = function(e) {
        previewImg.src = e.target.result;
    };
    reader.readAsDataURL(file);
});