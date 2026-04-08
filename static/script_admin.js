
if (sessionStorage.getItem("isLoggedIn") !== "true") {
  window.location.href = "/WE-Analysis";
}

history.replaceState(null, null, window.location.href);
window.addEventListener("beforeunload", function () {
  sessionStorage.removeItem("isLoggedIn");
});
history.pushState(null, null, window.location.href);
window.addEventListener("popstate", function () {
  window.location.href = "/WE-Analysis";
});

document.addEventListener('DOMContentLoaded', () => {
  const BASE_URL = `${window.location.protocol}//${window.location.hostname}:443`;//https://minipc1.informatik.tu-chemnitz.de  
  const yearRange1 = document.getElementById('yearRange1');
  const selectedYearLabel1 = document.getElementById('selectedYear1');
  const topicSelect1 = document.getElementById('topicSelect1');
  const paperSelect1 = document.getElementById('paperSelect1');

  async function fetchTopics(year) {
      try {
        const response = await fetch(`${BASE_URL}/topics_papers/${year}/topics`);
        if (!response.ok) throw new Error("Failed to fetch topics");
        return await response.json();
      } catch (error) {
        console.error("Error fetching topics:", error);
      }
  }

  async function fetchAllPapers(year) {
      try {
        const response = await fetch(`${BASE_URL}/topics_papers/${year}/papers`);
        if (!response.ok) throw new Error("Failed to fetch all papers");
        return await response.json();
      } catch (error) {
        console.error("Error fetching all papers:", error);
      }
  }

  yearRange1.addEventListener('input', async (e) => {
    const selectedYear = e.target.value;
    selectedYearLabel1.textContent = selectedYear;
    await updateTopicSelect1(selectedYear);
    await updatePaperSelect1(selectedYear);
  });
  
  paperSelect1.addEventListener("change", async (e) =>{
    const year = yearRange1.value;
    const title = e.target.value;
    if (title) {
        try {
            const response = await fetch(`${BASE_URL}/match_t_p/${year}/topic?title=${title}`);
            if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
            const data = await response.json();
            if (data.error) {
                console.error("API Error:", data.error);
                return;
            }
            const topic = data.topic; 
            for (let option of topicSelect1.options) {
                if (option.value.trim().toLowerCase() === topic.trim().toLowerCase()) {
                    option.selected = true;
                    M.FormSelect.init(topicSelect1); 
                    return;
                }
            }
            console.warn("Topic not found in dropdown:", topic);
        } catch (error) {
            console.error("Error fetching topic:", error);
        }
    } else {
        topicSelect1.value = "";  
        M.FormSelect.init(topicSelect1);
    }
  });

  async function initialize1() {
    const currentYear1 = yearRange1.value;
    M.FormSelect.init(topicSelect1);
    await updateTopicSelect1(currentYear1);
    await updatePaperSelect1(currentYear1);
  }

  async function updateTopicSelect1(year) {
    const data = await fetchTopics(year);
    if (!data || data.error) return;
    topicSelect1.innerHTML = '<option value="">-- select --</option>';
    data.topics.forEach((topic) => {
      const option = document.createElement('option');
      option.value = topic;
      option.textContent = topic;
      topicSelect1.appendChild(option);
    });
    M.FormSelect.init(topicSelect1);
  }

  async function updatePaperSelect1(year) {
      const data = await fetchAllPapers(year);
      if (!data || data.error) return;
      paperSelect1.innerHTML = '<option value="">-- select --</option>';
      data.papers_titles.forEach((paper) => {
        const option = document.createElement('option');
        option.value = paper;
        option.textContent = paper;
        paperSelect1.appendChild(option);
      });
      M.FormSelect.init(paperSelect1);
    }
  
  const updateButton = document.getElementById("updateButton");
  const modifyModal = document.getElementById("modifyDataModal");
  const selectedPaperInput = document.getElementById("selectedPaper");
  const oldTopicInput = document.getElementById("oldTopic");
  const newTopicInput = document.getElementById("newTopic");
  const modalInstance = M.Modal.init(modifyModal);
  updateButton.addEventListener("click", async function () {
    const year = yearRange1.value;
    const title = paperSelect1.value;
    const selectedTopic = topicSelect1.value;

    if (!title) {
        M.toast({ html: "Please select a paper first!", classes: "red" });
        return;
    }
    selectedPaperInput.value = title;
    try {
        const response = await fetch(`${BASE_URL}/match_t_p/${year}/topic?title=${title}`);
        if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);

        const data = await response.json();
        if (data.error) {
            oldTopicInput.value = "Not Found";
        } else {
            oldTopicInput.value = data.topic;
        }
    } catch (error) {
        console.error("Error fetching topic:", error);
        oldTopicInput.value = "Error";
    }
    newTopicInput.value = selectedTopic || "Not Selected";
    M.updateTextFields();  
    modalInstance.open();  
  });
  const changeButton= document.getElementById("saveChanges");
  changeButton.addEventListener("click", async function(){
    const year = yearRange1.value.trim();
    const title = selectedPaperInput.value.trim();
    const oldTopic = oldTopicInput.value.trim();
    const newTopic = newTopicInput.value.trim();

    if (oldTopic === newTopic) {
      M.toast({ html: "Old topic and new topic is the same!", classes: "red" });
      return;
    }

    if (!year || !title) {
      M.toast({ html: "Please select title and topic.", classes: "red" });
      return;
    }

    const url = `${BASE_URL}/update/${year}/${title}/updated_topic?new_topic=${newTopic}`;

    try {
      const response = await fetch(url, {
        method: "PUT",
        headers: { "Content-Type": "application/json" }
      });

      const result = await response.json();

      if (response.ok && oldTopicInput.value != "Not Found" && newTopicInput.value !="Not Selected") {
        M.toast({ html: "Topic updated successfully!", classes: "green" });
        oldTopicInput.value = newTopic; 
        modalInstance.close(); 
      } else {
        M.toast({ html: `Update failed: ${result.error || "Unknown Error"}`, classes: "red" });
      }
    } catch (error) {
      M.toast({ html: `Request Failed: ${error.message}`, classes: "red" });
    }
  });
  initialize1();
  
  //Update new year data
  document.getElementById("updateButton2").addEventListener("click", async function() {
    const button = this
    const statusDiv = document.getElementById("status2");
    const currentYear = new Date().getFullYear();

    button.disabled = true;
    button.querySelector(".mdc-button__label").textContent = "Processing "+ currentYear+"...";
    statusDiv.textContent = "Processing. Please wait...";

    try {
        const response = await fetch(`${BASE_URL}/update/update_year`, {
          method: 'POST',
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ year: currentYear })
        });

        const data = await response.json();

        if (response.ok) {
          statusDiv.textContent = "✅ " + data.message;
        } else {
          statusDiv.textContent = "❌ Processing failure: " + data.error;
        }

    } catch (error) {
        statusDiv.textContent = "❌ Request Failed: " + error.message;
    }
    button.disabled = false;
    button.querySelector(".mdc-button__label").textContent = "Process Current Year's data";
  });

  //Update Citation
  document.getElementById("updateButton3").addEventListener("click", async function() {
    const button = this;
    const statusText = document.getElementById("status3");

    button.disabled = true;
    button.querySelector(".mdc-button__label").textContent = "Updating Cited Number...";
    statusText.textContent = "Updating, Please wait...";
    try {
        const response = await fetch(`${BASE_URL}/update/update_citation`, { method: "POST" });
        const result = await response.json();
        if (!response.ok) {
            statusText.textContent = "❌ Updating Failed: " + result.error;
            button.disabled = false;
            button.querySelector(".mdc-button__label").textContent = "Update Citation";
            return;
        }
        statusText.textContent = "🔄 Processing... (about 15 minutes)";
        const checkStatus = async () => {
            const statusResponse = await fetch(`${BASE_URL}/update/update_citation/status`);
            const statusResult = await statusResponse.json();

            if (statusResult.status === "done") {
                statusText.textContent = "✅ Update Complete!";
                button.disabled = false;
                button.querySelector(".mdc-button__label").textContent = "Update Citation";
            } else {
                setTimeout(checkStatus, 3000);  
            }
        };
        checkStatus();
    } catch (error) {
        statusText.textContent = "❌ Request Failed: " + error.message;
        button.disabled = false;
        button.querySelector(".mdc-button__label").textContent = "Update Citations";
    }
  });
  window.mdc.autoInit();
});