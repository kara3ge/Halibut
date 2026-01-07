const contextFileList = document.getElementById('context-file-list');
const uploadButton = document.getElementById('file-submit');
const refreshButton = document.getElementById('file-refresh');
const loadingOverlay = document.getElementById('loading-overlay');

function updateListUI(fileName) {
    const li = document.createElement('li');
    li.textContent = fileName;
    contextFileList.appendChild(li);
}

async function uploadFile(file) {
    loadingOverlay.classList.add('active');
    const formData = new FormData();
    formData.append("files[]", file);
    try {
        const response = await fetch("/api/upload", {method: "POST",body: formData});
        const data = await response.text();
        if (data === "success") {
            updateListUI(file.name);
            alert(`File ${file.name} uploaded successfully.`);
        }
        else {alert("File upload failed. Internal Error.");console.error("Error uploading file:", error);}
    }
    catch (error) {console.error("Error uploading file:", error);alert("An error occurred during file upload.");}
    finally {loadingOverlay.classList.remove('active');}
}

uploadButton.addEventListener('click', () => {
    const fileInput = document.createElement('input');
    fileInput.type = 'file';
    fileInput.multiple = true;
    
    // Listen for file selection
    fileInput.addEventListener('change', async () => {
        for (const file of fileInput.files) {
            //Start Async file upload
            uploadFile(file);
        }
    });

    fileInput.click();
});

refreshButton.addEventListener('click', () => {
    contextFileList.innerHTML = ""; // Clear existing list
    fetch("/uploads/list", {method: "GET"})
        .then(response => response.json())
        .then(data => {
            for (const file of data) {

                updateListUI(file);
            }
        });
});
