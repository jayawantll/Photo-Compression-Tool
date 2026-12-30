
document.addEventListener("DOMContentLoaded", function () {

    const image = document.getElementById("imageToCrop");
    const cropButton = document.getElementById("cropButton");
    const resetButton = document.getElementById("resetCropButton");
    const croppedPhotoInput = document.getElementById("croppedPhotoInput");

    if (!image || !cropButton || !resetButton || !croppedPhotoInput) {
        console.error("Crop elements not found.");
        return;
    }

    if (typeof Cropper === "undefined") {
        console.error("Cropper.js library is not loaded.");
        return;
    }

    let cropper = null;
    let croppedImageURL = null;

    const originalImageURL = image.src;

    // Initialize cropper
    function initializeCropper() {

        if (cropper) {
            cropper.destroy();
        }

        cropper = new Cropper(image, {
            viewMode: 1,
            dragMode: "crop",
            autoCropArea: 1,
            responsive: true,
            background: false,
            checkOrientation: true,
            guides: true,
            center: true,
            movable: true,
            zoomable: true,
            scalable: false,
            rotatable: false
        });
    }

    // Wait until original image is loaded
    if (image.complete && image.naturalWidth > 0) {
        initializeCropper();
    } else {
        image.addEventListener("load", initializeCropper, { once: true });
    }

    // RESET BUTTON
    resetButton.addEventListener("click", function () {

        croppedPhotoInput.value = "";

        if (croppedImageURL) {
            URL.revokeObjectURL(croppedImageURL);
            croppedImageURL = null;
        }

        if (cropper) {
            cropper.destroy();
            cropper = null;
        }

        image.src = originalImageURL;

        image.onload = function () {
            image.onload = null;
            initializeCropper();
        };
    });

    // CROP BUTTON
    cropButton.addEventListener("click", function () {

        if (!cropper) {
            alert("Please wait for the image to load.");
            return;
        }

        // Get the exact selected crop area
        const croppedCanvas = cropper.getCroppedCanvas({
            imageSmoothingEnabled: true,
            imageSmoothingQuality: "high"
        });

        if (!croppedCanvas) {
            alert("Unable to crop this image.");
            return;
        }

        croppedCanvas.toBlob(function (blob) {

            if (!blob) {
                alert("Unable to create cropped image.");
                return;
            }

            const croppedFile = new File(
                [blob],
                "cropped-image.png",
                { type: "image/png" }
            );

            const dataTransfer = new DataTransfer();
            dataTransfer.items.add(croppedFile);

            croppedPhotoInput.files = dataTransfer.files;

            if (croppedImageURL) {
                URL.revokeObjectURL(croppedImageURL);
            }

            croppedImageURL = URL.createObjectURL(blob);

            // Destroy cropper after saving selected crop
            cropper.destroy();
            cropper = null;

            image.src = croppedImageURL;

        }, "image/png");

    });

});
