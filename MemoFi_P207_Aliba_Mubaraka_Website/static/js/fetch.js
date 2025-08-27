const resultsCount = document.getElementById('results-count');
const resultsTable = document.getElementById('results-list'); //ul
const resultContainer = document.getElementById('prev-results-container')

const fetchImage = id => {
    if (!id) return;
    enableLoader();
    resultContainer.innerHTML = "Loading..."
    fetch(`/get-result/${id}`)
        .then(response => response.json())
        .then(data => {
            resultContainer.innerHTML = `<img src="${data.url}" alt="Mask" height="300px">`
        }).finally(disableLoader);
}

const getAllImages = () => {
    if (!resultsCount) return;
    enableLoader();
    fetch('/all_results')
        .then(response => response.json())
        .then(data => {
            const manipulatedData = data.map(item => {
                const unix = String(item).split(".")[0];
                const date = new Date(unix * 1000);
                return {
                    id: item,
                    date: date.toLocaleString(),
                };
            });
            resultsCount.innerHTML = `Found ${manipulatedData.length} images with current user:`;
            resultsTable.innerHTML = manipulatedData.map(item => {
                return `<li class="list-group-item" onclick='fetchImage("${item.id}")'>
                            <span>${item.date}</span>
                            <div class="icon" style="color: rgb(0, 0, 0);"><svg stroke="currentColor" fill="currentColor" stroke-width="0" viewBox="0 0 448 512" height="20px" width="20px" xmlns="http://www.w3.org/2000/svg"><path d="M438.6 278.6c12.5-12.5 12.5-32.8 0-45.3l-160-160c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3L338.8 224 32 224c-17.7 0-32 14.3-32 32s14.3 32 32 32l306.7 0L233.4 393.4c-12.5 12.5-12.5 32.8 0 45.3s32.8 12.5 45.3 0l160-160z"></path></svg></div>
                        </li>`;
            }).join('');
            console.log(manipulatedData)
        })
        .catch(error => console.error('Error fetching images:', error)).finally(disableLoader);
}

document.addEventListener("DOMContentLoaded", getAllImages);