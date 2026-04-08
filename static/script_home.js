document.addEventListener('DOMContentLoaded', () => {
      const BASE_URL = `${window.location.protocol}//${window.location.hostname}:443`; //https://minipc1.informatik.tu-chemnitz.de 
      const topicDropdown = document.getElementById("topicDropdown");
      const topicInfoButton = document.getElementById("topicInfo");
      const topicInput = document.getElementById("topicInput"); 
      let topicsData = []; 
      let filteredTopics = [];
      async function initializeTopics() {
            const response = await fetch(`${BASE_URL}/topics_papers/topics`);
            const data = await response.json();
            if (!data.topics || data.topics.length === 0){
                  console.log("No topics found.");
                  return;
            }
            topicsData = data.topics;
            renderDropdown(topicsData);
      }
      function renderDropdown(topics, searchText) {
            topicDropdown.innerHTML = ""; 
            if (topics.length === 0) {
                  topicDropdown.classList.remove("active"); 
                  return;
            }
            topics.forEach(topic => {
                const option = document.createElement("div");
                option.className = "dropdown-item";
                //option.textContent = topic;
                if (searchText) {
                   const regex = new RegExp(`(${searchText})`, "gi");
                   const highlightedText = topic.replace(regex, `<span class="highlight">$1</span>`);
                   option.innerHTML = highlightedText;
                } else {
                  option.textContent = topic;
                }
                option.addEventListener("click", () => {
                    topicInput.value = topic; 
                    topicDropdown.classList.remove("active"); 
                });
                topicDropdown.appendChild(option);
            });
      }
      // Filter drowpdown-item
      topicInput.addEventListener("input", () => {
            const searchText = topicInput.value.toLowerCase().trim();
            filteredTopics = topicsData.filter(topic => topic.toLowerCase().includes(searchText));
            if (filteredTopics.length === 0) {
                  if (searchText === "") {
                      filteredTopics = topicsData; 
                  } else {
                      topicDropdown.classList.remove("active"); 
                      return; 
                  }
            }
            renderDropdown(filteredTopics, searchText);
            topicDropdown.classList.add("active");
      });

      topicInput.addEventListener("focus", () => {
            topicDropdown.classList.add("active");
            renderDropdown(topicsData);
      });

      document.addEventListener("click", (event) => {
            if (!topicInput.contains(event.target) && !topicDropdown.contains(event.target)) {
            topicDropdown.classList.remove("active");
            }
      });
      topicInfoButton.addEventListener("click", () => {
            const selectedTopic = topicInput.value.trim();
            if (!selectedTopic) {
                alert("Please select or enter a topic first!");
                return;
            }
            window.location.href = `/WE-Analysis/topics?topic=${selectedTopic}`;
        });
    
      document.getElementById("overallInfo").addEventListener("click", function () {
            setTimeout(() => {
                  window.location.href = "/WE-Analysis/overall";
            }, 100);
            
      });

      initializeTopics();
});