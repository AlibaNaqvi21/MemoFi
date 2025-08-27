
const enableLoader = () => {
  const loader = document.getElementById("loader");
  loader.style.display = "block";
  document.body.style.overflow = "hidden";
}

const disableLoader = () => {
  const loader = document.getElementById("loader");
  loader.style.display = "none";
  document.body.style.overflow = "auto";
}

document.addEventListener("DOMContentLoaded", function () {
  const fileInput = document.getElementById("ultrasound-upload");
  const uploadForm = document.getElementById("upload-form");
  const previewContainer = document.getElementById("preview-container");
  const resultContainer = document.getElementById("results-container");
  disableLoader();
  const resultImage = document.createElement("img");
  resultImage.id = "result-image";

  // Show image preview when file is selected
  fileInput.addEventListener("change", function (event) {
    const file = event.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = function (e) {
        previewContainer.innerHTML = `<img src="${e.target.result}" alt="Image Preview" width="200px">`;
      };
      reader.readAsDataURL(file);
    }
  });

  // Upload file via AJAX
  uploadForm.addEventListener("submit", function (event) {
    event.preventDefault();
    resultContainer.innerHTML = "Loading..."

    let formData = new FormData();
    formData.append("ultrasound", fileInput.files[0]);
    enableLoader();

    fetch("/upload_image", {
      method: "POST",
      body: formData,
    })
      .then((response) => response.json())
      .then((data) => {
        getAllImages();
        disableLoader();
        if (data.prediction) {
          // diaply uncached image
          // <p>Classification Confidence: <strong>${Number(data.classification_confidence).toFixed(2)}%</strong></p>
          // <p>Segmentation Confidence: <strong>${Number(data.masking_confidence).toFixed(2)}%</strong></p>
          resultContainer.innerHTML = `<h3>Prediction: ${data.prediction}</h3>
          ${data.mask_path ? `<img src="${data.url}" alt="Mask" height="300px">` : ""}
          `;
        } else {
          alert("Error: " + data.error);
        }
      })
      .catch((error) => {
        disableLoader();
        console.error("Error:", error)
      });
  });
});
