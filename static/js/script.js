
const imageInput = document.getElementById("imageInput");
const imagePreview = document.getElementById("imagePreview");

const previewContainer = document.getElementById("previewContainer");
const fileName = document.getElementById("fileName");

const chooseImageButton = document.getElementById("chooseImageButton");
const removeImageButton = document.getElementById("removeImageButton");

// Open the file picker
chooseImageButton.addEventListener("click", function() {
    imageInput.click();
});

// When an image is selected
imageInput.addEventListener("change", function() {

    const file = imageInput.files[0];

    if (!file) {
        return;
    }

    const allowedTypes = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ];

    if (!allowedTypes.includes(file.type)) {
        alert("Please select a JPG, PNG, or WEBP image.");
        imageInput.value = "";
        previewContainer.hidden = true;
        return;
    }

    // Show the selected image
    imagePreview.src = URL.createObjectURL(file);

    // Display the filename
    fileName.textContent = file.name;

    // Show the preview section
    previewContainer.hidden = false;
});

// Remove the selected image
removeImageButton.addEventListener("click", function() {

    imageInput.value = "";
    imagePreview.src = "";
    previewContainer.hidden = true;

});
